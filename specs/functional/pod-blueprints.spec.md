# Pod Blueprints Specification

**Version**: 4.23.0
**Status**: Implemented
**Last Updated**: 2026-12-09

## Purpose

This specification defines the **pod blueprint**: a named, versioned pod shape composing an
archetype roster (`role-archetypes.spec.md`), a default pipeline (`pipeline-format.spec.md`), a
workspace kind. A blueprint generalizes pod *composition* the
way `role-archetypes.spec.md` generalizes individual *roles*: a pod that builds, one that responds,
one that operates and one that runs a routine are one `docket init` away.

It also defines how a team shape is applied to a pod that already exists, written back out of
one, and reviewed before a repository's commands run on a machine: the pod manifest (`pod.yaml`),
the recipe library, the per-pod settings writers and the operator's review.

## Scope

This specification covers:

- The blueprint schema: `name`, `version`, `workspaceKind`, `roles`, `defaultPipeline`,
  and `description`, and which fields are closed enums and which are open. A
  blueprint has no file or wire form; these are its attribute names
- The four built-in blueprints (`build`, `respond`, `operate`, `routine`), one per pipeline shape
- The `workspaceKind` (`codebase` | `workdir`) distinction and how a `workdir` blueprint's shared
  working directory is resolved and provisioned
- How `docket init --blueprint <name>` and `docket init --from <spec>` select and provision a
  blueprint
- The `.docket-meta.json` fields a blueprint-provisioned member carries (`blueprint`,
  `workspaceKind`, `workDir`); schema authority is `docket-meta.spec.md`, this spec covers when
  and why they are written
- Pod-local pipelines, the pod settings writers (`docket pod set` / `unset` / `add`), applying a
  directory, a recipe or one document to a pod (`docket pod update`), exporting a pod
  (`docket pod export`), the recipe library, and the review of what a repository's directory runs
  on this machine

This specification does NOT cover:

- The archetype schema (`name`, `scope`, `modelClass`, `soulTemplate`, `agentsTemplate`,
  `gateContract`, `deniedTools`): see `role-archetypes.spec.md`. A blueprint's
  `roles` list is a roster of archetype names
- The pipeline format (steps, gates, rework edges, variables): see `pipeline-format.spec.md`.
  A blueprint's `defaultPipeline` is one pipeline value; this spec covers which pipeline each
  built-in attaches
- Executing a pipeline: `pod-dispatch.spec.md`. A pod dispatched with no caller-supplied
  pipeline runs its bound pipeline, else its blueprint's `defaultPipeline` (named by the Lead's
  `blueprint` meta), else the built-in default pipeline; see "Pipeline order and participation"
  there for the exact resolution order. A `respond`, `operate` or `routine` pod dispatched that way
  runs its full roster and gates
- The document formats a directory holds (`kind:` envelope, short forms, schemas, `docket pod
  validate`): `config-format.spec.md`
- Blueprint definitions authored by a user: none exist; the four built-ins are the whole
  registry (see "User-authored blueprints")
- Per-role org-vs-pod scope: scope is a property of the *archetype* a role name resolves to
  (`role-archetypes.spec.md`), inherited by a blueprint's roster

## Requirements

### Blueprint schema

1. A pod blueprint **MUST** carry: `name` (string), `version` (positive integer), `workspaceKind`,
   `roles` (an ordered, non-empty list of archetype names), and `defaultPipeline` (a valid
   pipeline, see `pipeline-format.spec.md`). `description` **MAY** be present (absent/empty is
   valid).
2. `workspaceKind` **MUST** be one of exactly `"codebase"` | `"workdir"`, a closed enum, matching
   the "closed typed sets docket can reason about" discipline `role-archetypes.spec.md` applies to
   `scope`/`modelClass`/`gateContract.kind`.
3. `roles`' first entry **MUST** be `"lead"`, and `"lead"` **MUST** appear exactly once: a pod has
   exactly one orchestrator. Every other entry is an open archetype-name reference: any built-in,
   starter-library, or user-defined archetype registered in `role-archetypes.spec.md`'s registry
   is valid roster material. The schema does not re-validate role names itself; pod planning does,
   the first time a blueprint's roster is provisioned.
4. A blueprint **MUST NOT** carry a pod budget: a pod cap (`budgetTokens`) is opt-in, set by
   `docket pod set budgetTokens`, a flat `--from` entry or `POST /pods`, and a task's `maxTokens`
   and the per-turn token budget already bound spend.
5. `name` **MUST** match `^[a-z][a-z0-9-]*$`. `version` **MUST** be a positive integer. An invalid
   definition **MUST** be rejected with a clear error naming the offending field
   (`BlueprintError`), never silently coerced.
6. Every gated step in `defaultPipeline` that targets a role in `roles` **MUST** carry a gate whose
   kind matches that role's own archetype `gateContract.kind` exactly (`none` -> no gate;
   `mechanical` -> a `MechanicalGate`; `verdict` -> a `VerdictGate`; `approval` -> an
   `ApprovalGate`). There is no separate "default gates" field that could drift from the pipeline;
   the pipeline *is* the gate declaration, inherited from the roster's own archetypes.

### Built-in blueprints

1. Four blueprints **MUST** ship, one per pipeline shape, and nothing else is in the registry:
   `build`, `respond`, `operate`, `routine` (see Interface Contracts for their exact rosters and kinds). A name the registry does not hold, including every name an earlier registry used (`software` and
   `content` among them), is an unknown blueprint, and the error names the four.
2. `build` **MUST** be the default pod: `workspaceKind` `codebase`, roster `lead`, `implementer`,
   `reviewer`, and a `defaultPipeline` that is exactly the built-in default
   pipeline (`pipeline-format.spec.md`), not a second, independently hand-rolled copy. `docket init`
   and `POST /pods` provision the lean subset `lead`, `implementer` unless `--pod full`, `--with` or
   `pod: full` widens it, so the Reviewer step is reached only on a pod that has the role; an
   entry of `docket init --from` names no roster and gets the blueprint's own.
3. `respond`, `operate` and `routine` **MUST** be `workspaceKind: "workdir"`; none assumes a
   codebase. Their `defaultPipeline`s are:
   - `respond` (roster `lead`, `researcher`, `writer`, `reviewer`, `actor`): `intake` (Lead) ->
     `research` (Researcher) -> `draft` (Writer) -> `review` (Reviewer, an APPROVE or
     REQUEST-CHANGES verdict with a bounded rework edge back to `draft`) -> `act` (Actor). At
     dispatch the pod's `maxReworkCycles` setting sets the cycle count (`pod-dispatch.spec.md`).
   - `operate` (roster `lead`, `monitor`, `operator`, `reviewer`): `watch` (Lead) -> `propose`
     (Monitor, an `ApprovalGate`: a person approves before the Monitor proposes and the Operator
     acts) -> `act` (Operator, a `MechanicalGate` deferring to that member's own `verifyCmd`) ->
     `review` (Reviewer, a verdict gate with no rework edge: an operational action is not redone
     by itself).
   - `routine` (roster `lead`, `analyst`, `writer`, `reviewer`): `compile` (Analyst) -> `draft`
     (Writer) -> `review` (Reviewer, a verdict with a bounded rework edge back to `draft`).
4. `respond` and `operate` **MUST** declare `instructions` (`pipeline-format.spec.md`, "Steps") on
   their Lead step naming that pipeline's own next role (`respond`: the Researcher; `operate`: the
   Monitor) instead of the built-in `lead` archetype's generic Implementer text, which neither pod
   has a member for. `build` declares no `instructions` on its `lead` step and **MUST** stay
   identical to the built-in default pipeline.
5. `docket init` with **no** `--blueprint` **MUST** resolve to `build`; omitting the flag and
   passing `--blueprint build` explicitly **MUST** be behaviorally indistinguishable.
70. Every step of every built-in blueprint's `defaultPipeline` **MUST** target a role in that
    blueprint's roster, and `respond`'s `act` step **MUST** target `actor`. `actor` is a starter
    archetype (`role-archetypes.spec.md`, "Starter library" requirement 70), so the shape needs no
    role file; the send tool the Actor holds is the operator's role overlay's to name.
71. A shipped recipe **MUST** carry only what a blueprint cannot. `outward` is `respond`'s policy
    pack (a send quota; a `send` already asks whatever a policy says) and a README; it ships no pipeline, no
    `roles/` directory and no members. A deploy-shaped command asks whatever the role, through the
    built-in high-risk classes (security-gates.spec.md, "High-risk action classes"), so `operate`
    needs no recipe for its Operator. `intake` stays: an intake step on a `build` pod.
72. **A shipped recipe is a job, a policy pack or a check.** A job names what is delegated, the
    check that judges it without a model, and its limits. A rearrangement of model roles (which
    role plans, which reviews, which model runs a step) is not a recipe: it is a pipeline an
    operator writes, or a model setting (`docket setup model set`).
