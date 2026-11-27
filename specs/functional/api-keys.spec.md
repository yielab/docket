# API Key Management Specification

**Version**: 2.3.1
**Status**: Complete
**Last Updated**: 2026-11-27

## Purpose

This specification defines centralized API key management: storing provider keys once, exactly
where Docket's model client resolves them, with no secondary copy anywhere else.

## Scope

This specification covers:

- Storing, rotating and removing a provider's credential (`docket setup provider`)
- The supported key names
- The storage backends (file and OS keyring)
- A stored secret consumed by an MCP server's environment
- Storing, listing and removing a secret under any name (`docket setup secret`)

This specification does NOT cover credential format rules beyond the warning in Operations item 1
(see input-validation.spec.md).

## Requirements

### Key store and supported names

1. Keys **MUST** be stored centrally and **MUST** support at least:
   `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_AI_API_KEY`, `OPENROUTER_API_KEY`,
   `AI_GATEWAY_API_KEY`.
2. A credential value **MUST NOT** be echoed, printed or written to the audit log.
3. Additional `UPPERCASE_WITH_UNDERSCORES` names **MAY** be stored for tools or future providers
   (declared in a provider document's `auth.credentials`); syntactically invalid names **MUST**
   fail clearly when the document is loaded.

### Operations (docket setup provider)

Credentials belong to a provider; there is no separate key command.

1. `provider add <name> [url] [--credential KEY]` **MUST** store the provider's credential (the
   first name its catalog document declares under `auth.credentials`) from the flag, else from the
   process environment variable of that name, else from a hidden prompt on a terminal. Off a
   terminal with none of the three it **MUST** exit 1 naming `--credential` and write nothing.
   The value is stored only after the `/models` probe got an HTTP answer; a transport failure
   exits 1 and stores nothing.
   A value from the flag or the environment replaces a name already stored (audited as
   `keys.rotate`); a new name is audited as `keys.add`. When the name is already stored and neither
   the flag nor the environment gives a value, `add` keeps the stored value and does not prompt.
   A value that does not start with the document's `credentialPrefix` (no minimum length)
   **MUST** warn, not refuse.
2. `provider rotate <name> [--credential KEY]` **MUST** replace the stored value and refuse (exit
   1) when no credential is stored for that provider.
3. `provider remove <name> [--yes]` **MUST** confirm on a terminal and, off one, exit 1 naming
   `--yes`; a confirmation the operator declines exits 0. It removes the provider's global
   document (when it has one) and each of its stored credentials that no other catalog document
   declares. A built-in provider with no global document and nothing stored exits 1.
4. The first-run flow (`docket setup`) **MUST** store a provider's credential only through these
   functions.

### Propagation

1. Keys **MUST NOT** be propagated to any per-agent file. There is no per-agent `.env` (or
   equivalent) sync path — nothing on the live turn path ever read one.
2. Docket's model endpoint resolver **MUST** read the selected provider credential directly from
   this store when neither `DOCKET_LLM_API_KEY` nor the credential's environment variable supplies
   a value; users **MUST NOT** need to export the key after `docket setup provider add`.
3. Credential presence **MUST NOT** be reported as provider readiness when the selected model has
   no callable endpoint. A built-in hosted provider's base URL comes from its shipped
   `kind: provider` document, so a stored Anthropic/OpenAI/Google key is sufficient readiness on
   its own — no separate endpoint registration is required.

### A stored secret consumed by an MCP server

1. A stored secret **MAY** be consumed by an MCP server: its `env` value `secret:<name>` is resolved
   through `secret_value(<name>)` when a turn loads the server (`mcp-client.spec.md` Requirements
   47-49). The reference, never the value, is what `mcp-servers.json`, a pod-scoped file and a
   `kind: mcp-server` document hold.
2. The resolved value **MUST** reach only the server's process environment. It is a stored secret,
   so trace, audit and export redact it like a provider credential (Requirement 2 above); a name
   with no stored value makes that server unavailable for the turn and **MUST NOT** print a value.

### A secret stored under any name (docket setup secret)

