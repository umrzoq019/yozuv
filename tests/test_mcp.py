"""Unit tests for MCP tool handlers and input validation guards in yozuv.mcp_server.

Works whether or not the optional `mcp` package is installed by providing a minimal
FastMCP shim only when `mcp` cannot be imported.
"""
from __future__ import annotations

import importlib
import json
import sys
import types

import pytest


def _load_mcp_server():
    if "yozuv.mcp_server" in sys.modules:
        return sys.modules["yozuv.mcp_server"]
    try:
        import mcp  # noqa: F401
        return importlib.import_module("yozuv.mcp_server")
    except ImportError:
        fake_mcp = types.ModuleType("mcp")
        fake_server = types.ModuleType("mcp.server")
        fake_fastmcp = types.ModuleType("mcp.server.fastmcp")

        class _FakeFastMCP:
            def __init__(self, name: str, instructions: str = ""):
                self.name = name
                self.instructions = instructions
                self.tools = {}

            def tool(self, **_kwargs):
                def _wrap(fn):
                    self.tools[fn.__name__] = fn
                    return fn
                return _wrap

            def run(self):
                pass

        fake_fastmcp.FastMCP = _FakeFastMCP
        sys.modules["mcp"] = fake_mcp
        sys.modules["mcp.server"] = fake_server
        sys.modules["mcp.server.fastmcp"] = fake_fastmcp
        return importlib.import_module("yozuv.mcp_server")


srv = _load_mcp_server()


def _err_payload(fn, *args, **kwargs) -> dict:
    with pytest.raises(ValueError) as exc:
        fn(*args, **kwargs)
    return json.loads(str(exc.value))["error"]


def test_valid_tools_contract():
    r = srv.convert_uzbek("Ўзбекистон, Тошкент шаҳри", to="new", keep=["Тошкент"])
    assert r["text"] == "Özbekiston, Тошкент şahri"
    assert r["issues"] == []

    assert srv.normalize_uzbek_chat("kere xozir bomidi")["text"] == "kerak hozir bölmaydi"
    issues = srv.check_uzbek("Bu shahar Тошкент")
    assert [i["kind"] for i in issues] == ["old_alphabet", "cyrillic"]
    assert srv.detect_uzbek_script("Özbekiston")["script"] == "new"
    assert srv.uzbek_search_keys("Ўзбекистон") == {"search_key": "özbekiston", "loose_key": "ozbekiston"}
    assert srv.sort_uzbek(["çoy", "şahar", "sabzi", "özbek", "oz"])["items"] == [
        "oz", "özbek", "sabzi", "şahar", "çoy"
    ]
    alpha = srv.uzbek_alphabet()
    assert len(alpha["order"]) == 29 and "law" in alpha


def test_invalid_target_and_types():
    assert _err_payload(srv.convert_uzbek, "salom", to="arabic")["code"] == "invalid_target"
    assert _err_payload(srv.normalize_uzbek_chat, "salom", to="invalid")["code"] == "invalid_target"
    assert _err_payload(srv.convert_uzbek, 123)["code"] == "invalid_type"
    assert _err_payload(srv.check_uzbek, None)["code"] == "invalid_type"
    assert _err_payload(srv.detect_uzbek_script, ["salom"])["code"] == "invalid_type"
    assert _err_payload(srv.uzbek_search_keys, {"a": 1})["code"] == "invalid_type"
    assert _err_payload(srv.convert_uzbek, "salom", keep="not-a-list")["code"] == "invalid_type"
    assert _err_payload(srv.convert_uzbek, "salom", keep=["ok", 42])["code"] == "invalid_type"
    assert _err_payload(srv.sort_uzbek, "not-a-list")["code"] == "invalid_type"
    assert _err_payload(srv.sort_uzbek, ["ok", 99])["code"] == "invalid_type"


def test_oversized_payloads_rejected():
    huge = "a" * (srv.MAX_TEXT_LEN + 1)
    for fn in (
        srv.convert_uzbek,
        srv.normalize_uzbek_chat,
        srv.check_uzbek,
        srv.detect_uzbek_script,
        srv.uzbek_search_keys,
    ):
        err = _err_payload(fn, huge)
        assert err["code"] == "payload_too_large"
        assert err["details"]["max_length"] == srv.MAX_TEXT_LEN

    assert _err_payload(srv.convert_uzbek, "salom", keep=["x"] * (srv.MAX_KEEP_ITEMS + 1))["code"] == "payload_too_large"
    assert _err_payload(srv.convert_uzbek, "salom", keep=["x" * (srv.MAX_KEEP_WORD_LEN + 1)])["code"] == "payload_too_large"
    assert _err_payload(srv.sort_uzbek, ["a"] * (srv.MAX_SORT_ITEMS + 1))["code"] == "payload_too_large"
    assert _err_payload(srv.sort_uzbek, ["a" * (srv.MAX_SORT_ITEM_LEN + 1)])["code"] == "payload_too_large"


def test_detect_script_edge_cases():
    assert srv.detect_uzbek_script("")["script"] == "unknown"
    assert srv.detect_uzbek_script("   \t\n  ")["script"] == "unknown"
    assert srv.detect_uzbek_script("12345 😀🎉!!!")["script"] == "unknown"
    assert srv.detect_uzbek_script("Ўзбекистон")["script"] == "cyrillic"
    assert srv.detect_uzbek_script("Özbekiston şahri")["script"] == "new"
    assert srv.detect_uzbek_script("Oʻzbekiston shahri")["script"] == "latin"
    assert srv.detect_uzbek_script("Özbekiston shahri")["script"] == "mixed"
    assert srv.detect_uzbek_script("Тошкент Toshkent")["script"] == "mixed"
    # Protected spans alone should not flip detection
    assert srv.detect_uzbek_script("Özbekiston https://example.uz/shahar #shahar my_shahar_var")["script"] == "new"
