# Model Policy Specification

**Version**: 7.9.0
**Status**: Complete. A pipeline step's `model:` sits above the role policy for one hop and is
never persisted (see "Where a member's model comes from" requirement 3).
**Last Updated**: 2026-12-09

## Purpose

This specification defines the **role→model policy** that decides which model every kind of
agent runs on, and how policy changes propagate to the fleet. A model comes from exactly three
layers: the role policy, a pod's own role overlay, and a pipeline step's `model:`. The tier names
`economy`, `standard` and `premium` are rank-anchor names only; they are never accepted as a model
or a role value.

## Scope

This specification covers:

- The agent roles the policy knows about and their built-in model classes
- The user registry overlay (`~/.docket/docket-models.json`), including the overridable
  rank-anchor table (`rankAnchors`)
- Where an agent's model comes from (the role policy, a pod role overlay, a step's `model:`)
- Viewing/changing the policy (`docket setup model`)
- Automatic re-resolution of every agent on policy changes
- The built-in provider presets (`docket setup model preset`), including the free/local path
- The provider catalog: `kind: provider` documents, the built-in and global scopes, and
  `~/.docket/docket-providers.json`
- Endpoint and credential resolution, including the hosted OpenAI-compatible gateways
- The model profile: how a catalog row declares sampling, the tool surface, tool descriptions,
  tool choice and window-derived budgets, and the two built-in profiles
- Rank-anchor names versus the model and role values a command accepts
- That the catalog holds no rate: a provider document and a model row carry none, and no
  command shows one (ADR 0038 decision 5)

This specification does NOT cover token usage or budget caps (see cost-tracking.spec.md),
nor the declarative role-archetype registry itself (`name`/`scope`/`gateContract`/…) — see
role-archetypes.spec.md. This spec covers only the one integration point between the two: how a
role with no named row in this policy's table resolves via its archetype's `modelClass` instead
(see "Roles and built-in policy", requirement 5).

Provider endpoints are Docket-owned first-party configuration: `docket setup provider add` writes
the global catalog (`~/.docket/docket-providers.json`), and endpoint resolution reads that catalog
directly — see "Provider catalog" below.

## Requirements

### Roles and built-in policy

1. The policy **MUST** know exactly nine roles, the archetype names: the three built-ins `lead`,
   `implementer`, `reviewer` and the six starter archetypes `researcher`, `analyst`,
   `writer`, `operator`, `monitor`, `actor`. One vocabulary names a pod member, its archetype and
   its model row; there is no separate policy name. There is no `task` role.
2. Each role **MUST** belong to one of two built-in classes, chosen for token efficiency:
   - **cheap** (high-volume, low reasoning density): `lead`, `monitor`,
     `analyst`, `writer` → the economy rank anchor (default `anthropic/claude-haiku-5-5`)
   - **strong** (reasoning-dense): `implementer`, `reviewer`, `operator`, `researcher`, `actor` → the
     standard rank anchor (default `anthropic/claude-sonnet-5-5`)

   This table (`ROLE_CLASS`) is built from the `modelClass` of the nine archetypes, so
   `docket pod roles` and the policy report one class per role.
3. Stronger models (opus-class) **MUST NOT** be a standing role default; they are reachable
   only through an explicit `docket setup model set <role> <provider/model>` override.
4. Each role **MUST** carry a short human-readable WHY string shown by `docket setup model`: the
   archetype's own `description`.
5. Resolving a role not in this table **MUST NOT** collapse to the compiled-in `DEFAULT_MODEL`:
   if the role is a registered archetype (a role a recipe applied into a pod's overlay) whose `modelClass` this table has no named row for, it **MUST** resolve via that
   `modelClass` against the live rank anchors instead (`economy` for `cheap`, `standard` for
   `strong`) — see role-archetypes.spec.md. The archetype **MUST** be looked up in the registry of
   the pod the member belongs to (the pod's applied role files layered over the built-ins and the
   starter library), never the built-in registry alone, so a role a recipe applied into one pod
   resolves through its own `modelClass`
   (`resolve_role_model(role, role_models, project=<pod>)`). Only a role that is neither a named
   entry here nor a registered archetype in that registry **MUST** fall back to the registry's own
   `default` model (the one default of record; equal to `DEFAULT_MODEL` on a fresh install) —
   never to the compiled-in literal while an operator has set another default. No error, either
   way. A pod overlay that redefines one of the nine named roles does not change its model: the
   named row wins.
6. A project agent that is not a pod member **MUST** follow the `implementer` row.

### User registry overlay

1. `~/.docket/docket-models.json` **MAY** contain a `roles` map (`role → provider/model`);
   well-formed entries **MUST** override the built-in role defaults. The key may name any role a
   registry defines: a built-in, a starter, an operator role or a role in any pod's overlay (a
   custom role pins its model this way, and the pin wins over its `modelClass`). `load_registry`
   keeps every well-formed entry and never checks the name; a name no registry defines is inert
   (no member resolves it) and `find_registry_problems` reports it as an unknown role.
2. Any key other than `default`, `roles` and `rankAnchors` **MUST** be ignored (a retired
   `profiles` map included).
3. A corrupt registry **MUST** keep built-in defaults (no crash) and **MUST NOT** warn —
   `load_registry` falls back silently on any read/parse error.
4. The registry **MAY** contain a `rankAnchors` map (`{"economy"|"standard"|"premium":
   "provider/model"}`) that overrides the rank-anchor table (see "Rank anchors and tier names"
   below) *before* role defaults are derived from it. This is how a fleet on a non-Anthropic
   preset stops showing Claude ids in the anchor value `docket setup model` displays. Unknown
   anchor names or malformed model ids **MUST** be ignored (same tolerance as `roles`/`default`).
   A model id is well-formed when it matches `^[a-z0-9_-]+/[A-Za-z0-9._:/-]+$`.
5. Requirements 1, 3, and 4 above describe `load_registry` itself, which **MUST** keep
   resolving silently and without warning — a malformed entry must never crash a live fleet
   or a routine model resolution. Read-only and separate from that path, `docket setup`
   **MUST** run `find_registry_problems` and report every entry `load_registry` ignored — an
   unknown `rankAnchors`/`roles` name, a value failing the model id pattern, a non-object
   `rankAnchors`/`roles`, or an unreadable/malformed registry file — naming the file and a dotted
   key locator (`rankAnchors.<anchor>`, `roles.<role>`, or `default`) plus the reason. It never
   edits the registry.

