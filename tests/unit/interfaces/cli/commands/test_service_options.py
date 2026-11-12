"""SUBJECT: interfaces.cli.commands.service_options -- the service options a `docket start` saves."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from docket.interfaces.cli.commands import service_options as _options
from docket.kernel.home import Home, current_home, use_home

SUBJECT = "docket.interfaces.cli.commands.service_options"


@pytest.fixture
def home(tmp_path: Path) -> Iterator[Home]:
    with use_home(Home(tmp_path / "home")) as bound:
        yield bound


def test_an_option_given_replaces_the_saved_one_and_the_rest_stay() -> None:
    saved = {"port": 7400, "bind": "0.0.0.0", "telegram": True}

    merged = _options.merge(saved, {"port": 7500, "interval": 5})

    assert merged == {"port": 7500, "bind": "0.0.0.0", "telegram": True, "interval": 5}
    assert saved == {"port": 7400, "bind": "0.0.0.0", "telegram": True}


def test_nothing_given_and_nothing_saved_merges_to_nothing() -> None:
    assert _options.merge({}, {}) == {}


def test_the_flags_are_the_options_in_force_in_declaration_order() -> None:
    options = {"token_file": "/x/t", "telegram": True, "interval": 5, "port": 7400, "bind": "::1"}

    assert _options.flags(options) == [
        "--port",
        "7400",
        "--bind",
        "::1",
        "--interval",
        "5",
        "--telegram",
        "--token-file",
        "/x/t",
    ]
    assert _options.flags({}) == []


def test_describe_names_only_what_differs_from_the_defaults() -> None:
    assert _options.describe({}) == ""
    assert _options.describe({"port": 7331, "bind": "127.0.0.1", "interval": 30}) == ""
    assert _options.describe({"port": 7400, "telegram": True}) == "port 7400, telegram"
    assert _options.describe({"bind": "0.0.0.0", "interval": 5, "token_file": "/x/t"}) == (
        "bind 0.0.0.0, interval 5s, token file /x/t"
    )


def test_a_saved_option_set_reads_back_as_it_was_saved(home: Home) -> None:
    assert _options.load() == {}

    _options.save({"port": 7400, "telegram": True, "token_file": "/x/t"})

    assert _options.load() == {"port": 7400, "telegram": True, "token_file": "/x/t"}
    assert current_home().service_options_file.parent == current_home().serve_pid_file.parent


def test_a_file_with_unknown_or_mistyped_keys_loads_only_what_it_understands(home: Home) -> None:
    path = current_home().service_options_file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '{"port": "not a number", "bind": "::1", "dispatch": true, "telegram": 1, "interval": 9}'
    )

    assert _options.load() == {"bind": "::1", "interval": 9}
