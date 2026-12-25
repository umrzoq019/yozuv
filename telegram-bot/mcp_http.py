"""Online MCP server: https://yozuv-bot.vercel.app/mcp (api/index.py sends /mcp here).

Paste that address into Claude, ChatGPT, Cursor, VS Code or any MCP client: nothing to install.
It serves the same tools as `yozuv-mcp` (yozuv/mcp_server.py). Stateless: every request stands
alone, there are no sessions, and text is converted and never stored or logged.
Opening the address in a browser leads to the setup steps on the home page (public/index.html).
"""
from __future__ import annotations

from mcp.server.transport_security import TransportSecuritySettings
from yozuv.mcp_server import mcp as server

PATH = "/mcp"
# A public, read-only server with no accounts: there is nothing for DNS rebinding to reach.
_SECURITY = TransportSecuritySettings(enable_dns_rebinding_protection=False)
_CORS = [(b"access-control-allow-origin", b"*"), (b"access-control-expose-headers", b"*")]


async def _reply(send, status: int, body: bytes, ctype: bytes, extra=()):
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", ctype), *_CORS, *extra]})
    await send({"type": "http.response.body", "body": body})


async def app(scope, receive, send):
    if scope["type"] == "lifespan":              # nothing to start: each request runs on its own
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return
    if scope["type"] != "http":
        return
    headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
    method = scope["method"]
    if method == "GET" and "text/html" in headers.get("accept", ""):   # a person opened the link
        return await _reply(send, 307, b"", b"text/plain", [(b"location", b"/#ai")])
    if method in ("GET", "DELETE"):              # no standing event stream and no sessions on a stateless
        # server: the spec allows 405 here, and an open stream would hold the serverless function until timeout
        return await _reply(send, 405, b"Use POST", b"text/plain", [(b"allow", b"POST, OPTIONS")])
    if method == "OPTIONS":                      # browser-based clients ask first
        return await _reply(send, 204, b"", b"text/plain", [
            (b"access-control-allow-methods", b"GET, POST, DELETE, OPTIONS"),
            (b"access-control-allow-headers", b"*"), (b"access-control-max-age", b"86400")])

    # A fresh stateless app per request: no reliance on the platform keeping a background task alive.
    inner = server.streamable_http_app(streamable_http_path=PATH, json_response=True,
                                       stateless_http=True, transport_security=_SECURITY)

    async def send_with_cors(message):
        if message["type"] == "http.response.start":
            headers = list(message.get("headers", []))
            existing = {k.lower() for k, _ in headers}
            for k, v in _CORS:
                if k.lower() not in existing:
                    headers.append((k, v))
            message = {**message, "headers": headers}
        await send(message)

    scope = {**scope, "path": PATH, "raw_path": PATH.encode(), "root_path": ""}
    async with inner.router.lifespan_context(inner):
        await inner(scope, receive, send_with_cors)
