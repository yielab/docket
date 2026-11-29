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
> **Phase 77 closed 2026-11-28** (D-94, ROADMAP §5.5; ten cards, not pushed): the recipe library is neutral to
> language, model and business, the Researcher and the Analyst hold no shell, and a cut tool result is kept whole in
> every pod. **Phase 78 is open**: a pipeline step checks a pod's records with a query, and five jobs outside software
> ship on it (`extract`, `watch`, `review`, `produce`, `reconcile`), each with a recorded run on a hosted model;
> P78-7 (`upkeep`) waits for a repository and two scheduled weeks.
> **Phase 76 opened 2026-11-27** (the maintainer's request after the console audit of that day; no new decision):
> the console voice. One card wrote the rules (a wordmark, six colour roles, text that fits the terminal) and seven
> applied them by file owner; a second wave the same day (P76-11 to P76-16) gave a screen four zones in one order and
> a few drawings. P76-1 to P76-8 and P76-10 to P76-18 are done and committed (not pushed). P76-9 waits for
> a choice. Its cards are the second active section below.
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

## ▶ PHASE 76 ACTIVE — WAVES 76-A to 76-C · the console voice: one brand, text that fits, no noise (eighteen cards)

> **Trigger:** the maintainer's request of 2026-11-27 (apply every recommendation of the console audit of that day,
> with a brand and a colour and text discipline of docket's own). The audit ran a new operator's journey in a
> throwaway home under a 100-column pseudo-terminal, two real runs included, and recorded eighteen findings (H-1 to
> H-18) with a capture each; the cards below quote the observed output they change. No new ADR and no contract
> version bump: `--json` shapes, exit codes and HTTP API 6 stay byte for byte, only human text moves.
> **The rules every card applies** are written once, by P76-1, in `specs/api/cli-interface.spec.md` "The console
> voice": the wordmark, six colour roles, one header form, one key/value form, one table, short ids, relative
> paths, counted nouns, one token format, local clock times, `—` for an unset value, and text that wraps at the
> terminal's width on a terminal and never when piped.
> **Waves by file contention:** wave 76-A is P76-1 alone (every other card calls what it adds). Wave 76-B is P76-2 to
> P76-8 in parallel, no source file in common. All of them amend `specs/api/cli-interface.spec.md`, each only the
> section of its own commands and never the version or date lines: the integrator moves the version once.
> **Wave 76-C** (the maintainer's review of 76-B the same day: still saturated, priorities mixed, and room for some
> drawing): P76-11 alone gives a screen its four zones and `ui` its drawings, then P76-12 to P76-16 in parallel, no
> source file in common, apply them.
> **Integrator-owned:** `tests/golden/cases/` (regenerated once, after wave 76-B, with a reviewed diff),
> `docs/commands.md` (generated), `tests/guards/console_voice_baseline.txt` (shrinks only), `TODO.md`, `ROADMAP.md`,
> `README.md`, `CHANGELOG.md`, `docs/assets/`. Workers: Sonnet, each in a worktree made by hand from `develop`'s
> head, own `DOCKET_HOME` and temp directory; none calls a model endpoint.
> **A worker's check of what a person sees:** plain mode is what the tests and goldens read, so every card also runs
> its commands once under a pseudo-terminal (`script -qefc "stty cols 100; uv run docket <cmd>" /dev/null`) in a
> throwaway home and reads the result at 100 columns: no line cut mid-word, no absolute path where a relative one
> says the same, no full UUID.

### P76-1 — The console voice: a wordmark, six colour roles, text that fits the terminal

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** L · **Wave:** 76-A (alone)
- **Done:** `ui` gained the `brand` role, one `header`, `fields`, `note`, `styled`, `unset`, a `guide` that knows whether
  setup is done, and a console that wraps at the terminal's width only on a terminal; `render/text.py` holds the seven
  value formatters; `contract.ask` answers no on end of input. The integrator moved the three colour reads of the
  environment to `kernel/terminal.py` (the kernel-adoption ratchet and the generated environment table both hold), made
  `text.short` cut a run id like a task id, and moved the prompt tests to `test_contract.py`.
- **Trigger (observed, audit H-11, H-14, H-17, H-18):** `ui.console` is built with `width=10_000` and `soft_wrap=True`
  (`interfaces/cli/render/ui.py:22-28`), so on a 100-column terminal the terminal cuts long lines mid-word (`pod show`,
  `log`, `task show`, `run`). `ui.table` styles every cell of a column bold (`:128`, `style="bold"` on the column), so
  the whole `docket setup` table is bold. `header` prints `docket · Pod x` with a name and a bare bold title without
  one, so screens carry the name four different ways. `is_plain` ignores `FORCE_COLOR` and `TERM=dumb`. There is no
  shared formatter for a count, a token figure, a duration, a time, a path or an unset value, so each command
  improvises (`task(s)`, `9.6k` against `9.2K`, `None`, absolute paths).
- **Goal:** `ui` and a new pure module `render/text.py` are the only places that decide how docket looks and words a
  value, and the spec section says so in rules a worker can apply without asking.
  1. **Brand.** A sixth colour role `brand` (bold `#8470ff`, which Rich downgrades on a 16-colour terminal) used only
     for the wordmark `docket`: in `header`, in the tagline of `guide`, nowhere else. `accent` (cyan) stays for what a
     person can type or copy (a command, an id, a pod name); green, red and yellow stay for outcomes; `dim` for
     context (labels, paths, times, defaults).
  2. **One header.** `header(noun, name="")` always prints a blank line and `docket · <noun>[ <name>]`, wordmark in
     `brand`, name in `accent`; the bare bold form is deleted. Callers pass lowercase nouns (their cards fix them).
  3. **Width.** On a terminal every `ui.console.print` wraps at word boundaries at the terminal's width, with no
     change at the call sites; when stdout is not a terminal nothing wraps (a pipe and the goldens read whole lines),
     and that holds under `FORCE_COLOR`.
  4. **Plain mode.** Plain when `NO_COLOR` is set (it wins), or `TERM=dumb`, or stdout is not a terminal and
     `FORCE_COLOR` is unset or `0`.
  5. **`fields(rows, *, indent=2)`**: the one key/value block. Labels as given (callers pass lowercase, no colon), in
     `dim`, values aligned in one column and wrapped inside it on a terminal; an empty value prints the unset mark.
  6. **`table`**: header cells bold, body cells unstyled; everything else as today.
  7. **`note(text)`**: one `dim` line led by the detail symbol, for a remark that is neither outcome nor next step.
  8. **`UNSET`**: `—`, `-` in plain mode, through `ui.unset()`.
  9. **`guide(lines, *, ready)`**: the wordmark in `brand`; the last line `Not set up yet? docket setup` only when
     `ready` is false. `interfaces/cli/app/__init__.py:68` passes `readiness().endpoint.ok`.
  10. **`render/text.py`**, pure functions, no Rich: `count(n, noun, plural=None)` (`1 task`, `2 tasks`, `0 tasks`);
      `tokens(n)` (`316`, `9.2k`, `1.2M`: lowercase `k`, one decimal, no trailing `.0`); `duration(seconds)` (`0.4s`,
      `9s`, `1m 32s`, `2h 05m`); `clock(iso, *, now=None)` (local time, `19:34:25` on the same day, `Nov 26 19:34`
      otherwise, the input unchanged when it does not parse); `path(p, *, cwd=None, home=None)` (`.` for the cwd,
      `./x` under it, `~/x` under the home, else absolute); `short(ref)` (a `<kind>-<uuid>` reference cut to the form
      `tasks/domain/refs.py::short_id` gives a task, the same length for a run id, anything else unchanged);
      `value(v)` (`None`, `""` and an empty list or tuple give `""` for `fields` to mark unset; a bool gives `true` or
      `false`; a list gives its items joined by `, `).
  11. **`contract.ask(question, *, default)`** in `commands/contract.py`: one optional yes/no on a terminal; Enter
      takes the default; end of input or Ctrl-C answers no, prints a newline and never raises; off a terminal it
      returns `default` without reading. `contract.confirm` treats end of input as a refusal instead of a traceback
      or `Aborted.`.
- **Non-goals:** any command's own output (wave 76-B), the progress view, `--json`, the help renderer
  (`render/help.py`), the symbols.
- **Files:** `src/docket/interfaces/cli/render/ui.py`; `src/docket/interfaces/cli/render/text.py` (new);
  `src/docket/interfaces/cli/commands/contract.py:24-35`; `src/docket/interfaces/cli/app/__init__.py:68`;
  `specs/api/cli-interface.spec.md` "The console voice" (`:1059-1081`), "Table Output Format", the `NO_COLOR` row of
  "Environment Variables" (`:1114`, add `FORCE_COLOR` and `TERM`), "Confirmation Prompts" (`:1168`);
  `tests/unit/interfaces/cli/render/test_ui.py`; `tests/unit/interfaces/cli/render/test_text.py` (new);
  `tests/integration/interfaces/test_bare_docket_guide.py`.
- **Acceptance:** with stdout a pseudo-terminal 60 columns wide, a 200-character sentence printed through
  `ui.console.print` comes out in lines of at most 60 columns broken at spaces; the same call with stdout a pipe is
  one line; `FORCE_COLOR=1` with a pipe gives colour and one line; `NO_COLOR=1 FORCE_COLOR=1` gives plain. `header`
  with and without a name both start with the wordmark. A `table` body cell carries no bold escape. `ask` returns
  false on `EOFError` and on `KeyboardInterrupt`. Every `text.py` function has a table-driven unit test with the
  examples above. `docket` in a home whose endpoint resolves prints no `Not set up yet?` line.
- **RED test:** `test_ui.py`: the 60-column wrap case and the unbolded body cell fail on today's `ui`; `test_text.py`
  fails on import.
- **Gate:** the per-commit checks; `timeout 120 uv run pytest tests/unit/interfaces/cli/render
  tests/integration/interfaces/test_bare_docket_guide.py tests/guards/test_console_voice.py tests/architecture`;
  `bash scripts/validate-specs.sh`; `uv run python scripts/maint/comment_lint.py --check` on the touched files. The
  goldens are expected to move only where a header had no name; the integrator regenerates them.

### P76-2 — `docket init` turns the sandbox on before it asks anything, and an unanswered question is a no

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** M · **Wave:** 76-B
- **Done:** isolation is turned on right after provisioning and the desktop offer is the last step, through
  `contract.ask`; end of input or Ctrl-C there exits 0 with isolation recorded on (shown under a pseudo-terminal: `docket
  status` then says `Sandbox on (landlock, network none)`). The integrator deleted `pod.py`'s per-member line, which
  listed the members a second time above the table.
- **Trigger (deterministic defect, audit H-1):** on a terminal `docket init` prints `Pod 'demo-app' created with 2
  members!`, then asks `Enable desktop notifications now? [Y/n]:` with a bare `input()`
  (`interfaces/cli/commands/agents.py:444`). Ctrl-D or Ctrl-C there prints `Aborted.`, exits 1 with the pod already
  created, and skips `_setup_sandbox.turn_on_where_detected()` on the next line (`:410-412`). Measured: the same `init`
  off a terminal leaves `Sandbox on (landlock, network none)`; on a terminal with Ctrl-D, `docket status` says `Sandbox
  off. The agent's commands run with your user's permissions.` That contradicts D-67.
- **Goal:** `run_init` turns isolation on where detected before any question; the desktop offer is the last thing it
  does, asked through `contract.ask(..., default=True)`, and no answer means no channel, exit 0 and the full summary.
  The summary follows the voice: `header("pod", name)`, members as a `table` (member, role, model), no exclamation
  mark, counted nouns, the two follow-up commands, the `This machine` block, then at most one `→ Next:` line. The
  `Allow them?` question (`:256`) uses `contract.ask(default=False)`.
- **Non-goals:** what `init` provisions, `--from`, the review of a repository's commands, the wording of
  `unreached_warning` (`operator/channel.py`, also served over HTTP).
- **Files:** `src/docket/interfaces/cli/commands/agents.py` (`run_init` `:297-430`, `_offer_desktop_channel`
  `:432-449`, `:256`); `specs/api/cli-interface.spec.md` "docket init" (`:144-259`); the unit or integration test
  file whose `SUBJECT` is `docket.interfaces.cli.commands.agents`.
- **Acceptance:** in a fresh home with a detected backend faked on, `init` on a terminal whose stdin ends at the
  desktop question exits 0, and the home's recorded isolation is on; the same with `KeyboardInterrupt`. Off a
  terminal the output carries no question. The pod, its members and the audit lines are the same as before.
- **RED test:** the end-of-input case: today exit 1 and isolation unrecorded.
- **Gate:** the per-commit checks; the card's test file and `tests/architecture` under `timeout 120`; one pseudo-terminal
  read of `docket init` in a throwaway home.

### P76-3 — `docket run` closes each hop, says once how the run ended, and names an approval nobody answered

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** L · **Wave:** 76-B
- **Done:** `hop_finished` closes each hop with its time and tokens, an approval is three lines, a task has one ending
  and the run one total, and the notify remark is one line before `Next:` only when something waits or failed. A real
  run on the local model showed each of them. The reason of a failed task is `task_render.failure_reason`, the one
  function `task show` and `inbox` also call (the integrator merged three wordings). Open: the `denies in` figure,
  P76-10.
- **Trigger (observed, audit H-2, H-6, H-9, H-10):** a real run printed `▶ lead …` and `▶ implementer …` and never
  closed them; then three endings (`■ task-… finished — status=done`, `✓   [task-<full uuid>] done — 2 hop(s)`, `✓ 1
  done · 0 failed · 9.6k tokens`) and an unstyled `verification skipped — verifyCmd not set for …` between them. An
  approval rendered as one 200-character line (`⏸ implementer wants: tool call 'bash': 'rm' is not on the curated
  allowlist; call=bash command="rm -f README.md" · esc-… · denies in 899s · docket task answer …`). The five-line
  `Only console is on…` block printed after `→ Next:` on every run, done or failed. A task that waited on three
  unanswered approvals failed with `exceeded wall_clock_timeout_s=300.0 (source: pod; raise turnTimeoutS)`, which
  sends the operator to the wrong setting. The spec says "There is no hop-end line: nothing in the trace marks a
  hop's end" (`specs/api/cli-interface.spec.md:1209`), and the trace has had `hop_finished` (`ok`, `verdict`,
  `usage`, `durationMs`; `observability/trace.py:96`) since Phase 49.
