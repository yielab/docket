"""``docket pod show`` -- Rich rendering of the reports built by ``hops.application.report``."""

from __future__ import annotations

import dataclasses
from typing import Any

from rich.markup import escape

from docket.hops.application.report import network_text
from docket.interfaces.cli.commands import notices
from docket.interfaces.cli.render import text, ui
from docket.teams.apply import needs as _needs
from docket.teams.apply import search_state as _search_state


def _kv(label: str, value: object) -> None:
    ui.console.print(f"  {label} {value}", markup=False, highlight=False, soft_wrap=True)


def _settings_rows(settings: dict[str, Any], show_all: bool) -> list[list[str]]:
    return [
        [key, text.value(entry["value"]) or ui.unset(), entry["source"]]
        for key, entry in settings.items()
        if show_all or entry["source"] != "default"
    ]


def _defaults_note(rest: int, listed: int) -> str:
    """``19 more at their defaults: docket pod show --all``; ``22 settings at their defaults``
    when none is listed above it."""
    if listed:
        phrase = "1 more at its default" if rest == 1 else f"{rest} more at their defaults"
    else:
        phrase = "1 setting at its default" if rest == 1 else f"{rest} settings at their defaults"
    return f"{phrase}: docket pod show --all"


def _reach_value(fact: str, fix: str, width: int) -> str:
    """The fact a reach states, then the command that changes it in ``dim`` on the same row, the
    fact padded to *width* so the commands line up."""
    if not fix:
        return escape(fact)
    return f"{escape(fact)}{' ' * (width - len(fact) + 2)}{ui.styled('dim', fix)}"


def _network_value(network: dict[str, Any]) -> str:
    """The network line without its ``(default)`` scope; a network that is not enforced keeps its
    whole statement, which says egress is open."""
    line = network_text(network)
    return line.replace("none (default); ", "none: ", 1) if network["enforced"] else line


def _web_fact(web: dict[str, Any]) -> str:
    return "no host allowed" if web["reason"] == "no host is allowed" else str(web["reason"])


def _search_fact(search: dict[str, Any]) -> str:
    return "none" if search["provider"] == _search_state.NONE else str(search["reason"])


def _search_advice(search: dict[str, Any]) -> str:
    """The words after ``no search service:`` -- how to get one."""
    return str(search["reason"]).partition(": ")[2]


def _need_line(line: _needs.NeedLine, search: dict[str, Any]) -> str:
    """A readiness line; a search need that only lacks a service says so in two words, the advice
    being the note under the block."""
    if line.kind == _needs.SEARCH_HOST and _lacks_search(search):
        line = dataclasses.replace(line, text="no search service")
    return line.render()


def _lacks_search(search: dict[str, Any]) -> bool:
    return not search["ready"] and search["provider"] == _search_state.NONE


def render_pod(report: dict[str, Any], *, show_all: bool = False) -> None:
    ui.header("pod", report["pod"])
    ui.section("Members")
    ui.table(
        [
            [
                m["id"],
                m["role"],
                f"{m['model']['value']} ({m['model']['source']})",
                m["verifyCmd"] or ui.unset(),
            ]
            for m in report["members"]
        ],
        ["MEMBER", "ROLE", "MODEL", "VERIFY"],
    )
    ui.section("Settings")
    rows = _settings_rows(report["settings"], show_all)
    if rows:
        ui.table(rows, ["KEY", "VALUE", "SOURCE"])
    rest = len(report["settings"]) - len(rows)
    if rest:
        ui.note(_defaults_note(rest, len(rows)))
    approval = report["approvalMode"]
    ui.section("Dispatch")
    note = "unset: park without a TTY, wait on one" if approval["source"] == "unset" else "set"
    web, search = report["webRead"], report["search"]
    facts = (_web_fact(web), _search_fact(search))
    width = max(len(fact) for fact in facts)
    dispatch = [
        ("approval", escape(f"{approval['effective']} ({note})")),
        ("pipeline", escape(report["pipeline"]["source"])),
        ("network", escape(_network_value(report["network"]))),
        ("web", _reach_value(facts[0], web["fix"], width)),
        ("search", _reach_value(facts[1], search["fix"], width)),
    ]
    if report["configSource"]:
        drift = report["drift"] or "unknown"
        digest = report["configDigest"][:12]
        dispatch.append(
            ("config", escape(f"{report['configSource']} (digest {digest}..., drift: {drift})"))
        )
    ui.fields(dispatch)
    kinds = tuple(need["kind"] for need in report["needs"])
    for line in _needs.readiness(report["pod"], kinds):
        ui.console.print(
            f"  {_need_line(line, search)}", markup=False, highlight=False, soft_wrap=True
        )
    if _needs.SEARCH_HOST in kinds and _lacks_search(search):
        ui.note(escape(_search_advice(search)))
    sandbox = notices.sandbox_off()
    if sandbox is not None:
        ui.attention([sandbox])


