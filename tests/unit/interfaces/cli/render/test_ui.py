"""The console voice: plain mode, error shape, tables that never cut a word."""

from __future__ import annotations

import io
import os
import re
import sys

import pytest
from rich.text import Text

from docket.interfaces.cli.render import ui

SUBJECT = "docket.interfaces.cli.render.ui"

_ESC = re.compile("\x1b")
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_SENTENCE = " ".join(f"word{i:02d}" for i in range(34))


class _Tty(io.StringIO):
    def isatty(self) -> bool:
        return True


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("NO_COLOR", "FORCE_COLOR", "COLUMNS"):
        monkeypatch.delitem(os.environ, name, raising=False)
    monkeypatch.setitem(os.environ, "TERM", "xterm-256color")


def _terminal(monkeypatch: pytest.MonkeyPatch, columns: int) -> _Tty:
    out = _Tty()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr("shutil.get_terminal_size", lambda *_a: os.terminal_size((columns, 24)))
    return out


def test_piped_success_is_plain_ascii_without_escape_codes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.success("pod created")
    out = capsys.readouterr().out
    assert out.strip() == "ok pod created"
    assert not _ESC.search(out)


def test_error_with_a_next_action_is_one_line_on_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.error("pod x not found", "Run docket status")
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "x pod x not found. Run docket status"


def test_no_color_forces_plain_even_on_a_tty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr("sys.stdout", type("T", (io.StringIO,), {"isatty": lambda s: True})())
    assert ui.is_plain()


def test_table_wraps_a_long_cell_and_every_word_survives(
    capsys: pytest.CaptureFixture[str],
) -> None:
    cell = "requires approval before every outbound network call"
    assert len(cell) > 40
    ui.table([["policy", cell]], ["name", "rule"], width=30)
    out = capsys.readouterr().out
    assert max(len(line) for line in out.splitlines()) <= 30
    assert set(cell.split()) <= set(out.split())


def test_a_long_line_wraps_at_spaces_on_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 60)
    assert len(_SENTENCE) > 200
    ui.console.print(_SENTENCE)
    lines = out.getvalue().splitlines()
    assert len(lines) > 1
    assert max(len(line) for line in lines) <= 60
    assert " ".join(line.rstrip() for line in lines) == _SENTENCE


def test_a_long_line_stays_whole_when_stdout_is_a_pipe(capsys: pytest.CaptureFixture[str]) -> None:
    ui.console.print(_SENTENCE)
    assert capsys.readouterr().out == _SENTENCE + "\n"


def test_force_color_on_a_pipe_gives_colour_and_one_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(os.environ, "FORCE_COLOR", "1")
    ui.console.print(f"[green]{_SENTENCE}[/green]")
    out = capsys.readouterr().out
    assert _ESC.search(out)
    assert len(out.splitlines()) == 1


@pytest.mark.parametrize(
    ("env", "tty", "plain"),
    [
        ({}, True, False),
        ({}, False, True),
        ({"NO_COLOR": "1"}, True, True),
        ({"NO_COLOR": "1", "FORCE_COLOR": "1"}, False, True),
        ({"TERM": "dumb"}, True, True),
        ({"FORCE_COLOR": "1"}, False, False),
        ({"FORCE_COLOR": "0"}, False, True),
        ({"FORCE_COLOR": ""}, False, True),
    ],
)
def test_plain_mode_follows_no_color_term_and_force_color(
    monkeypatch: pytest.MonkeyPatch, env: dict[str, str], tty: bool, plain: bool
) -> None:
    if tty:
        _terminal(monkeypatch, 80)
    for name, val in env.items():
        monkeypatch.setitem(os.environ, name, val)
    assert ui.is_plain() is plain


def test_no_color_with_force_color_prints_no_escape_codes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(os.environ, "NO_COLOR", "1")
    monkeypatch.setitem(os.environ, "FORCE_COLOR", "1")
    ui.console.print("[green]x[/green]")
    ui.header("pod", "app")
    assert not _ESC.search(capsys.readouterr().out)


