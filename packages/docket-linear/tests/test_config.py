"""The configuration file and where its two secrets may come from."""

from __future__ import annotations

from pathlib import Path

import pytest
from docket_linear.config import Config, ConfigError, load_config

BASE = """
trigger_label = "docket"
listed_users = ["u-1"]
state_file = "state.json"

[teams]
ENG = "pod-a"

[linear]
api_key_env = "LINEAR_KEY"

[docket]
url = "http://127.0.0.1:7399"
token_env = "DOCKET_TOK"
"""
ENV = {"LINEAR_KEY": "lin_api_secret", "DOCKET_TOK": "docket-secret"}


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "linear.toml"
    path.write_text(text, encoding="utf-8")
    return path


def load(tmp_path: Path, text: str = BASE, env: dict[str, str] | None = None) -> Config:
    return load_config(write(tmp_path, text), ENV if env is None else env)


def test_a_valid_file_loads_with_defaults_and_secrets_from_the_environment(tmp_path: Path) -> None:
    config = load(tmp_path)

    assert config.privacy == "minimal" and config.poll_seconds == 30
    assert config.listed_users == frozenset({"u-1"}) and config.teams == {"ENG": "pod-a"}
    assert (config.linear_key, config.docket_token) == ("lin_api_secret", "docket-secret")
    assert config.linear_url == "https://api.linear.app/graphql"
    assert config.state_file == tmp_path / "state.json"


def test_a_secret_written_in_the_file_is_refused_as_an_unknown_key(tmp_path: Path) -> None:
    text = BASE.replace('api_key_env = "LINEAR_KEY"', 'api_key = "lin_api_literal"')

    with pytest.raises(ConfigError, match="api_key"):
        load(tmp_path, text)


@pytest.mark.parametrize("text", ['colour = "red"\n' + BASE, BASE + "\n[extra]\nx = 1\n"])
def test_an_unknown_key_is_refused_naming_it(tmp_path: Path, text: str) -> None:
    with pytest.raises(ConfigError, match=r"colour|extra"):
        load(tmp_path, text)


def test_a_secret_file_readable_by_others_is_refused(tmp_path: Path) -> None:
    key = tmp_path / "linear.key"
    key.write_text("lin_api_file\n", encoding="utf-8")
    key.chmod(0o644)
    text = BASE.replace('api_key_env = "LINEAR_KEY"', f'api_key_file = "{key}"')

    with pytest.raises(ConfigError, match="readable by group or others"):
        load(tmp_path, text)

    key.chmod(0o600)
    assert load(tmp_path, text).linear_key == "lin_api_file"


def test_exactly_one_source_per_secret(tmp_path: Path) -> None:
    both = BASE.replace(
        'api_key_env = "LINEAR_KEY"', 'api_key_env = "LINEAR_KEY"\napi_key_file = "x"'
    )
    with pytest.raises(ConfigError, match="exactly one"):
        load(tmp_path, both)
    with pytest.raises(ConfigError, match="LINEAR_KEY"):
        load(tmp_path, BASE, env={"DOCKET_TOK": "t"})


def test_the_linear_key_is_never_sent_over_plain_http_to_another_host(tmp_path: Path) -> None:
    remote = BASE.replace("[linear]", '[linear]\nurl = "http://api.example.test/graphql"')
    with pytest.raises(ConfigError, match="https"):
        load(tmp_path, remote)

    loopback = BASE.replace("[linear]", '[linear]\nurl = "http://127.0.0.1:9/graphql"')
    assert load(tmp_path, loopback).linear_url == "http://127.0.0.1:9/graphql"


@pytest.mark.parametrize(
    ("old", "new", "key"),
    [
        ('state_file = "state.json"', 'state_file = "state.json"\nprivacy = "full"', "privacy"),
        (
            'state_file = "state.json"',
            'state_file = "state.json"\npoll_seconds = 1',
            "poll_seconds",
        ),
        ('listed_users = ["u-1"]', "listed_users = []", "listed_users"),
        ('ENG = "pod-a"', "", "teams"),
    ],
)
def test_an_invalid_value_is_refused_naming_its_key(
    tmp_path: Path, old: str, new: str, key: str
) -> None:
    with pytest.raises(ConfigError, match=key):
        load(tmp_path, BASE.replace(old, new))