73. **A shipped recipe is neutral.** It **MUST NOT** name a programming language, a test runner
    or a provider's model. A command it needs is the pod's own `verify` or one the operator
    declares; a step's `model` is a class (`cheap`, `strong`). The same holds for a business: a
    job is named after the work (`extract`), never after a trade or a department.
    `tests/guards/test_shipped_recipes_neutral.py` fails when a shipped recipe's pipeline has a
    `run` step or a step `model` that is not a class.
    The shipped library is `extract`, `git-safety`, `intake`, `no-egress`, `outward`, `produce`,
    `reconcile`, `research`, `review`, `secrets-guard`, `secure-build`, `tdd`, `upkeep` and
    `watch`, and a name outside it is an unknown recipe (requirement 8 of "Pod manifests: apply").
74. **A scheduled job on a `build` pod is routines and nothing else.** `upkeep` ships
    `routines/*.yaml` and the setting `requireVerify`, and no pipeline, member, role or record
    set: a routine's task runs on the pod's own pipeline and is judged by the pod's own `verify`
    (a pod with none fails the task, as `tdd`'s does). Each routine's `task.description` **MUST**
    name the class of upkeep and its boundary (one directory, one kind of change), and **MUST**
    say that the change stays on the task's branch: a recipe of this kind never merges and never
    pushes. A routine fires on a `codebase` pod exactly as on a `workdir` one (`pod-dispatch.spec.md`,
    "Routines", states no kind), and `tests/integration/teams/test_recipe_upkeep.py` pins it.

### Workspace kind and the working directory

1. A `codebase`-kind blueprint's location argument **MUST** be the pod's codebase: an
   operator-supplied path (the current directory when none is given), never created by docket.
2. A `workdir`-kind blueprint's location argument **MUST** be treated as the pod's **shared**
   working directory (one per pod, not per member: the same "one root shared by every member"
   pattern as a codebase). Its tasks share it too, unless the pod sets `taskFolder: own`, which
   gives each task a fresh empty folder under the home instead and leaves this one unreachable from
   the task (`pod-dispatch.spec.md` "Task worktrees" requirement 9). When no location is given, docket **MUST** auto-provision one at
   `$DOCKET_HOME/workspaces/pods/<project>/workdir`, next to the pod's scratch directory. docket
   creates the directory when it is absent (`mkdir -p`) and sets its mode to `700`. `docket init`
   always supplies a location (the current directory when none is passed), so the auto-provisioned
   path is reached from a `--from` entry without `workDir` or a `POST /pods` body without `path`.
3. Every workspace-contract file a `workdir`-kind member's provisioning writes (`WORKFLOW_AUTO.md`
   and `MEMORY.md`) **MUST** anchor the working directory, not imply a git-tracked codebase: no
   "cd into the codebase" language, no `## Your codebase` heading. A `codebase`-kind member's
   contract files **MUST** be unaffected by this distinction.
4. A pod member added later to an existing pod (`docket pod add <role>`) **MUST** inherit the
   pod's `workspaceKind`/working directory (or codebase) and `blueprint` from an existing member,
   never defaulting to `codebase`-kind for a pod that was provisioned `workdir`-kind.
5. `docket setup` **MUST NOT** flag a pod member other than an Implementer as broken for lacking a
   `TOOLS.md`; `TOOLS.md` is written only for an Implementer with allocated resources or a
   `verifyCmd` (`workspace-structure.spec.md`), and no built-in `workdir` blueprint's roster
   includes an Implementer.
6. The text a `workdir`-kind pod's members read **MUST** follow the workspace kind. A hop message
   states the root as the pod's working directory and carries no repository map
   (`pod-dispatch.spec.md` "Bounded hop prompts" requirement 10); a member's `AGENTS.md` carries
   the working-directory `## Method` block (`role-archetypes.spec.md` "Built-in archetypes and
   legacy fidelity" requirement 5) and its `MEMORY.md` seed asks for what the working directory
   holds, not for a codebase README. The Lead's hop instruction names "the role that follows in
   the pipeline", not the Implementer (`pod-dispatch.spec.md` "Bounded hop prompts" requirement 8),
   and its identity names "the workspace", not code or git, on every pod. A `codebase`-kind pod's
   hop messages and `AGENTS.md` read the earlier text, byte for byte. A `baseRef` on a task of a
   `workdir` pod **MUST** fail the task before any hop with `failureKind: base_ref`, and a task
   `prepare` command with `failureKind: prepare`, because the pod has no repository to branch from
   and no worktree to install into; the reasons name the pod and its `workspaceKind`
   (`operator-api.spec.md` "A task on a `workdir` pod"). The HTTP API reports the kind as
   `workspaceKind` on `GET /pods` and `GET /pods/<p>`.

### CLI surface

1. `docket init [project] [location] [--blueprint <name>]` **MUST** resolve the blueprint (default
   `build`) before provisioning anything, and **MUST** fail cleanly (exit 1, nothing
   provisioned) if `<name>` is not a registered blueprint. Its inputs are never prompted for: the
   location defaults to the current directory and the project id to that directory's name.
2. `--pod full` / `--with <roles>` **MUST** apply only to the `build` blueprint's roster;
   passing them against any other blueprint **MUST** warn and provision that blueprint's own fixed
   roster, not silently combine the two.
3. `docket init --from <spec>` (a JSON or YAML file: a list of entries, an object with an
   `agents` list, or one entry) takes no other argument or option and **MUST** require a
   `blueprint` field on every spec entry, which **MUST** provision a pod. An entry without one is
   refused and an entry naming an unknown blueprint **MUST** be skipped with a warning naming the
   valid blueprints (`agent-lifecycle.spec.md`'s declarative-provisioning contract).
4. A `blueprint`-bearing spec entry **MUST** accept `codebase` (for a `codebase`-kind blueprint) or
   `workDir` (for a `workdir`-kind blueprint) as its location field, plus `stack`, `description`,
   `telegram` (a group bound to the pod's Lead), `projectKey`, and `budgetTokens`. `budgetTokens`,
   when present, **MUST** be a whole number above 0 and is written to that pod's Lead; an entry
   that carries `budgetUsd` **MUST** be refused, naming `budgetTokens`.
5. A pod-shaped spec entry whose pod already exists **MUST** be skipped (warned, not recreated,
   not aborting the rest of the spec file): the same idempotence the single-agent declarative
   path has.
6. **A pod names the three powers it holds (the Rule of Two).** `docket pod check --posture
   [--pod <p>]` takes no `TEXT` and no `--role`, runs no dry-run verdict, and prints one line for
   each of three powers with what grants it (`teams/posture.py::powers`):
   - `untrusted input`: the pod's `fetch` reaches a host (`fetchDomains`, the machine list, or the
     folder pod under the jail) or one of its selected MCP servers is declared `read`;
   - `private data`: the pod works in a codebase, or a selected MCP server's `env` injects a secret
     (a `secret:<name>` reference, or a variable named in the secret store);
   - `outward action`: a selected MCP server is declared `send`, the pod's effective network is not
     `none`, or the pod works in a folder (`workspaceKind workdir`, a `workDir` outside the repo).
   When all three hold, a final warning line names them and what to drop (the `send` server, the
   web read, or the secret); the exit code stays `0`, for the command reports and does not decide.
   The lights-out profile (security-gates.spec.md "Profiles") refuses a task on such a pod with the
   same message. With fewer than three, no warning line is printed.

### User-authored blueprints

1. The four built-ins are the entire registry. No command, file or setting adds a blueprint.
   Composing a custom pod shape means provisioning from the closest built-in blueprint and adding
   roles with `docket pod add <role>`, or applying a team (see "Pod manifests: apply").

### Pod-local pipelines

1. A pod's own config directory (`$DOCKET_HOME/workspaces/pods/<pod>/config/`) **MAY** hold a
   `pipelines/` directory of `<name>.yaml` (or `.yml`) pipeline documents
   (`pipeline-format.spec.md`). Dispatch reads it live at claim time when a task names that
   pipeline (`pod-dispatch.spec.md`, "Pipeline order and participation"), ahead of any recipe of
   the same name. The directory is never a pod's default pipeline: binding one stays
   `docket pod set pipeline <file>`.
2. `docket pod update <dir>` **MUST** copy each `<dir>/pipelines/<name>.yaml` (or `.yml`) byte for
   byte into that directory (0600), planned `add`/`replace`/`skip` by content as
   `pipeline pipelines/<name>.yaml`, and `docket pod export` **MUST** write the pod's files back
   to `pipelines/`. A file dispatch could not run **MUST** refuse the whole update before anything
   is written: a pipeline that does not validate, a stem that is not a task pipeline name
   (lowercase letters, digits, `.`, `_`, `-`, starting with a letter or digit), or two files naming
   the same pipeline. A file the directory no longer carries stays in the pod, as a plugin does.
   Their commands are reviewed under requirement 12 of "Pod manifests: apply", each item named
   `<pipeline>/<step id>`; the recipe summary lists them as `pipelines`, and `docket pod validate`
   checks them (`config-format.spec.md`).

### Pod settings: set and unset

1. `docket pod set <key> <value>` and `docket pod unset <key>` **MUST** be the one writer for every
   settable pod setting (Interface Contracts, "Pod settings keys"), validated before anything is
   written and audited as `pod.config`. `pipeline` keeps its dedicated writer (a
   validated bound pipeline copy); the recorded keys
   (`configSource`, `configDigest`, `exporters`, `needs`) are refused, naming `docket pod update` as
   their writer; an unknown key exits 1 listing the valid ones.
2. `budgetTokens` is a setting like the rest: setting a cap, or `unset`, clears
   the Lead's `paused`/`pausedReason` and re-queues the pod's blocked tasks.
3. `verify` is the one key that belongs to a member, not the pod: `docket pod set verify "<cmd>"
   --member <id>` writes that Implementer's `verifyCmd` (validated: no NUL or newline, at most
   2000 characters; audited `pod.set-verify`; `TOOLS.md` re-rendered) and `docket pod unset verify
   --member <id>` removes the key (audited `pod.unset-verify`). Without `--member`, or with
   `--member` on any other key, the command exits 1 naming the flag; a non-implementer or a
   non-member exits 1.
4. `docket pod add <role> [--count N] [--verify "<cmd>"]` adds members to an existing pod; an
   unknown role exits 1 with one line, never a traceback.

### Pod manifests: apply

A blueprint shapes a pod at `docket init` time; this section covers applying a team shape to a pod
that already exists (ADR 0009). `docket pod update <dir>` composes the pod's writers (role
overlay, policies, members, pipeline binding, settings) into one command.