def test_header_with_no_name_is_the_wordmark_and_the_noun(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.header("pod")
    assert capsys.readouterr().out == "\ndocket - pod\n"


def test_header_with_a_name_adds_it_after_the_noun(capsys: pytest.CaptureFixture[str]) -> None:
    ui.header("pod", "app-dev")
    assert capsys.readouterr().out == "\ndocket - pod app-dev\n"


def test_header_wordmark_is_brand_and_the_name_is_accent(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 80)
    ui.header("pod", "app-dev")
    line = out.getvalue().splitlines()[1]
    assert line.startswith("\x1b[1;38;5;")
    assert _ANSI.sub("", line) == "docket · pod app-dev"
    assert "\x1b[36mapp-dev" in line


def test_table_header_is_bold_and_a_body_cell_is_not(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(os.environ, "FORCE_COLOR", "1")
    ui.table([["alpha", "beta"]], ["name", "rule"], width=40)
    lines = capsys.readouterr().out.splitlines()
    head = next(line for line in lines if "name" in line)
    body = next(line for line in lines if "alpha" in line)
    assert "\x1b[1m" in head
    assert "\x1b[1m" not in body


def test_unset_is_a_dash_in_plain_mode_and_an_em_dash_otherwise(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert ui.unset() == "-"
    _terminal(monkeypatch, 80)
    assert ui.unset() == ui.UNSET == "\u2014"


def test_fields_align_the_values_and_mark_an_empty_one(capsys: pytest.CaptureFixture[str]) -> None:
    ui.fields([("model", "haiku"), ("budget tokens", "9.2k"), ("notes", "")])
    assert capsys.readouterr().out.splitlines() == [
        "  model          haiku",
        "  budget tokens  9.2k",
        "  notes          -",
    ]


def test_fields_wrap_a_long_value_inside_its_column(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 40)
    ui.fields([("path", _SENTENCE), ("id", "x")], indent=1)
    lines = _ANSI.sub("", out.getvalue()).splitlines()
    assert max(len(line) for line in lines) <= 40
    body = lines[:-1]
    assert body[0].startswith(" path  word00")
    assert all(line.startswith(" " * 7) for line in body[1:])
    assert " ".join(line[7:] for line in body) == _SENTENCE
    assert lines[-1] == " id    x"


def test_fields_leave_a_long_value_whole_off_a_terminal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.fields([("path", _SENTENCE)])
    assert capsys.readouterr().out == f"  path  {_SENTENCE}\n"


def test_note_is_one_dim_line_led_by_the_detail_symbol(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ui.note("nothing queued")
    assert capsys.readouterr().out == "- nothing queued\n"
    out = _terminal(monkeypatch, 80)
    ui.note("nothing queued")
    assert out.getvalue() == "\x1b[2m\u00b7 nothing queued\x1b[0m\n"


def test_guide_ends_with_the_setup_pointer_only_when_not_ready(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.guide([("docket init", "make a team")], ready=False)
    out = capsys.readouterr().out
    assert out.splitlines()[-1] == "Not set up yet? docket setup"
    ui.guide([("docket init", "make a team")], ready=True)
    assert "Not set up yet?" not in capsys.readouterr().out


def test_guide_tagline_starts_with_the_brand_wordmark(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 50)
    ui.guide([("docket init", "make a team")], ready=True)
    lines = out.getvalue().splitlines()
    assert lines[0].startswith("\x1b[1;38;5;")
    assert " ".join(_ANSI.sub("", line).strip() for line in lines[:2]) == ui.TAGLINE


def test_styled_wraps_text_in_its_role_and_escapes_markup() -> None:
    """A styled value carries its role's style and cannot open markup of its own."""
    assert ui.styled("accent", "task-1") == "[cyan]task-1[/cyan]"
    assert ui.styled("dim", "[x]") == "[dim]\\[x][/dim]"


_ROWS = (
    "   _         _       _",
    " _| |___ ___| |_ ___| |_",
    "| . | . |  _| '_| -_|  _|",
    "|___|___|___|_,_|___|_|",
)


def _terminals(monkeypatch: pytest.MonkeyPatch, columns: int) -> tuple[_Tty, _Tty]:
    err = _Tty()
    out = _terminal(monkeypatch, columns)
    monkeypatch.setattr(sys, "stderr", err)
    return out, err


def _stripped(stream: _Tty) -> list[str]:
    return _ANSI.sub("", stream.getvalue()).splitlines()


def test_the_wordmark_is_the_four_row_drawing_in_ascii() -> None:
    assert ui.WORDMARK == _ROWS
    assert all(row.isascii() for row in ui.WORDMARK)


def test_open_is_a_sixth_symbol_with_a_plain_form(monkeypatch: pytest.MonkeyPatch) -> None:
    assert ui.SYMBOLS["open"] == "\u25cb"
    assert ui.mark("open") == "-"
    _terminal(monkeypatch, 80)
    assert ui.mark("open") == "\u25cb"


@pytest.mark.parametrize("speak", [ui.success, ui.warn, ui.info, ui.note])
def test_a_wrapped_line_hangs_under_its_text_on_stdout(
    monkeypatch: pytest.MonkeyPatch, speak: object
) -> None:
    out = _terminal(monkeypatch, 40)
    text = " ".join(f"w{i:02d}" for i in range(30))
    speak(text)  # type: ignore[operator]
    lines = _stripped(out)
    assert len(lines) > 1
    assert max(len(line) for line in lines) <= 40
    assert lines[0][1] == " "
    assert all(line.startswith("  ") and line[2] != " " for line in lines[1:])
    assert " ".join(line[2:] for line in lines) == text


@pytest.mark.parametrize("speak", [ui.fail, ui.hint, ui.error])
def test_a_wrapped_line_hangs_under_its_text_on_stderr(
    monkeypatch: pytest.MonkeyPatch, speak: object
) -> None:
    _, err = _terminals(monkeypatch, 40)
    text = " ".join(f"w{i:02d}" for i in range(30))
    speak(text)  # type: ignore[operator]
    lines = _stripped(err)
    assert len(lines) > 1
    assert max(len(line) for line in lines) <= 40
    assert all(line.startswith("  ") and line[2] != " " for line in lines[1:])


def test_a_ninety_character_warning_wraps_two_columns_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = _terminal(monkeypatch, 40)
    ui.warn("x" * 4 + " " + " ".join(["yyyy"] * 17))
    lines = _stripped(out)
    assert lines[0].startswith("\u26a0 xxxx")
    assert len(lines) >= 3
    assert all(line.startswith("  ") for line in lines[1:])


def test_a_long_line_stays_whole_and_unindented_off_a_terminal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.warn(_SENTENCE)
    ui.error(_SENTENCE)
    captured = capsys.readouterr()
    assert captured.out == f"! {_SENTENCE}\n"
    assert captured.err == f"x [red]Error:[/red] {_SENTENCE}\n".replace(
        "[red]Error:[/red]", "Error:"
    )


def test_a_short_line_on_a_terminal_is_one_unbroken_line(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 80)
    ui.success("pod created")
    assert _stripped(out) == ["\u2713 pod created"]


def test_attention_prints_nothing_for_no_notices(capsys: pytest.CaptureFixture[str]) -> None:
    ui.attention([])
    assert capsys.readouterr().out == ""


def test_attention_puts_errors_before_warnings_with_the_command(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.attention(
        [
            ui.Notice("warn", "Sandbox off", "docket setup sandbox on"),
            ui.Notice("error", "No model endpoint", "docket setup provider add <name>"),
        ]
    )
    assert capsys.readouterr().out.splitlines() == [
        "",
        "x No model endpoint - docket setup provider add <name>",
        "! Sandbox off - docket setup sandbox on",
    ]


def test_attention_draws_the_symbols_and_roles_on_a_terminal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = _terminal(monkeypatch, 100)
    ui.attention(
        [ui.Notice("warn", "Sandbox off", "docket setup sandbox on"), ui.Notice("warn", "Quiet")]
    )
    lines = out.getvalue().splitlines()
    assert _ANSI.sub("", lines[1]) == "\u26a0 Sandbox off \u00b7 docket setup sandbox on"
    assert "\x1b[33m\u26a0" in lines[1]
    assert "\x1b[36mdocket setup sandbox on" in lines[1]
    assert _ANSI.sub("", lines[2]) == "\u26a0 Quiet"


def test_attention_past_the_limit_prints_one_more_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.attention([ui.Notice("warn", f"n{i}") for i in range(5)])
    lines = capsys.readouterr().out.splitlines()
    assert lines == ["", "! n0", "! n1", "! n2", "- 2 more: docket setup"]


def test_attention_text_with_brackets_is_printed_as_written(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.attention([ui.Notice("warn", "set [topic]", "docket x <a>")])
    assert capsys.readouterr().out.splitlines()[1] == "! set [topic] - docket x <a>"


def test_notice_is_frozen() -> None:
    notice = ui.Notice("warn", "x")
    assert notice.command == ""
    with pytest.raises(AttributeError):
        notice.text = "y"  # type: ignore[misc]


def test_flow_in_plain_mode_marks_a_missing_step_in_parentheses() -> None:
    assert ui.flow(["lead", "implementer"], missing=["reviewer"]) == (
        "lead -> implementer -> (reviewer)"
    )


def test_flow_on_a_terminal_draws_arrows_and_dims_the_missing_step(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _terminal(monkeypatch, 80)
    line = ui.flow(["lead", "implementer"], missing=["reviewer"])
    assert line == "lead \u2500\u25b6 implementer \u2504\u25b6 [dim]reviewer[/dim]"


def _shown(markup: str) -> str:
    """What a markup string prints as, without styling."""
    return Text.from_markup(markup).plain


def test_bar_in_plain_mode_is_ascii_and_clamped() -> None:
    assert _shown(ui.bar(0.5, width=10)) == "[#####.....]"
    assert _shown(ui.bar(7, width=4)) == "[####]"
    assert _shown(ui.bar(-1, width=4)) == "[....]"


@pytest.mark.parametrize(
    ("fraction", "role"),
    [(0.42, "green"), (0.79, "green"), (0.8, "yellow"), (1.0, "red"), (3, "red")],
)
def test_bar_draws_blocks_in_the_role_of_its_fill(
    monkeypatch: pytest.MonkeyPatch, fraction: float, role: str
) -> None:
    _terminal(monkeypatch, 80)
    drawn = ui.bar(fraction)
    assert drawn.startswith(f"[{role}]") and drawn.endswith(f"[/{role}]")
    body = drawn[len(role) + 2 : -(len(role) + 3)]
    assert len(body) == 20 and set(body) <= {"\u2588", "\u2591"}
    assert body.count("\u2588") == round(min(fraction, 1) * 20)


def test_spark_scales_each_value_to_the_largest(monkeypatch: pytest.MonkeyPatch) -> None:
    _terminal(monkeypatch, 80)
    assert ui.spark([1, 3, 2, 8, 5]) == "\u2581\u2583\u2582\u2588\u2585"
    assert ui.spark([0, 0]) == "\u2581\u2581"
    assert ui.spark([]) == ""


def test_spark_is_empty_in_plain_mode() -> None:
    assert ui.spark([1, 2, 3]) == ""


def test_checklist_prints_a_symbol_label_detail_and_command_per_row(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.checklist(
        [
            ("ok", "model endpoint", "lead -> local/m", ""),
            ("missing", "sandbox", "off", "docket setup sandbox on"),
            ("optional", "shell completion", "not enabled", "docket setup shell bash"),
        ]
    )
    assert capsys.readouterr().out.splitlines() == [
        "ok model endpoint    lead -> local/m",
        "x  sandbox           off          docket setup sandbox on",
        "-  shell completion  not enabled  docket setup shell bash",
    ]


def test_checklist_colours_by_state_on_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 100)
    ui.checklist(
        [
            ("ok", "a", "fine", ""),
            ("missing", "b", "gone", "docket fix"),
            ("optional", "c", "later", "docket later"),
        ]
    )
    ok, missing, optional = out.getvalue().splitlines()
    assert "\x1b[32m\u2713" in ok
    assert "\x1b[31m\u2717" in missing and "\x1b[36mdocket fix" in missing
    assert "\x1b[2m\u25cb" in optional and "\x1b[2mlater" in optional
    assert "\x1b[2mdocket later" in optional
    assert "\x1b[2mgone" not in missing


def test_checklist_prints_nothing_for_no_rows(capsys: pytest.CaptureFixture[str]) -> None:
    ui.checklist([])
    assert capsys.readouterr().out == ""


def test_banner_in_plain_mode_is_one_line_and_no_drawing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.banner("setup")
    assert capsys.readouterr().out == "docket setup\n"
    ui.banner()
    assert capsys.readouterr().out == "docket\n"


def test_banner_on_a_wide_terminal_draws_the_four_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 80)
    ui.banner("v1")
    lines = out.getvalue().splitlines()
    assert [_ANSI.sub("", line) for line in lines[:3]] == list(_ROWS[:3])
    assert _ANSI.sub("", lines[3]) == _ROWS[3] + "  v1"
    assert all(line.startswith("\x1b[1;38;5;") for line in lines)
    assert len(lines) == 4


def test_banner_on_a_narrow_terminal_is_one_line(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _terminal(monkeypatch, 59)
    ui.banner("v1")
    assert _stripped(out) == ["docket v1"]


def test_guide_on_a_wide_terminal_opens_with_the_drawing_then_the_tagline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = _terminal(monkeypatch, 100)
    ui.guide([("docket init", "make a team")], ready=True)
    lines = _stripped(out)
    assert lines[:4] == list(_ROWS)
    assert lines[4] == ui.TAGLINE


def test_guide_in_plain_mode_starts_with_the_tagline_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ui.guide([("docket init", "make a team")], ready=True)
    assert capsys.readouterr().out.splitlines()[0] == ui.TAGLINE
