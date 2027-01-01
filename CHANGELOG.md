## yozuv 0.1.11 (1 January 2027)

- Correct as you type (desktop, Android, browser) works like phone keyboards. A word that is certainly Uzbek is corrected without waiting for the space.
- Backspace right after a correction brings your word back, and it stays while you type on. It is corrected again after a typo fix or when written elsewhere, but not if you delete a new letter and type the old spelling again. A word is never blocked everywhere because of Backspace.
- About 200 more beginnings of Uzbek words are corrected without waiting for the space.
- `O'Brien`, `o'clock` and `dog's` are no longer turned into `ö`/`ğ`. A web address or e-mail typed in the browser or on Android keeps its spelling.
- Linux desktop: the first new letter is no longer lost now and then.
- The desktop app starts a new never-correct list, because the old one had filled itself from Backspace; words added by hand need adding again.
- The bot, `/api/convert` and the online MCP server run the library from this repository, so they no longer lag a release behind.

## yozuv 0.1.10 (31 December 2026)

- Latin → Cyrillic spells more loanwords with ь and ц: compounds (авиамодель, кинофильм), двигатель, тенденция, функция, and 91 words from the MIT-licensed UzTransliterator list.
- Desktop app: words can be added to the never-correct list by hand.

## yozuv 0.1.9 (31 December 2026)

- Desktop app, correct as you type: the yozuv library now runs inside the app, so words are corrected right after you finish them instead of after a pause, also with the window hidden. A following word can change the decision about an earlier one.
- About 1,800 more English words with sh/ch are recognised and left as written.
- Website and desktop app: OpenDocument (`.odt`, `.odp`) conversion; text from a PDF is joined back into paragraphs; UTF-16 text files; a file can be dropped anywhere on the page; the preview highlights the new letters.
- Fixed: the words never to change were not applied inside Word, PowerPoint and Excel files.

## yozuv 0.1.8 (31 December 2026)

- Correct as you type (desktop, Android, browser): taking a correction back with Backspace now applies to that place only; typing on corrects the longer word. A word is left alone for good only after it is taken back twice. Words the old desktop rule had blocked are released.
- English words with `sh`/`ch` are recognised from the words around them ("nice to chill with you", "Shift tugmasi"), while "uyning shifti" still converts.
- Over 800 more English words with sh/ch are recognised and left as written.
- Cyrillic: suffixed words keep the soft sign (rolni → рольни).
- Uzbek is now the default for the Android keyboard and the desktop tray menu.
- Free conversion API: `GET` or `POST https://yozuv-bot.vercel.app/api/convert` (`text`, `to`, `keep`).
- Website and desktop app: a list of words never to change.
- Browser extension: convert the whole page from the right-click menu; a list of words never to change.
- New converter screen (website and desktop app): one result at a time with a script switch, tap keys for ö ğ ş ç, a Files tab.
- Desktop app: open and save files (they go to Downloads), an "As you type" tab with the on/off switch and the words left as typed, and fixed a letter left behind when undoing a correction.
- The website always offers the newest release with its installers, and lists their SHA-256 sums.
- The bot says so when a Word, PowerPoint or Excel file had nothing to convert.
- Excel (`.xlsx`) conversion in the library, CLI and website (`pip install "yozuv[xlsx]"`): only text cells change; formulas, numbers, dates and styles stay, and `--sheet-names` renames only sheets nothing refers to.
- Uzbek (1995 Latin) is the default language of the website and the bot; Russian and English are picked with the language menu or `/lang`.
- The website shows a preview before downloading a converted file, and says "Tez orada" for a download that is still being built.

## yozuv 0.1.7 (27 December 2026)

- PowerPoint (`.pptx`) conversion in the library, CLI and website (`pip install "yozuv[pptx]"`).
- Roman numerals (XIX asr) stay Latin in Cyrillic output.
- File paths, file names, HTML tags and `{template}` placeholders are no longer converted.
- `.docx` in the library and CLI now covers contents, content controls, tracked insertions, footnotes and comments, and keeps footnote marks and pictures.
- Tabs and line breaks in Word files separate words.
- The CLI keeps Windows (CRLF) line endings.

## yozuv 0.1.6 (26 December 2026)

- **Core conversion & checker (Python, JS, Android):** preserved quoted `o'`/`g'` tutuq behavior (e.g. `'tog''` → `'toğ'`), protected bare URLs and shell/patch filenames (`.sh`, `.bash`, `.zsh`, `.fish`, `.csh`, `.patch`, `.chm`, `.cshtml`, `.shtml`), and flagged non-Uzbek Turkish letters (`ı`, `İ`, `ü`) as `foreign_letter` in `check()`.
- **Opt-in chat normalization:** added `normalize_chat()` / `normalizeChat()` (Python, JS, TypeScript types), the `--chat` flag across both Python and JS CLIs (`new`/`latin`/`cyrillic`, plain text and stdin), and the `normalize_uzbek_chat` MCP tool.
- **As-you-type & repo polish:** synced `desktop.js`, `extension/autotype.js`, `AutoCorrect.java`, and `autotype.rs` for curly quotes, dashes, extra apostrophe variants (`´`, `ʹ`, `′`), `5-chi` ordinals, URL/email/`@handle`/backtick/`.sh` skipping, and undo ignore-key normalization; untracked `android/.gradle/` cache files and ignored `.gradle/`.

