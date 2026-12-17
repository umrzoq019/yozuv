## yozuv 0.1.0 (17 December 2026)

First release, for Uzbekistan's revised Latin alphabet (Law ÖRQ-1184, in force 22 April 2027: Oʻ Gʻ Sh Ch → Ö Ğ Ş Ç).

- Convert between Cyrillic, the 1995 Latin alphabet and the 2027 alphabet, in Python (`pip install yozuv`) and JavaScript (`npm install yozuv`), tested against the same examples.
- Search keys that match all three spellings, a forgiving key for text typed without the new letters, and sorting in the official alphabetical order.
- Checks for old letters, Cyrillic words, non-standard apostrophes and words mixing Cyrillic and Latin look-alike letters.
- Word (.docx) conversion that keeps formatting; command-line tool; MCP server for AI assistants.
- Telegram bot: [@yozuv_official_bot](https://t.me/yozuv_official_bot).

Known limits are listed in the README.
