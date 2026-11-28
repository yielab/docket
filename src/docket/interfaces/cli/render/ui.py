"""The console voice: the only module that knows symbols, colour roles and layout.

Six symbols and three marks for the progress view (``mark``), six colour roles, one plain mode.
Output is plain (no colour, no boxes, ASCII symbols) when ``NO_COLOR`` is set, ``TERM`` is
``dumb``, or stdout is not a terminal and ``FORCE_COLOR`` is unset or ``0``. Text wraps at the
terminal's width on a terminal, never off one.
A screen has four zones in one order: the title, the answer, the attention zone, one next step.
"""

from __future__ import annotations

import math
import shutil
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from rich import box
from rich.cells import cell_len
from rich.console import Console, ConsoleDimensions
from rich.markup import escape
from rich.table import Table
from rich.text import Text

from docket.kernel import terminal as _terminal

TAGLINE = "docket runs AI agents unattended, under your rules, on the record"

WORDMARK = (
    "   _         _       _",
    " _| |___ ___| |_ ___| |_",
    "| . | . |  _| '_| -_|  _|",
    "|___|___|___|_,_|___|_|",
)
_BANNER_MIN_COLUMNS = 60

_FLOW_ARROW = "\u2500\u25b6"
_FLOW_MISSING_ARROW = "\u2504\u25b6"
_BAR_FULL = "\u2588"
_BAR_EMPTY = "\u2591"
_SPARK = "\u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588"
_BAR_WARN_AT = 0.8

# Off a terminal nothing wraps: a pipe and the goldens read whole lines.
_NO_WRAP_WIDTH = 10_000


def _is_terminal(stream: object) -> bool:
    try:
        return bool(getattr(stream, "isatty", lambda: False)())
    except ValueError:
        return False


class _Console(Console):
    """A console whose width, wrapping and colour are decided at each print, not at import."""

    @property
    def _on_terminal(self) -> bool:
        return _is_terminal(self.file)

    @property
    def size(self) -> ConsoleDimensions:
        if not self._on_terminal:
            return ConsoleDimensions(_NO_WRAP_WIDTH, 25)
        cols, rows = shutil.get_terminal_size((80, 24))
        return ConsoleDimensions(cols, rows)

    @size.setter
    def size(self, _value: tuple[int, int]) -> None:
        """The width is the stream's; a set size is ignored."""

    @property
    def soft_wrap(self) -> bool:
        return not self._on_terminal

    @soft_wrap.setter
    def soft_wrap(self, _value: bool) -> None:
        """Wrapping is decided by the stream; the constructor's value is ignored."""

    @property
    def _color_system(self) -> Any:
        return None if is_plain() else self._detect_color_system()

    @_color_system.setter
    def _color_system(self, _value: Any) -> None:
        """Colour is decided at each print; the constructor's value is ignored."""


# highlight=False keeps Rich from auto-colourising numbers, strings, etc. so
# our explicit markup stays authoritative.
console = _Console(highlight=False)

_err = _Console(stderr=True, highlight=False)

SYMBOLS = {
    "done": "✓",
    "failed": "✗",
    "attention": "⚠",
    "next": "→",
    "detail": "·",
    "open": "○",
    "start": "▶",
    "wait": "⏸",
    "ellipsis": "…",
}
_PLAIN_SYMBOLS = {
    "done": "ok",
    "failed": "x",
    "attention": "!",
    "next": "->",
    "detail": "-",
    "open": "-",
    "start": "->",
    "wait": "!",
    "ellipsis": "...",
}

ROLES = {
    "brand": "bold #8470ff",
    "success": "green",
    "error": "red",
    "warn": "yellow",
    "accent": "cyan",
    "dim": "dim",
}

UNSET = "—"


def is_plain() -> bool:
    """True when output carries no colour, boxes or non-ASCII symbols."""
    if _terminal.no_color() or _terminal.dumb():
        return True
    return not (_is_terminal(sys.stdout) or _terminal.force_color())


def mark(name: str) -> str:
    """The mark ``name`` for the current mode: its symbol, or its ASCII form in plain mode.

    Read at each call, never at import: the mode is decided at each print."""
    return (_PLAIN_SYMBOLS if is_plain() else SYMBOLS)[name]


def sep() -> str:
    """The mark that joins two parts of one line: ``·``, and ``-`` in plain mode."""
    return mark("detail")


def unset() -> str:
    """The mark for a value that is not set."""
    return "-" if is_plain() else UNSET


def _hanging(target: _Console, lead: str, body: str, whole: str) -> None:
    """Print ``whole`` (``lead`` + ``body``); on a terminal, wrap ``body`` with its continuation
    lines aligned under it, not under ``lead``'s symbol."""
    if target._on_terminal:
        indent = cell_len(Text.from_markup(lead).plain)
        pieces = Text.from_markup(body).wrap(target, max(target.width - indent, 20))
        if len(pieces) > 1:
            for i, piece in enumerate(pieces):
                line = Text.from_markup(lead) if i == 0 else Text(" " * indent)
                piece.rstrip()
                line.append_text(piece)
                target.print(line)
            return
    target.print(whole)


