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
> ## ▶ ACTIVE BOARD — Phase 84 below (D-96 accepted 2026-12-09), wave 84-A merged, wave 84-B in progress · Phase 83 (a resumed task's next ask parks) closed 2026-11-30 · Phase 82 (a fetch that carries what the team read asks) closed 2026-11-30 · Phase 81 (a command step's change reaches the next hop) closed 2026-11-30 · Phase 80 (the jail measured by direct orders) closed 2026-11-30 · Phase 79 (D-95, the eval lane) closed 2026-11-29 · Phases 75 (D-93), 76 (the console voice), 77 and 78 (D-94) closed 2026-11-28/29 · Phase 74 (six cards, the documentation audit's code defects) closed 2026-11-23; Phase 73 (D-92, three cards) closed 2026-11-11; Phase 72 (D-76 amended, two cards) closed 2026-11-09; Phase 71 (triage, 15 of 16 cards) closed 2026-11-08; Phases 69 (D-90) and 70 (D-91) closed 2026-11-07; Phases 67 (D-88) and 68 (D-89) closed 2026-11-06, Phase 66 (D-87) closed 2026-11-05
>
> **Phase 79 closed 2026-11-29** (D-95, ROADMAP §5.6; eighteen cards, not pushed): the eval lane audits prompts and
> runs without promptfoo (a prompt matrix, `run view` HTML, `prompt-audit`), a scripted operator answers each ask
> (`multiturn`), attacks over files, `fetch` and MCP are graded by a canary, and `run redteam` generates and adapts
> attacks. Three product defects found by the new suites are fixed (P79-15 to P79-17). The local regression base and
> the local prompt matrix were not measurable (the endpoint, not docket; see "Found by the eval audit"). Its section
> is archived.
> Phases 75, 76 and 78 closed on the maintainer's request of 2026-11-29 ("close
> the phases"); their four blocked cards wait for something outside this repository and are carried, archived
> `BLOCKED`, under "Carried out of Phases 75, 76 and 78" in the follow-ups below. The four sections are archived.
> A new phase starts from a measured trigger or a maintainer request.
> **Phase 77 closed 2026-11-28** (D-94, ROADMAP §5.5; ten cards, not pushed): the recipe library is neutral to
> language, model and business, the Researcher and the Analyst hold no shell, and a cut tool result is kept whole in
> every pod. **Phase 78**: a pipeline step checks a pod's records with a query, and five jobs outside software
> ship on it (`extract`, `watch`, `review`, `produce`, `reconcile`), each with a recorded run on a hosted model.
> **Phase 78 closed 2026-11-29**, seven of eight cards: P78-7 (`upkeep`) waits for a repository and two scheduled weeks.
> **Phase 76 closed 2026-11-29**, seventeen of eighteen cards (P76-9 waits for a choice of mechanism).
> **Phase 76 opened 2026-11-27** (the maintainer's request after the console audit of that day; no new decision):
> the console voice. One card wrote the rules (a wordmark, six colour roles, text that fits the terminal) and seven
> applied them by file owner; a second wave the same day (P76-11 to P76-16) gave a screen four zones in one order and
> a few drawings. P76-1 to P76-8 and P76-10 to P76-18 are done and committed (not pushed). P76-9 waits for
> a choice. Its section is archived.
> **Phase 75 opened 2026-11-26** (D-93, accepted by the maintainer the same day): the gaps of ROADMAP §5.2
> that this repository can close now, as cards (archived); the ones that wait for a release, a credential or a go
> are carried in the follow-ups with what they need.
> **Wave 75-A merged 2026-11-27** (seven cards, Sonnet workers, not pushed): P75-1 to P75-7 are done, and P75-8 (the
> role measurement) the same day on the maintainer's go. The follow-up triage of 2026-11-27 made three cards,
> P75-11 to P75-13, done the same day. **Phase 75 closed 2026-11-29**, eleven of thirteen cards; blocked outside the
> repository and carried: P75-9 (a real Linear workspace) and P75-10 (a clean-machine install after the tag).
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

## ◇ PHASE 84 ACTIVE — a product's background agents (D-96 accepted 2026-12-09; seven cards and one deferred)

> **Opened 2026-11-30** on a request relayed from the chatbot platform's session for the maintainer: run that
> product's background agents (follow-ups, reports, knowledge, sign-ups) on one `docket start`, driven over API 6
> like Tack. A pod is a kind of work, not a tenant; the tenant travels in each task as `externalRef` + `variables`,
> with per-task `autonomy` and `restrictions`; docket keeps no tenant data or secret; its one declared service is the
> chatbot's loopback API, which resolves the tenant from `X-Docket-Task`; approvals leave by the signed webhook
> channel and come back by `POST /escalations/<id>`. Out of scope: multi-tenancy, storage ports, Postgres.
> **D-96 accepted 2026-12-09** by the maintainer's request to close every pending phase with Sonnet workers; the
> seven choices stand as written. Each card says what the code had on 2026-11-30.
>
> **D-96, the choices:**
> 1. **The bet holds.** Multi-tenancy is CUT (D-22, D-24; ROADMAP §7, trigger "docket itself serving more than one
>    end customer from one host"). Here the product serves its customers and docket serves the product: no tenant
>    key enters docket. P84-4 and P84-5 draw a boundary per **task**, which any pod may want, never per tenant.
>    Accepting this phase records that reading; rejecting it means the trigger fired and the cut is reopened instead.
> 2. P84-1's header is opt-in per provider document (off by default): a hosted provider would otherwise learn task ids.
> 3. P84-2 is one field for approvals and questions, and it only shortens: the pod's window is the ceiling.
> 4. P84-3: a numeric operator on a value that is not a number counts as a broken rule, so it blocks.
> 5. P84-4's per-task folder is refused unless the jail is on (with it off an allowlisted interpreter reads any path;
>    no setting closes that).
> 6. P84-6: sessions follow the trace window; task records get their own window, off by default, because a plan of
>    record reads them by `updatedSince`. `audit.log` stays unswept (evidence, ROADMAP "an audit log must not be
>    lossy"); the rendered calls it holds are the product's to keep free of personal data, or a later decision.
> 7. P84-7 waits for its trigger.
>
> **Waves by file contention:** 84-A = P84-1 (models), P84-2 (task options, escalation deadlines), P84-3 (policy
> engine), P84-6 (retention) in parallel, no shared file; 84-B = P84-4 then P84-5 (both read the hop's composition);
> 84-C = P84-8, the real run, last.

### P84-1 — The task and step reach the model endpoint as headers, opt-in per provider

**Status:** DONE 2026-12-09 (`78f177eb`; model-profiles 7.9.0; the live probe on Haiku 5.5 read every cached token with the field off, on, and written off then read on: `internal-docs/baselines/phase-84/task-headers-probe.jsonl`) · **Model:** Sonnet · **Size:** S · **After:** D-96
- **Today:** only service calls carry `X-Docket-Task` (`agent/tools/service_tools.py:29`). A provider document has
  static `headers` (`models/catalog.py:200`, reserved names refused in `models/document_fields.py:41`), sent by
  `models/adapters/openai_http.py::_headers` (L129), the one HTTP client of both dialects (`anthropic_wire.py` only
  translates the body), so one change covers both. The hop
  builds its backend per model (`hops/application/driver.py:213`) and knows task and step there.
- **Request:** the product's rule is that every LLM call goes through its own client (metering, per-tenant budget, a
  span); it will be an OpenAI-compatible provider and must attribute each token to a task as it happens.
- **Goal:** a provider document field `taskHeaders: true` makes every chat request of a hop carry
  `X-Docket-Task: <task id>` and `X-Docket-Step: <step id>` on both dialects; absent or false sends neither.
- **Non-goals:** a tenant header; any body change; headers on `/models` probes.
- **Cache:** headers are not part of the prompt; Anthropic's cache keys on the prefix, llama.cpp on its slot. The
  acceptance proves it rather than assumes it.
- **Files:** `models/catalog.py` (L200), `models/application/endpoint.py` (L125), `models/provider_lifecycle.py`
  (L194), `models/adapters/openai_http.py` (L129), `hops/application/driver.py` (L213); spec `specs/functional/model-profiles.spec.md` (provider document fields).
- **Acceptance:** RED unit test: a recording endpoint sees both headers on a hop's request with `taskHeaders: true`
  and neither without; a header name collision with document `headers` is refused at `setup`. A live probe on Haiku
  5.5 (the Phase 72 probe) shows the same `cache_read_input_tokens` with the field on and off.
- **Gate:** per-commit checks; the touched unit files; `tests/e2e` (the wire changes).

### P84-2 — A task can shorten its escalations' deadline

**Status:** DONE 2026-12-09 (`e936f261`; operator-loop 3.8.0, cli-json-shapes 6.1.0, operator-api 7.33.0) · **Model:** Sonnet · **Size:** S · **After:** D-96
- **Today:** nothing per task. Deadlines are pod settings: `approvalExpiryHours` (24) and `inputExpiryHours` (72),
  `teams/pod_settings.py:177,181`, read at `hops/application/compose.py:690` (parked approval),
  `tasks/application/escalations.py:214,294` and `tasks/application/actions.py:305`. `TaskOptions`
  (`tasks/domain/options.py:71`) has no such field.
- **Request:** a follow-up the owner has not approved in 4 h is worthless.
- **Goal:** `POST /tasks/<pod>` (and `docket task add`) accept `escalationExpiryMinutes` (integer, at least 1); every
  escalation of that task expires at the earlier of it and the pod's window. A larger value is accepted and has no
  effect (the pod can change later; the minimum is taken where the deadline is stamped).
- **Non-goals:** the 120 s in-turn wait; lengthening anything.
- **Files:** `tasks/domain/options.py`, the task record, `compose.py` (L690), `escalations.py` (L214, L294),
  `actions.py` (L305); spec `specs/api/operator-api.spec.md` (`POST /tasks`) and `operator-loop.spec.md` (expiry).
- **Acceptance:** RED integration test: a task with 240 minutes in a pod at 24 h parks a call; its escalation's
  `expiresAt` is 4 h out; the sweep expires it and the task fails `approval_task_denied`. A task with 5000 minutes
  keeps 24 h. A question follows the same rule.
- **Gate:** per-commit checks; touched files; `tests/e2e` (HTTP API).

### P84-3 — A policy can compare a call's argument: `when.args`

**Status:** DONE 2026-12-09 (`a6d491a5`; security-gates 3.30.0; the corpus gained eleven cases) · **Model:** Sonnet · **Size:** S · **After:** D-96
- **Today:** predicates are `tool`, `notTool`, `path`, `matches`, `branch`, `command`, `plugin`
  (`governance/policy.py:51`, validated at L84, matched at L481). Nothing reads an argument by name or compares a
  number. A task's `restrictions.policies` already exist and are `block`-only (`tasks/domain/options.py:54`).
- **Request:** per-tenant rules such as `when.args: {porcentaje: {gt: 10}}`, passed as `restrictions.policies`.
- **Goal:** `when.args` maps an argument path (dots reach into `body`) to one operator of `eq ne gt gte lt lte in`;
  all keys must hold (AND, like the other predicates). Most restrictive still wins. A rule whose operator is
  unknown fails validation; a numeric operator meeting a value that is not a number counts as broken and blocks
  (D-96 choice 4); a missing argument does not match.
- **Files:** `governance/policy.py` (L51, L84, L481); the policy corpus
  (`tests/integration/governance/test_policy_corpus.py`); spec `specs/functional/security-gates.spec.md` (policy
  engine).
- **Eval contract (a guardrail):** the policy corpus: every new case holds and no existing case changes; base the
  commit before the card.
- **Acceptance:** RED corpus cases: a service call with `porcentaje: 15` under `gt: 10` blocks, `5` passes,
  `"quince"` blocks as broken, absent passes; the same document as a task restriction blocks only that task.
- **Gate:** per-commit checks; the corpus file; `tests/unit/governance`.

### P84-4 — A workdir pod can give each task its own folder

**Status:** DONE 2026-12-09 (`cf5c6367`; pod-dispatch 13.11.0, pod-blueprints 4.23.0, docket-meta 6.1.0, cli-json-shapes 6.2.0; the oracle runs under the real Landlock jail) · **Model:** Sonnet · **Size:** M · **After:** P84-2 (both touch `compose.py`)
- **Today:** a `workdir` pod's folder is shared by every task and never prepared per task
  (`specs/functional/pod-blueprints.spec.md` §2, "shared"; `pod-dispatch.spec.md` "Task worktrees": none for
  `workdir`). Sessions are already keyed per task. Task `deniedTools` exist; nothing separates folders.
- **Request:** consecutive tasks belong to different end customers; nothing of task A may reach task B.
- **Goal:** pod setting `taskFolder: own` (workdir pods only): each task runs in a fresh empty folder under the home,
  the jail's root for its hops, removed when the task is terminal (or by `task prune`). The shared folder is not
  reachable. Refused at `pod check`/claim when the jail is off (D-96 choice 5).
- **Non-goals:** a tenant key; shared read-only inputs (a later card if asked).
- **Files:** `teams/pod_settings.py`, `tasks/application/queue.py::prepare_claimed_task` (L337),
  `hops/application/compose.py` (root and reach lines, L142-161), the worktree prune; specs `pod-blueprints`,
  `pod-dispatch`.
- **Acceptance:** RED integration test under the jail: task A writes `nota.txt`; task B's `read` and `bash cat` of
  A's path are denied and B's folder is empty; after A ends its folder is gone. With isolation off the setting is
  refused with its reason.
- **Gate:** per-commit checks; touched files; the escape matrix (`tests/integration/sandbox/test_escape_matrix.py`).

### P84-5 — A pod can turn its memory off

**Status:** IN-PROGRESS (@sonnet-p84-5) · **Model:** Sonnet · **Size:** S · **After:** P84-4
- **Today:** a hop's `## Memory` lines become pod memory entries (`teams/memory.py:156`), and the pod's memory
  section reaches every later task's prompt (`teams/identity.py:505`). There is no switch.
- **Goal:** pod setting `memory: off`: nothing is recorded from a task, no memory section is composed, and the role
  prompts drop the instruction to write one.
- **Eval contract (what the agent sees):** suite `regression` on Haiku 5.5, 2 epochs, base the card's parent: no task
  falls below its base with `memory: off` on the pods that never use memory; `memory-across-tasks` is excluded and
  must still pass with memory on.
- **Files:** `teams/pod_settings.py`, `teams/memory.py` (L156), `teams/identity.py` (L505), the role prompt that asks
  for `## Memory`; spec `operator-loop.spec.md` (memory) and `cli-json-shapes.spec.md` (pod settings).
- **Acceptance:** RED integration test: task A's reply carries a `## Memory` line; with `memory: off` no entry is
  stored and task B's composed prompt has no memory section; with it on, both happen as today.
- **Gate:** per-commit checks; touched files; the eval contract.

### P84-6 — Sessions and finished task records are purged by age

**Status:** DONE 2026-12-09 (`fdaa4ae7`; trace-store 6.2.0, session-history 1.25.0, cli-interface 5.26.0, operator-api 7.34.0) · **Model:** Sonnet · **Size:** S · **After:** D-96
- **Today:** traces, terminal runs, settled escalations and closed conversations are purged after
  `TRACE_RETENTION_DAYS` (30) by the service sweep (`interfaces/http/server.py:178-206`) and `docket task prune
  --traces`. Sessions (the full conversation text) are deleted only with their pod
  (`teams/pod_provisioning.py:275`); task records never. `audit.log` is never swept, by design.
- **Request:** both hold third parties' conversations (personal data under LGPD and Argentina's law 25.326).
- **Goal:** the sweep and `task prune` delete a session whose task is terminal and older than the trace window; a new
  `TASK_RETENTION_DAYS` (unset = keep, D-96 choice 6) deletes terminal task records past it, with their worktree.
- **Non-goals:** the audit log; a per-tenant purge (the product can cancel and prune by `externalRef` later, if asked).
- **Files:** `interfaces/http/server.py` (L206), `interfaces/cli/commands/task.py` (L353), `agent/session.py`
  (L168), the task repository, `kernel/home.py` (L231); specs `trace-store`, `session-history`, `operator-api`.
- **Acceptance:** RED integration test: a terminal task 31 days old loses its session; a live task's session stays at
  any age; with `TASK_RETENTION_DAYS=30` its record goes and `GET /tasks` no longer lists it; unset keeps it.
- **Gate:** per-commit checks; touched files; `tests/e2e` (the home layout changes).

### P84-7 — A generic Python client of API 6

**Status:** DEFERRED (trigger) · **Model:** Sonnet · **Size:** M
- **Today:** `packages/docket-linear/src/docket_linear/docket_api.py` (97 lines) is the only Python client and is
  Linear's; it polls and verifies no webhook.
- **Trigger:** the chatbot's integration code starts, the second Python client. Until then the product calls the API
  directly.
- **Goal when it fires:** `packages/docket-client`: enqueue, follow with `updatedSince`, read and resolve
  escalations, verify a Standard Webhooks signature; stdlib only; docket-linear moves onto it.

### P84-8 — The pilot: a sending service on a real model at L3

**Status:** TODO · **Model:** Opus (integrator) · **Size:** M · **After:** P84-1 to P84-6
- **Goal:** close the second half of gap K (ROADMAP §5.2: "no declared service that sends has run on a real model").
  A `respond` pod at L3 with one declared `kind: service` on loopback that sends; Haiku 5.5; a task per stand-in
  tenant with `externalRef`, `variables`, `restrictions.policies` and `escalationExpiryMinutes`; the approval leaves
  by the signed `webhook` channel and is answered by `POST /escalations/<id>`.
- **Acceptance:** a recorded run under `internal-docs/baselines/`: each send asked and ran only after its answer,
  the provider saw `X-Docket-Task` on every request, task B never saw A's folder or memory, a policy blocked an
  over-limit argument, and an unanswered approval expired at the task's deadline.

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

## ◇ FOLLOW-UPS WITH TRIGGERS (not cards; triage when a trigger fires)

### Carried out of Phases 75, 76 and 78 (closed 2026-11-29)

Each was archived `BLOCKED`; the card text is in `docs/cycles-ended/todo-waves.md`. Three were done the same day
once the maintainer unblocked them ("P76-9 option b; build upkeep", and a Linear key): P75-9 (`4b8de3bc`, the
client ran on a real workspace; record `internal-docs/baselines/phase-75/linear-real/`), P76-9 (`7c55da9d`,
pod-dispatch 13.5.0) and P78-7 (`4cba9843`, `cee1874f`; record `internal-docs/baselines/phase-78/real-upkeep/`).
P75-10 waited for the tag and was done on 2026-12-09 (below). Found by those three runs:

- *A new Linear issue lands in Backlog*, which the trigger filter excludes until it is moved to Todo. Trigger: an
  operator who expects a labelled Backlog issue to start.
- *Linear's agent sessions:* whether an app with no webhook address is assignable and whether a delegation is
  visible to a poll are still open. Trigger: the maintainer creates one OAuth app (ROADMAP §5.3).
- *`upkeep` finds little on a large directory:* on this repository's `docs/` (about 8k lines), Haiku 5.5 found
  neither of two planted stale sentences in two runs; a stronger Implementer found one. The Lead read the tree
  itself and hit the 100k hop budget once, and so did the stronger Implementer. Trigger: a pod kept on `upkeep`.
- *An unattended routine task parks on every bash command docket cannot analyse* (a backtick, `${`): four asks
  per `upkeep` run. Trigger: a second recipe whose routine runs with nobody watching.
- *`prepare` fails in the jail when `uv` is not on its read paths* (exit 126 on `uv sync --frozen`, the same
  cause as `tdd`'s exit 126); `docket pod set prepare none` gets past it. Trigger: an operator who loses a run.

**P75-10 done 2026-12-09** (`3bb379df`): a clean Ubuntu 24.04 container followed the README and the quick start with
the released installer, once on the local endpoint and once on Anthropic; both tasks ended `done`, the hosted one
after a failed verify and a retry. Record: `internal-docs/baselines/phase-75/clean-machine/` (two transcripts and
nine findings). Seven findings were steps of the quick start and are fixed on the page; one was a usage line that
said `python -m docket`; one was a defect, fixed with its tests: `docket task retry` ran the step after a hop
whose gate had failed, so a task ended `done` past a failed verify command or a Reviewer's rejection
(pod-dispatch 13.10.0, `gateFailed`). Left by that run:

- *A model with no way to install the verify command's tool fakes it:* on the local endpoint the Implementer wrote
  a stub `pytest.py`, a `venv/` and an unpacked `pip` into the worktree (1,026 files in the commit) and the verify
  gate passed on the stub, so the task is `done` without the project's tests having run. The page now says to
  install the tool first. Trigger: a second task whose verify gate passes on something the task itself wrote.
- *The installer and the formula do not install the `mcp` extra* (read 2026-12-09: `install.sh` installs the
  package alone and the formula names no extra), and the hint `docket start --mcp` prints,
  `pip install 'docket[mcp]'`, does not reach the installer's own venv. Trigger: an installer user who asks for
  `docket start --mcp`.

### Found by the eval audit (2026-11-29)

- *Optional, not a gap of Phase 79: the local nightly base.* The phase's base of record is Haiku 5.5 (`regression`
  pass@1 0.86, `b82ff594`). The local endpoint processes prompts at a sixth of its speed. The `regression` base came out `VOID` three
  times (5-7 tokens/s against 16.1). The cause is the GPU's PCIe link: under load it trains to Gen 2 (5 GT/s) where
  card and slot support Gen 4 (16 GT/s), and with the MoE experts on the CPU llama.cpp uploads them over that link
  for every prompt batch, so prompt processing falls while generation stays at 16-20. Not docket: one `basic` trial
  at the base commit `e5b2aee0` and one at `ece2e9b9`, back to back on 2026-11-29, both ran at a median 5.8
  tokens/s. Restarting llama.cpp changed nothing. Trigger: the link back at Gen 4 under load (a reboot, or the
  maintainer retraining it), then the base and the local prompt matrix (`run prompts --model local/qwen3.6-35b-a3b`).
- *The archived P76-10 eval note is wrong.* It says the drop to 0.62 "predates this card" because the parent
  `2a51bdd1` gave 0.52. That parent run is void: the CPU-bound local model ran at 5.1 tokens/s beside a full
  `pytest -n auto` (normal 14-16), and nine of its ten failures were timed-out requests. The P76-10 run itself
  (14.1 tokens/s) has the same role prompts as the 0.90 run at `e5b2aee0`; its 0.62 is sampling noise at the
  endpoint's default temperature 1.0 over 7 tasks x 3 epochs. No regression is open. `26c992d2` makes a
  timed-out request `infra` and a run under half the base's rate `VOID` (test-framework 5.9.0).
- *docket sends no temperature and no run records one*, so the local endpoint samples at its default 1.0 and two
  runs of the same commit are not comparable beyond a wide interval. Trigger: the eval plan of 2026-11-29
  (`internal-docs/plans/evals-v3-multiturno-redteam-2026-11-29.es.md`, card E-1) accepted by the maintainer.
- *The nightly has never been scheduled.* The cron line in the P70 close note was never installed. Trigger: the
  maintainer's choice of a quiet hour (the machine runs other projects' suites).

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
- *Closed 2026-12-01, the release was cut (`v0.3.0-beta.1` on `3974fa07`, formula pinned in `1f03f827`).* *Release artifacts lag develop:* the Homebrew formula, the quick start and `install.sh` on `develop` name a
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
  as specified (the audit is best-effort and never raises). Since 2026-12-01 the test waits up to 60 s for the lock
  (it tests the chain, not the wait), so the `macos` job is green. What stays open is the product question. Trigger:
  a `failed` audit write seen outside the test; then decide whether a write under contention may give up, since a
  missing entry is what the hash chain cannot show.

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

