"""yozuv: Uzbek text in Cyrillic, the 1995 Latin alphabet and the 2027 alphabet (Ö Ğ Ş Ç)."""
from .core import (ALPHABET, TUTUQ, Issue, Result, check, convert, detect_script, loose_key,
                   normalize_chat, search_key, sort_key, to_cyrillic, to_latin, to_new)

__all__ = ["ALPHABET", "TUTUQ", "Issue", "Result", "check", "convert", "detect_script", "loose_key",
           "normalize_chat", "search_key", "sort_key", "to_cyrillic", "to_latin", "to_new"]
__version__ = "0.1.10"
