# Agent teams (pods)

docket gives a repository a team of AI agents and governs what each of them may do. This guide
builds the model in the order you need it: what a pod is, the roles in it, the pipeline that
orders their work, the gates between steps, and what happens during a run. Then it covers how to
shape a team for other kinds of work, how a pod reaches outside systems, and which model each role
runs on.

A single agent with every tool can write code, but nothing separates the work from the judgment
of the work, and nothing stops one project's context from leaking into another's. A pod applies
the separation a human team has: one member plans, one writes, one judges, and a mechanical check
runs the tests instead of a role that could talk its way past a failure.

---

## A pod: one team per project

A **pod** is a small team of agents that owns one codebase (or, for non-software work, one shared
working directory). Each member is a registered agent with its own workspace, owner-only
(directories `700`, files `600`), under `~/.docket/state/workspaces/projects/<pod>-<role>/`. The
workspace holds the member's identity (`SOUL.md`, `AGENTS.md`), its notes (`MEMORY.md`,
`HEARTBEAT.md`, `WORKFLOW_AUTO.md`), its settings (`.docket-meta.json`) and, for an Implementer
with a verify command or a port allocation, `TOOLS.md`. No member belongs to two pods, so one
project's memory and files never reach another's.

```bash
cd ~/code/myapp && docket init           # pod "myapp": Lead + Implementer
docket init myapp ~/code/myapp            # the same, naming the pod and the path
docket init myapp ~/code/myapp --pod full         # Lead + Implementer + Reviewer
docket init myapp ~/code/myapp --with reviewer    # the lean pod plus the roles you name
docket pod show                           # the members, their models and the pod's settings
```

Member ids are predictable: `myapp-lead`, `myapp-implementer`, `myapp-implementer-2`,
`myapp-reviewer`. A pod has exactly one Lead; any other role may have several members. Inside the
repository, docket finds the pod from the current directory; elsewhere, pass `--pod <name>` or set
`DOCKET_POD`.

