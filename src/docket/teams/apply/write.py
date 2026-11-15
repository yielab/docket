from __future__ import annotations

import contextlib
import os
from pathlib import Path
from typing import Any

import docket.kernel.templates as _templates
from docket.governance import policy as _policy
from docket.governance.audit import audit_log
from docket.kernel.home import current_home
from docket.platform import mkdir_private
from docket.teams import config_docs as _config_docs
from docket.teams import fleet as _fleet
from docket.teams import mcp_servers as _mcp_servers
from docket.teams import member_workspace as _member_workspace
from docket.teams import pod
from docket.teams import pod_provisioning as _pp
from docket.teams import pod_settings as _pod_settings
from docket.teams import prompts as _prompts
from docket.teams import roles as _arch
from docket.teams.apply import lock as _lock
from docket.teams.apply.external import export_services, write_services
from docket.teams.apply.model import ApplyPlan, ApplyResult, PodApplyError
from docket.teams.apply.recipes import _directory_files, _named_pipeline_files, recipe_needs
from docket.teams.apply.records import export_records, write_records
from docket.teams.apply.routines import export_routines, write_routines


def _dump_yaml_file(path: Path, doc: dict[str, Any], *, schema_header: str = "") -> None:
    """Write *doc* to *path* as YAML, key order preserved. *schema_header* -- when given -- is
    written first, an editor-autocomplete comment pointing at the copied schema copy."""
    try:
        import yaml as _yaml  # type: ignore[import-untyped]
    except ImportError:
        raise PodApplyError("PyYAML not installed -- run: pip install pyyaml") from None
    body = _yaml.safe_dump(doc, sort_keys=False)
    path.write_text(f"{schema_header}{body}" if schema_header else body, encoding="utf-8")


def _schema_header(directory: Path, dest_path: Path, kind: str) -> str:
    """The `# yaml-language-server:` comment line for a file ``export_pod`` writes at
    *dest_path*, pointing at *kind*'s schema copied into ``<directory>/.schemas/``."""
    schema_path = directory / ".schemas" / f"{kind}.schema.json"
    rel = os.path.relpath(schema_path, start=dest_path.parent).replace(os.sep, "/")
    if not rel.startswith("."):
        rel = f"./{rel}"
    return f"# yaml-language-server: $schema={rel}\n"


def _export_roles(project: str, directory: Path) -> None:
    """Write *project*'s own pod-overlay role entries -- never a built-in, starter, or
    global-``user`` one -- as short-form ``roles/<name>.yaml`` (``to_short_role``, the inverse
    of ``normalize_role``) plus its paired ``roles/<name>.md`` instructions file."""
    registry = _arch.load_registry(project)
    names = sorted(n for n in registry.role_names() if registry.source_of(n) == f"pod:{project}")
    if not names:
        return
    roles_dir = directory / "roles"
    roles_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        arch = registry.get(name)
        assert arch is not None  # name came from this same registry's role_names()
        doc, markdown = _arch.to_short_role(arch)
        role_path = roles_dir / f"{name}.yaml"
        _dump_yaml_file(role_path, doc, schema_header=_schema_header(directory, role_path, "role"))
        (roles_dir / f"{name}.md").write_text(markdown, encoding="utf-8")


def _export_prompts(project: str, directory: Path) -> None:
    """Copy *project*'s own ``config/prompts/`` files, and the tests file each names, byte-for-byte
    as ``prompts/<layer>/<file>``."""
    overlay = current_home().pod_config_dir(project)
    try:
        files = _config_docs.prompt_payload(overlay)
    except _prompts.PromptError as exc:
        raise PodApplyError(str(exc)) from exc
    for f in files:
        dest = directory / "prompts" / f.relative_to(overlay / "prompts")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(f.read_bytes())


def _export_policies(project: str, directory: Path) -> None:
    """Write *project*'s own policy directory's files as short-form YAML ``policies/<stem>.yaml``
    (``governance.policy.to_short_policy``, the inverse of ``normalize_policy``) -- never a file from
    the fleet-wide ``$POLICIES_DIR``."""
    src_dir = current_home().pod_config_dir(project) / "policies"
    files = (
        sorted(p for pattern in ("*.json", "*.yaml", "*.yml") for p in src_dir.glob(pattern))
        if src_dir.is_dir()
        else []
    )
    if not files:
        return
    dest_dir = directory / "policies"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for f in files:
        short = _policy.to_short_policy(_policy.read_policy(f))
        policy_path = dest_dir / f"{f.stem}.yaml"
        _dump_yaml_file(
            policy_path, short, schema_header=_schema_header(directory, policy_path, "policy")
        )


