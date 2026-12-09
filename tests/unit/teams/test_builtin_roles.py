"""``teams/roles.py``'s pure, non-registry pieces: ``hop_instruction``'s wire
round-trip, ``resolve_hop_prompt``'s gateContract-derived fallback, and that
every built-in/starter role's generated prose agrees with the live runtime contract.
"""

from __future__ import annotations

import pytest

from docket.teams.builtin_roles import (
    BUILTIN_ARCHETYPES,
    MEMORY_INSTRUCTION,
    STARTER_ARCHETYPES,
    method_for_workspace,
    without_memory_instruction,
)
from docket.teams.role_schema import (
    render,
)

SUBJECT = "docket.teams.builtin_roles"


#: Sample render() variables covering every placeholder any built-in/starter
#: template references (role-archetypes.spec.md "Template rendering").
_SAMPLE_VARIABLES = {
    "project": "demo",
    "role": "sample-role",
    "memberId": "demo-sample-role",
    "sessionKey": "agent:demo:default",
    "objective": "Demo project",
    "codebase": "/src/demo",
    "codebaseOrConfigured": "/src/demo",
    "codebaseOrIt": "/src/demo",
    "stack": "Python",
    "workDir": "/src/demo",
    "requiredStartupFile": "WORKFLOW_AUTO.md",
}


class TestRolesThatWritePreferTheFileTools:
    """The implementer and the writer are told to change files with write/edit, not bash."""

    @pytest.mark.parametrize("name", ["implementer", "writer"])
    def test_rendered_soul_prefers_write_and_edit_over_bash(self, name: str) -> None:
        arch = {**BUILTIN_ARCHETYPES, **STARTER_ARCHETYPES}[name]
        soul = render(arch.soul_template, {**_SAMPLE_VARIABLES, "role": name})

        assert "`write`/`edit`" in soul
        assert "heredocs" in soul
        assert "`read`/`grep`/`glob`" in soul


class TestTheLeadHasOneEscalationChannel:
    """The Lead's SOUL points at `consult` alone and does not deny the human is reachable."""

    def test_rendered_soul_names_consult_and_no_second_channel(self) -> None:
        soul = render(BUILTIN_ARCHETYPES["lead"].soul_template, _SAMPLE_VARIABLES)

        assert "`consult`" in soul
        assert "list every assumption" in soul
        assert "cannot message the human" not in soul
        assert "NEEDS-INPUT" not in soul


class TestTheWriterHoldsNoShell:
    """The writer drafts with write/edit; a command runs in a pipeline `run:` step, not in the role."""

    def test_the_writer_denies_bash_and_its_soul_does_not_offer_it(self) -> None:
        writer = STARTER_ARCHETYPES["writer"]
        soul = render(writer.soul_template, {**_SAMPLE_VARIABLES, "role": "writer"})

        assert "bash" in writer.denied_tools
        assert "bash" not in soul
        assert "`read`/`grep`/`glob`" in soul

    def test_the_implementer_still_holds_it(self) -> None:
        assert "bash" not in BUILTIN_ARCHETYPES["implementer"].denied_tools


class TestTheWriterDraftsFromTheHandoff:
    """The writer holds no `fetch`: it cites what the step before gave it and asks when one is missing."""

    def test_the_writer_denies_exactly_bash_and_fetch(self) -> None:
        assert STARTER_ARCHETYPES["writer"].denied_tools == ("bash", "fetch")

    def test_its_soul_sends_a_missing_citation_to_consult(self) -> None:
        writer = STARTER_ARCHETYPES["writer"]
        soul = render(writer.soul_template, {**_SAMPLE_VARIABLES, "role": "writer"})

        assert "`consult`" in soul
        assert "do not research" in soul

    def test_the_researcher_keeps_the_web(self) -> None:
        assert "fetch" not in STARTER_ARCHETYPES["researcher"].denied_tools


class TestAPageIsReadOnceAcrossTheResearchHandoff:
    """The researcher keeps claims beside their URLs; the analyst reads the stored copy, not the web."""

    def test_the_analyst_checks_a_sample_from_the_stored_copies_with_read(self) -> None:
        analyst = STARTER_ARCHETYPES["analyst"]
        soul = render(analyst.soul_template, {**_SAMPLE_VARIABLES, "role": "analyst"})

        assert "sample of the sources" in soul
        assert "stored cop" in soul and "`read`" in soul and "`grep`" in soul
        assert "do not `fetch` a page a researcher already read" in soul
        assert "fetch" not in analyst.denied_tools

    def test_the_researcher_keeps_each_claim_next_to_its_url(self) -> None:
        researcher = STARTER_ARCHETYPES["researcher"]
        soul = render(researcher.soul_template, {**_SAMPLE_VARIABLES, "role": "researcher"})

        assert "next to its URL" in soul

    def test_the_researcher_opens_a_stored_copy_with_read_and_searches_it_with_grep(self) -> None:
        researcher = STARTER_ARCHETYPES["researcher"]
        soul = render(researcher.soul_template, {**_SAMPLE_VARIABLES, "role": "researcher"})

        assert "Open a stored copy with `read` and search it with `grep`" in soul
        assert "Sources read: <url> (read: <path>)" in soul


class TestTheMethodBlockFollowsTheWorkspaceKind:
    @pytest.mark.parametrize("name", ["lead", "implementer", "writer", "reviewer"])
    def test_a_workdir_method_names_no_repository_or_code(self, name: str) -> None:
        arch = {**BUILTIN_ARCHETYPES, **STARTER_ARCHETYPES}[name]
        rendered = render(arch.agents_template, {**_SAMPLE_VARIABLES, "role": name})

        swapped = method_for_workspace(rendered, workdir=True)
        method = swapped.split("## Red Lines")[0].split("## Method")[1].lower()

        assert "working directory" in method
        assert "repository" not in method and "code" not in method
        assert len(method) < 520

    def test_a_codebase_method_is_the_text_it_always_was(self) -> None:
        rendered = render(BUILTIN_ARCHETYPES["lead"].agents_template, _SAMPLE_VARIABLES)

        assert method_for_workspace(rendered, workdir=False) == rendered
        assert "a repository map" in rendered


@pytest.mark.parametrize("workdir", [False, True])
def test_the_memory_instruction_is_dropped_whole_from_either_method_block(workdir: bool) -> None:
    for archetype in BUILTIN_ARCHETYPES.values():
        rendered = method_for_workspace(archetype.agents_template, workdir=workdir)
        if MEMORY_INSTRUCTION not in rendered:
            continue
        trimmed = without_memory_instruction(rendered)
        assert "## Memory" not in trimmed
        assert trimmed.count("\n") == rendered.count("\n") - MEMORY_INSTRUCTION.count("\n")
        assert "- Find " in trimmed and "## Red Lines" in trimmed
        return
    pytest.fail("no built-in archetype carries the memory instruction")


def test_text_without_the_instruction_is_unchanged() -> None:
    assert without_memory_instruction("## Method\n- Do it.\n") == "## Method\n- Do it.\n"
