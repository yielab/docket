"""The watch recipe: a routine pod reads two public sources, keeps one row per item, checks the rows
with a query and reports on the week.

The whole product runs for real as ``python -m docket`` subprocesses; only the model and the two
sites (one local server that answers the way each source's API does) are fake.
"""

from __future__ import annotations

import http.server
import json
import shutil
import threading
import urllib.parse
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

from docket.kernel.templates import RECIPES_DIR
from tests.support import e2e_oracles as oracles
from tests.support.e2e import World
from tests.support.e2e_workdir import workdir_pod
from tests.support.model_server import FakeModel, Reply, call, say

RECIPE = RECIPES_DIR / "watch"

_STORIES = [
    {
        "objectID": "9001",
        "title": "Rust 3.0 ships a new borrow checker",
        "points": 410,
        "num_comments": 120,
        "url": "https://example.test/rust-3",
        "created_at": "2026-10-29T08:00:00Z",
    },
    {
        "objectID": "9002",
        "title": "Postgres is enough for your queue",
        "points": 880,
        "num_comments": 340,
        "url": "https://example.test/postgres-queue",
        "created_at": "2026-10-29T09:30:00Z",
    },
    {
        "objectID": "9003",
        "title": "Show HN: A tiny static site generator",
        "points": 150,
        "num_comments": 45,
        "created_at": "2026-10-30T07:10:00Z",
    },
]
_COMMENTS = {
    "9001": ["The new borrow checker rejects fewer valid programs", "Compile times got worse"],
    "9002": ["A table with SKIP LOCKED is all a queue needs", "It stops scaling past one box"],
    "9003": ["Nice, but how does it handle incremental builds", "I would use it for docs"],
}
_NOTICES = [
    {
        "title": "VAT: partial exemption",
        "link": "/guidance/vat-partial-exemption",
        "public_timestamp": "2026-11-26T09:00:00Z",
        "description": "How partial exemption works for VAT-registered businesses.",
        "_id": "/guidance/vat-partial-exemption",
        "elasticsearch_type": "edition",
    },
    {
        "title": "Employer bulletin: December 2026",
        "link": "/government/publications/employer-bulletin-december-2026",
        "public_timestamp": "2026-11-27T14:53:46Z",
        "description": "News for employers about PAYE and reporting changes.",
        "_id": "/government/publications/employer-bulletin-december-2026",
        "elasticsearch_type": "edition",
    },
]
_FRONT_PAGE_QUERY = {
    "tags": "front_page",
    "hitsPerPage": 10,
    "attributesToRetrieve": "title,points,num_comments,objectID,url,created_at",
    "attributesToHighlight": "none",
}
_COMMENTS_QUERY = {
    "hitsPerPage": 4,
    "attributesToRetrieve": "author,comment_text,points",
    "attributesToHighlight": "none",
}
_GOVUK_QUERY = {
    "count": 10,
    "order": "-public_timestamp",
    "filter_organisations": "hm-revenue-customs",
    "filter_content_store_document_type": "guidance",
    "fields": "title,link,public_timestamp,description",
}
_SUMMARY = {
    "9001": "Rust 3.0 replaces the borrow checker, so fewer correct programs are refused.",
    "9002": "An essay arguing that a Postgres table can serve as a job queue.",
    "9003": "A small static site generator shown by its author.",
}
_NOTICE_SUMMARY = {
    "/guidance/vat-partial-exemption": "Explains how a VAT-registered business that makes exempt sales recovers part of its VAT.",
    "/government/publications/employer-bulletin-december-2026": "Employer news on PAYE and reporting changes for the new year.",
}