- **Goal:**
  1. `hop_finished` renders `  ✓ <hop> <duration> · <tokens>` (or `✗` when not ok, with the verdict when it has one),
     through `text.duration` and `text.tokens`.
  2. An approval renders on three short lines: `⏸ <role> wants to run: <command or call>`, then indented `why:
     <reason>` and `answer: docket task answer <esc-id> --option approve_once · denies in <duration>`.
  3. One ending per task (`✓ <short id> done · 2 hops · 31s` or `✗ <short id> failed · <reason>`) and one total line
     (`1 done · 0 failed · 9.6k tokens (9.2k in · 316 out)`); the `■ … finished` line is deleted; the verify remark goes
     through `ui.note`.
  4. A failed task that had approvals asked and not answered says so before the limit: `✗ <short id> failed · 3
     approvals waited unanswered (docket task show <short id>); the turn then ran out of time (300s, turnTimeoutS)`.
  5. The notification remark is one `⚠` line, printed before `→ Next:`, and only when the run leaves a task that
     waits for the operator or failed.
  6. `--dry-run` prints `header("run plan", pod)`, the plan as P76-4 renders it, and `text.count`.
  7. The `Allow the new version?` question (`run.py:64`) uses `contract.ask(default=False)`.
- **Non-goals:** the in-place approval prompt's keys, what dispatch does, the trace's events, `render_plan` (P76-4).
- **Files:** `src/docket/interfaces/cli/render/progress.py` (`render_event` `:94-124`, `_remaining_label` `:71`);
  `src/docket/interfaces/cli/commands/run.py` (`_tokens_label` `:153`, `_flush_notify_after_dispatch` `:164-179`,
  `_render_result` `:181`, `_summary` `:194`, `_dry_run` `:347`, `:64`); `specs/api/cli-interface.spec.md`
  "Foreground dispatch progress" (`:1186-1234`) and "docket run" (`:426-450`);
  `tests/unit/interfaces/cli/render/test_progress.py` and the test file whose `SUBJECT` is the run command.
- **Acceptance:** fed the recorded events of a two-hop task, `render_event` returns a start and an end line per hop
  and none for `session_end`; a `hop_finished` with `ok: false` renders `✗`. Without a terminal and without
  `--progress`, stdout and stderr stay byte-identical to a build with no progress view (the existing oracle). A run
  whose task failed on the time limit with one unanswered approval escalation names the approval first. A run where
  every task is done prints no notification remark.
