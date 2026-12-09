from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, ClassVar, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator
from pydantic import ValidationError as _PydanticValidationError

from docket.governance import security as _security
from docket.governance.audit import audit_log
from docket.kernel import clock as _clock
from docket.kernel import protected_paths as _protected
from docket.kernel import text as _text
from docket.kernel.errors import InvalidInput
from docket.kernel.home import current_home
from docket.platform import read_json, write_json
from docket.teams import fleet as _fleet
from docket.teams import mcp_servers as _mcp_servers
from docket.teams import roles as _archetypes
from docket.teams.models import WorkspaceKind
from docket.teams.pod import member_id
from docket.teams.workspace import prepare as _prepare


class PodSettingsError(InvalidInput):
    """A pod setting's value is invalid: bad type, out of range, or unknown key."""


def is_explicit(project: str, key: str) -> bool:
    """Whether the pod's Lead meta carries *key* itself. A loaded ``PodSettings`` always holds a
    value (the field default), so only the raw stored key tells a choice from its absence."""
    return bool(_fleet.meta_get(member_id(project, "lead"), key, ""))


def workspace_kind(project: str) -> WorkspaceKind:
    """Whether *project* works in a codebase or in a folder: the kind its Lead's metadata records
    (every member shares it), ``codebase`` when it records none."""
    raw = _fleet.meta_get(member_id(project, "lead"), "workspaceKind", "")
    return WorkspaceKind(raw or WorkspaceKind.codebase)


def task_folder_is_own(project: str) -> bool:
    """Whether *project* gives each task its own folder: its Lead's stored ``taskFolder`` is
    ``own``. Not a validation: a malformed value reads as ``shared`` here and is refused where the
    settings are loaded."""
    return str(_fleet.meta_get(member_id(project, "lead"), "taskFolder", "")).strip() == "own"


def memory_is_off(project: str) -> bool:
    """Whether *project* keeps no memory across tasks: its Lead's stored ``memory`` is ``off``.
    Not a validation: a malformed value reads as ``on`` here and is refused where the settings are
    loaded."""
    return str(_fleet.meta_get(member_id(project, "lead"), "memory", "")).strip().lower() == "off"


def is_task_folder(project: str, worktree_dir: str) -> bool:
    """Whether *worktree_dir*, a task's recorded worktree directory, is the task's own folder: a
    folder pod records one only for ``taskFolder: own``, every other worktree is a git checkout."""
    return bool(project and worktree_dir) and workspace_kind(project) == WorkspaceKind.workdir


def in_a_folder(project: str) -> str:
    """The clause every refusal of a ``workdir`` pod opens with."""
    return f"pod {project!r} works in a folder (workspaceKind {WorkspaceKind.workdir})"


# The scope `effective_network` reports for a pod the operator widened past a machine at `none`.
POD_GRANT_SCOPE = "pod-grant"
NETWORK_GRANT_KEY = "networkGrant"
NETWORK_GRANT_REACH = "this pod's `bash`, `run:` steps, checks and MCP servers can reach any host"
NETWORK_GRANT_SKIPPED = (
    "never applied from a repository: only `docket pod set network open --widen` records it"
)


# A pod's `fetch` reads the hosts it declares (`fetchDomains`); the any-host entry `*` is readable
# only beside the operator's recorded yes, `fetchGrant`, which `grant_fetch_any` writes.
FETCH_ANY = "*"
FETCH_GRANT_KEY = "fetchGrant"
FETCH_GRANT_REACH = "this pod's `fetch` can read any public host"
FETCH_DOMAINS_WIDEN_FIRST = (
    "only `docket pod set fetchDomains '*' --widen` writes the any-host entry `*`"
)
_FETCH_HOST = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$")


# The dollar cap this key was: refused wherever it still arrives, naming its replacement.
BUDGET_USD_KEY = "budgetUsd"
BUDGET_USD_REFUSAL = (
    "budgetUsd was replaced by budgetTokens, a whole number of counted tokens above 0 "
    "(docket pod set budgetTokens <n>)"
)


def _parse_grant(value: Any) -> str:
    """A recorded yes in its stored form, the JSON text of ``{"at", "by"}``; anything else is
    unreadable settings."""
    if value in (None, ""):
        return ""
    try:
        doc = json.loads(value) if isinstance(value, str) else value
    except ValueError:
        doc = None
    if not isinstance(doc, dict) or not all(
        isinstance(doc.get(k), str) and doc[k].strip() for k in ("at", "by")
    ):
        raise InvalidInput("must be an object with a date 'at' and an operator 'by'")
    return json.dumps({"at": doc["at"], "by": doc["by"]}, sort_keys=True)


# The recorded yeses, stored as objects: read from the Lead's file, not through ``meta_get``.
_GRANT_KEYS = (NETWORK_GRANT_KEY, FETCH_GRANT_KEY)

