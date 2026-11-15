"""Webhook-triggered dispatch through the real HTTP server: a POST dispatches only when authorised."""

from __future__ import annotations

import threading

import pytest
from tests.support import http as _support_http

from docket.tasks.application import runs as _runs

SUBJECT = "docket.hops.application.sweep"

live_server = _support_http.live_server_in_tmp_home
_post = _support_http.post


class TestWebhookDispatch:
    def test_webhook_triggers_dispatch(
        self,
        live_server: tuple[str, str],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        url, token = live_server
        dispatched: list[str] = []
        event = threading.Event()

        def _fake_dispatch_pod(proj: str, **kw: object) -> list[object]:
            dispatched.append(proj)
            event.set()
            return []

        monkeypatch.setattr("docket.hops.application.sweep.dispatch_pod", _fake_dispatch_pod)

        status, body = _post(f"{url}/dispatch/myproject", token=token)
        assert status == 200
        assert body["ok"] is True
        assert body["project"] == "myproject"
        assert body["status"] == "dispatched"
        # The webhook hands back a queryable run id before any work runs.
        assert isinstance(body["run"], str) and body["run"].startswith("run-")

        # Wait for the daemon thread to call dispatch
        assert event.wait(timeout=3), "dispatch_pod not called within 3 s"
        assert dispatched == ["myproject"]

        rec = _runs.get_run(body["run"])
        assert rec is not None
        assert rec["source"] == "webhook"
        assert rec["project"] == "myproject"

    def test_webhook_no_auth_rejected(self, live_server: tuple[str, str]) -> None:
        url, _ = live_server
        status, body = _post(f"{url}/dispatch/myproject")
        assert status == 401
        assert body["ok"] is False

    def test_webhook_wrong_token_rejected(self, live_server: tuple[str, str]) -> None:
        url, _ = live_server
        status, _ = _post(f"{url}/dispatch/myproject", token="wrong")
        assert status == 401

    def test_webhook_missing_project_returns_400(self, live_server: tuple[str, str]) -> None:
        url, token = live_server
        # /dispatch/ with an empty project segment (or bare /dispatch) still
        # reaches auth, then names the missing segment -- not a pre-auth 404.
        status, body = _post(f"{url}/dispatch/", token=token)
        assert status == 400
        assert body["ok"] is False