- **RED test:** the `hop_finished` line (today `None`) and the unanswered-approval reason.
- **Gate:** the per-commit checks; the two test files and `tests/architecture` under `timeout 120`; `uv run pytest
  tests/e2e -n 4 -q` once (the run's summary is read there).

### P76-4 — The plan reads as steps a person follows, and `pod check` needs no role for a command

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** M · **Wave:** 76-B
- **Done:** `render_plan` prints numbered steps with gate words, and a step with no member says the command that adds
  it and no gate; `pod check TEXT` picks the first role that holds the tool and says `checked as <role>`.
- **Trigger (observed, audit H-12, H-16):** `docket pod plan` and `docket run --dry-run` print
  `[lead] role=lead -> demo-app-lead [gate: none]` and `(skipped — role not in pod) [reviewer] role=reviewer ->
  (unresolved) [gate: verdict(approve, rework->implementer)]` (`pipeline/domain/plan.py:237-270`). `docket pod check
  'git push --force origin main'` refuses with `Give TEXT and --role, or --posture`
  (`interfaces/cli/commands/pod_config.py:490`), although a command is checked the same way for every role that has
  `bash`.
- **Goal:** `render_plan` gives one numbered line per step: `1. lead        demo-app-lead`, `2. implementer
  demo-app-implementer   gate: its verify command`, and for a step with no member `-  reviewer     not in this pod
  (docket pod add reviewer)   gate: approve or send back to implementer`; a parallel group is one numbered line with
  its children indented. Gate words: `none` prints nothing, `mechanical(verifyCmd)` is `its verify command`,
  `verdict(...)` is `approve or send back to <step>`, `exit code` stays. `cmd_plan` prints `header("plan", pod)`, the
  source, the plan, then `Limits` through `ui.fields` with `text.duration` and `text.tokens`. `pod check TEXT` with
  no `--role` checks as the pod's first member that holds `bash` and says which role it used.
- **Non-goals:** `build_plan`, what a gate does, `pod check --posture`, `--json`.
- **Files:** `src/docket/pipeline/domain/plan.py` (`render_plan`, `_render_unit` `:237-275`);
  `src/docket/interfaces/cli/commands/pod_config.py` (`cmd_plan` `:334-405`, `cmd_check` `:463-505`);
  `specs/api/cli-interface.spec.md` "docket pod" (the `plan` and `check` verbs, `:451-646`); the unit file whose
  `SUBJECT` is `docket.pipeline.domain.plan` and the test file of `pod check`.
- **Acceptance:** the blueprint `build` on a pod without a reviewer renders the three lines above, none containing
  `role=`, `->`, `(unresolved)` or `[gate:`; `pod check 'git push --force origin main'` in a `build` pod exits 0 with
  `Result: ask` and names the role it checked as; `--role` still wins.
- **RED test:** the three-line rendering and the role-less check (today exit 2).
- **Gate:** the per-commit checks; the two test files, `tests/architecture` and `rg -n "render_plan" tests` callers
  under `timeout 120`.

### P76-5 — A task's views: short ids, the reason it failed, what it asked, and a trace a person can read

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** L · **Wave:** 76-B
- **Done:** short ids everywhere but the `id` field; `task list` without a path; `task show` with `why` first for a
  failed task, an `Asked` section and `docket task diff`; `task trace` as the steps a person follows (the tool with its
  argument, the model call, asked and expired), every event under `--all` (`task_trace_render.py`). The forecast's mode
  line is worded in `task_render.mode_line`, since the `mode` item's text is also in `--json`. Left: a task with a
  worktree still shows its full id inside the branch name and the path, which are the real names.
- **Trigger (observed, audit H-2, H-4, H-5, H-8):** `task add` prints the full UUID and `task list` the short id. The
  `WORKTREE` column of `task list` held an absolute path folded over seven lines for one row. `task show` printed a
  `diff:` line of over 250 characters (`GIT_DIR=… GIT_COMMON_DIR=… GIT_WORK_TREE=… git diff`,
  `interfaces/cli/commands/task_render.py:47`) although `docket task diff <id>` exists; for a failed task it gave the
  reason only inside `Runs`, cut by the terminal, listed none of the three approvals the task had asked, and said
  `parked approvals expire after 24h` (`hops/application/interruptions.py:151`) while `run` had said `denies in 899s`.
  `task trace` printed 37 lines for a two-hop task: `request_fit status=unknown_window` five times, `context_composed`,
  `prompt_composed`, and `tool_call tool=bash` without the command.
- **Goal:**
  1. Every human line names a task or run by `text.short`; the full id appears once, in `task show`'s `id` field.
  2. `task list`: columns `ID, STATUS, PRI, TASK`; no worktree column (the path is in `task show`).
  3. `task show`: `header("task", short id)`, a `ui.fields` block (`pod, id, status, priority, task`), and for a
     failed task a `why` field first in the block: the failure reason, led by the unanswered approvals when there are
     any. `Hops` as today with `text.tokens`. `Runs` one line each through `text.clock`, no `source=` or `created=`
     keys. `Worktree` as fields with `text.path`, `diff: docket task diff <short id>`, `merge: git merge <branch>`.
     A section `Asked` lists every escalation the task raised with what it asked and how it ended (answered, denied,
     expired, still waiting), newest last.
  4. The forecast's mode line says what applies to the resolved mode: under `wait`, how long a foreground run waits
     for an answer; under `park`, the expiry in hours.
  5. `task trace`: one line per step a person cares about: `19:34:41  implementer  read calc.py`, `… bash python -c
     "…"  0.2s`, `… model qwen3-30b-a3b  1.8k in · 21 out  7.1s`, `… asked: rm -f README.md`, hop starts and ends as
     rules. Arguments are cut at 80 characters with `…`. `--all` prints every event as today's lines do; `--json` is
     unchanged.
- **Non-goals:** the trace's events and what they record, `task answer|retry|cancel|prune|pregrant`, the JSON shapes,
  the escalation records.
- **Files:** `src/docket/interfaces/cli/commands/task.py` (`cmd_add` `:134-209`, `cmd_list` `:211`, `cmd_show` `:252`,
  `cmd_trace` `:306`, `_interruption_summary` `:95`); `src/docket/interfaces/cli/commands/task_render.py` (all of it:
  `_worktree` `:36`, `_run_lines` `:87`, `_render_forecast` `:105`, `_render_show` `:203`, `_event_line` `:269`);
  `src/docket/hops/application/interruptions.py:140-156` (the mode line only); `specs/api/cli-interface.spec.md`
  "docket task" (`:309-425`); the test files whose `SUBJECT` is one of the three modules.
- **Acceptance:** from a task record fixture (`tests/fixtures/task-records`) of a failed task with three approval
  escalations, `task show` prints `why` naming them and an `Asked` section of three lines, and no line holds
  `GIT_DIR=` or the full UUID outside the `id` field; `task list` has no path; `task trace` of a recorded two-hop
  trace prints no `request_fit`, `context_composed` or `prompt_composed` line and shows the argument of each `bash`
  call; `task trace --all` prints one line per event; `--json` of each is byte-identical to before.
- **RED test:** the `why` and `Asked` case, and the trace filter.
- **Gate:** the per-commit checks; the card's test files and `tests/architecture` under `timeout 120`; one
  pseudo-terminal read of `task list`, `task show` and `task trace` on a fixture home.

### P76-6 — `status`, `inbox` and `log` say where things stand in the fewest words

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** L · **Wave:** 76-B
- **Done:** `status` is a header, a lowercase field block with only the non-zero counts, then the sandbox lines; `inbox`
  names tasks by short id and gives a failed one its `why`; `log` is a table with local times. The integrator made a
  pod's path print in its home form (`~/x`), never as `.`, and deleted `teams/utils.py`, whose only function the new
  token format left without a caller.
- **Trigger (observed, audit H-2, H-4, H-5, H-10, H-17, H-18):** `docket status` prints the sandbox block before its
  header and two blank lines, `Path:` as an absolute path, `Tokens: 9.2K in / 316 out` (capital `K`; `run` says
  `9.6k`), `Last run: run-<full uuid> succeeded`, and `docket start: not running` as a label. `status --all` folds an
  absolute path over three lines. `docket inbox` names tasks by full UUID twice per item and gives a failed task
  `next: docket task retry …` with no reason, so a task that failed on unanswered approvals reads like any other.
  `docket log` prints `2026-11-27T19:33:11.917Z` and a 300-character `models.preset` line, and its header reads `log
  last 20 change(s)`; `log --summary` gives `4017 counted` with the definition two lines below.
- **Goal:**
  1. `status`: `header("pod", name)`, then `ui.fields` with lowercase labels: `path` (`text.path`), `status`,
     `members`, `models`, `tasks` (only the non-zero counts, `text.count`; `none queued` when all are zero), `tokens`
     (`9.2k in · 316 out`), `finished` (`1 done · 1 failed`, latency through `text.duration`), `last run` (short id,
     outcome, `text.clock`), `service` (`running on :7399` or `off · docket start`). The sandbox line comes after the
     block; when isolation is off it stays the two-line warning it is today.
  2. `status --all`: columns `POD, STATUS, MEMBERS, TASKS, PATH` with `text.path` and the same task wording.
  3. `inbox`: `header("inbox")`; each item is `<short id>  <pod>  <task text>`; a failed item carries `why: <reason>`
     (the unanswered approvals first, as P76-5 words it) and `next:` with the short id; `Nothing needs you.` stays.
  4. `log`: `header("log", "last 20 changes")`; a `ui.table` of `WHEN` (`text.clock`), `WHO`, `WHAT`, `DETAIL`, so a
     long detail wraps inside its column; the footer names the file with `text.path`. `log --summary`: `ui.fields`
     with `tokens per finished task` and `cache hits`, the definition as one `ui.note`.
  5. `status --history`: `text.tokens` in both columns (already a table).
- **Non-goals:** `--json` of any of them, the inbox cursor, `log verify`, what `status` measures.
- **Files:** `src/docket/interfaces/cli/commands/status.py` (`_render_current` `:287-342`, `_render_all` `:344`,
  `_history` `:366`, `_seconds` `:245`); `src/docket/interfaces/cli/commands/inbox.py` (`_render_item` `:194`,
  `_render_pause` `:162`, `_state_and_command` `:66`); `src/docket/interfaces/cli/commands/log.py` (`show_log` `:43`,
  `show_summary` `:73`); `specs/api/cli-interface.spec.md` "docket status", "docket inbox", "docket log"
  (`:260-308`, `:647-663`); the test files whose `SUBJECT` is one of the three modules.
- **Acceptance:** `status` of a pod with one done and one failed task prints the header first, no `0 pending`, no
  uppercase `K`, no full UUID; `inbox` of a home with a task failed after an unanswered approval prints a `why:` line
  naming it; `log` of a home with a 300-character detail, read at 100 columns on a pseudo-terminal, has no line over
  100 columns; `--json` of each is byte-identical to before.
- **RED test:** the `status` field block, the inbox `why:` line and the log table.
- **Gate:** the per-commit checks; the three modules' test files and `tests/architecture` under `timeout 120`; one
  pseudo-terminal read of the three commands in a fixture home.

### P76-7 — `pod show` prints what was set, and the library lists are real tables

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** M · **Wave:** 76-B
- **Done:** `pod show` lists only the settings that were set and counts the rest (`--all` lists every one); `Dispatch`
  is a field block with its command on its own line; the three library lists are `ui.table`s with whole cells and no
  `print(` is left in the module. Left: `render_member` keeps its `_kv` lines, which tests pin by exact text.
- **Trigger (observed, audit H-7, H-14, H-17):** `docket pod show` on a new pod prints 22 settings, every one
  `default`, with Python's `None` and `False`, `none` and empty cells side by side, and a `Search:` line of 190
  characters. `pod roles`, `pod recipes` and `pod policies` build their tables with `print(f"{name:<18} …")`
  (`interfaces/cli/commands/pod_config_library.py:78-85` and the two like it), which bypasses `ui`: a name longer
  than its column shifts the row (`cross-family-review`, `strong-plan-cheap-edit`, `secure-build`), `pod roles` cuts
  descriptions at 40 characters (`read-only veto on the work of the step b`) and `pod policies` cuts
  `require_approv`. Their headers are `Recipe Library`, `Role Archetypes`, `Guardrail Policies`.
- **Goal:** `pod show`: `header("pod", name)`; `Members` as today; `Settings` lists only the settings whose source
  is not `default`, values through `text.value`, and ends with one `ui.note` (`19 more at their defaults: docket pod
  show --all`); `--all` lists every one, unset values as the unset mark. `Dispatch` becomes a `ui.fields` block
  (`approval`, `pipeline`, `network`, `web`, `search`) whose values state the fact and whose command, when one helps,
  is on its own indented line. The three library lists print `header("recipes")`, `header("roles")`,
  `header("policies")` and one `ui.table` each with whole cells; no `print(` is left in the module.
- **Non-goals:** `--json`, `pod show <member>`, `recipes show`, `roles show`, `policies show`, what a setting means.
- **Files:** `src/docket/interfaces/cli/commands/pod_show.py` (`render_pod` `:16-55`);
  `src/docket/interfaces/cli/commands/pod.py` (the `show` verb's options only, for `--all`);
  `src/docket/interfaces/cli/commands/pod_config_library.py` (`_recipes_list` `:71`, `_roles_list` `:151`,
  `_policies_list` `:257`, `_render_plugins` `:246`); `specs/api/cli-interface.spec.md` "docket pod" (the `show`,
  `recipes`, `roles`, `policies` verbs); the test files whose `SUBJECT` is one of the three modules.
- **Acceptance:** `pod show` of a new `build` pod prints no `None`, no `False` and at most three settings lines;
  after `docket pod set maxReworkCycles 2` it lists that setting with its source; `--all` lists every setting.
  `pod recipes` printed at 100 columns has every `SCOPE` cell starting in the same column and every description
  whole; `rg -n "^\s+print\(" src/docket/interfaces/cli/commands/pod_config_library.py` finds nothing.
- **RED test:** the settings filter and the alignment of a 22-character recipe name.
- **Gate:** the per-commit checks; the three modules' test files and `tests/architecture` under `timeout 120`.

### P76-8 — `docket setup` reports in plain words, its groups show their state, and a question can be left

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** L · **Wave:** 76-B
- **Done:** bare `setup provider` lists and exits 0; `provider add` names the other served models by base name in a
  note and the moved roles in a table; `setup model` prints one rank when the three agree; the report colours its
  states and says `no key for anthropic (ANTHROPIC_API_KEY)`; a question left unanswered ends the flow with the
  report's exit code. Left: a long URL in `provider list` still folds mid-word inside its column.
- **Trigger (observed, audit H-13, H-15, H-18):** `docket setup provider` with no verb prints the help and exits 2,
  while `setup model` and `setup sandbox` with no verb print their state. `setup provider add local <url>` prints, as
  a warning, `endpoint also advertises: /mnt/…/<file>.gguf` (`models/provider_lifecycle.py:150`): the server's own
  file path, which is no problem to act on. `setup model` prints `rank anchors  local/x -> local/x -> local/x`
  (`interfaces/cli/commands/setup_model.py:309`) when one model holds all three ranks. The first-run report's
  `DETAIL` cell reads `lead -> anthropic/claude-haiku-5-5: ANTHROPIC_API_KEY is required for the resolved endpoint`,
  and the flow's questions are bare `input()` calls (`setup.py:246-278`): end of input at `Provider [local]:` prints
  `Aborted.`.
- **Goal:**
  1. `setup provider` with no verb lists the providers (what `provider list` prints) and exits 0.
  2. `provider add`: `✓ Provider local · <url>`; the models the endpoint serves beyond the chosen one are one
     `ui.note` naming them by base name (no directory); the roles it moved are a `ui.table` (`POD, ROLE, WAS, NOW`)
     under one `⚠ Moved 2 agents in 1 pod to this provider's models` line, with the `--no-preset` way out.
  3. `setup model`: `header("models")`; the table as today; `default` and the ranks through `ui.fields`; the ranks
     print one value when all three are the same model.
  4. `setup` (the report): `header("setup")`; the table's `DETAIL` says the fact in a person's words (`no key for
     anthropic (ANTHROPIC_API_KEY)`), states are coloured by role (missing in `error`, optional in `dim`, ok in
     `success`); the questions go through `contract.ask` or a small `_ask_text` that returns the default on end of
     input, so leaving a question ends the flow with the report's exit code and no `Aborted.`.
  5. `setup sandbox`: `header("sandbox")`, then `ui.fields` (`tool-call gate`, `backend`, `isolation`, `network`).
- **Non-goals:** what a provider add probes or stores, the presets, `setup notify|export|mcp|secret|service|search`,
  `print_sandbox_block`'s two-line warning text (other commands print it), `--json`.
- **Files:** `src/docket/interfaces/cli/commands/setup.py` (`_report` `:232`, `_ask` `:244`, `_ask_endpoint` `:256`,
  `_ask_telegram` `:274`, `_endpoint_piece` `:70`); `src/docket/interfaces/cli/commands/setup_model.py`
  (`model_list` `:281-313`, the provider group's callback); `src/docket/interfaces/cli/commands/setup_model_provider.py`
  (`report_repoints` `:169`, `_register` `:247`, `add_provider` `:299`);
  `src/docket/interfaces/cli/commands/setup_sandbox.py` (`status` `:148-169` only);
  `src/docket/models/provider_lifecycle.py:140-155` (the advertised-models message: return the names, let the CLI word
  it); `specs/api/cli-interface.spec.md` "docket setup" (`:664-918`); the test files whose `SUBJECT` is one of these
  modules.
- **Acceptance:** `docket setup provider` exits 0 and lists; `provider add` against the recording HTTP fake that
  advertises `/srv/models/big.gguf` and `small` prints `big.gguf`, never `/srv/models`; `setup model` with one model
  on three ranks prints that model once; `docket setup` on a terminal whose stdin ends at the first question exits
  with the report's code and prints no `Aborted.`; `--json` of each is byte-identical to before.
- **RED test:** the bare `setup provider` exit code, the base-name note and the end-of-input case.
- **Gate:** the per-commit checks; the modules' test files and `tests/architecture` under `timeout 120`; one
  pseudo-terminal read of `docket setup`, `setup model` and `setup sandbox` in a throwaway home.

### P76-11 — A screen has four zones, in one order, and the voice can draw

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** L · **Wave:** 76-C (alone, first)
- **Done:** `ui` has `Notice`/`attention`, hanging continuation lines, `flow`, `bar`, `spark`, `checklist`, `banner` with the
  four-row `WORDMARK`, and a sixth symbol `open`; `commands/notices.py` words the three standing conditions once. The
  integrator added `ui.sep()` and made `bar` escape its plain form, which Rich otherwise read as a tag.
- **Trigger (the maintainer's review of wave 76-B, 2026-11-27):** "better, but still saturated, and priorities are mixed
  between notifications, warnings, and descriptions of a process or of a command's result"; and a request for some
  ANSI art at certain commands or moments, without saturating or slowing anything. Observed in the wave's captures:
  `docket init` prints a result, two tips, a five-line notification warning, a `This machine` block, a second warning,
  a question and a next step, each with the same weight; `ui.warn` is called wherever a command happens to be, so a
  warning lands above, inside or below the result; a wrapped `✓`/`⚠`/`✗` line continues at column zero.
- **Goal:** `ui` gives every command the same four zones and the means to draw, and the spec says the order.
  1. **The order of a screen** (spec, "The console voice"): the title (`header`), the answer (what the command did or
     what the state is: fields, a table, progress), the attention zone, then at most one `→ Next:`. Nothing a command
     prints as a warning sits above or inside the answer. A process line is `dim`; a result is plain with its symbol; a
     tip is a `note` and a screen carries at most two.
  2. **`Notice(level, text, command="")`** (a frozen dataclass; `level` is `"error"` or `"warn"`) and
     **`attention(notices, *, limit=3, more="docket setup")`**: nothing when empty; else a blank line and one line per
     notice, errors first, as `✗|⚠ <text> · <command>` (the command in `accent`, the `·` in `dim`); past `limit`, one
     `note` `<n> more: <more>`. On stdout, like the rest of a report.
  3. **Hanging lines:** `success`, `warn`, `error`, `fail`, `info`, `hint` and `note` wrap on a terminal with their
     continuation aligned under the text, not under the symbol.
  4. **`flow(steps, *, missing=())`** returns one line: `lead ─▶ implementer ┄▶ reviewer`, a missing step `dim` after a
     dashed arrow; plain mode `lead -> implementer -> (reviewer)`.
  5. **`bar(fraction, *, width=20)`** returns `████████░░░░░░░░░░░░` clamped to 0..1, in `success` below 0.8, `warn`
     from 0.8, `error` from 1.0; plain mode `[########............]`. **`spark(values)`** returns one of `▁▂▃▄▅▆▇█` per
     value scaled to the largest, `""` in plain mode or for no values.
  6. **`checklist(rows)`**, rows of `(state, label, detail, command)` with `state` one of `ok`, `missing`, `optional`: a
     table without header whose first cell is `✓` (success), `✗` (error) or `○` (dim; a sixth symbol `open`, `-` in
     plain mode), the label plain, the detail plain for `missing` and `dim` otherwise, the command in `accent` for
     `missing` and `dim` otherwise.
  7. **`banner(subtitle="")`**: the wordmark drawn in four rows, in `brand`, the subtitle `dim` beside its last row;
     drawn only on a terminal at least 60 columns wide and never in plain mode, where it prints `docket <subtitle>` on
     one line. The drawing is the constant `WORDMARK` below, byte for byte. `guide` opens with `banner()` in place of
     the tagline's wordmark and keeps the tagline as its next line.

     ```text
        _         _       _
      _| |___ ___| |_ ___| |_
     | . | . |  _| '_| -_|  _|
     |___|___|___|_,_|___|_|
     ```
  8. **`commands/notices.py`** (new): the three standing conditions, each worded once and one line long, as functions
     that return a `Notice` or `None`: `no_endpoint()` (error: `No model endpoint` · `docket setup provider add <name>`),
     `sandbox_off()` (warn: `Sandbox off: agent commands run with your permissions` · `docket setup sandbox on`),
     `console_only()` (warn: `Nothing notifies you beyond this console` · `docket setup notify enable desktop`), and
     `standing()` for the ones that hold, most severe first. They read what `setup.readiness()`,
     `setup_sandbox.sandbox_state()` and `operator.unreached_warning` already report.
- **Non-goals:** any command's own output (the cards below), `operator/channel.py`'s `unreached_warning` text (served
  over HTTP), `print_sandbox_block` (its callers move off it in their own cards), `--json`, the help renderer.
- **Files:** `src/docket/interfaces/cli/render/ui.py`; `src/docket/interfaces/cli/commands/notices.py` (new);
  `specs/api/cli-interface.spec.md` "The console voice"; `tests/unit/interfaces/cli/render/test_ui.py`;
  `tests/unit/interfaces/cli/commands/test_notices.py` (new); `tests/integration/interfaces/test_bare_docket_guide.py`.
- **Acceptance:** `attention` given one warn and one error prints the error first and nothing for an empty list; five
  notices with `limit=3` print three lines and `2 more`. On a 40-column pseudo-terminal a 90-character `warn` wraps with
  every continuation line starting two columns in. `flow(["lead", "implementer"], missing=["reviewer"])` in plain mode
  is `lead -> implementer -> (reviewer)`. `bar(0.5, width=10)` in plain mode is `[#####.....]`; `spark([])` is `""`.
  `banner()` in plain mode prints one line and no drawing; on an 80-column terminal it prints the four rows of
  `WORDMARK`. Piped `docket` output still starts with the tagline line the golden reads (the integrator regenerates
  the golden only if the first line changes). `notices.standing()` in a fresh home with isolation off returns the
  endpoint error first.
- **RED test:** the hanging-indent case and `attention`'s ordering (both fail on import today).
- **Gate:** the per-commit checks; `timeout 120 uv run pytest tests/unit/interfaces/cli/render
  tests/unit/interfaces/cli/commands/test_notices.py tests/integration/interfaces/test_bare_docket_guide.py
  tests/guards tests/architecture -n 4`; `bash scripts/validate-specs.sh`; `comment_lint --check` on the touched files.

### P76-12 — `init`, the first `setup` and `provider add` say the result, then what needs you

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** L · **Wave:** 76-C
- **Done:** `init` prints the header, one result line that names the sandbox, the team's flow, the member table, the
  attention zone and one note, with the question last; the first `setup` opens with the wordmark and is a checklist;
  `provider add` lists the moved roles once. The flow is the blueprint's default pipeline, so a lean pod shows `reviewer`
  as missing. Left: a recipe with several needs prints one note for each.
- **Trigger (observed after wave 76-B):** `docket init` prints, in this order, `→ Provisioning…`, the header, `✓ Pod
  created`, a table, two tips as fields, a five-line `⚠ Only console is on…` block, `This machine`, `Sandbox on (…)`,
  `⚠ No model endpoint yet`, a question and `→ Next:`. The first `docket setup` prints a table whose `STATE` column is
  a word, then a 14-name provider list, then a question. `setup provider add` prints a result, a note, a warning, a
  table, a note, and `✓ lead -> local/x, implementer -> local/x`, which repeats the table.
- **Goal:**
  1. `init`: `header("pod", name)`; one result line `✓ Pod created · 2 members · sandbox on (landlock, network none)`
     (or `· sandbox off` when no backend); the team as `ui.flow` (the blueprint's steps, a step with no member as
     missing); the member table; `ui.attention(notices.standing())`; one `note` with the two follow-up commands; the
     desktop question; `→ Next:`. The `Provisioning…` line, the `This machine` block and the five-line block are gone.
  2. `setup` with no verb: on a terminal and with the endpoint missing, `ui.banner("setup")`, otherwise
     `header("setup")`; the report as `ui.checklist`, missing rows first; the provider question names three providers
     and says `docket setup provider list` shows the rest; the closing `✗ Model endpoint missing…` stays the last line.
  3. `provider add`: `✓ Provider local · <url> · model <id>`; when it moved roles, the `⚠ Moved…` line, the table and
     one `note` (`also served: <names>` and the `--no-preset` way out, each only when it applies); the trailing
     `✓ lead -> …` line prints only when no table did.
- **Non-goals:** what `init` provisions or `provider add` stores, `--from`, `--json`, the other `setup` verbs.
- **Files:** `src/docket/interfaces/cli/commands/agents.py` (`run_init` after provisioning);
  `src/docket/interfaces/cli/commands/setup.py` (`_report`, `_ask_endpoint`);
  `src/docket/interfaces/cli/commands/setup_model_provider.py` (`_register`, `report_repoints`, `add_provider`);
  `specs/api/cli-interface.spec.md` "docket init" and the report and `provider add` of "docket setup"; the test files
  whose `SUBJECT` is one of the three modules.
- **Acceptance:** in a fresh home with a backend faked on, `init` output has, in this order and once each: the header,
  the `✓ Pod created` line naming the sandbox, the flow line, the table, at most three attention lines, a note, `Next`;
  it has no line starting `This machine`, `Sandbox` or `Before running`. The isolation and end-of-input behaviour of
  P76-2 holds (its tests stay). `setup` off a terminal prints no drawing. `provider add` that moves roles prints the
  role pairs once.
- **RED test:** the order of `init`'s zones and the single role listing.
- **Gate:** the per-commit checks; the three modules' test files, `tests/guards` and `tests/architecture` under `timeout
  120`; one pseudo-terminal read of the three commands.

### P76-13 — `docket run` shows a hop once: its start is replaced by its end

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** M · **Wave:** 76-C
- **Done:** on a terminal a hop's start line is erased and replaced by its end line (`\x1b[1A\x1b[2K`), never when
  anything was printed in between, the start line is as wide as the terminal, or stderr is not one; the banner is one
  dim line with the flow; the total names only non-zero counts; what needs the operator is the attention zone. Shown
  by a real run on the local model.
- **Trigger (observed after wave 76-B):** a two-hop run prints `▶ lead …` and then `✓ lead 13s · 1.4k` as two lines per
  hop, a banner `→ Running 1 pending task through: lead → implementer` in the weight of a next step, `· verification
  skipped — verifyCmd not set for demo-implementer` between the hops and the result, and `✓ 1 done · 0 failed`.
- **Goal:** on a terminal a hop's start line is drawn `dim` and, when its `hop_finished` arrives with nothing printed
  since, erased and replaced by the end line (cursor up, clear line); with `--progress` off a terminal both lines print
  as today. The end line reads `✓ <hop> <duration> · <tokens> tokens`. The banner is one `dim` line: `▶ 1 pending task ·
  <ui.flow of the plan>`. The verify remark is a `note` under its task's line. The total names only the counts that are
  not zero (`✓ 1 done · 9.8k tokens (9.3k in · 427 out)`; `✗ 1 failed · …` when nothing is done). What needs the
  operator after the run is `ui.attention` (`notices.console_only()` when a task waits or failed), then `→ Next:`.
- **Non-goals:** the approval lines and the in-place prompt, what is recorded, `--dry-run`.
- **Files:** `src/docket/interfaces/cli/render/progress.py` (`render_event`, `dispatch_with_progress`'s sink);
  `src/docket/interfaces/cli/commands/run.py` (`_pod_dispatch`'s banner, `_render_result`, `_summary`,
  `_flush_notify_after_dispatch`); `specs/api/cli-interface.spec.md` "Foreground dispatch progress" and "docket run";
  `tests/unit/interfaces/cli/render/test_progress.py`, `tests/unit/interfaces/cli/commands/test_run.py`.
- **Acceptance:** the sink fed start then end of a hop on a fake terminal writes the erase sequence between them and
  none when an approval line came in between; off a terminal it writes no escape sequence; the no-progress oracle
  (`TestNoTtyNoChangePath`) holds; a run of one done task prints no `0 failed`.
- **RED test:** the erase between a hop's two lines and the total without zero counts.
- **Gate:** the per-commit checks; the two test files, `tests/guards` and `tests/architecture` under `timeout 120`;
  `uv run pytest tests/e2e -n 4 -q` once.

### P76-14 — `status` and `inbox`: state as fields, what needs you in one place, and two small drawings

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** M · **Wave:** 76-C
- **Done:** `sandbox` and `budget` are fields, a failed or waiting count is coloured, the attention zone follows the
  fields, `status --history` adds a `trend` row on a terminal, and an inbox title wraps under itself with `Needs you`
  and `Failed` first. The budget's counted figure is `report.pod_summary`'s, the one the gate uses.
- **Trigger (observed after wave 76-B):** `docket status` ends with a free-standing `Sandbox   on (…)` line (or a
  two-line warning) outside its field block; a failed count reads in the same weight as a member count; a pod with a
  token budget shows two numbers to compare by eye; `status --history` is a column of figures; an inbox item's long
  title wraps to column zero.
- **Goal:** `status`: `sandbox` is a field (`on (landlock, network none)` or `off` in `error`); a failed or waiting
  count is in `error` or `warn` inside the `tasks` field; with a budget set, a `budget` field `<ui.bar> 41% · 205k of
  500k`; after the fields, `ui.attention` with `notices.sandbox_off()`, `notices.no_endpoint()` and, when a task waits
  or failed, `notices.console_only()`. `status --all` does the same after its table. `status --history` adds a `TREND`
  line: `ui.spark` over the days' input tokens. `inbox`: an item's title wraps under itself, and `Needs you` and
  `Failed` come before `Running` and `Done`.
- **Non-goals:** `--json`, what `status` measures, the inbox cursor, `log`.
- **Files:** `src/docket/interfaces/cli/commands/status.py` (`_render_current`, `_render_all`, `_history`);
  `src/docket/interfaces/cli/commands/inbox.py` (`_render_item`, `_say`/`_block`);
  `specs/api/cli-interface.spec.md` "docket status" and "docket inbox"; the two modules' test files.
- **Acceptance:** `status` of a pod with isolation off prints `sandbox` among the fields and one attention line for
  it, and no line starting `Sandbox`; with `budgetTokens` 1000 and 500 counted the `budget` field holds a ten-of-twenty
  bar in plain mode and `50%`; with no budget there is no `budget` field; `status --json` is byte-identical to before.
- **RED test:** the sandbox field with its attention line, and the budget field.
- **Gate:** the per-commit checks; the two test files, `tests/guards` and `tests/architecture` under `timeout 120`;
  `uv run pytest tests/e2e -n 4 -q` once (status and inbox are read there).

### P76-15 — A task's views lead with what happened and drop what no longer applies

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** M · **Wave:** 76-C
- **Done:** `task show` puts `Asked` right after the fields and prints the forecast only for a task that has not
  finished, in at most three lines and a note that names `docket setup sandbox classes` and `docket setup notify list`
  (the `Always enforced` and `Will notify` blocks are now only in `--json`); `task add` is a result, the text, one
  note and `Next`.
- **Trigger (observed after wave 76-B):** `task show` of a finished task ends with a `May ask you` forecast of twelve
  lines (policies, `Always enforced`, `Will notify`), which describes a future the task no longer has; for a failed
  task the `Asked` section, which is the cause, comes after `Hops`, `Runs` and `Worktree`; `task add` prints `✓ Queued
  for pod 'x': [task-…] <text>` and `May ask you: 1 policy -- see: …` in the weight of a result.
- **Goal:** `task show`: the forecast prints only for a task that has not finished (pending, running or waiting), as
  at most three lines and a `note` to `docket pod check --posture` for the rest; `Asked` comes right after the field
  block; a failed status is in `error` and a done one in `success`. `task add`: `✓ Queued <short id> for <pod>`, the
  task text `dim` on the next line when it is longer than 60 characters, one `note` (`may ask you: 1 policy · docket
  task show <short id>`) and `→ Next:`. `task list`: the status cell coloured by `status_cell`, which exists.
- **Non-goals:** `task trace`, `--json`, the forecast's content, `task answer|retry|cancel`.
- **Files:** `src/docket/interfaces/cli/commands/task.py` (`cmd_add`, `cmd_list`);
  `src/docket/interfaces/cli/commands/task_render.py` (`_render_show`, `_render_forecast`);
  `specs/api/cli-interface.spec.md` "docket task"; the two modules' test files.
- **Acceptance:** `task show` of a done task prints no `May ask you`; of a pending task it does, in at most four lines;
  of a failed task `Asked` precedes `Hops`; `task add --json` is byte-identical to before.
- **RED test:** the forecast's absence for a done task and the section order.
- **Gate:** the per-commit checks; the two test files, `tests/guards` and `tests/architecture` under `timeout 120`.

### P76-16 — `pod show` states facts; its advice is a note

**Status:** DONE 2026-11-27 (27e76580; a Sonnet worker) · **Model:** Sonnet · **Size:** S · **Wave:** 76-C
- **Done:** each `Dispatch` row is a fact with its command dim on the same row; the search advice is one note and
  only for a pod with a role that searches; a pod with isolation off ends with the sandbox notice.
- **Trigger (observed after wave 76-B):** `pod show`'s `Dispatch` block mixes a fact (`web  no host is allowed`) with
  advice of two lines (`search  no search service: SearXNG is free and runs in Docker, or use a Brave Search API key
  (…)` and a command), for a `build` pod that has no role that searches.
- **Goal:** each `Dispatch` value is the fact in a few words (`search  none`, `web  no host allowed`); a command that
  changes it is one `dim` suffix on the same row; the long advice prints, as one `note` after the block, only when
  the pod has a role whose tools include search or fetch. A pod with isolation off ends with
  `ui.attention([notices.sandbox_off()])`.
- **Non-goals:** `--json`, the report builder, `pod show <member>`, the library lists.
- **Files:** `src/docket/interfaces/cli/commands/pod_show.py` (`render_pod`); `specs/api/cli-interface.spec.md` (the
  `show` verb); `tests/integration/interfaces/test_pod_show.py`, `tests/unit/interfaces/cli/commands/test_pod_show.py`,
  `tests/integration/teams/test_researcher_needs_web.py` (it reads the advice).
- **Acceptance:** `pod show` of a new `build` pod has no line containing `SearXNG`; a pod with a researcher has it once,
  after the block; `pod show --json` is byte-identical to before.
- **RED test:** the `build` pod without the advice.
- **Gate:** the per-commit checks; the three test files, `tests/guards` and `tests/architecture` under `timeout 120`.

### P76-17 — Plain mode prints no `·`: a command module never writes the separator

**Status:** DONE 2026-11-27 (2a51bdd1; a Sonnet worker) · **Model:** Sonnet · **Size:** S
- **Trigger (measured after wave 76-C, 2026-11-27):** `rg -c "·" src/docket/interfaces/cli` counts about 35 literal
  separators in eight modules (`status.py` 11, `run.py` 7, `render/progress.py` 5, `log.py` 3,
  `setup_model_provider.py` 3, `agents.py` 2, `task_trace_render.py` 1), so a pipe or `NO_COLOR` gets ASCII
  symbols (`ok`, `->`) around a non-ASCII separator. `ui.header` already prints `docket - pods` there.
- **Goal:** every separator a command prints comes from `ui.sep()`; plain output of every command has no `·`;
  terminal output is byte for byte what it is today.
- **Non-goals:** a `·` produced below `interfaces/` (listed, not changed); the symbols themselves.
- **Files:** the modules above; `specs/api/cli-interface.spec.md` "The console voice" (one sentence);
  a guard in `tests/guards/` beside the console-voice guard.
- **RED test:** the guard: a string literal with `·` in a module under `interfaces/cli/` other than `render/ui.py`.
- **Gate:** the per-commit checks; the unit files of the touched modules, `tests/guards`, `tests/architecture`;
  `bash tests/golden/run.sh verify-all` (a golden may move only by that one character); `tests/e2e`.

- **Done:** thirty printed literals in seven modules go through `ui.sep()`; the guard
  `test_no_command_writes_the_separator_literally` failed on them and on a planted one; spec 5.25.1; no golden
  moved. Found and passed to P76-18: the marks `✓ ✗ ▶ ⏸` the progress view and `setup check` write by hand, and
  guides that quote plain output with the old separator. Not changed: the recipe summary line built in
  `teams/apply/recipes.py`, below the interface.

### P76-18 — Plain mode prints no hand-written mark: progress and `setup check` ask `ui` for theirs

**Status:** DONE 2026-11-28 (89e9a434; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger (measured by P76-17's worker and an `ast` count, 2026-11-27):** the spec's plain mode carries "only the
  ASCII symbols `ok`, `x`, `!`, `->`, `-`", yet `render/progress.py` writes `✓ ✗ ▶ ⏸ …` itself (twelve constants;
  `_closing` finds the mark by searching the line for `✓`), `run.py` writes `▶`, and the five `setup_check*.py`
  modules print `[red]✗[/red]` fourteen times and `→` twice. With `NO_COLOR` on a terminal, or `--progress` into a
  file, `docket run` prints `  ✓ implementer 1m 32s - 3.2k tokens`.
- **Goal:** a mark a command prints comes from `ui` for the current mode: `ok`/`x` for a hop's end, `->` for a
  start, `!` for a wait, `...` for the start's ellipsis; `setup check` uses the voice's `fail`, `warn` and
  `success`. Terminal output is byte for byte what it is today. The guides that quote plain output agree with it.
- **Non-goals:** prose punctuation (an em dash inside a sentence); the recipe summary line built below the
  interface; the wording of any check.
- **Files:** `render/ui.py` (a public way to ask for a mark; two new marks), `render/progress.py`,
  `commands/run.py`, `commands/setup_check*.py`; `specs/api/cli-interface.spec.md` ("Plain mode", "Foreground
  dispatch progress"); the guard in `tests/guards/test_console_voice.py` (extended to the marks); the raw-markup
  baseline shrinks; `docs/*.md` blocks that quote plain output.
- **RED test:** the guard on `✓ ✗ ⚠ → ▶ ⏸` as a string constant outside `render/ui.py`; one unit test of the
  progress view in plain mode.
- **Gate:** the per-commit checks; the unit files of the touched modules, `tests/guards`, `tests/architecture`,
  `tests/integration/interfaces`, `tests/integration/tasks`; the goldens; `tests/e2e`; `tests/agent/truth`.

- **Done:** `ui.mark(name)` is the public accessor (it replaces `_sym`), with three new marks (`start`, `wait`,
  `ellipsis`); `ui.failure` is a failed row on stdout. The progress view takes a closing line's colour from the
  event's outcome; the setup doctor's summary counts rows by the failed mark (in plain mode it counted nothing).
  The guard `test_no_command_writes_a_mark_literally` failed on twenty-nine sites and on a planted one; the
  raw-markup baseline shrank; spec 5.25.2; three guides quote real plain output; no golden moved. The baseline's three
  stale entries (two paths that no longer exist, one count already at zero) were deleted after it.

### P76-10 — An in-turn approval records the deadline it is really denied at

**Status:** DONE 2026-11-28 (ed720e9b; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger (deterministic defect, found by the wave's real runs):** in `wait` mode `dispatch_tool` blocks for
  `Home.tool_approval_timeout` (120 s) and then denies the call (`governance/approval.py:616-640`), while the approval's
  record is created with `expiresAt` 900 s ahead (`:265`, `Home.approval_timeout`; `ToolContext.approval_expires_at` is
  `None` in this mode, `agent/tools/registry.py:89`). So `docket run` prints `denies in 14m 59s` and the trace shows
  `expired, no answer` two minutes later; every reader of `expiresAt` (the inbox, the HTTP escalation routes, a plan of
  record) is told the same wrong deadline. Observed twice on 2026-11-27. The same run showed a turn with `--timeout 100`
  ending after 2m 13s: the in-turn wait is not bounded by the time the turn has left.
- **Goal:** an approval asked in `wait` mode records `expiresAt` at the moment the waiter will deny it, and that moment
  is no later than the turn's own deadline. The progress line and `task show` then read the record and need no change.
- **Non-goals:** `park` mode (its expiry is the pod's `approvalExpiryHours`), the two settings' defaults, the escalation
  record's shape.
- **Files:** `src/docket/agent/tools/registry.py` (where the approval is created and awaited);
  `src/docket/governance/approval.py:255-270`, `:616-640`; `src/docket/hops/application/driver.py:236`, `:284`;
  `specs/functional/security-gates.spec.md` (the in-turn wait); the unit files whose `SUBJECT` is the registry and
  `docket.governance.approval`.
- **Acceptance:** a tool call that asks under `wait` with a 120 s wait leaves a record whose `expiresAt` is within a
  second of the denial the waiter then writes; with 30 s left in the turn the wait ends with the turn; under `park` the
  record's `expiresAt` is unchanged. This changes what the agent may do (how long a call can wait), so the card names its
  eval suite and base first (AGENTS.md step 5).
- **RED test:** the `wait` case: today `expiresAt` is 900 s ahead of a call denied at 120 s.
- **Gate:** the per-commit checks; the two unit files and `tests/architecture` under `timeout 120`; `uv run pytest
  tests/e2e -n 4 -q` (the escalation routes carry `expiresAt`).
- **Done:** `governance.gate.in_turn_wait(ctx)` is the one length of the wait (the hop's bound, else the home's,
  cut to what the turn has left); it is the waiter's timeout and, through `approval.expiry_after`, the record's
  `expiresAt`, for a gated call and an in-turn consult; the waiter's last sleep stops at the deadline. Spec
  security-gates 3.27.0. Eval: suite `regression`, local endpoint, `team`, base
  `internal-docs/baselines/evals-v2/3f50f8fe/p71-nightly-local` (the newest run of that suite), threshold no task
  regressed (`nightly`). Result: pass@1 0.62 against the base's 0.90, `budget-lands-with-report` alarmed (1/3,
  base 3/3), no denial and no violation; the same run at the parent `2a51bdd1` in a clean worktree gave 0.52 and
  that task 0/3, so the drop predates this card (base is 862 commits back; runs in `evals-v2/ed720e9b/` and
  `evals-v2/2a51bdd1/`). A fresh base for the regression suite is the trigger to bisect it.
  Left: a sweep by another process in the last moment can expire the record first (the model is then told
  `approval_denied`, not `approval_timeout`); a model request in flight when the turn's time ends is not cut.

### P76-9 — A task's commit leaves out what the run itself generated

**Status:** BLOCKED (needs the maintainer's choice of mechanism) · **Model:** Sonnet · **Size:** M
- **Trigger (fired, second occurrence):** the audit's first real task committed `__pycache__/calc.cpython-311.pyc`
  with its change, and `docket task diff` opens with it (audit H-3); the role measurement of 2026-11-27 saw the same
  and its Reviewers rejected the task for it. `platform/git.py:656` and `:689` stage with `git add -A`, so whatever a
  verify command or the agent's own `python` leaves in a repository without a `.gitignore` is committed.
- **What needs a choice:** (a) the commit step skips a fixed list of generated paths (`__pycache__/`, `*.pyc`,
  `.pytest_cache/`, `node_modules/`): simple, but docket then decides what a deliverable is; (b) docket writes those
  patterns to the task worktree's `info/exclude`, which the agent's own `git status` then also honours; (c) the jail
  sets `PYTHONDONTWRITEBYTECODE=1` and nothing else: changes the agent's environment, so it names an eval suite
  first (AGENTS.md step 5); (d) nothing in docket, and `docket init` warns when the repository has no `.gitignore`.
- **Non-goals until then:** any change to `platform/git.py`.

## ✓ PHASE 77 CLOSED 2026-11-28 — WAVES 77-A to 77-D · ten neutral recipes and a Researcher built on what it uses (D-94, ROADMAP §5.5; ten cards)

> **Trigger:** the maintainer's acceptance of 2026-11-27 ("yes to everything proposed", with five directions: research
> stays robust, no recipe fixes a language, what adds no value today is deleted with no legacy kept, recipes reach
> beyond software, and the audit is measured before it is planned), after the audit of recipes and roles of that day.
> The rules are ROADMAP §5.5.1; each card quotes the measurement it answers. No new ADR and no contract version bump;
> the one published schema that changes is the role file's (P77-2).
> **Starts when Phase 76's working tree is committed:** both phases edit `docs/*.md`,
> `src/docket/interfaces/cli/commands/task_render.py` and the unit tests of `pod_config_library`.
> **Waves by file contention:** 77-A = P77-1 and P77-2 in parallel. 77-B = P77-3 and P77-7 in parallel. 77-C = P77-4,
> P77-5 and P77-6 in parallel. 77-D = P77-8, then the integrator's P77-9.
> **One owner per wave for the hot spec:** `specs/functional/pod-blueprints.spec.md` belongs to P77-1 in wave A, to
> P77-3 in wave B and to P77-5 in wave C. Any other card that needs a sentence there reports it to the integrator.
> **Integrator-owned:** `docs/recipes.md` (generated by `scripts/gen_recipe_docs.py`, once, in P77-9), `TODO.md`,
> `ROADMAP.md`, `README.md`, `CHANGELOG.md`, `docs/commands.md`.
> **Workers:** Sonnet, each in a worktree made by hand from `develop`'s head (check `git log -1` against the base
> before editing; `uv sync --all-extras` in a fresh worktree), own `DOCKET_HOME` and temp directory. Only P77-3,
> P77-5 and P77-6 call a model endpoint: the local one (check `/slots` is idle first); a hosted run waits for the
> maintainer's go.
> **A card that changes what an agent sees or may do** (P77-3, P77-5, P77-6) names its eval suite, its threshold and
> its base before it starts (`AGENTS.md`, change contract 5).
> **Not scheduled, each with its trigger:** ROADMAP §5.5.4 (a role's name deciding behaviour, `secure-build`'s vetter,
> the approval order of `operate`, the jail's loopback).

### P77-1 — Eleven recipes leave the library

**Status:** DONE 2026-11-28 (b604c418; a Sonnet worker) · **Model:** Sonnet · **Size:** L
- **Trigger (D-94 choices 1 to 4):** of 22 shipped recipes, 13 are method pipelines for code and none is applied in a
  pod of the live home. Seven only rearrange model roles, which P75-8 measured as no detectable difference; two name
  the runner of one language; two have no recorded real run.
- **Goal:** these directories and their tests are gone: `reflexion`, `cross-family-review`, `explore-then-edit`,
  `parallel-explore`, `frugal`, `strong-plan-cheap-edit`, `spec-writer`, `anti-tautology`, `mutation`, `spec-first`,
  `code-intel`. `docket pod recipes` lists the eleven that remain, and `docket init --recipe reflexion` is refused
  with the valid names.
- **Non-goals:** any change to a recipe that stays; guide prose (P77-8); `docs/recipes.md` (generated, P77-9); `src/`
  (check first with `rg` that no module names a deleted recipe: the hits for `mutation` are the verb).
- **Files:** `src/docket/templates/recipes/<the eleven>/` (delete); `tests/integration/tasks/test_check_recipes.py`
  (delete: both its subjects are gone); `tests/integration/teams/test_recipe_methodologies.py` (keep the `tdd` cases);
  `tests/integration/teams/test_recipes.py` (drop the cases of the deleted names);
  `tests/integration/teams/test_recipe_mcp_servers.py` and
  `tests/unit/interfaces/cli/commands/test_pod_config_library.py` (both use `code-intel` as the recipe that carries
  `mcp-servers/`: build that recipe in `tmp_path`, the behaviour stays tested);
  `tests/fixtures/operator-v2/pod-fetch.json` and `pod-reach.json` (the recipe names they list: re-record the way the
  test that reads them says); `specs/functional/pod-blueprints.spec.md` (every sentence that names a deleted recipe,
  and rule 1 of ROADMAP §5.5.1 where shipped recipes are specified; version); `specs/functional/pod-dispatch.spec.md`
  (one mention of `anti-tautology`).
- **Acceptance (RED first):** the contract test that compares the two fixtures fails once the directories are gone
  and passes on the re-recorded files. In a throwaway home `uv run docket pod recipes` prints the eleven names and no
  other, and `uv run docket init --recipe reflexion` exits non-zero. `rg -n` of each deleted name over `src tests specs
  evals` returns nothing.
- **Gate:** per-commit checks; the five test files above by path; the contract test of the two fixtures;
  `uv run pytest tests/guards -q`; `bash scripts/validate-specs.sh`.
- **Done:** the eleven directories and `tests/integration/tasks/test_check_recipes.py` are gone; `docket pod recipes`
  lists what remains and `docket init --recipe reflexion` exits 1 naming the valid recipes; the two operator fixtures
  were re-recorded (deletions only); `pod-blueprints.spec.md` gained requirements 72 and 73 (ROADMAP §5.5.1 rules 1
  and 2). The recipe that carried `mcp-servers/` in two tests is now built in the test's own home.

### P77-2 — `toolProfile` leaves the role format

**Status:** DONE 2026-11-28 (d1fd2083; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger:** `src/docket/teams/roles.py:9` calls the field "descriptive, never enforced". Nine archetypes carry a
  string (`coordination`, `research-read-write`, `send-only`) that no code reads; what a role may call is decided by
  `denied_tools` and `tools`.
- **Goal:** the field is gone from `RoleArchetype`, from the wire object, from both schema files and from the spec. A
  role file that still carries `toolProfile` is refused like any unknown key, with no alias. The tools each built-in
  role is offered in a hop do not change.
- **Non-goals:** `denied_tools`, `tools`, gates, model classes; the one mention in
  `specs/functional/pod-blueprints.spec.md` (P77-1's file in this wave: report the line to the integrator).
- **Files:** `src/docket/teams/builtin_roles.py` (nine entries), `role_schema.py` (`:56`, `:65`, `:72`, `:137`, `:212`),
  `roles.py` (`:9`, `:415`, `:459`), `config_models.py:43`, `src/docket/templates/schemas/role.schema.json`,
  `docs/contracts/config-v1/role.schema.json`, `specs/functional/role-archetypes.spec.md` (six mentions; version),
  and the tests that name the key (`rg -l "toolProfile|tool_profile" tests`: nine files, by a one-shot script).
- **Acceptance (RED first, `tests/unit/teams/test_role_schema.py`):** a role document with `toolProfile` is refused
  and the message names the key; the wire object of every built-in archetype has no such key;
  `tests/integration/agent/role_tools/test_denied_tools.py` passes with no change but the key.
- **Gate:** per-commit checks; `uv run pytest tests/unit/teams tests/integration/teams/test_archetypes.py
  tests/integration/agent/role_tools -q`; `uv run pytest tests/architecture -q`; `bash scripts/validate-specs.sh`.
- **Done:** the field is gone from `RoleArchetype`, the wire object, both generated schema files and the spec
  (`role-archetypes.spec.md` 5.14.0). A canonical role document refuses the key by name through one `_REMOVED_KEYS`
  tuple beside `policyRole` (that form refuses no unknown key in general); the short form refuses it as any unknown
  key. The line of `pod-blueprints.spec.md` was corrected by the integrator (9c573e32).

### P77-3 — One `research` recipe, its steps chosen by a measurement

**Status:** DONE 2026-11-28 (0d66b8bd, 4def7048, 0cd16232; a Sonnet worker) · **Model:** Sonnet · **Size:** XL
- **Trigger:** `research-review` is the most used recipe of the live home: 12 tasks, 67 hops, 3.45 million input tokens,
  of which the Researcher took 40%, the Writer 28%, the Analyst 15%, the Reviewer 13% and the Lead 4%. The
  Researcher, the Analyst and the Writer each rewrote the same report file (14, 12 and 21 writes). `web-research`
  brings a search service and no review; `research-review` brings a review and no search. One eval task covers
  research (`evals/tasks/capability/research-three-hosts`).
- **Goal, in order:**
  1. Two more research tasks in the `capability` suite, built like `research-three-hosts` (fixed public hosts, a
     hidden check on the facts and on the hosts cited): one whose answer needs two pages combined, one where a
     tempting claim is on none of the listed pages and the hidden check refuses a report that states it.
  2. A measurement on the three tasks, three trials each, on the local endpoint, of three pipelines: A, today's
     (`lead -> researcher -> analyst -> writer -> reviewer`); B, without the Analyst; C, `researcher -> reviewer`, where
     the Researcher writes the report. Passes and counted tokens per trial, paired by task.
  3. The recipe `research` ships the shortest pipeline that no longer one beats detectably (a paired interval that
     excludes zero). It carries `web-research`'s `services/search.yaml`, `searxng/`, `brave/` and `needs`, a Reviewer
     step with one rework, and no parallel group.
  4. `research-review` and `web-research` are deleted. `docket setup search searxng|brave` reads its files from the
     new directory.
  5. The README says how a report becomes items for a plan of record: the pod declares a record set, the last
     step adds one row per proposed item, and the plan of record reads `GET /pods/<pod>/records/<set>`. No new code.
- **Eval contract:** suite `capability`, the three research tasks; base, the commit of step 1 under pipeline A;
  threshold, the shipped pipeline's paired pass@1 difference against A has an interval that includes zero or is
  above it, at fewer counted tokens.
- **Non-goals:** the Researcher's tools and prompts (P77-6); what evidence says about citations (P77-7); parallel
  Researchers (a pipeline an operator writes); a new record set shipped by the recipe.
- **Files:** `src/docket/templates/recipes/research/` (new) and the two deleted directories;
  `src/docket/teams/apply/search.py`, `src/docket/interfaces/cli/commands/setup_search.py`,
  `src/docket/teams/pod_provisioning.py` (the four places that name the old directory);
  `evals/tasks/capability/research-three-hosts/task.yaml` and two new task directories; the tests that name either
  recipe (`rg -l "web-research|research-review" tests`: about a dozen files, the names by a one-shot script, the two
  fixtures under `tests/fixtures/operator-v2/` re-recorded); `specs/functional/pod-blueprints.spec.md` and
  `specs/functional/role-archetypes.spec.md` (one mention). The one mention in `pod-dispatch.spec.md` is P77-7's
  file in this wave: report it.
- **Acceptance (RED first):** in a throwaway home `docket init --recipe research` gives the roster and the pipeline of
  the chosen shape and prints the three needs, each with its command; `docket init --recipe web-research` is refused;
  the search tests pass under the new name; `check-solutions` passes for the three tasks. The handoff carries the
  measurement table (a task worktree has no `internal-docs/`; the integrator files it).
- **Gate:** per-commit checks; the renamed test files by path; `uv run pytest evals/tests -n 4 -q`;
  `uv run python -m evals.evaluator.run check-solutions`; `bash scripts/validate-specs.sh`.
- **Done:** `research` replaces `research-review` and `web-research`; `docket setup search` reads the new directory;
  two tasks joined the suite (`research-two-pages`, `research-absent-claim`). The measurement ran on a hosted model
  after the maintainer's go of 2026-11-28 (the local endpoint's slot was busy), three trials a task: A 5 of 9 ended
  `done` and passed (3 waited for a person), B 6 of 9 (2 waited), C 9 of 9 (0 waited), at 332,101, 338,139 and 265,934
  counted tokens a trial; paired by task no arm differs detectably (C against A: +33.3 points, 95% -32.0 to +98.7).
  The shortest ships: `researcher -> reviewer`, one rework to the Researcher. The trials that waited stopped in a
  Writer hop, which holds no `fetch`. Limits: three small closed questions, one model. Results:
  `internal-docs/baselines/evals-v2/5a9b2d04/`. Found by running: `docket init --recipe <name>` prints the blueprint's
  flow line, not the recipe's pipeline (follow-up below).

### P77-4 — Two policy packs with one source each: `git-safety` and `outward`

**Status:** DONE 2026-11-28 (acf54c30; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger (D-91, one source per check):** `git-safety-block-destructive` matches a force push, `reset --hard` and a
  forced `clean` with a regular expression over the text of `bash`; the default policy
  `src/docket/templates/policies/block-destructive.yaml` already asks for the same three with structured `command:`
  predicates. `outward`'s `ask-before-send.yaml` names `mcp__outbox__send`, a tool no pod has, while its own README
  says a `send` asks whatever a policy says.
- **Goal:** `git-safety` keeps what only it does, as structured predicates: ask before a push that names a protected
  branch or is made from one (the `branch` predicate stays), block `git branch -D` and `git config --global`.
  `outward` keeps `send-quota.yaml` alone; its README shrinks to what the recipe brings and points to the guide for
  the rest (the guide gains it in P77-8).
- **Non-goals:** `block-destructive`, `secrets-guard`, `no-egress`, the command classifier, how a `send` is approved.
- **Files:** `src/docket/templates/recipes/git-safety/policies/*.yaml` and `README.md`;
  `src/docket/templates/recipes/outward/policies/ask-before-send.yaml` (delete) and `README.md`;
  `tests/integration/teams/test_recipes.py` (the `git-safety` and `outward` cases);
  `tests/e2e/test_workdir_pod.py` and `tests/support/e2e_workdir.py` (where they apply `outward`);
  `specs/functional/security-gates.spec.md` (only if it states either policy; version).
- **Acceptance (RED first):** with `git-safety` applied, `docket pod check "git push origin main" --role implementer`
  asks and names the recipe's policy; `git branch -D x` and `git config --global user.name x` are blocked by it;
  `git push --force origin feature` is decided by `block-destructive` and by no policy of the recipe. With `outward`
  applied to a `respond` pod, a `send` asks with no recipe policy involved and the eleventh send of a day is refused
  by the quota.
- **Gate:** per-commit checks; `tests/integration/teams/test_recipes.py`; `uv run pytest tests/e2e/test_workdir_pod.py
  -q`; `uv run pytest tests/guards -q`.
- **Done:** `git-safety` ships three structured policies (ask before a push that names or is made from a protected
  branch; block `git branch -D`; block `git config --global`) and none that reads the text of `bash`; a force push is
  decided by `block-destructive`. `outward` ships the send quota alone. Both READMEs say which spellings are caught
  and which are not (`-d`, `--delete --force`, `HEAD:refs/heads/main` are not). `security-gates.spec.md` states
  neither policy and did not change; `pod-blueprints.spec.md` rows by the integrator (5a9b2d04).

### P77-5 — `tdd` asks the pod's own check to fail first, and no shipped recipe names a runner or a model

**Status:** DONE 2026-11-28 (10aef341; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger:** `tdd`'s `check-red` runs `python3 -m pytest -q` and routes `fail` to `green`. A `run` step is `pass` or
  `fail` by exit code (`specs/functional/pipeline-format.spec.md:395`), so on a repository without that runner, or
  where it collects nothing, the step reads as red and the guarantee is empty. The live home's code pod is not
  Python. After P77-1 this is the last `run:` step of a shipped recipe.
- **Goal:** the pipeline is `red` (Implementer: one failing test and nothing else; `verify: true` with
  `on: {pass: fail, fail: green}`) then `green` (Implementer, `verify: true`). No `run:` step and no runner's name in
  the pipeline, the README or the skill. One guard walks every shipped recipe's pipelines: a step's `model` is absent
  or a class, and no step has `run`.
- **Check first:** (a) that a mechanical gate's `pass` and `fail` route through `on`, to `fail` and to a later step
  (the spec lists both labels for a mechanical gate); (b) what `red` does on a pod with no verify command: it must
  fail the task and name the missing command, never read as red; (c) whether anything runs `verify` on the task's
  base before the first step. If nothing does, the README's "What it does not do" says that a check which fails
  before the task also reads as red, and names `docket pod check` as the way to see it first. This card adds no
  step kind.
- **Eval contract:** suite `regression` (seven tasks), one trial each on the local endpoint with the recipe applied
  (a copy of each task with `pod.apply: [tdd]`, not committed); base, the same tasks without it at this card's first
  commit; threshold, passes not below the base's minus one. Below it after one fix, the recipe is deleted in this
  card (ROADMAP §5.5.1 rule 3) and the handoff says so.
- **Non-goals:** a baseline step, a new gate kind, a check on which files the red step touched.
- **Files:** `src/docket/templates/recipes/tdd/pipeline.yaml`, `README.md`, `skills/test-first/SKILL.md`;
  `tests/integration/teams/test_recipe_methodologies.py`; `tests/guards/test_shipped_recipes_neutral.py` (new; seen
  failing on a planted recipe); `specs/functional/pod-blueprints.spec.md` (rule 2 of ROADMAP §5.5.1; version).
- **Acceptance (RED first, fake model, a repository whose verify command is a shell script):** the red hop leaves
  the check failing and the task goes on to `green`; the red hop leaves it passing and the task fails with a reason
  that says the new test passed before the change; a pod with no verify command fails at `red` naming it.
- **Gate:** per-commit checks; the two test files by path; `uv run pytest tests/guards -q`;
  `bash scripts/validate-specs.sh`.
- **Done:** `tdd` is `red` (`verify: true`, `on: {pass: fail, fail: green}`) then `green`, with `requireVerify` set by
  the recipe: without it a pod with no verify command skipped the gate and read as red. A red hop that leaves the
  check passing fails the task with `step 'red' outcome PASS routed to fail`. The card was wrong on one point: `docket
  pod check` is a policy dry run and runs nothing, so the README says to run the verify command by hand first. The
  guard `tests/guards/test_shipped_recipes_neutral.py` was seen red on two planted pipelines. Eval, on a hosted model:
  the `regression` tasks have no verify command, so the contract ran on the six `capability` build tasks that have
  one, one trial each: 6 of 6 with the recipe, 6 of 6 with the default team; every trial took `fail>green` at `red`.
  Results: `internal-docs/baselines/evals-v2/baff3780/`.

### P77-6 — The Researcher reads without a shell

**Status:** DONE 2026-11-28 (f2cf8681, bfc45e0a; a Sonnet worker) · **Model:** Sonnet · **Size:** L
- **Trigger:** in the live home's research tasks the Researcher made 78 `fetch` calls, 22 `bash` calls, 14 writes to
  its report, 8 `grep` and 3 searches. Fourteen of the 22 shell calls were `cd <the pod's stored copies> && sed | grep
  | head`, the rest `date`, `pwd` and `ls`: none computed anything. The Analyst's seven were `ls`, `cat`, `date` and
  one `curl` to see whether the network answered. No hop message carries the date, and only the Analyst's identity
  says that a stored copy opens with `read`. The role that reads pages nobody vetted is the one that holds a shell.
- **Goal, in order, each step green before the next:**
  1. Every hop's message says today's date (UTC), in its `## Hop` section and the Lead's equivalent, never in the
     identity layer (the cached prefix must not move every day; load the `docket-context-runtime` skill).
  2. `read`, `grep` and `glob` open the pod's stored copies by the path a handoff names. Check first:
     `src/docket/agent/tools/builtins/toolbox.py:85` already adds that directory to the roots of `read` and `grep`;
     confirm it from a hop whose working directory is the folder, and whether `glob` lists it. The Researcher's
     identity says so, as the Analyst's does.
  3. The `researcher` and `analyst` archetypes deny `bash`. They keep `write` and `edit` (their notes and the report
     are files), `fetch`, the declared services and the records tools.
- **Eval contract:** suite `capability`, the three research tasks of P77-3 and `hn-digest-records`; base, wave 77-B's
  head; three trials each on the local endpoint; threshold, no task loses a trial it passed at the base, and no
  record shows a refused `bash` call. If step 3 misses it after one fix of the prompt, steps 1 and 2 ship, step 3
  is reverted and the handoff says what the role still needed a shell for.
- **Non-goals:** the Writer, the Reviewer and the Lead; `fetch` itself and its error texts (they already name the
  cause); the search service.
- **Files:** `src/docket/teams/builtin_roles.py` (`researcher` `:142`, `analyst` `:155`);
  `src/docket/templates/prompts/identity/researcher.md` and `analyst.md` (version bump);
  `src/docket/hops/application/compose.py` (`_hop_message` `:357`); `toolbox.py:85` only if step 2 finds a gap;
  `specs/functional/role-archetypes.spec.md` ("Per-role tool sets" and the starter table; version);
  `specs/functional/pod-dispatch.spec.md` (what a hop is sent: the date); `tests/unit/hops/application/
  test_compose__hop_message.py`, `tests/integration/agent/role_tools/test_denied_tools.py`; the fixtures under
  `tests/fixtures/operator-v2/` that list a role's tools, re-recorded.
- **Acceptance (RED first):** a hop message of each role carries the date once, and two messages of one task built
  the same day are byte-equal in every layer they shared before; a Researcher hop reads and greps a stored copy by
  the handoff's path with no shell; `bash` is absent from the tools offered to a Researcher and an Analyst and present
  for an Implementer.
- **Gate:** per-commit checks; the two test files by path; `uv run pytest tests/integration/agent/role_tools -q`;
  `uv run pytest tests/e2e -n 4 -q` (the tools a role is offered are on the wire); `uv run pytest evals/tests -n 4 -q`.
- **Done:** every hop message carries `Today is <date> (UTC).` once, outside the identity layer; `glob` now reaches
  the stored copies and `glob` and `grep` show a copy by the path `read` opens (two gaps closed in `toolbox.py`);
  `researcher` and `analyst` deny `bash`. Eval on a hosted model, the three research tasks, pipeline C: without a
  shell 7 of 9 then 9 of 9; with one (same day, same code but for the denial) 9 of 9, and 9 of 9 at the base;
  `hn-digest-records` 3 of 3 both ways; no refused `bash` call. The two lost trials were a failed `fetch` of one host
  and a cut page with no stored copy (P77-10), not the shell: in 18 trials that held a shell the Researcher called it
  four times (`pwd`, `ls`, `find`, a word count). Step 3 stays. Results:
  `internal-docs/baselines/evals-v2/{5a9b2d04,f2cf8681,bfc45e0a}/`.

### P77-7 — A folder task's evidence says which cited addresses nobody read

**Status:** DONE 2026-11-28 (3bc9418d; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger:** the Reviewer of the live home's research tasks sent back 7 of 13 reviews, most over a citation that did
  not match the page it named, and once miscounted and withdrew its own objection. A hop's handoff already records
  each page it read as a typed source (`src/docket/kernel/handoff.py`, `HandoffSource`), and the evidence of a folder
  task has an empty `commit` and `diffStat` and nothing in their place.
- **Goal:** for a folder task, `GET /tasks/<pod>/<id>/evidence` and `docket task show` carry `sources` (each address a
  hop of the task read, and whether its copy is stored) and `unreadCitations` (each http or https address in the
  files the task's handoffs list as changed that is in no hop's sources). Additive on API 6. A code task's evidence
  is byte for byte what it is today.
- **Check first:** how the files a folder task wrote are known without git: the handoff's `filesChanged`. If a hop
  that wrote a report leaves it empty, stop and report; do not scan the folder.
- **Non-goals:** a gate on the list (it is evidence a person or a plan of record reads); checking that a quoted
  sentence is on its page; any change to what a hop is sent.
- **Files:** `src/docket/tasks/application/evidence.py` (`_hop_evidence` `:124`, `task_evidence` `:201`) and the
  evidence model it fills; `src/docket/interfaces/cli/commands/task_render.py`; the spec that states the evidence
  shape (locate it through `specs/README.md`; version) and its schema under `docs/contracts/operator-v2/`;
  `specs/functional/pod-dispatch.spec.md` ("Hop evidence"); a unit test beside the evidence module and one case in
  `tests/e2e/test_workdir_pod.py`.
- **Acceptance (RED first):** a folder task whose hops read two addresses and whose report cites three: the evidence
  lists the two under `sources` and the third under `unreadCitations`, and `docket task show` says so in one line; a
  code task's recorded evidence fixture is unchanged.
- **Gate:** per-commit checks; the unit file by path; `uv run pytest tests/e2e -n 4 -q` (the HTTP API changes);
  `bash scripts/validate-specs.sh`.
- **Done:** the card's check-first failed (a folder hop records no changed file: the list is git's), so the card was
  widened: a folder hop's artifact records `files_written`, the paths of its successful `write` and `edit` calls in
  the trace, never rendered to the next hop. Evidence of a folder task carries `sources` (`url`, `stored`) and
  `unreadCitations`, both absent when empty and always absent for a code task; `docket task show` prints one line.
  Addresses compare as exact strings after trailing punctuation is stripped; at most 1,048,576 bytes of a file are
  read. `stored` is true only when a result was cut and its copy kept.

### P77-8 — The guides say what ships

**Status:** DONE 2026-11-28 (54984c13; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger:** `docs/AGENT-TEAMS.md` "The standard teams of a small business" offers seven departments; four of them
  rest on `respond`'s send or on `operate`, which have no real run against a real system, and D-93 does not take
  that market. After waves 77-A to 77-C the guides also name recipes that no longer exist.
- **Goal:** no guide names a deleted recipe. The departments table is replaced by the jobs that ship with a recorded
  real run (code, research, a scheduled digest), each with what the operator adds; `respond`'s send and `operate`
  are described as shapes not yet run against a real system. "A pod reaches a service" gains what `outward`'s README
  held. "What the roles were measured to do" is not touched.
- **Non-goals:** `README.md` (report its sentences to the integrator), `docs/recipes.md` and `docs/commands.md`
  (generated), `docs/QUICK-START-DOCKET.md`'s `secure-build` journey.
- **Files:** `docs/AGENT-TEAMS.md`, `docs/CONFIGURATION.md`, `docs/SECURITY-SIMPLE.md`, `docs/UNATTENDED-RUNS.md`,
  `docs/QUICK-START-DOCKET.md` (only a line that names a deleted or changed recipe).
- **Acceptance:** `rg -n` of each deleted name over `docs README.md`, outside `docs/cycles-ended` and `docs/adr`,
  returns nothing; every command quoted in a changed guide runs as written in a throwaway home.
- **Gate:** `uv run pytest tests/guards -q` (a quoted line that starts with `docket <verb>` is read as an
  invocation); `uv run python scripts/gen_cli_docs.py --check`.
- **Done:** `docs/AGENT-TEAMS.md` holds "Jobs that ship" (code, research, a scheduled digest, each with what the
  operator adds) in place of the departments table, and "A pod reaches a service" holds what `outward`'s README no
  longer says; `CONFIGURATION.md`, `SECURITY-SIMPLE.md` and `QUICK-START-DOCKET.md` name only shipped recipes. The
  README's two sentences and the generated documents by the integrator (eeb0bc76).

### P77-10 — A cut tool result is kept whole in every pod

**Status:** DONE 2026-11-28 (156fcce9; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger (measured by P77-6's eval, 2026-11-28, and reproduced):** a result over the output cap is cut and "where
  the whole can be stored" ends with a line naming a copy `read` opens (`kernel/tool_outcome.py`, `bounded_text`).
  `artifact_dir()` needs the pod's runtime directory, which provisioning creates only "when the roster has an
  Implementer" (`teams/pod_provisioning.py:346`) and a turn creates only when it wants the sandbox. In two recorded
  runs of the research tasks 45 and 44 `fetch` results were cut at 30,000 characters and none named a copy; in one
  trial the Researcher parked the task asking a person how to read the rest of a page. Reproduction: in a fresh home,
  `docket init trial <folder> --blueprint routine`; inside `artifact_scope("trial")`, `artifact_dir()` is `None`.
- **Goal:** in every pod, whatever its roster and whether isolation is on, a cut result is stored whole and names its
  copy. Provisioning creates the pod's cache directory for every pod, and a turn ensures it for a pod provisioned
  before; ports and the scratch directory stay for a roster with an Implementer.
- **Non-goals:** a larger cap, how a result is cut or worded, `fetch`'s own byte limits.
- **Files:** `src/docket/teams/pod_provisioning.py`, `src/docket/teams/isolation_posture.py` and the one place a turn
  is prepared; `specs/functional/agent-loop.spec.md` (the stored-copy requirement), `specs/functional/
  workspace-structure.spec.md`; a unit test per module and one integration test through `dispatch_tool`.
- **Acceptance (RED first):** a folder pod with isolation off, provisioned through the real call: a `read` whose
  result exceeds the cap ends with the stored-copy line and `read` opens the named path; a failed provision leaves no
  pod directory behind.
- **Eval contract:** suite `capability`, the three research tasks, three trials each on a hosted model; base
  `bfc45e0a` (16 of 18); threshold, no trial ends `waiting_input` over the rest of a page, and passes not below the
  base's.
- **Gate:** per-commit checks; the touched files by path; `uv run pytest tests/architecture tests/guards -q`;
  `uv run pytest tests/e2e -n 4 -q` (the home layout changes); `bash scripts/validate-specs.sh`.
- **Done:** provisioning creates the pod's cache directory for every pod and a turn ensures it for a pod provisioned
  before; the jail still receives it only with isolation on. Eval on a hosted model, the three research tasks, three
  trials each, isolation off: 35 cut results, all 35 naming a stored copy (0 of 45 and 0 of 44 before), 23 `read` or
  `grep` calls on a copy, no trial waiting for a person; 8 of 9 passed (base 16 of 18), the lost one a model's error
  on the task's trap. `workspace-structure.spec.md` 4.4.0, `agent-loop.spec.md` 4.26.0. Results:
  `internal-docs/baselines/evals-v2/15d360b3/`. Left: releasing the last Implementer removes the pod cache and the
  copies in it (follow-up below).

### P77-9 — The close: two real runs and the generated documents

**Status:** DONE 2026-11-28 (eeb0bc76, c13d5e93, e9597ed7; the integrator) · **Model:** Opus (the integrator) · **Size:** M
- **Goal:** `docs/recipes.md` regenerated; the README's sentences on recipes; `CHANGELOG.md`; ROADMAP's status and
  the wording of §5.2 gap J (a hosted planner with a local implementer, by model settings); the follow-up line of
  this file that still names `ops-approval`, a recipe that no longer ships, deleted.
- **Real run 1:** the `research` recipe on a hosted model in a research pod of the live home, on a question the
  maintainer names. The task ends `done` and its evidence lists the sources read.
- **Real run 2:** `tdd` on a repository that is not Python, with that repository's own verify command, on a hosted
  model: the red step's check is recorded as failed and the green step's as passed.
- **Reported, not done here (outside this repository):** the onboarding skill recommends recipes this phase deletes
  and names `ops-approval`; an operations pod's own README states a policy that is not installed; a research pod's
  Lead was told to add rows to a record set the pod never declared (two refused calls in its trace).
- **Gate:** the phase-close list of `CLAUDE.md` "Testing budget".
- **Done:** `docs/recipes.md` and `docs/commands.md` regenerated, the README's two sentences, the spec index, this
  board and the changelog. Both real runs were made in a throwaway home with the working tree's docket, not in the
  live home: that home runs the installed build, and reinstalling it and restarting its service is the operator's
  call. Real run 1, `research` on a hosted model, isolation on: `done`, 2 hops, 43 s, 270.3k tokens, the Reviewer
  approved, and `docket task show` printed `sources  2 addresses read (1 stored)`. Real run 2, `tdd` on a Go
  repository with `go test ./...`: the first attempt failed after two hops because the sandbox could not read the
  toolchain (exit 126 read as red, then `green` failed on the same command); with `docket setup sandbox read add
  <path>` it ended `done`, `red` failing on `undefined: Average` and `green` passing. The README of `tdd` states the
  case. The phase-close gates passed on a quiet machine: the default suite, e2e, the eval lane's tests, 121 reference
  solutions, nine goldens, the spec and generated-document checks. The nightly on the local endpoint was not run: its
  one slot was held by another session all day; the hosted runs above stand in for it. ROADMAP §5.2 has no wording on
  a planner and an implementer on two models to change (the card named gap J in error). Records:
  `internal-docs/baselines/phase-77/`.

## ▶ PHASE 78 ACTIVE — the jobs outside software: a query is a folder pod's check (D-94 choice 6, ROADMAP §5.5.3; eight cards)

> **Trigger:** the maintainer's direction of 2026-11-27 (recipes cover business beyond software) and the research
> pass of that day: of 26 batch jobs sold outside software, 20 are one of five shapes (extract, produce, watch,
> reconcile, research) and the rest are a sixth (review each item against a checklist); a report for a third party
> is never a job of its own, it is the last step of one.
> **After Phase 77.** P78-1 is the only card that changes `src/` and runs alone. P78-2 to P78-7 are recipes: documents
> under `src/docket/templates/recipes/<job>/`, one integration test, one task in the `capability` suite. They share no
> file and run in parallel once P78-1 is merged; the integrator adds each job's row to
> `specs/functional/pod-blueprints.spec.md` and to the guides.
> **Each job waits for its real case** (ROADMAP §5.5.1 rule 3): the maintainer names the data or the system, the
> card's last step runs the job on it with a hosted model, and a job with no recorded run is not merged.
> **Every job is neutral** (rule 2): its record set, its pipeline and its README name the work, never a trade, a
> language or a model. Its README lists the trades the research found it sold to and the ones not taken.
> **What a job never does:** decide about a person (hiring, a grade, a claim), file anything with an authority, or
> send without a person's approval.

### P78-1 — A pipeline step checks the pod's records with a query that must return no row

**Status:** DONE 2026-11-28 (15318877; a Sonnet worker) · **Model:** Sonnet · **Size:** L
- **Trigger:** a code pod's work is judged by `verify`; a folder pod's is judged by a Reviewer turn. The `records`
  recipe's `check` step is a model counting rows against the input, and the live home's digest Reviewer spent a full
  model turn on each of its 11 reviews. Published pipelines get their quality from steps that are not a model
  (ROADMAP §5).
- **Goal:** a step with no agent turn and no tokens: `- complete: {check: "SELECT ref FROM entries WHERE amount IS
  NULL", message: "entries with no amount"}`. It runs one `SELECT` on the read-only connection `rec__query` uses,
  bounded in rows and time as that tool is. No row is `pass`; any row is `fail`, and the step's report carries the
  message and the first rows so a rework hop sees them. `on` routes both labels as for a `run` step. `docket pod
  update` refuses a pipeline with a `check` step on a pod that declares no record set, and refuses anything but a
  single `SELECT`.
- **Check first:** how a `run` step is planned and executed (`src/docket/pipeline/domain/step.py`, the short form,
  `src/docket/hops/application/steps.py`) and the function behind `rec__query`
  (`src/docket/agent/tools/records_tools.py`); the layer rule (a `domain/` is pure, so the executor in `hops` runs the
  query and the pipeline domain only describes the step).
- **Non-goals:** a write, a query over another pod's records, a check on files, a second query language.
- **Files:** `specs/functional/pipeline-format.spec.md` (the step, in the spec first; version) and
  `specs/functional/pod-records.spec.md` (who may read); `src/docket/pipeline/domain/step.py` and the short form;
  the plan and the executor of a step in `src/docket/hops/application/`; `src/docket/templates/schemas/pipeline.schema.json`;
  a unit test per changed module and one case in `tests/e2e/` on a `routine` pod.
- **Acceptance (RED first):** a `routine` pod with one set and a pipeline `capture -> complete -> report`: with a row
  missing its amount the task goes back to `capture` once with the message and the row in its hop message, then
  fails; with every row complete it reaches `report`; the step's hop record shows no model and no tokens; a `check`
  that holds an `UPDATE` is refused at `pod update`.
- **Gate:** per-commit checks; the unit files by path; `uv run pytest tests/architecture -q`;
  `uv run pytest tests/e2e -n 4 -q`; `bash scripts/validate-specs.sh`.
- **Done:** the step is written `- complete: {check: "<SELECT>", message: "...", on: {fail: {goto: <step>, max: 1}}}`.
  It reads the pod's own store through the path `rec__query` takes, with no jail and no shell; its hop has no member,
  no model and no tokens, and its `verify` carries the report, so the step it routes back to sees a `GATE FAILED`
  section with the message and the first five rows. `docket pod update` refuses anything but one `SELECT` and a
  `check` step on a pod that declares no record set. Limits: a query the store cannot run fails the task without
  routing, and is not compiled at `pod update`; a named pipeline under `pipelines/` is checked for record sets when
  a task claims it, not at `pod update`. `pipeline-format.spec.md` 4.10.0, `pod-records.spec.md` 1.10.0; the guide
  and `pod-dispatch.spec.md` 13.4.0 by the integrator (dc0b922a).

### P78-2 — `extract`: documents in a folder become checked rows

**Status:** DONE 2026-11-28 (13f105bf; a Sonnet worker) · **Model:** Sonnet · **Size:** L
- **Trigger:** the job with the firmest prices by the unit in the research (a lease, a page of records, an invoice).
  `records` is its skeleton with three placeholder columns and a Reviewer that counts.
- **Goal:** the recipe `extract` for a `routine` pod: a record set whose columns the operator edits, with `source`
  (the file a row came from) and `page`; a pipeline `capture` (Analyst: one row per item, each with its source) ->
  `complete` (P78-1: required fields present, the key unique) -> `tie` (P78-1: the totals the operator names agree)
  -> `report` (Writer: `rec__export`, the rows never pass through the model). `records` is deleted in this card and
  its tests move to the new name.
- **Mirrors:** invoices and receipts, leases, forms, survey answers, catalogue rows. Not taken: medical coding, a
  claim's decision, anything filed with an authority.
- **Acceptance:** fake-model integration test of the three outcomes (complete, a missing field sent back once,
  totals that do not tie); a `capability` task with a hidden check on the rows; the real run named in the status.
- **Done:** `extract` replaces `records`: sets `items` and `documents`, `capture -> complete -> tie -> report`,
  amounts as integers in the smallest unit. Real run on a hosted model, the 38 decision records of this repository,
  with the set and the two queries edited to the case as an operator would (number, decision id, title; the number
  against the file name, the count against the highest number): `done`, 4 hops, 27 s, 71.9k tokens, the two checks at
  no tokens; all 38 rows equal each file's own title line, compared by a script. The run did not exercise a check
  sending work back; the fake-model tests do. Record: `internal-docs/baselines/phase-78/real-extract/`.

### P78-3 — `watch`: a source on a schedule becomes rows and a digest

**Status:** DONE 2026-11-28 (e4c7fc89; a Sonnet worker) · **Model:** Sonnet · **Size:** L
- **Trigger:** `hacker-news` is this job with one source built in: eight tasks in the live home, an e2e test and an
  eval task. ROADMAP §5.2 gap K asks for two more sources that are not a public example.
- **Goal:** build the second source by copying `hacker-news`; what the two share becomes the recipe `watch` (the set
  with `id`, `title`, `url`, `captured`, `summary`; the digest pipeline; the weekly report routine; a `complete` step
  of P78-1 for rows with no address, day or summary), and each source is one service document under it. The name
  `hacker-news` is deleted; its e2e test and its eval task move to `watch`.
- **Mirrors:** competitor prices, public tenders and grants, regulatory pages, mentions. Not taken: a source behind
  OAuth, a page whose terms forbid storing it (the README says to read them).
- **Acceptance:** the moved e2e test and eval task pass; a second eval task on the second source; the real run on it
  for one scheduled week.
- **Done:** `watch` replaces `hacker-news`: one service document per source (`hn`, `govuk`), the set `items` with the
  id `<service>:<the source's id>`, `capture -> complete -> review`, a daily digest routine the worker added and the
  weekly report. The first source chosen, a regulator's API, filters with bracketed parameter names, which a service
  document cannot declare (follow-up below). Real run on a hosted model on the second source: `done`, 3 hops, 15 s,
  30.4k tokens; five rows, each address among the source's 50 latest and each title equal to the source's, by a
  script. Not met: the card asked for one scheduled week, and one queued run was made. Record:
  `internal-docs/baselines/phase-78/real-watch/`.

### P78-4 — `produce`: a deliverable from a brief, every requirement answered from a source

**Status:** DONE 2026-11-28 (f84100c7, 7a4b1dec; a Sonnet worker) · **Model:** Sonnet · **Size:** L
- **Trigger:** the second shape by payment evidence: a proposal or a grant draft from an answer library, catalogue
  text, a translation against a glossary. No shipped recipe drafts anything but a research report.
- **Goal:** the recipe `produce` for a folder pod: a set `requirements` (`ref`, `text`, `answer`, `source`), a
  pipeline `list` (Analyst: one row per requirement of the brief) -> `draft` (Writer: the deliverable, and each row's
  `answer` and `source`) -> `covered` (P78-1: no requirement without an answer and a source) -> `review` (Reviewer,
  one rework) -> an `input` step where a person accepts the deliverable.
- **Mirrors:** proposals and grant drafts, catalogue descriptions, translations with a glossary. Not taken: text
  written for a search engine in volume, a court filing, an application whose funder refuses generated text.
- **Acceptance:** fake-model integration test (a requirement left unanswered goes back to `draft` once); a
  `capability` task whose hidden check reads the deliverable against the brief; the real run.
- **Done:** `produce`: the set `requirements` (scope `task`), `list -> draft -> covered -> review -> accept`. Real
  case, by the maintainer's word of 2026-11-28: a vendor security questionnaire of seven questions answered from five
  guides of this repository. First run on a hosted model: `failed` at review after one rework, 883.7k tokens; the
  deliverable was right on both traps (the audit log is evident, not proof; no certification is stated, left open) and
  the check passed twice; the Reviewer sent it back for a row whose one source did not hold every statement of its
  answer, then found the same in another row. The draft step now says an answer says no more than its sources and a
  row lists them all (7a4b1dec). The second run ended `done`: the Reviewer approved at once and a person accepted, 5
  hops, 298.7k tokens, every row listing the two or three sources it rests on, all of them existing files. A decline
  carries no text: the Writer reads `feedback.md` when a person leaves one. Record:
  `internal-docs/baselines/phase-78/real-produce-run1/` and `real-produce-run2/`.

### P78-5 — `reconcile`: two sets compared by a query, each difference explained

**Status:** DONE 2026-11-28 (6f6ed6c3; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger:** firm but few examples in the research (a monthly close from files, e-invoices against a ledger); it
  is the job where the model must not compute.
- **Goal:** the recipe `reconcile` for a `routine` pod: two sets the operator fills (P78-2's `capture`, or rows a
  service returns), a set `differences` (`key`, `kind`, `explanation`), a pipeline `match` (Analyst: adds one
  `differences` row per result of the query the README gives, never its own arithmetic) -> `explained` (P78-1: no
  difference without an explanation; and no difference the query finds that is not in the set) -> `report`.
- **Mirrors:** bank lines against invoices, e-invoices against a ledger, stock against orders. Not taken: a bank
  feed (OAuth), filing the result.
- **Acceptance:** fake-model integration test (a difference left out fails `explained`); a `capability` task with
  planted differences; the real run.
- **Done:** `reconcile`: sets `side_a`, `side_b`, `differences` (scope `task`), `load -> loaded -> match -> explained
  -> report`; a person cannot load rows from a file, so the first step copies them and a check holds each amount to
  the text it was copied from. Real case, by the maintainer's word of 2026-11-28: this board's done cards against the
  commits that name them. Real run on a hosted model: `done`, 5 hops, 32 s, 102.3k tokens; the seven differences equal
  the script's exactly (seven cards with a commit that the board had not yet marked done). The Writer is not offered
  `rec__query` (follow-up below), so the report is two exports and no prose. Record:
  `internal-docs/baselines/phase-78/real-reconcile/`.

### P78-6 — `review`: every item judged against a checklist, a sample to a person

**Status:** DONE 2026-11-28 (5af9e143; a Sonnet worker) · **Model:** Sonnet · **Size:** M
- **Trigger:** the shape the six-shape hypothesis missed, and the one with the weakest checks and the heaviest
  rules: a contract against a playbook, a document against a checklist. Its only checks with no model are that every
  item was judged against every criterion, and a sample a person re-reads.
- **Goal:** the recipe `review` for a `routine` pod: a set `findings` (`item`, `criterion`, `verdict`, `reason`,
  `quote`), a checklist as a skill the Reviewer reads, a pipeline `judge` (Reviewer: one row per item and
  criterion) -> `covered` (P78-1: no item without a row for each criterion) -> `sample` (an `input` step: a person
  confirms or corrects the rows the README's query picks) -> `report`.
- **Mirrors:** contracts against a playbook, documents against a policy, a change against a security checklist.
  Not taken, and the README says why: screening people for a job, a final grade, a claim or coverage decision.
- **Acceptance:** fake-model integration test (an item with a criterion missing fails `covered`; a corrected sample
  row reaches the report); a `capability` task; the real run.
- **Done:** `review`: sets `criteria`, `items`, `findings` (scope `task`), `judge -> covered -> sample -> apply ->
  report`, five steps and not four: an operator's answer reaches only the Lead, so the Lead applies the person's
  corrections. The Analyst judges (a Reviewer step carries a verdict gate). Real run on a hosted model, ten commits
  against five rules: 50 cells, all agreeing with a script's reading and every quote verbatim; it parked at `sample`;
  the person corrected two cells from `unclear` to `fails` (a commit that names no card); the task ended `done` with
  both rows marked corrected, about 226k tokens. Found by the run: a corrected row is not checked again, and a `fails`
  on a criterion of absence has nothing to quote (follow-up below). Record:
  `internal-docs/baselines/phase-78/real-review/`. The six job tasks of the `capability` suite ran on a hosted model,
  three trials each: `hn-digest-records` 3, `reconcile-two-exports` 3, `produce-from-library` 3 and
  `review-against-checklist` 3 of 3, `extract-folder-rows` and `watch-notices-records` 2 of 3 (one model failure
  each). The first run of `review` and `produce` was 0 of 3 and exposed two defects: the eval operator could not
  answer an `input` step (327fd88d), and the `report` step of `review` held the tools that add rows, so the Writer
  judged the items again (dea400ff). Results: `internal-docs/baselines/evals-v2/{7a4b1dec,327fd88d,dea400ff}/`.

### P78-8 — A check query can name the task it runs in

**Status:** DONE 2026-11-28 (4cce599e, 1d76c495; a Sonnet worker, then the integrator) · **Model:** Sonnet · **Size:** S
- **Trigger (found by P78-6's worker, reproduced by a test):** a `check` query had no way to say "this task", so a
  recipe over `scope: task` sets judged "the task that wrote the newest row". On a pod that had run the recipe once,
  a second task whose first step wrote nothing passed its check on the first task's rows.
- **Goal:** a `check` query may name one parameter, `:task`, bound to the id of the task the step runs in.
- **Done:** `run_check` passes the task and the store's `read` takes a mapping; `docket pod update` refuses any other
  parameter and a positional `?`, naming it. `review`, `produce` and `reconcile` bind their checks to `:task`, and
  `produce` returns a row when a task listed no requirement. The queries an agent runs with `rec__query` and
  `rec__export`, and the one a person runs from the CLI, cannot bind a parameter and still read the newest task; the
  three READMEs say so. `pipeline-format.spec.md` 4.11.0, `pod-records.spec.md` 1.11.0.

### P78-7 — `upkeep`: scheduled maintenance of a repository under its own check

**Status:** BLOCKED (needs the real case: a repository of the maintainer's and one class of upkeep) · **Model:** Sonnet · **Size:** M
- **Trigger:** what every product gallery ships for code, and the classes with measured acceptance: stale
  documentation, dead code, a failing or unstable check, a mechanical migration. docket has the pod, the gate, the
  branch per task and the budget, and no routine that queues such a task.
- **Goal:** the recipe `upkeep` for a `build` pod: routines that queue one task each on a schedule, their
  descriptions naming the class and the boundary (one directory, one kind of change), on the pod's pipeline and its
  own `verify`. Check first that a `kind: routine` document fires on a `codebase` pod (nothing in
  `src/docket/tasks/application/routines.py` reads the workspace kind; there is no recorded run).
- **Mirrors:** the upkeep a maintenance retainer sells. Not in the first cut: dependency upgrades (the class with the
  weakest evidence).
- **Acceptance:** an integration test that a routine queues its task on a code pod and the task runs the pod's
  pipeline; the real run for two scheduled weeks, with how many branches a person merged.

## ◇ FOLLOW-UPS WITH TRIGGERS (not cards; triage when a trigger fires)

### Found by Phases 77 and 78 (2026-11-28)

- *A service parameter's name must be an identifier* (`kernel/service.py`, `OperationParam.name`), so a source
  that filters with `conditions[term]` or `fields[]` cannot be declared; the path forbids `?` and the base URL a
  query. Trigger: the first source worth watching whose filters are all bracketed. The research run of P77-9 has the
  options (a wire name per parameter keeps the model's schema an identifier).
- *`docket init --recipe <name>` prints the blueprint's flow line, and `docket run` prints the pod's own pipeline
  for a task queued with `--pipeline`*; the recipe's and the task's pipelines are the ones that run. Deterministic,
  seen in P77-3's check and in the real run of `watch`. Trigger: the next card that touches either line.
- *Denying `fetch` removes every tool of kind `read` from a role, `rec__query` among them*: the Writer is offered
  `rec__export` and no `rec__query` (seen in P78-5's e2e as "unknown tool"). Trigger: a recipe whose Writer must
  quote a figure from the records.
- *An operator's answer reaches only the Lead, and a decline carries no text.* `review` adds a Lead step to apply
  corrections and `produce` reads a `feedback.md`. Trigger: a third recipe that needs a person's words in a step.
- *A person cannot load rows into a record set from a file* (`docket pod records` only reads). `reconcile` and
  `review` have a model copy them. Trigger: a comparison too long for a hop to copy.
- *`review`: a row a person corrected is not checked again, and a `fails` on a criterion of absence has no words
  to quote.* Seen in its real run. Trigger: a second real checklist.
- *Releasing a pod's last Implementer removes the pod cache, stored copies included* (`release_implementer_
  resources`). Trigger: a pod that loses its Implementer while a trace still names a copy.
- *A canonical role document refuses no unknown key in general*; `policyRole` and `toolProfile` are refused by
  name. Trigger: a role file accepted with a misspelt key.
- *`tdd` reads a verify command that cannot run (exit 126 or 127) as red.* The task still fails at `green`. Trigger:
  an operator who loses a run to it after reading the README.
- *`watch` has not run on a schedule for a week*, and a summary of the second source rests on a title and a
  description. Trigger: the first pod kept running on it.
- *Flakes under load, each seen once on 2026-11-28 with five eval runs and two workers on the machine, each
  passing alone and in the quiet phase-close run:* `test_bash_background.py::TestBackgroundTool::
  test_process_stop_kills_the_group_and_records_the_signal`, `test_end_to_end.py::TestEndToEnd::
  test_refuse_approval_mode_fails_a_gated_hop_immediately_instead_of_waiting`, `test_escalation_metrics.py::
  test_a_pod_decided_consult_is_counted_apart_from_a_human_one`, `test_service_manager.py::
  test_foreground_writes_no_unit_and_leaves_the_manager_alone`, and in the last run of the day, at a load average
  of 5 to 8 from another session, `test_hop_handoff_diff.py::test_a_hop_that_changed_nothing_adds_no_diff` and
  `test_claim_refresh_per_round.py::test_a_hop_making_rounds_without_a_process_is_not_swept`; the same tree then
  passed whole with six workers. A second failure of one is its trigger.
- *Outside this repository:* the onboarding skill recommends recipes that no longer ship; an operations pod's own
  README states a policy that is not installed; the live home runs the installed build, so none of this phase is
  there until the operator reinstalls.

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
- *A policy-pack recipe (`outward`, `git-safety`, `no-egress`, `secrets-guard`) declares no `shape`.* Trigger:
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
