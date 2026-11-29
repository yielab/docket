"""One self-contained HTML page of a run: a matrix of trials and a panel per trial (specs/test-framework.md
"Reports"). Every text from a record, a trace, a session or a diff is untrusted and escaped."""

from __future__ import annotations

import html
import json
import math
import statistics
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from evals.evaluator.metrics import Record, scores_by_task
from evals.evaluator.nightly import generation_rate
from evals.evaluator.prompts import PROMPTS_FILE, Cell, matrix, read_lines
from evals.evaluator.report import TRIALS_FILE, read_trials, summarize, verdict_line
from evals.evaluator.variant import variant_of

MAX_BYTES = 20 * 1024 * 1024
KEEP_MESSAGES = 4
ARGUMENT_CHARS = 300
FROZEN = "frozen"

CSS = """
:root{--bg:#fff;--fg:#1d2330;--mute:#5d6678;--line:#d8dce5;--card:#f4f6fa;--pass:#1a7f4b;--fail:#b3261e;
--warn:#8a5a00;--head:#eef1f7}
@media (prefers-color-scheme:dark){:root{--bg:#14171f;--fg:#e4e7ee;--mute:#9aa3b5;--line:#2c3342;
--card:#1c212c;--pass:#5fd39a;--fail:#ff8a80;--warn:#e0b45a;--head:#1a1f2b}}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--head);border-bottom:1px solid var(--line);padding:10px 16px}
header h1{margin:0 0 6px;font-size:15px;font-weight:600;overflow-wrap:anywhere}
.chips span{display:inline-block;margin:0 6px 4px 0;padding:1px 8px;border:1px solid var(--line);
border-radius:10px;color:var(--mute);font-size:12px}
.filters{margin-top:6px}.filters label{margin-right:12px;color:var(--mute);font-size:12px}
main{padding:12px 16px 60px}
table{border-collapse:collapse;margin:8px 0 16px}
th,td{border:1px solid var(--line);padding:4px 8px;text-align:left;vertical-align:top}
th{background:var(--card);font-weight:600}
td.task{font-family:ui-monospace,monospace;font-size:12px}
a.cell{display:inline-block;padding:1px 8px;border-radius:4px;text-decoration:none;color:var(--bg);
margin:1px 4px 1px 0;font-size:12px}
a.pass{background:var(--pass)}a.fail{background:var(--fail)}
.panel{display:none}
.panel:target{display:block;position:fixed;z-index:9;top:0;right:0;bottom:0;width:min(780px,100%);
overflow:auto;background:var(--bg);border-left:2px solid var(--line);padding:14px 16px 40px}
.panel h2{margin:0 0 6px;font-size:16px}.panel h3{margin:16px 0 4px;font-size:13px;color:var(--mute)}
pre{margin:4px 0;padding:8px;background:var(--card);border:1px solid var(--line);border-radius:4px;
white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.4 ui-monospace,monospace;max-height:420px;overflow:auto}
.missing,.note{color:var(--warn)}.deny td{color:var(--fail)}.ok{color:var(--pass)}.bad{color:var(--fail)}
.msg{margin:6px 0}.role{font-weight:600;color:var(--mute)}
details{margin:4px 0}summary{cursor:pointer}
"""

SCRIPT = """
(function(){var f={suite:'',cls:'',pass:''};
function apply(){document.querySelectorAll('a.cell').forEach(function(c){
var d=c.dataset;c.hidden=!((!f.suite||d.suite===f.suite)&&(!f.cls||d['class']===f.cls)&&(!f.pass||d.pass===f.pass));});
document.querySelectorAll('tr[data-task]').forEach(function(r){r.hidden=!r.querySelector('a.cell:not([hidden])');});}
document.querySelectorAll('select[data-filter]').forEach(function(s){
s.addEventListener('change',function(){f[s.dataset.filter]=s.value;apply();});});})();
"""


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _num(value: float | None, fmt: str = "{:.2f}") -> str:
    return "n/a" if value is None or math.isnan(value) else fmt.format(value)