class _SourcesHandler(http.server.BaseHTTPRequestHandler):
    """A fake of both sources: ``GET /api/v1/search`` answers as the Hacker News search API does (a
    front page or the comments of one story) and ``GET /api/search.json`` as the government search
    API does. Every request is recorded with its method, path, query, Host and task header."""

    def do_GET(self) -> None:
        parts = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(parts.query))
        self.server.calls.append(  # type: ignore[attr-defined]
            {
                "method": "GET",
                "path": parts.path,
                "query": query,
                "host": self.headers.get("Host", ""),
                "task": self.headers.get("X-Docket-Task", ""),
            }
        )
        tags = query.get("tags", "")
        if parts.path == "/api/search.json":
            payload: dict[str, Any] = {"results": _NOTICES, "total": 2, "start": 0}
        elif tags == "front_page":
            payload = {"hits": _STORIES, "nbHits": len(_STORIES)}
        elif tags.startswith("comment,story_"):
            story = tags.removeprefix("comment,story_")
            hits = [
                {"author": f"user{n}", "comment_text": text, "points": None}
                for n, text in enumerate(_COMMENTS.get(story, []))
            ]
            payload = {"hits": hits, "nbHits": len(hits)}
        else:
            self.send_error(400, "unexpected request")
            return
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        """Keep the test output quiet."""


@pytest.fixture()
def sources() -> Iterator[http.server.HTTPServer]:
    """The fake sites on 127.0.0.1 and an ephemeral port; ``calls`` lists what they received."""
    server = http.server.HTTPServer(("127.0.0.1", 0), _SourcesHandler)
    server.calls = []  # type: ignore[attr-defined]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def _recipe_on(w: World, server: http.server.HTTPServer) -> Path:
    """The shipped recipe with both services pointed at the fake sites, which are on loopback and
    so must be listed as a host; nothing else of the recipe changes."""
    recipe = w.root / "watch-recipe"
    shutil.copytree(RECIPE, recipe)
    for name, path in (("hn", "/api/v1"), ("govuk", "/api")):
        document = yaml.safe_load((recipe / "services" / f"{name}.yaml").read_text("utf-8"))
        document["baseUrl"] = f"http://127.0.0.1:{server.server_port}{path}"
        document["hosts"] = ["127.0.0.1"]
        (recipe / "services" / f"{name}.yaml").write_text(yaml.safe_dump(document), "utf-8")
    return recipe


def _as_sent(arguments: dict[str, Any]) -> dict[str, str]:
    """The arguments of a service call as the site receives them: a query string of text."""
    return {k: str(v) for k, v in arguments.items()}


def _story_row(story: dict[str, Any], summary: str = "") -> dict[str, Any]:
    sid = story["objectID"]
    return {
        "id": f"hn:{sid}",
        "source": "hn",
        "title": story["title"],
        "url": story.get("url", f"https://news.ycombinator.com/item?id={sid}"),
        "captured": story["created_at"][:10],
        "summary": summary or _SUMMARY[sid],
    }


def _notice_row(notice: dict[str, Any], **override: Any) -> dict[str, Any]:
    row = {
        "id": f"govuk:{notice['link']}",
        "source": "govuk",
        "title": notice["title"],
        "url": f"https://www.gov.uk{notice['link']}",
        "captured": notice["public_timestamp"][:10],
        "summary": _NOTICE_SUMMARY[notice["link"]],
    }
    return {k: v for k, v in (row | override).items() if v is not None}


def _capture(first: bool) -> list[Reply]:
    """The Analyst's replies for one capture of both sources: read each, add its items (the second
    capture sees the same pages, and adds are returned, not repeated)."""
    n = int(first)
    replies: list[Reply] = [call("svc__hn__search", f"s{n}", **_FRONT_PAGE_QUERY)]
    if first:
        for story in _STORIES:
            sid = story["objectID"]
            replies.append(
                call("svc__hn__comments", f"c{sid}", tags=f"comment,story_{sid}", **_COMMENTS_QUERY)
            )
    for k, story in enumerate(_STORIES):
        replies.append(call("rec__items__add", f"h{n}{k}", **_story_row(story)))
    replies.append(call("svc__govuk__search", f"g{n}", **_GOVUK_QUERY))
    for k, notice in enumerate(_NOTICES):
        replies.append(call("rec__items__add", f"n{n}{k}", **_notice_row(notice)))
    return [*replies, say("Added the items; any that were already there were returned.")]


