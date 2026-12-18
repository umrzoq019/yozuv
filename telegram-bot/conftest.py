"""Call api/index.py's ASGI app directly: no network, no server."""
import asyncio
import importlib.util
import json
from pathlib import Path

import pytest


def load_index(name="idx"):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parent / "api" / "index.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def asgi_request(app, method="GET", path="/api", body=None, headers=(), query=b""):
    raw = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else b"")
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method,
             "scheme": "https", "path": path, "raw_path": path.encode(), "query_string": query,
             "root_path": "", "server": ("yozuv-bot.vercel.app", 443), "client": ("1.2.3.4", 1),
             "headers": [(b"host", b"yozuv-bot.vercel.app"), (b"content-type", b"application/json"),
                         (b"content-length", str(len(raw)).encode()), *headers]}
    pending = [{"type": "http.request", "body": raw, "more_body": False}]
    out = {"status": None, "headers": {}, "body": b""}

    async def receive():
        return pending.pop(0) if pending else {"type": "http.disconnect"}

    async def send(message):
        if message["type"] == "http.response.start":
            out["status"] = message["status"]
            out["headers"] = {k.decode().lower(): v.decode() for k, v in message["headers"]}
        elif message["type"] == "http.response.body":
            out["body"] += message.get("body", b"")

    asyncio.run(app(scope, receive, send))
    return out


@pytest.fixture
def asgi():
    return asgi_request