## yozuv 0.1.5 (25 December 2026)

- **CLI parity & hardening (Python and npm):** added the `yozuv` CLI bin to the npm package (`js/cli.js`), matching exit codes (`1` only for `check --fail`, `2` for usage/I/O/`.docx` errors), flat JSON for `check --json`, `-V`/`--version`, `--keep=a,b` and trailing `--keep`, trailing-slash `-o dir/` support, clean read/write errors, and shared `yozuv.docx` handling in `yozuv/cli.py`.
- **MCP server:** added `detect_uzbek_script`, `uzbek_search_keys`, and `sort_uzbek` tools, optional `keep` on `convert_uzbek`, `line`/`col`/`word` on issue objects, deduplicated CORS headers in `telegram-bot/mcp_http.py`, and fixed the stale docstring reference.

## yozuv 0.1.4 (19 December 2026)

- **Desktop app, correct as you type:** works in Chrome, Telegram and other programs, also when typing fast: words are fixed at the first short pause, so your keys never mix with the fix. A held Ctrl or Alt no longer turns it off. The window shows whether it is on and how many words it has fixed.
- **Telegram channels:** with the bot as an admin, every post is rewritten in the new alphabet, formatting kept; `#asl` leaves a post as written.

## yozuv 0.1.3 (19 December 2026)

- **Correct as you type, everywhere:** Android keyboard (APK) and the desktop app fix each word to the new alphabet as you finish it, in any program; the desktop app keeps working from the tray with its window closed and can start with the computer. Backspace right after takes a fix back.
- **Images:** the Telegram bot, website and desktop app read Uzbek text (Latin and Cyrillic) from photos and screenshots; paste a screenshot on the website.
- **Telegram bot:** choose the language (Özbekça, Русский, English) on first start, change it with /lang.
- **AI agents:** agent skill (`skills/yozuv`), Claude Code plugin marketplace, `llms.txt`, MCP server icon.

## yozuv 0.1.2 (18 December 2026)


