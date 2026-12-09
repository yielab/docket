"""The shipped policy templates and the policy store, in a hermetic POLICIES_DIR.

The high-risk classes are built in and are tested with the gate (test_gate.py) and the
classifier (test_security.py), not here.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import ClassVar

import pytest

import docket.kernel.templates as _templates
from docket.governance import policy as _policy
from docket.governance.gate import render_tool_call
from docket.kernel.home import current_home, use_home

SUBJECT = "docket.governance.policy"

# ── fixture ──────────────────────────────────────────────────────────────────


@pytest.fixture()
def policies_dir(tmp_path: Path) -> Iterator[Path]:
    """Temp POLICIES_DIR containing all shipped templates."""
    d = tmp_path / "policies"
    d.mkdir()
    with use_home(dataclasses.replace(current_home(), policies_dir_override=d)):
        # Copy every shipped template so we get the full baseline set -- JSON or YAML, since
        # the baseline templates ship as short-form YAML.
        template_dir = _templates.POLICY_TEMPLATES_DIR
        for pattern in ("*.json", "*.yaml", "*.yml"):
            for f in template_dir.glob(pattern):
                shutil.copy(f, d / f.name)

        yield d


def _call_action(tool: str, args: dict[str, str]) -> str:
    """What the baseline policies answer one *tool* call carrying *args*."""
    call = _policy.ToolCallFacts(tool, args, lambda: "")
    return _policy.policy_eval_detail(
        "writer", "pre_tool_call", render_tool_call(tool, args), call=call
    ).action


class TestAFileIsNotAnAction:
    """The free-text clause of an `ask` template does not read a file tool's content
    (security-gates "Policy format v1" 8): a migration that drops a table drops nothing."""

    def test_a_migration_that_drops_a_table_is_written_freely(self, policies_dir: Path) -> None:
        args = {"path": "migrations/0002.sql", "content": "DROP TABLE legacy_orders;"}
        assert _call_action("write", args) == "allow"

    def test_dropping_the_table_from_the_shell_still_asks(self, policies_dir: Path) -> None:
        assert _bash_action("psql -c 'drop table legacy_orders'") == "require_approval"


class TestNotToolValidation:
    @pytest.mark.parametrize("value", [[], "", [""], 3, {"write": True}])
    def test_a_bad_not_tool_is_refused_naming_it(self, policies_dir: Path, value: object) -> None:
        f = _write_policy(
            policies_dir,
            "zz-not-tool.json",
            {
                "kind": "policy",
                "name": "zz-not-tool",
                "appliesTo": ["*"],
                "when": {"matches": "x", "notTool": value},
                "then": "ask",
            },
        )
        err = _policy.validate_policy(f)
        assert "notTool" in err
        assert "unknown predicate" not in err

    @pytest.mark.parametrize("value", ["write", ["write", "edit"]])
    def test_a_name_or_a_list_is_valid(self, policies_dir: Path, value: object) -> None:
        f = _write_policy(
            policies_dir,
            "zz-not-tool.json",
            {
                "kind": "policy",
                "name": "zz-not-tool",
                "appliesTo": ["*"],
                "when": {"matches": "x", "notTool": value},
                "then": "ask",
            },
        )
        assert _policy.validate_policy(f) == ""

    def test_not_tool_holds_on_a_text_only_hook(self, policies_dir: Path) -> None:
        f = _write_policy(
            policies_dir,
            "zz-input.json",
            {
                "kind": "policy",
                "name": "zz-input",
                "appliesTo": ["*"],
                "on": "input",
                "when": {"matches": "zebra", "notTool": ["write"]},
                "then": "block",
            },
        )
        assert _policy.validate_policy(f) == ""
        hit = _policy.policy_eval_detail("lead", "pre_input", "a zebra")
        assert (hit.action, hit.policy_id) == ("block", "zz-input")


# ── block-destructive targets ────────────────────────────────────────────────


_HEREDOC = (
    "python3 - <<'EOF'\nimport os\nopen(p,'w').write(s)\n"
    + "x = 1\n" * 12
    + "const k = process.env.KEY\nEOF"
)


def _bash_action(command: str) -> str:
    """What the baseline policies answer a ``bash`` call carrying *command*."""
    args = {"command": command}
    call = _policy.ToolCallFacts("bash", args, lambda: "")
    return _policy.policy_eval_detail(
        "implementer", "pre_tool_call", render_tool_call("bash", args), call=call
    ).action


def _bd_hit(policies_dir: Path, tool: str, args: dict[str, str]) -> bool:
    call = _policy.ToolCallFacts(tool, args, lambda: "")
    hit = _policy.policy_eval_detail(
        "implementer", "pre_tool_call", render_tool_call(tool, args), call=call
    )
    return hit.policy_id == "block-destructive"


class TestBlockDestructiveTargets:
    @pytest.mark.parametrize(
        "command",
        [
            "echo k=v > .env",
            "cat >> config/.env",
            "tee .env",
            "sed -i s/a/b/ .env",
            "cp x ~/.ssh/authorized_keys",
            "mv key .ssh/id_rsa",
        ],
    )
    def test_bash_write_to_the_path_is_gated(self, policies_dir: Path, command: str) -> None:
        assert _bd_hit(policies_dir, "bash", {"command": command})

    @pytest.mark.parametrize("tool", ["write", "edit"])
    @pytest.mark.parametrize("path", [".env", "app/.env", "~/.ssh/authorized_keys"])
    def test_write_tool_with_the_path_is_gated(
        self, policies_dir: Path, tool: str, path: str
    ) -> None:
        assert _bd_hit(policies_dir, tool, {"path": path, "content": "x"})

    @pytest.mark.parametrize(
        "command", [_HEREDOC, "grep -r process.env src/", "cat .env", "ls ~/.ssh/"]
    )
    def test_two_words_in_one_call_are_not_gated(self, policies_dir: Path, command: str) -> None:
        assert not _bd_hit(policies_dir, "bash", {"command": command})

    def test_write_tool_content_naming_the_path_is_not_gated(self, policies_dir: Path) -> None:
        assert not _bd_hit(policies_dir, "write", {"path": "a.py", "content": "load(.env)"})


# ── policy store integrity (fail closed) ─────────────────────────────────────


def _write_policy(policies_dir: Path, name: str, doc: object) -> Path:
    f = policies_dir / name
    f.write_text(doc if isinstance(doc, str) else json.dumps(doc), encoding="utf-8")
    return f


class TestBrokenPolicyFailsClosed:
    """A policy file that fails validation blocks instead of being silently skipped."""

    def test_uncompilable_regex_blocks_its_hook(self, policies_dir: Path) -> None:
        """One stray paren must deny the hook it guards, attributed to the file."""
        _write_policy(
            policies_dir,
            "zz-broken.json",
            {
                "kind": "policy",
                "name": "zz-broken",
                "appliesTo": ["*"],
                "on": "toolCall",
                "when": {"matches": "make\\s+deploy("},
                "then": "block",
                "message": "no deploys",
            },
        )
        hit = _policy.policy_eval_detail("implementer", "pre_tool_call", "ls src")
        assert hit.action == "block"
        assert "zz-broken.json" in hit.policy_id
        assert "zz-broken.json" in hit.message

    def test_uncompilable_regex_leaves_other_hooks_alone(self, policies_dir: Path) -> None:
        """The declared hook scopes the fail-closed verdict when it is readable."""
        _write_policy(
            policies_dir,
            "zz-broken.json",
            {
                "kind": "policy",
                "name": "zz-broken",
                "appliesTo": ["*"],
                "on": "toolCall",
                "when": {"matches": "("},
                "then": "block",
            },
        )
        assert (
            _policy.policy_eval_detail("implementer", "pre_output", "hello world").action == "allow"
        )

    def test_unreadable_json_blocks_every_hook(self, policies_dir: Path) -> None:
        """With nothing readable, the scope is every hook and every role."""
        _write_policy(policies_dir, "zz-mangled.json", '{"id": "zz", not json')
        for hook in ("pre_input", "pre_tool_call", "pre_output"):
            hit = _policy.policy_eval_detail("lead", hook, "hello world")
            assert hit.action == "block", hook
            assert "zz-mangled.json" in hit.policy_id

    def test_unknown_action_blocks(self, policies_dir: Path) -> None:
        """An action typo on a gating policy must not degrade to allow."""
        _write_policy(
            policies_dir,
            "zz-typo.json",
            {
                "kind": "policy",
                "name": "zz-typo",
                "appliesTo": ["*"],
                "on": "output",
                "when": {"matches": "secret"},
                "then": "blocc",
            },
        )
        assert (
            _policy.policy_eval_detail("reviewer", "pre_output", "nothing to see").action == "block"
        )

    def test_empty_pattern_blocks(self, policies_dir: Path) -> None:
        _write_policy(
            policies_dir,
            "zz-empty.json",
            {
                "kind": "policy",
                "name": "zz-empty",
                "appliesTo": ["*"],
                "on": "input",
                "when": {"matches": ""},
                "then": "block",
            },
        )
        assert _policy.policy_eval_detail("lead", "pre_input", "a task").action == "block"

    def test_broken_scope_respects_applies_to(self, policies_dir: Path) -> None:
        """A readable applies_to keeps the fail-closed verdict off other roles."""
        _write_policy(
            policies_dir,
            "zz-scoped.json",
            {
                "kind": "policy",
                "name": "zz-scoped",
                "appliesTo": ["implementer"],
                "on": "toolCall",
                "when": {"matches": "("},
                "then": "warn",
            },
        )
        assert _policy.policy_eval_detail("implementer", "pre_tool_call", "ls").action == "block"
        assert _policy.policy_eval_detail("lead", "pre_tool_call", "ls").action == "allow"


class TestValidateCompilesRegex:
    def test_uncompilable_pattern_is_invalid(self, policies_dir: Path) -> None:
        f = _write_policy(
            policies_dir,
            "zz-broken.json",
            {
                "kind": "policy",
                "name": "zz-broken",
                "appliesTo": ["*"],
                "on": "toolCall",
                "when": {"matches": "make\\s+deploy("},
                "then": "block",
            },
        )
        err = _policy.validate_policy(f)
        assert err != ""
        assert "pattern" in err


class TestPreOutputAction:
    def _doc(self, hook: str, then: str) -> dict[str, object]:
        return {
            "kind": "policy",
            "name": "zz-output",
            "appliesTo": ["*"],
            "on": hook,
            "when": {"matches": "zebra"},
            "then": then,
        }

    def test_ask_on_output_is_refused_naming_the_hook(self, policies_dir: Path) -> None:
        f = _write_policy(policies_dir, "zz-output.json", self._doc("output", "ask"))

        err = _policy.validate_policy(f)

        assert "pre_output" in err
        assert "then: ask" in err

    def test_an_ask_policy_on_output_fails_closed_when_loaded(self, policies_dir: Path) -> None:
        _write_policy(policies_dir, "zz-output.json", self._doc("output", "ask"))

        assert _policy.policy_eval_detail("lead", "pre_output", "a zebra").action == "block"

    @pytest.mark.parametrize(
        ("hook", "then"),
        [
            ("output", "warn"),
            ("output", "block"),
            ("output", "redact"),
            ("input", "ask"),
            ("toolCall", "ask"),
        ],
    )
    def test_every_other_pairing_stays_valid(
        self, policies_dir: Path, hook: str, then: str
    ) -> None:
        f = _write_policy(policies_dir, "zz-output.json", self._doc(hook, then))

        assert _policy.validate_policy(f) == ""


# ── pod policies ───────────────────────────────────────────────────────────────


class TestPodPolicies:
    """A pod's own policy directory joins the global set and can only add."""

    def test_pod_only_block_denies_only_that_pod(self, policies_dir: Path) -> None:
        pod_dir = current_home().pod_config_dir("p") / "policies"
        pod_dir.mkdir(parents=True)
        _write_policy(
            pod_dir,
            "deploy-block.json",
            {
                "kind": "policy",
                "name": "p-deploy-block",
                "appliesTo": ["*"],
                "on": "toolCall",
                "when": {"matches": "make deploy"},
                "then": "block",
            },
        )
        assert (
            _policy.policy_eval_detail(
                "implementer", "pre_tool_call", "make deploy", project="p"
            ).action
            == "block"
        )
        assert (
            _policy.policy_eval_detail(
                "implementer", "pre_tool_call", "make deploy", project="q"
            ).action
            == "allow"
        )

    def test_pod_file_cannot_override_a_global_block(self, policies_dir: Path) -> None:
        """Most-restrictive-wins: an `allow`-shaped pod file never downgrades a global block."""
        _write_policy(
            policies_dir,
            "global-block.json",
            {
                "kind": "policy",
                "name": "global-deploy-block",
                "appliesTo": ["*"],
                "on": "toolCall",
                "when": {"matches": "make deploy"},
                "then": "block",
            },
        )
        pod_dir = current_home().pod_config_dir("p") / "policies"
        pod_dir.mkdir(parents=True)
        _write_policy(
            pod_dir,
            "deploy-allow.json",
            {
                "kind": "policy",
                "name": "p-deploy-allow",
                "appliesTo": ["*"],
                "on": "toolCall",
                "when": {"matches": "make deploy"},
                "then": "allow",
            },
        )
        assert (
            _policy.policy_eval_detail(
                "implementer", "pre_tool_call", "make deploy", project="p"
            ).action
            == "block"
        )