### Where a member's model comes from

1. A member's model **MUST** be its role's model: the role policy, or the pod's own role overlay
   when the pod defines that role (`docket pod show` reports the source as `policy` or
   `pod overlay`). There is no per-agent pin; nothing reads a `modelSource` key from
   `.docket-meta.json`.
2. A model **MUST** only be set per member by provisioning (the role's resolved model).
3. A pipeline step's own `model` (`pipeline-format.spec.md`'s "Steps" Requirement 10) **MUST**
   sit above the policy and the pod's role overlay, for that one hop only, and **MUST NOT**
   change `model` in `.docket-meta.json` — the member keeps following its role's model,
   entirely unaffected once the hop ends. `resolve_step_model(value)` **MUST** resolve the literal
   rank words `cheap`/`strong` against the live rank anchors (`economy`/`standard` respectively,
   the same table "User registry overlay" requirement 4 overlays) and **MUST** return any other
   value unchanged after checking that its `<provider>/…` prefix names a provider present in the
   provider catalog; a prefix absent from the catalog **MUST** raise, naming the unknown provider.
   `docket pod validate` **MUST** refuse a pipeline whose step names such a provider, naming the
   step; a dispatch that reaches that hop anyway fails the hop with an error naming the step
   (`pod-dispatch.spec.md`'s "Per-hop execution" requirement 5). `docket pod plan` does not check
   it.

### Changing the policy (docket setup model)

1. `docket setup model` (also `docket setup model list`, with `--json`) **MUST** list ROLE,
   MODEL, SOURCE (`builtin`/`user`), and WHY for all nine roles, in the order `lead`,
   `implementer`, `reviewer`, `researcher`, `analyst`, `writer`, `operator`,
   `monitor`, `actor`, plus the default model and the rank anchors (the row labeled `ranks`, printed
   premium → standard → economy and collapsed to one model when the three are the same; see "Rank
   anchors and tier names"). SOURCE is `user` when the
   registry's `roles` map holds the role's current model, else `builtin`. `--json` emits
   `{"roles": [{role, model, source, why}], "default": <model>}`.
2. `docket setup model set <role|default> <provider/model>` **MUST** validate the model, persist
   the override to the registry, and apply it live. A key that is neither one of the nine roles nor
   `default` **MUST** fail naming the valid keys; a model that is not a well-formed
   `provider/model` id **MUST** fail naming the full-id form. Both exit 1 and write nothing. A
   well-formed model the catalog does not list is accepted with no warning: docket has no rate
   table to be missing from.
3. `docket setup model preset <name>` **MUST** map the preset's cheap/strong classes onto all
   nine roles (economy rank to the four cheap roles, standard rank to the five strong roles) and
   persist them, plus the rank anchors and `default` (set to the standard rank). With no name it
   lists the presets (PRESET, KEY NEEDED, NOTE); an unknown name exits 1 listing the valid
   ones.
4. After a change to a role row, a preset, or a reset, every agent (registered or not — every
   workspace carrying a `.docket-meta.json`) **MUST** be re-resolved to its role's new model in
   `.docket-meta.json` — the only place a model lives; `fleet.json` tracks bare registration only
   and never holds a copy of `model`, so there is no second config source to keep in sync.
   `docket setup model set default` writes the registry only and re-resolves nothing.
5. Each policy change (`set`/`preset`/`reset`) **MUST** write one audit-log entry (the
   `models.*` action family — see audit.spec.md's Requirement 1) recording the role(s) affected
   (or `default`) and the before/after model, so the audit log alone answers "which role
   changed, from what, to what, and when" without consulting this registry file. A
   `preset`/`reset` call, which can touch every role at once, **MUST** be recorded as one entry
   listing every role's before/after pair, not one entry per role.

### Rank anchors and tier names

1. The tier names `economy`, `standard`, `premium` **MUST NOT** be accepted anywhere a model
   or role value is expected: `docket setup model set premium <model>` fails with `Unknown
   role`, and `docket setup model set <role> premium` fails with an error naming a full
   `provider/model` id. Neither resolves.
2. The three names are the rank anchors: the default model for each rank, read from the
   `anthropic` provider's own `anthropic` preset (Anthropic ids by default). `economy` seeds the
   cheap-class roles, `standard` seeds the strong-class roles. They are valid only as the keys of
   the registry's `rankAnchors` map and of a preset's `ranks`; a model id is never spelled with
   them. The anchors are **registry-overridable** (see "User registry overlay" requirement 4) and
   are displayed (read-only) by `docket setup model`, in the row labeled `ranks`. They are a
   role-default table, not a live runtime fallback chain: nothing in docket degrades a request
   to a cheaper model on failure. When the `anthropic` provider's `anthropic` preset (the
   built-in or a global document of that name) does not rank `economy` and `standard`,
   `load_registry` **MUST** raise a `DocumentError` naming the file, the field and the missing
   anchor, and `docket setup provider add` **MUST** refuse such a document (exit 1) before it
   stores a credential or writes the catalog.

### Presets (docket setup model preset)

1. The presets **MUST** be exactly those the catalog's provider documents declare
   (`known_presets`), and that set **MUST** continue to include `anthropic` (default), `openai`,
   `google`, `openrouter-free`, `openrouter`, `ai-gateway`, and `local`. A preset menu entry
   **MUST NOT** require a separate `docket setup provider add` first — the document that declares
   it is its own registration.
2. The `local` preset **MUST** require no API key (a local OpenAI-compatible endpoint —
   llama.cpp/LM Studio/vLLM/Ollama — registered separately via `docket setup provider add`).
   When a global provider document named `local` is
   registered with a model row, the preset **MUST** use `local/<its first model id>` for all three
   ranks instead of the preset's own model.
3. Applying a preset **MUST** persist the preset's own economy/standard/premium values as the
   registry's `rankAnchors` (see User registry overlay), not just the per-role overrides — so
   the anchor value `docket setup model` displays never lags behind the fleet's actual preset after
   a non-Anthropic preset is applied.
4. `openrouter-free` **MUST** route every rank through Docket model id
   `openrouter/openrouter/free`, which transports `openrouter/free` to OpenRouter. Its note
   **MUST** identify the router as experimental:
   the selected model and availability can change between calls.
5. `ai-gateway` **MUST** use Docket model ids with the `ai-gateway/` prefix and retain the
   gateway's nested `creator/model` id on the wire.

### Hosted gateway resolution

1. Docket's shipped model wire **MUST** remain the non-streaming OpenAI-compatible
   `/chat/completions` surface with function tools. A provider/model claim **MUST NOT** imply
   support for streaming, the Responses API, vendor routing options, or a model that lacks tool
   calling.
2. Without process-wide overrides, `resolve_endpoint` **MUST** resolve every provider in the
   catalog from its document — the built-in hosted gateways `openrouter` (`https://openrouter.ai/api/v1`)
   and `ai-gateway` (`https://ai-gateway.vercel.sh/v1`) among them (the full built-in list is
   "Provider catalog" below). It **MUST** strip only Docket's first provider segment, retaining
   nested gateway model ids. A provider absent from the catalog resolves to no endpoint unless
   `DOCKET_LLM_BASE_URL` is set.
3. For a provider in the catalog, credential precedence **MUST** be: `DOCKET_LLM_API_KEY`; then
   each name in the document's `auth.credentials`, in order, in the process environment; then the
   same names, in order, in Docket's central key store. `openrouter` uses `OPENROUTER_API_KEY`;
   `ai-gateway` uses `AI_GATEWAY_API_KEY` with `VERCEL_OIDC_TOKEN` as a second name (an
   environment value for either outranks a stored one). A document never holds a credential
   value, so there is no placeholder-masking step. When `DOCKET_LLM_BASE_URL` resolves a model
   (including one whose provider is absent from the catalog), the credential is
   `DOCKET_LLM_API_KEY`, else the environment variable `<PROVIDER>_API_KEY` (the provider name
   upper-cased, `-` as `_`), else that name in the central key store.
4. `DOCKET_LLM_BASE_URL` remains a process-wide override for tests and local development. It
   **MUST** take endpoint precedence over the catalog (the catalog entry's auth type, extra
   headers, limits and dialect do not apply: the override is an OpenAI-compatible endpoint, spoken
   to as `openai-chat`) and **MUST NOT** inherit registered context/output limits from
   the endpoint it replaces. Otherwise, an exact registered model row **MUST** retain those limits.
5. Default tests **MUST** cover both hosted gateways together from public configuration semantics
   without network or real credentials. A live gateway canary is opt-in and **MUST** have an
   explicit request budget.
6. A gateway response with `finish_reason: error` or an error object inside its first choice
   **MUST** produce a non-OK response. A numeric embedded status **MUST** use the same retry
   classification as that HTTP status; it **MUST NOT** become an empty successful answer. A
   top-level `error` object, or a body with no choices, is likewise a non-OK response.
7. A refusal because the prompt exceeds the provider's context window **MUST** come back as a
   non-OK response with `context_overflow=True` and `overflow_input_tokens` set to the provider's
   own count of the refused prompt (`None` when the body does not state it). The adapter
   **MUST** recognize, for both dialects and from the structured fields before the message text:
   llama.cpp's `exceed_context_size_error` (`n_prompt_tokens`), OpenAI's `context_length_exceeded`
   (the count in "resulted in N tokens") and Anthropic's "prompt is too long: N tokens > M maximum".
   Any other error body **MUST** keep its failure classification and carry neither field. The loop
   acts on the flag (`agent-loop.spec.md` requirement 48a).

### Provider readiness

1. Coding-harness authentication and Docket's runtime model transport **MUST** remain separate:
   Codex, Claude Code, or OpenCode subscriptions **MUST NOT** be treated as reusable provider API
   credentials or as proof that Docket can resolve a model endpoint.
2. A selected model is ready when an endpoint resolves for it and, if its provider's document names
   credentials, at least one of them resolves to a value. A built-in hosted provider (Anthropic,
   OpenAI, Google among them) needs only its credential — its base URL is the shipped document,
   not a separate registration. Readiness is structural: it spends no model request.
3. Registered local providers **MAY** require no bearer credential. Registration **MUST** probe
   `<base-url>/models` with the resolved credential (`verify_endpoint` classifying
   `probe_models`'s result) and classify it rather than collapse it to a boolean: a transport
   failure (DNS, refused, timeout) **MUST** refuse and leave the prior provider catalog and the
   credential store unchanged (a credential is stored only after the probe got an answer);
   every HTTP response **MUST** register instead, with a warning when it is not a clean 200 ---
   401/403 names the missing or rejected credential, 404 states that `/models` is not served
   (capability unverified), any other status carries the status, and a 200 whose body advertises
   model ids absent from `models[]` prints one note naming them by base name (`The endpoint also
   serves a, b and 2 more`), never writes them. No
   `--no-verify` flag exists; the classification makes one unnecessary.
   When `docket setup provider add` is given a custom endpoint (no catalog entry) and no
   `--model`, it **MUST** probe once, record the first advertised id (sorted) as the row in place
   of `local-model`, and name it in the success output; when a 200 advertises nothing the row stays
   `local-model` and the output says no model was advertised. `--model` always wins.
4. Bare `docket setup` **MUST** report, for the `lead` and `implementer` roles, the selected model
   and why it is unresolved (the missing endpoint or credential, never a secret), give the
   command `docket setup provider add <name>`, print no `Ready.` line, and exit 1 off a terminal
   (`--json` carries `ready: false`). `docket init` provisions the pod regardless, then says
   `x No model endpoint - docket setup provider add <name>` in its attention zone and points at
   `docket setup`.
5. `docket pod show <member>` **MUST** report the selected model, the resolved base URL, whether
   the endpoint is ready (and the issue when it is not), and the exact registered context/output
   limits (the limits in `--json`). The resolved endpoint reaches the ordinary non-streaming Chat Completions tool wire.
   Default tests remain hermetic; the local `127.0.0.1:8081` canary is opt-in and keyless.

### The default model (single source)

1. `docket-models.json`'s `default` key **MUST** be the only default model of record. Nothing
   else is consulted — `fleet.json` has no default-model field, and a `defaults.model` in a
   `fleet.json` is ignored. When the key is absent the compiled-in `DEFAULT_MODEL` applies.
2. `docket setup model set default` / `preset` / `reset` and `docket setup provider add` (which
   applies a preset, or points every role at the provider's first model) **MUST** write only to
   the registry — never to `fleet.json`.

### Provider catalog

1. A provider **MUST** be a `kind: provider` document (ADR 0011; `ProviderSpec`):
   `name`, `dialect` (closed enum: `openai-chat` or `anthropic-messages`), `baseUrl`, `auth` (`type:
   bearer|header|none` plus `credentials`, a list of names — never values, and `header`, the
   request header name a `type: header` credential rides on — required exactly when `type` is
   `header`), `headers` (a map of additional static header names to values sent verbatim on
   every request), `taskHeaders` (a boolean, default `false`, requirement 6), `local`, `credentialPrefix` (a credential-format hint `setup provider add`
   warns against, optional),
   `models[]` (`id`, optional declared `contextWindow`/`maxTokens`; no built-in document declares a limit; a document
   carries no rate), `presets[]` (`name`, `ranks: {economy, standard,
   premium}` as bare model ids, `note`), and `note`. A document with `local: true` and no `auth`
   takes `auth.type: none`. `load_provider_document` **MUST** raise naming the file and field on
   an unreadable file, bad YAML, a missing `kind`/`name`, an unknown `dialect`/`auth.type`, a
   credential count that does not match the `auth.type` (`header` requires at least one
   credential name, the same rule as `bearer`; `none` accepts none), a `headers` key that names
   `Authorization`, `Content-Type`, `Accept`, `X-Docket-Task` or `X-Docket-Step`
   (case-insensitive — docket sends these itself and refuses a document that tries to override
   them).
2. The catalog **MUST** merge two scopes, nearest-wins by name: **built-in** (the documents
   shipped in the wheel — `anthropic`, `openai`, `google`, `openrouter`, `ai-gateway`, `groq`,
   `mistral`, `deepseek`, `xai`, `cerebras`, `together`, `local`, `ollama`, `lmstudio`) and
   **global** (`~/.docket/docket-providers.json`, `{"providers": {name: spec}}`, the operator's
   own registrations and overrides via `docket setup provider add`). `load_catalog()` **MUST**
   return the merged result; `Catalog.get(name)` and `Catalog.source_of(name)` (`"built-in"` /
   `"global"` / `""`) **MUST** read it. A document that fails validation is skipped when the
   catalog loads. A global write that leaves `presets`/`credentialPrefix`
   unset **MUST** inherit each from a built-in of the same name (`save_provider`), so
   registering a local endpoint under a built-in's name does not erase the presets the
   built-in still means.
3. `docket setup provider add <name> [<url>]` (options `--credential`, `--model`, `--ctx`,
   `--max-tokens`, `--no-preset`) **MUST** write a `ProviderSpec` to the global scope through
   `save_provider`, never to `fleet.json`, and audit it as `provider.add`. `<name>` is a path to
   a `kind: provider` file (registered as written), a catalog name (with no URL and no `--model`
   the catalog entry is registered as is), or a new name that **MUST** come with a URL
   (otherwise it fails naming the missing URL). A document built from a URL or `--model` over a
   catalog entry keeps every row the entry has and the entry's auth, headers and
   identity fields; a `--model` the entry does not list adds a row. A new name has one row
   (`--model`, else `local-model`); it gets bearer auth with credential `<NAME>_API_KEY` when
   `--credential` is given, else `none` and `local: true`. Re-running with identical arguments **MUST** write
   nothing (idempotent; the output says `(unchanged)`). It also stores the provider's credential
   (flag, else its environment variable, else one already stored, else a hidden prompt on a
   terminal, else it fails naming the variable; api-keys.spec.md), probes `<baseUrl>/models` with
   it, and — unless `--no-preset` — applies the provider's preset (the one named like the
   provider, else its first catalog preset; or, for a provider with none, points every role and
   the default at its first model) and prints which role resolves to what. `--no-preset` writes
   no role row. The role table is the fleet's, so a preset can move members of every pod: when it
   moves any, `add` **MUST** print each pod with each moved role's model before and after, and the
   `--no-preset` command that would have left them alone. `setup model set`, `preset` and `reset`
   print the same per-pod lines without the hint. `docket setup provider remove <name>` deletes
   the global document and its stored credential (audited `provider.remove`).
4. Only the built-in and global scopes are read; a `providers` block left in `fleet.json` is
   ignored.
5. `resolve_endpoint` **MUST** resolve a catalog entry's base URL and exact model row directly
   from the document, and its credential through `resolve_credential`. A provider absent from the
   catalog **MUST** fall back to "Hosted gateway resolution" unchanged. `client_for` **MUST**
   dispatch on the entry's `dialect` over a closed adapter table and return `None` for a dialect
   with no adapter. There are two adapters, one client: `openai-chat` (`POST
   {baseUrl}/chat/completions`) and `anthropic-messages` (requirement 10, `POST
   {baseUrl}/messages`). The dialect chooses only the wire (path, request body, response
   decoding, the per-part request sizes); the transport, timeouts, error handling, headers,
   `estimate_input_tokens` and `Retry-After` are one copy for both.
6. `resolve_endpoint` **MUST** carry a catalog entry's `auth.type`, `auth.header` and `headers`
   onto the resulting `Endpoint` (`auth_type`, `auth_header`, `headers`). The adapter
   **MUST** send `Authorization: Bearer <credential>` only for `auth_type: bearer` with a
   resolved credential, `<auth_header>: <credential>` only for `auth_type: header` with a resolved
   credential, and no credential header at all for `auth_type: none` or an unresolved credential —
   then append `headers` verbatim. This covers Azure OpenAI's `api-key` header and a
   multi-workspace Anthropic key's `anthropic-workspace-id` without a second adapter (ADR 0011).
   A `bearer`-auth document's request headers **MUST** stay byte-identical to a provider absent
   from the catalog. The `/models` probe sends the same headers.
   A document with `taskHeaders: true` **MUST** make `resolve_endpoint` set `Endpoint.task_headers`,
   and the chat client of a hop **MUST** then send `X-Docket-Task: <task id>` and, when the hop
   names a step, `X-Docket-Step: <step id>` on every chat request, on both dialects (the one
   client builds the headers). The hop binds the two ids to its backend with `for_task`
   (`TaskBindable`). With the field absent or `false`, with no task (a chat outside a hop), and on
   the `/models` probe, neither header is sent. No request body changes.
7. **Observability.** `docket pod show <member> --json` **MUST** report, for the agent's
   resolved model, the provider's name, catalog scope (`"built-in"` / `"global"` / `""` when the
   provider is absent from the catalog), `dialect`, `baseUrl`, the resolved credential's name and
   source (`resolve_credential`'s `"override"`/`"env"`/`"store"`/`"none"`), and the
   model's `id`/`contextWindow`/`maxTokens` as resolved by requirement 9, with a `source` of
   `"declared"`, `"observed"` or `"unknown"` (plus `contextWindowSource`/`maxTokensSource` per
   limit and `observedAt`, and the observed `estimateRatio` with its `estimateRatioSource` and
   `estimateRatioAt`) — never a credential value. The human-readable render
   **MUST** show the same provider name, scope and credential source under the model line.
   `docket setup` **MUST** report each global provider document in `docket-providers.json` that
   fails the validation `ProviderSpec` applies — naming the file, the provider's name and the
   failing field — the same way a malformed pod role overlay entry is named, and carry
   the same list under `--json` (`providerCatalog`).
8. **Prompt-cache markers on `openai-chat`.** For a model whose id, after any `<vendor>/` prefix, starts with
   `claude` (the `anthropic` provider and `anthropic/...` through a gateway),
   `build_payload` **MUST** encode the system message's `content` (when the first message is a
   system message) and the last message's `content` (a `tool` message included) as one text part
   `[{"type": "text", "text": <content>, "cache_control": {"type": "ephemeral"}}]`; a message whose
   content is empty or null (an assistant turn that only calls tools) **MUST** be left unmarked,
   because the provider refuses a marker on an empty text block, and a single message that is both
   first and last carries one marker. A message the request projection marked as the last of a condensed
   range (`ChatMessage.cache_boundary`, `session-history.spec.md` requirement 29) **MUST** carry
   the same marker under the same rules, a third and the last one this dialect places; a request
   with no such message **MUST** be byte-identical to the two-marker encoding. For every other model the request body **MUST** be
   byte-identical to the unmarked encoding. `request_part_bytes` counts the encoded parts as
   sent. No catalog field decides this: the model id does. This rule is the `openai-chat` dialect's; the
   `anthropic-messages` dialect marks its own places for every model (requirement 10).
9. **Limits come from the provider.** A model's context window and output cap are resolved per
   limit as **declared > observed > unknown**. *Declared* is the exact `models[]` row's
   `contextWindow`/`maxTokens` (from `setup provider add --ctx/--max-tokens` or a `kind: provider`
   document); *observed* is what the provider's own `/models` body published, recorded in
   `~/.docket/provider-models.json`
   (`{"providers": {<name>: {"observedAt": "YYYY-MM-DD", "models": {<id>: {"contextWindow": N|null,
   "maxTokens": N|null, "estimateRatio": F, "estimateRatioAt": "YYYY-MM-DD"}}}}}`), read by
   `observed_limits` and written only by `record_observed_models` and
   `record_observed_estimate_ratio`; *unknown* is `None`, never a filled-in number.
   `estimateRatio` is a third observed limit of the model: its input tokens as the endpoint
   measured them over docket's raw estimate, on the first task call of the last turn that made
   one (agent-loop requirement 46a). It has no declared form, so it resolves observed > unknown
   with its own date `estimateRatioAt`; `record_observed_estimate_ratio(provider, model_id, ratio)`
   writes a positive ratio dated today and nothing else, and a later `/models` observation of the
   provider **MUST NOT** erase it. It is an estimate and is never folded into `TokenUsage`. `probe_models`
   **MUST** return each advertised id's limits (`ProbeResult.limits`), detecting the wire shape
   **per row by field presence**: window from `max_input_tokens` (Anthropic), `context_window`
   (gateway), `meta.n_ctx` (llama.cpp -- **never** `meta.n_ctx_train`) or `context_length`
   (OpenRouter), first present wins; output cap from `max_tokens` or
   `top_provider.max_completion_tokens`. A value that is absent, null, not an integer or not
   positive (the gateway publishes `0` for a non-language model) is unknown. The shipped
   documents **MUST NOT** declare a limit; `presets` stay.
   Observations are recorded by `register_provider` (so `setup provider add` records what its
   registration probe saw) and, once a day per provider whose catalog scope is `global` (never an
   unregistered built-in), by `refresh_observed_models_due`, which the `docket start`
   sweep calls. A probe that is not a 200 records nothing and never erases an earlier
   observation. `setup provider add --ctx/--max-tokens` have no numeric default: absent means
   "take what the probe observes, else unknown", a given value is declared on the row `--model`
   names, or on the only row when `--model` is absent; with no `--model` and not exactly one row
   `add` **MUST** refuse (exit 1) naming `--model`, registering nothing. `setup provider show`
   **MUST** print one row per model with `WINDOW` and `OUTPUT` columns, each as
   `<N> (declared)`, `<N> (observed <date>)` or `unknown`; `--json` carries `contextWindow`,
   `maxTokens`, `limitsSource` (`declared` when any limit is declared, else `observed` when any is
   observed, else `unknown`), `contextWindowSource`, `maxTokensSource` and `observedAt`, and also
   `estimateRatio`, `estimateRatioSource` (`observed` or `unknown`) and `estimateRatioAt`; the
   table's `ESTIMATE` column shows `<F> (observed <date>)` or `unknown`.

10. **The `anthropic-messages` dialect.** `POST {baseUrl}/messages`, with the encoding and decoding
    below; `docket` never invents a value the table does not name.

    | docket | `anthropic-messages` |
    | --- | --- |
    | `system` messages | the top-level `system`, as text blocks; none in `messages` |
    | assistant `tool_calls` | `tool_use` blocks `{id, name, input}`, `input` the parsed `arguments` object (a string that does not parse to an object is sent as `{}`); an empty assistant text is no block |
    | `tool` messages | `tool_result` blocks `{tool_use_id, content}`; consecutive results share one `user` message, and a following `user` text is a text block after them |
    | `ToolSpec` | `{name, description, input_schema}` |
    | `tool_choice` name | `{"type": "tool", "name": <name>}`; no name sends no `tool_choice` key |
    | `max_tokens` | required by the endpoint: the request's value, else the endpoint's `max_output_tokens`; with neither, the call fails before any request is sent (`nonzero_exit`), naming the model and `docket setup provider add <provider> --model <id> --max-tokens N`; never an invented number |
    | `temperature`, `top_p` | only when declared, as on `openai-chat` |
    | `stop_reason` | `tool_use` becomes `tool_calls`, `end_turn` and `stop_sequence` become `stop`, `max_tokens` becomes `length`, any other value is kept verbatim |
    | reply `content[]` | `text` blocks joined into the message `content`; `tool_use` blocks into `ToolCall`s whose `arguments` are the compact JSON of `input` |
    | `usage` | `input_tokens` = `input_tokens` + `cache_read_input_tokens` + `cache_creation_input_tokens`; `cached_tokens` = the read count; `cache_write_tokens` = the creation count (both subsets of the input, as `TokenUsage` says); `output_tokens` as sent |
    | cache markers | `cache_control: {"type": "ephemeral"}` on the last `system` block and on the last block of the last message, for every model on this dialect, and a third on the last block of the message the projection marked `cache_boundary` (the last of a condensed range, `session-history.spec.md` requirement 29), when there is one; a request with no such message carries the first two only |
    | cache diagnostics | every request carries `diagnostics: {"previous_message_id": <the id of the last reply this client decoded, else null>}`; a failed call leaves the remembered id as it was |
    | reply `id` | `ChatResponse.response_id` |
    | reply `diagnostics` | `null` or absent: no `cache_miss`; `{"cache_miss_reason": null}` (the comparison was still running): `cache_miss` = `pending`; otherwise `cache_miss` = `cache_miss_reason.type` and `cache_missed_tokens` = its `cache_missed_input_tokens` when present (an estimate the endpoint derives from bytes, not a billed count) |

    An `{"type": "error"}` body is a failed response carrying its `error.message`. Encoding the same
    conversation twice **MUST** give the same bytes, and a `tool_use` decoded and encoded again in
    the next request **MUST** give the same block, so the cached prefix does not move between steps.
    HTTP `529` (overloaded) is retryable, like `503`. `request_part_bytes` counts the system blocks
    as `system`, the tools as `tools`, `tool_result` blocks as `toolResults`, and the other blocks
    by their message's role. Streaming, thinking blocks, structured outputs, server tools and
    images are not part of this dialect.
    The client is one per turn (`DocketDriver` builds it for each turn), so the previous reply is the
    turn's previous call, whatever its purpose: a compaction call and the call after it each compare
    against the request before them. `openai-chat` sends no `diagnostics` key and decodes none.

### Model profiles

1. A provider document **MAY** declare `profile` (`hosted` or `local`, a closed set) and, as
   overrides of the named profile, `sampling` (`temperature` in [0, 2], `topP` in (0, 1]),
   `toolSurface` (`full` or `minimal`), `descriptions` (`full` or `compact`), `toolChoice` (`auto`
   or `forced-on-close`) and `budgets` (`readWindow`, `toolOutput`: each a share of the context
   window in (0, 1]; nothing sizes the history, which is compacted only when a request does not fit,
   `agent-loop.spec.md` requirement 32). A document without `profile` **MUST** resolve to `local` when it declares
   `local: true` and to `hosted` otherwise. `load_provider_document` **MUST** raise naming the
   file and field on an unknown profile name, an out-of-range value or a share it does not know. The profile comes from the
   catalog row alone, never from the model id or the provider's name.
2. The built-in profiles **MUST** be exactly these. `hosted`: `toolSurface: full`,
   `descriptions: full`, `toolChoice: auto`, no budgets, no sampling. `local`: `toolSurface:
   minimal`, `descriptions: compact`, `toolChoice: forced-on-close`, `budgets: {readWindow: 0.05,
   toolOutput: 0.02}`, no sampling. No built-in declares `sampling`: a temperature or `topP`
   exists only where a document declares it. The request projection condenses by the receiving
   model's window (`session-history.spec.md` requirement 30) and a session is compacted only when
   a request does not fit it (`agent-loop.spec.md` requirement 32); no profile share takes part.
3. `resolve_profile(model)` **MUST** return the profile of the catalog row the model names, found
   the way `resolve_endpoint` finds its row; a provider absent from the catalog, and any model
   while `DOCKET_LLM_BASE_URL` overrides the endpoint, resolve to `hosted`. A `hosted` row **MUST**
   leave every request byte-identical to a provider that declares nothing.
4. `sampling` reaches the turn as `LoopConfig.temperature` and `LoopConfig.top_p`; the chat wire
   (`build_payload`) **MUST** carry `temperature` and `top_p` only when declared, and a row that
   declares none **MUST** send neither key: docket never supplies a sampling default.
5. A `compact` description **MUST** be at most two sentences for every built-in tool, `fetch`
   included; a long page is kept whole and read back with `read`, so the description says that
   instead of a long account of limits. The description of `bash` keeps the rules the classifier
   applies this turn and that of `consult` keeps the effect of asking and the consultations left.
6. `toolChoice: forced-on-close` **MUST** make a step that names its closing tool send
   `tool_choice` for that tool on the closing call (agent-loop requirement 96). The wire carries
   the name the caller gives; the adapter **MUST NOT** name any tool itself.
7. `toolSurface` is declared and resolved here; `DocketDriver` hands it to the turn
   (`LoopConfig.tool_surface`) and `registry_for_role` applies it (`agent-loop.spec.md`, "Tools and
   calls per hop"): `minimal` offers `bash`, `read`, `glob`, `edit`, `write`, `verify`, the step's closing tool, every record tool (`rec__*`: a
   pod's records are a kind of their own, so a role that can write a set is offered it on either surface) and every MCP
   tool the allow-list in force names (the step's `tools` when it declares one, else the role's own; an exact
   `mcp__<server>__<tool>`, or `mcp__<server>` for every tool of that server), so a role that names an MCP tool keeps
   it, a role with no allow-list is offered no MCP tool, and naming another built-in (`grep`) does not widen the
   surface (a role
   denied `edit` and `write`, as the Reviewer is, loses them to the denial; `glob`
   stays because the repository map names directories and counts, not files, so a role with only
   `read` guesses file names), `full`
   offers every tool. A jailed Implementer's `minimal` request carries about 3,800 bytes of tool
   schemas against 6,200 under `full`; without `edit` and `write` a small model wrote its files
   through `bash` redirects. The budgets are resolved here too, on the profile as `budgets` (`read_window_chars`,
   `tool_output_chars`): each declared share becomes `floor(context_window_tokens * share *
   Home.context_bytes_per_token)` for the model's context window as requirement 9 of "Provider
   catalog" resolves it, and `None` where the profile declares no share or the window is unknown
   (never a guessed window). Applying them to a tool is not part of this requirement.
8. **Observability.** Every `llm_call` event carries the resolved profile's name as `profile`
   (agent-loop requirement 71), and `docket status` **MUST** name each member's profile: `--json`
   as `modelProfile` on every `members` row, and the human render as a `Model profiles` row.

### Prompt variants and the floor

1. `model_class_of(model)` **MUST** return `cheap` for the `economy` rank anchor, `strong` for the
   `standard` and `premium` anchors, and `None` for any other model. The class is read from the
   live rank anchors only, never from a model id or a provider name, so a model that is no anchor
   resolves every prompt to its `any` file (config-format.spec.md, "The `prompt` kind" requirement
   7). A hop's instruction **MUST** be resolved with the class of the model that hop runs on.
2. A role **MAY** declare a `floor`: a list of prompt references `<layer>/<name>` whose `tests`
   files a model must pass to run that role (role-archetypes.spec.md). `docket pod test
   <layer>/<name> [--model <model>] [--pod <pod>] [--force]` (the layer is `identity`, `task`, `hop` or
   `compaction`) **MUST** resolve the prompt for the
   model's class, run its `tests` file against the model through the same chat backend a hop uses
   (`client_for`), print one line per case, and exit `0` on `pass`, `1` on `fail` and `2` when the
   prompt has no `tests` file or no backend can be built for the model. Without `--model` the model
   is the prompt's `for` role's own model (`resolve_role_model`). The command never edits a file
   other than the record below. `--json` prints, instead of the lines, one JSON document and
   nothing else on stdout: `{"prompt": <ref>, "sha256": <hash>, "model": <model>, "result":
   "pass" | "fail", "recorded": <bool>, "cases": [...]}`, each case `{"name", "result", "assertions":
   [{"kind", "value", "result", "reason"}], "outputTokens", "reply", "toolCalls", "error"}` where
   `reply` is the first 2,000 characters of the reply text, `toolCalls` its tool calls as `{"name",
   "arguments"}` (`arguments` a mapping of each argument's name to its value, a string cut at 2,000
   characters and any other value as its JSON text cut the same way),
   `reason` null for an assertion that held and `error` null unless the model call failed. A run
   that reads a record (requirement 3) calls no model, so its document has `"recorded": true` and
   `"cases": null`. The exit codes are the same with and without `--json`.
3. The result **MUST** be recorded once per model and prompt `sha256`, in `state/prompt-tests.json`
   (`Home.prompt_tests_file`), written by `platform/store.py`: `{"results": {<model>: {<sha256>:
   {"prompt": <ref>, "result": "pass" | "fail", "cases": <n>, "failed": [<case names>]}}}}`. A run
   whose model and hash already have a record **MUST** read it, print it as recorded and call no
   model; `--force` runs again and replaces the record. A changed prompt text is a new hash and so a
   new run.
4. Before a role's hop, `floor_refusal(role, project, model)` **MUST** return a reason when the
   role declares a `floor` and the record of any referenced prompt, resolved for `model`'s class,
   holds `fail` for `model`: the fixed text `model <model> failed the floor test of prompt <ref>
   (sha256 <first 12 characters>); run docket pod test <ref> --force after a fix, or change the
   role's model`. A model with no record, or with `pass`, is not refused. The dispatch **MUST**
   refuse the hop with that reason (a `DispatchError`, so the task settles as `dispatch_refused`)
   and **MUST NOT** fall back to another model.

## Interface Contracts

### CLI Command Signatures

```bash
docket setup model                              # Show the role→model policy (same as `model list`)
docket setup model list [--json]
docket setup model set <role|default> <provider/model>
docket setup model preset [<name>]              # No name: list the presets
docket setup model reset [--yes]                # Restore built-in defaults (asks to confirm)
docket setup provider add <name> [<url>] [--credential KEY] [--model ID] [--ctx N] [--max-tokens N] [--no-preset]
docket setup provider list|show|remove|export|rotate
docket pod show [<member>]                      # Each member's model and where it comes from
```

`docket setup model reset` with no registry file reports that no overrides exist and exits 0;
declining the confirmation exits 0 without changes.

### Built-in policy (Anthropic defaults)

| Role | Class | Model | Why |
| ---- | ----- | ----- | --- |
| lead | cheap | claude-haiku-5-5 | (archetype description) |
| monitor | cheap | claude-haiku-5-5 | (archetype description) |
| analyst | cheap | claude-haiku-5-5 | (archetype description) |
| writer | cheap | claude-haiku-5-5 | (archetype description) |
| implementer | strong | claude-sonnet-5-5 | (archetype description) |
| reviewer | strong | claude-sonnet-5-5 | (archetype description) |
| operator | strong | claude-sonnet-5-5 | (archetype description) |
| researcher | strong | claude-sonnet-5-5 | (archetype description) |

The role set above is `ALL_ROLES`, keyed identically to `ROLE_CLASS`. A `docket-models.json`
`roles:` key that no registry defines (not one of these, nor an operator or pod-overlay role) is
inert and reported by `docket setup`; nothing rewrites the file. `docket setup model set <role>
<id>` accepts exactly the roles a registry defines and refuses any other name (exit 1, naming
the role); `write_registry` keeps a `role.<name>` update only for such a role. A pod-overlay role's pin is global to the registry file
and applies in every pod that defines that role. A pod-scoped archetype with no row resolves
per requirement 5.

### Built-in Anthropic models

The built-in `anthropic` provider lists the family 5 ids the provider's `GET /v1/models` publishes
(`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, `claude-fable-5-1`) and its preset
ranks them: economy `claude-haiku-5-5`, standard `claude-sonnet-5-5`, premium `claude-opus-5-5`.
The rows carry no limit: a context window and an output cap come from `/models` once observed,
or from `docket setup provider add anthropic --model <id> --max-tokens N`. No built-in row carries
a rate, and there is no overlay for one: docket keeps no rate anywhere (ADR 0038 decision 5).

### Registry file shape (current)

```json
{
  "default": "anthropic/claude-sonnet-5-5",
  "roles":       { "implementer": "openai/gpt-4.1" },
  "rankAnchors": { "standard": "openai/gpt-4.1-mini" }
}
```

`default`, `roles`, and `rankAnchors` are the only keys `load_registry` reads; any other key is
ignored.

### Return Codes

Like every other docket command (see cli-interface.spec.md), `docket setup model` uses a plain
success/failure contract — `0` on success, `1` on any error (invalid model, unknown role). There is no distinct exit code per error kind.

## Examples

### Viewing and changing the policy

```bash
$ docket setup model

docket - models
ROLE         MODEL                        SOURCE   WHY
lead         anthropic/claude-haiku-5-5   builtin  orchestrates the pod; never edits code
implementer  anthropic/claude-sonnet-5-5  builtin  writes code in the project workspace
...
  default  anthropic/claude-sonnet-5-5
  ranks    anthropic/claude-opus-5-5 -> anthropic/claude-sonnet-5-5 -> anthropic/claude-haiku-5-5
- Change: docket setup model set <role|default> <provider/model>

$ docket setup model set implementer openai/gpt-4.1
ok implementer -> openai/gpt-4.1
! Moved 1 agent in 1 pod to the new role models
POD   ROLE         WAS                          NOW
shop  implementer  anthropic/claude-sonnet-5-5  openai/gpt-4.1
-> Next: docket setup
```

The moved table is printed only when at least one agent changed (one row per moved agent, sorted
by pod and role); `reapply_role_policy` returns one `RoleRepoint` (agent, pod, role, before,
after) per moved agent.

### Switching the whole fleet to a free/local preset

```bash
$ docket setup model preset local
! Moved 2 agents in 1 pod to the new role models
POD   ROLE         WAS                         NOW
shop  implementer  openai/gpt-4.1              local/qwen3-30b-a3b
shop  lead         anthropic/claude-haiku-5-5  local/qwen3-30b-a3b
ok Preset local applied
  lead analyst writer monitor -> local/qwen3-30b-a3b
  implementer reviewer researcher operator actor -> local/qwen3-30b-a3b
  note -> Local OpenAI-compatible endpoint (llama.cpp/LM Studio/vLLM/Ollama) — no API key, ...
ok Registered local endpoint selected; no API key needed.
-> Next: docket setup

$ docket setup model

docket - models
ROLE         MODEL                SOURCE  WHY
lead         local/qwen3-30b-a3b  user    orchestrates the pod; never edits code
...
  default  local/qwen3-30b-a3b
  ranks    local/qwen3-30b-a3b
- Change: docket setup model set <role|default> <provider/model>
```

## Validation

### Pre-conditions

- The key of `docket setup model set` **MUST** be one of the nine roles or `default`, and the model
  a well-formed `provider/model` id.

### Post-conditions

- After a role-row change, a preset or a reset, `.docket-meta.json` `model` **MUST** reflect the
  new value — the only place a model lives; `fleet.json`'s agent entries track bare registration
  only, never a copy of `model`.

### Invariants

- A role **MUST** always resolve to exactly one model id.
- No provider document, model row, command output or registry file holds a rate.

## Implementation

Where the names above live today (the only place paths appear):

- `src/docket/teams/model_selection.py`: `ALL_ROLES`, `ROLE_CLASS`, `REPO_AGENT_ROLE`,
  `rank_anchors`, `presets`, `preset_table`, `known_presets`, `load_registry`,
  `find_registry_problems`, `write_registry`, `resolve_role_model`, `resolve_step_model`,
  `validate_model`, `role_why`, `reapply_role_policy`, `RoleRepoint`, `model_class_of`,
  `floor_refusal`
- `src/docket/models/catalog.py`: `ModelProfile`, `Sampling`, `BudgetShares`, `ProfileBudgets`,
  `BUILTIN_PROFILES`, `profile_of`, `ProviderSpec`, `load_provider_document`, `load_catalog`,
  `Catalog`, `rank_anchors_of`, `check_rank_anchors`, `save_provider`, `delete_provider`, `remove_provider`, `export_provider`,
  `resolve_credential`, `resolve_limits`, `observed_limits`, `record_observed_models`,
  `refresh_observed_models_due`, `verify_endpoint`, `probe_spec`, `register_provider`,
  `model_readiness`
- `src/docket/teams/roles.py`: `BUILTIN_ARCHETYPES`, `STARTER_ARCHETYPES`, `load_registry`
  (`model_class`)
- `src/docket/agent/ports.py`: `Endpoint`
- `src/docket/teams/fleet.py`: `set_model_both`
- `src/docket/hops/application/report.py`: the `docket pod show <member> --json` report
- `src/docket/hops/application/runner.py`, `src/docket/hops/gates/pre_hop.py`,
  `src/docket/teams/config_docs.py`: step-model resolution at a hop and in `docket pod validate`
- `src/docket/models/application/endpoint.py`: `resolve_endpoint`, `endpoint_from_spec`, `resolve_profile`;
  `src/docket/models/application/probe.py`: `ProbeResult`
- `src/docket/models/adapters/openai_http.py`: `client_for`,
  `build_payload`, `request_part_bytes`, `probe_models`, the chat client's header
  and response handling
- `src/docket/interfaces/cli/commands/setup_model.py`: `docket setup model` and `docket setup provider`
- `src/docket/interfaces/cli/commands/setup.py`, `src/docket/interfaces/cli/commands/setup_check.py`: the first-run report and the
  registry and provider-catalog checks
- `src/docket/interfaces/cli/commands/pod_show.py`: the `docket pod show` render
- `src/docket/interfaces/http/server.py`: the sweep that calls `refresh_observed_models_due`
- `src/docket/kernel/home.py`: the `Home` members `default_model`, `model_registry_file`,
  `providers_file`, `provider_models_file`
- `src/docket/kernel/templates.py`: `PROVIDER_TEMPLATES_DIR`
- `src/docket/models/document_fields.py`: `check_name`, `check_http_url`, `check_credential_name`, `reject_reserved_headers`
- `src/docket/templates/providers/*.yaml`: the built-in provider documents (presets)
