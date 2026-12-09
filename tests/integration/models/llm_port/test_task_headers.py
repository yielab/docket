"""``taskHeaders``: a provider document that opts in has every chat request of a hop name its task
and step, on both dialects. The oracle is the fake model server's recorded request headers."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from tests.support import pods as _support_pods
from tests.support.model_server import FakeModel, call, say
from tests.support.pods import write_meta_overrides as _write_meta

from docket.agent import ports as _ports
from docket.agent.ports import user
from docket.governance import secrets as _secrets
from docket.hops.application.driver import DocketDriver
from docket.models import catalog as _catalog
from docket.models.adapters import openai_http as adapter

workspace = _support_pods.workspace

SUBJECT = "docket.models.adapters.openai_http"

_DIALECTS = ("openai-chat", "anthropic-messages")


def _register(server: FakeModel, dialect: str, **fields: object) -> None:
    _catalog.save_provider(
        _catalog.ProviderSpec.model_validate(
            {
                "name": "lab",
                "dialect": dialect,
                "baseUrl": server.base_url,
                "auth": {"type": "none"},
                "models": [{"id": "m", "contextWindow": 32768, "maxTokens": 512}],
                **fields,
            }
        )
    )


@pytest.fixture(autouse=True)
def _no_endpoint_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DOCKET_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("DOCKET_LLM_API_KEY", raising=False)
    _secrets.save_secrets({})


@pytest.mark.parametrize("dialect", _DIALECTS)
class TestTheClient:
    def test_an_opted_in_provider_sends_both_headers_for_a_bound_task(
        self, fake_model: Callable[..., FakeModel], dialect: str
    ) -> None:
        server = fake_model(sequence=[say("a")])
        _register(server, dialect, taskHeaders=True)

        client = adapter.client_for("lab/m")
        assert client is not None and hasattr(client, "for_task")
        got = client.for_task("t-7", "build").complete([user("hi")], timeout=5)

        assert got.ok
        headers = server.requests[0].headers
        assert headers.get("x-docket-task") == "t-7"
        assert headers.get("x-docket-step") == "build"

    def test_a_task_with_no_step_sends_only_the_task(
        self, fake_model: Callable[..., FakeModel], dialect: str
    ) -> None:
        server = fake_model(sequence=[say("a")])
        _register(server, dialect, taskHeaders=True)

        client = adapter.client_for("lab/m")
        assert client is not None
        client.for_task("t-7", "").complete([user("hi")], timeout=5)

        headers = server.requests[0].headers
        assert headers.get("x-docket-task") == "t-7"
        assert "x-docket-step" not in headers

    @pytest.mark.parametrize("fields", [{}, {"taskHeaders": False}])
    def test_an_absent_or_false_field_sends_neither(
        self, fake_model: Callable[..., FakeModel], dialect: str, fields: dict[str, object]
    ) -> None:
        server = fake_model(sequence=[say("a")])
        _register(server, dialect, **fields)

        client = adapter.client_for("lab/m")
        assert client is not None
        client.for_task("t-7", "build").complete([user("hi")], timeout=5)

        assert not [k for k in server.requests[0].headers if k.lower().startswith("x-docket-")]

    def test_a_chat_outside_any_task_sends_neither(
        self, fake_model: Callable[..., FakeModel], dialect: str
    ) -> None:
        server = fake_model(sequence=[say("a")])
        _register(server, dialect, taskHeaders=True)

        client = adapter.client_for("lab/m")
        assert client is not None
        client.complete([user("hi")], timeout=5)

        assert not [k for k in server.requests[0].headers if k.lower().startswith("x-docket-")]


@pytest.mark.parametrize("dialect", _DIALECTS)
class TestTheHop:
    def test_every_request_of_a_hop_carries_its_task_and_step_only_when_opted_in(
        self, fake_model: Callable[..., FakeModel], workspace: Path, dialect: str
    ) -> None:
        for opted_in in (True, False):
            server = fake_model(
                sequence=[
                    call("bash", call_id="b1", command="echo hi"),
                    call("handoff", call_id="h1", summary="done"),
                ]
            )
            _register(server, dialect, taskHeaders=opted_in)
            _write_meta("hop-agent", role="implementer", model="lab/m", codebase=str(workspace))

            result = DocketDriver().run_turn(
                "hop-agent",
                "agent:hop-agent:default",
                "go",
                60,
                {_ports.DOCKET_HANDOFF: "1", _ports.DOCKET_HOP_STEP: "build"},
                trace_project="acme",
                trace_task_id="t-42",
            )

            assert result.ok, result.error
            assert len(server.requests) == 2
            for request in server.requests:
                assert request.headers.get("x-docket-task") == ("t-42" if opted_in else None)
                assert request.headers.get("x-docket-step") == ("build" if opted_in else None)


def test_a_document_header_named_like_a_docket_header_is_refused(tmp_path: Path) -> None:
    for name in ("X-Docket-Task", "x-docket-step"):
        doc = tmp_path / "lab.yaml"
        doc.write_text(
            "kind: provider\nname: lab\nbaseUrl: http://127.0.0.1:1/v1\n"
            f"auth: {{type: none}}\nheaders: {{{name}: x}}\n"
        )

        with pytest.raises(_catalog.ProviderError) as excinfo:
            _catalog.load_provider_document(doc)

        assert excinfo.value.field == "headers"
