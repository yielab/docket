# Command Reference

Generated from the live Typer registry by `scripts/gen_cli_docs.py` — do not hand-edit. Regenerate with `uv run python scripts/gen_cli_docs.py` after changing any CLI help string; `scripts/gen_cli_docs.py --check` fails CI on drift.

Complete reference for all docket commands, rendered from each command's own `--help` text so the CLI and this document can never drift apart.

## Table of Contents

- [Daily](#daily)
- [The pod](#the-pod)
- [Machine](#machine)
- [Global Options](#global-options)
- [Exit Codes](#exit-codes)
- [Environment Variables](#environment-variables)
- [Tips and Tricks](#tips-and-tricks)
- [Next Steps](#next-steps)

## Daily

### init

**Usage:** `docket init [project] [location]`

**Arguments & options:**

- `[project]` — The pod's name; defaults to the current directory's name.

- `[location]` — The codebase (or a workdir blueprint's working directory); defaults to the cwd.

- `--blueprint` — The pod shape: build, respond, operate, routine (default build).

- `--pod` — 'full': Lead, Implementer and Reviewer (build blueprint only).

- `--with` — Roles to add to the lean pod, comma-separated: any role `docket pod roles` lists.

- `--codebase` — The location, as an option instead of the argument.

- `--workdir` — --codebase under the name a respond, operate or routine pod reads.

- `--name` — The pod's name, as an option instead of the argument.

- `--from` — Provision pods and agents from one JSON or YAML file; excludes every other option.

- `--recipe` — Apply a shipped recipe (docket pod recipes) or a recipe directory afterwards.

- `--no-apply` — Provision only; print the docket pod update command for .docket/ or the recipe.

- `--accept` — Allow exactly the commands a repository brings, by the review code a refused init printed.

- `--json` — Print a refused review as JSON (status, reviewCode, items).


Create the team for this repository or folder: a pod of agents that owns it.

With no arguments the pod is named after the current directory and holds a Lead and an Implementer (ids `<pod>-lead`, `<pod>-implementer`). A `.docket/` directory next to the code, what `docket pod export` writes, is validated first and applied after provisioning, so the repository's own team definition is what you get; `--recipe` starts from a shipped team instead.

Example: docket init --recipe secure-build


---

### status

**Usage:** `docket status`

**Arguments & options:**

- `--all` — Show every pod

- `--json` — Emit JSON

- `--history` — Show tokens per day

- `--days` — With --history, only the last N days

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Show where a pod stands: tasks, tokens, outcomes and the last run; every pod with --all.

Tokens are measured; docket reports no dollar figure. --all --json also carries the fleet inventory (agents, channels).

Example: docket status --all


---

### inbox

**Usage:** `docket inbox`

**Arguments & options:**

- `--json` — Emit JSON

- `--since` — Show tasks finished after this ISO time; leaves the cursor alone

- `--peek` — Read without advancing the cursor


List what needs you across every pod: approvals, questions, failures, finished work.

Every item carries the exact docket command that moves it forward. A plain call advances a cursor so a repeat call shows only newly finished tasks; --peek and --since do not.

Example: docket inbox --peek


---

### task

**Usage:** `docket task`

Queue, inspect and answer a pod's tasks.

### task add

**Usage:** `docket task add <text>`

**Arguments & options:**

- `<text>` — What the task should do

- `--priority` — Queue priority (default: `normal`)

- `--brief` — A TaskBrief JSON file

- `--external-ref` — A label from your plan of record, stored verbatim

- `--idempotency-key` — Queue once: a second add with this key adds nothing

- `--base-ref` — Branch or commit the task worktree starts from

- `--pipeline` — Pod-local pipeline or recipe name for this task

- `--gate` — Command run as an extra gate after the implementer

- `--max-tokens` — Token budget across the task's hops

- `--autonomy` — Level its pauses are decided at; only narrows the pod profile's ceiling

- `--var` — Pipeline variable for this task; repeat for several

- `--escalation-expiry-minutes` — Expire its approvals and questions after N minutes, if sooner than the pod's window

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Queue a task for the pod; `docket run` works the queue.

Example: docket task add "fix the login redirect"

### task list

**Usage:** `docket task list`

**Arguments & options:**

- `--json` — Emit JSON

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


The pod's task queue: short id, status, priority and what each task is.

Example: docket task list --json

### task show

**Usage:** `docket task show <ref>`

**Arguments & options:**

- `<ref>` — Task id, short id, unique prefix, run id or escalation id

- `--json` — Emit JSON

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


One task's whole story: hops, evidence, runs, corrections and its worktree.

Example: docket task show task-04ff

### task diff

**Usage:** `docket task diff <ref>`

**Arguments & options:**

- `<ref>` — Task id, short id, unique prefix or run id

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--json` — Print the whole diff object as JSON


Print what the task's branch changed, against the commit it started from.

Works after the worktree is removed; --json prints the branch, commits, patch and any untracked files.

Example: docket task diff task-04ff

### task trace

**Usage:** `docket task trace <ref>`

**Arguments & options:**

- `<ref>` — Task id, short id, unique prefix or run id

- `--tail` — Follow until the session ends

- `--all` — Print every event, not only the steps a person follows

- `--export` — Print the raw JSONL

- `--json` — Emit the events as JSON

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


The task's trace: each tool call, model call and approval, in order.

Example: docket task trace task-04ff --tail

### task prune

**Usage:** `docket task prune`

**Arguments & options:**

- `--dry-run` — Report and change nothing

- `--force` — Remove dirty worktrees too

- `--yes` — Confirm --force without asking

- `--traces` — Also expire old traces, run records, sessions and task records

- `--days` — Retention window for --traces

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Remove finished tasks' worktrees; with --traces, also expire old traces, run records and sessions.

A dirty worktree or unmerged branch is kept unless --force. --traces also deletes finished task records past TASK_RETENTION_DAYS when it is set.

Example: docket task prune --dry-run

### task pregrant

**Usage:** `docket task pregrant <ref> <command>`

**Arguments & options:**

- `<ref>` — Task id, short id or run id

- `<command>` — The exact command to approve before the task asks

- `--tool` — Tool the command runs under (default: `bash`)

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Approve one exact command for a task before it asks; the approval is single-use.

Example: docket task pregrant task-04ff "git push origin main"

### task answer

**Usage:** `docket task answer <ref> [text]`

**Arguments & options:**

- `<ref>` — Task id, short id, run id or escalation id

- `[text]` — Answer for a one-property question

- `--option` — Pick one of the options

- `--field` — Answer one property, name=value

- `--decline` — Decline instead of answering

- `--reason` — Why, for an approval

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Answer what a task is waiting on and let it continue.

A question takes text, --field or --option; on a terminal with none of them it shows the question and prompts. Off a terminal pass text, --field name=value or --option <id>; a question with options needs --option. An approval takes --option approve_once, approve_task or deny, and --reason. The reference may be the escalation id that `docket inbox` prints.

Example: docket task answer esc-1a2b3c4d5e6f --option approve_once

### task retry

**Usage:** `docket task retry <ref>`

**Arguments & options:**

- `<ref>` — Task id, short id or run id

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Put a failed or blocked task back on the queue, keeping the hops it finished.

Example: docket task retry task-04ff

### task cancel

**Usage:** `docket task cancel <ref>`

**Arguments & options:**

- `<ref>` — Task id, short id or run id

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Stop a task's run, cancel a parked or queued task, or settle one a crashed run left behind.

A live run is asked to stop and its processes are signalled. A task waiting for an answer or an approval is cancelled and leaves the inbox, and so is a task still waiting for its turn. A task still marked running whose dispatcher is gone is settled as failed, ready for `docket task retry`.

Example: docket task cancel task-04ff


---

### run

**Usage:** `docket run`

**Arguments & options:**

- `--resume` — Reclaim stale claims and clear a budget auto-pause

- `--timeout` — Agent-turn and verifyCmd timeout in seconds

- `--progress` — Show hop progress on stderr

- `--no-prompt` — Never ask for approval in place

- `--pipeline` — Run this pipeline file instead of the pod's own

- `--var` — Pipeline variable key=value; repeat for several

- `--dry-run` — Print the plan and start nothing

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Run the pod's pending tasks through its pipeline, one real agent turn per hop.

Each task is claimed before its first hop and every hop is saved as it finishes, so a crash loses at most the hop in flight. --dry-run prints the plan the executor would follow and starts nothing; --resume reclaims stale claims and clears a budget pause.

Example: docket run --dry-run


---

## The pod

### pod

**Usage:** `docket pod`

Manage this project's pod: members, settings and configuration.

### pod show

**Usage:** `docket pod show [member]`

**Arguments & options:**

- `[member]` — A member id, for its full configuration

- `--json` — Emit JSON

- `--all` — List every setting, not only those set away from their default

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


The pod: members, settings and the approval mode dispatch will use, with sources.

With a member id, that member's whole effective configuration instead.

Example: docket pod show

### pod add

**Usage:** `docket pod add <role>`

**Arguments & options:**

- `<role>` — Role archetype name, e.g. reviewer

- `--count`, `-n` — How many members to add (default: `1`)

- `--verify` — Verify command for a new implementer

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Add members of a role to the pod.

Example: docket pod add reviewer

### pod remove

**Usage:** `docket pod remove <member>`

**Arguments & options:**

- `<member>` — Member id, e.g. demo-reviewer

- `--yes`, `-y` — Skip the confirmation

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Remove a member and its workspace. The Lead is removed only with the pod.

Example: docket pod remove demo-reviewer

### pod reset

**Usage:** `docket pod reset <member>`

**Arguments & options:**

- `<member>` — Member id, e.g. demo-implementer

- `--yes`, `-y` — Skip the confirmation

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Reset a member's ledger and rebuild its workspace files from its metadata.

Example: docket pod reset demo-implementer

### pod delete

**Usage:** `docket pod delete`

**Arguments & options:**

- `--confirm` — The pod name, to confirm

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Destroy the pod: every member, workspace, session and trace. The audit log stays.

Example: docket pod delete --confirm demo

### pod records

**Usage:** `docket pod records [set-name]`

**Arguments & options:**

- `[set_name]` — A record set to read

- `--sql` — A read-only SELECT instead of the set

- `--limit` — Rows to show (default: `50`)

- `--csv` — Write every row of the statement to this file as CSV

- `--json` — Emit JSON

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


List the pod's record sets with their row counts, or show one set's rows.

Reads only: --sql runs on a read-only connection, so anything but one SELECT is refused. --csv FILE writes every row, whatever --limit says.

Example: docket pod records leads --sql "SELECT email FROM leads" --limit 20

### pod set

**Usage:** `docket pod set <key> <value>`

**Arguments & options:**

- `<key>` — A pod setting (see docket pod show), or verify

- `<value>` — The new value

- `--member` — Member id, for verify

- `--widen` — With network open: let this pod reach the network on a machine at none; with fetchDomains '*': let its fetch read any public host (asks first)

- `--yes`, `-y` — Skip the --widen confirmation

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Set a pod setting; with --member, set an implementer's verify command.

Example: docket pod set budgetTokens 500000

### pod unset

**Usage:** `docket pod unset <key>`

**Arguments & options:**

- `<key>` — A pod setting (see docket pod show), or verify

- `--member` — Member id, for verify

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Clear a pod setting back to its default; with --member, clear a verify command.

Example: docket pod unset verify --member demo-implementer

### pod update

**Usage:** `docket pod update [target]`

**Arguments & options:**

- `[target]` — Recipe name, directory or one document file

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--dry-run` — Show the plan; write nothing

- `--json` — Print the plan as JSON

- `--accept` — Allow exactly the repository commands with this review code


Install configuration onto the pod, or re-sync its instructions.

A recipe name or a directory is planned and written whole, then every member's SOUL, AGENTS and TOOLS are re-rendered. A single role or policy file installs that document. With no argument, members whose files are stale are re-rendered.

Example: docket pod update .docket --dry-run

### pod export

**Usage:** `docket pod export [directory]`

**Arguments & options:**

- `[directory]` — Target directory; default .docket

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--force` — Write into a non-empty directory


Write the pod's own configuration into a directory.

The default is the repository's .docket/ (.docket/teams/<pod>/ when the repository keeps several teams), the form `pod update` and `docket init` read back. A non-empty directory is refused unless --force.

Example: docket pod export .docket --force

### pod validate

**Usage:** `docket pod validate [path]`

**Arguments & options:**

- `[path]` — A document or a directory of them


Validate any configuration document, or every document in a directory.

The default is .docket/ in the current directory when it exists, else the directory itself. Roles, policies, pipelines, prompts, pod manifests and MCP server documents are each checked by the validator that owns their kind. Exit 1 when any is invalid.

Example: docket pod validate .docket

### pod plan

**Usage:** `docket pod plan`

**Arguments & options:**

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--pipeline` — Plan this pipeline file

- `--json` — Emit JSON


Show the steps the pod's pipeline would run, from the real executor.

Without --pipeline the pod's bound pipeline is planned, else its default order. Also shows each agent step's clock and where it came from, the guards and the pod's token cap. Nothing is started and no tokens are spent.

Example: docket pod plan --pipeline review.yaml

### pod check

**Usage:** `docket pod check [text]`

**Arguments & options:**

- `[text]` — The command, input or output text to judge

- `--role` — Role the call would run as (default: the first member that holds the tool)

- `--hook` — pre_input | pre_tool_call | pre_output (default: `pre_tool_call`)

- `--tool` — Built-in tool simulated at pre_tool_call (default: `bash`)

- `--arg` — key=value for a rule's when:

- `--posture` — Print the untrusted input, private data and outward action the pod holds

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Would the pod's rules allow this? A dry run; no traces are written.

The tool goes through the same gate function a live call does: the command classifier for an exec tool, the high-risk classes for any other tool that acts, an ask for a tool that acts outside the machine, and the policy hook for all. TEXT is the tool's first required argument. Without --role it checks as the pod's first member that holds the tool and says which role that was. With --posture, no text or role: it prints the three powers the pod holds and warns when it holds all three. A pod that sets `taskFolder: own` exits 1 while the jail does not run, naming why.

Example: docket pod check "git push origin production" --role implementer

### pod recipes

**Usage:** `docket pod recipes [name]`

**Arguments & options:**

- `[name]` — Recipe name or directory to show

- `--json` — Print JSON


List the recipe library, or show one recipe.

Recipes resolve nearest scope first: your own ~/.docket/config/recipes/ before the shipped library. Nothing is installed; `pod update` installs.

Example: docket pod recipes tdd

### pod roles

**Usage:** `docket pod roles [name]`

**Arguments & options:**

- `[name]` — Role archetype to show

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--json` — Print JSON


List the role archetypes, or show one in full.

The registry is built-ins, the starter library, your overlay and, inside a pod, the pod's own overlay (nearest wins). Install one with `pod update`.

Example: docket pod roles reviewer

### pod policies

**Usage:** `docket pod policies [policy-id]`

**Arguments & options:**

- `[policy_id]` — Policy id to show

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--json` — Print JSON

- `--plugins` — Also list predicate plugins


List the guardrail policies in force, or show one.

The global set plus, inside a pod, the pod's own files; a pod only ever adds. --plugins adds the predicate plugins a rule's `when:` can reach. Judge a call with `pod check`.

Example: docket pod policies block-destructive

### pod test

**Usage:** `docket pod test <prompt>`

**Arguments & options:**

- `<prompt>` — The prompt to test, as <layer>/<name> (hop/reviewer)

- `--model` — provider/model to test; default is the model of the prompt's role

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--force` — Run again although this model and prompt text have a result

- `--json` — Print one JSON document: the result and each case's detail


Run a prompt's tests against a model; exit 0 on pass, 1 on fail, 2 when it cannot run.

The prompt's `tests` file holds cases (an input and assertions: contains, notContains, matches, matchesSchema, calledHandoff, underTokens, verdict). Each case is one call to the model. The result is recorded once per model and prompt text, so a repeat reads the record; a role whose `floor` names this prompt refuses a model recorded as failed. `--json` prints the result and each case's assertions, reply and tool calls as one document.

Example: docket pod test hop/reviewer --model local/qwen

### pod memory

**Usage:** `docket pod memory`

What this pod has learned about its repository: review, approve, revert, reset.

### pod memory list

**Usage:** `docket pod memory list`

**Arguments & options:**

- `--status` — Only entries that are accepted, pending or refused

- `--json` — Emit JSON

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


List the pod's memory entries with their status and why.

Example: docket pod memory list --status pending

### pod memory approve

**Usage:** `docket pod memory approve <entry-id>`

**Arguments & options:**

- `<entry_id>` — A pending entry id

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Accept a pending entry; the pod's next prompt carries it.

Example: docket pod memory approve mem-0123456789

### pod memory refuse

**Usage:** `docket pod memory refuse <entry-id>`

**Arguments & options:**

- `<entry_id>` — A pending entry id

- `--reason` — Why it is refused

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Refuse a pending entry; the same fact is not stored again.

Example: docket pod memory refuse mem-0123456789 --reason stale

### pod memory revert

**Usage:** `docket pod memory revert <entry-id>`

**Arguments & options:**

- `<entry_id>` — An accepted entry id

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Take an accepted entry out of every prompt; it stays as a refusal.

Example: docket pod memory revert mem-0123456789

### pod memory reset

**Usage:** `docket pod memory reset`

**Arguments & options:**

- `--yes`, `-y` — Skip the confirmation

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Remove every memory entry of the pod after confirmation.

Example: docket pod memory reset --yes

### pod routine

**Usage:** `docket pod routine`

What this pod creates for itself on a schedule: list its routines.

### pod routine list

**Usage:** `docket pod routine list`

**Arguments & options:**

- `--json` — Emit JSON

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


List the pod's routines with their next and last slot (UTC).

Example: docket pod routine list --json


---

### log

**Usage:** `docket log`

**Arguments & options:**

- `--json` — Print the raw JSONL file verbatim

- `--summary` — Print tokens per accepted task and the cache-hit ratio instead


The hash-chained record of what was authorized and done.

### log verify

**Usage:** `docket log verify`

Check the chain; exit 1 and name the first broken line if it was altered.

Example: docket log verify


---

## Machine

### setup

**Usage:** `docket setup`

**Arguments & options:**

- `--json` — Emit the report as JSON

- `--fix` — Tighten fleet and secrets file modes, install baseline policies, re-sync the dispatch ledger


Set up this workstation: model endpoint, notifications, sandbox, shell.

Bare, this is the first run: the report, then only what is missing. On a terminal it asks for what is missing, required first, and prints every command it runs. Off a terminal it prints the report and exits 1 when the model endpoint is missing. --fix makes the repairs listed on that option, then reports health; with --json the dispatch ledger is only reported.

Example: docket setup

### setup profile

**Usage:** `docket setup profile [choice]`

**Arguments & options:**

- `[choice]` — lights-out or attended


Show or set the profile: lights-out refuses tasks until isolation, no network and a gate hold.

Example: docket setup profile lights-out

### setup shell

**Usage:** `docket setup shell <shell>`

**Arguments & options:**

- `<shell>` — bash or zsh


Print the completion script for bash or zsh.

Enable it for the current shell with: eval "$(docket setup shell bash)"

Example: docket setup shell zsh

### setup provider

**Usage:** `docket setup provider`

**Arguments & options:**

- `--json` — Emit JSON


Model endpoints and their credentials.

### setup provider add

**Usage:** `docket setup provider add <name> [url]`

**Arguments & options:**

- `<name>` — Provider name: a catalog entry or a new one

- `[url]` — Base URL of an OpenAI-compatible endpoint

- `--credential` — The API key (else its env var, else a hidden prompt)

- `--model` — Model id for a custom endpoint

- `--ctx` — Context window in tokens (default: what /models publishes)

- `--max-tokens` — Output cap (default: what /models publishes)

- `--no-preset` — Register only; leave roles alone


Add a provider: store its credential, probe /models, apply its preset.

Example: docket setup provider add anthropic --credential <key>

### setup provider list

**Usage:** `docket setup provider list`

**Arguments & options:**

- `--json` — Emit JSON


List every provider with its scope, dialect, URL and credential.

Example: docket setup provider list

### setup provider show

**Usage:** `docket setup provider show <name>`

**Arguments & options:**

- `<name>` — Provider name

- `--json` — Emit JSON


Show one provider's document.

Example: docket setup provider show local

### setup provider remove

**Usage:** `docket setup provider remove <name>`

**Arguments & options:**

- `<name>` — Provider name

- `--yes` — Do not ask for confirmation


Remove a provider's global document and its stored credential.

Example: docket setup provider remove local --yes

### setup provider export

**Usage:** `docket setup provider export <name> [file]`

**Arguments & options:**

- `<name>` — Provider name

- `[file]` — Write the document here (default: stdout)


Print a provider as a kind: provider document.

Example: docket setup provider export local provider.yaml

### setup provider rotate

**Usage:** `docket setup provider rotate <name>`

**Arguments & options:**

- `<name>` — Provider name

- `--credential` — The new API key


Replace a provider's stored credential.

Example: docket setup provider rotate anthropic

### setup model

**Usage:** `docket setup model`

**Arguments & options:**

- `--json` — Emit JSON


Which model each role runs on (bare: show the policy).

Example: docket setup model

### setup model list

**Usage:** `docket setup model list`

**Arguments & options:**

- `--json` — Emit JSON


Show the role to model policy with its source.

Example: docket setup model list --json

### setup model set

**Usage:** `docket setup model set <key> <model>`

**Arguments & options:**

- `<key>` — A role name, or default

- `<model>` — provider/model


Pin one role (or the default) to a model.

Example: docket setup model set implementer anthropic/claude-sonnet-5-5

### setup model preset

**Usage:** `docket setup model preset [name]`

**Arguments & options:**

- `[name]` — Preset to apply; omit to list them


List the provider presets, or apply one to every role.

Example: docket setup model preset local

### setup model reset

**Usage:** `docket setup model reset`

**Arguments & options:**

- `--yes` — Do not ask


Remove every override and restore the built-in role policy.

Example: docket setup model reset --yes

### setup sandbox

**Usage:** `docket setup sandbox`

**Arguments & options:**

- `--json` — Emit JSON


Workspace isolation and sandbox network (bare: show the state).

Example: docket setup sandbox

### setup sandbox status

**Usage:** `docket setup sandbox status`

**Arguments & options:**

- `--json` — Emit JSON


Show the gate, isolation and network posture.

Example: docket setup sandbox status --json

### setup sandbox on

**Usage:** `docket setup sandbox on`

Run tools inside a sandbox (landlock or seatbelt, or the chosen docker).

Example: docket setup sandbox on

### setup sandbox off

**Usage:** `docket setup sandbox off`

Run tools on the host.

Example: docket setup sandbox off

### setup sandbox backend

**Usage:** `docket setup sandbox backend <choice>`

**Arguments & options:**

- `<choice>` — auto or docker


Choose the backend: auto (landlock or seatbelt) or docker.

Example: docket setup sandbox backend docker

### setup sandbox network

**Usage:** `docket setup sandbox network <mode>`

**Arguments & options:**

- `<mode>` — none or open


Cut the sandbox's network (none) or leave it open.

Example: docket setup sandbox network none

### setup sandbox classes

**Usage:** `docket setup sandbox classes`

List the high-risk action classes that always ask.

Example: docket setup sandbox classes

### setup sandbox read

**Usage:** `docket setup sandbox read`

Paths every sandbox may read, never write (the toolchain).

### setup sandbox read add

**Usage:** `docket setup sandbox read add <path>`

**Arguments & options:**

- `<path>` — Absolute path to grant


Let every sandbox read and run PATH, never write it (a toolchain under your home).

Example: docket setup sandbox read add ~/.nvm/versions/node/v22.17.1

### setup sandbox read remove

**Usage:** `docket setup sandbox read remove <path>`

**Arguments & options:**

- `<path>` — A recorded path


Stop granting PATH to sandboxes.

Example: docket setup sandbox read remove ~/.nvm/versions/node/v22.17.1

### setup notify

**Usage:** `docket setup notify`

Notification channels: Telegram in one step, desktop, ntfy, webhooks.

### setup notify list

**Usage:** `docket setup notify list`

**Arguments & options:**

- `--json` — Emit JSON


List every channel with its dialect, state and content level.

Example: docket setup notify list

### setup notify show

**Usage:** `docket setup notify show <name>`

**Arguments & options:**

- `<name>` — Channel name

- `--json` — Emit JSON


Show one channel's effective document; telegram adds bindings and conversations.

Example: docket setup notify show telegram

### setup notify enable

**Usage:** `docket setup notify enable <name>`

**Arguments & options:**

- `<name>` — Channel name

- `--set` — Override key=value (repeatable)

- `--chat` — Telegram chat id (repeatable)

- `--token` — Telegram bot token

- `--test` — Send one test message afterwards


Turn a channel on; telegram also stores the token and binds every pod Lead.

Nothing is sent unless --test is passed.

Example: docket setup notify enable telegram --chat 42 --test

### setup notify disable

**Usage:** `docket setup notify disable <name>`

**Arguments & options:**

- `<name>` — Channel name


Turn a channel off; stored keys and bindings are kept.

Example: docket setup notify disable ntfy

### setup notify add

**Usage:** `docket setup notify add <file>`

**Arguments & options:**

- `<file>` — A kind: channel YAML document


Add a channel from a document.

Example: docket setup notify add ./my-channel.yaml

### setup notify remove

**Usage:** `docket setup notify remove <name>`

**Arguments & options:**

- `<name>` — Channel name

- `--yes` — Skip the confirmation


Remove a channel document.

Example: docket setup notify remove my-webhook --yes

### setup notify export

**Usage:** `docket setup notify export <name> [file]`

**Arguments & options:**

- `<name>` — Channel name

- `[file]` — Write here instead of stdout


Print or write one channel document.

Example: docket setup notify export telegram ./telegram.yaml

### setup notify privacy

**Usage:** `docket setup notify privacy <name> [level]`

**Arguments & options:**

- `<name>` — Channel name

- `[level]` — minimal, actions or conversation

- `--yes` — Confirm a widening change


Show or change how much a delivery carries; widening asks, narrowing never does.

Example: docket setup notify privacy telegram actions --yes

### setup notify test

**Usage:** `docket setup notify test <name>`

**Arguments & options:**

- `<name>` — Channel name


Send one synthetic test event through one channel.

Example: docket setup notify test desktop

### setup notify bind

**Usage:** `docket setup notify bind <member>`

**Arguments & options:**

- `<member>` — Pod member id, e.g. demo-lead

- `--channel` — Channel to bind (default: `telegram`)

- `--chat` — Chat or group id


Bind one pod member to a chat (the per-pod exception to enable).

The binding is the whole authorization boundary: anyone who can post in that chat can approve, deny and delegate as this member once docket is serving Telegram.

Example: docket setup notify bind demo-lead --chat -100123

### setup notify unbind

**Usage:** `docket setup notify unbind <member>`

**Arguments & options:**

- `<member>` — Pod member id

- `--channel` — Channel to unbind (default: `telegram`)

- `--yes` — Skip the confirmation


Remove a member's chat binding.

Example: docket setup notify unbind demo-lead --yes

### setup notify flush

**Usage:** `docket setup notify flush`

**Arguments & options:**

- `--dry-run` — Preview, deliver nothing


Deliver new operator events to every enabled channel now.

Example: docket setup notify flush --dry-run

### setup export

**Usage:** `docket setup export`

Observability export: destinations, credentials, privacy and a preview.

### setup export list

**Usage:** `docket setup export list`

**Arguments & options:**

- `--json` — Emit JSON


List every export destination with its state and privacy level.

Example: docket setup export list

### setup export show

**Usage:** `docket setup export show <name>`

**Arguments & options:**

- `<name>` — Exporter name

- `--json` — Emit JSON


Show one exporter: document, state, health and what leaves this host.

Example: docket setup export show langfuse

### setup export enable

**Usage:** `docket setup export enable <name>`

**Arguments & options:**

- `<name>` — Exporter name

- `--endpoint` — Override the endpoint URL

- `--privacy` — Privacy level

- `--share` — Content classes, comma separated

- `--events` — Event list, comma separated

- `--no-verify` — Skip the reachability probe

- `--yes` — Confirm a widening change


Enable an exporter: collect missing credentials, probe the endpoint, then write.

Example: docket setup export enable langfuse --privacy actions

### setup export disable

**Usage:** `docket setup export disable <name>`

**Arguments & options:**

- `<name>` — Exporter name


Turn an exporter off; stored keys are kept.

Example: docket setup export disable langfuse

### setup export test

**Usage:** `docket setup export test <name>`

**Arguments & options:**

- `<name>` — Exporter name


Probe an exporter's endpoint without changing anything.

Example: docket setup export test langfuse

### setup export add

**Usage:** `docket setup export add <file>`

**Arguments & options:**

- `<file>` — A kind: exporter YAML document

- `--no-verify` — Skip the reachability probe

- `--yes` — Confirm a widening change


Add an exporter from a document.

Example: docket setup export add ./my-exporter.yaml

### setup export remove

**Usage:** `docket setup export remove <name>`

**Arguments & options:**

- `<name>` — Exporter name

- `--yes` — Skip the confirmation


Remove an exporter document.

Example: docket setup export remove my-exporter --yes

### setup export export

**Usage:** `docket setup export export <name> [file]`

**Arguments & options:**

- `<name>` — Exporter name

- `[file]` — Write here instead of stdout


Print or write one exporter document.

Example: docket setup export export langfuse ./langfuse.yaml

### setup export privacy

**Usage:** `docket setup export privacy <name> [level]`

**Arguments & options:**

- `<name>` — Exporter name

- `[level]` — minimal, actions, conversation or full

- `--share` — Content classes, comma separated

- `--max-chars` — Per-field character cap

- `--yes` — Confirm a widening change


Show or change what an exporter shares; widening asks, narrowing never does.

Example: docket setup export privacy langfuse conversation --yes

### setup export preview

**Usage:** `docket setup export preview <name>`

**Arguments & options:**

- `<name>` — Exporter name

- `--session` — Session id (default: newest)

- `--level` — Privacy level to preview

- `--share` — Content classes, comma separated

- `--json` — Emit the OTLP document


Show what an exporter would send for a local session; no network call, no write.

Example: docket setup export preview langfuse --level actions

### setup mcp

**Usage:** `docket setup mcp`

External MCP tool servers: list, add and remove (stdio transport).

### setup mcp list

**Usage:** `docket setup mcp list`

**Arguments & options:**

- `--json` — Emit JSON


List the configured MCP tool servers; env values are masked.

Example: docket setup mcp list

### setup mcp add

**Usage:** `docket setup mcp add <name> <command>`

**Arguments & options:**

- `<name>` — Server name; tools register as mcp__<name>__<tool>

- `<command>` — Launch command and arguments, after --

- `--env`, `-e` — KEY=VALUE for the server (repeatable)

- `--secret` — VAR=NAME: VAR comes from the stored secret NAME (repeatable)

- `--timeout` — Seconds before a call gives up

- `--kind` — read, write or send: the server's trust level (default: `write`)

- `--tools` — Allow-list of the server's tool names

- `--lifetime` — call: a process per call; hop: one session per hop (default: `call`)


Configure a server; everything after -- is its launch command, verbatim.

A role that denies write gets tools only from a server declared --kind read. A server whose tools act outside the machine (send, post, book, pay) is --kind send; only a role whose tools list names one is given it. A server that keeps state between calls (a browser) wants --lifetime hop. A credential belongs in --secret API_TOKEN=crm, not --env: the file holds the reference secret:crm and each turn takes the value from the secret store.

Example: docket setup mcp add playwright --lifetime hop -- npx -y @playwright/mcp@latest

### setup mcp remove

**Usage:** `docket setup mcp remove <name>`

**Arguments & options:**

- `<name>` — Server name


Remove a configured server.

Example: docket setup mcp remove playwright

### setup mcp accept

**Usage:** `docket setup mcp accept <name>`

**Arguments & options:**

- `<name>` — Server name


Accept the tool definitions a server changed, so its held-back tools register again.

A turn pins each tool's name, description and input schema the first time it loads a server and holds back any that later differ, or that are new. Run this after reading the diff it prints; it does not connect to the server, it takes what the last turn saw.

Example: docket setup mcp accept playwright

### setup secret

**Usage:** `docket setup secret`

Secrets stored under any name, for a secret:<name> reference to resolve.

### setup secret set

**Usage:** `docket setup secret set <name>`

**Arguments & options:**

- `<name>` — The secret's name: letters, digits, '-', '_', '.'.

- `--stdin` — Read the value from standard input.


Store a secret; the value comes from a hidden prompt or --stdin, never an argument.

Example: printf '%s' "$TOKEN" | docket setup secret set service-token --stdin

### setup secret list

**Usage:** `docket setup secret list`

**Arguments & options:**

- `--json` — Emit JSON


List stored secrets: names and dates, never values.

Example: docket setup secret list

### setup secret remove

**Usage:** `docket setup secret remove <name>`

**Arguments & options:**

- `<name>` — The secret's name: letters, digits, '-', '_', '.'.


Delete a stored secret.

Example: docket setup secret remove service-token

### setup service

**Usage:** `docket setup service`

External HTTP services: add a declared document, list and remove them.

### setup service list

**Usage:** `docket setup service list`

**Arguments & options:**

- `--json` — Emit JSON


List the stored services; an auth value is never shown, only its header and secret names.

Example: docket setup service list

### setup service add

**Usage:** `docket setup service add <target>`

**Arguments & options:**

- `<target>` — A kind: service document (YAML or JSON), or the service name with --from-openapi

- `--from-openapi` — Build the service from this local OpenAPI 3 or 2 file

- `--operations` — operationIds to import, comma-separated

- `--base-url` — Override the document's server URL

- `--auth-header` — Header that carries the secret

- `--secret` — Stored secret the header references


Store a service from its document, or from an OpenAPI 3 or 2 file, and show what each operation may do.

A credential belongs in the auth value as ${secret:NAME}, with the value stored by docket setup secret set NAME; the document and this command never hold it. An OpenAPI operation that cannot be mapped is skipped and listed.

Example: docket setup service add crm.yaml
Example: docket setup service add crm --from-openapi crm-openapi.yaml --auth-header Authorization --secret crm

### setup service remove

**Usage:** `docket setup service remove <name>`

**Arguments & options:**

- `<name>` — Service name


Remove a stored service.

Example: docket setup service remove crm

### setup search

**Usage:** `docket setup search`

Web search for a pod's researchers, declared as the service 'search'.

### setup search searxng

**Usage:** `docket setup search searxng`

**Arguments & options:**

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory


Set a pod up to search through a local SearXNG, free, and print the docker command that serves it.

Writes the SearXNG settings under the home and the pod's services/search.yaml, then prints the one docker run line; docket never starts or supervises the container. Running it again changes nothing.

Example: docket setup search searxng --pod research

### setup search brave

**Usage:** `docket setup search brave`

**Arguments & options:**

- `--pod`, `-p` — Pod name; default: DOCKET_POD, then the pod whose codebase contains the current directory

- `--stdin` — Read the API key from standard input.


Set a pod up to search through the Brave Search API; the key comes from a hidden prompt or --stdin.

Stores the key as the secret brave-search and writes the pod's services/search.yaml for Brave, replacing a SearXNG one. The key is never an argument and never leaves this machine except in the header of a search call; docket makes no call to Brave here. Brave's terms govern what may be kept of its results (see the research recipe README).

Example: printf '%s' "$BRAVE_KEY" | docket setup search brave --stdin --pod research


---

### start

**Usage:** `docket start`

**Arguments & options:**

- `--port`, `-p` — Port to bind (default: `7331`)

- `--bind` — Listen address (loopback only by default; any other is reachable off this host) (default: `127.0.0.1`)

- `--interval`, `-i` — Sweep refresh interval in seconds; a wait step ends at its own deadline (default: `30`)

- `--telegram` — Also long-poll docket's own Telegram bot (needs a stored token)

- `--mcp` — Serve the control plane as an MCP server on stdio instead

- `--read-only` — With --mcp: register only the read tools (no writes)

- `--token-file` — Write the bearer token to this file (0600) instead of printing it

- `--foreground` — Run the service in this terminal and block, with no unit and no service manager


Turn the background service on: the local HTTP API, sweeps, and what you turn on.

Returns once the service answers; the system's service manager (systemd or launchd) keeps it running after you close the terminal, after a crash and after a reboot. Binds 127.0.0.1 unless --bind says otherwise. Runs every pod's queue (spends budget) and its due routines, and serves /status.json /metrics /health. Before it starts it names what it will run. The options you give are saved and a later bare `docket start` reuses them; an option given replaces its saved value. --telegram polls the Telegram bot, --foreground runs it here and blocks (no manager, no unit, nothing saved), --mcp serves docket's tools over stdio and runs nothing else (--mcp --read-only offers only the read tools). Turn it off with `docket stop`.

Example: docket start --port 7400


---

### stop

**Usage:** `docket stop`

**Arguments & options:**

- `--wait` — Seconds to let running sweeps finish before abandoning them (default: `15`)


Turn the background service off: let sweeps finish, then abandon them if they hang.

With the service manager's unit present, stops it there and deletes the unit, so it does not come back. A service started with --foreground gets one signal and --wait seconds to exit; a second signal abandons any sweep still running (the service does so itself after 15 s). A service is the process holding the lock on serve.pid, so a stale pid file is not one.

Example: docket stop


---

## Global Options

### --help / -h

Show Typer's auto-generated help for `docket` or any subcommand.

**Syntax:**
```bash
docket --help
docket -h
docket <command> --help
```

### --version / -V

Show the installed docket version; from a git checkout, also the commit (`git <sha>`) and `dirty` when the tree has uncommitted changes.

**Syntax:**
```bash
docket --version
docket -V
```


---

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success (includes `task answer` re-resolving an escalation to the outcome it already has) |
| 1 | Error (generic; also used by `task answer` on an unknown escalation, one that is no longer pending, or one being flipped to the opposite outcome, and `docket init`'s missing-dependency check) |
| 2 | Usage/refusal error: Typer's own automatic response to a missing or invalid argument, or an unrecognized flag or command (an unknown command word names the live commands it could mean) |

No command emits any other exit code today.


---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DOCKET_HOME` | Root of everything docket owns — the only state root; no external daemon directory exists | `~/.docket` |
| `TRACES_DIR` | Root of per-session trace JSONL files (`docket task trace`) | `$DOCKET_HOME/state/traces` |
| `POLICIES_DIR` | Root of installed/edited policy JSON (`docket pod policies`, `docket setup sandbox`) | `$DOCKET_HOME/config/policies` |
| `PLUGINS_DIR` | Root of operator-applied predicate plugins (`docket pod policies --plugins`, a policy's `when.plugin`) | `$DOCKET_HOME/config/plugins` |
| `SKILLS_DIR` | The operator's own Agent Skills, the outermost of the three scopes `agent.skills.discover_skills` reads | `$DOCKET_HOME/config/skills` |
| `APPROVALS_DIR` | Where the approval records behind `docket task answer` live | `$DOCKET_HOME/state/approvals` |
| `CORRECTIONS_DIR` | Per-pod append-only ledger of operator decisions and rejections (`docket task show`) | `$DOCKET_HOME/state/corrections` |
| `RUNS_FILE` | The persisted dispatch-run registry — one record per `dispatch_pod` invocation | `$DOCKET_HOME/state/docket-runs.json` |
| `SESSIONS_DIR` | Root of durable per-session turn history (`agent/session.py`) | `$DOCKET_HOME/state/sessions` |
| `MCP_SERVERS_FILE` | Registry of configured external MCP tool servers (`docket setup mcp`) | `$DOCKET_HOME/config/docket-mcp-servers.json` |
| `PROVIDERS_FILE` | Global provider catalog scope (`docket setup provider add`, `models/catalog.py`) | `$DOCKET_HOME/config/docket-providers.json` |
| `EXPORTERS_FILE` | Global exporter catalog scope (`observability/exporter.py`) | `$DOCKET_HOME/config/docket-exporters.json` |
| `EXPORTERS_HEALTH_FILE` | Per-exporter delivery counters and last-error state (`observability/exporter.py::read_health`) | `$DOCKET_HOME/state/exporters-health.json` |
| `CHANNELS_FILE` | Global channel catalog scope (`operator/channel.py`) | `$DOCKET_HOME/config/docket-channels.json` |
| `NOTIFY_STATE_FILE` | `operator/notify.py::flush`'s dedupe snapshot, so two flushes over the same state deliver each event once | `$DOCKET_HOME/state/notify-state.json` |
| `CHANNELS_HEALTH_FILE` | Per-channel delivery counters and last-error state (`operator/notify.py::flush`) | `$DOCKET_HOME/state/channels-health.json` |
| `FLEET_FILE` | Agent registration, channel bindings, gate/isolation flags, org default model | `$DOCKET_HOME/state/fleet.json` |
| `AUDIT_LOG_MAX_BYTES` | Audit-log rotation threshold (`docket log`) | `5242880` (5 MiB) |
| `SESSION_TIMEOUT` | Age past which an expired approval is denied (fail-closed) | `3600` |
| `APPROVAL_TIMEOUT` | The async approval-gate window (`hops/gates/pre_hop.py`'s `_gate_pre_hop_approval`) — a task waits `waiting_approval`; no process or turn is blocked on it | `900` |
| `TOOL_APPROVAL_TIMEOUT` | The in-turn approval wait (`governance/approval.py`'s `wait_for_approval`) — blocks a live tool call, so it is far shorter than `APPROVAL_TIMEOUT` | `120` |
| `TOOL_APPROVAL_POLL_INTERVAL_S` | How often the in-turn approval wait re-checks the record while blocked | `2` |
| `CLAIM_STALE_TIMEOUT` | A pod task claimed longer than this without finishing is presumed crashed and failed by the dispatch sweep | `1800` |
| `METRICS_WINDOW` | Rolling terminal-session count for `docket status` | `50` |
| `RUNAWAY_TURNS_THRESHOLD` | Past this many turns, `docket setup` flags a session as runaway | `200` |
| `DOCKET_KEY_MAX_AGE_DAYS` | `docket setup --fix`'s key-hygiene report flags a stored secret STALE past this age — a rotation nudge, never an expiry | `90` |
| `TRACE_RETENTION_DAYS` | How long a terminated trace file survives before `docket task prune --traces` deletes it, and the window after which a finished task's sessions are deleted | `30` |
| `TASK_RETENTION_DAYS` | How long a finished task's record and worktree survive before the `docket start` sweep and `docket task prune --traces` delete them; unset keeps them (a plan of record follows tasks by `updatedSince`) | unset: kept |
| `EXPORT_QUEUE_MAX` | Bound on the in-memory span queue the background exporter sender drains | `1000` |
| `EXPORT_FLUSH_TIMEOUT_S` | Per-flush wall-clock bound for the background exporter sender | `5.0` |
| `TEMPLATE_VERSION` | Workspace-prompt schema version; `docket setup --fix` flags older agents for rebuild past a bump | `4` |
| `CONTEXT_BYTES_PER_TOKEN` | Bytes-per-token estimator behind the static-context guards behind the prompt budget | `4` |
| `CONTEXT_TOKEN_BUDGET` | Fixed cap, in tokens, on the static part of each turn's prompt (SOUL.md and the workspace instructions); composition truncates past it | unset: a share of the model's context window, never below `6000` |
| `DISTILL_TIMEOUT_S` | Wall-clock bound on the one driver-backed summarising turn session compaction runs | `120` |
| `DISPATCH_RETRIES_DEFAULT` | Model requests sent again after the first try when one times out or hits a `daemon_error`, within the same turn, for any role with no per-role override | `2` |
| `DISPATCH_RETRIES_LEAD`, `DISPATCH_RETRIES_IMPLEMENTER`, `DISPATCH_RETRIES_REVIEWER` | Per-role override of `DISPATCH_RETRIES_DEFAULT` | same as `DISPATCH_RETRIES_DEFAULT` |
| `DISPATCH_RETRY_BACKOFF_S` | Linear backoff base between retries — attempt N waits N times this many seconds | `2` |
| `DISPATCH_RETRY_MAX_WAIT_S` | Ceiling on a retry's sleep, whichever of the linear backoff or the endpoint's own `Retry-After` asked for longer | `60` |
| `DISPATCH_SWEEP_WORKERS` | `docket start`: how many pods one sweep tick runs at once (`1` is serial) | `4` |
| `AGENT_LOOP_MAX_ITERATIONS` | Machine guard on model round-trips within one hop; no step or role declares rounds | `200` |
| `AGENT_LOOP_MAX_TOOL_CALLS` | Machine guard on tool calls within one hop; no step or role declares tool calls | `400` |
| `AGENT_LOOP_NO_PROGRESS_ROUNDS` | Stops a turn after this many consecutive tool rounds that only repeat earlier results; `0` disables | `3` |
| `AGENT_LOOP_MAX_CONSECUTIVE_TOOL_DENIALS` | Stops a denial-only loop before it consumes the iteration/tool/token limits | `3` |
| `DOCKET_TOOL_MAX_OUTPUT_CHARS` | Ceiling on one tool result's text before it is visibly truncated — tune down for a small-context endpoint | `30000` |
| `DOCKET_CLOCK_OFFSET_S` | Shifts the wall clock by this many seconds so a test can expire a deadline without waiting; unset or invalid is `0` | `0` |
| `AGENT_LOOP_WALL_CLOCK_TIMEOUT_S` | Machine default wall-clock budget for one hop, used when neither the step's `timeout` nor the pod's `turnTimeoutS` is set | `300` |
| `AGENT_LOOP_TOKEN_BUDGET` | Hard cap on one turn's cumulative measured token usage | `100000` |
| `AGENT_LOOP_REQUEST_TIMEOUT_S` | Per-HTTP-call timeout passed to the chat backend; a timed-out request retried doubles it for the rest of the turn | `120` |
| `MCP_CLIENT_TIMEOUT_S` | Default per-call bound for an MCP server with no timeout of its own | `10` |
| `MCP_CLIENT_MAX_TIMEOUT_S` | Hard ceiling every server-specified MCP timeout is clamped to | `60` |
| `FETCH_ALLOWED_DOMAINS` | Comma-separated hostnames (or `*.domain` for its subdomains) every pod's `fetch` tool may reach, beside a pod's own `fetchDomains` | empty (nothing allowed until opted in) |
| `FETCH_MAX_RESPONSE_BYTES` | What the `fetch` tool returns before truncation: bytes of a text body, characters of a page's text | `200000` |
| `FETCH_MAX_DOCUMENT_BYTES` | Size cap on a PDF (refused whole if larger) or an HTML page (cut) the `fetch` tool reads | `10000000` |
| `FETCH_TIMEOUT_S` | Default per-call wall-clock bound for the `fetch` tool | `15` |
| `TELEGRAM_POLL_TIMEOUT_S` | The Telegram-side long-poll wait passed to `getUpdates` | `25` |
| `TELEGRAM_REQUEST_TIMEOUT_S` | This process's own socket timeout for Telegram calls — must exceed `TELEGRAM_POLL_TIMEOUT_S` | `35` |
| `DOCKET_SECRETS_BACKEND` | Stored-secret backend: `file` (default, `secrets.json`) or `keyring` (secret-tool/libsecret) | `file` |
| `DOCKET_KEYRING_SERVICE` | The libsecret service name secrets are stored under when `DOCKET_SECRETS_BACKEND=keyring` | `docket-cli` |
| `DOCKET_NO_TRACE` | Set to `1` to disable trace-store writes | unset (tracing on) |
| `NO_COLOR` | Any value switches output to plain mode (no colour, ASCII symbols); wins over `FORCE_COLOR` | unset |
| `FORCE_COLOR` | Any value but `0` keeps colour when stdout is not a terminal; output still does not wrap | unset |
| `TERM` | `dumb` switches output to plain mode | (the terminal's) |
| `DOCKET_POD` | Pod a command acts on when `--pod` is not given | unset (the pod whose codebase contains the current directory) |
| `DOCKET_NO_HINTS` | Set to `1` to silence the closing `Next:` line | unset |
| `DOCKET_NO_EXPORT` | Set to `1` to disable every export queue/flush action | unset (export on) |
| `DOCKET_SANDBOX_IMAGE` | Image for the Docker exec-jail (`docket setup sandbox on`) | `alpine:3.20` |
| `DOCKET_SANDBOX_BACKEND` | Force or disable the sandbox backend (`landlock`/`seatbelt`/`docker`/`none`) regardless of what is actually installed | auto-detected (landlock on Linux, seatbelt on macOS; docker only after `docket setup sandbox backend docker`) |
| `DOCKET_SANDBOX_PROBE` | `none` makes the Landlock probe report the kernel feature absent (tests that simulate a host with no backend) | unset (the kernel is probed) |
| `SHELL` | Login shell name; `docket setup` uses it to name the completion command it offers | unset (bash assumed) |
| `DOCKET_SERVE_TOKEN` | Fix `docket start`'s bearer token instead of the one in its token file | unset (the token file's, generated once) |
| `DOCKET_SERVE_READ_TOKEN` | A second bearer token for `docket start` that may only read (`GET`, `HEAD`); it must differ from the serve token | unset (no read-only token) |
| `DOCKET_LLM_BASE_URL` | Process-wide override that points every model at one endpoint (local dev, tests without stored config) | unset |
| `DOCKET_LLM_API_KEY` | Process-wide API key override, paired with `DOCKET_LLM_BASE_URL` | unset |
| `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_AI_API_KEY`, `OPENROUTER_API_KEY`, `AI_GATEWAY_API_KEY`, `VERCEL_OIDC_TOKEN`, `GROQ_API_KEY`, `MISTRAL_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`, `CEREBRAS_API_KEY`, `TOGETHER_API_KEY` | Per-provider API key, named by a built-in provider document's `auth.credentials` (`models/catalog.py`'s catalog), checked when neither `DOCKET_LLM_API_KEY` nor a catalog-resolved credential is already present; also checked against docket's own secret store (`docket setup provider add`). A provider absent from the catalog falls back to `<PROVIDER>_API_KEY` | unset |
| `DOCKET_CLI_ROOT` | Repo root override used by the `bin/docket` launcher to select which project to `uv run` against | package/launcher location |
| `DOCKET_PYTHON` | Explicit interpreter for `bin/docket` to exec (e.g. a Homebrew venv) | unset (auto-resolved) |

There is **no** environment kill switch for the audit log — a prior `DOCKET_NO_AUDIT` escape hatch was removed because it let anyone silently disable docket's only tamper record; audit writes are unconditional and best-effort (a write failure never raises, but it also can't be turned off).


---

## Tips and Tricks

### Batch Operations

Use bash loops for batch operations:

```bash
# Reset every member of a pod (rebuilds each member's files)
for id in $(docket pod show --json | jq -r '.members[].id'); do docket pod reset "$id" --yes; done

# Switch every role to another provider's models at once
docket setup model preset openrouter-free
```

### Usage Monitoring

Track daily usage:

```bash
# Add to crontab
0 23 * * * docket status --all --json >> ~/docket-status-$(date +%Y-%m).log
```

### Backup Strategy

Regular backups:

```bash
# Backup script
#!/bin/bash
# Everything docket owns: config/ (what you author) and state/ (what it writes)
tar -czf ~/backups/docket-$(date +%s).tar.gz -C ~ .docket

# Or a one-file snapshot of every pod's status
docket status --all --json > ~/backups/status-$(date +%s).json
```


---

## Next Steps

- [Agent Teams (Pods)](AGENT-TEAMS.md)
- [Main README](../README.md)
