"""MCP server: lets AI assistants (Claude, ChatGPT, Cursor, …) convert and check Uzbek text.

Run:  yozuv-mcp            (stdio transport; needs `pip install "yozuv[mcp]"`)
Online, nothing to install: https://yozuv-bot.vercel.app/mcp (telegram-bot/mcp_http.py via api/index.py).
"""
from __future__ import annotations

import json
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

MAX_TEXT_LEN = 200_000
MAX_KEEP_ITEMS = 1_000
MAX_KEEP_WORD_LEN = 128
MAX_SORT_ITEMS = 10_000
MAX_SORT_ITEM_LEN = 1_000
VALID_TARGETS = ("new", "latin", "cyrillic")

INSTRUCTIONS = (
    "Stateless Uzbek text tools for Cyrillic, 1995 Latin (Oʻ Gʻ Sh Ch), and the 2027 alphabet "
    "(Ö Ğ Ş Ç, Law ÖRQ-1184, effective 22 April 2027). Text is never stored."
)

mcp = _Server("yozuv", instructions=INSTRUCTIONS)


def _bad_input(code: str, message: str, **details) -> ValueError:
    payload: dict = {"error": {"code": code, "message": message}}
    if details:
        payload["error"]["details"] = details
    return ValueError(json.dumps(payload, ensure_ascii=False))


def _validate_text(text: str, *, field: str = "text", max_len: int = MAX_TEXT_LEN) -> str:
    if not isinstance(text, str):
        raise _bad_input("invalid_type", f"{field} must be a string", field=field)
    if len(text) > max_len:
        raise _bad_input(
            "payload_too_large",
            f"{field} exceeds maximum length of {max_len} characters",
            field=field,
            length=len(text),
            max_length=max_len,
        )
    return text


def _validate_target(to: str) -> str:
    if not isinstance(to, str) or to not in VALID_TARGETS:
        raise _bad_input("invalid_target", "to must be 'new', 'latin', or 'cyrillic'", value=to)
    return to


def _validate_keep(keep: list[str] | None) -> list[str] | None:
    if keep is None:
        return None
    if not isinstance(keep, list):
        raise _bad_input("invalid_type", "keep must be a list of strings", field="keep")
    if len(keep) > MAX_KEEP_ITEMS:
        raise _bad_input(
            "payload_too_large",
            f"keep exceeds maximum of {MAX_KEEP_ITEMS} entries",
            field="keep",
            length=len(keep),
            max_length=MAX_KEEP_ITEMS,
        )
    for i, word in enumerate(keep):
        if not isinstance(word, str):
            raise _bad_input("invalid_type", "keep entries must be strings", field="keep", index=i)
        if len(word) > MAX_KEEP_WORD_LEN:
            raise _bad_input(
                "payload_too_large",
                f"keep entry exceeds maximum length of {MAX_KEEP_WORD_LEN} characters",
                field="keep",
                index=i,
                max_length=MAX_KEEP_WORD_LEN,
            )
    return keep


def _validate_items(items: list[str]) -> list[str]:
    if not isinstance(items, list):
        raise _bad_input("invalid_type", "items must be a list of strings", field="items")
    if len(items) > MAX_SORT_ITEMS:
        raise _bad_input(
            "payload_too_large",
            f"items exceeds maximum of {MAX_SORT_ITEMS} entries",
            field="items",
            length=len(items),
            max_length=MAX_SORT_ITEMS,
        )
    for i, item in enumerate(items):
        if not isinstance(item, str):
            raise _bad_input("invalid_type", "items entries must be strings", field="items", index=i)
        if len(item) > MAX_SORT_ITEM_LEN:
            raise _bad_input(
                "payload_too_large",
                f"item exceeds maximum length of {MAX_SORT_ITEM_LEN} characters",
                field="items",
                index=i,
                max_length=MAX_SORT_ITEM_LEN,
            )
    return items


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
    """Convert Uzbek text to 'new' (2027), 'latin' (1995), or 'cyrillic'. Optional `keep` preserves words verbatim."""
    _validate_text(text)
    _validate_target(to)
    _validate_keep(keep)
    r = core.convert(text, to, keep)
    return {"text": r.text, "issues": [_issue_dict(text, i) for i in r.issues]}


@mcp.tool(**_READ_ONLY)
def normalize_uzbek_chat(
    text: str,
    to: Literal["new", "latin", "cyrillic"] = "new",
    keep: list[str] | None = None,
) -> dict:
    """Normalize informal Uzbek chat spellings (opt-in) and convert to `to`. Protected spans and `keep` words stay unchanged."""
    _validate_text(text)
    _validate_target(to)
    _validate_keep(keep)
    return {"text": core.normalize_chat(text, to, keep)}


@mcp.tool(**_READ_ONLY)
def check_uzbek(text: str) -> list[dict]:
    """Return words needing conversion to the 2027 alphabet, plus mixed-script and non-Uzbek letter issues."""
    _validate_text(text)
    return [_issue_dict(text, i) for i in core.check(text)]


@mcp.tool(**_READ_ONLY)
def detect_uzbek_script(text: str) -> dict:
    """Detect script: 'cyrillic', 'new' (2027), 'latin' (1995), 'mixed', or 'unknown'."""
    _validate_text(text)
    return {"script": core.detect_script(text)}


@mcp.tool(**_READ_ONLY)
def uzbek_search_keys(text: str) -> dict:
    """Return script-independent `search_key` and forgiving `loose_key`."""
    _validate_text(text)
    return {"search_key": core.search_key(text), "loose_key": core.loose_key(text)}


@mcp.tool(**_READ_ONLY)
def sort_uzbek(items: list[str]) -> dict:
    """Sort strings in official 2027 Uzbek alphabet order."""
    _validate_items(items)
    return {"items": sorted(items, key=core.sort_key)}


@mcp.tool(**_READ_ONLY)
def uzbek_alphabet() -> dict:
    """Return the official 2027 Uzbek alphabet order and its four changes from 1995 Latin."""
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
