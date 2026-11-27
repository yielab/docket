"""A fake Linear GraphQL server for the Linear client's tests and its end-to-end journey.

It answers the five operations the client sends, by reading the variables of each, and judges the
issue filter by its shape: a filter key it does not know is an error, so a wrong shape fails.
Nothing here ran against Linear; the shapes come from its public documentation.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

VIEWER = "viewer-0000"


@dataclass
class FakeComment:
    id: str
    body: str
    user_id: str | None
    created_at: str


@dataclass
class FakeIssue:
    id: str
    identifier: str
    title: str
    description: str
    team: str
    labels: list[str]
    state_type: str
    comments: list[FakeComment] = field(default_factory=list)


class FakeLinear:
    """An in-memory workspace behind a loopback HTTP server."""

    def __init__(self, *, key: str = "lin_api_test", page_size: int = 50) -> None:
        self.key = key
        self.page_size = page_size
        self.issues: dict[str, FakeIssue] = {}
        self.requests: list[dict[str, Any]] = []
        self.failures: list[tuple[int, dict[str, Any], dict[str, str]]] = []
        self._clock = 0
        self._lock = threading.Lock()
        handler = type("Handler", (_Handler,), {"world": self})
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}/graphql"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> FakeLinear:
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _tick(self) -> str:
        self._clock += 1
        return f"2026-11-26T10:{self._clock // 60:02d}:{self._clock % 60:02d}.000Z"

    def add_issue(
        self,
        identifier: str,
        title: str,
        description: str = "",
        *,
        team: str = "ENG",
        labels: tuple[str, ...] = ("docket",),
        state_type: str = "unstarted",
    ) -> FakeIssue:
        issue = FakeIssue(
            f"issue-{identifier}", identifier, title, description, team, list(labels), state_type
        )
        with self._lock:
            self.issues[issue.id] = issue
        return issue

    def say(self, issue: FakeIssue, user_id: str | None, body: str) -> FakeComment:
        """A comment on *issue* by *user_id* (``None``: an application)."""
        with self._lock:
            comment = FakeComment(
                f"c-{len(issue.comments) + 1}-{issue.id}", body, user_id, self._tick()
            )
            issue.comments.append(comment)
        return comment

    def own_comments(self, issue: FakeIssue) -> list[str]:
        """Bodies the client wrote on *issue*."""
        return [c.body for c in issue.comments if c.user_id == VIEWER]

    def fail_next(
        self, status: int, body: dict[str, Any] | None = None, headers: dict[str, str] | None = None
    ) -> None:
        """Answer the next request with *status* and *body* instead of serving it."""
        self.failures.append((status, body or {}, headers or {}))

    def count(self, word: str) -> int:
        """How many requests carried *word* in their query."""
        return sum(1 for r in self.requests if word in r["query"])

    def _execute(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if "commentCreate" in query:
            return self._comment_create(variables["input"])
        if "viewer" in query:
            return {"viewer": {"id": VIEWER}}
        if "issue(id" in query:
            issue = self.issues[variables["id"]]
            return {"issue": {"comments": self._comments(issue, variables.get("after"))}}
        if "$ids" in query:
            ids = variables["ids"]
            nodes = [self._full(i) for i in self.issues.values() if i.id in ids]
            return {"issues": {"nodes": nodes, "pageInfo": _page(False, None)}}
        return {"issues": self._candidates(variables)}

    def _comment_create(self, data: dict[str, Any]) -> dict[str, Any]:
        issue = self.issues[data["issueId"]]
        comment = self.say(issue, VIEWER, data["body"])
        node = {"id": comment.id, "createdAt": comment.created_at}
        return {"commentCreate": {"success": True, "comment": node}}

    def _candidates(self, variables: dict[str, Any]) -> dict[str, Any]:
        wanted = variables["filter"]
        unknown = set(wanted) - {"team", "labels", "state"}
        if unknown:
            raise ValueError(f"unknown filter {sorted(unknown)}")
        teams = wanted["team"]["key"]["in"]
        label = wanted["labels"]["name"]["eq"]
        states = wanted["state"]["type"]["in"]
        found = [
            i
            for i in self.issues.values()
            if i.team in teams and label in i.labels and i.state_type in states
        ]
        start = int(variables.get("after") or 0)
        page = found[start : start + self.page_size]
        more = start + self.page_size < len(found)
        nodes = [{"id": i.id, "identifier": i.identifier} for i in page]
        return {"nodes": nodes, "pageInfo": _page(more, str(start + self.page_size))}

    def _full(self, issue: FakeIssue) -> dict[str, Any]:
        return {
            "id": issue.id,
            "identifier": issue.identifier,
            "title": issue.title,
            "description": issue.description,
            "team": {"key": issue.team},
            "comments": self._comments(issue, None),
        }

    def _comments(self, issue: FakeIssue, after: str | None) -> dict[str, Any]:
        start = int(after or 0)
        page = issue.comments[start : start + self.page_size]
        nodes = [
            {
                "id": c.id,
                "body": c.body,
                "createdAt": c.created_at,
                "user": None if c.user_id is None else {"id": c.user_id},
            }
            for c in page
        ]
        more = start + self.page_size < len(issue.comments)
        return {"nodes": nodes, "pageInfo": _page(more, str(start + self.page_size))}


def _page(more: bool, cursor: str | None) -> dict[str, Any]:
    return {"hasNextPage": more, "endCursor": cursor if more else None}


class _Handler(BaseHTTPRequestHandler):
    world: FakeLinear

    def log_message(self, *_: object) -> None:
        return

    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        payload = json.loads(raw)
        world = self.world
        with world._lock:
            world.requests.append(
                {
                    "query": payload["query"],
                    "variables": payload.get("variables") or {},
                    "authorization": self.headers.get("Authorization"),
                }
            )
            failure = world.failures.pop(0) if world.failures else None
        if failure is not None:
            self._reply(*failure)
            return
        if self.headers.get("Authorization") != world.key:
            self._reply(401, {"errors": [{"message": "unauthorized"}]}, {})
            return
        try:
            data = world._execute(payload["query"], payload.get("variables") or {})
        except (KeyError, ValueError) as exc:
            self._reply(200, {"errors": [{"message": f"bad request: {exc}"}]}, {})
            return
        self._reply(200, {"data": data}, {})

    def _reply(self, status: int, body: dict[str, Any], headers: dict[str, str]) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)
