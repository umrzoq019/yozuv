# Contributing to yozuv

Thank you for helping. The most useful contribution is also the simplest: **a word yozuv gets wrong.**

## Report a wrong word

Open a [wrong word report](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml) with the word, what yozuv gave and what it should be. A sentence around it helps.

Or fix it yourself: add the word to [`tests/vectors.json`](tests/vectors.json), under the direction that is wrong (`to_new`, `to_latin` or `to_cyrillic`), as `["input", "expected"]`. Both the Python and the JavaScript test suites read that file, so one line tests both.

## Change the code

The rules live twice, kept identical: Python in `yozuv/core.py` and JavaScript in `js/index.js`. Change both.

```bash
pip install -e ".[docx,mcp,test]" playwright reportlab && python -m playwright install chromium
pytest -q tests telegram-bot        # Python, the website, the extension and the Word add-in (in Chromium)
cd js && npm test                   # JavaScript
```

The rules also live in the Android keyboard (`android/.../Converter.java`), and the server runs a copy of `yozuv/` in `telegram-bot/yozuv/`. The website, the browser extension and the apps carry copies of `js/index.js`; the tests fail and tell you which file to copy when they differ.

Interface text: the website's Uzbek is written in the 1995 Latin alphabet and turned into the new alphabet and Cyrillic by yozuv itself (`telegram-bot/public/i18n.js`); `README.uz.md` is made from `docs/README.uz.latin.md` by `python tools/make_readme_uz.py`.

## Pull requests

Keep them small and say what changed for the people using yozuv. Add a test for a fix. Run both test suites.

By contributing you agree that your work is released under the MIT license.
