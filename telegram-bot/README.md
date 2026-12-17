# yozuv Telegram bot

Converts messages to the 2027 alphabet, with buttons to switch to the 1995 Latin alphabet or Cyrillic; works inline in any chat (`@yourbot text`); converts .docx (keeping formatting) and .txt files. Message text is never stored or logged.

## Deploy on Vercel (free)

1. In Telegram, ask [@BotFather](https://t.me/BotFather) for a new bot (`/newbot`), and turn on inline mode (`/setinline`). Keep the token secret.
2. Import this repository in Vercel and set the **Root Directory** to `telegram-bot`.
3. Add environment variables: `BOT_TOKEN` (from BotFather), `BOT_USERNAME` (without @), `WEBHOOK_SECRET` (a long random string of letters, digits, `_` and `-` only: Telegram rejects other characters).
4. Redeploy so the variables take effect, then open this link once in your browser:
   `https://YOUR-PROJECT.vercel.app/api?setup=YOUR_WEBHOOK_SECRET`
   It registers the webhook and the /start command, and shows Telegram's answer (`"ok": true`).

`requirements.txt` installs `yozuv` from this GitHub repository. After it is published on PyPI, it can be `yozuv[docx]>=0.1.0`.

## Run on your computer instead

```bash
BOT_TOKEN=... BOT_USERNAME=... python run_polling.py
```

## Tests

`pytest test_bot.py` runs offline against a fake Bot API.
