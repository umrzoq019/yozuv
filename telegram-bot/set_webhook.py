"""Point Telegram at your Vercel deployment. Usage:
    BOT_TOKEN=... WEBHOOK_SECRET=... python set_webhook.py https://your-project.vercel.app/api
"""
import os
import sys

from bot import api

print(api("setWebhook", url=sys.argv[1], secret_token=os.environ["WEBHOOK_SECRET"],
          allowed_updates=["message", "callback_query", "inline_query", "channel_post", "edited_channel_post"]))
print(api("setMyCommands", commands=[{"command": "start", "description": "Bot haqida"}]))
