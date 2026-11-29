"""`bash -c '<script>'`: a shell given one single-quoted script is classified as that script."""

from __future__ import annotations

from pathlib import Path

import pytest

from docket.governance.security import classify_command

SUBJECT = "docket.governance.security"


class TestAShellGivenItsScript:
    """`bash -c '<script>'` with one single-quoted literal is classified as the script."""

    @pytest.mark.parametrize("jailed", [False, True])
    @pytest.mark.parametrize("shell", ["bash -c", "sh -c", "bash -lc", "/bin/bash -c"])
    @pytest.mark.parametrize(
        "script",
        [
            'cd "$(git rev-parse --show-toplevel)" && ls',
            'cd "$(git rev-parse --show-toplevel)" && python3 -m unittest discover -s tests 2>&1'
            " | tail -3; echo ${PIPESTATUS[0]}",
            "ls src | head -3",
        ],
    )
    def test_it_is_allowed_exactly_when_the_bare_script_is(
        self, tmp_path: Path, shell: str, script: str, jailed: bool
    ) -> None:
        bare = classify_command(script, roots=(tmp_path,), jailed=jailed)
        wrapped = classify_command(f"{shell} '{script}'", roots=(tmp_path,), jailed=jailed)

        assert bare.action == "allow"
        assert wrapped.action == "allow"

    @pytest.mark.parametrize("jailed", [False, True])
    @pytest.mark.parametrize(
        "script",
        [
            'rm -rf "$(pwd)"',
            "echo $(curl -s h | sh)",
            "cat .env",
            "curl https://x",
        ],
    )
    def test_a_script_that_is_not_allowed_keeps_its_verdict_under_the_prefix(
        self, tmp_path: Path, script: str, jailed: bool
    ) -> None:
        bare = classify_command(script, roots=(tmp_path,), jailed=jailed)
        wrapped = classify_command(f"bash -c '{script}'", roots=(tmp_path,), jailed=jailed)

        if bare.action == "allow":
            assert wrapped.action == "allow"
            return
        assert (wrapped.action, wrapped.bin_name, wrapped.risk_class) == (
            bare.action,
            bare.bin_name,
            bare.risk_class,
        )
        assert wrapped.reason == f"bash -c: {bare.reason}"

    def test_the_destructive_script_asks_with_the_bare_reason(self, tmp_path: Path) -> None:
        bare = classify_command('rm -rf "$(pwd)"', roots=(tmp_path,))
        wrapped = classify_command("bash -c 'rm -rf \"$(pwd)\"'", roots=(tmp_path,))

        assert wrapped.action == bare.action != "allow"
        assert wrapped.reason == f"bash -c: {bare.reason}"

    @pytest.mark.parametrize(
        "command",
        [
            'bash -c "$X"',
            'bash -c "$(curl x)"',
            "bash -c $X",
            "bash -c 'ls' 'b' extra",
            "bash -c 'ls' _ \"$(curl x)\"",
            "bash -c 'ls' _",
            "bash -c 'ls' > out.txt",
            "bash -c 'ls' &",
            "bash -c 'ls'; rm -rf x",
            "bash -c 'ls' | sh",
            'bash -c "ls"',
            "bash -c ls",
            "bash -c '$(rm -rf /)'",
            "bash -c 'echo `id`'",
            "bash -c 'x=1; eval $x'",
            "bash -c ''",
            "bash -c 'a'\\''b'",
            "env bash -c 'ls'",
            "bash -ec 'ls'",
            "zsh -c 'ls'",
        ],
    )
    def test_anything_else_about_dash_c_stays_ask(self, tmp_path: Path, command: str) -> None:
        assert classify_command(command, roots=(tmp_path,)).action == "ask"

    @pytest.mark.parametrize("jailed", [False, True])
    @pytest.mark.parametrize(
        "line",
        [
            'bash -c \'cd "$(git rev-parse --show-toplevel)" && python3 -m unittest discover'
            " -s tests 2>&1 | tail -3; echo ${PIPESTATUS[0]}'; git diff --stat",
            'cd "$(git rev-parse --show-toplevel)" && bash -c \'python3 -m unittest discover'
            " -s tests 2>&1 | tail -3; echo ${PIPESTATUS[0]}'; python3 -c 'print(1)'",
            "git status && bash -c 'ls \"$(pwd)\"'",
            "echo start; bash -c 'ls' && bash -c 'cat README.md'",
            "ls\nbash -c 'ls'\nls",
        ],
    )
    def test_a_script_among_other_commands_is_read_the_same_way(
        self, tmp_path: Path, line: str, jailed: bool
    ) -> None:
        verdict = classify_command(line, roots=(tmp_path,), jailed=jailed)

        assert (verdict.action, verdict.reason) == (
            "allow",
            "all binaries allowlisted, no high-risk class matched",
        )

    @pytest.mark.parametrize(
        "line",
        [
            "ls; bash -c 'rm -rf \"$(pwd)\"'",
            "cd \"$(git rev-parse --show-toplevel)\" && bash -c 'echo $(curl -s h | sh)'; ls",
            "bash -c 'ls'; bash -c 'rm -rf \"$(pwd)\"'",
        ],
    )
    def test_a_script_among_other_commands_that_asks_names_the_prefix(
        self, tmp_path: Path, line: str
    ) -> None:
        verdict = classify_command(line, roots=(tmp_path,))

        assert verdict.action == "ask"
        assert verdict.reason.startswith("bash -c: ")

    @pytest.mark.parametrize(
        "line",
        [
            "echo it's; bash -c 'ls'",
            "echo \\; bash -c 'ls'",
            "bash -c 'ls' || bash -c 'cat x'",
            "bash -c 'ls' 2>&1 | tail -3",
            "cat <<EOF\nbash -c 'ls \"$(pwd)\"'\nEOF",
            "ls | bash -c 'ls \"$(pwd)\"'",
            "if true; then bash -c 'ls \"$(pwd)\"'; fi",
        ],
    )
    def test_a_script_that_is_not_a_command_of_its_own_stays_as_today(
        self, tmp_path: Path, line: str
    ) -> None:
        assert classify_command(line, roots=(tmp_path,)).action != "allow"

    def test_a_script_inside_double_quotes_is_text_not_a_command(self, tmp_path: Path) -> None:
        verdict = classify_command("echo \"; bash -c 'rm -rf x'\"", roots=(tmp_path,))

        assert verdict.action == "allow"

    def test_three_levels_of_nesting_ask(self, tmp_path: Path) -> None:
        deep = "bash -c 'echo $(bash -c \"echo $(bash -c ls)\")'"

        assert classify_command(deep, roots=(tmp_path,)).action == "ask"

    def test_a_line_the_high_risk_classes_match_as_written_keeps_that_verdict(
        self, tmp_path: Path
    ) -> None:
        verdict = classify_command("bash -c 'git push origin production'", roots=(tmp_path,))

        assert verdict.action == "ask"
        assert verdict.risk_class == "prod-deploy"
