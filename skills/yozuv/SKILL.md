---
name: yozuv
description: Convert Uzbek text between Cyrillic, the 1995 Latin alphabet and the 2027 alphabet (Ö Ğ Ş Ç), and check text for old spellings. Use for any Uzbek transliteration, "yangi alifbo", or updating documents to the 2027 alphabet.
license: MIT
---

# yozuv: Uzbek alphabet converter

Converts Uzbek text offline with the `yozuv` package (MIT, https://github.com/umrzoq019/yozuv).
Brand names, URLs, emails, @names and `code` are left as they are.

## Run

Use whichever is available, in this order:

```bash
uvx yozuv new  file.txt -o out.txt      # 2027 alphabet: shahar -> şahar, o'qish -> öqiş
pipx run yozuv latin file.txt           # 1995 Latin (Cyrillic -> Latin)
pip install yozuv && yozuv cyrillic file.txt
```

Targets: `new` (2027), `latin` (1995), `cyrillic`, `check` (lists words still in an old spelling).
Several files: pass them all and `-o FOLDER`. Text from stdin works with no files.
Keep words unchanged: `--keep iPhone Toshkent`.

In Python:

```python
from yozuv import convert
r = convert("Тошкент шаҳри", "new")
r.text          # "Toşkent şahri"
r.issues        # words a person should check
```

## After converting

Show the result and list any `issues` (for example a word-final `o'` typed with a plain
apostrophe) for the user to confirm; don't guess those silently.

Web, Telegram bot, apps and Android keyboard: https://yozuv-bot.vercel.app
