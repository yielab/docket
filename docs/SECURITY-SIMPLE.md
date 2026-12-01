# Security model

docket runs every agent turn itself, so every tool call an agent makes passes through docket before
it runs. This guide explains what docket checks on each call, how a person approves what needs
approving, what the sandbox contains, what leaves the machine, and what the audit log records. It
also says plainly what none of this covers.

The layers, from the one that always runs to the ones you choose:

1. **The tool-call gate** decides `allow`, `ask` or `deny` for every tool call. It is always on.
2. **Approvals** hold an `ask` until a person answers, from the CLI, HTTP, MCP or Telegram.
3. **Workspace isolation** runs the agents' commands in a jail. `docket init` turns it on where
   the machine supports it.
4. **Export and notifications** decide what leaves the machine. Both ship off.
5. **The audit log** records every decision that was not a plain `allow`, in a hash chain.
6. **Instructions and review**: the agents' own prompts, a Reviewer if the pod has one, and your
   review of the diff before you merge.

Enforcement covers the tool calls docket dispatches. A process started outside docket's turn loop
is outside all of it.

---

## The gate and the record, in one screen

Every tool call, built-in or MCP, passes one chokepoint: the pod's policies, then a classifier that
reads the whole command line (`git status` passes, `git push origin production` asks), then, for an
`ask`, a person. The token budget is checked before every hop. An unattended pod **parks** a call
that asks instead of blocking: `docket inbox` shows what needs you, and a notification channel you
enable (`desktop`, `ntfy`, `telegram`, a webhook) tells you. A notification never decides anything.