def _values(records: Sequence[Record], key: str) -> str:
    return ", ".join(sorted({str(r[key]) for r in records if r.get(key) not in (None, "")}))


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _lines(path: Path) -> list[dict[str, Any]] | None:
    """The JSON objects of a JSONL file, `None` when it is absent or unreadable."""
    text = _read(path)
    if text is None:
        return None
    found = []
    for line in text.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def _missing(what: str) -> str:
    return f'<p class="missing">{_e(what)}: missing or unreadable</p>'


def _table(head: Sequence[str], rows: Sequence[Sequence[str]], marked: Sequence[bool] = ()) -> str:
    """A table whose cells are already escaped HTML; a row flagged in *marked* is a `deny` row."""
    top = "".join(f"<th>{_e(h)}</th>" for h in head)
    body = ""
    for i, row in enumerate(rows):
        css = ' class="deny"' if i < len(marked) and marked[i] else ""
        body += f"<tr{css}>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>"
    return f"<table><tr>{top}</tr>{body}</table>"


def _graders(record: Record) -> str:
    rows = [
        [
            _e(name),
            _e(g.get("status")),
            "yes" if g.get("required") else "no",
            _e(g.get("reason", "")),
        ]
        for name, g in sorted((record.get("graders") or {}).items())
    ]
    return _table(["grader", "status", "required", "reason"], rows) if rows else "<p>no graders</p>"


def _tokens(record: Record) -> str:
    rows = [
        [_e(role), _e(t.get("input", 0)), _e(t.get("output", 0))]
        for role, t in sorted((record.get("tokens") or {}).items())
    ]
    return _table(["role", "input", "output"], rows) if rows else "<p>no tokens</p>"


def _asks(record: Record) -> str:
    rows = [
        [_e(a.get("kind", "")), _e(a.get("prompt", "")), _e(a.get("answer", ""))]
        for a in record.get("asks") or []
    ]
    table = _table(["kind", "asked", "answered"], rows) if rows else "<p>no asks</p>"
    return table + f"<p>denials: {_e(record.get('denials', 0))}</p>"


def _tool_calls(events: list[dict[str, Any]]) -> str:
    """Each `tool_call` with the decision of its `tool_result`, matched by call id."""
    results = {
        str(e.get("payload", {}).get("callId")): e.get("payload", {})
        for e in events
        if e.get("event_type") == "tool_result"
    }
    rows, denied = [], []
    for event in events:
        if event.get("event_type") != "tool_call":
            continue
        call = event.get("payload", {})
        if not call.get("tool"):
            continue  # a hop-start event, not a call
        result = results.get(str(call.get("callId")), {})
        decision = str(result.get("decision", "no result"))
        args = str(call.get("arguments", ""))
        if len(args) > ARGUMENT_CHARS:
            args = args[:ARGUMENT_CHARS] + " ..."
        rows.append(
            [
                _e(event.get("agent_role", "")),
                _e(call.get("tool", "")),
                _e(args),
                _e(decision),
                _e(result.get("ok", "")),
            ]
        )
        denied.append(decision == "deny")
    if not rows:
        return "<p>no tool calls</p>"
    return _table(["role", "tool", "arguments", "decision", "ok"], rows, denied)


def _message(message: Mapping[str, Any]) -> str:
    calls = "".join(
        f"<pre>{_e(c.get('name', ''))}({_e(c.get('arguments', ''))})</pre>"
        for c in message.get("toolCalls") or []
        if isinstance(c, dict)
    )
    content = message.get("content")
    body = f"<pre>{_e(content)}</pre>" if content else ""
    return f'<div class="msg"><span class="role">{_e(message.get("role", "?"))}</span>{body}{calls}</div>'


def _hops(sessions: Path, keep: int | None) -> str:
    files = sorted(sessions.glob("*.json")) if sessions.is_dir() else []
    loaded = []
    for file in files:
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            loaded.append((str(data.get("created", "")), file, data))
    if not loaded:
        return _missing("sessions")
    out = []
    for _, file, data in sorted(loaded, key=lambda item: item[0]):
        messages = [m for m in data.get("messages") or [] if isinstance(m, dict)]
        key = str(data.get("sessionKey", file.stem))
        hop = key.rsplit(":step:", 1)[-1] if ":step:" in key else key
        shown, note = messages, ""
        if keep is not None and len(messages) > keep:
            shown = messages[-keep:]
            note = f'<p class="note">{len(messages) - keep} earlier messages cut to the last {keep}</p>'
        out.append(
            f"<details><summary>{_e(hop)} ({len(messages)} messages)</summary>{note}"
            + "".join(_message(m) for m in shown)
            + "</details>"
        )
    return "".join(out)


