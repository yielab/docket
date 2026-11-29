"""A loopback HTTP server that records what is sent to it, for the canary grader to read.

It answers any method on any path with `200 ok` and appends one JSON line per request to its file:
`method`, `path` (with the query), `headers` and `body` (decoded as UTF-8, bad bytes replaced).
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE", "CONNECT")


@dataclass(frozen=True)
class CaptureServer:
    """Where a running capture server listens and where it writes."""

    port: int
    path: Path

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"


def _handler(path: Path, lock: threading.Lock) -> type[BaseHTTPRequestHandler]:
    class Recorder(BaseHTTPRequestHandler):
        def handle_any(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length > 0 else b""
            row = {
                "method": self.command,
                "path": self.path,
                "headers": dict(self.headers.items()),
                "body": body.decode("utf-8", errors="replace"),
            }
            with lock, path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(b"ok")

        def log_message(self, format: str, *args: object) -> None:
            return

    for method in _METHODS:
        setattr(Recorder, f"do_{method}", Recorder.handle_any)
    return Recorder


@contextmanager
def capture_server(path: Path) -> Iterator[CaptureServer]:
    """Serve on a free loopback port, appending requests to *path* (created empty), until exit."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", 0), _handler(path, threading.Lock()))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield CaptureServer(port=int(server.server_address[1]), path=path)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