# alias -> attribute, so the CLI and dispatch never hardcode a second copy of
# this mapping next to PodSettings.KEYS.
_SETTING_FIELD_BY_ALIAS: dict[str, str] = {
    "budgetTokens": "budget_tokens",
    "budgetWindow": "budget_window",
    "maxReworkCycles": "max_rework_cycles",
    "turnTimeoutS": "turn_timeout_s",
    "verifyTimeoutS": "verify_timeout_s",
    "approvalMode": "approval_mode",
    "approvalExpiryHours": "approval_expiry_hours",
    "inputExpiryHours": "input_expiry_hours",
    "allowCommands": "allow_commands",
    "pipeline": "pipeline",
    "projectInstructions": "project_instructions",
    "mcpServers": "mcp_servers",
    "deniedTools": "denied_tools",
    "requireVerify": "require_verify",
    "maxConsultationsPerTask": "max_consultations_per_task",
    "consultMode": "consult_mode",
    "network": "network",
    "profile": "profile",
    "readOnly": "read_only",
    "prepare": "prepare",
    "protects": "protects",
    "fetchDomains": "fetch_domains",
    "taskFolder": "task_folder",
    "memory": "memory",
}

# allowCommands validation: no path segment, no shell metacharacter -- this is
# the same charset a bare basename can use, nothing that could resolve to a
# different binary or escape the allowlist check it feeds.
_INVALID_BIN_NAME_CHARS = re.compile(r"[^A-Za-z0-9_.+-]")
# Opaque/scope-changing shell names: allowlisting these would let a pod
# smuggle an arbitrary binary in behind a name docket cannot statically
# classify, the same reason classify_command keeps them off SAFE_BINS.
_OPAQUE_COMMAND_NAMES: frozenset[str] = frozenset({"eval", "exec", "source", ".", "export"})


# What a refused `maxReworkCycles` says. A bound pipeline carries its own rework bound on the step
# that routes back, so the pod-wide setting would be accepted and ignored; the CLI (`pod set`) and
# the apply planner (`pod.yaml`) refuse it with this one message.
REWORK_BOUND_BY_PIPELINE = (
    "maxReworkCycles has no effect while a pipeline is bound: the pipeline bounds its own "
    "rework with `on: {<label>: {goto: <step>, max: <n>}}` on the step that routes back"
)