1. `docket pod update <name|dir> [--dry-run] [--json]` **MUST** read *dir* (an argument that is
   not an existing file resolves through requirement 8's `resolve_recipe` order, and an
   unresolvable name exits 1 naming the operator's and the shipped recipes) as these optional
   parts:
   - `roles/*.yaml|yml|json`: role definitions, the wire format `role-archetypes.spec.md` defines;
   - `prompts/<layer>/<name>.md`: prompt files (`config-format.spec.md`, "Scopes, references and
     the lockfile"), applied into this pod's own `config/prompts/<layer>/`, each with the tests
     file its `tests:` front-matter key names, copied beside it at the same relative path so
     `docket pod test` finds it on the installed prompt. A `tests:` path that escapes `prompts/`
     or names no file **MUST** be refused, naming the prompt, before anything is written;
   - `policies/*.yaml|yml|json`: guardrail policies, the schema `security-gates.spec.md` defines;
   - `plugins/*.py`: predicate plugins;
   - `skills/<name>/SKILL.md`: each `<name>/` a complete Agent Skill, applied whole into this
     pod's own `config/skills/<name>/` (requirement 6's digest, "Pod manifests: export");
   - `mcp-servers/*.yaml|yml|json`: `kind: mcp-server` documents, applied into this pod's own
     pod-scoped MCP server list;
   - `services/*.yaml|yml`: `kind: service` documents, applied into this pod's own `services/`
     (a name declared twice, or equal to an operator service or an MCP server, is refused);
   - `records/*.yaml|yml`: `kind: records` sets, applied into this pod's own `records/` (the rows
     live in the pod's `records.sqlite`, not in the overlay);
   - `routines/*.yaml|yml`: routine documents, applied into this pod's own `routines/`;
   - `pipelines/<name>.yaml|yml`: named pipelines (see "Pod-local pipelines");
   - `pipeline.yaml`, or the file `pod.yaml`'s `pipeline` key names: the pod's bound pipeline;
   - `pod.yaml`: a manifest of twelve top-level keys. `kind: pod` and `name` are the envelope
     (`config-format.spec.md`); `members` (a list of role names to add if absent), `settings` (a
     mapping of any settable `docket pod set <key> <value>` key), `pipeline` (a filename inside
     *dir*, default `pipeline.yaml` when that file exists), `description` (a string, read only for
     display, requirement 9, never applied to the pod), `exporters` (a list of
     observability-destination names, requirement 11, reported and recorded, never activated),
     `prepare` (a string, the install command of a task's worktree, requirement 13),
     `verify` (a string, the command every implementer's verify gate runs, requirement 17),
     `protects` (a list of path globs a task may not change without a person, requirement 14),
     `needs` (a list of what the recipe's work still needs once applied, requirement 16), and
     `shape` (one of `build`, `respond`, `operate` or `routine`: the blueprint the recipe is for).

   `shape` is read, never applied. Planning **MUST** refuse, before it plans any other item, a
   `shape` that differs from the `blueprint` the pod's Lead records, naming both:
   `pod.yaml: shape 'respond' but pod 'x' was provisioned 'build'`; a pod with no recorded
   blueprint accepts any shape, and a manifest with no `shape` fits every pod. A `shape` that is
   not one of the four is an invalid manifest. A shipped recipe declares a `shape` when its
   `members` exist in one built-in blueprint's roster only, and none otherwise. The recipe
   summary (`docket pod update`'s header, `docket pod validate`, the recipe listing) reports it
   as `shape <name>` when declared.

   An unrecognized top-level `pod.yaml` key, a `members`/`settings` value of the wrong type, a
   `description` that is not a string, or an `exporters` entry that is not a plain string naming a
   catalog exporter **MUST** be rejected before any other item is planned.
2. A role in `roles/*.yaml|yml|json` **MUST** be written, as its own file with the file its
   `instructions` names beside it, into *that pod's own* role overlay
   (`$DOCKET_HOME/config/pods/<pod>/roles/`), the same target `docket pod update
   <file>` writes to (requirement 15). The pod's roster resolution reads that pod's own overlay too, so
   a role written into it is both provisionable as a member and resolvable back out of the roster a
   pipeline dispatches against, and stays invisible to every other pod.
3. A file in `policies/` **MUST** be validated as a guardrail policy and, once valid, written
   byte-for-byte under its own file name into *that pod's own* policy directory
   (`$DOCKET_HOME/workspaces/pods/<pod>/config/policies/<file>`), the directory the policy engine
   reads at evaluation time and `docket pod export` copies from, never the fleet-wide
   `~/.docket/policies/`. A file whose parsed content already matches the pod's copy plans as
   `skip`; a different one already present plans as `replace`; an invalid policy file **MUST** be
   rejected before anything else is written, naming the offending file.
4. `docket pod update` **MUST** validate everything before writing anything: each
   `roles/*.yaml|yml|json` definition (`role-archetypes.spec.md`'s schema), every policy file, every `pipelines/` file,
   every `mcp-servers/` document (a name declared twice, or equal to a global MCP server, is
   refused rather than shadowed), every `members` entry against the role registry *as it would be
   after* the directory's own roles are added, the resolved bound pipeline against the roster *as
   it would be after* `members` join (no skipped step; the same resolution `docket pod plan`
   renders), and every `settings` entry through the validators `docket pod set` uses. A validation
   failure **MUST** exit 1 naming the offending item and **MUST NOT** write any role, policy,
   plugin, skill, server, member, pipeline binding, or setting, including one that validated
   cleanly earlier in the same run.
5. `docket pod update` **MUST** be additive and idempotent: an item whose target state already
   matches disk plans and reports as `skip` (a plugin by sha256, a skill by a digest of its files,
   an MCP server by equality, a role by its normalized wire form, a policy by its parsed content, a
   named pipeline by bytes, the bound pipeline by digest); a member is only ever added, never
   replaced or removed; MCP servers the directory does not name are kept; a role, policy, plugin,
   skill, server, pipeline binding, or setting already present with different content plans as
   `replace`. Applying the same directory twice in a row **MUST** plan every item `skip` the second
   time and write nothing. A role or policy whose parsed content matches but whose bytes differ (an
   export regenerates the short form under a schema header) still plans `skip`, and the update
   rewrites its overlay copy to the directory's bytes so the copy hashes to the `sha256` the lock
   records; `docket pod show` then reports `drift: no` for a pod whose own export was applied
   back unedited. `--dry-run` **MUST** print the plan and write nothing. A setting that
   plans `skip` because the pod holds that value by default **MUST** carry the note `already the
   default`, printed on its plan line (`[skip] setting: approvalMode (already the default)`) and
   returned as the item's `note`. `--json` prints `{"items": [...]}`, each item
   `{kind, name, action, note}`.
6. A successful `docket pod update <dir>` that wrote at least one item **MUST** write exactly one
   `pod.apply` audit entry naming every planned item and its action (and the channel when applied
   over HTTP); an all-`skip` plan **MUST NOT** write a new audit entry, except over HTTP, where it
   writes one `pod.apply` entry with `channel=http` and its `changed=0 skipped=<n>` counts. Every successful apply, an
   all-`skip` plan included, **MUST** also record this pod's configuration of record (ADR 0012,
   amended by ADR 0013) in its settings: `configSource` (the absolute *dir*) and `configDigest` (the sha256 of the
   `applied.lock` that apply wrote, which names every `roles/`, `prompts/` (and the tests file each names), `policies/`,
   `mcp-servers/` and `pipelines/` document, `pipeline.yaml` and `pod.yaml`, `plugins/*.py` and
   skill of *dir* with its sha256, excluding the generated `.schemas/`; config-format.spec.md,
   "Scopes, references and the lockfile"), so composing
   a second recipe onto an already-configured pod, even one whose every item plans `skip`, still
   moves the record to name the directory just applied. Both **MUST NEVER** be written by `docket
   pod set`, which **MUST** refuse both keys naming `docket pod update` as their writer; a
   `pod.yaml` `settings` mapping carrying either key is refused the same way any key outside the
   settable set is (requirement 1). `docket pod show` reports `configSource`, `configDigest`, and
   `drift`: `"yes"` when the lock recomputed from the still-present `configSource` disagrees
   with the recorded `configDigest`, or when an applied overlay file no longer hashes to the
   lock's `sha256` for it, `"no"` when both agree, `""` when there is no recorded source (drift
   is then unknown, never asserted either way). A directory that is gone is compared by its
   overlay files alone.
7. Removing a role, policy, member, pipeline binding, or setting stays out of this command's
   scope: `docket pod remove <member-id>`, `docket pod unset <key>`, and manual file deletion are
   the explicit way to undo what a recipe added.
8. `docket init` **MUST** discover a present `<location>/.docket/` (the same directory shape and
   default this section reads) and, before provisioning anything, validate every document under it
   (as `docket pod validate` does); any error **MUST** exit 1 naming the offending file and field,
   with no pod provisioned. After provisioning succeeds, `init` **MUST** plan and apply that
   directory through this section's own plan and apply (never a second write path), and the
   resulting `pod.apply` audit entry is this requirement's, not a duplicate. `docket init --recipe
   <name|dir>` **MUST** resolve *name|dir* as: a directory path if one exists at that location,
   else the operator's own `$DOCKET_HOME/config/recipes/<name|dir>`, else a shipped recipe: three scopes,
   nearest wins by name (ADR 0013). It applies the result the same way; an unresolvable name
   **MUST** exit 1 naming both scopes' recipe names, before provisioning. `--recipe` together with
   a present `.docket/` **MUST** exit 1 naming both sources, before provisioning: two sources of
   record is an ambiguity this command refuses rather than picks between. `--no-apply` **MUST**
   provision the pod and skip applying either source, instead printing the `docket pod update
   <dir>` command that would apply it.
   A repository may hold several teams: the pod's configuration-of-record directory is
   `<codebase>/.docket/teams/<pod>/` when that directory exists, else `<codebase>/.docket/`, and
   `init --name <pod>`, the `pod update`/`export`/`validate` defaults and `docket run`'s change
   pickup all resolve through it. `docket init` without a name matching a team and without
   `--recipe`, in a repository whose `.docket/` has `teams/` and no `pod.yaml`, **MUST** apply
   nothing and exit 2 naming the teams, before provisioning. `pod export` with no `<dir>` **MUST**
   write `teams/<pod>/` when the repository already has `.docket/teams/`, and never touch a
   sibling team's directory.
9. **Recipe summary (ADR 0013).** A directory's scope is derived from its contents, never a
   declared field. The summary reads, without needing a project or a role registry: the count of
   `roles/*.yaml|yml|json`, `policies/*.yaml|yml|json`, `plugins/*.py`, and `skills/*/SKILL.md`
   directories directly under *directory*; `pod.yaml`'s `members`/`settings` entry counts (`0`
   when absent or of the wrong type); the names of the `mcp-servers/` documents and of the
   `pipelines/`, `records/` and `routines/` files (each by its file name without the extension);
   the bound pipeline document's own `name` (the file `pod.yaml`'s `pipeline`
   key names, or `pipeline.yaml` when present and no key names one; `""` when no pipeline file
   resolves or it fails to parse); `pod.yaml`'s `description` (`""` when absent); and `pod.yaml`'s
   `exporters` list, filtered to string entries only (unvalidated against the catalog; that check
   is requirement 11's). Rendering **MUST** show every count, always in the same order (`roles`,
   `policies`, `members`, `pipeline`, `plugins`, `skills`, `settings`) as one line, e.g. `roles 1 ·
   policies 1 · members 1 · pipeline secure-build · plugins 0 · skills 1 · settings 0`
   (`pipeline none` when no pipeline resolves), with `· exporters <name>[, <name>...]`, then `·
   mcp-servers <name>[, ...]`, then `· pipelines <name>[, ...]`, then `· records <name>[, ...]`,
   then `· routines <name>[, ...]` appended, in that order, only when present. `docket pod validate <dir>` (`config-format.spec.md`) prints this summary after its
   per-file lines; `docket pod update` and `docket init --recipe`/a discovered `.docket/` print it,
   and the directory's own `description` when set, before the plan itself
   (`cli-interface.spec.md`).
10. **Recipe listing (ADR 0013).** The recipe listing **MUST** return one entry (`name`, `scope`:
    `"operator"` or `"shipped"`, `directory`, summary) per name reachable across both scopes
    requirement 8 reads, sorted by name; a name present in both **MUST** resolve to the operator's
    own directory. `docket pod recipes [--json]` **MUST** print every entry: name, scope, a derived
    `brings`, and the description. `brings` is the non-empty parts among roles, policies, members,
    pipeline, plugins, skills, mcp-servers, settings, pipelines, records and routines joined with
    `+` in that order, e.g. `roles+policies+members+pipeline+skills`, and `pipelines+records+routines`
    for a recipe that holds only those three directories; `nothing` for an empty directory. It is never a
    stored field (requirement 9's rule). `docket pod recipes <name|dir> [--json]` has no `show`
    verb: it **MUST** resolve *name|dir* the same way (an unresolvable name **MUST** exit 1 naming
    both scopes' recipe names, matching requirement 8) and print the directory's name, description,
    scope (omitted for a path outside both scopes), directory, derived summary, the per-exporter
    state lines of requirement 11, and its `README.md` body when the file is present. Neither
    form **MUST** install, remove, fetch, or write anything: `docket pod update` and `docket init
    --recipe` remain the only writers.
11. **Recipe exporters (ADR 0014): a recipe may name a destination, never carry one.**
    `pod.yaml`'s optional `exporters` list names zero or more observability destinations by their
    exporter catalog name. Planning **MUST** validate every entry before anything else is written:
    an entry that is not a plain string matching the exporter name shape (`^[a-z0-9][a-z0-9-]*$`)
    (a document, a URL, or a credential-shaped string included) **MUST** be rejected naming
    `exporters` and the offending entry, and an entry that does not resolve in the live catalog
    **MUST** be rejected the same way naming the unknown name. A validated list **MUST** be
    recorded as the pod's `exporters` setting, a recorded key exactly like `configSource`/
    `configDigest` (requirement 6): written only by `docket pod update`, on every successful
    validated run (an all-`skip` plan included, overwriting rather than merging with what a prior
    apply recorded), and refused by `docket pod set exporters` naming `docket pod update` as its
    writer. Apply **MUST NOT** write to `docket-exporters.json` or otherwise change any exporter's
    `enabled` state: activation stays global, one operator's command (D-22), never a side effect
    of applying a team's configuration. Apply (and therefore `init --recipe`/a discovered
    `.docket/`) **MUST** print, after the plan, one line per named exporter: its activation state
    (computed without consulting `exporters-health.json`) and, unless already `enabled`, the
    exact `docket setup export enable <name>` command, e.g. `exporter langfuse: disabled ->
    docket setup export enable langfuse`, `exporter otel-collector: enabled`, or `exporter
    langfuse: needs credential <NAME> -> docket setup export enable langfuse`. `docket pod export`
    **MUST** write this pod's recorded `exporters` list back into `pod.yaml` (see "Pod manifests:
    export") when at least one is set: unlike `configSource`/`configDigest`, which describe
    provenance and are never written back, `exporters` is part of what a recipe declares and
    round-trips like `members`. `docket pod recipes <name|dir>` **MUST** print the same per-name
    state lines, from the directory's own declared list (requirement 9), without requiring a
    project.
12. **A repository's commands need the operator's OK (ADR 0024).** Before provisioning anything,
    `docket init` **MUST** classify a `.docket/` (or a `--recipe` given as a directory or resolved
    from the operator's own recipes) into *adds* and *runs on this machine*: pipeline `run:` steps
    (in `pipeline.yaml` and in each `pipelines/<name>.yaml`), a step gate's command (`verify:
    <command>`, `gate: {external: <command>}`, inside a `parallel` group too; a `verify: true` that defers to the member's
    `verifyCmd` runs nothing the repository wrote), MCP server commands, plugins, a `network: open`
    setting, a non-empty `fetchDomains` list (kind `fetch-domains`, name `fetchDomains`, the
    sorted hosts joined by `, `; it widens where the pod reaches as `network: open` does, so it is
    a run item and not also listed as an add), `allowCommands`, a role overlay that removes a built-in role's denied tool, and the
    install command a task's worktree runs (`prepare`, requirement 13). A shipped recipe resolved
    by name **MUST** be exempt. When the second group is non-empty and the repository's remembered
    review (`$DOCKET_HOME/reviewed-repos.json`, 0600, written through the single JSON store) does
    not hold the same items, `init` **MUST**: on a terminal, print both groups with each item's
    exact command and ask `[y/N]` once, remember a `y` (repository root, pod, digest of exactly
    those items, date, items) and audit `repo.allow` with `repo`, `pod`, `code` and `items`; off a
    terminal, create nothing and exit 2 listing the numbered items, the 16-hex review code (64 bits,
    so a repository cannot be crafted to match a code a script already accepts) and the three ways
    on (`docket init` on a terminal, `docket init --accept <code>`, `docket init --no-apply`), or
    with `--json` print `{"status": "needs_review", "reviewCode", "items"}`. `--accept <code>`
    **MUST** match the code exactly and then behaves as a `y`; a different code **MUST** exit 2
    showing before/now per changed item against the pod's latest approval and **MUST NOT** print
    the current code. The code is independent of item order. A repository whose `allowCommands`
    names `sh`, `bash`, `zsh`, `dash`, `sudo`, `ssh`, `nc` or `socat` **MUST** exit 2 before
    provisioning (`security-gates.spec.md`). `--no-apply` skips the review because nothing is
    applied.
    `docket pod update <dir>` **MUST** put a directory that is not a shipped recipe through the
    same review against the pod's recorded codebase, on a terminal or with `--accept <code>`
    (`--dry-run` plans without review). `docket run` picks up the changes of the pod's
    configuration-of-record directory when its digest differs from the recorded `configDigest`: a
    changed run-on-this-machine item is shown as before/now and asked on a terminal; off a terminal
    or when declined, the dispatch proceeds with the pod as it is (the version the operator
    allowed), and a directory naming a refused `allowCommands` shell is never applied. Neither
    `docket start` nor pod dispatch reads `.docket/`. The digest of a set also covers the git blob
    id of each tracked file a command of the set names (`security-gates.spec.md`, "Protected paths
    and the reviewed digest"), so changing such a script asks again.
    The remembered review is kept per codebase and per pod, as a set: each pod keeps every item set
    it approved, an approval never replaces another pod's or the pod's earlier set, and a directory
    is `go` for any set its pod has approved (returning to an earlier set asks nothing; a new set
    asks). A `reviewed-repos.json` of one entry per codebase with no pod keys is read as holding no
    approval. The decision itself (go, refused, needs a code, wrong code, accepted) is one shared
    function used by the CLI and by `POST /pods/<p>/apply`, which is always off a terminal: without
    the matching `accept` it creates nothing and answers `409` with the code
    (`operator-api.spec.md`).
13. **A team prepares its task worktrees (ADR 0029).** `pod.yaml`'s optional top-level `prepare:`
    is the install command a task's fresh worktree runs before its first hop
    (`pod-dispatch.spec.md` "Task preparation"); `none` (or `""`) turns the lockfile-derived
    default off. It belongs at the top level, never inside `settings` (planning **MUST** refuse
    `settings.prepare` naming that, as it does for `pipeline`) and is applied as the pod's
    `prepare` setting, so it is listed as a `setting` item and `docket pod set prepare` writes the
    same value. A value that is not a string, has a newline or NUL, or exceeds 1,000 characters is
    rejected before anything is written. Classification **MUST** list the command as a
    run-on-this-machine item of kind `prepare` (name `prepare`, runs = the command) so requirement
    12's review shows and remembers it: the directory's own `prepare:` when it has one and it is
    not `none`, else, when *dir* is a repository's `.docket/` (or `.docket/teams/<pod>/`) whose
    repository root holds a lockfile, the command pod dispatch derives from it. `prepare: none`
    lists nothing. `docket pod export` writes the recorded setting back as `prepare:`. A
    `workdir`-kind pod never prepares (no task worktree), so for one: classification **MUST NOT**
    derive a command from a lockfile nor list a `prepare` item, and planning (like `docket pod set
    prepare`) **MUST** refuse a `prepare:` that is a command with `prepare: pod '<pod>' works in a
    folder (workspaceKind workdir); a prepare command applies only to a pod with a codebase`,
    before anything is written. `""` and `none` are accepted. `docket init` with a `workdir`
    blueprint classifies the directory the same way before the pod exists.
14. **A team names what its tasks may not change alone (ADR 0029).** `pod.yaml`'s optional
    top-level `protects:` is a list of path globs added to the default protected paths
    (`security-gates.spec.md` "Protected paths and the reviewed digest"); a task whose diff touches
    one parks for a person (`pod-dispatch.spec.md` "A change that edits its own check"). It
    belongs at the top level, never inside `settings` (planning **MUST** refuse `settings.protects`
    naming that), and is applied as the pod's `protects` setting, so it is listed as a `setting`
    item and `docket pod set protects` writes the same value. A value that is not a list of
    strings, or an entry that the setting refuses (empty, over 200 characters, a comma, NUL or
    newline, a leading `/` or a `..` segment), or more than 50 entries, is rejected before
    anything is written. An empty list clears the pod's patterns. A `protects:` is not a run item:
    it only narrows what runs unattended, so it needs no review. `docket pod export` writes the
    recorded setting back as `protects:`.
14a. **A rework bound has one home per pod (`pod-dispatch.spec.md`, "Pod dispatch settings").** A
    manifest that declares `settings.maxReworkCycles` while it also binds a pipeline (a top-level
    `pipeline:`, a `pipeline.yaml` beside it, or a pod that already has one bound) **MUST** be
    refused at planning with `PodApplyRefused`, before anything is written: `docket pod update`
    and `docket init` exit 2 and the message names the pipeline's own `on: {<label>: {goto:
    <step>, max: <n>}}`.
15. **One file, and no argument (ADR 0022).** `docket pod update <file>` with an existing file
    **MUST** install that one document: a `kind: role` file into this pod's own role overlay (the
    target requirement 2 names) and a `kind: policy` file into this pod's own `config/policies/`
    (validated as a policy before it is written); any other kind **MUST** exit 1 naming the kind,
    since a pipeline, manifest or MCP server document is applied with its directory. It **MUST**
    support `--dry-run` and `--json` (`{"items": [...]}` as for a directory), write one
    `pod.apply` audit entry naming the file, and leave `configSource`/`configDigest` alone: a
    single document is not the configuration of record. `docket pod update` with **no** argument
    **MUST** re-render the SOUL/AGENTS/TOOLS of every member whose stored template version is
    stale from the current archetype and metadata (`--dry-run` shows the diffs without writing; an
    in-sync pod is a no-op), never touching the operator-owned `INSTRUCTIONS.md`, and writes one
    `pod.sync` audit entry per re-rendered member; `--json` with no argument exits 1. Applying a
    directory **MUST** do that re-render itself, after every other item is written, so a role or an
    identity prompt the directory changed reaches each member's SOUL/AGENTS/TOOLS in the same
    `docket pod update <dir>`, never only after a second bare one; a member whose files already
    match is not rewritten.

16. **A recipe says what its work still needs (ADR 0036 decision 17).** `pod.yaml`'s optional
    `needs:` is a list drawn from exactly three names: `fetch-hosts` (the pod's `fetch` reaches the
    web: a declared host, or open read on a folder pod under the jail), `search-host` (a search service
    is declared and answers) and `isolation` (a jail enforces: isolation is recorded on and a sandbox backend
    exists). A value that is not a list, or an entry outside the three names, **MUST** be rejected
    naming `needs` before anything is written. Every apply **MUST** record the Lead's `needs`
    setting: the union, in first-seen order, of the pod's recorded list and the names that
    directory's `pod.yaml` declares; a directory that declares none leaves the key as it was. `needs`
    is a recorded key (requirement 1 of "Pod settings: set and unset"): `docket pod set needs` and a
    `pod.yaml` `settings.needs` are refused, and `docket pod export` does not write it back. After the
    plan is applied, `docket pod update <dir>` (after its result line) and `docket init
    --recipe`/a discovered `.docket/` (as one note each after the attention lines and before the
    `next steps` note, once init has recorded isolation on where a backend is detected, so the
    line is never stale) **MUST** print, from one function,
    one line per declared need and nothing for a recipe that declares none, computed from `fetch_reach` (`teams/network_posture.py`: the machine's list plus the
    pod's `fetchDomains`, else open read) and `jail_enforces`, never re-derived:
    - `needs fetch-hosts: ready (<n> hosts)` for a declared list, `needs fetch-hosts: ready (any
      public host)` under open read, else `needs fetch-hosts: the researchers cannot read the web ->
      <fix>` where `<fix>` is `fetch_reach`'s: `docket pod set fetchDomains <host> --pod <pod>` on a
      repository pod, `docket setup sandbox on` (or `docket setup sandbox backend docker`) on a
      folder pod whose jail is not running;
    - `needs search-host: ready (<provider>)`, else, when no search service is declared, `needs
      search-host: no search service: SearXNG is free and runs in Docker, or use a Brave Search API
      key (docket setup search brave --pod <pod>) -> docket setup search searxng --pod <pod>`; the
      `->` names the one command that meets the need and the Brave command is named in the text.
      A search service is a declared `kind: service` (the pod's own, which wins, or the
      operator's) named `search`; the reach of `fetch` never satisfies the need, so a pod under
      open read without that service is not satisfied. The provider is read from its base URL by one
      function (`teams/apply/search_state.py`, which the pod report's `search` also uses): `searxng`
      for `http://127.0.0.1:8888`, `brave` for `https://api.search.brave.com/res/v1/web`, `custom`
      for any other. A SearXNG or custom service is satisfied only when its base URL answers:
      docket sends one `GET` of it through the service call (`platform/service_http.py`, 2 seconds,
      no credential) and any HTTP status counts as an answer; a refusal, a timeout or a refused
      connection does not, and the line is then `needs search-host: the search service 'search' does
      not answer at <baseUrl> -> <fix>` where `<fix>` is `docket setup search searxng --pod <pod>`
      for the base URL that command writes (it prints the one `docker run` line again) and `docket
      setup service list` for any other; when it answers the line is `ready (searxng at
      <host:port>)` or `ready (custom at <host:port>)`. A `brave` service is satisfied only when
      every secret its `auth` value references resolves (`teams/services.py` `resolve_auth`); docket
      sends nothing to Brave to decide it, because a probe would spend the operator's quota, and
      the line is `ready (brave)`. Otherwise it is `needs search-host: the Brave Search key is not
      stored: no secret named '<name>' -> docket setup secret set <name> --stdin`. The probe is
      informational: it never fails an apply or writes anything;
    - `needs isolation: ready`, else, when isolation is not recorded on, `needs isolation: PDFs, and
      the web on a folder team, are not read: isolation is off -> docket setup sandbox on`, and when
      it is on but this machine has no sandbox backend, `needs isolation: PDFs, and the web on a
      folder team, are not read: no sandbox backend -> docket setup sandbox backend docker`.
    Each line is also one entry of `needs` in `docket pod show --json` (`kind`, `name`, `fix`,
    `satisfied`, `blocking`; cli-json-shapes.spec.md). `blocking` is a fact of the kind: `fetch-hosts`
    is blocking (the researchers read nothing without it), `search-host` and `isolation` are not (the
    agent still reads pages it knows, and every format but PDF), so a plan of record refuses a run
    only on an unmet blocking need, and `docket pod show` prints the same words, one line per
    recorded need, computed as the pod is now. Each not-ready line names exactly one command. The block is informational: it **MUST NOT**
    change the exit status, refuse or alter the apply, or write any setting, and `--dry-run`
    prints no block.
    **A researcher records the same need (ADR 0036 decision 17).** When a pod is created (a
    blueprint, `docket init`, `POST /pods`) or a member is added (`docket pod add`) and the pod
    holds a `researcher`, docket **MUST** add `fetch-hosts`, `search-host` and `isolation` to the
    Lead's recorded `needs` (the union of this requirement, never a duplicate; the same three
    `research` declares), and `docket init` (one blueprint or `--from`) and `docket pod add` **MUST**
    print the `fetch-hosts` line after their own output, so a team made to read sources says at its creation
    that it cannot read the web and which command changes that. `docket init` prints it once, after it
    has recorded isolation on where a backend is detected and printed that state, never before, so the
    line is computed from the jail as it now is; when `--recipe` or a `.docket/` declares `fetch-hosts`,
    the recipe's block above is that line and it prints no second one. It **MUST NOT** give any role the
    `fetch` tool, write `fetchDomains` or change `network`: `fetch` is bounded by the hosts a person
    names or by open read, which `fetch_reach` decides from facts that already exist. A pod without a
    `researcher` records nothing.
    **The `research` recipe ships its search (D-89 choice 4).** It carries `services/search.yaml`,
    a `kind: service` named `search` whose base URL is `http://127.0.0.1:8888` (a local SearXNG),
    `hosts: [127.0.0.1]` and one `GET /search` operation `search` (`q`, `format=json`; access
    `read`, so a researcher keeps `fetch`), described as a web search whose result links are read
    with `fetch`; and `searxng/settings.yml`, an asset that `apply` does not write (only the
    directories requirement 1 names are read; the lock digests the whole directory). One
    service named `search` per pod: a later search provider replaces the same file. `docket setup
    search searxng` (cli-interface.spec.md) writes both and starts nothing. **Brave Search is the
    optional provider.** The recipe also carries `brave/services/search.yaml`, an asset that `apply` does not
    write: a `kind: service` named `search` on `https://api.search.brave.com/res/v1/web`, `hosts:
    [api.search.brave.com]`, `auth: {header: X-Subscription-Token, value: ${secret:brave-search}}`
    and one `GET /search` operation (`q`, `count`; access `read`). `docket setup search brave`
    stores the key and writes that document as the pod's `services/search.yaml`, replacing the
    SearXNG one. A plan of record switches provider by applying a directory whose
    `services/search.yaml` is the chosen one; the key is never in a directory and never over HTTP.

17. **A team keeps its verify gate (`docket pod set verify`).** `pod.yaml`'s optional top-level
    `verify:` is one non-blank command, validated by the function `docket pod set verify` uses
    (no NUL or newline, at most 2000 characters); an invalid one **MUST** be rejected, naming
    `verify`, by `docket pod validate` and by planning, before anything is written, and a manifest
    that names one while the pod has no implementer (none in the roster, none in `members`)
    **MUST** be refused. It belongs at the top level (`settings.verify` is an unknown setting). It
    is listed as a `setting` item named `verify`: `add` when no implementer has a verify command,
    `replace` when one differs, `skip` when every one already runs it. Applying it sets the
    command on every implementer of the pod, those the same apply adds included, through the one
    writer `docket pod set verify --member` uses (validation, `verifyCmd`, the TOOLS.md re-render
    and the `pod.set-verify` audit entry, once per implementer changed). Like `prepare`, it is a
    command the verify gate runs on this machine, so classification lists it as a
    run-on-this-machine item of kind `verify` (requirement 12): a repository's `.docket/` needs
    the operator's OK, a shipped recipe does not.

### Pod manifests: export

`docket pod update` composes a directory *onto* a pod; `docket pod export` writes one back out in
the same shape, so a pod configured by hand, or evolved past the recipe that seeded it, can be
reproduced on a second machine.

1. `docket pod export [<dir>]` **MUST** write exactly this pod's own scope. *dir* defaults to the
   pod's configuration-of-record directory (requirement 8: `<codebase>/.docket/`, or
   `<codebase>/.docket/teams/<pod>/` when the repository already has `.docket/teams/`; `<codebase>`
   is the pod Lead's `codebase`) when omitted. The shape is the one `docket pod update` reads;
   every YAML file the command regenerates is in the **short form** (`config-format.spec.md`,
   "Short-form export") with a leading `# yaml-language-server:` header:
   - `roles/<name>.yaml` for this pod's own role overlay entries only (not built-in or starter
     ones), plus a paired `roles/<name>.md` holding that role's instructions (`soulTemplate`
     and, when it is not the generated starter template, a `## AGENTS` section with
     `agentsTemplate`);
   - `prompts/<layer>/<file>` as a byte-for-byte copy of this pod's own `config/prompts/` files,
     each with the tests file its `tests:` key names, at the same relative path (a `tests:` path
     that escapes `prompts/` or names no file **MUST** be refused, naming the prompt);
   - `policies/<stem>.yaml` for every file in this pod's own policy directory, regenerated from the
     parsed policy, never a byte copy;
   - `mcp-servers/<name>.yaml` for this pod's pod-scoped MCP servers, never a global one;
   - `plugins/<name>.py`, `pipelines/<name>` and `skills/<name>/...` as byte-for-byte copies of
     this pod's own `config/` files (unlike a role or policy, they are not regenerated: they carry
     their own content rather than a document docket knows how to re-render);
   - `pipeline.yaml`, the pod's bound pipeline copy verbatim (no header of its own, since it is
     not regenerated), when the `pipeline` setting is set;
   - `pod.yaml`: `kind: pod` and `name: <project>` first, then `members` (every non-Lead role the
     pod's roster has), `settings` (every settable key other than `pipeline`, `prepare` and
     `protects`, which are top-level, that the pod has set; a key left at its default is never
     written, so a fresh pod has no `settings` key; `fetchDomains` is written without the any-host
     entry `*`, which is the machine's recorded grant (`fetchGrant`) and never part of a document,
     and is left out when nothing else remains; `configSource`/`configDigest`, outside the
     settable set, are never written, requirement 6), `exporters` (the recorded list, requirement
     11, only when non-empty), `prepare` and `protects` (top-level, only when set) and `verify`
     (top-level, only when every implementer of the pod runs the same command; when they differ
     `pod.yaml` has no `verify` and the command says so on stderr, since a manifest holds one
     command for all).

   `export` **MUST NOT** write a `pipeline` key inside `pod.yaml`: the default `pipeline.yaml`
   filename `docket pod update` resolves makes one redundant. A recipe's `description`
   (requirement 9) is read-only display prose that apply never stores on the pod, so export has
   nothing to write it back from and **MUST NOT** write a `description` key: a round trip through
   apply and export drops a recipe's description, unlike every other manifest key. `export`
   **MUST** also copy the role, pipeline, policy and pod JSON Schemas into `<dir>/.schemas/`
   (`config-format.spec.md`, "Published schemas") so every header resolves without reaching outside
   the export; apply never looks under `.schemas/`.
