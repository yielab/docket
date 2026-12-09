# operator-v2: the loop a plan-of-record client runs against docket

This directory holds the JSON Schemas of the `operator-v2` contract. This page is the text that
goes with them. It is for an engineer writing a client that hands tasks to docket and follows them
to the end: a board, a tracker bridge, a CI job, a script. Tack's runner is the existing client of
this loop; nothing below is specific to it.

The routes are served by `docket start` on API version `6`. The authoritative contracts are
[`specs/api/operator-api.spec.md`](../../../specs/api/operator-api.spec.md) (the task and
escalation routes) and [`specs/data/serve-read-api.spec.md`](../../../specs/data/serve-read-api.spec.md)
(`/health`, `/status.json`, `/inbox`, evidence, authentication); where this page and a spec differ,
the spec wins. Every JSON body below is copied from a fixture under `tests/fixtures/` that a test
compares with the real route's answer. In a fixture, `<task-id>`, `<escalation-id>`, `<time>` and
`<today>` stand for values that differ on every run.

## What a client must not assume

- **docket does not push to a client of this loop.** There is no stream and no callback on these
  routes. A client polls, with a cursor (steps 4 and 5).
- **Probe before you use.** Read `apiVersion` first and refuse to go on when it is not the one you
  were written for. Then read `features` and use a key or route only when its name is listed. A
  feature joins the list when it works, never before.
- **A route is a door to the same functions the CLI runs.** It adds no behaviour of its own, so a
  state the CLI can reach is a state a client can meet.
- **An answer names its author.** `POST /escalations/<id>` takes an `actor`, a label stored with
  the resolution. The Bearer token is the authority; `actor` is only the name you want in the
  record.
- **An idempotency key makes a repeated create safe, and binds for as long as the task is in the
  queue.** Sending the same key again enqueues nothing and returns the first task, even after that
  task failed. A new attempt takes a new key, or retries the failed task (step 6).
- **Ignore what you do not know.** A client must ignore an escalation `kind` it does not know and
  must not answer one it does not render.
- **A read-only token exists.** When the operator sets a second, read-only token, a `POST` with it
  is refused with `403` and `code: read_scope`.
- **Nothing is cached.** Every response carries `Cache-Control: no-store`.

## The schema files

| File | Describes | Where it appears |
|---|---|---|
| `brief.schema.json` | `TaskBrief`: objective, acceptance, context, constraints, questions, resources | the `brief` field of the `POST /tasks/<pod>` body, and of a task view |
| `inbox.schema.json` | `InboxView`, with `TaskView` and `EscalationView` in `$defs` | the body of `GET /inbox`; each element of `GET /escalations` and the answer to `POST /escalations/<id>` is an `EscalationView` |
| `task.schema.json` | `TaskView`: the lifecycle of one task with its A2A state | the task items in `GET /inbox` |
| `event.schema.json` | `CloudEvent`, the envelope a notification channel delivers | a channel destination, never an HTTP route of this loop |
| `question.schema.json`, `answer.schema.json` | the MCP-elicitation shape of a question and its result | the MCP surface; no HTTP route in this loop sends or accepts them |

`GET /tasks/<pod>` and `GET /tasks/<pod>/<id>` return the stored task record, which has no schema
file in this directory; the fields a client reads are listed in step 4.

## The loop

Every route below except step 1 needs `Authorization: Bearer <token>`; without it the answer is
`401`, checked before anything else. The token is the one `docket start` prints, writes to
`--token-file`, or (for the managed service) keeps in the `token` file at the top of the
`DOCKET_HOME` it serves. A bad `<pod>` segment is `400`. Errors from the JSON routes carry
`{"ok": false, "error": <message>}`, and some add a stable `code`.

### 1. Probe: `GET /health`

| | |
|---|---|
| Route | `GET /health` (`GET /status.json` carries the same two keys) |
| Auth | none |
| Body | `status`, `apiVersion`, `features`, and a `dispatch` block (`on`, `inflight`, `stopping`, `workers`) |
| Schema file | none |

The answer is `200` while the process is alive. Check `apiVersion` equals `"6"`, then keep the
`features` list for the rest of the session. The names a client of this loop meets:

