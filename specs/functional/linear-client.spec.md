# Linear Client Specification

**Version**: 1.2.0
**Status**: Implemented in `packages/docket-linear/` and proven two ways: against a fake Linear
server and a real `docket start` (`tests/e2e/test_linear_client_over_http.py`), and, on 2026-11-29,
against a real Linear workspace with a personal key, a real `docket start` and a hosted model: an
issue became a task, its question became a comment, a listed user's `/answer` resolved it and the
last comment named the finished task. Every shape in the table of "Linear operations" is marked
`run` or `corrected` below; the rate-limit row is the one that was not run. Not shipped.
**Last Updated**: 2026-11-29

## Purpose

A team that plans its work in Linear hands an issue to docket, answers its questions and stops it
there, without anyone writing a program. `docket_linear` is a plan-of-record client of operator
API 6, as any external plan of record is: a separate standard-library package that polls Linear, speaks to docket
only over HTTP, and imports nothing from `docket.*`. It is not an interface of docket (it shares no
process and no secret store), and it changes no contract of the API. This specification defines
what it reads, when it creates a task, what it writes back, who may command it, and what it
guarantees across a crash.

## Scope

This specification covers:

- The configuration file and the two secrets
- The trigger: which issue becomes a task, and who authorizes it
- The task a Linear issue becomes (`POST /tasks/<pod>`)
- The comments the client writes, under each privacy level
- The commands a person writes (`/start`, `/answer`, `/stop`) and who may
- The state file, the order of writes and what a restart repeats
- The failure rule of a poll
- The Linear operations used and where each was documented

This specification does NOT cover:

- Linear agent sessions, an OAuth application, webhooks, or any other tracker
- Changing an issue's state, closing, merging, or configuring a pod (the client never does)
- Answering a question that asks for free text only (an `input` escalation offering nothing but
  `decline`)
- docket's API itself (`api/operator-api.spec.md`) and its export privacy levels
  (`observability-export.spec.md`)

## Requirements

### Configuration and secrets

1. The client **MUST** run as `python -m docket_linear --config <file.toml>` (`--once` makes one
   poll and exits; without it the poll repeats every `poll_seconds`). The file is TOML. Its keys
   are `trigger_label`, `listed_users`, `privacy`, `poll_seconds`, `state_file`, a `[teams]` table
   of Linear team key to docket pod name, a `[linear]` table (`url`, `api_key_env`,
   `api_key_file`) and a `[docket]` table (`url`, `token_env`, `token_file`). An unknown key at
   any level **MUST** be refused naming it, so a literal `api_key` or `token` can never be
   written there.
2. `privacy` **MUST** be `minimal` (the default) or `actions`; `poll_seconds` an integer from 5 to
   3600 (default 30); `[teams]` and `listed_users` **MUST** be non-empty; `trigger_label` and
   `state_file` **MUST** be set. Any other value is refused naming the key.
3. The Linear key and the docket token **MUST** each be read from the environment variable named
   by `*_env` or from the file named by `*_file`, exactly one of the two per secret. A file that
   is readable by group or others **MUST** be refused. A secret **MUST NOT** appear in a log line,
   an exception text, a comment on Linear or the state file.
4. `[linear].url` **MUST** be `https`, except to a loopback host (a test server); the Linear key
   is never sent over plain HTTP to another host. It defaults to Linear's GraphQL endpoint. No
   request follows a redirect, so a credential never reaches a host it was not configured for.
5. The client **MUST** refuse to start when `GET /status.json` of docket does not answer an
   `apiVersion` of 6 or more.

### Who is listed

6. Each entry of `listed_users` **MUST** be a Linear user `id`, the stable identifier of
   `User.id`. An email address is not used: it is an editable field of the profile, so a change
   of it would silently change who may command docket, while an `id` never changes. The operator
   learns their own id with the `viewer { id }` query (the README gives the command).
7. A comment **MUST** be acted on only when its author's `id` is listed and its whole body, after
   stripping surrounding whitespace, is one command (requirement 11). A comment by anyone else,
   or by no user (an application), and a comment that only contains a command inside other text,
   **MUST** be ignored: nothing reaches docket.

### The trigger

8. Linear's documentation shows no way to learn which user added a label to an issue that the
   client can rely on: the history of an issue is read only from the published schema, its
   entries are paged, and a label given when the issue is created is not documented to appear
   there. The client therefore **MUST NOT** guess who labelled. Its rule is two conditions, both
   required: the issue carries `trigger_label`, is of a team in `[teams]` and is in a workflow
   state of type `unstarted` or `started`; and a listed user has written the command `/start` as
   a comment on it. The label is the cheap server-side filter; the `/start` of a listed user is
   the authorization. A label with no `/start`, and a `/start` with no label, create nothing.