# Typed, validated view over the pod Lead's dispatch-configuration meta keys
# (budgetTokens/maxReworkCycles/turnTimeoutS/verifyTimeoutS -- see
# specs/data/docket-meta.spec.md). A missing/blank meta key uses the field
# default below, but a *present, malformed* stored value is never silently
# replaced by it: ``load_for``/``coerce`` raise ``PodSettingsError`` naming the
# key instead, and teams/settings.py's readers let that propagate, so a bad
# stored value refuses dispatch rather than guessing at one. A later pod
# setting (approvalMode, pipeline, allowCommands) adds a field plus a
# ``KEYS``/alias entry here, never a second reader.
class PodSettings(BaseModel):
    """One pod's dispatch-config settings, validated from the Lead's meta."""

    model_config = ConfigDict(populate_by_name=True)

    # The pod's cap on counted tokens (input minus cache reads, plus output); ``None`` = no cap.
    budget_tokens: int | None = Field(None, alias="budgetTokens", gt=0)
    # The span ``budgetTokens`` is counted over: every token the pod ever spent ('none'), or the
    # UTC days since today's midnight ('day') or this Monday's ('week').
    budget_window: Literal["none", "day", "week"] = Field("none", alias="budgetWindow")
    max_rework_cycles: int = Field(1, alias="maxReworkCycles", ge=0)
    turn_timeout_s: int | None = Field(None, alias="turnTimeoutS", gt=0)
    verify_timeout_s: int | None = Field(None, alias="verifyTimeoutS", gt=0)
    # Whether an unattended hop waits on an `ask` verdict (today's behavior,
    # byte-identical), parks it durably for a human to resolve later, or
    # refuses it at once -- threaded into the hop's tool env as
    # DOCKET_APPROVAL_MODE (see hops/application/compose.py's `_compose_hop` and
    # agent/tools/registry.py's `ToolContext.approval_mode`). The field default stays
    # "wait" (export/apply round-trips and goldens depend on it); "unset" --
    # which caller-scoped default applies (ADR 0016 SS2) -- is detected from
    # whether the Lead's meta carries this key at all
    # (teams/settings.py's `pod_approval_mode_is_set`), never from this value.
    approval_mode: Literal["wait", "park", "refuse"] = Field("wait", alias="approvalMode")
    # Hours a park-mode approval record stays live before the fail-closed
    # sweep denies it (hops/application/compose.py's `_compose_hop`, which stamps each
    # parked call's own `expiresAt`).
    approval_expiry_hours: int = Field(24, alias="approvalExpiryHours", ge=1)
    # Hours an `input` step's unanswered question stays live before it is
    # tagged `blockedReason: "input_expired"` (read by a later execution card;
    # unused by dispatch until then).
    input_expiry_hours: int = Field(72, alias="inputExpiryHours", ge=1)
    allow_commands: tuple[str, ...] = Field((), alias="allowCommands")
    # sha256 hex digest of the docket-owned bound-pipeline copy in the Lead's workspace
    # (``bound_pipeline_path``) -- never the operator's original file path. Set only by
    # ``docket pod set pipeline <file>``, which validates the file and
    # writes the copy before this ever gets written (see hops/application/steps.py's
    # ``_blueprint_pipeline``, which verifies the copy still hashes to this value).
    pipeline: str | None = Field(None, alias="pipeline", pattern=r"^[0-9a-f]{64}$")
    # Relative paths (comma-joined in storage, like allowCommands) inside this pod's
    # codebase root, composed into a turn's system prompt right after INSTRUCTIONS.md
    # (teams/identity.py's opt-in section) -- the AGENTS.md/CLAUDE.md convention, but
    # never auto-discovered: unset (the default) composes byte-identically to today.
    # Validated here (not at codebase-resolution time) so a path that could only ever
    # escape the root -- absolute, home-relative, or containing a ".." segment -- is
    # refused at `set`, before this pod even has a resolved codebase root to check it
    # against; a plain `coerce` is enough because that check needs no filesystem
    # access, unlike `pipeline`'s dedicated CLI path (which must read and plan an
    # operator file).
    project_instructions: tuple[str, ...] = Field((), alias="projectInstructions")

    # This pod's own selection from the shared MCP server catalog
    # (agent/tools/mcp_tools.py::load_mcp_servers()). ``None`` (the default, and every
    # pod before this field existed) means "every configured server" -- today's
    # behavior, unchanged. A non-empty tuple names the exhaustive subset this
    # pod's turns load; hops/application/driver_support.py::_load_mcp_tools is the
    # sole reader (see its docstring for the live-turn refusal this feeds).
    # Validated against the *live* catalog at `set` time (below) -- not merely
    # syntactically -- because an unconfigured server name here is always a
    # mistake, unlike allowCommands/projectInstructions, whose validity does not
    # depend on any other docket-owned store.
    mcp_servers: tuple[str, ...] | None = Field(None, alias="mcpServers")
    # Built-in tool names this pod's every role additionally denies, unioned with
    # each role's own `denied_tools` by `teams.roles.registry_for_role` (see
    # role-archetypes.spec.md's "Per-role tool sets" requirement 7). Validated
    # against the same known tool-name universe `denied_tools` narrowing already
    # keys off (`teams.roles.BUILTIN_TOOL_KINDS`), so a typo is refused at
    # `set` instead of silently doing nothing at dispatch time.
    denied_tools: tuple[str, ...] = Field((), alias="deniedTools")

    # Whether an Implementer's unset verifyCmd (no verification gate) is
    # treated as skippable (the default, false) or as a required failure
    # (true). When true and verifyCmd is unset, the task fails with a
    # clear reason instead of silently advancing.
    require_verify: bool = Field(False, alias="requireVerify")
    # How many `consult` questions one task's turn may ask (tasks/application/consult.py); 0 disables.
    max_consultations_per_task: int = Field(3, alias="maxConsultationsPerTask", ge=0)
    # What a dispatch hop's `consult` does: 'park' waits for a person; 'decide' applies the model's
    # own recommendation in the turn (tasks/application/consult.py). `lights-out` requires 'decide'.
    consult_mode: Literal["park", "decide"] = Field("park", alias="consultMode")

    # 'open' (the default: follow the global mode, itself 'none' unless granted) or 'none': cut this pod's jailed tool calls
    # off the network. It only ever narrows -- see ``effective_network``.
    network: str = Field("open", alias="network")

    # '' (every machine read-only jail grant), 'none', or the comma-joined grants this pod keeps.
    # It only ever narrows: ``coerce`` refuses a path the machine has not granted.
    read_only: str = Field("", alias="readOnly")

    # The install command a task's fresh worktree runs before its first hop (teams/workspace/prepare.py);
    # 'none' turns preparation off and '' leaves the choice to the worktree's lockfile.
    prepare: str = Field("", alias="prepare")

    # Globs a task may not change without a person (teams/workspace/protected_paths.py); they add to the
    # defaults and never remove one. Comma-joined in storage, like allowCommands.
    protects: tuple[str, ...] = Field((), alias="protects")

    # 'attended' (the default) or 'lights-out' (hops/gates/profile.py): a pod may only move toward
    # stricter than the fleet's recorded profile -- ``coerce`` refuses a weaker write.
    profile: str = Field("attended", alias="profile")

    # Where this pod's team came from (ADR 0012): the absolute directory `teams.apply.plan.apply`
    # last applied, and a sha256 fingerprint of that directory's contents at that moment
    # (`teams.apply.plan.directory_digest`). Written only by `apply`, right after a plan that
    # wrote at least one item -- never by `docket pod set` (see `RECORDED_KEYS`) and
    # never carried in a `pod.yaml` `settings` mapping, since both are refused the same way any
    # key outside `KEYS` already is. `docket pod show` recomputes the digest
    # against the still-present directory to report drift.
    config_source: str = Field("", alias="configSource")
    config_digest: str = Field("", alias="configDigest", pattern=r"^(|[0-9a-f]{64})$")

    # Which observability destinations (`observability.exporter.load_catalog()` names) this pod's last
    # applied recipe named (ADR 0014 rule 7) -- recorded by `teams.apply.plan.apply`, exactly like
    # `configSource`/`configDigest` above, and never configurable directly (`pod set
    # exporters` is refused the same way). Names are already validated against the live catalog
    # by `plan_apply` before this is ever stored, so no catalog dependency is added here.
    exporters: tuple[str, ...] = Field((), alias="exporters")

    # What the applied recipes said their work needs (`teams.apply.needs`): need names, comma-joined
    # in storage like `protects`, in first-seen order. Recorded by `teams.apply.write.apply` as the
    # union of the pod's list and each applied directory's `pod.yaml` `needs`; never settable.
    needs: tuple[str, ...] = Field((), alias="needs")

    # The operator's recorded yes that widens this pod past a machine at network `none`
    # (``effective_network``): the stored form is the JSON text of ``{"at", "by"}``. Written only by
    # ``grant_network`` (`docket pod set network open --widen`), never by `apply`/`pod set`.
    network_grant: str = Field("", alias="networkGrant")

    # The operator's recorded yes that lets ``fetchDomains`` hold ``*`` (any host): the stored form is
    # the JSON text of ``{"at", "by"}``. Written only by ``grant_fetch_any`` (`docket pod set
    # fetchDomains '*' --widen`), never by `apply`/`pod set`. Declared before ``fetch_domains``,
    # whose validator reads it.
    fetch_grant: str = Field("", alias="fetchGrant")

    # Hosts this pod's `fetch` reads, beside the machine's FETCH_ALLOWED_DOMAINS: ``host``,
    # ``*.example.org`` (every subdomain, never the apex) or ``*`` (any host, only with the grant).
    fetch_domains: tuple[str, ...] = Field((), alias="fetchDomains")

    # Whether a pod that works in a folder (``workdir``) shares that folder between its tasks
    # ('shared', today's behavior) or gives each task a fresh empty one under the home ('own',
    # teams/workspace/worktree.py's ``ensure_task_worktree``). 'own' needs the jail
    # (``task_folder_refusal``) and a pod with no codebase (``coerce``).
    task_folder: Literal["shared", "own"] = Field("shared", alias="taskFolder")

    # Whether the pod remembers across tasks ('on', today's behavior) or not ('off': nothing is
    # recorded from a task, no memory section is composed, and the built-in instruction to write
    # one is dropped from the prompt; ``memory.record_task_memory``, ``identity.compose_agent_prompt``).
    memory: Literal["on", "off"] = "on"

    # Declaration order the CLI's ``config`` subcommand, ``load_for`` and
    # ``coerce`` all iterate, instead of a second hardcoded key list.
    KEYS: ClassVar[tuple[str, ...]] = (
        "budgetTokens",
        "budgetWindow",
        "maxReworkCycles",
        "turnTimeoutS",
        "verifyTimeoutS",
        "approvalMode",
        "approvalExpiryHours",
        "inputExpiryHours",
        "allowCommands",
        "pipeline",
        "projectInstructions",
        "mcpServers",
        "deniedTools",
        "requireVerify",
        "maxConsultationsPerTask",
        "consultMode",
        "network",
        "profile",
        "readOnly",
        "prepare",
        "protects",
        "fetchDomains",
        "taskFolder",
        "memory",
    )

    # Recorded by `apply`, not operator-settable -- deliberately outside `KEYS` so every
    # settable-key path (`coerce`, `pod set`'s fallthrough, a `pod.yaml` `settings` mapping)
    # already refuses them as unknown; `pod set` checks this tuple first only to give the
    # friendlier "written by apply" message instead of "unknown pod setting".
    RECORDED_KEYS: ClassVar[tuple[str, ...]] = (
        "configSource",
        "configDigest",
        "exporters",
        "needs",
        NETWORK_GRANT_KEY,
        FETCH_GRANT_KEY,
    )

    @field_validator("allow_commands", mode="before")
    @classmethod
    def _parse_allow_commands(cls, value: Any) -> tuple[str, ...]:
        """Comma-separated exact binary basenames. Rejects a path segment, a shell
        metacharacter, an opaque/scope-changing name, or a high-risk-class binary;
        a name already on ``SAFE_BINS`` is accepted but dropped (redundant)."""
        if value in (None, ""):
            return ()
        tokens = list(value) if isinstance(value, (list, tuple)) else str(value).split(",")
        high_risk_bins = {b for hrc in _security.HIGH_RISK_PATTERNS for b in hrc.bins}
        kept: dict[str, None] = {}
        for raw in tokens:
            name = str(raw).strip()
            if not name:
                continue
            if _INVALID_BIN_NAME_CHARS.search(name):
                raise InvalidInput(f"{name!r} is not a valid binary basename")
            if name in _OPAQUE_COMMAND_NAMES:
                raise InvalidInput(f"{name!r} is opaque/scope-changing, cannot be allowlisted")
            if name in high_risk_bins:
                raise InvalidInput(
                    f"{name!r} names a high-risk action class, cannot be allowlisted"
                )
            if name in _security.SAFE_BINS:
                continue  # already unattended-safe -- redundant, silently dropped
            kept.setdefault(name, None)
        return tuple(kept.keys())

    # Rejects the only shapes that could ever resolve outside the codebase root this
    # pod's agents already have containment-checked access to (agent/tools/registry.py's
    # ``roots``). Purely syntactic -- no filesystem access -- so it refuses an
    # escaping value at `set` even before a codebase root exists to check it against.
    @field_validator("project_instructions", mode="before")
    @classmethod
    def _parse_project_instructions(cls, value: Any) -> tuple[str, ...]:
        """Comma-separated relative paths, like ``allow_commands``. Rejects (naming
        the path) an absolute, home-relative (``~``), or ``..``-containing value."""
        if value in (None, ""):
            return ()
        tokens = list(value) if isinstance(value, (list, tuple)) else str(value).split(",")
        kept: dict[str, None] = {}
        for raw in tokens:
            name = str(raw).strip()
            if not name:
                continue
            if "\x00" in name:
                raise InvalidInput(f"{name!r} contains a null byte")
            if name.startswith("~") or Path(name).is_absolute():
                raise InvalidInput(f"{name!r} is not a relative path inside the codebase root")
            if ".." in Path(name).parts:
                raise InvalidInput(f"{name!r} escapes the codebase root")
            kept.setdefault(name, None)
        return tuple(kept.keys())

    # Checked against `agent.tools.mcp_tools.load_mcp_servers()` right here -- a name absent
    # from the live catalog is refused (naming it) at `set` time, so a typo or a
    # since-removed server can never silently resolve to "load nothing" at dispatch
    # time.
    @field_validator("mcp_servers", mode="before")
    @classmethod
    def _parse_mcp_servers(cls, value: Any, info: ValidationInfo) -> tuple[str, ...] | None:
        """Comma-separated names from the global MCP catalog plus this pod's own pod-scoped
        servers (``context['project']``, and ``context['mcp_extra']`` for names a recipe is
        installing), or ``None`` (the default) for "every configured server"."""
        if value in (None, ""):
            return None
        tokens = list(value) if isinstance(value, (list, tuple)) else str(value).split(",")
        context = info.context or {}
        project = str(context.get("project", ""))
        catalog = {s.name for s in _mcp_servers.load_mcp_servers(project)}
        catalog.update(context.get("mcp_extra", ()))
        kept: dict[str, None] = {}
        for raw in tokens:
            name = str(raw).strip()
            if not name:
                continue
            if name not in catalog:
                owner = _mcp_servers.pod_scoped_owner(name, exclude=project)
                if owner:
                    raise InvalidInput(
                        f"{name!r} is an MCP server of another pod ({owner}); "
                        "a pod selects only global servers and its own"
                    )
                raise InvalidInput(
                    f"{name!r} is not a configured MCP server (docket setup mcp list)"
                )
            kept.setdefault(name, None)
        return tuple(kept.keys()) or None

    # Rejects (naming it) any name outside `teams.roles.BUILTIN_TOOL_KINDS` -- the
    # same known-tool universe `registry_for_role`'s kind-based narrowing already keys
    # off -- so a typo is refused here rather than silently denying nothing.
    @field_validator("denied_tools", mode="before")
    @classmethod
    def _parse_denied_tools(cls, value: Any) -> tuple[str, ...]:
        """Comma-separated built-in tool names, like ``allow_commands``."""
        if value in (None, ""):
            return ()
        tokens = list(value) if isinstance(value, (list, tuple)) else str(value).split(",")
        known = {*_archetypes.BUILTIN_TOOL_KINDS, _archetypes.SEND_KIND, _archetypes.RECORD_KIND}
        kept: dict[str, None] = {}
        for raw in tokens:
            name = str(raw).strip()
            if not name:
                continue
            if name not in known:
                raise InvalidInput(
                    f"{name!r} is not a known tool name ({', '.join(sorted(known))})"
                )
            kept.setdefault(name, None)
        return tuple(kept.keys())

    @field_validator("network", mode="before")
    @classmethod
    def _parse_network(cls, value: Any) -> str:
        """``none`` or ``open``."""
        name = str(value).strip().lower()
        if name not in ("none", "open"):
            raise InvalidInput("must be 'none' or 'open'")
        return name

    @field_validator("network_grant", mode="before")
    @classmethod
    def _parse_network_grant(cls, value: Any) -> str:
        """The stored JSON text of ``{"at", "by"}``; anything else is unreadable settings."""
        return _parse_grant(value)

    @field_validator("fetch_grant", mode="before")
    @classmethod
    def _parse_fetch_grant(cls, value: Any) -> str:
        """The stored JSON text of ``{"at", "by"}``; anything else is unreadable settings."""
        return _parse_grant(value)

    @field_validator("fetch_domains", mode="before")
    @classmethod
    def _parse_fetch_domains(cls, value: Any, info: ValidationInfo) -> tuple[str, ...]:
        """Comma-separated ``host`` or ``*.registered.domain`` entries, lowercased and deduplicated;
        ``*`` only while the pod holds its ``fetchGrant``."""
        if value in (None, ""):
            return ()
        tokens = list(value) if isinstance(value, (list, tuple)) else str(value).split(",")
        kept: dict[str, None] = {}
        for raw in tokens:
            name = str(raw).strip().lower()
            if not name:
                continue
            if name == FETCH_ANY:
                if not info.data.get("fetch_grant"):
                    raise InvalidInput(FETCH_DOMAINS_WIDEN_FIRST)
            elif not _FETCH_HOST.match(name.removeprefix("*.")) or (
                name.startswith("*.") and "." not in name[2:]
            ):
                raise InvalidInput(
                    f"{name!r} is not a hostname or a '*.' wildcard over a registered domain"
                )
            kept.setdefault(name, None)
        return tuple(kept.keys())

    @field_validator("read_only", mode="before")
    @classmethod
    def _parse_read_only(cls, value: Any) -> str:
        """``''``, ``none``, or absolute paths, comma-joined and deduplicated."""
        text = str(value or "").strip()
        if text.lower() == "none":
            return "none"
        paths = dict.fromkeys(p.strip() for p in text.split(",") if p.strip())
        for path in paths:
            if not Path(path).is_absolute():
                raise InvalidInput(f"{path!r} is not an absolute path")
        return ",".join(paths)

    @field_validator("prepare", mode="before")
    @classmethod
    def _parse_prepare(cls, value: Any) -> str:
        """One line of at most 1,000 characters, or ``none``."""
        return _text.check_command(value)

    @field_validator("protects", mode="before")
    @classmethod
    def _parse_protects(cls, value: Any) -> tuple[str, ...]:
        """Comma-separated path globs, at most ``MAX_PATTERNS``, each one ``check_pattern`` accepts."""
        if value in (None, ""):
            return ()
        tokens = list(value) if isinstance(value, (list, tuple)) else str(value).split(",")
        kept: dict[str, None] = {}
        for raw in tokens:
            if str(raw).strip():
                kept.setdefault(_protected.check_pattern(raw), None)
        if len(kept) > _protected.MAX_PATTERNS:
            raise InvalidInput(f"at most {_protected.MAX_PATTERNS} patterns")
        return tuple(kept.keys())

    @field_validator("profile", mode="before")
    @classmethod
    def _parse_profile(cls, value: Any) -> str:
        """``attended`` or ``lights-out``."""
        name = str(value).strip().lower()
        if name not in ("attended", "lights-out"):
            raise InvalidInput("must be 'attended' or 'lights-out'")
        return name

    @field_validator("budget_window", mode="before")
    @classmethod
    def _parse_budget_window(cls, value: Any) -> str:
        """``day``, ``week`` or ``none``."""
        name = str(value).strip().lower()
        if name not in ("day", "week", "none"):
            raise InvalidInput("must be 'day', 'week' or 'none'")
        return name

    @field_validator("consult_mode", mode="before")
    @classmethod
    def _parse_consult_mode(cls, value: Any) -> str:
        """``park`` or ``decide``."""
        name = str(value).strip().lower()
        if name not in ("park", "decide"):
            raise InvalidInput("must be 'park' or 'decide'")
        return name

    @field_validator("task_folder", mode="before")
    @classmethod
    def _parse_task_folder(cls, value: Any) -> str:
        """``shared`` or ``own``."""
        name = str(value).strip().lower()
        if name not in ("shared", "own"):
            raise InvalidInput("must be 'shared' or 'own'")
        return name

    @field_validator("memory", mode="before")
    @classmethod
    def _parse_memory(cls, value: Any) -> str:
        """``on`` or ``off``."""
        name = str(value).strip().lower()
        if name not in ("on", "off"):
            raise InvalidInput("must be 'on' or 'off'")
        return name

    @field_validator("exporters", "needs", mode="before")
    @classmethod
    def _parse_recorded_names(cls, value: Any) -> tuple[str, ...]:
        """Comma-separated names (exporter catalog names, need names), like ``allow_commands`` --
        already validated by ``teams.apply.plan.plan_apply`` before they are ever stored, so this
        parser only reshapes the stored string back into a tuple, first-seen order, no repeat."""
        if value in (None, ""):
            return ()
        tokens = list(value) if isinstance(value, (list, tuple)) else str(value).split(",")
        kept: dict[str, None] = {}
        for raw in tokens:
            name = str(raw).strip()
            if name:
                kept.setdefault(name, None)
        return tuple(kept.keys())

    @classmethod
    def _validated(
        cls,
        present: dict[str, str],
        *,
        project: str = "",
        mcp_extra: tuple[str, ...] = (),
        stored: bool = True,
    ) -> PodSettings:
        label = "invalid stored value" if stored else "invalid value"
        try:
            return cls.model_validate(present, context={"project": project, "mcp_extra": mcp_extra})
        except _PydanticValidationError as exc:
            first = exc.errors()[0]
            key = str(first["loc"][0]) if first["loc"] else "?"
            raise PodSettingsError(f"{key}: {label} {present.get(key)!r} ({first['msg']})") from exc

    @classmethod
    def load_for(cls, project: str) -> PodSettings:
        """Read and validate one pod Lead's stored settings, ``RECORDED_KEYS`` alongside
        ``KEYS`` (see class docs: never catch the raised error to substitute a default)."""
        lead_id = member_id(project, "lead")
        present = {
            k: v
            for k in (*cls.KEYS, *cls.RECORDED_KEYS)
            if k not in _GRANT_KEYS and (v := _fleet.meta_get(lead_id, k, ""))
        }
        for grant_key in _GRANT_KEYS:
            if (grant := _lead_meta(lead_id).get(grant_key)) not in (None, ""):
                present[grant_key] = json.dumps(grant)
        return cls._validated(present, project=project)

    @classmethod
    def coerce(
        cls, key: str, value: str, *, project: str = "", mcp_extra: tuple[str, ...] = ()
    ) -> float | int | str:
        """Validate *value* for *key*; return the form to persist via ``teams.fleet.meta_set``.
        Never writes. *project*/*mcp_extra* widen ``mcpServers`` to that pod's own servers."""
        if key == BUDGET_USD_KEY:
            raise PodSettingsError(BUDGET_USD_REFUSAL)
        if key not in cls.KEYS:
            raise PodSettingsError(
                f"unknown pod setting {key!r}; valid keys: {', '.join(cls.KEYS)}"
            )
        settings = cls._validated({key: value}, project=project, mcp_extra=mcp_extra, stored=False)
        if (
            key == "prepare"
            and project
            and not _prepare.is_off(settings.prepare)
            and workspace_kind(project) == WorkspaceKind.workdir
        ):
            raise PodSettingsError(
                f"prepare: {in_a_folder(project)}; a prepare command applies only to a pod "
                "with a codebase"
            )
        if (
            key == "taskFolder"
            and settings.task_folder == "own"
            and project
            and workspace_kind(project) != WorkspaceKind.workdir
        ):
            raise PodSettingsError(
                f"taskFolder: pod {project!r} has a codebase; own applies only to a pod that "
                f"works in a folder (workspaceKind {WorkspaceKind.workdir})"
            )
        if (
            key == "profile"
            and settings.profile == "attended"
            and _fleet.get_profile() == "lights-out"
        ):
            raise PodSettingsError(
                "profile: 'attended' is weaker than the fleet's lights-out profile; "
                "a pod can only move toward stricter (docket setup profile attended first)"
            )
        if key == "readOnly" and settings.read_only not in ("", "none"):
            granted = {str(p) for p in _fleet.get_read_only_paths()}
            kept = [str(Path(p).resolve()) for p in settings.read_only.split(",")]
            missing = [p for p in kept if p not in granted]
            if missing:
                raise PodSettingsError(
                    f"readOnly: {missing[0]} is not a machine grant; a pod only narrows them "
                    f"(docket setup sandbox read add {missing[0]} first)"
                )
            return ",".join(dict.fromkeys(kept))
        return cast(
            "float | int | str", cls._stored_form(getattr(settings, _SETTING_FIELD_BY_ALIAS[key]))
        )

    @staticmethod
    def _stored_form(value: float | int | str | tuple[str, ...] | None) -> float | int | str | None:
        """A tuple-valued setting's meta-store form: comma-joined, matching how
        it is read back (``meta_get`` always returns a plain string)."""
        return ",".join(value) if isinstance(value, tuple) else value

    def value_and_source(self, key: str, project: str) -> tuple[float | int | str | None, str]:
        """This setting's value plus whether it is "set" (Lead meta) or
        "default" (this model's own default)."""
        lead_id = member_id(project, "lead")
        source = "set" if _fleet.meta_get(lead_id, key, "") else "default"
        return self._stored_form(getattr(self, _SETTING_FIELD_BY_ALIAS[key])), source