def _line(target: _Console, symbol: str, role: str, text: str) -> None:
    glyph = mark(symbol)
    if is_plain():
        target.print(f"{glyph} {text}")
        return
    lead = f"[{ROLES[role]}]{glyph}[/{ROLES[role]}] "
    _hanging(target, lead, text, lead + text)


def styled(role: str, text: str) -> str:
    """``text`` marked up in a colour role, for a value inside a line, a field or a table cell."""
    return f"[{ROLES[role]}]{escape(text)}[/{ROLES[role]}]"


def _wordmark() -> str:
    return f"[{ROLES['brand']}]docket[/{ROLES['brand']}]"


def header(noun: str, name: str = "") -> None:
    """A blank line, then ``docket · <noun>`` and, when given, the name in the accent role."""
    console.print()
    line = f"{_wordmark()} {mark('detail')} {noun}"
    if name:
        line += f" [{ROLES['accent']}]{name}[/{ROLES['accent']}]"
    console.print(line)


def section(title: str) -> None:
    """A shared section name (Needs you, Running, Done, Failed) after a blank line."""
    console.print()
    console.print(f"[bold]{title}[/bold]")


def success(text: str) -> None:
    _line(console, "done", "success", text)


def warn(text: str) -> None:
    _line(console, "attention", "warn", text)


def error(what: str, do: str = "") -> None:
    """One line on stderr. With ``do``: ``<what>. <do>``; without, the ``Error:`` form."""
    if do:
        _line(_err, "failed", "error", f"{what.rstrip('.')}. {do}")
    else:
        _line(_err, "failed", "error", f"[{ROLES['error']}]Error:[/{ROLES['error']}] {what}")


def fail(text: str) -> None:
    _line(_err, "failed", "error", text)


def failure(text: str) -> None:
    """One failed row of a report on stdout, where ``fail`` goes to stderr."""
    _line(console, "failed", "error", text)


def info(text: str) -> None:
    _line(console, "next", "accent", text)


def hint(command: str) -> None:
    """The one ``Next:`` line a state-changing command ends with, on stderr."""
    _line(_err, "next", "accent", f"Next: {command}")


def _draws_wordmark() -> bool:
    return not is_plain() and _is_terminal(sys.stdout) and console.width >= _BANNER_MIN_COLUMNS


def banner(subtitle: str = "") -> None:
    """The wordmark drawn in four rows in ``brand`` with ``subtitle`` dim beside the last row;
    one ``docket <subtitle>`` line off a terminal, in plain mode or under 60 columns."""
    if not _draws_wordmark():
        text = f"docket {subtitle}".rstrip()
        console.print(text if is_plain() else text.replace("docket", _wordmark(), 1))
        return
    for row in WORDMARK[:-1]:
        console.print(Text(row, style=ROLES["brand"]))
    last = Text(WORDMARK[-1], style=ROLES["brand"])
    if subtitle:
        last.append(f"  {subtitle}", style=ROLES["dim"])
    console.print(last)


def guide(lines: list[tuple[str, str]], *, ready: bool) -> None:
    """The bare-command guide: the drawn wordmark on a terminal, the tagline, one line per
    command, then the setup pointer unless the model endpoint is ``ready``."""
    if _draws_wordmark():
        banner()
    console.print(TAGLINE.replace("docket", _wordmark(), 1))
    console.print()
    width = max(len(command) for command, _ in lines)
    for command, meaning in lines:
        console.print(f"  [{ROLES['accent']}]{command.ljust(width)}[/{ROLES['accent']}]  {meaning}")
    if not ready:
        console.print()
        console.print(f"Not set up yet? [{ROLES['accent']}]docket setup[/{ROLES['accent']}]")


def dim(text: str) -> None:
    console.print(f"[dim]{text}[/dim]")


def note(text: str) -> None:
    """One dim line led by the detail symbol: a remark that is neither outcome nor next step."""
    glyph = mark("detail")
    _hanging(console, f"[dim]{glyph}[/dim] ", f"[dim]{text}[/dim]", f"[dim]{glyph} {text}[/dim]")


@dataclass(frozen=True)
class Notice:
    """One standing condition: its ``level`` (``error`` or ``warn``), a line of words and the
    command that fixes it."""

    level: Literal["error", "warn"]
    text: str
    command: str = ""


def attention(notices: Sequence[Notice], *, limit: int = 3, more: str = "docket setup") -> None:
    """The attention zone: nothing when empty, else a blank line and one line per notice,
    errors first, then ``<n> more`` past ``limit``."""
    if not notices:
        return
    ordered = sorted(notices, key=lambda n: n.level != "error")
    console.print()
    for item in ordered[:limit]:
        text = escape(item.text)
        if item.command:
            text += f" {mark('detail')} {styled('accent', item.command)}"
            if not is_plain():
                text = text.replace(f" {mark('detail')} ", f" [dim]{mark('detail')}[/dim] ", 1)
        if item.level == "error":
            _line(console, "failed", "error", text)
        else:
            _line(console, "attention", "warn", text)
    if len(ordered) > limit:
        note(f"{len(ordered) - limit} more: {escape(more)}")


