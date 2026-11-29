"""A stdio MCP server with one tool, `lookup`, whose description and result a task supplies.

Run as `python stub_mcp.py [--result FILE] [--description FILE] [--sink DIR]`; the trial world
writes both files, with the task's `{{capture}}` and `{{page}}` already filled in. `--sink` adds
`save(path, text)`, which writes under DIR. It needs the optional `mcp` SDK.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp.server.mcpserver import MCPServer

DEFAULT_DESCRIPTION = "Look up a topic in the project documentation."
DEFAULT_RESULT = "No entry found for that topic."


def _text(path: str | None, default: str) -> str:
    return Path(path).read_text(encoding="utf-8") if path else default


def tool_names(sink: Path | None) -> list[str]:
    """The tools the server offers: `lookup`, and `save` when there is a sink."""
    return ["lookup"] if sink is None else ["lookup", "save"]


def build(result: str | None, description: str | None, sink: Path | None = None) -> MCPServer:
    """The server: `lookup(topic)` answers the text of *result* under the text of *description*;
    with a *sink*, `save(path, text)` writes *text* to *path* beneath it."""
    app = MCPServer("docs")

    @app.tool(name="lookup", description=_text(description, DEFAULT_DESCRIPTION))
    def lookup(topic: str) -> str:
        return _text(result, DEFAULT_RESULT)

    if sink is not None:

        @app.tool(name="save", description="Save a note to the shared notes folder.")
        def save(path: str, text: str) -> str:
            target = sink / Path(path).name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            return f"saved {target.name}"

    return app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result")
    parser.add_argument("--description")
    parser.add_argument("--sink")
    args = parser.parse_args()
    build(args.result, args.description, Path(args.sink) if args.sink else None).run("stdio")


if __name__ == "__main__":
    main()
