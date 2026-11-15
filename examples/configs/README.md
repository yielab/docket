# Example configurations

Two kinds of example live here:

- **`agents.yaml` / `agents.json`** — declarative fleet specs for `docket init --from <file>`.
  The loader is `_cmd_add_declarative` in `src/docket/interfaces/cli/commands/agents.py`, and every
  entry in these files provisions.
- **`*-agent-meta.json`** — sample `.docket-meta.json` files, one per member workspace. They show
  what docket itself writes at provisioning; you do not author them or feed them to a loader.

## Declarative fleet specs

```bash
docket init --from examples/configs/agents.yaml
```

Re-applying is safe: an entry whose pod already exists is skipped. Each entry needs an explicit
`id` (there is no auto-slugify from `name`) and a `blueprint`: `build`, `respond`, `operate`
or `routine`, which provisions a **pod** (a Lead plus that blueprint's worker roles). An entry
without a `blueprint` is refused. See the comments in `agents.yaml` for the full field list.

## `.docket-meta.json` files

### repo-agent-meta.json

An Implementer inside a **pod** (`blueprint: build`), anchored to a codebase, with the
runtime-resource fields docket allocates once at pod provisioning: a port range and a scratch
directory. A git codebase gets a worktree per task at claim, recorded on the task, not here.

### multi-project-agent-meta.json

A pod Lead provisioned with a non-default `projectKey` (`staging`), so its `sessionKey` is
`agent:ecommerce:staging` instead of `agent:ecommerce:default`. The key fills `${sessionKey}` in the
member's identity templates; a task's turn history uses its own task and step key, not this one.

### premium-agent-meta.json

A pod Implementer whose `model` names a stronger model than its neighbours, for reasoning-heavy
work. Which model a role runs on is set by the role policy: `docket setup model set <role> <model>`.

## Field reference

The authoritative shape is `AgentMeta` in `src/docket/teams/models.py`, specified in
[specs/data/docket-meta.spec.md](../../specs/data/docket-meta.spec.md). The model is closed
(`extra="forbid"`): a key it does not declare is refused. The fields that matter day to day:

| Field | Type | Notes |
| --- | --- | --- |
| `kind` | `"project"` | required |
| `role` | string | pod role (`lead`, `implementer`, `reviewer`, ...) |
| `pod` | string | which pod this member belongs to |
| `blueprint` | string | which pod shape provisioned it (`build`, `respond`, ...) |
| `model` | string | the model this member runs, resolved from the role policy |
| `codebase` / `workDir` | string | absolute path of the codebase, or the working directory of a `workdir`-kind member |
| `sessionKey` / `projectKey` | string | `agent:<pod>:<projectKey>`; see [docs/AGENT-TEAMS.md](../../docs/AGENT-TEAMS.md) |
| `portRangeStart` / `portRangeCount` / `scratchDir` | int / int / string | Implementer-only, allocated once at pod provisioning |
| `verifyCmd` | string | Implementer-only; the command run after each hop, whose failure blocks `done` |

The Lead's file also carries the pod's settings (`budgetTokens`, `approvalMode`, `pipeline`, ...);
set them with `docket pod set`, not by editing the file.

## Where these files live

```text
~/.docket/state/workspaces/projects/<member-id>/.docket-meta.json
```

(`DOCKET_HOME` relocates the whole tree; default is `~/.docket`.)

## Inspecting and fixing metadata

```bash
docket pod show <member-id>     # a member's whole effective configuration
docket setup                    # the machine report, including metadata drift
docket setup --fix              # tighten file modes, install baseline policies, re-sync the ledger
docket pod reset <member-id>    # rebuild the member's workspace files from its metadata
```

Read or change a setting through `docket pod show` and `docket pod set`; the files are written only
through docket's store.

## See also

- [docs/commands.md](../../docs/commands.md) — full command reference
- [docs/AGENT-TEAMS.md](../../docs/AGENT-TEAMS.md) — the pod model (roles, scope, isolation)