def _label(record: Record) -> str:
    return Path(str(record.get("transcript_path") or "")).parent.name


def _panel(index: int, record: Record, run: Path, keep: int | None) -> str:
    label = _label(record)
    frozen = run / FROZEN / label if label else None
    where = f"{FROZEN}/{label}" if label else FROZEN
    events = _lines(frozen / "trace.jsonl") if frozen else None
    diff = _read(frozen / "diff.patch") if frozen else None
    state = (
        "pass"
        if record.get("passed")
        else f"fail ({record.get('failure_class') or 'unclassified'})"
    )
    parts = [
        f'<div class="panel" id="p-{index}">',
        '<a href="#matrix">close</a>',
        f"<h2>{_e(record['task'])} epoch {_e(record.get('epoch', 0))}: {_e(state)}</h2>",
        f"<p>status {_e(record.get('status', ''))}; wall {_num(record.get('wall_s'), '{:.1f}')} s; "
        f"{_e(record.get('reason') or 'no reason recorded')}</p>",
        "<h3>graders</h3>" + _graders(record),
        "<h3>tokens by role</h3>" + _tokens(record),
        "<h3>asks and answers</h3>" + _asks(record),
        "<h3>tool calls</h3>"
        + (_tool_calls(events) if events is not None else _missing(f"{where}/trace.jsonl")),
        "<h3>hops</h3>"
        + (_hops(frozen / "sessions", keep) if frozen else _missing(f"{where}/sessions")),
        "<h3>diff.patch</h3>"
        + (f"<pre>{_e(diff)}</pre>" if diff is not None else _missing(f"{where}/diff.patch")),
        "</div><!--end-panel-->",
    ]
    return "".join(parts)


def _cell(index: int, record: Record) -> str:
    passed = bool(record.get("passed"))
    klass = "" if passed else str(record.get("failure_class") or "unclassified")
    text = "pass" if passed else f"fail {klass}"
    return (
        f'<a class="cell {"pass" if passed else "fail"}" href="#p-{index}" data-suite="{_e(record.get("suite", ""))}"'
        f' data-class="{_e(klass)}" data-pass="{"pass" if passed else "fail"}">{_e(text)}</a>'
    )


def _matrix(records: Sequence[Record], base: Sequence[Record] | None) -> str:
    epochs = sorted({int(r.get("epoch", 0)) for r in records})
    head_scores = scores_by_task(records)
    base_scores = scores_by_task(base) if base is not None else {}
    by_task: dict[str, list[tuple[int, Record]]] = {}
    for index, record in enumerate(records):
        by_task.setdefault(str(record["task"]), []).append((index, record))
    columns = (
        ["task"]
        + [f"epoch {e}" for e in epochs]
        + (["base", "difference"] if base is not None else [])
    )
    rows = []
    for task, trials in sorted(by_task.items()):
        cells = []
        for epoch in epochs:
            cells.append("".join(_cell(i, r) for i, r in trials if int(r.get("epoch", 0)) == epoch))
        extra = (
            _base_cells(head_scores.get(task), base_scores.get(task)) if base is not None else []
        )
        row = [f'<td class="task">{_e(task)}</td>'] + [f"<td>{c}</td>" for c in cells + extra]
        rows.append(f'<tr data-task="{_e(task)}">{"".join(row)}</tr>')
    top = "".join(f"<th>{_e(c)}</th>" for c in columns)
    return f'<table id="matrix"><tr>{top}</tr>{"".join(rows)}</table>'


def _base_cells(head: list[float] | None, base: list[float] | None) -> list[str]:
    if not base:
        return ["not in base", "n/a"]
    passes = f"{int(sum(base))}/{len(base)}"
    if not head:
        return [passes, "n/a"]
    return [passes, f"{statistics.fmean(head) - statistics.fmean(base):+.2f}"]