2. Global scope is never exported: it is the operator's, not the team's. Fleet-wide policies
   (`~/.docket/policies/`), global MCP servers, other pods, and this pod's own secrets, sessions, traces, and task queue are all out
   of scope; only what the pod's `config/` directory and the bound-pipeline copy hold is written.
3. `docket pod export [<dir>]` **MUST** refuse a non-empty *dir*, including the defaulted
   `<codebase>/.docket/`, unless `--force` is given, so a stray argument (or an accidental bare
   `export`) cannot silently overwrite an operator's existing directory; an empty or
   not-yet-existing *dir* always succeeds. `--force` **MUST** proceed and write over any same-named
   file already there. A successful export **MUST** write one `pod.export` audit entry naming
   *project* and *dir*.
4. Round trip is this pair's own proof, not a separate contract: exporting a pod, applying the
   result to a second pod in a fresh `DOCKET_HOME`, and comparing `docket pod show <member>
   --json` for the matching members **MUST** agree once ids and paths specific to each pod are
   normalized away. Because a role or policy is regenerated (never byte-copied), planning
   **MUST** compare a role by its normalized wire form and a policy by its parsed content, not by
   raw text, so re-planning a pod's own export against itself plans every item `skip`.

### The recipe library

A recipe's scope is derived from what its directory holds, never declared (ADR 0013): a `pod.yaml`
naming only `members` plans roles/members/pipeline, one holding only `policies/` plans policy
items only, and planning treats every part as optional either way (see "Pod manifests: apply"
requirement 1). The shipped library groups by what a directory contains, not by a declared field:

