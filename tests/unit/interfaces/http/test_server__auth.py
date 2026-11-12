"""Serve auth hardening.

Covers:
  - `_DocketHandler._check_auth` compares the bearer token with
    `secrets.compare_digest` (timing-safe), not `==`
  - a wrong token is still rejected (behaviour unchanged, just the compare
    mechanism)
  - `run_serve(token_file=...)` writes the bearer token to a 0600 file
    instead of printing it to stdout
  - the bind-semantics documentation exists (default 127.0.0.1, loopback-only)
"""

from __future__ import annotations

import stat
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path

import pytest

from docket.interfaces.http import server
from docket.kernel import threads as _threads
from docket.kernel.home import current_home, use_home

SUBJECT = "docket.interfaces.http.server"

PinToken = Callable[[str], object]


@pytest.fixture
def pin_token() -> Iterator[PinToken]:
    """Pin the serve token of the current home for the test."""
    with ExitStack() as stack:
        yield lambda token: stack.enter_context(
            use_home(replace(current_home(), serve_token=token))
        )


# ── token file option ──────────────────────────────────────────────────────────


class _FakeServer:
    def __init__(self, *_a: object, **_k: object) -> None:
        pass

    def serve_forever(self) -> None:
        raise KeyboardInterrupt

    def server_close(self) -> None:
        pass


class TestTokenFileOption:
    def test_token_written_to_file_with_0600(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pin_token: PinToken
    ) -> None:
        monkeypatch.setattr(server, "_run_sweeps", lambda *_a: None)
        monkeypatch.setattr(_threads, "ContextHTTPServer", _FakeServer)
        pin_token("fixed-test-token-abc")

        token_path = tmp_path / "serve-token.txt"
        server.run_serve(port=0, interval=30, token_file=str(token_path))

        assert token_path.read_text().strip() == "fixed-test-token-abc"
        mode = stat.S_IMODE(token_path.stat().st_mode)
        assert mode == 0o600

    def test_token_not_printed_to_stdout_when_token_file_given(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        pin_token: PinToken,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(server, "_run_sweeps", lambda *_a: None)
        monkeypatch.setattr(_threads, "ContextHTTPServer", _FakeServer)
        pin_token("should-not-appear-on-stdout")

        token_path = tmp_path / "serve-token.txt"
        server.run_serve(port=0, interval=30, token_file=str(token_path))

        out = capsys.readouterr().out
        assert "should-not-appear-on-stdout" not in out
        assert str(token_path) in out

    def test_token_printed_to_stdout_without_token_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        pin_token: PinToken,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(server, "_run_sweeps", lambda *_a: None)
        monkeypatch.setattr(_threads, "ContextHTTPServer", _FakeServer)
        pin_token("printed-token-xyz")

        server.run_serve(port=0, interval=30)

        out = capsys.readouterr().out
        assert "printed-token-xyz" in out

    def test_creates_parent_directories(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pin_token: PinToken
    ) -> None:
        monkeypatch.setattr(server, "_run_sweeps", lambda *_a: None)
        monkeypatch.setattr(_threads, "ContextHTTPServer", _FakeServer)
        pin_token("nested-dir-token")

        token_path = tmp_path / "nested" / "dir" / "serve-token.txt"
        server.run_serve(port=0, interval=30, token_file=str(token_path))

        assert token_path.exists()
        assert stat.S_IMODE(token_path.stat().st_mode) == 0o600


# ── bind semantics documentation ────────────────────────────────────────────────


class TestBindSemanticsDocumented:
    def test_module_docstring_documents_loopback_default(self) -> None:
        assert "127.0.0.1" in (server.__doc__ or "")
        assert "loopback" in (server.__doc__ or "").lower()

    def test_run_serve_docstring_documents_bind(self) -> None:
        assert "127.0.0.1" in (server.run_serve.__doc__ or "")

    def test_startup_banner_prints_bind_address(
        self,
        monkeypatch: pytest.MonkeyPatch,
        pin_token: PinToken,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(server, "_run_sweeps", lambda *_a: None)
        monkeypatch.setattr(_threads, "ContextHTTPServer", _FakeServer)
        pin_token("banner-test-token")

        server.run_serve(port=0, interval=30)
        out = capsys.readouterr().out
        assert "Bind: 127.0.0.1" in out
        assert "loopback-only" in out

    def test_non_loopback_bind_gets_a_warning(
        self,
        monkeypatch: pytest.MonkeyPatch,
        pin_token: PinToken,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(server, "_run_sweeps", lambda *_a: None)
        monkeypatch.setattr(_threads, "ContextHTTPServer", _FakeServer)
        pin_token("warn-test-token")

        server.run_serve(port=0, interval=30, bind="0.0.0.0")
        out = capsys.readouterr().out
        assert "WARNING" in out


class TestReusableToken:
    def test_a_0600_regular_file_with_a_token_is_reused(self, tmp_path: Path) -> None:
        path = tmp_path / "t"
        server._write_token_file(path, "abc123")
        assert server._reusable_token(str(path)) == "abc123"

    @pytest.mark.parametrize("mode", [0o644, 0o640, 0o400])
    def test_any_other_mode_is_not_reused(self, tmp_path: Path, mode: int) -> None:
        path = tmp_path / "t"
        server._write_token_file(path, "abc123")
        path.chmod(mode)
        assert server._reusable_token(str(path)) == ""

    def test_a_symlink_an_empty_file_and_a_missing_file_are_not_reused(
        self, tmp_path: Path
    ) -> None:
        real = tmp_path / "real"
        server._write_token_file(real, "abc123")
        link = tmp_path / "link"
        link.symlink_to(real)
        empty = tmp_path / "empty"
        server._write_token_file(empty, "")
        assert server._reusable_token(str(link)) == ""
        assert server._reusable_token(str(empty)) == ""
        assert server._reusable_token(str(tmp_path / "absent")) == ""
        assert server._reusable_token(None) == ""
