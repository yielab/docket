# Delegating work to docket from a conversation

You are in the middle of something: a session with a coding assistant, or a chat on your phone.
A smaller job comes up that should not wait for you and should not eat the session: bump the
dependencies, write the missing tests for one module, draft the changelog. You want to hand it
to the team docket runs for that repository, keep working, and read the result later.

A conversation has two doors into docket. A coding assistant that speaks MCP can queue and track
work through `docket start --mcp`. And you can queue and answer from a chat through docket's
Telegram bot. This page shows both, what each can and cannot do, and how to choose.

Both doors do the same thing at the core: they **queue a task**. They do not run it in the
conversation and they do not carry the result back into it. A task runs when something works the
queue, and that is the background service (see [Leaving work running](UNATTENDED-RUNS.md)) or a
`docket run` you start. The task goes through the same gates as one you queued from the terminal,
and its change waits on its own branch until a person merges it.

It assumes a pod already exists for the repository (the [Quick start](QUICK-START-DOCKET.md)).
Output shown was captured through a pipe; ids and times differ on your machine.

---

## The result is in docket, not in the chat

After you delegate, the task is a record in docket's home. Read it from the terminal:

```bash
docket task list                  # the pod's queue, with the state of each task
docket task show <id>             # hops, evidence, runs, the worktree and the merge command
docket task diff <id>             # what the task's branch changed
docket inbox --peek               # what needs you, what failed, what finished
```

The queue answers with the new task's id, nothing else. That id is the thread you pull later.

---

## Door 1: a coding assistant, through MCP

**The problem.** The assistant is already open on your code. You want it to say "queue that for
docket", check later whether it finished, and approve or deny what the team asks, without you
switching windows.

**What it is.** `docket start --mcp` serves docket's control plane as an MCP server on standard
input and output. Your assistant starts it as a child process and talks to it over its pipes. There
is no network listener, no port and no token: the process can be started by whoever can start
programs as you, which is the same trust boundary the command line already has. Every tool call
writes an audit-log line named `mcp.<tool>` before the work begins, so a call is recorded even if
it then fails.

**Install the extra.** The MCP library is optional. Without it, the command says so and exits 1:

```text
$ docket start --mcp
The 'mcp' package is not installed — `docket start --mcp` needs the optional MCP extra.
Install it with:  pip install 'docket[mcp]'
(uv projects:      uv sync --extra mcp   or   uv pip install 'docket[mcp]')
```

With it installed, the server prints one line to stderr (stdout carries the protocol) and waits:

```text
docket start --mcp: stdio transport starting (12 tools: status, pods, queue, runs, inbox, escalations, usage, delegate, dispatch, retry, resolve, task_pregrant) — Ctrl-C/EOF to stop
```

**Register it with your assistant.** Every MCP-capable assistant has its own place for this, so
use its documentation. What you give it is a command and its arguments, in the shape most clients
share:

```json
{
  "mcpServers": {
    "docket": { "command": "docket", "args": ["start", "--mcp"] }
  }
}
```

Use the full path to `docket` if the assistant's environment does not have it on its `PATH`. For a
look-but-do-not-touch connection, add `--read-only`:

```json
{ "command": "docket", "args": ["start", "--mcp", "--read-only"] }
```

```text
docket start --mcp: stdio transport starting (7 tools: status, pods, queue, runs, inbox, escalations, usage) — Ctrl-C/EOF to stop
```

**The tools.**

| Tool | Reads or writes | What it does |
| --- | --- | --- |
| `status` | read | the fleet's status: channels, every agent's model |
| `pods` | read | every pod and its members (id, role, model) |
| `queue` | read | one pod's tasks, in every state (`project`) |
| `runs` | read | dispatch run records, newest first, or one by `run_id` |
| `inbox` | read | what needs a person, what failed, what finished (`since` optional) |
| `escalations` | read | the pending and settled pauses, each with the options that answer it |
| `usage` | read | measured token usage, never a dollar figure |
| `delegate` | write | queue a task: `project`, `description`, `priority` (`high`, `normal` or `low`) |
| `retry` | write | put one failed or blocked task back on the queue |
| `resolve` | write | answer one pause: an approval, a question, a gate |
| `dispatch` | write | work a pod's queue now, in the background (see below) |
| `task_pregrant` | write | approve one exact command for one task ahead of time, single-use |