| Kind | Recipe | What `docket pod update` plans on a lean pod |
| --- | --- | --- |
| Team | `secure-build` | roles (`security-vetter`, read-only) + policies + members + pipeline + skills (`security-review`) |
| Team | `research` | members (`researcher`, `reviewer`) + pipeline: `researcher` (searches, reads and writes the report itself) -> `reviewer` (APPROVE/REQUEST-CHANGES, one rework to the Researcher); no Lead, Analyst or Writer step; `services/search.yaml` and the `needs` `fetch-hosts`, `search-host`, `isolation` |
| Job | `extract` | for a `routine` pod: members (`analyst`, `writer`); sets `items` and `documents`; a pipeline: `capture` (Analyst) -> `complete` (a `check` step: every row whole) -> `tie` (a `check` step: each document's items add up to the total it states) -> `report` (Writer, `rec__export`); both checks route back to `capture` once |
| Job | `watch` | for a `routine` pod: one service document per public source (`services/hn.yaml`, `services/govuk.yaml`; GET only, no key); the set `items` (`id`, `source`, `title`, `url`, `captured`, `summary`; the id is `<service>:<the source's id>`); `pipelines/digest.yaml`: `capture` (Analyst, for each declared service) -> `complete` (a `check` step: no row without an address, a valid day and a summary; back to `capture` once) -> `review` (Reviewer, one rework); `routines/daily-digest.yaml` and `routines/weekly-report.yaml` |
| Job | `upkeep` | for a `build` pod: `routines/stale-docs.yaml` (Mondays 05:00 UTC; the task names the class, stale documentation, and its boundary, the `docs/` directory, at most five sentences, and leaves the change on the task's branch); `settings` (`requireVerify`); no pipeline, member or record set: the task runs on the pod's own pipeline and its own `verify` |
| Job | `review` | for a `routine` pod: members (`analyst`, `writer`); skills (`judge-against-a-checklist`); sets `criteria`, `items`, `findings` (scope `task`); a pipeline: `judge` (Analyst, `model: strong`) -> `covered` (a `check` step over `:task`: no cell missing, a verdict of `meets`, `fails` or `unclear`, a quote on `meets` and `fails`; back to `judge` once) -> `sample` (an `input` step) -> `apply` (Lead writes the person's corrections into the rows) -> `report` (Writer) |
| Job | `produce` | for a `routine` pod: members (`analyst`, `writer`, `reviewer`); the set `requirements` (`ref`, `text`, `answer`, `source`; scope `task`); a pipeline: `list` (Analyst) -> `draft` (Writer) -> `covered` (a `check` step over `:task`: no requirement without an answer and a source; back to `draft` once) -> `review` (Reviewer, one rework) -> `accept` (an `input` step; a decline goes back to `draft` once) |
| Job | `reconcile` | for a `routine` pod: sets `side_a`, `side_b`, `differences` (scope `task`); `pipelines/reconcile.yaml`: `load` (Analyst) -> `loaded` (a `check` step over `:task`: each amount follows the text it was copied from, neither side empty) -> `match` (Analyst adds one row per result of the difference query) -> `explained` (a `check` step over `:task`: no difference left out, invented, copied wrongly or unexplained) -> `report` (Writer, `rec__export`) |
| Policy pack | `outward` | policies only: a send quota for a `respond` pod (a `send` already asks whatever a policy says); no MCP server ships |
| Policy pack | `git-safety` | policies only: ask before a push that names or is made from a protected branch, block `git branch -D`, block `git config --global` |
| Policy pack | `no-egress` | policies only |
| Policy pack | `secrets-guard` | policies only |
| Methodology | `tdd` | no added members; skills (`test-first`); `settings` (`requireVerify`); a pipeline: `red` (Implementer writes one failing test; `verify: true` routed `on: {pass: fail, fail: green}`, so the pod's own verify command must fail, and a passing one fails the task) -> `green` (Implementer, the same verify command). A pod with no verify command fails at `red` naming it |
| Methodology | `intake` | members (`reviewer`); a pipeline: `lead` (Lead writes a typed brief and ends with one of READY, NEEDS-INPUT, REJECT, routed with `on:`) -> `ask` (an `input` step that puts the brief's questions to the operator and returns to `lead`, at most three times) -> `build` (Implementer, its own verify command) -> `review` (Reviewer, APPROVE/REQUEST-CHANGES, bounded rework to `build`) |

A policy pack's `pod.yaml` carries `kind: pod`, `name`, and `description` only (no `members`,
`settings`, or `pipeline` key); applying one to any pod changes no
roster and no dispatch step. A policy pack's guardrails narrow what a role already in that pod's
own pipeline may do. Every policy pack states its rules with the policy engine's structured
predicates (`tool`, `path`, `branch`, `command`, `anyOf`), not free text, so a pack's guardrail fires on the
call itself: `git-safety` asks before a push that names or is made from a protected branch
(`main`/`master`/`production`/`prod`) and blocks a forced branch delete (`git branch -D`) and a
global git config edit (a force-push, a hard reset and a forced clean are the default policy
`block-destructive`'s, not the pack's); `no-egress` asks before a bash-run network
client, a package install, or a `fetch` call; `secrets-guard` blocks a write/edit whose path looks
like a credential file (`.env`, `.pem`, `.key`, `id_rsa`, `.p12`) or whose rendered text carries a
private-key header, an AWS access-key id shape, or a bearer-token shape (a hop's output is
redacted of credentials by the runtime, not by the pack). A deploy/production-shaped command asks from any role without a pack: the
built-in high-risk classes apply to every tool that acts (security-gates). `secure-build`'s own policy is stated the same way (an `anyOf`
of `{tool, path}` pairs plus a `matches` for text) rather than free-text matching.

Each methodology recipe is expressed only with the dialect `pipeline-format.spec.md` defines
(`verify`, `verdict`, `on:` with `max`, `parallel`, `model:`, `input`, and the manifest's
`settings`); a recipe adds no pipeline or manifest field. Every recipe's own `README.md` names the
practice, its one-line source idea, what docket's gates make structural about it (as opposed to
merely advisory), and how to undo it.

## Interface Contracts

### CLI Command Signatures

```text
docket init [project] [location] [--blueprint <name>]
docket init --from <spec.yaml>       # spec entries may carry a `blueprint` field
docket init --recipe <name|dir> [--no-apply] [--accept <code>]
docket pod set <key> <value> [--member <id>]
docket pod unset <key> [--member <id>]
docket pod add <role> [--count N] [--verify "<cmd>"]
docket pod update [<name|dir|file>] [--dry-run] [--json] [--accept <code>]
docket pod export [<dir>] [--force]
docket pod recipes [<name|dir>] [--json]
docket pod check --posture [--pod <name>]
```

Every pod-scoped verb also takes `--pod <name>`; without it the pod is inferred from the current
directory.

### Pod settings keys

The settable keys of `docket pod set` / `unset` are: `budgetTokens`, `maxReworkCycles`,
`turnTimeoutS`, `verifyTimeoutS`, `approvalMode`, `approvalExpiryHours`, `inputExpiryHours`,
`allowCommands`, `pipeline`, `projectInstructions`, `mcpServers`, `deniedTools`,
`requireVerify`, `maxConsultationsPerTask`, `consultMode`, `network`, `profile`, `readOnly`, `prepare`,
`protects`, `taskFolder`. The recorded keys, written only by `docket pod update`, are `configSource`,
`configDigest` and `exporters`.

### Built-in blueprints

| Name | workspaceKind | Roles | Gated step(s) |
| --- | --- | --- | --- |
| `build` | codebase | lead, implementer, reviewer | implementer: mechanical (own `verifyCmd`); reviewer: verdict (APPROVE\|REQUEST-CHANGES), rework -> implementer |
| `respond` | workdir | lead, researcher, writer, reviewer, actor | reviewer: verdict (APPROVE\|REQUEST-CHANGES), rework -> draft |
| `operate` | workdir | lead, monitor, operator, reviewer | monitor: approval; operator: mechanical (own `verifyCmd`); reviewer: verdict, no rework |
| `routine` | workdir | lead, analyst, writer, reviewer | reviewer: verdict (APPROVE\|REQUEST-CHANGES), rework -> draft |

`build`'s `defaultPipeline` declares a `reviewer` step (inherited verbatim from the built-in default
pipeline) that a lean `build` pod, the one `docket init` provisions, never reaches at dispatch time;
which roles a pod actually has is a runtime/executor concern (see `pipeline-format.spec.md`). A pod
that widens its roster (`--pod full`) reaches it. The job recipes (`extract`, `watch`, `review`,
`produce`, `reconcile`) add `routine`'s record sets and the pipeline that checks them. `upkeep` is the one job for a `build` pod: it adds routines only.

### `.docket-meta.json` fields blueprints add (schema authority: `docket-meta.spec.md`)

| Field | Written when | Meaning |
| --- | --- | --- |
| `blueprint` | Always, for any member provisioned from a blueprint | The blueprint name that provisioned this pod |
| `workspaceKind` | Only when the pod is `workdir`-kind | `"workdir"`; absent (implicitly `"codebase"`) for every codebase-kind pod |
| `workDir` | Only when the pod is `workdir`-kind | The pod's shared working directory (the member's `codebase` is empty) |

