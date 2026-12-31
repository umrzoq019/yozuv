"""Vercel entry point. Vercel sends every request that is not a file in public/ here.

POST /api           Telegram sends updates here (checked against WEBHOOK_SECRET).
GET  /api?setup=S   One-time setup: registers this URL as the bot's webhook when S equals WEBHOOK_SECRET.
     /mcp           The online MCP server (mcp_http.py).
     /api/convert   Free conversion API: ?text=…&to=new|latin|cyrillic&keep=a,b, or the same as a JSON POST.
"""
import asyncio
import hmac
import json
import os
import re
import sys
from urllib.parse import parse_qs

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bot  # noqa: E402
import yozuv  # noqa: E402
import mcp_http  # noqa: E402

SECRET = os.environ.get("WEBHOOK_SECRET", "")
MAX_BODY = 1024 * 1024        # Telegram updates are small; files arrive as file ids


def _ok(secret: str) -> bool:
    return bool(SECRET) and hmac.compare_digest(secret, SECRET)


async def _reply(send, code: int, body: str, ctype: str = "text/plain; charset=utf-8"):
    await send({"type": "http.response.start", "status": code, "headers": [(b"content-type", ctype.encode())]})
    await send({"type": "http.response.body", "body": body.encode()})


async def _body(receive) -> bytes:
    data = b""
    while True:
        message = await receive()
        data += message.get("body", b"")
        if len(data) > MAX_BODY:
            raise ValueError("body too large")
        if not message.get("more_body"):
            return data


MAX_TEXT = 100_000            # characters per API request
_CORS = [(b"access-control-allow-origin", b"*"), (b"access-control-allow-methods", b"GET, POST, OPTIONS"),
         (b"access-control-allow-headers", b"content-type")]


async def _convert_api(scope, receive, send):
    """Public and stateless: nothing sent here is stored or logged."""
    async def answer(code: int, data: dict):
        await send({"type": "http.response.start", "status": code,
                    "headers": [(b"content-type", b"application/json; charset=utf-8"), *_CORS]})
        await send({"type": "http.response.body", "body": json.dumps(data, ensure_ascii=False).encode()})

    if scope["method"] == "OPTIONS":
        await send({"type": "http.response.start", "status": 204, "headers": _CORS})
        return await send({"type": "http.response.body", "body": b""})
    try:
        if scope["method"] == "POST":
            args = json.loads(await _body(receive))
        else:
            args = {k: v[0] for k, v in parse_qs(scope.get("query_string", b"").decode()).items()}
        text, to, keep = args["text"], args.get("to", "new"), args.get("keep") or []
        if isinstance(keep, str):
            keep = keep.split(",")
        if not isinstance(text, str) or len(text) > MAX_TEXT or not all(isinstance(k, str) for k in keep):
            raise ValueError
        result = yozuv.convert(text, to, keep=keep)
    except (ValueError, KeyError, TypeError, AttributeError):
        return await answer(400, {"error": f"send text (up to {MAX_TEXT} characters) and to=new|latin|cyrillic"})
    await answer(200, {"text": result.text, "to": to})


async def app(scope, receive, send):
    if scope["type"] == "lifespan":
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return
    if scope["type"] == "websocket":                  # nothing here speaks WebSocket: refuse it cleanly
        await receive()
        return await send({"type": "websocket.close"})
    if scope["type"] != "http":
        return
    path = scope["path"].rstrip("/")
    if path == "/mcp":
        return await mcp_http.app(scope, receive, send)
    if path == "/api/convert":
        return await _convert_api(scope, receive, send)

    headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
    if scope["method"] == "POST":
        if not _ok(headers.get("x-telegram-bot-api-secret-token", "")):
            return await _reply(send, 403, "forbidden")
        try:
            update = json.loads(await _body(receive))
            await asyncio.to_thread(bot.handle, update)   # bot.handle makes blocking HTTP calls
        except Exception as e:  # never make Telegram retry forever; log the type only, never user text
            print("error:", type(e).__name__)
        return await _reply(send, 200, "ok")

    q = parse_qs(scope.get("query_string", b"").decode("latin-1"))
    if "setup" not in q:
        return await _reply(send, 200, "yozuv bot is running")
    if not _ok(q["setup"][0]):
        return await _reply(send, 403, "wrong setup key")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", SECRET):
        return await _reply(send, 400, "WEBHOOK_SECRET may contain only letters A-Z a-z, digits 0-9, _ and - "
                                       "(Telegram's rule). Change it in Vercel, redeploy, then open this link again.")
    if not bot.TOKEN:
        return await _reply(send, 400, "BOT_TOKEN is not set in Vercel. Add it, redeploy, then open this link again.")
    host = headers.get("x-forwarded-host") or headers.get("host")

    def setup():
        hook = bot.api("setWebhook", url=f"https://{host}/api", secret_token=SECRET,
                       allowed_updates=["message", "callback_query", "inline_query", "channel_post", "edited_channel_post"])
        profile = bot.configure_profile() if hook.get("ok") else "skipped: webhook failed"
        return {"webhook": hook, "profile": profile}

    result = await asyncio.to_thread(setup)
    await _reply(send, 200, json.dumps(result, ensure_ascii=False, indent=1), "application/json")
