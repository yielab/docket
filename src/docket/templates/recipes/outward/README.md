# outward

## What it is for

A cap on how much a `respond` pod sends. A `respond` pod acts outside the machine (it sends a
message, submits a form, posts, books, pays), and its Actor is the one role that holds a `send`
tool. This pack limits the pod to ten sends a day. How a pod is given a send tool, what it sends
through, and how a person approves a send are in the guide
`docs/AGENT-TEAMS.md`, section "A pod reaches a service".

## What it decides

One policy, and no pipeline, role or member (the blueprint has them):

- `policies/send-quota.yaml` caps the pod at ten sends a day. The count rises when a `send` runs,
  never when one is asked about or refused. Past the limit the call is refused with the count and
  the window and audited as `tool.send` with `decision=deny`, and `docket status` shows
  `send 3/10 today`. Change `count` or `per: hour | day`, or delete the file for no cap. To cap one
  declared service instead, write `service: <name>` in place of `kind: send`.

## What it does not decide

- **Whether a `send` asks.** A `send` tool always asks a person before it runs, whatever its name
  and whatever a policy says, unless a person approved that exact call in advance. This pack adds
  no ask.
- **What the pod sends through.** It ships no sender, no MCP server and no service: the Actor has no
  send tool until your role overlay names one.
- **A send tool that is not declared as `send`.** docket does not read what a server's tool does;
  its `--kind` is your assertion, not a check.

## How to use it

The recipe is for a pod without a repository, because the draft lives in the working directory:

```bash
docket init my-pod --blueprint respond
docket pod update outward
```

`docket pod update` checks the policy before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing.

To undo:

```bash
rm ~/.docket/config/pods/<project>/policies/send-quota.yaml
```
