# docket documentation

**docket runs AI agents unattended, under your rules, on the record.** A repository's `.docket/` directory
names the roles, the order they work in, the gate after each step and the rules no agent may cross.
`docket init` turns it into a team (a *pod*), each member in its own workspace; `docket run` takes a
queued task through the pipeline, one real model turn per step; and every decision a gate makes
lands in a hash-chained audit log.

Because each of those is a file, the combinations are yours: a plan-build-review team, parallel
reviewers, a builder and a reviewer on different providers, a pipeline that routes on an outcome,
loops back a bounded number of times or stops to ask you. A pod does not have to work on code:
three of the four team shapes work in a plain folder. One Implementer behind a real check is the
measured baseline; the other roles are what you add when the work needs them
([the measurement](AGENT-TEAMS.md#what-the-roles-were-measured-to-do)).

docket works beside your coding assistant: the assistant helps you in your session, docket runs a
team on queued tasks. It is a Python CLI that owns the agent turn loop itself and talks to any
endpoint that speaks the OpenAI chat-completions format or Anthropic's Messages API, hosted or
local. `docket run` works a queue from your terminal with no background service; `docket start`
adds one when you want the queues worked unattended.

<p align="center">
  <img src="assets/hero.gif" alt="Animated diagram of the four pod shapes docket ships (build, respond, operate and routine): a task moves from role to role through each shape's gates, one reviewer sends the work back for rework, one step waits for a person, and every action passes one checkpoint that writes the audit log" width="720">
</p>

> [!WARNING]
> **docket is early-stage / beta software.** What these guides describe is implemented and
> automated-test-backed, but not QA-hardened in production. Expect rough edges and breaking
> changes between versions, and **verify anything important against your own install**. Token
> counts are docket's own measurement and docket shows no dollar figure; see
> [Known limits](#known-limits) below.

## Start here

1. **[Quick start](QUICK-START-DOCKET.md)**: install, register a model, create the team from a
   recipe, run one governed task, read the record, then export the team and make it yours.
2. **[Agent teams](AGENT-TEAMS.md)**: the model behind it. Roles as data, pods per project,
   blueprints and recipes, and what each gate does during a dispatch.
3. **[Configuration](CONFIGURATION.md)**: every file docket creates, what reads it on the live
   path, and the customization recipes: models, instructions, roles, pipelines, policies, tools,
   unattended runs, and keeping the team in the repo.
4. **[Leaving work running](UNATTENDED-RUNS.md)** and **[Delegating](DELEGATING.md)**: a first
   night with nobody watching, and handing work over from the conversation you are in.

## Guides

| Doc | What it covers |
|-----|----------------|
| [Quick start](QUICK-START-DOCKET.md) | Ten minutes from install to a governed run, then the customization loop |
| [Agent teams (pods)](AGENT-TEAMS.md) | The core model: project pods, the roles, blueprints, recipes and real pipeline dispatch |
| [Configuration](CONFIGURATION.md) | Every file, globally and per project: what it controls, what reads it, and recipes for customizing agents, roles, pipelines, policies, tools and trace exporters |
| [Recipe library](recipes.md) | The shipped recipes (teams, jobs for a folder pod, policy packs, methods), what each brings and its README, generated from the recipes themselves |
| [Command reference](commands.md) | Every command with syntax, options and examples, generated from the CLI |
| [Models, gateways and harnesses](MODEL-GATEWAYS.md) | Hosted providers, OpenRouter and Vercel AI Gateway, other OpenAI-compatible endpoints, and what "compatible" does not promise |
| [Security](SECURITY-SIMPLE.md) | The layered model: the always-on tool-call gate, policies, high-risk command classes, approvals, the audit log, and what trace export lets leave the host |
| [Leaving work running](UNATTENDED-RUNS.md) | The five things that go wrong overnight (an unread question, a false "done", no token cap, a dead service, the morning review), with the command and setting for each |
| [Delegating from a conversation](DELEGATING.md) | Queue and answer work from a coding assistant over MCP or from the chat bot, and what each can and cannot do |
| [Writing a plan-of-record client](contracts/operator-v2/README.md) | The loop a client runs on API 6, step by step, with a fixture-backed body per step |
| [Troubleshooting](troubleshooting.md) | Common issues and fixes |
| [Decision records (ADRs)](adr/) | One reasoned architectural decision per file |

Requirements live in [`../specs/`](../specs/); [CONTRIBUTING](../CONTRIBUTING.md) explains how a
feature is specified before it is built.

---

## The commands you use most

```bash
# The team
docket init                                      # this directory -> a Lead + Implementer pod
docket pod recipes                               # the shipped recipes: teams, jobs, policy packs, methods
docket init --recipe secure-build                # ... plus a recipe (or your own under ~/.docket/config/recipes/)
docket pod validate                              # check every document under ./.docket/
docket pod update [--dry-run]                    # apply ./.docket/ (or a recipe name or directory) to the pod
docket pod export                                # write the pod's own scope back to ./.docket/
docket pod roles                                 # every role: built-in, starter, yours

# Work
docket task add "<task>"                         # queue a task
docket pod plan                                  # what would run, without running it
docket run                                       # take the pending tasks through the pipeline, now
docket start                                     # hand a service to the OS: it works every pod's queue
docket stop                                      # turn that service off

# What needs you
docket inbox                                     # every pod's waiting or blocked tasks and pending approvals
docket task answer <task-id>                     # see and settle what one task waits on
docket setup notify enable desktop               # be told when something needs you (console alone tells nobody)
docket setup notify enable ntfy --set topic=t    # the same, on your phone

# The record
docket task list                                 # one row per task
docket task trace <task-id> --tail               # one task's session, step by step
docket log && docket log verify                  # gate decisions, then check the hash chain
docket pod show myapp-implementer                # one member's effective configuration, with where each value came from
docket status                                    # the queue, the last run, measured tokens
docket setup export list                         # trace destinations (OpenTelemetry, Langfuse) and what each shares
docket setup export preview langfuse             # what one would receive, before anything is sent

# Models and keys
docket setup provider add local http://127.0.0.1:8081/v1 --model m --ctx 32768 --max-tokens 4096
docket setup model preset local                  # or anthropic | openai | google | openrouter | ai-gateway
docket setup model set implementer <provider/model>
docket setup provider add openrouter --credential <key>   # stored once, never written into a workspace

# Health
docket status --all                              # every pod at a glance
docket setup [--fix]                             # what this machine is missing, and repairs
```

The full surface is in the [command reference](commands.md).

---

## Where things live

The team lives in your repository; everything else docket owns is under `~/.docket/`
(`DOCKET_HOME` moves it), split into `config/`, what you author, and `state/`, what docket writes
while it runs.

```
<your repo>/.docket/                  # the team's configuration of record: commit it
├── pod.yaml                          # kind: pod: members, settings, the pipeline file
├── roles/<name>.yaml                 # kind: role: what a kind of agent is and may not do
├── pipeline.yaml                     # kind: pipeline: who works, in what order, behind which gates
├── policies/*.yaml                   # kind: policy: what is forbidden or needs a person
├── prompts/<layer>/*.md              # kind: prompt: the text a step or an identity is built from
├── skills/<name>/SKILL.md            # instructions an agent reads on demand
└── .schemas/                         # JSON Schemas for editor autocompletion (export writes them)

~/.docket/
├── config/                           # providers, models, MCP servers, services, exporters,
│                                     # channels, global policies and skills, your recipes,
│                                     # and pods/<project>/: a pod's own overlay
└── state/
    ├── audit.log                     # the hash-chained record (docket log verify)
    ├── secrets.json                  # stored credentials (0600), referenced by name
    ├── traces/  sessions/  approvals/  escalations/
    └── workspaces/
        ├── pods/<project>/           # the pod's memory, records and cache; workdir/ for a folder pod
        └── projects/<project>-<role>/    # one isolated workspace per pod member,
                                          # with tasks/<task-id>/: one git worktree per task
```

No workspace is shared between projects. Every file, and which of them reach a model, is in
[Configuration §1](CONFIGURATION.md#1-what-an-install-creates) and
[§2](CONFIGURATION.md#2-how-the-files-reach-a-running-agent).

---

## Known limits

Read these before trusting docket with anything consequential.

**Scope**

- **Beta, single-operator software.** One machine, one operator: no tenants, no hosted
  scheduler, no claim about large deployments. If you need hosted,
  multi-tenant execution, docket is the wrong tool; if you want a board or a UI, point Tack (or
  your own consumer) at docket's read API, because docket does not ship one.
- **A pipeline is a list of steps with bounded routes** (`on`, `until`, `when`, `run`,
  `parallel`), not a general graph. The four blueprints (`build`, `respond`, `operate`, `routine`)
  are code, so a new team shape beyond them is a recipe, and a recipe against a real model is
  proven by running it. Nothing in `.docket/` is applied without an operator command.
- **Unattended work runs only while the service does.** `docket start` installs the service in
  your operating system's service manager (a systemd user unit on Linux, a LaunchAgent on macOS),
  which restarts it after a crash and starts it again at login. A host with neither, such as a
  container, runs it in the foreground, and it stops with your terminal. A sleeping or powered-off
  machine runs no routine and no queue.
- **Nothing merges by itself.** Every task ends on a branch with its diff, evidence and trace, and a
  person merges it; an autonomy level changes who is asked during the run, not that.
- **A check is as good as what it tests.** A task ends when its check passes, so a wrong change the
  check does not catch ends `done`. On the eval tasks no Reviewer caught a defect the check had let
  through ([Agent teams](AGENT-TEAMS.md#what-the-roles-were-measured-to-do)).

**Models**

- **Compatible HTTP, not provider SDK parity.** docket speaks non-streaming HTTP in two dialects:
  `/chat/completions` with function tools (`openai-chat`, used by gateways and OpenAI-compatible
  endpoints) and Anthropic's `/v1/messages` (`anthropic-messages`, used by the built-in `anthropic`
  provider). A text-only endpoint can answer text turns but cannot complete tool-dependent work.
  Google documents its Gemini compatibility layer as beta, which the built-in `google` document's
  preset note says, and a model registered by hand against Anthropic's compatibility layer gets no
  prompt caching ([Models, gateways and harnesses](MODEL-GATEWAYS.md)).
- **Small models vary.** A small local model varies run to run and calls tools less reliably. A
  small context window (16k to 32k tokens) is still the honest test of a configuration: it turns a
  silent context problem into a loud failure.

**Isolation and the record**

- **Without the jail, the network is open.** `docket init` turns isolation on where it detects
  Landlock (Linux) or Seatbelt (macOS); the jail then has no network unless
  `docket setup sandbox network open` grants it, and verify commands and pipeline `run:` steps run
  in the same jail. On a machine with no backend, or after `docket setup sandbox off`, `bash` runs
  on the host and reaches the network. `fetch` reads only the hosts a pod lists; a folder pod with
  no list reads any public host, and only while the jail runs.
- **The jail's `none` network has no loopback.** A check that opens a local TCP port fails under
  Landlock or Seatbelt; a Unix socket, the Docker backend or a wider pod network are the ways out
  ([Troubleshooting](troubleshooting.md#a-test-that-opens-a-local-port-fails-the-gate-under-the-jail)).
- **The audit log is tamper-evident, not tamper-proof.** One predecessor link survives rotation,
  so deleting the log is visible, not impossible.
- **MCP tools are writes unless the operator says otherwise.** Nothing can prove a remote tool is
  read-only, so a server left at the default reaches no read-only role. `--kind read` is an
  operator assertion. Stdio servers re-spawn per turn, always jailed while isolation is on.
- **Telegram is not a chat.** Three verbs (`/status`, `/delegate`, `/answer`) and an inert
  `/wire` handshake, no free-text conversation, and a notification never carries a control that
  decides.

**Usage and counters**

- **Tokens are measured; dollars are not.** `docket status` reports measured tokens and no
  dollar figure at all. The pod's budget gate (`budgetTokens`) counts measured tokens.
- **Metrics counters are not monotonic.** They count what current storage holds, so audit rotation
  and trace retention can drop them. Do not alert on `rate()` over them.
- **Cancellation is cooperative.** `cancel requested` is durable immediately and a running `bash`
  command is killed, but a tool handler already executing may finish before its result is
  discarded at the next safe checkpoint.

Read [SECURITY.md](../SECURITY.md) before exposing a service, and
[COMPATIBILITY.md](../COMPATIBILITY.md) before relying on a model endpoint or MCP server.

---

## Contributing to docs

1. **Accurate over comprehensive.** Every example runs against the current CLI; the terminal
   output shown was captured from a real run.
2. **User-focused.** Answer "how do I…" and link to the [command reference](commands.md) for detail.
3. **One owner per fact.** Adapter versions live in [COMPATIBILITY.md](../COMPATIBILITY.md),
   requirements in `specs/`, decisions in `adr/`.

Questions: `docket --help`, or the [Quick start](QUICK-START-DOCKET.md).
