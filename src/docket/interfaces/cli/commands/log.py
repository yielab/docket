"""The log command: the hash-chained record of what was authorized and done, and its check."""

from __future__ import annotations

import re
from typing import Any

import typer
from rich.markup import escape
from typer.core import TyperGroup

from docket.governance import audit as _audit
from docket.interfaces.cli.render import text, ui
from docket.kernel.home import current_home
from docket.observability import figures as _figures
from docket.tasks.application.accepted import accepted_counted_tokens

_COUNT_KEY = "docket.log.count"
_DEFAULT_COUNT = 20
# A whole ``key=<task or run id>`` in an entry's detail; the rest of the text is evidence, verbatim.
_WHOLE_REF = re.compile(r"(?<!\S)(\w+)=((?:task|run)-[0-9a-f-]{36})(?!\S)")


class _LogGroup(TyperGroup):
    """A group whose leading all-digit argument is the entry count, not a verb."""

    def parse_args(self, ctx: Any, args: list[str]) -> list[str]:
        if args and args[0].isdigit():
            ctx.meta[_COUNT_KEY] = int(args[0])
            args = args[1:]
        elif args and not args[0].startswith("-") and args[0] not in self.commands:
            ctx.fail(
                f"'{args[0]}' is not an entry count or a command. Usage: docket log [N] | verify"
            )
        return super().parse_args(ctx, args)


log_app = typer.Typer(
    name="log",
    help="The hash-chained record of what was authorized and done.",
    cls=_LogGroup,
    no_args_is_help=False,
    invoke_without_command=True,
)


def _detail(raw: str) -> str:
    """An entry's detail as the audit record wrote it, a whole task or run id cut short."""
    return _WHOLE_REF.sub(lambda m: f"{m.group(1)}={text.short(m.group(2))}", raw)


def show_log(limit: int | None = None, json_out: bool = False) -> int:
    """Print the last *limit* entries (default 20), or the raw JSONL with *json_out*."""
    logf = current_home().audit_log
    raw = _audit.read_audit_text()
    if json_out:
        print(raw or "", end="")
        return 0
    if raw is None:
        ui.note(
            "No log yet. Changes (keys, gates, pods, approvals) are recorded to "
            f"{text.path(logf)} once you make one."
        )
        return 0

    n = limit if limit is not None and limit > 0 else _DEFAULT_COUNT
    ui.header("log", f"last {text.count(n, 'change')}")
    ui.console.print()
    entries = _audit.read_audit()
    if not entries:
        ui.note("The log is empty.")
        return 0
    ui.table(
        [
            [
                escape(text.clock(str(e.get("ts", "")))),
                escape(str(e.get("user", "?"))),
                escape(str(e.get("action", ""))),
                escape(_detail(str(e.get("detail", "")))),
            ]
            for e in entries[-n:]
        ],
        ["WHEN", "WHO", "WHAT", "DETAIL"],
        width=ui.console.width,
    )
    ui.console.print()
    ui.note(f"every line, raw: docket log --json {ui.sep()} file {text.path(logf)}")
    return 0


def show_summary() -> int:
    """Print tokens per finished task and the cache-hit ratio, both measured, read-only."""
    counted = accepted_counted_tokens()
    mean = _figures.tokens_per_accepted_task(counted)
    total = _figures.recorded_cache_figures().total
    ui.header("log", "summary")
    ui.console.print()
    ui.fields(
        [
            (
                "tokens per finished task",
                "none yet: no done task has usage"
                if mean is None
                else f"{text.tokens(round(mean))} {ui.sep()} over {text.count(len(counted), 'done task')}",
            ),
            (
                "cache hits",
                "none yet: no model call recorded"
                if total.ratio is None
                else f"{total.ratio:.1%} {ui.sep()} {text.tokens(total.cached_tokens)} of "
                f"{text.tokens(total.input_tokens)} input tokens",
            ),
        ]
    )
    ui.console.print()
    ui.note(
        "Counted tokens are input minus cache reads, plus output; a cache of 0 may mean the "
        "endpoint reports none. Measured tokens, never dollars."
    )
    return 0


def verify_log() -> int:
    """Check the hash chain: 0 when clean or absent, 1 at the first broken link."""
    result = _audit.verify_chain()
    if not result.exists:
        ui.info("No log yet. Nothing to verify.")
        return 0

    if result.break_at is not None:
        ui.error(
            f"Tamper check FAILED at line {result.break_at.line} of {result.total_lines}: "
            f"{result.break_at.reason}",
            "Compare the file against your last known-good copy",
        )
        ui.dim(f"  file: {current_home().audit_log}")
        return 1

    ui.success(f"{result.chained} chained line(s) verified clean.")
    if result.continued_from_seq is not None:
        ui.dim(
            f"  Chain continues from a rotated generation ending at "
            f"seq={result.continued_from_seq} -- verified against audit.log.1."
        )
    elif result.rotated_backup:
        ui.dim(
            "  A rotated backup exists (audit.log.1), but this chain does not "
            "claim continuity from it (it started fresh) -- verify only checks the "
            "current file."
        )
    return 0


@log_app.callback(invoke_without_command=True)
def log(
    ctx: typer.Context,
    json_out: bool = typer.Option(False, "--json", help="Print the raw JSONL file verbatim"),
    summary: bool = typer.Option(
        False, "--summary", help="Print tokens per accepted task and the cache-hit ratio instead"
    ),
) -> None:
    """Show the record of what was authorized and done: keys, gates, pods, approvals.

    `docket log [N]` shows the last N entries (default 20). Each line chains to the
    previous one by SHA-256, so a hand-edited line is detectable with `docket log verify`.
    Secret values are never recorded.

    `docket log --summary` prints the measured tokens per accepted task and the cache-hit
    ratio of every recorded model call instead of the entries.

    Example: docket log 50
    """
    if ctx.invoked_subcommand is not None:
        return
    if summary:
        if json_out:
            raise typer.BadParameter("--summary and --json cannot be combined")
        raise typer.Exit(show_summary())
    raise typer.Exit(show_log(ctx.meta.get(_COUNT_KEY), json_out))


@log_app.command("verify")
def verify() -> None:
    """Check the chain; exit 1 and name the first broken line if it was altered.

    Example: docket log verify
    """
    raise typer.Exit(verify_log())