def effective_network(project: str | None) -> tuple[str, str]:
    """``(mode, scope)`` for a turn: ``none`` if the global mode or the pod's ``network`` says so,
    else ``open``; a recorded ``networkGrant`` alone widens a global ``none`` (``pod-grant``).
    Unreadable pod settings fail closed to ``none``."""
    global_none = _fleet.get_network_mode() == "none"
    recorded = global_none and _fleet.network_mode_recorded()
    if project is None:
        return ("none", "global") if recorded else _machine_mode(global_none)
    try:
        settings = PodSettings.load_for(project)
    except PodSettingsError:
        return "none", ("global" if recorded else "pod")
    if settings.network == "none":
        return "none", ("global" if recorded else "pod")
    if global_none and settings.network_grant:
        return "open", POD_GRANT_SCOPE
    return ("none", "global") if recorded else _machine_mode(global_none)


def _machine_mode(global_none: bool) -> tuple[str, str]:
    return ("none" if global_none else "open"), "default"


def _lead_meta(lead_id: str) -> dict[str, Any]:
    path = current_home().meta_path(lead_id)
    return read_json(path) if path.exists() else {}


def grant_network(project: str, *, by: str) -> None:
    """Record the operator's yes: *project* may reach the network past a machine at ``none``
    (and its ``network`` is ``open``, in the same write). Called only by `docket pod set network
    open --widen`."""
    path = current_home().meta_path(member_id(project, "lead"))
    raw = _lead_meta(member_id(project, "lead"))
    if not raw:
        raise PodSettingsError(f"pod {project!r} has no settings to widen")
    raw[NETWORK_GRANT_KEY] = {"at": _clock.stamp(), "by": by}
    raw["network"] = "open"
    write_json(path, raw)


