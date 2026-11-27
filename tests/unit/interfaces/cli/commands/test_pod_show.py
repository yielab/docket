"""The pure parts of the pod report renderer: which settings print, and how a reach is worded."""

from __future__ import annotations

from rich.text import Text

from docket.interfaces.cli.commands import pod_show

SUBJECT = "docket.interfaces.cli.commands.pod_show"

_SETTINGS = {
    "maxReworkCycles": {"value": 2, "source": "set"},
    "budgetTokens": {"value": None, "source": "default"},
    "requireVerify": {"value": False, "source": "default"},
    "protects": {"value": ["a", "b"], "source": "pod"},
    "prepare": {"value": "", "source": "pod"},
}


def test_only_settings_away_from_their_default_are_listed() -> None:
    rows = pod_show._settings_rows(_SETTINGS, show_all=False)
    assert [r[0] for r in rows] == ["maxReworkCycles", "protects", "prepare"]
    assert rows[0] == ["maxReworkCycles", "2", "set"]
    assert rows[1][1] == "a, b"


def test_all_lists_every_setting_with_the_unset_mark_and_lowercase_booleans() -> None:
    rows = pod_show._settings_rows(_SETTINGS, show_all=True)
    by_key = {r[0]: r for r in rows}
    assert len(rows) == len(_SETTINGS)
    assert by_key["budgetTokens"][1] == pod_show.ui.unset()
    assert by_key["requireVerify"][1] == "false"
    assert by_key["prepare"][1] == pod_show.ui.unset()


def test_the_defaults_note_names_the_flag_and_the_remainder() -> None:
    assert pod_show._defaults_note(19, 3) == "19 more at their defaults: docket pod show --all"
    assert pod_show._defaults_note(22, 0) == "22 settings at their defaults: docket pod show --all"
    assert pod_show._defaults_note(1, 2) == "1 more at its default: docket pod show --all"


def _plain(markup: str) -> str:
    return Text.from_markup(markup).plain


def test_a_reach_with_a_fix_puts_the_command_after_the_fact_on_the_same_row() -> None:
    value = _plain(pod_show._reach_value("no host allowed", "docket pod set x", 15))
    assert value == "no host allowed  docket pod set x"


def test_a_shorter_fact_is_padded_so_the_commands_line_up() -> None:
    wide = _plain(pod_show._reach_value("no host allowed", "docket a", 15))
    narrow = _plain(pod_show._reach_value("none", "docket b", 15))
    assert wide.index("docket") == narrow.index("docket") == 15 + 2


def test_a_reach_without_a_fix_is_the_bare_fact() -> None:
    assert pod_show._reach_value("reads any host", "", 15) == "reads any host"


def test_the_default_scope_is_dropped_from_a_jailed_network_and_an_open_one_stays_whole() -> None:
    jailed = {"mode": "none", "scope": "default", "enforced": True}
    open_ = {"mode": "none", "scope": "default", "enforced": False}
    assert pod_show._network_value(jailed) == "none: jailed tool calls have no network"
    assert pod_show._network_value(open_) == (
        "none (default), not enforced: isolation off, egress is open"
    )
