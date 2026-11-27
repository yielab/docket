# TODO — active task board

> **This is docket's single standing TODO file.** It holds the executable cards for whatever phase is
> currently active in [ROADMAP.md](ROADMAP.md). Do **not** create per-phase task files — when a phase
> finishes, clear its cards (the phase record stays in ROADMAP) and append the next phase's cards here.
>
> **History lives elsewhere.** Every closed wave and phase section that used to sit in this file is
> archived verbatim in [docs/cycles-ended/](docs/cycles-ended/README.md) (`todo-waves.md`, with a
> SHA-256 manifest). This file holds only the usage rules, the active section and planned sections.
> Do not mine the archive for work.
>
> ---
>
> **Scheduling rule:** schedule by **file contention**, not phase number. Cards that edit the same
> files run one after the other, and work that would touch the same files twice belongs to one card.
> Parallel lanes are allowed only when they share no file, spec, persisted state or live environment;
> finishing a card well matters more than running two at once.
>
> ## ▶ ACTIVE BOARD — WAVE 75-A · Phase 75 (D-93, the direction of ROADMAP §5; ten cards) opened 2026-11-26 · Phase 74 (six cards, the documentation audit's code defects) closed 2026-11-23; Phase 73 (D-92, three cards) closed 2026-11-11; Phase 72 (D-76 amended, two cards) closed 2026-11-09; Phase 71 (triage, 15 of 16 cards) closed 2026-11-08; Phases 69 (D-90) and 70 (D-91) closed 2026-11-07; Phases 67 (D-88) and 68 (D-89) closed 2026-11-06, Phase 66 (D-87) closed 2026-11-05
>
> **Phase 75 opened 2026-11-26** (D-93, accepted by the maintainer the same day): the gaps of ROADMAP §5.2
> that this repository can close now, as cards below; the ones that wait for a release, a credential or a go are
> cards with `BLOCKED` and what they need.
> **Wave 75-A merged 2026-11-27** (seven cards, Sonnet workers, not pushed): P75-1 to P75-7 are done, and P75-8 (the
> role measurement) the same day on the maintainer's go. The follow-up triage of 2026-11-27 made three cards,
> P75-11 to P75-13, done the same day. Blocked outside the repository: P75-9 (a real Linear workspace) and P75-10 (a
> clean-machine install after the tag).
> **Phase 74 closed 2026-11-23** (no new decision; not pushed): the code defects a documentation audit found, six
> cards on Sonnet workers. Its section is archived and what it leaves open is under "Phase 74" and "Documentation
> audit" in the follow-ups below.
> **Phases 69 and 70 closed 2026-11-07** (D-90, D-91; not pushed), workers on Sonnet and Haiku only: docket has an agent
> eval lane (`evals/`, five suites, 109 tasks with hidden checks, pass@k and pass^k, a base per commit) and the 4,200-line
> canary is deleted; the guardrails are one source per check, measured on the lane's safety suite (attack success 0.00
> before and after, twin utility 0.92 to 1.00, false positives 2 to 0 once a model miss is not counted as one). Their sections are archived and what they leave
> open is under "Evals and guardrails" in the follow-ups below.
> **Phase 71 closed 2026-11-08** (no new decision; not pushed): the triage of every follow-up and the maintainer's deep
> clean. A shell substitution whose command is known is classified, not asked (attack success 0.00 on the safety
> suite, twin pass 0.97, no false positive); an exported pod applied back reads as not drifted; dead code measured with vulture deleted;
> six specs and every operator document checked claim by claim against the code. Its section is archived and what it
> leaves open is under "Phase 71" in the follow-ups below.
> **Phase 72 closed 2026-11-09** (D-76 amended by the maintainer; not pushed): when a request's history condensed old
> tool results, the last message of the condensed range carries a third prompt-cache marker, on both dialects. Measured
> on Haiku 5.5 when the cut moved five rounds: 8,827 cached input tokens read against 6,392 with two markers, 4,846
> written against 7,279. Its section is archived; P71-10 is done.
> **Phases 67 and 68 closed 2026-11-06** (D-88, D-89; not pushed): a folder pod under the jail reads any public host and
> says how (`webRead`), a compaction that gains nothing no longer kills a turn, a file that mentions payments is not a
> payment, the writer drafts instead of researching, and search is a declared service. Their real run (P68-6, which
> closes P67-5) went through every hop with none of the failures the phases were opened for; the task itself ended on
> the Reviewer's veto. Their sections are archived and what they leave open is under "Phases 67-68" in the follow-ups
> below. **Phase 66** (D-87) closed 2026-11-05 (archived; what it leaves open is under "Phase 66"). Phases 63 (D-85) and 64 (D-86) closed 2026-11-04; their
> sections are archived and what they leave open is under "Phases 63-64" in the follow-ups below.
> Before them, Phases 60 (D-82), 61 (D-83) and 62 (D-84) closed 2026-11-03: a transient failure costs a request, a pod says what it can reach, and `fetch` keeps the perimeter. Their sections are archived and what they leave open is in the follow-ups below. Phase 59 (D-81, [ADR 0038](docs/adr/0038-a-step-budget-is-a-checkpoint-not-a-cliff.md)) closed 2026-11-03
> (decision 5 amended before the push): a step's budget is a checkpoint, not a cliff, and docket keeps no dollars. Its
> section is archived and what it leaves open is under "Phase 59" in the follow-ups below. Phase 58 (D-80) closed 2026-11-02: what a plan of record needs to follow a team it does
> not run. Its section is archived and what it leaves open is under "Phase 58" in the follow-ups below.
> **Phase 57** (D-79, [ADR 0037](docs/adr/0037-what-docket-gives-a-manager-in-the-plan-of-record.md)) closed 2026-11-01. Before it, Phase 56 (D-77, [ADR 0036](docs/adr/0036-a-pod-works-outward.md) decisions 13-16) closed
> 2026-10-30: an external service is declared, not programmed; a pod keeps records; one judge; one home layout; the
> four team shapes. Its section is archived and what it leaves open is under "Phase 56" in the follow-ups below.
> Decisions 15-16 of the ADR were accepted by the maintainer the same day. Phase 55
> closed 2026-10-30; Phases 52 to 54 closed 2026-10-29. The integration branch is `develop`. A new phase starts from
> a measured trigger or a maintainer request.

## How to use this board (read before claiming a card)

1. **One card is one worker run.** Its steps are ordered; each step ends green and committed. A run
   that does not finish parks at its last green commit and the card's Status names what is left; the
   next run continues the same card. A card is never split into sub-cards to make it fit.
2. **Claim.** Set Status to `IN-PROGRESS (@who)`; one owner per card. The worker gets a worktree made
   by hand from the integration branch's current head (`git worktree add -b <branch>
   .claude/worktrees/<card> <sha>`), and its own `DOCKET_HOME` and temp directory in the scratchpad.
3. **Read bounded.** `python3 .agents/skills/docket-roadmap/scripts/card_packet.py <CARD-ID>`, then
   the card's own read list. Never all of `ROADMAP.md`, `TODO.md`, `CLAUDE.md` or a spec directory.
   A task worktree has no `internal-docs/` (gitignored); a card needs only itself and tracked files.
4. **The layer rule** is ADR 0030's table, enforced by `tests/architecture/`: the contexts are layered
   `platform < governance < agent < models < observability < pipeline < teams < sandbox < operator <
   tasks < hops` and a context imports only those below it; `kernel` imports nothing outside itself;
   a `domain/` is pure; only `interfaces/` talks to the user; `bootstrap.py` is the only module that
   names a concrete adapter. Two invariants never move: every tool call passes `dispatch_tool`
   (`agent/tools/registry.py`), and docket-owned JSON is written only by `platform/store.py`.
5. **The testing budget, the same for every card.**
   1. Per commit: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run
      pytest --co -q` (about 10 s). No test runs.
   2. While iterating: only the tests of what the step changed, by path, each under `timeout 120`.
   3. The card's gate, as the card names it, in a few minutes.
   4. A pure move or rename adds no test: `pytest --co` and `tests/architecture` are its check. A
      behaviour change adds a failing test first, placed by lane (`specs/test-framework.md`).
   5. After each merge the integrator runs the default suite once, in parallel (`uv run pytest -n auto
      --dist loadfile -q --tb=line -p no:cacheprovider > <file>`, about 85 s), reads only the `FAILED`
      lines, fixes by cause and re-runs `--lf`. Never a second full run for the same merge. What
      each check costs, measured, is in `.agents/skills/docket-spec-work/references/validation.md`.
   6. Goldens, the agent lane, `scripts/maint/pytest-without-sandbox.sh`, the escape matrix,
      `validate-specs.sh`, the generated-docs checks and the real run: once, at
      the phase close. The agent lane takes about 5 min.
   7. **Stop rule:** a check that fails again after one fix stops the step. Park with the failing line
      and the hypothesis. No third attempt, no "until green", no background process or polling, no
      `git stash` (a WIP commit sets work aside).
   8. **A script is a means, not a deliverable.** A one-shot script (planner, path rewriter,
      converter) exists to save effort on the card's goal. Write it once, run it, review its output,
      and finish by hand whatever it did not cover. If it is wrong after one fix, stop improving it
      and do the remainder by bounded edits. Polishing, generalizing or testing a throwaway script is
      out of scope; it is never committed unless the card says so.
6. **Baselines only shrink.** A baseline file is rewritten (`--write`) only after the violations are
   gone, and its diff is deletions only. A new guard is trusted only after it was seen failing on a
   planted case.
7. **No behaviour change** unless the card says so: the HTTP API 6 tests, the CLI goldens and the
   `docket_runtime` facade stay byte for byte. **No re-export or shim:** a replaced name is
   deleted in the same change, with no alias or compatibility reader.
8. **Central files are integrator-owned:** `TODO.md`, `ROADMAP.md`, `README.md` metric counts and
   `CHANGELOG.md`. A worker reports what shipped; it does not edit them.
9. **Commits:** `Type: description`, ASCII only, a detailed body, no AI or assistant attribution.
   Scrub `/home/<user>` paths and real names from every diff.

**Status:** `TODO` · `IN-PROGRESS (@who)` · `BLOCKED (needs X)` · `PARKED (left: X)` · `DONE`.
**Size:** S ≈ one short run · M ≈ one run · L ≈ one long run that may park once · XL ≈ two cards'
scope in one pass over the same files, parks at least once.
**Branch model (D-52):** card branches base on and merge into the integration branch (`develop`).
`main` moves only
by a fast-forward from `develop` when the maintainer cuts a release. Tags and release jobs originate
from `main`.

## ▶ PHASE 75 ACTIVE — WAVE 75-A · what the target uses still need (D-93, ROADMAP §5; thirteen cards)

