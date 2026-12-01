# Leaving work running: your first unattended run

You use a coding agent during the day and you want some bounded work to keep going while you are
away: overnight, over a weekend, while you are in a meeting. This page takes the five things that
go wrong when nobody is watching, in the order they tend to bite, and gives the command and the
setting for each. It ends with the morning review and a list of what docket cannot do for you.

It assumes you have finished the [Quick start](QUICK-START-DOCKET.md): a pod exists, a model
endpoint is registered, and you have run one task by hand with `docket run`. Do that first. An
unattended run is the same run with nobody at the terminal, so a team you have not watched once is
not ready to be left alone.

What docket does here: it queues tasks, works the queue, stops at the gates you set and records
what happened. What it does not do: merge. Every task's change waits on its own branch until a
person merges it. The terminal output below is what docket printed, captured through a pipe; ids,
paths and counts differ on your machine.

---

## 1. The run stops on a question nobody reads

**What goes wrong.** An agent tries a command a policy says needs a person, or a pipeline step
asks you something. With nobody at the terminal docket does not wait inside the run. The task
**parks**: it records the exact call, moves to `waiting_approval` (a permission) or
`waiting_input` (a question), and the sweep goes on to other work. Nothing else happens. Unless a
notification channel that delivers is on, you find out when you run `docket inbox`.

**Give docket a way to reach you.** The only channel on by default is `console`, which is the
terminal you are already looking at and sends nothing. Turn on one that leaves the machine:

```bash
docket setup notify enable ntfy --set topic=<a-topic-nobody-can-guess>
docket setup notify test ntfy
docket setup notify list
```

```text
ok Channel enabled: ntfy (ntfy)
-> Next: docket setup notify test ntfy

docket - channels
NAME      DIALECT   STATE     CAPABILITIES              CONTENT  SCOPE
command   command   disabled  notify                    minimal  built-in
console   console   enabled   notify, converse, decide  minimal  built-in
desktop   desktop   disabled  notify                    minimal  built-in
email     email     disabled  notify                    minimal  built-in
ntfy      ntfy      enabled   notify                    minimal  global
telegram  telegram  disabled  notify, converse, decide  minimal  built-in
webhook   webhook   disabled  notify                    minimal  built-in
```

`test` sends one synthetic event so you see it arrive before you need it. `desktop` needs a desktop
session on the machine running docket; `ntfy` reaches your phone; `telegram` can also let you
answer from the chat (the [delegating guide](DELEGATING.md) covers it). A notification carries
little by default (`content: minimal`: the pod, the task and its state), and it only tells you:
you answer with `docket task answer`. The service pushes what changed after every
sweep, and `docket run` pushes once when it finishes.

**See what would ask before you leave.** `docket pod check` asks docket what it would do with a
command, using the same gate function a live call goes through. It is a dry run and writes
nothing:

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

`ask` means a person must approve it, so overnight it parks the task. `allow` runs. Check the
commands your task is likely to need. For a task that has not finished, `docket task show <id>`
also lists, under `May ask you`, up to three of the policies that can stop it, and one note names
where to see the rest: `docket setup sandbox classes` for what is always asked and `docket setup
notify list` for who is notified.

**Decide what a pause does when nobody answers.** These are per-pod settings; `docket pod show`
prints the value in force and where it came from.

| Setting | Default | What it does |
| --- | --- | --- |
| `approvalMode` | `park` for the service and for `docket run` off a terminal | `park` holds the call for you; `refuse` fails the hop at once with `approval_unavailable`, for a pod nobody can answer |
| `approvalExpiryHours` | 24 | a parked approval left unanswered this long expires and denies; the task fails with `approval_expired` |
| `inputExpiryHours` | 72 | a parked question left unanswered this long moves the task to `blocked`, never `failed` |

```bash
docket pod set approvalMode refuse
docket pod set approvalExpiryHours 12
```

**Answer ahead, or widen what runs.** If you know a task will need one exact command, approve it
before it asks. The approval is single-use and belongs to that task:

```bash
docket task pregrant <task-id> "git push origin main"
docket pod set allowCommands uv,tox       # a binary the pod may run unattended
```

