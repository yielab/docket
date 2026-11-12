# Board contract

Read this only when the task changes planning state.

- `TODO.md` is the only executable standing board. A clear board means no work is implicitly queued.
- Once a card id is known, use `scripts/card_packet.py <CARD-ID>` to load exactly that H3 card. A
  duplicate or over-limit card is a board defect to fix or inspect deliberately, not permission to
  truncate its acceptance contract.
- `ROADMAP.md` is the durable decision and historical record. A deferred item becomes schedulable
  only when its named trigger has fired with evidence from this system.
- Preserve the existing status vocabulary and keep one owner per in-progress card.
- In a multi-agent wave, keep one coordinator for central rollups and one isolated worktree/state
  owner per card. A worker reports evidence; it does not update board/roadmap/README/spec indexes.
- Schedule by file/function contention, not by thematic similarity or phase number.
- Before a claim, require a known full Git status and compare the selected card with every active
  lane across owning spec, files/functions, persisted state, and mutable environment. If the status
  probe is unavailable or clipped, resolve it first; unknown is not clean.
- A card must name: measured trigger, goal, non-goals, exact functions/files, acceptance criteria,
  RED test, its gate (checks named, sized by their measured cost), documentation/spec updates,
  `**Model:**` and `**Size:**` (S, M, L, XL as the board's legend defines them).
- A quantitative or deferred trigger must name its source/locator, metric, observation window,
  threshold, and observed value. Label an estimate as such and schedule measurement rather than
  treating it as fired. For an explicit scoped request or deterministic bug, cite that request or
  exact expected/actual reproduction; do not fabricate quantitative fields.
- Acceptance must include a representative fixture or state, the public action, observable result,
  durable side effects or rollback expectation, and the oracle that distinguishes pass from merely
  exercising a helper.
- Closing a card requires its spec status/version to match what shipped. Do not mark broad
  capabilities complete when only machinery or an unused code path exists.
- Central rollups should state the current truth once. Avoid duplicating detailed task prose between
  `TODO.md`, `ROADMAP.md`, specs, and implementation comments.
- `TODO.md` holds only the usage rules, the active section and planned sections. A closed wave or
  phase section is archived verbatim to `docs/cycles-ended/` by the integrator with
  `scripts/maint/split_board.py archive` (hash manifest; `check` proves completeness). The archive
  is history and is never mined for work. Write the closed state (heading, `Status`, close note) in `TODO.md`
  first and archive last: a section edited inside the archive no longer matches its hash, and `check` fails. Long decision reasoning goes to `docs/adr/`, not into a
  table row; roadmap changelog entries go to `docs/cycles-ended/roadmap-changelog.md`.
- A card that adds a test names its lane per `specs/test-framework.md` §"Lanes and placement";
  a card that adds an agent-lane file names the `REASON` and `RETIRE_WHEN` it will carry.

When scoping, resuming, or closing work, use this semantic task-packet shape (wording may vary):

```text
Decision:
Evidence:
Scope:
Contract / spec:
Validation:
Risks:
Next action:
Pending in current card:
Later follow-ups:
```

Then append the separate end-of-work control summary required by `AGENTS.md`, including Feature,
Outcome, Missing / failed, Pending, Next ideal task, and Parallel work. Do not merge the two shapes
in a way that drops fields from either contract.
