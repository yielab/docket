# docket-linear

A Linear client for docket. It polls Linear, hands the issues you choose to a docket pod, writes
the pod's progress and questions back as comments, and lets a person you list answer a question or
stop a task from the issue. It speaks to docket only over its HTTP API (API 6) and imports nothing
from `docket`. It needs only the Python standard library.

**Status: run once against a real workspace** (2026-11-29, a personal key, a real `docket start` and
a hosted model). An issue became a task, the model's question became a comment, a listed user's
`/answer` resolved it, and the last comment named the finished task; a `/stop` ended another task, a
`/start` of a user who was not listed created nothing, and a restart from an empty state wrote
nothing twice. Every GraphQL shape was sent to Linear: all worked as written except the error
reply (Linear answers a bad query with HTTP 400 and a bad key with 401, and the client now keeps
Linear's message); only the rate-limit reply could not be provoked. One workspace, one team, one
person: nothing is claimed about a team with several people or a long-running poll. The contract
and the list of Linear operations, each marked with what the real run showed, are in
`specs/functional/linear-client.spec.md`.

## What it does

- **Issue to task.** An issue of a configured team that carries the trigger label, is `unstarted`
  or `started`, and has a `/start` comment from a listed user becomes one task in the team's pod.
  A new issue lands in the team's default state, often Backlog, which does not count: move it to a
  Todo state first. The title is the objective; the lines under a `## Done when` heading are the task's done-when.
  Nothing else in the issue is read as an instruction.
- **Progress to comments.** One comment each for: started, a question (with its numbered options
  at the `actions` level), blocked, and the end (done with the branch, failed with the failure
  kind, or stopped). Never twice, even across a restart.
- **Comments to commands.** From a listed user, a comment that is exactly `/start`, `/stop`, or
  `/answer <n> [note]` (n is the option's number). Any other comment, and every comment from
  anyone else, is ignored and never reaches docket.

An approval's comment says that the call being approved is not shown in Linear and is to be read
in docket first (`docket inbox --peek`). An approval of an outward action (one that acts outside
the machine) cannot be answered from Linear at all: its comment offers only `/stop`, and an
`/answer` on it is ignored.

It never changes an issue's state, labels or assignee, never merges, and configures no pod.

## Why `/start` as well as the label

Linear's documentation shows no dependable way to learn who added a label, so the client does not
guess. The label selects the issue; the listed user's `/start` is the authorization. Edits to the
description by someone not listed, before the `/start` is read, are a residual risk: read the issue
before you start it.

## Set up

1. Create a personal API key in Linear (Settings, Security and access). Put it in an environment
   variable, or in a file that only you can read (`chmod 600`).
2. Find your Linear user id (the key's own user) with:

   ```sh
   curl -s -X POST https://api.linear.app/graphql \
     -H "Authorization: $LINEAR_API_KEY" -H "Content-Type: application/json" \
     --data '{"query": "{ viewer { id } }"}'
   ```

   Listed users are ids, not emails: an email can be edited, an id cannot.
3. Write a config file:

   ```toml
   trigger_label = "docket"
   listed_users = ["<linear user id>"]
   privacy = "minimal"            # or "actions"
   poll_seconds = 30
   state_file = "state.json"      # relative to this file

   [teams]
   ENG = "app-dev"                # Linear team key = docket pod

   [linear]
   api_key_env = "LINEAR_API_KEY" # or api_key_file = "/path/to/key"

   [docket]
   url = "http://127.0.0.1:7399"
   token_file = "/path/to/docket.token"   # or token_env
   ```

   The two secrets are never read from the config file itself; a key named `api_key` or `token`
   there is refused.
4. Run it where it can reach docket:

   ```sh
   python -m docket_linear --config linear.toml
   ```

   `--once` polls once and exits (0 when no issue had an error).

## Privacy

`minimal` (the default) writes states and ids only: the task id, status, escalation id and kind,
the number of options, the branch name, the failure kind. `actions` adds, for a question, its text
and the numbered options, and in the last comment the hops' roles with their verdicts and the diff
counts. No code, diff, prompt, command line, file content or reason text is ever written, at either
level. The comments appear under the name of the key's owner.

## Safety and restarts

- A Linear error or rate limit ends a poll before anything is written; a docket error leaves that
  issue as it was and the next poll retries it. One bad issue does not stop the others.
- One issue is at most one task (an idempotency key derived from the issue id) and one change is
  at most one comment (a `docket-ref:` marker on the last line, checked against the client's own
  comments). The state file holds the issue-to-task map and the cursors, with mode 0600, and no
  secret. A state file that cannot be read stops the client rather than being replaced.
- The client's network credential never follows a redirect.

## Limits

Polling only: no webhooks, no Linear agent sessions, no OAuth app. A question that asks for free
text and offers nothing but `decline` cannot be answered from Linear. Comment pages are read up to
20 pages per poll.

## Tests

```sh
uv run pytest packages/docket-linear/tests -q
uv run pytest tests/e2e/test_linear_client_over_http.py
```