# ── short form (ADR 0010) ────────────────────────────────────────────────────────


class TestNormalizePolicy:
    """The short form a person writes normalises to the in-memory canonical dict the engine
    evaluates; a canonical key in an authored policy is refused."""

    _SHORT: ClassVar[dict[str, object]] = {
        "kind": "policy",
        "name": "block-destructive",
        "description": "Gate destructive shell commands behind explicit approval",
        "appliesTo": ["*"],
        "when": {"matches": r"\brm\s+-[rf]"},
        "then": "ask",
        "message": "Destructive command requires operator approval before execution.",
    }
    _CANONICAL: ClassVar[dict[str, object]] = {
        "id": "block-destructive",
        "description": "Gate destructive shell commands behind explicit approval",
        "applies_to": ["*"],
        "hook": "pre_tool_call",
        "match": {"type": "regex", "pattern": r"\brm\s+-[rf]"},
        "action": "require_approval",
        "message": "Destructive command requires operator approval before execution.",
    }

    def test_short_form_normalizes_to_canonical(self) -> None:
        assert _policy.normalize_policy(self._SHORT) == self._CANONICAL

    def test_a_canonical_document_is_refused_naming_the_short_form_keys(self) -> None:
        with pytest.raises(ValueError) as exc_info:
            _policy.normalize_policy(self._CANONICAL)

        message = str(exc_info.value)
        for canonical, short in (
            ("id", "name"),
            ("applies_to", "appliesTo"),
            ("hook", "on"),
            ("action", "then"),
            ("match", "when: {matches: ...}"),
        ):
            assert f"replace `{canonical}` with `{short}`" in message

    def test_a_canonical_file_fails_closed_and_the_audit_names_the_short_form_key(
        self, tmp_path: Path
    ) -> None:
        d = tmp_path / "policies"
        d.mkdir()
        with use_home(dataclasses.replace(current_home(), policies_dir_override=d)):
            (d / "p.json").write_text(json.dumps(self._CANONICAL), encoding="utf-8")

            hit = _policy.policy_eval_detail("implementer", "pre_tool_call", "ls src")

            assert hit.action == "block"
            assert "replace `applies_to` with `appliesTo`" in hit.message

    def test_unknown_kind_is_refused(self) -> None:
        with pytest.raises(ValueError, match="policy"):
            _policy.normalize_policy({"kind": "pipeline", "name": "x"})