def _render_endpoint(report: dict[str, Any]) -> None:
    model = report["model"]
    _kv("Role:", report["role"] or "(none)")
    _kv("Pod:", report["pod"] or "(not a pod member)")
    _kv("Workspace:", report["workspace"])
    _kv("Model:", f"{model['value']} ({model['source']})")
    endpoint = report["endpoint"]
    ready = "ready" if endpoint["ready"] else f"NOT ready - {endpoint['issue']}"
    _kv("Endpoint:", f"{endpoint['baseUrl'] or '(unresolved)'} ({ready})")
    provider = report["provider"]
    credential = provider["credential"]
    _kv(
        "Provider:",
        f"{provider['name'] or '(unresolved)'} ({provider['scope'] or 'unresolved'},"
        f" {provider['dialect']})",
    )
    _kv("Credential:", f"{credential['name'] or '(none)'} ({credential['source']})")


def _render_tools(report: dict[str, Any]) -> None:
    tools = report["tools"]
    mcp = [m["name"] for m in tools["mcpServers"]]
    ui.section("Tools")
    _kv("Tools allowed:", ", ".join(tools["allowed"]) or "(none)")
    _kv("Tools denied: ", ", ".join(d["name"] for d in tools["denied"]) or "(none)")
    _kv("MCP servers:  ", ", ".join(mcp) or "(none configured)")
    ui.section("Guardrail policies")
    if report["policies"]:
        ui.table(
            [[p["id"], p["hook"], p["action"]] for p in report["policies"]],
            ["ID", "HOOK", "ACTION"],
        )
    else:
        ui.dim("  No guardrail policies apply to this role.")


def _render_context(report: dict[str, Any]) -> None:
    prompt = report["prompt"]
    ui.section("Prompt composition")
    ui.table(
        [[s["name"], str(s["bytes"]), s["status"]] for s in prompt["sections"]],
        ["SECTION", "BYTES", "STATUS"],
    )
    ui.dim(f"  Static-context budget: {prompt['budgetTokens']} tokens ({prompt['budgetSource']})")
    pi = report["projectInstructions"]
    skills = ", ".join(f"{s['name']} ({s['scope']})" for s in report["skills"]) or "none"
    ui.section("Context")
    _kv("Project instr.:", f"{', '.join(pi['files'])} ({pi['source']})" if pi["source"] else "none")
    _kv("Skills:", skills)
    ui.section("Exporters")
    if report["exporters"]:
        for exp in report["exporters"]:
            _kv(
                f"{exp['name']:<14}",
                f"{exp['dialect']:<10} {exp['state']:<16} ({exp['scope']},"
                f" privacy: {exp['privacy']['label']})",
            )
    else:
        _kv("none", "enabled")


def render_member(report: dict[str, Any]) -> None:
    ui.header("member", report["id"])
    _render_endpoint(report)
    _render_tools(report)
    _render_context(report)
    if report["pipeline"] is not None:
        _kv("Pipeline:", report["pipeline"]["source"])
    _kv("Network:", network_text(report["network"]))
    if report["configSource"]:
        drift = report["drift"] or "unknown"
        _kv(
            "Config source:",
            f"{report['configSource']} (digest {report['configDigest'][:12]}..., drift: {drift})",
        )
    if report["podSettings"] is not None:
        ui.section("Pod settings")
        ui.table(
            [[k, str(e["value"]), e["source"]] for k, e in report["podSettings"].items()],
            ["KEY", "VALUE", "SOURCE"],
        )