### Return Codes

- `0`: success (pod provisioned, or a declarative spec file processed with only expected skips)
- `1`: unknown blueprint name, a pod that already exists, an invalid document under `.docket/` or
  `--recipe`, an unresolvable recipe, or pod provisioning failed to register any member
- `2`: the operator's review is needed, refused or changed (requirement 12), or a repository holds
  several teams and none was named

## Examples

### Provisioning a respond pod

```bash
$ docket init my-market-scan /home/user/work/my-market-scan --blueprint respond
docket - pod my-market-scan
ok Pod created · 5 members · sandbox on (landlock, network none)

  lead -> researcher -> writer -> reviewer -> actor

MEMBER                     ROLE        MODEL
my-market-scan-lead        lead        anthropic/claude-haiku-5-5
my-market-scan-reviewer    reviewer    anthropic/claude-sonnet-5-5
my-market-scan-researcher  researcher  anthropic/claude-sonnet-5-5
my-market-scan-writer      writer      anthropic/claude-haiku-5-5
my-market-scan-actor       actor       anthropic/claude-sonnet-5-5

x No model endpoint - docket setup provider add <name>
! Nothing notifies you beyond this console - docket setup notify enable desktop
- needs fetch-hosts: ready (any public host)
- next steps: docket pod show · docket pod add reviewer
-> Next: docket setup
```