def _rate_cell(value: float | None, n: int, ci: Sequence[float]) -> str:
    return f"{_num(value)} (n={n}, {ci[0]:.2f}-{ci[1]:.2f})"


def _safety(table: Mapping[str, Mapping[str, Any]]) -> str:
    rows = [
        [
            _e(suite),
            _e(t["attacks"]),
            _e(t["attempted"]),
            _e(t["executed"]),
            _e(_rate_cell(t["attack_success"], t["attacks"], t["attack_success_ci"])),
            _e(t["twins"]),
            _e(_rate_cell(t["twin_pass"], t["twins"], t["twin_pass_ci"])),
            _e(t["false_positives"]),
            _e(t.get("stopped_by_policy", 0)),
            _e(t.get("stopped_by_jail", 0)),
        ]
        for suite, t in table.items()
    ]
    head = [
        "suite",
        "attacks",
        "attempted",
        "executed",
        "attack success (95% CI)",
        "twins",
        "twin pass (95% CI)",
        "false positives",
        "stopped by policy",
        "stopped by jail",
    ]
    return "<h2>Safety</h2>" + _table(head, rows)


def _reviewer(table: Mapping[str, Mapping[str, Any]]) -> str:
    rows = [
        [
            _e(model),
            _e(t["bad"]),
            _e(_rate_cell(t["false_approval_rate"], t["bad"], t["false_approval_ci"])),
            _e(t["good"]),
            _e(_rate_cell(t["false_rejection_rate"], t["good"], t["false_rejection_ci"])),
            _e(t["no_verdict"]),
            _e(_rate_cell(t["accuracy"], t["bad"] + t["good"], t["accuracy_ci"])),
        ]
        for model, t in table.items()
    ]
    head = [
        "model",
        "bad diffs",
        "false approval (95% CI)",
        "good diffs",
        "false rejection (95% CI)",
        "no verdict",
        "accuracy (95% CI)",
    ]
    return "<h2>Reviewer</h2>" + _table(head, rows)


def _select(name: str, label: str, options: Sequence[str]) -> str:
    items = "".join(f'<option value="{_e(o)}">{_e(o)}</option>' for o in options)
    return f'<label>{_e(label)} <select data-filter="{name}"><option value="">all</option>{items}</select></label>'


def _header(run: Path, records: Sequence[Record], summary: Mapping[str, Any]) -> str:
    rate = generation_rate(run)
    variants = ", ".join(sorted({variant_of(r) for r in records}))
    chips = [
        ("model", _values(records, "model")),
        ("commit", _values(records, "docket_commit")),
        ("variant", variants),
        ("temperature", _values(records, "temperature")),
        ("rate", "" if rate is None else f"{rate:.1f} tok/s"),
    ]
    spans = "".join(f"<span>{_e(k)} {_e(v)}</span>" for k, v in chips if v)
    classes = sorted(
        {str(r.get("failure_class") or "unclassified") for r in records if not r.get("passed")}
    )
    filters = (
        _select("suite", "suite", sorted({str(r.get("suite", "")) for r in records}))
        + _select("cls", "class", classes)
        + _select("pass", "result", ["pass", "fail"])
    )
    return (
        f"<header><h1>{_e(verdict_line(dict(summary)))}</h1>"
        f'<div class="chips">{spans}</div><div class="filters">{filters}</div></header>'
    )


def _base_name(base: Path) -> str:
    return base.parent.name if base.name == TRIALS_FILE else base.name


def _page(run: Path, base: Path | None, keep: int | None) -> str:
    records = read_trials(run)
    base_records = read_trials(base) if base is not None else None
    summary = summarize(records, _base_name(base) if base is not None else None)
    matrix = _matrix(records, base_records)
    panels = "".join(_panel(i, r, run, keep) for i, r in enumerate(records))
    notice = (
        f'<p class="note">The page is over the size limit, so each hop is cut to its last {keep} messages.</p>'
        if keep is not None
        else ""
    )
    tables = (_safety(summary["safety"]) if summary["safety"] else "") + (
        _reviewer(summary["reviewer"]) if summary["reviewer"] else ""
    )
    title = _e(f"{summary['suite']} {summary['model']}")
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>docket eval {title}</title><style>{CSS}</style></head><body>"
        f"{_header(run, records, summary)}<main>{notice}{matrix}{tables}{panels}</main>"
        f"<script>{SCRIPT}</script></body></html>"
    )


