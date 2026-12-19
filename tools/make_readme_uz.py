"""Make README.uz.md (new alphabet) from docs/README.uz.latin.md (1995 Latin).

Left exactly as written: code blocks, `code`, link targets (…), HTML lines, and anything in [[double brackets]]
(the brackets themselves are removed), such as the old letters being named or a link label in Russian.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from yozuv import to_new  # noqa: E402

KEEP = ["Python", "JavaScript", "Word", "Telegram", "Claude", "ChatGPT", "Cursor", "VS", "Code", "Chrome", "Edge",
        "Yandex", "Opera", "Brave", "MCP", "GitHub", "MIT", "PDF", "AI", "Microsoft", "Anthropic"]
PROTECT = re.compile(r"\[\[(.+?)\]\]|`[^`]*`|\]\([^)]*\)")


def convert_line(line: str) -> str:
    kept = []
    def hold(m):
        kept.append(m.group(1) if m.group(1) is not None else m.group(0))
        return f"\u2063{len(kept) - 1}\u2063"
    text = to_new(PROTECT.sub(hold, line), KEEP)
    return re.sub("\u2063(\\d+)\u2063", lambda m: kept[int(m.group(1))], text)


def main():
    src = (ROOT / "docs" / "README.uz.latin.md").read_text(encoding="utf-8").split("\n")
    out, code = [], False
    for line in src[1:] if src[0].startswith("<!--") else src:
        if line.startswith("```"):
            code = not code; out.append(line); continue
        out.append(line if code or line.lstrip().startswith("<") else convert_line(line))
    (ROOT / "README.uz.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
