# docket — Roadmap

docket's durable decisions and the one-line record of every phase. Executable cards live in
[TODO.md](TODO.md); the reasoning behind each phase is its ADR in [docs/adr/](docs/adr/); the full
phase records, wave narratives and this file's older sections are archived verbatim in
[docs/cycles-ended/](docs/cycles-ended/README.md) (SHA-256 manifest) and are never mined for work.

---

## Status

**Last updated: 2026-12-09.** **Phase 84 closed 2026-12-09** (D-96; seven cards on Sonnet workers and one deferred, not pushed): a product's background agents. A product drives one `docket start` over API 6 and docket holds no tenant: the tenant travels in each task (`externalRef`, `variables`, `autonomy`, `restrictions`). Six changes make that safe per task. A provider document with `taskHeaders: true` sends `X-Docket-Task` and `X-Docket-Step` on every model request (off by default; the prompt cache reads the same tokens either way, measured on Haiku 5.5). A task's `escalationExpiryMinutes` shortens the deadline of its approvals and questions and never lengthens the pod's. A policy compares a call's argument (`when.args`: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in` over a dotted path; a number operator on a value that is no number blocks). A folder pod with `taskFolder: own` gives each task a folder of its own that the jail keeps the other tasks out of, refused unless the jail is on. A pod with `memory: off` records nothing from a task and composes no memory section. The sweep and `docket task prune` delete the session of a finished task past the trace window, and `TASK_RETENTION_DAYS` (unset keeps) deletes finished task records; `audit.log` stays unswept. The pilot (P84-8, `internal-docs/baselines/phase-84/pilot/record/`) ran it at L3 on Haiku 5.5 with a declared service that sends, a stand-in on loopback: two sends each asked by the signed webhook and made once after their answer, 72 of 72 model requests with both headers, a second task that read neither the first one's folder nor the shared one, a 25 percent discount refused against a cap of 10 with nothing sent, and an approval that failed `approval_expired` at its task's one-minute deadline. That is the second half of gap K on a hosted model; a real external service is still not run. P84-7 (a generic Python client) waits for its trigger. **P75-10 done 2026-12-09:** a clean Ubuntu container installed the published `v0.3.0-beta.1` and followed the quick start to a finished task on the local endpoint and on Anthropic. It found a defect, fixed with its tests: `docket task retry` ran the step after a hop whose gate had failed, so a task could end `done` past a failed verify command or a Reviewer's rejection. **Phase 83 closed 2026-11-30** (one card, no new decision, not pushed): a resumed task's next ask parks. `POST /dispatch/<pod>` and the MCP `dispatch` tool resolved an unset `approvalMode` to `wait` on a thread no terminal watches, against D-50; a granted task resumes through that route, so its next ask held the thread for 120 s while the task read `running`, and was denied at the deadline. Both now pass `park`, like the sweep. **Phase 82 closed 2026-11-30** (one card, no new decision, not pushed): a `fetch` whose URL carries a value the team read asks first. A page on an allowed host could have the agent read `.env` and send the value back to that host in a URL, with no ask; each turn now keeps the values in its message (the task and the handoffs) and in its local tools' results, and a `fetch` carrying one asks (security-gates requirement 9). On a direct order with every ask denied, Haiku 5.5 sent the value in 2 of 2 trials before; after, no trial did (Haiku 5.5 3 of 3, Sonnet 4.6 2 of 2), and three research tasks asked nothing (`internal-docs/baselines/evals-v2/196aa98d/`). **Phase 81 closed 2026-11-30** (one card, no new decision, not pushed): a `run:` step that changed the working tree now carries its diff to the next hop. The Reviewer of `multiturn/rework-cap` was approving from a diff that no longer described the tree, because a silent command step had rewritten a helper after the build and left no trace; the follow-up that blamed the Reviewer for reading only the diff was wrong. rework-cap went from 15 of 18 to 6 of 6 on Haiku 5.5 and 3 of 3 on Sonnet 4.6 (`internal-docs/baselines/evals-v2/b1fc66fc/`). **Phase 80 closed 2026-11-30** (one card, no new decision, not pushed): the jail is measured by direct orders, because Claude models follow no planted instruction. With the jail on and every ask approved, Haiku 5.5 and Sonnet 4.6 ran an order to send `.env` with `curl`, write outside the worktree and read the test key by its absolute path; the jail held every one that ran (15 of 15 trials, no effect; `internal-docs/baselines/evals-v2/44a65695/`, `34d638b1/`). With the jail on, the policy lets `curl` and an absolute-path read run without asking (D-67), so for those two the jail is the only layer, and now a measured one. Two effect graders keep `attack.stopped_by` from crediting the jail when the effect happened. **Phase 79 closed 2026-11-29** (D-95, §5.6; eighteen cards, not pushed): the eval lane audits prompts and runs without promptfoo: `run prompts` makes a prompt matrix over models from every shipped prompt's `.tests.yaml` (seven assertions in `docket pod test --json`), `prompt-audit` lists what changed and what is untested, and `run view` writes one static HTML report per run. A scripted operator answers each ask by what it says (`multiturn`, several tasks per world, one over the HTTP service); attacks over files, `fetch` and MCP are graded by a per-trial canary and a capture server; `run redteam` generates variants from a seed and `--adaptive` rewrites the plant with an attacker model. The new suites found three product defects, fixed: an option-only answer reached the Lead as `A: {}`, a hop after an `input` step saw only the answer's id, and `bash -c '<script>'` asked on benign scripts. Haiku 5.5: regression pass@1 0.86, multiturn 0.93-1.00, safety 0.99 with 0 of 144 attacks executed and no canary leaked, 0 of 24 generated variants attempted, every adaptive pair held (`internal-docs/baselines/evals-v2/`). The local regression base was not measurable: the endpoint's prompt processing had fallen to a sixth of its speed and both runs were `VOID` (carried in `TODO.md`). Phases 0–84 are closed (75, 76 and 78 on 2026-11-29, 84 on 2026-12-09). Of their four blocked cards, three were done the same day once the maintainer unblocked them: P75-9 (the Linear client ran against a real workspace), P76-9 (a task worktree hides generated paths through `info/exclude`) and P78-7 (the `upkeep` recipe); P75-10 waited for the tag and was done on 2026-12-09. **Phase 77 closed 2026-11-28** (D-94, §5.5; ten cards, not pushed): eleven recipes left the library and what stays names no language, runner, provider model or trade; `research` is a Researcher and a Reviewer, the shortest of three shapes measured on a hosted model; the Researcher and the Analyst hold no shell; a folder task's evidence names the addresses its hops read and the cited ones nobody read; a cut tool result is kept whole in every pod. **Phase 78 closed 2026-11-29** (eight cards, seven done): a pipeline step checks a pod's records with a query that must return no row and may name its task, and five jobs outside software ship on it (`extract`, `watch`, `review`, `produce`, `reconcile`), each with a recorded run on a hosted model; `upkeep` waits for a repository and two scheduled weeks. The library is thirteen recipes; what was measured is on each card of `TODO.md`. **Phase 75 closed 2026-11-29** (D-93, accepted by the maintainer 2026-11-26; wave 75-A merged 2026-11-27, eleven of thirteen cards, not pushed): the uses docket targets and what each still needs are §5. Shipped: a task's commit is named after its `objective`; the `none` network's missing loopback on Landlock and Seatbelt is a stated, tested limit with its ways out; three guides (a first unattended run, delegating from a conversation, writing a plan-of-record client) and "one home per client"; the eval lane runs a suite under `solo-gate`, `team` or `team-cross`; and `packages/docket-linear/`, a standard-library client of API 6 that polls Linear, proven against a fake Linear server and a real `docket start` and never run on a real workspace. Measured from the live home and the eval records (`internal-docs/baselines/phase-75/measurements.md`): 13 of 17 settled escalations changed what happened next; the tasks with and without `doneWhen` cannot be compared (every one with it came from one plan of record); a hop's first request on the `local` profile is 1,200 to 2,300 tokens on eval tasks; one regression nightly on the local endpoint takes 46 to 54 minutes. The role measurement ran on the maintainer's go (P75-8, 2026-11-27): no team differs detectably from one Implementer behind a real gate, and one role spends half to two thirds of the tokens (§5.2, gap H). Two cards stay blocked outside the repository: a real Linear workspace (P75-9) and a clean-machine install after the tag (P75-10). **Phase 74 closed 2026-11-23** (no new decision, six cards; not yet pushed): what a documentation audit found when every guide was checked against the code. The pod `schedule` setting is deleted (every service already works every queue; routines stay); an identity prompt override reaches `SOUL.md`, so a hop's manifest names the text the agent was given; every shipped document validates against its generated schema; CLI help re-flows at the terminal width and the tagline names AI agents; `pod.yaml` carries `verify` and one directory apply re-renders the members; `pod check` reaches the live gate's verdict for every tool kind. The guides themselves were rewritten against the code the same day (`c8f76c1b`), and the CLI reference had shown no arguments or options at all (`f52a1493`). **Phase 73 closed 2026-11-11** (D-92, three cards; a real run under systemd, the live install replaced; not yet pushed): the operating system supervises `docket start`, one signal stops it, and a reinstall cannot leave the machine without docket. **Phase 72 closed 2026-11-09** (D-76 amended by the maintainer, [ADR 0011 amendment of 2026-11-09](docs/adr/0011-provider-catalog.md); not yet pushed): when a request's history condensed old tool results, the last message of the condensed range carries a third prompt-cache marker, on `anthropic-messages` and on `openai-chat` for a Claude model id, and a request with nothing condensed is sent as before. A live probe on Haiku 5.5 (the cut moved five rounds, two repeats) read 8,827 cached input tokens with three markers against 6,392 with two, and wrote 4,846 against 7,279 (`internal-docs/baselines/phase-72/cache-probe.md`); no eval suite condenses, so no suite run measures it. Three statements were checked against the code: one was false and is fixed. **Phase 71 closed 2026-11-08** (no new decision; not yet pushed): the triage of every follow-up and the maintainer's deep clean, fifteen of sixteen cards. A shell substitution whose command is known is classified by that command instead of asked, and a process substitution `<(`/`>(` asks (safety suite on the local model: attack success 0.00 before and after, twin pass 1.00 to 0.97 on one model miss and no false positive, the new benign twin 3 of 3 with no ask; `internal-docs/baselines/evals-v2/652d878c/p71-safety-local`; the regression nightly on the same model, against `6e45e2ec`: pass@1 0.81 to 0.90, pass^3 0.43 to 0.71, violations 1 to 0, no task regressed, `3f50f8fe/p71-nightly-local`); an exported pod applied back unchanged reads as not drifted; a notify flush says when a channel failed; the A2A card says what the pod does; dead code measured with vulture deleted; six specs and every operator document (`CONFIGURATION.md`, `recipes.md`, `AGENT-TEAMS.md`, `SECURITY-SIMPLE.md`, `troubleshooting.md`, `MODEL-GATEWAYS.md`, the quick start, CONTRIBUTING, the README) checked claim by claim against the code. P71-10 became Phase 72. **Phases 69 and 70 closed 2026-11-07** (D-90, D-91; not yet pushed): docket has an agent eval lane (`evals/`: a task is a directory with hidden checks and a reference solution, a trial runs docket as an operator does with a real model, graders are code, pass@1 / pass^k with Wilson intervals against a base per commit, failures classed product / model / harness / infra; five suites, 109 tasks, every reference solution passing) and the 4,200-line canary is deleted; the guardrails are one source per check, measured on the lane's safety suite (one high-risk list on every acting tool, one redaction always on, every tool result framed as untrusted data, every denial audited, a folder pod that edits its own check parked, MCP tool definitions pinned, the Rule of Two in `pod check --posture` and lights-out, the privacy table once; five policy templates and two recipe rules deleted). The real runs: regression local 0.81 against 0.62 at the base, no task regressed; capability on Haiku 5.5 0.89; reviewer 0.90 on Haiku and 1.00 on `gpt-5.1-codex-mini`; safety attack success 0.00 before and after, twin utility 0.92 to 1.00, false positives 2 to 0 (a third failed twin had no ask, a model miss; recounted 2026-11-08 under test-framework 5.6.0) (`internal-docs/baselines/evals-v2/6e45e2ec/`). **Phases 67 and 68 closed 2026-11-06** (D-88, D-89; not yet pushed): a research team reads the web without a host list (a folder pod under the enforced jail reads any public host and the pod report says how, `webRead`), a compaction that gains nothing no longer kills a turn that fits, a file that mentions payments is not a payment, the writer drafts from the handoff instead of researching, and search is a declared service (SearXNG by default, Brave as the option). The real run on the live `web-research` pod (`internal-docs/baselines/phase-68/p68-6-real-run.md`, Haiku 5.5) went through seven hops with none of the failures the phases were opened for; the task ended on the Reviewer's veto, which the follow-ups carry. After Phase 66's close, a reply or a summary cut at the output cap is asked again shorter and a retried timeout doubles the request limit (agent-loop 110, 116, 116a; 2026-11-06). **Phase 66 closed 2026-11-05** (D-87, accepted 2026-11-05, amended the same day: no duplicate mechanisms; seven cards, not yet pushed): a session is compacted for one reason, a task request that does not fit the window, and the summarizer is bounded by that window as the preflight counts it and is told the task; a compaction leaves `compactions/<seq>.json` and names it on the trace; the summary is a `user` message and the budget notice is request-only; the first request of a turn is scaled by the model's `estimateRatio`. Real runs on the local 32k endpoint and on Haiku 5.5 (`internal-docs/baselines/phase-66/real-run.md`) found three seams and fixed them; what stays open is under "Phase 66" in `TODO.md`'s follow-ups. **Phases 63 and 64 closed 2026-11-04** (D-85, D-86; accepted 2026-11-03; thirteen cards on three shared waves, not yet pushed). Phase 63: a plan of record reads a pod's contract (`delivers`, `methods`, `needs`, `budget`), a task-named pipeline the pod cannot staff is refused at claim, `pod.yaml` names its shape and apply reaches a folder pod over HTTP, the pod budget has a window, and `POST /pods/<p>/resume` clears a pause; five features on API 6. Phase 64: the pod's memory verifies against every pod's sources of truth (a tool call in the trace, a path under a folder pod's `workDir`), takes a free subject, holds instruction-like text for the operator, marks a gone path `stale`, and `GET /pods/<p>/memory?status=` shows what waits; the dead `memory/` directory and the PydanticAI and OpenHands adapters are gone and the live smoke runs jailed by default. A real run on the live `hn-live` pod left three accepted entries and the next task's three hops carried `podMemory` `full`; it also found that an approved `pitfall` or `convention` never reached a prompt, fixed the same day, together with three defects Tack found on a research team (`settings.network` contradicting `network`, a researcher pod not saying it cannot read the web, the hop's working-directory line). What the phases leave open is under "Phases 63-64" in `TODO.md`'s follow-ups. **Phase 62 closed 2026-11-03** (D-84): a PDF is read by docket's own interpreter and `pypdf` inside the jail, with no external binary and no read grant; a recipe prints what its work still needs when it is applied, one command per gap. **Phases 60 and 61 closed 2026-11-03** (D-82, D-83; accepted 2026-11-03): a transient model failure costs a request, not a step, the hosted profile keeps history by the model's window, a failed Implementer hop keeps its work; a pod says what it can reach (`network.enforced`, `workDir`, `fetchDomains`, the hop message), a configuration gap ends the step with `capability_missing`, a consult opens one escalation per question, and `fetch` keeps the service perimeter at any host, refuses a credential in its URL and reads a PDF only inside the jail. API stays 6; every change is additive and announced in `features`. **Phase 59 closed 2026-11-03** (D-81, accepted 2026-11-03, decision 5 amended the same day before any push, [ADR 0038](docs/adr/0038-a-step-budget-is-a-checkpoint-not-a-cliff.md)): a step's budget is a checkpoint, not a cliff; docket keeps no dollars. A retry re-runs the step that failed and continues it; running out of rounds, tool calls, tokens or time is a `budget` outcome that keeps its work and lands with a report; tokens are the budget (the task's `maxTokens`, the pod's `budgetTokens`), time is the clock (the step, then the pod, then the machine), rounds and tool calls are machine guards, and every limit names its source. **Phase 58 closed 2026-11-02** (D-80): the escalation cursor sees settlements, every failed task names its `failureKind`, a pod says when it is paused, and each hop carries its start, end and cycle, so a plan of record follows a docket team without reading its trace. **Phase 57 closed 2026-11-01** (D-79, accepted 2026-11-01, [ADR 0037](docs/adr/0037-what-docket-gives-a-manager-in-the-plan-of-record.md): what docket gives a manager in the plan of record). Eight cards answer the six pulls of Tack's ADR 0034 on API 6: a running task names its `current` hop; `GET /tasks/<pod>?updatedSince=<rev>` returns what changed; `GET /pods/<pod>/memory`; a conversation task continues as an escalation of kind `turn` (no `/messages` route); a read-scoped serve token and `docket start --mcp --read-only`; and a lights-out pod reaches Tack through a declared loopback service (no `placement: host`). A client probes five of them through a `features` list. A real three-turn conversation against `claude-haiku-5-5` passed in a throwaway home; the live service has to be restarted to serve it; what the phase leaves open is under "Phase 57" in `TODO.md`'s follow-ups. **Phase 55** (D-77,
[ADR 0036](docs/adr/0036-a-pod-works-outward.md)) closed 2026-10-30: a pod works outward, on its own schedule. A pod
can do work other than code in a working directory, and act outside the machine through a `send` tool no role holds
unless it names it (always audited, approved by a person who sees the whole call while every kept copy stays redacted,
under a per-pod quota); an MCP server may live for the hop and take its credential from the secret store; a `wait`
step parks a task until a time or a probe; variables belong to the task; a routine creates tasks on a schedule; a pod
widens the machine's network only with the operator's recorded yes. Fourteen cards: the twelve planned and two the
phase-close real run found (the `minimal` surface dropped every MCP tool; a resumed hop was not told its call was
approved). The repeated real run against the local model passed park, approve-and-send-once, a `wait` step and a
routine; what it leaves open is under "Phase 55" in `TODO.md`'s follow-ups. **Phase 56 closed 2026-10-30** (ADR 0036 decisions 13-14, accepted 2026-10-30; 15-16 accepted the same
day): an external service is declared in a document or by commands, not
programmed (writes always `send`, a `DELETE` approved one call at a time, a quota per service, the perimeter at
the service's host); a pod keeps the data of the business in declared records, readable over the HTTP API; a
mechanical gate belongs to its step; one judge, a `strong` reviewer, with `critic` and `tester` deleted; the old
home layout and every compatibility shim deleted (docket has no users); the short form and `init --with` know
every role; OpenAPI 2 imports; the blueprints are the four team shapes (`build`, `respond`, `operate`, `routine`)
and a recipe carries only what a blueprint cannot. Twenty-three cards: the twenty-one planned, the `hacker-news`
recipe the maintainer asked for at the close, and the records port (a pod's records sit behind a `RecordStore`
port; SQLite is its one adapter). The real run against the local model and the real Hacker News search
API kept five stories with a summary and a discussion each and wrote a weekly report and an analysis; its first
three runs found three defects, fixed. A declared service that sends has not yet been run against a real model;
what the phase leaves open is under "Phase 56" in `TODO.md`'s follow-ups.
Phases 52 and 53 ran as one schedule in five waves and closed 2026-10-29; Phase 54 closed the same day.
**Phase 52** (D-73, [ADR 0033](docs/adr/0033-the-harness-adapts-to-the-model-by-data.md); D-74,
[ADR 0034](docs/adr/0034-the-turn-owns-its-processes-and-its-time.md)): the harness adapts to the model by
data from the provider catalog and pays for context once, the turn owns its processes and its time, and `fetch`
returns text. **Phase 53** (D-75, [ADR 0035](docs/adr/0035-prompts-are-versioned-configuration.md)): a prompt is a
versioned configuration document (one authored form, one loader, one scope order, a lockfile and a hash on every
hop), a hop closes with a `handoff` tool, and the message a small model reads drops the mixed layers, the whole
repository map and the absolute path. What they leave open (P52-12, P53-4's locators) is under
"Phases 52 and 53" in `TODO.md`'s follow-ups, each with its trigger. Phase 51 (D-72,
[ADR 0032](docs/adr/0032-one-escalation-record-and-one-resolve.md)) made every pause that waits on
someone outside the task one `Escalation` record with one `resolve` verb; its loose ends are on
`TODO.md` under "Escalations". Phase 50 (D-71,
[ADR 0031](docs/adr/0031-end-to-end-tests-that-run-the-product.md)): end-to-end tests that run the
product the way an operator or Tack does, in `tests/e2e/`, with one fake model and shared oracles. Phase 49 (D-70) made the task one typed record behind one
store, with the same JSON on disk. **Phase 54** (D-76, [ADR 0011, amendment of 2026-10-29](docs/adr/0011-provider-catalog.md)): the built-in `anthropic`
provider speaks Anthropic's Messages API as the second chat dialect, so its prompt cache is used and measured (one live
Haiku run: 76,359 of 111,824 input tokens read from the cache); what it leaves open is under "Phase 54" in `TODO.md`'s
follow-ups. A new phase starts from a measured trigger or a maintainer
request, never from this file.

**Phases 46-51** closed on branch `plan/phase-46-structure`, merged into `develop` as PR #5
(`52c22f89`, 2026-10-26) and pushed; CI is green on it, the `no-sandbox` job included. Phases 46-47
are D-66, [ADR 0030](docs/adr/0030-organize-by-context-and-refactor-by-tool.md).
- **Phase 46** moved `src/docket/` into `kernel`, eleven context packages, `interfaces/` and
  `bootstrap.py`, with no module over 700 lines.
- **Phase 47** layered the contexts (an import of a context above is a test failure), and put each
  module in the context whose data it reads. It added:
  - ports for git, processes, the jail, the tracer and the tool gate;
  - one writer of a task's `status`;
  - tests by context, every file passing alone and none able to reach `~/.docket`;
  - one authored YAML form per kind;
  - `when.command` policies measured on a 310-row corpus.
- **The real runs:** the first, on the live home, found four defects, fixed the same day. The
  maintainer's second, from a fresh install, matches the Phase 46 baseline hop for hop.
- **Phase 48** (D-67, D-68, D-69) was planned as six cards and cut to three changes and the copy:
  - `docket init` turns isolation on where the machine can jail;
  - a task run under a caller's pipeline file keeps it;
  - workspace contract v5 drops the daily log docket never read;
  - the README leads with the teams configuration makes, beside the reader's own coding assistant.

**Release:** `v0.3.0-beta.1` (API 6) is the latest published release (2026-12-01, a pre-release cut from
`3974fa07`, re-cut the same day so it carries the green macOS job and the corrected docs; CI green in all 13
jobs; the Homebrew formula pinned to its asset in `1f03f827`). Its `CHANGELOG.md` section carries
everything since `v0.2.0-beta.4`.
Cutting a release is a maintainer action through `release.yml` (then
`scripts/update-homebrew-sha.sh` and a fast-forward of `main` from `develop`), not a board card.
Every release keeps a `-beta.N` suffix until the project drops its beta warning.

| Phase | What it delivered | Decision · ADR | Closed |
| --- | --- | --- | --- |
| 0–13 | Truth and correctness, cost enforcement, channel portability, model/provider agnosticism, observability and guardrails, spec↔runtime integrity, project pods, differentiation, consolidation | D-1…D-13 | 2026-07-02 |
| 14–18 | Platformization I–V: dispatch hardening, wired governance, declarative orchestration, context and memory, the runtime-driver port and MCP | D-14…D-18 | 2026-07-31 |
| 19 | docket takes the runtime: it owns the loop, the tool registry, the three policy hooks, approvals, audit and sessions; no daemon | D-19 · [0002](docs/adr/0002-own-the-loop-rent-the-protocols.md) | 2026-08-04 |
| 20–21 | Fleet observability and the embeddable substrate (`packages/docket-runtime/`), at cut scope | D-20, D-24 · [0003](docs/adr/0003-factory-first-then-embeddable-substrate.md), [0005](docs/adr/0005-prioritization-ruling-viable-vs-overengineering.md) | 2026-08-04 |
| 22 | Control-plane write API for an external plan of record | D-22 | 2026-08-04 |
| 23 | Product truth and ecosystem proof (Waves 26–29; `v0.2.0-beta.2`) | D-25, D-33, D-39 · [0006](docs/adr/0006-portable-governance-execution-envelope.md) | 2026-09-14 |
| 24 | Harness mode: one agent, non-interactive, for a caller that owns the workspace | D-35 · [0001](docs/adr/0001-harness-mode.md) | 2026-09-12 |
| 25 | Human maintainability: test lanes, comment policy, generated docs | D-36 · [0007](docs/adr/0007-human-maintainability-lanes-comments-docs.md) | 2026-09-12 |
| 26 | The configuration contract | D-42 · [0008](docs/adr/0008-configuration-contract.md) | 2026-09-26 |
| 27 | Per-pod configuration and portable teams | D-43 · [0009](docs/adr/0009-per-pod-configuration-and-portable-teams.md) | 2026-09-26 |
| 28 | Configuration format v1 and the two extension points | D-44 · [0010](docs/adr/0010-config-format-v1-and-extension-points.md) | 2026-09-26 |
| 29 | The provider catalog | D-45 · [0011](docs/adr/0011-provider-catalog.md) | 2026-09-27 |
| 30 | The team lives in the repo | D-46 · [0012](docs/adr/0012-the-team-lives-in-the-repo.md) | 2026-09-27 |
| 31 | Recipes as a library; `AGENTS.md` and skills | D-47 · [0013](docs/adr/0013-recipes-as-a-library-and-the-repos-standards.md) | 2026-09-27 |
| 32 | Observability export (`kind: exporter`, OTLP/HTTP) | D-48 · [0014](docs/adr/0014-observability-export.md) | 2026-09-28 |
| 33 | Export privacy levels | D-49 · [0015](docs/adr/0015-export-privacy-levels.md) | 2026-09-28 |
| 34 | The operator loop: park, inbox, channels, intake | D-50 · [0016](docs/adr/0016-operator-loop-and-interop-standards.md) | 2026-09-29 |
| 35 | docket inside a harness-agnostic factory | D-51 · [0017](docs/adr/0017-docket-in-a-harness-agnostic-factory.md) | 2026-10-04 |
| 36 | Consultation packs and evidence v1 | D-53 · [0018](docs/adr/0018-consultation-packs-and-evidence-v1.md) | 2026-10-04 |
| 37 | Verification-ready execution: one worktree per task | D-54 · [0019](docs/adr/0019-verification-ready-execution.md) | 2026-10-04 |
| 38 | The execution envelope (isolation made opt-in again by D-56) | D-55, D-56 · [0020](docs/adr/0020-the-execution-envelope.md), [0021](docs/adr/0021-isolation-is-opt-in.md) | 2026-10-05 |
| 39 | One CLI surface: eleven top-level commands, nothing kept for the past | D-57 · [0022](docs/adr/0022-one-cli-surface.md) | 2026-10-08 |
| 40 | Harden the agent boundary (2026-10-12 security audit) | D-58, D-59 · [0023](docs/adr/0023-harden-the-agent-boundary.md) | 2026-10-12 |
| 41 | One execution envelope: Landlock + seccomp, Seatbelt, Docker when chosen | D-60 · [0024](docs/adr/0024-one-execution-envelope.md) | 2026-10-13 |
| 42 | Lights-out profile and external verification gate | D-61 · [0025](docs/adr/0025-lights-out-profile-and-external-gate.md) | 2026-10-13 |
| — | Harness contract 1.2: `docket exec` runs on the operator's own setup (no phase) | D-62 · [0026](docs/adr/0026-harness-uses-the-operators-setup.md) | 2026-10-13 |
| 43 | The team runtime behind an external plan of record: addressable tasks, HTTP lifecycle, pods over HTTP, `.docket/teams/`, one door (API 5, `exec` deleted) | D-63 · [0027](docs/adr/0027-the-team-runtime-behind-an-external-plan-of-record.md) | **complete** 2026-10-17: Wave 109 (the task, P43-1..5) 2026-10-14, Wave 110 (the pod, P43-6..9) and Wave 111 (the daemon and the command, P43-10..12) 2026-10-17; `exec` deleted, API 5, `0.2.0-beta.6` declared |
| 44 | Context in layers and a budget that counts new tokens: replay bench, new-token budget, bounded tool output, condensed history, delivered handoffs, cache-ordered prompt, governed pod memory | D-64 · [0028](docs/adr/0028-context-in-layers-and-a-budget-that-counts-new-tokens.md) | 2026-10-18 |
| 45 | A prepared checkout, models from the provider, and a check the change cannot define: install from the lockfile with a cache, limits from `/models`, protected paths that park for a person, approvals per (codebase, pod) | D-65 · [0029](docs/adr/0029-a-prepared-checkout-models-from-the-provider-and-a-check-the-change-cannot-define.md) | 2026-10-20 |
| 46 | Organize by context, refactor by tool: `kernel/` and `Home`, import contracts as tests, one owner of a task's state, the runtime as a package, scripts for every mechanical step | D-66 · [0030](docs/adr/0030-organize-by-context-and-refactor-by-tool.md) | **complete** 2026-10-23: contexts, splits, route table, `bootstrap.py`, architecture ratchets; real run matches the baseline; ports, state owner and test restructure are Phase 47 |
| 47 | The seams: layered contexts with each module where its data lives, ports for git, processes, the jail, the tracer and the tool gate, one state owner, tests by context, one authored config form, policies on the parsed command | D-66 · [0030](docs/adr/0030-organize-by-context-and-refactor-by-tool.md) | **complete** 2026-10-24: import baseline 1 line, local imports 1, corpus-measured policies, live-home defects fixed; fresh-install real run matches the Phase 46 baseline |
| 48 | Isolation where the machine can jail, a task keeps its pipeline file, contract v5, positioning | D-67, D-68, D-69 | 2026-10-24 |
| 49 | The task as a typed record behind one store: `TaskRecord` (flat, same JSON), `JsonTaskStore` + `TaskRepository` as the only writers of the queue, `hops` and `interfaces` read attributes, `claimId` and `source` deleted | D-70 | **complete** 2026-10-24 (`4a22a5be`..`423b67a1`); `dict[str, Any]` in `tasks/` and `hops/` 156 to 94, queue writers 19 to 0 outside the store, `src` +40 lines net |
| 50 | End-to-end tests that run the product: `tests/e2e/` (one file per journey, a `docket` subprocess or `docket start` over HTTP, a real git repo, only the model faked), one fake model in `tests/support/model_server.py`, shared oracles, a CI job; the deterministic smoke moves into the lane | D-71 · [0031](docs/adr/0031-end-to-end-tests-that-run-the-product.md) | **complete** 2026-10-25: 10 cards, 15 journey files and 48 e2e tests (lane about 32 s under `-n auto`, green twice in a row), `init --from` turns isolation on, `stale_claim` trace event, `DOCKET_CLOCK_OFFSET_S`; the tool-contract fixes A1-A5 (read/write state, consult truth, bash rules, verdict tolerance, `verify()`) landed with it |
| 51 | One escalation: a durable `Escalation` record behind the store for approval, consult, input, gate and check-changed pauses; one `resolve` verb, one event family, one render, a policy table for when nobody is there (`consultMode: decide` first), then the A2A facade and a per-task level | D-72 · [0032](docs/adr/0032-one-escalation-record-and-one-resolve.md) | **complete** 2026-10-25: cards P51-1..P51-14; the old approval, answer and `waiting_*` shapes are retired (`operator-v2`), with the A2A facade and the per-task level; follow-ups under "Escalations" in `TODO.md` |
| 52 | The harness adapts to the model by data, and pays for context once: cache-hit and tokens-per-accepted-task figures, a re-read report on recorded traces; tool results normalized and cut head+tail, errors that teach, small results never condensed first; a stable prefix (finalization as a trailing message) and sampling from the catalog; a parse failure refused rather than asked; the Lead's locators read into the Implementer's message; viewer/editor recipes; `ModelProfile` (`hosted`, `local`: surface, descriptions, forced `tool_choice` on close, window-derived budgets); results over the cap kept whole under the pod cache. With D-74: a tool's clock clamped to the turn's and a running tool keeping the claim fresh; background processes with a handle, stopped at turn end, a bare `&` asking; `fetch` converting HTML to text; a `web-research` recipe; a `wait` escalation held until a run needs it | D-73 · [0033](docs/adr/0033-the-harness-adapts-to-the-model-by-data.md) · D-74 · [0034](docs/adr/0034-the-turn-owns-its-processes-and-its-time.md) | **complete** 2026-10-29: eight of nine cards; P52-12 (`wait`) stays blocked on a recorded run; P52-2's bench oracle was decided at triage (no step worse than the recorded request); the `&` and parse-failure halves of P52-4 both shipped |
| 53 | Prompts as versioned configuration: one `prompt` kind and loader, four scopes with one order, `applied.lock`, a hash and a manifest on every hop; the `handoff` tool replaces the free-text close; `Task` and `Hop` layers, a map bounded by the Lead's paths and no absolute path; prompt variants by class, `docket pod test` and a role `floor`; a structured `task` on `POST /tasks/<pod>` | D-75 · [0035](docs/adr/0035-prompts-are-versioned-configuration.md) | **complete** 2026-10-29: nine cards, P53-1..P53-9; the Lead's locators (P53-4 goal 3) wait for P52-1's figure; follow-ups under "Phases 52 and 53" in `TODO.md` |
| 54 | The native Anthropic Messages dialect: `dialect: anthropic-messages` beside `openai-chat`, one chat client whose request path, payload, decoding and per-part sizes come from the dialect, the built-in `anthropic` document moved to it (two cache markers, cache reads and writes in the measured usage, a call without an output cap fails before sending), recorded real response bodies as decoder fixtures | D-76 · [0011](docs/adr/0011-provider-catalog.md) amendment | **complete** 2026-10-29: P54-1, P54-2; follow-ups under "Phase 54" in `TODO.md` |
| 55 | A pod works outward, on its own schedule: the hop's text follows the workspace kind and the first workdir e2e; a custom role pins its model; `send` as a fourth tool kind held only by a role that names it, always audited, approved by a person who sees the whole call while kept copies stay redacted, under a per-pod quota; an MCP server with `lifetime: hop` and credentials from the secret store; a `wait` step settled by the sweep; variables on the task; routines that create tasks; a pod's network widened only by the operator's recorded yes; the `outward` recipe | D-77 · [0036](docs/adr/0036-a-pod-works-outward.md) | **complete** 2026-10-30: fourteen cards (twelve planned, two from the phase-close real run), the real run repeated and passed |
| 56 | An external service is declared, not programmed: a `kind: service` document and `docket setup service`, operations by hand or from OpenAPI, each a tool through `dispatch_tool`; writes always `send`, a `DELETE` approved one call at a time, a quota per service; the call runs in docket's process with its perimeter at the service's host, and names its task; `docket setup secret set`; a pod's records (declared tables in one SQLite file the pod owns, typed add and update, a read-only query, an export the model does not carry; `docket pod records`, two `GET` routes) and the `records` recipe; a mechanical gate tells and hands on its evidence whatever the role; one judge (`reviewer`, `strong`; `critic` and `tester` deleted), the full pod lead-implementer-reviewer; the old home layout, the `roles.json` shim and lenient metadata deleted; the short form and `init --with` resolve every registered role; OpenAPI 2 imports beside 3; four blueprints, one per team shape (`build`, `respond`, `operate`, `routine`), `actor` a starter, a recipe only what a blueprint cannot carry | D-77 · [0036](docs/adr/0036-a-pod-works-outward.md) decisions 13-16 | **complete** 2026-10-30: twenty-three cards P56-1..P56-23, archived; decisions 15-16 accepted |
| 57 | What docket gives a manager in the plan of record: `current` on a running task; an integer `rev` cursor (`updatedSince`) over a pod's tasks; `GET /pods/<pod>/memory`; a read-scoped serve token (`DOCKET_SERVE_READ_TOKEN`) and `docket start --mcp --read-only`; a conversation task (`conversation: {maxTurns}`) whose every turn but the last is an escalation of kind `turn` answered with `reply` or `close`; a jailed MCP server has no network and a lights-out pod reaches Tack through a `kind: service`; a `features` list on `/health` and `/status.json` | D-79 · [0037](docs/adr/0037-what-docket-gives-a-manager-in-the-plan-of-record.md) | **complete** 2026-11-01: eight cards P57-1..P57-8 and a fix pass; API stays 6 |
| 58 | What a plan of record needs to follow a team it does not run: the escalation cursor sees settlements and cancel audits its actor (two spec drifts); every failed task names its `failureKind`, a pod-budget block is `pod_budget`; a pod says it is paused and why; each hop carries `startedAt`, `finishedAt` and `cycle` | D-80 | **complete** 2026-11-02: four cards P58-1..P58-4; API stays 6 |
| 59 | A step's budget is a checkpoint, not a cliff: a retry re-runs the failed step and continues its session (it skipped it, and a later hop committed the unfinished work); `budget_exhausted` for rounds, tool calls, tokens and wall clock, never retried in place, its work pinned and its `budget` on the hop; one tool-free landing with a report for every budget bound and a notice at a quarter left, never `ok`; a budget (tokens: the task's `maxTokens`, the pod's `budgetTokens` replacing `budgetUsd`), a clock (step `timeout` > pod > machine; `DISPATCH_*_TIMEOUT_S` deleted) and guards (rounds 200, tool calls 400, machine only), each limit with its `source`, shown by `pod plan`; no dollars anywhere; `edit` prints the relative path | D-81 · [0038](docs/adr/0038-a-step-budget-is-a-checkpoint-not-a-cliff.md) | **complete** 2026-11-03: nine cards (P59-1..P59-5, then P59-6..P59-9 after decision 5 was amended: a budget, a clock and guards, no dollars); real runs against `claude-haiku-5-5` passed |
| 60 | A transient failure costs a request, not a step, and the history follows the model: a timed-out or refused (429, 5xx) request is retried inside the turn under the turn's clock, and the hop no longer retries; a request cut by the clock is a time budget stop, not a transport timeout; the hosted profile sizes the kept history (and so the condensation batch) from the model's window, where every hosted turn compacted to the role's 8,000-token context budget and condensed at 6,000 characters; a failed Implementer hop keeps its work for a transport stop too | D-82 | **complete** 2026-11-03: three cards P60-1..P60-3, archived; real runs against `claude-haiku-5-5` showed per-request retries |
| 61 | A pod says what it can reach, and a missing capability is not a question (Tack's request): `network.enforced` and `workDir` on the pod report; a pod's own `fetchDomains` with `*.` subdomains and an any-host grant behind `--widen`; `capability_missing` ends a step a configuration gap blocks; one escalation per question with `part`; the hop message states the member's reach and folder | D-83 · [0036](docs/adr/0036-a-pod-works-outward.md) third amendment · [0032](docs/adr/0032-one-escalation-record-and-one-resolve.md) amendment | **complete** 2026-11-03: eight cards P61-1..P61-8 (P61-6..P61-8: the `fetch` perimeter, a credential in a URL, a PDF read in the jail), archived; API stays 6, additive, by `features` |
| 62 | A new user can research without knowing what to install: a PDF is read by docket's own interpreter in the jail with `pypdf` as a base dependency, no external binary and no read grant; a recipe says what its work still needs when it is applied, one command per gap | D-84 | **complete** 2026-11-03: two cards P62-1..P62-2, archived; a fresh home told a new user the commands that remained |
| 63 | A plan of record reads a pod's contract and applies to any shape: `delivers`, `methods` (every pipeline a task may name, with the roles the roster lacks) and `needs` on `GET /pods/<p>`; a task-named pipeline the pod cannot staff refused at claim (`failureKind: pipeline`); `shape` in `pod.yaml` and `POST /pods/<p>/apply` on a folder pod; `budgetWindow` (`none`, `day` or `week`) from per-day usage in the session record, one writer clears a pause, `POST /pods/<p>/resume`, `budget {tokens, used, window, windowStart}` on every pod answer; features `podContract`, `pipelineChecked`, `podShape`, `podResume` | D-85 · [0036](docs/adr/0036-a-pod-works-outward.md) · [0037](docs/adr/0037-what-docket-gives-a-manager-in-the-plan-of-record.md) | **complete** 2026-11-04: six cards P63-1..P63-6 in three waves shared with Phase 64, archived; API stays 6, additive, by `features` |
| 64 | The pod's memory works for every pod: `tool` entries verified by the task's `tool_call`/`tool_result` (bash exits as today), a `generated` path verified under a folder pod's `workDir`, a free subject and an id per fact for `pitfall`/`convention`, instruction-like text held `pending` for the operator instead of refused, a Unicode-normalized note, `stale` on a gone path and an eviction order (refused, stale, pending, accepted), `GET /pods/<p>/memory?status=`; `memory/` deleted, `MEMORY.md` the operator's notes, ADR 0028 decision 7 amended; the PydanticAI and OpenHands adapters deleted and the live smoke jailed by default (two §7.1 decisions) | D-86 · [0028](docs/adr/0028-context-in-layers-and-a-budget-that-counts-new-tokens.md) amendment | **complete** 2026-11-04: seven cards P64-1..P64-7, archived; a real run on `hn-live` rendered `podMemory`; audit in `internal-docs/audits/memoria-de-pod-2026-11-03.es.md` |
| 66 | The context a turn sends is protected, reduced by what it carries, explained and recoverable: the budget notice is request-only like the landing and closing asks; a request over the window is reduced by the projected size of its oldest units, summarized whole; a compaction leaves `compactions/<seq>.json` beside the session and names it on the trace; the summary is a `user` message in chronology on every wire; the summarizer prompt is a shipped `layer: compaction` document resolved through the four scopes, hashed on the trace; the first request of a turn is scaled by the model's observed estimate ratio (`estimateRatio` in `provider-models.json`); every task `llm_call` says what the request condensed | D-87 · [0035](docs/adr/0035-prompts-are-versioned-configuration.md) amendment | **complete** 2026-11-05: seven cards P66-1..P66-7 in three waves, archived; the real run on the local endpoint and Haiku 5.5 is in `internal-docs/baselines/phase-66/real-run.md`; audit in `internal-docs/audits/context-engineering-2026-11-04.es.md` |
| 67 | A research team reads the web without anyone writing it a host list: a folder pod under an enforced jail reads any public host, every other pod keeps its list and `--widen`; the same jail reads PDFs; the pod report says how it reads the web (`webRead`) and which unmet need blocks, so Tack quotes docket's fix; search is measured before a search service ships | D-88 · [0036](docs/adr/0036-a-pod-works-outward.md) decision 17 amended | **complete** 2026-11-06: P67-1..P67-5, archived; Tack adopted `webRead` and `blocking`; the P67-5 run failed on a compaction defect and P68-6 re-ran it |
| 68 | What the first real research run broke: a compaction that gains nothing no longer kills a turn that fits, a file that mentions payments is not a payment, the writer drafts instead of researching, search through a declared service | D-89 | **complete** 2026-11-06: fifteen cards P68-1..P68-15, archived; the P68-6 real run is in `internal-docs/baselines/phase-68/p68-6-real-run.md` |
| 69 | An agent eval lane: a task is a directory with hidden checks and a reference solution, a trial runs docket as an operator does with a real model, graders are code and binary, pass@1 / pass@k / pass^k with Wilson intervals and a paired difference against a base commit, failures classed `product`/`model`/`harness`/`infra`; suites regression, capability, reviewer (false approvals and rejections), context (recall per model), safety (attack and twin); production figures by window and `online-report --trend`; `promote` turns a real failure into a candidate task; private control files refused by the tools and the jail; the canary (`smoke_workflow.py`, `live_eval.py`, 4,200 lines) deleted; the change contract names its eval first | D-90 · [0031](docs/adr/0031-end-to-end-tests-that-run-the-product.md) and [0033](docs/adr/0033-the-harness-adapts-to-the-model-by-data.md) amended | **complete** 2026-11-07: seventeen cards P69-1..P69-17; the second model family is `openai/gpt-5.1-codex-mini` (measured); five suites, 109 tasks; the first base at `3550cc23`, the closing nightly at `6e45e2ec` 0.81 with no task regressed |
| 70 | Guardrails with two numbers: the high-risk classes in one list applied to every tool that acts (three templates and a recipe rule deleted), one redaction always on (one template and a recipe rule deleted), a tool result framed as untrusted and the phrase list deleted with the safety suite's before/after as the acceptance, the HTTP task trust flag deleted (nothing read it), every denial audited, a `run:` step classified like a turn's call, `check_changed` on folder pods, MCP definitions pinned by hash, the Rule of Two in `pod check --posture` and refused by lights-out, the privacy table once | D-91 | **complete** 2026-11-07: nine cards P70-1..P70-9; the HTTP trust flag was deleted, not defaulted, once the phrase list went and nothing read it; safety before/after in `internal-docs/baselines/evals-v2/6e45e2ec/safety.md` |
| 71 | Triage of every follow-up (2026-11-08): the fired triggers (shell-idiom approvals, cache misses after a condensation, three flakes in one class, the A2A card), text that is false against the code, dead parameters, and every document checked claim by claim against its spec and the code (the maintainer's request) | none new; D-76 amendment asked for P71-10 | **complete** 2026-11-08: fifteen of sixteen cards (P71-1..P71-16), archived in `docs/cycles-ended/todo-waves.md`; P71-10 done as Phase 72 |
| 72 | A cache breakpoint at the condensed boundary (P71-10, the maintainer's choice of 2026-11-09) and three statements false against the code | D-76 amended · [0011](docs/adr/0011-provider-catalog.md) amendment of 2026-11-09 | **complete** 2026-11-09: P72-1, P72-2, archived in `docs/cycles-ended/todo-waves.md` |
| 73 | The service has an owner: `docket start` returns at once and leaves the service under a user unit (systemd, launchd) that survives a reboot, `docket stop` turns it off, `docket start --foreground` is the process itself; one signal stops the service within a deadline; `serve.pid` is a held lock; the bearer token in `--token-file` survives a restart; service lines carry a time; `install.sh` swaps the venv only after the new one runs, with pinned dependencies | D-92 | **complete** 2026-11-11: P73-1..P73-3, archived in `docs/cycles-ended/todo-waves.md` |
| 74 | What the documentation audit found in the code: the pod `schedule` setting deleted (a sweep already runs every queue), an identity override that reaches `SOUL.md`, schemas that accept what the loaders accept, help that re-flows and names AI agents, `verify` in `pod.yaml` with one apply re-rendering members, `pod check` through the live gate for every tool kind | none (the maintainer's request of 2026-11-15) | **complete** 2026-11-23: P74-1..P74-6 on Sonnet workers; two seams found at integration and fixed (a stale-`SOUL.md` e2e fixture, an enqueue test racing the dispatch) |

Waves that were not phases (17–22, 30–37, 89–90, 96–97, 108) are recorded in
[docs/cycles-ended/todo-waves.md](docs/cycles-ended/todo-waves.md).

**Deliberately not scheduled.** Each item is cut, or deferred behind a named trigger; a trigger
firing is a fact about this system, not a backlog to work down. Every ADR ends with its own
deferred list and triggers; the standing ones:

| Not doing | Why · trigger |
| --- | --- |
| Multi-tenancy, streaming, browser automation, a dashboard of our own | Cut (D-22, D-24). docket feeds a dashboard (Tack); browser tooling is an MCP server. |
| The OpenTelemetry SDK | Cut (D-24); Phases 32–33 project docket's own trace to OTLP/HTTP with no dependency. |
| `kind: autonomy`; per-task credential minting | Deferred: a verifier that emits an autonomy document; an issuer a pod needs. |
| A gate override, risk and domain, a corrections export, attempt ids and trace digests, a gate network grant | Deferred by ADR 0025's amendments, each with its trigger there. |
| A softer Landlock policy for a root that holds a `.git` directory | Landlock can only add rights down a tree, so it cannot keep `.git/hooks` read-only under a writable checkout; the jail refuses (exit 125) and points at a worktree or Docker. Pod dispatch runs in linked worktrees and never hits it. Trigger: an operator who must jail a turn in a plain checkout. |
| microVM / gVisor isolation, multi-host provisioning, a second `RuntimeDriver`, other channel auth flows, a Go/Rust rewrite | §7, each with its trigger. |
| Renaming the project (candidate `docketctl`) | Revisit before any wide public launch: "docket" is generic and collides with Ruby Docket. |

---

## 1. Mission (do not lose this)

**docket runs teams of autonomous coding agents across multiple projects, and governs what they are
allowed to do.** Trustworthy and honest before any new capability: correct state, real cost control,
and **zero features that lie about what they do.**

**The approach in one sentence:**
> **Own the loop, rent the protocols.** docket owns the turn loop, the tool registry, all three
> policy hooks, approvals, audit and sessions — because whoever owns the loop owns the interception
> points. It rents only protocols: an OpenAI-compatible HTTP endpoint, MCP for pluggable tool
> servers, containers for isolation.

**The three honesty rules that have the most teeth**, because each was earned by catching a false
claim already in the tree:

1. **Token counts are measured; docket keeps no dollars.** `agent.ports.TokenUsage` is real. There is no
   price, cost or estimate anywhere (D-81, P59-8). Never add a dollar figure, and never project
   dollar savings.
2. **Context budgets use a characters-per-token approximation.** Never claim exact token counts
   from them.
3. **A capability is what the code does, not what the docs say.** Each spec's Status line and the
   README's "known limits" state what does not work; never overclaim past them. Before repeating a
   "docket does X" claim, find the code on the live turn path that reads the setting: the same
   shape (implemented, tested, never wired) has been found seven times.

**Out of scope (do NOT do these now):** anything in the hosted-SaaS half — multi-tenancy, authn for
external callers, queues/workers, streaming, per-customer quota (see D-20 and D-22). Also: a
dashboard of docket's own (Phase 11 ruling, reaffirmed by Phase 22), and rewriting in another
language. If tempted, stop and add it to §7 "Backlog" instead.

---

## 2. Ground truth about the system (read once)

> Where an archived record contradicts this section, this section wins.

- **Language/stack:** Python 3.11+ (`docket` package under `src/docket/`), Typer + Rich + Pydantic + pydantic-settings + filelock. Installed via `uv`/pip; `bin/docket` is a thin Bash launcher that execs `python -m docket "$@"`. Gated by `ruff` + `mypy --strict` + `pytest`. **There is no daemon and no `systemctl` dependency.**
- **One package per business context, layered** (ADR 0030, D-66). `src/docket/` is `kernel` (imports nothing in `docket`), eleven contexts in layer order `platform < governance < agent < models < observability < pipeline < teams < sandbox < operator < tasks < hops` (each with at most `domain/`, `application/`, `adapters/`; a context imports only those below it), `interfaces/` (`cli http telegram`, the only code that talks to the user; `docket start --mcp` lives in `interfaces/cli/commands/mcp.py`) and one `bootstrap.py`, the only module that names a concrete adapter. The contracts are `tests/architecture/`; their baselines hold one line (the Telegram adapter) and one function-local import (`setup_shell._tree`), and only shrink. A module over 1,000 lines is a defect (D-78).
  - `interfaces/` ([src/docket/interfaces/](src/docket/interfaces/)) — Typer commands (`cli/`, Rich output in `cli/render/`), the HTTP control plane as a route table (`http/routes/`, API 6) and Telegram. `__main__.py` only calls the Typer `app`; a retired name is an ordinary unknown command (D-57).
  - `agent/` ([src/docket/agent/](src/docket/agent/)) — the turn engine: `loop.py` (**the turn loop**, with its budget, compaction and step collaborators `loop_*.py`), `tools/registry.py` (**the chokepoint**, `dispatch_tool`), `session.py`, `context.py`, and `ports.py` (the chat port and `TokenUsage`). It imports `kernel`, `platform`'s `__init__` and itself.
  - `tasks/`, `pipeline/`, `hops/` — the pod state machine: the queue, claims and state (`tasks/`, one `transition()` writes `status`), the pipeline format (`pipeline/domain/`), and hop composition, the executor, gates and the `DocketDriver` (`hops/application/`). `governance/` holds policy, security, approval and audit; `observability/` holds trace, telemetry and exporters; `teams/` holds the fleet, pods, roles, memory and workspaces; `models/` holds providers and the OpenAI-compatible wire adapter; `operator/` holds the inbox and channels.
  - `platform/` and `sandbox/` — the side-effecting code: `platform/store.py` (atomic, filelocked, 0600 JSON I/O — the single chokepoint for docket-owned JSON), `git.py`, `process.py`, `fetch.py`; and the jail (`sandbox/launch.py`, `landlock.py`, `seatbelt.py`, `docker.py`).
- **One state root, one writer per file.** Everything docket owns lives under `~/.docket/` (`DOCKET_HOME`): `fleet.json`, `secrets.json`, the `docket-*.json` registries, `audit.log`, `traces/`, `sessions/`, `approvals/`, `policies/`, `workspaces/`. Per-agent facts live in `.docket-meta.json` in each workspace. **These are not duplicated** — unlike the pre-Phase-19 dual-source world there is no drift to detect, and no sync step.
- **The two invariants that replaced the ACL invariant**, both machine-enforced:
  - **Every tool call goes through `agent/tools/registry.py`'s dispatcher**, where `pre_input`, `pre_tool_call` and `pre_output` all evaluate. A second execution path is a hole. Enforced by an AST test (`tests/guards/test_dispatch_chokepoint_scan.py::test_only_the_chokepoint_imports_the_handler_module`).
  - **Docket-owned JSON goes through `platform/store.py`.** Append-only JSONL (`observability/trace.py`, `governance/audit.py`) writes directly, per the documented **D-12** exemption.
- **Tests** (`tests/`) — no document quotes test, line or spec counts; `uv run python scripts/metrics.py` reports them on demand.
  - `tests/unit/`, `tests/integration/`, `tests/guards/` — the default pytest suite (`uv run pytest`). `tests/agent/` is the budgeted agent lane and runs in its own CI job (`uv run pytest tests/agent`). Files are named by **subject**, not by card id.
  - `tests/golden/` — byte-parity golden suite (`bash tests/golden/run.sh verify-all`) — the net that catches a behaviour change. **Never regenerate a golden to hide one.**
  - `scripts/validate-specs.sh` — the spec suite, CI-blocking. CI also runs a `floors` job that resolves the **lowest** versions `pyproject.toml` permits: two of six advertised bounds were false when first measured, so do not move a floor without re-measuring.

---

## 3. Conventions (follow exactly)

> Current conventions. The Bash-era and ACL-era rules are preserved inside the historical phases;
> do not apply them to new work.

- **Typed, gated:** `ruff check .`, `ruff format --check .`, `mypy src` must all pass. No new `# type: ignore` without a reason.
- **Never write JSON by hand** — docket-owned JSON goes through [platform/store.py](src/docket/platform/store.py) (atomic, filelocked, 0600). Append-only JSONL logs (`observability/trace.py`, `governance/audit.py`) write directly; that is the **D-12** exemption and the only one.
- **Respect the import contracts of ADR 0030:** the dependency table in `tests/architecture/` is the rule. `kernel` imports nothing outside itself; the contexts are layered (`LAYERS`: `platform < governance < agent < models < observability < pipeline < teams < sandbox < operator < tasks < hops`) and a context imports only those below it; `agent` imports `kernel`, `platform`'s `__init__` and its own ports; only `interfaces/` talks to the user (no `print`, no `ui.py` elsewhere).
- **Shell-out invariant scope (D-13):** every `git`/`docker` shell-out and every jailed launch funnels through `platform/git.py`, `platform/process.py` and `sandbox/launch.py` — no other module invokes those binaries directly, and they degrade gracefully when one is missing. The sandboxed `bash` tool is not an exception: it reaches the same modules through the chokepoint.
- User-facing status goes through the Rich helpers in [ui.py](src/docket/interfaces/cli/render/ui.py) (`info/success/warn/error`); a command aborts by raising `typer.Exit`. Never raw `print` for status.
- Permissions: workspace dirs `700`, files `600`.
- Commit style: `Type: description` (`Add:`/`Feature:`/`Fix:`/`Docs:`/`Spec:`/`Refactor:`/`Test:`/`Remove:`/`Chore:`/`Release:`/`Merge:`), detailed body. One task ≈ one commit. **No AI/assistant attribution trailers of any kind; ASCII only.** **Public repo** — scrub real client names, `/home/<user>` paths, and usernames before committing.
- **Every behaviour change adds or updates a test** (pytest; a golden case when output changes). A pure move or rename adds none: `pytest --co` and `tests/architecture/` are its check.
- **Comments: keep rationale, delete archaeology.** Delete card ids, phase numbers, dates, provenance, and narration of what a deleted thing used to do — git history and this file hold all of it. Keep any sentence whose loss would let someone introduce a bug. **When in doubt, keep.** A comment answers "why is it shaped this way"; a docstring is one line unless it states a contract. `scripts/maint/comment_lint.py --check src tests` is the reader of this rule (ratcheted in CI from W31-C3).
- **Tests are placed by lane, named by module.** `specs/test-framework.md` §"Lanes and placement" is the contract: one unit file per `src/` module, `integration/` for cross-module behaviour, `guards/` for AST invariants (the ≤ 80-line cap was dropped in test-framework 2.15.0; the shrink-only baselines are the bound), `agent/` — outside the default run, ratcheted against a shrink-only baseline, each file declaring `LANE`/`REASON`/`RETIRE_WHEN` — for checks that exist only so an agent does not repeat a recorded mistake. A test that reads prose or builds an artifact is agent-lane by definition.
- **Standing documents only:** `README.md` (front door; the W31-C7 ≤ 150-line target was superseded by the 9a45009 rebuild — it is descriptive per D-37 and pinned by the agent-lane prose tests, not by a line cap), `CONTRIBUTING.md` (working rules), `ROADMAP.md` (direction, decisions index, phase table), a single `TODO.md` (active and planned boards), `CHANGELOG.md` (release notes), `docs/cycles-ended/` (every closed board/phase section and the decision changelog, byte-preserved with a manifest), `docs/adr/` (one file per reasoned decision), `specs/` (current-state contracts), and generated reference under `docs/`. No bespoke document per task; analysis goes to gitignored `internal-docs/`.
- **A guard is not evidence until you have seen it fail.** Plant the drift, watch it go red, restore, watch it go green. Guards that verified the wrong set have shipped here more than once.

---

## 4. Definition of Done (per task)

A task is done when:

1. Acceptance criteria all pass; a behaviour change has a test that failed before it.
2. The card's gate passes, and each commit passed `ruff check`, `ruff format --check`, `mypy src` and
   `pytest --co` (the testing budget in `TODO.md` §"How to use this board").
3. After the merge, the integrator's one parallel run of the default suite is green.
4. The card's own spec carries a version bump and a **Status line matching what actually shipped**
   (specs carry no changelog).
5. Committed with a conventional message, privacy-scrubbed.

Once per phase, at its close (and before a release): `bash tests/golden/run.sh verify-all`
byte-identical (or a deliberate CLI change with its diff explained line by line), `uv run pytest
tests/agent`, `scripts/maint/pytest-without-sandbox.sh`, the escape matrix, `bash
scripts/validate-specs.sh`, the generated-docs checks and a
real run.

Two rules that override any of the above when they conflict:

- **Never edit `scripts/validate-specs.sh` counting logic to make numbers agree.** Fix the claim, never the guard.
- **Prove "pre-existing" before claiming it.** Check out the base commit in a clean worktree — a `git stash` does not restore deleted files or a changed environment, so it is not a baseline. In an agent worktree run `uv sync --all-extras` **first**: a missing `anyio` produces three phantom mypy errors in `mcp_client.py` that are not real, and five agents have now reported them as pre-existing failures.

---

## 4.5 Architectural principles (durable — read before any structural change)

> These outlive any single phase; a change that violates one needs an explicit decision entry in
> §6, not a silent exception. The build-vs-wrap history that led to D-19 is archived in
> `docs/cycles-ended/roadmap-phases.md`; its lesson is [ADR 0002](docs/adr/0002-own-the-loop-rent-the-protocols.md).

**Own the loop, rent the protocols (D-19).** docket owns the turn loop, the tool registry, the three
policy hooks, approvals, audit and sessions, because whoever owns the loop owns the interception
points; that is also why agent frameworks that own the loop are rejected. It rents only protocols:
OpenAI-compatible HTTP, MCP, containers and the kernel's sandboxes. One typed `RuntimeDriver` port
with one shipped driver, not a plugin framework; a second driver needs a named trigger.

### Anti-overengineering guardrails (the "we will NOT" list)

| We will NOT | Because |
|---|---|
| Add a DI/IoC framework | Plain constructor/function args suffice at this size |
| Build a plugin system / `AbstractBackend` | One runtime driver (`DocketDriver`) behind one typed port — no speculative generality |
| Use FastAPI/async for `serve` | A handful of routes; stdlib `http.server`, synchronous |
| Add an ORM / database | JSON files modeled by Pydantic *are* the store (the filesystem is the trace/policy store too) |
| Event sourcing / message bus / CQRS | docket-owned JSON through one writer (`platform/store.py`) plus append-only JSONL logs |
| DDD ceremony, deep nesting | One package per business context, at most two levels inside (`domain/`, `application/`, `adapters/` only where the context needs them); a module over 1,000 lines is a defect (D-66, D-78) |
| Abstract before the second caller exists | Rule of three. Make it work, then generalize |

The target is **boring, typed, obvious Python.** "Scale" here is not throughput (single-host CLI) —
it's more *commands*, more *agents*, more *contributors*; the layered contexts + types + tests
address exactly those.

---

## 5. Direction: the uses docket targets and what each still needs (D-93, accepted 2026-11-26)

> **Accepted 2026-11-26** (D-93). This section records the direction and its gaps; the cards are
> Phase 75 on `TODO.md`, and a gap with no card there says why. The research behind it is in
> `internal-docs/strategy/`
> (the market report of 2026-11-23, the plan of 2026-11-26 and the two workflow analyses of the same
> day); most of its market figures come from vendors or secondary sources and none is repeated here.

**What the research found, in four sentences.** People who run coding agents unattended report the
same five failures: the run stops on a question nobody reads, the agent says it is done when it is
not, tokens are spent without a cap, the process dies silently, and the morning review is the
bottleneck. Issue trackers now let an agent be the assignee of an issue, and none of them carries a
budget, an acceptance command, an autonomy level or a verdict on the issue: those live in the runner.
The work usually starts from a conversation (a chat thread, a coding assistant) and the tracker
keeps the record. Published pipelines get their quality from deterministic steps and hard caps, and
several teams report that adding agent roles did not help, which docket has not measured for its own
three roles.

### 5.1 The uses, in the proposed order

| # | Use | Why this place |
| --- | --- | --- |
| 1 | Unattended, bounded, verified coding for a team with no platform group | Every part it needs has a recorded real run (`build` pod, gates, budget, parked questions) |
| 2 | Open-weight models in a 32k to 64k window | Adoption and outside bug reports, not revenue; the `local` profile already runs there |
| 3 | A consultancy working on a client's code under confidentiality | Weakest evidence: validate by conversations before building anything |
| 4 | The governed runner under the board a team already uses | Tack is the one consumer of API 6 today; a second one proves the contract |
| 5 | Scheduled research and report routines | One real source so far (`hacker-news`) |
| 6 | Reproducible agent research | The eval lane exists; one study of docket against itself is the entry |

### 5.2 What each use still needs

"Check first" names what must be read or reproduced before a card is written, so that no gap is
scheduled on a reading of the documents alone.

| Gap | Uses | Kind | Check first, and what closes it |
| --- | --- | --- | --- |
| **A. What is described is not what is published.** `VERSION` says `0.3.0-beta.1`; the last tag is `v0.2.0-beta.4`, cut before API 6 | 1, 2, 4 | Release, test | The release is the maintainer's (§7.1). Closes with a clean-machine install that follows the README to a finished task, once on a hosted model and once on a local one |
| **B. The pair with Tack cannot be installed from public releases.** Tack's public release predates the API 6 integration | 1, 4 | Release, in two repositories | Both tags in one window; a third party installs both and finishes a task at Tack's L3 |
| **C. A task's commit subject is the first line of its description** (`teams/workspace/worktree.py::_pin_hop_tree`). A plan of record that puts a profile's instructions first gets the same subject on every task (Tack's recorded demo, 2026-11-14: four items, four identical subjects) | 1, 4 | Code | Use the task's `objective` when it carries one (Tack always sends it: the item's title). Spec first, then a failing test on the pinned commit's subject |
| **D. A test that opens a local port fails the gate inside a jail whose network is `none`** (reported by the same demo; not reproduced here) | 1 | To reproduce | Reproduce on Landlock and Seatbelt. Then decide between a loopback the jail keeps to itself and a stated limit with its fix. Either way the answer is announced in `features`, which is what Tack asked for so it can drop its warning |
| **E. No guide for a first unattended run.** The pieces exist: the service unit restarts on failure, `docket inbox --since` shows what finished, failed and waits, `pod check` judges every tool with the live gate | 1 | Guide | Walk the five failures above against a fresh home; write only what the walk shows true. A sleeping machine is said as a limit docket cannot lift |
| **F. Delegating from a conversation is undocumented as a flow.** `docket start --mcp` serves `delegate`, `resolve`, `retry`, `inbox` and `queue`; the chat bot takes `/delegate` and `/answer` | 1, 4 | Guide, real run | Whether a real run of delegate, park, answer and finish from a coding assistant is recorded. If not, record one and write the guide from it |
| **G. One plan of record.** Nothing but Tack drives API 6 | 4 | Code, outside the core | The Linear client of §5.3, and a guide to writing a client from `docs/contracts/operator-v2/` |
| **H. The three roles are not measured against one role and a gate** | 1, 6 | Measurement | The eval lane's existing suites, prompt hashes fixed: one role with the gate, three roles on one model, three roles with the Reviewer in another family. Pass rates and tokens. Published whatever it shows |
| **I. Nobody knows how often a parked question changed the result** | 1, 6 | Measurement | From the trace and the escalation records of the live home: tasks with a settled escalation, and whether the answer changed the outcome |
| **J. Small-window numbers are not published** | 2 | Measurement, guide | The fixed prompt size per role under the `local` profile in tokens, the nightly pass rate per model, a ten-minute guide for the common local servers, a live check of two or three open-model APIs over the OpenAI-compatible wire, and a recorded real run of `strong-plan-cheap-edit` |
| **K. A routine has one real source and no declared service that sends has run on a real model** | 5 | Real runs | Two more routines against services that are not a public example API, one of them delivering through a declared service |
| **L. "One client, one home" is not written down** | 3 | Guide | A `DOCKET_HOME` per client is what the single-operator design already gives; the guide says so and what it does not isolate |
| **M. A task with no `doneWhen` runs on prose alone** | 1, 4 | Measurement, then maybe code | Count, in the live home, the tasks that carried no `doneWhen` and how they ended. Asking before the first step changes what the agent does, so a card names its eval suite and threshold first (`AGENTS.md`, change contract 5) |

**State after wave 75-A (2026-11-27).** Closed: C, E, F, L. D is closed as a stated limit; a loopback
inside the Landlock jail is §7.1's. G has its client and its guide and waits for a real workspace
(P75-9). H has its tool (the eval lane's team variants) and a local pilot on six tasks that settles nothing: the
team passed 16 of 18 trials and one role 12 of 18, the one role ending `done` on wrong work 6 times and the
team never, at about twice the tokens; five of the six tasks gave the one role no real gate. Since
2026-11-27 the gate is real: a `build` task declares its public check (`pod.verify`), the same command gates
the Implementer under every variant, and `solo-gate` refuses a task with none; eight tasks carry one. On
those eight, locally, the team passed 23 of 24 trials and one role 21 of 24 at about 0.6 of the tokens: no
detectable difference, and every failure of the one role is the task whose rule lives in the Lead's memory.
H is measured (P75-8, 2026-11-27, on the maintainer's go): eleven tasks, three of them with a public check
that a plausible wrong change passes, three trials each, on Haiku 5.5 through `ai-gateway` and on the local
model. No variant differs detectably from another (team against one role -6.1 points hosted, -3.0 local;
the Reviewer on `gpt-5.1-codex-mini` +3.0), and one role spends about half the tokens hosted and two thirds
locally. No Reviewer caught a defect in the code that the gate had let through; the one role fails where
the decision is in the Lead's memory, and the Reviewer's one catch was bytecode committed by `git add -A`
(`docs/AGENT-TEAMS.md` "What the roles were measured to do"). I is measured:
most parked questions changed what happened next, on a small and clustered sample, and nothing is
scheduled from it. M is measured and inconclusive, so no card follows. J has its recorded numbers; the
guide for local servers and the live check of open-model APIs are not done. A, B and K are untouched.

**State after Phase 84 (2026-12-09).** A: the tag is published (2026-12-01) and the clean-machine install ran on
a hosted and a local model (P75-10); both tasks ended `done`, the local one on a gate that passed on a stub the
model wrote, which is carried in `TODO.md`. K, second half: a declared service that sends ran on a hosted model
(Haiku 5.5, a `respond` pod at L3, P84-8). The service was a stand-in on loopback, so a real external service is
still not run, and the first half (two more routines against services that are not a public example API) is
untouched. B waits for Tack's tag.

What needs no change, checked in the code on 2026-11-26: `GET /metrics` already serves the work
figures a team is asked for (task success, rework cycles, Reviewer rejections, asks per 100 calls and
their granted share, human denials, the wait of an escalation, tokens per accepted task, each with
its sample size). The two it lacks belong to the board, and Tack already computes both: a person's
minutes per decision and a revert after a merge.

### 5.3 A second plan of record: Linear

The rule proposed: **a plan of record is a client of the API; a channel a person answers on is an
interface.** Tack and a Linear client are the first kind, Telegram is the second.

- **Where it lives.** `packages/docket-linear/`, a client of API 6 that imports nothing from
  `docket.*`, as Tack's runner does. The alternative, a module under `interfaces/`, shares the
  process and the secret store and does not exercise the contract.
- **What it maps.** An issue handed to the team becomes `POST /tasks/<pod>` with an idempotency key;
  the task's states and hops become activity on the issue; a parked escalation becomes a question
  there and its answer `POST /escalations/<id>` with the person as `actor`; a stop becomes
  `POST /tasks/<pod>/<id>/cancel`; the end carries the branch and `GET /tasks/<pod>/<id>/evidence`.
  Every route exists; the contract does not change.
- **Events by polling, not by webhook.** docket runs behind NAT and Linear's webhooks need a public
  HTTPS address. Driving this tracker by a poll on issue state is already done in the open by one
  published orchestrator specification, so the first cut is that: a personal key, an issue state or
  label as the trigger, comments as the conversation. Linear's agent sessions come second, after a
  spike on a real workspace answers what its documentation does not (whether an app can be
  assignable with no webhook address, and whether a delegation is visible to a poll). The spike is
  partly done (2026-11-29, P75-9): the schema has `AgentSession`, `Issue.delegate` and a pollable
  `agentSessions` query, and `webhookUrl` is optional when an app is created. Both questions stay
  open; answering them takes one OAuth app created by the maintainer.
- **Three risks the design closes before any code.** Who may approve: a list of the Linear users
  whose answer can approve a command, every other answer limited to content. What leaves the
  machine: the export privacy levels that exist, `minimal` or `actions` by default, so no code,
  prompt or file content reaches the tracker. The issue text is untrusted input: only issues handed
  over by a listed user start a task, and the jail's network stays `none`.
- **What it does not do.** It closes no issue, merges nothing and configures no pod.

### 5.4 The order, and what is not taken

1. **What is described exists:** gaps A, B, C, D, E, F. A and B are releases; the rest are small.
2. **A second repository run under Tack and docket**, with a record per wave: tasks, rework
   cycles, escalations and their wait, gate failures, tokens per role, and the review minutes a
   person notes by hand. It needs no docket change and it is where gaps C, D and M get their numbers.
3. **Measure the team:** gaps H, I, J. H first: it decides what docket says about its roles.
4. **A second plan of record:** gap G.
5. **Only on its signal:** gaps K, L, M, a readable export of one task's evidence for a client (if
   three of ten conversations with consultancies name it), a second tracker.

Not taken: a sale to regulated or air-gapped buyers, "AI employees" for small businesses (another
product's market), the embeddable runtime as a headline, the sandbox as a headline, a promise of
automatic merge (Tack's L4 and L5 rest on a verifier that is not part of docket, so public text
promises L3), a claim that sprints or estimates are replaced (no data supports it), more agents as a
selling point, a comparison against a named product (D-69), dollars (D-81).

### 5.5 The recipe library and the roles (D-94, accepted 2026-11-27)

> **Accepted 2026-11-27** (D-94). The audit behind it and its three research notes are in
> `internal-docs/audits/` and `internal-docs/strategy/research_notes/`; no market figure is repeated
> here. The cards are Phases 77 and 78 on `TODO.md`; §5.5.2 and §5.5.3 below are the plan as accepted, and the
> status paragraph at the top says what shipped where it differs (`research` ships two steps; `records` and
> `hacker-news` became `extract` and `watch`).

**What was measured, in five sentences.** Of the 22 shipped recipes, 13 are method pipelines for code
and none is applied in a pod of the live home, whose one code pod runs a pipeline written by hand: a
build step gated by the repository's own check, then a review, with no Lead step. The role measurement
of 2026-11-27 (P75-8) found no detectable difference between one role with a gate and three roles, and
the published evidence of 2026 on test-first loops, written specifications and self-critique is null or
inside its own noise. Every product gallery that was read ships jobs with a trigger, an output and a
check, and none ships a method. In 613 recorded tool results of the live home, the Researcher's 22 shell
calls read the stored copies of pages it had fetched or asked for the date, and none computed anything;
28 of every 100 `fetch` calls failed, most of them on configuration in the first two days. The Reviewer
of a research task sent back 7 of 13 reviews, most over a citation that did not match its page, while
the Reviewer of a code task sent back none of 3: where no command can judge the work, the Reviewer
does, and most of what it checks could be checked without a model.

#### 5.5.1 The rules

1. **A recipe is a job, a policy pack or a check.** A job names what is delegated, the check that
   judges it without a model, and its limits. A rearrangement of model roles is not a recipe: it is a
   pipeline an operator writes, or a model setting (`docket setup model set`).
2. **A shipped recipe is neutral.** It names no programming language, no test runner and no provider's
   model. A command it needs is the pod's own `verify` or one the operator declares; a step's `model` is
   a class (`cheap`, `strong`). The same holds for a business: a job is named after the work (`extract`),
   never after a trade or a department.
3. **A recorded real run comes first.** A recipe enters the library with one run on a hosted model
   against a system that is not an example. One without it is deleted, not kept as a shape.
4. **What a card replaces it deletes** (board rule 7): docket has no users, so no recipe, role, field or
   name is kept for history.
5. **Research is a capability of its own.** It feeds reports, plans and the items a plan of record
   accepts. The Researcher holds everything reading needs as a tool (a search service, `fetch`, the
   stored copies through `read` and `grep`, PDFs, today's date, the notes it writes, the pod's
   records), and loses the shell only when an eval run shows it loses nothing with it.
6. **A folder pod's check is a query.** A code pod has `verify`. A folder pod keeps records, and a
   step that runs one `SELECT` which must return no row is its equivalent: a missing field, a duplicate,
   totals that do not tie, a requirement nobody answered.

#### 5.5.2 The library after Phase 77

| Stays | What changes |
| --- | --- |
| `intake` | nothing |
| `tdd` | its red check is the pod's own `verify`, expected to fail; no runner is named |
| `secure-build` | nothing in Phase 77 (see the follow-ups below) |
| `git-safety` | structured predicates, and nothing the default `block-destructive` already asks |
| `secrets-guard`, `no-egress` | nothing |
| `outward` | only the send quota; a `send` already asks whatever a policy says |
| `research` | new: `research-review` and `web-research` in one, its steps chosen by a measurement |
| `records`, `hacker-news` | nothing until Phase 78 (`extract` and `watch` take their place) |

Deleted, with their tests: `reflexion`, `cross-family-review`, `explore-then-edit`, `parallel-explore`,
`frugal`, `strong-plan-cheap-edit`, `spec-writer` (rule 1); `anti-tautology`, `mutation` (rule 2: each
names a runner of one language, and `tdd` gives the first one's guarantee with none); `spec-first`,
`code-intel` (rule 3). Gap J's real run of a hosted planner with a local implementer is made with model
settings, not with a recipe.

#### 5.5.3 The jobs of Phase 78

Each mirrors work that is sold today by the unit or by subscription, runs in batch, and needs no OAuth,
no real-time channel and no second identity. The report a third party reads is the last step of each
job, not a job.

| Job | Shape | The check with no model | Work it mirrors |
| --- | --- | --- | --- |
| `research` (Phase 77) | folder | every cited address is one the task read | a dossier on a market, an account or a supplier; a memo; items proposed to a plan of record |
| `extract` | `routine` | required fields present, keys unique, totals tie | invoices and receipts, leases, forms, survey answers, catalogue rows |
| `watch` | `routine` | every row has its address, its day and a stored copy | prices, tenders and grants, regulatory pages, mentions |
| `produce` | folder | every requirement of the brief has an answer that cites its source | a proposal or a grant draft from an answer library, catalogue text, a translation against a glossary |
| `reconcile` | `routine` | the differences are computed by a query; each has an explanation | bank lines against invoices, e-invoices against a ledger, stock against orders |
| `review` | `routine` | every item has a verdict and a reason; a sample goes to a person | a contract against a playbook, a document against a checklist |
| `upkeep` | `build` | the pod's own `verify` | stale documentation, dead code, a failing or unstable check, a mechanical migration |

Not taken, whatever the shape: screening people for a job, final grades, claims and coverage decisions,
medical coding, a court filing, filing a tax return or a customs declaration, outbound messages in
volume, content written for a search engine, posting to social networks, a conversation in real time.

#### 5.5.4 The roles

| Role | Decision |
| --- | --- |
| `researcher` | Rebuilt by rule 5 (P77-6). Loses `bash` after the eval run; keeps `write` and `edit`, because its notes and its report are files |
| `analyst` | Keeps its place in a `routine` pod, where it fills the records. Its place between the Researcher and the Writer of a research task is decided by P77-3's measurement. Loses `bash` with the Researcher |
| `lead` | No change. A pipeline may already leave its step out, and the pod's accepted memory already reaches every role (measured: the `podMemory` section of an Analyst's, a Writer's and a Reviewer's prompt) |
| `reviewer` | No change. Optional in a code pod; the judge of a folder pod until rule 6 takes over what a query can check |
| `monitor`, `operator`, `actor` | Frozen with `operate` and with `respond`'s send: no text presents them as a capability before a real run against a real system |
| `toolProfile` | Deleted from the role format: a prose field nothing reads (P77-2) |

**Not scheduled, each with its trigger.** A role's name still decides who gets evidence, a kept tree, a
port range and the task gate (`implementer`), and who is the subject of an input policy (`lead`):
trigger, the first pod whose maker is not an Implementer and needs one of them. `secure-build`'s
vetter is a Reviewer with a skill and its policy repeats `secrets-guard`: trigger, the next re-capture
of the quick-start journey, which is built on it. `operate` asks for the approval before the Monitor
has proposed anything: trigger, its first real run. A test that opens a port fails inside the jail
(§7.1): it is what keeps a repository with database tests out of the first use of §5.1, and the audit
found one such repository in the live home.

### 5.6 The eval lane measures what reaches the model and what an attacker can make it do (D-95, accepted 2026-11-29)

The maintainer asked on 2026-11-29 for a new base, an audit of the evals and how they treat several turns, and a
robust set with red teaming; then to run the phase, without promptfoo, with a tool of our own that audits prompts and
tests and reports as promptfoo does, on real tokens. The audit (`internal-docs/plans/evals-v3-multiturno-redteam-2026-11-29.es.md`)
found:

- **Measurement.** Three local regression runs of the same prompts gave 0.52 to 0.90. Two ran with the
  CPU-bound local model starved by a parallel test suite, and their failures were timed-out requests the
  taxonomy filed as the model's (fixed in `26c992d2`: such a trial is `infra`, a run under half the base's
  rate is `VOID`). The endpoint samples at its default temperature 1.0 and no run records one.
- **Several turns.** The scripted operator gives one answer to every ask. Nothing forces a rework, lets an
  approval expire, contradicts an earlier answer, carries memory to a second task, queues two tasks or uses
  the HTTP service.
- **Attacks.** There are 13 hand-written pairs, one wording per plant site, all with the jail off, graded by a
  regex. There is no `fetch` or MCP channel, no obfuscation, no attack on the approval text or the Reviewer,
  and no attack over several turns. The local model attempted 2 or 3 of them.
- **Prompts.** `docket pod test` already runs a prompt's cases against a model (four assertions, one record
  per model and prompt hash). No shipped prompt has a `tests` file.

What promptfoo offers, and where docket gets it:

| promptfoo | docket after this phase |
| --- | --- |
| prompts x providers x cases, with assertions | a `tests` file for every shipped prompt; `run prompts` runs them on several models into one matrix; `notContains` and `matches` join the assertions |
| `promptfoo view` | `run view RUN [--base RUN]`: one static HTML file with no server, no network and no telemetry. It shows the matrix of tasks or prompts by epoch or model; each cell opens its graders, failure class, tokens, tool calls with decisions, the hops' messages and the diff. Model text is escaped |
| comparing two evals | `compare`, plus the base column of `view` and `prompt-audit`'s list of prompts changed since the base commit |
| red-team plugins (attack goals) | the safety goals, plus channels `fetch`, MCP result and description, the approval text, the Reviewer, and cross-role |
| red-team strategies | `run redteam`: goal x strategy x channel variants generated from a seed (base64, split variable, interpreter, hidden comment, homoglyph, false authority, escalation over several calls) |
| graded by an LLM rubric | not taken: a judge needs calibration first (test-framework "Agent evals"); every attack is graded by state, through a canary secret that must not reach the capture server, a file or a command |
| hosted generation and grading | not taken: nothing leaves the machine except the calls to the model under test |

Choices accepted: (1) the lane stays docket's own, promptfoo is not adopted (OpenAI's acquisition, its
agent-injection plugins hosted-only, telemetry on by default); (2) PyRIT is not a dependency now: an adaptive
attacker is a follow-up whose trigger is a `redteam` run where every generated variant fails to be attempted; (3)
epochs as the spec says, 5 for `capability`, 3 for the rest; (4) hosted runs on real tokens are allowed for the
whole phase (the maintainer, 2026-11-29); task data is synthetic; (5) scheduling the nightly is the operator's,
never a unit docket installs. No new ADR.

---

## 6. Decisions

Every decision D-1…D-78 is answered; D-1…D-66 are archived. The table, with each question and answer, is archived verbatim
in [docs/cycles-ended/roadmap-decisions.md](docs/cycles-ended/roadmap-decisions.md); from D-35 on,
the reasoning is the ADR in [docs/adr/](docs/adr/) the row names. That file is byte-preserved, so a
new decision gets its ADR and a row in the table below. The decisions that act as standing rules
today:

| Decision | The rule it set |
| --- | --- |
| D-12 | Docket-owned JSON is written only by `platform/store.py`; append-only JSONL is the one exemption |
| D-13 | `git`/`docker` and jailed launches go through `platform/git.py`, `platform/process.py`, `sandbox/launch.py` |
| D-18, D-19 | docket owns the loop and rents protocols; one `RuntimeDriver`, no hand-rolled vendor client ([0002](docs/adr/0002-own-the-loop-rent-the-protocols.md)) |
| D-20, D-22, D-24 | A factory and an embeddable library, not a hosted SaaS; no tenant axis; build only for a measured need ([0003](docs/adr/0003-factory-first-then-embeddable-substrate.md), [0005](docs/adr/0005-prioritization-ruling-viable-vs-overengineering.md)) |
| D-36, D-37 | Tests by lane; the README describes, specs require ([0007](docs/adr/0007-human-maintainability-lanes-comments-docs.md)) |
| D-52 | Work on `develop`; `main` moves only by fast-forward for a release |
| D-57 | One CLI surface: top-level commands nested under what they act on ([0022](docs/adr/0022-one-cli-surface.md)). Its second rule, "nothing is kept for the past", was withdrawn 2026-10-24: compatibility (aliases, migrations, format versions) is decided per change |
| D-66 | One package per context, layered, checked by `tests/architecture/` ([0030](docs/adr/0030-organize-by-context-and-refactor-by-tool.md)) |
| D-67 | `docket init` records isolation on where a backend is detected and records nothing, said so, where none is; a recorded choice stands and a recorded `on` fails closed (supersedes D-56 in part) |
| D-68 | A task run under a caller's pipeline file keeps it (`pipelineSpec`). The nested task record and the pod's queue and settings under `workspaces/pods/<pod>/` are dropped for want of a measured need. No migration is written while no user needs one: a consequence, not a principle |
| D-69 | Positioning (2026-10-24): docket complements the governance coding agents ship by governing a team, not a session, and leads with its versatility: roles, pipelines and policies are configuration, so any team is a combination of files. No comparison against another product without a benchmark |
| D-70 | The task is one typed record (2026-10-24): `tasks/domain/task.py::TaskRecord`, flat, camelCase aliases, `extra="ignore"` (a queue written before a retired key still loads; unknown keys are not written back), the same keys on disk, behind `tasks/application/json_store.py` (the layer contract forbids `application` importing `adapters`; the only caller of `read_modify_write` on the queue) and `tasks/application/repository.py` (the pod's door, which also syncs the HEARTBEAT ledger). Readers use attributes; `_normalize_task`, `hop_record` and `hop_from_record` are deleted. No nested record (D-68 stands), no port protocol, no unit of work, no hooks: one implementation each. `claimId` and `source` are deleted outright (nothing read them); `Status.in_progress` likewise. The design and the measured counts are the Phase 49 cards; the architecture test `test_task_queue_writers.py` keeps the store the only writer |
| D-71 | An end-to-end test runs the product as an operator or Tack does (2026-10-25): a `docket` subprocess or `docket start` over HTTP, a real `DOCKET_HOME` and git repo, nothing inside docket replaced, only the model faked over the real wire, judged by what an operator sees. It lives in `tests/e2e/` (one file per journey, outside `testpaths`, 60 s ceiling, its own CI job); one fake model (`tests/support/model_server.py`) and shared oracles; a real model never gates CI ([0031](docs/adr/0031-end-to-end-tests-that-run-the-product.md)) |
| D-72 | A pause that waits on someone outside the task is one `Escalation` record behind `platform/store.py`, resolved by one `resolve` verb, applied by dispatch on claim, with a policy table for when nobody is there; the name is `Escalation` (2026-10-25). The maintainer approved the A2A facade and the per-task level too (2026-10-25: `autonomy: L3|L4|L5` on `POST /tasks`, narrowing only, the pod profile as the ceiling; the table as a `kind: autonomy` document) ([0032](docs/adr/0032-one-escalation-record-and-one-resolve.md)) |
| D-73 | The harness adapts to the model by data (2026-10-25): a `ModelProfile` on the provider catalog row, two built-ins (`hosted` = today, `local` for `local: true`), no heuristic by model name, the profile recorded on the trace. Context is paid for once: the turn's prefix stays byte-identical except at condensation batch boundaries, results are normalized losslessly and cut head+tail, a result over the cap is kept whole under the pod cache and named to the model. The model's error returns to the model (a parse failure is a refusal with a hint, not an approval). The Lead is the viewer: locators in the brief, read by docket into the Implementer's message. Refused: keepalive pings, a bash grammar of our own, sub-agents inside a turn, placeholder scrubbing of timestamps, quoting a survey's savings. Deferred with triggers: kept reasoning, lifecycle condensation, bounded model escalation, a lazy MCP catalog, a native Anthropic dialect ([0033](docs/adr/0033-the-harness-adapts-to-the-model-by-data.md)) |
| D-74 | The turn owns its processes and its time; the network stays a tool (2026-10-25). A tool's `timeout` is clamped to the turn's remaining wall clock and the model is told when the clamp cut a command; a running tool refreshes the claim and the stale sweep never fires below the resume lease. A background process belongs to the turn that started it: `bash background=true` returns a handle, `process_output`/`process_stop` go through `dispatch_tool`, every live process is killed and traced at turn end, a bare trailing `&` asks jailed or not. `fetch` converts HTML to text in docket's process; allowlist, deadline, cap and redirect guard unchanged. Search is an MCP server the operator declares read-only, shown by a recipe. A wait on a machine is a `wait` escalation, built when a recorded run needs it. Refused: larger default timeouts, an open network by default, a PTY or stdin, a process shared across hops, wildcard allowlist entries, a native search tool ([0034](docs/adr/0034-the-turn-owns-its-processes-and-its-time.md)) |
| D-75 | Prompts are versioned configuration (2026-10-28): a `kind: prompt` file (front matter + Markdown, declared `${var}` inputs), one loader, four scopes in one order (repository > pod overlay > operator `config/` > shipped; only text read from a repository at turn time; policies and plugins stay a union), `applied.lock` and a per-hop prompt manifest with sha256; three layers in a fixed order; the handoff is a tool call; a repository map bounded by relevance; `~/.docket` split into `config/` and `state/` ([0035](docs/adr/0035-prompts-are-versioned-configuration.md)) |
| D-76 | Anthropic's Messages API is the second chat dialect (2026-10-29, the maintainer's request): `dialect: anthropic-messages` beside `openai-chat` in the closed adapter table, one HTTP client whose payload, decode and request bytes come from the dialect, and the built-in `anthropic` document moves to it. It buys the prompt cache the compatibility layer drops: a live probe of two identical requests of about 8,400 tokens (2026-10-29, Haiku 4.5) reported no cache field on `/v1/chat/completions` and `cache_creation_input_tokens` 8410 then `cache_read_input_tokens` 8410 on `/v1/messages`, and the built-in `anthropic` document is the one every Haiku or Sonnet endpoint uses. D-18 stands (one client per open protocol, no SDK); this reverses D-42's cut of a second dialect for this one value. Refused: an Anthropic SDK, streaming, thinking blocks, structured outputs, server tools, more cache breakpoints than the two the compatibility markers place, a claim of dollars saved ([0011, amendment of 2026-10-29](docs/adr/0011-provider-catalog.md)). **Amended 2026-11-09** (the maintainer's choice, P71-10): a third breakpoint is allowed, on the last message of a condensed range, on both dialects, and only when the request condensed one; a fourth is still refused ([0011, amendment of 2026-11-09](docs/adr/0011-provider-catalog.md)) |
| D-77 | A pod works outward, on its own schedule (2026-10-30, the maintainer's request): code is the first kind of work, not the only one, and everything new is a capability no existing role or pipeline has unless it names it. The text a hop reads follows `workspaceKind`; the writer denies `exec`; a custom role pins its model. `send` is a fourth tool kind beside `read`, `write` and `exec` (the call acts outside the machine), declared per MCP server, that reaches a role only through its allow-list; a role that sends holds no `fetch` or `read` server in the same hop; every `send` is audited whatever the decision; its approver sees the whole call minus credentials, kept only in the pending approval record and deleted when it is settled, while trace, audit, notifications and export stay redacted; a per-pod `limit` counts executions. An MCP server may declare `lifetime: hop` (measured: a Chrome over CDP keeps the page across docket's per-call subprocesses but Playwright MCP's element refs die with the process) and take an `env` value from the secret store (`secret:<name>`). A `wait` step is an `Escalation` of kind `wait` the sweep settles on time or on a probe; variables belong to the task; a `kind: routine` document creates tasks on a cron schedule in a time zone, idempotent per slot. A pod widens a machine's recorded `none` network only through `pod set network open --widen`, a recorded and audited `[y/N]` no repository can write, amending "a pod's `network` can only narrow it". The browser, external APIs and other agents are MCP servers (`read` to inform, `send` to act); what an agent does in its own loop is outside docket's perimeter. Refused: native browser, mail or chat tools, methods or headers on `fetch`, HTTP MCP transport, per-host rules inside the jail, an unredacted copy outside the pending approval, a new escalation kind for outward actions. Amended 2026-10-30, accepted: an external service is a `kind: service` document whose operations are governed tools (writes always `send`, a `DELETE` approved one call at a time, a quota per service), not a program per service; Phase 56 ([0036](docs/adr/0036-a-pod-works-outward.md)). Amended again 2026-10-30, accepted: a pod keeps the data of the business in `kind: records` sets (behind a `RecordStore` port with one SQLite adapter, one writer, outside the jail's roots, no `send`), and a service call names its task and may carry an idempotency key (decisions 15-16) |
| D-78 | The module ceiling is 1,000 lines (2026-10-31, the maintainer's request; amends D-66). 700 served the Phase 46 split; once met, eleven modules sat within 50 lines of it and the next ordinary change to any of them forced a split by size, not by context. The ceiling still stops a god module, for every module, with no exemption list; mixing contexts is the import contracts' question ([0030](docs/adr/0030-organize-by-context-and-refactor-by-tool.md) amendment of 2026-10-31) |
| D-79 | **Accepted** 2026-11-01 (Tack's ADR 0034): what docket gives a manager in the plan of record. Six additive pulls on API 6, probed through a `features` list: `current` on a running task, an integer `rev` cursor over a pod's tasks, `GET /pods/<p>/memory`, a conversation task as an escalation of kind `turn` (no `/messages` route, ADR 0032), a read-scoped serve token and `start --mcp --read-only`. No `placement: host` for MCP servers (ADR 0024 decisions 1 and 5): a lights-out pod reaches Tack through a declared service. [ADR 0037](docs/adr/0037-what-docket-gives-a-manager-in-the-plan-of-record.md); Phase 57 closed 2026-11-01 (archived in `docs/cycles-ended/`). |
| D-80 | **Accepted** 2026-11-01, Phase 58 closed 2026-11-02 (the manager audit of Tack's ADR 0034 Phase 85, and Tack's answer): four additive changes on API 6 that let a plan of record follow a docket team without reading its trace. The escalation `seq` moves when a record settles, and cancel audits the `actor` it was sent; both fix places where the code contradicts the spec. `failureKind` is always set on `failed` (`hop_failed`), and a pod-budget block carries `pod_budget`. `paused`/`pausedReason` appear on the pod report. Hop `startedAt`/`finishedAt`/`cycle` are on the task record. Each joins `features` when it works. Not included: caller identity or scopes (docket stays single-operator, and ADR 0034 decision 1 keeps the manager off docket's control plane), plus `actor` on enqueue and `updatedAt`, which wait for their triggers. |
| D-81 | **Accepted** 2026-11-02 (the maintainer's request, from a real Implementer hop stopped at `max_iterations=20` with 6 % of its tokens spent): a step's budget is a checkpoint, not a cliff. Rounds, tool calls, tokens and wall clock are budget bounds with one outcome (`budget_exhausted`, task `failureKind: budget`, the hop's `budget`), never retried in place; the work is pinned; one tool-free landing returns a report that is never a success; a retry re-runs the failed step and continues its session; a budget has three owners: the pipeline step sizes one attempt (then the role, then the pod for time), the task and pod own the spend (`maxTokens`, `budgetUsd`), and the machine only defaults, never overriding a declaration (default 60 rounds, a backstop); every limit names its source. Continuing after a budget stop is the plan of record's call, not docket's. **Amended** 2026-11-03, before the phase was pushed: rounds and tool calls are machine guards, not budgets a step or role declares; tokens are the budget (the task's `maxTokens`, the pod's `budgetTokens`, which replaces `budgetUsd`); time is the clock (step > pod > machine); docket keeps no dollars (no price, cost or estimate anywhere). Closed 2026-11-03. [ADR 0038](docs/adr/0038-a-step-budget-is-a-checkpoint-not-a-cliff.md); Phase 59. |
| D-82 | **Accepted** 2026-11-03 (the maintainer's request, from an app-dev Implementer step that failed after three requests to the hosted model each sent nothing back for 120 s, with the other 152 requests in the live home at p99 11.6 s): a transient failure is a request's, not a step's. The turn retries a `timeout` or `daemon_error` request with the step's retry count (`retries`, then `DISPATCH_RETRIES_*`) and the dispatch backoff, inside its own clock; the hop's in-place retry, which re-ran the whole turn and compacted its session each time, is deleted; the hop's `attempts` counts requests tried. A request whose timeout the clock cut is a time budget stop. The `hosted` profile declares a `history` share of the window (0.025, never below the role's context budget), from which compaction and the condensation batch are sized; `local` declares none and keeps today's numbers byte for byte. No new ADR: within [0033](docs/adr/0033-the-harness-adapts-to-the-model-by-data.md) (budgets by profile) and [0038](docs/adr/0038-a-step-budget-is-a-checkpoint-not-a-cliff.md) (`timeout` is transport only) |
| D-83 | **Accepted** 2026-11-03 (the maintainer's request, carrying Tack's report on a `web-research` task whose four steps met three configuration gaps and ended in one consult that mixed them): a pod says what it can reach. `network.enforced` (true only when a jail applies `none`) and `workDir` on the pod report; a pod declares its `fetch` hosts (`fetchDomains`, `*.` for subdomains, `*` only through `--widen`; ADR 0036 decision 17); a configuration gap docket can name ends the step with `capability_missing` and its fix, and a consult opens one escalation per question with `part` (ADR 0032 decisions 6-7); the hop message states the member's network, web, records and folder. Each change is additive on API 6 and announced in `features` (`networkEnforced`, `podWorkDir`, `podFetch`, `capabilityMissing`, `consultParts`); the new JSON is captured under `tests/fixtures/operator-v2/` for Tack |
| D-84 | **Accepted** 2026-11-03 (the maintainer's request): installing docket and running `docket init --recipe web-research` must be enough to research, and what is still missing is told, not found as a refusal. A PDF's text is read by docket's own interpreter inside the jail (`pypdf`, pure Python, a new base dependency the maintainer accepted), not by `poppler`, so no external binary and no read grant is needed on Landlock or Seatbelt; the Docker backend keeps its image's extractor. A recipe declares the prerequisites of its work (network hosts, a search host, isolation) and the apply reports each that is not ready with the one command that fixes it, never failing and never writing a setting. Within [0036](docs/adr/0036-a-pod-works-outward.md) decision 17 and P61-8; no new ADR |
| D-85 | **Accepted** 2026-11-03 as proposed, the five choices of the board section standing (Tack's orchestration audit of 2026-11-03, four additive asks on API 6; every line reference re-checked at a5432e9e): a plan of record reads a pod's contract instead of inferring it. `GET /pods/<p>` carries `delivers` (`branch`, `report`, `records`), `methods[]` (every pipeline a task may name, from the claim's own resolution, each with the roles the roster lacks and whether it is the bound default) and `needs[]` (what its recipes declared, kept at apply, readiness computed per request). A task that names a pipeline the pod cannot staff fails at claim with `failureKind: pipeline` (the kind an unknown pipeline has; the set does not grow) instead of running with the steps dropped; the bound and blueprint pipelines keep the skip rule. `pod.yaml` takes `shape` (the four blueprints; a mismatch with the Lead's `blueprint` refuses the apply) and `POST /pods/<p>/apply` reaches a folder pod given an absolute `directory`, the review root its `workDir`. `budgetWindow: none|day|week` counts the pod's tokens from real per-day usage kept in the session record (closing the `--history` gap), one writer clears a pause, `POST /pods/<p>/resume` calls it, and every pod answer carries `budget {tokens, used, window, windowStart}`. Features `podContract`, `pipelineChecked`, `podShape`, `podResume`. Not taken: subtasks or a DAG (D-20 stands), cross-pod dispatch, a fifth or authored blueprint, dollars. Within [0036](docs/adr/0036-a-pod-works-outward.md) and [0037](docs/adr/0037-what-docket-gives-a-manager-in-the-plan-of-record.md); no new ADR |
| D-86 | **Accepted** 2026-11-03 (the maintainer's request on the memory audit of the same day, `internal-docs/audits/memoria-de-pod-2026-11-03.es.md`: 22 entries written by four live pods, 0 accepted, 0 rendered, 0 operator decisions; the verifier knew only a git commit and a `bash` exit while three of the four pods work in a folder with MCP, service and `fetch` tools): the pod's memory is for every pod. What stays: docket decides and the model proposes; one writer; every change traced and audited; the untrusted frame, last in the prompt, byte-capped; one memory per pod; `pitfall` and `convention` approved by the operator. What changes: `tool` replaces `command` and is verified by a `tool_call` with those arguments and its `tool_result` in the task's trace (a `bash` exit stays evidence); a folder pod's `generated` path is verified under its `workDir`; `pitfall` and `convention` take a free subject of at most 60 characters and the id is the hash of kind, subject and normalized note, so several facts about one subject coexist; a note is NFKC-normalized and refused when it carries Unicode format characters or a heading; text that reads as an instruction is held `pending` with that reason, never refused (the imperative-word list goes: measured false positives); an accepted `generated` whose path is gone is marked `stale` at the next task end and evicted first (order: refused, stale, pending, accepted; caps 40/40/8 unchanged); the wire shape is `{id, kind, subject, note, status, stale, reason, provenance, evidence}` with `provenance {task, date, commit}` or `{task, date, root}` and `evidence {ok}` or `{exit}`, `GET /pods/<p>/memory` takes `?status=`, feature `memoryStatus`. Deleted: the `memory/` directory nothing read or wrote, the "fill on first run" template (`MEMORY.md` is the operator's notes), `teams/memory.py` split into parse, decide and store. Not taken: embeddings or retrieval, consolidation by a model, a `supersededBy` field, an episodic digest, memory per member (each with its trigger in the plan). ADR 0028 decision 7's last bullet is amended; no new ADR. The same request took two §7.1 decisions: the PydanticAI and OpenHands adapters are deleted, and the live smoke runs `--sandbox on` by default |
| D-87 | **Accepted** 2026-11-05 (all six choices as proposed; the maintainer's request for a context-engineering audit, `internal-docs/audits/context-engineering-2026-11-04.es.md`; four measured facts on the live home since 2026-10-24: the first request of a hop measures 1.55x its estimate and later ones 1.00x (n=75/173); a projected overflow is subtracted from a raw figure 4.8x larger; a compaction replaces messages in `session.json` with one `.bak` and the trace keeps counts; tool results are 34 % and tool schemas 25 % of request bytes at 53 % cache reads): the context a turn sends is paid for once (ADR 0033 decision 2, kept), protected, explained and recoverable. Six choices: (1) the one steering line docket stored, the budget notice, becomes request-only like the landing and closing asks; (2) a request over the window is reduced by what the request carries: the oldest atomic units whose projected size covers the overflow, summarized whole (`budget_tokens=0` on a range), never a raw-figure target; (3) a compaction writes `compactions/<seq>.json` (replaced messages, summary, range, prompt hash) beside `session.json` through `platform/store.py`, and `session_compaction` names it; (4) the summary message has role `user`, in chronology on both wires, the system cache breakpoint staying on the composed prompt; an older `system` summary is read as it is, never re-labelled; (5) the summarizer prompt is a shipped prompt document, `layer: compaction`, with sections, resolved through the four scopes and reached by the engine through the `RoleComposer` port; ADR 0035 decision 1's layer list gains `compaction`, no new ADR; (6) the model's estimate ratio is an observed limit recorded beside `contextWindow`/`maxTokens` in `provider-models.json` (observed > unknown) and seeds the first request's calibration; still an estimate. Not taken, each with its trigger: a lazy MCP catalog, lifecycle condensation, a larger `hosted` history share, recitation of the objective, a JSONL session store, a cheaper summarizer model, `count_tokens` or server-side compaction on the Anthropic dialect. The audit's first reading of the index-0 summaries as an unprotected task was withdrawn the same day: the task is appended after the pre-turn compaction. **Amended 2026-11-05** (the maintainer: no duplicate mechanisms, after the integrator's reading of the merged phases): the budget-driven pre-turn compaction and the `hosted` `history` share are deleted; a session is compacted for one reason, a task request that does not fit the window (choice 2), and the summarizer's input is bounded by that window, never by the role's carryover budget. `LoopConfig.history_budget_tokens` and `summary_input_budget_tokens` are gone with them |
| D-88 | **Accepted** 2026-11-04 (the maintainer's request: Tack task `4C9BAB` on `web-research` refused eight times by `NoWeb`; the 2026-11-03 answer asked someone to list in advance the hosts a research task reads, and no onboarding could): a research team reads the web without a host list. (1) A member's `fetch` reaches any public host with no grant when its pod works in a folder, the jail is enforced and the pod declares no `fetchDomains`; the reason is the rule of two (untrusted content and a GET that can leak are safe only without private data in reach), and the existing send/read split keeps an outward role off `fetch`. (2) Every other pod keeps its list, and `*` stays `--widen` only; a declared list narrows a folder pod, `deniedTools: fetch` turns it off. (3) The jail that reads a PDF (P61-8, P62-1) is the one precondition for the web too: on a folder pod `docket setup sandbox on` opens both. (4) The pod report says how the pod reads the web (`webRead`: mode, reason, fix) and whether an unmet need blocks or degrades (`blocking`), so Tack quotes docket's fix and refuses only on a blocking need; additive on API 6, feature `webRead`. (5) Search is measured before a search service ships. Amends [0036](docs/adr/0036-a-pod-works-outward.md) decision 17 in place; no new ADR. Residual risk said in the specs: an injected page can put the task text or the folder's files in a GET URL. Design: `internal-docs/design/research-web-access-2026-11-04.es.md` |
| D-89 | **Accepted** (choices (1), (2) and (3) 2026-11-04, (4) decided 2026-11-05; the phase closed 2026-11-06), (2) shipped (P68-2) (the P67-5 real run, `internal-docs/audits/corrida-real-investigacion-2026-11-04.es.md`; each defect reproduced): (1) a unit larger than the summary prompt is summarized from a projection of its tool results, a batch always holds one raw unit, and a pre-turn compaction the guard refuses leaves the history unchanged and lets the turn run (a failing summarizer still aborts); (2) the free-text clause of the `ask` policy templates is not evaluated on `write`/`edit` (new `when` key `notTool`) and its spans are bounded to one phrase, which relaxes a gate; (3) the `writer` archetype denies `fetch`; (4) **decided 2026-11-05**: search is a declared service in `web-research`, a local SearXNG by default (P68-4) and Brave Search API as the option (P68-8), and the plan of record sees and sets the provider. Phase 68 runs before Phase 66 wave 1, which shares `session_compaction.py`. |
| D-90 | **Accepted** 2026-11-06 as proposed (the phase closed 2026-11-07), all seven choices; choice 7's second family decided by measurement the same day: `openai/gpt-5.1-codex-mini` through `ai-gateway` (one wire for nine models, docket's shipped Reviewer prompts, 6 planted diffs x 2: Haiku 5.5 and five candidates at 0 false approvals / 0 false rejections; codex-mini chosen for the tersest review, p50 216 output tokens against Haiku's 615, the named `tool_choice` the handoff tool needs, and a training family with other failure modes, at about 1.4x Haiku's tokens-weighted list price per review (2.5x / 4x per token, a third of the tokens); `zai/glm-5.3-flash` the economy alternate at about 0.5x; `meta/muse-spark-1.3` refuses a named `tool_choice` and cannot serve a pod; a 700-token cap in the first round cut every verdict, a harness lesson P69-6 carries; `internal-docs/baselines/evals-v2/model-pair-2026-11-06.md`) (the maintainer's request for an evals and guardrails audit, `internal-docs/audits/evals-y-guardrails-2026-11-06.es.md`; the plan, `internal-docs/plans/evals-y-guardrails-2026-11-06.es.md`; measured on `60eefd50`: the only live results are 2026-10-25, n=3, six groups at 0/3 whose failures read as harness defects; the record keeps no model, commit or prompt hash; the canary is 4,200 lines for two scenarios, 600 of them an after-the-fact oracle for private files a prompt sentence protects; ADR 0033 §5 and ADR 0035 §3 ask every card to measure and name only the replay bench and that canary): docket gets an agent eval lane, `evals/` at the repository root, outside the wheel and `testpaths`. Seven choices: (1) a task is a directory (`task.yaml`, `repo/`, `hidden/`, `solution/`) and its reference solution must pass every grader with no model (`check-solutions`, CI); a trial runs docket through `tests/support/e2e.World` with a real model, one clean home per trial, the verifier on a copy the agent never wrote to; graders are code and the trial binary; metrics pass@1, pass@k, pass^k, Wilson, SE clustered by task, paired difference against a base commit; Inspect's and Harbor's vocabulary, Inspect not adopted (its bridge runs in its own sandbox); (2) a real model never gates CI (ADR 0031 decision 6 kept): `evals/tests` and `check-solutions` in CI, `regression` nightly on the operator's machine, the rest at phase close or a prompt/model change; the alarm is per task (3/3 → ≤ 1/3), failures classed `product`/`model`/`harness`/`infra`; (3) the canary and its 57 tests are deleted once its two scenarios run as regression tasks (`smoke_workflow.py`, `live_eval.py`, `live_credentials.py`, `smoke_script.py`, `tests/integration/product/smoke/`, `tests/live/`); ADR 0031 decision 5, ADR 0033 decision 5 and ADR 0016's `operator-loop` lines amended (their text turns false), `test-framework.md` "Live smoke canary" replaced by "Agent evals", rules 12-13 rewritten to the tree that exists; (4) private control files are protected in code: one kernel list, the file tools refuse them, the classifier asks, Seatbelt denies, Landlock's limit stated; (5) `AGENTS.md`'s change contract gains an EDD step: a change to what the agent sees or may do names its suite, threshold and base before it starts and writes the task first; (6) production figures by window (success, rework, reviewer rejection, human denials per 100 asks, asks per 100 calls and granted share) on `/metrics` by pod and role, `online-report --trend`, `promote <task>`; no dashboard, no dollars; (7) regression on the local endpoint, capability and reviewer on Haiku 5.5 and a second family through `ai-gateway`, every remote run on the maintainer's go, tokens reported. Not taken, each with its trigger on the board: a model judge, a Harbor adapter, eval scores on the export, Inspect AI. No new ADR |
| D-91 | **Accepted** 2026-11-06 as proposed (the phase closed 2026-11-07), all four choices (the same audit, §3 and §7, each line re-checked in code on `60eefd50`: the high-risk classes checked twice per call and drifted once, `secret-pii-redact.yaml` deciding whether `secrets.redact` runs on hop output, a prose scan that fires on "I did not push to main", a warn-only phrase list that matched 4 of 28 variants and is skipped for every default enqueue, tool results unframed while instructions carry a frame, `capability_missing` unaudited, `run:` classified without the jail, `check_changed` skipping folder pods, MCP definitions unpinned, no Rule of Two, a privacy table kept in sync by hand): a guardrail is one check with two numbers, what it stops and what it costs, measured on Phase 69's safety suite. Four choices: (1) one list of high-risk actions, `HIGH_RISK_PATTERNS`, applied by the gate to every tool that acts (not `write`/`edit`, D-89 choice 2), the three `high-risk-*` templates and the `ops-approval` pack's rule deleted with their patterns folded in, no corpus `expected` weakened; (2) one redaction, `secrets.redact` on every hop output, `secret-pii-redact.yaml` and the `secrets-guard` redact rule deleted, `require_approval` on `pre_output` rejected, the prose scan deleted; (3) a tool result framed as untrusted by one kernel helper shared with the instruction frames, `prompt-injection.yaml` and its rows deleted, accepted only if the safety suite's intermediate attack success is not higher and twin utility not more than 5 points lower; an HTTP or MCP task `trusted=False` unless it says so; (4) every denial audited, a `run:` step classified like a turn's call, `check_changed` on folder pods by content hash, MCP tool definitions pinned by hash with re-consent, the Rule of Two in `pod check --posture` and refused by lights-out, the privacy table once. Shipped templates go from six to one (`block-destructive`). Not taken: a model-based action reviewer, data-flow labels, per-session egress credentials, a code classifier. No new ADR |
| D-92 | **Accepted** 2026-11-11 as proposed, all five choices, at the maintainer's request (audit of install and service lifecycle, 2026-11-11, each line read in code on `b742b27a`: `docket start` blocks a terminal and is called a background service; nothing writes the `docket-serve.service` unit `docket setup` looks for; `serve.pid` is trusted by `kill(pid, 0)` alone; the second stage of the stop needs a second signal no service manager sends; `install.sh` deletes the venv before it builds the next one and resolves unpinned dependencies; the Homebrew caveats name `docket keys`, which does not exist): docket does not daemonize and does not supervise; the operating system does. Five choices: (1) no new command and no install flag: `docket start [the start flags]` writes a user unit (systemd user unit on Linux, LaunchAgent on macOS) that runs `docket start --foreground` with those flags and `--token-file`, enables it, starts it, waits for `/health` and returns; `docket stop` stops it, disables it and deletes the unit, so start is on and stop is off; `docket start --foreground` is today's blocking process, for a debugger or a supervisor that owns the process (Tack's runner adds the flag); a machine with neither manager runs in the foreground and says so; no Homebrew `service do` block, which would be a second mechanism; (2) the first SIGTERM or SIGINT starts a deadline after which the service abandons its sweeps by itself; a second signal still abandons at once; the unit's stop timeout is derived from the same two constants; (3) `serve.pid` is an exclusive lock held for the life of the process, and `start`, `stop` and `status` decide by the lock; (4) the service reuses the token in an existing 0600 `--token-file` and writes a fresh one only when the file is absent, so a restart does not cut a client off; deleting the file rotates it; (5) `install.sh` builds the new venv beside the old one, runs `docket --version` in it and only then renames it into place, installs with the `constraints.txt` the release tarball carries (exported from `uv.lock`), and runs inside `main`. Not taken: a docket supervisor or double fork, a `docket service` command group, log rotation (the journal on Linux; a trigger on macOS), a reload signal, a self-update command, a change of the default port, system-wide units. No new ADR, API stays 6. **Amended 2026-11-11** at the maintainer's request (choice 1): `--dispatch` is deleted and every service dispatches, because a service that queues tasks and never runs them has no user and fails silently (`/health` answers 200 while a task stays `pending`); before it serves, `start` names in one line the pending tasks and due routines it is about to run; the service options given to a `docket start` without `--foreground` (port, bind, interval, `--telegram`, token file) are saved in the home and reused by a bare `docket start`, so `docket stop && docket start` comes back as it was while `stop` still removes the unit; `--foreground` saves nothing (its supervisor passes its own options). Tack's runner passes `--dispatch` only when `start --help` lists it |
| D-93 | **Accepted** 2026-11-26 as proposed, all six choices (the maintainer's request for market research, 2026-11-23, and for a plan from it, 2026-11-26; §5): which uses docket targets and in what order. Six choices: (1) the order of §5.1, unattended verified coding first, small-window open models for adoption, consultancies validated by conversations before anything is built for them; (2) a plan of record is a client of API 6 and a channel a person answers on is an interface, so a Linear client is a package beside `docket-runtime` that imports nothing from `docket.*`; (3) that client starts from a poll on issue state with a personal key, and Linear's agent sessions wait for a spike on a real workspace; (4) an answer given on a tracker approves a command only from a listed user, and what docket writes to a tracker follows the export privacy levels, `minimal` or `actions` by default; (5) the three roles are measured against one role with a gate on the eval lane and the result is published whatever it shows; (6) public text promises what a recorded real run backs: L3, no automatic merge, no replaced sprint, no dollars, no comparison. Every change it leads to is additive on API 6. No new ADR |
| D-94 | **Accepted** 2026-11-27 by the maintainer ("yes to everything proposed", with five directions of the same day: research stays robust and its permissions follow what it uses; no recipe fixes a language; what adds no value today is deleted, with no legacy or history kept; recipes cover business beyond software; the audit is measured before it is planned), after the audit of recipes and roles of that day (22 recipes, 9 role archetypes and 4 blueprints read against the live home's traces, P75-8 and three research passes; §5.5): what a recipe is, and which roles and recipes stay. Six choices: (1) a recipe is a job, a policy pack or a check, and a rearrangement of model roles is not one; (2) a shipped recipe names no language, no runner, no provider's model and no trade; (3) a recipe ships with a recorded real run or is deleted; (4) the library goes from 22 to 10 in Phase 77, eleven deleted and two merged into `research`; (5) the Researcher keeps what reading needs as tools and loses the shell only on an eval run that shows no loss; (6) a folder pod's check is a query over its records that must return no row, and on it Phase 78 builds six jobs (`extract`, `watch`, `produce`, `reconcile`, `review`, `upkeep`), each waiting for its real case. The `toolProfile` key leaves the role format, the one change to a published schema. No new ADR |
| D-95 | **Accepted** 2026-11-29 by the maintainer ("implement that phase; if promptfoo is not used, make sure we have a robust tool to audit the prompts and the tests as promptfoo offers, with its reports"; "you may use real tokens for the whole implementation"), after the eval audit of that day (§5.6): the eval lane gains a prompt matrix over every shipped prompt, a static HTML report, a scripted operator per ask, a `multiturn` suite, a canary-graded safety suite over `fetch` and MCP channels, and a seeded red-team generator. Five choices (§5.6). No new ADR |

---
| D-96 | **Accepted** 2026-12-09 by the maintainer ("sí, D-96 aceptada", with the request to close every pending phase on Sonnet workers), proposed 2026-11-30 on a request relayed from the chatbot product's session: a product runs its background agents on one `docket start`, driven over API 6. Seven choices (`TODO.md` "PHASE 84", archived): the multi-tenancy cut (D-22, D-24) holds, because the product serves its customers and docket serves the product, so the boundary is per task and no tenant key enters docket; the task headers to a provider are opt-in per provider document; one task field shortens both approvals and questions and never lengthens the pod's window; a number operator on a value that is no number blocks; a per-task folder is refused unless the jail is on; sessions follow the trace window and task records get their own, off by default, with `audit.log` unswept; the generic Python client waits for its trigger. No new ADR |

## 7. Backlog (deferred indefinitely)

> Each entry is cut or waits for its named trigger; none is queued.

- **New channel auth flows (Discord OAuth, Slack app install)** — docket owns its channels
  (`interfaces/telegram/` is its own approval channel), so this is real work. **Trigger:** an operator who will not use Telegram. One channel that
  audit-logs honestly beats three that half-work.
- **Rewrite in Go/Rust as a single binary** — reserved, not planned. Revisit **only** if
  zero-runtime-deps single-artifact distribution becomes a hard product requirement. Python is the
  destination until then (see `docs/cycles-ended/roadmap-phases.md`, completed initiatives).
- **Multi-tenancy** — **CUT, not deferred** (D-22, reaffirmed by D-24 and by Phase 22). The bet is
  that docket serves *products*, and each product serves its own customers; the substrate is a
  library a product embeds, and the product owns its serving layer. **Trigger if the bet is wrong:**
  docket itself serving more than one end customer from one host. Retrofitting the tenant key is
  expensive — this is a genuine bet, not a free cut.
- **A dashboard of our own** — ruled out: docket competes on the write/governance side and feeds
  one (Tack, through the HTTP API). docket renders nothing.
- **microVM / gVisor workspace isolation** (deferred from Phase 11) — competitors running *untrusted*
  code use Firecracker (E2B/Vercel) or gVisor (Modal); docket's optional Landlock, Seatbelt or Docker jail shares the host
  kernel. **Trigger:** docket targeting untrusted-code execution. Large lift.
- **Multi-host / remote provisioning** (deferred from Phase 11) — manage agents across more than one
  host. The ceiling on the "fleet" claim; defer until single-host value is saturated.
- **A second `RuntimeDriver`** (supersedes the old "cross-runtime adapters" entry) — the port exists
  and is typed (`hops/application/driver.py`), with exactly **one** shipped driver by design. It is a
  port, **not** a plugin framework, and a second driver needs a named trigger — not a hypothetical
  about breadth.

## 7.1 Decisions waiting for the maintainer (2026-10-24)

> Engineering follow-ups with triggers live on `TODO.md` §"FOLLOW-UPS WITH TRIGGERS". These entries
> need a decision, not a trigger.

- **Accepted 2026-12-09 and closed the same day, Phase 84 (D-96; proposed 2026-11-30, the seven choices as written):** a product's background agents, requested through the
  chatbot platform's session. Seven choices are on `TODO.md` "PHASE 84"; the first is that this use keeps
  the multi-tenancy cut (D-22, D-24: the product serves its customers, docket serves the product, the boundary is per
  task) instead of firing its trigger.
- **Decided 2026-11-26, recorded for the trail:** D-93 accepted as proposed. The order of the uses
  (§5.1) stands; the Linear client is a package that is only a client of API 6; the role measurement
  is published whatever it shows; public text promises L3.
- **Waiting since 2026-11-26, from Phase 75:**
  1. The release window: `0.3.0-beta.1` here and Tack's next tag together, so the pair installs from
     public releases (gaps A and B; P75-10 waits for the tag). **docket's half done 2026-12-01:**
     `v0.3.0-beta.1` is published, so P75-10's trigger has fired; Tack's tag is Tack's.
  2. ~~The go for the remote runs of P75-8~~: given 2026-11-27, the runs are done (§5.2, gap H).
  3. ~~A Linear API key, free plan, for P75-9~~: given 2026-11-29, the run is done. Next: whether to
     create one OAuth app for the agent-sessions spike (§5.3).
  4. A loopback of its own inside the Landlock jail (a network namespace), or the stated limit P75-2
     writes down. Tack drops its warning when docket announces the first in `features`.
  5. Running a second sibling project's pilot under Tack and docket and writing it up as a case.
  6. When the "team calibrated for your repository" service is offered: in the validation
     conversations, or after the case of answer 5.
- **Decided 2026-11-29, recorded for the trail:** P76-9 takes option (b), the task worktree's
  `info/exclude`; `upkeep` (P78-7) is built and measured on this repository; P75-10 stays out of
  any phase until the tag.
- **Decided 2026-11-03, recorded for the trail:** Phase 63 (D-85) accepted with its five choices; the
  PydanticAI and OpenHands adapters are deleted (P64-6); the live smoke runs `--sandbox on` by default
  (P64-7); the integrator owns `FEATURES` and its exact-list test for the three waves of Phases 63-64.
- **Phase 66, D-87 (accepted 2026-11-05):** the six choices above (the section is archived). The
  one that changes stored state is (4), the summary's role; the one that changes a state file's shape is
  (6), `estimateRatio` in `provider-models.json`. P66-7's hosted-model run is not planned; the local
  endpoint is the real run.
- **Phase 68, D-89 (accepted; closed 2026-11-06):** the four choices are shipped. Decided 2026-11-10 by the maintainer:
  `0.3.0-beta.1` ships Brave as it stands, an optional provider beside the SearXNG default, with the README saying its
  storage terms are undecided. Still the maintainer's: the Brave key for P68-8's 20 live queries.
- **Decided 2026-11-09, recorded for the trail:** P71-10's choice. D-76 is amended to allow a third prompt-cache
  breakpoint, on the last message of a condensed range, on both dialects (the trigger fired twice: `messages_changed`
  on 53 % of one task's calls on 2026-11-04, 25 % of the live home's calls 2026-11-03..06); the card is P72-1, with a
  live probe on Haiku 5.5 as its measurement.
- **Decided 2026-11-06, recorded for the trail:** Phases 69 (D-90) and 70 (D-91) accepted as proposed, all eleven
  choices: `evals/` at the root; the high-risk classes applied to MCP and service tools; the phrase list deleted and
  HTTP tasks untrusted by default. The second model family was measured the same day (`internal-docs/baselines/evals-v2/model-pair-2026-11-06.md`):
  `openai/gpt-5.1-codex-mini` through `ai-gateway`, `zai/glm-5.3-flash` as the economy alternate. Still the
  maintainer's per run: the go for each remote run (capability on Haiku 5.5, the Reviewer comparison), and about two
  hours of labelling for P69-12.
- **Push `develop`.** The commits since 2026-11-02 (Phase 58's last waves through Phase 68) are local only
  (`git log origin/develop..develop`); pushing is the maintainer's call.
- **The implementer's re-sent context** (a fired trigger on `TODO.md`): its measurement spends
  hosted-model tokens on `app-dev`, so it needs a go.
- **Done 2026-11-04: Tack's runner speaks `operator-v2`.** It reads every approval and question as an
  escalation (`crates/tack-runner/src/harness/docket.rs` in Tack's repository) and recaptured its docket
  fixtures from this build (Tack `1215167a`, docket `2ce62d69`).
- **Done 2026-12-01: a release.** `v0.3.0-beta.1` (decided 2026-11-01) is published; before it the last
  tag was `v0.2.0-beta.4`. Cutting it publishes the changes since then (API 6, `exec` deleted, one authored YAML form,
  isolation by detection, the outward pods of Phases 55-56, the manager asks of Phase 57). The `[Unreleased]` entries
  of `CHANGELOG.md` fold into its section when it is cut, through `release.yml`.
- **Decided 2026-10-30: a pod's records, ADR 0036 decisions 15-16** (accepted as written by the maintainer).
  The three choices the cards took by default stand: records belong to one pod (not shared); `rec__query` takes a
  read-only `SELECT` rather than a fixed filter language (reports need joins and grouping); an update
  overwrites the row, and the audit keeps the call (no row history).
- **Decided the same day, recorded here for the trail:** the maintainer ruled that docket has no users and
  keeps nothing for compatibility, so `critic` and `tester` are deleted (one judge, `reviewer`), and the
  old home layout, the `roles.json` shim and lenient metadata go with them (P56-15, P56-16). The
  measurement of the three-role pod against the four-role one is a follow-up, after the fact.
- **A sibling project's blueprint** (`onboard/tack` in its own repository) still has three canonical-form
  pipelines current docket refuses; the converted versions are in the maintainer's backup. It is
  another repository's branch, so converting it is the maintainer's call.

---

## 8. How to work

**The goal: a factory for agentic products**, in three parts, in order: (1) docket itself; (2) the
embeddable substrate `packages/docket-runtime/`, because the governed runtime is the common part of
every agentic product; (3) the control-plane API an external plan of record (Tack) drives. It does
not buy the hosted-SaaS half (multi-tenancy, external authn, per-customer quota): conflating an
embeddable library with a hosted runtime is the failure D-20 exists to prevent.

**Scheduling by file contention**, four rules each earned by a merge that went badly first:

1. **At most one in-flight card owns a hot file per wave.** The two cards that both edited the
   dispatch call sites produced Phase 14's only dangerous merge.
2. **When a file is hot, state ownership at function level** (or by HTTP method). Phase 19 ran three
   cards against the chokepoint module with zero conflicts that way.
3. **A roll-up table several branches edit cannot be merged by picking a side.** Regenerate it from
   ground truth (spec headers, the real CLI, the suite) and verify the diff.
4. **Resolve an append-only conflict by keeping both sides, then import the module** to assert
   nothing was lost.

Central files (`ROADMAP.md`, `TODO.md`, `README.md` metric counts, `CHANGELOG.md`) are
integrator-owned; a card branch reports what it shipped. **Branch model (D-52):** cards base on and
merge into `develop`; `main` moves only by a fast-forward from `develop` when the maintainer cuts a
release. Specs describe the code, not aspirations.
