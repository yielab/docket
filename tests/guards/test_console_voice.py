"""Ratchet: Rich markup literals outside interfaces/cli/render/ui.py only fall.

Every colour, weight and symbol belongs to ``interfaces/cli/render/ui.py``. ``console_voice_baseline.txt`` records
how many markup literals (``[green]``, ``[bold]``, ...) each other module still carries; a
module's count may not rise and an unlisted module may not gain one. A card that rewrites a
module through ``ui`` lowers its entry in the same commit, via ``--write``.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import docket

SRC = Path(docket.__file__).resolve().parent
BASELINE = Path(__file__).with_name("console_voice_baseline.txt")
_MARKUP = re.compile(r"\[(?:bold|dim|green|red|yellow|cyan|magenta|blue|white)[^\]]*\]")


def count_literals() -> dict[str, int]:
    counts: dict[str, int] = {}
    for path in sorted(SRC.rglob("*.py")):
        rel = path.relative_to(SRC).as_posix()
        if rel == "interfaces/cli/render/ui.py":
            continue
        n = len(_MARKUP.findall(path.read_text(encoding="utf-8")))
        if n:
            counts[rel] = n
    return counts


def printed_literals(chars: str) -> list[str]:
    """``path:line`` of every string literal carrying one of ``chars`` under ``interfaces/cli``.

    ``ui.py`` owns the symbol table; docstrings are prose, not output."""
    found: list[str] = []
    for path in sorted((SRC / "interfaces" / "cli").rglob("*.py")):
        rel = path.relative_to(SRC).as_posix()
        if rel == "interfaces/cli/render/ui.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstrings = {
            id(node.body[0].value)
            for node in ast.walk(tree)
            if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
            and node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
        }
        found += [
            f"{rel}:{node.lineno}"
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and any(ch in node.value for ch in chars)
            and id(node) not in docstrings
        ]
    return sorted(found)


def separator_literals() -> list[str]:
    return printed_literals("\u00b7")


def mark_literals() -> list[str]:
    return printed_literals("\u2713\u2717\u26a0\u2192\u25b6\u23f8")


def read_baseline() -> dict[str, int]:
    out: dict[str, int] = {}
    for line in BASELINE.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, _, n = line.rpartition(" ")
            out[name] = int(n)
    return out


def test_no_module_gains_a_markup_literal() -> None:
    base = read_baseline()
    bad = [
        f"{mod}: {n} > {base.get(mod, 0)}"
        for mod, n in count_literals().items()
        if n > base.get(mod, 0)
    ]
    assert not bad, "console voice ratchet regressed (use ui.* instead):\n" + "\n".join(bad)


def test_no_command_writes_the_separator_literally() -> None:
    bad = separator_literals()
    assert not bad, "write the detail separator as ui.sep() (plain mode prints '-'):\n" + "\n".join(
        bad
    )


def test_no_command_writes_a_mark_literally() -> None:
    bad = mark_literals()
    assert not bad, "ask ui.mark(name) for a mark (plain mode prints ASCII):\n" + "\n".join(bad)


if __name__ == "__main__" and "--write" in sys.argv:
    lines = ["# Rich markup literals outside ui.py; shrink-only, regenerate with --write"]
    lines += [f"{m} {n}" for m, n in count_literals().items()]
    BASELINE.write_text("\n".join(lines) + "\n", encoding="utf-8")