9. The issue's text is untrusted input. The residual risk is stated: a user who is not listed can
   edit the description before the listed user reads it, or between the `/start` and the next poll
   (at most `poll_seconds`). The jail's network defaults to `none`, no policy is changed by this
   client, and the text reaches docket only as data (requirement 12).

### The task

10. An issue with no followed task and a trigger (requirement 8) **MUST** become one
    `POST /tasks/<pod>` (the pod is `[teams][<team key>]`) with the body
    `{"description", "externalRef", "idempotencyKey", "task": {"objective", "doneWhen"?}}`:
    `idempotencyKey` is `linear:<issue id>`, `externalRef` the issue identifier (`ENG-7`),
    `objective` the title and `description` the title, a blank line and the issue description,
    cut at 20000 characters.
11. The commands are, as a whole comment: `/start`; `/stop`; `/answer <n>` and `/answer <n>
    <note>`, with `<n>` an integer written in decimal digits and `<note>` any text, also over
    several lines. Everything else is ignored.
12. Nothing in the issue is interpreted except one heading: the lines under a heading `## Done
    when` (any case), up to the next heading or the end, with blank lines at both ends removed,
    become `task.doneWhen`; with none, or nothing under it, the key is left out.
13. The task id returned **MUST** be recorded in the state file with the issue's id, identifier,
    pod, with the id of the `/start` comment among the handled comments. A repeat of the `POST` (the process died before the
    record) answers `created: false` with the same task id, so one issue is never two tasks.

### What the client writes

14. The client writes comments with `commentCreate` and nothing else to Linear. It **MUST NOT**
    change an issue's state, labels or assignee, and **MUST NOT** write code, a diff, a prompt,
    a file's content, a command line or a reason text. Each comment's last line is the marker
    `docket-ref: <task id>/<key>` with `<key>` one of `started`, `esc/<escalation id>`, `blocked`,
    `final`.
15. After a task is created the client **MUST** write one comment, `started`, naming the task id
    and the pod. For each escalation of the task that is `pending` and is not of kind `wait` it
    **MUST** write one comment, `esc/<id>`, once. When the task is `blocked` it writes `blocked`
    once. When the task is `done`, `failed` or `cancelled` it writes `final` once and stops
    following the issue. A change is never written twice, across polls or across a restart.
16. Under `privacy = "minimal"` every comment carries states and ids only: the task id, pod,
    status, the escalation id and kind, the number of options, the branch name docket made for
    the task (`worktree.branch`) in `final`, and the `failureKind` of a failed or blocked task.
    No question text, no option label and no reason.
17. Under `actions` the comments add: for an escalation of kind `consult` or `input`, the
    question text (fenced code blocks replaced by `[code omitted]`, cut at 500 characters), and
    for every kind the role and step, and the options numbered with their labels; and in `final`
    the hops' roles with `ok` and verdict, and the diff stat counts (files, insertions,
    deletions) of `GET /tasks/<pod>/<id>/evidence`. The prompt of an approval, gate or turn is
    never written, because it holds the command or the model's own reply. Every text taken from
    docket is a single line or a quoted block with `@` defused, so it notifies no one.

### Commands

18. `/start` **MUST** be acted on only by requirement 8. A `/start` after the task exists is
    recorded as handled and does nothing.
19. `/answer <n>` **MUST** answer the most recent escalation of the issue's task that the client
    announced with a `esc/<id>` comment created before the answer comment and that is still
    `pending` in docket (`GET /escalations/<id>`). It posts `POST /escalations/<id>` with
    `optionId` the id of the `n`th option (1-based, in the order docket lists them), `actor`
    `linear:<user id>`, and, when a note is given, `content` with the note under `reason` for an approval, a gate or a changed-check, and for any
    other kind under the first of `note`, `answer`, `text` that the escalation's `requestedSchema`
    declares; with none of them the note is dropped. An answer for
    an option that does not exist, for no announced pending escalation, or older than the question
    it would answer, **MUST** do nothing and be recorded as handled.
