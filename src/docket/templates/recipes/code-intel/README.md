# code-intel

## What it is for

Lets an agent search code by syntax tree and ask a language server about symbols, through two
read-only MCP servers declared for one pod.

## What it adds

Two pod-scoped MCP server documents under `mcp-servers/`, and nothing else: no member, role,
pipeline or policy.

| Server | Gives the agent | Declared | Needs on PATH |
| --- | --- | --- | --- |
| `ast-grep` | `find_code`, `find_code_by_rule`, `dump_syntax_tree`, `test_match_code_rule` | `access: read`; the server has these four search tools and no write or rewrite tool | `uvx` and `ast-grep` |
| `language-intel` | `definition`, `references`, `diagnostics`, `hover` | `access: read` with `tools:` limited to those four; the server's `edit_file` and `rename_symbol` are never registered | `mcp-language-server` and `pyright-langserver` |

- `ast-grep` is the ast-grep project's own server
  ([ast-grep-mcp](https://github.com/ast-grep/ast-grep-mcp)), run with `uvx` from its git
  repository and pinned to one commit in `mcp-servers/ast-grep.yaml`. Moving the pin is an edit to
  that file, never a floating ref. The `ast-grep` binary it calls comes from npm
  `@ast-grep/cli`.
- `language-intel` is [mcp-language-server](https://github.com/isaacphi/mcp-language-server)
  (`go install github.com/isaacphi/mcp-language-server@latest`) driving `pyright-langserver`, which
  npm `pyright` installs.

## How to use it

Install the binaries first; applying the recipe installs none of them.

```bash
docket init --recipe code-intel    # a new pod for the current repository
docket pod update code-intel       # onto an existing pod
```

`docket pod update` stores both servers in `~/.docket/config/pods/<project>/mcp-servers.json`, for
that pod only. It checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing. Nothing runs until a turn loads the servers. They are
selected like any other server, through the pod's `mcpServers` setting.

With isolation on, a turn starts stdio servers in the same jail as `bash`, and no server can opt
out. If a server cannot start there (for example `uvx` needing a writable cache), the turn reports
it; change the server's launch command or cache location rather than turning the jail off.

`language-intel` is set up for Python. For another language, change `--lsp` and its arguments in
`mcp-servers/language-intel.yaml` (the server's README lists gopls, rust-analyzer,
typescript-language-server and clangd). `--workspace .` resolves against the server process's
working directory; set an absolute path if the turn does not start in the codebase.

To undo, delete the two entries from `~/.docket/config/pods/<project>/mcp-servers.json`.

## What it does not do

- It does not install `uvx`, `ast-grep`, `mcp-language-server` or `pyright`.
- docket does not read what a server's tool does: `access: read` is the recipe's declaration,
  backed by the tool lists in the servers' source, not by a check docket makes.