class TestStructuredPredicates:
    """A `when` predicate can test the tool call itself, not just its rendered text."""

    def test_tool_and_path_predicate(self, tmp_path: Path) -> None:
        d = tmp_path / "policies"
        d.mkdir()
        with use_home(dataclasses.replace(current_home(), policies_dir_override=d)):
            _write_policy(
                d,
                "gh-workflow-write.json",
                {
                    "kind": "policy",
                    "name": "gh-workflow-write",
                    "appliesTo": ["*"],
                    "on": "toolCall",
                    "when": {"tool": "write", "path": ".github/**"},
                    "then": "ask",
                },
            )
            allow_call = _policy.ToolCallFacts("write", {"path": "src/x.py"}, lambda: "")
            assert (
                _policy.policy_eval_detail(
                    "implementer", "pre_tool_call", "", call=allow_call
                ).action
                == "allow"
            )
            ask_call = _policy.ToolCallFacts("write", {"path": ".github/x.yml"}, lambda: "")
            assert (
                _policy.policy_eval_detail("implementer", "pre_tool_call", "", call=ask_call).action
                == "require_approval"
            )


class TestTaskPolicies:
    """A task's block-only documents evaluate in addition to the file policies, in one scope."""

    def _doc(self, **fields: object) -> dict[str, object]:
        return {
            "kind": "policy",
            "name": "mine",
            "appliesTo": ["*"],
            "when": {"tool": "write"},
            "then": "block",
        } | fields

    def test_a_task_document_blocks_under_the_task_restriction_id(self, tmp_path: Path) -> None:
        with use_home(dataclasses.replace(current_home(), policies_dir_override=tmp_path)):
            call = _policy.ToolCallFacts("write", {"path": "a"}, lambda: "")
            doc = _policy.task_policy_document(self._doc())

            with _policy.task_policies([doc]):
                hit = _policy.policy_eval_detail("implementer", "pre_tool_call", "", call=call)
            outside = _policy.policy_eval_detail("implementer", "pre_tool_call", "", call=call)

            assert (hit.action, hit.policy_id) == ("block", "task-restriction")
            assert outside.action == "allow"

    def test_a_task_document_never_loosens_a_file_policy(self, tmp_path: Path) -> None:
        with use_home(dataclasses.replace(current_home(), policies_dir_override=tmp_path)):
            _write_policy(
                tmp_path,
                "global.json",
                {
                    "kind": "policy",
                    "name": "global-block",
                    "appliesTo": ["*"],
                    "on": "toolCall",
                    "when": {"tool": "write"},
                    "then": "block",
                },
            )
            call = _policy.ToolCallFacts("write", {"path": "a"}, lambda: "")
            with _policy.task_policies([_policy.task_policy_document(self._doc(then="block"))]):
                hit = _policy.policy_eval_detail("implementer", "pre_tool_call", "", call=call)

            assert hit.policy_id == "global-block"

    def test_only_a_valid_block_document_is_accepted(self) -> None:
        with pytest.raises(ValueError, match="only block"):
            _policy.task_policy_document(self._doc(then="warn"))
        with pytest.raises(ValueError, match="mapping"):
            _policy.task_policy_document("block everything")
        with pytest.raises(ValueError, match="match or when"):
            _policy.task_policy_document(
                {"kind": "policy", "name": "x", "appliesTo": ["*"], "then": "block"}
            )

    def test_the_denied_tools_document_blocks_each_named_tool(self) -> None:
        doc = _policy.denied_tools_document(["write", "edit"])
        facts = [_policy.ToolCallFacts(t, {}, lambda: "") for t in ("write", "edit", "read")]

        with _policy.task_policies([doc]):
            actions = [
                _policy.policy_eval_detail("implementer", "pre_tool_call", "", call=f).action
                for f in facts
            ]

        assert actions == ["block", "block", "allow"]