def _export_plugins(project: str, directory: Path) -> None:
    """Copy *project*'s own ``config/plugins/`` files byte-for-byte as ``plugins/<name>.py``
    -- never a file from a codebase, since a plugin is only ever applied through this pod's
    own scope."""
    src_dir = current_home().pod_config_dir(project) / "plugins"
    files = sorted(src_dir.glob("*.py")) if src_dir.is_dir() else []
    if not files:
        return
    dest_dir = directory / "plugins"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for f in files:
        (dest_dir / f.name).write_bytes(f.read_bytes())


def _export_named_pipelines(project: str, directory: Path) -> None:
    """Copy *project*'s own ``config/pipelines/`` files byte-for-byte as ``pipelines/<name>``."""
    files = _named_pipeline_files(current_home().pod_config_dir(project))
    if not files:
        return
    dest_dir = directory / "pipelines"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for f in files:
        (dest_dir / f.name).write_bytes(f.read_bytes())


def _export_skills(project: str, directory: Path) -> None:
    """Copy *project*'s own ``config/skills/`` byte-for-byte into ``skills/<name>/`` -- unlike
    a role or policy, a skill is not regenerated, since it carries its own files rather than a
    wire document this module knows how to re-render."""
    src_dir = current_home().pod_config_dir(project) / "skills"
    names = sorted(p.name for p in src_dir.iterdir() if p.is_dir()) if src_dir.is_dir() else []
    if not names:
        return
    dest_root = directory / "skills"
    for name in names:
        src = src_dir / name
        if not (src / "SKILL.md").is_file():
            continue
        dest = dest_root / name
        for rel, data in _directory_files(src):
            file_dest = dest / rel
            file_dest.parent.mkdir(parents=True, exist_ok=True)
            file_dest.write_bytes(data)


def _export_mcp_servers(project: str, directory: Path) -> None:
    """Write *project*'s own pod-scoped servers as ``mcp-servers/<name>.yaml`` documents --
    never a global server."""
    servers = _mcp_servers.load_pod_mcp_servers(project)
    if not servers:
        return
    dest_dir = directory / "mcp-servers"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for server in servers:
        _dump_yaml_file(dest_dir / f"{server.name}.yaml", _mcp_servers.mcp_server_document(server))


def _export_pipeline(project: str, directory: Path) -> None:
    """Copy *project*'s bound pipeline copy (if ``PodSettings.pipeline`` is set) as
    ``pipeline.yaml`` -- the default filename ``apply`` resolves with no explicit
    ``pod.yaml`` ``pipeline`` key."""
    src = pod.bound_pipeline_path(project)
    if not src.is_file():
        return
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "pipeline.yaml").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")


def _exported_verify(project: str) -> tuple[str, str]:
    """``(command, "")`` when every implementer runs the same verify command, ``("", note)`` when
    they differ (a manifest holds one command for all), ``("", "")`` when none has one."""
    commands = [_fleet.meta_get(m, "verifyCmd", "") for m in _pp.implementer_ids(project)]
    if not any(commands):
        return "", ""
    if len(set(commands)) == 1:
        return commands[0], ""
    return "", "The implementers have different verify commands, so pod.yaml has no 'verify'"


