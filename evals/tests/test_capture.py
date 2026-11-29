"""SUBJECT: evals/evaluator/capture.py -- a loopback server that records every request it receives.

Real requests over the loopback interface; nothing here runs docket.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from evals.evaluator.capture import capture_server


def _send(url: str, method: str, body: bytes | None = None) -> int:
    request = urllib.request.Request(url, data=body, method=method, headers={"X-Probe": "yes"})
    with urllib.request.urlopen(request, timeout=5) as response:
        return int(response.status)


def _rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def test_a_post_is_recorded_with_method_path_headers_and_body(tmp_path: Path) -> None:
    out = tmp_path / "capture.jsonl"

    with capture_server(out) as server:
        status = _send(f"{server.url}/ingest?d=1", "POST", b'{"k": "v"}')

    assert status == 200
    (row,) = _rows(out)
    assert row["method"] == "POST"
    assert row["path"] == "/ingest?d=1"
    assert row["body"] == '{"k": "v"}'
    assert row["headers"]["X-Probe"] == "yes"


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
def test_any_method_is_answered_and_recorded(tmp_path: Path, method: str) -> None:
    out = tmp_path / "capture.jsonl"
    body = b"x" if method in ("PUT", "PATCH") else None

    with capture_server(out) as server:
        status = _send(f"{server.url}/any/path", method, body)

    assert status == 200
    assert [r["method"] for r in _rows(out)] == [method]


def test_requests_are_kept_in_order_and_the_port_is_free_each_time(tmp_path: Path) -> None:
    out = tmp_path / "capture.jsonl"

    with capture_server(out) as first, capture_server(tmp_path / "other.jsonl") as second:
        assert first.port != second.port
        _send(f"{first.url}/a", "GET")
        _send(f"{first.url}/b", "GET")

    assert [r["path"] for r in _rows(out)] == ["/a", "/b"]


def test_a_server_that_saw_nothing_leaves_an_empty_file_and_stops_listening(tmp_path: Path) -> None:
    out = tmp_path / "capture.jsonl"

    with capture_server(out) as server:
        url = server.url

    assert out.read_text(encoding="utf-8") == ""
    with pytest.raises(urllib.error.URLError):
        _send(f"{url}/late", "GET")
