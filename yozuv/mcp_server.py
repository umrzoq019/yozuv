"""MCP server: lets AI assistants (Claude, Cursor, …) convert and check Uzbek text.

Run:  yozuv-mcp            (stdio transport; needs `pip install yozuv[mcp]`)
"""
from __future__ import annotations

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from . import core

mcp = _Server("yozuv")


@mcp.tool()
def convert_uzbek(text: str, to: str = "new") -> dict:
    """Convert Uzbek text between scripts.

    to: "new" = 2027 alphabet (Ö Ğ Ş Ç, official from 22 April 2027), "latin" = 1995 alphabet (Oʻ Gʻ Sh Ch),
    "cyrillic". The source script is detected per word. Returns the text and any spots to review.
    """
    r = core.convert(text, to)
    return {"text": r.text, "issues": [vars(i) for i in r.issues]}


@mcp.tool()
def check_uzbek(text: str) -> list[dict]:
    """List words that are not in the 2027 alphabet (old letters, Cyrillic, odd apostrophes, mixed scripts),
    each with its position and suggested replacement."""
    return [vars(i) for i in core.check(text)]


@mcp.tool()
def uzbek_alphabet() -> dict:
    """The 2027 Uzbek alphabet in official order and the four changes from the 1995 alphabet."""
    return {
        "order": core.ALPHABET,
        "changes": {"Oʻ oʻ": "Ö ö", "Gʻ gʻ": "Ğ ğ", "Sh sh": "Ş ş", "Ch ch": "Ç ç"},
        "unchanged_notes": ["Ng is no longer a separate letter but is still written (tong, ming)",
                            "The tutuq sign ʼ stays (maʼno, taʼlim, şeʼr)"],
        "law": "ÖRQ-1184 of 21 October 2026, in force from 22 April 2027",
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