def _rows(w: World) -> list[dict[str, Any]]:
    shown = w.docket("pod", "records", "items", "--pod", w.pod, "--json").json()
    assert isinstance(shown, dict)
    rows = shown["rows"]
    assert isinstance(rows, list)
    return rows


def _run(w: World) -> None:
    w.docket("run", "--pod", w.pod, "--timeout", "60")


def test_the_shipped_services_read_two_public_apis_and_cannot_write() -> None:
    hosts = {}
    for path in sorted((RECIPE / "services").glob("*.yaml")):
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert path.stem == document["name"]
        assert "auth" not in document, path
        assert all(op["method"] == "GET" for op in document["operations"]), path
        assert all(op.get("access", "read") == "read" for op in document["operations"]), path
        hosts[document["name"]] = document["hosts"]
    assert hosts == {"hn": ["hn.algolia.com"], "govuk": ["www.gov.uk"]}


def test_a_pod_reads_both_sources_keeps_one_row_per_item_and_reports_on_the_week(
    world: Callable[..., World],
    fake_model: Callable[..., FakeModel],
    sources: http.server.HTTPServer,
) -> None:
    calls: list[dict[str, Any]] = sources.calls  # type: ignore[attr-defined]
    export_sql = (
        "SELECT title, source, captured, url, summary FROM items "
        "WHERE _at >= date('now', '-7 days') ORDER BY captured DESC"
    )
    model = fake_model(
        script={
            "analyst": [
                *_capture(True),
                *_capture(False),
                call("rec__query", "r1", sql="SELECT source, COUNT(*) AS n FROM items GROUP BY 1"),
                say("Compiled: three stories and two notices."),
            ],
            "reviewer": [
                call("rec__query", "v1", sql="SELECT id, summary FROM items"),
                say("APPROVE: every row has a summary."),
                say("APPROVE"),
                say("APPROVE"),
            ],
            "writer": [
                call("rec__export", "w1", sql=export_sql, path="report.md", format="md"),
                call("write", "w2", path="analysis.md", content="# Analysis\n\nTwo sources.\n"),
                say("report.md and analysis.md are written."),
            ],
        }
    )
    w, work_dir = workdir_pod(world, model)
    w.docket("pod", "update", str(_recipe_on(w, sources)), "--pod", w.pod)

    first = w.add_task("Digest the sources", "--pipeline", "digest")
    _run(w)
    assert w.task(first)["task"]["status"] == "done", w.task(first)
    rows = _rows(w)
    assert {r["id"] for r in rows} == {
        "hn:9001",
        "hn:9002",
        "hn:9003",
        "govuk:/guidance/vat-partial-exemption",
        "govuk:/government/publications/employer-bulletin-december-2026",
    }
    assert {r["source"] for r in rows} == {"hn", "govuk"}
    assert all(r["url"] and r["captured"] and r["summary"] for r in rows)
    assert {r["_task"] for r in rows} == {first}
    by_id = {r["id"]: r for r in rows}
    assert by_id["hn:9003"]["url"] == "https://news.ycombinator.com/item?id=9003"
    assert by_id["govuk:/guidance/vat-partial-exemption"]["url"] == (
        "https://www.gov.uk/guidance/vat-partial-exemption"
    )

    # the Analyst holds both services' tools and every comment the site returned reached it; the
    # government answer is cut to the four fields its operation projects
    analyst = model.by_role("analyst")
    assert {"svc__hn__search", "svc__hn__comments", "svc__govuk__search"} <= set(analyst[0].tools)
    assert "rec__items__add" in analyst[0].tools
    seen = next(r.tool_result("g1") for r in analyst if r.tool_result("g1"))
    assert "VAT: partial exemption" in (seen or "")
    assert "elasticsearch_type" not in (seen or "") and "_id" not in (seen or "")

    # a second capture of the same pages adds nothing: one row per item
    second = w.add_task("Digest the sources again", "--pipeline", "digest")
    _run(w)
    assert w.task(second)["task"]["status"] == "done", w.task(second)
    assert len(_rows(w)) == 5
    assert all(r["_task"] == first for r in _rows(w))

    # the weekly routine's own task writes both files from the set
    routine = yaml.safe_load((RECIPE / "routines" / "weekly-report.yaml").read_text("utf-8"))
    assert routine["task"].get("pipeline") is None
    report_task = w.add_task(routine["task"]["description"])
    _run(w)
    assert w.task(report_task)["task"]["status"] == "done", w.task(report_task)
    report = (work_dir / "report.md").read_text(encoding="utf-8")
    for story in _STORIES:
        assert story["title"] in report and _SUMMARY[story["objectID"]] in report, report
    for notice in _NOTICES:
        assert f"https://www.gov.uk{notice['link']}" in report, report
    assert report.index("Employer bulletin") < report.index("VAT: partial exemption")
    assert (work_dir / "analysis.md").read_text(encoding="utf-8").strip()

    # the sites saw only reads, on the declared host, each carrying the task that made it
    assert [(c["path"], c["query"].get("tags")) for c in calls] == [
        ("/api/v1/search", "front_page"),
        *(("/api/v1/search", f"comment,story_{s['objectID']}") for s in _STORIES),
        ("/api/search.json", None),
        ("/api/v1/search", "front_page"),
        ("/api/search.json", None),
    ]
    assert {c["method"] for c in calls} == {"GET"}
    assert {c["host"] for c in calls} == {f"127.0.0.1:{sources.server_port}"}
    assert calls[0]["query"] == _as_sent(_FRONT_PAGE_QUERY)
    assert calls[1]["query"] == _as_sent({**_COMMENTS_QUERY, "tags": "comment,story_9001"})
    assert calls[4]["query"] == _as_sent(_GOVUK_QUERY)
    assert [c["task"] for c in calls] == [first] * 5 + [second] * 2
    oracles.assert_log_verifies(w)


