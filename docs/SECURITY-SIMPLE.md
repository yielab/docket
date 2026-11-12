# Security: Layered & Convention-Based

**Philosophy:** Security comes from layered defaults — an always-on tool-call gate, agent instructions, an optional read-only reviewer role, and human git review — so that the common cases are covered without extra commands, and nothing about a run leaves the host until you choose what may.

> **Status / honesty note.** docket runs the agent turn itself (`agent/loop.py`), and every
> tool call an agent makes passes through one chokepoint (`agent/tools/registry.py`'s `dispatch_tool`) before
> it executes, and nothing bypasses it. That
> chokepoint is **always active**: an argument-aware command classifier plus the `pre_tool_call`
> policy hook decide `allow`/`ask`/`deny` for every call; no flag or command turns it off. With
> isolation off (the host has no backend, or you turned it off), a dangerous operation not on the curated allowlist (`rm`, `dd`, `docker`, `systemctl`, an unlisted
> shell interpreter, ...) is routed to **docket's own approval store** and blocks the call until a
> human answers — the same store a pod-dispatch hop held on a pipeline
> `approval` step, or a task a guardrail policy flagged at enqueue, also uses (see "Guardrail
> Policies" below). `git`/`npm` stay on the curated allowlist for usability, so a plain `git push`
> isn't gated by itself — see "Layer 5" below for the argument-aware exception.
> A wrapper does not hide a command: `env rm -rf x`, `xargs rm`, `find -delete` and an `awk`
> program that runs a command ask exactly as `rm` does. **The allowlist is not a containment
> boundary**, though: an allowlisted interpreter (`python3`, `node`, `make`) can write or delete
> anything you can, and `cp`/`mv`/`tee`/`sed -i` are ordinary development writes. Turn the
> sandbox on when the agent's commands must not reach outside the project.
>
> **There is exactly one approval system, and it is answerable from four places** — all
> audit-logged, tagged with the channel that answered: a CLI channel (`docket task answer <escalation-id> --option ...`), a headless HTTP endpoint (`docket start`'s
> `POST /escalations/<id>`), MCP (`resolve`), and
> Telegram (docket's own bot, wired with `docket setup notify bind` — a decision there lands in the same audit
> chain as a CLI one, tagged `channel="telegram"`). The headless channels mean CI jobs and
> automation can vote without a chat account. **Approvals fail closed on timeout** — an in-turn
> "ask" that actually blocks a live tool call (an interactive foreground dispatch, which resolves
> to `approvalMode: wait`) denies itself after 120 seconds with nobody watching; a pre-hop
> `approval` gate (the async, pre-dispatch-level kind) denies after 15 minutes. **An unattended
> pod never blocks on that 120-second wait at all** — `docket start --dispatch`'s sweep and a
> non-interactive `docket run` both resolve an unset pod to `approvalMode: park`:
> the in-turn `ask` is recorded and the task is parked `waiting_approval` immediately, with no
> live wait and no risk of one stuck hop stalling every other pod in the same sweep. A parked
> approval is answered exactly the same way (any of the four channels above), re-runs the same
> hop on a grant rather than skipping ahead, and — left untouched — expires after the pod's
> `approvalExpiryHours` (24h by default) and denies, the identical fail-closed sweep a pre-hop
> gate's pending approval already used; the task then fails `approval_expired`, not
> `approval_denied`, so nobody answering is not read as a person saying no. See "The operator loop" below for how a human actually
> learns a task is waiting.
>
> An "ask" verdict never lets the call run until a person answers. It waits, parks the task, or,
> under `approvalMode: refuse`, is refused with no approval opened. A waiting or parked ask sits in
> docket's own approval store, answerable identically by the CLI, HTTP, MCP, and Telegram channels.
> The Telegram bot itself is inbound-only and never messages a chat first
> (telegram-integration.spec.md's Command-grammar requirements 7-8). Notifications go out only
> through an opt-in `kind: channel` you enable yourself; every channel ships off except your own
> console, which sends nothing (see "The operator loop" below).
>
> A gated call's approval carries a `rationale` (the model's own preceding sentence, screened
> and truncated, so a claim to weigh and not a verified fact) and the options `approve_once`,
> `approve_task` (the identical call for the rest of the task, only for the role that asked) and
> `deny`; `--reason` on an approval answer is
> screened and audited with the answering channel.
> **Workspace isolation** is a
> separate layer on top, **turned on by `docket init` where this host has a backend** (`docket setup
> sandbox status` names it; `docket setup sandbox on|off` records a choice) and consulted by the turn loop: when it's on, every real dispatch hop runs
> sandboxed, and if no backend is usable the
> turn **refuses to run rather than falling back unsandboxed** (an audited `isolation.refused`
> entry — no LLM call, no tool executes). `docket setup sandbox status` reports which state applies.
> Requirements and coverage: "Workspace isolation" below, and
> [`specs/functional/security-gates.spec.md`](../specs/functional/security-gates.spec.md).

---

## The gate and the record, in one screen

Every tool call, built-in or MCP, passes one chokepoint: policy, then a classifier that reads the
whole command line (`git status` passes, `git push origin production` asks), then approval over
CLI, HTTP, MCP or Telegram; the budget is checked before every hop. An unattended pod **parks**
instead of blocking: `docket inbox` shows what needs you, and a `kind: channel` you enable
(`desktop`, `ntfy`, `telegram`, a webhook) tells you. Console alone tells nobody, and
`docket setup` says so. Neither a notification nor a channel ever decides.

The capture in "The operator loop" below shows a parked approval from one real run: the
Implementer's `git push origin production` parked for approval and nothing executed.

The record: every tool call the gate did not plainly allow, every approval granted or denied and
every change to the setup is a line in the audit log, and `docket log verify` checks its hash
chain. `docket task trace <id>` shows a run step by step, each call with whether it executed, and a
`kind: exporter` sends it to OpenTelemetry or Langfuse, structure-only unless you widen it. The limits of each piece are in
[Known limits](README.md#known-limits).

---

## How Security Works (Layered)

### 1. Agents Are Instructed Not to Do Dangerous Things

**A pod member's SOUL.md/AGENTS.md carry short safety lines** (the Implementer's, verbatim):
```markdown
- Never push to main/master without HITL approval; never delete files without explicit instruction.
```
and every member's AGENTS.md `## Red Lines` repeats "Never push to main/master or delete files
without HITL approval" plus the stay-in-this-pod rule. Nothing instructs an agent not to *commit*.

These are **prompt-level constraints**: agents are instructed to follow them. On top of that,
docket's own tool-call chokepoint is always active regardless of the prompt: with isolation off,
non-allowlisted dangerous operations (`rm`, `dd`, `docker`, `systemctl`, ...) require approval
before they run (inside the sandbox only the high-risk classes do) —
see the status note above for who can answer, and for the `git`/`npm` carve-out.

### 2. A Reviewer Can Veto (when the pod has one)

The default pod from `docket init` is lean — Lead + Implementer, **no Reviewer**. Add one with
`docket init --pod full`, `docket init --with reviewer`, or later `docket pod add reviewer`. When present:

- Its role prompt tells it to review diffs "for correctness, security, and requirement fit". There
  is **no fixed checklist** — what it catches is the model's judgment, not a scanner.
- It is **structurally read-only**: its role's `denied_tools` remove `write`/`edit`/`bash` from its
  tool registry, so it *cannot* modify code rather than being told not to.
- Its verdict is the one it declares in its handoff, else the last line of its reply that starts
  with `APPROVE` or `REQUEST-CHANGES`. `REQUEST-CHANGES` sends the task back to the Implementer for
  one bounded rework cycle (default), then fails it; a reply with no such line blocks the pipeline
  like a rejection.

---

## What Engineers Do

### Before Starting Work
**Nothing.** Security is built-in.

### During Agent Work
**Nothing.** The tool-call gate runs on every call; a Reviewer, if the pod has one, reviews
automatically. Answer any pending approvals (`docket task answer <escalation-id> --option approve_once`, or `docket task answer <task-id> --option approve_once`).

### Before Committing
```bash
# 1. Review the diff
git diff

# 2. If looks good, commit
git commit -m "Feature: description"

# That's it.
```

### Optional: Manual Scan (if suspicious)
```bash
# Only if you suspect injection, run:
grep -rn "ignore previous" ~/Sites/myproject/src/

# That's it. No complex tools needed.
```

---

## How Each Layer Works

### Layer 1: Prevention (Agent SOUL.md)
- Agents have constraints written into their identity prompt
- Instructed not to push to main/master or delete files without approval (prompt-level, not
  enforced by the prompt itself — the tool-call gate is what enforces)
- **No code — just instructions**

### Layer 2: Detection (Reviewer verdict, optional role)
- Runs on every dispatched task in a pod that has a Reviewer
- `REQUEST-CHANGES` triggers one rework cycle, then fails the task
- **Model judgment, not a scanner** — keep reviewing diffs yourself

### Layer 3: Engineer Review (Git Diff)
- Engineer reviews diff before commit
- Final human check
- **Simple git diff, that's it**

### Layer 4: Guardrail Policies (Automatic, on real dispatch tasks)
- Policies (`docket pod policies`; docket installs one, `block-destructive`, which asks before
  `rm -r`, `git push --force`, `dd`, a write to `.env` or `.ssh/` and similar) scan text at three
  points in docket's own pod-dispatch pipeline — not a raw Telegram chat, only work that goes
  through `docket task add`, `docket run` or a delegation:
  - **Once**, when a task is added — before it's even added to the queue (`pre_input`).
  - **On every tool call** inside a turn (`pre_tool_call`), beside the command classifier.
  - **On every hop's real reply**, as the pipeline runs (`pre_output`).
- A match can `allow`/`warn` (just logged), `redact` (scrub it before it's stored), `block`
  (reject the task, deny the call, or stop the pipeline where it tripped), or — at enqueue time and
  for a tool call, never for a reply — `require_approval` (routes into the approval store above).
- **Redaction does not depend on a policy.** Every hop's output passes the built-in secret
  redaction before it is stored or handed on, and every trace event passes it before it is written.
  A pod cannot lack it.
- `docket pod policies` to see what's installed, `docket pod check "<text>" --role <role> [--hook <hook>]`
  to dry-run one without touching anything real. Add `--tool <name>` when testing `pre_tool_call`
  against something other than `bash` (the default), so a non-shell tool isn't misclassified
  against the command allowlist.
- **A broken policy file fails closed.** Unparseable JSON, a pattern that doesn't compile as a
  regex, or an unknown action makes that file evaluate as `block` within its readable scope — the
  hook and roles it declares, or every hook and role if the JSON itself won't parse — named to the
  file so you know what to fix. `docket setup --fix` catches this before a live turn does.

### Layer 5: High-Risk Action Classes (Automatic, and argument-aware)
- One small, built-in list of especially consequential patterns, not configurable: money-movement,
  prod-deploy, secret-access (`docket setup sandbox classes` prints all of them).
- **Applied to every tool that acts**, not just `bash`. For `bash`, `agent/tools/registry.py`'s
  `dispatch_tool` classifies the *whole command line* — including every segment behind a
  `;`/`&&`/`||`/pipe — before a call is allowed to run. `git status` is allowed;
  `git push origin production` asks, because the classifier reads the arguments, not just the binary
  name. A `$(...)` holding one plain command (`git -C "$(git rev-parse --show-toplevel)" status`) is
  classified as that command and a plain `${NAME}` is read as text; a backtick, `eval`, `exec`, a nested
  or multi-line `$(...)` and a `${...}` with an operator ask, as does a substitution that builds the
  program, an option or an output path. Any other tool that acts (an MCP or service tool, a `send` tool) asks when its call, or a
  string argument read as a command, matches a class, whatever policies are installed. `write`,
  `edit` and the tools that only read carry no action, so a match there asks nothing: a file's
  content or a `handoff` summary that names Stripe is not a payment.
  A pod's `verifyCmd` and a pipeline `run:` step refuse outright on a match (fails closed, before the
  shell even starts) since they run synchronously with no approver reachable mid-hop. A hop's reply
  is not scanned for a match: what the model says is not an action.
- **What this does NOT do:** lock down network egress. With isolation off, `bash` runs on the host
  and reaches the network through interpreters and package managers on
  the curated allowlist (`python3`, `node`, `git clone`, ...) — the `fetch` tool is
  domain-allowlisted and the *inspectable* path, but not the only one until the sandbox is on
  (`docket setup sandbox on`), whose network is `none` unless `docket setup sandbox network
  open` grants it (with isolation on, verify commands and `run:` steps run in the same jail). It is also scoped to what docket itself dispatches: a
  process started outside docket's turn loop is outside this gate entirely.
- **Only commands are jailed, and only with isolation on.** The command gate above applies to every
  `bash` call; isolation (next section) jails `bash`, stdio MCP servers, and a pod's
  verify commands and pipeline `run:` steps.
  The jail protects the host from writes: only the workspace and the task's worktree are
  writable, and your home directory is not readable from inside (Landlock and seatbelt); Docker
  mounts only the workspace.
  The other built-in tools are not jailed: `fetch` is domain-allowlisted, and
  `write`/`edit`/`read`/`glob`/`grep` are bounded by role denials, policy and path confinement,
  not by a sandbox.
- **What no rule of the command gate can catch.** The gate reads the command line; it cannot read
  what a program does once started. Code handed to an allowlisted interpreter (`python3 -c` with a
  string built by concatenation, `node -e`, `perl -e`, a script written and then run,
  `base64 -d | sh`), a command, flag or argument held in a shell variable (`$R -r build`,
  `git push origin $B`) and a package script whose body docket cannot see (`npm run release`) pass
  the policies unless the binary itself is off the allowlist. With isolation on, the jail contains
  what such code can reach; with it off, nothing does. The always-on
  redaction is a tripwire, not a classifier: it masks fixed secret shapes (provider API keys,
  GitHub and AWS tokens, `*_PASSWORD=`, JWTs, private key blocks, `Bearer` credentials, email
  addresses), not a secret that is spelled out, reversed or encoded.
  `specs/functional/security-gates.spec.md`, "Known limits of the command gate", is the list.
- **A pod can widen its own allowlist** with `docket pod set allowCommands uv,tox`
  (comma-separated) for its own turns only — a high-risk-class binary like `git` or `npm` is
  refused at write time, and an allowlisted-by-pod binary is still redirect-sensitive, so
  `tox > /etc/passwd` still asks. **`approvalMode`** is how a pod chooses what an unattended
  `ask` does: unset, it resolves per caller — `park` under `docket start --dispatch`'s sweep or a
  non-interactive `docket run`, `wait` under an interactive TTY. An explicit `wait` blocks the
  call for the usual 120-second in-turn timeout regardless of caller; `park` records the call and
  parks the task instead of blocking (see "The operator loop" below); `refuse` fails the call
  fast with `approval_unavailable`, the one posture that never gives a human a chance to grant it
  later.

### Acting outside the machine: the `send` tool
- A `send` tool is one that acts outside the machine: it sends a message, submits a form, posts,
  books or asks another agent to act. docket knows it by kind, from the MCP server that declares
  `--kind send` (or `access: send`), or from a declared service's operation (below). The kind is your
  declaration; docket does not inspect what the server's tool does.
- A role holds a `send` tool only when its own `tools` list names it. A role that names one may not
  also hold `fetch` or a tool of a `read` server, and `docket pod validate` and `docket pod update`
  refuse that combination.
- A `send` call always asks a person, whatever a policy says, and a `block` still denies. The
  approver sees the whole call with credentials removed and nothing else. Every other copy docket
  keeps (the trace, the audit log, the inbox, notifications and Telegram) stays redacted, and the full
  call is deleted once the approval is settled.
- Every settled `send` is audited as `tool.send`, allowed or denied.
- A quota caps how many sends a pod makes in an hour or a day. The count rises when a send runs,
  never when one is asked about or refused; past the cap the call is refused, and `docket status`
  shows the count against the limit.
- An agent reached as a tool is a tool call like any other: docket dispatches the call and gates it.
  What that agent does inside its own system is outside docket's enforcement.

### Reaching a service you declared: a document, not a program
A `kind: service` document (`docket setup service add`, or a pod's `services/` directory) turns each
operation of an HTTP API into a tool `svc__<service>__<operation>`. It passes the same gate as every
other tool, and what it may do follows from its method.

- **A write is `send`.** A `GET` is `read` unless declared `send`; `POST`, `PUT`, `PATCH` and `DELETE`
  are always `send`. A `send` operation reaches only a role whose own `tools` list names it, asks a
  person who sees the whole call (credentials removed), is audited as `tool.send`, and counts toward
  the quota of its service: a policy `limit` with `service: <name>` caps all of that service's sends as
  one count.
- **A `DELETE` is approved one call at a time.** Its approval offers `approve_once` and `deny`, never
  "approve for this task". An agent that vets the call before the person is a pipeline step, as in
  the `outward` recipe.
- **The perimeter is the service's host, enforced by docket, not the jail.** The call is made by
  docket's own process, as `fetch` is. A call to any other host, a redirect off the document's hosts
  and a private, loopback or link-local address are refused unless the document lists that host by
  name; a path parameter is encoded, never concatenated; response size and time are bounded.
- **The secret is never seen by the model.** The token is stored once
  (`docket setup secret set <name> --stdin`) and the document holds only `${secret:<name>}`. It is
  resolved when the call runs and goes into the request header alone: not the prompt, the trace or the
  audit log, and it is removed from a response that echoes it. A service whose secret is not stored
  is left out of the turn, with a failed load that names the secret, never a value.
- **A call names its task** (`X-Docket-Task`), so the service can tie it to the work.

What it does not do: OAuth (a header token only), and it does not inspect what the service does with a
call. It has been exercised against a local fake service, not a live third party.

### A pod's records: what the jail can and cannot write
A pod's records are declared tables in one SQLite file,
`~/.docket/state/workspaces/pods/<pod>/records.sqlite`. The record tools (`rec__<set>__add`,
`rec__<set>__update`, `rec__query`, `rec__export`) run in docket's process and pass the gate; no record
tool is `send`, so a record never leaves through them. The file is outside every directory the jail is
given: with isolation on, a command the model runs can neither read nor write it, and `rec__export`
writes only inside the hop's own roots. With isolation off, a shell command is not confined, so do not
treat the file as protected from it. A role that denies `record` loses add and update, and one that denies
`write` loses `rec__export`; a row is outside the project, so denying `write` alone does not stop it. docket fills `_task`, `_session` and `_step` on each row from the hop, never from the model,
so a row can be traced to the task that wrote it; the file itself has no hash chain, unlike the audit
log.

### Workspace isolation (on where the machine can jail): the sandbox for the agents' shell

**`docket init` turns it on when this machine has a backend** and nobody has chosen yet; with no
backend, init says so and tools run on the host. Without it, an agent's `bash` runs on your machine
as you, bounded by the tool-call gate and the policies above but not by a sandbox. To choose
yourself:

```bash
docket setup sandbox on      # needs a backend (below); exits 1 naming the fix if there is none
docket setup                # shows whether the sandbox is on and the backend found
docket setup sandbox off     # back to the host; both commands are audited
```

**What a host needs to turn it on.** One sandbox backend. By default (`auto`) docket uses the one
built into the operating system; nothing needs installing:

| Host | Backend | What it needs |
| --- | --- | --- |
| Linux | Landlock + seccomp (`python -m docket.sandbox.jail`) | a kernel with Landlock (>= 5.13) |
| macOS | seatbelt (`sandbox-exec`) | nothing; it ships with macOS |
| Linux or macOS | Docker, only when chosen with `docket setup sandbox backend docker` | a running Docker daemon (Docker Desktop, Colima or OrbStack on macOS) |

`docket setup sandbox` prints the backend this host offers (`Backend: landlock (kernel 6.14)`) or
what it lacks.

Under Docker the jail is only as capable as its image, `DOCKET_SANDBOX_IMAGE` (default
`alpine:3.20`): a jailed `git commit` needs `git` in the image, and Python work needs `python3`.
`docket setup --fix` checks the image for `git` and warns with the fix.
`DOCKET_SANDBOX_BACKEND=landlock|seatbelt|docker|none` forces one backend. Nothing here is needed while isolation is off.

**A toolchain under your home.** The jail reads the system's directories (`/usr`, `/opt`, ...)
and Python's own prefix, never your home, so a Node installed by a version manager or a pytest
in the user site cannot load inside it, and a gate that needs one fails like a failing test.
Grant it read-only, for every pod:

```bash
docket setup sandbox read add ~/.nvm/versions/node/v22.17.1   # read and run, never write
docket setup sandbox read remove ~/.nvm/versions/node/v22.17.1
```

`add` refuses docket's home, your home itself and any parent of either. A pod's `readOnly`
setting keeps only some of these grants (`docket pod set readOnly none` keeps nothing); it can
never add one, so a repository's team directory cannot widen what the jail reads. Inside the jail
`HOME` is the pod's cache, so a Python tool is best reached through a venv on a granted path.
A command the jail cannot execute exits 126, and the agent's result says so and names this
command, so the trace tells you which grant is missing.

**What it covers, once on.**
- Every `bash` call runs in the jail. Only the agent's workspace, the task's worktree and a
  private temp dir (exported as `TMPDIR`; the shared `/tmp` is not writable) are writable; the
  rest of the host is read-only or absent. The task worktree's git directories are
  writable only where git needs it: `objects`, the linked worktree's own git dir, and the ref
  and reflog directory of the task's own branch (`refs/heads/docket/<pod>/`), so the agent can
  commit on its branch and read the log, but cannot move `main`, a tag or another pod's branch
  (task branches of the same pod share that directory). In a linked worktree that is not a
  docket task, the jail grants no ref write at all: the agent edits files and the caller commits.
  The repository's hooks, config, attributes and `packed-refs` stay read-only on every backend,
  so nothing the jail writes runs later in your own git; host-side git in a task worktree,
  including `docket task diff`, uses the git dirs docket recorded and never reads the
  agent-writable `.git` or `commondir` file, so a planted `core.fsmonitor` or `hooksPath` never
  runs. `tests/integration/sandbox/test_escape_matrix.py` gates every release on Linux and macOS (the
  macOS rows run in CI only).
- **On Linux, a root holding a `.git` directory is refused.** Landlock cannot keep hooks and config
  read-only inside a main checkout, so a jailed command there (for example one rooted at a plain
  repository) exits 125 and runs nothing. Use a git worktree, or choose Docker with
  `docket setup sandbox backend docker`; seatbelt and Docker run there, with the checkout's refs
  writable (it is your own checkout, and the agent commits on its branch).
- Stdio MCP servers always start in the same jail.
- A jailed process sees only `PATH`, the pod's injected variables and your git identity, never
  docket's credentials.
- **It fails closed.** If isolation is on and no backend is usable when a turn starts, the
  turn is refused before any model call and audited as `isolation.refused`; it never falls back to
  running unsandboxed.
- `docket setup sandbox network none` (or a pod's `network: none`) cuts the jail's network. It needs
  isolation on: with isolation off, such a turn is refused, because only the jail can enforce it.

**What it does not cover.** `read`, `write`, `edit`, `glob` and `grep` run inside docket and are
confined to the workspace and codebase by path, not by the jail (symlinks out of those roots are
refused either way). `fetch` runs inside docket under its domain allowlist. A pod's `verifyCmd`
and pipeline `run:` steps run with docket's credentials stripped from their environment: in the
same jail as `bash` when isolation is on (refused when no backend is usable), on the host when it
is off.

### Running unattended: the `lights-out` profile and the external gate

Nobody reads the diff of a run nobody watches, so docket will not start one without the
safeguards that replace that reader:

```bash
docket setup sandbox on
docket setup sandbox network none
docket setup profile lights-out        # or: docket pod set profile lights-out (one pod)
docket status                          # Profile: lights-out, all requirements met
```

- **Refuse, don't degrade.** Under `lights-out` a dispatch refuses each task before its first
  hop unless isolation is on with a usable backend, the jail's network is a recorded `none`,
  every Implementer step has an external gate, no variable docket injects for the pod is
  named in the secret store, a consultation is decided in the turn rather than waiting for a
  person, and the pod does not hold untrusted input, private data and an outward action all at
  once (any two are allowed). The refusal names each fix and is audited as `profile.refused`;
  no model is called. A fresh install is `attended` and nothing changes.
- **An independent verifier, not docket, decides.** An external gate
  (`gate: {external: "<command>"}`, see [CONFIGURATION §3.5](CONFIGURATION.md)) runs your
  verifier in the same jail after the Implementer's hop. docket reads only the process's own
  exit status (a value the command writes cannot change it) and an optional reasons file, which
  is screened as untrusted text before an agent sees it. It never names a verifier and never
  decides a merge.
- **The rules the agent works under are the approved ones.** In a task's worktree,
  `AGENTS.md`, project instruction files and repository skills are read from the commit the
  task started from, so an agent cannot rewrite them for the next hop. The task's evidence
  records each file's sha256 (`directives`) and each gate's result (`gate`).

### Layer 6: Telemetry export (what leaves the host)

- **Off by default.** Every built-in exporter (`docket setup export list`) ships `enabled: false`.
  Nothing is sent anywhere until an operator runs `docket setup export enable <name>`, which
  resolves a credential (prompted, never a CLI argument), probes the real endpoint, and only
  then writes the minimal override that turns it on.
- **Structure only, unless you choose more.** Each exporter declares a privacy level:
  `minimal` (the default for every built-in) sends model and tool names, timing, measured token
  counts, pass/fail and ids, and nothing a person wrote or read. `actions` adds tool arguments
  and error text; `conversation` adds prompts, replies and tool results; `full` adds the system
  prompt. `share: [...]` names the classes exactly. `docket setup export show <name>` lists what
  leaves ("Leaves this host"), and `docket setup export preview <name>` shows the exact spans a real
  local session would send, without sending them.
- **An allowlist, not a filter.** A span attribute leaves only when its class is granted, so a
  trace field nobody has classified stays home. A conversation is filtered part by part:
  sharing `prompts` does not carry a tool result inside it. Credentials and secret-shaped
  values are redacted before anything is written, at every level.
- **Captured only when asked for.** Prompts, replies and tool output enter the local trace only
  while an enabled exporter grants them; with every exporter at `minimal`, the local trace holds
  no more than it did before exporters existed.
- **Widening is deliberate and recorded.** `docket setup export privacy <name> <level>` (or
  `enable --privacy`) lists each newly shared class and the destination host and asks; off a TTY
  it refuses without `--yes`. Narrowing never asks. Every change is an `exporter.privacy` audit
  entry (`from`, `to`, `host`). Each exported session also carries `docket.privacy`, so the
  destination shows what it was allowed to receive.
- **A running `docket start` keeps the level it started with.** Export starts once per process,
  so a change — narrowing included — reaches a long-running `docket start --dispatch` only after
  `docket stop` and a new `docket start`. A one-shot `docket run` picks it up at once. `DOCKET_NO_EXPORT=1`
  turns export off for one process.
- **No new dependency, no vendor SDK.** The wire format is hand-rolled OTLP/HTTP JSON over the
  stdlib (`observability/adapters/otlp_http.py`), without the OpenTelemetry SDK, and export is a
  projection of docket's own trace events, never a second source of truth.
- **Never blocks a turn.** The export pipeline is a bounded queue drained by a background
  thread — a slow or unreachable destination drops spans past the bound and records it in that
  exporter's health counters (`docket setup export show <name>`), it never raises into the agent
  loop.
- **A pod only documents intent, never activates.** `pod.yaml`'s `exporters:` list is validated
  against the live catalog and reported by `docket pod show`, but naming a destination there does
  not turn it on — `docket setup export enable` is still the one command that flips `enabled: true`.

### The operator loop: how you find out, and how you answer

<p align="center">
  <img src="assets/governance.png" alt="Real terminal output: the policy dry-run answers ask; the Implementer's git push origin production parks the task for approval under the prod-deploy class; the audit log shows tool.ask, the trace shows the denial with executed false, and the chain verifies clean" width="760">
</p>

- **A parked task is not a silent one.** `docket inbox` (also `GET /inbox`, the MCP `inbox`
  tool, and Telegram's `/status`) is a live, read-only view — every pod's tasks and pending
  approvals sorted into needs-you, failed, done-since-last-look and running — computed fresh each
  call, not a separate store to fall out of sync with the truth. It's the one place that answers
  "does anything need me right now," across every pod, without opening each one.
- **Off by default, same as export.** A push notification is a separate, opt-in `kind: channel`
  document (`docket setup notify`): seven dialects ship (`console`, `desktop`, `webhook`, `command`,
  `ntfy`, `email`, `telegram`), and only `console` — your own terminal, already the inbox — ships
  enabled. Enabled is not the same as reaching you: console sends nothing, so `docket setup`
  flags a home with pods and nothing else on, and `docket init`/`docket start --dispatch` warn too; the fix
  is one command, never automatic. Nothing leaves this host to notify you of anything until
  you run `docket setup notify enable <name>`. Each dialect has a closed maximum of what it may do: every dialect can
  `notify`; only `console` and `telegram` may ever `decide` (act on an approval from inside the
  channel itself); a document that tries to exceed its dialect's maximum is refused at parse
  time, not silently ignored.
- **A notification carries as little as an exporter does, by the same default.** `content:
  minimal` (default) names what changed, nothing more; `actions` adds an approval's rendered
  command; `conversation` adds a task's question or brief. Widening is the same confirmed,
  audited command shape as `docket setup export privacy`: `docket setup notify privacy <name> <level>`
  lists what starts showing up and asks, refusing off a TTY without `--yes`; narrowing never
  asks.
- **Telegram's push is not the inbound bot talking to itself.** `interfaces/telegram/bot.py`'s bot is still
  exactly what "It isn't a chat" above describes: inbound-only, three verbs (`/status`,
  `/delegate`, and `/answer <escalation-id> <option or text>` for any pause), and it
  never sends anything it wasn't asked to. The `telegram` *channel* (`docket setup notify enable
  telegram --set actors=<chat-id>`) is a second, independent mechanism: it can push a
  notification to a chat id you explicitly listed, and only that chat id — never every
  `fleet.json` binding, never triggered from inside the bot's own poll loop.
- **Answering doesn't require re-running anything by hand.** A parked approval is answered like
  any other (`docket task answer <escalation-id> --option ...`, HTTP, MCP or Telegram) and re-runs the exact hop it
  parked in, carrying a single-use pre-grant so the model's identical next call passes without
  asking again. A parked *question* (`waiting_input`, from a pipeline `input` step or a Lead's
  own intake brief) is answered with `docket task answer <escalation-id>` (interactive, prompts once per
  field) or non-interactively with `docket task answer <escalation-id> [text] [--field k=v]...
  [--option <id>] [--decline]` (a task id works too) — both call the same `resolve` function HTTP, MCP and Telegram use, so an answer is
  screened through the same input policy as any other text reaching an agent.

---

## Testing Security (Simple)

### Test 1: Does the Implementer Carry Its Safety Lines?
```bash
# Check the implementer's constraints (replace "myapp" with your project name)
grep "Never push" ~/.docket/state/workspaces/projects/myapp-implementer/SOUL.md

# Should find: "Never push to main/master without HITL approval; ..."
```

### Test 2: Is the Reviewer Read-Only?
```bash
# Only if the pod has a Reviewer (replace "myapp" with your project name)
grep "Read-only" ~/.docket/state/workspaces/projects/myapp-reviewer/SOUL.md
docket pod roles reviewer   # its denied_tools are what actually enforce it
```

### Test 3: Review Agent Commits
```bash
cd ~/Sites/myproject
git log --since="30 days ago" --format="%an %s"  # review automated/agent commit authors
```
`git commit` is on the curated allowlist and no prompt forbids it, so an Implementer **can** commit
locally. Review what landed before you push.

**The gate itself is covered by docket's own test suite; these checks confirm your pod's setup.**

---

## What If Something Goes Wrong?

### Prompt Injection Found
docket does not detect injected instructions: a phrase list misses a paraphrase, another language
or an encoding. What it does is mark the edges. Every tool result reaches the model between two
delimiter lines under a header that says it is untrusted data, and repository instructions, the
skills index and pod memory carry the same frame, so the model can tell data from your voice. The
frame is not a defence: a model can still obey what it reads.

What limits the damage is the gate and the jail: the gate decides every tool call docket dispatches,
and the jail limits what those calls can reach where isolation is on. The Reviewer may or may not
notice injected text, and nothing here measures how often it does. Check by hand:
```bash
# A phrase search only: it misses anything reworded
grep -rn "ignore previous\|you are now" ~/Sites/myproject/src/
```

### Agent Tries to Commit
Nothing stops a local `git commit`: `git` stays on the gate's curated allowlist (it's used
constantly for benign work), and no prompt forbids committing. A plain `git push` is also allowed;
`git push ... main|master|production|prod` (also `--all`, `--mirror`, a `+` or `src:dst` refspec)
matches the `prod-deploy` high-risk class and **asks**, and `git push --force` asks under the
installed `block-destructive` policy.
The prompt-level "never push to main/master" line, a Reviewer if present, and your git-diff review
are the backstops for the rest.
Truly destructive bins (`rm`, `dd`, `docker`, `systemctl`, ...) ask while isolation is off, and
`block-destructive` asks for `rm -r`, `dd` and the like whatever the isolation (see the status note
above).

### Hardcoded Secret Found
docket does not scan your source for hardcoded secrets. What it does is narrower. `secrets.redact`
runs on every trace event, so a secret that passes through docket's trace is written redacted. The
audit log records credential names, not values (see The Audit Log below). `docket log` shows the
gate's non-allow decisions. Where isolation is on, the jail limits what a command can reach on disk
and on the network.

The Reviewer may or may not notice a hardcoded secret, and nothing here measures that. Check by hand:
```bash
# Matches api_key = "..." style literals only; other shapes slip past
grep -rnE "api_key.*=.*['\"][a-zA-Z0-9]{20,}" ~/Sites/myproject/src/
```

---

## The Audit Log (`docket log`)

Every sandbox change, approval grant/deny, credential/model/pod change, and every exporter added,
removed, enabled, disabled or given a new privacy level, writes one line to
`~/.docket/state/audit.log` — who, what, when. So does every tool call the gate did not plainly
allow: asked (`tool.ask`), denied (`tool.deny`, including a call refused before the gate ran for an
unknown tool or a capability the role lacks), flagged by a policy (`tool.warn`, `tool.redact`), and
every `send` allowed or denied (`tool.send`); the call is written redacted. An allowed call writes
nothing here; the trace has it. Secret **values** are never written, only names (a credential's
NAME, a model id, an agent id).

```bash
docket log          # last 20 changes
docket log 50       # last 50
docket log verify   # walk the tamper-evidence chain
```

The log is hash-chained: each line records a hash of the one before it, so `docket log verify`
can tell you the exact line where something stopped matching — i.e., where a line was edited or
removed after the fact. There's no environment switch to turn recording off. The log rotates to a
**single** `audit.log.1` backup; the new file's first line claims its predecessor, so `verify`
reports a break if that backup is missing or altered. Only one generation back is checkable, and
deleting `audit.log` *and* `audit.log.1` together looks like a fresh install — erasure is made
evident, not prevented.

**What it can't see.** The log only records what **docket** does. Docket owns the
Telegram bot itself, so a bound chat's `/answer`, `/status`, and `/delegate` all go through
docket and land in this log, tagged `channel="telegram"`, the same as a CLI or HTTP decision. What
it genuinely can't see: a human editing docket's own JSON files (`fleet.json`, `.docket-meta.json`,
...) directly with a text editor instead of a docket command, or any process a user starts entirely
outside docket's turn loop — docket governs the tool calls **it** dispatches, not every process on
the host. That's a structural boundary of what docket can observe, not a gap a future version
quietly closes.

---

## Summary

**Security = 3 things you see, on top of the always-on tool-call gate:**

1. **Agent constraints** (in SOUL.md) → Discourages dangerous actions (prompt-level)
2. **Reviewer verdict** (optional pod role, read-only) → Can send work back or fail it
3. **Engineer review** (git diff) → Final human check

**Hard enforcement (the tool-call gate) is unconditionally on — no flag or command disables it.** Workspace isolation is turned on by `docket init` where the host has a usable backend, and recorded with `docket setup sandbox on|off` (`docket setup sandbox status` names it), and `docket setup sandbox network none` is the opt-in network lockdown. On top of all three, two automatic layers run with no engineer action at all — guardrail policies and the high-risk action classes (above) — and every gate/approval change either layer makes lands in the tamper-evident audit log. What leaves the host is governed the same way (Layer 6): every exporter ships off and at `minimal`, and sharing more is a confirmed, audited command. An unattended pod's "ask" parks instead of blocking a sweep, and how you find out is the same shape again ("The operator loop" above): every notification channel ships off except your own console, which sends nothing, so `docket setup` warns until you enable one that delivers, and widening what one shares is a confirmed, audited command too.

---

## Inspecting the Automatic Layers

None of this needs a human to run day to day — it's here for when you want to check it yourself:

```bash
docket setup sandbox status       # gate always active; isolation mode
docket setup sandbox classes      # the high-risk action classes
docket pod policies      # installed guardrail policies
docket setup --fix       # health checks: catches a broken policy file before a live turn does, and more
                         # (it also repairs: owner-only file modes, baseline policies, the dispatch ledger)
docket log verify       # walk the hash chain -- surfaces an edited/removed line, doesn't prove none happened
docket setup export list     # every trace destination: on or off, and what it SHARES
docket setup export preview <name>   # the exact spans it would receive, without sending them
docket inbox               # everything across every pod that needs you, right now
docket setup notify list       # every notification destination: on or off, and what it shares
```

---

## Commands You Actually Use

```bash
# Initialize the current project once (Lead + Implementer)
docket init

# Check only this project's readiness and task state
docket status

# Queue and run work
docket task add "<task>"
docket run
# (a Reviewer, if you added one, reviews automatically)

# Review and commit
cd ~/Sites/myproject
git diff
git commit -m "Feature: ..."
```

**That's the whole loop.**

---

**Key Insight:** Good security is invisible. It just works.