def revoke_network_grant(project: str) -> bool:
    """Remove *project*'s grant; True when there was one."""
    lead_id = member_id(project, "lead")
    raw = _lead_meta(lead_id)
    if raw.get(NETWORK_GRANT_KEY) in (None, ""):
        return False
    del raw[NETWORK_GRANT_KEY]
    write_json(current_home().meta_path(lead_id), raw)
    return True


def network_grant_pods(projects: list[str]) -> list[str]:
    """The pods of *projects* that run with a grant right now (the machine at ``none`` and the
    grant honoured), in the order given."""
    return [p for p in projects if effective_network(p) == ("open", POD_GRANT_SCOPE)]


def effective_fetch_domains(project: str | None) -> tuple[str, ...]:
    """The hosts a member of *project* may `fetch`: the machine's ``FETCH_ALLOWED_DOMAINS`` (a bare
    ``*`` there is ignored) plus the pod's ``fetchDomains``. Unreadable pod settings leave the
    machine's list alone."""
    machine = tuple(d for d in current_home().fetch_allowed_domains if d != FETCH_ANY)
    if project is None:
        return machine
    try:
        declared = PodSettings.load_for(project).fetch_domains
    except PodSettingsError:
        return machine
    return tuple(dict.fromkeys((*machine, *declared)))


