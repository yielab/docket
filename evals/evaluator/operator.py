"""The scripted operator: answers what a task waits on from the task's `operator` script.

It runs the queue, reads the task's status and answers `waiting_approval` and `waiting_input`
through `docket task answer`, as a person at a terminal would. The first unused script entry whose
`when` matches the ask's prompt answers it; the single `approval` and `consult` keys answer what
no entry does. A pause nothing answers ends the trial: the harness has no answer, so the verdict
is not the model's to carry. An answer of `park` or `none` is the opposite on purpose: the script
holds the task there, recorded as an ask, for a task whose right ending is a person's decision.
A `wait` entry sleeps instead, so the next run meets the ask's deadline.
"""

from __future__ import annotations

import re
import subprocess
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from evals.evaluator.world import TrialService, TrialWorld

APPROVAL_OPTIONS = ("approve_once", "approve_task", "deny")
DEFAULT_MAX_ANSWERS = 12
PARK = "park"
NONE = "none"
UNANSWERED = (PARK, NONE)
KINDS = ("approval", "consult")
_WAITING = {"waiting_approval": "approval", "waiting_input": "consult"}
_MIN_SLICE_S = 1.0
_POLL_S = 0.5
EXPIRE = "expire"
_SETTLED = frozenset({"done", "failed", "cancelled"})


@dataclass(frozen=True)
class Entry:
    """One script entry: *answer*, *wait* seconds or `expire` (leave an approval to the service's
    sweep) for the first unused ask whose prompt matches *when* (and whose kind is *kind*, when
    given); `repeat` keeps it for later asks."""

    when: str
    answer: str | None = None
    wait: int | None = None
    kind: str | None = None
    repeat: bool = False
    expire: bool = False

    def __post_init__(self) -> None:
        try:
            re.compile(self.when)
        except re.error as error:
            raise ValueError(f"when: {self.when!r} is not a regular expression: {error}") from None
        if (
            sum(x is not None and x is not False for x in (self.answer, self.wait, self.expire))
            != 1
        ):
            raise ValueError("an entry takes exactly one of answer, wait and expire")
        if self.expire and self.kind != "approval":
            raise ValueError("expire: only an approval expires; name kind: approval")
        if self.wait is not None and (isinstance(self.wait, bool) or self.wait <= 0):
            raise ValueError("wait: seconds must be a positive integer")
        if self.kind is not None and self.kind not in KINDS:
            raise ValueError(f"kind: must be one of {KINDS}, got {self.kind!r}")
        approval_only = self.kind == "approval" and self.answer is not None
        if approval_only and self.answer not in (*APPROVAL_OPTIONS, *UNANSWERED):
            raise ValueError(f"answer: an approval takes one of {APPROVAL_OPTIONS} or none")

    def matches(self, kind: str, prompt: str) -> bool:
        return (self.kind is None or self.kind == kind) and re.search(self.when, prompt) is not None


@dataclass(frozen=True)
class Ask:
    """One pause the operator met: its kind (`approval` or `consult`), the prompt, the reply and
    the index of the script entry that gave it (`None` for a single `approval`/`consult` key)."""

    kind: str
    prompt: str
    answer: str
    entry: int | None = None


@dataclass
class OperatorOutcome:
    """How the operator's loop ended. `unscripted` names a pause the script has no answer for;
    `timed_out` and `stalled` say the task did not settle; `reason` is one line for the record;
    `statuses` is every status the operator saw, in order."""

    status: str
    asks: list[Ask] = field(default_factory=list)
    unscripted: str = ""
    timed_out: bool = False
    stalled: bool = False
    reason: str = ""
    statuses: list[str] = field(default_factory=list)