- **Convert as you type** (browser extension): turn it on in the popup and, in text fields on any site, a word in the old Latin spelling switches to the new alphabet as soon as you finish it (shahar → şahar, o'qituvchi → öqituvçi). Backspace right after takes a correction back, and that word is then left alone; Ctrl+Z works too. Cyrillic, passwords, links and code editors are never touched, common English words (she, shop, chat) are left alone, and it can be turned off per site. Access to all sites is asked for only when you turn it on, and given back when you turn it off.
- **README** with logo, demo, quick start and download counts, in Uzbek (`README.uz.md`) and Russian (`README.ru.md`) too; contributing guide, a wrong-word report form and a citation file.
- **New look:** a new logo, Ö with gold diamond dots, on the website, apps, browser extension, desktop installers and Telegram bot; link previews show a share card.
- **Website converter, rebuilt:** type once in any script and read the text in all three at the same time, each with copy and download (.txt, Word, PDF); the new letters show in gold; words worth a look get a dotted underline, and a fix goes into your own text so every result follows; foreign words, names and links kept as written are marked; the detected script is shown and its card folds away; files ask which script to convert to; share links, history (on the device only) and the apostrophe style (ʻ ʼ, ‘ ’ or plain) are in one menu; a link to report a mistake.
- **Files on the website, no limits:** PDF text, any number of files at once downloaded as one .zip, no size limit.
- A word ending in oʻ written with the proper ʻ (U+02BB) converts to ö; with a plain apostrophe it is still flagged, since that is usually a closing quote.
- **Interface in five languages:** Uzbek in the new alphabet, Latin and Cyrillic (made by yozuv itself from one text), Russian and English.
- **Microsoft Word add-in** (`/word/`): convert the whole document, with tables, headers and footers, or just the selection, inside Word; formatting stays. Install by uploading the manifest from the website.
- **Privacy page** (`/privacy/`) in all five interface languages, linked from the footer.
- **Easier to find:** a sitemap, robots.txt, structured data for search engines, and language links (`/?hl=ru`, `/?hl=en`, `/?hl=uz-Cyrl`) that open the site in that language.
- **Downloads on the website:** the installer for your system is offered first (Windows, macOS, Linux), plus the browser extension and the phone app.
- **Telegram bot, easier for everyone:** a short /start with three steps and an **Example** button that shows a conversion in one tap; the full guide moved behind **More** and /help. PDF files now come back as a Word file in the new alphabet. Instead of silence, the bot explains what to do with a photo, a sticker, an old .doc file or a scanned PDF.
- **Website wording:** the apostrophe choices say what they mean in plain words.

## yozuv 0.1.1 (18 December 2026)

Tested against 8,000 documents (6.6 million words) from the open Uzbek Language Corpus.

- **Use it anywhere:** an online MCP server at `https://yozuv-bot.vercel.app/mcp` that you add to Claude (web, desktop, phone), ChatGPT, Cursor, VS Code or Claude Code by URL, with nothing to install, and a website at [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app) with setup steps and a converter that runs in the browser. The README starts with setup for every app.
- **Apps:** the converter as an app for phones and computers, installable from the website (Android, iPhone, Windows, macOS, Linux; works offline, receives text shared from other apps), as desktop installers attached to each GitHub release, and inside Telegram (Mini App).
- **Telegram bot:** replies in Uzbek, Russian or English; `/yangi`, `/lotin`, `/kirill` with text or as a reply (also in groups, where only commands are answered); converted files come with buttons for the other scripts; .srt, .md and .csv files; text already in the new alphabet gets buttons instead of an echo; the words worth checking are named.
- **How it compares:** README table and `tests/corpus/compare.py`, measuring yozuv against alifbo and UzTransliterator on the same 984,000 corpus words (4.4 wrong words per 1,000 against 24.3 and 52.6).
- The online MCP server is listed in the official MCP Registry with each release (`server.json`).
- MCP tools are marked read-only (apps can skip the permission prompt), `to` lists its three allowed values, and the server tells assistants when to use it.

- **Files on the website:** Word (.docx) files convert in the browser with formatting, tables, headers and footers kept, and so do .txt, .srt, .vtt, .md, .csv and .tsv files (old Windows Cyrillic text files too). Choose a file or drop it on the text box; nothing is uploaded.
- JavaScript: `convertRuns(texts, to)` converts text split into formatted pieces (Word runs, Google Docs text runs) as one text, giving the same result as Python's `yozuv.docx.convert_runs`.
- Months: сентябрь = sentabr and октябрь = oktabr, the official Latin spellings (sentabrda, 21-oktabrda), and back (сентябрь, октябрда); noyabr and yanvar come back as ноябрь and январь.
- Isʼhoq written without the tutuq (Ishoq, Ashob, mushaf, as in the 2027 alphabet or careless 1995 text) comes back as Исҳоқ, Асҳоб, мусҳаф and Isʼhoq instead of Ишоқ.
- **Browser extension** for Chrome, Edge, Yandex, Opera and Brave: right-click selected text or press Alt+Shift+Y to convert it in place (text fields and rich-text editors) or copy it converted from any page; a popup converter; in Uzbek, Russian and English; asks only for access to the tab you use it on. Attached to each release as a zip.
- Brand names written with sh or ch keep their spelling, also with a suffix: ChatGPT, Chrome’da, Chevrolet, Shopify, Shell (list in `yozuv/_brands.py` and `js/brands.js`).
- Website: text that was still in the old alphabet (uchun, ochiq, nusxalash…) is now in the new alphabet; the offline app caches every library file.
- Brand names and foreign words stay as written: iPhone, iOS, eBay, Shanghai, Photoshop, PhD, and words with letters outside the Uzbek alphabet (Açaí). Units still convert (kVt = кВт).
- Cyrillic output: about 5,600 words whose spelling Latin cannot show (цемент, компьютер, район, июнь, компетенция), learned from 68,000 corpus documents; on corpus documents it was not built from, 99.6% of Cyrillic words survive a round trip through Latin unchanged; "ye" after a consonant becomes ъе or ье (объект, премьер); Isʼhoq = Исҳоқ; hard sign in capitals (МАЪЛУМОТНОМА); Uzbek words with "th" such as sath and fath now convert.
- Fixes: ъ at the end of a word is kept (жомеъ = jomeʼ); text with оъ or гъ (жоъме, Моъиз) no longer changes when converted twice; capitals in words with ʼ (MASHʼAL); Uzbek words like koʻphad are no longer mistaken for foreign.
- Word files: a word split across formatting runs (part bold, a spell-check mark in the middle) converts as one word, so Ўзб|екистон becomes Özb|ekiston, not Özbyekiston. Text in hyperlinks, nested tables and first-page or even-page headers and footers is converted too. A very long paragraph takes a fraction of a second.
- Python and JavaScript give identical results on the whole sample; both test suites check about 3,700 real words.

## yozuv 0.1.0 (17 December 2026)

First release, for Uzbekistan's revised Latin alphabet (Law ÖRQ-1184, in force 22 April 2027: Oʻ Gʻ Sh Ch → Ö Ğ Ş Ç).

- Convert between Cyrillic, the 1995 Latin alphabet and the 2027 alphabet, in Python (`pip install yozuv`) and JavaScript (`npm install yozuv`), tested against the same examples.
- Search keys that match all three spellings, a forgiving key for text typed without the new letters, and sorting in the official alphabetical order.
- Checks for old letters, Cyrillic words, non-standard apostrophes and words mixing Cyrillic and Latin look-alike letters.
- Word (.docx) conversion that keeps formatting; command-line tool; MCP server for AI assistants.
- Telegram bot: [@yozuv_official_bot](https://t.me/yozuv_official_bot).

Known limits are listed in the README.