A `secret:<name>` reference resolves only a name something stored, so a name no provider declares
(a service token, an MCP server's key) has its own command.

1. `secret set <name> [--stdin]` **MUST** read the value from `--stdin` (the whole of standard input,
   surrounding whitespace removed) or, on a terminal, from a hidden prompt. Off a terminal without
   `--stdin` it **MUST** exit 1 naming `--stdin` and write nothing. An empty value exits 1 and
   writes nothing.
2. The value **MUST NOT** be accepted as an argument: a second positional argument exits 2, writes
   nothing and does not repeat that argument anywhere. A `<name>` outside `[A-Za-z0-9_.-]+` exits 1,
   writes nothing and is not repeated either, because a pasted value is not a name.
3. The value is stored by the one writer, `governance.secrets.store_secret`, on the backend
   Backends below name, and is audited by name only: `keys.add` for a new name, `keys.rotate` for a
   name already stored. Neither stdout, stderr nor the audit log **MUST** hold the value.
4. `secret list [--json]` **MUST** print each stored name with its added (and, when set, rotated)
   time and **MUST NOT** print a value; with nothing stored it exits 0 and says so. `--json` prints
   one array of `{name, added_at, rotated_at}`.
5. `secret remove <name>` **MUST** delete the stored value (and clear the keyring entry under the
   keyring backend), drop its bookkeeping and audit `keys.remove`; a name not stored exits 1.
   There is no confirmation prompt, and the command does not check whether a document still
   references the name.
6. Rotating on a schedule, expiring and scoping a secret per pod are not part of this command.

### Backends

1. The default backend (`DOCKET_SECRETS_BACKEND` unset, or set to `file`) stores every value in
   `secrets.json`, at mode `0600`, and **MUST NOT** keep a copy of an earlier version beside it
   (no `secrets.json.bak`, no `secrets.json.corrupt`): after a `remove` or a `rotate`, the old
   value is on no file under the home.
2. `DOCKET_SECRETS_BACKEND=keyring` **MUST** store the value itself in the OS keyring
   (`secret-tool store`); `secrets.json` then holds only a name index (an empty placeholder),
   never the secret. Storing **MUST** fail (exit 1, naming `secret-tool` and
   `DOCKET_SECRETS_BACKEND`) rather than silently fall back to plaintext storage when
   `secret-tool` is not on `PATH` or `secret-tool store` fails. Removing **MUST**
   also clear the keyring entry (best-effort — a missing entry is not an error).
3. Resolving a keyring-backed credential **MUST** use the same lookup the runtime uses
   (`secret-tool lookup`), never the raw index value.

## Interface Contracts

### CLI Command Signatures

```bash
docket setup provider add <name> [url] [--credential KEY]   # Store, probe, register, apply preset
docket setup provider rotate <name> [--credential KEY]      # Replace the stored value
docket setup provider remove <name> [--yes]                 # Remove the provider and its credential
docket setup secret set <name> [--stdin]                    # Store a secret under any name (value never an argument)
docket setup secret list [--json]                           # Names and dates, never values
docket setup secret remove <name>                           # Delete a stored secret
```

### Return Codes

- `0`: Success, and a `provider remove` the operator declines at the confirmation prompt
- `1`: Any error (missing credential or confirmation, unreachable endpoint, unknown provider —
  CLI-wide convention, see ../api/cli-interface.spec.md)
- `2`: `secret set` given its value as an argument

## Examples

### Adding a provider with its credential

```bash
$ docket setup provider add anthropic
Enter value for ANTHROPIC_API_KEY (hidden):
✓ Provider anthropic · https://api.anthropic.com/v1
✓ lead -> anthropic/claude-haiku-5-5, implementer -> anthropic/claude-sonnet-5-5
→ Next: docket setup
```

## Validation

### Pre-conditions

- For `rotate`, a credential **MUST** already be stored; `remove` requires a known provider.

### Post-conditions

- After `provider add`, the credential **MUST** be stored, immediately resolvable by the selected model provider,
  and copied nowhere else (see Backends above for where "stored" means under `keyring`).
- After `provider remove`, each credential the removed document declares **MUST NOT** remain in the
  central store, unless another catalog document also declares it.

### Invariants

- A credential value **MUST** never be printed.
- The central store **MUST** be the durable source of truth for provider keys. When a credential
  is resolved at run time, a process environment variable **MAY** override it for that process
  without mutating the store.

## Implementation

- `src/docket/kernel/home.py`: the `Home` members `root`, `keyring_service`
- `src/docket/kernel/home.py`: `Home.secrets_file` (`secrets.json`), `Home.secrets_meta_file` (`secrets.meta.json`)
- `src/docket/governance/secrets.py`: `secret_value`, `secret_values`, `store_backend`, `touch_meta`
- `src/docket/interfaces/cli/commands/setup_model.py`: `provider add`, `provider rotate`, `provider remove` and the credential writes they share
- `src/docket/models/catalog.py`: `resolve_credential`, `model_readiness`, `ProviderSpec` (`credentialPrefix`, `auth.credentials`) and its name validator
- `src/docket/platform/process.py`: `secrets_backend_requested` (`DOCKET_SECRETS_BACKEND`, read live), `secret_tool_available`, `secret_tool_store`, `secret_tool_lookup`, `secret_tool_clear`
- `src/docket/templates/providers/`: the built-in `kind: provider` documents
