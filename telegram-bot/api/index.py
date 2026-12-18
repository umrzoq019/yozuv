"""Vercel serverless entry point.

POST /api           Telegram sends updates here (checked against WEBHOOK_SECRET).
GET  /api?setup=S   One-time setup: registers this URL as the bot's webhook when S equals WEBHOOK_SECRET.
"""
import hmac
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bot  # noqa: E402

SECRET = os.environ.get("WEBHOOK_SECRET", "")


def _ok(secret: str) -> bool:
    return bool(SECRET) and hmac.compare_digest(secret, SECRET)


class handler(BaseHTTPRequestHandler):
    def _reply(self, code: int, body: str, ctype: str = "text/plain; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_POST(self):
        if not _ok(self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")):
            return self._reply(403, "forbidden")
        try:
            update = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            bot.handle(update)
        except Exception as e:  # never make Telegram retry forever; log the type only, never user text
            print("error:", type(e).__name__)
        self._reply(200, "ok")

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        if "setup" not in q:
            return self._reply(200, "yozuv bot is running")
        if not _ok(q["setup"][0]):
            return self._reply(403, "wrong setup key")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", SECRET):
            return self._reply(400, "WEBHOOK_SECRET may contain only letters A-Z a-z, digits 0-9, _ and - "
                                    "(Telegram's rule). Change it in Vercel, redeploy, then open this link again.")
        if not bot.TOKEN:
            return self._reply(400, "BOT_TOKEN is not set in Vercel. Add it, redeploy, then open this link again.")
        host = self.headers.get("x-forwarded-host") or self.headers.get("host")
        hook = bot.api("setWebhook", url=f"https://{host}/api", secret_token=SECRET,
                       allowed_updates=["message", "callback_query", "inline_query"])
        profile = bot.configure_profile() if hook.get("ok") else "skipped: webhook failed"
        self._reply(200, json.dumps({"webhook": hook, "profile": profile}, ensure_ascii=False, indent=1), "application/json")