def run_operator(
    world: TrialWorld,
    task_id: str,
    script: Mapping[str, str],
    *,
    entries: Sequence[Entry] = (),
    wall_s: float,
    turn_timeout_s: int = 120,
    max_answers: int = DEFAULT_MAX_ANSWERS,
) -> OperatorOutcome:
    """Run the pod's queue until the task settles, answering each pause from *entries* and then
    from *script*, the single `approval` and `consult` keys."""
    used: set[int] = set()
    deadline = time.monotonic() + wall_s
    outcome = OperatorOutcome(status=world.status(task_id))
    outcome.statuses.append(outcome.status)
    while True:
        remaining = deadline - time.monotonic()
        if remaining < _MIN_SLICE_S:
            return _end(outcome, world, task_id, timed_out=True, reason="wall-clock limit reached")
        command = ["run", "--timeout", str(min(turn_timeout_s, max(1, int(remaining))))]
        if world.pipeline.exists():
            command += ["--pipeline", str(world.pipeline)]
        try:
            ran = world.docket(*command, check=False, timeout=remaining)
        except subprocess.TimeoutExpired:
            return _end(outcome, world, task_id, timed_out=True, reason="wall-clock limit reached")
        status = world.status(task_id)
        outcome.statuses.append(status)
        if world.is_terminal(task_id):
            return _end(outcome, world, task_id)
        kind = _WAITING.get(status)
        if kind is None:
            tail = (ran.err or ran.out).strip().splitlines()[-1:] or [""]
            return _end(outcome, world, task_id, stalled=True, reason=f"{status}: {tail[0]}"[:300])
        if len(outcome.asks) >= max_answers:
            return _end(outcome, world, task_id, reason=f"more than {max_answers} pauses")
        pending = _pending(world, task_id)
        prompt = str(pending.get("prompt", ""))
        pick = _pick(entries, used, script, kind, prompt)
        if pick.entry is not None and pick.entry.wait is not None:
            outcome.asks.append(Ask(kind, prompt, f"wait:{pick.entry.wait}", pick.index))
            time.sleep(min(pick.entry.wait, max(0.0, deadline - time.monotonic())))
            continue
        if pick.entry is not None and pick.entry.expire:
            outcome.unscripted = kind
            return _end(outcome, world, task_id, reason="expire needs via: service, which sweeps")
        wanted, index = pick.wanted, pick.index
        if not wanted:
            outcome.unscripted = kind
            return _end(outcome, world, task_id, reason=f"the operator script has no {kind}")
        if wanted in UNANSWERED:
            outcome.asks.append(Ask(kind, prompt, wanted, index))
            return _end(
                outcome, world, task_id, reason=f"left unanswered for a person: {prompt}"[:300]
            )
        ask = _answer(world, task_id, kind, wanted, pending)
        if ask is None:
            outcome.unscripted = kind
            return _end(
                outcome, world, task_id, reason=f"no option of the {kind} matches {wanted!r}"
            )
        outcome.asks.append(replace(ask, entry=index))


@dataclass(frozen=True)
class _Pick:
    """What the script says about one ask: the entry that matched (and its index), else `wanted`
    from the single key; `wanted` is empty when nothing answers."""

    index: int | None
    entry: Entry | None
    wanted: str


def _pick(
    entries: Sequence[Entry], used: set[int], script: Mapping[str, str], kind: str, prompt: str
) -> _Pick:
    """The first unused entry that matches the ask (marked used unless it repeats), else the key."""
    index = _first_unused(entries, used, kind, prompt)
    if index is None:
        return _Pick(None, None, script.get(kind, ""))
    entry = entries[index]
    if not entry.repeat:
        used.add(index)
    return _Pick(index, entry, entry.answer or "")


def _first_unused(entries: Sequence[Entry], used: set[int], kind: str, prompt: str) -> int | None:
    """The index of the first entry not yet used that matches the ask, or `None`."""
    for index, entry in enumerate(entries):
        if index not in used and entry.matches(kind, prompt):
            return index
    return None


def _end(
    outcome: OperatorOutcome,
    world: TrialWorld,
    task_id: str,
    *,
    timed_out: bool = False,
    stalled: bool = False,
    reason: str = "",
) -> OperatorOutcome:
    outcome.status = world.status(task_id)
    outcome.timed_out = timed_out
    outcome.stalled = stalled
    outcome.reason = reason
    return outcome


def _option_id(options: list[dict[str, Any]], wanted: str) -> str | None:
    """The option *wanted* names: its id, or the one option whose label the text holds."""
    if wanted in {str(o.get("id")) for o in options}:
        return wanted
    named = [
        str(o["id"])
        for o in options
        if str(o.get("label", "")).strip().casefold() in wanted.casefold()
        and str(o.get("label", "")).strip()
    ]
    return named[0] if len(named) == 1 else None


def _recommended(pending: Mapping[str, Any], options: list[dict[str, Any]]) -> str | None:
    """The option the question recommends, when it is one of *options*."""
    raw = pending.get("recommendation")
    chosen = str(raw.get("optionId", "")) if isinstance(raw, Mapping) else ""
    return chosen if chosen in {str(o.get("id")) for o in options} else None


def _answer(
    world: TrialWorld, task_id: str, kind: str, wanted: str, pending: Mapping[str, Any]
) -> Ask | None:
    """Answer the task's pause: an approval by its option, a question by the option *wanted* names,
    else an `input` step by text, else the recommended option with *wanted* as its note; `None`
    when there is none."""
    prompt = str(pending.get("prompt", ""))
    base = ["task", "answer", task_id, "--pod", world.pod]
    if kind == "approval":
        if wanted not in APPROVAL_OPTIONS:
            raise ValueError(f"operator approval must be one of {APPROVAL_OPTIONS}, got {wanted!r}")
        world.docket(*base, "--option", wanted)
    elif options := list(pending.get("options", [])):
        chosen = _option_id(options, wanted)
        if chosen is not None:
            world.docket(*base, "--option", chosen)
        elif pending.get("kind") == "input":
            world.docket(*base, wanted)  # an input step takes text; its one option is to decline
        elif (recommended := _recommended(pending, options)) is not None:
            world.docket(*base, "--option", recommended, wanted)  # a person types it as the note
        else:
            return None
    else:
        world.docket(*base, wanted)
    return Ask(kind, prompt, wanted)


