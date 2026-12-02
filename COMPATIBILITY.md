# Compatibility

docket has no external daemon dependency. Its compatibility surface is the **model endpoint**
docket's own turn loop talks to, the optional MCP servers it gates like a built-in tool, and the
platform it runs on. This document records what docket is verified against and how breaks are
tracked. See the README's [Known limits](README.md#known-limits) section for the short version.

## Support matrix

| docket | Model endpoint | MCP | Notes |
| --- | --- | --- | --- |
| 0.3.x | Non-streaming OpenAI-compatible `/chat/completions` with function tools (`openai-chat`), or Anthropic's Messages API (`anthropic-messages`) | stdio servers, optional `[mcp]` extra | Hermetic wire coverage against fixtures and a fake endpoint; no live-provider CI |

- **Model endpoint.** `models/adapters/openai_http.py` is the one HTTP client, built on stdlib
  `urllib`: no vendor SDK is pulled in. It speaks two dialects: `openai-chat`
  (`models/adapters/openai_wire.py`), the default, and `anthropic-messages`
  (`models/adapters/anthropic_wire.py`), which the built-in `anthropic` provider uses so its prompt
  cache is marked and cache tokens are counted. docket ships built-in provider documents for hosted
  APIs and gateways (Anthropic, OpenAI, Google, OpenRouter, Vercel AI Gateway and others) and for
  local servers (llama.cpp, Ollama, LM Studio). Register any other compatible endpoint with
  `docket setup provider add`; the process-wide `DOCKET_LLM_BASE_URL` / `DOCKET_LLM_API_KEY`
  override remains useful for a temporary single endpoint.
- **Tool calling.** Agents act only through tool calls. An endpoint that does not implement tool
  calling still answers text-only turns, but anything that requires a tool fails cleanly (a typed,
  non-`ok` response) rather than silently.
- **Deliberate limits.** Streaming, Responses API payloads, vendor routing options and remote model
  catalog checks are not part of the adapter. See [the gateway guide](docs/MODEL-GATEWAYS.md) for
  setup and test boundaries.
- **MCP.** `docket setup mcp add` points at any MCP stdio server; its tools are gated through the
  same chokepoint as a built-in, namespaced `mcp__<server>__<tool>`. Requires the optional `[mcp]`
  extra (`pip install 'docket[mcp]'` or `uv sync --extra mcp`); without it, `docket setup mcp` and
  `docket start --mcp` print an actionable missing-SDK message instead of a bare import error.
- **Embedding.** `docket-runtime` is a separate package built from this repository's source and not
  published to any index. Its supported surface is `docket_runtime.__all__`
  ([API reference](packages/docket-runtime/docs/api.md)); it ships no adapter for an agent
  framework, so the embedding application writes its own. Start from
  [`examples/runtime_embed.py`](examples/runtime_embed.py).

## Platform

- **Python 3.11+** — required; the runtime for all docket logic.
- **Linux** — primary, CI-gated (the jobs in `.github/workflows/ci.yml`, among them `python`,
  `floors`, `golden`, `e2e`, `no-sandbox` and `shell`).
- **macOS** — supported on a best-effort basis. The `macos` CI job runs the default pytest suite,
  the e2e journeys and a launcher smoke test, but is `continue-on-error: true`, so a macOS-only
  failure does not block a merge. The `release-journey` job installs the built wheel and runs one
  governed turn on both Linux and macOS.
- **Bash 3.2+** — the floor for every shell entry point docket ships: the `bin/docket`
  launcher shim (locates a Python interpreter and execs `python -m docket "$@"`), `install.sh`
  and `uninstall.sh`. 3.2 is what macOS still ships, so the stock interpreter is enough and no
  Homebrew Bash is needed. None of these is required if you invoke `python -m docket` directly.
  Pinned by `tests/agent/release/test_public_release_truth.py::test_shipped_shell_surface_runs_on_the_bash_floor`.
- **Service manager — systemd on Linux, launchd on macOS.** `docket start` installs the service as
  a systemd user unit or a LaunchAgent, and the operating system restarts it after a crash and at
  login; `docket stop` removes the unit. A host with neither (a container, a minimal VM) runs the
  same service in the foreground, and `docket start` says so. `docket start --foreground` always
  runs it in the terminal, for a supervisor of your own.

## Policy

- **Model-endpoint changes.** Providers occasionally change response shapes or error codes.
  `models/adapters/openai_wire.py` treats a documented set of HTTP statuses
  (`408/409/425/429/500/502/503/504/529`) as retryable and everything else as a real rejection; a
  genuinely breaking wire-format change is called out in [CHANGELOG.md](CHANGELOG.md).
- **MCP SDK changes.** The `[mcp]` extra pins a floor version, not a ceiling
  (`pyproject.toml`'s `[project.optional-dependencies]`); a breaking SDK release is handled the
  same way: a pin and a changelog entry.
- **Reporting a break:** open a bug report (`.github/ISSUE_TEMPLATE/bug_report.yml`) with your
  `docket --version`, the model provider/endpoint you're using, and the failing command.

## What this file does not claim

There is no automated compatibility CI against external providers: the matrix above reflects the
pytest suite (which exercises the adapter against fixtures and a fake endpoint, not a live
third-party API) and manual verification. If that changes, this file is the place the claim will be
recorded.