Every call the gate did not plainly allow, every approval granted or denied, and every change to
the setup is a line in the audit log, and `docket log verify` checks its hash chain.
`docket task trace <id>` shows a run step by step, each call with whether it executed. The limits of
each piece are in [Known limits](README.md#known-limits).

<p align="center">
  <img src="assets/governance.png" alt="Real terminal output: the policy dry-run answers ask; the Implementer's git push origin production parks the task for approval under the prod-deploy class; the audit log shows tool.ask, the trace shows the denial with executed false, and the chain verifies clean" width="760">
</p>

---

## 1. The tool-call gate

Every tool call goes through one function before it runs, and nothing bypasses it. No flag or
command turns it off. For each call it reaches one of three verdicts: `allow` runs it, `ask` holds it
for a person, `deny` refuses it and tells the model why.

### Commands: an argument-aware classifier

A `bash` call is classified as a whole command line, including every segment behind `;`, `&&`,
`||`, a pipe or a newline:

- A program on the curated allowlist (`git`, `npm`, `python3`, `ls`, ...) is allowed; a program off it
  (`rm`, `dd`, `docker`, `systemctl`, an unlisted interpreter) asks.
- A wrapper does not hide a command: `env rm -rf x`, `xargs rm`, `find -delete` and an `awk` program
  that runs a command ask exactly as `rm` does.
- A `$(...)` holding one plain command (`git -C "$(git rev-parse --show-toplevel)" status`) is
  classified as that command, and a plain `${NAME}` is read as text. A backtick, `eval`, `exec`, a
  nested or multi-line `$(...)`, and a substitution that builds the program, an option or an output
  path ask.
- A command the classifier cannot parse (an unclosed quote) is denied, with a reason the model can
  act on.

**With isolation on, the allowlist stands down.** Inside the jail a program off the allowlist is
allowed, because the jail, not the allowlist, limits what it can reach. The high-risk classes, the
policies and the unreadable-command rules still apply.

**The allowlist is not a containment boundary.** With isolation off, an allowlisted interpreter
(`python3 -c ...`, `node -e ...`, `make`) can write or delete anything you can, and `cp`, `mv`, `tee`
and `sed -i` are ordinary development writes. No rule of the classifier can see what a program does
once it starts: code handed to an interpreter, a command held in a shell variable (`$R -r build`),
or a package script whose body docket does not read (`npm run release`) passes unless the program
itself is off the allowlist. Turn isolation on when the agents' commands must not reach outside the
project. The full list is "Known limits of the command gate" in
[`specs/functional/security-gates.spec.md`](../specs/functional/security-gates.spec.md).

A pod can add programs to its own allowlist (`docket pod set allowCommands uv,tox`). A program in a
high-risk class is refused there, and an added program is still redirect-sensitive, so
`tox > /etc/passwd` still asks.

### High-risk action classes

A small built-in list of consequential actions asks whatever the allowlist says:
`money-movement`, `prod-deploy` and `secret-access` (`docket setup sandbox classes` prints each
pattern). It is not configurable.

- It applies to every tool that acts, not only `bash`: an MCP tool, a service operation or a `send`
  tool asks when its call matches a class. `write`, `edit` and the read-only tools carry no action,
  so a file that mentions Stripe is not a payment.
- `git` and `npm` stay on the allowlist, so `git status` and a plain `git push` run, but
  `git push ... main|master|production|prod` (also `--all`, `--mirror`, a `+` or `src:dst` refspec)
  matches `prod-deploy` and asks, as does `npm publish`.
- A pod's `verifyCmd` and a pipeline `run:` step are refused outright on a match, before the shell
  starts, because nobody can approve mid-hop.
- A hop's reply is not scanned: what the model says is not an action.

### Guardrail policies

A **policy** is a rule you can read and change: a match on a command, a tool, a path or text, and
an action. `docket init` installs one, `block-destructive`, which asks before `rm -r`,
`git push --force`, `git reset --hard`, `dd`, a write to `.env` or `.ssh/`, and similar. Recipes such
as `git-safety`, `no-egress` and `secrets-guard` add more.

Policies are checked at three points of a pod's work:

- **When a task is added** (`pre_input`), before it reaches the queue: `docket task add`, a
  delegated task, an answer to a question.
- **On every tool call** (`pre_tool_call`), beside the classifier.
- **On every hop's reply** (`pre_output`), as the pipeline runs.

A match can `allow`, `warn` (logged), `redact` (scrubbed before it is stored), `block` (reject the
task, deny the call, or stop the pipeline), or `ask` (when a task is added or on a tool call; never on
a reply, which has already happened).

```bash
docket pod policies                                             # what is installed
docket pod policies block-destructive                           # one policy in full
docket pod check "git push --force" --role implementer          # a dry run; nothing real happens
docket pod check "<text>" --role writer --tool write            # judge a non-shell tool
```

A broken policy file fails closed: a file that does not parse or fails validation evaluates as
`block` within the scope it declares (every hook and role, if even that cannot be read), named so
you know what to fix. `docket setup --fix` reports it.

**Redaction is always on.** Every hop's output and every trace event passes the built-in secret
redaction before it is stored or handed on. It masks fixed shapes (provider API keys, GitHub and AWS
tokens, `*_PASSWORD=`, JWTs, private key blocks, `Bearer` credentials, email addresses), not a secret
that is spelled out, reversed or encoded.

---

## 2. Approvals: one store, four channels

An `ask` never runs the call until a person answers. There is one approval store, answerable from
four places, each audited with the channel that answered:

| Channel | How |
|---|---|
| CLI | `docket task answer <escalation-id> --option approve_once` |
| HTTP | `POST /escalations/<id>` on the `docket start` API |
| MCP | the `resolve` tool of `docket start --mcp` |
| Telegram | `/answer <escalation-id> <option>` in a chat bound to the pod |

An approval shows the call and a `rationale` (the model's own preceding sentence, screened and
truncated: a claim to weigh, not a verified fact) and offers `approve_once`, `approve_task` (the
identical call for the rest of the task, for the role that asked) and `deny`. `--reason` on the
answer is screened and audited.

**What an `ask` does depends on who is waiting.** A pod's `approvalMode` decides:

- `wait`: the call blocks for a person and is denied after 120 seconds with no answer. This is the
  default for `docket run` at a terminal.
- `park`: the call is recorded, the task moves to `waiting_approval`, and the run moves on to other
  work. This is the default under `docket start` and a `docket run` with no terminal. An answer
  re-runs the hop that parked with a single-use pre-grant, so the model's identical call passes.
  Left unanswered, the approval expires after the pod's `approvalExpiryHours` (24 by default) and
  the task fails as `approval_expired`, so silence is never read as a person saying no.
- `refuse`: the call fails at once (`approval_unavailable`) and no approval opens.

A pipeline `approval` step asks before its hop runs and is denied after 15 minutes with no answer.
Every timeout denies: approvals fail closed. A task's autonomy level (`docket task add --autonomy
L3|L4|L5`) can narrow this further; see [Run unattended](CONFIGURATION.md#38-run-unattended).

---

## Workspace isolation (on where the machine can jail): the sandbox for the agents' shell

**`docket init` turns isolation on when this machine has a sandbox backend** and nobody has chosen
yet. With no backend, `docket init` says so and commands run on the host as you, bounded by the gate
and the policies but not by a sandbox. To choose yourself:

```bash
docket setup sandbox status   # the gate, isolation and network as they are now
docket setup sandbox on       # needs a backend; exits 1 naming the fix when there is none
docket setup sandbox off      # back to the host; both changes are audited
```

**Backends.** By default (`auto`) docket uses the one built into the operating system; nothing needs
installing:

| Host | Backend | Needs |
| --- | --- | --- |
| Linux | Landlock + seccomp | a kernel with Landlock (5.13 or newer) |
| macOS | Seatbelt (`sandbox-exec`) | nothing; it ships with macOS |
| Linux or macOS | Docker, chosen with `docket setup sandbox backend docker` | a running Docker daemon |

Under Docker the jail is only as capable as its image, `DOCKET_SANDBOX_IMAGE` (default
`alpine:3.20`): a jailed `git commit` needs `git` in the image. `docket setup --fix` checks for it.
`DOCKET_SANDBOX_BACKEND=landlock|seatbelt|docker|none` forces one backend.

**What it covers, once on.**

- Every `bash` call, every verify command and `run:` step, and every stdio MCP server runs in the
  jail.
- Only the member's workspace, the task's worktree and a private temp directory (`TMPDIR`) are
  writable; the rest of the host is read-only or absent, and your home directory is not readable.
- Git directories are writable only where a commit on the task's own branch needs it, so the agent
  can commit on `docket/<pod>/<task-id>` but cannot move `main`, a tag or another pod's branch. The
  repository's hooks and config stay read-only, so nothing the jail writes runs later in your own
  git.
- On Linux, a jailed command rooted at a main checkout (a directory holding `.git`) is refused with
  exit 125, because Landlock cannot keep hooks and config read-only there. Task worktrees are not
  affected; for a checkout, use Docker.
- A jailed process sees only `PATH`, the pod's injected variables and your git identity, never
  docket's credentials.
- **The network is `none` by default.** `docket setup sandbox network open` (or a pod's
  `docket pod set network open --widen`) gives it back. With isolation off, the network setting
  cannot be enforced and egress is open; `docket setup sandbox status` says so.
- **It fails closed.** If isolation is on and no backend works when a turn starts, the turn is
  refused before any model call and audited as `isolation.refused`. It never falls back to running
  unsandboxed.

**A toolchain under your home.** The jail reads system directories and Python's own prefix, never
your home, so a Node installed by a version manager cannot load inside it. Grant such a path
read-only for every pod:

```bash
docket setup sandbox read add ~/.nvm/versions/node/v22.17.1   # read and run, never write
docket setup sandbox read remove ~/.nvm/versions/node/v22.17.1
```

`read add` refuses docket's home, your home itself and any parent of either. A pod's `readOnly`
setting can keep only some of these grants, never add one, so a repository's team files cannot widen
what the jail reads. A command the jail cannot execute exits 126, and the result names the grant
that is missing.

**What it does not cover.** `read`, `write`, `edit`, `glob` and `grep` run inside docket and are
confined to the workspace and codebase by path (a symlink out of those roots is refused), not by the
jail. `fetch` runs inside docket and is **deny-by-default**: it reaches only the hosts a pod
declares (`docket pod set fetchDomains <host,...>`). The one exception is a folder pod with no list:
while the jail runs, its `fetch` reads any public host (never a private address), and with the
jail off it reads none. With isolation off, `bash` reaches the network
through allowlisted interpreters and package managers, so `fetch` is the inspectable path but not
the only one.

---

## Acting outside the machine: the `send` tool

A `send` tool acts outside the machine: it sends a message, submits a form, posts, books, or asks
another agent to act. docket knows a tool is `send` from the MCP server's declaration
(`--kind send`) or from a declared service's operation. The kind is your declaration; docket does
not inspect what the server's tool does.

- A role holds a `send` tool only when its own `tools` list names it. A role that holds one may not
  also hold `fetch` or a tool of a `read` server; `docket pod validate` and `docket pod update`
  refuse that combination.
- A `send` call always asks a person, whatever a policy says, and a `block` still denies. The
  approver sees the whole call with credentials removed. Every other copy (trace, audit log, inbox,
  notifications, Telegram) stays redacted, and the full call is deleted once the approval is settled.
- Every settled `send` is audited as `tool.send`, allowed or denied.
- A quota caps how many sends a pod makes in an hour or a day. The count rises when a send runs,
  never when one is asked about or refused; past the cap the call is refused, and `docket status`
  shows the count against the limit.
- A read-only role gets MCP tools only from a server declared `--kind read`, and each stdio server is
  started again for every turn.
- An agent reached as a tool is a tool call like any other: the gate decides the call, but what
  that agent does inside its own system is outside docket's enforcement.

## Reaching a service you declared: a document, not a program

A `kind: service` document (`docket setup service add`, or a pod's `services/` directory) turns each
operation of an HTTP API into a tool `svc__<service>__<operation>`; see
[Agent teams](AGENT-TEAMS.md#a-pod-reaches-a-service) for the document. It passes the same gate as
every other tool, and what it may do follows from its method:

- **A write is `send`.** A `GET` is a read unless declared `send`; `POST`, `PUT`, `PATCH` and
  `DELETE` are always `send`. A `send` operation reaches only a role whose own `tools` list names
  it, asks a person who sees the whole call (credentials removed), is audited as `tool.send`, and
  counts toward a quota: a policy `limit` with `service: <name>` caps all of that service's sends
  as one count.
- **A `DELETE` is approved one call at a time.** Its approval offers `approve_once` and `deny`, never
  `approve_task`. An agent that vets the call before the person is a pipeline step, as in the
  `respond` blueprint.
- **The perimeter is the service's host, enforced by docket.** The call is made by docket's own
  process, as `fetch` is. Another host, a redirect off the document's hosts, and a private, loopback
  or link-local address are refused unless the document lists that host; a path parameter is
  encoded, never concatenated; response size and time are bounded.
- **The model never sees the secret.** The token is stored once (`docket setup secret set <name>
  --stdin`) and the document holds only `${secret:<name>}`. It is resolved when the call runs and
  goes only into the request header: not the prompt, the trace or the audit log, and it is removed
  from a response that echoes it. A service whose secret is not stored is left out of the turn, with
  a load error that names the secret, never a value.
- **A call names its task** (`X-Docket-Task`), and a document that declares `idempotencyHeader` also
  sends a key derived from the task, step, operation and body, so a service can recognize a repeated
  call.

What it does not do: OAuth (a header token only), or inspect what the service does with a call. It
has been exercised against a local fake service, not a live third party.

## A pod's records: what the jail can and cannot write

A pod's records are declared tables in one SQLite file,
`~/.docket/state/workspaces/pods/<pod>/records.sqlite` (see
[Agent teams](AGENT-TEAMS.md#a-pods-records)). The record tools run in docket's process and pass the
gate; none is `send`, so a record never leaves through them. The file is outside every directory the
jail is given: with isolation on, a command the model runs can neither read nor write it, and
`rec__export` writes only inside the hop's own roots. With isolation off, a shell command is not
confined, so do not treat the file as protected from it. A role that denies `record` loses add and
update; one that denies `write` loses only `rec__export`. The file has no hash chain, unlike the
audit log.

---

## Running unattended: the `lights-out` profile and the external gate

Nobody reads the diff of a run nobody watches, so docket will not start one without the safeguards
that replace that reader:

```bash
docket setup sandbox on
docket setup sandbox network none
docket setup profile lights-out        # or: docket pod set profile lights-out (one pod)
docket status                          # the profile, and any requirement still missing
```

- **Refuse, do not degrade.** Under `lights-out`, each task is refused before its first hop unless
  isolation is on with a working backend, the jail's network is a recorded `none`, every Implementer
  step has an external gate, no variable docket injects for the pod is named in the secret store, a
  consultation is decided in the turn rather than waiting for a person, and the pod does not hold
  untrusted input, private data and an outward action all at once (any two are allowed;
  `docket pod check --posture` shows which it holds). The refusal names each fix and is audited as
  `profile.refused`; no model is called. The default profile, `attended`, changes nothing.
- **An independent verifier decides.** An external gate (`gate: {external: "<command>"}`, see
  [Change the orchestration](CONFIGURATION.md#35-change-the-orchestration-pipelines-and-blueprints))
  runs your verifier in the same jail after the Implementer's hop. docket reads only the process's
  exit status and an optional reasons file, which is screened as untrusted text before an agent sees
  it. docket never chooses a verifier and never decides a merge.
- **The rules the agent works under are the approved ones.** In a task's worktree, `AGENTS.md`,
  project instruction files and repository skills are read from the commit the task started from,
  so an agent cannot rewrite them for the next hop. The task's evidence records each file's SHA-256
  and each gate's result.

---

## What leaves the host: telemetry export

docket can send its trace to OpenTelemetry or Langfuse. Every built-in exporter ships off
(`docket setup export list`), and the defaults keep content at home:

- **Off until you turn it on.** `docket setup export enable <name>` asks for the credential (never a
  command-line argument), probes the real endpoint, and only then turns the exporter on.
- **Structure only, unless you choose more.** Each exporter has a privacy level. `minimal` (the
  default) sends model and tool names, timing, measured token counts, pass or fail, and ids: nothing a
  person wrote or read. `actions` adds tool arguments and error text; `conversation` adds prompts,
  replies and tool results; `full` adds the system prompt. `share: [...]` names the classes exactly.
  `docket setup export show <name>` lists what leaves, and `docket setup export preview <name>` shows
  the exact spans a local session would send, without sending them.
- **An allowlist, not a filter.** A field leaves only when its class is granted, so a field nobody
  classified stays home. Credentials and secret-shaped values are redacted at every level. Prompts,
  replies and tool output enter the local trace only while an enabled exporter shares them.
- **Widening is deliberate and recorded.** `docket setup export privacy <name> <level>` lists each
  newly shared class and the destination host and asks; without a terminal it refuses unless `--yes`
  is given. Narrowing never asks. Every change is an `exporter.privacy` audit entry.
- **The service keeps the level it started with.** A change reaches a running `docket start` only
  after `docket stop` and `docket start`; a `docket run` picks it up at once. `DOCKET_NO_EXPORT=1`
  turns export off for one process.
- **It never blocks a turn.** Export runs in the background behind a bounded queue: a slow or
  unreachable destination drops spans and counts them in the exporter's health
  (`docket setup export show <name>`).
- **A pod declares, never enables.** A `pod.yaml` `exporters:` list is validated and shown by
  `docket pod show`, but only `docket setup export enable` turns a destination on.

---

## The operator loop: how you find out, and how you answer

- **One place for what needs you.** `docket inbox` (also `GET /inbox`, the MCP `inbox` tool and
  Telegram's `/status`) lists every pod's pending approvals and questions, failed tasks, finished
  tasks since you last looked, and running work. It is computed fresh each time, not a separate store
  that can drift.
- **Notifications ship off.** A push notification is an opt-in `kind: channel` (`docket setup
  notify`). Seven dialects ship: `console`, `desktop`, `webhook`, `command`, `ntfy`, `email` and
  `telegram`. Only `console`, your own terminal, ships enabled, and it sends nothing, so `docket
  setup` warns until you enable one that reaches you. Nothing leaves the machine to notify you until
  you run `docket setup notify enable <name>`.
- **A channel can only do what its dialect allows.** Every dialect can notify; only `console` and
  `telegram` can decide an approval. A document that asks for more than its dialect allows is refused.
- **A notification carries little by default.** `content: minimal` names what changed; `actions`
  adds an approval's command; `conversation` adds a task's question or brief. Widening is confirmed
  and audited the same way as export: `docket setup notify privacy <name> <level>`.
- **The Telegram bot is inbound-only.** It answers four commands: `/status`, `/delegate` (add a task;
  it replies with the task id), `/answer <escalation-id> <option or text>`, and the inert `/wire`
  setup handshake. Other text is refused, and a chat that is not bound is refused and audited. It
  never messages a chat first. The `telegram` notification channel (`docket setup notify enable
  telegram --chat <chat-id>`) is a separate mechanism that pushes only to the chat ids you list.
- **Answering resumes the work.** An approval answer re-runs the hop that parked. A parked question
  (`waiting_input`, from a pipeline `input` step or the Lead's intake brief) is answered with
  `docket task answer <task-id>` (it prompts once per field) or non-interactively with text,
  `--field k=v`, `--option <id>` or `--decline`. Every channel calls the same function, so an answer
  is screened by the same input policies as any other text that reaches an agent.

---

## Instructions and review: the layers that are not enforcement

**The agents' own instructions.** The built-in roles' `AGENTS.md` carries the line "Never push to
main/master or delete files without HITL approval", and the Implementer's `SOUL.md` says "Never push
to main/master without HITL approval; never delete files without explicit instruction." These are
instructions a model may not follow; the gate above is what enforces. Nothing instructs an agent not
to commit, and `git commit` is allowlisted, so an Implementer can commit on its task branch.

**The Reviewer, when the pod has one.** The default pod has no Reviewer; add one with `docket pod
add reviewer` or `docket init --pod full`.

- It is structurally read-only: its role denies `write`, `edit` and `bash`, so it cannot change the
  code.
- It reviews for correctness, security and fit to the request. There is no fixed checklist: what it
  catches is the model's judgment, not a scanner.
- `REQUEST-CHANGES` sends the work back for one rework cycle by default, then fails the task; a
  reply with no verdict is asked once more, then fails.

**Your review.** The change lives on the task's branch until you merge it. Read it first:

```bash
docket task diff <task-id>
```

---

## What docket does not catch

**Prompt injection.** docket does not detect injected instructions: a phrase list misses a
paraphrase, another language or an encoding. What it does is mark the edges. Every tool result
reaches the model between two delimiter lines under a header that says it is untrusted data, and
repository instructions, the skills index and pod memory carry the same frame, so the model can tell
data from your instructions. The frame is not a defence: a model can still obey what it reads. What
limits the damage is the gate, which decides every call docket dispatches, and the jail, which limits
what those calls reach where isolation is on.

**Hardcoded secrets in your code.** docket does not scan your source. A secret that passes through
docket's trace is redacted, the audit log records credential names and never values, and the jail
limits what a command can read where isolation is on. A Reviewer may notice a hardcoded secret, but
nothing measures how often.

**Processes outside docket.** A process you start yourself, or a JSON file under `~/.docket` edited
by hand, is outside the gate and the audit log.

---

## The audit log

Every sandbox change, approval granted or denied, credential, model or pod change, and exporter
change writes one line to `~/.docket/state/audit.log`: who, what, when. So does every tool call the
gate did not plainly allow: asked (`tool.ask`), denied (`tool.deny`, including a call refused for an
unknown tool or a capability the role lacks), flagged by a policy (`tool.warn`, `tool.redact`), and
every `send` (`tool.send`). The call is written redacted. An allowed call writes nothing here; the
trace has it. Secret values are never written, only names.

```bash
docket log          # the last 20 entries
docket log 50       # the last 50
docket log verify   # check the hash chain; exit 1 names the first broken line
```

Each line records a hash of the line before it, so `docket log verify` names the line where an edit
or a deletion broke the chain. Nothing turns recording off. The log rotates to a single
`audit.log.1`, and the new file's first line claims its predecessor, so `verify` reports a break if
that backup is missing or altered. Only one generation back is checkable, and deleting both files
together looks like a fresh install: the log makes tampering evident; it does not prevent it.

An answer from a bound Telegram chat is recorded like a CLI or HTTP one, tagged
`channel="telegram"`.

---

## Checking your setup

```bash
docket setup sandbox status       # the gate, isolation and network
docket setup sandbox classes      # the high-risk action classes
docket pod policies               # the guardrail policies in force
docket pod check --posture        # untrusted input, private data and outward action the pod holds
docket pod roles reviewer         # its denied tools are what make it read-only
docket setup --fix                # health checks, a broken policy file among them; also repairs file modes
docket log verify                 # the audit chain
docket setup export list          # every trace destination: on or off, and what it shares
docket setup notify list          # every notification channel: on or off, and what it shares
docket inbox                      # what needs you across every pod
```

`docket log verify` shows where the chain broke; a clean result does not prove nothing was removed
before the oldest checkable line. The gate itself is covered by docket's own test suite; these
commands confirm your pod's configuration.