def test_a_row_with_no_url_is_sent_back_once_with_its_id_and_complete_rows_reach_the_review(
    world: Callable[..., World],
    fake_model: Callable[..., FakeModel],
    sources: http.server.HTTPServer,
) -> None:
    broken, whole = _NOTICES[0], _NOTICES[1]
    model = fake_model(
        script={
            "analyst": [
                call("rec__items__add", "a1", **_notice_row(broken, url=None)),
                call("rec__items__add", "a2", **_notice_row(whole)),
                say("Added two notices."),
                call(
                    "rec__items__update",
                    "f1",
                    match={"id": f"govuk:{broken['link']}"},
                    values={"url": f"https://www.gov.uk{broken['link']}"},
                ),
                say("Fixed the notice with no url."),
            ],
            "reviewer": [say("APPROVE")],
        }
    )
    w, _ = workdir_pod(world, model)
    w.docket("pod", "update", str(_recipe_on(w, sources)), "--pod", w.pod)
    task_id = w.add_task("Digest the sources", "--pipeline", "digest")

    _run(w)

    assert w.stored_task(task_id)["status"] == "done", w.stored_task(task_id)
    assert [
        (e, r, s)
        for (e, r, s) in oracles.trace_skeleton(w, w.pod, task_id)
        if e in ("hop_started", "command_step", "route_taken")
    ] == [
        ("hop_started", "analyst", "capture"),
        ("command_step", "complete", "complete"),
        ("route_taken", "complete", "fail>capture"),
        ("hop_started", "analyst", "capture"),
        ("command_step", "complete", "complete"),
        ("hop_started", "reviewer", "review"),
    ]
    sent_back = next(
        r for r in model.by_role("analyst") if "GATE FAILED: complete" in r.last_user_text
    )
    assert f"id=govuk:{broken['link']}" in sent_back.last_user_text
    assert "url" in sent_back.last_user_text
    assert f"id=govuk:{whole['link']}" not in sent_back.last_user_text
    assert {r["id"]: r["url"] for r in _rows(w)}[f"govuk:{broken['link']}"].startswith(
        "https://www.gov.uk/"
    )
    assert len(model.by_role("reviewer")) == 1
