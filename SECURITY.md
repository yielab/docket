# Security Policy

## Supported Versions

docket is a personal R&D project under active development. Only `main` is supported: a fix is
made on `develop` and reaches `main` with the next release, which moves `main` by a fast-forward.
There are no long-term support branches.

| Version | Supported |
| ------- | --------- |
| `main`  | ✅        |
| older tags | ❌     |

## Reporting a Vulnerability

If you find a security issue in docket itself (for example, command injection, unsafe handling
of API keys, or path traversal in workspace handling), please report it privately rather than
opening a public issue.

- **Preferred:** open a [private security advisory](https://github.com/yielab/docket/security/advisories/new) on this repository.
- **Alternative:** email the maintainer at `info@yielab.com` with the subject `Security report for docket`.

Please include:

- A description of the issue and its impact
- Steps to reproduce (a minimal command sequence is ideal)
- The docket commit/version, your OS, and your Python version (`python3 --version`)

**Disclosure timeline.** You can expect an initial acknowledgement within a few days. I aim to
ship a fix or a documented mitigation within **90 days** of a valid report; the advisory is then
published with credit to the reporter (unless you prefer to remain anonymous). If a report is
being actively exploited, please say so and I will prioritize it.

## Threat model: what runs with what privileges

**docket runs the agent turn itself** (`agent/loop.py`) — it is not a thin wrapper around
an external daemon. The thing that holds privilege is docket's own tool dispatcher
(`agent/tools/registry.py`'s `dispatch_tool`, the single chokepoint every tool call passes through) and
the handlers it calls into (`agent/tools/builtins/toolbox.py`'s `bash`/`write`/`edit`/`read`/`glob`/
`grep`, `platform/fetch.py`'s domain-allowlisted `fetch`, plus any MCP server an operator
has added). docket:

- writes only under its home (`~/.docket`, or `DOCKET_HOME`): authored configuration in
  `config/`, and in `state/` the fleet registry, each member's `.docket-meta.json`, sessions,
  traces, approvals and the audit log; every path is named in `src/docket/kernel/home.py`;
- runs as your user; it does **not** require or request root for normal operation;
- enforces `700` on workspace dirs and `600` on files, and keeps secrets out of `argv`
  (values flow via stdin/env/inside-Python, never as process arguments — no `/proc` leakage).

**The approval-gate model.** Agent-level safety constraints are *instruction-based* (written
into each agent's `SOUL.md` prompt) — guidance, not enforcement, on their own. On top of that,
docket **always enforces its tool-approval gate** — there is no switch that turns it off: a
curated allowlist plus an approval step for dangerous operations not on it (e.g. `rm`, `dd`,
`docker`). A call gated `ask` never runs until a person grants it. It is recorded in docket's own
approval store (`governance/approval.py`) and, by the pod's `approvalMode`, either waits (an
interactive run; denied after 120 seconds with no answer), parks the task as `waiting_approval`
(the service and non-interactive runs; denied when the pod's `approvalExpiryHours`, 24 by default,
pass) or is refused at once (`refuse`). Approvals are answered with `docket task answer
<escalation-id> --option approve_once|approve_task|deny` from any shell, `docket start`'s
`POST /escalations/<id>` for CI and automation, the MCP `resolve` tool (a client like Claude Code
or Codex through `docket start --mcp`), or Telegram (`docket setup notify enable telegram`, then
`docket start --telegram`). Every grant, denial and expiry is audit-logged with the channel that
answered (for example `channel="cli"`, `"http"`, `"mcp"`, `"telegram"` or `"timeout"`). The
classifier behind this
(`governance/security.py`'s `classify_command`) is **argument-aware**: it reads the whole command
line, including every segment behind a `;`, `&&`, `||`, or pipe, so `git status` is allowed
while `git push origin production` asks — `git`/`npm` stay on the curated allowlist for
usability, but that no longer means their dangerous invocations are unexamined.

Workspace isolation is a separate layer. **`docket init` turns it on where the machine has a
backend** and nobody has chosen yet; with no backend it stays off and init says so. `docket setup
sandbox on|off` records a choice, and `docket setup sandbox status` shows the state. When on, it runs
everything the project runs (the agent's `bash`, verify commands, `run:` steps and stdio MCP
servers) in one jail: Landlock plus seccomp on Linux (kernel 5.13 or newer, no package needed),
Seatbelt on macOS, or Docker when chosen with `docket setup sandbox backend docker`. Turning it on
is refused when no backend is usable. Once on, it **fails closed**: with no usable backend when a
turn starts, the turn is refused before any model call or tool execution and the refusal is
audit-logged (`isolation.refused`), rather than silently running unsandboxed. Every change of the
setting is audited. Inside the jail the network is `none` unless the operator opens it
(`docket setup sandbox network open`).

**Unattended runs (the `lights-out` profile).** `docket setup profile lights-out` (or one pod's
`profile` setting) makes every dispatch refuse a task before its first hop unless isolation is on
with a usable backend, the jail's network is a recorded `none`, every Implementer step has an
external verification gate, and no variable docket injects for the pod is named in the secret
store. A refusal names each fix and is audited (`profile.refused`); nothing degrades silently.
An external gate runs an operator-named command in the same jail and reads only its exit status
and an optional reasons file, screened as untrusted; docket never names a verifier and never
decides a merge.

There is no command or flag that turns the tool-call gate off, and no approval-routing posture
flag. See [`specs/functional/security-gates.spec.md`](specs/functional/security-gates.spec.md)
(the gate is always on; isolation is on where `docket init` found a backend or the operator
turned it on).

## `docket start --mcp`: the control plane over MCP

`docket start --mcp` exposes docket's control plane — pods, task queue,
dispatch, the run registry, HITL approvals, and recorded usage — as MCP (Model Context Protocol)
tools over stdio, so a client like Claude Code or Codex can drive docket the same way a human
would from a shell. It changes docket's *surface*, not its *model*: every tool call goes through
the exact same audit log, approval gate, and dispatch pipeline a CLI invocation does — there is no
MCP-specific bypass, and every call (including read-only ones) is audit-logged. Trust boundary:
whoever can spawn the `docket start --mcp` process can do anything the CLI can do — the same
boundary the CLI itself already has, since the server only speaks stdio (no network listener, no
bearer token, unlike `docket start`'s HTTP API). See
[`specs/api/mcp-server.spec.md`](specs/api/mcp-server.spec.md).

**This is a server, and separately also a client.** `docket start --mcp` never executes another
MCP server's tools inside an agent turn — that direction is a different feature, `docket setup mcp
add/list/remove` (`agent/tools/mcp_tools.py`, `agent/tools/mcp_client.py`), which adapts a configured
external server's tools into ordinary registry entries so they are gated exactly like a built-in,
namespaced `mcp__<server>__<tool>` so a remote server cannot shadow `bash`. A remote tool's
name/description is screened through the `pre_input` policy hook before it is ever registered,
since it is untrusted input arriving as tool metadata rather than task text, and every result a
remote tool returns is screened the same way before the model sees it (a block refuses it, a redact
strips secrets, each hit is audited). See
[`specs/functional/mcp-client.spec.md`](specs/functional/mcp-client.spec.md). These tools reach a
live turn; a read-only role is offered them only from a server declared `--kind read`, and each
stdio server is started again for every turn.

## Where you run docket matters: homelab vs. public VPS

> **Homelab / trusted single-user machine — relatively safe.** You are the only operator, the
> blast radius is your own box, and instruction-level constraints plus human review are usually
> proportionate. Budget caps and session isolation are the features doing the most work here.
>
> **Public VPS / shared / internet-exposed host — treat as dangerous.** An autonomous agent
> with exec access on an exposed host is a serious liability. The tool-call gate is always on, but also
> **make sure workspace isolation is on** (`docket setup sandbox status`; `docket setup sandbox on`
> if it is not; it fails closed once on), keep the jail's network `none`, use the `keyring` secret backend, and never
> run with broad ambient credentials. For runs nobody watches, record the `lights-out` profile,
> which refuses to start without those. Instruction-level constraints alone are *not* sufficient
> here — and remember that with isolation off, egress is open: `bash` can reach the network
> through interpreters and package managers on the curated allowlist even with the gate on.

## Secret storage

API keys are stored via a pluggable backend (`DOCKET_SECRETS_BACKEND`):

- `file` (default) — a `0600`-permissioned JSON file at rest;
- `keyring` — the OS keyring (libsecret), with no plaintext key values at rest (docket keeps only
  a names-only index). Prefer this on any shared or exposed host.

## What docket does NOT protect against

docket is honest about its limits. It does **not**:

- **lock down network egress by default.** `fetch` is domain-allowlisted and refuses everything
  by default until you opt a domain in (`FETCH_ALLOWED_DOMAINS`, or a pod's `fetchDomains`) — but
  with isolation off (a machine with no backend, or after `docket setup sandbox off`), `bash` can
  still reach the network through interpreters and package managers on the
  curated allowlist (`SAFE_BINS` in `governance/security.py`, e.g. `python3`, `pip`, `npm`, `git`).
  With isolation on, the jail's network is `none` unless opened (`docket setup sandbox network`,
  or a pod's `network` setting), so `bash`, verify commands, `run:` steps and stdio MCP servers
  lose it and `fetch`, which runs in docket's own process, is the only, inspectable path.
- sandbox or contain the model endpoint itself, or a remote MCP server's own process — if a
  model or an MCP server is compromised, docket's gates constrain what it can ask docket's
  tools to do, but do not contain the endpoint/server itself;
- stop a dangerous call a human approves — a granted `ask` verdict runs; nothing turns the gate
  off;
- audit or vet the code your agents write or the third-party MCP servers they invoke — a
  gated MCP tool call still runs whatever that server implements;
- encrypt data at rest beyond the `0600`/keyring options above, or protect against an attacker
  who already has your user account or root;
- stop a token budget exactly at its cap — the budget counts measured tokens and is checked before
  each hop and between a turn's model requests, so the request in flight when the cap is reached
  can overshoot it;
- enforce anything on a process started **outside** docket's own turn loop — gating covers
  every tool call docket itself dispatches, which is not the same as being a system-wide
  enforcement daemon.

Run docket and its agents only in environments you trust, enable workspace isolation on anything
exposed, and review agent output before acting on it.

See [docs/SECURITY-SIMPLE.md](docs/SECURITY-SIMPLE.md) for the full security model.