| Feature | What it gates |
|---|---|
| `taskCursor` | `GET /tasks/<pod>?updatedSince=<n>` (step 4) |
| `taskCurrent` | `current` on a running task: the hop it is inside |
| `hopTimes` | `startedAt`, `finishedAt` and `cycle` on a hop that ran an agent turn |
| `failureKinds` | a non-empty `failureKind` on every `failed` task |
| `capabilityMissing` | `capabilityMissing` on a hop that stopped on a gap in the pod's configuration |
| `pipelineChecked` | a task naming a pipeline the pod cannot staff is refused at the claim, with `failureKind: "pipeline"` |
| `budgetOutcome` | `budget` on a hop that ran out of rounds, tool calls, tokens or time |
| `retryContinues` | a retried task continues its failed step's session (step 6) |
| `consultParts` | `part: {index, count}` on a `consult` escalation (step 5) |
| `conversation` | the `conversation` field of the task body: a task that continues turn by turn |
| `podContract` | `delivers`, `methods` and `needs` on `GET /pods/<pod>` (step 2) |
| `podResume` | `POST /pods/<pod>/resume` |

The full list is `FEATURES` in `src/docket/interfaces/http/routes/health.py`.

### 2. Read a pod's contract: `GET /pods/<pod>`

| | |
|---|---|
| Route | `GET /pods/<pod>` (`GET /pods` lists every dispatchable pod with its queue counts) |
| Auth | Bearer |
| Schema file | none |
| Probe | `podContract` |

The answer is the object `docket pod show --json` prints plus a few keys. Three of its keys are the
pod's contract, so a client can fit a task to a team before posting it:

- `delivers`: what a task hands back (`["branch"]` for a repository pod, `["report"]` for a folder
  pod, plus `"records"` when the pod declares record sets).
- `methods`: every pipeline a task may name in `pipeline`, each `{name, source, missingRoles,
  default}`. A task that names a method whose `missingRoles` is not empty is refused at the claim.
- `needs`: each need the pod's recipes recorded, `{kind, name, fix, satisfied, blocking}`, computed
  on every call. `blocking` says whether an unmet need stops the work or only degrades it; `fix` is
  the one command, run on the machine, that meets it. Quote `fix` to a person; do not spell
  docket's commands yourself.

`tests/fixtures/operator-v2/pod-contract.json` holds those three. Its `overlayMethod` key is one
element of `methods` (the one whose `source` is `pod:audit`) picked out by the test; on the wire it
is not a key of its own.

```json
{
  "delivers": [
    "report"
  ],
  "overlayMethod": {
    "name": "audit",
    "source": "pod:audit",
    "missingRoles": [
      "implementer"
    ],
    "default": false
  },
  "needs": [
    {
      "kind": "fetch-hosts",
      "name": "fetch-hosts",
      "fix": "docket setup sandbox on",
      "satisfied": false,
      "blocking": true
    },
    {
      "kind": "search-host",
      "name": "search-host",
      "fix": "docket setup search searxng --pod ops",
      "satisfied": false,
      "blocking": false
    }
  ]
}
```

A pod's budget is on the same object: `budget` is `{tokens, used, window, windowStart}`, and a pod
whose spent budget paused its Lead answers `paused: true` with `pausedReason: "budget"`, and its
queued work waits until the pod is resumed (`POST /pods/<pod>/resume`) or its budget changes. `tests/fixtures/operator-v2/pod-budget.json` records
these answers for a pod with no cap, a pod over a daily cap, and the resume.

### 3. Create a task: `POST /tasks/<pod>`

| | |
|---|---|
| Route | `POST /tasks/<pod>` |
| Auth | Bearer |
| Schema file | `brief.schema.json` for the optional `brief` |
| Success | `201` for a new task, `200` for a repeated `idempotencyKey` |

The body is a JSON object, at most 1 MiB. `description` is the only required field. The fields a
plan-of-record client uses most:

