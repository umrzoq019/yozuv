<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo-dark.png">
    <img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="300">
  </picture>
</p>

<p align="center"><b>Write and convert Uzbek in the new 2027 alphabet (Ö Ğ Ş Ç).</b><br>
Text, files and live typing: on the web, Windows, macOS, Linux, Android, in the browser, Word, Telegram and AI assistants.<br>
Cyrillic and the 1995 Latin alphabet too. Free and open source.</p>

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
  <a href="https://github.com/umrzoq019/yozuv/releases/latest"><b>Download</b></a> ·
  <a href="https://t.me/yozuv_official_bot">Telegram bot</a> ·
  <a href="https://github.com/umrzoq019/yozuv/blob/main/README.uz.md">Özbekça</a> ·
  <a href="https://github.com/umrzoq019/yozuv/blob/main/README.ru.md">Русский</a>
</p>

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="Cyrillic Uzbek text typed into yozuv and shown in the new alphabet, the 1995 Latin alphabet and back" width="760"></p>

Uzbekistan's revised alphabet (Law ÖRQ-1184 of 21 October 2026) takes effect on **22 April 2027**: Oʻ, Gʻ, Sh and Ch become Ö, Ğ, Ş and Ç. For years, documents, websites and databases will hold all three forms. yozuv converts between them and lets search and sorting treat them as the same words.

## Get yozuv