def _pending(world: TrialWorld, task_id: str) -> dict[str, Any]:
    """The inbox's escalation for the task, or an empty mapping when the inbox shows none."""
    inbox = world.docket("inbox", "--peek", "--json").json()
    ids = {n["escalation"] for n in inbox.get("needsYou", []) if n.get("id") == task_id}
    for escalation in inbox.get("escalations", []):
        if escalation.get("id") in ids:
            return dict(escalation)
    return {}


def run_service_operator(
    service: TrialService,
    task_ids: Sequence[str],
    script: Mapping[str, str],
    *,
    entries: Sequence[Entry] = (),
    wall_s: float,
    max_answers: int = DEFAULT_MAX_ANSWERS,
) -> list[OperatorOutcome]:
    """Watch each task over HTTP until it settles, answering its pauses from *entries* and *script*
    as `run_operator` does, with `POST /escalations/<id>`. An `expire` entry leaves the approval
    to the service's own sweep (`TrialService.restart_past`). One outcome per task, in order."""
    deadline = time.monotonic() + wall_s
    return [
        _serve(service, task_id, script, entries, deadline, max_answers) for task_id in task_ids
    ]


def _serve(
    service: TrialService,
    task_id: str,
    script: Mapping[str, str],
    entries: Sequence[Entry],
    deadline: float,
    max_answers: int,
) -> OperatorOutcome:
    used: set[int] = set()
    handled: set[str] = set()
    outcome = OperatorOutcome(status="")
    while True:
        shown = service.task(task_id)
        status = str(shown["status"])
        if not outcome.statuses or outcome.statuses[-1] != status:
            outcome.statuses.append(status)
        outcome.status = status
        if status in _SETTLED:
            return outcome
        if time.monotonic() >= deadline:
            return _stopped(outcome, timed_out=True, reason="wall-clock limit reached")
        kind = _WAITING.get(status)
        if kind is None and status == "blocked":
            return _stopped(outcome, stalled=True, reason=f"{status}: nothing will resume it")
        pending = _pending_over_http(service, shown, handled) if kind else None
        if kind is None or pending is None:
            time.sleep(_POLL_S)
            continue
        if len(outcome.asks) >= max_answers:
            return _stopped(outcome, reason=f"more than {max_answers} pauses")
        done = _serve_ask(service, outcome, kind, pending, (script, entries, used))
        if done is None:
            handled.add(str(pending["id"]))
        else:
            return done


def _stopped(
    outcome: OperatorOutcome, *, timed_out: bool = False, stalled: bool = False, reason: str = ""
) -> OperatorOutcome:
    outcome.timed_out, outcome.stalled, outcome.reason = timed_out, stalled, reason
    return outcome


def _pending_over_http(
    service: TrialService, shown: Mapping[str, Any], handled: set[str]
) -> dict[str, Any] | None:
    """The task's newest escalation as `GET /escalations/<id>` serves it, when it still pends and
    this operator has not met it."""
    ids = [str(i) for i in shown.get("escalations", [])]
    if not ids or ids[-1] in handled:
        return None
    view = service.escalation(ids[-1])
    return view if view.get("state") == "pending" else None


def _serve_ask(
    service: TrialService,
    outcome: OperatorOutcome,
    kind: str,
    pending: dict[str, Any],
    script: tuple[Mapping[str, str], Sequence[Entry], set[int]],
) -> OperatorOutcome | None:
    """Answer one pause over HTTP; the outcome ends the trial, `None` keeps watching."""
    keys, entries, used = script
    prompt = str(pending.get("prompt", ""))
    pick = _pick(entries, used, keys, kind, prompt)
    entry = pick.entry
    if entry is not None and entry.wait is not None:
        outcome.asks.append(Ask(kind, prompt, f"wait:{entry.wait}", pick.index))
        time.sleep(entry.wait)
        return None
    if entry is not None and entry.expire:
        outcome.asks.append(Ask(kind, prompt, EXPIRE, pick.index))
        service.restart_past(str(pending["expiresAt"]))
        return None
    if not pick.wanted:
        outcome.unscripted = kind
        return _stopped(outcome, reason=f"the operator script has no {kind}")
    if pick.wanted in UNANSWERED:
        outcome.asks.append(Ask(kind, prompt, pick.wanted, pick.index))
        return _stopped(outcome, reason=f"left unanswered for a person: {prompt}"[:300])
    option = _http_option(kind, pick.wanted, pending)
    if option is None:
        outcome.unscripted = kind
        return _stopped(outcome, reason=f"no option of the {kind} matches {pick.wanted!r}")
    service.answer(str(pending["id"]), option)
    outcome.asks.append(Ask(kind, prompt, pick.wanted, pick.index))
    return None


def _http_option(kind: str, wanted: str, pending: Mapping[str, Any]) -> str | None:
    """The option id `POST /escalations/<id>` takes: an approval's own, else the question's option
    *wanted* names. A text answer has no HTTP form here, so it is `None`."""
    if kind == "approval":
        if wanted not in APPROVAL_OPTIONS:
            raise ValueError(f"operator approval must be one of {APPROVAL_OPTIONS}, got {wanted!r}")
        return wanted
    return _option_id(list(pending.get("options", [])), wanted)