| Field | Meaning |
|---|---|
| `description` | the task, a non-empty string |
| `priority` | `high`, `normal` (default) or `low` |
| `brief` | a `TaskBrief` (`brief.schema.json`); an invalid one is `422` and nothing is enqueued |
| `externalRef` | your own label for the task, 1 to 200 characters, stored verbatim and filterable, never interpreted |
| `idempotencyKey` | 1 to 200 characters; when a task in the pod's queue carries it, nothing is enqueued and that task is returned |
| `pipeline` | the name of one of the pod's `methods`; unset means the pod's own pipeline |
| `baseRef` | a branch or commit the task's worktree starts from; checked at the claim, not at enqueue |
| `maxTokens` | a budget over the task's counted tokens; a task that spends it fails with `failureKind: "budget"` |
| `gate` | an extra external check `{command, timeoutS?, map?}` after the last implementer step |
| `autonomy` | `L3`, `L4` or `L5`: the level the task's pauses are decided at. It only narrows the pod's profile |
| `restrictions` | `deniedTools`, `network: "none"` and block-only `policies`. Anything that would widen is `422` |
| `escalationExpiryMinutes` | an integer of at least 1: every escalation of the task (an approval or a question) expires at the earlier of that many minutes from when it is asked and the pod's own window. It only shortens; a larger value has no effect |

`specs/api/operator-api.spec.md`, "The task body", lists the rest (`prepare`, `variables`,
`conversation`, `task`) and their limits.

The answer is an object with `ok`, `created`, `task` (the id), `project` and `status`. A new task
is `201` with `created: true` and `status: "pending"`. The same `idempotencyKey` again is `200`
with `created: false` and the first task as it is now, whatever its status. When a guardrail policy
requires approval for the description, the task is created in `waiting_approval` and the answer
adds `escalation`, the id to resolve in step 5. A guardrail that blocks the description is `400`
and nothing is stored; an unknown pod is `404`. A new task that is not gated starts its pod's sweep
at once, so a client does not wait for the next tick to see it claimed.

The task is stored as a record. This one, from
`tests/fixtures/task-records/task_list_2026-10-24.normalized.json` (the task whose `id` begins
`task-23802ae0`), was created with an `externalRef` and an `idempotencyKey`, named a pipeline and a
`baseRef`, and failed at the claim because the base ref was not usable. The HTTP answers add
`tokenBudget` to every task object, and `rev` to the tasks of a cursor listing.

```json
{
  "id": "task-23802ae0-842f-4e55-9585-6be7d9b35f8a",
  "description": "ship the thing",
  "priority": "normal",
  "status": "failed",
  "created": "2026-10-23T11:52:39.760150+00:00",
  "startedAt": "2026-10-23T11:57:08.958694+00:00",
  "completedAt": "2026-10-23T11:57:08.961236+00:00",
  "channel": "http",
  "hops": [],
  "reason": "baseRef 'docket/demo/task-91aa' was not used: codebase '/src/demo' is not a git repo",
  "claimedAt": "2026-10-23T11:57:08.958697+00:00",
  "externalRef": "TACK-412/attempt-2",
  "idempotencyKey": "TACK-412:2",
  "baseRef": "docket/demo/task-91aa",
  "pipeline": "tdd",
  "gate": {
    "command": "npm test -- --ci",
    "timeoutS": 600,
    "map": {
      "3": "needs_human"
    }
  },
  "maxTokens": 400000,
  "prepare": "pnpm install --frozen-lockfile",
  "restrictions": {
    "deniedTools": [
      "fetch"
    ],
    "network": "none",
    "policies": []
  },
  "pendingApprovalIndex": null,
  "failureKind": "base_ref"
}
```

### 4. Follow the task: `GET /tasks/<pod>`

| | |
|---|---|
| Routes | `GET /tasks/<pod>?updatedSince=<n>`, `GET /tasks/<pod>/<id>` |
| Auth | Bearer |
| Schema file | none; the record fields are in `specs/api/operator-api.spec.md`, "Task answers" |
| Probe | `taskCursor` for the cursor |

Poll the cursor. `updatedSince=0` starts from the beginning and the answer is
`{"tasks": [...], "next": "<n>"}`. Send `next` back as `updatedSince` on the following poll. The
rules a client relies on:

- A task is state, not an event: a task that changed twice between two polls appears once, in its
  latest state.
