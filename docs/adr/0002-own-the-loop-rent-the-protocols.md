# ADR 0002 (D-19): Own the loop, rent the protocols

> **Amended by D-76 (2026-10-29, [ADR 0011](0011-provider-catalog.md) amendment):** docket rents two
> inference protocols, OpenAI-compatible chat completions (`openai-chat`) and Anthropic's Messages API
> (`anthropic-messages`, the built-in `anthropic` provider). The line below is otherwise unchanged.

**Question:** Drop the OpenClaw daemon so docket owns every layer, reusing libraries only where they do not take control?

**Where decided:** Phase 19, 2026-07-31

## Decision

**Yes — own the loop, rent the protocols.** Superseded an earlier same-day reading that recommended keeping the daemon for tool-using hops; the deciding evidence is that docket ships **four** policy templates hooked on `pre_tool_call` (`block-destructive`, `high-risk-credentials`, `high-risk-deploy`, `high-risk-payment`) and **none has ever been evaluated**, because the daemon owns the turn. The governance stack docket already built — policy engine, approval store with three channels, high-risk classifier, hash-chained audit, traces, worktree/port isolation — is enforceable only at the boundary of a turn it does not control. Owning the loop is what makes the guardrails real; it is not scope creep, it is the missing half of work already done. **The line:** docket owns the loop, the tool registry, tool dispatch and every gate; libraries are reused strictly at **protocol** level (OpenAI-compatible chat completions for inference, MCP for pluggable tool servers, containers for exec isolation). **Agent frameworks (LangGraph/CrewAI/AutoGen) are rejected** — they own the loop and therefore the interception points, which would relocate docket's guardrails into a third party's callback API: the same dependency being escaped, with a new vendor. **Amended same day, by the user: clean break, no compatibility layer.** docket is pre-1.0 with no external installs to protect, so the phase adds no second runtime beside the daemon and ships no migration path — the driver, the ACL (82 functions), `openclaw.json` and every shell-out to the `openclaw` binary are deleted, `docket install` is reimplemented to provision a docket-native home, and local installs are re-created rather than upgraded. This also unblocks channels: with no daemon to fall back on, docket owns the Telegram bot, which is what finally makes Telegram a real docket approval channel instead of the caveat it has been since G-5.
