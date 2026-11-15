# outward

## What it is for

The policy half of a `respond` pod: a person approves every `send` before it runs, and the pod's
sends are capped. A `respond` pod acts outside the machine: it sends a message, submits a form,
posts, books, pays, or asks another agent to. Its pipeline (`docket init --blueprint respond`) is
the Lead's intake, a Researcher who gathers, a Writer who drafts into the working directory, a
Reviewer who vets (`APPROVE` or `REQUEST-CHANGES`, one rework back to the Writer), and only then the
Actor, the one role that holds a `send` tool. The roles that read cannot send, and the role that
sends cannot read the web, so what leaves was decided before the Actor ran.

## What it adds

Two policies, and no pipeline, role or member: the blueprint has them.

- `policies/ask-before-send.yaml` asks before the Actor's send tool, with the message the person
  reads. It names `mcp__outbox__send`; change the name to match your tool.
- `policies/send-quota.yaml` caps the pod at ten sends a day. The count rises when a `send` runs,
  never when one is asked about or refused. Past the limit the call is refused with the count and
  the window and audited as `tool.send` with `decision=deny`, and `docket status` shows
  `send 3/10 today`. Change `count` or `per: hour | day`, or delete the file for no cap. To cap one
  declared service instead, write `service: <name>` in place of `kind: send`.

How the separation holds, with or without this recipe:

- A `send` tool (a tool of an MCP server declared `--kind send`, or a write operation of a declared
  service) reaches a role only when the role's own `tools` list names it. The Researcher, Writer
  and Reviewer name none. The starter Actor holds `read` and `glob` only; your role overlay adds its
  send tool and nothing that reads the web.
- `docket pod update` and `docket pod validate` refuse a role whose `tools` name a `send` tool and
  that still holds `fetch` or a tool of a `read` server. A step's `tools` can satisfy the rule when
  every step that runs the role declares them.
- docket asks a person before any `send` tool runs, whatever its name: the kind decides, so a new
  tool of the sender is covered without a policy. The approval shows the whole call with
  credentials removed: `docket task show <escalation>` prints it under "What leaves" and
  `GET /escalations/<id>` returns it as `call`; the inbox, notifications and Telegram keep the
  redacted text. The call is deleted when the approval is settled.
  `docket task answer <escalation> --option approve_once` lets that one call through.

## How to use it

The recipe is for a pod without a repository, because the draft lives in the working directory:

```bash
docket init my-pod --blueprint respond
docket pod update outward
```

### Give the Actor its send tool

Copy this recipe's directory, add `roles/actor.yaml` and `roles/actor.md` to the copy, and apply
the copy with `docket pod update <directory>`:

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
Actor's whole `SOUL.md`, so start it with who the agent is, as the shipped identity does
(`You are the **${role}** of the **${project}** pod.`). `docket pod update`
checks the roster, the read/send rule and the policies before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

### Declare what it sends through

The recipe ships no MCP server and no service; declare yours first. A server that both reads and
acts is declared twice, once for each kind.

1. A mailbox and its sender:

   ```bash
   docket setup mcp add inbox --kind read -- <mail-reader-mcp-server-command>
   docket setup mcp add outbox --kind send --tools send -- <mail-sender-mcp-server-command>
   ```

2. A page reader and a browser that clicks. A browser keeps a page between calls, so it wants one
   session per hop. As `kind: mcp-server` documents (`access` carries the kind, because `kind:` is
   the envelope):

   ```yaml
   # mcp-servers/pages.yaml
   kind: mcp-server
   name: pages
   command: <page-reader-mcp-server-command>
   access: read

   # mcp-servers/outbox.yaml
   kind: mcp-server
   name: outbox
   command: <browser-mcp-server-command>
   access: send
   lifetime: hop
   ```

   Put them under `mcp-servers/` in your copy of this recipe and `docket pod update` installs them
   for the pod. The same sender from the command line:
   `docket setup mcp add outbox --kind send --lifetime hop -- <browser-mcp-server-command>`.

3. An agent reached through an MCP server. Declare it `read` when it only informs (a research agent
   the Researcher may ask) and `send` when it acts (it books, orders or posts for you):

   ```bash
   docket setup mcp add advisor --kind read -- <agent-mcp-server-command>
   docket setup mcp add outbox --kind send -- <same-agent-mcp-server-command>
   ```

4. An external API through an MCP server, either an OpenAPI-to-MCP bridge pointed at the API's
   spec or a small wrapper you write (`fetch` is a GET without headers). Declare it twice, its GET
   operations as `read` and its writes as `send`, split with `--tools`, and give both the token as
   a `--secret`:

   ```bash
   docket setup mcp add crm-read --kind read --secret API_TOKEN=crm \
     --tools list_contacts,get_contact -- <openapi-mcp-bridge-command> --spec <api-spec>
   docket setup mcp add crm-write --kind send --secret API_TOKEN=crm \
     --tools create_contact,update_contact -- <openapi-mcp-bridge-command> --spec <api-spec>
   ```

   `--secret API_TOKEN=crm` writes `API_TOKEN: secret:crm` into the server's `env`, never the
   token. Each turn takes the value from docket's secret store (`secrets.json` in the home, or the
   keyring) and hands it to the server's process only; the trace has it scrubbed like any other
   stored secret. A name with nothing stored makes that server unavailable for the turn, with the
   variable named, while the pod's other servers still load. A `kind: mcp-server` document carries
   the same reference under `env:`. A literal token under `--env` still works, and `docket setup`
   warns about it. Token refresh and OAuth are the wrapping server's job.

5. An HTTP API declared as a service, with no program in between. A `kind: service` document names
   the address, the header that carries the token and each operation with its method; docket turns
   every operation into a tool `svc__<service>__<operation>`. A `GET` is `read`, so the Researcher
   is offered it with no further step; a `POST`, `PUT`, `PATCH` or `DELETE` is `send`, so only a
   role whose own `tools` list names it is offered it, and every call waits for a person. The token
   is stored once and referenced, never written into the document:

   ```yaml
   # crm.yaml
   kind: service
   name: crm
   baseUrl: https://api.example.com/v1
   hosts: []              # extra hosts a call may reach; a loopback or private address must be listed
   auth: {header: Authorization, value: "Bearer ${secret:crm}"}
   operations:
     - {name: get_contact, method: GET, path: "/contacts/{id}", params: [{name: id, in: path, type: integer}]}
     - name: create_contact
       method: POST
       path: /contacts
       body: {type: object, properties: {email: {type: string}}, required: [email]}
   ```

   ```bash
   printf '%s' "$CRM_TOKEN" | docket setup secret set crm --stdin
   docket setup service add crm.yaml
   ```

   Then name the operation in the Actor's role overlay: `tools: [read, glob,
   svc__crm__create_contact]`, or `svc__crm` for every operation. The Researcher needs no change
   for the `get_contact` read. Every call carries `X-Docket-Task`, the id of the task it serves;
   add `idempotencyHeader: Idempotency-Key` to the document for a key on each write. A `DELETE` is
   offered `approve_once` or `deny` only. An OpenAPI file builds the document for you:
   `docket setup service add crm --from-openapi crm.yaml --auth-header Authorization --secret crm`.

To undo:

```bash
rm ~/.docket/config/pods/<project>/policies/ask-before-send.yaml
rm ~/.docket/config/pods/<project>/policies/send-quota.yaml
```

## What it does not do

- It does not stop a `send` tool from asking: a `send` always asks, whatever a policy says, unless
  a person approved that exact call in advance.
- docket does not read what a server's tool does: `--kind` is your assertion, not a check.
- It ships no sender: the Actor has no send tool until your overlay names one.