- `next` is the highest cursor value returned, or the one you sent when nothing changed. Treat it
  as opaque, and keep it in your own storage so a restart of your client resumes where it stopped.
- A cursor that is not a non-negative decimal integer is `400` with `code: bad_cursor`.
- `status` and `externalRef` filter the changed set. `status` is one of `pending`, `running`,
  `waiting_input`, `waiting_approval`, `blocked`, `failed`, `done`, `cancelled`; any other value is
  `400`.
- A pod with no tasks and a name with no pod both answer `200` with `{"tasks": []}`.

Decide from `status` and, for a `failed` task, from `failureKind`. A task that has stopped for good
is `done`, `failed` or `cancelled`. `waiting_input` and `waiting_approval` mean the task is parked
on an escalation (step 5); `blocked` stays put until a retry (step 6) or, when a spent pod budget caused it, until the pod is
resumed (step 2).
A `failed` task always carries a `failureKind` (probe `failureKinds`), and the kinds are a closed
list; `specs/api/operator-api.spec.md` names each. A failed hop may carry `capabilityMissing`
saying what the pod lacks and the one command that closes it. This is the shape, from
`tests/fixtures/operator-v2/task-capability-missing.json`; the file holds the fields a client reads
(`status`, `failureKind`, `reason`, `escalations`, and the failing `hop`), not the whole record:

```json
{
  "status": "failed",
  "failureKind": "capability_missing",
  "reason": "lead needs records 'tack_proposals': declare records/tack_proposals.yaml in the pod's configuration, then run `docket pod update --pod demo`",
  "escalations": [],
  "hop": {
    "role": "lead",
    "ok": false,
    "error": "lead needs records 'tack_proposals': declare records/tack_proposals.yaml in the pod's configuration, then run `docket pod update --pod demo`",
    "capabilityMissing": {
      "kind": "records",
      "name": "tack_proposals",
      "fix": "declare records/tack_proposals.yaml in the pod's configuration, then run `docket pod update --pod demo`"
    }
  }
}
```

A task refused before any hop because its pipeline names roles the pod does not have settles
`failed` with `failureKind: "pipeline"`, as in
`tests/fixtures/operator-v2/task-pipeline-refused.json`:

```json
{
  "status": "failed",
  "failureKind": "pipeline",
  "reason": "pipeline 'tdd' (pod:tdd) names roles this pod does not have: reviewer (step review)",
  "hops": []
}
```

### 5. Answer an escalation: `GET /escalations`, `POST /escalations/<id>`

| | |
|---|---|
| Routes | `GET /escalations?since=<seq>&pod=<pod>&task=<id>`, `GET /escalations/<id>`, `POST /escalations/<id>` |
| Auth | Bearer |
| Schema file | `inbox.schema.json`, `$defs/EscalationView` |
| Probe | `consultParts` for `part` |

A task that needs a person is parked on an escalation, one record per pause: an approval of a tool
call, a question from the team, an input step, a gate. `GET /escalations?since=<seq>` lists the
records after a cursor, each joined with its pause, as `{"escalations": [...], "next": <seq>}`.
`since` defaults to `0` and must be a non-negative integer. A record's `seq` is stamped when it is
created and again when it settles, so a record you saw pending comes back, settled, through the
same cursor; a poller never misses one. `pod` and `task` narrow the list. `GET /inbox` is the
derived view of the same state (everything across the pods that needs a person, plus recent
context); the fixtures `inbox-approval.json`, `inbox-consult.json` and `inbox-input.json` record
it for each kind.

What a client may do with an escalation is in the view itself, never in a table you keep:
`affordances.options` are the `optionId` values that are accepted, `affordances.acceptsText` says
whether free text is wanted, `requestedSchema` is the shape `content` must satisfy, and
`affordances.resolveUrl` is the route to answer on. This is an approval of a tool call, from
`tests/fixtures/operator-v2/escalation-approval.json`:

```json
{
  "id": "<escalation-id>",
  "task": "<task-id>",
  "pod": "e2e",
  "step": "",
  "role": "implementer",
  "kind": "approval",
  "causedBy": "c1",
  "prompt": "tool call 'bash': 'rm' is not on the curated allowlist; call=bash command=\"rm -rf build\"",
  "options": [
    {
      "id": "approve_once",
      "label": "Approve once",
      "description": "Run this call now; ask again next time.",
      "risks": [],
      "estimatedTokens": null
    },
    {
      "id": "approve_task",
      "label": "Approve for this task",
      "description": "Run this call and any identical one in this task.",
      "risks": [],
      "estimatedTokens": null
    },
    {
      "id": "deny",
      "label": "Deny",
      "description": "Refuse this call; a reason can be given.",
      "risks": [],
      "estimatedTokens": null
    }
  ],
  "recommendation": null,
  "requestedSchema": null,
  "askedAt": "<time>",
  "expiresAt": "<time>",
  "onExpiry": "deny",
  "policy": "person",
  "level": "L3",
  "state": "pending",
  "resolution": null,
  "seq": 1,
  "affordances": {
    "options": [
      "approve_once",
      "approve_task",
      "deny"
    ],
    "acceptsText": false,
    "resolveUrl": "/escalations/<escalation-id>"
  }
}
```

This is a question that wants text, from `tests/fixtures/operator-v2/escalation-input.json`. Its
only option is `decline`, and `requestedSchema` names one required string, `answer`:

```json
{
  "id": "<escalation-id>",
  "task": "<task-id>",
  "pod": "e2e",
  "step": "ask",
  "role": "",
  "kind": "input",
  "causedBy": "ask",
  "prompt": "Operator input requested (from step 'plan').",
  "options": [
    {
      "id": "decline",
      "label": "Decline",
      "description": "Refuse without choosing an option.",
      "risks": [],
      "estimatedTokens": null
    }
  ],
  "recommendation": null,
  "requestedSchema": {
    "type": "object",
    "properties": {
      "answer": {
        "type": "string"
      }
    },
    "required": [
      "answer"
    ]
  },
  "askedAt": "<time>",
  "expiresAt": "<time>",
  "onExpiry": "block",
  "policy": "person",
  "level": "L3",
  "state": "pending",
  "resolution": null,
  "seq": 1,
  "affordances": {
    "options": [
      "decline"
    ],
    "acceptsText": true,
    "resolveUrl": "/escalations/<escalation-id>"
  }
}
```

A team's `consult` question carries options and a `recommendation`
(`tests/fixtures/operator-v2/escalation-consult.json`). One `consult` call that asks several
questions opens one escalation each, with `part: {index, count}`; group them by `(task, step)` and
order them by `part.index`. The task stays `waiting_input` until every part is settled
(`escalation-consult-parts.json`).

To answer, send `POST /escalations/<id>` a JSON object with up to three keys:

| Key | Meaning |
|---|---|
| `optionId` | one of the view's `affordances.options` (`cancel` is accepted as another name for `decline`). It may be left out only for a question whose only option is `decline` |
| `content` | an object. For a question, it must satisfy `requestedSchema` (for the input fixture above: an object with the string `answer`). For an approval, a gate or a changed check, at most `{"reason": "<text>"}` |
| `actor` | who is answering, a label for the record; it defaults to `http` |

The answer is `200` with the escalation again, now `state: "resolved"`, `resolution` set (with
`by` your `actor`, `channel` `http` and the time), and `affordances.options` empty. The error codes
a client handles:

| Status | Meaning |
|---|---|
| `400` | the body is not an object, or `optionId`, `content` or `actor` has the wrong type |
| `404` | no such escalation |
| `409`, `code: escalation_not_pending` | already settled, or the pause is no longer waiting. Treat a repeat of your own answer as done |
| `422` | an unknown option, a `content` that fails `requestedSchema`, or a `content` a guardrail blocked |

Answering does not start the work. The task moves to `pending` and the next sweep of the service
(every 30 seconds by default) resumes it at the hop it stopped on; `POST /dispatch/<pod>` asks for
that sooner. A completed hop is never run again.

A pause also ends without you: an approval past its `expiresAt` resolves to denied and fails the
task with `failureKind: "approval_expired"`, a question past it moves the task to `blocked`; each
record's `onExpiry` says which. `expiresAt` is on the record.