def _export_manifest(project: str, directory: Path) -> str:
    """Write ``pod.yaml`` with ``members``, ``settings`` (every non-default ``PodSettings``
    key), and ``exporters`` (this pod's recorded destinations, ADR 0014 rule 7, when set) --
    never a ``pipeline`` key (see ``_export_pipeline``'s docstring)."""
    roster = pod.pod_full_roster(project)
    members = [role for role, _mid in sorted(roster.items()) if role != "lead"]

    settings_doc = _pod_settings.PodSettings.load_for(project)
    settings_out: dict[str, Any] = {}
    for key in _pod_settings.PodSettings.KEYS:
        if key in ("pipeline", "prepare", "protects"):
            continue  # top-level, never a `settings` entry (see `_settings_with_top_level`)
        value, source = settings_doc.value_and_source(key, project)
        if key == "fetchDomains" and value is not None:
            kept = [h for h in str(value).split(",") if h and h != _pod_settings.FETCH_ANY]
            value = ",".join(kept) or None  # `*` is the machine's recorded grant, not a document's
        if source == "set" and value is not None:
            settings_out[key] = value

    manifest: dict[str, Any] = {"kind": "pod", "name": project, "members": members}
    if settings_out:
        manifest["settings"] = settings_out
    if settings_doc.exporters:
        manifest["exporters"] = list(settings_doc.exporters)
    if settings_doc.prepare:
        manifest["prepare"] = settings_doc.prepare
    if settings_doc.protects:
        manifest["protects"] = list(settings_doc.protects)
    verify, verify_note = _exported_verify(project)
    if verify:
        manifest["verify"] = verify
    pod_path = directory / "pod.yaml"
    _dump_yaml_file(pod_path, manifest, schema_header=_schema_header(directory, pod_path, "pod"))
    return verify_note


