"""MCP server: lets AI assistants (Claude, ChatGPT, Cursor, …) convert and check Uzbek text.

Run:  yozuv-mcp            (stdio transport; needs `pip install "yozuv[mcp]"`)
Online, nothing to install: https://yozuv-bot.vercel.app/mcp (telegram-bot/mcp_http.py via api/index.py).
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
    "the 1995 Latin alphabet or Cyrillic (with optional keep words), check_uzbek to find words that still "
    "need converting, detect_uzbek_script to identify the script, uzbek_search_keys to normalize text for "
    "search across scripts, sort_uzbek to sort in the official 2027 order, normalize_uzbek_chat for opt-in "
    "informal chat normalization before converting, and uzbek_alphabet for the letter "
    "order and the changes. Text is converted and never stored."
)

mcp = _Server("yozuv", instructions=INSTRUCTIONS)


def _line_col(text: str, pos: int) -> tuple[int, int]:
    line = text.count("\n", 0, pos) + 1
    last_nl = text.rfind("\n", 0, pos)
    return line, pos - last_nl


def _issue_dict(text: str, issue: core.Issue) -> dict:
    line, col = _line_col(text, issue.start)
    return {
        "line": line,
        "col": col,
        "start": issue.start,
        "end": issue.end,
        "kind": issue.kind,
        "word": text[issue.start:issue.end],
        "message": issue.message,
        "suggestion": issue.suggestion,
    }


@mcp.tool(**_READ_ONLY)
def convert_uzbek(
    text: str,
    to: Literal["new", "latin", "cyrillic"] = "new",
    keep: list[str] | None = None,
) -> dict:
    """Convert Uzbek text between scripts.

    to: "new" = 2027 alphabet (Ö Ğ Ş Ç, official from 22 April 2027), "latin" = 1995 alphabet (Oʻ Gʻ Sh Ch),
    "cyrillic". keep: optional list of words to leave unchanged (brands, names).
    The source script is detected per word. Returns the text and any spots to review.
    """
    r = core.convert(text, to, keep)
    return {"text": r.text, "issues": [_issue_dict(text, i) for i in r.issues]}


@mcp.tool(**_READ_ONLY)
def normalize_uzbek_chat(
    text: str,
    to: Literal["new", "latin", "cyrillic"] = "new",
    keep: list[str] | None = None,
) -> dict:
    """Opt-in normalizer for informal Uzbek chat spellings (e.g. kere, xozir, bomidi, malumot),
    then convert to the target script. URLs, emails, @handles, backticks, script filenames, brands,
    and `keep` words are left unchanged."""
    return {"text": core.normalize_chat(text, to, keep)}


@mcp.tool(**_READ_ONLY)
def check_uzbek(text: str) -> list[dict]:
    """List words that are not in the 2027 alphabet (old letters, Cyrillic, odd apostrophes, foreign/Turkish letters, mixed scripts),
    each with its line, column, span, matched word, reason, and suggested replacement."""
    return [_issue_dict(text, i) for i in core.check(text)]


@mcp.tool(**_READ_ONLY)
def detect_uzbek_script(text: str) -> dict:
    """Detect the script of Uzbek text: cyrillic, new (2027), latin (1995), mixed, or unknown."""
    return {"script": core.detect_script(text)}


@mcp.tool(**_READ_ONLY)
def uzbek_search_keys(text: str) -> dict:
    """Return script-independent search keys for Uzbek text so Cyrillic, 1995 Latin, and 2027 text match."""
    return {"search_key": core.search_key(text), "loose_key": core.loose_key(text)}


@mcp.tool(**_READ_ONLY)
def sort_uzbek(items: list[str]) -> dict:
    """Sort Uzbek words or names in the official 2027 alphabet order."""
    return {"items": sorted(items, key=core.sort_key)}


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
