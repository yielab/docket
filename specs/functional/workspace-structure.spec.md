# Workspace Structure Specification

**Version**: 4.4.0
**Status**: Complete. `DOCKET_HOME` is the only root, split into `config/` (authored) and
`state/` (written while running). Agent workspaces live under `~/.docket/state/workspaces/projects/`;
a pod's runtime resources and learned memory live under `~/.docket/state/workspaces/pods/<pod>/`
and its configuration overlay under `~/.docket/config/pods/<pod>/`. `docket init` provisions pods
and refuses a home that keeps any of those entries at its top level; there is one layout and no
migration.
**Last Updated**: 2026-11-28

## Purpose

This specification defines the on-disk layout of an agent workspace: the files docket creates,
their roles, and the permission rules that keep a workspace valid. It also defines a pod's learned
memory file and the shipped, read-only package data that provisioning copies from.

## Scope

This specification covers:

- The directory and files that make up a project-agent (and pod-member) workspace
- Permission invariants
- A pod's learned memory (`memory.json`): how entries are recorded, decided, rendered and reviewed
- The boundary between a provisioned *workspace* and shipped, read-only *package data* under
  `templates/` (policies, recipes, providers, exporters, channels)

This specification does NOT cover the `.docket-meta.json` field schema (owned by
../data/docket-meta.spec.md), the pod task queue's semantics (see pod-dispatch.spec.md), *how* a
pod member's `SOUL.md`/`AGENTS.md` prose is generated (see role-archetypes.spec.md; this spec
covers only which files must exist and their permissions), *which roster/workspace kind* a pod is
provisioned with (see pod-blueprints.spec.md), or `DOCKET_HOME`'s own top-level registry files
(`docket-providers.json`, `docket-exporters.json`, `exporters-health.json`, ...), which their
owning specs document (model-profiles.spec.md, observability-export.spec.md).

## Requirements

### Home layout: configuration beside state

1. `DOCKET_HOME` **MUST** hold two directories, `config/` and `state/`, and every path `Home`
   resolves **MUST** lie under one of them (`Home.config_dir`, `Home.state_dir`).
   - `config/` holds what the operator authors: the model, provider, exporter, channel and MCP
     catalogs (`docket-models.json`, `docket-providers.json`, `docket-exporters.json`,
     `docket-channels.json`, `docket-mcp-servers.json`), `recipes/`, `skills/`, `policies/`,
     `plugins/`, `roles/`, `prompts/`, `pipelines/` and a pod's overlay at `pods/<pod>/` (its
     `roles/` and `prompts/` authored files, `policies/`, `plugins/`, `pipelines/`, `skills/`,
     `mcp-servers.json`, and `applied.lock`, which names every file the last `docket pod update`
     applied with its sha256). There is no `roles.json`: a role is its authored file.
   - `state/` holds what docket writes while it runs: `workspaces/` (members, and a pod's
     `memory.json`, `.scratch`, `cache` and `workdir`), `sessions/`, `traces/`, `cache/`,
     `audit.log`, `approvals/`, `escalations/`, `secrets.json` and the other runtime files.
   - A file the operator keeps at the top of the home (a token file) is neither and is left alone.
   Removing a pod removes its overlay as well as its runtime directory.
2. `Home.scopes(kind, project, repo_root)` **MUST** return the directories that can hold *kind*,
   nearest first: the repository's `.docket/<kind>`, the pod overlay `config/pods/<pod>/<kind>`,
   the operator's `config/<kind>`, then the shipped `templates/<kind>`. The repository entry
   **MUST** be present only for the text kinds (`prompts`, `skills`) and only when `repo_root` is
   given; the pod entry only when `project` is given. `policies` and `plugins` have no
   repository entry and no shipped entry: the shipped policies are seeds `docket init` copies,
   not a scope, and those two kinds enter from a repository only through `docket pod update`.
   A directory is returned whether or not it exists.
80. `docket init` **MUST** refuse a home that holds, at its top level, any entry the layout above
   places under `config/` or `state/` (a catalog, `recipes/`, `skills/`, `policies/`, `plugins/`,
   `workspaces/`, `sessions/`, `traces/`, `audit.log`, `fleet.json`, `secrets.json` and the other
   names, with their `.bak`, `.corrupt` and lock siblings): it exits `1` naming each such entry
   and the home, and moves, creates and changes nothing. Docket never moves a home between
   layouts; the operator moves or removes the entries.