19a. An approver decides on a call they can read; an outward call is read in full or not approved.
    An escalation whose view carries `outward: true` (an approval of a `send` call, which acts
    outside the machine) **MUST NOT** be answered from Linear by anyone: the client posts no
    answer for it, a `/answer` comment about it is recorded as handled, and its comment, at both
    privacy levels, says the task waits for an approval of an outward action that is decided in
    docket, names no `/answer`, and still offers `/stop`. The comment of every other approval kind
    (`approval`, `gate`, `check_changed`), at both privacy levels, **MUST** keep `/answer` and add
    one line saying the call being approved is not shown there and is to be read in docket first,
    with the command `docket inbox --peek`.
20. `/stop` **MUST** post `POST /tasks/<pod>/<id>/cancel` with `actor` `linear:<user id>` and the
    `reason` `stopped from Linear` for the followed task. A refusal because the task is already
    terminal is not an error.
21. A handled comment's id **MUST** be recorded in the state file, so a comment is never acted on
    twice. A docket answer of `409` (the escalation is no longer pending), or of `400`, `404` or
    `422` (the request itself is wrong, so asking again changes nothing; the poll logs it), counts
    as handled. A `5xx` or a dead connection does not: the comment is acted on again next poll.

### State, order and failure

22. The state file **MUST** hold, per followed issue: its Linear id, identifier, pod, task id, the
    keys already announced, the handled command comment ids, the highest escalation `seq` seen
    and whether it is final; and nothing secret. It **MUST** be written whole to a temporary file
    in its directory and renamed, with mode 0600. A file that cannot be read as this document
    **MUST** stop the client with an error and never be replaced by an empty one.
23. The write order that makes a repeat harmless is: the effect first (the `POST /tasks` with its
    idempotency key; the `commentCreate`; the answer), then the state file. A crash between the
    two leaves the effect done and unrecorded; the next poll finds it already done: the task by
    the idempotency key, a comment by its `docket-ref` marker among the issue's comments written
    by the client's own Linear user (`viewer { id }`), an answer by docket's `409`. The marker of
    a comment written by another user is never trusted.
24. A poll **MUST** read the candidate issues, then the comments of every followed or candidate
    issue, then act. An error from Linear (HTTP 5xx, HTTP 429, a `RATELIMITED` or any other
    `errors` entry) while reading **MUST** end the poll with nothing written and no state changed;
    on a 429 the next poll waits at least the `Retry-After` seconds. An error from docket or a
    failed `commentCreate` for one issue **MUST** leave that issue's state as it was and not stop
    the others; the next poll retries it. Errors are logged as a status and a message, never a
    header or a body.
25. Reading from Linear **MUST** follow every page (`pageInfo.hasNextPage`, `endCursor`), up to 20
    pages per connection per poll.

## Interface Contracts

### Linear operations

Each was read from the public documentation page named, or, where the guides are silent, from
Linear's published GraphQL schema (`packages/sdk/src/schema.graphql` in the `linear/linear`
repository, "the schema"), and each was then sent to a real workspace on 2026-11-29. The last column says
what happened: **run** is a shape that worked as written; **corrected** is one where Linear's
answer differs from what the client assumed, with what Linear did.

| Operation | Used for | Read from | 2026-11-29 |
| --- | --- | --- | --- |
| `POST https://api.linear.app/graphql`, header `Authorization: <personal key>` (no `Bearer`) | every call | linear.app/developers/graphql | **run**: a `Bearer`-prefixed personal key is refused (HTTP 400, `INPUT_ERROR`, "remove the Bearer prefix"), the raw key answers 200 |
| `viewer { id }` | the client's own user, to trust only its own markers | linear.app/developers/graphql (the `viewer` example) | **run** |
| `issues(first, after, orderBy: updatedAt, filter: {team: {key: {in}}, labels: {name: {eq}}, state: {type: {in}}})` with `pageInfo { hasNextPage endCursor }` | candidate issues | linear.app/developers/pagination, linear.app/developers/filtering (labels, state `in`, `or`); `TeamFilter.key` from the schema | **run**: the three filters together select the labelled issue; paged one issue at a time, 5 pages gave 5 distinct issues |
| `issues(filter: {id: {in: [..]}})` selecting `comments(first: 50) { nodes { id body createdAt user { id } } pageInfo { hasNextPage endCursor } }` | comments of the followed and candidate issues | the schema (`IssueIDComparator.in`, `Issue.comments`, `Comment.user`) | **run**: bodies come back as written (the `docket-ref:` line and `>` quotes intact); `hasNextPage` is true at a page size of 1 |
| `issue(id: ..) { comments(first, after) { .. } }` | further comment pages | the schema (`Query.issue`, shown by id in linear.app/developers/graphql) | **run**: `$id: String!` takes the UUID and the identifier (`ENG-7`); paged one comment at a time it returned every comment once |
| `commentCreate(input: {issueId, body}) { success comment { id createdAt } }` | every comment written | the schema (`CommentCreateInput`, `CommentPayload`); mutations in general in linear.app/developers/graphql | **run**: `CommentCreateInput!`, `issueId` and `body` as written; the comment's `user.id` is the key's own user |
| HTTP 429, `errors[].extensions.code = RATELIMITED`, `Retry-After` | rate limits | linear.app/developers/rate-limiting | not run: it cannot be provoked without spending the workspace's quota; every response carries `X-RateLimit-Requests-*` and `X-RateLimit-Complexity-*` headers and none carried `Retry-After` |
| `errors` array on HTTP 200 | any failure | linear.app/developers/graphql | **corrected**: a bad query is HTTP 400 (`GRAPHQL_VALIDATION_FAILED`) and a bad key HTTP 401 (`AUTHENTICATION_ERROR`), each with the `errors` body, not HTTP 200; the client now keeps Linear's message in the error it logs (it logged only the status before) |