**When nobody is reachable at all: the `lights-out` profile.** `docket setup profile lights-out`
(every pod) or `docket pod set profile lights-out` (one pod) makes docket refuse a task before its
first hop unless the pod is locked down: isolation on, the jail's network recorded as `none`, an
external gate on every Implementer step (section 2), and no pod holding untrusted input, private
data and an outward action all at once, and a few more checks that `docket status` names. A refused
task names each missing piece:

```text
x task-39119178-2df0 failed - lights-out profile not met -- network: the jail's network is not cut by a recorded choice (docket setup sandbox network none, or docket pod set network none); external-gate: implementer step 'build' has no external gate (add 'gate: {external: <verifier command>}' to step 'build')
```

`docket status` shows what the pod still lacks under `profile`, then `lights-out, all requirements met`.
Under the profile a task's pauses are decided at a higher autonomy level: a question a pipeline
asks of a person fails the task up front (`a task at L4 has nobody to ask`) rather than parking it,
and a tool call that asks is denied at its deadline. The profile never loosens a policy: a `block`
stays a `block`.

**The limits.** A notification channel is a message, not a guarantee: if the phone is off or the
service is down, nothing arrives (section 4). Parking is the safe default but it is also a pause:
work that needs an answer does not progress until you give one.

---

## 2. The agent says it is done and it is not

**What goes wrong.** A model finishes with a confident summary and the tests fail, or no tests
ran. Prose is not evidence. Give each step that changes code a gate that reads an exit code.

**The verify command.** The Implementer's verify command runs in the task's own worktree after
every Implementer hop. A non-zero exit fails the task (`verification_failed`); it does not advance
to the next step.

```bash
docket pod set verify "python3 -m pytest -q" --member myapp-implementer
docket pod plan
```

```text
Pipeline: secure-build
  1. plan  myapp-lead (role lead)
  2. build myapp-implementer (role implementer)   gate: its verify command
  3. vet   myapp-security-vetter (role security-vetter)   gate: approve or send back to build
```

`docket pod plan` is the check that a gate is where you think it is: each step names its gate, and
nothing is started. A step with no `gate:` is trusted on the agent's word.

**Refuse a task that has nothing to check against.** With no verify command set, docket records
that verification was skipped and lets the task go on. To make that a failure instead:

```bash
docket pod set requireVerify true
```

An Implementer hop with no verify command then fails the task (`verifyCmd required but not set`)
and never reaches the next step.

**An outside verifier.** A step's gate can be a command you name, run in the task's worktree after
the hop. Its exit status is the verdict: 0 passes, 1 fails and 2 asks for a person (a mapping you
can change). The pipeline step looks like this:

```yaml
steps:
  - plan: lead
  - build: implementer
    gate: {external: "sh checks/verify.sh"}
```

