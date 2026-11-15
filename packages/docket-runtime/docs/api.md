# docket-runtime API Reference

`docket-runtime` is the embeddable, policy-gated tool runtime built from the same source as the
`docket` CLI (see [packages/docket-runtime](https://github.com/yielab/docket/tree/main/packages/docket-runtime))
and not published to any index. It is a library a host application embeds, not a second CLI, a
second turn loop or a hosted service: every call it dispatches passes docket's own policy,
approval, audit and `dispatch_tool` chokepoint. It ships no adapter for an agent framework; the
embedding application writes its own. Start from
[examples/runtime_embed.py](https://github.com/yielab/docket/blob/main/examples/runtime_embed.py);
the contract is
[specs/api/runtime-library.spec.md](https://github.com/yielab/docket/blob/main/specs/api/runtime-library.spec.md).

Only the names in `docket_runtime.__all__` are the supported public surface. Everything else,
including the `docket_runtime._internal` tree that the wheel build copies from `docket`'s own
modules under `src/docket/`, is private and may change without notice.

::: docket_runtime
    options:
      members:
        - Runtime
      show_root_heading: true
      show_source: true
      docstring_section_style: list

## Execution limits and results

::: docket_runtime._execution
    options:
      show_root_heading: true
      show_source: true
      docstring_section_style: list
