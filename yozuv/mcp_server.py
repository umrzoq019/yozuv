"""MCP server: lets AI assistants (Claude, ChatGPT, Cursor, …) convert and check Uzbek text.

Run:  yozuv-mcp            (stdio transport; needs `pip install yozuv[mcp]`)
Online, nothing to install: https://yozuv-bot.vercel.app/mcp (telegram-bot/api/mcp.py serves this server).
"""
from __future__ import annotations

from typing import Literal

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

try:
    from mcp.types import ToolAnnotations
    _READ_ONLY = {"annotations": ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                                 idempotentHint=True, openWorldHint=False)}
except ImportError:  # older mcp
    _READ_ONLY = {}

from . import core

INSTRUCTIONS = (
    "Uzbek text tools. Uzbekistan's revised Latin alphabet (2027: Ö Ğ Ş Ç instead of Oʻ Gʻ Sh Ch) is "
    "official from 22 April 2027. Use convert_uzbek to write or rewrite Uzbek text in the 2027 alphabet, "
    "the 1995 Latin alphabet or Cyrillic, check_uzbek to find words that still need converting, and "
    "uzbek_alphabet for the letter order and the changes. Text is converted and never stored."
)

mcp = _Server("yozuv", instructions=INSTRUCTIONS)


@mcp.tool(**_READ_ONLY)
def convert_uzbek(text: str, to: Literal["new", "latin", "cyrillic"] = "new") -> dict:
    """Convert Uzbek text between scripts.

    to: "new" = 2027 alphabet (Ö Ğ Ş Ç, official from 22 April 2027), "latin" = 1995 alphabet (Oʻ Gʻ Sh Ch),
    "cyrillic". The source script is detected per word. Returns the text and any spots to review.
    """
    r = core.convert(text, to)
    return {"text": r.text, "issues": [vars(i) for i in r.issues]}


@mcp.tool(**_READ_ONLY)
def check_uzbek(text: str) -> list[dict]:
    """List words that are not in the 2027 alphabet (old letters, Cyrillic, odd apostrophes, mixed scripts),
    each with its position and suggested replacement."""
    return [vars(i) for i in core.check(text)]


@mcp.tool(**_READ_ONLY)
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