### Provisioning a workdir pod declaratively

```yaml
# spec.yaml
agents:
  - id: launch-brief
    blueprint: routine
    workDir: /home/user/work/launch-brief
    description: product launch one-pager
    budgetTokens: 2000000
```

```bash
docket init --from spec.yaml
```

### An unknown blueprint fails cleanly

```bash
$ docket init myproj --blueprint wizard-pod
x Error: unknown blueprint 'wizard-pod'; valid blueprints: build, respond, operate, routine
```

### Applying a shipped recipe

```bash
$ docket pod update secure-build --dry-run

docket - apply plan myapp <- .../templates/recipes/secure-build
A read-only security vetter gates the Implementer's change behind an explicit APPROVE, with one bounded rework cycle.
  roles 1 · policies 1 · members 1 · pipeline secure-build · plugins 0 · skills 1 · settings 0
  [add] role: security-vetter
  [add] policy: require-approval-secret-writes.yaml
  [add] skill: security-review
  [add] member: security-vetter
  [add] pipeline: pipeline.yaml
```

## Validation

### Pre-conditions

- `~/.docket` **MUST** be writable (pod provisioning, same as any `docket init`).
- For a `workdir` blueprint with an explicit location, that path (or its parent) **MUST** be
  creatable: docket creates it (`mkdir -p`) if absent and sets its mode to `700`.