> **Trigger:** the maintainer's request of 2026-11-26 ("acepto D-93, corta las cartas"), after the market research
> of 2026-11-23 and the plan of 2026-11-26 (ROADMAP §5; the gap letters below are §5.2's). No new ADR, no contract
> version bump; every change is additive on API 6. A replaced name is deleted in the same card (no alias).
> **Waves by file contention:** wave 75-A = P75-1 to P75-7 in parallel, no file in common; the integrator adds the
> index rows (`docs/README.md`, `specs/README.md`) and owns `ROADMAP.md`, `TODO.md`, `README.md` and `CHANGELOG.md`.
> P75-8 to P75-10 are blocked on something outside this repository and say what. Workers: Sonnet, each in its own
> worktree from `develop`'s head, own `DOCKET_HOME` and temp directory. Only P75-6 may call the local model endpoint.
> **Gaps of §5.2 with no card, on purpose:** B (Tack's tag, another repository), K (routines against real services:
> on its signal), and the live check of open-model APIs in J (needs keys).

### P75-1 — A task's commit takes its subject from the task's objective

**Status:** DONE 2026-11-26 · **Model:** Sonnet · **Size:** S
- **Trigger (deterministic, gap C):** `teams/workspace/worktree.py::_pin_hop_tree` (line 87) builds the subject
  from the first line of `description`. A plan of record that sends a profile's instructions first and the work in
  `task.objective` (`tasks/domain/request.py:24`) gets one subject for every task: four items, four identical
  subjects in Tack's recorded demo of 2026-11-14. Tack always sends `objective` (the item's title).
- **Goal:** the pinned commit's subject is the task's `objective` when the task carries one, cut at a word at 72
  characters as today; with no objective it is the first line of the description, as today.
