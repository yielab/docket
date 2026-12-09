# Session History Specification

**Version**: 1.25.0
**Status**: Implemented and live. The agent loop loads, compacts and appends this durable history
on the production `DocketDriver` path; every pod-dispatch step has its own history key.
**Last Updated**: 2026-12-09

## Purpose

Docket owns the durable state that survives between and inside agent turns: the `HEARTBEAT.md`
task ledger, conversation registry, memory logs, hash-chained audit log, per-hop traces, and the
turn history replayed on each model call (see `workspace-structure.spec.md`, `audit.spec.md`).
This specification defines the bounded turn-history store (the session store).

## Scope

This specification covers:

- The on-disk storage layout for one session's turn history, keyed by an opaque docket session
  coordinate. Interactive/scoped turns use `agent:<id>:<project>`; pod-dispatch turns use the
  step-scoped coordinate defined by `pod-dispatch.spec.md`.
- Lossless round-trip serialisation of a chat message and its tool calls
- The atomic tool-call/tool-result unit that compaction must never split, and the fail-closed
  contract when the summarisation call itself fails
- How a session's compaction budget is resolved, and the distinction between a *measured* token
  count (real, from the completion endpoint) and an *estimated* one (the existing bytes/divisor
  approximation)

This specification does NOT cover:

- The rest of the turn loop; this spec covers only the compactor boundary it consumes, while
  `agent-loop.spec.md` owns trigger ordering, the live summarizer adapter, usage accounting, and
  tracing
- The chat-completion wire protocol or the gated tool registry; this spec only depends on the
  `ChatMessage`/`ToolCall`/`TokenUsage` shapes they define
- The hop-to-hop context compiler used by the pod-dispatch pipeline (`compile_artifact`,
  `HandoffArtifact.DROP_ORDER`, see `pod-dispatch.spec.md`'s "Bounded hop prompts"); session
  compaction reuses its token-estimation primitive (`estimate_tokens`) but has its own compaction
  strategy, documented below, because a list of chat messages is not a `HandoffArtifact`; the
  role's carryover `token_budget` (`budget_for_role`) sizes a hop's handoff and nothing here
- Pod memory, a separate store with its own rules (`workspace-structure.spec.md` "Pod memory").
  Compaction follows the fail-closed call pattern of decision D-18

## Requirements

### Storage layout and isolation

1. Turn history **MUST** be persisted durably by the exact opaque session key supplied by the
   caller, so it survives a process restart. the store **MUST NOT** parse, normalize, or
   collapse interactive and pod-dispatch key formats.
2. Each session's history **MUST** be stored under its own subdirectory, so that reading,
   appending to, or compacting one session's history **MUST NOT** be able to corrupt, or block
   on, another session's history.
3. A session key **MUST** map to its storage location via a deterministic, collision-free
   encoding, so that no two distinct session keys can ever resolve to the same file.
4. An unknown session key, or a record that cannot be read, **MUST** load as an empty history
   rather than an error.
5. The store **MUST NOT** delete, rename, or migrate a session directory on its own; a session is
   addressed only by its exact key, through `load_session`/`load_messages`. Two callers outside it
   delete: a pod's removal (`purge_pod_history`) and the retention purge of a finished task's
   sessions (`trace-store.spec.md` requirement 17a), which lists the keys (`session_keys`) and
   deletes the ones it attributes to a task, by exact key (`delete_session`); the store itself
   parses no key. A session whose key is not a pod-dispatch step key
   (`agent:<member>:<project>:task:<task>:step:<step>`, `kernel/ids.py`) belongs to no task and is
   never purged by age.

### Message round-trip

6. Appending messages to a session and reading them back **MUST** reproduce every message field
   exactly, except `cache_boundary` (requirement 29), which belongs to a request and is never
   stored, including a tool-call-carrying message's `tool_calls` (each call's `id`/`name`/
   `arguments`), and a tool-result message's `tool_call_id` and `name`.
