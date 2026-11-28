"""Guard: a shipped recipe's pipelines name no command and no provider's model.

ROADMAP 5.5.1 rule 2 and pod-blueprints.spec.md ("The recipe library", requirement 73): a
recipe's check is the pod's own ``verify`` command, and a step's ``model`` is a class. A ``run``
step carries a literal shell command, which names a runner and reads as a pass wherever that
runner is missing; a ``<provider>/<id>`` model ties the recipe to one vendor. The checker takes
a directory so a planted recipe can be shown failing; the walk applies it to the shipped library.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

import docket.kernel.templates as _templates
from docket.teams.role_schema import MODEL_CLASSES

SUBJECT = "docket.kernel.templates"


def _pipeline_files(recipes: Path) -> list[Path]:
    """Every pipeline document of every recipe: ``<recipe>/pipeline.yaml`` and
    ``<recipe>/pipelines/*.yaml``."""
    return sorted(
        [*recipes.glob("*/pipeline.yaml"), *recipes.glob("*/pipelines/*.yaml")],
        key=lambda p: p.as_posix(),
    )


def _violations(node: Any, where: str) -> list[str]:
    """What in the parsed pipeline *node* is a ``run`` key or a model that is not a class."""
    found: list[str] = []
    if isinstance(node, dict):
        if "run" in node:
            found.append(f"{where}: a step has `run`")
        model = node.get("model")
        if "model" in node and model not in MODEL_CLASSES:
            found.append(f"{where}: `model: {model}` is not one of {sorted(MODEL_CLASSES)}")
        for value in node.values():
            found.extend(_violations(value, where))
    elif isinstance(node, list):
        for item in node:
            found.extend(_violations(item, where))
    return found


def neutrality_violations(recipes: Path) -> list[str]:
    """One line per `run` step or non-class `model` in a pipeline under *recipes*."""
    found: list[str] = []
    for path in _pipeline_files(recipes):
        where = path.relative_to(recipes).as_posix()
        found.extend(_violations(yaml.safe_load(path.read_text(encoding="utf-8")), where))
    return found


class TestShippedRecipesAreNeutral:
    def test_the_library_has_pipelines_to_walk(self) -> None:
        assert len(_pipeline_files(_templates.RECIPES_DIR)) >= 5

    def test_no_shipped_pipeline_has_a_run_step_or_a_provider_model(self) -> None:
        assert neutrality_violations(_templates.RECIPES_DIR) == []

    def test_a_planted_run_step_is_seen(self, tmp_path: Path) -> None:
        planted = tmp_path / "planted" / "pipeline.yaml"
        planted.parent.mkdir()
        planted.write_text(
            "kind: pipeline\nname: planted\nsteps:\n"
            "  - check: {run: 'make test'}\n  - build: implementer\n",
            encoding="utf-8",
        )
        assert neutrality_violations(tmp_path) == ["planted/pipeline.yaml: a step has `run`"]

    def test_a_planted_provider_model_is_seen_even_inside_a_parallel_group(
        self, tmp_path: Path
    ) -> None:
        planted = tmp_path / "planted" / "pipelines" / "fan.yaml"
        planted.parent.mkdir(parents=True)
        planted.write_text(
            "kind: pipeline\nname: fan\nsteps:\n"
            "  - fan:\n      parallel:\n"
            "        - a: {role: researcher, model: vendor/some-model}\n"
            "        - b: {role: researcher, model: cheap}\n",
            encoding="utf-8",
        )
        found = neutrality_violations(tmp_path)
        assert len(found) == 1 and "vendor/some-model" in found[0], found
