# Configuring docket: the files it creates and how to use them

This guide maps every file docket writes, on the machine and per project, to what it controls,
how to change it, and what reads it while an agent is running. It answers one question: **how do
I customize my agents, the orchestration between them, what they are allowed to do, and what of
it leaves this machine?**

When a file is written but nothing on a running turn reads it, this guide says so. Several files
look like settings and are not.

> Related: [Agent Teams](AGENT-TEAMS.md) explains the pod model, [Command Reference](commands.md)
> lists every flag, and its [Environment Variables](commands.md#environment-variables) table lists
> every tunable. This guide links to both instead of repeating them.

---

## Contents

1. [What an install creates](#1-what-an-install-creates)
2. [How the files reach a running agent](#2-how-the-files-reach-a-running-agent)
3. [Customizing: recipes by use case](#3-customizing-recipes-by-use-case)
4. [File reference](#4-file-reference)
5. [Sharp edges](#5-sharp-edges)
6. [One home per client](#6-one-home-per-client)

---

## 1. What an install creates

`docket init` in a project directory does two things. The first time it runs on a machine, it
creates the **workstation foundation** (global state, baseline policies). Every
time it runs, it creates one **pod** for the current project. There is no separate setup step.

`docket init` creates the pod even when no model endpoint is ready, and says so in its attention
lines (`x No model endpoint - docket setup provider add <name>`); `docket run` refuses until one is. On a fresh machine, register one first:

```bash
docket setup provider add local http://127.0.0.1:8081/v1 --model qwen \
  --ctx 16384 --max-tokens 4096
docket setup model preset local          # every role now resolves to local/qwen
docket init --pod full              # Lead + Implementer + Reviewer
```

The result, with the moment each file appears. Files are `0600` and directories `0700` unless
noted.

```text
~/.docket/                              DOCKET_HOME: config/ and state/, plus the service's token
├── token                               start        the bearer token of the service `docket start` runs, reused by every restart (delete it to rotate)
├── config/                             what you author; the commands below write some of it for you
│   ├── docket-providers.json           setup provider your kind: provider documents (built-ins ship in the wheel)
│   ├── docket-models.json              init/setup model  role -> model policy
│   ├── policies/*.yaml                 init, setup --fix  the baseline guardrail policy, block-destructive.yaml (JSON also loads)
│   ├── recipes/ skills/ plugins/       you create these: your own recipes, skills and predicate plugins
│   ├── roles/ prompts/ pipelines/ routines/  you create these: operator-scope documents of those kinds
│   ├── docket-mcp-servers.json         setup mcp    external MCP tool servers
│   ├── services.json                   setup service  declared HTTP services: address, auth header, operations (a token is only a `${secret:<name>}` reference)
│   ├── searxng/settings.yml            setup search searxng  settings for the local SearXNG container the pod's `search` service reaches (docket never starts it)
│   ├── docket-exporters.json           setup export your kind: exporter overrides (built-ins ship in the wheel, all off)
│   ├── docket-channels.json            setup notify your kind: channel overrides (built-ins ship in the wheel, only console on)
│   └── pods/<pod>/                     a recipe or `pod update` applied  the pod's own overlay: roles/, prompts/, policies/, plugins/, pipelines/, skills/, services/, records/, routines/, mcp-servers.json, applied.lock
└── state/                              what docket writes while it runs
    ├── fleet.json                      init         agent registry, bindings, the `security` choices (isolation, sandbox backend, network, profile, read-only paths)
    ├── port-allocations.json           first pod    per-pod port range bases
    ├── provider-models.json            setup provider the limits each registered provider's /models published, and each model's estimate ratio
    ├── audit.log                       first change hash-chained record of every mutation (one rotated generation, `audit.log.1`)
    ├── audit.head                      first change the last appended `seq` and hash, which `docket log verify` checks the log's end against
    ├── serve.pid                       start        a lock held by the running service, holding its pid and port; removed when it stops
    ├── service-options.json            start        the options a `docket start` was given (port, bind, interval, telegram, token file), reused by a bare `docket start`; `docket stop` keeps it
    ├── exporters-health.json           first export delivery counters per enabled exporter
    ├── channels-health.json            first notify delivery counters per enabled channel
    ├── notify-state.json               first notify the dedupe snapshot `docket setup notify flush` diffs against
    ├── inbox-cursor.json               inbox        the last `docket inbox` call's cursor (skipped by --peek/--since)
    ├── docket-routines.json            start             the last slot each routine fired, per `<pod>/<routine>`
    ├── quota.json                      a send ran   per pod, one `[epoch, tool]` pair per send of the last day, which a `limit:` policy counts (§3.6)
    ├── prompt-tests.json               pod test     the result of a prompt's tests per model and prompt hash
    ├── reviewed-repos.json             init, pod update, run  the sets of repository commands you approved, per codebase and pod
    ├── docket-telegram-offset.json     start --telegram  the Telegram bot's poll offset
    ├── secrets.json, secrets.meta.json setup provider, setup secret  stored API keys and other named secrets + timestamps
    ├── docket-runs.json                dispatch     one record per dispatch invocation
    ├── docket-conversations.json       setup notify Telegram conversation registry
    ├── sessions/<session-key>/session.json dispatch durable per-session turn history
    ├── sessions/<session-key>/compactions/<seq>.json dispatch the messages one compaction replaced, and its summary
    ├── traces/<pod>/<session>.jsonl    dispatch     observable events per session
    ├── approvals/<id>.json             gated call   pending/granted/denied approvals
    ├── corrections/<pod>.jsonl         a REQUEST-CHANGES verdict or a declined answer  the ledger of what a pod's work was sent back for
    ├── consult-parked/<q-id>.json      consult      a parked question, until dispatch reads it
    ├── escalations/esc-<id>.json       every pause  one record per pending approval, question or gate
    │   ├── _seq.json                   every pause  the counter that orders them (never reset)
    │   └── settled/esc-<id>.json       settling     the same record once resolved, expired or decided
    ├── jail-tmp/, cache/               a jailed call  private temp directories, the `prepare` install cache (`cache/prepare/`) and background-process logs (`cache/processes/<agent>/`)
    └── workspaces/
        ├── projects/<pod>-<role>/      init/pod add one private workspace per pod member
        │   ├── .docket-meta.json       the agent's facts and per-pod settings
        │   ├── SOUL.md                 identity and role instructions
        │   ├── AGENTS.md               red lines (and a startup section, see §2)
        │   ├── TOOLS.md                implementers only: ports, scratch dir, verify gate
        │   ├── HEARTBEAT.md            task ledger
        │   ├── MEMORY.md               durable project facts
        │   ├── WORKFLOW_AUTO.md        startup contract (versioned, regenerated)
        │   ├── TASK_LIST.json          Lead only, after the first `task add`: the pod's queue
        │   └── tasks/<taskId>/         implementers in a git repo: one git worktree per task;
        │                               the Lead of a `taskFolder: own` pod: an empty folder per task
        └── pods/<pod>/
            ├── .scratch/               first pod   the pod's isolated scratch directory
            ├── cache/                  first pod   the pod's own cache; its `artifacts/` holds the whole text of each tool result a turn cut
            ├── workdir/                a respond, operate or routine pod with no location given  the folder the pod works in
            ├── memory.json             a verified task reply  what the pod learned (§2)
            └── records.sqlite          a `records/` document applied  the pod's declared tables, outside every directory a jail is given
```

**Inside your repository**, docket writes almost nothing, but not nothing. `docket pod add` and `init`
create no worktree; each task of a pod whose codebase is a git repository gets one when it is
claimed:

- a branch `docket/<pod>/<taskId>`, created in your repo from its HEAD at that moment;
- an entry under `<repo>/.git/worktrees/`;
- a checkout of that branch at `~/.docket/state/workspaces/projects/<pod>-implementer/tasks/<taskId>/`,
  recorded on the task as `worktree` (`dir`, `branch`, `baseCommit`).

The Implementer edits that worktree, never your checked-out branch. Dispatch never commits: unless
the agent ran `git commit` itself, its changes stay **uncommitted** in the worktree, so you see them with
`git -C ~/.docket/state/workspaces/projects/<pod>-implementer/tasks/<taskId> diff`, then commit on its
branch and merge it like any other. Your verify command's by-products (`__pycache__/`, caches) land
there too. `docket pod delete` removes all task worktrees with the member
and deletes the merged task branches (an unmerged branch is kept, with the removal command printed).
A pod whose Implementer has no codebase, or whose worktree cannot be added, works in place. The Reviewer runs with the codebase root as
its working directory, so a test run can leave caches in your checkout.

To try any of this without touching your real setup, point `HOME` (or `DOCKET_HOME`) at a scratch
directory. Every docket path resolves under it.

---

## 2. How the files reach a running agent

This is the model you need to customize anything. Every live turn, whether a dispatch hop, a
`docket start` sweep or a Telegram `/delegate`, rebuilds the agent's **system prompt from disk**.
Nothing is cached, so an edit takes effect on the next turn with nothing to restart.

The system prompt is, in this order, stable first (two tasks of one member get the same bytes):

1. **`SOUL.md`**, the member's identity, rendered from its role: a built-in or starter role's
   `identity/<role>` prompt from the nearest scope (§3.2), any other role's own instructions.
2. **`INSTRUCTIONS.md`**, your own text. Docket never writes it, so `pod update` and `pod reset`
   leave it alone.
3. **`AGENTS.md`**, the member's method, without its `## Session Startup` section.
4. **A fixed runtime contract** written by docket (not a file). It tells the agent that its
   private workspace files are read-only. It names no directory: the task message names the
   working directory and carries a repository map.
5. **Project instructions**: the repository's `AGENTS.md` by default, or the files
   `projectInstructions` names (§3.12).
6. **The skills index**: the name and description of each skill the pod can see (§3.13).
7. **`MEMORY.md`**, verbatim, only when it holds more than its generated template.
8. **The pod's accepted memory**, last, behind an untrusted frame.

The pod's memory (item 8) is `state/workspaces/pods/<pod>/memory.json`: facts a task's reply
ended with, kept only when docket verified them. Review it with `docket pod memory list`.
`docket pod set memory off` turns this off for the pod: nothing is recorded from a task, item 8 is not
composed and the line in the members' `AGENTS.md` that asks for a `## Memory` section is left out of the
prompt (the exact built-in line; other prose is not scrubbed). Stored entries stay, `docket pod memory`
keeps working on them, and `memory on` brings them back.

The prompt has one budget, resolved per turn from the model being called: half the registered
context window, minus the output reserve and an allowance for tool schemas, and never less than
6,000 tokens. Sizes are estimated at `CONTEXT_BYTES_PER_TOKEN` (default 4) bytes per token, so the
floor is about 24 KB. A 16k local endpoint gets the floor; a 200k hosted model fits every section
in full. `CONTEXT_TOKEN_BUDGET`, when set, replaces the resolved budget.

Nothing is dropped silently. `SOUL.md` is capped at half the budget, middle-truncated with a
visible marker, so it cannot crowd out the sections after it. A section that does not fit is
truncated or omitted with a one-line marker in the prompt naming it. Every composition writes a
`prompt_composed` trace event (`docket task trace`) with the resolved `budgetTokens`, its
`budgetSource` (`env`, `window` or `default`) and each section as full, truncated or omitted.
`docket setup --fix` warns when the static context passes the budget.

**Not sent to the model**, despite what the file names suggest:

| File | What it is for |
|---|---|
| `WORKFLOW_AUTO.md` | The startup contract for an agent reading its workspace by hand. A docket turn uses the runtime contract above instead, so editing it changes nothing a turn sees. |
| `HEARTBEAT.md` | The task ledger. Dispatch rewrites a docket-owned region of the Lead's copy at every claim, hop and finish. |
| `TOOLS.md` | An Implementer's ports, scratch directory and verify gate, for a reader of the workspace. |

### Who decides what: the ownership map

Seven layers make up the orchestration, and each answers exactly one question. When you are unsure
where a change belongs, find the question first. **Scope** is which of the three provenance
levels a resolved value can come from — `built-in` (shipped, unwritable), `global`
(`~/.docket/config/`, every pod), or `pod` (this pod's own `config/pods/<pod>/` directory, nearest-wins above
global) — the same three `docket pod show <member> --json` labels per value.

| Question | Layer | Scope | Lives in | Change it with |
|---|---|---|---|---|
| What needs doing? | **Task** | pod | the Lead's `TASK_LIST.json` | `docket task add` |
| Which team shape does a new pod get? | **Blueprint** | pod (creation-time only) | Lead meta `blueprint` | `docket init --blueprint` |
| Who works a task, in what order, behind which quality gates, with how much rework? | **Pipeline** | global \| pod | the blueprint's built-in default; a YAML file for a custom route, run once or bound as the pod default | `docket pod validate`, `docket pod plan`, `docket run`, `docket pod set pipeline` |
| How does each *kind* of agent behave, and which tools is it structurally denied? | **Role archetype** | built-in \| global \| pod | built-ins + the operator's `config/roles/` + this pod's own `config/pods/<pod>/roles/` files | `docket pod roles [--pod <p>]`, `docket pod add <role>` |
| What does *this* agent know about *this* project? | **Workspace instructions** | pod (per-agent) | `SOUL.md`, `AGENTS.md`, `MEMORY.md`; operator-owned `INSTRUCTIONS.md` (never regenerated); the codebase root's `AGENTS.md` by default, or the files `projectInstructions` names | edit `INSTRUCTIONS.md` directly; `docket pod set projectInstructions CONTRIBUTING.md` |
| What is forbidden or human-gated, across everything? | **Policies + command classifier** | global \| pod | `~/.docket/config/policies/*.yaml|json` + this pod's own `config/pods/<pod>/policies/*.yaml|json` (+ fixed `SAFE_BINS`) | `docket pod policies [--pod <p>]` |
| What budget, timeouts, approval posture, extra allowed commands, tool/MCP-server denials and verify gate bound this pod? | **Pod settings** | pod | the Lead's `.docket-meta.json` (`verify` on its member's) | `docket pod show`, `pod set`, `pod unset` (`budgetTokens`, `budgetWindow`, `maxReworkCycles`, `turnTimeoutS`, `verifyTimeoutS`, `approvalMode`, `approvalExpiryHours`, `inputExpiryHours`, `requireVerify`, `maxConsultationsPerTask`, `consultMode`, `network`, `profile`, `readOnly`, `prepare`, `protects`, `fetchDomains`, `taskFolder`, `memory`, `allowCommands`, `pipeline`, `projectInstructions`, `mcpServers`, `deniedTools`); `pod set verify "<cmd>" --member <id>` |

Authored files resolve through four scopes, nearest first, and the first one that holds a name wins:
the repository's `.docket/` (prompts and skills only, read from the task's base commit, never from
the worktree), the pod's own overlay, the operator's `config/`, then what ships. Roles, pipelines
and MCP servers enter from a repository only through `docket pod update`.

**A pod's own overlay lives at `~/.docket/config/pods/<pod>/`.** It holds the same kinds as the
operator's `config/`, for that pod alone: `roles/` (each role's `<name>.yaml` and its `.md`),
`prompts/<layer>/`, `policies/`, `plugins/`, `pipelines/`, `skills/`, `routines/`, `services/`
(resolved before the operator's `services.json`), `records/` (the set declarations; the rows are
in `records.sqlite`) and `mcp-servers.json`. `applied.lock` records what the last `docket pod
update <dir>` applied, one item per file with its sha256. `docket pod update` writes the overlay;
`docket setup` names a malformed role or policy file in it, with the pod.

Two boundaries worth stating because they are easy to get backwards:

- **The pipeline is the route and its controls, never the instructions.** A step says *who* runs
  and *how the output is judged* (mechanical exit code, verdict marker, human approval). What the
  agent is told comes from its role template and workspace files (§2), plus the task text.
- **Every pod always has a pipeline.** `docket run` runs the blueprint's default with
  no setup. For a *custom* route: `docket pod validate` checks a file, `docket pod plan --pipeline` shows it
  against the real roster without spending tokens, `docket run --pipeline` executes it once by hand, and
  `docket pod set pipeline <file>` **binds it as the pod's default for every trigger**
  (dispatch, the `docket start` sweep, webhooks, MCP). Binding validates and plans the file first,
  stores a docket-owned copy with its hash, and a later hash mismatch refuses dispatch loudly.
  `docket pod plan` prints a `Source:` line naming which route would run.

**The task itself** arrives as the turn's user message, built by dispatch. A non-Lead hop gets two
sections, `## Task` and `## Hop`; the Lead gets its instruction, the task description and the
working-directory line. The [Agent Teams](AGENT-TEAMS.md#what-a-hop-is-sent-and-what-it-returns)
guide lists what each section holds. The instruction is, in order of precedence:

1. the pipeline step's own `instructions`, which may interpolate declared `${variables}` fed by
   `docket run --var key=value`, `docket task add --var` or the webhook body;
2. for the Implementer and Reviewer, the nearest `hop/<role>` prompt document: the repository's
   `.docket/prompts/` at the task's base commit, the pod overlay, `config/prompts/`, then the
   shipped one (§4 has the file format);
3. otherwise the role's `hopInstruction`, declared or generated from its gate, so a verdict role
   always knows its markers.

Workspace files are not re-read into it, and no message carries an absolute path.

**Private means read-only for the agent.** In a docket turn the agent's tools are confined to the
codebase (or its worktree, or the pod's workdir), and the runtime contract forbids touching its
private files. Durability comes from docket instead: session history in `sessions/`, and the
docket-owned region of the Lead's `HEARTBEAT.md`. **You** are the one who edits these files.

---

## 3. Customizing: recipes by use case

Every layer has a working default and one place to change it, so a custom setup is configuration,
never a fork. Find what you want to change, then read its section:

| You want to change… | Layer | How |
| --- | --- | --- |
| A starting point you reuse across repositories | Recipes | your own directory under `~/.docket/config/recipes/<name>/`, used by name like the shipped ones ([3.10](#310-start-from-a-recipe)) |
| The team shape a new pod gets | Blueprint | `docket init --blueprint build\|respond\|operate\|routine` ([3.5](#35-change-the-orchestration-pipelines-and-blueprints)) |
| Who works a task, in what order, behind which gates, with how much rework | Pipeline | a `kind: pipeline` YAML; `docket pod validate/plan`; run once with `docket run --pipeline <file>` or bind it with `docket pod set pipeline <file>` ([3.5](#35-change-the-orchestration-pipelines-and-blueprints)) |
| What an agent is, what it is told, which tools it lacks, which model it uses | Role | a `kind: role` YAML plus its Markdown; `docket pod update`; a step may name its own `model` ([3.4](#34-define-a-custom-role)) |
| Your own words in front of an agent | Instructions | `INSTRUCTIONS.md`, which docket never writes; your repo's `AGENTS.md` is read by default, screened as untrusted; `docket pod set projectInstructions` names other files ([3.2](#32-change-what-an-agent-is-told), [3.12](#312-agentsmd-the-instructions-your-repository-already-keeps)) |
| Reusable instructions an agent pulls on demand | Skills | `skills/<name>/SKILL.md` in `.docket/`, a recipe or `~/.docket/config/skills/`; the prompt lists them, the `skill` tool reads one through the chokepoint, deniable per role ([3.13](#313-skills-instructions-an-agent-pulls-on-demand)) |
| What is forbidden or needs a human, everywhere | Policies | a `kind: policy` YAML (`when`/`then`), live on the next call; `docket pod check`/`validate`; hashed predicate plugins for the rare complex rule ([3.6](#36-govern-what-agents-may-do)) |
| What one pod may run unattended | Pod settings | `docket pod set allowCommands uv,tox` · `approvalMode refuse` · `budgetTokens` · timeouts ([3.3](#33-configure-a-pod-verify-gate-budget-rework-timeouts), [3.8](#38-run-unattended)) |
| Which model each role uses | Model policy | `docket setup model set <role> <provider/model>`; a role file's `model:` picks its class (`cheap` or `strong`), and a pipeline step's `model:` overrides it for one hop ([3.1](#31-choose-which-model-each-agent-runs-on)) |
| What a provider is: URL, dialect, model limits, credential by name | Provider catalog | `docket setup provider add <name> [url]`; `docket setup provider export <name>` prints the `kind: provider` document, and the key is stored by name with `--credential` ([3.1](#31-choose-which-model-each-agent-runs-on)) |

One rule keeps the map honest: a guarantee is a docket-managed registry evaluated by code and
audited when it fires; a file the agent merely reads is advice. A setting is validated when
written and refused loudly when broken.

### 3.1 Choose which model each agent runs on

Three layers, from broad to narrow:

| Goal | Command | File written |
|---|---|---|
| Register an endpoint | `docket setup provider add <file.yaml>` (a `kind: provider` document), or the shortcut `docket setup provider add <name> <base-url> [--model ID] [--ctx N] [--max-tokens N] [--credential KEY] [--no-preset]`. It stores the credential, probes `/models` (an unreachable endpoint registers nothing) and applies the provider's preset to every role unless `--no-preset` | `config/docket-providers.json` → `providers` |
| List every provider | `docket setup provider list` | — (read-only) |
| Show one provider's resolved entry and scope | `docket setup provider show <name> [--json]` | — (read-only) |
| Remove a provider's global document and its stored credential | `docket setup provider remove <name>` | `config/docket-providers.json` → `providers`, `state/secrets.json` |
| Print or write a provider as a document | `docket setup provider export <name> [<file>]` | the given file, or stdout |
| Point every role at one provider | `docket setup model preset <anthropic\|openai\|google\|openrouter\|openrouter-free\|ai-gateway\|local>` | `config/docket-models.json` |
| Change one role's model | `docket setup model set <role> <provider/model>` (or `set default …`) | `config/docket-models.json` → `roles` |
| Store or replace the API key | `docket setup provider add openrouter --credential <key>`, or `docket setup provider rotate <name>` (stored by name, never in a workspace) | `state/secrets.json` |

The model an agent actually calls is the `model` in its own `.docket-meta.json`. Every policy
change (`setup model set`, `preset`, `reset`) re-resolves that field on every agent at once; there
is no per-agent pin. A role file's `model:` names only a class (`cheap` or `strong`), resolved
through the policy; a model id there is refused. A pipeline step's `model:` (a class or a
`<provider/id>`) overrides the model for that one hop.

`--ctx` and `--max-tokens` are optional: a value you give is the model's declared limit, and
one you leave out is what the provider's `/models` publishes (recorded at `provider add` and once
a day by `docket start`), else unknown. They are the limits docket checks requests
against, and `docket setup provider show <name>` prints each with its source (declared, observed
on a date, or unknown). The `local` profile (below) sizes a tool result and a `read` as a share of the
model's context window, so a small-context local server needs no extra setting;
`DOCKET_TOOL_MAX_OUTPUT_CHARS` (default 30000) is a ceiling over every profile, and setting it lower
lowers the limit further.

Credential lookup order, per name in the provider document's `auth.credentials`:
`DOCKET_LLM_API_KEY`, then that name as an environment variable, then the same name in
`secrets.json`. A document never holds a credential value — only names. `DOCKET_LLM_BASE_URL`
overrides every endpoint at once, which is handy for tests. `docket pod show <member>
--json` reports which provider, scope and credential source an agent actually resolved to
(`model-profiles.spec.md`, "Provider catalog").

**Model profiles** are data that adapt the harness to a model, declared on the catalog row:
`profile: hosted` or `profile: local` (a row with `local: true` and no `profile` is `local`, any
other is `hosted`). `local` offers a smaller tool surface with shorter tool descriptions, makes the
closing call name the step's closing tool (`handoff`), and sizes its read and tool-output windows as
a share of the context window. `hosted` changes nothing. `docket status` names the profile each member runs under.

### 3.2 Change what an agent is told

Edit the agent's workspace files directly, under `~/.docket/state/workspaces/projects/<agent-id>/`.

| To change… | Edit | Notes |
|---|---|---|
| Role instructions, scope, tone, house rules | `SOUL.md` | Sent first, middle-truncated past half the budget. The highest-leverage generated file. |
| Your own instructions, which survive every regeneration | `INSTRUCTIONS.md` (create it) | Sent right after `SOUL.md`. Docket never writes it. |
| Durable facts about the product | `MEMORY.md` | Sent only when it holds text beyond its generated header; docket writes only that header. |
| Red lines shared by a role | `AGENTS.md` | Everything except `## Session Startup` is sent. |
| Ports, scratch directory and verify gate of an Implementer | `TOOLS.md` | Generated, and not part of a pod task's prompt (§2). |
| What the repository tells every coding agent | `AGENTS.md` at the codebase root | Read by default when `projectInstructions` is unset, screened as untrusted (§3.12). |

**What overwrites your edits:**

- `docket pod add <role>` writes a *new* member's `SOUL.md`, `AGENTS.md`, `HEARTBEAT.md` and
  (for an Implementer) `TOOLS.md` from its role template. Existing members are not touched.
- `docket pod set verify` regenerates the Implementer's `TOOLS.md`. Put your own
  Implementer notes in `INSTRUCTIONS.md` instead.
- `docket pod reset <member>` resets `HEARTBEAT.md` and rebuilds the member's `SOUL.md`,
  `AGENTS.md` and `TOOLS.md`. It leaves `MEMORY.md` and the pod's `memory.json` alone.
- `docket pod update` with no argument re-renders `SOUL.md`, `AGENTS.md` and `TOOLS.md` of every
  member that no longer matches its role archetype or its identity prompt (`--dry-run` shows the diff).
- `docket setup --fix` re-seeds a missing or stale `WORKFLOW_AUTO.md`. That costs nothing, since the
  file is not sent to the model.

To change the instructions of a role, define a custom role (§3.4); existing members pick it up when
`docket pod update` re-renders them. An edit takes effect on the next turn; to confirm it was
sent, `docket task trace <task>` shows each section of the `prompt_composed` event as full,
truncated or omitted.

### 3.3 Configure a pod: verify gate, budget, rework, timeouts

Pod-wide settings live in the **Lead's** `.docket-meta.json`. The verify command lives on the
member it gates.

| Setting | Key and file | How to set it | Effect |
|---|---|---|---|
| Verify gate | `verifyCmd` in the Implementer's meta, or top-level `verify:` in `pod.yaml` (every implementer) | `docket pod set verify "pytest -q" --member <p>-implementer`, or `--verify` on `docket pod add` | Runs after every Implementer hop in its worktree. A non-zero exit **fails** the task (`verification_failed`). |
| Prepare | `prepare` in the Lead's meta, or top-level `prepare:` in `pod.yaml` | `docket pod set prepare "npm ci"` (`none` = off) | Runs once in each new task worktree before the first hop; unset, the lockfile at the worktree root picks the command (`npm ci`, `uv sync --frozen`, ...). A task's own `prepare` wins. `node_modules` is cached per codebase and lockfile. A failure fails the task (`prepare`) with no hop. A `respond`, `operate` or `routine` pod has no task worktree: it derives no command, refuses one in `pod.yaml` or `pod set`, and fails a task that asks for one. |
| Budget cap (counted tokens) | `budgetTokens` in the Lead's meta | `docket pod set budgetTokens 500000` (`pod unset budgetTokens` removes it); `docket pod set budgetWindow day\|week` counts only the tokens spent since 00:00 UTC today or on the latest Monday (`none`, the default, counts them all) | Checked before each hop against the pod's counted tokens (input minus cache reads, plus output). Over the cap, the task is blocked and the Lead paused until `docket run --resume`. Absent means no pod cap, and no blueprint sets one. |
| Rework cycles | `maxReworkCycles` in the Lead's meta | `docket pod set maxReworkCycles 2` | How many times a Reviewer `REQUEST-CHANGES` sends work back (default `1`, `0` = none). Refused (exit 2) while a pipeline is bound, in a `pod.yaml` that binds one, and a pipeline cannot be bound while it is set (`pod unset maxReworkCycles` first): the pipeline carries its own bound, `on: {REQUEST-CHANGES: {goto: build, max: 2}}`. `docket pod show` then reports it with source `pipeline`. |
| Hop timeout | `turnTimeoutS` in the Lead's meta | `docket pod set turnTimeoutS 900` | The pod-wide wall clock of one hop (default: `AGENT_LOOP_WALL_CLOCK_TIMEOUT_S`, 300 s). A step's `timeout` wins over it; `--timeout` on `docket run` takes its place for one run. `docket start` has no override of its own. |
| Verify timeout | `verifyTimeoutS` in the Lead's meta | `docket pod set verifyTimeoutS 300` | The clock of `verify:` gates and the `verifyCmd`, with the same fallback. |
| Retries | environment only | `DISPATCH_RETRIES_DEFAULT`, `DISPATCH_RETRIES_<ROLE>`, `DISPATCH_RETRY_BACKOFF_S` | Timeouts, transport errors and HTTP 408, 409, 425, 429, 500, 502, 503, 504 and 529 only; any other 4xx is a real rejection. A failed verify or a bad verdict is never retried. |
| Pod roster | members' workspaces | `docket pod add <role> [--count N]` / `docket pod remove <id>` | Dispatch only runs the roles the pod has. |

#### Budgets

Three questions have three owners. Each resolved limit says where it came from (`source`: `task`,
`step`, `pod` or `default`), and a stop names the key that raises it; the hop's `budget` record
carries the same key in its `raise` field.

| Question | Owner | Declared by | Raised by |
|---|---|---|---|
| Budget: how much may a task spend | the spender | the task's `maxTokens` (`docket task add --max-tokens`); the pod's `budgetTokens` (counted tokens across tasks) | `maxTokens`, else `AGENT_LOOP_TOKEN_BUDGET`, 100,000 |
| Clock: how long may a hop take | the work | the step's `timeout`, then the pod's `turnTimeoutS` | `timeout`, `turnTimeoutS`, else `AGENT_LOOP_WALL_CLOCK_TIMEOUT_S`, 300 |
| Guards: has a loop run away | the machine | nobody: no step, role or task declares them | `AGENT_LOOP_MAX_ITERATIONS`, 200 rounds; `AGENT_LOOP_MAX_TOOL_CALLS`, 400 calls |

Rounds and tool calls are guards, not budgets: far above any measured hop, so tokens and time stop
a costly hop first. A pipeline step or a role that carries `maxIterations` or `maxToolCalls`
is refused, naming the key. A long step says so with its `timeout`:

```yaml
# .docket/pod.yaml
kind: pod
name: myapp
settings: {turnTimeoutS: 600}
```

```yaml
# .docket/pipelines/long-build.yaml
kind: pipeline
name: long-build
steps:
  - build: implementer
    timeout: 1200
  - review: reviewer
```

`docket pod set <key> <value>` validates before writing and is audited as
`pod.config`; `docket pod unset <key>` restores the default. A hand-edited value that fails validation is
not ignored: `pod show` and `docket run` both refuse, naming the key. Confirm with
`docket pod plan`, which prints each agent step's clock with its source (`step`, `pod` or
`default`), the guards (`rounds`, `toolCalls`) and the pod's `budgetTokens` or `none`.

```json
{
  "role": "lead",
  "budgetTokens": 500000,
  "maxReworkCycles": 2,
  "turnTimeoutS": 900,
  "verifyTimeoutS": 300
}
```

(These are the relevant keys only. Keep the rest of the file as docket wrote it.)

### 3.4 Define a custom role

Roles are data. A role archetype carries its `SOUL.md`/`AGENTS.md` templates, the model class it
resolves to, the tools it is denied, its gate contract and its context budget. The three built-ins (`lead`,
`implementer`, `reviewer`) and the starter library (`researcher`, `analyst`, `writer`, `operator`,
`monitor`, `actor`) cannot be edited, only shadowed by name. See all of them with `docket pod roles`, and
dump one as a starting point with `docket pod roles reviewer`.

```yaml
# security-reviewer.yaml
kind: role
name: security-reviewer
description: read-only security pass over the implementer's change
model: strong                        # cheap | strong -> resolved through docket-models.json
cannot: [write, edit, bash]          # tools the role never holds (`tools: [...]` is the allow-list form)
verdict: [APPROVE, REQUEST-CHANGES]  # or verify: true | approval: true | nothing
instructions: security-reviewer.md   # default: <name>.md next to this file
```

This short form is the only one a role file is written in: a file that carries a key of the
stored form (`modelClass`, `deniedTools`, `gateContract`, `soulTemplate`, `agentsTemplate`) is
refused, naming the key to write instead. `cannot` also takes `send` (tools that act outside the
machine) and `record` (tools that change the pod's record rows). The instructions file,
`security-reviewer.md`, holds the `SOUL.md` template, then the `AGENTS.md` template after a
`## AGENTS` line:

```markdown
# SOUL.md — ${project} · ${role}

You are the **${role}** of the **${project}** pod (agent id `${memberId}`).
Codebase: ${codebaseOrConfigured} (stack: ${stack}).

## Role — Security reviewer
- Review the change for injection, secrets in code, unsafe deserialization and authz gaps.
- You are read-only. Make the last line of your final message exactly `APPROVE` or `REQUEST-CHANGES`.

## AGENTS

# AGENTS.md — ${project} · ${role}

## Red Lines
- Stay within the `${project}` pod. No cross-project access.
```

```bash
docket pod validate security-reviewer.yaml    # checks fields and dry-renders both templates
docket pod update security-reviewer.yaml         # -> the pod's config/pods/<pod>/roles/
docket pod add security-reviewer          # provisions myapp-security-reviewer
```

Template variables: `project`, `role`, `memberId`, `sessionKey`, `objective`, `codebase`,
`codebaseOrConfigured`, `codebaseOrIt`, `stack`, `workDir`, `requiredStartupFile`. An unknown
`${var}` fails `validate`. Check the result with `docket pod roles security-reviewer`, which shows
the role as the registry resolved it.

What is read **when**:

- The instructions file is rendered into `SOUL.md` and `AGENTS.md` when a member is provisioned,
  and again by `docket pod update` (no argument) when the member's files no longer match it.
  The role's `model` class resolves through the model policy (§3.1) on every change to it.
- `cannot`, `tools`, `tokenBudget` (the room for the handoff carried from earlier hops) and the
  gate (`verdict`/`verify`/`approval`) are read **live** on every hop, from the merged registry.
- A custom role's per-hop instruction is its `hopInstruction`, or, when it declares none, one
  generated from its gate. Everything else it must do belongs in its instructions file.
- The `build` blueprint's default pipeline runs only `lead → implementer → reviewer`. A custom role
  joins a dispatch **only through a pipeline file** (§3.5).

### 3.5 Change the orchestration: pipelines and blueprints

**Blueprints** pick a pod's shape at creation: `docket init --blueprint
build|respond|operate|routine`. Only these four exist, and the choice is stored as
`blueprint` in the Lead's meta. Dispatch uses the blueprint's built-in pipeline.

**Pipeline files** declare your own hop order, gates and rework edges. This one runs the custom role
from §3.4, in the short form, the only form a pipeline file is written in (a step written with an
`id:` key is refused, naming the `- <id>: <role>` spelling); it expands to the model
`pipeline-format.spec.md` defines, which is what `plan`/`run` actually execute:

```yaml
# pipeline.yaml
kind: pipeline
name: build-then-security
description: Lead plans, Implementer builds (verify-gated), security reviewer vets with rework
steps:
  - plan: lead
  - build: implementer
    timeout: 900
    verify: true                        # -> gate: {type: mechanical} (member's own verifyCmd)
  - vet: security-reviewer
    verdict: [APPROVE, REQUEST-CHANGES] # first marker passes; the rest can trigger `on:`
    on: {REQUEST-CHANGES: {goto: build, max: 2}}
```

```bash
docket pod validate pipeline.yaml              # structure only, no pod needed
docket pod plan --pipeline pipeline.yaml       # resolves against the real roster, runs nothing
docket run --pipeline pipeline.yaml            # executes once; same budget/gates/traces/runs as dispatch
docket pod set pipeline pipeline.yaml          # binds it as the pod's default for every trigger
docket pod plan                                # Source: names the route that would run
```

Short form (unknown keys are rejected at every level; `pipeline-format.spec.md`, "Short form",
"Outcome routing", "Conditional steps and command steps" define the full mapping; a step id
cannot be one of the sugar keys' names):

- **Top level:** `kind: pipeline`, `name` (required), `description`, `variables`, `steps`.
- **Each step:** one `<id>: <role-or-agent>` key, plus optional `timeout`, `retries`,
  `instructions`, `model`, `archetype`, `tools` (an allow-list for that hop), and at most one of `verify`/`verdict`/`approval`/`gate`
  (the gate) or `until`+`max` (a bounded mechanical self-retry). A group of steps run together is
  `- <id>: {parallel: [<short steps>]}`.
- **Gate sugar:** `verify: true` (or a command string, or `{command, timeout}`) for a mechanical gate; `verdict: [...]`
  for a verdict gate, first marker passing; `approval: "<message>"` for a human sign-off (the
  task waits in `waiting_approval`). `gate: {external: "<command>"}` (with optional `timeout` and
  `exitMap`) hands the verdict to an outside verifier (below). No sugar key at all falls back to the role's own gate.
- **`on: {<label>: {goto: <step>, max: <n>}}`** routes any named outcome — not only a verdict's
  rework — to an earlier or later step, `fail`, or `stop`; a backward or self target requires
  `max`. **`when:`** (`changed`, `var`+`is`, `memberPresent`) skips a step; a **command step**
  (`- lint: {run: "ruff check ."}`) runs no agent turn at all, its exit code and last stdout
  line becoming its outcome. A **wait step** (`- hold: {wait: "72h"}`, optionally with
  `until: {run: <command>, every: <duration>}`) pauses the task until a time or a probe passes. A
  **check step** (`- complete: {check: "SELECT ...", message: "..."}`) runs one `SELECT` over the
  pod's records with no model, and passes when it returns no row.

**An outside verifier: the external gate.** A step's gate can be any command you name; docket
runs it after the hop, in the task's worktree and the pod's sandbox, and reads only its exit
status, mapped by `exitMap` (default `0` pass, `1` fail, `2` needs a human; anything else, a
timeout or a refusal is `error`). The verifier may write
`{"reasons": [{"summary": "...", "path": "...", "line": 3}]}` (at most 64 KiB) to
`$DOCKET_GATE_REASONS_FILE`; docket screens those reasons as untrusted, records them on the hop,
and shows them to the retried Implementer under `--- GATE FAILED: <step> ---`. Every label routes
through `on:`; an unrouted `fail`, `needs_human` or `error` fails the task (`gate_failed`,
`gate_needs_human`, `gate_error`). To bring a human in, route `needs_human` to an `input` step
whose answer goes back to the gated step. The question shows the verifier's reasons, and the
answer reaches the retry. Route `pass` too, or a pass walks straight into the question:

```yaml
- build: implementer
  gate: {external: "my-verifier --base $DOCKET_BASE_COMMIT --head $DOCKET_HEAD_COMMIT"}
  on:
    pass: stop                         # or the step that should follow
    fail: {goto: build, max: 3}        # retry with the reasons
    needs_human: ask
- ask:
    input: {from: build, message: "The verifier wants a human."}
    on: {answered: {goto: build, max: 1}, declined: fail}
```

A backward route out of any gate that did not pass, `until: verify` included, gives the
retried hop the gate's output the same way. The gate's label, exit code and `reasonsInvalid`
appear in the task's evidence (`docket task show --json`).

A pipeline file bounds its own rework with `on: ... max:`; the pod's `maxReworkCycles` applies only
to the blueprint's default (§3.3).

### 3.6 Govern what agents may do

Every tool call passes one chokepoint that applies, in order:

1. The role's tool denials.
2. The argument-aware high-risk command classifier. It is always on and not configurable.
3. Your policies.

**Tool denials (per role).** The built-in tools are `read`, `glob`, `grep`, `fetch`, `skill`,
`consult` and `process_output` (read kind), `write`, `edit` and `process_stop` (write kind), and
`bash` (exec kind). MCP tools arrive as `mcp__<server>__<tool>` and carry the kind their server
declares (`docket setup mcp add --kind read|write|send`, default `write`; `--tools a,b` limits
which of its tools register); a declared service's operations arrive as `svc__<service>__<operation>`.

- Denying a built-in tool removes that tool and every MCP or service tool of its kind, never
  another built-in: denying `fetch` leaves `read`, `glob` and `grep`. That is how a read-only role
  gets **no** MCP tools from a server left at the default kind.
- A `send` tool, one that acts outside the machine, reaches only a role whose `tools` list names it.
- Built-in denials:
  - `lead`, `reviewer`, `monitor`, `actor`: `write`, `edit`, `bash`.
  - `researcher`, `analyst`: `bash`.
  - `writer`: `bash`, `fetch`.
- Denials are per role, plus an optional per-pod list: `docket pod set deniedTools fetch`
  removes `fetch` from every role of that pod. To restrict one agent, give it a custom role.

**Shell commands (the curated allowlist).** With isolation off (a machine with no backend, or
`docket setup sandbox off`), a `bash` call runs
unattended only when **every** segment's binary (behind `;`, `&&`, `||` and pipes) is on a fixed
list and no high-risk class matches. Anything else asks a human. Inside the sandbox the list
stands down: any binary runs unattended except a high-risk class, a command docket cannot read
statically, or a redirect outside the pod's roots, which still ask.

- **On the list:** `ls cat head tail wc sort uniq cut tr nl grep egrep rg fd find file stat tree
  realpath dirname basename sed awk jq yq diff comm git node npm npx pnpm yarn python python3 pip
  pip3 pytest go cargo rustc make cmake date env printf which xargs tee less nice nohup timeout time
  command stdbuf mkdir touch cp mv ln`,
  plus the side-effect-free builtins `cd pwd echo true false test [`. A redirected `echo` is
  allowed when every target is inside the workspace (no `cd` before it, no `$`/`~`/glob in the
  path); any other target still asks.
- **Not on the list,** so each one asks: `uv`, `tox`, `bash`, `rm`, `export`, `source`.
- **A lone `&` asks, and a command the lexer cannot read is refused.** `sleep 30 &` asks, jailed or
  not, because a child started that way outlives the call and nothing supervises it. Start it with
  `bash` and `background: true` instead: docket governs that process, `process_output` reads its
  log, `process_stop` ends it, and the turn ends any still running. `&&`, `2>&1`, `>&2` and an `&`
  inside quotes are not the operator. A command with an unclosed quote or a trailing backslash is
  refused, not asked, with a reason beginning `syntax:`; nothing runs and no approval is requested.
- **Per-pod widening, scoped and audited:** `docket pod set allowCommands uv,tox`
  adds exact binary basenames to the allowlist *for that pod's turns only*. Paths, shell
  metacharacters, opaque names (`eval`, `source`, …) and high-risk-class bins (`git`, `npm`) are
  rejected at write time; a redirected call still asks unless every target is inside the workspace. Policies remain stricter-only: an `allow`
  policy cannot loosen the classifier.
- **What an ask does depends on `approvalMode`** (§3.15): `park` records the call and parks the
  task `waiting_approval`; `wait` blocks the turn for `TOOL_APPROVAL_TIMEOUT` (120 s), then denies,
  and three denials in a row (`AGENT_LOOP_MAX_CONSECUTIVE_TOOL_DENIALS`) fail the hop; `refuse`
  fails the hop at once with `approval_unavailable`. For example, `uv run pytest` asks, because
  `uv` is not on the list, while `pytest` and `python3 -m pytest` do not.

Three ways to keep a command from asking:

- **Allowlist the bins for that pod.** `docket pod set allowCommands uv,tox` (see above).
- **Run checks through the verify gate.** Put them in the mechanical gate (`pod set verify`, or a
  pipeline `verify:` step). That command runs outside the tool classifier; only high-risk
  commands are refused there.
- **Use allowlisted forms.** Say in `INSTRUCTIONS.md` to run `python3 -m pytest` or `pytest`
  rather than `uv run pytest`. `bash` already starts in the agent's first project root (the
  worktree, for an Implementer), so relative paths work.


**Policies** (`~/.docket/config/policies/*.yaml|yml|json`, relocatable with `POLICIES_DIR`). Every file
in the directory is loaded, and all of them are re-read on every call, so a new file is live
immediately. The short form below is the only form a policy file is written in (the shipped
`block-destructive.yaml` is a full example). A file carrying a key of the stored form (`id`,
`applies_to`, `hook`, `action`, `match`) is refused, naming the key to write instead, and an
installed file like that blocks every call until it is fixed (fail closed). The format is
`security-gates.spec.md`, "Policy format v1":

```yaml
kind: policy
name: no-curl
appliesTo: [implementer]
when: {matches: '\bcurl\b'}
then: ask
message: curl needs approval
```

| Field | Values |
|---|---|
| `appliesTo` | Role names as dispatch sees them (`implementer`, `reviewer`, … or a custom role), or `"*"`. |
| `on` | `input` (a task entering the queue; always evaluated as role `lead`), `toolCall` (tool name and arguments, the default), `output` (a hop's output). |
| `when` | `tool`, `notTool` (a name or a list: holds unless the call is one of these tools), `path` (glob over a path/file argument), `matches` (regex over the rendered call, case-insensitive; for text with no structure, such as SQL; the shipped `block-destructive` policy gives it `notTool: [write, edit]`, since a file the agent writes moves no money and drops no table until something runs it), `branch` (glob over the worktree branch), `command` (a shell command read by invocation, below), `args` (a call's arguments compared one by one, below), `anyOf` (OR over a list of the above); sibling keys AND. |
| `then` | `allow`, `warn` (record only), `redact`, `ask` (require approval), `block` (deny). There is no `deny` action; use `block`. |
| `limit` | In place of `when`: a send quota, `{kind: send, count: <n>, per: hour\|day}`, with `tool: <name>` or `service: <name>` in place of `kind` to cap one tool or one declared service. It applies to each pod under the policy's `appliesTo` and counts executions in the trailing hour or day (`quota.json`); a call over the count is blocked before it asks, and `docket status` shows `send 2/2 today`. |

`when.command` reads a `bash` call's command line the way the classifier does (every segment behind
`;`/`&&`/`|`, quoting undone, `env`/`xargs`/`command` peeled), so a flag order, a quote or an option
before the subcommand does not change the answer. Every key present must hold for the same
invocation; `anyOf` ORs several:

```yaml
kind: policy
name: no-force-push
appliesTo: ["*"]
when:
  command:
    program: git                       # a name, a list, or a glob ("mkfs*")
    verb: [push]                       # a subcommand among the non-option arguments
    args: [-f, --force, "+*"]          # any of these; -f also names -rf, a glob is a pattern
    # writes: ["*.env"]                # globs over redirect targets and what tee/cp/dd of=/sed -i write
then: ask
```

`when.args` compares a call's arguments: each key is an argument path (a dot reaches into a nested
object, `body.porcentaje`), each value exactly one operator of `eq ne gt gte lt lte in`. Every key
must hold, it combines with the other predicates, and an argument the call does not carry never
matches. `eq`, `ne` and `in` compare by value (`"10"` is not `10`); `gt gte lt lte` need a number,
and a call whose argument is present but not a number (`"quince"`) is blocked as a broken rule. The
same document works as a task's `restrictions.policies` entry:

```yaml
kind: policy
name: discount-cap
appliesTo: ["*"]
when:
  tool: set_discount
  args:
    porcentaje: {gt: 10}               # or body.porcentaje: {gt: 10}; in: [a, b]; ne: null
then: block
```

How policies combine and what they ignore:

- **Precedence.** The most restrictive matching action wins: `block` > `ask` > `redact` >
  `warn` > `allow`.
- **A broken policy fails closed.** A file with bad JSON/YAML, an uncompilable regex or an
  unknown action evaluates as `block` within its readable scope (the hook and roles it declares,
  or every hook and role when the file itself will not parse), attributed to the file so you know
  what to fix; `docket setup` names it before a live turn does. After every edit, run
  `docket pod check` with a string the policy must match, for example
  `docket pod check "make deploy" --role implementer`, and confirm the expected result.
- **`redact`** uses docket's generic secret redactor, not your pattern.
- **Ignored fields.** `description` is documentation only.

**Extending with a predicate plugin.** The closed `when` vocabulary above covers most policies;
for a check no built-in predicate expresses, `~/.docket/config/plugins/` (operator scope) or a pod's own
`config/pods/<pod>/plugins/` (copied there by `docket pod update`, never read live from a codebase) can
hold a small Python file registering a named predicate, referenced as `when: {plugin: <name>,
with: {...}}` — `then:` still decides the action. Every predicate plugin is loaded only from
operator/pod scope (never the agent's own workspace), audited by name and file hash, and a
plugin that raises, times out, or returns a non-`bool` fails **closed** (`block`), never open.
`docket pod policies --plugins` shows each one's name, scope, file and hash. See
[ADR 0010](adr/0010-config-format-v1-and-extension-points.md) §4 for the trust boundary this is
built around.

**Approvals.** An `ask` hit, or a high-risk command such as `git push origin main`, creates
`approvals/<id>.json` and an escalation `docket inbox` lists. Answer it with `docket task answer
<escalation-id> --option approve_once|approve_task|deny` or any other surface in §3.15. An
unanswered request is denied: after `TOOL_APPROVAL_TIMEOUT` (120 s) when a live tool call waits
in the turn, after `APPROVAL_TIMEOUT` (900 s) at a pipeline `approval:` step, and after the pod's
`approvalExpiryHours` (default 24) once parked.

**One folder per task.** A pod that works in a folder shares that folder between all its tasks. When
consecutive tasks belong to different customers, `docket pod set taskFolder own` gives each task a fresh empty
folder under the home instead (`workspaces/projects/<pod>-lead/tasks/<taskId>`). It is the root of every hop of
the task and, under the jail, the only place its tools and commands can touch: the pod's shared folder and
another task's folder are denied, not hidden. docket removes it when the task ends (`done`, `failed` or
`cancelled`; a failed task `run --resume` can re-claim keeps it) and `docket task prune` removes one that
survived a crash, so whatever the customer must keep leaves in the task's reply or a `send` tool. The
setting needs the jail: with isolation off an allowlisted interpreter can read any path, so the claim
refuses the task (`dispatch_refused`) and `docket pod check` exits 1, both naming `taskFolder: own`.

**Network.** `fetch` refuses every host until you allow it, except for one shape of team. A pod that
works in a folder (`workspaceKind: workdir`), under an enforced jail (isolation recorded on and a usable
backend), with no host declared (the machine's list and the pod's `fetchDomains` both empty), reaches any
public host with no grant; `docket pod show` prints the answer as its `web` row. A repository pod, a pod
whose jail does not run and a pod that declares hosts reach the declared hosts only, and a private
address stays refused whatever the list says. To allow hosts:
`FETCH_ALLOWED_DOMAINS=docs.python.org,api.github.com` for every pod, or `docket pod set fetchDomains
docs.python.org,*.wikipedia.org` for one (`*.host` covers subdomains, never the apex; `*` for any public host
name only with `--widen`). That makes `fetch` the *inspectable*
path. With isolation off it is not the only one, since `bash` runs on the host and
reaches the network through allowlisted interpreters. Inside the sandbox the network is `none`
by default, leaving `fetch` as the only path; `docket setup sandbox network open` (or a pod's
`network` setting) grants it.

**Size limits.** `FETCH_MAX_RESPONSE_BYTES` (default 200,000) bounds what the model reads from a
page: bytes for plain text, JSON or XML, characters of text for an HTML page, whose markup is read
up to `FETCH_MAX_DOCUMENT_BYTES` (default 10,000,000) and converted first. A cut is announced in
the returned text.

**PDFs.** `fetch` reads a PDF's text only inside the jail: isolation must be on
(`docket setup sandbox on`), because a hostile PDF is never parsed in docket's own process. On
Landlock and Seatbelt the reader is docket's own Python and `pypdf`, installed with docket, so a
new install needs no other program and no read grant. The jail has one private directory, no
network and no credential; the reader also limits its own memory and CPU, and the run is killed at
the fetch deadline. A PDF is read up to `FETCH_MAX_DOCUMENT_BYTES` (default 10,000,000 bytes; a
larger one is refused whole, never truncated). With Docker the image has no docket interpreter, so
it is the one place an extractor is external: the image (`DOCKET_SANDBOX_IMAGE`) must carry
`pdftotext` (poppler), and one without it is refused naming the image.

**Isolation.** With isolation on, `bash`, stdio MCP servers, verify commands and `run:` steps run
in one jail: Landlock on Linux, Seatbelt on macOS, or Docker when chosen with `docket setup sandbox
backend docker` (image `DOCKET_SANDBOX_IMAGE`). `docket init` turns it on where the machine has a
backend and no choice was recorded yet; with no backend, or no recorded choice, tools run on the
host. `docket setup sandbox on` records it on (and refuses when no backend is usable), `docket setup
sandbox off` records an explicit off, and `docket setup sandbox` shows the state. Once on, a turn is
refused rather than run unjailed if the backend disappears. The choices are the `security` keys of
`fleet.json`: `isolationMode`, `sandboxBackend`, `networkMode` (`docket setup sandbox network`) and
`readOnly` (`docket setup sandbox read add|remove`: toolchain paths every jail may read, never
write; a pod's `readOnly` setting only narrows them). Requirements and coverage:
[SECURITY-SIMPLE.md](SECURITY-SIMPLE.md#workspace-isolation-on-where-the-machine-can-jail-the-sandbox-for-the-agents-shell).

### 3.7 Give agents external tools (MCP)

```bash
docket setup secret set github                 # the token, from a hidden prompt
docket setup mcp add github --secret GITHUB_TOKEN=github --timeout 20 -- npx -y @modelcontextprotocol/server-github
docket setup mcp list
```

The command writes `config/docket-mcp-servers.json`. Its tools appear in a turn as
`mcp__github__<tool>`, gated like built-ins.

- **Declare the kind.** A server is `--kind write` unless you say `--kind read`, or `--kind send`
  for a server whose tools act outside the machine; nothing can prove a remote tool is read-only, so
  the declaration is your audited assertion. A role that denies `write`/`edit`/`bash` (§3.6) gets
  MCP tools only from a server declared `read`. `--tools a,b` limits which of a server's tools
  register at all.
- **A changed tool is held back.** A tool's definition is pinned the first time a turn loads it; a
  server that later changes it, or adds a tool, is held back until `docket setup mcp accept <name>`.
- **Servers are per install; a pod picks its own.** `docket pod set mcpServers
  github,fs` limits that pod to those servers (`unset` restores every configured one); a name
  absent from the catalog refuses dispatch loudly. `docket pod set deniedTools fetch`
  removes a tool from every role of that pod.
- **Spawn cost.** Each turn spawns each selected server once to list its tools, and every tool
  call spawns it again unless the server was added with `--lifetime hop`, which keeps one session
  for the hop's calls (what a stateful server such as a browser needs).
- **Credentials.** `--env` values are stored in plaintext and masked only in `list`. Use
  `--secret VAR=NAME` for a credential: the file keeps the reference `secret:NAME` and each turn
  takes the value from the secret store.

### 3.8 Run unattended

- **The service.** `docket start` writes a systemd user unit (a LaunchAgent on macOS), starts it,
  waits until it answers `/health` and returns; the service manager keeps it running after the
  terminal closes, a crash or a login. `docket stop` stops it and removes the unit. The options you
  give (`--port`, `--bind`, `--interval`, `--telegram`, `--token-file`) are saved in
  `state/service-options.json` and reused by a bare `docket start`; `docket setup` shows them.
  `docket start --foreground` runs the service in the terminal instead, for a supervisor of your
  own, and saves nothing.
- **Continuous sweep.** The service drains every pod's queue, fires due routines,
  and serves the HTTP API. Add `--telegram` for the approval channel. A gated tool call an
  unattended hop hits doesn't block the sweep: it resolves to `approvalMode: park` by default (an
  explicit stored value always wins) — see §3.15 for parking, the inbox, and how a human answers.
- **Routines.** A pod can create its own tasks on a schedule: a `kind: routine` document in the
  pod's overlay (`config/pods/<pod>/routines/`, which a recipe's `routines/` fills) or the operator's
  `config/routines/` is fired by the service's sweep, one task per due slot, evaluated
  in the routine's own `tz` (default UTC). `docket pod routine list` shows each one's next and last
  slot; the last fired slot is kept in `state/docket-routines.json`. A routine is the only thing
  that runs work on a clock; every sweep runs every pod's queue. A routine's `schedule` is
  `@every Ns|m|h` or a numeric 5-field cron, in the routine's `tz`.
- **Webhooks.** Use `POST /dispatch/<pod>` with the service's bearer token. The managed service
  keeps it in `~/.docket/token` (0600) and reuses it on every restart; `--token-file` names
  another file, and `DOCKET_SERVE_TOKEN` pins a fixed value.
- **A read-only token.** `DOCKET_SERVE_READ_TOKEN` is a second bearer token that may only read: `GET`
  and `HEAD` answer as for the serve token, and any `POST` answers `403` with `code: read_scope`.
  `docket start` refuses to start when it equals the serve token. It has no token file and is
  never printed.
- **Telegram.** `docket setup notify bind <p>-lead --chat <id>` binds a chat to one member. It writes
  `fleet.json` `bindings` and `docket-conversations.json`; `docket setup notify enable telegram`
  stores the token and binds every pod Lead.
- **Nobody watching: the `lights-out` profile.** `docket setup profile lights-out` (every pod) or
  `docket pod set profile lights-out` (one pod; a pod can only be stricter than the fleet) makes
  each dispatch refuse a task before its first hop unless all of these hold:
  isolation is on with a usable backend; the jail's network is a recorded `none`
  (`docket setup sandbox network none` or `docket pod set network none`); every Implementer step has
  an external gate (§3.5); no variable docket injects for the pod is named in the secret store; a
  `consult` is answered in the turn with the model's own recommendation, audited as
  `consult.decided`, instead of waiting for a person (the profile's default level does this, so only
  an explicit `docket pod set consultMode park` fails it); and the pod does not hold untrusted input,
  private data and an outward action all at once (any two are allowed). The refusal names each fix,
  is audited (`profile.refused`), and the task can be retried once the fix is in.
  `docket status` and `docket setup` show the profile and what it still lacks. The default is
  `attended`, which changes nothing.
- **What a pause does when nobody is there: the task's level.** `docket task add --autonomy
  L3|L4|L5` (or `autonomy` on `POST /tasks/<pod>`) sets it per task, and it only narrows: the pod's
  profile is the ceiling (`attended` up to `L3`, `lights-out` up to `L5`), a higher level is refused
  at enqueue, and a task with none takes the profile's default (`L3` attended, `L4` lights-out).
  `L3` is a person validating every pause; `L4` a person only for a tool call that asks, denied
  at its deadline; `L5` nobody waiting, so an `ask` is denied at once and the task fails with
  `failureKind: "needs_human"`. The table is the built-in `kind: autonomy` document
  (`templates/autonomy/default.yaml`); `consultMode` and `approvalMode`, where a pod sets them,
  win over the row. The level never loosens a policy: `block` is `block` at every level.

### 3.9 Turn-loop limits

The per-turn stop conditions are all environment variables:

- `AGENT_LOOP_MAX_ITERATIONS`
- `AGENT_LOOP_MAX_TOOL_CALLS`
- `AGENT_LOOP_TOKEN_BUDGET`
- `AGENT_LOOP_WALL_CLOCK_TIMEOUT_S`
- `AGENT_LOOP_REQUEST_TIMEOUT_S`
- `AGENT_LOOP_MAX_CONSECUTIVE_TOOL_DENIALS`
- `AGENT_LOOP_NO_PROGRESS_ROUNDS`

Each is a process-wide default. A task's `maxTokens` replaces the token budget and a step's `timeout`
or the pod's `turnTimeoutS` replaces the clock (§3.3, "Budgets"); the other limits have no per-role
or per-pod value. See the
[Environment Variables](commands.md#environment-variables) table for defaults. For the
service, set them in the shell that runs `docket start --foreground`. The managed service's unit
carries no tuning variable (only `DOCKET_HOME`, when it is not the default); on Linux give it the
others with `systemctl --user edit docket-serve`, a drop-in that `docket stop` leaves in place. On macOS every `docket start`
rewrites the LaunchAgent, so an edit to it does not last; run `docket start --foreground` under
a supervisor of your own instead.

### 3.10 Start from a recipe

A recipe is a directory in the same shape as a repository's `.docket/` (§3.11): `pod.yaml`,
`roles/`, `prompts/<layer>/`, `pipeline.yaml`, `pipelines/`, `policies/`, `plugins/`, `skills/`, `mcp-servers/`, `services/`, `records/`, `routines/`, every part optional. **What a recipe
brings is derived from what the directory holds, never declared**: `docket pod validate <dir>`,
`docket pod update --dry-run`, `docket init --recipe` and `docket pod recipes` all print the
same summary line (`roles 1 · policies 1 · members 1 · pipeline secure-build · ...`). The recipes
that ship with docket fall into the kinds below (the table gives examples, not every recipe); the
full page, generated from the recipes themselves, is [the recipe library](recipes.md).

| Kind | Recipes | What `pod update` plans on a lean pod |
|---|---|---|
| Team | `secure-build`, `research`, `intake` | roles and members it needs, a pipeline, sometimes a policy or a service (`research` carries the search service) |
| Policy pack | `git-safety`, `no-egress`, `secrets-guard`, `outward` | policy items only: no roster change, no pipeline change (`outward` is a daily send quota) |
| Method | `tdd` | the pipeline that is the practice: a `red` step whose verify command must fail, then a `green` step whose verify command must pass, and the setting `requireVerify`; it names no test runner |
| Maintenance | `upkeep` | a routine that queues one bounded task on a schedule, and the setting `requireVerify`; the pod's own pipeline and verify command judge the change |
| Job | `extract`, `watch`, `review`, `produce`, `reconcile` | for a pod on the `routine` blueprint: record sets (`records/`), a pipeline whose `check` steps are queries over them, the members it needs, and for `watch` a service per source and two routines |

```bash
docket pod recipes                        # every recipe reachable by name, what each brings
docket pod recipes tdd                    # description, summary, the recipe's own README
docket init --recipe secure-build          # a new pod for this repository, recipe applied after provisioning
docket pod update git-safety          # a policy pack onto a pod that already exists
docket pod update ./team-recipes/ci   # a directory of your own, same shape
docket pod update .docket --dry-run   # the repository's own directory, plan only
```

A name resolves in three places, nearest wins: a directory path as given, then your own
`~/.docket/config/recipes/<name>/`, then the shipped library. Dropping a directory under
`~/.docket/config/recipes/` makes it addressable from `init --recipe` and `pod update` with no registration.

`pod update` validates the whole directory before writing anything, then, for this pod alone:

- copies its roles, prompts, policies (§3.6), skills (§3.13) and `pipelines/<name>.yaml` into the
  pod's overlay under `config/pods/<pod>/`, where a task that names `pipeline: <name>` finds it;
- validates and binds its `pipeline.yaml` as the pod's default (§3.5);
- adds the `members` its `pod.yaml` names and sets its `settings`;
- records every applied file in `applied.lock` and the directory as the pod's `configSource`
  (§3.11).

`--dry-run` shows the plan; re-running is idempotent (an applied recipe plans every item `skip`).

**Compose, then commit.** Recipes are seeds; the repository is where they combine. Apply the
team you want, then the policy packs security asks for, then write the result back next to the
code and apply that once so the record names the repo:

```bash
docket init --recipe tdd
docket pod update git-safety
docket pod update secrets-guard
docket pod export --force          # the merged team, in .docket/
docket pod update .docket           # plans every item skip; configSource is now ./.docket
git add .docket && git commit -m "Add: the myapp agent team"
```

Two pipelines applied in sequence replace each other (the plan says `replace`); policies and
roles accumulate. `docket pod export <dir>` writes the reverse of `pod update`: this pod's own
scope, in the same directory shape and the short form, with a `# yaml-language-server:` header
resolved against the `config-v1` JSON Schemas it copies into `<dir>/.schemas/` (the same schemas
`scripts/gen_config_schemas.py` publishes under `docs/contracts/config-v1/`).

### 3.11 Keep the team in the repo

A team is a directory named `.docket/` next to the code, in the same shape `docket pod
export` writes and every shipped recipe ships:

```text
.docket/
  pod.yaml            kind: pod       members (roles to add), settings, optional pipeline filename, verify, prepare
  roles/<name>.yaml   kind: role      short form: model, cannot, verdict|verify|approval, instructions
  roles/<name>.md                     the role's instructions, plain Markdown
  pipeline.yaml       kind: pipeline  short form: `- <id>: <role>` steps with verify/verdict/approval/on
  pipelines/*.yaml    kind: pipeline  named pipelines a task selects with `pipeline: <name>`
  policies/*.yaml     kind: policy    when/then; JSON also loads
  plugins/*.py                        hashed predicate plugins (rare)
  mcp-servers/*.yaml  kind: mcp-server  MCP servers for the pod
  services/*.yaml     kind: service   declared HTTP services
  records/*.yaml      kind: records   the pod's declared tables
  routines/*.yaml     kind: routine   tasks the pod creates on a schedule
  skills/<name>/SKILL.md              Agent Skills: name + description up front, the body read on demand
  prompts/<layer>/<name>.md           kind: prompt  a prompt: YAML front matter (kind, name, version, layer, for), then its text
  .schemas/                           generated JSON Schemas the `# yaml-language-server` headers point at
```

Files refer to each other by name. A `members` entry may name a role's major (`implementer@3`), and
`docket pod validate <dir>` checks it against that role's `version`. A role's `floor` names prompts as
`<layer>/<name>` (`floor: [hop/reviewer]`); [Agent Teams](AGENT-TEAMS.md#prompt-tests-and-the-floor)
explains what that refuses. A prompt's `${name}` inputs must be ones its layer supplies (an `identity`
prompt gets its role's template variables; `task` and `hop` prompts get none), and validating the
directory reports each one that does not.

A complete, small one. `pod.yaml` names the members to add beyond the Lead + Implementer the
blueprint provisions, and any pod setting (§3.3, §3.6) to set; the other files are the same short
forms §3.4, §3.5 and §3.6 describe:

```yaml
# .docket/pod.yaml
kind: pod
name: myapp
members: [security-vetter]
settings:
  budgetTokens: 500000
  allowCommands: uv,tox
  approvalMode: refuse
```

```yaml
# .docket/pipeline.yaml
kind: pipeline
name: secure-build
steps:
  - plan: lead
    model: cheap
  - build: implementer
    verify: true
  - vet: security-vetter
    verdict: [APPROVE, REQUEST-CHANGES]
    on: {REQUEST-CHANGES: {goto: build, max: 1}}
```

`roles/security-vetter.yaml` and `.md` are the `secure-build` recipe's (`export` writes them after
`init --recipe`); a role of your own is the §3.4 example, and `policies/no-curl.yaml` the §3.6
one. The loop you run each time the team changes:

```bash
docket pod export             # first time: write what the pod has now into ./.docket/
$EDITOR .docket/pipeline.yaml       # change the route, a rule, a role
docket pod validate                     # every document, invalid files first, exit 1 on any error
docket pod update .docket --dry-run  # the plan: add / replace / skip per item
docket pod update .docket            # write it (one pod.apply audit entry when something changed)
git add .docket && git commit       # the team is versioned with the code
```

A repository with several pods keeps one directory per team, `.docket/teams/<pod>/`, each in the
shape above. When it exists, `init --name <pod>`, `pod update`, `pod export`, `pod validate` and
`docket run` use it instead of `.docket/`; `init` without a matching name exits 2 and lists the
teams, and `pod export` in a repository that already has `teams/` writes `teams/<pod>/`.

These commands read it; the service never does:

| Moment | Command | What happens |
|---|---|---|
| Creating the pod | `docket init` (with `.docket/` present) or `docket init --recipe <name\|dir>` | every document is validated **before** the pod is provisioned (an error exits 1 naming file, line and field, and provisions nothing); after provisioning, the directory is applied exactly as `pod update` would, with one `pod.apply` audit entry. `--no-apply` provisions only. `--recipe` and a present `.docket/` together are refused: one source of record. |
| Re-applying after a change | `docket run` picks it up before dispatching, or `docket pod update .docket` | additive and idempotent: a second run plans every item `skip`; `--dry-run` shows the plan; a changed command the repository runs on this machine waits for your OK. With a directory it also re-renders the members, so an edited role or identity prompt reaches `SOUL.md` in the same update; with no argument, `pod update` re-renders stale member instructions instead |
| Writing it back | `docket pod export` (defaults to `<codebase>/.docket/`; refuses a non-empty one without `--force`) | the pod's own scope in the short form, ready to commit |

Rules worth knowing:

- **Nothing is applied without an operator command.** `docket init`, `docket pod update` and
  `docket run` read `.docket/`; the service's sweep, routines and webhooks never do. An
  Implementer editing it in its worktree changes nothing until you apply it. `docket pod show`
  prints `configSource`, `configDigest` and `drift: yes|no`, so you can see that the directory
  moved on since it was applied.
- **A repository cannot loosen your rules.** Its policies land in the pod scope and accumulate
  with the global ones under the most-restrictive rule; a global `block` stays a block.
- **A credential value never appears.** Provider documents and policies carry names; keys live in
  `docket setup provider`.
- **Validate from the repo root** with `docket pod validate` (no argument: `.docket/` when present).
  Commit `.schemas/` if you want editor autocompletion offline; `export` regenerates it.
- **A step may name its model** (`model: cheap|strong|<provider/id>`): it applies to that hop
  only and is never persisted to the agent's own metadata.

### 3.12 `AGENTS.md`: the instructions your repository already keeps

Many repositories keep an `AGENTS.md` at the root for coding agents (Codex, Copilot, Cursor and
Claude Code all read it). docket reads it too, by default: when a pod's `projectInstructions`
setting is unset and the codebase root holds `AGENTS.md`, it is composed into every member's
system prompt as the project-instructions section, after the runtime contract (item 5 in §2). It is treated
as content from the codebase, not from you: screened through the `pre_input` policy hook as
untrusted (a `block` replaces it with an audited one-line marker), middle-truncated to its budget
share, and reported as `projectInstructions` in the `prompt_composed` trace event.

```bash
docket pod show myapp-implementer   # ... Project instr.:   AGENTS.md (default)
docket pod set projectInstructions CONTRIBUTING.md,docs/STYLE.md   # an explicit list replaces the default
docket pod unset projectInstructions                                # back to the default
```

An explicit list never adds to the default: name `AGENTS.md` in it if you want both. The
`AGENTS.md` docket writes inside each agent's private workspace is a different file (a role's
red lines, §2); the two are composed in different sections. Nested `AGENTS.md` files deeper in
the tree are not read: a turn has one root.

**In a task's worktree, the version that applies is the approved one.** When a task runs in its
own git worktree, `AGENTS.md`, every `projectInstructions` file and the skills under
`.docket/skills/` are read from the commit the worktree started from, not from the worktree the
agent can edit. An Implementer that rewrites `AGENTS.md` changes its diff, not what the Reviewer
is told; the change applies once you merge it. The task's evidence lists each file and its
sha256 under `directives`.

### 3.13 Skills: instructions an agent pulls on demand

A skill is a directory holding a `SKILL.md` in the Agent Skills shape: YAML front matter with
`name` (equal to the directory name, `[a-z0-9-]`, up to 64 characters) and `description` (one
sentence, up to 1024 characters), then the instructions as Markdown, with optional
`scripts/`, `references/` and `assets/` beside it. docket looks in three places, nearest wins by
name:

| Scope | Directory | How it gets there |
|---|---|---|
| repository | `<codebase>/.docket/skills/<name>/` | committed with the code; read at the task's base commit (§3.12) |
| pod | `~/.docket/config/pods/<pod>/skills/<name>/` | a recipe's `skills/` copied by `pod update`; `pod export` writes it back |
| global | `~/.docket/config/skills/<name>/` | you put it there, for every pod on this machine |

Disclosure is progressive, as the shape intends. The system prompt gets a `# Skills` section of
`- name: description` lines (each description screened through `pre_input` as untrusted, the
section capped and reported as `skills`), and the body is read only when the agent calls the
`skill` tool with a name (or a name and a file inside the skill's directory). That tool is a
built-in of kind `read`, goes through the same chokepoint as every other, and is denied per role
with `cannot: [skill]` like any other tool. A skill whose front matter is invalid (a `name` that
does not match its directory, a missing `description`) is skipped and audited once, never raised
into a turn. `allowed-tools` and other keys are accepted and ignored: a role's denials are the
only capability statement.

```bash
mkdir -p .docket/skills/release-checklist
$EDITOR .docket/skills/release-checklist/SKILL.md     # front matter + the checklist
docket pod show myapp-implementer                # ... Skills: release-checklist (repo), security-review (pod)
```

`secure-build` ships one (`security-review`, a concrete review checklist the vetter can pull);
`tdd` ships `test-first`. Instructions from the repository,
`AGENTS.md` and skills alike, are read live and screened; rules from the repository (roles,
policies, pipelines, settings) are still applied only by an operator command (§3.11).

### 3.14 Export traces to OpenTelemetry or Langfuse

The record `docket task trace` reads can also go to a tool you already run: an OpenTelemetry
collector, Jaeger, Phoenix, Honeycomb or Langfuse. A destination is a `kind: exporter` YAML
document, the same shape as a `kind: provider` (§3.1). Five ship in the wheel, all off:
`otel-collector`, `jaeger` and `phoenix` need no credential, `honeycomb` takes a header key and
`langfuse` a basic-auth pair. Credentials resolve from the environment first, then from the
secret store. Nothing is sent until you run `docket setup export enable`, and a present credential
never turns an exporter on by itself.

```bash
docket setup export list                                # every destination, all off
docket setup export preview langfuse                    # what it would receive; nothing is sent
docket setup export enable langfuse --privacy actions   # asks for the keys, probes, then writes
docket setup export show langfuse                       # delivery counters and what leaves this host
```

The rest of this section explains what is sent, the privacy levels and the commands in full.

Every turn docket runs (a dispatch hop, a sweep of the service) turns the records it writes to
the local trace, already redacted, into spans: each session is a `docket.session` root with
`gen_ai.chat` and `execute_tool` children, their ids derived from the session id so a re-send lands on the same trace. A pod dispatch runs
every hop in one session, so its lead, implementer and reviewer appear as one trace, each
hop a `docket.hop <role>` span holding its model calls and tool calls, under one root that stays
open from the first hop to the last. A `gen_ai.chat` span carries the measured tokens, the cache
reads and writes (`gen_ai.usage.cache_read.input_tokens`, `gen_ai.usage.cache_creation.input_tokens`,
both inside the input count) and, where the endpoint reported one, why the cache missed
(`docket.cache_miss`). A pause for a person is a `docket.escalation` span lasting the wait; at a
level that shares them it carries what was asked and the option answered, which Langfuse shows as
its Input and Output. A session resumed in another process (after an approval) keeps one root
that starts at the session's first record. A background
pipeline delivers them to every enabled exporter as OTLP/HTTP JSON over the standard library
(the `otlp-http` dialect; no OpenTelemetry SDK is involved). It holds a bounded
queue, counts what it drops, and never raises into a turn. A process reads the set of exporters
and their levels once, at its first turn, and keeps it for its life: a change made with the
commands below reaches the next `docket run` at once, and a running service only after `docket
stop` and `docket start`. `DOCKET_NO_EXPORT=1` turns export off for one process;
`DOCKET_NO_TRACE=1` stops the local write and, with it, the export.

#### What leaves this host: the privacy level

Each exporter document declares what it shares beyond bare structure. Structure —
model and tool names, timing, measured token counts, pass/fail, ids — is always sent. Content is
split into six classes, and a level is a named set of them:

| `privacy:` | Adds | The destination sees |
|---|---|---|
| `minimal` (default, every built-in) | nothing | structure only; Input/Output columns stay empty |
| `actions` | `toolArguments`, `errors` | what the agent did: tool arguments (`gen_ai.tool.call.arguments`), an approval's command line, error text |
| `conversation` | + `toolResults`, `completions`, `prompts` | what was said and read: `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.tool.call.result` |
| `full` | + `instructions` | also the system prompt (`gen_ai.system_instructions`), sent once per session and again only when it changes |

Or name the classes exactly: `share: [completions, toolArguments]`. `contentMaxChars` (default
4000) cuts every content value, keeping JSON intact. The attribute names are the OpenTelemetry
GenAI ones, which Langfuse reads natively as a generation's Input/Output. Credentials and
secret-shaped values are redacted before anything is written, at every level.

Three rules keep the level honest. The projection is an **allowlist**: an attribute leaves only
when its class is granted, so a new trace field stays home until someone classifies it. A
conversation is filtered **per part**: sharing `prompts` sends your task and the model's text
but replaces a tool result inside it with `{"type": "withheld", "class": "toolResults"}`.
And content is **captured only on demand**: prompts, replies and tool output enter the local
trace only while some enabled exporter grants them, so at `minimal` everywhere the local trace
is exactly what it was without exporters.

#### Choosing a level

Widening is a command, not an edit you can make by accident. It lists what starts leaving and
where, and asks; off a TTY it refuses unless you pass `--yes`. Narrowing never asks. Both are
written to the audit log as `exporter.privacy name=… from=… to=… host=…`. For example (the glyphs
differ on a terminal):

```bash
$ docket setup export privacy langfuse conversation
⚠ 'langfuse' will widen from 'minimal' to 'conversation':
    + toolArguments  (e.g. gen_ai.tool.call.arguments)
    + errors  (e.g. docket.error.message)
    + toolResults  (e.g. gen_ai.tool.call.result)
    + completions  (e.g. gen_ai.output.messages)
    + prompts  (e.g. gen_ai.input.messages)
  destination: cloud.langfuse.com
✗ Widen 'langfuse' needs confirmation. Re-run with --yes

$ docket setup export show langfuse     # after the widening was confirmed
docket - exporter langfuse (global)
FIELD     VALUE
dialect   otlp-http
...
privacy   conversation
  Leaves this host:
    yes toolArguments  (gen_ai.tool.call.arguments, docket.approval.action)
    yes errors  (docket.error.message)
    yes toolResults  (gen_ai.tool.call.result)
    yes completions  (gen_ai.output.messages, docket.session.output)
    yes prompts  (gen_ai.input.messages, docket.session.input, docket.escalation.prompt, docket.escalation.answer)
    no  instructions  (gen_ai.system_instructions)
    never: credentials, secret-shaped values (redacted)
```

`docket setup export preview <name>` shows what a destination would receive from a real local
session (the newest, or `--session <id>`) before anything is sent: every span, every attribute
with its class, and a footer counting them. `--level`/`--share` try another level without
writing it; `--json` prints the exact wire document. It opens no socket and writes nothing.
Because content is captured only on demand, a session recorded at `minimal` holds no
conversation to preview at `conversation`; the footer says so rather than showing less than a
later session would send.

```bash
$ docket setup export preview langfuse
docket - export preview langfuse (session agent:demo-lead:default)
  trace file: ~/.docket/state/traces/demo/agent:demo-lead:default.jsonl
  privacy: actions   shares: errors, toolArguments

  execute_tool read
    gen_ai.tool.name [structure]  read
    gen_ai.tool.call.arguments [toolArguments]  {"path": "notes.txt"}
    docket.tool.ok [structure]  True
  ...
  spans: 4
  attributes:
    structure: 21
    toolArguments: 1
    ...
  bytes: 2934
```

The level also travels with the data: every `docket.session` root span carries
`docket.privacy` and `docket.privacy.classes`, so the destination shows what it was allowed to
receive. From `conversation` up the root also carries the session's task and its last answer
(`docket.session.input`, `docket.session.output`); the built-in `langfuse` document aliases them to
the root observation's input and output, which Langfuse shows as the trace's own. `docket setup export list` has a `SHARES` column, `docket pod show <member>` prints the level
per exporter, and `docket setup` notes any exporter sharing `conversation` or `full` with a host
that is not this machine.

#### Turning a destination on

`enable` resolves each credential (the environment, then the secret store), probes the endpoint with
it, and classifies the result before writing anything. A missing credential is asked for with a hidden
prompt on a terminal and stored in the secret store; off a terminal `enable` refuses and prints
`export NAME=<value>` for each one. A transport failure refuses the enable; a reachable-but-unauthenticated endpoint still
enables, because only a transport failure is disqualifying. `--no-verify` skips the probe.
`enable --privacy <level>` (or `--share a,b`, not both) sets the level in the same step, under the
same confirmation rule.

```bash
$ docket setup export enable langfuse --privacy actions --yes
⚠ 'langfuse' will widen from 'minimal' to 'actions':
    + toolArguments  (e.g. gen_ai.tool.call.arguments)
    + errors  (e.g. docket.error.message)
  destination: cloud.langfuse.com
✓ Exporter enabled: langfuse -> https://cloud.langfuse.com/api/public/otel/v1/traces
  shares: actions (errors, toolArguments)

$ docket setup export enable honeycomb          # off a terminal, no key stored yet
✗ Error: Exporter 'honeycomb' needs credentials that are not set: HONEYCOMB_API_KEY
  export HONEYCOMB_API_KEY=<value>
```

Export the named variable, or run `enable` on a terminal to be prompted. Either way it re-probes
with the credential before writing anything.

| Command | Effect |
|---|---|
| `docket setup export list [--json]` | Every built-in and global exporter, dialect, activation state, required credentials, scope, `SHARES` |
| `docket setup export show <name> [--json]` | One exporter's effective document, health counters (`exported`/`dropped`/`failed`) and the "Leaves this host" block |
| `docket setup export enable <name> [--endpoint URL] [--privacy <level>\|--share a,b] [--events ...] [--no-verify] [--yes]` | Resolves credentials, probes, writes a minimal global override (never the whole inherited document) |
| `docket setup export privacy <name> [<level>\|--share a,b] [--max-chars N] [--yes]` | Without a level, prints what leaves; otherwise changes it, confirming a widening |
| `docket setup export preview <name> [--session <id>] [--level <level>\|--share a,b] [--json]` | What the destination would receive from a local session; no network, no write |
| `docket setup export disable <name>` | Writes `enabled: false` to the override, nothing else |
| `docket setup export test <name>` | Re-probes the currently-configured endpoint without changing anything |
| `docket setup export add <file.yaml> [--yes]` | Registers a new `kind: exporter` document; one above `minimal` follows the widening rule |
| `docket setup export remove <name>` | Removes a global override; a built-in reverts to its shipped defaults instead of disappearing |
| `docket setup export export <name> [<file>]` | Writes the effective document back out, short-form YAML |

A pod names the destinations it wants in `pod.yaml`'s `exporters:` list, checked against the
catalog by `pod update`, `pod validate` and `init --recipe` (an unknown name is refused before
anything is written). The list is recorded and reported, and never turns an exporter on: only
`docket setup export enable` does, so a recipe can name a destination without starting to send
data anywhere.

```yaml
# .docket/pod.yaml
kind: pod
name: myapp
exporters: [otel-collector, langfuse]
```

### 3.15 Notify a human, and answer without blocking

A gated tool call has three postures, set with `docket pod set approvalMode wait|park|refuse`:

- `wait` blocks the hop for up to `TOOL_APPROVAL_TIMEOUT` (120 s), then denies the call;
- `park` records the exact call and moves the task to `waiting_approval` without blocking
  anything, so the sweep moves on to the next pod in the same pass;
- `refuse` fails the hop at once with `approval_unavailable`, for a pod nobody can answer (a CI
  job).

A pod with no stored `approvalMode` takes its caller's default: the service's sweep and a
non-interactive `docket run` park; `docket run` on a terminal waits. `docket pod show` prints the
mode dispatch will use and where it came from. A parked approval is answered like any other
(below); granting it re-runs the same hop with a single-use pre-grant, so the model's identical
next call passes once without asking again. Left unanswered past the pod's `approvalExpiryHours`
(default 24), it expires and denies.

A pipeline can also pause a task to ask a *question*, not a permission: an `input` step
(`- ask: {input: {from: <step-id>}}`) makes a question from another step's output and moves the
task to `waiting_input`. The `intake` recipe (§3.10) wires this to a
Lead's own typed brief: the Lead writes an `objective`/`acceptance`/`resources`/`questions`
brief and ends with `READY`/`NEEDS-INPUT`/`REJECT`; `READY` runs a deterministic check that every
declared resource (`secret:NAME`, `path:P`, or `verify`) actually exists before handing off to
the Implementer, `NEEDS-INPUT` asks the brief's own `questions[]` and returns to the Lead once
they're answered, `REJECT` fails the task outright naming the reason. An unanswered question past
its own deadline (`docket pod set inputExpiryHours N`, default 72) moves the task to `blocked`
(`blockedReason: "input_expired"`), never `failed`.

```yaml
# pipeline.yaml — a generic input step
kind: pipeline
name: brief-first
steps:
  - lead: lead
  - ask:
      input:
        from: lead
      on:
        answered: {goto: lead, max: 3}
        declined: {goto: lead, max: 3}
  - build: implementer
```

**Finding out.** Nothing above pushes a notification by itself. `docket inbox [--json] [--since
<iso>] [--peek]` (also `GET /inbox`, the MCP `inbox` tool, and Telegram's `/status`) is read-only
and computed live: every pod is enumerated, each task sorted into `needsYou` (any `waiting_*`
status, plus `blocked`), `failed`, `doneSince` or `running`, and a pending approval added to
`needsYou` unless its own task already carries it. A plain `docket inbox` call advances a durable
cursor so the next one's `doneSince` only shows tasks that finished meanwhile; `--peek` and an
explicit `--since` don't.

**Pushing.** A destination is a `kind: channel` YAML document, the same shape as `kind: exporter`
(§3.14). Seven channels ship, all disabled except `console` (your own terminal, already the
inbox): `desktop`, `webhook`, `command`, `ntfy` and `email` notify only; `console` and `telegram`
may also `decide` (act on an approval from inside the channel). Console sends nothing, so with
nothing else enabled a parked task waits unseen until `docket inbox`: `docket setup` counts that
as an issue once a pod exists (`checks.notifications` in `--json`), and `docket init`, `docket
start` and a `docket run` that found events print the same warning; `docket setup notify enable
desktop` is the zero-configuration fix. A channel declares
`content: minimal|actions|conversation` (default `minimal`) the same way an exporter declares
`privacy`, and widening it is the same confirmed, audited command shape:

```bash
docket setup notify enable webhook --set url=https://example.com/hook --set secret=WEBHOOK_SECRET
docket setup notify privacy webhook actions --yes
docket setup notify test webhook          # one synthetic event, to check the URL/binary/topic works
docket setup notify flush [--dry-run]       # push what's pending now; the `docket start` sweep and `docket run` already do this
```

`webhook` signs its POST per Standard Webhooks (`webhook-signature: v1,<hmac-sha256>`); `command`
runs a local binary with the event as JSON on stdin; `ntfy`/`desktop`/`email`/`telegram` each wrap
one more stdlib-only transport. Unlike `exporters:` (§3.14), a channel is a global catalog
entry, not something a `pod.yaml` names or scopes — every enabled channel watches every pod's
inbox.

**Answering.** Any pause, by the id `docket inbox` prints: `docket task answer <escalation-id> --option
<id>` (an approval takes `approve_once|approve_task|deny`). A task id works in place of the
escalation id: a parked approval, `docket task answer <task-id> --option approve_once`; a parked
question, `docket task answer <task-id> [--pod <name>]` (interactive — shows the brief and any prior
answers, prompts once per schema property on a TTY, then answers) or non-interactively `docket
task answer <task-id> [text] [--field name=value]... [--decline]` — a bare `text` fills a
single-property question, `--field` names each property of a richer one.
`POST /escalations/<id>` on the service, the MCP `resolve` tool and Telegram
`/answer <escalation-id> <option>` resolve through the same path, so every answer is audited and
screened by the same input policy hook whichever surface sent it.

## 4. File reference

**Hand-editing.** Docket writes its JSON atomically: a file lock, a `.bak` of the previous
version, and a `0600` replace. If a file is later unreadable, docket restores it from `.bak` and
keeps the bad copy as `.corrupt`. Your editor does not take that lock, so **hand-edit only while no
`docket` process (`docket run`, `docket start`) is running.** For files marked *no*, use the command instead.

### Global (`~/.docket/config/` and `~/.docket/state/`)

| File | Format and key fields | Written by | Read on the live path by | Hand-edit |
|---|---|---|---|---|
| `state/fleet.json` | `agents[{id}]`, `bindings[{agentId,channel,peerKind,peerId}]`, `security{isolationMode,sandboxBackend,networkMode,profile,readOnly}` | init, `setup sandbox`, `setup profile`, `setup notify bind` | isolation and network mode (`isolationMode`, `networkMode`), the sandbox backend, the fleet profile, read-only jail grants (`readOnly`), Telegram auth (`bindings`) | careful. Use commands where they exist. |
| `config/docket-providers.json` | `providers{<name>: kind: provider document}` (fields in "Provider catalog" above) | `setup provider add/remove` | endpoint resolution (`baseUrl`, `dialect`, `auth`, `models[].id` and any declared `contextWindow`/`maxTokens`) | via `setup provider add/remove/export`. Malformed entries are named by `docket setup`. |
| `state/provider-models.json` | `providers{<name>: {observedAt, models{<id>: {contextWindow, maxTokens, estimateRatio, estimateRatioAt}}}}`: the limits each registered provider's `/models` published, `null` where it published none, and the ratio of the endpoint's token count to docket's estimate that the model's last turn measured on its first call, with its date | `setup provider add`, the daily `docket start` sweep, and each turn that made a call (the ratio) | endpoint resolution: a model's limit when its provider document declares none; the first request of a turn is estimated with the ratio | no. Delete it to forget what was observed. |
| `config/docket-models.json` | `default`, `roles{role: provider/model}`, `rankAnchors{economy,standard,premium}` | `setup model set/preset/reset` | policy resolution for agents following policy; `economy`/`standard` back `modelClass` cheap/strong | yes, but prefer `setup model set`. A malformed entry is skipped on the live path and named by `docket setup`. |
| `config/pods/<pod>/roles/<name>.yaml` + `.md` | the role's authored short form (fields in §3.4) | `pod update <file>` | tool narrowing, handoff budget, gate contract on every hop; templates at provisioning | by hand, or `pod update <file>` |
| `config/prompts/<layer>/<name>.md`, and the pod's own `config/pods/<pod>/prompts/<layer>/<name>.md` | a `kind: prompt` document: YAML front matter (`kind`, `name`, `version`, `layer`, `for`, and optional keys such as `modelClass`, `inputs`, `output`, `tests`), then the prompt's text | `pod update <dir>` (its `prompts/`), or by hand | every hop: a `hop/<role>` prompt for the Implementer and Reviewer and `compaction/history` (§2); the nearest scope that holds the name wins. An `identity/<role>` prompt of a built-in or starter role is the member's `SOUL.md` (rebuilt by `pod reset` and by `pod update` with no argument, which `pod update <dir>` leaves to you) and the identity layer of the hop's prompt manifest | by hand, or `pod update <dir>`; `docket pod validate` checks each file, `docket pod test <layer>/<name>` runs its tests |
| `config/pods/<pod>/applied.lock` | `{"items": [{kind, name, version, scope, path, applied, sha256}]}`: one item per file the last `pod update <dir>` applied | `pod update <dir>` | `pod show`, which reports drift when an applied file no longer matches its `sha256` | no |
| `config/policies/*.yaml\|json` | one policy per file (§3.6) | `docket setup`, init, you | every tool call, task enqueue and hop output | **yes, this is the intended interface** |
| `config/docket-mcp-servers.json` | `servers[{name,command,args,env,timeout,kind,tools,lifetime}]`, plus `pins` (each server's tool definitions as first loaded) and `pending` (changed ones held back) | `setup mcp add/remove/accept` | every turn | via command |
| `config/services.json` | `services[]`, one entry per `kind: service` document: `name`, `baseUrl`, `auth{header,value}` (the value a `${secret:<name>}` reference, never the token), `hosts`, `timeout`, `idempotencyHeader`, `operations[{name,method,path,params,body,access,response}]` (`response: {items, fields}` cuts a JSON answer to the objects of the list at the dotted path `items`, keeping only `fields`; no match, the whole answer) | `setup service add/remove` (also `--from-openapi`) | every turn: each operation becomes a tool `svc__<service>__<operation>`; a pod's own `services/` overlay wins by name | via command. `setup service list` shows the header and secret names, never a value. |
| `state/workspaces/pods/<pod>/records.sqlite` | SQLite, WAL: one table per declared set, with the implicit columns `_id`, `_at`, `_task`, `_session`, `_step`, `_updated_at` | `pod update` (creates a table or adds a column, never removes one) and the record tools `rec__<set>__add`/`update` | `rec__query`/`rec__export` in a hop, `docket pod records`, `GET /pods/<pod>/records` | no. Read it with `docket pod records`; the file is the pod's data and `pod export` does not carry its rows. |
| `config/docket-exporters.json` | `exporters{<name>: kind: exporter override}` — only the keys you changed (`enabled`, `endpoint`, `privacy`/`share`, `contentMaxChars`, `events`) over the built-in | `setup export enable/disable/privacy/add/remove` | the export pipeline at the start of every turn: which destinations run, and at what level (§3.14) | via command. A hand edit that widens `privacy` skips the confirmation and the `exporter.privacy` audit entry. |
| `state/exporters-health.json` | `{<name>: {exported,dropped,failed,…}}` | the export pipeline, after every turn | `setup export show`, `setup` | no |
| `config/docket-channels.json` | `channels{<name>: kind: channel override}` — only the keys you changed (`enabled`, `capabilities`, `on`, `content`, `actors`, `config`, `secret`) over the built-in | `setup notify enable/disable/privacy/add/remove` | `docket setup notify flush`, `docket start`'s sweep and a foreground `docket run`, each after their own work: which channels run, and how much they carry (§3.15) | via command. A hand edit that widens `content` skips the confirmation and audit entry. |
| `state/channels-health.json` | `{<name>: {delivered,failed,lastOk,lastError,…}}` | every notify flush (`setup notify flush`, the service's sweep, `docket run`), after each delivery attempt | the next flush, which carries the counters on; no command prints it | no |
| `state/notify-state.json` | `{<dedupe-key>: version}` plus an `expiring` list | every notify flush, saved before delivering | the next flush, so an unchanged item is not sent again | no |
| `state/inbox-cursor.json` | `{"next": "<iso timestamp>"}` | a plain `docket inbox` call | the next plain `docket inbox` call's `doneSince` filter | no |
| `state/service-options.json` | `{port, bind, interval, telegram, tokenFile}`: only the options ever given to a `docket start` without `--foreground`; delete it to forget them (a saved `--telegram` has no other way off) | `docket start` (not `--foreground`), once the service answers | the next `docket start` (not `--foreground`), `docket setup` | no |
| `token` (at the top of `~/.docket/`) | the bearer token, 0600 | the managed `docket start`, when no `--token-file` was given | the service, which reuses it on every restart; your HTTP clients | no. Delete it to rotate. |
| `state/docket-routines.json` | `routines{"<pod>/<routine>": {seen, lastSlot}}` | `docket start` sweep, after it enqueues a routine's task | the next sweep (which slots are due), `docket pod routine list` | no |
| `state/quota.json` | `pods{pod: [[epoch, tool], …]}`: one pair per send of the last day | a `send` call that ran | the quota check of a `limit:` policy (§3.6), `docket status` | no |
| `state/prompt-tests.json` | `results{model: {<prompt sha256>: {prompt, result, cases, failed}}}` | `docket pod test` | `pod test` (a recorded result is not rerun) and model selection, which refuses a model that failed a prompt in a role's `floor` | no. Delete it to forget the results. |
| `state/reviewed-repos.json` | `repos{codebase: {pod: [{digest, code, date, items}]}}`: the sets of repository commands you approved | `docket init`, `pod update` and `docket run`, once you approve the repository's commands (at the prompt or with `--accept <code>`) | the check that those commands were already approved | no |
| `state/docket-telegram-offset.json` | `{"offset": N}` | the Telegram bot | the bot's next poll | no |
| `state/corrections/<pod>.jsonl` | one JSON record per line (`ts, project, kind, taskId, role, text, source`): a `REQUEST-CHANGES` text or a declined answer, redacted and cut to 4000 characters | a reviewer's `REQUEST-CHANGES`, a declined question | `docket task show` and `GET /pods/<pod>/corrections` | no |
| `state/secrets.json` / `state/secrets.meta.json` | `{NAME: value}` / `{NAME:{added_at,rotated_at}}` | `setup provider add/rotate/remove`, `setup secret set/remove` | endpoint key lookup (after env); a `${secret:<name>}` reference in a service's `auth` when the call runs | no |
| `state/port-allocations.json` | `allocations{pod: base}`, 100 ports each from 3000 | pod create/delete | implementer env `DOCKET_PORT_BASE` | no |
| `state/docket-runs.json` | `runs[{id,source,project,state,taskIds,…}]` | every dispatch | `docket task list`, `/runs` | no. Finished runs are pruned after `TRACE_RETENTION_DAYS` by the `docket start` sweep and `docket task prune --traces`. |
| `state/docket-conversations.json` | `conversations[{id,agentId,peerId,topic,status,…}]` | Telegram | Telegram channel | no |
| `state/sessions/<key>/session.json` | `sessionKey`, `created`, `updated`, `messages[]`, `usage{inputTokens,outputTokens,cachedTokens,cacheWriteTokens,turns}`, `usageByDay` | every turn | every turn (history, compaction) | no. A finished task's sessions are deleted `TRACE_RETENTION_DAYS` after it ended, by the `docket start` sweep and `docket task prune --traces`; a live task's never. |
| `state/sessions/<key>/compactions/<seq>.json` | `{sessionKey, at, range, replaced[], summary, promptSha256}`: the messages one compaction replaced in `session.json`, byte for byte, and the summary that stands for them; `seq` counts up from 1 | each compaction that replaced messages | nothing reads it back; the `session_compaction` trace event names it | no. It goes with the session directory, and the purge above. |
| `state/traces/<pod>/<session>.jsonl` | one event per line `{ts,session_id,agent_role,event_type,payload}` | every turn | `docket task trace`, `docket status`, `/traces`; each record also reaches the enabled exporters as it is written | no. `docket task prune` prunes after `TRACE_RETENTION_DAYS`. |
| `state/approvals/<id>.json` | `{token,project,role,action,state,created,expiresAt,context}` (a gated call adds `call`, `rationale`, `options`) | gated calls | the approval wait | no. Answer with `docket task answer <escalation-id> --option ...`. Resolved records are pruned after `TRACE_RETENTION_DAYS`. |
| `state/escalations/esc-<id>.json` (+ `settled/`, `_seq.json`) | one `Escalation` (`id,task,pod,kind,prompt,options,state,resolution,seq,…`); a settled record moves to `settled/` | every pause: gated call, consult, `input` step, gate, changed check | `docket inbox`, `GET /escalations`, `docket task answer`, the claim that applies an answer | no. `docket start`'s sweep deletes settled records after `TRACE_RETENTION_DAYS`. |
| `state/consult-parked/<q-id>.json` | the question a `consult` asked, with its options | a pod hop's `consult` | dispatch, once, when it parks the task | no. Dispatch removes it; the task's escalation keeps the question. |
| `state/audit.log` (+ `.1`), `state/audit.head` | JSONL `{seq,ts,user,pid,action,detail,prev_hash}`; the head file holds the last `seq` and hash | every mutating command | `docket log`, `docket log verify` | **never.** It breaks the hash chain. |

**Built-in provider documents** ship in the wheel at `templates/providers/NN-<name>.yaml`
(`anthropic`, `openai`, `google`, `openrouter`, `ai-gateway`, `groq`, `mistral`, `deepseek`,
`xai`, `cerebras`, `together`, `ollama`, `lmstudio`, `local`), not under `~/.docket/`. The
catalog merges them with `docket-providers.json`, nearest-wins by name — a global write under a
built-in's name overrides that document but inherits its presets unless set
explicitly.

**Built-in exporter documents** follow the same pattern at `templates/exporters/NN-<name>.yaml`
(`otel-collector`, `jaeger`, `langfuse`, `honeycomb`, `phoenix`), every one `enabled: false` at
`privacy: minimal`. `docket-exporters.json` stores only what you changed on top of one.

**Built-in channel documents** follow the same pattern at `templates/channels/NN-<name>.yaml`
(`console`, `desktop`, `webhook`, `command`, `ntfy`, `email`, `telegram`); only `console` ships
`enabled: true`, and every one carries `content: minimal`. `docket-channels.json` stores only
what you changed on top of one.

### Per agent (`~/.docket/state/workspaces/projects/<pod>-<role>/`)

`.docket-meta.json`, with the main keys and what uses them (every key, and every pod setting with
its default, is in [`docket-meta.spec.md`](../specs/data/docket-meta.spec.md)):

| Key | Used for | Set by |
|---|---|---|
| `model` | the model this agent calls; every policy change re-resolves it | `setup model set`, `preset`, `reset` |
| `role`, `pod`, `blueprint` | tool narrowing, gate, pipeline choice (the Lead's `blueprint`) | provisioning |
| `codebase`, `workDir`, `workspaceKind` | the directories tools may touch; verify cwd (a dispatched task uses its own worktree) | provisioning |
| `verifyCmd` | the mechanical gate after this member's hop | `pod set verify`, `--verify` |
| `budgetTokens`, `paused`, `pausedReason` | pod budget and auto-pause, **Lead only** | `pod set budgetTokens`, `run --resume` |
| `maxReworkCycles`, `turnTimeoutS`, `verifyTimeoutS` | pod dispatch, **Lead only** | `pod set` (§3.3) |
| `approvalMode`, `approvalExpiryHours` | unattended posture for a gated call (`wait`/`park`/`refuse`); how long a parked approval stays open before it expires and denies, **Lead only** | `pod set approvalMode/approvalExpiryHours` (§3.15) |
| `inputExpiryHours` | how long a parked *question* (`waiting_input`) stays open before it expires to `blocked`, **Lead only** — a separate knob from `approvalExpiryHours`, default 72 | `pod set inputExpiryHours` (§3.15) |
| `taskFolder` | `shared` (default) or `own`, **Lead only**, on a pod that works in a folder: `own` gives each task a fresh empty folder under the home, its tools' only root and the jail's, removed when the task ends. Refused at claim and by `docket pod check` while the jail does not run | `pod set taskFolder` |
| `memory` | `on` (default) or `off`, **Lead only**, any pod kind: `off` records nothing from tasks, composes no pod-memory section and drops the built-in `## Memory` instruction line from prompts; stored entries stay | `pod set memory` |
| `portRangeStart`, `portRangeCount`, `scratchDir` | Implementer environment `DOCKET_PORT_BASE/COUNT`, `DOCKET_SCRATCH_DIR` | provisioning |
| `sessionKey`, `projectKey` | the base session key; dispatch builds its own per-task session key | provisioning |
| `templateVersion`, `kind`, `scope`, `stack`, `name`, `description`, `created` | informational. `stack` and `name` fill templates at provisioning | provisioning |

The Markdown files are covered in [§2](#2-how-the-files-reach-a-running-agent) (what reaches the
model) and [§3.2](#32-change-what-an-agent-is-told) (what to edit, and what overwrites it). Only
the Lead has `TASK_LIST.json`, the pod queue. Change it with `docket task add` and
`docket task retry`, never by hand while a dispatch holds a claim.

Two stores hold a customer's conversation text and are bounded by age. The sessions of a task that
ended (`done`, `failed` or `cancelled`) more than `TRACE_RETENTION_DAYS` (30) ago are deleted by the
`docket start` sweep and by `docket task prune --traces`; a task that has not ended keeps its
sessions at any age, and so do sessions that belong to no task (a direct `docket run`, an operator
chat). Task records are kept forever unless you set `TASK_RETENTION_DAYS`: the same sweep and
command then delete a finished task's record, its worktree and its sessions once it ended that many
days ago, and `GET /tasks/<pod>` stops listing it. It is off by default because a plan of record
(such as Tack) follows the queue by `updatedSince` and a deleted task raises no change; turn it on
only when the plan of record has read a task's final state well inside the window. `audit.log` is
never swept.

---

## 5. Sharp edges

Each one is a reason to check a setting's effect instead of assuming it
([ADR 0008](adr/0008-configuration-contract.md) is the configuration contract).

- **`WORKFLOW_AUTO.md`, `HEARTBEAT.md` and `TOOLS.md` are not in the prompt** (§2). Edit
  `INSTRUCTIONS.md`, `SOUL.md` or `MEMORY.md`.
- **Your prompt text belongs in `INSTRUCTIONS.md`.** It is operator-owned (docket never writes
  it), composes right after `SOUL.md`, and survives `pod set verify` and `pod update`; generated files
  are re-rendered wholesale by `docket pod update` when a template or archetype changes
  (`--dry-run` shows the diff, `docket setup` flags stale members).
- **A skipped file is silent on the live path, but `docket setup` names it.** An invalid
  model-policy entry or pod overlay role never crashes a fleet — the loader
  skips it — and `docket setup` reports each one with pod (when applicable), file, key and reason
  (a broken *policy* file instead fails closed at evaluation, §3.6). Run `docket setup` after hand-editing
  any registry.
- **A live `warn`/`redact` policy hit is recorded in the audit log** (`docket log`, actions
  `tool.warn`, `tool.redact`), not in traces — so `docket task trace`/`docket status` won't show it.
- **A running service keeps the exporters it started with.** A process reads them once
  (§3.14), so `docket setup export enable`, `disable` and `privacy` reach the service only after
  `docket stop` and `docket start`, and that includes **narrowing**: until then, it keeps sending
  at the old level. Restart it after any change to what leaves.
- **A destination gets only what was captured while it was allowed to.** Prompts, replies and
  tool output are recorded only while an enabled exporter grants them (§3.14), so a wider level
  cannot send an earlier session's conversation, and `preview --level conversation` on that
  session says so.
- **`docket pod delete` keeps an unmerged branch.** Teardown deletes each task branch
  `docket/<pod>/<taskId>` when it is merged into your current branch; an unmerged one is kept and
  the command to remove it is printed.

---

## 6. One home per client

docket is built for one operator. There is no tenant, no per-client login and no hosted control
plane. Someone who works on several clients' repositories gets separation the way the design gives
it: one `DOCKET_HOME` per client, so a client's pods, queue, secrets and service live in a directory
of their own. This section says exactly what that separates and what it does not.

Everything docket owns resolves under `DOCKET_HOME`, which is `~/.docket` unless the environment
sets it ([§1](#1-what-an-install-creates), `src/docket/kernel/home.py`). Two directories sit under
it: `config/`, what you author, and `state/`, what docket writes while it runs. Point the variable at
another directory and every command, and every service started from that shell, reads and writes
that directory instead:

```sh
export DOCKET_HOME=$HOME/docket-homes/client-a      # a new, empty home
docket init                                         # in the client's repository
docket setup provider add anthropic                 # this home's providers and secrets
```

### What a separate home separates

| What | Where it lives in the home |
|---|---|
| Which pods exist, and their roles and settings | `state/fleet.json`, `state/workspaces/projects/<pod>-<role>/`, `config/pods/<pod>/` |
| Each pod's task queue | `TASK_LIST.json` in the Lead's workspace under `state/workspaces/projects/` |
| Pending questions and approvals | `state/escalations/`, `state/approvals/` |
| Stored secrets and the provider catalog | `state/secrets.json`, `config/docket-providers.json` |
| The audit log, a hash chain that makes a deleted or altered entry evident | `state/audit.log`, `state/audit.head` |
| Traces, sessions, pod memory and records | `state/traces/`, `state/sessions/`, `state/workspaces/pods/<pod>/` |
| Task worktrees (the files of a running task) | `state/workspaces/projects/<pod>-implementer/tasks/<taskId>` |
| Where traces and notifications go, and at what level | `config/docket-exporters.json`, `config/docket-channels.json` |
| Guardrail policies, model policy, MCP servers, declared services | `config/policies/`, `config/docket-models.json`, `config/docket-mcp-servers.json`, `config/services.json` |
| The service's bearer token, and the options a managed service was started with | `token` at the top of the home, `state/service-options.json` |
| The running service itself: one HTTP service reads and writes one home, the one it was started with | `state/serve.pid` |

So a pod, a task, an answer, a secret or an audit entry of one client is absent from another
client's home, and a client's HTTP clients hold that client's token and reach that client's service
only. A client's `docket log` shows that client's actions and nothing else.

### What it does not separate

Two homes on one machine are two directories of one user. Nothing below is isolated by a home.

- **The machine and the user account.** Every docket process runs as you. A home's files are
  `0600` and its directories `0700` (§1), which stops other accounts and does not stop another
  process of yours, a coding assistant included, from reading a different client's home. If a
  client's material must not be readable by your own account's processes, use a separate account or
  a separate machine; docket does not add that.
- **The filesystem outside the homes.** A repository belongs to no home. A pod's `.docket/`
  directory is in the repository, and its task branches `docket/<pod>/<taskId>` are made in the
  repository. Nothing in a home knows about another, so registering one repository in two homes
  gives it two sets of pods and branches that do not know of each other.
- **The model endpoint.** A home names the providers it uses, but two homes that name the same
  endpoint share its limits and its queue: a local server with one slot serves one request at a
  time, for whichever home asked. Homes that use the same hosted key share that account's limits.
- **Credentials in your shell.** A provider key is looked up in the process environment first and
  in the home's stored secrets after (`src/docket/models/catalog.py`). A key you `export` reaches
  every home started from that shell, whatever each home stored.
- **Environment overrides of a path.** `TRACES_DIR`, `POLICIES_DIR`, `APPROVALS_DIR`,
  `CORRECTIONS_DIR`, `RUNS_FILE` and the other path variables of the
  [Environment Variables](commands.md#environment-variables) table move one directory out of the
  home. If one is exported, every home started from that shell shares that directory. Leave them
  unset when you use several homes.
- **Ports.** A service listens on a TCP port of the machine, 7331 unless `--port` says otherwise,
  and two services cannot share one. Each home also hands its pods a block of 100 ports for the
  Implementer's dev servers (`DOCKET_PORT_BASE`), counting up from 3000 *per home*
  (`state/port-allocations.json`), so two homes give two pods the same range. Run the dev servers
  of two clients at once and they collide.
- **The service manager.** `docket start` without `--foreground` installs one user unit named
  `docket-serve.service` (a LaunchAgent on macOS), whatever home it serves; a second home started
  that way replaces the first home's unit. Give each extra home its own foreground service and its
  own supervisor:

  ```sh
  DOCKET_HOME=$HOME/docket-homes/client-b \
    docket start --foreground --port 7402 --token-file $HOME/docket-homes/client-b/token
  ```

  The service reads the home it was started with for every request. A foreground service is
  stopped with a signal (Ctrl-C), or with `docket stop` in a shell whose `DOCKET_HOME` is that home,
  because the service is found by that home's `state/serve.pid`. `docket stop` also turns off the one
  managed unit, whichever home the unit serves, so do not mix managed and foreground services.

### Using several homes

Keep each client's `DOCKET_HOME` in that client's shell setup (a shell function, a per-directory
environment file) so a command never runs against the wrong home. Check which one a shell is on
before a command that writes: `echo $DOCKET_HOME`. A client that drives docket over HTTP (the loop
in [`contracts/operator-v2/`](contracts/operator-v2/README.md)) needs that client's port and token
and nothing else.