7. Measured token usage (real per-call counts reported by the completion endpoint) **MAY** be
   recorded alongside a session's history and **MUST** accumulate additively across appends (input,
   output, cached and cache-write tokens, plus a `turns` count of the appends that carried usage).
   The same delta **MUST** also be added to a per-day bucket, `usageByDay["YYYY-MM-DD"]`, keyed by
   the UTC day of the append, so the buckets sum to the total for every session written after the
   field existed. A record without `usageByDay` reads as `{}`: a session written before it counts
   toward the total only, never toward a day.
8. Appending to the same session key concurrently **MUST NOT** be able to silently drop either
   append's messages.
9a. The turns of a conversation task (`pod-dispatch.spec.md` "A conversation task") share the key of
   its one step, so each turn's request carries the user and assistant messages of the turns before
   it.

### Compaction and atomicity

9. An assistant message carrying one or more tool calls, together with every tool-role message
   answering one of those calls, **MUST** be treated as one atomic unit that compaction never
   splits.
10. Compaction **MUST NOT** produce a resulting history containing an orphaned tool result (a
   tool-role message answering no preceding call in that same history) or an orphaned tool call
   (a call with no later answering tool-role message) — including the boundary case where a
   naive size-based cut would otherwise land in the middle of one atomic unit.
11. When a session's estimated size exceeds its budget, compaction **MUST** replace the oldest
    atomic units with a single summary message rather than truncating or deleting them outright.
    The summary message is stored with role `user` and its content begins `[compacted summary of `,
    so every wire carries it in chronology (the Anthropic wire lifts each `system` message into the
    `system` parameter, out of order, and puts the cache breakpoint on it). A session written
    before this requirement, whose summary is a `system` message, is read as it is: that message is
    one more body unit, summarized like any other message and never re-labelled.
12. Whole-session compaction **MUST** always retain at least the single most-recent atomic unit,
    even if that unit alone exceeds the configured budget. A caller selecting a bounded message
    range **MAY** explicitly allow every unit in that range to be summarized only when at least one
    unselected message remains as the verbatim conversational anchor.
13. Compaction **MUST** always retain any leading system-role messages verbatim. The summary
    message is not one of them: it is a `user` message and is never part of the retained head.

### Budgeting honesty

14. A session is compacted for one reason: a task request did not fit the receiving model's
    window (`agent-loop.spec.md` requirements 32 and 47). Nothing compacts it at the start of a
    turn and no profile, role or setting sizes its history. `compact_session` takes its two
    budgets from its caller, never from a role: `budget_tokens`, the size the range is planned to
    (`0` on a range: the whole range, requirement 28), and `summary_input_budget_tokens`, the most
    one summarizer prompt may estimate to, counted by `summary_estimate`; the live caller
    (`TurnCompaction.run_compaction`) passes the registered window less the output reserve and the
    cost of the request that carries the prompt (the same estimate, calibration included, as the
    fit preflight of that request), so a summarizer request is bounded like any other request to
    that model and never refused by its own preflight. Without `summary_estimate` a prompt is
    counted by its text (`estimate_tokens`).
15. Token counts used to decide whether to compact **MUST** be computed via the existing
    bytes/divisor approximation and **MUST NOT** be described as an exact count.
16. Measured usage (real counts from the completion endpoint) and estimated size (the
    bytes/divisor approximation) **MUST** be recorded and named distinctly in code and in any
    user-facing text, and **MUST NOT** be combined into one number or used interchangeably.

### Fail-closed summarisation

