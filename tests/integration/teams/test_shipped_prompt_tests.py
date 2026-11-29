"""Every shipped prompt names a tests file that loads, with three to six cases
(test-framework.md, "Shipped prompt tests")."""

from __future__ import annotations

import pytest

from docket.kernel import templates as _templates
from docket.teams import prompt_tests, prompts

SUBJECT = "docket.teams.prompts"

_SHIPPED = sorted(
    (path.parent.name, path.stem) for path in _templates.PROMPT_TEMPLATES_DIR.glob("*/*.md")
)


@pytest.mark.parametrize(("layer", "name"), _SHIPPED)
def test_a_shipped_prompt_names_a_tests_file_that_loads(layer: str, name: str) -> None:
    loaded = prompts.shipped_prompt(layer, name)

    assert loaded.tests is not None, f"{layer}/{name} declares no `tests:`"
    assert loaded.tests.name == f"{name}.tests.yaml"
    cases = prompt_tests.load_cases(loaded.tests)
    assert 3 <= len(cases) <= 6
    assert len({case.name for case in cases}) == len(cases)


@pytest.mark.parametrize(("layer", "name"), _SHIPPED)
def test_a_prompt_that_declares_a_handoff_asserts_it_is_called(layer: str, name: str) -> None:
    """The Reviewer's verdict is read from the handoff or its last line, so its cases assert it."""
    loaded = prompts.shipped_prompt(layer, name)
    if loaded.output != "handoff/v1" or loaded.tests is None:
        pytest.skip("declares no handoff")

    asserted = {
        a.kind: a.value for case in prompt_tests.load_cases(loaded.tests) for a in case.assertions
    }
    assert asserted.get("calledHandoff") is True or (name == "reviewer" and "verdict" in asserted)
