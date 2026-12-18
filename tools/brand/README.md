# Brand assets

The mark is a bold O with a gold ʻ: the letter oʻ. `python tools/brand/assets.py` regenerates every icon
(website, app, maskable, Apple touch, browser extension, desktop app .ico/.icns, Telegram avatar), the
wordmark `telegram-bot/public/logo.svg` and the link preview `telegram-bot/public/og.png`.

Needs `rsvg-convert`, Pillow and fontTools, Inter Display ExtraBold, and a bold static instance of Bitter
(`Bitter-XB.ttf`, made from the variable font with `fontTools.varLib.instancer` at wght 850), run from
this folder. Colours: cobalt `#0d2a6e` to turquoise `#12a0b0`, gold `#f5b53f`, ink `#10275f`.