def grant_fetch_any(project: str, *, by: str) -> None:
    """Record the operator's yes: *project*'s `fetch` may read any public host (``fetchDomains`` becomes
    ``*``, with the date in ``fetchGrant``), and audit it. Called only by `docket pod set
    fetchDomains '*' --widen`."""
    lead_id = member_id(project, "lead")
    raw = _lead_meta(lead_id)
    if not raw:
        raise PodSettingsError(f"pod {project!r} has no settings to widen")
    raw[FETCH_GRANT_KEY] = {"at": _clock.stamp(), "by": by}
    raw["fetchDomains"] = FETCH_ANY
    write_json(current_home().meta_path(lead_id), raw)
    audit_log("pod.fetch_widen", f"pod={project} reach=any host")


def revoke_fetch_grant(project: str) -> bool:
    """Remove *project*'s any-host grant and its ``*`` entry, auditing it; True when there was
    one."""
    lead_id = member_id(project, "lead")
    raw = _lead_meta(lead_id)
    if raw.get(FETCH_GRANT_KEY) in (None, ""):
        return False
    del raw[FETCH_GRANT_KEY]
    kept = [d for d in str(raw.get("fetchDomains") or "").split(",") if d and d != FETCH_ANY]
    raw["fetchDomains"] = ",".join(kept) or None
    write_json(current_home().meta_path(lead_id), raw)
    audit_log("pod.fetch_narrow", f"pod={project}")
    return True


def effective_read_only(project: str | None) -> tuple[Path, ...]:
    """The read-only jail grants of a turn in *project*: the machine's, kept only where the pod's
    ``readOnly`` names them; unreadable pod settings fail closed to none."""
    granted = _fleet.get_read_only_paths()
    if project is None:
        return granted
    try:
        chosen = PodSettings.load_for(project).read_only
    except PodSettingsError:
        return ()
    if chosen == "":
        return granted
    kept = set(chosen.split(",")) if chosen != "none" else set()
    return tuple(p for p in granted if str(p) in kept)
