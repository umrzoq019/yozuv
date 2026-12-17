# yozuv Telegram bot

Converts messages to the 2027 alphabet, with buttons to switch to the 1995 Latin alphabet or Cyrillic; works inline in any chat (`@yourbot text`); converts .docx (keeping formatting) and .txt files. Message text is never stored or logged.

## Deploy on Vercel (free)

1. In Telegram, ask [@BotFather](https://t.me/BotFather) for a new bot (`/newbot`), and turn on inline mode (`/setinline`). Keep the token secret.
2. Import this repository in Vercel and set the **Root Directory** to `telegram-bot`.
3. Add environment variables: `BOT_TOKEN` (from BotFather), `BOT_USERNAME` (without @), `WEBHOOK_SECRET` (any long random string).
4. Deploy, then point Telegram at it, from your own computer:
   ```bash
   cd telegram-bot && pip install -r requirements.txt
   BOT_TOKEN=... WEBHOOK_SECRET=... python set_webhook.py https://YOUR-PROJECT.vercel.app/api
   ```

`requirements.txt` installs `yozuv` from PyPI. Until it is published there, replace that line with `yozuv[docx] @ git+https://github.com/umrzoq019/yozuv.git`.

## Run on your computer instead

```bash
BOT_TOKEN=... BOT_USERNAME=... python run_polling.py
```

## Tests

`pytest test_bot.py` runs offline against a fake Bot API.
