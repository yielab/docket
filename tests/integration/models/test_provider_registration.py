"""Provider registration (`docket setup provider add/list/show/remove/export`).

Registration verifies `<base-url>/models` **with the resolved credential** and classifies the
result (ADR 0011 §4) instead of collapsing it to a boolean: only a transport failure refuses;
every HTTP status registers, with a warning when it is not a clean 200.
`models.catalog.verify_endpoint` is the pure classifier; `models.adapters.openai_http.probe_models` is the
one function that opens a socket; `models.catalog.register_provider` wires them together and
persists only when reachable. See specs/functional/model-profiles.spec.md "Provider readiness".
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

from typer.testing import CliRunner

from docket.interfaces.cli.app import app as _app
from docket.kernel.home import Home, use_home
from docket.models import catalog as _prov
from docket.models import provider_lifecycle as _provider_lifecycle
from docket.models.application.probe import ProbeResult

SUBJECT = "docket.models.provider_lifecycle"

_runner = CliRunner()

# Minimal fleet.json seed (no providers yet).
_FLEET_CONFIG: dict[str, Any] = {
    "agents": [],
    "bindings": [],
    "security": {},
}


@contextmanager
def _seed(
    root: Path,
) -> Iterator[Path]:
    home = root / ".docket"
    home.mkdir(parents=True)
    (home / "state").mkdir(parents=True, exist_ok=True)
    fleet_file = home / "state" / "fleet.json"
    fleet_file.write_text(json.dumps(_FLEET_CONFIG))
    fleet_file.chmod(0o600)
    with use_home(Home(home)):
        yield home


def _providers(home: Path) -> dict[str, Any]:
    catalog_file = home / "config" / "docket-providers.json"
    if not catalog_file.is_file():
        return {}
    cfg = json.loads(catalog_file.read_text())
    providers = cfg.get("providers", {})
    assert isinstance(providers, dict)
    return providers


@contextlib.contextmanager
def _serve(status: int, body: bytes = b'{"data": []}') -> Iterator[str]:
    """A real local HTTP server answering every GET with *status*/*body* -- the fake-endpoint
    pattern `tests/unit/edges/adapters/test_fetch.py` uses. Yields its base URL."""

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args: object) -> None:  # quiet the test output
            pass

        def do_GET(self) -> None:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}/v1"
    finally:
        srv.shutdown()
        thread.join(timeout=5)


# ── core: verify_endpoint is a pure classifier over an injected ProbeResult ────


class TestVerifyEndpointClassification:
    def test_transport_failure_is_the_only_unreachable_outcome(self) -> None:
        spec = _prov.ProviderSpec(
            name="deadend",
            dialect="openai-chat",
            base_url="http://127.0.0.1:1/v1",
            auth=_prov.AuthSpec(type="none"),
        )
        verification = _provider_lifecycle.verify_endpoint(
            spec, ProbeResult(status=None, transport_error="refused")
        )
        assert verification.reachable is False
        assert verification.warning == "refused"

    def test_a_clean_200_returns_the_extra_ids_and_no_warning(self) -> None:
        spec = _prov.ProviderSpec(
            name="served",
            dialect="openai-chat",
            base_url="http://127.0.0.1:1/v1",
            auth=_prov.AuthSpec(type="none"),
            models=[_prov.ModelRow(id="known")],
        )
        verification = _provider_lifecycle.verify_endpoint(
            spec, ProbeResult(status=200, model_ids=["known", "/srv/big.gguf"])
        )
        assert verification.warning == ""
        assert verification.advertised == ("/srv/big.gguf",)

    def test_401_without_a_credential_registers_reachable_and_names_it(self) -> None:
        spec = _prov.ProviderSpec(
            name="hosted",
            dialect="openai-chat",
            base_url="https://example.test/v1",
            auth=_prov.AuthSpec(type="bearer", credentials=["HOSTED_API_KEY"]),
        )
        verification = _provider_lifecycle.verify_endpoint(spec, ProbeResult(status=401))
        assert verification.reachable is True
        assert verification.credential_present is False
        assert "HOSTED_API_KEY" in verification.warning


# ── cli: a local http.server backs every network-shaped assertion ──────────────


def test_add_registers_at_401_with_a_warning_naming_the_credential(tmp_path: Path) -> None:
    """RED on the base: `ping_endpoint`/`register_local_provider` treat any HTTPError
    (including a 401) as unreachable and refuse with "Provider was not registered"."""
    with _seed(tmp_path) as home:
        with _serve(401, b'{"error": "no key"}') as base_url:
            result = _runner.invoke(
                _app,
                [
                    "setup",
                    "provider",
                    "add",
                    "hosted",
                    base_url,
                    "--model",
                    "m",
                    "--credential",
                    "hosted-secret-value",
                ],
            )
        assert result.exit_code == 0, result.stdout
        entry = _providers(home)["hosted"]
        assert entry["baseUrl"] == base_url
        assert entry["auth"] == {"type": "bearer", "header": "", "credentials": ["HOSTED_API_KEY"]}
        assert "HOSTED_API_KEY" in result.stdout


def test_add_refuses_on_transport_failure_and_does_not_persist(tmp_path: Path) -> None:
    """The kept negative case: a transport failure is the one outcome that still refuses and
    leaves the catalog untouched."""
    with _seed(tmp_path) as home:
        result = _runner.invoke(
            _app,
            ["setup", "provider", "add", "deadend", "http://127.0.0.1:1/v1", "--model", "m"],
        )
        assert result.exit_code == 1
        assert _providers(home) == {}
        assert not (home / "config" / "docket-providers.json").exists()
        assert "Could not reach" in result.stderr
        assert "Nothing was registered" in result.stderr


def test_add_at_200_reports_unadvertised_ids_as_a_suggestion_only(tmp_path: Path) -> None:
    with _seed(tmp_path) as home:
        body = json.dumps({"data": [{"id": "known"}, {"id": "extra-model"}]}).encode()
        with _serve(200, body) as base_url:
            result = _runner.invoke(
                _app, ["setup", "provider", "add", "hosted2", base_url, "--model", "known"]
            )
        assert result.exit_code == 0, result.stdout
        assert "extra-model" in result.stdout
        stored_ids = {row["id"] for row in _providers(home)["hosted2"]["models"]}
        assert stored_ids == {"known"}  # a suggestion is printed, never written


def test_export_then_add_round_trips_through_show_json(tmp_path: Path) -> None:
    with _seed(tmp_path / "a"):
        with _serve(200, b'{"data": []}') as base_url:
            added_a = _runner.invoke(
                _app,
                [
                    "setup",
                    "provider",
                    "add",
                    "roundtrip",
                    base_url,
                    "--model",
                    "m",
                    "--ctx",
                    "4096",
                    "--max-tokens",
                    "1024",
                ],
            )
            assert added_a.exit_code == 0, added_a.stdout
            show_a = _runner.invoke(_app, ["setup", "provider", "show", "roundtrip", "--json"])
            assert show_a.exit_code == 0, show_a.stdout

            export_file = tmp_path / "roundtrip.yaml"
            exported = _runner.invoke(
                _app, ["setup", "provider", "export", "roundtrip", str(export_file)]
            )
            assert exported.exit_code == 0, exported.stdout
            assert export_file.read_text().startswith("kind: provider\n")

            with _seed(tmp_path / "b"):
                added_b = _runner.invoke(_app, ["setup", "provider", "add", str(export_file)])
                assert added_b.exit_code == 0, added_b.stdout
                show_b = _runner.invoke(_app, ["setup", "provider", "show", "roundtrip", "--json"])
                assert show_b.exit_code == 0, show_b.stdout

        assert json.loads(show_a.stdout) == json.loads(show_b.stdout)


def test_preset_anthropic_on_fresh_home_names_the_missing_credential(tmp_path: Path) -> None:
    """A built-in hosted preset needs only its credential -- the built-in document is the
    registration; no separate `provider add` is required for it to apply."""
    with _seed(tmp_path):
        result = _runner.invoke(_app, ["setup", "model", "preset", "anthropic"])
        assert result.exit_code == 0, result.stdout
        assert "ANTHROPIC_API_KEY" in result.stdout


def test_remove_refuses_for_a_built_in_with_no_global_override(tmp_path: Path) -> None:
    with _seed(tmp_path):
        result = _runner.invoke(_app, ["setup", "provider", "remove", "anthropic"])
        assert result.exit_code == 1
        assert "built-in" in result.stderr.lower()