A step carries one gate: `verify: true` or `gate: {external: ...}`, not both. Check the file with
`docket pod validate pipeline.yaml` and `docket pod plan --pipeline pipeline.yaml`; the plan then
reads `gate: external check 'sh checks/verify.sh'`. The full form, including how the verifier hands
reasons back to the retry, is in [Configuration, section 3.5](CONFIGURATION.md#35-change-the-orchestration-pipelines-and-blueprints).

**A reviewer's verdict.** A step can also end in a reviewer that must finish with `APPROVE` or
`REQUEST-CHANGES`, with a bounded number of rework cycles. That is useful, and it is a model
judging a model. Treat it as a second opinion, not as proof.

**The limits.** A gate is only as good as the command behind it: a verify command that always
passes is a gate that never closes. A passing gate says the check passed, not that the change is
what you wanted. Read the diff before you merge.

---

## 3. Tokens with no cap

**What goes wrong.** A loop that never converges, a task that is bigger than you thought, a model
that keeps reading files. docket measures tokens (never dollars) and bounds them at three levels.
Each limit says where its value came from and which setting raises it.

| Level | Setting | Default | When it stops |
| --- | --- | --- | --- |
| One hop's time | the step's `timeout`, then `docket pod set turnTimeoutS <seconds>` | 300 s | the hop ends at its clock |
| One hop's tokens | `AGENT_LOOP_TOKEN_BUDGET` (environment) | 100,000 | the hop ends at its token budget |
| Runaway loops | `AGENT_LOOP_MAX_ITERATIONS`, `AGENT_LOOP_MAX_TOOL_CALLS` (environment) | 200 rounds, 400 calls | the hop ends; these guard the machine, they are not budgets |
| One task | `docket task add "<text>" --max-tokens <n>` | none | before the next hop, the task fails as `budget` |
| One pod | `docket pod set budgetTokens <n>` | none | the task is left `blocked` and the pod's Lead is paused |

The pod cap can count a window instead of everything ever spent: `docket pod set budgetWindow day`
counts only the tokens since 00:00 UTC today, `week` since the latest Monday.

```bash
docket pod set budgetTokens 500000
docket pod set budgetWindow day
docket task add "Update the changelog" --max-tokens 200000
docket pod plan
```

```text
Limits
  plan clock    5m 00s (default)
  build clock   15m 00s (step)
  vet clock     5m 00s (default)
  rounds        200 (default)
  tool calls    400 (default)
  token budget  500k
```

When the pod cap is reached, the task shows as `blocked` in `docket inbox` and `docket status`
prints a `paused` field (`docket run --resume` clears it). Look at the spend, raise the cap if the spend was expected, and resume:

```bash
docket status
docket pod set budgetTokens 800000
docket run --resume
```

**The limits.** Both budgets are checked before a hop starts, so the hop in flight can finish past
the number; each hop is itself bounded by the per-hop limits above. The per-hop environment
variables are process-wide. For the background service, set them in the environment of the service
(on Linux a drop-in from `systemctl --user edit docket-serve`; see
[Configuration, section 3.9](CONFIGURATION.md#39-turn-loop-limits)). The counts are docket's own
measurement, not your provider's: the provider's record is the one that bills.

---

## 4. The process dies and nobody notices

**What goes wrong.** `docket run` works the queue once, from your terminal, and stops when the
terminal does. To keep working overnight you need the service:

```bash
docket start --help       # read it first
docket start              # the service, on 127.0.0.1:7331 by default
docket inbox
docket stop               # turns it off and removes its unit
```

`docket start` returns as soon as the service answers. It does not hold your terminal. It writes a
unit for your operating system's service manager (a systemd user unit on Linux, a LaunchAgent on
macOS), and from then on the manager owns the process. It changes your login's service
configuration, so run it once by hand from a terminal and watch it work before you rely on it.

**What the unit does.** On Linux the unit starts the service as `docket start --foreground`, and
restarts it five seconds after it exits with a failure. A stop that ran to its deadline (exit code
143) is counted as a clean stop, not a failure. It is wanted by `default.target`, so it comes back after
a reboot when you log in; with nobody logged in it runs only once you have run
`loginctl enable-linger`, which `docket start` tells you while that is off. On macOS the
LaunchAgent runs at load and is relaunched whenever the service exits unsuccessfully. The service's
log is `journalctl --user -u docket-serve -f` on Linux and `~/.docket/logs/service.log` on macOS.

**What survives a crash.** Each task is claimed before its first hop and every hop is saved as it
finishes, so a crash loses at most the hop that was running. The task that was running is later
settled as `failed` with a stale claim, and the service's next sweep continues it from the last
saved hop without repeating the hops that finished. Without the service, `docket run --resume` or
`docket task retry <id>` does the same, and `docket inbox` shows the task under `Failed` until you
run one of them.

**What does not survive.**

- **A sleeping machine stops everything.** A laptop that suspends stops the service, the sweeps,
  the routines and every hop in flight, and docket cannot prevent it. Keep the machine awake with
  your operating system's power settings, or run docket on a machine that does not sleep. Work in
  flight when it slept may come back failed; `docket inbox` will show it.
- **A dead service cannot notify you that it is dead.** The notification comes from the service,
  after a sweep. If the process is gone, so is the sender. The operating system restarts it, as
  above, but if the machine is off, asleep, or the manager is not running, nothing tells you.
- **A host with no service manager** gets the foreground form: `docket start` says so and runs in
  the terminal, so it ends with the terminal.
- **A reboot with nobody logged in** brings the service back only if linger is on (Linux).

**Check on it.** `docket status` has a `service` field that reads `running on :<port>` or `off`.
The service also answers `GET /health` on its address with no token. If knowing overnight matters
more than seeing it in the morning, point a monitor you already run at that address, from the same
machine or another; docket does not watch itself.

---

## 5. The morning review

**What you want.** What finished, what failed, what waits on you, what it spent, and a way to read
the change before you merge it.

```bash
docket inbox --peek
```

```text
docket - inbox

Needs you
  task-aa95622b-3ae6  myapp  Update the changelog for 0.3
    asks: tool call 'bash': 'git push origin production' matches high-risk action class 'prod-deploy'
    approve: docket task answer task-aa95622b-3ae6 --option approve_once
    deny:    docket task answer task-aa95622b-3ae6 --option deny
  task-b41c07d9-52ee  myapp  Rename the config module
    Q: Which name should the module take?
    options: settings (settings), config_v2 (config_v2)
    answer: docket task answer task-b41c07d9-52ee --option settings

Failed
  task-821f3096-4315  myapp  Add a --verbose flag
    why: verify failed
    next: docket task retry task-821f3096-4315

Done
  task-8f8dd5cf-0f28  myapp  Fix calc.add
    next: docket task show task-8f8dd5cf-0f28
```

Every item names the command that moves it forward: an approval takes `docket task answer <id>
--option approve_once` or `--option deny`; a failed or blocked task takes `docket task retry <id>`.

**Read it without losing your place.** A plain `docket inbox` advances a stored cursor, so a second
call shows only tasks that finished since the first. If you want to look, close the terminal and
look again later, use `--peek`, which reads without moving the cursor. `docket inbox --since
<iso-time>` shows what finished after a given time and also leaves the cursor alone. Failed,
waiting and blocked tasks stay listed until you deal with them; only `Done` is cut by the cursor.

**Then, for each task you care about:**

```bash
docket status --all                    # every pod: status, members, tasks by state
docket task show <id>                  # hops, evidence, runs, the worktree and the merge command
docket task diff <id>                  # what the branch changed, against the commit it started from
docket task trace <id>                 # every model call, tool call and token count, in order
docket log --summary                   # measured tokens per finished task
docket log verify                      # does the audit chain verify
```

`docket task show` prints the task's branch and the exact `git merge` command. Merging is yours:
docket never merges. `docket task diff` works after the worktree is removed. When you are done with a task,
`docket task prune --dry-run` shows which finished tasks' worktrees would be removed.

The audit log is hash-chained, so an edit to it, or the deletion of a line, is evident:
`docket log verify` prints `ok N chained line(s) verified clean`, or exits 1 and names the first
broken line. It is tamper-evident, not tamper-proof: one earlier generation survives rotation, so a
deleted log is visible, not impossible.

---

## What docket does not do

- **It does not keep the machine awake or running.** A suspended or powered-off machine stops
  everything, and a service that has died cannot report its own death.
- **It does not merge.** A task's work waits on its own branch until you merge it.
- **Isolation is on only where `docket init` recorded it.** It is on where it detected Landlock or
  Seatbelt, and `docket setup` and `docket status` show whether it is on here. With it off, an
  agent's shell commands run directly on your machine and an allowlisted interpreter can run any
  code; no policy closes that, only the jail.
- **Enforcement covers the tool calls docket dispatches**, not the whole system. A process started
  outside docket's turn loop is outside every gate on this page.
- **It reports tokens, not dollars.** Every count is docket's measurement; your provider's record
  is the bill.
- **A gate is only as good as its check**, and a reviewer's verdict is a model's opinion.

## Before you leave: a short list

```bash
docket setup                         # model endpoint, notifications and service lines all ok
docket setup notify test <channel>   # you saw the test arrive
docket pod plan                      # every step that changes code has a gate, and the budget is set
docket pod check '<a command it will need>' --role implementer   # allow, not ask, or approved ahead
docket status                        # the pod is not paused
docket start                         # the service, once you have watched one run by hand
docket task add "<one bounded task>" --max-tokens <n>
```

Then keep the first unattended run short: one bounded task, a cap on it, and a look at
`docket inbox --peek` an hour in.
