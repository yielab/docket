# docket — run AI agents unattended, under your rules, on the record.

```text
██████╗  ██████╗  ██████╗██╗  ██╗███████╗████████╗
██╔══██╗██╔═══██╗██╔════╝██║ ██╔╝██╔════╝╚══██╔══╝
██║  ██║██║   ██║██║     █████╔╝ █████╗     ██║
██║  ██║██║   ██║██║     ██╔═██╗ ██╔══╝     ██║
██████╔╝╚██████╔╝╚██████╗██║  ██╗███████╗   ██║
╚═════╝  ╚═════╝  ╚═════╝╚═╝  ╚═╝╚══════╝   ╚═╝
 delegate  ·  cap  ·  verify  ·  record
```

[![CI](https://github.com/yielab/docket/actions/workflows/ci.yml/badge.svg)](https://github.com/yielab/docket/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-green.svg)](https://www.python.org/)
[![Specs: validated](https://img.shields.io/badge/specs-validated-success.svg)](specs/)

**Give docket a task and the command that proves it done. It works on its own git branch, stops at
its token budget with its work kept, parks any question until you answer from wherever you are, and
ends at a branch you merge. Every action passes your rules, and every decision lands in a log you can
verify.**

docket owns the agent's loop, so every tool call goes through one checkpoint: `git status` runs,
`git push origin production` waits for your approval, anything a policy forbids is refused. Where
Linux Landlock or macOS Seatbelt is available, `docket init` turns on one jail for the shell, your
check and the tool servers, with the network closed. It runs on your machine with your model, hosted
or local in a 32k window. The team is files in your repository.

[Website](https://yielab.com/docket) · [Documentation](docs/README.md) ·
[Quick start](docs/QUICK-START-DOCKET.md) · [Recipes](docs/recipes.md) ·
[Security](SECURITY.md) · [Changelog](CHANGELOG.md)

> [!WARNING]
> docket is beta software. Core contracts are spec-first and test-backed, but the
> project has not been hardened against large deployments or adversarial public-host workloads.
> Expect breaking changes between beta releases and verify consequential outcomes yourself.

## Built for runs nobody watches

| When nobody is watching | What docket does | Limit |
| --- | --- | --- |
| The run stalls on a question | The question is parked as an escalation and the rest of the queue goes on; you answer from the terminal (`docket task answer`), over HTTP, from an MCP client or from Telegram | Without a notification channel you learn of it at `docket inbox`; an approval left unanswered expires (24 h by default) and the task fails, never silently approved |
| The agent says "done" when it is not | A task ends when its check passes (`verify` in `pod.yaml`, a task's `doneWhen`), not when the agent says so | A check that a wrong change passes lets it through |
| Tokens are spent without a cap | Budgets per step, task and pod; at the cap the task ends as `budget`, with its work and a report | docket measures tokens, not money; the request in flight can pass the cap |
| The process dies silently | `docket start` hands the service to the operating system, which restarts it; `docket inbox --since` shows what finished, failed or waits | A sleeping machine runs nothing |
| The morning review | Every task ends on a branch with its diff, evidence and trace; you merge | Nothing merges by itself |

[Leaving work running](docs/UNATTENDED-RUNS.md) is the setup for a first night, one setting per row.

## Where work comes from

| From | How | Read |
| --- | --- | --- |
| The conversation you are in | A coding assistant reaches `docket start --mcp`: `delegate` queues the task, `inbox` shows what waits, `resolve` answers it. Or the Telegram bot: `/delegate`, `/status`, `/answer` | [Delegating](docs/DELEGATING.md) |
| A board | A plan of record drives the HTTP API (API 6): Tack does, and `packages/docket-linear/` is a client that polls Linear (run once against a real workspace) | [Writing a client](docs/contracts/operator-v2/README.md) |
| The terminal | `docket task add`, then `docket run`, or the background service works the queue | [Quick start](docs/QUICK-START-DOCKET.md) |

## How it works

```text
┌──────┐   ┌─────────────┐   ┌────────┐   ┌──────────┐   ┌───────────┐
│ Lead │──▶│ Implementer │──▶│ verify │──▶│ Reviewer │──▶│ you merge │
└──────┘   └─────────────┘   └────────┘   └──────────┘   └───────────┘
plans      edits on its own  your test    approves or    nothing lands
           git branch        command      sends it back  until you do
═════════════════════════════════════════════════════════════════════════════
 CHECKPOINT  every tool call of every agent:  allow  ·  ask a person  ·  deny
═════════════════════════════════════════════════════════════════════════════
 hash-chained log  ·  a trace of every call  ·  tokens measured
```

| Concept | What it is |
| --- | --- |
| **Pod** | The team attached to one repository (or, for work with no repository, one working directory): its members, rules, task queue and the git worktrees its agents work in. `docket init` creates it; inside the repository you never type its name. |
| **Role** | What an agent is, what it is told and which tools it lacks. A reviewer without a write tool *cannot* write; it is not merely asked not to. |
| **Pipeline** | Who works a task, in what order, and the gate after each step: the exit code of your verify command or of an independent verifier, or a reviewer's `APPROVE` / `REQUEST-CHANGES`. A step closes with a structured handoff (summary, verdict, files changed) that is all the next step reads. A pipeline can route on an outcome, skip a step on a condition, run a command, or stop and ask you. |
| **Policy** | A rule checked on every tool call, by every agent: allow it, ask a human, or deny it. |
| **Recipe** | A ready-made job, policy pack or method added with one command: a research team with a search service (`research`), rows from a folder of documents (`extract`), a source watched on a schedule (`watch`), test-first (`tdd`), a policy pack for git or for secrets (`git-safety`, `secrets-guard`). |

Day to day:

| Command | Does |
| --- | --- |
| `docket init` | creates the team |
| `docket task add "…"` | queues work |
| `docket run` | takes the next task through the pipeline |
| `docket status` · `docket inbox` | where things stand, and what needs you across every team (`status --all`) |
| `docket task answer` | settles whatever a task waits on, an approval or a question |
| `docket start` · `docket stop` | hand a background service to the operating system, which works every pod's queue and runs routines unattended; turn it off |

Autonomy is a setting per task (`docket task add --autonomy L3|L4|L5`), and the model is a setting
per role:

```text
  L3                       L4                        L5
  a person validates       a person is asked only    nobody waits: a call that
  everything               for a call that needs     needs approval is refused
                           approval                  and you are told
  ◀── more control ───────────────────────────── more autonomy ──▶
```

docket is not an agent framework you program and not an interactive pair-programming assistant: it
runs the team your files describe, beside the coding assistant you already use. It has no web UI of
its own; `/status.json` and `/metrics` feed your own board. Agents use only the tools a role
allows: read, search and edit files, shell commands (background processes stop when the turn ends),
`fetch`, which reads a web page as text, and the MCP servers, record sets and declared services the
pod names. A team that works in a folder reads any public host while the jail runs; every other team
reads only the hosts you allow, and a private address is always refused. A `fetch` whose URL
carries a value the team read from the folder asks you first. Web search is a declared
service too: `docket setup search searxng` gives a pod's researchers a local SearXNG to query.
A team that works in a folder can give each task a folder of its own (`taskFolder: own`, with the
jail on) and keep no memory between tasks (`memory: off`); a rule can compare an argument of a
call (`when.args`), and a task can shorten the deadline of its own approvals.

## What a team can do

A pod does not have to work on code. `docket init --blueprint <shape>` creates one of four shapes.

| Shape | Team | Flow | Status |
| --- | --- | --- | --- |
| `build` | Lead, Implementer, Reviewer | plan → change on a branch behind your tests → review | ✔ run end to end on real repositories |
| `respond` | Lead, Researcher, Writer, Reviewer, Actor | intake → research → draft → review → send | ◐ approve-and-send-once ran on a hosted model against a stand-in service on loopback; no real external service yet |
| `operate` | Lead, Monitor, Operator, Reviewer | watch → propose (approval) → act → review | ○ shape only, not run against a real system |
| `routine` | Lead, Analyst, Writer, Reviewer | compile → draft → review, on a schedule | ✔ ran against the real Hacker News search API |

- The last three work in a plain directory, not a repository. Plain `docket init` is a lean `build`
  team, a Lead and an Implementer; `--pod full` adds the Reviewer.
- One Implementer behind a real check is the measured baseline: on eleven eval tasks the three roles
  passed no more often, at up to twice the tokens. Add a Lead when the plan holds decisions the check
  cannot see, or a Reviewer on another model family when you want a second reading
  ([the measurement](docs/AGENT-TEAMS.md#what-the-roles-were-measured-to-do)).
- A routine creates tasks on its schedule while the background service runs (`docket start`).
- A role cannot send anything outside the machine unless it names a send tool; every send asks a
  person first and is audited. A `respond` pod needs the operator's role overlay to name the
  Actor's send tool; the `outward` recipe adds a daily quota per pod.

## Install

```bash
brew tap yielab/docket-cli https://github.com/yielab/docket
brew trust yielab/docket-cli            # Homebrew 7 loads a third-party tap only once trusted
brew install docket-cli
```

Or use the installer, which needs no `sudo` and is pinned to a release tag: the
[quick start](docs/QUICK-START-DOCKET.md#1-install) has the command. You need Python 3.11+ with
its `venv` module (`python3-venv` on Debian and Ubuntu), Git, Bash, curl and a model endpoint with function tools: the OpenAI chat-completions format, or Anthropic's
Messages API natively (docket marks the prompt cache there). Hosted providers (Anthropic, OpenAI,
Google, OpenRouter, Vercel AI Gateway and others) and local servers (llama.cpp, vLLM, LM Studio,
Ollama) both work.

## Quick start

```bash
docket setup                              # shows what is missing; asks for the model endpoint first
docket setup provider add local http://127.0.0.1:8081/v1 \
  --model local-model --ctx 32768 --max-tokens 4096

cd ~/code/myapp                           # any git repository with one commit
docket init                               # a Lead that plans + an Implementer that edits
docket init --recipe secure-build         # or: that team plus a read-only security vetter

docket task add "Create FIRST_TURN.md containing: governed first turn"
docket run

docket status                             # the queue, the last run, tokens used, what needs you
docket task trace <id>                    # every step the agents took
docket log verify                         # check the hash chain over every decision
```

The change stays in the Implementer's worktree until you merge it. The
[ten-minute quick start](docs/QUICK-START-DOCKET.md) walks the same path with real output.

## Make the team yours

`docket pod export` writes the team into your repository. A plain pod is only `pod.yaml`; each of
the other files appears when the team has one:

```text
.docket/
  pod.yaml                 kind: pod       who is on the team, the pod's settings
  roles/*.yaml             kind: role      what a role may not do, how it is gated, its model
  pipeline.yaml            kind: pipeline  who works a task, in what order, behind which gates
  policies/*.yaml          kind: policy    what always needs a human
  prompts/<layer>/*.md     kind: prompt    the text a hop or an identity is built from, by name
  skills/<name>/           SKILL.md        instructions an agent reads on demand
```

Edit a file, check it with `docket pod validate`, preview the run with `docket pod plan`, apply it
with `docket pod update .docket`, and commit the directory: a plain `docket init` builds the same
team on any machine. [Configuration](docs/CONFIGURATION.md) covers every file and setting; the
[recipe library](docs/recipes.md) shows what each recipe adds.

**Prompts are versioned configuration.**

- The nearest of four places wins: your repository, the pod, your own configuration, then docket's.
- `docket pod update` records each applied file with its SHA-256 in a lock file, and every hop
  records the name, version, SHA-256 and source of each prompt it was built from, so two runs show
  whether a prompt changed.
- A prompt can carry test cases: `docket pod test <prompt>` runs them against a model, and a role
  can refuse a model that failed them.

## See what happened

```bash
docket task trace <id>                    # one task, step by step
docket log --summary                      # tokens per accepted task, and input read from the cache
docket setup export enable langfuse       # or otel-collector, jaeger, honeycomb, phoenix
```

- Both token figures are measured. An exporter sends each run as OpenTelemetry spans: one trace
  per task, a span per hop with its model calls (tokens, cache reads and writes) and tool calls,
  and a span for each pause that waited on a person.
- Nothing leaves your machine until you enable an exporter. Its privacy level decides what does:
  the structure alone by default, up to the full conversation with
  `docket setup export privacy <name> full`. `docket setup export preview <name>` shows the exact
  payload first.

## Known limits

What docket does not do, so you know what to arrange yourself:

- **The sandbox needs a backend.** `docket init` turns it on where the machine has Landlock or
  Seatbelt. Without one, or after `docket setup sandbox off`, an agent's shell commands run on your
  machine and can reach the network.
- **A jailed command has no network, loopback included.** A test that opens a local TCP port fails
  under Landlock or Seatbelt; [Troubleshooting](docs/troubleshooting.md#a-test-that-opens-a-local-port-fails-the-gate-under-the-jail)
  gives the three ways out.
- **Nothing merges by itself.** Every task ends on a branch for a person to merge.
- **The checkpoint covers what docket runs.** Your rules apply to the tool calls docket makes for
  its agents, not to anything else on the machine.
- **The audit log shows tampering; it does not prevent it.** Deleting it is visible, not
  impossible.
- **An exporter shares what you allow.** At `conversation` or `full`, the destination receives
  prompts, replies and tool output, which can include your code.
- **The model must support tool calling.** Agents act only through tool calls, so an endpoint that
  only chats cannot do the work. Small local models call tools less reliably.
- **It runs on one machine for one operator.** There are no tenants and no hosted service; a
  routine fires only while the service started by `docket start` runs here.
- **Tokens are measured; dollars are not shown.** docket reports measured token counts and no
  dollar figure, and a pod's budget limit counts tokens.

The reasoning behind each limit, and the ones that matter less, are in
[Known limits](docs/README.md#known-limits). Read [SECURITY.md](SECURITY.md) before exposing a
service and [COMPATIBILITY.md](COMPATIBILITY.md) before relying on a model endpoint or MCP server.

## Documentation

| I want to… | Read |
| --- | --- |
| Go from install to a first governed run | [Quick start](docs/QUICK-START-DOCKET.md) |
| Leave work running overnight | [Leaving work running](docs/UNATTENDED-RUNS.md) |
| Delegate and answer from a coding assistant or a chat | [Delegating](docs/DELEGATING.md) |
| Drive docket from a board or my own client | [Writing a plan-of-record client](docs/contracts/operator-v2/README.md) |
| Understand roles, pods, pipelines and gates | [Agent teams](docs/AGENT-TEAMS.md) |
| Change any file or setting | [Configuration](docs/CONFIGURATION.md) |
| Write, version and test prompts | [Configuration](docs/CONFIGURATION.md#32-change-what-an-agent-is-told) |
| Send runs to Langfuse or OpenTelemetry | [Export traces](docs/CONFIGURATION.md#314-export-traces-to-opentelemetry-or-langfuse) |
| Pick a ready-made team or method | [Recipe library](docs/recipes.md) |
| Look up a command or flag | [Command reference](docs/commands.md) |
| Connect a hosted or local model | [Models and gateways](docs/MODEL-GATEWAYS.md) |
| Know what the gate enforces | [Security model](docs/SECURITY-SIMPLE.md) |
| Fix a problem | [Troubleshooting](docs/troubleshooting.md) |
| Embed the gate in my own application | [Compatibility](COMPATIBILITY.md) and [`examples/runtime_embed.py`](examples/runtime_embed.py) |

The embeddable runtime ships as a separate package, **`docket-runtime`**, built from this
repository's source and not published to any index. Every guide is listed in the
[documentation index](docs/README.md).

## Contributing

docket is built spec-first and test-first. Start with [CONTRIBUTING.md](CONTRIBUTING.md); the
[roadmap](ROADMAP.md) records current plans and decisions, and [specs/](specs/README.md) holds the
executable contracts. A change to what an agent sees or may do is measured by the eval lane in
[`evals/`](evals/README.md): tasks with hidden checks that run docket with a real model, scored
against a base per commit, and under another team (`--variant`) to measure the roles themselves.

## License

Apache-2.0. See [LICENSE](LICENSE).