17. `compact_session`'s injected summarizer **MUST** have the five-argument driver-shaped port
    (`SessionSummaryRunner`). The live adapter that satisfies it is specified by
    `agent-loop.spec.md` requirement 33. The summarizer's prompt is a document, not a string in
    code: `compact_session` **MUST** take its text and sha256 from its caller (`prompt_text`,
    `prompt_sha256`), and the live caller (`TurnCompaction.run_compaction`) asks the
    `RoleComposer` port, whose adapter resolves the shipped `compaction/history` prompt through
    the four scopes (`config-format.spec.md`, "The `prompt` kind"), so a repository, pod or
    operator overrides it like any prompt. The text **MUST** use the input `${turns}`
    (the rendered units) and **MAY** use `${label}` and `${task}`, the user messages the range
    leaves in place (the task the session serves, which the summary does not repeat, cut to 2,000
    characters; `(not recorded)` when there is none), so the summarizer knows which values to
    keep; a text that does not use `${turns}` is refused before any summarizer call, with
    `ok=False` and `failure_kind="invalid_output"`. The result **MUST** report the hash in
    `prompt_sha256` for a call that ran summarisation rounds (`""` otherwise). The shipped body
    names the summary as the only memory the next request has of the turns and asks for six
    sections in order (objective and current state; decisions and why; files touched; commands
    run and their result; errors seen and whether resolved; open items and the next step), each
    one line when empty.
18. If the summarisation call fails, or replies with nothing usable, compaction **MUST** leave
    the session's stored history completely unchanged and report failure — mirroring the
    fail-closed call pattern decision D-18 set for docket's self-originated model calls.
19. Compaction **MUST NOT** ever persist a candidate result that would contain an orphaned tool
    call or tool result, even if that would require refusing to persist an otherwise-valid
    summarisation.
20. The summarizer session key **MUST** be distinct from the target session key (default
    `<session_key>:compaction`); a call whose summarizer key equals the target key fails without
    calling the summarizer. The distinct key keeps a summarizer from writing its prompts into the
    history it replaces (`agent-loop.spec.md` requirement 34 for the live adapter).
21. `compact_session` **MUST** reject nested compaction before acquiring a session lock or calling
    another summarizer. This re-entry guard is independent of session key, so changing keys cannot
    turn recursive summarization into infinite regress.
22. Every result **MUST** report before/after message counts and before/after *estimated* tokens.
    Failure reports identical before/after values; no-op reports the unchanged values; success
    reports the persisted candidate. These fields **MUST NOT** be presented as measured usage.
