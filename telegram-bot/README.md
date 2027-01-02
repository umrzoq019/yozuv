# yozuv Telegram bot, website and online MCP server

One Vercel project serves three things:

- `/`: the website (`public/index.html`), with setup steps for AI assistants and a converter that runs in the browser.
- `/mcp`: the online MCP server (`mcp_http.py`; `api/index.py` receives every request that is not a file in `public/` and sends `/mcp` there). Stateless, no sessions, nothing stored; it serves the tools of `yozuv-mcp`. Opening it in a browser leads to the setup steps.
- `/api`: the Telegram bot webhook (`api/index.py`).

The bot replies in Uzbek, or in Russian or English once picked with `/lang`, and converts messages to the 2027 alphabet, with buttons to switch to the 1995 Latin alphabet or Cyrillic; photo captions too. In groups it answers only commands: reply to any message with `/yangi`, `/lotin` or `/kirill`. Works inline in any chat (`@yourbot text`); converts .docx, .pptx and .xlsx (keeping formatting), .txt, .srt, .md and .csv files, and PDF files into a Word file, with buttons to get the file in the other scripts; `/files` explains file conversion, `/download` sends the installers of the newest release as files, `/about` links the website and GitHub; `/app` and the menu button open the converter app inside Telegram. Text already in the new alphabet gets buttons instead of an echo, and the words worth checking are named. `/start` is three short steps with an **Example** button; `/help` has the full guide. Photos, stickers, old .doc files and scanned PDFs get a plain hint instead of silence. Message text is never stored or logged.

## Deploy on Vercel (free)

1. In Telegram, ask [@BotFather](https://t.me/BotFather) for a new bot (`/newbot`), and turn on inline mode (`/setinline`). Keep the token secret.
2. Import this repository in Vercel and set the **Root Directory** to `telegram-bot`.
3. Add environment variables: `BOT_TOKEN` (from BotFather), `BOT_USERNAME` (without @), `WEBHOOK_SECRET` (a long random string of letters, digits, `_` and `-` only: Telegram rejects other characters).
4. Redeploy so the variables take effect, then open this link once in your browser:
   `https://YOUR-PROJECT.vercel.app/api?setup=YOUR_WEBHOOK_SECRET`
   It registers the webhook and sets the bot's name, descriptions and commands in Uzbek, Russian and English (texts in `PROFILE` in `bot.py`), and shows Telegram's answers.
5. Profile picture: in @BotFather send `/setuserpic`, choose the bot and send [`assets/avatar.png`](assets/avatar.png). Inline placeholder: `/setinline`, then `Matn yozing — yangi alifboga ögiraman`.

`requirements.txt` installs what the library needs; the library itself is `yozuv/`, a copy of `../yozuv` (a test keeps them identical: `cp yozuv/*.py telegram-bot/yozuv/`). The website and MCP server need no settings.

## Run on your computer instead

```bash
BOT_TOKEN=... BOT_USERNAME=... python run_polling.py
```

## Tests

`pytest test_bot.py test_mcp_http.py` runs offline: the bot against a fake Bot API, the MCP server as an ASGI app.
