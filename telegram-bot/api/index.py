"""Vercel serverless entry point: Telegram sends updates here (webhook)."""
import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bot import handle  # noqa: E402

SECRET = os.environ.get("WEBHOOK_SECRET", "")


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        token = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not SECRET or not hmac.compare_digest(token, SECRET):
            self.send_response(403); self.end_headers(); return
        try:
            update = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            handle(update)
        except Exception as e:  # never make Telegram retry forever; log the type only, not user text
            print("error:", type(e).__name__)
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")

    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"yozuv bot is running")
