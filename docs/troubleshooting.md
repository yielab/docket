# Troubleshooting

Each entry starts with what you see, then why it happens, then what to do. Two commands answer
most questions before you read further:

```bash
docket setup          # what is configured and what is missing: model endpoint, notifications, sandbox, service
docket setup --fix    # the full health report, after repairing what can be repaired automatically
```

The words used here (pod, role, pipeline, hop, gate, escalation) are defined at the top of the
[Quick start](QUICK-START-DOCKET.md).

## Models and endpoints

### `docket setup` says the model endpoint is missing

**You see:** the `model endpoint` row starts with `x`, for example
`x model endpoint  no key for anthropic (ANTHROPIC_API_KEY)`, and the report ends with
`x Model endpoint missing. Run docket setup provider add <name>`.

**Cause:** no provider is registered yet, so every role still follows the built-in role policy,
which points at Anthropic.

**Fix:** register the endpoint you have. Registering applies the provider's preset, so every role
follows it:

```bash
docket setup provider add local http://127.0.0.1:8081/v1 --model local-model   # a server on this machine
docket setup provider add anthropic --credential <key>                          # or another built-in provider
```

### "no endpoint configured for this model"

**Cause:** the provider part of the model id (before the `/`) names no provider docket knows. The
fourteen built-in providers are `anthropic`, `openai`, `google`, `openrouter`, `ai-gateway`,
`groq`, `mistral`, `deepseek`, `xai`, `cerebras`, `together`, `ollama`, `lmstudio` and `local`
(`docket setup provider list`); anything else must be registered first.

**Fix:** for a built-in provider, `docket setup provider add <name>` stores its credential and
applies its preset. For any other server, register its URL:
`docket setup provider add <name> <base-url>`, or `docket setup provider add <file.yaml>` for a
full provider document. A credential authenticates a known endpoint; it cannot supply a missing
URL.

### "`<CREDENTIAL>` is missing (HTTP 401)" or "was rejected (HTTP 401)" after `provider add`

**Cause:** `provider add` probes `<base-url>/models` with the credential it resolved. A 401 or 403
still registers the provider, with a warning naming the missing or rejected credential:

```text
$ docket setup provider add mygw https://api.example.com/v1 --model gpt-4
ok Provider mygw - https://api.example.com/v1 - model gpt-4
! a credential is missing (HTTP 401)
```

**Fix:** pass the key itself (`docket setup provider add <name> --credential <key>`, which stores
it and probes again; it takes the key, never a variable name), or export the provider's
environment variable first. To replace a stored key, run `docket setup provider rotate <name>`.
`docket setup provider show <name>` names the dialect, the base URL and the credential the
provider expects; `docket pod show <member> --json` shows in `provider.credential.source` whether
that member resolved it (`env` or `store`) or not (`none`).

### "cannot reach `<url>`: ..." or "timed out after Ns calling `<url>`"

**Cause:** the endpoint is not reachable: a wrong URL, a local server that is not running, or a
network or firewall problem. A large request to a slow local server can also take longer than the
turn allows.

**Fix:** check the server answers (`curl <base-url>/models`), compare the URL with
`docket setup provider show <name>`, and run again.

### "HTTP 4xx/5xx from `<url>`: ..."

**Cause:** the provider rejected the request. The text after the colon is the provider's own
response, cut at 500 characters. The usual reasons are a model id the provider does not know
(often a 404 with "model not found"), a missing or expired key, or a request larger than the
model's context window.

**Fix:**