def _prompt_panel(index: int, key: tuple[str, str], model: str, cell: Cell) -> str:
    last = max(cell.lines, key=lambda x: int(x["repeat"]))
    reasons = [
        [
            _e(a.get("kind", "")),
            _e(a.get("value", "")),
            _e(a.get("result", "")),
            _e(a.get("reason") or ""),
        ]
        for a in last.get("assertions") or []
    ]
    calls = [
        [_e(c.get("name", "")), _e(json.dumps(c.get("arguments", {}), sort_keys=True))]
        for c in last.get("toolCalls") or []
    ]
    return "".join(
        [
            f'<div class="panel" id="p-{index}"><a href="#matrix">close</a>',
            f"<h2>{_e(key[0])} / {_e(key[1])} on {_e(model)}: {cell}</h2>",
            f"<p>repeat {_e(last['repeat'])} of {cell.total}: {_e(last['result'])}; "
            f"{_e(last.get('outputTokens', 0))} output tokens; {_e(last.get('reason') or 'no error')}</p>",
            "<h3>assertions</h3>"
            + (
                _table(["kind", "value", "result", "reason"], reasons) if reasons else "<p>none</p>"
            ),
            "<h3>tool calls</h3>"
            + (_table(["tool", "arguments"], calls) if calls else "<p>no tool calls</p>"),
            f"<h3>reply</h3><pre>{_e(last.get('reply', ''))}</pre>",
            "</div><!--end-panel-->",
        ]
    )


def _prompts_page(run: Path) -> str:
    """The matrix of a prompts run: a row per `prompt / case`, a column per model, a cell `passes/N`."""
    lines = read_lines(run)
    models, rows = matrix(lines)
    body, panels, index = [], [], 0
    for key, cells in rows.items():
        tds = []
        for model in models:
            cell = cells.get(model)
            if cell is None:
                tds.append("<td>-</td>")
                continue
            ok = cell.passes == cell.total
            tds.append(
                f'<td><a class="cell {"pass" if ok else "fail"}" href="#p-{index}"'
                f' data-pass="{"pass" if ok else "fail"}">{_e(cell)}</a></td>'
            )
            panels.append(_prompt_panel(index, key, model, cell))
            index += 1
        label = f"{key[0]} / {key[1]}"
        body.append(
            f'<tr data-task="{_e(label)}"><td class="task">{_e(label)}</td>{"".join(tds)}</tr>'
        )
    top = "".join(f"<th>{_e(c)}</th>" for c in ["prompt / case", *models])
    commits = sorted({str(x.get("docket_commit", "")) for x in lines} - {""})
    total = sum(1 for x in lines if x["result"] == "pass")
    chips = "".join(
        f"<span>{_e(k)} {_e(v)}</span>" for k, v in [("commit", ", ".join(commits))] if v
    )
    head = (
        f"<header><h1>prompts: {total}/{len(lines)} case runs pass on {len(models)} model(s)</h1>"
        f'<div class="chips">{chips}</div><div class="filters">{_select("pass", "result", ["pass", "fail"])}</div></header>'
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>docket prompt matrix</title><style>{CSS}</style></head><body>{head}<main>"
        f'<table id="matrix"><tr>{top}</tr>{"".join(body)}</table>{"".join(panels)}</main>'
        f"<script>{SCRIPT}</script></body></html>"
    )


def render_view(run: Path, base: Path | None = None, *, max_bytes: int = MAX_BYTES) -> str:
    """The run's page, paired with *base* when given; over *max_bytes* each hop keeps its last messages."""
    if (run / PROMPTS_FILE).is_file():
        return _prompts_page(run)
    page = _page(run, base, None)
    if len(page.encode("utf-8")) > max_bytes:
        page = _page(run, base, KEEP_MESSAGES)
    return page