| For | Get it | Notes |
|---|---|---|
| **Web** | [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app) | Nothing to install |
| **Windows** 10, 11 | [.exe or .msi](https://github.com/umrzoq019/yozuv/releases/latest) | Not code-signed: in the SmartScreen window choose **More info → Run anyway** |
| **macOS** (Apple Silicon, Intel) | [.dmg](https://github.com/umrzoq019/yozuv/releases/latest) | Not notarised: if macOS blocks it, **System Settings → Privacy & Security → Open Anyway**. Allow Accessibility for live typing |
| **Linux** | [.deb, .rpm or .AppImage](https://github.com/umrzoq019/yozuv/releases/latest) | Live typing needs an X11 session |
| **Android** keyboard | [yozuv-keyboard.apk](https://github.com/umrzoq019/yozuv/releases/latest/download/yozuv-keyboard.apk) | Open the file, allow installing it, then turn the keyboard on in the app |
| **iPhone, iPad** | [web app](https://yozuv-bot.vercel.app/app/) → Share → **Add to Home Screen** | Converter only, no keyboard |
| **Chrome, Edge, Yandex, Opera, Brave** | [extension .zip](https://github.com/umrzoq019/yozuv/releases/latest) | Unzip, `chrome://extensions`, Developer mode, **Load unpacked** |
| **Microsoft Word** | [add-in](https://yozuv-bot.vercel.app/word/) | **Insert → Add-ins → My Add-ins → Upload My Add-in** |
| **Telegram** | [@yozuv_official_bot](https://t.me/yozuv_official_bot) | Messages, Word and text files, `/kirill` and `/lotin` in groups, inline in any chat |
| **Python, JavaScript** | `pip install yozuv` · `npm install yozuv` | [For developers](#for-developers) |
| **AI assistants** | `https://yozuv-bot.vercel.app/mcp` | [Connect](#ai-assistants) |

## Type in the old spelling, get the new one

The desktop apps, the Android keyboard and the browser extension (turn on **Convert as I type**) correct while you write, the way a phone keyboard does:

| You | yozuv |
|---|---|
| type `shahar` | writes `şahar` at once: the word is certainly Uzbek, so no space is needed |
| type another old-spelling word and a space | corrects it |
| press Backspace right after a correction | brings your word back and leaves it while you type on |
| fix a typo, or write the word somewhere else | corrects again |
| delete a `ş` and type `sh` again | keeps `sh`, because you meant it |

English words, names such as `O'Brien` or `iPhone`, and text in Cyrillic are left alone. The Android keyboard and the extension skip password fields; the desktop app cannot tell which field you are in, so switch it off from the tray if a password contains `sh`, `ch`, `o'` or `g'`.

## Convert whole files

Drop a file on the [website](https://yozuv-bot.vercel.app) or into the desktop app: Word, PowerPoint, Excel, OpenDocument (`.odt`, `.odp`), PDF (text comes out, not the layout), `.txt`, `.srt`, `.md`, `.csv`. Office files keep their formatting, and Excel formulas stay as they are.

## Privacy

The website, the apps, the keyboard, the extension and the Word add-in convert on your device: your text and files are not uploaded. The Telegram bot, the API and the online MCP server convert on the server and do not store or log the text. No accounts, no ads. [Details](https://yozuv-bot.vercel.app/privacy/).

## For developers

```bash
pip install yozuv          # Python 3.10+
npm install yozuv          # Node.js 18+
```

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

### Command line

```bash
echo "Toshkent shahri" | yozuv new           # Toşkent şahri
echo "Toshkent shahri" | npx yozuv new       # Toşkent şahri (Node.js 18+)
yozuv new hisobot.docx                       # Word file, formatting kept (pip install "yozuv[docx]")
yozuv new taqdimot.pptx                      # PowerPoint, formatting kept (pip install "yozuv[pptx]")
yozuv new jadval.xlsx --sheet-names            # Excel, formulas and formatting kept (pip install "yozuv[xlsx]")
```

Extras: `yozuv[docx]`, `yozuv[pptx]`, `yozuv[xlsx]` for Office files, `yozuv[mcp]` for the local MCP server.

### Functions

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

### HTTP API

Free, no key, nothing stored. Up to 100,000 characters per request.

```bash
curl -sS https://yozuv-bot.vercel.app/api/convert \
  -H 'content-type: application/json' \
  -d '{"text": "Toshkent shahri", "to": "new", "keep": []}'
# {"text": "Toşkent şahri", "to": "new"}
```

`to` is `new`, `latin` or `cyrillic`. The same fields work as a `GET` query.

### AI assistants

| Assistant | How to add it |
|---|---|
| **Claude** (web, desktop, phone) | Settings → Connectors → Add custom connector, URL `https://yozuv-bot.vercel.app/mcp` |
| **ChatGPT** | Settings → Apps → turn on developer mode, create an app with the same URL, no authentication |
| **Claude Code** | `claude mcp add --transport http yozuv https://yozuv-bot.vercel.app/mcp` |
| **Cursor** | `~/.cursor/mcp.json`: `{ "mcpServers": { "yozuv": { "url": "https://yozuv-bot.vercel.app/mcp" } } }` |
| **VS Code** | `code --add-mcp '{"name":"yozuv","type":"http","url":"https://yozuv-bot.vercel.app/mcp"}'` |

`https://yozuv-bot.vercel.app/mcp` is an MCP server: AI assistants get seven tools, `convert_uzbek` (with optional `keep`), `check_uzbek`, `normalize_uzbek_chat`, `detect_uzbek_script`, `uzbek_search_keys`, `sort_uzbek` and `uzbek_alphabet`. Nothing to install, no account, and text is never stored. To run it on your own computer instead (works offline), use `yozuv-mcp` (`pip install "yozuv[mcp]"`), for example in Claude Desktop:

```json
{ "mcpServers": { "yozuv": { "command": "uvx", "args": ["--from", "yozuv[mcp]", "yozuv-mcp"] } } }
```

#### Agent skill

`skills/yozuv/SKILL.md` works as a skill for Claude Code, Codex, Cursor and other agents: copy the folder into your agent's skills directory. In Claude Code: `/plugin marketplace add umrzoq019/yozuv`, then `/plugin install yozuv@yozuv` (skill + MCP server). The MCP server is also in the [official MCP Registry](https://registry.modelcontextprotocol.io/) as `io.github.umrzoq019/yozuv` ([mcptry listing](https://mcptry.com/servers/io.github.umrzoq019/yozuv)).

## Quality

Checked against 6.6 million words of the open [Uzbek Language Corpus](https://huggingface.co/datasets/Digitaluz/uzbek-language-corpus) (ODC-By). Every change runs the same test vectors in Python and JavaScript. Offline results of `python benchmarks/run.py`, version 0.1.11, on the repository's own fixtures:

| Metric | Result |
|---|---|
| Test vectors, all three directions | 231/231 |
| Corpus round trip (`Cyrillic → 1995 → 2027 → Cyrillic`) | 1927/1935 (99.59%) |
| Corpus 1995 Latin round trip (`1995 → 2027 → 1995`) | 1801/1801 (100%) |
| Converting twice changes nothing | 3748/3748 (100%) |

## Rules

- **Latin input** may mix the 1995 and 2027 alphabets. Every apostrophe variant after o or g (ʻ ‘ ’ ' \`) is read as Ö or Ğ, except the tutuq sign ʼ (U+02BC) itself (Moʼiz); other apostrophes become ʼ. `sʼh` stays separate (Isʼhoq = Исҳоқ).
- **Cyrillic input** follows the 1995 spelling rules: е → ye at the start of a word and after a vowel; ц → s at the start and after a consonant, ts after a vowel; ъ → ʼ (dropped after ў and before е, ё, ю, я); ь is dropped; ё, ю, я → yo, yu, ya.
- **Left unchanged:** URLs (including bare domains), e-mail addresses, `@handles`, `#hashtags`, Markdown link destinations, file paths (`path/to/file.ext`), `snake_case` identifiers, inline `` `code` ``, fenced code blocks (```` ``` ```` / `~~~`), words passed in `keep`, Latin words with spellings Uzbek never uses (`w`, `th`, `ph`, `gh`, `c` outside `ch`, or letters outside the alphabet such as `ü` or `í`), and brand names like `iPhone`, `iOS` or `eBay`. A word with `oʻ`, `gʻ`, `ö` or `ğ` is always treated as Uzbek (`koʻphad`).

## Known Limitations

- **Lossy Latin → Cyrillic:** Latin `s` can represent `с` or `ц` (`sirk` = `цирк`), and the soft sign `ь` cannot always be restored. A lookup list learned from the Uzbek corpus covers ~5,600 common words (`sement`, `kompyuter`, `rayon`, `iyun`, `kompetensiya`), and `ye` after a consonant maps to `ъе`/`ье` (`obyekt`, `premyer`). On the 1,935-word Cyrillic corpus snapshot, 7 of the 8 round-trip differences are the soft sign (`ь`).
- **Single-letter digraph case collapse:** mixed-case digraphs collapse to single letters in 2027 Latin and normalize to Title Case on reverse (`SHoʻrva` → `Şörva` → `Shoʻrva`; standalone `SH` → `Ş` → `Sh`).
- **Unlisted foreign words without `w`/`th`/`ph`/`gh`/`c`:** rare English words or unlisted brand names are converted unless passed in `keep`.
- **Official tutuq `ʼ` (U+02BC) after `o`/`g`:** intentionally preserved as tutuq (`Moʼiz` → `Моъиз`), not converted to `ö`/`ğ`.
- **Trailing `o` + apostrophe:** treated as a closing quote (e.g. `'radio'`), left unchanged, and flagged `ambiguous`.
- **`Щ`:** has no fixed Uzbek Latin spelling; converted to `şç` and flagged `ambiguous`.
- **MCP payload limits:** `yozuv-mcp` enforces caps of 200,000 characters per text input, 1,000 `keep` entries (128 chars each), and 10,000 `sort_uzbek` items (1,000 chars each), returning structured JSON errors when exceeded.

- **Live typing:** the list of words corrected before a space is short, so most words wait for the space. Linux needs X11 (not Wayland), and iPhone has no keyboard.

## Contributing

Found a word it gets wrong? [Report it](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml), or add it to [`tests/vectors.json`](tests/vectors.json). See [CONTRIBUTING.md](CONTRIBUTING.md). If yozuv is useful to you, a ⭐ helps others find it.

## License

MIT. Made by [Umrzoq Primqulov](https://github.com/umrzoq019), with help from Claude (Anthropic).