### 6. Cancel and retry

| | |
|---|---|
| Routes | `POST /tasks/<pod>/<id>/cancel`, `POST /tasks/<pod>/<id>/retry` |
| Auth | Bearer |
| Schema file | none |

`cancel` takes an optional body `{"reason"?: string, "actor"?: string}` and stops a task in any
state that is not over: a running one has its hop's processes killed, a parked or queued one ends
`cancelled` and is never claimed after. The answer is `200` with `ok`, `task` and `status`. A task
that is already `done`, `failed` or `cancelled` is `409` with `code: already_terminal`; one that
nothing could stop is `409` with `code: not_cancellable`; an unknown pod or task is `404`. This is
a record that ended cancelled, from
`tests/fixtures/task-records/task_list_2026-10-24.normalized.json` (the task whose `id` begins
`task-fcd1fbbf`):

```json
{
  "id": "task-fcd1fbbf-1df5-4a4d-a73a-5a4542a6c53e",
  "description": "ask",
  "priority": "normal",
  "status": "cancelled",
  "created": "2026-10-23T11:52:14.554653+00:00",
  "startedAt": null,
  "completedAt": "2026-10-23T11:52:15.551241+00:00",
  "channel": "cli",
  "hops": [],
  "reason": "cancelled by operator",
  "claimedAt": null,
  "pendingApprovalIndex": null
}
```

`retry` takes no body. A `blocked` or `failed` task goes back to `pending` with its hops kept and
`blockedReason`, `failureKind` and `reason` cleared; any other status is `409`. The next run starts
at the step whose hop failed and continues that step's session, with a message saying the previous
turn stopped before it finished (probe `retryContinues`). A rework that must start from the
previous attempt's branch is a new `POST /tasks/<pod>` with `baseRef` set to that branch, under a
new `idempotencyKey`, not a retry.

A failed task with `failureKind: "stale_claim"` is transient and the service resumes it itself.
Any other failed task is final until a retry.

### 7. Read the evidence and the diff

| | |
|---|---|
| Routes | `GET /tasks/<pod>/<id>/evidence`, `GET /tasks/<pod>/<id>/diff` |
| Auth | Bearer |
| Schema file | `docs/contracts/evidence-v1.1/schema.json` for the evidence document |

`evidence` answers the evidence document at version 1.1.0, the same object
`docket task show <id> --json` prints under `evidence`; an unknown task is `404`.

A task of a pod that works in a folder (no `commit`, no `diffStat`) adds two optional keys to the
document, absent when empty and never present for a task with a codebase: `sources`, the addresses
its hops read (`{url, stored}`), and `unreadCitations`, the `http` and `https` addresses in the files
its hops wrote that no hop read. Neither is a verdict about the work.

`diff` answers what the task's branch changed: `task`, `branch`, `baseCommit`, `head`, `patch` (the
output of `git diff <baseCommit>..<branch>`, cut at 500000 characters with a closing marker line),
`untracked`, and `worktreePresent`. The branch outlives the worktree. A task that ran in place and
made no worktree is `409`; a task whose branch no longer exists is `404`.

A task that touches a protected path is never `done` on its own: it parks in `waiting_approval`
on an escalation of kind `check_changed`, and its record carries `checkChanged`, the paths the diff
touched. A client that waits for `done` does not see an unreviewed change to a check.

## Re-attaching after a restart

A client or docket may restart at any point. Everything a client needs is on disk under the
`DOCKET_HOME` the service serves, so re-attach from your own stored cursors: send the stored
`updatedSince` and `since`, and read `GET /tasks/<pod>/<id>` for any task you track. An escalation
parked by an earlier service instance is answered by a new one, over the same home.

## See also

- [`specs/api/operator-api.spec.md`](../../../specs/api/operator-api.spec.md): every field and status
  code of steps 3 to 7.
- [`specs/data/serve-read-api.spec.md`](../../../specs/data/serve-read-api.spec.md): `/health`,
  `/inbox`, the evidence route, the Bearer token and the read-only token.
- [One home per client](../../CONFIGURATION.md#6-one-home-per-client): running one service per client
  repository.