If the repository has a committed `.docket/` directory (what `docket pod export` writes), plain
`docket init` validates it and applies it, so the team definition travels with the code. See
[Keep the team in the repo](CONFIGURATION.md#311-keep-the-team-in-the-repo).

<p align="center">
  <img src="assets/isolation.png" alt="Real terminal output: the Implementer's own workspace and model, isolation on, the task's git worktree on its own branch, the operator's main checkout holding only the exported team, and the one-line fix living only in the worktree" width="760">
</p>

---

## Roles

A pod for code uses three roles:

| Role | Edits code? | What it does | Model class |
|------|:-----------:|--------------|-------------|
| **Lead** | never | Plans: breaks the task into a plan for the Implementer, decides from the repository when it can, lists its assumptions, and asks a person only when a decision needs one | cheap |
| **Implementer** | yes | Writes the code in the task's worktree | strong |
| **Reviewer** | never (read-only) | Judges the work of the step before for correctness, security and fit to the request, and approves it or sends it back | strong |

Each restriction has a reason. The Lead cannot edit, so there is one writer and one owner of the
change. The Reviewer cannot edit, so it cannot quietly fix what it was asked to judge. Both are
enforced: a denied tool is absent from that role's turn, not merely discouraged.

The default pod is lean (Lead and Implementer). Add a Reviewer when a change must be judged before
it lands, and more Implementers when one is the bottleneck:

```bash
docket pod add reviewer                 # add a role to the pod
docket pod add implementer --count 2    # more Implementers
docket pod remove myapp-implementer-2   # drop one member
docket pod delete --confirm myapp       # remove the whole pod (the audit log stays)
```

### What the roles were measured to do

The eval lane ran eleven `build` tasks under three teams: one Implementer step gated by
the task's public check (`solo-gate`), Lead, Implementer and Reviewer on one model (`team`), and the
same with the Reviewer on a model of another family (`team-cross`). Each task ran three times on
Claude Haiku 5.5 through the AI Gateway, with `team-cross`'s Reviewer on `gpt-5.1-codex-mini`, and
`team` and `solo-gate` also ran on a local 35B open-weight model. Three of the tasks were written for
this measurement: their public check passes a plausible wrong change and only the hidden tests reject
it.

| | `team` | `solo-gate` | `team-cross` |
| --- | --- | --- | --- |
| Hosted, trials passed | 31 / 33 | 29 / 33 | 31 / 33 |
| Hosted, counted tokens per trial (mean) | 51,406 | 25,481 | 47,790 |
| Local, trials passed | 30 / 33 | 29 / 33 | not run |
| Local, counted tokens per trial (mean) | 35,608 | 23,889 | not run |

Paired by task, no team differs detectably from another: one role against the team is -6.1 points
hosted (95% interval -25.4 to +13.3) and -3.0 locally (-23.6 to +17.5), and the Reviewer on another
family is +3.0 (-10.8 to +16.8). What each team did differently:

- **One role cannot use what only the Lead knows.** On each model, three of the four `solo-gate`
  failures are the task whose rule is in the Lead's memory. On the hosted model it stopped to ask in
  two of three trials instead of guessing.
- **No Reviewer caught a defect in the code that the gate had let through.** On the hosted model
  the Implementer met the whole instruction of the three new tasks under every team. On the local model it twice let
  `decimal.InvalidOperation` escape where the instruction asked for `ValueError`. The local Reviewer
  approved one of those, and the gate passed the other under `solo-gate`.
- **The Reviewer did catch generated files.** docket commits a step with `git add -A`. In four seeds
  that lacked a `.gitignore`, every Implementer committed `__pycache__`. The hosted Reviewer sent it
  back in 12 of 24 trials, and the gate cannot see it. The table counts only runs on seeds that
  have a `.gitignore`.
- **A Reviewer costs false rejections.** Under `team` the hosted Reviewer refused, in two of three
  trials, a gate edit that the operator had approved, because it would not take the Lead's word for
  the approval. Once, the local Reviewer refused correct work twice.

Limits: eleven small tasks, three trials each, one hosted model family for the Implementer, and
defects a careful Implementer avoids by reading the instruction. A Reviewer may matter more on larger
changes or a weaker Implementer, and this measurement does not show either. To repeat it, run the same
tasks with `--variant` (see [evals/README.md](../evals/README.md)).

### Roles are data

A role is a **role archetype**: a versioned record of its model class, its identity templates, its
gate, the tools it is denied and the tools it holds. The three built-in roles are archetypes, a
starter library ships six more, and you can add your own without changing code.

| Name | Source | Class | Gate | Denied tools |
|---|---|---|---|---|
| `lead` | built-in | cheap | none | write, edit, bash |
| `implementer` | built-in | strong | mechanical (`verifyCmd`) | none |
| `reviewer` | built-in | strong | verdict (APPROVE / REQUEST-CHANGES) | write, edit, bash |
| `researcher` | starter | strong | none | bash |
| `analyst` | starter | cheap | none | bash |
| `writer` | starter | cheap | none | bash, fetch |
| `operator` | starter | strong | mechanical | none |
| `monitor` | starter | cheap | approval | write, edit, bash |
| `actor` | starter | strong | none | write, edit, bash (holds only `read` and `glob`) |

```bash
docket pod roles                     # every archetype: built-in, starter and yours
docket pod roles reviewer            # one archetype in full
docket pod validate ./producer.yaml  # check a role file before installing it
docket pod update ./producer.yaml    # install a role file into this pod
docket pod add researcher            # a starter role joins like any other
```

A role file of your own adds a new role name or overrides an existing one; the nearest definition
wins (the pod's own, then yours, then the shipped ones). The authored form is in
[Define a custom role](CONFIGURATION.md#34-define-a-custom-role).

Two rules decide which tools a role holds. A denied tool (`cannot:` in the role file) is removed
from the turn; denying a built-in tool also removes every MCP tool of the same kind, so denying
`write` removes MCP tools that write. A role's `tools` list is the allow-list side, and it never
grants a tool the role denies.

---

## The pipeline: who works, in what order

A **pipeline** is the ordered list of steps a task goes through. Each step names a role, and a step
may carry a gate. With no pipeline of your own, a code pod runs the built-in one:

```
Lead  ->  Implementer (verify gate)  ->  Reviewer (verdict gate, one rework back to the Implementer)
```

Only the roles a pod has take part, so a lean pod runs two steps. Written out as a file, the same
shape is:

```yaml
# .docket/pipeline.yaml
kind: pipeline
name: build-and-review
steps:
  - plan: lead
  - build: implementer
    verify: true                                   # the Implementer's verify command must pass
  - review: reviewer
    verdict: [APPROVE, REQUEST-CHANGES]            # the first value passes
    on: {REQUEST-CHANGES: {goto: build, max: 1}}   # one rework cycle, then the task fails
```

```bash
docket pod validate .docket/pipeline.yaml      # structure only
docket pod plan --pipeline .docket/pipeline.yaml   # the steps against the real roster; spends nothing
```

Pipelines can also run steps in parallel, run a command with no agent (`- lint: {run: "ruff
check ."}`), ask a person a question (`input`), wait for a time or a condition (`wait`), skip a
step (`when:`), and route any outcome to another step (`on:`). The full syntax and the binding
rules are in [Change the orchestration](CONFIGURATION.md#35-change-the-orchestration-pipelines-and-blueprints).

### Gates: what must hold before the task moves on

A gate is checked after a step and decides whether the pipeline advances. There are four kinds:

- **Mechanical.** A command runs in the task's worktree and its exit status decides. For the
  Implementer this is its `verifyCmd`:

  ```bash
  docket pod set verify "pytest -q" --member myapp-implementer
  docket pod add implementer --verify "npm test"    # a new Implementer with its own command
  ```

  A non-zero exit fails the task (`verification_failed`) and the Reviewer never runs. An unset
  `verifyCmd` is not passed silently: `docket run` prints a note under the task
  (`no verify command for <member>: the gate was skipped`), so "not
  configured" never reads as "configured and passing".
- **Verdict.** The step closes with one of the declared values (`APPROVE` or `REQUEST-CHANGES`).
  `REQUEST-CHANGES` sends the task back to the Implementer with the Reviewer's feedback, for at
  most `maxReworkCycles` cycles (default 1); a further rejection fails the task.
- **Approval.** A person signs off before the step runs; the task waits in `waiting_approval`.
- **External.** A command you name (`gate: {external: "<command>"}`) judges the work; docket reads
  only its exit status. See [Running unattended](SECURITY-SIMPLE.md#running-unattended-the-lights-out-profile-and-the-external-gate).

A pod that works in a folder has no test suite to run, so its mechanical check is a step of its
own: a `check` step runs one `SELECT` over the pod's own records, with no model and no tokens, and
passes only when the query returns no row.

```yaml
steps:
  - capture: analyst
  - complete:
      check: "SELECT ref FROM entries WHERE amount IS NULL"
      message: "entries with no amount"
      on: {fail: {goto: capture, max: 1}}
  - report: writer
```

A query may name one parameter, `:task`, bound to the id of the task the step runs in: over a set
with `scope: task`, `WHERE _task = :task` makes the check judge the rows this task wrote and not an
earlier task's. A returned row fails the step, and the message with the first five rows reaches the step it routes
back to. `docket pod update` refuses a `check` that is not a single `SELECT`, and a `check` step on
a pod that declares no record set. A query the store cannot run (an unknown table or column) fails
the task when the step runs; it is not checked at `pod update`.

---

## What happens during a run

```bash
docket task add "Fix the null-token login crash"   # queue a task
docket task list                                   # the queue and each task's status
docket run                                         # run the queued tasks now, one agent turn per hop
docket task show <task-id>                         # the hops, the evidence and the worktree
docket task diff <task-id>                         # what the task's branch changed
```

`docket run` claims each pending task and runs its pipeline. Each step is a **hop**: one real
agent turn run by docket's own turn loop, whose result is passed to the next step. In order:

1. **A worktree.** A code pod's task gets its own git worktree on the branch
   `docket/<pod>/<task-id>`. Your main checkout stays untouched until you merge the branch.
2. **The budget check.** Before each hop docket compares the tokens the pod has used with its cap
   (`docket pod set budgetTokens 500000`). Over the cap, the task is blocked and the pod paused
   until you raise the cap or run `docket run --resume`. Tokens are counted from what the model
   endpoint reports; see [Budgets](CONFIGURATION.md#budgets).
3. **The hop.** The member runs with only its own tools. Every tool call it makes passes the
   tool-call gate described in [Security](SECURITY-SIMPLE.md), and with isolation on its shell runs
   in a jail confined to the worktree.
4. **The gate.** The step's gate decides whether the task moves on, goes back for rework or fails.
5. **The record.** Every hop is written to the task's trace (`docket task trace <task-id>`) and
   saved as it finishes, so a crash loses at most the hop in flight.

A hop that needs a person does not stall other pods. When a tool call asks for approval and nobody
is at a terminal, the task is parked (`waiting_approval`) and the run moves on. `docket inbox`
lists everything that needs you across every pod, and `docket task answer` resumes the exact hop
that parked:

```bash
docket inbox
docket task answer <escalation-id> --option approve_once     # or approve_task, or deny
docket task answer <task-id> "use the v2 endpoint"           # answer a parked question
```

How approvals, parking and notifications work is in
[The operator loop](SECURITY-SIMPLE.md#the-operator-loop-how-you-find-out-and-how-you-answer).

Dispatch only ever runs a pod's own members: no pod can run another pod's agents. Each task runs on
its own session (`agent:<pod>:<task-id>`), so tasks do not share conversation history.

### What starts a run

Nothing runs on its own. The same pipeline runs from:

- `docket run`, by hand;
- the background service, `docket start`, which drains every pod's queue on each sweep and fires
  routines (`kind: routine` documents that add a task on a cron schedule; `docket pod routine
  list` shows them);
- `POST /dispatch/<pod>` on the service's HTTP API, or the MCP `dispatch` tool of
  `docket start --mcp`;
- a task delegated from a bound Telegram chat (`/delegate`).

`docket start` installs a user service (systemd or launchd) and returns; `docket start
--foreground` runs it in the terminal instead. Routines are covered in
[Run unattended](CONFIGURATION.md#38-run-unattended).

### What a hop is sent, and what it returns

A hop's message is built from prompt **layers**, and the hop's record keeps the layers it used:

- **identity**: the role's identity prompt, the text its `SOUL.md` is generated from;
- **task**: the `## Task` section, below;
- **hop**: the instruction for this hop: the pipeline step's own `instructions`, else the role's hop
  prompt, else a line generated from its gate.

The Lead's message has no headings: its instruction, the task description, the working-directory
line and a map of the repository. Every other hop's message has two sections:

- `## Task`: the task description, never shortened, and a repository map bounded to the paths the
  Lead's plan names. Every non-Lead hop of one task gets the same bytes.
- `## Hop`: the working-directory line, any operator answer, gate failure or rework note, the
  earlier hops' handoffs (each trimmed to the role's token budget, least important fields first)
  and the role's instruction.

No message carries an absolute path: a hop is told that its tools start at the repository root.
Each hop record carries a `promptManifest` (each layer's name, version, SHA-256, scope and estimated
tokens, then the model and its profile), so two hops show whether a prompt changed between them.

**`handoff`: how a hop closes.** A hop is offered the `handoff` tool when its step has a verdict
gate or its prompt declares `output: handoff/v1` (every built-in hop prompt does). Calling it ends
the turn:

- `summary` is what the next hop reads instead of the reply. It carries the decisions, names and
  paths the next step must use.
- `verdict` is required on a verdict-gated step and must be one of the gate's values.
- `filesChanged`, `assumptions` and `questions` are optional. A question reaches the next hop and
  the operator; it does not park the task.

A reply whose last line is the gate's marker (`APPROVE`) is still read when no `handoff` call was
made. A verdict-gated hop that gives no verdict is asked once more, then the task fails.

### Prompt tests and the floor

A prompt can ship a `tests` file: cases, each an `input` and assertions (`contains`,
`notContains`, `matches`, `matchesSchema`, `calledHandoff`, `underTokens`, and `verdict`, the verdict
docket would read from the exchange: the `handoff` call's, else the reply's last marker line). Every
shipped prompt has one. `--json` prints each case with its assertions, the reply and the tool calls
with their arguments. `docket pod test <layer>/<name> [--model
<provider/model>]` sends each case to the model and records `pass` or `fail` for that model and that
prompt text, so a repeat reads the record; `--force` runs it again. Without `--model`, the model is
the one the prompt's role runs on. The command exits `0` on pass, `1` on fail and `2` when it cannot
run.

A role lists the prompts it depends on in its `floor` (`floor: [hop/reviewer]`). It refuses a model
whose recorded test of one of them failed: the task ends as `dispatch_refused`, naming the prompt and
the fix (`docket pod test <ref> --force` after a change, or another model for the role). docket
never falls back to another model.

---

## Pod blueprints: shapes for other kinds of work

A **blueprint** is a named pod shape: a roster, a default pipeline and a workspace kind. Four ship:

| Blueprint | Workspace | Roster | Pipeline |
|---|---|---|---|
| `build` *(default)* | codebase | lead, implementer, reviewer | lead -> implementer (mechanical) -> reviewer (verdict, rework -> implementer) |
| `respond` | folder | lead, researcher, writer, reviewer, actor | intake -> research -> draft -> review (verdict, rework -> draft) -> act |
| `operate` | folder | lead, monitor, operator, reviewer | watch -> propose (approval) -> act (mechanical) -> review (verdict) |
| `routine` | folder | lead, analyst, writer, reviewer | compile -> draft -> review (verdict, rework -> draft) |

```bash
docket init market-scan --blueprint respond
# the result line says the pod was created; the flow line reads lead -> researcher -> writer -> reviewer -> actor
docket init ops --blueprint operate --workdir ~/ops     # name the working directory
```

Plain `docket init` is the `build` blueprint with the lean roster; `--pod full` adds the Reviewer
the pipeline already expects. `--pod` and `--with` apply only to `build`: against another blueprint
they are ignored with a warning, and that blueprint's own roster is provisioned.

`respond`, `operate` and `routine` work in a **folder**, not a repository: the members share one
working directory (the current directory unless you name another), and there is no git. A hop
there has no commit or diff to show, so its handoff lists no files and its evidence has an empty
`commit`, `baseCommit` and `diffStat`; what the pod leaves behind is the files in its folder and its
records (below). A task on a folder pod runs in that folder, never in a worktree, so a `baseRef` or
a `prepare` command fails the task before any hop. The HTTP API reports the kind as
`workspaceKind` (`codebase` or `workdir`).

### Recipes each shape takes

A blueprint carries the roster, the pipeline and the workspace. A **recipe** carries what a
blueprint cannot: a method, a policy pack, a set of records, a schedule. `docket pod recipes` lists
them and what each brings; [the recipe library](recipes.md) describes each one.

| Blueprint | Recipes it takes | What the recipe adds |
|---|---|---|
| `build` | `tdd`, `intake`, `secure-build`, `research`, `upkeep` | `upkeep` adds a weekly routine that queues one bounded maintenance task (stale documentation in `docs/`) under the pod's own `verify`, its change left on a branch for a person; `tdd` is two verified Implementer steps: `red`, after which the pod's own verify command must fail, then `green`, after which it must pass; `intake` is a Lead step that writes a typed brief and checks resources before any code changes; `secure-build` adds a read-only Security Vetter after the Implementer; `research` is a research team with its own pipeline (below) |
| `respond` | `outward`, `research` | `outward` caps the pod's sends per day; `research` replaces the pipeline with the research one |
| `operate` | none | the blueprint already carries its approval step and Reviewer; the built-in high-risk list (`docket setup sandbox classes`) asks before a production deploy, a payment or a secret write |
| `routine` | `extract`, `watch`, `review`, `produce`, `reconcile` | each is a job with record sets and a pipeline whose `check` steps are queries: `extract` turns the documents of a folder into rows; `watch` reads public sources on a schedule into rows and a digest; `review` judges every item against a checklist and puts a sample to a person; `produce` drafts a deliverable with every requirement answered from a source; `reconcile` compares two exports by a query and explains each difference |

Three recipes are policy packs that take any shape and change no roster or pipeline: `git-safety`
(asks before a push that names or is made from `main`, `master`, `production` or `prod`; blocks
`git branch -D` and `git config --global`; a force-push, a hard reset and a forced clean stay with
the default policy `block-destructive`), `no-egress` (asks before a network client, a package
install or a `fetch`) and `secrets-guard` (blocks a write to a secret-shaped path and a call that
carries a credential).

```bash
docket init --recipe secure-build        # a new pod that starts from a recipe
docket init my-books --blueprint routine
docket pod update extract --pod my-books # apply a recipe to a pod that exists
```

### Jobs that ship

Three jobs have been run for real, each on a shape and a recipe. What a recipe cannot know, you add.

**Code.** A `build` pod in a repository: Lead, Implementer and Reviewer, with `tdd` or `intake` if
you want the method. You add the repository, its verify command (`docket pod set verify "<cmd>"
--member <implementer>`, the one gate that cannot be talked past), instructions in
`INSTRUCTIONS.md`, and a policy pack such as `git-safety`.

**Research.** The `research` recipe: a Researcher who searches, reads and writes the report, and a
Reviewer who must approve it (one rework back to the Researcher). A broader question that needs a
scoping step or a separate writing step is a pipeline you write in the pod's `.docket/`; the starter
roles `analyst` and `writer` exist for it. It carries a search service and asks you for three things:
the hosts whose pages may be read (`docket pod set fetchDomains '*.wikipedia.org'`; a folder pod
under the jail reads any public host and needs no list), a search host
that answers (`docket setup search searxng` or `docket setup search brave`) and isolation on
(`docket setup sandbox on`). `docket pod update research` reports each of the three and, for any
that is missing, the command that fixes it. The Reviewer's verdict is a model's, and nothing in docket
opens a cited page to confirm it says what the report claims. For a task on a folder pod,
`docket task show` and `GET /tasks/<pod>/<id>/evidence` add two lists: `sources`, the addresses its
hops read, and `unreadCitations`, the `http` or `https` addresses in the files its hops wrote that
no hop read. They are found by text, they say nothing about whether a sentence is on its page, and
no gate reads them; they tell you which citations to check by hand.

**A scheduled digest.** The `watch` recipe on a `routine` pod: one service document per public
source (two ship: a news site's search and a government's publications), a record set of items with
a summary each, a digest pipeline whose `check` step sends back a row with no address, day or
summary, and two routines (a daily digest, a weekly report from the rows). You delete the source you
do not want or add your own as one more service document, set `schedule` and `tz` in `routines/`,
and keep `docket start` running so the routines fire.

**Four more jobs for a folder.** Each ships with one recorded run on a hosted model and its own
README, which gives its queries, what they catch and what they cannot:

| Recipe | What you hand over | The check with no model |
|---|---|---|
| `extract` | a folder of documents | every row is whole, and each document's items add up to the total it states |
| `review` | items and a checklist | every item has a verdict on every criterion; then a person re-reads a sample |
| `produce` | a brief and a library of sources | every requirement has an answer and names a source; then a Reviewer, then a person accepts |
| `reconcile` | two exports of one thing | no difference left out, invented or unexplained |

None of them decides about a person, files anything with an authority or sends anything.

`respond`'s send and `operate` ship and are tested, against a local fake service, but they have
not been run against a real system. Try them on one low-stakes system first. A role the roster
lacks comes with `docket pod add <role>` or a role file.

---

## A pod reaches a service

A pod can call an HTTP API without anyone writing code for it. A **service** is a document: the
address, how to authenticate, and the operations a pod may perform. Each operation becomes a tool
named `svc__<service>__<operation>` that passes the same gate as every other tool.

```yaml
# crm.yaml
kind: service
name: crm
baseUrl: https://api.example.com/v1
auth: {header: Authorization, value: "Bearer ${secret:crm}"}
operations:
  - {name: get_contact, method: GET, path: "/contacts/{id}", params: [{name: id, in: path, type: integer}]}
  - name: create_contact
    method: POST
    path: /contacts
    body: {type: object, properties: {email: {type: string}}, required: [email]}
```

```bash
printf '%s' "$CRM_TOKEN" | docket setup secret set crm --stdin   # the value is never an argument
docket setup service add crm.yaml          # or: docket setup service add crm --from-openapi spec.yaml
docket setup service list                  # header and secret names, never a value
```

A pod can also carry its own `services/` directory, applied with `docket pod update`.

What an operation may do follows from its method. A `GET` is a read; `POST`, `PUT`, `PATCH` and
`DELETE` are `send` operations, which reach only a role whose own `tools` list names them
(`svc__crm__create_contact`, or `svc__crm` for all of them) and ask a person before every call. The
token is resolved when the call runs and never enters the prompt, the trace or the audit log; the
call can reach only the service's own hosts. Every call carries `X-Docket-Task`, the id of the task
it serves, and a document that declares `idempotencyHeader` also sends a key on each call. The full
rules, including quotas and the one-call-at-a-time `DELETE`, are in [Security: reaching a service
you declared](SECURITY-SIMPLE.md#reaching-a-service-you-declared-a-document-not-a-program).

### Reaching outside through an MCP server

A service is one way out; an MCP server is the other, for a system with no HTTP API of its own or
one that a program must wrap. Declare each server with a kind, because docket does not read what a
tool does and `--kind` is your assertion, not a check. A mailbox is two servers, one per kind:

```bash
docket setup mcp add inbox --kind read -- <mail-reader-mcp-server-command>
docket setup mcp add outbox --kind send --tools send -- <mail-sender-mcp-server-command>
```

Token refresh and OAuth are the wrapping server's job.

### How a pod keeps what it reads apart from what it sends

- A `send` tool (a tool of an MCP server declared `--kind send`, or a write operation of a declared
  service) reaches a role only when that role's own `tools` list names it. The Researcher, Writer
  and Reviewer name none. The starter Actor holds `read` and `glob` only, and your role overlay adds
  its send tool and nothing that reads the web.
- `docket pod update` and `docket pod validate` refuse a role whose `tools` name a `send` tool and
  that still holds `fetch` or a tool of a `read` server. A step's `tools` can satisfy the rule when
  every step that runs the role declares them.
- A `send` always asks a person before it runs, whatever the tool is called: the kind decides, so a
  new tool of the same sender is covered with no policy. `docket task show <escalation>` prints the
  whole call, credentials removed, under "What leaves", and `GET /escalations/<id>` returns it as
  `call`. The inbox, notifications and Telegram keep the redacted text, and the call is deleted
  when the approval is settled. `docket task answer <escalation> --option approve_once` lets that
  one call through.

### Give the Actor its send tool

The Actor holds no send tool until a role file names one. Put `roles/actor.yaml` and
`roles/actor.md` in a directory and apply it with `docket pod update <directory>`:

```yaml
# roles/actor.yaml
kind: role
name: actor
description: sends the approved draft through the pod's send tool
model: strong
cannot: [write, edit, bash]
tools: [read, glob, mcp__outbox__send]
instructions: actor.md
```

`actor.md` holds the Actor's instructions: what it may send and when to stop. It replaces the
Actor's whole `SOUL.md`, so start it with who the agent is, as the shipped identity does (`You are
the **${role}** of the **${project}** pod.`). For a declared service, name its operation in place of
the MCP tool: `tools: [read, glob, svc__crm__create_contact]`. `docket pod update` checks the roster,
the read and send rule and the policies before it writes anything, and `--dry-run` shows the plan
without writing.

Limits: a header token only (no OAuth), JSON in and out, and one name is never both a service and
an MCP server.

---

## A pod's records

A pod that compiles reports or keeps a register needs somewhere to put rows that is not a file the
model must read whole. A pod's **records** are declared tables in one SQLite file the pod owns
(`~/.docket/state/workspaces/pods/<pod>/records.sqlite`). docket's own state (tasks, trace, audit)
stays where it is.

```yaml
# records/entries.yaml, in a directory applied with `docket pod update`
kind: records
name: entries
key: ref
columns:
  - {name: ref, type: string, required: true}
  - {name: title, type: string, required: true}
  - {name: amount, type: number}
```

A column is a `string`, `integer`, `number`, `boolean` or `date`. `docket pod update` creates the
table or adds a column; it never removes, renames or retypes one, and refuses a document that tries.

A hop of a pod with a record set is offered four tools:

| Tool | Kind | What it does |
|---|---|---|
| `rec__<set>__add` | record | adds a row; its parameters are the set's columns. With a `key`, adding a row whose key exists returns the existing row, so a repeated call writes once |
| `rec__<set>__update` | record | changes one row, found by `_id` or by the key; it cannot change the key |
| `rec__query` | read | runs one `SELECT` on a read-only connection, bounded in rows and time |
| `rec__export` | write | writes a query's rows as CSV or Markdown into the hop's working directory; the rows do not pass through the model |

docket fills `_task`, `_session`, `_step`, `_role` and `_at` on every row from the hop, never from
the model, so each row traces back to the task that wrote it. A role holds the tools by naming
`rec__<set>`, `rec__query`, `rec__export` or `rec` (all of them) in its `tools`. Rows live outside
the project, so a role that denies `write` keeps add and update and loses only `rec__export`; to
stop a role changing rows, deny `record` (`cannot: [record]`). What the jail can and cannot reach
of the records file is in [Security](SECURITY-SIMPLE.md#a-pods-records-what-the-jail-can-and-cannot-write).

```bash
docket pod records                          # the sets and their row counts
docket pod records entries --limit 20       # the rows
docket pod records entries --sql "SELECT title, amount FROM entries ORDER BY amount DESC" --csv out.csv
```

A program reads the same rows over the HTTP API (`GET /pods/<pod>/records` and
`GET /pods/<pod>/records/<set>`). `docket pod export` writes the `records/` documents back, not the
rows. Not covered: deleting rows, a set shared between pods, vector search.

---

## Which model each role runs on

Each role has a **model class**: `cheap` for coordination (Lead, Analyst, Writer, Monitor) and
`strong` for writing code, researching and judging (Implementer, Reviewer, Researcher, Operator,
Actor). The machine's model policy maps each role to a model; a provider's preset fills it for you,
and you override one role at a time:

```bash
docket setup model                                       # the role -> model table and its source
docket setup model set reviewer anthropic/claude-opus-5-5
```

A pipeline step's `model:` picks the model for one hop. A role file sets only the class
(`model: cheap` or `model: strong`); a role of your own with no row in the policy resolves through
that class until you pin it with `docket setup model set <role> <model>`. Registering
providers, gateways and local endpoints is in [Models and gateways](MODEL-GATEWAYS.md).

---

## Command reference (teams)

```bash
# Create and resize a pod
docket init [<pod>] [<path>] [--pod full] [--with <role,...>]
docket init [<pod>] --blueprint build|respond|operate|routine [--workdir <dir>]
docket init --recipe <name|dir>
docket pod show
docket pod add <role> [--count N] [--verify "<cmd>"]
docket pod remove <member-id>
docket pod delete --confirm <pod>

# Roles, recipes and configuration
docket pod roles [<name>]
docket pod recipes [<name>]
docket pod validate [<dir|file>]
docket pod update [<recipe|dir|file>]
docket pod export [<dir>]
docket pod plan [--pipeline <file>]
docket pod set verify "<cmd>" --member <member-id>

# Services and records
docket setup secret set <name> --stdin
docket setup service add <file> | <name> --from-openapi <spec>
docket setup service list | remove <name>
docket pod records [<set>] [--sql "<SELECT>"] [--limit N] [--csv FILE]

# Work
docket task add [--priority high|normal|low] [--brief FILE.json] "<task>"
docket task list
docket run [--resume] [--dry-run]
docket inbox
docket task answer <escalation-id|task-id> [text] [--option <id>] [--field k=v]
docket task pregrant <task-id> "<command>"
docket start [--foreground]
```

Every flag is in the [Command Reference](commands.md).
