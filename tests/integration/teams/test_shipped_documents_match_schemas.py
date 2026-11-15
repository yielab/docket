"""Every YAML document docket ships validates against the generated schema of its own kind.

The schemas in ``docs/contracts/config-v1`` are what an editor checks a document against; the
loaders are the truth. A shipped document the schema rejects means the schema describes something
the loaders do not accept, so it fails here first, not in an operator's editor.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
import yaml

import docket.kernel.templates as _templates

SUBJECT = "docket.teams.config_models"

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "config-v1"
_TEMPLATES = Path(_templates.__file__).resolve().parent.parent / "templates"


def _schemas() -> dict[str, dict[str, Any]]:
    return {
        p.name.removesuffix(".schema.json"): json.loads(p.read_text())
        for p in sorted(_SCHEMA_DIR.glob("*.schema.json"))
    }


def _shipped() -> list[tuple[str, Path, dict[str, Any]]]:
    """(kind, path, document) for every shipped YAML document whose kind has a schema."""
    kinds = _schemas()
    found: list[tuple[str, Path, dict[str, Any]]] = []
    for path in sorted([*_TEMPLATES.rglob("*.yaml"), *_TEMPLATES.rglob("*.yml")]):
        for doc in yaml.safe_load_all(path.read_text()):
            if isinstance(doc, dict) and doc.get("kind") in kinds:
                found.append((str(doc["kind"]), path, doc))
    return found


def _errors(kind: str, doc: dict[str, Any]) -> list[str]:
    validator = jsonschema.Draft202012Validator(_schemas()[kind])
    return [
        f"{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in validator.iter_errors(doc)
    ]


_CASES = _shipped()


def test_the_walk_finds_the_shipped_documents() -> None:
    kinds = {kind for kind, _, _ in _CASES}
    assert {"policy", "pipeline", "pod"} <= kinds


@pytest.mark.parametrize(
    ("kind", "path", "doc"),
    _CASES,
    ids=[str(p.relative_to(_TEMPLATES)) for _, p, _ in _CASES],
)
def test_a_shipped_document_matches_its_schema(kind: str, path: Path, doc: dict[str, Any]) -> None:
    assert _errors(kind, doc) == []


def test_a_planted_unknown_key_is_rejected(tmp_path: Path) -> None:
    """The guard seen failing: the same walk rejects a shipped document with one extra key."""
    source = _TEMPLATES / "policies" / "block-destructive.yaml"
    copy = tmp_path / "block-destructive.yaml"
    copy.write_text(source.read_text() + "plantedUnknownKey: true\n")
    doc = yaml.safe_load(copy.read_text())
    errors = _errors("policy", doc)
    assert any("plantedUnknownKey" in e for e in errors)