**Delegate something.** Ask the assistant in plain words ("queue this for docket on the `myapp`
pod: add a docstring to a.py"). Underneath it calls `delegate`, and gets the task record back:

```json
{
  "id": "task-422c0797-59ea-487f-a47b-068d4157c221",
  "description": "Add a docstring to a.py",
  "priority": "low",
  "channel": "mcp",
  "status": "pending",
  "hops": []
}
```

(The record carries more fields; these are the ones to look at.) The task is `pending`. A
description is limited to 500 characters, as it is for `docket task add`; a longer one is refused
with the limit named. For a bigger job, put the detail in a file in the repository and name the
file in the description.

**Answer what the team asks.** When a task parks on an approval or a question, `inbox` or
`escalations` lists it with an id (`esc-...`). `resolve` settles it by that id, with an option id
for an approval (`approve_once`, `approve_task` or `deny`) or with `content` for a question:

```text
resolve {"escalation_id": "esc-71ea6b26ba5a", "content": {"answer": "yes, ship it"}}
-> {"ok": true, "escalation": "esc-71ea6b26ba5a", "state": "resolved"}
```

The pause's own schema decides what `content` must look like, and the question or approval is
screened by the same input policies as an answer from any other surface. A second `resolve` of
the same id raises an error (`escalation ... is not pending`); a repeat never reports success.
`retry` likewise refuses a task that is not failed or blocked. Answering sets the task back on the
queue; it continues when the queue is next worked.

**What the assistant can and cannot do.**

- It goes through the same gates as the terminal. `dispatch`, `delegate` and `resolve` call the
  functions the command line and the HTTP API call; there is no MCP-only path around an approval,
  a budget or a verify gate.
- It can approve. `resolve` with `approve_once` answers an approval exactly as `docket task answer`
  does. If the assistant that delegates a task is the same one allowed to resolve its approvals,
  you have given one session both halves. When you want the approval to stay yours, register the
  assistant with `--read-only`, and answer from your terminal or your phone.
- It does not reach beyond docket. The server only exposes docket's tools; a task's agents still
  run inside docket's own tool-call gate. Enforcement covers the tool calls docket dispatches,
  not the whole system.

**`dispatch` lives and dies with the server.** `dispatch` starts the pod's real pipeline in a
background thread of the MCP server process and returns a run id at once; poll `runs` with that
id. The server process belongs to the assistant, so when the assistant closes it, a run it started
ends with it. Work you want finished while you are away should be queued with `delegate` and
worked by the background service, which belongs to your operating system, not to the session.

**The limits.** The MCP server does not hand back what the agents wrote; read that through the
`docket task` commands. It is stdio only. And a task delegated this way does not start until something works the
queue: with no service and no `docket run`, it sits `pending`.

---

## Door 2: the chat bot

**The problem.** You are away from the computer. You want to queue a small task from your phone,
see what needs you, and answer an approval without opening a laptop.

**What it is.** docket can poll its own Telegram bot. The bot is **inbound-only**: it answers a
message it received and never sends anything on its own. It understands three commands.

| Command | What it does |
| --- | --- |
| `/status` | lists what needs you in the bound pod: waiting tasks and pending escalations with the command that answers each, then failed tasks |
| `/delegate <task description>` | queues a task; the reply is the task id |
| `/answer <id> <option or text>` | settles one pause through the same function `docket task answer` uses |

Any other text gets a reply that lists these verbs. There is also an inert `/wire` handshake used
during setup. It is not a conversation: there is no free text, no implicit delegate, and no
implicit approval of the most recent question.

**Set it up.** Connecting Telegram stores the bot token, allows your chat and binds every pod's
Lead to it, and sends nothing. Then start the service with the bot on:

```bash
docket setup notify enable telegram --chat <chat-id>
docket start --telegram
```

`enable telegram` takes the token from `--token`, else `TELEGRAM_BOT_TOKEN` in the environment,
else a hidden prompt on a terminal, and keeps it in docket's secret store. `docket start` saves
`--telegram` with its other options, so a later bare `docket start` keeps polling the bot. With no
token stored the bot idles and checks again about every 30 seconds instead of failing.

**Use it.** In the bound chat:

```text
/delegate bump the pytest pin and run the unit tests
Queued for pod 'myapp': [task-...]

/status
/answer esc-1a2b3c4d5e6f approve_once
Resolved esc-1a2b3c4d5e6f.
```

`/answer` takes an option id for an approval (`approve_once`, `approve_task`, `deny`). If the text
is not one of an escalation's options, the bot replies with the option ids and settles nothing.
A question whose answer has more than one field cannot be answered in one chat message; the reply
names `docket task answer <task-id> --field name=value` for it.

**What the bot checks.**

- **The binding is the whole authorization.** Only a chat id with a binding may check status,
  delegate or answer. An unbound chat is refused (`This chat is not wired to a docket agent.`) and
  the attempt is audited, without the message body. Anyone who can post in a bound chat can
  approve, deny and delegate as that pod's Lead, so bind a private chat that only you are in.
  `docket setup notify unbind <member> --yes` removes a binding at once.
- **One pod.** `/status`, `/delegate` and `/answer` act on the pod the chat is bound to. A task
  or escalation of another pod is refused as not found, and the reply does not name the other pod.
- **Text is screened.** A `/delegate` description goes through the input policies as untrusted
  text before anything is queued. A policy that blocks it refuses the message; there is no per-
  message approval for a chat message the way there is for a tool call.
- **Only a pod Lead can be delegated to.** A chat bound to another member can check status but gets
  a refusal on `/delegate`.

**Getting a push when something needs you.** The bot never messages you first. If you want the
phone to buzz when a task needs an answer, that is the separate `telegram` notification channel,
which `enable telegram` turns on in the same command: it pushes only to the chat ids you listed,
and a push carries little (the pod, the task, its state). It is covered in
[Leaving work running](UNATTENDED-RUNS.md).

**The limits.** The bot queues work and settles pauses; it does not carry a task's output back, and
it does not run anything on its own. It polls only while the service runs, so a stopped service, a
sleeping machine or a host with no network leaves the bot silent. A chat that was bound once stays
bound until you unbind it.

---

## Which door

| You are | Use |
| --- | --- |
| in a session with a coding assistant and want it to hand work off and look it up | MCP, with `delegate` and the read tools |
| away from the machine, wanting to queue or answer from your phone | the chat bot |
| wanting a person, not the assistant, to hold the approvals | MCP with `--read-only`, plus the chat bot or your terminal for `/answer` |
| leaving work running for hours | either door to queue, plus the service to work it |

You can use both at once: they reach the same queue, and every call lands in the same audit log,
tagged with the channel it came through.

## What both doors do not do

- **They do not run the work in the conversation.** They queue. The service, or a `docket run`,
  works the queue.
- **They do not return the result.** The reply is a task id. Read the outcome with `docket task
  show`, `docket task diff` and `docket inbox`.
- **They do not merge.** A person merges a task's branch.
- **They do not bypass a gate.** An approval, a verify command or a token cap that applies at the
  terminal applies here. Isolation is on only where `docket init` recorded it, and with it off an
  allowlisted interpreter can run any code; enforcement covers the tool calls docket dispatches,
  not the whole system.
- **They are recorded.** Every call, from either door, is in the audit log, which is hash-chained
  and tamper-evident; `docket log verify` checks it. Tamper-evident means an edit or a deletion
  shows. It does not mean it cannot happen.
- **They report tokens, not dollars.** `usage` and `docket status` carry docket's own measured
  counts and no dollar figure.