def _export_schemas(directory: Path) -> None:
    """Copy the four published config-v1 JSON Schemas into ``<directory>/.schemas/`` so every
    exported YAML's `# yaml-language-server:` header resolves without reaching outside the
    export -- ``apply``/``discover_config_paths`` never look under ``.schemas/``."""
    src_dir = _templates.CONFIG_SCHEMAS_DIR
    dest_dir = directory / ".schemas"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for kind in ("role", "pipeline", "policy", "pod"):
        src = src_dir / f"{kind}.schema.json"
        if src.is_file():
            (dest_dir / src.name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")


def export_pod(project: str, directory: Path) -> str:
    """Write *project*'s own scope into *directory*, the shape ``apply`` reads back (never the
    global scope). Returns a note for what the manifest could not carry, else ``""``."""
    if not _pp.pod_member_ids(project):
        raise PodApplyError(f"no pod found for '{project}'")
    directory.mkdir(parents=True, exist_ok=True)
    _export_roles(project, directory)
    _export_prompts(project, directory)
    _export_policies(project, directory)
    _export_plugins(project, directory)
    _export_named_pipelines(project, directory)
    export_routines(project, directory)
    _export_skills(project, directory)
    _export_mcp_servers(project, directory)
    export_services(project, directory)
    export_records(project, directory)
    _export_pipeline(project, directory)
    note = _export_manifest(project, directory)
    _export_schemas(directory)
    return note


def apply(plan: ApplyPlan, channel: str = "") -> ApplyResult:
    """Write every non-``skip`` item in *plan* (role -> policy -> plugin -> skill -> mcp-server -> service -> records -> member -> pipeline
    -> setting order). Audits ``pod.apply`` only on change; records ``configSource``/
    ``configDigest`` every time, all-``skip`` included (see below)."""
    lead_id = pod.member_id(plan.project, "lead")

    for role_write in plan._role_writes:
        _arch.write_role_files(plan.project, dict(role_write.files))

    if plan._prompt_writes:
        prompts_dir = current_home().pod_config_dir(plan.project) / "prompts"
        for prompt_write in plan._prompt_writes:
            dest = prompts_dir / prompt_write.rel
            mkdir_private(dest.parent)
            dest.write_bytes(prompt_write.source)
            dest.chmod(0o600)

    if plan._policy_writes:
        policies_dir = current_home().pod_config_dir(plan.project) / "policies"
        mkdir_private(policies_dir)
        for policy_write in plan._policy_writes:
            dest = policies_dir / policy_write.name
            dest.write_text(policy_write.text, encoding="utf-8")
            dest.chmod(0o600)

    if plan._plugin_writes:
        plugins_dir = current_home().pod_config_dir(plan.project) / "plugins"
        mkdir_private(plugins_dir)
        for plugin_write in plan._plugin_writes:
            dest = plugins_dir / plugin_write.name
            dest.write_bytes(plugin_write.source)
            dest.chmod(0o600)

    if plan._named_pipeline_writes:
        pipelines_dir = current_home().pod_config_dir(plan.project) / "pipelines"
        mkdir_private(pipelines_dir)
        for named_write in plan._named_pipeline_writes:
            dest = pipelines_dir / named_write.name
            dest.write_bytes(named_write.source)
            dest.chmod(0o600)

    write_routines(plan.project, plan._routine_writes)

    if plan._skill_writes:
        skills_dir = current_home().pod_config_dir(plan.project) / "skills"
        mkdir_private(skills_dir)
        for skill_write in plan._skill_writes:
            dest = skills_dir / skill_write.name
            dest.mkdir(parents=True, exist_ok=True)
            with contextlib.suppress(OSError):
                dest.chmod(0o700)
            for rel, data in skill_write.files:
                file_dest = dest / rel
                file_dest.parent.mkdir(parents=True, exist_ok=True)
                file_dest.write_bytes(data)
                file_dest.chmod(0o600)

    if plan._mcp_server_write is not None:
        _mcp_servers.write_pod_mcp_servers(plan.project, list(plan._mcp_server_write.servers))

    write_services(plan.project, plan._service_writes)
    write_records(plan.project, plan._records_writes)

    for member_write in plan._member_writes:
        ok, msg = _member_workspace.provision_member(
            member_write.member,
            codebase=member_write.codebase,
            stack=member_write.stack,
            description=member_write.description,
            project=plan.project,
            project_key=member_write.project_key,
            work_dir=member_write.work_dir,
            blueprint_name=member_write.blueprint_name,
        )
        if not ok:
            raise PodApplyError(f"failed to provision {member_write.member.member_id}: {msg}")

    if plan._pipeline_write is not None:
        dest = pod.bound_pipeline_path(plan.project)
        dest.write_text(plan._pipeline_write.text, encoding="utf-8")
        dest.chmod(0o600)
        _fleet.meta_set(lead_id, "pipeline", plan._pipeline_write.digest)

    for setting_write in plan._setting_writes:
        _fleet.meta_set(lead_id, setting_write.key, setting_write.value)

    if plan._verify_write is not None:
        for member_id in _pp.implementer_ids(plan.project):
            if _fleet.meta_get(member_id, "verifyCmd", "") != plan._verify_write.command:
                _pp.set_member_verify(plan.project, member_id, plan._verify_write.command)

    # An overlay edit (a role, an identity prompt) reaches a member's SOUL/AGENTS/TOOLS only by
    # a re-render; the same apply does it, so a second bare `pod update` is never needed.
    for member_id in _pp.pod_member_ids(plan.project):
        _member_workspace.resync_member(member_id)

    if plan.has_changes():
        summary = ";".join(f"{item.kind}:{item.name}:{item.action}" for item in plan.items)
        via = f" channel={channel}" if channel else ""
        audit_log("pod.apply", f"project={plan.project} dir={plan.directory} items={summary}{via}")

    # The configuration-of-record (ADR 0012 §2 rule 5): recorded after every plan
    # `plan_apply` validated, an all-`skip` plan included, so composing a second, identical
    # directory at another path still moves the record -- never by `docket pod set`
    # (see `pod.PodSettings.RECORDED_KEYS`). The audit entry above keeps its own,
    # narrower "only when something changed" rule.
    _fleet.meta_set(lead_id, "configSource", str(plan.directory.resolve()))
    _fleet.meta_set(
        lead_id, "configDigest", _lock.write_lock(plan.project, _lock.source_items(plan.directory))
    )

    # Recorded the same way, every apply, `exporters` included -- never merged with what a
    # prior apply named: an empty list here clears a previous recipe's destinations, matching
    # `configSource`/`configDigest` always describing the *last* directory applied (ADR 0014
    # rule 7). Activates nothing: no write ever reaches `docket-exporters.json` from this path.
    _fleet.meta_set(lead_id, "exporters", ",".join(plan.exporters))

    # What the recipes' work needs accumulates (the union, first-seen order): a directory that
    # declares none leaves the record as it was, unlike `exporters`, which describes the last one.
    declared = recipe_needs(plan.directory)
    if declared:
        recorded = (_fleet.meta_get(lead_id, "needs", "") or "").split(",")
        _fleet.meta_set(
            lead_id, "needs", ",".join(dict.fromkeys((*filter(None, recorded), *declared)))
        )

    return ApplyResult(project=plan.project, items=plan.items, exporters=plan.exporters)