What the real run showed that no shape names:

- A new issue of a team whose default state is Backlog has the state type `backlog`, which the
  trigger filter (`unstarted`, `started`, requirement 8) does not select: the issue is a candidate
  once it is moved to a Todo state.
- `Issue.history` of an issue created with the label and then moved from Backlog to Todo through
  the API was empty, so the history cannot say who labelled; requirement 8's rule, the label and a
  listed user's `/start`, stands.
- The client resumes from an empty state: with the issue's entry removed from the state file, one
  poll found the task by its idempotency key (`created: false`) and the existing comments by their
  `docket-ref` markers, and wrote nothing twice (requirement 23).

The `team: {key: ..}` filter, the `id: {in}` filter and the input names of `commentCreate`, which the
guides do not show, all worked as the schema gave them. The comment order of a connection is not
documented, so the client sorts the comments it read by `createdAt`.

### docket calls

`GET /status.json`; `POST /tasks/<pod>`; `GET /tasks/<pod>/<id>`; `GET /tasks/<pod>/<id>/evidence`
(`actions` only); `GET /escalations?pod=&task=&since=`; `GET /escalations/<id>`;
`POST /escalations/<id>`; `POST /tasks/<pod>/<id>/cancel`; every call but the first with
`Authorization: Bearer <token>`.

## Examples

```toml
trigger_label = "docket"
listed_users = ["3f1c2a9e-0000-4000-8000-000000000001"]
privacy = "minimal"
state_file = "/var/lib/docket-linear/state.json"

[teams]
ENG = "app-dev"

[linear]
api_key_file = "/etc/docket-linear/linear.key"

[docket]
url = "http://127.0.0.1:7399"
token_file = "/etc/docket-linear/docket.token"
```

A waiting comment under `minimal`:

```text
docket: task task-1 is waiting for an answer (consult, 3 options).
Reply with /answer <number> to choose one; the options are listed in docket.

docket-ref: task-1/esc/esc-1
```

## Validation

### Invariants

- No import of `docket.*` in `packages/docket-linear/src`; no dependency beyond the standard
  library; no module over 400 lines.
- Nothing from an unlisted user's comment reaches a docket request.
- One issue is at most one task; one change is at most one comment.
- Under `minimal` no comment body holds the question text of an escalation.

### Tests

- `packages/docket-linear/tests/`: the pure decisions, the clients against fake servers, and the
  poll loop against a fake Linear and a fake docket carrying the bodies of
  `tests/fixtures/operator-v2/`.
- `tests/e2e/test_linear_client_over_http.py`: a real `docket start` with the fake model, the
  client, and a fake Linear: an issue becomes a task, the model's question becomes a comment, a
  listed user's `/answer` resolves it, and the last comment names the finished task.
- A real workspace, by hand, 2026-11-29 (not repeatable in CI, it needs a key): the same journey
  at `privacy = "actions"`, a second issue at `minimal` ended by `/stop`, a `/start` of a user who is
  not listed (the config listed another id) creating no task, and a restart from an empty state.

## Implementation

- `packages/docket-linear/src/docket_linear/config.py`: the file and the secrets
- `packages/docket-linear/src/docket_linear/linear.py`, `docket_api.py`: the two clients
- `packages/docket-linear/src/docket_linear/commands.py`, `render.py`: the pure decisions and texts
- `packages/docket-linear/src/docket_linear/state.py`, `poll.py`, `cli.py`: state, the poll, the entry point