23. The complete summarizer prompt for each compaction round (the resolved prompt document with
    `${label}`, `${task}` and `${turns}` substituted, so the document's own length counts)
    **MUST** fit the caller's `summary_input_budget_tokens` (requirement 14); no role or profile
    budget stands behind it.
24. When all units selected by the compaction plan do not fit one summary prompt, compaction
    **MUST** summarize the largest fitting oldest prefix, preserve every remaining unit, and repeat
    hierarchically until every selected raw old unit has been folded into bounded summaries. No
    intermediate candidate may be written. A batch **MUST** contain at least one raw unit (one not
    produced by compaction): a compaction summary **MUST NOT** be summarized alone, because a
    summary of a summary cannot shrink. When the next raw unit does not fit the input budget, its
    summary prompt **MUST** be built from a projection of that unit: each `tool` result is cut to
    its share of the input budget and followed by the visible marker `[... <n> characters of this
    tool result not shown to the summarizer ...]`. The projection is the prompt only; nothing
    stored changes and the whole original unit is replaced by its summary. A degenerate target
    smaller than the irreducible summary marker plus the mandatory newest unit **MAY** finish above
    target rather than repeatedly re-summarizing the same summary without new information.
25. The summary message produced by compaction **MAY** be summarized again in a later round. Any
    real leading system message **MUST** remain byte-identical.
26. Every round **MUST** reduce the candidate's estimated size and the operation **MUST** have a
    deterministic round cap. Failure to make progress, exceeding the cap, or finding one atomic
    unit whose projected summary prompt (requirement 24) still cannot fit **MUST** fail closed
    without writing. The result **MUST** name that case in the typed field `refused_by_guard`,
    which is false for every other failure (a summarizer error, an empty, truncated or
    tool-requesting reply, an orphaned tool call or result, an invalid range). When the reason is
    the atomic unit that cannot fit a prompt, the typed field `unit_too_large` is also true (and
    false otherwise), so a caller can try a smaller range.
27. `groups_summarized` **MUST** count every atomic group processed across all rounds. The result
    **MUST** also report the number of summary rounds and the largest estimated summary-prompt size,
    named explicitly as estimates.
28. An optional half-open compaction range **MUST** preserve every message outside that range
    byte-for-byte and **MUST** reject a boundary that splits an assistant/tool-result atomic unit.
    Range indexes apply to the record loaded under the session lock. This mode exists for the live
    request-fit caller to compact prior history separately from completed same-turn tool units while
    retaining the current user task verbatim; it **MUST NOT** introduce an in-memory-only history
    that differs from the durable record sent after reload. On a range, `budget_tokens=0` with
    `keep_latest_unit=False` means "summarize the range whole": every atomic unit of the range is
    summarized, and only the messages outside it stay verbatim.
28a. A compaction that replaces messages **MUST** leave a record. Inside the same locked mutation
    that writes `session.json`, before the new history is returned, `compact_session` writes
    `<session dir>/compactions/<seq>.json` with `platform/store.py::write_json`, where `seq` is the
    count of existing records plus one. The record is
    `{sessionKey, at, range: [start, end], replaced: [messages], summary, promptSha256}`: `range` is
    the half-open span of the replaced messages in the history before the call, `replaced` those
    messages in the stored message form (so `[*replaced, *kept]` reproduces the history before the
    call when the kept messages stay in place), `summary` the stored text of the summary message,
    `promptSha256` the hash of requirement 17. The directory is created 0700 and the file is 0600,
    like `session.json`. A call that writes no history (no-op or any failure) writes no record, and
    a record that cannot be written fails the compaction with the history unchanged. The result
    **MUST** carry `record` (the path relative to the session directory, `""` when none) and
    `summarized_range` (`(start, end)`, `None` when none). Records are state, not trace, and are
    never read back or pruned by docket; they go with the session directory.

### Request projection

29. `condense_history(messages, keep=HISTORY_KEEP_FULL_RESULTS, budget=HISTORY_FULL_RESULTS_CHARS)`
    **MUST** be a pure function: the
    same messages always yield the same bytes, the input list and its messages are never changed,
    and nothing is read from or written to disk. It is applied to the request only; the stored
    history keeps every byte, and the agent loop's request builder is its one live caller. When it
    condensed at least one result, it **MUST** set `ChatMessage.cache_boundary` (default `False`)
    on a copy of the last `tool` message older than the cut, the last message of the condensed
    range, and on no other; with nothing condensed it sets it on none. The model wires place a
    cache breakpoint on that message (`model-profiles.spec.md` requirements 8 and 10), so the
    prefix up to the cut stays cached while the cut stands.
30. A `tool` message is *answered* once an assistant message follows it; the results after the last
    assistant message belong to the round the model has not read yet. An unanswered result
    **MUST NEVER** be condensed, however large the round (a round of parallel fetches keeps every
    result whole); it still counts as a whole result in the arithmetic below, so older answered
    results make room for it. The last `keep` (at least 1) `tool` messages stay whole;
    older ones stay whole too,
    newest first, while the characters of all whole results fit in `budget` (6,000 by default, one
    `read` window). The live request passes `window_results_budget(room_tokens)`, which is
    `max(6000, room_tokens x bytes-per-token)`, where `room_tokens` is what the receiving model's
    window leaves for results: the registered context window, less the output reserve, less the
    estimate of the system prompt, the tool specs and every non-`tool` message of the history. A
    result is therefore condensed because the request would not fit the window, never to save
    tokens: on a 1,000,000-token window a research turn of fetched pages condenses nothing and
    every message before the newest assistant/tool pair is byte-identical on every request, while
    a 32,768-token window condenses after a few results. The history share of a model profile
    (`model-profiles.spec.md` "Model profiles" 2) does not drive this budget. The cut is a
    function of the messages and the room alone and moves in batches: walking the results oldest
    to newest, once the characters of all whole results exceed `budget`, the cut moves so the
    whole results fit in the low-water mark (half of `budget`; the last `keep` stay whole
    regardless) and does not move again until
    the whole results exceed `budget` once more. A turn whose context window is unknown
    (`LoopConfig.context_window_tokens` and the backend's are both `None`) projects with the
    default `budget`. Every result older than the cut **MUST** have its
    `content` replaced by `[<tool> <target>: N lines, M characters. You read this earlier in this
    session; its text is no longer in this view. Call <tool> again only for text you still need.]`,
    built from the matching call, unless the notice is not shorter than the content. The notice
    speaks for the history, never for the tool: it **MUST** say that the model read the result and
    that the text is not in this view, and **MUST NOT** use the word "omitted" or any wording a
    model could take as the tool refusing a repeated call. `<target>` is the call's first non-empty
    argument among `path`, `file_path`, `command`, `pattern`, `url`, `query`, cut to its first line
    and 80 characters (ending `...`), and is omitted when the call has none. Each message keeps
    its role, `tool_call_id` and `name`. A result whose output (inside its
    untrusted frame, `agent-loop.spec.md` requirement 117) begins
    `ERROR:`, `REFUSED [` or `AWAITING APPROVAL:` stays whole up to 400 characters of output and is
    otherwise cut to its first 400 with a count of the rest, the frame kept around it. User and system messages are never
    changed. A result that carries an artifact line (`agent-loop.spec.md` requirement 91) has its
    notice read `[<tool> <target>: N lines, M characters. You read this earlier in this session;
    its text is no longer in this view; the full output is in <path>: read it with read(path,
    offset, limit)]` in place of the invitation to call the tool again, because a second call may
    return something else; a cut error result keeps the path on a final `[full output: <path>]` line.
31. For a call whose result was condensed, the string arguments `content` (`write`),
    `new_string` and `old_string` (`edit`) **MUST** be replaced by `[wrote <path>: N characters]`
    (`[replaced <path>: N characters]` for `old_string`; without a `path` argument,
    `[wrote: N characters]`) when that is shorter; the other keys and the call id are kept and the
    arguments remain a JSON object. Arguments that do not parse as a JSON object are left as they
    are. Between consecutive requests, every message before the newest assistant/tool pair is
    byte-identical, except when a batch boundary of requirement 30 is crossed; the prefix a
    provider caches therefore survives the calls between two boundaries.
32. A result shorter than `HISTORY_SMALL_RESULT_CHARS` (1,500 characters) **MUST NOT** be
    condensed while a longer result of the same history is whole: the cut of requirement 30 is
    applied, and then each short result before it stays whole when the longest whole result is
    longer than it. One large `grep` therefore never evicts the short `read` run beside it.

## Interface Contracts

### Public API (the session store)

```python
# storage models
class StoredToolCall(BaseModel): ...          # id, name, arguments
class StoredMessage(BaseModel): ...           # role, content, tool_calls, tool_call_id, name (no cache_boundary)
class MeasuredUsage(BaseModel): ...           # inputTokens, outputTokens, cachedTokens, cacheWriteTokens, turns
class SessionRecord(BaseModel): ...           # sessionKey, created, updated, messages, usage, usageByDay

# pure compaction planning
def group_atomic_units(messages: Sequence[ChatMessage]) -> list[list[ChatMessage]]: ...

# request projection (pure; requirements 29-32)
HISTORY_KEEP_FULL_RESULTS = 2
HISTORY_FULL_RESULTS_CHARS = 6_000
HISTORY_SMALL_RESULT_CHARS = 1_500
def window_results_budget(room_tokens: int) -> int: ...
def condense_history(
    messages: Sequence[ChatMessage], keep: int = HISTORY_KEEP_FULL_RESULTS,
    budget: int = HISTORY_FULL_RESULTS_CHARS,
) -> list[ChatMessage]: ...
def find_orphaned_tool_messages(messages: Sequence[ChatMessage]) -> list[int]: ...
def find_unanswered_tool_calls(messages: Sequence[ChatMessage]) -> list[str]: ...

class CompactionPlan:                          # keep_head, to_summarize, keep_tail, .needed
    ...

def plan_compaction(
    messages: Sequence[ChatMessage], budget_tokens: int, *, keep_latest_unit: bool = True,
) -> CompactionPlan: ...

# durable I/O (atomic, locked JSON underneath)
def load_session(session_key: str, *, sessions_dir: Path | None = None) -> SessionRecord: ...
def load_messages(session_key: str, *, sessions_dir: Path | None = None) -> list[ChatMessage]: ...

def append_messages(
    session_key: str,
    messages: Sequence[ChatMessage],
    *,
    usage: TokenUsage | None = None,
    now: str | None = None,
    sessions_dir: Path | None = None,
) -> SessionRecord: ...

# the shape a caller's driver must satisfy
SessionSummaryRunner = Callable[[str, str, str, int, dict[str, str] | None], TurnResult]

class CompactionResult:                        # plus summary rounds/prompt max, prompt_sha256, record, summarized_range, before/after counts
    ...

def compact_session(
    session_key: str,
    *,
    role: str,
    agent_id: str,
    summarizer: SessionSummaryRunner,
    prompt_text: str,                          # the resolved compaction prompt; uses ${turns}, may use ${label} and ${task}
    prompt_sha256: str,                        # its hash, reported on the result
    summarizer_session_key: str | None = None, # default: derived key distinct from session_key
    budget_tokens: int,                        # the size the range is planned to; 0 on a range: the whole range
    summary_input_budget_tokens: int,          # the most one summarizer prompt may estimate to
    summary_estimate: Callable[[str], int] = estimate_tokens, # how a prompt is counted against it
    compact_range: tuple[int, int] | None = None, # half-open; boundaries must be atomic
    keep_latest_unit: bool = True, # False requires a non-empty unselected anchor
    timeout: int | None = None,               # default: the DISTILL_TIMEOUT_S setting
    label: str = "",
    now: str | None = None,
    sessions_dir: Path | None = None,
) -> CompactionResult: ...
```

### Wire format (one session's `session.json`)

```json
{
  "sessionKey": "agent:demo-lead:demo",
  "created": "2026-07-31T12:00:00Z",
  "updated": "2026-07-31T12:05:00Z",
  "messages": [
    { "role": "system", "content": "be helpful", "toolCalls": [], "toolCallId": "", "name": "" },
    { "role": "user", "content": "read notes.md", "toolCalls": [], "toolCallId": "", "name": "" },
    {
      "role": "assistant",
      "content": "",
      "toolCalls": [{ "id": "call_1", "name": "read", "arguments": "{\"path\": \"notes.md\"}" }],
      "toolCallId": "",
      "name": ""
    },
    {
      "role": "tool",
      "content": "alpha\nbeta\n",
      "toolCalls": [],
      "toolCallId": "call_1",
      "name": "read"
    }
  ],
  "usage": {
    "inputTokens": 512, "outputTokens": 64, "cachedTokens": 0, "cacheWriteTokens": 0, "turns": 2
  },
  "usageByDay": {
    "2026-11-03": {
      "inputTokens": 512, "outputTokens": 64, "cachedTokens": 0, "cacheWriteTokens": 0, "turns": 2
    }
  }
}
```

### Storage path

```text
$SESSIONS_DIR/<percent-encoded session key>/session.json
$SESSIONS_DIR/<percent-encoded session key>/compactions/<seq>.json
```

`$SESSIONS_DIR` defaults to `~/.docket/sessions` and is overridable via the `SESSIONS_DIR`
environment variable, matching every other docket-owned path. The key is percent-encoded with no
safe characters.

### Return values

- `CompactionResult.ok=False` **MUST** mean the on-disk record for that session key was not
  written at all by that call.
- `CompactionResult.compacted=True` only ever appears alongside `ok=True`, and distinguishes "a
  summarisation actually ran" from "nothing needed compacting". It **MUST** be true only when a
  summary replaced messages: a call that ran no summarisation round (for example, a range made
  only of earlier compaction summaries, which have no raw unit to add to) returns
  `ok=True, compacted=False`, writes no compaction record and reports no `summarized_range`.

## Examples

### Round trip

```python
from docket.agent import session as sess
from docket.agent.ports import ToolCall, assistant, tool_result, user

call = ToolCall(id="call_1", name="read", arguments='{"path": "notes.md"}')
sess.append_messages("agent:demo-lead:demo", [
    user("read notes.md"),
    assistant("", tool_calls=[call]),
    tool_result(call, "alpha\nbeta\n"),
])

history = sess.load_messages("agent:demo-lead:demo")
# history[1].tool_calls == [call]
# history[2].tool_call_id == "call_1"
```

### Compaction preserving an atomic unit

Given a session whose oldest content is `[user_msg, assistant_tool_call_msg, tool_result_msg]`
followed by recent messages that alone fit the budget, `plan_compaction` either keeps
`assistant_tool_call_msg` and `tool_result_msg` together in `keep_tail`, or folds both of them
together into `to_summarize` — never one without the other. `compact_session` then either
persists the pair verbatim or replaces both with one summary message (role `user`); the resulting
history always passes `find_orphaned_tool_messages(...) == []` and
`find_unanswered_tool_calls(...) == []`.

### Fail-closed compaction

```python
def failing_driver(agent_id, session_key, message, timeout, env=None):
    return TurnResult(False, "", 0.0, {}, "timed out", failure_kind="timeout")

result = sess.compact_session(
    "agent:demo-lead:demo", role="lead", agent_id="demo-lead",
    summarizer=failing_driver, prompt_text="Summarize:\n${turns}", prompt_sha256="...",
    budget_tokens=1,
)
# result.ok is False; sess.load_messages(...) is byte-identical to before the call.
```

## Validation

### Pre-conditions

- A session key **MUST** be a non-empty string; the store treats it as opaque (it does not parse or
  validate the `agent:<id>:<project>` shape itself; see `session-scoping.spec.md` for where that
  format is defined and enforced).
- `compact_session` **MUST** be given a `summarizer` matching the documented 5-argument shape and
  a `prompt_text` that uses `${turns}`.

### Post-conditions

- After `append_messages`, `load_messages` for the same session key **MUST** include every
  appended message, in order, with every field intact.
- After a `compact_session` call with `ok=True, compacted=True`, the stored history **MUST**
  contain no orphaned tool call or tool result.
- After a `compact_session` call with `ok=False`, the stored history **MUST** be unchanged from
  immediately before the call.

### Invariants

- Two distinct session keys **MUST NOT** ever be able to read or write each other's history.
- `group_atomic_units` **MUST** partition any message list into groups that a compaction pass can
  only keep or replace as a whole — never a boundary internal to one assistant/tool-call group.
- Estimated and measured token figures **MUST** remain distinct fields, never merged.
- A compaction summarizer **MUST NOT** be able to re-enter compaction, even with another key.
- `condense_history` **MUST NOT** change what `load_messages` returns; it shapes a request only.

## Implementation

- `src/docket/agent/session.py`: `load_session`, `load_messages`, `append_messages`,
  `session_keys`, `delete_session`,
  `condense_history`, `SessionSummaryRunner`, `HISTORY_KEEP_FULL_RESULTS`,
  `HISTORY_FULL_RESULTS_CHARS`, `HISTORY_SMALL_RESULT_CHARS`, `window_results_budget`
- `src/docket/agent/session_units.py`: `group_atomic_units`, `find_orphaned_tool_messages`,
  `find_unanswered_tool_calls`, `plan_compaction`
- `src/docket/agent/session_compaction.py`: `compact_session`, `CompactionResult`, the compaction
  record (requirement 28a)
- `src/docket/agent/context.py`: `estimate_tokens`
- `src/docket/agent/loop_compaction.py`: the live caller (`run_compaction`,
  `summarize_without_reentry`, the request builder that applies `condense_history`)
- `src/docket/agent/ports.py`: `ChatMessage`, `ToolCall`, `TokenUsage` (the Examples import `docket.agent.session` and `docket.agent.ports`)
- `src/docket/kernel/home.py`: the `Home` members `sessions_dir`, `distill_timeout_s`
- `src/docket/platform/store.py`: the locked atomic read-modify-write underneath
