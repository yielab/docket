"""What one turn has read, so a `fetch` URL that carries it asks (security-gates "Network egress
and the `fetch` tool" requirement 9).

A value is a run of 12 or more letters, digits, `_` or `-` holding at least one letter and one
digit: the shape of a key, a token, an id or a hash, not of a word. Only what a local tool returned
counts, and so does the turn's own message (the task, the handoffs before it), which is how a
value one hop read reaches the next; a page `fetch` returned is the host's own text. A URL a fetched
page printed whole is a link the agent follows, not one it built, and carries nothing; nor does a
host one printed. A URL local text printed is not exempt: a Lead that read `.env` can write the
whole URL into its plan."""

from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass, field

FETCH_TOOL = "fetch"

_VALUE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-]{11,}")
_URL = re.compile(r"https?://[^\s\"'<>()\[\]{}`|\\^]+")
_TRAILING = ".,;:!?*"


def _is_value(run: str) -> bool:
    return any(c.isalpha() for c in run) and any(c.isdigit() for c in run)


def _host(url: str) -> str:
    try:
        return (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def _url_key(url: str) -> str:
    return url.split("#", 1)[0].rstrip(_TRAILING)


@dataclass
class TurnReads:
    """The values the turn's message and local tools held, and every URL a fetched page printed."""

    values: set[str] = field(default_factory=set)
    urls: set[str] = field(default_factory=set)
    hosts: set[str] = field(default_factory=set)

    @classmethod
    def of(cls, message: str) -> TurnReads:
        """The record a turn starts with: the values of its own *message*."""
        reads = cls()
        reads.note("message", message)
        return reads

    def note(self, source: str, text: str) -> None:
        """Keep what *source* (a tool, or the turn's own message) held: a fetched page's URLs and
        hosts, any other source's values."""
        if not text:
            return
        if source != FETCH_TOOL:
            self.values.update(v for v in _VALUE.findall(text) if _is_value(v))
            return
        for url in _URL.findall(text):
            self.urls.add(_url_key(url))
            self.hosts.add(_host(url))

    def carried(self, url: str) -> bool:
        """Whether *url*'s path, query or a host no fetched page printed holds a value read this
        turn, as written or percent-decoded once, and no fetched page printed *url* whole."""
        if not self.values or _url_key(url) in self.urls:
            return False
        try:
            parts = urllib.parse.urlsplit(url)
        except ValueError:
            return False
        host = (parts.hostname or "") if _host(url) not in self.hosts else ""
        tail = f"{host}{parts.path}?{parts.query}"
        texts = (tail, urllib.parse.unquote_plus(tail))
        return any(value in text for value in self.values for text in texts)