- A bad model id: see the next entry.
- A bad key: `docket setup provider rotate <name>`.
- A context overflow: see [Large context and token use](#large-context-and-token-use).

### A member runs on the wrong model, or its model id is rejected

**Cause:** the role-to-model mapping points at a model id that is misspelled, retired or not
offered by the provider.

**Diagnose:**

```bash
docket pod show <member>        # the member's resolved model and endpoint
docket setup model              # the role-to-model mapping and where each value comes from
docket setup provider show anthropic   # the model ids a provider document lists
```

**Fix:** change the mapping with docket, which validates the id, applies it to every member of
the role and writes an audit line. Do not edit a member's metadata file by hand.

```bash
docket setup model set reviewer anthropic/claude-opus-5-5   # one role, every member of it
docket setup model preset anthropic                          # every role, from a provider's preset
```

The `anthropic` preset puts `anthropic/claude-haiku-5-5` on the roles of the cheap class (the
Lead), `anthropic/claude-sonnet-5-5` on the strong ones (the Implementer, the Reviewer), and keeps
`anthropic/claude-opus-5-5` as the premium choice for a role you pin yourself.

## Large context and token use

### A turn sends a very large context, or token use keeps climbing

**Cause:** docket's turn loop sends the hop's conversation so far on every model call. Each
pipeline step keeps its own history and long histories are condensed, but a long step, a large
tool result or a large instruction file still makes every call large.

**Fix:**

- See where the tokens go. Every figure is measured; docket shows no dollar figure, and your
  provider's bill is the record of spend ([Known limits](README.md#known-limits)).

  ```bash
  docket status            # this pod: tasks, measured tokens, the last run
  docket status --all      # every pod
  docket log --summary     # measured tokens per accepted task, and the share read from the cache
  ```

- Move the role to a model with a larger window, or a cheaper one:

  ```bash
  docket setup model set <role> <provider/model>
  docket setup model preset openrouter-free   # or apply a whole preset; `docket setup model preset` lists them
  ```

- Cap the pod: `docket pod set budgetTokens <N>` stops the pod's work once its counted tokens
  reach N (see [A task stays blocked](#a-task-stays-blocked-pod-budget-reached)).

### A tool result is cut short

**Cause:** a tool result over `DOCKET_TOOL_MAX_OUTPUT_CHARS` (default 30,000 characters) is cut.
A provider registered without a credential, or marked `local: true`, also gets the `local` model
profile, which caps a tool result at about 2% of the model's context window and a `read` at about
5%, once the window is known (`docket setup provider show <name>` shows it).

**Fix:** nothing, usually: the cap is what keeps a small-context model working. To cut results
further, lower `DOCKET_TOOL_MAX_OUTPUT_CHARS`. To give results more room, register the model with
its real window (`--ctx`).

### A hop stops at a limit

**You see:** a hop ends with a message such as
`exceeded max_iterations=200 (source: default; raise AGENT_LOOP_MAX_ITERATIONS)`. Each stop names
its limit, where the value came from and the setting that raises it.

**Cause:** docket bounds every hop:

| Limit | Setting | Default |
| --- | --- | --- |
| Wall-clock time | the pipeline step's `timeout`, then the pod's `turnTimeoutS`, then `AGENT_LOOP_WALL_CLOCK_TIMEOUT_S` | 300 s |
| Measured tokens in one hop | `AGENT_LOOP_TOKEN_BUDGET` | 100,000 |
| Consecutive denied tool calls | `AGENT_LOOP_MAX_CONSECUTIVE_TOOL_DENIALS` | 3 |
| Model round-trips | `AGENT_LOOP_MAX_ITERATIONS` | 200 |
| Tool calls | `AGENT_LOOP_MAX_TOOL_CALLS` | 400 |

The last two guard against a runaway loop. They belong to the machine, so a pipeline step that
declares `maxIterations` or `maxToolCalls` is refused.

**Fix:** a step that needs more time raises its own `timeout` in the pipeline file, or set
`docket pod set turnTimeoutS <seconds>` for the whole pod. Before you raise a guard, read the
transcript (`docket task trace <task-id>`): a guard stop on real work is rare.

## Running tasks

### `docket run` says "No pending tasks"

**Cause:** nothing is queued for this pod, or you are outside its repository and docket picked
another pod (or none).

**Fix:**

```bash
docket task list                       # what the pod has, and in which state
docket task add "Describe the change"  # queue a task
docket run --pod <name>                # name the pod when you are outside its repository
```

### A task stays `blocked`: "pod budget reached"

**You see:**

```text
$ docket run
! task-c410e91a-5e2d blocked - pod budget reached (512340 of 500000 tokens counted) before implementer
```

**Cause:** before every hop, docket compares the pod's counted tokens (input minus cache reads,
plus output) with the pod's `budgetTokens`. Once the cap is reached the task is left `blocked`,
never retried on its own, and the pod is paused: every further task of the pod is refused until
you clear the pause.

**Fix:** check the spend, then raise the cap if it was expected, and resume:

```bash
docket status                        # measured token use
docket pod set budgetTokens <N>      # raise the cap
docket run --resume                  # clear the pause and put every blocked task back on the queue
```

`docket run --resume` prints `Unblocked 1 blocked task(s) in pod '<pod>'`. To put back a single
task without clearing the pause, use `docket task retry <task-id>`.

### A task stays `waiting_approval` and nobody noticed

**Cause:** a tool call matched a policy that asks a person first. Under the background service, or
a `docket run` without a terminal, the task parks instead of waiting: it records the exact call
and stops. Nothing tells you unless a notification channel that delivers is on. `console`, the
only channel on by default, sends nothing.

**Fix:**

```bash
docket inbox                                                 # everything that needs you, across every pod
docket task answer <escalation-id> --option approve_once     # grant it: the same hop runs again
docket task answer <escalation-id> --option deny             # deny it: the task fails with approval_denied
docket setup notify enable desktop                           # or ntfy, telegram, webhook, email
```

A task id works in place of the escalation id; it answers the task's newest pause. A granted hop
runs again with a single-use grant for that exact call, so the agent is not asked twice.

Left unanswered, a parked approval expires after the pod's `approvalExpiryHours` (24 by default)
and the task fails with `approval_expired`, which tells "nobody answered" apart from a `deny`.
`docket pod set approvalExpiryHours <hours>` changes it per pod.

### A task stays `waiting_input`

**Cause:** someone needs to answer a question, not grant a permission: a pipeline `input` step
asked it, or an agent asked it through its `consult` tool instead of guessing.

**Fix:**

```bash
docket task answer <escalation-id>                           # on a terminal: shows the question and asks
docket task answer <escalation-id> --option <option-id>      # a question with options
docket task answer <escalation-id> "<answer>"                # a question with one free-text field
docket task answer <escalation-id> --field name=value        # a question with several fields; repeat --field
```

The task goes back on the queue; the next `docket run` (or sweep of the service) continues it. A
question left unanswered past its deadline (`inputExpiryHours`, 72 by default) moves the task to
`blocked`, never `failed`; `docket task retry <task-id>` puts it back once you can answer.

### A task fails with `approval_unavailable`

**You see:** the task fails naming a tool, a call id and a policy id, and no approval was created.

**Cause:** the pod's `approvalMode` is `refuse`, so a call that needs a person ends the hop at once
instead of waiting. With a small local model a frequent trigger is `echo "..." > file`: a
redirected `echo` is allowed only when every target is inside the workspace, so a redirect into
`/tmp`, `~`, a `$VAR` path, or after a `cd` the gate cannot follow, asks. With isolation off, so
does any program that is not on the allowlist (`uv`, `tox`, `rm`, ...); `python`, `pytest`, `git`
and `npm` are on it.

**Fix:** let the call reach a person (`docket pod set approvalMode park`, or `wait`), add the
program to the pod's own allowlist (`docket pod set allowCommands uv,tox`; see
[Security](SECURITY-SIMPLE.md)), or reword the task so it avoids the gated action.

### A task fails with `verification_failed`

**Cause:** the Implementer's hop is gated on its verify command, and the command exited non-zero.
The task fails at once. docket retries only a timeout or an endpoint error in the agent's turn,
never a failing check or a rejecting verdict.

**Fix:** read the command's output, then fix the cause or change the command:

```bash
docket task trace <task-id>                                       # the verify command's output (secrets redacted)
docket pod set verify "npm test" --member <pod>-implementer       # change the command
docket task retry <task-id>                                       # run it again, keeping the hops it finished
```

The command runs in the task's git worktree when there is one, otherwise in the pod's codebase
root. If it fails only because of the directory it ran in, make the command independent of the
working directory.

### A test that opens a local port fails the gate under the jail

**You see:** a verify command, a `run:` step or a `bash` call fails with `PermissionError: [Errno 1]
Operation not permitted` (or `EPERM`) on a bind or connect to `127.0.0.1`, and the same test passes
when you run it yourself.

**Cause:** with isolation on, a jailed command runs with the pod's network, and the default is
`none`. On Linux (the Landlock backend) `none` denies creating any TCP or UDP socket, so there is
no loopback either: the test never reaches a port, its own included. A Unix socket is not
affected. On macOS the Seatbelt profile denies all network access the same way (read from the
profile, not tested here).

**Fix:** pick the narrowest way out that fits:

- Have the test use a Unix socket under the working tree instead of a TCP port. It needs no grant.
- Use the Docker backend, `docket setup sandbox backend docker`: a container run with network
  `none` still has its own loopback, so a server and its client in one command reach each other
  (and nothing outside). The container runs the configured image (`DOCKET_SANDBOX_IMAGE`), so it must contain the
  command's toolchain.
- Let the pod reach the network, `docket pod set network open --widen`. This opens every host
  for that pod's `bash`, `run:` steps, checks and MCP servers, not only loopback, and it asks
  first (`--yes` skips the question). Undo it with `docket pod set network none`.

### A task fails with "reviewer rejected" or an unreadable verdict

**You see:**

```text
$ docket run
x task-91a2c410-7b3f failed - reviewer rejected after 1 rework cycle(s): REQUEST-CHANGES
```

**Cause:** the reviewer's verdict is read from the handoff it declares, else from the last line of
its reply that starts with `APPROVE` or `REQUEST-CHANGES` (Markdown decoration is ignored; a word
in the middle of a line does not count). `REQUEST-CHANGES` sends the task back for rework a
bounded number of times: one by default, `max` on the routing step of a pipeline, or the pod's
`maxReworkCycles` when no pipeline is bound. One more rejection fails the task
(`review_rejected`); a reply with no verdict fails it too (`reviewer_verdict_unparseable`).

**Fix:** read the reviewer's full reply with `docket task trace <task-id>`, fix what it asked for,
then queue the work again. `docket task retry <task-id>` keeps the hops already finished;
`docket task add` starts clean.

### `pod '<name>' has no lead — cannot dispatch`

**Cause:** the pod's Lead is missing. Every pod needs exactly one, because the Lead receives each
task first. docket never removes the Lead on its own (`docket pod remove` refuses it), so this
means its workspace was deleted by hand.

**Fix:** `docket pod add lead`, or delete the pod and create it again
(`docket pod delete --confirm <name>`, then `docket init`).

### A member is missing from the pod

**Fix:**

```bash
docket pod show             # the pod's members, their roles and models
docket pod add <role>       # add one back; `docket pod roles` lists the roles
docket setup --fix          # the health report; also repairs file modes, policies and the task ledger
```

### An agent works in the wrong directory, or mentions another project

**Cause:** the pod was created from another directory, or with another `--codebase`. Each member
works only in its own pod's codebase.

**Fix:** `docket status` shows the pod's `path`. If it is wrong, delete the pod and run
`docket init` again from the right directory.

## The background service

### `docket start` returned, but nothing runs

**Cause:** `docket start` hands the service to systemd (Linux) or launchd (macOS) and returns once
it answers. It works the queues on its sweeps, every `--interval` seconds (30 by default), so a
new task waits until the next one.

**Diagnose:**

```bash
docket status                        # the `service` field says whether the service is running
docket setup                         # the `background service` line: pid, port and the saved options
journalctl --user -u docket-serve -f # the service's log on Linux
```

On macOS the log is `~/.docket/logs/service.log`. Each log line starts with its UTC time.

### The service is not running after a reboot

**Cause:** on Linux a user unit starts at boot only for a user whose systemd session lingers;
otherwise it starts when you log in. `docket start` says so while lingering is off.

**Fix:** `loginctl enable-linger`, then `docket start`.

### `docket start` blocks the terminal and stops when you close it

**Cause:** the machine has neither systemd nor launchd, so `docket start` runs the service in the
foreground and says so.

**Fix:** keep it under a supervisor of your own (a container, tmux, an init script) that runs
`docket start --foreground`.

### "docket is already running"

**Cause:** one service runs per docket home, and `docket start` refuses to start a second one,
whatever options you give it.

**Fix:** `docket stop`, then `docket start` with the options you want. An option you give
replaces its saved value; the others are kept.

## Notifications and Telegram

### The Telegram bot does not answer

Check these in order:

1. **It is not a chat.** docket's bot understands three commands: `/status`,
   `/delegate <task>` and `/answer <id> <option or text>` (the id is the escalation id, or a task
   id for the task's newest pause). It refuses plain text, never writes first, and answers
   `/delegate` and `/answer` with a task id or a confirmation, never with the pipeline's output.
   Read results with `docket task list` and `docket task trace <task-id>`.
2. **The service is not polling the bot.** The bot runs only inside a service started with
   `--telegram`; the `background service` line of `docket setup` lists `telegram` among the saved
   options when it was. Fix:
   `docket stop`, then `docket start --telegram`.
3. **No bot token is stored.** `docket setup secret list` should show `TELEGRAM_BOT_TOKEN`; the
   service log says `no TELEGRAM_BOT_TOKEN configured` when it is missing. Fix:
   `docket setup notify enable telegram --chat <chat-id> --token <bot-token>`.
4. **The chat is not bound.** Only a chat bound to a pod member may use the bot; anyone who can
   post in a bound chat can approve, deny and delegate as that member. Another chat gets a plain
   refusal, recorded in the audit log as `telegram.unauthorized`. Diagnose with
   `docket log | grep telegram.unauthorized`; fix with
   `docket setup notify bind <member> --chat <chat-id>`. Only a pod's Lead can take `/delegate`.
5. **Another program polls the same bot.** Telegram delivers a bot's messages to one poller only.
   A service log line `[serve] telegram: Telegram HTTP 409: ...` means something else holds the
   poll; stop it, or give docket a bot of its own.

### Telegram notifications do not arrive

**Cause:** a push to a chat comes from the `telegram` notification channel, not from the bot's
replies. The channel stays off until it names the chats it may write to, and a send failure is
logged by the service as a `[serve] telegram:` line.

**Fix:**

```bash
docket setup notify enable telegram --chat <chat-id>    # names the chat; binds every pod's Lead to it
docket setup notify test telegram                       # one test message
```

To move a member to another chat, `docket setup notify unbind <member>`, then
`docket setup notify bind <member> --chat <chat-id>`.

## Trace export

### Traces arrive in Langfuse, but Input and Output are empty

**Cause:** the exporter is at privacy level `minimal`, the default for every built-in destination.
It sends the run's structure (model and tool names, timing, token counts, pass or fail) and none
of its content, so there is nothing to show in those columns.

**Fix:** decide what that destination may receive, then widen it deliberately:

```bash
docket setup export privacy langfuse                              # what leaves today
docket setup export preview langfuse --level conversation         # what would leave, without sending it
docket setup export privacy langfuse conversation                 # lists the new content and asks
```

`actions` adds tool arguments and error text; `conversation` adds prompts, replies and tool
results, and gives each trace the task as its Input and the last answer as its Output; `full`
adds the system prompt. The change applies to sessions that start afterwards: content is captured
only while an exporter allows it.

### A change to an exporter has no effect

**Cause:** a running service starts its exporters once and keeps the destinations and levels it
started with, a narrower level included.

**Fix:** after `docket setup export enable`, `disable` or `privacy`, run `docket stop` and then
`docket start` (it keeps its saved options). A `docket run` picks the change up at once.

### Nothing arrives at the destination

**Cause:** the exporter is disabled, its credential no longer resolves (it is then skipped without
a message at the start of a turn), or deliveries fail.

**Fix:**

- `docket setup export list` shows whether it is enabled.
- `docket setup export show <name>` shows its `exported`, `dropped` and `failed` counters and the
  last error.
- `docket setup export test <name>` probes the endpoint without changing anything.
- `docket setup --fix` warns about an enabled exporter that failed since its last success.
- `DOCKET_NO_EXPORT` and `DOCKET_NO_TRACE` must be unset.

## Files and workspaces

### "Permission denied" on a file under `~/.docket`

**Fix:** `docket setup --fix`. It sets `fleet.json` and the secrets files to owner-only (`600`),
installs the baseline policies, re-syncs the task ledger, then prints the health report.

### A member's instruction files are missing or out of date

Each member has a workspace (`docket pod show <member>` prints its `Workspace:` path) holding:

- `SOUL.md`, `AGENTS.md` and, for an Implementer with a verify command or resources, `TOOLS.md`:
  generated from the member's role. `docket pod update` re-renders them when they are stale.
- `INSTRUCTIONS.md` (optional) and `MEMORY.md`: your notes for this member. docket composes them
  into the member's prompt and never writes them after creating `MEMORY.md`'s header.
- `HEARTBEAT.md`: the member's task ledger.
- `WORKFLOW_AUTO.md`: the startup instructions for anyone who opens the workspace outside docket.
  docket's own turns do not read it.

What a pod learns by itself is kept apart, in the pod's memory, and you review it with
`docket pod memory list`, `approve`, `refuse`, `revert` and `reset`.

**Fix:**

```bash
docket pod update            # re-render stale SOUL.md, AGENTS.md and TOOLS.md
docket setup --fix           # re-seed a missing or stale WORKFLOW_AUTO.md
docket pod reset <member>    # clear the member's ledger and rebuild its generated files
```

`docket pod reset` leaves `MEMORY.md`, `INSTRUCTIONS.md` and the pod's memory as they are.

## Getting help

1. Run `docket setup --fix` and read the lines marked as critical.
2. Read what happened:

   ```bash
   docket task show <task-id>          # one task's hops, evidence and runs
   docket task trace <task-id> --tail  # follow a task's trace while it runs
   docket log                          # the audit log: what was authorized and done
   docket log verify                   # check that the audit log's hash chain is intact
   ```

3. Check the configuration: `docket pod show <member>` and `docket status --all`.
4. Try a small task: `docket task add "Create HELLO.md containing: hello"`, then `docket run`.
5. Open an issue at <https://github.com/yielab/docket/issues> with the output of `docket setup`
   and the failing command. Read both before you paste them: remove any key, path or name you do
   not want public.
