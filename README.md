<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo-dark.png">
    <img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="300">
  </picture>
</p>

<p align="center"><b>Uzbek text in Cyrillic, the 1995 Latin alphabet and the 2027 alphabet (Ö Ğ Ş Ç).</b><br>
One set of rules for Python, JavaScript, the web, phones, Word, Telegram and AI assistants.</p>

<p align="center">
  <a href="https://pypi.org/project/yozuv/"><img src="https://img.shields.io/pypi/v/yozuv?label=PyPI" alt="PyPI"></a>
  <a href="https://pepy.tech/projects/yozuv"><img src="https://static.pepy.tech/badge/yozuv/month" alt="PyPI downloads"></a>
  <a href="https://www.npmjs.com/package/yozuv"><img src="https://img.shields.io/npm/v/yozuv?label=npm" alt="npm"></a>
  <a href="https://www.npmjs.com/package/yozuv"><img src="https://img.shields.io/npm/dm/yozuv" alt="npm downloads"></a>
  <a href="https://github.com/umrzoq019/yozuv/actions/workflows/test.yml"><img src="https://github.com/umrzoq019/yozuv/actions/workflows/test.yml/badge.svg" alt="tests"></a>
  <a href="https://github.com/umrzoq019/yozuv/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
  <a href="https://mcptry.com/servers/io.github.umrzoq019/yozuv"><img src="https://mcptry.com/badge/io.github.umrzoq019/yozuv" alt="mcptry"></a>
</p>

