"""The upkeep recipe on a ``build`` pod: a routine of the recipe fires on a codebase pod.

Nothing in the routine sweep reads the workspace kind; this pins that the recipe's document, applied
the way an operator applies it (``docket pod update``), is one task on the pod's own pipeline, and
that the pod is set to require a verify command to judge the change.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from tests.support import pods as _support_pods
from tests.support.pods import build_pod

from docket.kernel.home import current_home
from docket.kernel.templates import RECIPES_DIR
from docket.tasks.application import routines
from docket.tasks.application.repository import TaskRepository
from docket.teams import pod
from docket.teams import pod_settings as _pod_settings
from docket.teams.apply import plan as _pod_apply
from docket.teams.apply import write as _write

pod_home = _support_pods.pod_home

SUBJECT = "docket.teams.apply.plan"

RECIPE = RECIPES_DIR / "upkeep"


def _at(day: int, hour: int, minute: int = 0) -> float:
    return datetime(2026, 11, day, hour, minute, tzinfo=UTC).timestamp()


@pytest.fixture()
def build_pod_with_upkeep(pod_home: Path) -> str:
    build_pod("demo", pod.DEFAULT_POD_ROLES, codebase="/src/demo")
    _write.apply(_pod_apply.plan_apply("demo", RECIPE))
    return "demo"


def test_the_pod_is_a_codebase_pod_and_the_recipe_adds_its_routine(
    build_pod_with_upkeep: str,
) -> None:
    assert _pod_settings.workspace_kind("demo") == "codebase"
    loaded, problems = routines.load_routines("demo")
    assert problems == []
    assert [r.name for r in loaded] == ["stale-docs"]
    assert (current_home().pod_config_dir("demo") / "routines" / "stale-docs.yaml").is_file()


def test_the_routine_queues_one_task_on_the_pods_own_pipeline(build_pod_with_upkeep: str) -> None:
    # The first sighting fires nothing; the next Monday 05:00 slot fires once.
    routines.fire_due(_at(1, 12))
    first = routines.fire_due(_at(2, 5, 10))
    again = routines.fire_due(_at(2, 5, 11))

    assert (len(first), again) == (1, [])
    (task,) = TaskRepository.for_pod("demo").list()
    assert task.id == first[0]
    assert task.channel == "routine"
    assert task.idempotency_key == "routine:stale-docs:2026-11-02T05:00:00Z"
    assert task.pipeline is None  # the pod's own pipeline runs it, not one the recipe ships


def test_the_task_names_its_class_and_its_one_directory_and_what_it_never_does(
    build_pod_with_upkeep: str,
) -> None:
    document = yaml.safe_load((RECIPE / "routines" / "stale-docs.yaml").read_text("utf-8"))
    text = " ".join(str(document["task"]["description"]).split())

    assert text.startswith("Upkeep, class: stale documentation. Boundary: the docs/ directory")
    assert "do not merge or push" in text
    routines.fire_due(_at(1, 12))
    routines.fire_due(_at(2, 5, 10))
    (task,) = TaskRepository.for_pod("demo").list()
    assert " ".join(task.description.split()) == text


def test_the_recipe_sets_the_pod_to_require_a_verify_command(build_pod_with_upkeep: str) -> None:
    assert _pod_settings.PodSettings.load_for("demo").require_verify is True
