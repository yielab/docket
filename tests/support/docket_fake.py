"""A fake of docket's operator API 6, for the Linear client's package tests.

It serves the routes the client calls with the bodies of ``tests/fixtures/operator-v2/`` and
the refusals the real service sends (``409`` with a ``code``). A test sets a task's state by
hand and reads back what the client posted. The real service is the oracle of the journey in
``tests/e2e``, not this.
"""

from __future__ import annotations

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "operator-v2"


def fixture(name: str) -> dict[str, Any]:
    """The captured operator-v2 body of *name* (``escalation-consult``...)."""
    loaded: dict[str, Any] = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    return loaded


class FakeDocket:
    """In-memory tasks and escalations behind a loopback HTTP server."""

    def __init__(self, *, token: str = "docket-token") -> None:
        self.token = token
        self.api_version = "6"
        self.tasks: dict[str, dict[str, Any]] = {}
        self.escalations: dict[str, dict[str, Any]] = {}
        self.evidence: dict[str, dict[str, Any]] = {}
        self.keys: dict[str, str] = {}
        self.calls: list[tuple[str, str, dict[str, Any]]] = []
        self.failures: list[tuple[str, int]] = []
        self._lock = threading.Lock()
        handler = type("Handler", (_Handler,), {"world": self})
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> FakeDocket:
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._server.shutdown()
        self._server.server_close()

    def fail_next(self, prefix: str, status: int) -> None:
        """Answer the next call whose "METHOD path" starts with *prefix* with *status*."""
        self.failures.append((prefix, status))

    def posted(self, prefix: str) -> list[dict[str, Any]]:
        """The bodies POSTed to paths starting with *prefix*."""
        return [b for m, p, b in self.calls if m == "POST" and p.startswith(prefix)]

    def set_task(self, task_id: str, **fields: Any) -> None:
        self.tasks[task_id].update(fields)

    def ask(self, task_id: str, name: str = "escalation-consult") -> str:
        """Park *task_id* on a captured escalation; returns its id."""
        seq = len(self.escalations) + 1
        raw = json.dumps(fixture(name)).replace("<task-id>", task_id)
        view = json.loads(raw.replace("<escalation-id>", f"esc-{seq}"))
        view["seq"] = seq
        self.escalations[view["id"]] = view
        self.tasks[task_id]["escalations"].append(view["id"])
        self.tasks[task_id]["status"] = "waiting_input"
        return str(view["id"])

    def _task(self, pod: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        key = body.get("idempotencyKey", "")
        if key and key in self.keys:
            task_id = self.keys[key]
            return 200, {"ok": True, "created": False, "task": task_id, "project": pod}
        task_id = f"task-{len(self.tasks) + 1}"
        self.keys[key] = task_id
        record = {
            "id": task_id,
            "status": "pending",
            "externalRef": body.get("externalRef"),
            "escalations": [],
            "hops": [],
        }
        self.tasks[task_id] = record
        return 201, {
            "ok": True,
            "created": True,
            "task": task_id,
            "project": pod,
            "status": "pending",
        }

    def _resolve(self, esc_id: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        view = self.escalations.get(esc_id)
        if view is None:
            return 404, {"ok": False, "error": "No such escalation"}
        if view["state"] != "pending":
            return 409, {"ok": False, "error": "not pending", "code": "escalation_not_pending"}
        view["state"] = "resolved"
        view["resolution"] = {"optionId": body.get("optionId"), "by": body.get("actor")}
        self.tasks[view["task"]]["status"] = "pending"
        return 200, view

    def _cancel(self, task_id: str) -> tuple[int, dict[str, Any]]:
        task = self.tasks.get(task_id)
        if task is None:
            return 404, {"ok": False, "error": "no task"}
        if task["status"] in ("done", "failed", "cancelled"):
            return 409, {"ok": False, "error": "terminal", "code": "already_terminal"}
        task["status"] = "cancelled"
        return 200, {"ok": True, "task": task_id, "status": "cancelled"}

    def route(self, method: str, path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        parts = urllib.parse.urlsplit(path)
        query = urllib.parse.parse_qs(parts.query)
        segments = [s for s in parts.path.split("/") if s]
        if method == "GET":
            return self._get(segments, query)
        if segments[:1] == ["tasks"] and len(segments) == 2:
            return self._task(segments[1], body)
        if segments[:1] == ["escalations"]:
            return self._resolve(segments[1], body)
        return self._cancel(segments[2])

    def _get(self, segments: list[str], query: dict[str, list[str]]) -> tuple[int, dict[str, Any]]:
        if segments == ["status.json"]:
            return 200, {"apiVersion": self.api_version}
        if segments[0] == "escalations" and len(segments) == 1:
            since = int(query.get("since", ["0"])[0])
            task = query.get("task", [""])[0]
            views = [
                v
                for v in self.escalations.values()
                if v["seq"] > since and (not task or v["task"] == task)
            ]
            return 200, {"escalations": views, "next": max([since, *(v["seq"] for v in views)])}
        if segments[0] == "escalations":
            view = self.escalations.get(segments[1])
            return (200, view) if view else (404, {"ok": False, "error": "No such escalation"})
        task = self.tasks.get(segments[2])
        if task is None:
            return 404, {"ok": False, "error": "no task"}
        if len(segments) == 4:
            return 200, self.evidence.get(segments[2], {"hops": []})
        return 200, task


class _Handler(BaseHTTPRequestHandler):
    world: FakeDocket

    def log_message(self, *_: object) -> None:
        return

    def _serve(self, method: str) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length)) if length else {}
        world = self.world
        with world._lock:
            world.calls.append((method, self.path, body))
            failed = next(
                (f for f in world.failures if f"{method} {self.path}".startswith(f[0])), None
            )
            if failed is not None:
                world.failures.remove(failed)
        if failed is not None:
            self._reply(failed[1], {"ok": False, "error": "injected"})
            return
        if not self.path.startswith("/status.json") and (
            self.headers.get("Authorization") != f"Bearer {world.token}"
        ):
            self._reply(401, {"ok": False, "error": "unauthorized"})
            return
        with world._lock:
            status, reply = world.route(method, self.path, body)
        self._reply(status, reply)

    def do_GET(self) -> None:
        self._serve("GET")

    def do_POST(self) -> None:
        self._serve("POST")

    def _reply(self, status: int, body: dict[str, Any]) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