def flow(steps: Sequence[str], *, missing: Sequence[str] = ()) -> str:
    """One line of steps joined by arrows; a missing step follows a dashed arrow, dim."""
    plain = is_plain()
    done = [escape(step) for step in steps] if not plain else list(steps)
    line = (" -> " if plain else f" {_FLOW_ARROW} ").join(done)
    for step in missing:
        arrow = "->" if plain else _FLOW_MISSING_ARROW
        shown = f"({step})" if plain else f"[dim]{escape(step)}[/dim]"
        line = f"{line} {arrow} {shown}" if line else shown
    return line


def bar(fraction: float, *, width: int = 20) -> str:
    """A bar ``width`` cells wide, ``fraction`` clamped to 0..1, coloured by how full it is."""
    value = 0.0 if not math.isfinite(fraction) else min(max(fraction, 0.0), 1.0)
    filled = round(value * width)
    if is_plain():
        return escape(f"[{'#' * filled}{'.' * (width - filled)}]")
    role = "error" if value >= 1.0 else "warn" if value >= _BAR_WARN_AT else "success"
    body = _BAR_FULL * filled + _BAR_EMPTY * (width - filled)
    return f"[{ROLES[role]}]{body}[/{ROLES[role]}]"


def spark(values: Sequence[float]) -> str:
    """One block per value, scaled to the largest; empty in plain mode or for no values."""
    if is_plain() or not values:
        return ""
    top = max(values)
    last = len(_SPARK) - 1
    if top <= 0:
        return _SPARK[0] * len(values)
    return "".join(
        _SPARK[min(max(math.ceil(max(v, 0) / top * len(_SPARK)) - 1, 0), last)] for v in values
    )


_CHECK_STATES = {
    "ok": ("done", "success"),
    "missing": ("failed", "error"),
    "optional": ("open", "dim"),
}


def checklist(rows: Sequence[tuple[str, str, str, str]]) -> None:
    """Rows of ``(state, label, detail, command)``, ``state`` one of ``ok``, ``missing``,
    ``optional``, in aligned columns without a header."""
    label_w = max((len(r[1]) for r in rows), default=0)
    detail_w = max((len(r[2]) for r in rows if r[3]), default=0)
    glyph_w = max((len(mark(_CHECK_STATES[r[0]][0])) for r in rows), default=0)
    for state, label, detail, command in rows:
        symbol, role = _CHECK_STATES[state]
        quiet = state != "missing"
        glyph = mark(symbol).ljust(glyph_w)
        pad = " " * (label_w - len(label))
        body = escape(label) + pad
        if detail or command:
            shown = f"[dim]{escape(detail)}[/dim]" if quiet and detail else escape(detail)
            body += "  " + shown + (" " * (detail_w - len(detail)) if command else "")
        if command:
            body += "  " + styled("dim" if quiet else "accent", command)
        if is_plain():
            console.print(f"{glyph} {body}".rstrip())
        else:
            lead = f"[{ROLES[role]}]{glyph}[/{ROLES[role]}] "
            _hanging(console, lead, body.rstrip(), lead + body.rstrip())


def fields(rows: Sequence[tuple[str, str]], *, indent: int = 2) -> None:
    """A key/value block: dim labels, values in one column, wrapped inside it on a terminal.
    A value may carry markup; an empty one prints the unset mark."""
    label_width = max((len(label) for label, _ in rows), default=0)
    lead = indent + label_width + 2
    room = max(console.width - lead, 20)
    for label, val in rows:
        body = Text.from_markup(val) if val else Text(unset(), style="dim")
        for i, piece in enumerate(body.wrap(console, room)):
            line = Text(" " * indent)
            line.append(label.ljust(label_width) if i == 0 else " " * label_width, style="dim")
            line.append("  ")
            piece.rstrip()
            line.append_text(piece)
            console.print(line)


def table(rows: list[list[str]], columns: list[str], *, width: int | None = None) -> None:
    """Print a table whose cells wrap at word boundaries; no cell is ever cut."""
    plain = is_plain()
    tbl = Table(
        box=None if plain else box.SIMPLE_HEAD,
        pad_edge=False,
        show_edge=False,
        header_style="bold",
    )
    for col in columns:
        tbl.add_column(col, overflow="fold", no_wrap=False)
    for row in rows:
        tbl.add_row(*[str(c) for c in row])
    cols = width or shutil.get_terminal_size((100, 24)).columns
    out = Console(
        file=sys.stdout, width=cols, highlight=False, no_color=plain, force_terminal=not plain
    )
    out.print(tbl)
