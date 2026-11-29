"""The Linear GraphQL client: five operations, each run against a real workspace.

The key is sent as the raw ``Authorization`` value (a personal API key; Linear refuses it with
``Bearer``) and never appears in an error.
"""

from __future__ import annotations

from typing import Any

from docket_linear.domain import Comment, Issue
from docket_linear.http import request_json

MAX_PAGES = 20
COMMENT_PAGE = 50
ISSUE_BATCH = 20
STARTABLE_STATES = ["unstarted", "started"]

_COMMENT_FIELDS = "id body createdAt user { id }"
_PAGE_INFO = "pageInfo { hasNextPage endCursor }"

VIEWER = "query Viewer { viewer { id } }"
CANDIDATES = (
    "query Candidates($filter: IssueFilter, $after: String) {"
    f" issues(first: {ISSUE_BATCH}, after: $after, orderBy: updatedAt, filter: $filter) {{"
    f" nodes {{ id identifier }} {_PAGE_INFO} }} }}"
)
ISSUES = (
    "query Issues($ids: [ID!]) {"
    f" issues(first: {ISSUE_BATCH}, filter: {{ id: {{ in: $ids }} }}) {{"
    " nodes { id identifier title description team { key }"
    f" comments(first: {COMMENT_PAGE}) {{ nodes {{ {_COMMENT_FIELDS} }} {_PAGE_INFO} }} }} }} }}"
)
MORE_COMMENTS = (
    "query MoreComments($id: String!, $after: String) {"
    f" issue(id: $id) {{ comments(first: {COMMENT_PAGE}, after: $after) {{"
    f" nodes {{ {_COMMENT_FIELDS} }} {_PAGE_INFO} }} }} }}"
)
COMMENT_CREATE = (
    "mutation CommentCreate($input: CommentCreateInput!) {"
    " commentCreate(input: $input) { success comment { id createdAt } } }"
)


class LinearError(Exception):
    """Linear did not answer a usable result; nothing it said is trusted past this."""


class RateLimited(LinearError):
    def __init__(self, message: str, retry_after: int) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class LinearClient:
    def __init__(self, url: str, key: str, viewer: str = "") -> None:
        self._url = url
        self._key = key
        self._viewer = viewer

    def viewer_id(self) -> str:
        """The Linear user the key acts as; read once."""
        if not self._viewer:
            self._viewer = str(self._call(VIEWER, {})["viewer"]["id"])
        return self._viewer

    def candidate_ids(self, team_keys: list[str], label: str) -> list[str]:
        """Ids of the issues of those teams that carry *label* and have not been finished."""
        wanted = {
            "team": {"key": {"in": team_keys}},
            "labels": {"name": {"eq": label}},
            "state": {"type": {"in": STARTABLE_STATES}},
        }
        found: list[str] = []
        after: str | None = None
        for _ in range(MAX_PAGES):
            page = self._call(CANDIDATES, {"filter": wanted, "after": after})["issues"]
            found += [str(node["id"]) for node in page["nodes"]]
            after = _next(page)
            if after is None:
                break
        return found

    def issues(self, ids: list[str]) -> list[Issue]:
        """The issues with every comment (up to ``MAX_PAGES`` pages), oldest comment first."""
        found: list[Issue] = []
        for start in range(0, len(ids), ISSUE_BATCH):
            data = self._call(ISSUES, {"ids": ids[start : start + ISSUE_BATCH]})
            found += [self._issue(node) for node in data["issues"]["nodes"]]
        return found

    def post_comment(self, issue_id: str, body: str) -> Comment:
        """Write one comment as the key's user; the only mutation this client sends."""
        data = self._call(COMMENT_CREATE, {"input": {"issueId": issue_id, "body": body}})
        made = data["commentCreate"]
        if not made["success"]:
            raise LinearError("commentCreate was not successful")
        return Comment(
            str(made["comment"]["id"]), body, str(made["comment"]["createdAt"]), self.viewer_id()
        )

    def _issue(self, node: dict[str, Any]) -> Issue:
        page = node["comments"]
        raw = list(page["nodes"])
        after = _next(page)
        for _ in range(MAX_PAGES - 1):
            if after is None:
                break
            more = self._call(MORE_COMMENTS, {"id": node["id"], "after": after})["issue"][
                "comments"
            ]
            raw += more["nodes"]
            after = _next(more)
        comments = sorted((_comment(c) for c in raw), key=lambda c: c.created_at)
        return Issue(
            id=str(node["id"]),
            identifier=str(node["identifier"]),
            title=str(node["title"]),
            description=str(node.get("description") or ""),
            team_key=str(node["team"]["key"]),
            comments=tuple(comments),
        )

    def _call(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        try:
            reply = request_json(
                "POST",
                self._url,
                {"Authorization": self._key},
                {"query": query, "variables": variables},
            )
        except OSError as exc:
            raise LinearError(f"Linear is not reachable: {exc}") from exc
        body = reply.body if isinstance(reply.body, dict) else {}
        errors = body.get("errors") or []
        limited = reply.status == 429 or any(
            (e.get("extensions") or {}).get("code") == "RATELIMITED" for e in errors
        )
        if limited:
            wait = reply.headers.get("retry-after", "")
            raise RateLimited("Linear rate limit", int(wait) if wait.isdigit() else 60)
        said = "; ".join(str(e.get("message", "error")) for e in errors)
        if reply.status != 200:
            # Linear sends a bad query (400) or a bad key (401) with an `errors` body: keep its words.
            raise LinearError(
                f"Linear answered HTTP {reply.status}" + (f": {said}" if said else "")
            )
        if errors:
            raise LinearError(said)
        if not isinstance(body.get("data"), dict):
            raise LinearError("Linear answered no data")
        data: dict[str, Any] = body["data"]
        return data


def _next(page: dict[str, Any]) -> str | None:
    info = page["pageInfo"]
    return str(info["endCursor"]) if info["hasNextPage"] and info["endCursor"] else None


def _comment(node: dict[str, Any]) -> Comment:
    user = node.get("user")
    return Comment(
        str(node["id"]),
        str(node["body"]),
        str(node["createdAt"]),
        None if user is None else str(user["id"]),
    )
