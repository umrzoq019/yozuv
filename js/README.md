# yozuv

[![npm](https://img.shields.io/npm/v/yozuv)](https://www.npmjs.com/package/yozuv)
[![PyPI](https://img.shields.io/pypi/v/yozuv)](https://pypi.org/project/yozuv/)
[![tests](https://github.com/umrzoq019/yozuv/actions/workflows/test.yml/badge.svg)](https://github.com/umrzoq019/yozuv/actions/workflows/test.yml)

Uzbek text in **Cyrillic**, the **1995 Latin alphabet** (Oʻ Gʻ Sh Ch) and the **2027 alphabet** (Ö Ğ Ş Ç): conversion, search, sorting and checks. Python and JavaScript, with the same rules and the same tests.

The revised alphabet (Law ÖRQ-1184 of 21 October 2026) takes effect on **22 April 2027**: Oʻ, Gʻ, Sh and Ch become Ö, Ğ, Ş and Ç. Websites, apps and databases will hold text in all three forms for years. `yozuv` converts between them and makes search and sorting treat them as the same words.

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

- **Word files:** `yozuv new report.docx` converts a .docx and keeps its formatting (`pip install yozuv[docx]`).
- **Command line:** `yozuv {new,latin,cyrillic,check} [files]`, or pipe text through it.
- **MCP server** for Claude and other AI assistants: `yozuv-mcp` (`pip install yozuv[mcp]`). Claude Desktop config:
  ```json
  { "mcpServers": { "yozuv": { "command": "uvx", "args": ["--from", "yozuv[mcp]", "yozuv-mcp"] } } }
  ```
- **Telegram bot** in [`telegram-bot/`](telegram-bot/): converts messages, works inline in any chat, converts .docx and .txt files. Deploys free on Vercel.
- **Telegram AI style** text in [`docs/telegram-ai-style.md`](docs/telegram-ai-style.md).

## Rules

- **Latin input** may mix the 1995 and 2027 alphabets. Every apostrophe variant after o or g (ʻ ‘ ’ ' \`) is read as Ö or Ğ; other apostrophes become the tutuq sign ʼ (U+02BC). `sʼh` stays separate (Isʼhoq).
- **Cyrillic input** follows the 1995 spelling rules: е → ye at the start of a word and after a vowel; ц → s at the start and after a consonant, ts after a vowel; ъ → ʼ (dropped after ў and before е, ё, ю, я); ь is dropped; ё, ю, я → yo, yu, ya.
- **Left unchanged:** URLs, e-mail addresses, @handles, `code`, words you pass in `keep`, and Latin words with spellings Uzbek never uses (w, th, or c outside ch), such as WhatsApp or Chicago.

## Known limits

- **Latin → Cyrillic loses information:** Latin s can be с or ц (sirk = цирк), and the soft sign ь cannot be restored (aprel = апрель). Cyrillic output for Russian loanwords needs checking.
- **Foreign words without w/th/c** (English "she", brand "Chevrolet") are converted unless listed in `keep`.
- **"o" + apostrophe at the end of a word** is treated as a closing quote, kept as written and reported for review.
- Щ has no fixed Uzbek Latin form; it is converted to şç and reported.

Found a word it gets wrong? Add it to [`tests/vectors.json`](tests/vectors.json): both the Python and JavaScript test suites read that file.

## Özbekça

`yozuv` özbek matnini kirill, eski lotin (Oʻ Gʻ Sh Ch) va 2027-yilgi yangi alifbo (Ö Ğ Ş Ç) orasida ögiradi. Qidiruvda "shahar", "şahar" va "шаҳар" bir söz sifatida topiladi, saralaş esa yangi alifbo tartibida bajariladi. Telegram bot, Word fayllar va AI yordamçilar uçun vositalar ham bor. Yangi alifbo 2027-yil 22-apreldan kuçga kiradi (ÖRQ-1184-son qonun).

## License

MIT
