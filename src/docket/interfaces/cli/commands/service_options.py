"""The service options a `docket start` without `--foreground` saves in the home, so a later bare
`docket start` comes back as it was (cli-interface.spec.md "Saved options"). Only the options ever
typed are saved; the file is read and written through `platform/store.py`."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from docket import bootstrap as _bootstrap
from docket.kernel.home import current_home
from docket.platform import read_json, write_json

# The options, in the order `docket start` declares them: the key, its flag, its default and the
# key it has in the saved file.
_OPTIONS: tuple[tuple[str, str, Any, str], ...] = (
    ("port", "--port", _bootstrap.DEFAULT_PORT, "port"),
    ("bind", "--bind", "127.0.0.1", "bind"),
    ("interval", "--interval", _bootstrap.DEFAULT_INTERVAL, "interval"),
    ("telegram", "--telegram", False, "telegram"),
    ("token_file", "--token-file", None, "tokenFile"),
)
DEFAULTS: dict[str, Any] = {name: default for name, _flag, default, _key in _OPTIONS}


def _fits(name: str, value: Any) -> bool:
    default = DEFAULTS[name]
    if name == "token_file":
        return isinstance(value, str) and bool(value)
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, int):
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, str) and bool(value)


def load() -> dict[str, Any]:
    """The saved options; a key the file does not hold or holds mistyped is left out."""
    stored = read_json(current_home().service_options_file)
    return {
        name: stored[key] for name, _flag, _default, key in _OPTIONS if _fits(name, stored.get(key))
    }


def save(options: Mapping[str, Any]) -> None:
    """Replace the saved options with *options*."""
    write_json(
        current_home().service_options_file,
        {key: options[name] for name, _flag, _default, key in _OPTIONS if name in options},
    )


def merge(saved: Mapping[str, Any], given: Mapping[str, Any]) -> dict[str, Any]:
    """The options in force: *saved*, each replaced by the one in *given*."""
    return {**saved, **given}


def flags(options: Mapping[str, Any]) -> list[str]:
    """The `docket start --foreground` flags for *options*, in declaration order."""
    out: list[str] = []
    for name, flag, _default, _key in _OPTIONS:
        if name not in options:
            continue
        if isinstance(options[name], bool):
            if options[name]:
                out.append(flag)
        else:
            out += [flag, str(options[name])]
    return out


def describe(options: Mapping[str, Any]) -> str:
    """The options that differ from the defaults, as one short clause; empty when none does."""
    parts: list[str] = []
    for name, _flag, default, _key in _OPTIONS:
        if name not in options or options[name] == default:
            continue
        value = options[name]
        if name == "telegram":
            parts.append("telegram")
        elif name == "interval":
            parts.append(f"interval {value}s")
        else:
            parts.append(f"{name.replace('_', ' ')} {value}")
    return ", ".join(parts)