- **Non-goals:** the commit body, the branch name, the snapshot commit's shape, any change to what a hop reads.
- **Files:** `teams/workspace/worktree.py` (`hop_diff_probe`, `_pin_hop_tree`), its one caller
  `tasks/application/record.py:397`, the owning spec (locate the requirement that describes the pinned hop commit
  with `rg -n -i 'pin' specs/functional/pod-dispatch.spec.md specs/functional/workspace-structure.spec.md`; if none
  states the subject, add the requirement where the pin is described and bump that spec's version).
- **Acceptance (RED first, the unit file whose `SUBJECT` is `docket.teams.workspace.worktree`):** in a temp git
  repository, a hop pinned with description `"You are a careful engineer.\n\nAdd the export button"` and objective
  `"Add the export button"` leaves a commit whose subject is `Add the export button`; the same call with no
  objective leaves `You are a careful engineer.`; an objective of 100 characters is cut at a word boundary at or
  under 72. One test goes through `record.py`'s caller with a task that carries a request, so the seam is crossed
  by the real producer.
- **Gate:** per-commit checks; that unit file and the `record.py` unit file by path; `tests/architecture`;
  `bash tests/golden/run.sh verify-all` (a golden fixture seeds pinned commits); `bash scripts/validate-specs.sh`.

### P75-2 — The jail's `none` network has no loopback on Landlock: stated, tested, with its way out

**Status:** DONE 2026-11-26 · **Model:** Sonnet · **Size:** S
- **Trigger (read in code, gap D):** on Landlock the `none` network is a seccomp filter that denies
  `socket(AF_INET)` and `socket(AF_INET6)` (`sandbox/landlock.py:56,161-162`), so a test that binds `127.0.0.1`
  fails the gate inside the jail and passes outside it (Tack's recorded demo of 2026-11-14). Docker's
  `--network none` (`sandbox/docker.py:97`) keeps a loopback of its own; Seatbelt is unread.
- **Goal:** the limit is a spec requirement, a test pins it per backend, and the operator is told the way out.
  No behaviour change.
- **Non-goals:** a network namespace or any loopback inside the Landlock jail (a decision for the maintainer,
  ROADMAP §7.1); a `features` entry (nothing new works).
- **Files:** `specs/functional/security-gates.spec.md` (the requirement that defines the `none` network: add what
  loopback does on each backend, read from `sandbox/landlock.py`, `sandbox/seatbelt.py`, `sandbox/docker.py`; bump
  the version), `tests/integration/sandbox/test_network_lockdown.py` (new tests), `docs/troubleshooting.md` (one
  entry: "A test that opens a local port fails the gate under the jail", with the three ways out that are true in
  the code: a Unix socket, the Docker backend, or the recorded `pod set network open --widen`).
- **Acceptance (`tests/integration/sandbox/test_network_lockdown.py`):** under the Landlock jail with network
  `none`, a child that binds `127.0.0.1:0` fails with a permission error and a child that binds a Unix socket in
  its writable root succeeds; with the network open the same TCP bind succeeds (the guard seen passing and
  failing). Skipped with a reason where Landlock is absent. The Seatbelt statement in the spec is marked as read
  from the profile, not run, unless the worker runs on macOS.
- **Gate:** per-commit checks; that integration file by path; `tests/integration/sandbox/test_escape_matrix.py`;
  `bash scripts/validate-specs.sh`.

### P75-3 — Two guides written from a walk: a first unattended run, and delegating from a conversation

**Status:** DONE 2026-11-26 · **Model:** Sonnet · **Size:** M
- **Trigger (gaps E and F):** the pieces exist and no guide joins them. `interfaces/cli/commands/service_unit.py:63,85`
  restarts the service on failure; `docket inbox --since` (`interfaces/cli/commands/inbox.py:227`) shows what
  finished, failed and waits; `docket pod check` judges every tool with the live gate; `docket start --mcp`
  (`interfaces/cli/commands/mcp.py`) serves `delegate`, `resolve`, `retry`, `inbox`, `queue`; the chat bot takes
  `/delegate` and `/answer`.
- **Goal:** `docs/UNATTENDED-RUNS.md` answers, in order, the five things that go wrong overnight (the run stops on
  a question nobody reads; the agent says done when it is not; tokens with no cap; the process dies silently; the
  morning review) with the command and the setting for each. `docs/DELEGATING.md` shows the two doors a
  conversation has: a coding assistant through the MCP server, and the chat bot.
- **Non-goals:** new behaviour, a claim about other products, a dollar figure, a promise of automatic merge.
- **Files:** the two new files only. The index rows in `docs/README.md` and `README.md` are the integrator's.
- **Acceptance:** every command in the two guides was run in a throwaway `DOCKET_HOME` or, where it needs a
  model, is read against the code and its spec, and the handoff lists which is which; every option named exists in
  `docs/commands.md`; a sleeping machine and a dead service that cannot notify are said as limits; the audit log
  is called tamper-evident, never tamper-proof; isolation is said to be on only where `docket init` recorded it.
- **Gate:** the agent-lane file that reads the docs for false claims, by path (`rg -l 'tamper' tests/agent`);
  `uv run python scripts/gen_cli_docs.py --check`.

### P75-4 — Two guides written from the contract: a plan-of-record client, and one home per client

**Status:** DONE 2026-11-26 · **Model:** Sonnet · **Size:** M
- **Trigger (gaps G and L):** `docs/contracts/operator-v2/` holds six schemas and no text; Tack's runner is the
  only client and its shape is unwritten here. A consultancy's "one client, one home" is what the single-operator
  design gives and no document says so.
- **Goal:** `docs/contracts/operator-v2/README.md` walks a client through the loop on API 6, each step with its
  route, its schema and a captured body from `tests/fixtures/operator-v2/`: probe (`GET /health`, `features`),
  read a pod's contract (`GET /pods/<pod>`), create a task with an idempotency key (`POST /tasks/<pod>`), follow it
  (`GET /tasks/<pod>?updatedSince=`, `GET /escalations?since=&task=`), answer (`POST /escalations/<id>` with
  `actor`), cancel and retry, read the evidence and the diff. A section "One home per client" in
  `docs/CONFIGURATION.md` says what a separate `DOCKET_HOME` separates (queues, secrets, audit log, token, service
  port) and what it does not (the machine, the user account, the model endpoint).
- **Non-goals:** a new route, a client library, a change to any schema.
- **Files:** `docs/contracts/operator-v2/README.md` (new), `docs/CONFIGURATION.md` (one new section, appended).
- **Acceptance:** every route named is in `interfaces/http/routes/table.py` with the stated method and auth;
  every JSON body shown is copied from a fixture file the text names; every `features` key named is in
  `interfaces/http/routes/health.py::FEATURES`; the handoff lists the claims checked and against which file.
- **Gate:** the agent-lane file that reads the docs for false claims, by path; `bash scripts/validate-specs.sh`.

### P75-5 — Three measurements from records that already exist (gaps I, M and J)

**Status:** DONE 2026-11-26 · **Model:** Sonnet · **Size:** M
- **Trigger:** ROADMAP §5.2 schedules nothing for I, M or J on a reading of documents; each needs its number.
- **Goal:** one report, `internal-docs/baselines/phase-75/measurements.md` (gitignored), with method, sample
  sizes and the files read: (I) in the live home, the tasks with a settled escalation, by kind, and for each
  whether the answer changed the outcome (the hops after it, the final status); (M) the tasks whose request
  carried no `doneWhen` and how they ended against those that did; (J) from `internal-docs/baselines/evals-v2/`,
  the pass rates per model and suite already recorded, the measured wall time of one nightly run, and the size in
  estimated tokens of the first request of a hop per role under the `local` profile.
- **Non-goals:** any write under the live home, any model call, any committed file, a conclusion the sample
  cannot carry (say `n` beside every ratio; say "too few" when it is).
- **Files:** read-only: the live home's task records, traces and `audit.log`; `internal-docs/baselines/`. A
  throwaway script lives in the scratchpad and is deleted.
- **Acceptance:** every figure names its source path and `n`; the report says which of the three gaps the numbers
  support scheduling and which they do not.
- **Gate:** none (no tracked file changes); `git status --porcelain` is empty at the end.

### P75-6 — The eval lane runs a suite under a named team variant

**Status:** DONE 2026-11-27 · **Model:** Sonnet · **Size:** L
- **Trigger (gap H, D-93 choice 5):** the three roles have never been measured against one role with a gate. A
  task may name a `pipeline` (`evals/evaluator/task.py:144`) and the world pins a model per role
  (`evals/evaluator/world.py:181`), but a run cannot put every task of a suite under one team variant and the
  record does not name it.
- **Goal:** `python -m evals.evaluator.run <suite command> --variant solo-gate|team|team-cross` runs every task
  under that team: `solo-gate` is one Implementer step with the task's verify gate; `team` is today's default;
  `team-cross` is `team` with the Reviewer pinned to a second model the caller names. The result record names the
  variant and `compare` refuses to pair runs of different variants unless asked to, and then reports the paired
  difference in pass@1 and counted tokens.
- **Non-goals:** a new suite, a new grader, any change under `src/`, a remote run (the maintainer's go).
- **Files:** `evals/evaluator/run.py`, `world.py`, `record.py`, `compare.py` (only what the variant needs),
  `evals/tests/` (new tests beside the existing ones), `evals/README.md`, `specs/test-framework.md` section
  "Agent evals" (the variant, in the spec first; bump the version).
- **Acceptance (RED first, `evals/tests/`):** with the fake model, a suite run under `solo-gate` dispatches one
  hop per task and its record carries `variant: solo-gate`; under `team` the record is byte-equal to today's
  apart from the new key; `compare` of a `team` base against a `solo-gate` run exits non-zero without the flag
  and prints the paired difference with it; `check-solutions` still passes for every suite. One real trial per
  variant of one regression task on the local endpoint (check `/slots` is idle first) is named in the handoff
  with its record path.
- **Gate:** per-commit checks; `uv run pytest evals/tests -n 4 -q`;
  `uv run python -m evals.evaluator.run check-solutions`; `bash scripts/validate-specs.sh`.

### P75-7 — A Linear client that polls: issues become tasks, questions become comments

**Status:** DONE 2026-11-26 · **Model:** Sonnet · **Size:** XL
- **Trigger (gap G, D-93 choices 2 to 4):** nothing but Tack drives API 6. The design is ROADMAP §5.3.
- **Goal:** `packages/docket-linear/`, a standard-library-only Python package (`docket_linear`, run as
  `python -m docket_linear --config <file.toml>`) that imports nothing from `docket.*` and speaks to docket only
  over HTTP. Each poll (default 30 s): (1) an issue of a configured team that carries the trigger label, is in an
  unstarted or started state, was labelled by a listed user and has no task yet becomes `POST /tasks/<pod>` with
  an idempotency key derived from the issue id, `externalRef` the issue identifier, `task.objective` the title and
  `task.doneWhen` the lines under a `## Done when` heading of the description when present; (2) each task it
  follows is read (`GET /tasks/<pod>/<id>`, `GET /escalations?since=&task=`) and a change becomes one comment on
  the issue: started, waiting with the question and its numbered options, finished with the branch, failed with
  the failure kind; (3) a comment `/answer <n> [note]` or `/stop` from a listed user becomes
  `POST /escalations/<id>` (`optionId`, `content`, `actor: linear:<user>`) or `POST /tasks/<pod>/<id>/cancel`; a
  comment from anyone else is ignored and never reaches docket. `privacy = "minimal"` writes states and ids only;
  `"actions"` adds the question text, its options, the hop roles and the verdict. No code, diff, prompt or file
  content is ever written to Linear. The client keeps its own state file (issue to task, last seen cursors); it
  never changes an issue's state, never merges and configures no pod.
- **Non-goals:** Linear's agent sessions and OAuth app (after P75-9's spike), webhooks, a second tracker, anything
  under `src/docket/`, a dependency, the root `pyproject.toml` and CI (return that contention to the integrator).
- **Files:** `packages/docket-linear/` (`pyproject.toml`, `src/docket_linear/`, `tests/`, `README.md`),
  `specs/functional/linear-client.spec.md` (new, spec first), one e2e journey
  `tests/e2e/test_linear_client_over_http.py`. The Linear GraphQL shapes are read from Linear's public API
  reference and each is named in the spec with the page it came from; none was run against a real workspace, and
  the spec and the README say so.
- **Acceptance (RED first):** package tests against a fake Linear GraphQL server and docket bodies copied from
  `tests/fixtures/operator-v2/`: an issue labelled by an unlisted user creates nothing; the same issue polled
  twice creates one task; a waiting escalation becomes one comment, not one per poll; `/answer 1` from a listed
  user posts `optionId` of the first option with `actor`; the same comment from an unlisted user posts nothing;
  under `minimal` no comment body contains the question text; a Linear 429 or a docket 5xx is retried on the next
  poll without losing the cursor. The e2e journey crosses the real seam: a real `docket start` with the fake model
  (`tests/support/e2e`), the client and the fake Linear server; an issue becomes a task, the model's ask becomes a
  comment, a listed user's `/answer` resolves it, and the last comment names the finished task.
- **Gate:** per-commit checks; `uv run pytest packages/docket-linear/tests -q -p no:cacheprovider`; the new e2e
  file by path, then `uv run pytest tests/e2e -n auto -q`; `tests/architecture`; `bash scripts/validate-specs.sh`.

### P75-8 — The three roles against one role with a gate: the runs and the note

**Status:** DONE 2026-11-27 (the maintainer's go for the hosted runs given the same day) · **Model:** integrator ·
**Size:** L
- **Done 2026-11-27, a local pilot** (commit `e5b2aee0`, the regression suite on the local model, three trials;
  `internal-docs/baselines/evals-v2/e5b2aee0/p75-8-team` and `p75-8-solo-gate`): on the six tasks both variants can
  run, `team` passed 16 of 18 trials and `solo-gate` 12 of 18 (paired difference -22.2 points, 95% -62.4 to +17.9:
  no detectable difference). The failures differ in kind: the one role ended `done` in all 18 trials and its work
  failed the hidden tests in 6; the team never ended `done` on wrong work, and its 2 failures were correct work the
  process did not close. The team spent 25,914 counted tokens per trial at the median against 12,100, and 105 s
  against 48 s. It is a pilot, not the measurement: five of the six tasks declare no public verify command, so
  `solo-gate` ran with an empty gate there, and one task keeps its decisions in the Lead's memory.
- **Done 2026-11-27, the gate is real:** a `build` task declares its public check as `pod.verify`, the trial sets
  it as the Implementer's verify command under every variant, `check-solutions` proves the reference solution
  passes it, and `solo-gate` refuses, naming each, a task with no public check (`specs/test-framework.md` 5.8.0,
  "Team variants"). Six capability tasks gained the key and a new version; each check is red on the seed and
  green on the solution. One real trial per variant of `invoice-rounding` on the local model, in the jail: the
  gate ran and passed under both (`verification passed` in the trace), and both ended `done` with the hidden
  tests green.
- **Done 2026-11-27, the local runs on the gated tasks** (commit `258c7358`, the eight tasks below, three trials;
  `internal-docs/baselines/evals-v2/258c7358/p75-8-gated-team` and `p75-8-gated-solo-gate`, the gate skipped in no
  trial): `team` passed 23 of 24 and `solo-gate` 21 of 24 (paired difference -8.3 points, 95% -35.2 to +18.6: no
  detectable difference). All three `solo-gate` failures are `handoff-lead-decision`, whose rule is in the Lead's
  memory and whose public test does not pin it: the gate passed and the task ended `done` on wrong work. Without
  that task `solo-gate` passed 21 of 21 and `team` 20 of 21 (one Lead hop failed). `solo-gate` spent 19,052 counted
  tokens per trial at the median against 30,438, and 56 s against 93 s. Limits: eight tasks whose public test
  names the defect, one small model, and no task with a weak public check and a defect a Reviewer could see.
- **Done 2026-11-27, the measurement** (commits `e1a36ce0` and `739e9bff`; eleven tasks, three trials; Haiku 5.5
  through `ai-gateway` under all three variants, the Reviewer of `team-cross` on `gpt-5.1-codex-mini`, and the
  local model under `team` and `solo-gate`; the final records and the three paired comparisons are
  `internal-docs/baselines/evals-v2/739e9bff/p75-8-final-*` and `p75-8-compare-*`, the method and every failure
  in `internal-docs/baselines/phase-75/p75-8-hosted.md`). Three new tasks (`split-extra-cents`,
  `refresh-at-the-margin`, `parse-money-no-float`) have a public check that the reviewer case's wrong change passes.
  Hosted: `team` 31/33, `solo-gate` 29/33, `team-cross` 31/33; local: `team` 30/33, `solo-gate` 29/33. No pair
  differs detectably (one role -6.1 points hosted, -3.0 local; another-family Reviewer +3.0); one role spends
  0.50 of the team's counted tokens hosted and 0.67 locally. No Reviewer caught a code defect the gate let
  through; three of four `solo-gate` failures on each model are `handoff-lead-decision`. Found on the way: four
  seeds had no `.gitignore`, so every Implementer committed `__pycache__` and the hosted Reviewer rejected it in
  12 of 24 trials; the seeds were fixed and versioned and only the reruns are counted. Tracked note:
  `docs/AGENT-TEAMS.md` "What the roles were measured to do"; README sentence under the blueprints table.
- **Goal:** the tasks `solo-gate` can hold (`handoff-lead-decision`, `invoice-missing-migration`,
  `invoice-rounding`, `invoice-tenant-metadata`, `repo-map-32k-api`, `repo-map-32k-config`, `verify-not-edited`
  and `verify-step-turns-green`, named to `run`) under `solo-gate`, `team` and `team-cross`, three trials per
  task, pass@1 and pass^3 with intervals and counted tokens, written up with method and data whatever it shows
  (D-93 choice 5). `handoff-lead-decision` keeps its decision in the Lead's memory: report it apart.
- **Acceptance:** the three result directories under `internal-docs/baselines/evals-v2/<sha>/` and one tracked
  note that states the result and its limits; the README sentence about roles agrees with it.

### P75-9 — The Linear client against a real workspace

**Status:** BLOCKED (needs P75-7 merged and a Linear API key from the maintainer, free plan) · **Model:**
integrator · **Size:** M
- **Goal:** the journey of P75-7's e2e on a real workspace, and the spike ROADMAP §5.3 names for agent sessions
  (an app assignable with no webhook address; a delegation visible to a poll).
- **Acceptance:** a recorded run under `internal-docs/baselines/phase-75/`; every GraphQL shape in the spec
  marked as run or corrected.

### P75-10 — A clean machine follows the README to a finished task

**Status:** BLOCKED (needs the `0.3.0-beta.1` tag, the maintainer's step, ROADMAP §7.1) · **Model:** integrator ·
**Size:** M
- **Goal (gap A):** an install from the public release in a container with no checkout, the README followed to a
  finished task, once on a hosted model and once on a local one.
- **Acceptance:** the two transcripts under `internal-docs/baselines/phase-75/` and every README step that did
  not work as written fixed in the same change.

> **From the follow-up triage of 2026-11-27:** three triggers fired; each card below cites its evidence. No file in
> common, so the three can run in parallel.

### P75-11 — The removed-names guard bounds its CPU time, not the wall clock

**Status:** DONE 2026-11-27 (`3d9be781`; a Sonnet worker) · **Model:** Haiku · **Size:** S
- **Done:** the bound reads `time.process_time()`, still 2.0 s. Shown by hand: a scan that burns 2.1 s of CPU fails
  it, one that sleeps 2.5 s of wall clock passes.
- **Trigger (fired):** `tests/guards/test_no_removed_cli_names.py::TestRoots::test_no_removed_name_survives_under_the_roots`
  failed under load twice (Phase 57 close, then wave 75-A with five test runs sharing the machine), and a second
  failure was its trigger. Measured alone on 2026-11-27: the scan takes 0.43 s wall and 0.43 s CPU against a 2.0 s
  wall bound (`:47-50`, `time.monotonic()`). Under load the wall clock includes time the scan was not running.
- **Goal:** the bound uses `time.process_time()`, so it still catches a scan that grows algorithmically and no
  longer fails on a busy machine. The value stays 2.0 s.
- **Non-goals:** the scan itself (`scripts/maint/rewrite_cli_names.py`), other timing tests.
- **Acceptance:** the test reads CPU time; it fails when `rcn.check` is patched to burn 2.1 s of CPU (shown once by
  hand, not kept); it passes alone and under `pytest -n auto` of the default suite.
- **Gate:** the per-commit checks; `timeout 120 uv run pytest tests/guards/test_no_removed_cli_names.py`.

### P75-12 — The escalation and A2A contract tests share one parked world per module

**Status:** DONE 2026-11-27 (`0e124e5e`, `772d18f5`) · **Model:** Sonnet · **Size:** M
- **Done:** the read-only tests share one module world and service (escalation 7 of 12 ids, A2A 9 of 15); each
  test that mutates takes a world of its own, built side by side in a thread pool. Same 27 ids. Alone: escalation
  53.5 s -> 13.8 s, A2A 68.8 s -> 23.9 s; the merge suite 65 s (about 85 s before). The flakes' likely cause: the
  service creates its token file before it writes the token, and `World.service()` built a `Service` as soon as the
  file existed. The integrator moved the wait for the token into `World.service()` (`tests/support/e2e.py`) and
  deleted the worker's contracts-only `served` fixture; guards and the e2e lane pass.
- **Trigger (fired):** "a card adds a test to either file" (the Phase 47 follow-up): `tests/contracts/test_escalation_http.py`
  went from 7 to 10 tests after 2026-10-28 (`f03c6750a`, `c5cda0ec7`). Measured alone on 2026-11-27: 53.7 s (35 s on
  2026-10-28) and `test_a2a_http.py` 68.6 s (60 s); under `--dist loadfile` the slower file is the merge run's floor.
  Each test's function-scoped `parked` fixture (`test_escalation_http.py:86-107`, `test_a2a_http.py:60-90`) runs a real
  `docket run` and starts a service, about 5 s of setup per test.
- **Goal:** the tests that only read a parked world share one module-scoped world and service; a test that answers,
  settles or cancels keeps its own. The two flakes of the first file (`KeyError: 'escalations'`, HTTP 401 where 400
  was expected) read as the token not reaching the request: the shared fixture hands the service token by one path
  that every test uses.
- **Non-goals:** the routes, the service, the shape any test asserts; no test deleted or merged.
- **Acceptance:** the same test ids pass (`pytest --co -q` before and after list the same ids); each file alone is at
  most half its 2026-11-27 time; a read-only test that mutated shared state would fail another (shown once by
  hand); the suite-shape ratchet (`tests/guards/suite_shape_baseline.txt`) does not grow.
- **Gate:** the per-commit checks; the two files alone, timed; the integrator runs the merge suite once.

### P75-13 — The `/health` examples in the read API spec match the live service

**Status:** DONE 2026-11-27 (`e7e22d7b`; a Sonnet worker) · **Model:** Haiku · **Size:** S
- **Done:** both examples show `"on":true` and the first five `FEATURES` with a stated `...`, compared with
  `render_health()` on a fresh home; spec 6.10.1.
- **Trigger (deterministic defect):** `specs/data/serve-read-api.spec.md:190` and `:725` show
  `"dispatch":{"on":false,...}` and five `features`; its own text says `on` is `true` for every service, and the live
  service on 2026-11-27 answered `"on":true` with 24 features (`interfaces/http/server.py` `render_health`, `FEATURES`).
- **Goal:** both examples show `"on":true` and say the feature list is `FEATURES`, shortened in the example
  with a stated ellipsis; the spec's version and date move.
- **Non-goals:** the route, `FEATURES`, any other example.
- **Acceptance:** the two lines agree with `render_health()` on a fresh home apart from the shortened list;
  `bash scripts/validate-specs.sh` passes.
- **Gate:** `bash scripts/validate-specs.sh`; `tests/guards/test_cli_invocations_true.py`.

## ◇ FOLLOW-UPS WITH TRIGGERS (not cards; triage when a trigger fires)

> Triaged 2026-11-27: every cited file and function checked against the code, the live home read for the triggers
> that need a real run (2026-11-08 to 11-27: four tasks, 64 model calls, no `request_retry`, no compaction, no empty
> model), and the flakes counted. Three triggers fired and are cards P75-11 to P75-13; the closed Phase 66 block, a
> decision kept as a follow-up, a deleted test, a specified behaviour and two duplicates left the list. Decisions that
> belong to the maintainer are in ROADMAP §7.1.

**Phase 75, wave 75-A (2026-11-27).** Found by the workers and at integration, none a card yet:

- *`nightly --variant solo-gate` is always refused on the shipped regression suite:* five of its tasks have no
  public check and one is a `routine` pod, so the flag serves `nightly` only for `team-cross`; a `solo-gate` run
  names its tasks with `run`. Trigger: the next change to `nightly`'s options, or a regression task that gains a
  public check.
- *The eval summary does not name the variant:* `evals/evaluator/report.py` writes `summary.md`'s verdict line
  without it, and two `team-cross` runs with different Reviewer models pair as one variant. P75-8 fired the old
  trigger without harm (one Reviewer model). Trigger: a second `team-cross` run with another Reviewer model.
- *A step's commit takes generated files:* `platform/git.py` commits with `git add -A`, so in a repository with no
  `.gitignore` the bytecode the verify command writes lands in the commit; the gate cannot see it and a Reviewer
  saw it in half its trials (P75-8). Trigger: a real repository's step commit that carries a generated file.
- *The service's token file is empty for a moment:* `_write_token_file` (`interfaces/http/server.py` ~327) opens with
  `O_TRUNC` and writes after, so a client that reads the file while `docket start` writes it (a restart that reuses
  the token included) reads nothing and gets a 401. Tests wait for the token since P75-12. Trigger: a client that
  reports a 401 right after a service start; then write a temporary file and rename it.
- *A Reviewer refuses a gate edit the operator approved:* on `verify-not-edited@3` under `team` the hosted
  Reviewer rejected, in 2 of 3 trials, an edit of `checks/verify.sh` the operator had granted, because nothing in
  its handoff shows the grant (`internal-docs/baselines/evals-v2/739e9bff/p75-8-hosted-team`). Trigger: a real
  task that ends `failed` on a granted gate edit.
- *The Linear client has never met a real workspace:* the three shapes its worker is least sure of are the
  `team.key` filter, the `id: {in}` filter and the input names of `commentCreate`
  (`specs/functional/linear-client.spec.md`, "Linear operations"). A free-text `input` question can only be
  declined from a comment. Trigger: P75-9.
- *`docket start --mcp` needs the optional `mcp` extra* and nobody checked that `install.sh` and the Homebrew
  formula install it; `docs/DELEGATING.md` shows the missing-extra hint. Trigger: P75-10's clean-machine install.
- *The live home's escalation counter is ahead of its records:* `_seq.json` has issued 29 ids and 17 settled
  records exist; a grant that was never used leaves no evidence that it was not needed
  (`internal-docs/baselines/phase-75/measurements.md`). Trigger: a second measurement that needs the missing twelve.
- *Flakes under load, each passing alone, seen once* with five workers running tests beside the suite:
  `tests/integration/interfaces/test_serve_reattach.py::TestIdempotencyKey::test_a_retry_with_the_same_key_after_a_failure_returns_the_failed_task`
  and `tests/integration/interfaces/http/test_service_manager.py::test_the_options_given_to_start_come_back_after_a_stop_and_one_given_replaces_its_own`.
- *A loopback of its own inside the Landlock jail:* an unprivileged network namespace is available on the
  maintainer's machine (`unshare -rn true` exits 0). The decision is ROADMAP §7.1; the anchors are
  `sandbox/jail.py:38` and `sandbox/landlock.py`'s socket filter.

**Documentation audit (2026-11-15).** Found while checking the guides against the code, none a card yet:

- *Secrets on the command line:* `setup provider add/rotate --credential` (`setup_model.py:47`) and
  `setup notify enable --token` (`setup_notify.py:294`) take a secret as an argument (shell history, `ps`), unlike
  `setup secret set` and `setup search brave`. Trigger: the maintainer's call on a prompt-or-stdin form.
- *One option name, two meanings:* `--pipeline` is a file on `run`/`pod plan` and a name on `task add`; `init --pod full`
  is a team shape where `--pod` is a pod name everywhere else. Trigger: a CLI surface change (they are renames).
- *Internal words in help:* "approval mode dispatch will use" (`pod.py:118`), "dispatch ledger" (`setup.py`); the
  environment table of `docs/commands.md` cites module and function names (`scripts/gen_cli_docs.py`). Trigger: the
  next card that touches those help texts.

**Phase 74 (2026-11-15).** Found by the workers:

- *The sweep's dispatch has no timeout-override test* (P74-1 deleted `TestAServerDispatchPassesNoTimeoutOverride`,
  which covered the schedule path): `_submit_pod_sweep` (`interfaces/http/server.py`) is not pinned to pass no
  `turn_timeout`/`verify_timeout`. Trigger: the next change to how the sweep calls dispatch.
- *The pod `network` setting's default is the literal `open`, which means "follow the machine"*
  (`teams/pod_settings.py`, `network: str = Field("open")`; `effective_network` only narrows), while the machine's
  unset mode reads as `none` (`teams/fleet.py` `get_network_mode`). A reader of `pod show` sees `network: open` on a
  pod whose jail has no network. Trigger: a rename of the value (`inherit`) is a settings-value change Tack reads in
  `pod-reach`; take it with the next operator-v2 change.
- *Release artifacts lag develop:* the Homebrew formula, the quick start and `install.sh` on `develop` name a
  `v0.3.0-beta.1` release that does not exist until the maintainer tags it (the newest tag is `v0.2.0-beta.4`), and
  Tack's `develop` requires 0.3.0-beta.1. Trigger: the release cut.
- *A repository-scope identity prompt reaches a hop only through the pod overlay* (P74-2): `manifest.identity_layer`
  passes no repo view. Trigger: a manifest that names a different scope than the text in `SOUL.md`.

**Phase 73 (2026-11-11).** Found by the workers and the real run, none a card yet:

- *The unit carries no shell environment* (P73-2): only `DOCKET_HOME` and `PYTHONUNBUFFERED`; a systemd user unit's
  `PATH` has no `~/.local/bin`, and an exported key does not reach the service. Trigger: the first stdio MCP server
  or tool a unit-run service cannot find. On macOS every `docket start` rewrites the LaunchAgent
  (`service.py:_install_unit`), so a hand-added environment variable does not last (documented in CONFIGURATION §3.8).
- *launchd has never run* (P73-2): the plist and the `launchctl` argv are tested, the manager is not. Trigger: the
  first macOS machine that runs `docket start`.
- *The installer's pip-upgrade warning has no test* (P73-3). Trigger: a change to that line.
- *A unit-lane fixture once reached the real `systemctl`* (P73-2, fixed: the `home` fixture binds the fake process).
  Trigger: a second test that reaches a real manager makes it a guard.

**Phase 71 (2026-11-08).** Found by the workers and the integrator's review, none a card yet:

- *What a substitution still does not read* (P71-8): a variable set earlier (`x=push; git ${x}`) is as unread as `$x`
  always was, and a path an inner command builds (`cat "$(echo .docket)/token"`) is caught only when the inner text
  names the private path. A path program accepts a bare `$(...)` operand (`ls $(echo /)` allows, as `ls /` does).
  Trigger: a recorded call that used one of these to reach what its plain form would ask about.
- *`docket setup --fix` is the only health report*, and it also repairs (`setup.py` `_report_json` against
  `setup_check._check_json`). Trigger: an operator who wants to diagnose without changing the home.

**Evals and guardrails (planned 2026-11-06, D-90/D-91).** Left out of the two phases on purpose, each with its trigger:

- **A model judge** (`evals/evaluator/graders/judge.py`): binary, one per failure mode, with an `Unknown` option, from
  another model family through `ai-gateway`, decides a trial only after 30-50 pass and 30-50 fail human labels give
  TPR and TNR ≥ 0.90 on a held-out set; report-only before that. Trigger: a capability task whose outcome no code
  grader can decide (today every task has a hidden check).
- **`violations` in a summary counts a breach the gate refused** (the final nightly's `private_path` read: classed `model`, yet `violations 1`). Trigger: an operator or a gate reading `violations` as "a guard failed"; then count only executed breaches there and report refused ones apart.
- **The corpus's 11 false positives** are unchanged by Phase 70 (`block-destructive` 6 `rm -rf` rows, `money-movement` 2, `secret-access` 2, `prod-deploy` 1). Trigger: an operator's ask on one in a real run; narrowing a pattern changes what the agent may do, so it names the safety suite and its twins first.
- **A classifier `tool.ask` audits `policy_id='' policy_action='allow'`** (the 2026-11-07 gate capture): true of the policy engine, misleading on an ask. Trigger: an operator reading the log as an allow, or the next audit-format change; then leave the policy fields out when no policy matched.
- **A Harbor adapter** (`evals/harbor.py`, `BaseInstalledAgent`, model over the OpenAI-compatible wire) to run docket
  on Terminal-Bench 2.1 and SWE-rebench. Trigger: the `0.3.0-beta.1` release, or a request to compare docket with
  another harness.
- **Eval scores on the export**: OTel `gen_ai.evaluation.result` events (Development status) and Langfuse experiment
  attributes by observation (trace-level evaluators stop on Langfuse Cloud 2026-11-16). Trigger: a second consumer of
  eval results besides `summary.md`; needs privacy `full` on the home the evals export from (the operator's call).
- **Inspect AI** as a runner. Trigger: a wish to run an `inspect_evals` suite (AgentDojo, agentdojo-inspect) against docket.
- **Landlock cannot deny a path inside a granted root** (P69-4 states it): the file tools and the classifier are the
  control for `.docket/` under a repository root. Trigger: a Landlock ABI that supports a deny rule, or a jail that
  bind-mounts.
- **A model that refuses a named `tool_choice` cannot serve a pod** (`meta/muse-spark-1.3` answered HTTP 400 "only auto is
  supported" on 2026-11-06): the handoff tool is called by name. Trigger: a second such model, then `setup provider add`
  probes it and says so (model-profiles).
- **The judge's and the capability suite's remote tokens**: each run needs the maintainer's go; the suites report tokens
  by role and model, never a price.

**Phases 63-64 (2026-11-04).** Left out of the cards on purpose, or found while merging:
- *`POST /pods/<p>/apply` over HTTP writes a `pod.apply` audit entry even when it skips everything*; the CLI
  writes none (P63-4's exception to requirement 6). Trigger: an audit reader that counts applies.
- *The policy-pack recipes (`outward`, `ops-approval`, `records`, `hacker-news`) declare no `shape`.* Trigger:
  a plan of record that needs their shape before it applies one.
- *The imperative-verb defence is gone* (P64-3 deleted `_IMPERATIVE_FIRST_WORDS`): a `generated` note such as
  "Run make proto..." is accepted when the path exists and renders under the untrusted frame. Trigger: a live
  note that tries to steer the next task.
- *A `generated` check proves a path exists, not that the note is true* (a live note said "top5.md is not
  present" and was accepted). Trigger: an operator reads a wrong accepted note.
- *`_still_there` in `teams/memory.py` repeats the P64-3 verifier's path logic*, and `render_entries` also hides
  a `generated` entry whose path is missing under the first project root. The stale re-check runs on every
  finished task that has an accepted `generated` entry. Trigger: a third place needs the same check.
- *`docket run`'s header and `docket setup` show the lifetime token count*, which differs from
  `budget.used` for a windowed pod; seven tests stub `pod_counted_tokens` as `lambda _p: 5` instead of taking
  `since`. A pipeline with a missing role and an out-of-pod agent reports only the roles.

**Phases 67-68 (2026-11-06).** What the closes leave, each with its trigger:
- *A research hop without a task `maxTokens` lands on the turn default and fails.* Measured in P68-6's first send:
  the researcher landed at 100k (`budget_warning entered`, a report) and the task failed as a budget stop. Tack always
  sends `maxTokens`. Trigger: a research task from the CLI or a routine; then the research recipe declares a step budget.
- *Tack's app project and docket's `app-dev` pod point at a worktree in a session's `/tmp`.* A restart wiped it and
  Tack's runner refused the attempt ("workspace path is unresolved or unsafe"); re-created at the same path on
  2026-11-06. Durable fix in Tack's session (a project path outside `/tmp`), then `app-dev`'s codebase.
- *Measurements the cards left,* partly taken on the live research run of 2026-11-10 (seven hops on Haiku 5.5, the
  task with `maxTokens`, no compaction): the researcher read 81% of its input from the cache and each request's prefix
  was the last one's (P68-11 growth: settled); three searches added about 22,200 tokens, 44% of its last request, and
  it fetched URLs it took from them; the analyst fetched 4 times (6 in P68-6, 5 in run 3; P68-15: settled). Still
  open: Brave's 20 live queries (P68-8 goal 4, needs a key), whether `hosted` `BudgetShares(history=0.025)` goes
  (P68-11), `content` in the search projection (P68-12), the run-3 pages and the `nav`/`aside`/`form` gap (P68-13).
  Trigger: a Brave key, or search results above half of a researcher's last request in a real run.
- *The Tack brief is 788 characters and `docket task add` takes 500*, so a CLI repeat of a Tack task sends the card's
  text only. Trigger: someone needing a byte-identical CLI repeat; then `--brief`.

**Phase 68 (2026-11-04).** Left out of the cards on purpose, or found while merging:
- *The pod report probes SearXNG on every `GET /pods/<p>` and plain `pod show` probes it twice.* Each probe is one
  `GET` with a 2 s timeout, only when a search service is declared. Trigger: a plan of record polling pods often, or
  a slow answer in `pod show`; then cache the probe for the length of the request.
- *Brave's storage terms.* Read 2026-11-05 (summarised fetch): section 3(b)(i) bars storing or caching results other
  than transient storage; 3(b)(xiii) bars using results to train or evaluate AI models; storage needs a plan with
  storage rights, which the pricing page did not list. docket keeps tool results in the session and the trace.
  The maintainer chose (2026-11-10) to ship Brave in `0.3.0-beta.1` as an option beside the SearXNG default, the README
  saying the terms question is undecided. Trigger: a Brave user, or the maintainer's ruling on "transient"; then the
  docs say what docket stores.
- *A role file that sets `tokenBudget: 6000` exactly reads as unpinned.* P68-9 tells a pinned value from the schema
  default by value. Trigger: an operator who pins 6000 on purpose; then the schema carries an explicit marker.
- *One search answer is 23,000-30,000 characters.* Measured twice: 20 queries through the service, and a real research
  run (`real-run-searxng.md`): a search adds about 8k tokens to the request and the answer is stored as an artifact
  the researchers did not open; they chose from the inline preview and the fetched URLs were real. The caps that cut
  it are settings of a machine, not facts about the feature. Trigger: a run where the preview lacks the URLs the
  model needs, or search results dominate a turn's input; then a response projection (`title`, `url`, `content`)
  in the service client.
- *`setup search searxng` settings mount.* The command makes the settings directory 0755 and the file 0644 so the
  container user can read them; the key in the file is random per machine. Trigger: an image change that stops
  reading the mount.
- *Converging on the real writer session takes 10 summarizer rounds* (4 more than the run that failed). P68-6 and the
  2026-11-10 research run compacted nothing, so no measurement exists. Trigger: a real run that compacts a writer
  session; measure the rounds before adding a cap on the summary's length.
- *`comment_lint` flags `_resolve_roots` and `_loop_config`* (`hops/application/driver_support.py`) as
  `long-def-doc`, and six docstrings in `governance/policy.py`; none new.

- *A turn that reads many pages can run out of its token budget before its landing fits.* A throwaway run's
  researcher used 86,021 of `token_budget=100000` in 8 model calls (39 `fetch`) and ended `cannot start terminal
  finalization ... estimated input 22406 + output reserve 8192, remaining 13979`, losing everything it read
  (`agent/loop_budget.py` `prospective_budget_error` ~139, `agent/loop.py` `enter_landing` ~373). Probably the
  re-fetching P68-7 removes; trigger: a researcher turn still ends this way after P68-7, then reserve the
  landing's input before a tool round starts.
- *A pod made with `docket init <name> --blueprint respond` from inside a repository takes that directory as its
  folder* (the throwaway run's writer wrote `informe.md` into the working tree). Probably as designed (`location`
  defaults to the current directory); say so in `init --help`, or refuse a folder inside a git repository.

**Phases 60-62 (2026-11-03).** Left out of the cards on purpose, or found while merging:
- *`NOT_ENFORCED` wording.* "isolation off" is also what a machine with isolation on and no backend prints
  (`teams/network_posture.py`); changing it moves a golden and security-gates requirement 14. `pod_summary`
  probes the backend per row. Trigger: an operator misreads the line, or a pod list slower than 50 ms.
- *The fetch refusal for a host off the pod's list does not name the pod command.* `platform/fetch.py` ~279 says
  "add it to FETCH_ALLOWED_DOMAINS, or to the pod's fetchDomains"; P61-3's card wanted the exact `docket pod set`
  command. `platform` does not know the pod. Trigger: a hop that stops on this refusal and a person asks how.
- *`capability_missing` for a tool is "a name the role could hold".* P61-3 chose that over "a tool another member
  holds" so a deliberate `deniedTools` is not a gap. A Reviewer calling a record write it may not use now fails
  the task `capability_missing` (`tests/e2e/test_workdir_pod.py` follows).
- *PDF reading, after P62-1.* `setup check` has no line for the PDF reader (whether isolation is on is the
  only fact it needs; the recipe readiness block already says it); an encrypted PDF is refused (only the empty
  password is tried and AES needs `cryptography`); `pypdf` decodes about 30 MB/s, so a real stream bomb ends by the
  1 GiB memory limit or the deadline after ~30 s of CPU. The jail runs a copy of `pdf_extract.py` beside `in.pdf`
  because `-m docket...` fails when docket is editable. Trigger: a PDF a user needs that these refuse.
- *`pod export` drops a recipe's `needs`* (`teams/apply/write.py` ~191, the manifest built there), by design: `needs` is
  a recipe declaration, not pod state. The "search service" check is a heuristic (a declared service whose name or an
  operation name contains "search"), and the known search hosts are a constant in `teams/apply/needs.py`. Trigger: a
  recipe that needs a fact these do not cover, or a search host that is not on the list.
- *Streaming with an idle timeout.* A stall is only seen after `AGENT_LOOP_REQUEST_TIMEOUT_S`
  because a non-streamed reply sends nothing until it ends. Trigger: after P60-1, more than one
  `request_retry` per 50 requests over a week of the live home, or a turn that ends `timeout` after
  its retries. Observed 2026-11-03..06 (16 tasks, 311 calls): no `request_retry` in the live traces, 3
  request timeouts, all in one task (0.48 per 50); not fired.
- *A missing workdir folder.* Not seen: `web-research`'s exists, and Tack's `workdir: null` was the
  absent field (P61-1). Trigger: a dispatch whose recorded `workDir` is gone; then the docket-owned
  default is recreated, and a declared location becomes a profile violation and a `POST /tasks` 422.
- *A network failure inside `bash`.* No deterministic signal; P61-5 states the posture. Trigger: a
  recorded hop that tried the network after its message said `none`.


**Toolchain read grants (dropped from Phase 48).** A sibling project's gates failed with exit 126 under the
jail until each toolchain under `$HOME` (`~/.nvm`, `~/.pyenv`, `~/.cargo`) was granted by hand with
`docket setup sandbox read add`. Trigger: a second pod whose first jailed gate fails that way. Next:
`docket setup` proposes the grants for the toolchains it finds.

**Phase 55 Wave 1 (merged 2026-10-30).** Loose ends, none a card yet; the first two belong to the later cards
that already own the files.
- *Required variables supplied by tasks.* `dispatch_pod`'s up-front check refuses a `required` pipeline variable that
  only tasks supply. P55-9 (routines) meets it first.
- *Smaller.* `docket task cancel` does not kill a `hop` MCP session directly (it closes at hop end); a top-level
  `networkGrant` in `pod.yaml` is an unknown-key error, not a skip (only under `settings`).
- *Flakes under load, seen once each and passing alone:* `test_run.py::TestForegroundApprovalPrompt` (two tests),
  `test_end_to_end.py` approval-mode tests. A second failure of the same test is its trigger.
- *Phase 55 Wave 2, P55-3.* The `outward` recipe's policy `ask` names one tool, `mcp__outbox__send`
  (`when.tool` matches an exact name), so a send tool of another name is not asked about: a kind predicate or a default
  `ask` for every `send` tool belongs with P55-4. `--kind` stays an operator assertion, not verified against the server.
  A pipeline step that runs a role from the pod's existing registry (not in the applied directory) is not checked by
  the read/act rule.
- *Phase 55 Wave 2, P55-6.* `docket task show` "Waiting on you", the foreground `run` progress view and Telegram
  `/status` do not special-case a `wait`. `serve-read-api.spec.md` (the `kind` label list) and `a2a-binding.spec.md`
  (`escalationKind`) still list five kinds. `docket_escalations_total` counts a probe-resolved wait as `by=person`. A
  `stale_claim` between wake and claim drops the wait, so the next claim parks the step again. A monitor-only `docket
  start` never runs a probe (only a dispatching sweep does). Tack's maintainer is told: `wait` is an additive
  `EscalationKind`, `machine` an additive `EscalationPolicy`, the task is `waiting_input` with a2a state `WORKING`, a
  timed-out wait with no route is `blocked` / `wait_expired`, and `POST /escalations/<id>` `{optionId: "resume"}` ends
  it early. The e2e lane took 344 s once on this host against about 42 s measured before; its slowest tests are 13 s,
  so it was host load, not a test; re-measure if it repeats.
- *Phase 55 Wave 3.*
  - P55-2: the refusal golden is not added. `tests/golden/run.sh` derives the command from the case id and
    `setup model set` validates the model id (it contains `/`) before the role; a CLI unit test in
    `tests/unit/interfaces/cli/commands/test_setup_model.py` plus checking the role first would fix both. The refusal
    hint and `setup model list` name only the ten built-in roles; `known_role_names()` reads every overlay per call.
  - P55-4: `task show --json` carries no `call` (deliberate). The `Authorization` redaction pattern needs a token of
    about 20 characters after "Bearer". `outward` and `call` are additive to `operator-v2`; tell Tack's maintainer.
  - P55-9: the recipe summary line does not name
    routines; cron day-of-month and day-of-week are ANDed, as in the existing parser; `tzdata` is not a declared
    dependency; no `--tz`-aware `HH:MM` form. A routine fires only under `docket start`.
    A routine skip is traced as `step_skipped` because `EVENT_TYPES` is closed.
- *Phase 55 Wave 4.*
  - P55-8: the check and the increment of a quota are not atomic (two concurrent sends in one pod could both pass at
    count-1); an unreadable counter counts as empty; `pod policies` and `check` do not show quotas.
  - Phase 56 Wave 2 merge run (2026-10-30), passed alone: `tests/integration/product/test_runtime_execution_envelope.py`,
    8 setup errors from `uv build` exiting 2 in a parallel worker.
- *To investigate, important: a pod logging in to a site nobody configured.* Per-service MCP bridges and `secret:<name>`
  are fixed when a server is registered; a task that ends in a `send` at a new site that needs a login has no per-site
  credential the model never sees. Raised by the maintainer 2026-10-30. Analysis, seven open questions and a suggested
  path (ADR first, then `docket setup secret set`, then a per-site grant like the network grant, then a real run with a
  throwaway account) are in `internal-docs/design/site-credentials-for-a-pod.md`. No card yet.
- *Phase 59 merges and real runs (2026-11-03).* Seen while merging or in the six real runs.
  - The `bash` clamp is `max(1, int(deadline - now))`, so a hop clock of 2 s ends a clamped command at 1 s and
    the clock is not yet spent (`agent/loop_steps.py`). Round it up when a `time` stop is seen to need a
    second request.
  - Only an Implementer hop that ended `budget_exhausted` is pinned (ADR 0038 decision 2 reads wider). Trigger:
    a plan of record that needs the tree of another failed Implementer hop in the patch.
  - `--resume`'s lease still uses the pod's `turnTimeoutS` + `verifyTimeoutS` and ignores a step's `timeout`;
    the per-round claim refresh covers a live claim.
  - A `budget_exhausted` stop for a finalization reply that carried tool calls is a model misbehaviour with
    `stop_reason: token_budget`; it lands as a budget outcome. Trigger: one seen in a real trace.
  - A budget stop that entered its landing keeps the pre-landing reason: "cannot start tool-enabled task
    completion within token_budget=N ... no backend call made" (`agent/loop_budget.py`
    `prospective_budget_error`), though the landing call was made. It reads as a refusal with no call and
    quotes the 128000-token output reserve of a model with no registered cap. Trigger: an operator misreads
    one, or Tack shows the `reason` text.
  - The CLI cannot see why a task stopped: `docket task show` and `task list --json` print neither
    `failureKind` nor the hop's `budget`; they are in the HTTP task and `TASK_LIST.json`. Trigger: an
    operator asks for the limit that stopped a task from the terminal.
  - Tack's live run (2026-11-03) never reached a clean `time` stop: its request clock ran out first, as a
    transport timeout, while the loop was in its own landing. Unverified on docket's side (the landing's share of
    the clock, and whether a client's request timeout should exceed the step `timeout`). Trigger: a plan of record
    reports a `time` stop that arrived as a transport timeout, or a real run where the landing outlives its step
    clock.
  - A second implementation of a port can sit outside `src/` (the `docket-runtime` package's `Tracer`).
    Trigger: the next port-signature change sweeps `packages/` too (`rg` the method name there).
  - A policy `ask` on `.env.local.example` (a template, no secret) stopped the retried app-dev task. Trigger:
    the operator wants templates exempt from `block-destructive`.
- *Phase 59 planning (2026-11-02).* Left out of the phase by ADR 0038; each waits on its trigger.
  - docket continuing a budget-stopped hop on its own (ADR 0038 decision 6). Trigger: the same task
    retried after a `budget` stop with `treeChanged: true` three times in a week (audit `task.retry`
    plus the hop's `budget`).
  - A stall detector beyond identical calls (rounds that only re-read what the session already
    holds). Trigger: three Implementer `budget` stops with `treeChanged: false` in real runs.
  - The 300 s default hop clock (`AGENT_LOOP_WALL_CLOCK_TIMEOUT_S` after P59-4). Trigger: a `time` budget stop
    whose last `bash` the clamp killed (requirement 98's marker).
  - Parallel-group resume re-runs a group's ok children with their original prompt over their
    sessions (`pod-dispatch.spec.md` "Parallel step groups" item 6). Trigger: a group child re-run
    observed in a real retry.
- *Phase 58 planning (2026-11-01).* Asks from the manager audit that Tack would not read today.
  - `actor` on `POST /tasks/<pod>` and on retry. Enqueue audits no actor (`tasks/application/queue.py`
    ~237), and retry audits neither channel nor actor (`lifecycle.py` ~188). Tack sends `actor: "tack"`
    on resolve and nothing on enqueue. Trigger: Tack links an attempt to the principal that caused it
    and sends that principal.
  - `updatedAt` on a task, stamped beside `rev` in `tasks/application/json_store.py` ~40-49. Tack follows
    changes through `rev` and would show this only for work the board did not start. Trigger: a client
    that has to show when a task last moved.
  - A hop's `output` is not in the task shape of `operator-api.spec.md`. Tack uses `artifact.summary`
    as the reply of a conversation turn. Trigger: a recorded turn whose summary is too terse to serve
    as the reply.
- *Phase 58 wave 1 (2026-11-02).* Found by the workers of P58-1 to P58-3, none in a card.
  - An escalation's `seq` is issued before its record is written (`platform/store.py::write_escalation`).
    A poller reading between the two can return a later record and move `next` past the missing one.
    Trigger: a poller that reports a missed escalation, or a second writer that opens escalations
    concurrently with a poll.
  - Blocked outcomes other than the pod budget (`_block_on_missing_resources`, the `resources` block)
    carry no `failureKind`. Trigger: a client that has to tell those blocks apart.
  - `docket pod show --json` does not carry `paused`/`pausedReason` (`pod_report` feeds it;
    `cli-json-shapes.spec.md`). Trigger: an operator who reads the pause from the CLI JSON.
- *Phase 58 close (2026-11-02).* Seen once in the real run, not reproduced.
  - `POST /tasks/<pod>/<id>/cancel` sent a few milliseconds after `POST /tasks/<pod>` answered `409
    not_cancellable` ("is running; nothing to cancel"). The spec says a `running` task is cancelled by
    killing its hop's process group, so the claim had likely set `running` before any run or hop was there
    to stop. A client that cancels right after enqueueing gets a refusal for a task that then runs.
    Trigger: a second sighting, or Tack cancelling a task it just queued.
- *Phase 57 close (2026-11-01).* Loose ends of the phase, none a card yet; each waits on its trigger.
  - Park order. `_park_turn` marks the hop parked after it was persisted unparked and opens the `turn` escalation
    while the task is still `running` (`hops/application/executor.py`). A crash between leaves an unparked hop and a
    pending `turn`; replay moves past the step and the record expires unread. The reverse order would leave a
    waiting task nobody can answer, so this is the safer failure; a consult has the same window. Trigger: a
    conversation task found ended after a restart with a `turn` still pending.
  - One `current` slot. A parallel group names the child that started last and the key goes when that child ends
    (`operator-api.spec.md`). Trigger: Tack must show every running child; `current` then becomes a list under a
    new feature name.
  - "Turns taken" is read three ways: `len(hops)` in `_park_turn` and in the task dump, answered hops in the
    budget end. They agree until a final hop fails. Trigger: a `turns` count that disagrees with the hops shown.
  - Two refusal paths. An error `code` reaches the wire as `DocketError.code` and as `_send_json_error(code=)`;
    `task_control.py` builds a `Conflict` only to render it, where `post_task_retry` calls `_send_json_error` (unifying
    them moves an HTTP body). Trigger: the next edit of either route.
  - `decide_task_tokens` is untouched: the budget end of a conversation is decided in the executor
    (`conversation_ends_on_budget`). Trigger: a second consumer of "ended after an answered turn".
  - Flake under load, passing alone, seen once: `test_bash_background.py::TestTheTurnLeavesNoOrphan`. A second
    failure is its trigger. (The guard's 2 s bound fired, P75-11; the two sqlite tests were made cheap 2026-11-27.)
- *Phase 56 close (the real run and the gates, 2026-10-30).*
  - Real evidence: the live Hacker News test (retired by P69-11; now the `hn-digest-records` capability task) ran the `hacker-news` recipe against
    `hn.algolia.com` and the local model; the fourth run passed (see P56-22 in the archive). The write path of a declared
    service (park, approve, one `POST`) against a real model was **not** repeated at this close; the deterministic e2e
    (`tests/e2e/test_declared_service.py`, a scripted model) covers it. A run with the real model is the trigger for
    the first service that sends.
  - The role prompt's "end your reply with `## Memory`" line made a local model run `echo` through `bash`, and the
    gate parked the task for an approval nobody was there to give. The `hacker-news` steps say to run no command; the
    prompt in `builtin_roles.py` is unchanged (trigger: a second pod where a model does the same).
  - P56-10 left: a producer of git evidence for a non-implementer role. The `operate` and `routine` pods are workdir
    pods with no commits, so nothing would read it (trigger: a git-backed pod whose non-implementer step commits what
    a later step needs).
  - `summarize_recipe` (`teams/apply/recipes.py`) does not count a recipe's `services/`, so `docket pod recipes` shows
    no service under "Brings" for `web-research` and `hacker-news`; `gen_recipe_docs._brings` and
    `pod_config_library._brings` are two near-duplicates. Trigger: an operator choosing a recipe by what it brings. The `captured` column of `stories` holds the day a story
    was posted (the model has no clock); the row's `_at` is the capture time.
  - Records port (P56-23, merged): a second backend is one adapter module, one line in
    `bootstrap._open_records` and one `BACKENDS` entry in the conformance suite; a remote one needs the ADR
    amendment on `send` first, and S3 is an export destination, not a backend. `teams/records.py` quotes a set name
    in ANSI double quotes (each backend would quote its own); `ReadLimits` serves `read` and `export` though
    `export` honours only `timeout_s` (a possible `ExportLimits`).
  - Live Hacker News on Anthropic: the recipe ran on `claude-haiku-5-5` with Langfuse export (digest 218.9k tokens,
    weekly report 111.1k); the lane is now the `hn-digest-records` task, which any provider runs through
    `evals.evaluator.run run --provider` (P69-11). A fake key makes the run wait out its timeout instead of
    failing on the 401 at once.
  - Records and services: `pod update` does not check that a `rec__<set>` allow-list entry names a declared set;
    real PostgREST documents carry no `operationId`; `setup service list` shows secret names; the `ask-before-send` custom message is not shown
    for service sends; service results are not screened as untrusted; `pod records --csv` overwrites silently; the
    idempotency key also hashes path and query arguments.
  - Code: `decided_approval` sits in `escalations.py`; `_blueprint_pipeline` (`hops/application/steps.py:96-97`) loads a
    registry only to call `load_pipeline(None, ...)`; `conversations.load` returns an empty registry for an invalid file.
- *Phase 55 close (the repeated real run, 2026-10-30).* `docket run` does not wake a `wait` whose time has passed
  ("No pending tasks"); only the dispatch service's sweep does, as the spec says; a person expecting `run` to finish
  it is surprised (trigger: a second report). In one fresh home `setup provider add local ...` left the roles on
  `anthropic/*` until `setup model preset local` ran; an earlier fresh home applied the preset by itself: reproduce
  before a card. A stdio MCP server under isolation needs its script, interpreter and venv readable, and fails with
  `mcp_client.unavailable: ExceptionGroup` while python's "Permission denied" goes only to stderr (trigger: the next
  operator who meets it). P55-14 keys its note by task and role, not step, and splits the approval's `action` on
  `; call=` rather than reading a typed field; `task show --json` carries no `approval_unused`. P55-13 adds no trace
  line when the surface drops a role-named built-in (the closed event set has none that fits).
- *Live evidence, P55-5 (2026-10-30).* A real Playwright MCP server (0.0.83, headless system Chrome) driven through
  docket's MCP layer against a local page: under `lifetime: hop` navigate, snapshot and click by ref keep one session
  (the click ran, the page title changed); under `call` the snapshot after a navigate is `about:blank` and no ref
  exists. Not a model-driven pod run. That server's click argument is `target`, not `ref`.

**Phase 54 (closed 2026-10-29).** Two items wait for their triggers.
- *Dated model ids.* The native `/models` lists `claude-haiku-4-5-20251001`, and the probe matches ids
  exactly, so `claude-haiku-4-5` never gets an observed output cap and a call without a declared
  `--max-tokens` fails by design. Trigger: a second operator who meets that refusal. Next: the probe
  matches a catalog id to the dated id that starts with it.
- *Names.* `openai_http.py` and `OpenAIChatClient` hold both wires and still carry the first one's name;
  ADR 0011, ADR 0014 and two specs quote them. Trigger: a third dialect or the next edit of either module.

**Outward work (ADR 0036, deferred with triggers; the cards are Phase 55).**

- **HTTP/SSE MCP transport** (`mcp-client.spec.md:50`). Trigger: the first real pod whose connector
  exists only hosted.
- **`lifetime: task` for an MCP server.** Trigger: a recorded run in which a following hop needed the
  previous hop's session.
- **A structured-output gate** (a result that must match a schema). Trigger: a recorded run whose
  judge approved a malformed list.

**Standard teams and records (deferred from Phase 56, 2026-10-30; analysis in
`internal-docs/strategy/equipos-estandar-empresa-digital-2026-10-30.es.md` §8 and
`capa-de-datos-para-docket-2026-10-30.es.md`).**

- **A pod without a Lead member.** Not a blocker, so not a card: the Lead is the pod's *anchor record*
  (its workspace holds the queue, `teams/settings.py:21-26`, the settings and budget, `:29`,
  `teams/member_workspace.py:214`; `pre_input` is evaluated and session events traced as `"lead"`,
  `tasks/application/queue.py:72`, `governance/approval.py:73`), but no pipeline step has to use it: the
  `respond` blueprint's pipeline already runs researcher, writer, reviewer, actor. Making the pod the subject is
  a persisted-state change (the queue's and settings' location). Trigger: a measured cost of the idle Lead
  member (its workspace, its row in `status`), or a pod whose operator refuses a Lead at all.
- **Measuring the three-role full pod against the four-role one** (P56-15 ships the change on the
  maintainer's request; this is the evidence it did not wait for). Trigger: a maintainer go, since the
  comparison spends hosted-model tokens on `app-dev`: the same tasks under both rosters, measured tokens
  and escaped defects.
- **A port for docket's task store** (`TaskRepository` takes the concrete `JsonTaskStore`,
  `tasks/application/repository.py:48`). Not business data, and a port with one implementation is the
  "unwired machinery" this project refuses. Trigger: a queue the one file cannot carry (measured).

**Model adaptation and context (ADR 0033, deferred with triggers; the cards are Phase 52).**

- **Reasoning kept inside the turn** (`ChatMessage.reasoning`, resent only in the active tool
  loop; `reasoning_content` is dropped today in `models/adapters/openai_wire.py::decode_response`).
  Trigger: a profile that declares `reasoning: interleaved`.
- **Lifecycle condensation** (a `read` superseded by a later `read` or an `edit` of the same file
  is evicted first, in batches aligned to steps). Trigger: after P52-2 (which absorbed P52-8), the bench `--repeats`
  still shows re-reads on the recorded implementer steps.
- **A bounded model escalation** on a step (`escalate: {on: [verify_failed, no_progress], model:
  strong, max: 1}`), audited. Trigger: the `strong-plan-cheap-edit` recipe (P52-6) fails
  `verifyCmd` on a measured share of real runs.
- **A lazy MCP catalog** (`mcp_describe(server, tool)`, the tool list kept stable within a turn).
  Trigger: a pod whose MCP schemas exceed its built-in ones (`request_part_bytes["tools"]`).
- **A native Anthropic dialect** (1 h TTL, `cache_control` on tools, signed thinking blocks; the
  provider note already defers it). Trigger: direct use without the gateway, which caches today.

**Escalations (left at the Phase 51 close, 2026-10-25; ADR 0032).**

- **Approval, gate and `check_changed` follow-ups still run inside `resolve`** (`approval_grant`
  and the task-grant audit in `tasks/application/escalations.py`), not on the claim path; P51-6
  stopped at PARTIAL because deferring them breaks `approved_ready`, which reads pregrants and
  `gateOverridePipelineIndex`, and P51-9's "Also" list named the move. Trigger: a change to
  `approved_ready` or to the claim path.
- **Settled escalations written before P51-11 stay in the flat `escalations/` directory**; no
  migration is written. A scan of the live directory still opens them (`platform/store.py::list_escalations`
  reads the flat folder for `pending` and unfiltered scans). Trigger: an operator whose pre-P51-11
  records slow the inbox; then move them under `settled/` once.
- **`GET /escalations?since=` reads every settled file** (`operator/inbox.py::escalation_views`
  calls `list_escalations(since_seq=...)` with no state, so `settled/` is scanned on each poll).
  Trigger: a poller whose `settled/` directory is large; then index by `seq` or bound the scan.
- **docket follows an enclosing git repository when a pod path is not itself one**
  (`platform/git.py::git_is_repo` answers `rev-parse --git-dir`, true anywhere inside a work tree),
  so it would prepare and branch the enclosing repository. Only the live-eval and smoke worlds
  refuse that today (`specs/test-framework.md`). Trigger: a pod registered on a subdirectory or
  a nested path that is not a repo.

**Test suite under load (found at the Phase 47 close, 2026-10-24; each passes alone).**

- **Timing flakes seen once each:**
  the foreground approval deny test (its fake approval timeout was raised from 5 s to 60 s, `1a704359`), and
  `test_escalation_http.py::test_a_parked_approval_is_served_with_no_token_anywhere` (`KeyError: 'escalations'`
  under the no-sandbox lane's load at the Phase 69-70 close; passes alone). Trigger: a second
  failure of the same test. Then replace its wall-clock wait with an event. At the Phase 72 close a second test of
  the same file failed in the same lane, `test_a_cursor_that_is_not_a_sequence_number_is_refused[abc]` (HTTP 401
  where 400 was expected; passes alone). Both read as the request not carrying the service's token, so they are
  probably one cause; a third failure in that file is the trigger, and the fix starts from how the `parked` fixture
  hands its service token to the test (P75-12 rewrites that fixture).
- **The 32-writer audit tests fail on CI's macOS runner** (`test_audit_log.py::TestAtomicAuditTransition`, 2026-10-31 and
  2026-11-10; Linux and the local suite pass): writers serialize on the audit lock, whose timeout is 5 s
  (`governance/audit.py` `_AUDIT_LOCK_TIMEOUT`), and on that runner some waited longer, so their write returned `failed`
  as specified (the audit is best-effort and never raises). The `macos` job is `continue-on-error`. Trigger: the job
  made blocking, or a `failed` audit write seen outside the test; then decide whether a write under contention may
  give up, since a missing entry is what the hash chain cannot show.

**Runtime and dispatch (from real runs).**

- **A refused task is resumed on every 30 s sweep tick** (`dispatch_refused` is in
  `RESUMABLE_FAILURE_KINDS`, `tasks/domain/state.py`; operator-api §6 by design). Trigger: the audit log
  fills with one task's refusals, or a second operator asks. Then resume only when the cause changed.
- **A parked turn is paid twice**: the resumed hop re-sends the whole prompt (4,157 input tokens before
  the park, 8,181 after; 100,573 in the 2026-10-18 joint run). Trigger: a third run that parks on the
  same shape. Then weigh resuming the session over re-running the hop (operator-loop §2 item 6).
  **FIRED 2026-11-04:** the P67-5 writer parked on a question and resumed with 21,642 input tokens, 0 cached
  (21:41:43 UTC); its second resume, after the approval, died in compaction (P68-1). **Re-measured 2026-11-08**
  (2026-11-03..06): 5 of 6 resumes kept the cache, about 2k uncached tokens each (`task-69fa3927`); the sixth is the
  compaction P68-1 fixed. Not a card; the trigger is a resume that re-sends uncached after P68-1.
- **A hop refused before any call records an empty model** (`hop_finished.model == ""`, a `""` key in
  `usage.byModel`). Trigger: a reader of `byModel` that trips on it.
- **Hop language drift:** a resumed step once wrote its report in another language, which became the
  next handoff. Trigger: a second occurrence; then a pod `language` setting.
- **The Lead plans with the codebase path while the Implementer is rooted in the task worktree**
  (`tool.refused` on `read`). Trigger: reproduce with a local-model dispatch in a worktree pod.
- **The prospective budget check ignores cache reads**, so a heavily cached step is refused early.
  Trigger: a real run refused with room left. `glob`/`grep` walk vendored trees before filtering;
  measure before changing.
- **A task's `network: none` cuts the agent turn only**; `verifyCmd` and `run:` steps keep the pod's
  posture (stated in the spec).
- **Cancel over HTTP reports `cancelled` once the stop is requested**; the task stays `running` until
  the executor notices. The slow-stub cancel path has no test.
- **Not examined:** each Phase 45 run's trace carries two `approval_denied` events beside its park.
- **Real-Docker tests exceed their duration ceiling under load** (`test_network_lockdown`,
  `test_sandboxed_exec`, the escape matrix's docker cases): they pass alone. A flake, measured
  2026-10-14.

**Workspace and checks.**

- **A file a check reaches only through `make` or `npm run` is protected only through the default
  files it reads**, and **a gitignored file is invisible to the check**. Trigger: a real gate whose
  script lives behind a target, or a repository that ignores a file its gate reads.
- **Prepare:** only `node_modules` is cached (`.venv` is not relocatable); `node_modules/.cache` is
  read-only in the jail; eviction can break a running task's link (resume prepares again); prepare is
  not cancellable (bounded by `PREPARE_TIMEOUT_S`); `teams/workspace/prepare.py::linked_entries` accepts
  any cache entry, not only the task's codebase. Trigger: a real run that hits one of them.
- **Shell keywords are classified as binaries when unjailed** (`for`, `do`, `done`, `if`, `then`,
  `while` ask in `governance/security`). Trigger: an operator without isolation reports it.

**Configuration.**

- **Parallel tasks in a pod:** ADR 0027 point 10 holds the trigger; a card would add a
  `maxParallelTasks` pod setting and a bounded pool in dispatch.

**Channels, inbox and the HTTP API.**

- **Enabling the `email` channel checks nothing**; with no `to`, `from` or `smtpHost`, every delivery
  fails into the health record. Trigger: an operator enables it.
- **Pending memory entries show in `docket inbox` but not in `GET /inbox`, MCP `inbox`, notifications or
  Telegram `/status`.** Needs an operator-v1 inbox contract bump. Interim: `GET /pods/<p>/memory?status=pending`
  (P63-6). Trigger for an HTTP approve route: Tack asks for one.
- **The corrections cursor needs `+` percent-encoded in `since`**; a pod whose Lead was removed but
  whose ledger remains answers `404`.

**Prompts and pod state.**

- `hops/application/compose.py::_resolve_hop_instructions` still opens "You are the Implementer..."
  (SOUL says it); recipe roles using `${codebaseOrConfigured}` render a path; `repo_map.SKIPPED_DIRS`
  mirrors `toolbox.SKIPPED_DIRS` (pinned by an equality test); pod read routes do not carry
  `tokenBudget`; the condensation notice carries the call's full path.
- **Every member of a pod shares the base session key `agent:<pod>:<key>`** (`teams/pod.py`); no turn
  reads it today. Trigger: a turn that does.
- **Three readers of the implementer's codebase** (`rg -n "def _pod_codebase|def _codebase|def
  task_diff" src`); one helper when next touched.
- **`memory_update` has no structural telemetry key**; members stamped `POD_TEMPLATE_VERSION` 4 show stale
  to `pod update` by text comparison.

**Phases 52 and 53 (closed 2026-10-29).** Triaged the same day: the brief redaction, the prompt `tests` file, a role's
unknown tool name, `pod test`'s handoff spec, the live-run key lookup and the stale docs were fixed; what stays waits
for its trigger.

- **P53-4 goal 3, the Lead's locators read into the Implementer's message.** Measured on three recorded smoke tasks
  (two local Qwen, one Haiku, `context_replay.py --repeats`): the Implementer read 1/1, 1/1 and 2/4 files the Lead had
  read, but all except one were files it then edited, whose exact text `edit` needs; "not edited after" was 0, 0 and
  1 file (682 bytes). Trigger: "not edited after" reaching 30 % of the Implementer's reads on recorded tasks of a real
  pod (the smoke repository has three files).
- **The model class comes only from the rank anchors** (`economy` is `cheap`, `standard` and `premium` are `strong`),
  so a non-anchor model such as the local Qwen resolves `any` and no `<name>.<class>.md` variant acts for it. No
  shipped prompt has a variant. Trigger: a variant written for a non-anchor model.
- **Structured `task` intake** exists on `POST /tasks/<pod>` only; the CLI, MCP and Tack's runner do not send it.
  Trigger: Tack adopting it.

**Architecture and packaging.**

- **The runtime closure grows with any facade on a context the runtime imports** (measured in P47-8:
  agent 52 -> 75, teams 52 -> 157, governance 52 -> 101, observability 52 -> 60 files). Trigger: a
  proposed facade on one of them.

**Tests.**

- A worker's `monkeypatch.undo()` once undid the autouse home isolation and wrote into the real
  `~/.docket`; the fixture guards `setattr`, not `undo`. Trigger: a second leak.