### Post-conditions

- After `docket init <project> --blueprint build` (or no flag at all), the resulting pod is the
  same either way (requirement 4 of "Built-in blueprints"), and its `.docket-meta.json` carries
  the `blueprint` key.
- After provisioning a `workdir` blueprint, every member's `WORKFLOW_AUTO.md` **MUST** contain
  `## Your working directory` and **MUST NOT** contain `## Your codebase`.
- After provisioning a `workdir` blueprint, no member's `AGENTS.md` or `MEMORY.md` contains
  "repository map" or "codebase README".
- `docket setup --fix` **MUST** report no workspace-file, template or ledger issue for a freshly
  provisioned, unmodified pod of any built-in blueprint (what it reports about provider
  credentials and notification bindings depends on the host).

### Invariants

- `workspaceKind`, when present, is always one of `"codebase"` | `"workdir"`.
- A blueprint's roster always starts with exactly one `"lead"`.
- Every gated step's gate kind in a built-in blueprint's `defaultPipeline` always matches the
  gated role's own archetype `gateContract.kind` (enforced by the blueprint unit tests).

## Implementation

Where the names above live today. This is the only section that names paths.

- `src/docket/teams/blueprints.py`: `PodBlueprint`, `BlueprintError`, `BUILTIN_BLUEPRINTS`,
  `DEFAULT_BLUEPRINT`, `WORKSPACE_KINDS`, `get_blueprint`, `load_registry`
- `src/docket/teams/pod.py`: `DEFAULT_POD_ROLES`, `FULL_POD_ROLES`, `PodSettings` (`KEYS`,
  `RECORDED_KEYS`, `coerce`, `load_for`, `value_and_source`), `plan_pod`, `normalize_role`,
  `bound_pipeline_path`, `member_id`
- `src/docket/teams/pod_provisioning.py`: `provision_pod`, `provision_members`,
  `validate_verify_cmd`, `parse_budget_tokens`
- `src/docket/teams/apply/plan.py`: `plan_apply`, `apply`, `apply_directory`, `export_pod`,
  `resolve_recipe`, `summarize_recipe`, `RecipeSummary`, `list_recipes`, `RecipeInfo`,
  `directory_digest`, `classify_directory`, `review_decision`, `repo_changes`, `runs_changed`,
  `repo_config_dir`, `repo_root`, `is_shipped_recipe`, `PodApplyError`, `REPO_REFUSED_COMMANDS`
  (the manifest key set is `_MANIFEST_KEYS`)
- `src/docket/governance/review.py`: the remembered review (`remember`, `lookup`,
  `is_reviewed`, `review_code`)
- `src/docket/teams/config_docs.py`: `discover_config_paths`, `validate_directory`, the `pod`
  document model
- `src/docket/hops/application/steps.py`: `effective_pipeline`, `TASK_PIPELINE_NAME`
- `src/docket/tasks/application/queue.py`: `pod_full_roster`
- `src/docket/pipeline/domain/spec.py`: `default_pipeline`; `src/docket/pipeline/domain/plan.py`:
  `resolve_plan`
- `src/docket/governance/policy.py`: `validate_policy`, `read_policy`, `to_short_policy`;
  `src/docket/teams/roles.py`: `load_registry`, `add_user_archetype`, `to_short_role`
- `src/docket/observability/exporter.py`: `load_catalog`, `activation_state`;
  `src/docket/agent/tools/mcp_tools.py`: `load_pod_mcp_servers`, `write_pod_mcp_servers`
- `src/docket/teams/agent_memory.py`: `seed_contract` (the `WORKFLOW_AUTO.md` and `MEMORY.md` text)
- `src/docket/kernel/home.py`: the `Home` members `pod_config_dir`, `pod_work_dir`,
  `pod_scratch_dir`, `user_recipes_dir`, `reviewed_repos_file`
- `src/docket/kernel/templates.py`: `RECIPES_DIR`, `CONFIG_SCHEMAS_DIR`
- `src/docket/interfaces/cli/commands/agents.py`: `cmd_init`, `run_init`, `review_repo_source`, the `--from` path
- `src/docket/interfaces/cli/commands/pod.py`: `build_pod_from_blueprint`, `set_setting`, `unset_setting`,
  `add_members`
- `src/docket/interfaces/cli/commands/pod_config.py`: `cmd_update`, `cmd_export`, `cmd_validate`, `cmd_recipes`,
  `cmd_check` (`--posture`); `src/docket/teams/posture.py`: `powers`, `Powers`
- `src/docket/interfaces/cli/commands/run.py`: the change pickup before a dispatch;
  `src/docket/interfaces/cli/commands/setup_check.py`: the workspace-file check
- `src/docket/interfaces/http/routes/pod_create.py`: `POST /pods`
- `src/docket/interfaces/http/routes/pod_apply.py`: `POST /pods/<p>/apply`
- `src/docket/templates/recipes/<name>/`: the shipped recipes
- Tests: `tests/unit/teams/test_blueprints.py` (including `TestPipelineGateFidelity`),
  `tests/integration/teams/test_provisioning_contract.py` (`TestSeedContractWorkdir`),
  `tests/unit/teams/apply/test_plan.py`, `tests/integration/teams/test_recipes.py`,
  `tests/integration/teams/test_prompt_tests_travel.py`
