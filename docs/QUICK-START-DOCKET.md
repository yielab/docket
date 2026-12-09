# Quick start: from install to a governed run in ten minutes

docket runs AI agents unattended, under your rules, on the record. You define a team in files: a `.docket/`
directory next to your code names the roles, the order they work in, the gates between them and
the rules they cannot cross. This page builds a coding team and takes you from nothing to one
governed run, then shows how to make the team yours. The terminal output shown is what docket printed, captured through a pipe, so it
carries docket's plain voice (`ok`, `->`, `!`); on a terminal the same lines read `✓`, `→`, `⚠`.
Paths, ids, hashes and token counts differ on your machine.

> [!WARNING]
> **Beta / early-stage software.** The steps work and are test-backed, but expect rough edges
> and breaking changes between versions. Verify results against your own install, and treat
> every token count as docket's own measurement, not a provider's bill.

**You need:** Python 3.11+ with its `venv` module (on Debian and Ubuntu:
`sudo apt install python3-venv`), Git, Bash, curl, and one model endpoint that supports tool calling: either
the OpenAI chat-completions format or Anthropic's Messages API (the built-in `anthropic`
provider). Nothing to install for the sandbox: `docket init` turns isolation on when this machine
has Landlock (Linux 5.13 or newer) or `sandbox-exec` (macOS). When it has neither, isolation
stays off, `init` says so, and an agent's shell commands run directly on your machine.
`docket setup sandbox off` turns it off, `docket setup sandbox backend docker` chooses Docker. See
[Workspace isolation](SECURITY-SIMPLE.md#workspace-isolation-on-where-the-machine-can-jail-the-sandbox-for-the-agents-shell).
The route below uses a local model on `127.0.0.1:8081` (llama.cpp, vLLM,
LM Studio, Ollama all work); a hosted provider is a one-line variant in step 2.

**Words this page uses:**

- A **pod** is the team of agents attached to one repository (or, for the non-code team shapes,
  one folder): its members, its rules and its task queue.
- A **role** is what one member is and may not do: the **Lead** plans and never edits, the
  **Implementer** changes the code, a **Reviewer** or vetter reads the change and approves it or
  sends it back.
- A **pipeline** is the ordered list of steps a task goes through. Each step run on a task is a
  **hop**: one real model turn by one member.
- A **gate** is the check that decides whether a task moves on after a hop (a verify command's
  exit code, a reviewer's verdict) or whether a tool call may run at all (your policies).
- An **escalation** is a pause that waits on a person: an approval for a gated tool call, or a
  question an agent or a pipeline step asks you. `docket inbox` lists them.
- A **memory convention** is a note about the repository that an agent proposes to keep for later
  tasks. It waits in `docket inbox` until you approve or refuse it
  (`docket pod memory approve <id>`).

---

## 1. Install

Homebrew:

```bash
brew tap yielab/docket-cli https://github.com/yielab/docket
brew trust yielab/docket-cli            # Homebrew 7 loads a third-party tap only once trusted
brew install docket-cli
```

Or the version-pinned installer, which needs no `sudo`. It downloads and verifies
`https://github.com/yielab/docket/releases/download/v0.3.0-beta.1/docket-v0.3.0-beta.1.tar.gz`
before extracting; it never installs from a moving branch:

```bash
curl -fsSL https://raw.githubusercontent.com/yielab/docket/v0.3.0-beta.1/install.sh \
  | DOCKET_VERSION=0.3.0-beta.1 bash
export PATH="$HOME/.local/bin:$PATH"
docket --version
```

`docket --version` prints the version as `0.3.0b1`: the same release, in Python's spelling. The installer
reports the sandbox as off; that is before `docket init`, which turns it on in step 3.

To upgrade, rerun the installer with the new version number in place of 0.3.0-beta.1. If the new
install fails, the previous one keeps working.

---

## 2. Register a model

docket never guesses an endpoint, so the first thing to do is tell it which model to use. Run
`docket setup`: it prints a checklist of what is configured and what is missing, and on a
terminal asks for the missing model endpoint first. Answer `local` for a server on this machine:

```text
$ docket setup
  (the wordmark)
x model endpoint      no key for anthropic (ANTHROPIC_API_KEY)  docket setup provider add <name>
- notifications       console only (nobody is told)             docket setup notify enable desktop
- sandbox             off; backend found: landlock              docket setup sandbox on
- shell completion    not enabled                               docket setup shell zsh
- background service  not running                               docket start
Provider [local] (also anthropic, openai; all: docket setup provider list): local
```

Without a terminal, register the endpoint in one command:

```bash
docket setup provider add local http://127.0.0.1:8081/v1 \
  --model local-model --ctx 32768 --max-tokens 4096
```

```text
ok Provider local - http://127.0.0.1:8081/v1 - model local-model
ok Installed 1 baseline policy
ok lead -> local/local-model, implementer -> local/local-model
-> Next: docket setup
```

`provider add` probes the endpoint before anything else is written, stores a readable
`kind: provider` document (`docket setup provider export local` prints it) and applies the
provider's preset, so every role resolves to `local/local-model`. Without a preset the built-in
role policy would still route the Lead and Implementer to a hosted model you may have no key
for; `--no-preset` skips it and `docket setup model preset <name>` applies one later. Run
`docket setup` again: the `model endpoint` line now starts with `ok` and names the roles' models.

An endpoint registered without a credential gets the `local` model profile, which cuts one tool
result at a small share of the context window you gave with `--ctx`, so a small-context server
needs nothing more. `DOCKET_TOOL_MAX_OUTPUT_CHARS` (default 30000 characters) only lowers that cap
further.

**Hosted provider instead?** Export its key under the name `docket setup` prints for it and name
the provider; the preset is applied for you. A key typed as `--credential <key>` works too, and
stays in your shell history:

```bash
export ANTHROPIC_API_KEY=...             # or OPENROUTER_API_KEY, OPENAI_API_KEY, ...
docket setup provider add anthropic      # or openrouter, openai, google, ai-gateway, ...
```

The preset gives each role a model: with `anthropic`, the Lead runs on claude-haiku-5-5 and the
Implementer and the vetter on claude-sonnet-5-5. `docket setup model` shows the table and
`docket setup model set <role> <provider/model>` pins one role.

Fourteen providers ship as documents (`docket setup provider list`); `anthropic` speaks
Anthropic's Messages API, the others the OpenAI chat-completions format. Mixed setups, gateways
and per-role overrides are in [Models, gateways and harnesses](MODEL-GATEWAYS.md).

---

## 3. Create the team

Now create the pod for one repository. Go to the repository and start from a shipped recipe, a
ready-made set of roles, rules and a pipeline. This one adds a read-only security vetter to the
default Lead + Implementer pod and binds a three-step pipeline with a verify gate:

```bash
cd ~/code/myapp
docket init --recipe secure-build
```

No repository at hand? Make the one this page uses, a function with a bug and a test for it:

```bash
mkdir -p ~/code/myapp && cd ~/code/myapp && git init
printf 'def add(a, b):\n    return a - b\n' > calc.py
printf 'from calc import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n' > test_calc.py
git config user.name "Your Name" && git config user.email you@example.com   # when git has no identity yet
git add . && git commit -m "A calculator with a bug"
```

```text

docket - apply plan myapp <- .../templates/recipes/secure-build
A read-only security vetter gates the Implementer's change behind an explicit APPROVE, with one bounded rework cycle.
  roles 1 · policies 1 · members 1 · pipeline secure-build · plugins 0 · skills 1 · settings 0
  [add] role: security-vetter
  [add] policy: require-approval-secret-writes.yaml
  [add] skill: security-review
  [add] member: security-vetter
  [add] pipeline: pipeline.yaml
ok Applied 5 change(s) to pod 'myapp' from .../templates/recipes/secure-build.

docket - pod myapp
ok Pod created - 3 members - sandbox on (landlock, network none)

  lead -> implementer -> (reviewer)

MEMBER                 ROLE             MODEL
myapp-lead             lead             local/local-model
myapp-implementer      implementer      local/local-model
myapp-security-vetter  security-vetter  local/local-model

! Nothing notifies you beyond this console - docket setup notify enable desktop
- next steps: docket pod show - docket pod add reviewer
-> Next: docket setup
```

The pod is named after the directory (`myapp`), and each member's id is the pod name plus its
role. The first `init` on a machine also creates the shared foundation (global state, baseline
policies). Every later `init` creates one pod for one repository, and from then on every command
run inside that repository finds its pod by where you stand; outside it, pass `--pod <name>`. The
first line says whether the sandbox is on. The flow line draws the pod's route (a role the pod
lacks is shown in parentheses), and the lines after the table are what still needs your
attention: here, how you will be told when a task needs you (step 7). With no model endpoint
registered (step 2), a line `x No model endpoint - docket setup provider add <name>` leads that
zone.
Two other ways to start:

| You have | Run | You get |
| --- | --- | --- |
| nothing yet | `docket init` | the lean default: `myapp-lead` + `myapp-implementer`, no gates beyond the built-in ones |
| a `.docket/` committed next to the code | `docket init` | that team, validated before anything is provisioned and applied after; an error names the file and field and provisions nothing |
| a shipped or local recipe | `docket init --recipe secure-build` (`docket pod recipes` lists the shipped ones; a recipe directory works too) | the recipe applied onto the default pod |

This page builds a code team (the `build` shape). A pod does not have to work on code:
`docket init --blueprint respond`, `operate` or `routine` creates a team that works in a plain
folder; the four shapes are described in [Agent teams](AGENT-TEAMS.md).

Give the Implementer a real check, its verify command. A non-zero exit fails the task instead of
letting it advance:

```bash
docket pod set verify "python3 -m pytest -q" --member myapp-implementer
docket pod plan                       # what would run, resolved against the real roster
```

The verify command runs inside the jail, which has no network, so nothing can be installed
during a task. Install what the command needs first (on Debian and Ubuntu:
`sudo apt install python3-pytest`) and run it once by hand: here it must fail on the bug, not on
a missing tool.

```text
ok Set verify command for myapp-implementer: 'python3 -m pytest -q'
-> Next: docket pod show

docket - plan myapp
  source  bound pipeline (hash 45f7aaf31d1f...)

Pipeline: secure-build
  1. plan  myapp-lead (role lead)
  2. build myapp-implementer (role implementer)   gate: its verify command
  3. vet   myapp-security-vetter (role security-vetter)   gate: approve or send back to build

Limits
  plan clock    5m 00s (default)
  build clock   15m 00s (step)
  vet clock     5m 00s (default)
  rounds        200 (default)
  tool calls    400 (default)
  token budget  none
```

Each numbered line under `Pipeline` is one step: its name, the member that works it (with its
role) and the gate after it. `gate: its verify command` is the exit code of your verify command;
`gate: approve or send back to build` is the vetter's verdict, which can send the task back to
`build`. `Limits` shows how long each hop may take and where that value comes from, the guards on
model rounds and tool calls, and the pod's token budget (none yet).

---

## 4. Run a task

Queue work, then run the pipeline once. Each hop is one real model turn that spends tokens, so
running is always explicit (`docket run --dry-run` prints the plan and starts nothing):

```bash
docket task add "Fix calc.add so it returns the sum of a and b"
docket run
```

```text
-> 1 pending task - lead -> implementer -> security-vetter
ok task-6e046891-e910 done - 3 hops - 48s
ok 1 done - 36.3k tokens (35.1k in - 1.2k out)
-> Next: docket status
```

The first line is the banner: how many tasks will run and the route they take. Each task gets one
line, with its short id, its hops and how long it took; the next line is the total, which names
only the counts that are not zero (`1 done`, or `1 done - 1 failed`). The token count is measured,
and docket shows no dollar figure. A hop whose member has no verify command gets one note under
its task line (`no verify command for <member>: the gate was skipped`). On a terminal the run also
narrates itself on stderr: `▶ <task id> …` when a task starts, `  ▶ <hop> …` as each hop starts,
and `  ✓ <hop> <time> · <tokens>` as it ends, which replaces the start line (`--progress` asks for
them through a pipe, where they read `-> <task id> ...`, `  -> <hop> ...` and
`  ok <hop> <time> - <tokens>`). When a task fails, waits for you or is blocked, `run` adds one `⚠` line
after the total and before `→ Next:` if only the console channel is on
(`! Nothing notifies you beyond this console - …`), and that warning is step 7's subject. An agent may also stop to ask you a question instead of guessing; the task then waits as
`waiting_input`, `docket inbox` shows the question with its id, and `docket task answer <id>
--option <option-id>` answers it so the next `docket run` continues the task.

What happened, hop by hop:

1. **Lead** read the task and wrote a plan. It has no `write`, `edit` or `bash` tool, so it
   cannot touch the code.
2. **Implementer** worked in the task's own git worktree on its own branch, made the change, and the
   verify command ran. A failing command ends the task as `failed` with a `verification_failed`
   event; it never reaches the vetter. `docket task retry <id>` puts a failed task back in the
   queue: the step that failed runs again, with its verify command, and the steps before it are
   kept.
3. **security-vetter** reviewed the diff read-only and ended its reply with `APPROVE`.
   `REQUEST-CHANGES` would have sent the task back to the Implementer once, then failed it.

The change lives only in the task's worktree until you merge its branch:

```bash
docket task diff <id>                     # what the task changed, against the commit it started from
git worktree list                         # the task's worktree, on its own branch
```

<p align="center">
  <img src="assets/isolation.png" alt="Real terminal output: the Implementer's workspace and model, isolation on, the task's git worktree on its own branch beside a clean main checkout, and the one-line fix living only in the worktree" width="760">
</p>

---

## 5. See what happened

Every run leaves a record on this machine that you can read without trusting the model's own
summary: the task's state, its trace (every model call, tool call and token count, in order) and
the audit log (every gate decision, hash-chained so an edit or deletion shows):

```bash
docket task list                          # the queue: id, state, priority, description
docket task show <id>                     # one task's whole story: hops, runs, worktree, what may ask you
docket task trace <id> --tail             # that task's session, step by step (Ctrl-C stops watching)
docket log                                # every gate decision and operator action
docket log verify                         # the audit chain hashes clean
docket pod show myapp-implementer         # the effective configuration, with where each value came from
```

`docket pod show <member>` ends with where the team's configuration came from; `drift: no` means
it still matches what was applied:

```text
  Pipeline: bound pipeline (hash 45f7aaf31d1f...)
  Network: none (default); jailed tool calls have no network
  Config source: .../templates/recipes/secure-build (digest ec69082e5924..., drift: no)
```

This record stays on the machine. To read it in a tool you already run, such as Langfuse or an
OpenTelemetry collector, turn on one of the built-in exporters. By default it sends only the
run's structure (model and tool names, timing, token counts, pass or fail), and
`docket setup export preview` shows exactly what would leave before you enable it:

```bash
docket setup export list                     # five built-in destinations, all off
docket setup export preview langfuse         # what it would receive from your latest session
docket setup export enable langfuse          # asks for the key, checks the endpoint, then turns it on
```

Sharing prompts and replies is a separate, confirmed step
([Configuration §3.14](CONFIGURATION.md#314-export-traces-to-opentelemetry-or-langfuse)).

A policy gate looks like this when it fires. `docket pod check` asks docket what it would do with
a command before an agent tries it; it is a dry run and writes nothing:

```bash
docket pod check 'git push origin production' --role implementer
```

```text
docket - check myapp
  hook    pre_tool_call
  role    implementer
  text    git push origin production
  result  ask
  reason  matches high-risk action class 'prod-deploy': Production deploys and release pushes
```

`result  ask` means the call needs a person's approval before it runs. In a `docket run` from a
terminal, docket shows the request and asks you in place; you can also answer it from anywhere
with `docket task answer <escalation-id> --option approve_once` (or `deny`), over HTTP, MCP or
Telegram. Left unanswered, the wait times out and the call is denied, with an
`approval.deny ... channel=timeout` audit line. Unattended, the task parks as `waiting_approval`
instead (step 7). Until someone approves, the command does not execute: the audit log carries
`tool.ask` and the trace records the call with `executed: false`:

<p align="center">
  <img src="assets/governance.png" alt="Real terminal output: the policy dry-run answers ask; the Implementer's git push origin production parks the task for approval under the prod-deploy class; the audit log shows tool.ask, the trace shows the denial with executed false, and the chain verifies clean" width="760">
</p>

---

## 6. Make it yours

So far the team lives in docket's home on this machine. To change it and keep it with the code,
write it back next to the code, edit it, check it, apply it. This is the whole customization
loop; every file starts with `kind:` and validates before anything is written:

```bash
docket pod export                   # writes ./.docket/ (refuses a non-empty one without --force)
find .docket -type f | sort
```

```text
.docket/pipeline.yaml
.docket/pod.yaml
.docket/policies/require-approval-secret-writes.yaml
.docket/roles/security-vetter.md
.docket/roles/security-vetter.yaml
.docket/.schemas/pipeline.schema.json
.docket/.schemas/pod.schema.json
.docket/.schemas/policy.schema.json
.docket/.schemas/role.schema.json
.docket/skills/security-review/SKILL.md
```

Three edits most teams make first. Each is one file:

**A rule.** `.docket/policies/no-curl.yaml` — live on the next tool call once applied:

```yaml
kind: policy
name: no-curl
appliesTo: [implementer]
when: {matches: '\bcurl\b'}
then: ask
message: curl needs approval
```

**The route.** `.docket/pipeline.yaml` — who works, in what order, behind which gate, with how
much rework. Add `model: cheap` to a step to run that hop on the cheap tier only:

```yaml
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

**A role.** `.docket/roles/security-vetter.yaml` plus its Markdown. `cannot` is the only
capability statement: a tool listed there is absent from the role's turn, not merely discouraged:

```yaml
kind: role
name: security-vetter
model: strong
cannot: [write, edit, bash]
verdict: [APPROVE, REQUEST-CHANGES]
instructions: security-vetter.md
```

Then:

```bash
docket pod validate                  # every document under .docket/, invalid files first
docket pod update .docket --dry-run  # the plan: add / replace / skip per item
docket pod update .docket            # writes it; a second run plans every item skip
git add .docket && git commit -m "Add: the myapp agent team"
```

With the rule and the route above, the plan reads:

```text
docket - apply plan myapp <- .docket
  roles 1 · policies 2 · members 2 · pipeline secure-build · plugins 0 · skills 1 · settings 0
  [skip] role: security-vetter
  [add] policy: no-curl.yaml
  [skip] policy: require-approval-secret-writes.yaml
  [skip] skill: security-review
  [skip] member: implementer
  [skip] member: security-vetter
  [replace] pipeline: pipeline.yaml
  [skip] setting: verify
```

`docket pod update` applies the directory; `docket start` and routines never read it. `docket
run` picks up what changed in the pod's recorded `.docket/` before it dispatches, and asks first
when a command that runs on this machine changed (off a terminal, or on a no, the pod keeps the
version you allowed). `docket pod show` shows `drift: yes` once the directory moves on from what
was applied. A policy in the repo can only add restrictions: it accumulates with your
global policies under most-restrictive-wins.

**Add one thing later.** A recipe does not have to be a whole team. `docket pod recipes` lists
the shipped ones: teams, policy packs that change no roster, a test-first method, and record sets
for a routine pod. `docket pod update git-safety` adds three guardrail policies and nothing else;
`docket pod update tdd` swaps the route for a test-first one. Apply what you need, then
`docket pod export --force` writes the merged team back to `.docket/` for the commit.

Pod-level knobs are one command each: `docket pod set budgetTokens 500000`,
`docket pod set allowCommands uv,tox`, `approvalMode refuse`, and, on a pod with no bound
pipeline, `maxReworkCycles 2` (a pipeline bounds its own rework with `max` on the routing step).
To give one agent your own words, create `INSTRUCTIONS.md` in its workspace, the `Workspace:`
path `docket pod show myapp-implementer` prints; docket composes it into that member's prompt
and never overwrites it. The file-by-file reference, with what reads each file, is
[Configuration](CONFIGURATION.md). `docket pod roles` lists every role, `docket pod recipes`
every recipe, and [Agent teams](AGENT-TEAMS.md) explains both.

---

## 7. Run unattended

**First, give docket a way to reach you.** The only channel on by default is `console`, and
console sends nothing: it is the terminal you are already looking at. Unattended, a gated call
**parks** its task and waits, silently, until you run `docket inbox` or the approval expires
(after 24 hours by default) and the task fails. The health report of `docket setup --fix` counts
a home with pods and no
delivering channel as a critical issue, `docket start` prints the warning, and `docket init` ends
its attention lines with `! Nothing notifies you beyond this console`, a line `docket run` repeats
after a run that left a task failed, waiting or blocked. The one shortcut: `init` run from a terminal with a desktop session asks
`Enable desktop notifications now? [Y/n]` and, on yes, turns `desktop` on and sends a test
notification so you see it work. Otherwise, pick the channel you need:

```bash
docket setup notify enable desktop                        # this machine: a native notification, nothing to configure
docket setup notify enable ntfy --set topic=<private>     # your phone: the ntfy app, one topic, no account
docket setup notify enable telegram --chat <chat>         # your phone, and you can also answer from it
docket setup notify test desktop                          # one synthetic event, so you see it before you need it
```

`desktop` needs only a desktop session on the host running docket. `ntfy` reaches you anywhere;
pick a topic nobody can guess, since the public server shows it to anyone who does (a
notification carries `content: minimal` by default: pod, task and state, nothing more).
`telegram` is the one channel off this machine that can also *decide* (`/answer`); `enable
telegram --chat <id>` also stores the bot token (`--token`, else `TELEGRAM_BOT_TOKEN` in the
environment, else a hidden prompt on a terminal) and binds every pod's Lead to that chat.
`webhook` and `command` wire anything else (Slack, n8n, a pager); `email` notifies and never
decides.

**Then turn on the background service.** `docket run` works the queue once, from your terminal.
The service works every pod's queue on its own: each sweep (every 30 seconds by default,
`--interval`) runs every pod's pending tasks, and a pod's routines (`docket pod routine list`)
queue their tasks when they are due.

```bash
docket start                              # the service, on 127.0.0.1:7331 by default
docket task add "Update the changelog"    # queued now, run by the next sweep
docket inbox                              # everything across every pod that needs you
docket stop                               # turn it off
```

`docket start` returns as soon as the service answers; it does not hold your terminal. It writes a
user unit (systemd on Linux, a LaunchAgent on macOS), and your system keeps the service running
after you close the terminal and after a crash. It comes back after a reboot when you log in, and on
Linux with nobody logged in once you run `loginctl enable-linger` (`docket start` says so while that
is off). Before it serves, it names what it is about to run (for example
`will run 3 pending tasks in app-dev`). Its log is `journalctl --user -u docket-serve -f` on Linux
and `~/.docket/logs/service.log` on macOS.

`docket stop` turns the service off and deletes the unit, so it does not come back. A bare
`docket start` brings it back as it was: the options you gave (`--port`, `--bind`, `--interval`,
`--telegram`, `--token-file`) are saved in docket's home, `docket setup` shows them, and an option
you give again replaces its saved value. The bearer token that clients of the HTTP API send is kept
in `~/.docket/token` unless you name another file with `--token-file`, and a restart reuses it;
delete the file to get a new one. `docket start --foreground` runs the service in the terminal
instead and blocks (for a debugger, or a supervisor of your own); a host with neither systemd nor
launchd does the same and says so.

A gated call hit by an unattended sweep does not hold anything up: the task **parks** as
`waiting_approval` and the service moves on. `docket inbox` lists every task and approval that
needs you, each with the command that moves it forward (`--peek` reads without advancing its
cursor). Answer it like any other approval: `docket task answer <id> --option approve_once` or
`--option deny` (also over HTTP, MCP or Telegram). The service pushes what changed to every
enabled channel after each sweep, `docket run` once when it finishes, and
`docket setup notify flush` does it by hand. Prefer a hard failure over a parked task, in CI for
example? `docket pod set approvalMode refuse` fails the task at once instead, naming the tool and
the policy that asked.

The service also serves an HTTP API on the bound address, including `POST /dispatch/<pod>` for CI.
`docket start --telegram` also polls docket's own Telegram bot, which understands three commands
(`/status`, `/delegate`, `/answer`); it is not a chat and only replies. A push to your phone comes
from the `telegram` channel you enabled above. Webhooks and the run registry are in the
[Configuration guide](CONFIGURATION.md).

---

## Before trusting it with more

Start with the lean pod and add a reviewer or vetter once a concrete quality gate
justifies the extra turns. Give the Implementer an objective check with `docket pod set verify`, so
advancement blocks on an exit code rather than on how confident the prose sounds. Keep using
`docket run` by hand before you turn on `docket start`, and set a budget cap first
(`docket pod set budgetTokens 500000`; over it, the task is left blocked and the Lead
paused). Read the run, the trace and the audit chain before accepting a consequential change.
Keep docket behind your own boundary: `docket start` binds loopback and does not terminate TLS.

## Where next

- [Agent teams](AGENT-TEAMS.md): roles, pods, blueprints, recipes and how a run is gated
- [Configuration](CONFIGURATION.md): every file docket creates, what reads it, the
  customization recipes by use case, and trace export with its privacy levels
- [Security](SECURITY-SIMPLE.md): the layers, the approval channels, the audit log
- [Command reference](commands.md) and [Troubleshooting](troubleshooting.md)
- Issues: https://github.com/yielab/docket/issues
