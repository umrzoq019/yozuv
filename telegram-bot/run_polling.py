"""Run the bot on your own computer without hosting (long polling). Usage:
    BOT_TOKEN=123:abc BOT_USERNAME=yourbot python run_polling.py
"""
from bot import api, handle

api("deleteWebhook")
offset = 0
print("Bot is running. Ctrl+C to stop.")
while True:
    for u in api("getUpdates", offset=offset, timeout=50)["result"]:
        offset = u["update_id"] + 1
        try:
            handle(u)
        except Exception as e:
            print("error:", type(e).__name__, e)