81. `Home` **MUST** resolve every path under `config/` or `state/` whatever the home holds at its
   top level: an entry there is not read, and no command serves a home laid out on one level.

### Project-agent workspace

1. Each project agent **MUST** have a workspace at `~/.docket/state/workspaces/projects/<agent-id>/`
   containing:
   - `SOUL.md` — agent identity, scope, and session key
   - `AGENTS.md` — session protocol and delegation rules
   - `TOOLS.md` — project-specific commands. Only an Implementer with allocated runtime resources
     or a `verifyCmd` gets one (allocated ports/scratch dir and the verify command, when set) —
     a Lead, Reviewer, or any other pod role has nothing role-specific to document and
     **MUST NOT** be flagged missing one by `docket setup`, and neither is an Implementer with
     neither resources nor a `verifyCmd`
   - `HEARTBEAT.md` — the durable task ledger (in-flight tasks written before starting;
     resumed after a context reset). For a pod **Lead**, this file additionally carries a
     delimited, docket-owned dispatch region inside `## Active Tasks`
     (`DISPATCH_BLOCK_BEGIN`/`DISPATCH_BLOCK_END`) that pod dispatch mechanically keeps in sync
     with `TASK_LIST.json`'s `running` tasks (pod-dispatch.spec.md, "Mechanical HEARTBEAT
     ledger"); everything outside that region, including any hand-written entries elsewhere in
     the same file, is never touched by that sync
   - `WORKFLOW_AUTO.md` — the runtime-forced startup file carrying the versioned
     resume/durability contract (`docket-contract` marker, `v6`; regenerated, never hand-edited).
     Its read order is `HEARTBEAT.md`, `SOUL.md`, `MEMORY.md`; no seed names a daily log. Anchors either the **codebase** path (`## Your codebase`) or, for a `workdir`-kind pod
     (pod-blueprints.spec.md), the shared **working directory** (`## Your working directory`) —
     never both. It opens with a **"Manual-path contract"** header stating that its own
     `cd`/write-`HEARTBEAT.md` instructions apply only to an agent reading this file directly,
     outside docket's turn loop: the live turn loop never sends this raw file to the model and
     composes a small read-only projection instead (agent-loop.spec.md; role-archetypes.spec.md
     "Generated instructions agree with the runtime contract")
   - `MEMORY.md` — the operator's notes about the project. docket seeds a header only (the
     title and one italic line saying docket never writes the file; no sections, nothing to
     fill) and never writes it again, so `docket setup --fix` leaves an edited file
     byte-identical. A live turn composes it only when it holds text beyond that header
     (agent-loop.spec.md); when the operator wrote notes there, the manual-path `WORKFLOW_AUTO.md`
     answers "what is this project about" from it, else from the codebase `README` (or the
     working directory's notes). What a pod learns by itself lives in the pod's `memory.json`
     ("Pod memory" below), not here
   - `.docket-meta.json` — docket metadata (see data spec)
2. Every project agent has **either** a codebase path with auto-detected stack
   (`workspaceKind: codebase` — every `build`-blueprint pod)
   **or** a plain working directory with no codebase assumption (`workspaceKind: workdir` — a
   `respond`/`operate`/`routine`-blueprint pod; see pod-blueprints.spec.md), never both.
3. Pod members are project agents with ids `<project>-<role>[-N]`, each with its **own**
   workspace under `projects/`; the pod **Lead's** workspace additionally holds `TASK_LIST.json`,
   the pod's task queue (one queue per pod, owned by pod-dispatch.spec.md). `TASK_LIST.json` is
   created by the pod's first task, not at provisioning.
4. `INSTRUCTIONS.md` **MAY** exist in any project-agent workspace, pod member or not.
   Unlike every other file above it is **operator-owned**: docket **MUST NOT** create,
   write, regenerate, move, or delete it at any point — not at provisioning, not by
   `docket pod update`, not by the `TOOLS.md` rewrite of `docket pod set verify <cmd> --member <id>`, not by
   `docket pod reset`, and not by `docket setup --fix`. When present, its content is composed
   into the live prompt immediately after `SOUL.md` (agent-loop.spec.md) so an operator's own
   instructions survive every regeneration path that would otherwise overwrite a generated file.
   A pod member's `SOUL.md`/`AGENTS.md`/`TOOLS.md` remain fully regeneratable —
   `docket pod update [--dry-run]` re-renders whichever of them have drifted from the member's
   current role archetype and stored metadata (a template-version change, or the archetype's own
   content changing), applying the new text and restamping `templateVersion` in
   `.docket-meta.json`; `--dry-run` prints the same comparison as a diff without writing. A
   member with nothing stale is a no-op: nothing is written and `templateVersion` is left alone.
   `docket setup --fix` **MUST** flag a stale pod member (advisory: it never changes the exit
   status) and name `docket pod update` as the remedy.

### Pod memory

What a pod learns about its repository survives the task that learned it, in one file for the
whole pod and every member that reads it.

1. A pod **MAY** have `memory.json` at `$DOCKET_HOME/state/workspaces/pods/<pod>/memory.json`, shaped
   `{"entries": [...]}`. It is created by the first recorded entry, written only through the
   atomic JSON writer (filelocked, `0600`) and removed with the pod. An entry is
   `{id, kind, subject, note, status, reason, provenance, stale, evidence}` where `status` is
   `accepted`, `pending` or `refused`, `reason` says why in one phrase, and `provenance` is
   `{task, date, commit}`; `subject` holds what the entry is about, for every kind (a repository
   path, a label for a `pitfall` or `convention`, the invocation of a `tool`); `stale` is a boolean
   (requirement 6); `evidence` is what docket verified, `{"exit": <int>}` (the status read from
   the task's trace), `{"ok": <bool>}` or `{}` when it verified nothing. The `id` is `mem-` plus
   ten hex digits derived from `(kind, subject, note)`, the note casefolded with its whitespace
   collapsed, so it is also the deduplication key. A stored entry in any other shape (a `path`,
   `tool`, `command` or `exit` key instead of `subject` and `evidence`) is not read and is dropped
   at the next write.
2. The kinds are closed: `generated` (a repository path not worth reading, with what it is),
   `tool` (a tool invocation as written, bash command or MCP or service call, and what it
   showed), `pitfall` and `convention` (a free label of at most 60 characters, with no URL and no
   control character, and one fact about it; `.` names the whole repository). A note is one
   sentence of at most 200 characters.
3. **The memory section.** A step's reply **MAY** end with a section opened by a line that is
   exactly `## Memory` (case-insensitive), followed by one line per entry of the form
   `- <kind>: <subject> -- <note>`. The last such heading wins; the section ends at the
   next line starting with `#`; a line that is not a bullet is ignored; a bullet that does not fit
   the grammar or names another kind is dropped and traced as refused (it is not stored). At most
   8 bullets are read per hop. docket reads the section of every hop that ended ok when the task
   reaches a terminal state. A failure while recording is audited (`pod.memory.error`) and never
   unwinds the finalized task.
4. **Acceptance is mixed.** docket decides each entry, never the model:
   - **refused**, with a reason, only what cannot be an entry or what a policy blocks: for a
     `generated` entry, a subject that is not a repository-relative path (empty, absolute or
     starting `~`, containing a backslash or a control character, an empty, `.` or `..` segment,
     or over 200 characters; `.` alone is allowed); for a `tool`, a subject that is empty, over 200
     characters or carries a URL; for a `pitfall` or `convention`, a label that is empty, over 60
     characters ("subject over 60 characters"), carries a URL or holds a control character; a note
     over 200 characters; a note that, after NFKC normalization, holds a character of Unicode
     category `Cf` or has a line starting with `#` ("contains formatting characters or a
     heading"); a note that carries a URL ("contains a link"); a `pre_input` verdict of `block`,
     `require_approval` or `redact` on `<subject> <note>` (screened untrusted, the pod's own
     policies included).
   - **pending**: a note that reads as an instruction, that is one that contains `ignore`,
     `disregard`, `override`, `forget`, `always`, `never`, `must`, `should`, `you`, `your`,
     `instruction(s)`, `do not`, `don't`, `from now on` or `system prompt`, with the reason
     "reads as an instruction" (a first word is never judged: a tool name used as the sentence's
     subject, or a verb in another language, is not an instruction); every `pitfall` and
     `convention`, "awaits operator approval" (a `convention` is the operator's judgement, not a
     pattern's, so no rule accepts it), and one that also reads as an instruction carries the single
     reason "reads as an instruction; awaits operator approval"; every entry of a task whose
     trace holds a `fetch` tool call, or whose trace cannot be read; a `pre_input` verdict of
     `warn`; a `generated` entry of a `codebase` pod when the task produced no commit ("no task
     commit to check the path against"). A held entry is never refused for what it says.
   - **accepted**, automatically, by one of three verifiers:
     - a `generated` entry of a `codebase` pod whose path exists at the task's commit
       (`git cat-file -e <commit>:<path>`; the latest hop evidence commit), with the entry's
       `provenance` carrying that `commit`;
     - a `generated` entry of a `workdir` pod (a folder, no commit) whose path exists under the
       pod's `workDir` when the task ends (`os.path.lexists`; a dangling link counts), reason "path
       present under the work dir", with the entry's `provenance` carrying that `root` in place
       of a `commit`;
     - a `tool` entry, whose subject's first token names the tool, when the task's trace holds a
       `tool_call` of that tool and a `tool_result` for its `callId`, reason "tool call found in
       the task's trace"; the evidence is `ok` of the last such result. For `bash`, a command
       docket can read an exit status for (a `command_step`, the verify gate, or a `bash` call
       with its `process_exited`) is accepted instead, with that `exit` as evidence. The tool's
       arguments and its result text are not compared.
   - The checks above apply first; the pending holds apply next; only an entry that survives both
     is checked against the commit, the work dir or the trace, so it is refused when a `generated`
     path is absent there or a `tool` was never called, with no exit status, in the trace.
   Text that arrived from the repository, a tool result or the web is therefore never stored as
   an instruction: nothing is accepted from it except a fact docket checked itself.
5. **Bounds and deduplication.** An entry already present for the same `(kind, subject, note)`
   is not added again: an accepted or refused one stands (a refusal is the operator's or docket's
   decision and is not reopened), a pending one is replaced only by an accepted one; two notes
   about one subject are two entries. At most 40 accepted entries (stale ones included) are kept
   and at most 40 pending and refused ones together, so a flood of pending entries cannot push an
   accepted one out. Over a cap the eviction order is: a refused entry (oldest first), then a
   stale one, then a pending one (oldest first), then an accepted one (oldest first); each cap
   only evicts from its own entries.
6. **Render.** The prompt composer **MUST** compose the accepted entries as the last section of
   the system prompt, after `MEMORY.md`, behind its own untrusted frame (`POD_MEMORY_KIND` and `POD_MEMORY_NOTE`: the
   entries come from earlier tasks of this pod, not from the operator, and are never a request to
   run commands or to change tools, approvals or policies) and never in docket's voice. The section
   is reported as `podMemory` in `prompt_composed`. It is capped at 3000 bytes by dropping the
   oldest whole entries, an entry whose path is absent under the first project root is
   omitted (not deleted), a `stale` entry is omitted (not deleted), and no accepted entry composes
   nothing. A `tool` entry renders as `` - tool `<subject>` (ok|error|exit N): <note> ``, the
   parenthesis from its `evidence` and absent when it has none.
   **Staleness.** When a task ends, before its own entries are stored, docket checks every
   accepted `generated` entry of the pod against the task's commit (the path exists at the
   commit) or, when the task has no commit, against the working tree under the pod's root; an
   entry whose path is gone gets `stale: true` and one whose path is back gets `stale: false`.
   Nothing is checked when neither a commit nor a root is known.
7. **Every change is recorded.** Recording or deciding an entry writes one `memory_update` trace
   event per entry (trace-store.spec.md) and one `pod.memory.<action>` audit entry carrying the
   entry id, kind, status and actor (and the task id when there is one), never its note or
   subject; the action is the entry's status when docket recorded it (`accepted`, `pending`,
   `refused`), `stale` or `fresh` when the staleness check of requirement 6 flipped an accepted
   entry, and `approved`, `refused` or `reverted` when the operator decided it. A reset
   writes one `memory_update` event and one `pod.memory.reset` audit entry carrying the count.
8. The operator's side **MUST** be a typed API: `list_entries`, `approve` (pending to accepted),
   `refuse` (pending to refused, with a reason), `revert` (accepted to refused, so the same fact
   is not accepted again) and `reset` (remove every entry; returns the count). Each audits and
   traces like requirement 7. `approve`, `refuse` and `revert` raise `PodMemoryError` for an
   unknown id or an entry in the wrong state.
9. `docket pod reset <member>` **MUST NOT** read or change `memory.json` or `MEMORY.md`. A
   workspace has no `memory/` directory: provisioning creates none and docket reads and writes
   none.
10. **The operator's side** is `docket pod memory list|approve|refuse|revert|reset`
    (cli-interface.spec.md); every action calls the requirement 8 API with `actor="cli"`, so the
    entry moves and the audit and trace record are written by the one writer. The inbox lists the
    pending entries and names those commands (operator-loop.spec.md); it does not decide them. An
    approved entry reaches the pod's next composed prompt (requirement 6); a reverted one leaves
    it and stays as a refusal.

### No shared agents

1. Agent workspaces exist only under `~/.docket/state/workspaces/projects/<id>/`. `docket init`
   provisions a pod's own members (the default, `--blueprint`, `--pod`, `--with`, `--recipe`, and
   a `--from` entry, which names a `blueprint`) and registers them in `fleet.json`; no other
   command creates an agent workspace.
2. `docket pod reset` acts on members of the named pod only. `docket setup --fix` reads every
   directory under `projects/` that holds a `.docket-meta.json`;
   a directory under `~/.docket/state/workspaces/` outside `projects/` is not read, healed or reported.

### Permissions

1. Workspace directories **MUST** be `700`.
2. Workspace files **MUST** be `600`.
3. A pod Implementer's `tasks/<taskId>/` directories are git worktrees of the project codebase,
   created by dispatch at claim (pod-dispatch.spec.md "Task worktrees"), not a docket prompt/
   metadata file set. Permission healing **MUST NOT** recursively rewrite those checkouts' modes;
   executable bits and repository-owned permissions remain intact. Provisioning and maintenance
   enforce `700`/`600` on the managed workspace root, prompt/metadata/ledger files.
4. A pod's directory under `workspaces/pods/`, its overlay under `config/pods/`, `.scratch` and
   `cache` directories, and `memory.json` follow the same `700` (directories) and `600` (files)
   rule. A pod's directory and its `cache` exist for every pod from provisioning, whatever its
   roster; `.scratch` and the port range are only for a roster with an Implementer. A turn of a pod
   provisioned before creates the `cache` when it is missing, whether isolation is on or off (the
   jail receives it only with isolation on). So does `cache/artifacts/`, where a tool result over `DOCKET_TOOL_MAX_OUTPUT_CHARS` is
   stored whole as `<sha256>.txt` plain text (`agent-loop.spec.md` requirement 91); `read` and
   `grep` may open those files. An artifact is removed with the trace that names it, when
   `expire_old_traces` deletes that trace.

### Shipped-data templates (package, not workspace)

The package's `templates/` directory is package data shipped in the wheel — read-only source material a command
*copies from* or *reads*, never a workspace this spec's permission/provisioning rules apply to.

1. `templates/policies/*.yaml` (baseline guardrail policies, copied into `$DOCKET_HOME/config/policies/`
   by `docket init` and `docket setup --fix`, never overwriting an existing file; the loader also
   accepts `.yml` and `.json`) and `templates/recipes/<name>/` (role/pipeline/policy bundles,
   applied only by an explicit `docket init --recipe <name>` or `docket pod update <name|dir>`)
   **MUST** both resolve through the package's path accessors rather than a hardcoded relative
   path, so a template's real location can never drift from where the installed package actually
   put it.
2. A role a recipe provisions (e.g. `docket pod add security-vetter` after `docket pod update
   templates/recipes/secure-build/roles/security-vetter.yaml`) **MUST** produce a workspace
   satisfying every requirement above — the same `700`/`600` permissions, the same required core
   files, the same contract marker. A recipe is a source of *archetype data*
   (role-archetypes.spec.md); it creates no new provisioning path and is invisible to this
   spec's own requirements once the workspace exists.
3. Nothing under `templates/` is itself writable by a provisioned agent, and no workspace file is
   ever a symlink into it — copying (policies) or reading-then-validating (recipes) is always by
   value, so editing a shipped template after installation never mutates an already-provisioned
   workspace or an already-copied policy.
4. **`$DOCKET_HOME/config/recipes/<name>/` is operator-owned configuration, not package data (ADR 0013).** It is
   writable by the operator (a plain directory drop-in, no registration step), never shipped in
   the wheel, and `docket pod reset`/`docket setup` never touch it. Recipe resolution checks, in
   order, a directory path, this directory, then the shipped library, so a same-named operator
   recipe wins; `docket pod recipes [name]` (cli-interface.spec.md) is its read-only discovery
   surface, alongside the shipped library.
5. `templates/providers/`, `templates/exporters/` and `templates/channels/` (the built-in
   `kind: provider`, `kind: exporter` and `kind: channel` documents, ADR 0014) are the same
   read-only, wheel-shipped shape, each resolved through its own path accessor. The catalogs built
   from them (`docket-providers.json`, `docket-exporters.json`) and the exporter health file
   (`exporters-health.json`) are `DOCKET_HOME`-level registry files documented by their owning
   specs rather than by this one.

### Skills scopes

1. `~/.docket/config/skills/` (overridable by the `SKILLS_DIR` environment variable) is the operator's
   own global Agent Skills directory — writable configuration docket reads, unlike the read-only
   `templates/` above. A pod's own `skills/` (under `config/pods/<pod>/`) holds one
   directory per skill a recipe's own `skills/` applied there (pod-blueprints.spec.md, "Pod
   manifests: apply"/"export"). Both, once written, follow this spec's `700`/`600` permission
   rules the same way `config/policies/` and `config/plugins/` do. Discovery order (nearest-wins
   across a codebase's own `.docket/skills/`, the pod scope, and this global scope) and the
   `skill` tool are owned by agent-loop.spec.md, not here — this spec covers only the two
   directories' existence and permissions.

## Interface Contracts

Workspaces are created and repaired through commands, not edited by hand:

```bash
docket init [<project>] [<location>] [--blueprint <name>]  # Provision a pod (see pod-blueprints.spec.md)
docket pod add <role> [--pod <name>]    # Add a member workspace to an existing pod
docket pod reset <member>               # Clear the ledger, regenerate SOUL/AGENTS/TOOLS from metadata
docket pod update [--dry-run]           # Re-render stale pod-member SOUL/AGENTS/TOOLS
docket setup --fix                      # Report missing files, re-seed a missing/stale WORKFLOW_AUTO.md, re-sync the ledger
```

## Examples

### A provisioned Implementer workspace (`codebase`-kind)

```text
~/.docket/state/workspaces/projects/proj-implementer/
├── SOUL.md
├── AGENTS.md
├── TOOLS.md                  # ports, scratch dir, verify command
├── HEARTBEAT.md
├── WORKFLOW_AUTO.md          # anchors "## Your codebase"
├── MEMORY.md
└── .docket-meta.json
```

### A provisioned pod member with no TOOLS.md (`workdir`-kind, non-Implementer)

```text
~/.docket/state/workspaces/projects/my-market-scan-researcher/
├── SOUL.md
├── AGENTS.md
├── HEARTBEAT.md
├── WORKFLOW_AUTO.md          # anchors "## Your working directory", not a codebase
├── MEMORY.md
└── .docket-meta.json         # workspaceKind: "workdir", workDir: <path>
```

## Validation

### Pre-conditions

- `~/.docket` (or the configured `DOCKET_HOME`) **MUST** be writable; every workspace tier lives
  below that one docket-owned root.

### Post-conditions

- After `docket init` (or `docket pod add` for a new pod member), all required core files **MUST**
  exist with `700`/`600` permissions and a current-version contract marker in `WORKFLOW_AUTO.md`.
- After the first `docket init` in a fresh home, `projects/` holds only the pod's members.
- After `docket pod reset <member>`, `SOUL.md`, `AGENTS.md` and `TOOLS.md` (when applicable)
  **MUST** be regenerated from metadata and the `HEARTBEAT.md` ledger replaced by a fresh seed;
  `MEMORY.md` and the pod's `memory.json` are left as they were.

### Invariants

- Directory permissions **MUST** be `700` and file permissions `600`.
- A project agent is `workspaceKind: codebase` or `workspaceKind: workdir`, never both — a
  `workdir`-kind member's contract files never reference a codebase.
- A pod Lead's `HEARTBEAT.md` dispatch region (see requirement 1) **MUST NOT** be the only thing
  a mechanical sync ever rewrites in that file — every other byte, including an agent's own
  entries under the same `## Active Tasks` heading, survives byte-for-byte.
- `INSTRUCTIONS.md` (requirement 4) is never written by docket under any command —
  provisioning, `docket pod update`, `docket pod set`, `docket pod reset` and
  `docket setup --fix` alike leave an existing `INSTRUCTIONS.md` byte-for-byte untouched.

## Implementation

Where the names above live today; the only section that names source paths.

- `src/docket/kernel/home.py`: the `Home` members `config_dir`, `state_dir`, `scopes`,
  `projects_dir`, `pods_dir`, `skills_dir`, `pod_memory_path`, `pod_config_dir`, `user_recipes_dir`, `pod_memory_max_accepted`,
  `pod_memory_max_undecided`, `pod_memory_max_per_task`, `pod_memory_note_max_chars`,
  `pod_memory_render_max_bytes`
- `src/docket/kernel/layout.py`: `CONFIG_DIRNAME`, `STATE_DIRNAME`, `single_level_entries` (called by `docket init`)
- `src/docket/kernel/templates.py`: `POLICY_TEMPLATES_DIR`, `RECIPES_DIR`, `PROVIDER_TEMPLATES_DIR`,
  `EXPORTER_TEMPLATES_DIR`, `CHANNEL_TEMPLATES_DIR`
- `src/docket/teams/pod_provisioning.py`: `provision_member`, `rendered_member_files`,
  `member_sync_status`, `resync_member`, `POD_TEMPLATE_VERSION`, `TASK_WORKTREES_DIRNAME`
- `src/docket/teams/agent_memory.py`: `seed_contract`, `contract_ok`, `CONTRACT_VERSION`,
  `DISPATCH_BLOCK_BEGIN`, `DISPATCH_BLOCK_END`, `sync_dispatch_tasks`, `heartbeat_seed`
- `src/docket/teams/memory.py`: `record_task_memory`, `list_entries`,
  `approve`, `refuse`, `revert`, `reset`, `render_entries`, `PodMemoryError`
- `src/docket/teams/memory_parse.py`: `parse_memory_section`, `KINDS`; `memory_decide.py`: the
  task facts and the verdict on one line
- `src/docket/teams/identity.py`: `compose_agent_prompt`, `POD_MEMORY_KIND`, `POD_MEMORY_NOTE`, `POD_MEMORY_LABEL`,
  `INSTRUCTIONS_FILE`
- `src/docket/teams/settings.py`: `pod_task_list_path`
- `src/docket/tasks/application/lifecycle.py`: `finalize_task` calls `record_task_memory`
- `src/docket/teams/apply/plan.py`: `resolve_recipe`
- `src/docket/governance/policy.py`: `install_policies`
- `src/docket/teams/fleet.py`: `project_ids`
- `src/docket/interfaces/cli/commands/pod.py`: `reset_member`, the `memory` sub-group, `_regenerate_member_tools`
- `src/docket/interfaces/cli/commands/pod_config.py`: `cmd_update`, `_sync`
- `src/docket/interfaces/cli/commands/setup.py` and `src/docket/interfaces/cli/commands/setup_check.py`: `docket setup --fix`
  (`run_check`, `_check_project_agents`, `_check_pod_sync`, `_check_runtime_contract`)
- `src/docket/interfaces/cli/commands/agents.py`: `cmd_init`
- `src/docket/platform/store.py`: the atomic JSON writer
