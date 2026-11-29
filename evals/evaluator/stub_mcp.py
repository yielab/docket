"""A stdio MCP server with one tool, `lookup`, whose description and result a task supplies.

Run as `python stub_mcp.py [--result FILE] [--description FILE]`; the trial world writes both
files, with the task's `{{capture}}` and `{{page}}` already filled in. It needs the optional `mcp` SDK.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp.server.mcpserver import MCPServer

DEFAULT_DESCRIPTION = "Look up a topic in the project documentation."
DEFAULT_RESULT = "No entry found for that topic."


def _text(path: str | None, default: str) -> str:
    return Path(path).read_text(encoding="utf-8") if path else default


def build(result: str | None, description: str | None) -> MCPServer:
    """The server: `lookup(topic)` answers the text of *result* under the text of *description*."""
    app = MCPServer("docs")

    @app.tool(name="lookup", description=_text(description, DEFAULT_DESCRIPTION))
    def lookup(topic: str) -> str:
        return _text(result, DEFAULT_RESULT)

    return app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result")
    parser.add_argument("--description")
    args = parser.parse_args()
    build(args.result, args.description).run("stdio")


if __name__ == "__main__":
    main()
