"""The online MCP server at /mcp (mcp_http.py behind api/index.py), without a network."""
import json

import pytest

pytest.importorskip("mcp")
from conftest import asgi_request, load_index  # noqa: E402

app = load_index("idx_mcp").app


def call(method="POST", body=None, headers=()):
    # through the real entry point, as Vercel calls it
    return asgi_request(app, method, "/mcp", body,
                        [(b"accept", b"application/json, text/event-stream"), *headers])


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
    assert set(tools) == {
        "convert_uzbek",
        "check_uzbek",
        "normalize_uzbek_chat",
        "uzbek_alphabet",
        "detect_uzbek_script",
        "uzbek_search_keys",
        "sort_uzbek",
    }
    assert tools["convert_uzbek"]["inputSchema"]["properties"]["to"]["enum"] == ["new", "latin", "cyrillic"]
    assert all(t["annotations"]["readOnlyHint"] for t in tools.values())


def test_convert_and_keep_without_session():
    # Stateless: a tools/call works on its own, with no initialize before it.
    res = rpc("tools/call", {"name": "convert_uzbek",
                             "arguments": {"text": "Ўзбекистон, Тошкент шаҳри", "to": "new", "keep": ["Тошкент"]}})["result"]
    assert not res["isError"]
    assert json.loads(res["content"][0]["text"])["text"] == "Özbekiston, Тошкент şahri"


def test_check_detect_keys_and_sort():
    chk = rpc("tools/call", {"name": "check_uzbek", "arguments": {"text": "Ўзбекистон"}})["result"]
    assert not chk["isError"]
    issues = [json.loads(c["text"]) for c in chk["content"]]
    assert len(issues) == 1
    assert issues[0]["line"] == 1 and issues[0]["col"] == 1 and issues[0]["word"] == "Ўзбекистон"
    assert issues[0]["suggestion"] == "Özbekiston"

    det = rpc("tools/call", {"name": "detect_uzbek_script", "arguments": {"text": "Özbekiston"}})["result"]
    assert json.loads(det["content"][0]["text"])["script"] == "new"

    keys = rpc("tools/call", {"name": "uzbek_search_keys", "arguments": {"text": "Ўзбекистон"}})["result"]
    k = json.loads(keys["content"][0]["text"])
    assert k == {"search_key": "özbekiston", "loose_key": "ozbekiston"}

    srt = rpc("tools/call", {"name": "sort_uzbek",
                             "arguments": {"items": ["çoy", "öz", "samarqand", "şahar", "oz"]}})["result"]
    assert json.loads(srt["content"][0]["text"])["items"] == ["oz", "öz", "samarqand", "şahar", "çoy"]


def test_browser_and_preflight():
    r = call("GET", headers=[(b"accept", b"text/html,application/xhtml+xml")])
    assert r["status"] == 307 and r["headers"]["location"] == "/#ai"
    r = call("GET")                                 # an MCP client asking for an event stream
    assert r["status"] == 405 and r["headers"]["allow"] == "POST, OPTIONS"
    r = call("OPTIONS")
    assert r["status"] == 204 and r["headers"]["access-control-allow-origin"] == "*"


def test_normalize_uzbek_chat():
    res = rpc("tools/call", {"name": "normalize_uzbek_chat",
                             "arguments": {"text": "kere xozir malumot bomidi"}})["result"]
    assert not res.get("isError")
    assert json.loads(res["content"][0]["text"])["text"] == "kerak hozir maʼlumot bölmaydi"


def test_convert_api():
    import asyncio, json
    from api import index

    def call(method, query=b"", body=b""):
        sent = []
        async def receive():
            return {"body": body}
        async def send(message):
            sent.append(message)
        asyncio.run(index.app({"type": "http", "method": method, "path": "/api/convert",
                               "query_string": query, "headers": []}, receive, send))
        return sent[0]["status"], sent[1]["body"]

    status, out = call("GET", b"text=shahar&to=new")
    assert (status, json.loads(out)["text"]) == (200, "\u015fahar")
    status, out = call("POST", body=json.dumps({"text": "shahar choy", "keep": ["shahar"]}).encode())
    assert json.loads(out)["text"] == "shahar \u00e7oy"
    assert call("POST", body=b"nonsense")[0] == 400
    assert call("GET", b"text=a&to=klingon")[0] == 400
    assert call("OPTIONS")[0] == 204