[![M8ven Verified](https://m8ven.ai/badge/mcp/umrzoq019-yozuv-hu3sh7?variant=verified&v=68f18de9999c8b19756d9b6adbf6be8c)](https://m8ven.ai/mcp/umrzoq019-yozuv-hu3sh7?s=readme)

<p align="center">
  <a href="https://yozuv-bot.vercel.app"><b>Try it online</b></a> ·
  <a href="https://t.me/yozuv_official_bot">Telegram bot</a> ·
  <a href="https://github.com/umrzoq019/yozuv/blob/main/README.uz.md">Özbekça</a> ·
  <a href="https://github.com/umrzoq019/yozuv/blob/main/README.ru.md">Русский</a>
</p>

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="Typing Cyrillic Uzbek text and reading it in the new alphabet and the 1995 Latin alphabet at the same time" width="760"></p>



## In 30 seconds

```bash
pip install yozuv        # or: npm install yozuv
```

```python
import yozuv
yozuv.to_new("Ўзбекистон, Тошкент шаҳри")     # 'Özbekiston, Toşkent şahri'
yozuv.to_cyrillic("Oʻzbekiston")             # 'Ўзбекистон'
yozuv.search_key("shahar") == yozuv.search_key("шаҳар") == yozuv.search_key("şahar")   # True
```

```bash
echo "Toshkent shahri" | yozuv new           # Toşkent şahri
yozuv new hisobot.docx                       # Word file, formatting kept (pip install "yozuv[docx]")
yozuv new taqdimot.pptx                      # PowerPoint, formatting kept (pip install "yozuv[pptx]")
yozuv new jadval.xlsx --sheet-names            # Excel, formulas and formatting kept (pip install "yozuv[xlsx]")
```

The revised alphabet (Law ÖRQ-1184 of 21 October 2026) takes effect on **22 April 2027**: Oʻ, Gʻ, Sh and Ch become Ö, Ğ, Ş and Ç. Websites, apps and databases will hold text in all three forms for years. `yozuv` converts between them and makes search and sorting treat them as the same words.

## Use it anywhere

| Where | How |
|---|---|
| **Website** | [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app): paste text or drop a Word (.docx), PowerPoint (.pptx), Excel (.xlsx), .txt, .srt, .md or .csv file; Word formatting is kept, and nothing leaves your browser |
| **Phone app** (Android, iPhone) | Open [yozuv-bot.vercel.app/app](https://yozuv-bot.vercel.app/app/), then **Install app** (Android, Chrome) or Share → **Add to Home Screen** (iPhone, Safari). Works offline |
| **Desktop app** (Windows, macOS, Linux) | Installers (.exe, .msi, .dmg, .deb, .AppImage) on the [releases page](https://github.com/umrzoq019/yozuv/releases/latest), or install the web app from Chrome or Edge |
| **Browser** (Chrome, Edge, Yandex, Opera, Brave) | Select text on any page, right-click → **yozuv**, or press Alt+Shift+Y: text in a field or editor is replaced in place, other text is copied converted. Turn on **Convert as I type** in the popup and words in the old spelling switch to the new alphabet as you finish them (Backspace takes a correction back). Download `yozuv-extension-*.zip` from the [releases page](https://github.com/umrzoq019/yozuv/releases/latest), unzip, open `chrome://extensions`, turn on Developer mode, **Load unpacked** |
| **Microsoft Word** | [yozuv-bot.vercel.app/word](https://yozuv-bot.vercel.app/word/): download the add-in file, then in Word **Insert → Add-ins → My Add-ins → Upload My Add-in**; a yozuv button appears on the Home tab |
| **Claude** (web, desktop, phone) | Settings → Connectors → Add custom connector, URL `https://yozuv-bot.vercel.app/mcp` |
| **ChatGPT** | Settings → Apps → turn on developer mode, create an app with the same URL, no authentication |
| **Claude Code** | `claude mcp add --transport http yozuv https://yozuv-bot.vercel.app/mcp` |
| **Cursor** | `~/.cursor/mcp.json`: `{ "mcpServers": { "yozuv": { "url": "https://yozuv-bot.vercel.app/mcp" } } }` |
| **VS Code** | `code --add-mcp '{"name":"yozuv","type":"http","url":"https://yozuv-bot.vercel.app/mcp"}'` |
| **Telegram** | [@yozuv_official_bot](https://t.me/yozuv_official_bot): messages, Word and text files, `/kirill` and `/lotin` in groups, inline in any chat; the app opens inside Telegram |
| **Python / JavaScript** | `pip install yozuv` / `npm install yozuv` (examples below) |

`https://yozuv-bot.vercel.app/mcp` is an MCP server: AI assistants get seven tools, `convert_uzbek` (with optional `keep`), `check_uzbek`, `normalize_uzbek_chat`, `detect_uzbek_script`, `uzbek_search_keys`, `sort_uzbek` and `uzbek_alphabet`. Nothing to install, no account, and text is never stored. To run it on your own computer instead (works offline), use `yozuv-mcp` (`pip install "yozuv[mcp]"`), for example in Claude Desktop:

```json
{ "mcpServers": { "yozuv": { "command": "uvx", "args": ["--from", "yozuv[mcp]", "yozuv-mcp"] } } }
```


### Agent skill

`skills/yozuv/SKILL.md` works as a skill for Claude Code, Codex, Cursor and other agents: copy the folder into your agent's skills directory. In Claude Code: `/plugin marketplace add umrzoq019/yozuv`, then `/plugin install yozuv@yozuv` (skill + MCP server). The MCP server is also in the [official MCP Registry](https://registry.modelcontextprotocol.io/) as `io.github.umrzoq019/yozuv` ([mcptry listing](https://mcptry.com/servers/io.github.umrzoq019/yozuv)).

## How it compares

The same Uzbek text through yozuv and the two other open-source libraries, alifbo 0.6.1 and UzTransliterator 2.0.2 (December 2026):

| | yozuv | alifbo | UzTransliterator |
|---|---|---|---|
| Cyrillic words back exactly after Cyrillic → Latin → Cyrillic¹ | **99.56%** | 97.57% | 94.74% |
| Wrong words per 1,000 | **4.4** | 24.3 | 52.6 |
| Words with a known correct spelling, 1995 alphabet² | **60/60** | 47/60 | 51/60 |
| New alphabet (Ö Ğ Ş Ç) | yes, 10/10 | yes, 10/10 | no |
| Python and JavaScript | yes | yes | Python |
| Website, phone and desktop apps, Telegram bot, online MCP server | yes | no | no |

¹ 1,457 Cyrillic documents (984,131 words) from the [Uzbek Language Corpus](https://huggingface.co/datasets/Digitaluz/uzbek-language-corpus), none of them used to build yozuv's word list. A document a library crashes on counts as wrong (UzTransliterator: 2).
² Typical misses elsewhere: sement → семент, kompyuter → компютер, iyun → июн, iPhone → иПҳоне, ШАҲАР → ShAHAR.

UzTransliterator is about twice as fast (0.68 against 0.30 million characters a second); alifbo explains each guess with its alternatives. Run it yourself: `pip install alifbo UzTransliterator` and `python tests/corpus/compare.py`.

## Install

```bash
pip install yozuv          # Python 3.10+
npm install yozuv          # Node.js 18+
```

Extras for Python: `pip install "yozuv[docx]"` for Word files, `pip install "yozuv[mcp]"` for the MCP server.

## Examples

```python
>>> import yozuv
>>> yozuv.to_new("Oʻzbekiston Respublikasi, Toshkent shahri")
'Özbekiston Respublikasi, Toşkent şahri'
>>> yozuv.to_new("Ўзбекистон Республикаси")
'Özbekiston Respublikasi'
>>> yozuv.to_cyrillic("Özbekiston şahri")
'Ўзбекистон шаҳри'
>>> yozuv.search_key("SHAHAR") == yozuv.search_key("шаҳар") == yozuv.search_key("şahar")
True
>>> sorted(["çoy", "şahar", "sabzi", "özbek", "oila"], key=yozuv.sort_key)
['oila', 'özbek', 'sabzi', 'şahar', 'çoy']
```

```js
import { toNew, searchKey, compare } from "yozuv";
toNew("o'zbek tili");             // "özbek tili"
["çoy", "şahar", "sabzi"].sort(compare);
```

## What it does

| Function (Python / JS) | Purpose |
|---|---|
| `to_new` / `toNew` | Any script → 2027 alphabet |
| `to_latin` / `toLatin` | Any script → 1995 Latin alphabet |
| `to_cyrillic` / `toCyrillic` | Any script → Cyrillic (best effort, see limits) |
| `convert(text, to, keep)` | Same, plus a list of spots to review |
| `search_key` / `searchKey` | Index and query key: "Shahar", "şahar", "SHAHAR", "шаҳар" match; "taʼlim" matches "talim" |
| `loose_key` / `looseKey` | Also matches text typed without the new letters ("sahar") and h/x mix-ups ("xamma") |
| `sort_key` / `compare` | Official alphabetical order: … O Ö P Q R S Ş Ç T … |
| `detect_script` / `detectScript` | `cyrillic`, `new`, `latin`, `mixed` or `unknown` |
| `check` | Words still in the old alphabet, Cyrillic words, odd apostrophes, and words that mix Cyrillic and Latin look-alike letters |

Also included:

- **PowerPoint files:** `yozuv new slides.pptx` converts slides and speaker notes and keeps formatting; chart text is left as is (`pip install yozuv[pptx]`).
- **Excel files:** `yozuv new jadval.xlsx` converts text cells only. Formulas, numbers, dates, styles, merged cells and column widths stay; text quoted in a formula or drop-down list, and table headers a formula names, are left as they are. `--sheet-names` also renames sheets nothing refers to (`pip install yozuv[xlsx]`).
- **Word files:** `yozuv new report.docx` converts a .docx and keeps its formatting (`pip install yozuv[docx]`).
- **Command line:** `yozuv {new,latin,cyrillic,check} [files]`, or pipe text through it.
- **MCP server** for AI assistants: online at `https://yozuv-bot.vercel.app/mcp`, or locally with `yozuv-mcp` (see [Use it anywhere](#use-it-anywhere)).
- **Telegram bot, website and online MCP server** in [`telegram-bot/`](telegram-bot/), deployed together on Vercel.
- **Telegram AI style** text in [`docs/telegram-ai-style.md`](docs/telegram-ai-style.md).

## Rules

- **Latin input** may mix the 1995 and 2027 alphabets. Every apostrophe variant after o or g (ʻ ‘ ’ ' \`) is read as Ö or Ğ, except the tutuq sign ʼ (U+02BC) itself (Moʼiz); other apostrophes become ʼ. `sʼh` stays separate (Isʼhoq = Исҳоқ).
- **Cyrillic input** follows the 1995 spelling rules: е → ye at the start of a word and after a vowel; ц → s at the start and after a consonant, ts after a vowel; ъ → ʼ (dropped after ў and before е, ё, ю, я); ь is dropped; ё, ю, я → yo, yu, ya.
- **Left unchanged:** URLs, e-mail addresses, @handles, `code`, words you pass in `keep`, Latin words with spellings Uzbek never uses (w, th, ph, gh, c outside ch, or letters outside the alphabet such as ü or í), such as WhatsApp, Shanghai or Photoshop, and brand names like iPhone, iOS or eBay. A word with oʻ, gʻ, ö or ğ is always treated as Uzbek (koʻphad).

## Known limits

- **Latin → Cyrillic loses information:** Latin s can be с or ц (sirk = цирк), and the soft sign ь cannot always be restored. A list of about 5,600 words learned from 68,000 documents of the open Uzbek corpus fixes the common cases (sement = цемент, kompyuter = компьютер, rayon = район, iyun = июнь, kompetensiya = компетенция), and "ye" after a consonant becomes ъе or ье (obyekt = объект, premyer = премьер). On corpus documents the list was not built from, 99.6% of Cyrillic words come back exactly after a trip to Latin and back (see [How it compares](#how-it-compares)). Rarer Russian loanwords need checking; where both spellings are about equally common (модул, модуль) the plain one is used.
- **Foreign words without w/th/c** (English "she", brand "Chevrolet") are converted unless listed in `keep`.
- **"o" + apostrophe at the end of a word** is treated as a closing quote, kept as written and reported for review.
- Щ has no fixed Uzbek Latin form; it is converted to şç and reported.

Found a word it gets wrong? Add it to [`tests/vectors.json`](tests/vectors.json): both the Python and JavaScript test suites read that file. Both suites also check about 3,700 frequent words from the [Uzbek Language Corpus](https://huggingface.co/datasets/Digitaluz/uzbek-language-corpus) (ODC-By), in [`tests/corpus/`](tests/corpus/).

## Özbekça

Töliq tavsif: [README.uz.md](https://github.com/umrzoq019/yozuv/blob/main/README.uz.md) · Русский: [README.ru.md](https://github.com/umrzoq019/yozuv/blob/main/README.ru.md)

`yozuv` özbek matnini kirill, eski lotin (Oʻ Gʻ Sh Ch) va 2027-yilgi yangi alifbo (Ö Ğ Ş Ç) orasida ögiradi. Qidiruvda "shahar", "şahar" va "шаҳар" bir söz sifatida topiladi, saralaş esa yangi alifbo tartibida bajariladi. Telegram bot, Word fayllar va AI yordamçilar uçun vositalar ham bor. Yangi alifbo 2027-yil 22-apreldan kuçga kiradi (ÖRQ-1184-son qonun).

## License

MIT
