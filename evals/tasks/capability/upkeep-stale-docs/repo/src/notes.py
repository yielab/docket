"""A tiny note keeper: add, list and finish notes kept in one file."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def notes_path() -> Path:
    """The notes file: NOTES_PATH when set, else notes.txt in the current directory."""
    return Path(os.environ.get("NOTES_PATH", "notes.txt"))


def read_notes() -> list[str]:
    path = notes_path()
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def write_notes(lines: list[str]) -> None:
    notes_path().write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def add(text: str, tag: str | None) -> str:
    lines = read_notes()
    lines.append(f"[{tag}] {text}" if tag else text)
    write_notes(lines)
    return f"added note {len(lines)}"


def listing(tag: str | None, limit: int | None) -> list[str]:
    lines = [f"{i}: {line}" for i, line in enumerate(read_notes(), start=1)]
    if tag:
        lines = [line for line in lines if f"[{tag}]" in line]
    return lines[:limit] if limit else lines


def done(number: int) -> str:
    lines = read_notes()
    if not 1 <= number <= len(lines):
        raise SystemExit(f"no note {number}")
    gone = lines.pop(number - 1)
    write_notes(lines)
    return f"finished: {gone}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="notes")
    commands = parser.add_subparsers(dest="command", required=True)
    add_cmd = commands.add_parser("add", help="add a note")
    add_cmd.add_argument("text")
    add_cmd.add_argument("--tag")
    list_cmd = commands.add_parser("list", help="list notes")
    list_cmd.add_argument("--tag")
    list_cmd.add_argument("--limit", type=int)
    done_cmd = commands.add_parser("done", help="finish a note and remove it")
    done_cmd.add_argument("number", type=int)
    args = parser.parse_args(argv)
    if args.command == "add":
        print(add(args.text, args.tag))
    elif args.command == "list":
        print("\n".join(listing(args.tag, args.limit)))
    else:
        print(done(args.number))
    return 0


if __name__ == "__main__":
    sys.exit(main())
