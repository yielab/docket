"""The configuration file and the two secrets it points at, never holds."""

from __future__ import annotations

import os
import stat
import tomllib
import urllib.parse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

LINEAR_URL = "https://api.linear.app/graphql"
PRIVACY_LEVELS = ("minimal", "actions")
_TOP = {"trigger_label", "listed_users", "privacy", "poll_seconds", "state_file", "teams"}
_TABLES = {
    "linear": {"url", "api_key_env", "api_key_file"},
    "docket": {"url", "token_env", "token_file"},
}
_LOOPBACK = {"127.0.0.1", "localhost", "::1"}


class ConfigError(Exception):
    """The file cannot be used; the message names the key."""


@dataclass(frozen=True)
class Config:
    trigger_label: str
    listed_users: frozenset[str]
    privacy: str
    poll_seconds: int
    state_file: Path
    teams: Mapping[str, str]
    linear_url: str
    linear_key: str = ""
    docket_url: str = ""
    docket_token: str = ""


def load_config(path: Path, environ: Mapping[str, str] | None = None) -> Config:
    """Read and check the TOML file at *path*; secrets come from *environ* or their 0600 files."""
    env = os.environ if environ is None else environ
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc
    _refuse_unknown(raw)
    linear: dict[str, Any] = raw.get("linear", {})
    docket: dict[str, Any] = raw.get("docket", {})
    url = _text(linear, "url", LINEAR_URL, "linear.url")
    _check_linear_url(url)
    docket_url = _text(docket, "url", "", "docket.url")
    if not docket_url:
        raise ConfigError("docket.url is required")
    return Config(
        trigger_label=_required_text(raw, "trigger_label"),
        listed_users=frozenset(_listed(raw)),
        privacy=_privacy(raw),
        poll_seconds=_poll_seconds(raw),
        state_file=path.parent / _required_text(raw, "state_file"),
        teams=_teams(raw),
        linear_url=url,
        linear_key=_secret(linear, "api_key", env, "linear"),
        docket_url=docket_url.rstrip("/"),
        docket_token=_secret(docket, "token", env, "docket"),
    )


def _refuse_unknown(raw: dict[str, Any]) -> None:
    for key, value in raw.items():
        if key in _TABLES:
            if not isinstance(value, dict):
                raise ConfigError(f"{key} must be a table")
            for inner in value:
                if inner not in _TABLES[key]:
                    raise ConfigError(f"unknown key {key}.{inner}")
        elif key not in _TOP:
            raise ConfigError(f"unknown key {key}")


def _text(table: dict[str, Any], key: str, default: str, label: str) -> str:
    value = table.get(key, default)
    if not isinstance(value, str):
        raise ConfigError(f"{label} must be a string")
    return value


def _required_text(raw: dict[str, Any], key: str) -> str:
    value = _text(raw, key, "", key)
    if not value:
        raise ConfigError(f"{key} is required")
    return value


def _listed(raw: dict[str, Any]) -> list[str]:
    users = raw.get("listed_users")
    if not isinstance(users, list) or not users or not all(isinstance(u, str) and u for u in users):
        raise ConfigError("listed_users must be a non-empty list of Linear user ids")
    return users


def _privacy(raw: dict[str, Any]) -> str:
    level = _text(raw, "privacy", "minimal", "privacy")
    if level not in PRIVACY_LEVELS:
        raise ConfigError(f"privacy must be one of {', '.join(PRIVACY_LEVELS)}")
    return level


def _poll_seconds(raw: dict[str, Any]) -> int:
    seconds = raw.get("poll_seconds", 30)
    if isinstance(seconds, bool) or not isinstance(seconds, int) or not 5 <= seconds <= 3600:
        raise ConfigError("poll_seconds must be an integer from 5 to 3600")
    return seconds


def _teams(raw: dict[str, Any]) -> dict[str, str]:
    teams = raw.get("teams")
    if not isinstance(teams, dict) or not teams:
        raise ConfigError("teams must map a Linear team key to a docket pod")
    if not all(isinstance(k, str) and isinstance(v, str) and v for k, v in teams.items()):
        raise ConfigError("teams must map a Linear team key to a docket pod")
    return dict(teams)


def _check_linear_url(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme == "https" and parts.hostname:
        return
    if parts.scheme == "http" and parts.hostname in _LOOPBACK:
        return
    raise ConfigError("linear.url must be https (http only to a loopback host)")


def _secret(table: dict[str, Any], stem: str, env: Mapping[str, str], section: str) -> str:
    name_key, file_key = f"{stem}_env", f"{stem}_file"
    if (name_key in table) == (file_key in table):
        raise ConfigError(f"{section}: exactly one of {name_key} and {file_key} is required")
    if name_key in table:
        name = _text(table, name_key, "", f"{section}.{name_key}")
        value = env.get(name, "")
        if not value:
            raise ConfigError(f"{section}: environment variable {name} is not set")
        return value.strip()
    return _read_secret_file(Path(_text(table, file_key, "", f"{section}.{file_key}")), section)


def _read_secret_file(path: Path, section: str) -> str:
    try:
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode & 0o077:
            raise ConfigError(f"{section}: {path} is readable by group or others; chmod 600 it")
        value = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise ConfigError(f"{section}: cannot read {path}: {exc.strerror}") from exc
    if not value:
        raise ConfigError(f"{section}: {path} is empty")
    return value
