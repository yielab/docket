# Models, gateways and coding harnesses

docket runs every agent turn itself, so it calls a model endpoint for every hop. This guide covers
where those calls go: the providers docket knows, how to register one, how to pick a model per
role, how to use a gateway such as OpenRouter or Vercel AI Gateway, and what an "OpenAI-compatible"
endpoint does and does not give you.

Three things are easy to confuse:

- **A provider** is an endpoint docket's turn loop calls, described by a `kind: provider` document.
- **The model policy** maps each role (`lead`, `implementer`, ...) to a `provider/model` id. It is
  machine-wide and set with `docket setup model`.
- **A coding harness** (Claude Code, Codex, OpenCode) is the assistant you may use to work on your
  own code. It has its own provider settings. Configuring a provider or gateway in docket changes
  only the calls docket makes, never the harness's.

---

## Providers and their wire dialects

Every provider, built-in or yours, is a `kind: provider` document. Fourteen ship with docket:

```bash
docket setup provider list          # name, scope, dialect, base URL, credential name
docket setup provider show <name>   # one document, with each model limit and its source
docket setup provider export <name> [<file>]   # print or write it back out as a document
```

A document speaks one of two **dialects**:

| Dialect | Request | Used by |
|---|---|---|
| `anthropic-messages` | Anthropic's Messages API, with prompt caching | the built-in `anthropic` provider |
| `openai-chat` (the default) | a non-streaming `POST /chat/completions` with OpenAI function tools | every other built-in (`openai`, `google`, `openrouter`, `ai-gateway`, `groq`, `mistral`, `deepseek`, `xai`, `cerebras`, `together`, `ollama`, `lmstudio`, `local`) and any endpoint you add |

The `anthropic` provider caches the system prompt and the latest message, and the cache reads and
writes are counted in the token usage docket records.

## Register a hosted provider

Name the provider; `provider add` reads its key from the environment variable the document names
(for example `ANTHROPIC_API_KEY`), else asks for it at a hidden prompt (`--credential <key>` passes it
on the command line). It then probes the endpoint's `/models`, stores the key, and applies the
provider's **preset**, which points every role at that provider:

```bash
docket setup provider add anthropic
docket setup model                      # the role -> model table each agent now resolves
```

A preset maps cheap-class roles to the provider's economy model and strong-class roles to its
standard one. `docket setup model preset` lists the presets; applying another one later replaces
the model of every role and the default. To change one role:

```bash
docket setup model set implementer anthropic/claude-opus-5-5
docket setup model set default anthropic/claude-sonnet-5-5
docket setup model reset                # back to the built-in policy
```

The names `docket setup model set` takes are role names (any role `docket pod roles` lists) or
`default`. A pipeline step's `model:` overrides the policy for one hop.

**Where a key is read from.** For each credential name a document lists: `DOCKET_LLM_API_KEY`,
then that name as an environment variable, then docket's secret store. A document never holds a
value, only names. `docket setup provider rotate <name>` replaces a stored key.

---

## Gateways: OpenRouter and Vercel AI Gateway

Both ship as built-in providers on the `openai-chat` dialect:

```bash
docket setup provider add openrouter    # key: OPENROUTER_API_KEY
docket setup provider add ai-gateway    # key: AI_GATEWAY_API_KEY, else VERCEL_OIDC_TOKEN
```

A docket model id adds one routing prefix, the provider's name, which is removed on the wire:
`ai-gateway/anthropic/claude-sonnet-4.6` is sent to Vercel as `anthropic/claude-sonnet-4.6`, and
`openrouter/openrouter/free` is sent to OpenRouter as `openrouter/free`.

For experiments on free models, `docket setup model preset openrouter-free` sends OpenRouter's
`openrouter/free` router id. OpenRouter picks the underlying model per call, and its availability
changes, so this preset is not a fixed baseline to compare runs against.

To mix gateways by role, register both without presets, apply one as the baseline, and override
the roles you want elsewhere:

```bash
docket setup provider add openrouter --no-preset
docket setup provider add ai-gateway --no-preset
docket setup model preset openrouter
docket setup model set implementer ai-gateway/anthropic/claude-sonnet-4.6
```

---

## Other OpenAI-compatible and local endpoints

Register any endpoint that speaks `POST /chat/completions` with the shortcut:

```bash
docket setup provider add my-provider https://example.invalid/v1 \
  --model creator/model-id --ctx 200000 --max-tokens 8192
docket setup model set implementer my-provider/creator/model-id
```

Without `--model`, the first model id the endpoint advertises (in alphabetical order) is recorded.
Without a preset of its own, a new provider points every role at its first model; `--no-preset`
leaves the roles alone. A second `provider add` with the same name replaces that document; a field
you leave out keeps the value of a built-in of the same name.

The same thing as a document, which you can keep in version control:

```yaml
kind: provider
name: my-provider
dialect: openai-chat
baseUrl: https://example.invalid/v1
auth: {type: bearer, credentials: [MY_PROVIDER_API_KEY]}   # bearer | header | none; names only
headers: {X-Team: research}                                # optional static headers
taskHeaders: true                                          # optional; name the task and step
models:
  - {id: creator/model-id, contextWindow: 200000, maxTokens: 8192}
```

**Task headers.** With `taskHeaders: true`, every chat request a hop sends to this provider carries
`X-Docket-Task: <task id>` and `X-Docket-Step: <step id>`, on both dialects, so a gateway can
attribute each call to the task as it happens. It is off by default, a chat outside a task and the
`/models` probe send neither, and the request body does not change. `headers` may not name either
of the two.

**Model limits.** `--ctx` and `--max-tokens` (or `contextWindow` and `maxTokens`) are the limits
docket checks a request against before sending it. A limit you leave out is taken from what the
endpoint's `/models` publishes, recorded at `provider add` and refreshed once a day while
`docket start` runs; otherwise it is unknown. `docket setup provider show <name>` says which.

**One endpoint for everything.** `DOCKET_LLM_BASE_URL` (with `DOCKET_LLM_API_KEY`) sends every
model to one endpoint for that process. It bypasses the provider documents, so their limits are
unknown and two providers cannot be tested side by side; use it for a quick test, not a setup.

---

## Model profiles: adapting to a smaller model

A provider document may declare a **profile**, which changes how docket talks to the models behind
it:

- `profile: hosted` (the default) changes nothing.
- `profile: local` (the default for a document with `local: true`, which `provider add` writes for an
  endpoint registered without a credential) offers a smaller tool surface with
  shorter tool descriptions, sizes the `read` window and each tool result as a share of the model's
  context window, and, when a step has a closing tool (the `handoff` of a gated step), turns a reply
  that called no tool into one more call that must use it.

A document can override each part: `toolSurface` (`full` or `minimal`), `descriptions` (`full` or
`compact`), `toolChoice` (`auto` or `forced-on-close`) and `budgets` (`readWindow`, `toolOutput`:
shares of the context window). `sampling: {temperature, topP}` is sent only when declared, so the
endpoint's own defaults apply otherwise. `docket status` shows the profile each member runs under.

Under `toolSurface: minimal` a hop is offered `bash`, `read`, `glob`, `edit`, `write` and `verify`,
the step's closing tool, the pod's record tools, and the MCP tools and service operations that the
role's `tools` list (or the step's, when it declares one) names, as `mcp__<server>__<tool>`, or
`mcp__<server>` for every tool of that server. A role with no `tools` list gets no MCP tool or
service operation under `minimal`, and a `send` tool still needs the role's own list. `full` offers
every tool the role may hold.

The `budgets` shares never raise a tool result above `DOCKET_TOOL_MAX_OUTPUT_CHARS` (default 30000
characters), which caps every profile.

---

## What "compatible" does not promise

docket:

- sends non-streaming requests with ordinary function tools;
- records the prompt, completion and cache-read tokens the endpoint reports;
- does not send Responses API fields, gateway routing or provider options, or vendor headers beyond
  a document's own `auth` header, `headers` and, with `taskHeaders`, the task and step ids;
- does not check a model id against a remote catalog: the ids are the ones the document declares,
  and `/models` supplies only the limits it publishes;
- retries timeouts, transport errors and HTTP 408, 409, 425, 429, 500, 502, 503, 504 and 529 itself, outside any
  retry the gateway does: the wait before attempt *n* is `min(max(2 s × n, Retry-After), DISPATCH_RETRY_MAX_WAIT_S)`, so an endpoint's
  `Retry-After` can lengthen it but never past the cap (60 s by default).

Two vendor compatibility layers need a caveat. Anthropic's OpenAI-compatibility endpoint is not the
built-in `anthropic` provider: a model registered against it by hand gets no prompt caching, its
`strict` flag is ignored and system messages are concatenated, and Anthropic documents that layer
for testing and comparing models, not for production. The built-in `google` provider points at
Google's Gemini OpenAI-compatibility layer, which Google documents as beta.

## Choosing a model

A model id being available does not prove the model uses tools reliably. Run representative tasks
with your own tool schemas before relying on one for a role. A role's prompt tests
(`docket pod test`, see [Agent teams](AGENT-TEAMS.md#prompt-tests-and-the-floor)) record whether a
model passes the prompts that role depends on.

Official references: [OpenRouter Chat Completions](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion),
[OpenRouter free router](https://openrouter.ai/docs/guides/routing/routers/free-router),
[Vercel AI Gateway REST API](https://vercel.com/docs/ai-gateway/openai-compat/rest-api),
[Vercel authentication](https://vercel.com/docs/ai-gateway/authentication-and-byok), and
[OpenAI model-selection guidance](https://developers.openai.com/api/docs/guides/latest-model).
