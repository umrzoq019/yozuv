"""Core conversion between Uzbek Cyrillic, the 1995 Latin alphabet and the 2027 alphabet.

The 2027 alphabet (Law ÖRQ-1184, in force 22 April 2027) replaces Oʻ, Gʻ, Sh, Ch with Ö, Ğ, Ş, Ç.
Every input is first converted to the 2027 alphabet (the internal form), then to the target.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from ._cyrillic_words import WORDS as CYRILLIC_WORDS
from ._brands import BRANDS

# --------------------------------------------------------------------------- characters
TUTUQ = "\u02bc"          # ʼ  MODIFIER LETTER APOSTROPHE: the official tutuq sign
TURNED_COMMA = "\u02bb"   # ʻ  MODIFIER LETTER TURNED COMMA: the mark in oʻ and gʻ (1995 alphabet)
APOSTROPHES = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032"   # every mark people type for ʻ or ʼ
_AP = re.escape(APOSTROPHES)

# Official order of the 2027 alphabet (Article 1 of the law), then the tutuq sign.
ALPHABET = ["a", "b", "d", "e", "f", "g", "ğ", "h", "i", "j", "k", "l", "m", "n", "o", "ö",
            "p", "q", "r", "s", "ş", "ç", "t", "u", "v", "x", "y", "z", TUTUQ]
_ORDER = {c: i for i, c in enumerate(ALPHABET)}

CYR_VOWELS = set("аеёиоуэюяўАЕЁИОУЭЮЯЎ")
LAT_VOWELS = set("aeiouöAEIOUÖ")

_CYR_SIMPLE = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ж": "j", "з": "z", "и": "i", "й": "y",
    "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ч": "ç", "ш": "ş", "щ": "şç", "э": "e", "ё": "yo", "ю": "yu",
    "я": "ya", "ў": "ö", "қ": "q", "ғ": "ğ", "ҳ": "h", "ы": "i",
}

_LAT_TO_CYR = {
    "a": "а", "b": "б", "d": "д", "e": "е", "f": "ф", "g": "г", "ğ": "ғ", "h": "ҳ", "i": "и",
    "j": "ж", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "ö": "ў", "p": "п", "q": "қ",
    "r": "р", "s": "с", "ş": "ш", "ç": "ч", "t": "т", "u": "у", "v": "в", "x": "х", "y": "й",
    "z": "з", TUTUQ: "ъ",
}

# Romanian s-comma is often typed for ş; the dotless/dotted Turkish i are left alone.
_LOOKALIKE = str.maketrans({"\u0219": "ş", "\u0218": "Ş"})

# Text that must never be changed: URLs, e-mail addresses, @handles, inline code.
_PROTECT = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|[\w.+-]+@[\w-]+\.[\w.-]+"
    r"|(?<!\w)@\w+"
    r"|`[^`]*`"
)


def _numeric_ranges() -> str:
    """Characters Python's \\w counts but that are not letters: ² ₆ ½ Ⅻ (as JavaScript's \\p{L} sees it)."""
    cps = [c for c in range(0x30000) if chr(c).isnumeric() and not chr(c).isdecimal()]
    out, start = [], cps[0]
    for prev, cur in zip(cps, cps[1:] + [None]):
        if cur != prev + 1 if cur is not None else True:
            out.append(re.escape(chr(start)) + ("-" + re.escape(chr(prev)) if prev != start else ""))
            start = cur
    return "".join(out)


_L = rf"[^\W\d_{_numeric_ranges()}]"   # a letter, as \p{L}
# A word: letters (any script), optionally joined by apostrophes, with an optional trailing apostrophe.
_WORD = re.compile(rf"{_L}(?:{_L}|[{_AP}](?={_L}))*[{_AP}]?")


@dataclass
class Issue:
    start: int
    end: int
    kind: str
    message: str
    suggestion: str | None = None


@dataclass
class Result:
    text: str
    issues: list[Issue] = field(default_factory=list)

    def __str__(self) -> str:
        return self.text


# --------------------------------------------------------------------------- helpers
def _is_cyr(ch: str) -> bool:
    return "\u0400" <= ch <= "\u04ff"


def _word_script(word: str) -> str:
    cyr = sum(_is_cyr(c) for c in word)
    lat = sum(c.isalpha() and not _is_cyr(c) for c in word)
    if cyr and lat:
        return "mixed"
    return "cyrillic" if cyr else "latin"


_UZ_LATIN = set("abcdefghijklmnopqrstuvwxyzöğşç")
_UZBEK_MARK = re.compile(rf"[og][{_AP.replace(TUTUQ, '')}].|[öğ]")


def _is_brand(word: str) -> bool:
    """ChatGPT, Chrome, Chevrolet… also with a suffix after an apostrophe (Chrome’da)."""
    return re.split(f"[{_AP}]", word.lower(), maxsplit=1)[0] in BRANDS


def _looks_foreign(word: str) -> bool:
    """Latin words Uzbek spelling never produces are left alone: ones with w, th, ph, gh,
    c outside ch, or letters outside the Uzbek alphabet (WhatsApp, Shanghai, Photoshop, Açaí),
    and brand names that start with a small i or e followed by a capital, or with any small
    letter followed by a capital in words of 4+ letters (iPhone, iOS, eBay, xBet; not kVt).
    A word with oʻ, gʻ, ö or ğ is always Uzbek (koʻphad)."""
    lw = word.lower()
    if _UZBEK_MARK.search(lw):
        return False
    letters = [c for c in lw if c.isalpha() and c not in APOSTROPHES]
    if word[:1].islower() and any(c.isupper() for c in word[1:]) and (len(letters) >= 4 or lw[0] in "ie"):
        return True
    if any(c not in _UZ_LATIN for c in letters):
        return True
    return re.search(r"w|th|ph|gh|c(?!h)", lw) is not None


def _apply_case(src: str, out: str, all_caps: bool) -> str:
    """Give `out` (lowercase, 1-2 letters) the case of the source letter `src`."""
    if not src.isupper():
        return out
    return out.upper() if all_caps else out[:1].upper() + out[1:]


def _same_case(src: str, out: str) -> str:
    """Give a lowercase word the case pattern of `src`: ALL CAPS, Capitalised or lowercase."""
    if _caps_word(src):
        return out.upper()
    return out[:1].upper() + out[1:] if src[:1].isupper() else out


def _caps_word(word: str) -> bool:
    letters = [c for c in word if c.isalpha() and c not in APOSTROPHES]   # ʻ ʼ count as letters in Unicode
    return len(letters) > 1 and all(c.isupper() for c in letters)


# --------------------------------------------------------------------------- to the 2027 alphabet
# Official Latin spellings that drop the y of я: сентябрь = sentabr, октябрь = oktabr (also with suffixes)
_MONTH_STEMS = (("сентябр", "sentabr", "сентабр"), ("октябр", "oktabr", "октабр"))
# Bare month names keep ь in Cyrillic; with a suffix it is dropped (сентябрда), as the rules already do
_MONTHS_CYR = {"sentabr": "сентябрь", "oktabr": "октябрь", "noyabr": "ноябрь", "yanvar": "январь"}


def _cyr_word_to_new(word: str, issues: list[Issue], offset: int) -> str:
    out = _cyr_letters_to_new(word, issues, offset)
    lw = word.lower()
    for cyr, lat, _ in _MONTH_STEMS:
        if lw.startswith(cyr):
            k = lat.index("a")          # sentyabr -> sentabr: drop the y before that a
            if out[k:k + 1].lower() == "y":
                out = out[:k] + out[k + 1:]
            break
    return out


def _cyr_letters_to_new(word: str, issues: list[Issue], offset: int) -> str:
    caps = _caps_word(word)
    out = []
    n = len(word)
    for i, ch in enumerate(word):
        lo = ch.lower()
        prev = word[i - 1].lower() if i > 0 else ""
        nxt = word[i + 1].lower() if i + 1 < n else ""
        if lo == "е":
            r = "ye" if (i == 0 or prev in "аеёиоуэюяўъь") else "e"
        elif lo == "ц":
            r = "ts" if prev and prev in "аеёиоуэюяў" else "s"
        elif lo == "ъ":
            r = "" if ((nxt and nxt in "еёюя") or prev == "ў") else TUTUQ  # kept at the end: жомеъ -> jomeʼ
        elif lo == "ь":
            r = ""
        elif lo == "с" and nxt == "ҳ":
            r = "s" + TUTUQ
        elif lo in _CYR_SIMPLE:
            r = _CYR_SIMPLE[lo]
            if lo == "щ":
                issues.append(Issue(offset + i, offset + i + 1, "ambiguous", "Щ has no fixed Uzbek Latin form; check the result", None))
        elif ch in APOSTROPHES:
            r = TUTUQ
        else:
            out.append(ch)
            continue
        out.append(_apply_case(ch, r, caps) if r else r)
    return "".join(out)


# Arabic loanwords where s and h are two sounds (Исҳоқ, асҳоб, исҳол, мусҳаф, тасҳиҳ). The 1995 spelling
# separates them (Isʼhoq), but the tutuq is often dropped, and in the 2027 alphabet sh is never ş.
_S_H_STEMS = ("ishoq", "ashob", "ishol", "mushaf", "tashih")


def _s_h_split(word: str) -> int:
    """Index of the s in a known s+h word written without the tutuq (Ishoq, ashoblar), or -1."""
    lw = word.lower()
    for stem in _S_H_STEMS:
        if lw.startswith(stem):
            return stem.index("sh")
    return -1


def _lat_word_to_new(word: str, issues: list[Issue], offset: int) -> str:
    """Normalise a Latin word written in the 1995 alphabet, the 2027 alphabet or a mix of both."""
    caps = _caps_word(word)
    out = []
    i, n = 0, len(word)
    split = _s_h_split(word)
    while i < n:
        ch = word[i]
        lo = ch.lower()
        nxt = word[i + 1] if i + 1 < n else ""
        # any apostrophe after o or g means oʻ/gʻ, except the tutuq sign itself (Moʼiz, from Моъиз)
        if lo in "og" and nxt and nxt in APOSTROPHES and nxt != TUTUQ:
            at_end = i + 2 >= n
            if lo == "o" and at_end and nxt != TURNED_COMMA:
                # "radio'" is far more often a closing quote than a word ending in oʻ; the proper ʻ is never a quote
                issues.append(Issue(offset + i, offset + i + 2, "ambiguous", "o followed by an apostrophe at the end of a word: kept as written", "ö"))
                out.append(ch + nxt)
            else:
                out.append(_apply_case(ch, "ö" if lo == "o" else "ğ", caps))
            i += 2
            continue
        if i == split:
            out.append(ch + TUTUQ)      # Ishoq -> Isʼhoq, so it comes back as Исҳоқ
            i += 1
            continue
        if lo in "sc" and nxt.lower() == "h":
            out.append(_apply_case(ch, "ş" if lo == "s" else "ç", caps))
            i += 2
            continue
        if ch in APOSTROPHES:
            out.append(TUTUQ)
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _to_new(text: str, issues: list[Issue], keep: set[str] | None) -> str:
    keep_l = {k.lower() for k in keep} if keep else set()
    pieces, pos = [], 0
    protected = [(m.start(), m.end()) for m in _PROTECT.finditer(text)]

    def in_protected(s: int, e: int) -> bool:
        return any(ps <= s < pe or ps < e <= pe for ps, pe in protected)

    for m in _WORD.finditer(text):
        s, e = m.span()
        word = m.group()
        pieces.append(text[pos:s])
        pos = e
        if in_protected(s, e) or word.lower().strip(APOSTROPHES) in keep_l or _is_brand(word):
            pieces.append(word)
            continue
        tail = ""
        nxt = text[e:e + 1]
        if word[-1] in APOSTROPHES and nxt and nxt in APOSTROPHES:   # x'' (double prime): keep as written
            word, tail = word[:-1], word[-1]
        pieces.append(_word_to_new(word, issues, s))
        pieces.append(tail)
    pieces.append(text[pos:])
    return "".join(pieces)


def _word_to_new(word: str, issues: list[Issue], s: int) -> str:
    script = _word_script(word)
    if script == "mixed":
        issues.append(Issue(s, s + len(word), "mixed_script", "Word mixes Cyrillic and Latin letters (often a look-alike letter typed by mistake)", None))
        return word
    if script == "cyrillic":
        return _cyr_word_to_new(word, issues, s)
    if _looks_foreign(word):
        return word
    return _lat_word_to_new(word, issues, s)


# --------------------------------------------------------------------------- from the 2027 alphabet
_LAT_CONSONANTS = set("bdfghjklmnpqrstvxzşçğ")
_NEW_TO_OLD = {"ö": "o" + TURNED_COMMA, "ğ": "g" + TURNED_COMMA, "ş": "sh", "ç": "ch"}


def _new_word_to_old(word: str) -> str:
    caps = _caps_word(word)
    out = []
    for ch in word:
        lo = ch.lower()
        if lo in _NEW_TO_OLD:
            out.append(_apply_case(ch, _NEW_TO_OLD[lo], caps))
        else:
            out.append(ch)
    return "".join(out)


def _month_stem_to_cyr(lw: str, out: str) -> str:
    """sentabrda -> сентябрда, not сентабрда."""
    for _, lat, plain in _MONTH_STEMS:
        if lw.startswith(lat) and out.lower().startswith(plain):
            k = plain.index("а", 3)
            return out[:k] + ("Я" if out[k].isupper() else "я") + out[k + 1:]
    return out


def _new_word_to_cyr(word: str, issues: list[Issue], offset: int) -> str:
    caps = _caps_word(word)
    lw = word.lower()
    out = []
    i, n = 0, len(word)
    while i < n:
        ch, lo = word[i], lw[i]
        two = lw[i:i + 2]
        prev = lw[i - 1] if i > 0 else ""
        if two in ("yo", "yu", "ya", "ye"):
            r = {"yo": "ё", "yu": "ю", "ya": "я", "ye": "е"}[two]
            if two == "ye" and prev in _LAT_CONSONANTS:
                # е after a consonant reads "e", so "ye" there was ъе or ье (объект, съезд, премьер)
                r = ("ъ" if prev in "bsd" else "ь") + r
            out.append(r.upper() if (ch.isupper() and (caps or len(r) == 1)) else (r[0].upper() + r[1:] if ch.isupper() else r))
            i += 2
            continue
        if two == "ts" and re.match(r"ts(iya|ion|ent)", lw[i:]):
            out.append("Ц" if ch.isupper() else "ц")
            i += 2
            continue
        if lo == TUTUQ and prev == "s" and lw[i + 1:i + 2] == "h":
            i += 1
            continue
        if lo == "e":
            r = "э" if (i == 0 or prev in "aeiouö") else "е"
        elif lo in _LAT_TO_CYR:
            r = _LAT_TO_CYR[lo]
        else:
            out.append(ch)
            i += 1
            continue
        out.append(r.upper() if (ch.isupper() or (caps and ch == TUTUQ)) else r)
        i += 1
    return "".join(out)


# --------------------------------------------------------------------------- public API
def detect_script(text: str) -> str:
    """Return 'cyrillic', 'new' (2027 alphabet), 'latin' (1995 alphabet), 'mixed' or 'unknown'."""
    cyr = sum(_is_cyr(c) for c in text)
    lat = sum(c.isalpha() and not _is_cyr(c) for c in text)
    if not cyr and not lat:
        return "unknown"
    if cyr and lat and min(cyr, lat) / max(cyr, lat) > 0.2:
        return "mixed"
    if cyr > lat:
        return "cyrillic"
    has_new = re.search(r"[öğşçÖĞŞÇ]", text) is not None
    has_old = re.search(rf"[oOgG][{_AP.replace(TUTUQ, '')}]|sh|ch|Sh|Ch|SH|CH", text) is not None
    if has_new and has_old:
        return "mixed"
    return "new" if has_new else "latin"


def convert(text: str, to: str = "new", keep: set[str] | list[str] | None = None) -> Result:
    """Convert Uzbek text in any script to `to`: 'new' (2027), 'latin' (1995) or 'cyrillic'.

    Words in `keep` (brand names, foreign words) are left unchanged, as are URLs,
    e-mail addresses, @handles, `code` and Latin words containing w or a c outside ch.
    """
    if to not in ("new", "latin", "cyrillic"):
        raise ValueError("to must be 'new', 'latin' or 'cyrillic'")
    issues: list[Issue] = []
    keep_set = set(keep) if keep else None
    new = _to_new(unicodedata.normalize("NFC", text).translate(_LOOKALIKE), issues, keep_set)
    if to == "new":
        return Result(new, issues)
    # second pass over the 2027-alphabet text, word by word, with the same protections
    protected = [(m.start(), m.end()) for m in _PROTECT.finditer(new)]
    keep_l = {k.lower() for k in keep_set} if keep_set else set()
    pieces, pos = [], 0
    for m in _WORD.finditer(new):
        s, e = m.span()
        word = m.group()
        pieces.append(new[pos:s])
        pos = e
        known_uzbek = to == "cyrillic" and word.lower() in CYRILLIC_WORDS   # sath, fath: Uzbek despite "th"
        skip = (any(ps <= s < pe for ps, pe in protected) or word.lower() in keep_l or _is_brand(word)
                or _word_script(word) != "latin" or (_looks_foreign(word) and not known_uzbek))
        if skip:
            pieces.append(word)
        elif to == "latin":
            pieces.append(_new_word_to_old(word))
        else:
            lw = word.lower()
            known = _MONTHS_CYR.get(lw) or CYRILLIC_WORDS.get(lw)   # апрель, цемент, объект: spellings Latin cannot show
            pieces.append(_same_case(word, known) if known else _month_stem_to_cyr(lw, _new_word_to_cyr(word, issues, s)))
    pieces.append(new[pos:])
    return Result("".join(pieces), issues)


def to_new(text: str, keep=None) -> str:
    """Any Uzbek script → 2027 alphabet (Ö Ğ Ş Ç)."""
    return convert(text, "new", keep).text


def to_latin(text: str, keep=None) -> str:
    """Any Uzbek script → 1995 Latin alphabet (Oʻ Gʻ Sh Ch)."""
    return convert(text, "latin", keep).text


def to_cyrillic(text: str, keep=None) -> str:
    """Any Uzbek script → Cyrillic. Best effort: Latin s/ц and the soft sign cannot always be recovered."""
    return convert(text, "cyrillic", keep).text


def search_key(text: str) -> str:
    """Key under which 'Shahar', 'şahar', 'SHAHAR', 'шаҳар' and "Ta'lim"/'talim' match.

    Lowercase, converted to the 2027 alphabet, apostrophes and tutuq removed.
    """
    s = to_new(text).lower()
    return re.sub(rf"[{_AP}]", "", s)


_LOOSE = str.maketrans({"ö": "o", "ğ": "g", "ş": "s", "ç": "c", "x": "h"})


def loose_key(text: str) -> str:
    """Forgiving key: also matches text typed without the new letters ('sahar' ~ 'şahar')
    and the common h/x confusion ('xamma' ~ 'hamma')."""
    return search_key(text).translate(_LOOSE)


def sort_key(text: str) -> tuple:
    """Sort key following the official 2027 alphabetical order (… O Ö P … S Ş Ç T …)."""
    s = to_new(text).lower()
    return tuple((_ORDER.get(c, len(ALPHABET) + ord(c))) for c in s)


def check(text: str) -> list[Issue]:
    """Find what would need changing for the 2027 alphabet, plus mixed-script words."""
    issues: list[Issue] = []
    protected = [(m.start(), m.end()) for m in _PROTECT.finditer(text)]
    for m in _WORD.finditer(text):
        s, e = m.span()
        word = m.group()
        if any(ps <= s < pe for ps, pe in protected):
            continue
        script = _word_script(word)
        if script == "mixed":
            issues.append(Issue(s, e, "mixed_script", "Word mixes Cyrillic and Latin letters", None))
        elif script == "cyrillic":
            issues.append(Issue(s, e, "cyrillic", "Cyrillic word", to_new(word)))
        elif not _looks_foreign(word):
            new = to_new(word)
            if new != word:
                issues.append(Issue(s, e, "old_alphabet", "Uses the 1995 alphabet or a non-standard apostrophe", new))
    return issues