class TestWhenArgs:
    """`when.args` maps an argument path to one comparison (security-gates "Policy format v1" 4)."""

    @staticmethod
    def _error(args: object) -> str:
        doc = {
            "kind": "policy",
            "name": "cap",
            "appliesTo": ["*"],
            "when": {"tool": "pay", "args": args},
            "then": "block",
        }
        try:
            _policy.task_policy_document(doc)
        except ValueError as exc:
            return str(exc)
        return ""

    @pytest.mark.parametrize(
        "args",
        [
            {"n": {"eq": "10"}},
            {"n": {"ne": None}},
            {"n": {"gt": 1}},
            {"n": {"gte": 1.5}},
            {"n": {"lt": 0}},
            {"n": {"lte": 3}},
            {"n": {"in": ["a", 2]}},
            {"a.b": {"gt": 1}, "c": {"eq": True}},
        ],
    )
    def test_a_well_formed_mapping_is_valid(self, args: object) -> None:
        assert self._error(args) == ""

    @pytest.mark.parametrize(
        ("args", "named"),
        [
            ({}, "args"),
            ([], "args"),
            ({"n": 3}, "n"),
            ({"n": {}}, "n"),
            ({"n": {"gt": 1, "lt": 5}}, "n"),
            ({"n": {"near": 1}}, "near"),
            ({"n": {"in": []}}, "in"),
            ({"n": {"in": 3}}, "in"),
            ({"n": {"gt": "10"}}, "gt"),
            ({"n": {"lte": True}}, "lte"),
            ({"": {"gt": 1}}, "args"),
        ],
    )
    def test_a_malformed_mapping_is_refused_naming_the_path_and_operator(
        self, args: object, named: str
    ) -> None:
        err = self._error(args)

        assert err and named in err

    @pytest.mark.parametrize(
        ("op", "value", "arg", "fires"),
        [
            ("eq", 10, 10, True),
            ("eq", 10, "10", False),
            ("eq", 1, True, False),
            ("ne", "a", "b", True),
            ("ne", "a", "a", False),
            ("in", ["a", "b"], "b", True),
            ("in", [10], "10", False),
            ("gt", 10, 11, True),
            ("gt", 10, 10, False),
            ("gte", 10, 10, True),
            ("lt", 10, 9.5, True),
            ("lt", 10, 10, False),
            ("lte", 10, 10, True),
        ],
    )
    def test_each_operator_compares_by_value_without_coercion(
        self, op: str, value: object, arg: object, fires: bool
    ) -> None:
        doc = _policy.task_policy_document(
            {
                "kind": "policy",
                "name": "cap",
                "appliesTo": ["*"],
                "when": {"tool": "pay", "args": {"n": {op: value}}},
                "then": "block",
            }
        )
        call = _policy.ToolCallFacts("pay", {"n": arg}, lambda: "")

        with _policy.task_policies([doc]):
            hit = _policy.policy_eval_detail("lead", "pre_tool_call", "", call=call)

        assert (hit.action == "block") is fires

    def test_a_missing_argument_or_a_text_only_hook_never_matches(self) -> None:
        doc = _policy.task_policy_document(
            {
                "kind": "policy",
                "name": "cap",
                "appliesTo": ["*"],
                "on": "input",
                "when": {"args": {"n": {"ne": 1}}},
                "then": "block",
            }
        )

        with _policy.task_policies([doc]):
            hit = _policy.policy_eval_detail("lead", "pre_input", "text")

        assert hit.action == "allow"

    def test_args_composes_with_a_sibling_predicate_inside_any_of(self) -> None:
        doc = _policy.task_policy_document(
            {
                "kind": "policy",
                "name": "cap",
                "appliesTo": ["*"],
                "when": {
                    "anyOf": [
                        {"tool": "pay", "args": {"n": {"gt": 5}}},
                        {"tool": "refund", "args": {"n": {"gt": 1}}},
                    ]
                },
                "then": "block",
            }
        )

        def action(tool: str, n: int) -> str:
            call = _policy.ToolCallFacts(tool, {"n": n}, lambda: "")
            with _policy.task_policies([doc]):
                return _policy.policy_eval_detail("lead", "pre_tool_call", "", call=call).action

        assert [action("pay", 6), action("pay", 2), action("refund", 2), action("other", 9)] == [
            "block",
            "allow",
            "block",
            "allow",
        ]
