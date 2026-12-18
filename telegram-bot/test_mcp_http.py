"""The online MCP server (api/mcp_http.py), driven as an ASGI app without a network."""
import asyncio
import importlib.util
import json
import os

import pytest

pytest.importorskip("mcp")
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("mcp_http", os.path.join(HERE, "api", "mcp_http.py"))
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
app = _module.app


def call(method="POST", body=None, headers=()):
    raw = json.dumps(body).encode() if body is not None else b""
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method,
             "scheme": "https", "path": "/api/mcp_http", "raw_path": b"/api/mcp_http", "query_string": b"",
             "root_path": "", "server": ("yozuv-bot.vercel.app", 443), "client": ("1.2.3.4", 1),
             "headers": [(b"host", b"yozuv-bot.vercel.app"), (b"content-type", b"application/json"),
                         (b"accept", b"application/json, text/event-stream"),
                         (b"content-length", str(len(raw)).encode()), *headers]}
    sent = [{"type": "http.request", "body": raw, "more_body": False}]
    out = {"status": None, "headers": {}, "body": b""}

    async def receive():
        return sent.pop(0) if sent else {"type": "http.disconnect"}

    async def send(message):
        if message["type"] == "http.response.start":
            out["status"] = message["status"]
            out["headers"] = {k.decode().lower(): v.decode() for k, v in message["headers"]}
        elif message["type"] == "http.response.body":
            out["body"] += message.get("body", b"")

    asyncio.run(app(scope, receive, send))
    return out


def rpc(method, params=None, version="2025-06-18", id_=1):
    r = call(body={"jsonrpc": "2.0", "id": id_, "method": method, "params": params or {}},
             headers=[(b"mcp-protocol-version", version.encode())])
    assert r["status"] == 200, r
    assert r["headers"]["access-control-allow-origin"] == "*"
    return json.loads(r["body"])


def test_handshake_and_tools():
    init = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "test", "version": "1"}})
    assert init["result"]["protocolVersion"] == "2025-06-18"
    tools = {t["name"]: t for t in rpc("tools/list")["result"]["tools"]}
    assert set(tools) == {"convert_uzbek", "check_uzbek", "uzbek_alphabet"}
    assert tools["convert_uzbek"]["inputSchema"]["properties"]["to"]["enum"] == ["new", "latin", "cyrillic"]
    assert all(t["annotations"]["readOnlyHint"] for t in tools.values())


def test_convert_without_session():
    # Stateless: a tools/call works on its own, with no initialize before it.
    res = rpc("tools/call", {"name": "convert_uzbek",
                             "arguments": {"text": "Ўзбекистон, Тошкент шаҳри", "to": "new"}})["result"]
    assert not res["isError"]
    assert json.loads(res["content"][0]["text"])["text"] == "Özbekiston, Toşkent şahri"


def test_browser_and_preflight():
    r = call("GET", headers=[(b"accept", b"text/html,application/xhtml+xml")])
    assert r["status"] == 307 and r["headers"]["location"] == "/#ai"
    r = call("OPTIONS")
    assert r["status"] == 204 and r["headers"]["access-control-allow-origin"] == "*"

