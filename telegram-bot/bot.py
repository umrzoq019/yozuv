"""Telegram bot logic for yozuv. Transport-agnostic: `handle(update, api)` where `api` calls the Bot API.

Features: convert messages and photo captions (buttons switch between scripts); /yangi, /lotin, /kirill
with text or as a reply (works in groups, where only commands are answered); inline mode in any chat;
.docx, .txt, .srt, .md and .csv files, and the text of PDFs as a Word file, with buttons for the other scripts; the converter app as a Mini App;
replies in Uzbek, Russian or English from the user's Telegram language. Text is never stored or logged.
"""
from __future__ import annotations

import json
import os
import tempfile
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from yozuv import convert
from yozuv.docx import convert_docx, convert_runs
from yozuv.pptx import convert_pptx

TOKEN = os.environ.get("BOT_TOKEN", "")
BOT_USERNAME = os.environ.get("BOT_USERNAME", "yozuvbot")
API = f"https://api.telegram.org/bot{TOKEN}"
APP_URL = os.environ.get("APP_URL", "https://yozuv-bot.vercel.app/app/")   # the converter app (public/app/)
MAX_FILE = 20 * 1024 * 1024
LIMIT = 4096

TARGETS = ("new", "latin", "cyrillic")
COMMANDS = {"/yangi": "new", "/new": "new", "/lotin": "latin", "/latin": "latin",
            "/kirill": "cyrillic", "/cyrillic": "cyrillic"}
TEXT_FILES = {".txt", ".srt", ".md", ".csv"}
FILE_TAG = {"new": "yangi", "latin": "lotin", "cyrillic": "kirill"}

# Replies in the user's Telegram language: Uzbek (default), Russian, English.
TEXTS = {
    "uz": {
        "choose_lang": "Tilni tanlang · Выберите язык · Choose a language",
        "lang_saved": "Til: özbekça ✓. Keyin /lang bilan özgartiriş mumkin.",
        "ocr_fail": "Rasmda matn topilmadi. Aniqroq rasm yoki matnning özini yuboring.",
        "start": ("Assalomu alaykum! 👋\nMen özbekça matnni yangi alifboga (Ö, Ğ, Ş, Ç) ögiraman.\n\n"
                  "1️⃣ Matnni şu yerga yozing yoki nusxalab qöying: kirillda ham, lotinda ham bölaveradi.\n"
                  "2️⃣ Men uni darhol yangi alifboda qaytaraman.\n"
                  "3️⃣ Lotin yoki kirill kerak bölsa, javob tagidagi tugmani bosing.\n\n"
                  "📄 Word, PDF, .txt fayl yoki 📷 rasm (skrinşot) yuborsangiz, uni ham ögiraman.\n\n"
                  "Sinab köring: pastdagi «Misol» tugmasini bosing."),
        "help": ("Assalomu alaykum! Men özbekça matnni 2027-yilgi yangi alifboga ögirib beraman.\n\n"
                  "Kirill yoki eski lotin yozuvidagi matnni yuboring: yangi alifboda (Ö, Ğ, Ş, Ç) qaytaraman. "
                  "Tugmalar bilan eski lotin yoki kirill yozuviga ham ötkaziş mumkin.\n\n"
                  "Word (.docx) fayllarni formatini saqlab ögiraman. PDF faylning matnini Word faylda qaytaraman. "
                  ".txt, .srt (subtitr), .md va .csv fayllar ham bölaveradi.\n\n"
                  "Guruhlarda: xabarga javoban /yangi, /lotin yoki /kirill yozing.\n"
                  "Istalgan çatda: @{bot} va matn.\n\n"
                  "Ilova: pastdagi «Ilova» tugmasi. Telefon va kompyuterga örnatiş, AI yordamçilarga "
                  "(Claude, ChatGPT) ulaş: yozuv-bot.vercel.app\n\n"
                  "Yangi alifbo 2027-yil 22-apreldan kuçga kiradi. Matnlaringiz saqlanmaydi.\n\n📢 Kanal: botni admin qiling («Xabarlarni tahrirlash» ruxsati bilan), har bir post yangi alifboga ögiriladi. Postni özgartirmaslik uchun #asl qöşing; /lotin yoki /kirill bilan boşlangan post şu yozuvga ögiriladi."),
        "labels": {"new": "Yangi alifbo", "latin": "Eski lotin", "cyrillic": "Кирилл"},
        "already": "Matn allaqaçon yangi alifboda. Eski lotin yoki kirill kerak bölsa, tugmani bosing.",
        "review": "⚠️ Tekşirib köring: {words}",
        "usage": "Buyruqdan keyin matn yozing ({cmd} Salom) yoki ögiriladigan xabarga javoban yuboring.",
        "only_files": "Bu turdagi faylni ögira olmayman. Word (.docx), PowerPoint (.pptx), PDF yoki matn (.txt) fayl yuboring.",
        "old_word": "Bu eski Word fayli (.doc). Uni Word’da oçib, «Saqlaş» → «Word hujjati (.docx)» qilib qayta yuboring.",
        "pdf_scanned": "Bu PDF faylda matn yöq: u skaner qilingan rasmga öxşaydi. Rasmdagi matnni öqiy olmayman.",
        "pdf_note": "PDF faylning matni Word faylda (bezaklari saqlanmaydi).",
        "send_text": "Menga matn yoki fayl yuboring: men uni yangi alifboga ögiraman.",
        "demo_button": "✍️ Misol",
        "help_button": "❓ Batafsil",
        "demo": "Ўзбекистон — гўзал юрт. Шаҳар ва қишлоқларда чойхоналар бор.",
        "too_big": "Fayl juda katta (20 MB dan oşmasin).",
        "bad_file": "Faylni öqib bölmadi. U buzilmaganini tekşiring va qaytadan yuboring.",
        "done": "Tayyor ✓ {label}",
        "lost_text": "Asl matn topilmadi. Matnni qaytadan yuboring.",
        "lost_file": "Asl fayl topilmadi. Faylni qaytadan yuboring.",
        "app": "Ilovada matnni yozing yoki qöying: natija darhol çiqadi.",
        "app_button": "Ilovani oçiş",
    },
    "ru": {
        "choose_lang": "Tilni tanlang · Выберите язык · Choose a language",
        "lang_saved": "Язык: русский ✓. Сменить можно командой /lang.",
        "ocr_fail": "Текст на фото не найден. Пришлите более чёткое фото или сам текст.",
        "start": ("Здравствуйте! 👋\nЯ перевожу узбекский текст на новый алфавит (Ö, Ğ, Ş, Ç).\n\n"
                  "1️⃣ Напишите или вставьте текст сюда: на кириллице или латинице, неважно.\n"
                  "2️⃣ Я сразу верну его в новом алфавите.\n"
                  "3️⃣ Нужна латиница или кириллица? Нажмите кнопку под ответом.\n\n"
                  "📄 Пришлите файл Word, PDF, .txt или 📷 фото (скриншот), его я тоже переведу.\n\n"
                  "Попробуйте: нажмите кнопку «Пример» ниже."),
        "help": ("Здравствуйте! Я перевожу узбекский текст на новый латинский алфавит 2027 года.\n\n"
                  "Отправьте текст на кириллице или старой латинице: верну его в новом алфавите (Ö, Ğ, Ş, Ç). "
                  "Кнопками можно переключить на старую латиницу или кириллицу.\n\n"
                  "Файлы Word (.docx) перевожу с сохранением оформления. Текст из PDF верну в файле Word. "
                  "Подходят и .txt, .srt (субтитры), .md и .csv.\n\n"
                  "В группах: ответьте на сообщение командой /yangi, /lotin или /kirill.\n"
                  "В любом чате: @{bot} и текст.\n\n"
                  "Приложение: кнопка «Ilova» внизу. Установка на телефон и компьютер, подключение к ИИ "
                  "(Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                  "Новый алфавит вступает в силу 22 апреля 2027 года. Тексты не сохраняются.\n\n📢 Канал: сделайте бота админом с правом «Редактировать сообщения» — каждый пост будет переведён на новый алфавит. Чтобы пост не трогать, добавьте #asl; пост, начатый с /lotin или /kirill, переводится в эту письменность."),
        "labels": {"new": "Новый алфавит", "latin": "Старая латиница", "cyrillic": "Кириллица"},
        "already": "Текст уже в новом алфавите. Нужна старая латиница или кириллица? Нажмите кнопку.",
        "review": "⚠️ Проверьте: {words}",
        "usage": "Напишите текст после команды ({cmd} Salom) или отправьте её ответом на сообщение.",
        "only_files": "Такой файл я перевести не могу. Пришлите Word (.docx), PowerPoint (.pptx), PDF или текстовый файл (.txt).",
        "old_word": "Это старый файл Word (.doc). Откройте его в Word, сохраните как «Документ Word (.docx)» и пришлите снова.",
        "pdf_scanned": "В этом PDF нет текста: похоже, это скан. Текст на картинках я читать не умею.",
        "pdf_note": "Текст из PDF в файле Word (оформление не сохраняется).",
        "send_text": "Пришлите мне текст или файл: я переведу его в новый алфавит.",
        "demo_button": "✍️ Пример",
        "help_button": "❓ Подробнее",
        "demo": "Ўзбекистон — гўзал юрт. Шаҳар ва қишлоқларда чойхоналар бор.",
        "too_big": "Файл слишком большой (до 20 МБ).",
        "bad_file": "Не удалось прочитать файл. Проверьте, что он не повреждён, и отправьте снова.",
        "done": "Готово ✓ {label}",
        "lost_text": "Исходный текст не найден. Отправьте его ещё раз.",
        "lost_file": "Исходный файл не найден. Отправьте его ещё раз.",
        "app": "Пишите или вставляйте текст в приложении: результат появится сразу.",
        "app_button": "Открыть приложение",
    },
    "en": {
        "choose_lang": "Tilni tanlang · Выберите язык · Choose a language",
        "lang_saved": "Language: English ✓. Change it any time with /lang.",
        "ocr_fail": "No text found in the image. Send a clearer photo or the text itself.",
        "start": ("Hello! 👋\nI convert Uzbek text to the new alphabet (Ö, Ğ, Ş, Ç).\n\n"
                  "1️⃣ Type or paste text here, in Cyrillic or Latin: either works.\n"
                  "2️⃣ I send it straight back in the new alphabet.\n"
                  "3️⃣ Need Latin or Cyrillic instead? Tap a button under my reply.\n\n"
                  "📄 Send a Word, PDF or .txt file, or a 📷 photo or screenshot, and I'll convert that too.\n\n"
                  "Try it: tap «Example» below."),
        "help": ("Hello! I convert Uzbek text to the 2027 Latin alphabet.\n\n"
                  "Send text in Cyrillic or the old Latin alphabet and get it back in the new one (Ö, Ğ, Ş, Ç). "
                  "Buttons switch it to the old Latin alphabet or Cyrillic.\n\n"
                  "Word (.docx) files keep their formatting. Text from a PDF comes back as a Word file. "
                  ".txt, .srt (subtitles), .md and .csv files work too.\n\n"
                  "In groups: reply to a message with /yangi, /lotin or /kirill.\n"
                  "In any chat: @{bot} followed by your text.\n\n"
                  "App: the «Ilova» button below. Install it on your phone or computer, or connect AI assistants "
                  "(Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                  "The new alphabet takes effect on 22 April 2027. Your texts are not stored.\n\n📢 Channels: make the bot an admin with “Edit messages” and every post is rewritten in the new alphabet. Add #asl to leave a post as written; a post starting with /lotin or /kirill goes to that script."),
        "labels": {"new": "New alphabet", "latin": "Old Latin", "cyrillic": "Cyrillic"},
        "already": "This text is already in the new alphabet. Need old Latin or Cyrillic? Tap a button.",
        "review": "⚠️ Please check: {words}",
        "usage": "Write text after the command ({cmd} Salom) or send it as a reply to a message.",
        "only_files": "I can't convert this kind of file. Send a Word (.docx), PowerPoint (.pptx), PDF or text (.txt) file.",
        "old_word": "This is an old Word file (.doc). Open it in Word, save it as «Word Document (.docx)» and send it again.",
        "pdf_scanned": "This PDF has no text: it looks like a scan. I can't read text in pictures.",
        "pdf_note": "The PDF's text, as a Word file (its layout is not kept).",
        "send_text": "Send me text or a file and I'll convert it to the new alphabet.",
        "demo_button": "✍️ Example",
        "help_button": "❓ More",
        "demo": "Ўзбекистон — гўзал юрт. Шаҳар ва қишлоқларда чойхоналар бор.",
        "too_big": "The file is too large (20 MB at most).",
        "bad_file": "I couldn't read this file. Check that it isn't damaged and send it again.",
        "done": "Done ✓ {label}",
        "lost_text": "The original text is gone. Please send it again.",
        "lost_file": "The original file is gone. Please send it again.",
        "app": "Type or paste text in the app: the result appears at once.",
        "app_button": "Open the app",
    },
}
START = TEXTS["uz"]["start"]
LABELS = TEXTS["uz"]["labels"]
_RU_READERS = {"ru", "uk", "be", "kk", "ky", "tg"}


def lang_of(user: dict | None) -> str:
    code = ((user or {}).get("language_code") or "uz").split("-")[0].lower()
    return "uz" if code == "uz" else "ru" if code in _RU_READERS else "en"


def t(lang: str, key: str, **kw) -> str:
    return TEXTS[lang][key].format(**kw) if kw else TEXTS[lang][key]


# --------------------------------------------------------------------------- Chosen language
# The language a user picked with /lang is kept in Telegram itself, as the chat's own command menu
# (setMyCommands with a chat scope), so the bot needs no database and the menu shows in that language.
LANG_BUTTONS = {"inline_keyboard": [[{"text": "🇺🇿 Özbekça", "callback_data": "lang:uz"},
                                     {"text": "🇷🇺 Русский", "callback_data": "lang:ru"},
                                     {"text": "🇬🇧 English", "callback_data": "lang:en"}]]}
_LANG_CACHE: dict = {}


def _menu(lang: str) -> list:
    return [{"command": c, "description": d} for c, d in PROFILE["" if lang == "uz" else lang]["commands"]]


def chosen_lang(chat, api_fn) -> str | None:
    """The language this private chat picked, or None if it never picked one."""
    if chat in _LANG_CACHE:
        return _LANG_CACHE[chat]
    res = api_fn("getMyCommands", scope={"type": "chat", "chat_id": chat})
    cmds = res.get("result") if isinstance(res, dict) else None
    found = None
    if cmds:
        for lang in ("uz", "ru", "en"):
            if cmds == _menu(lang):
                found = lang
                break
    _LANG_CACHE[chat] = found
    return found


def save_lang(chat, lang: str, api_fn) -> None:
    api_fn("setMyCommands", commands=_menu(lang), scope={"type": "chat", "chat_id": chat})
    _LANG_CACHE[chat] = lang


# Bot profile shown in Telegram, per app language ("" = default, used for Uzbek and everyone else).
# Limits: name 64, description 512, short description 120 characters.
PROFILE = {
    "": {
        "name": "Yozuv — yangi alifbo",
        "description": ("Özbekça matnni 2027-yilgi yangi alifboga (Ö, Ğ, Ş, Ç) ögiradi.\n\n"
                        "• Kirill yoki eski lotin yozuvidagi matnni yuboring — yangi alifboda qaytaradi\n"
                        "• Tugmalar bilan eski lotin va kirill yozuviga ham ötkazadi\n"
                        "• Word (.docx) fayllarni formatini saqlab ögiradi; PDF, .txt va rasmlar (skrinşot, foto) ham\n"
                        "• Istalgan çatda: @yozuv_official_bot va matn\n"
                        "• Sayt va AI yordamchilar (Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                        "Yangi alifbo 2027-yil 22-apreldan kuçga kiradi. Matnlaringiz saqlanmaydi."),
        "short": "Özbekça matnni yangi alifboga (Ö Ğ Ş Ç), eski lotin va kirill yozuviga ögiradi. Word fayllar ham.",
        "commands": [("start", "Bot haqida"), ("app", "Ilovani oçiş"), ("yangi", "Yangi alifboga (javoban ham)"),
                     ("lotin", "Eski lotinga"), ("kirill", "Kirillga"), ("lang", "Til / Язык / Language"), ("help", "Qanday foydalaniş")],
    },
    "ru": {
        "name": "Yozuv — новый узбекский алфавит",
        "description": ("Конвертирует узбекский текст в новый латинский алфавит 2027 года (Ö, Ğ, Ş, Ç).\n\n"
                        "• Отправьте текст на кириллице или старой латинице — бот вернёт его в новом алфавите\n"
                        "• Кнопками можно переключить на старую латиницу или кириллицу\n"
                        "• Переводит файлы Word (.docx) с сохранением оформления, а также PDF, .txt и фото (скриншоты)\n"
                        "• В любом чате: @yozuv_official_bot и текст\n"
                        "• Сайт и подключение к ИИ (Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                        "Новый алфавит вступает в силу 22 апреля 2027 года. Тексты не сохраняются."),
        "short": "Узбекский текст: новый алфавит (Ö Ğ Ş Ç), старая латиница и кириллица. Файлы Word тоже.",
        "commands": [("start", "О боте"), ("app", "Открыть приложение"), ("yangi", "В новый алфавит (можно ответом)"),
                     ("lotin", "В старую латиницу"), ("kirill", "В кириллицу"), ("lang", "Язык / Til / Language"), ("help", "Как пользоваться")],
    },
    "en": {
        "name": "Yozuv — new Uzbek alphabet",
        "description": ("Converts Uzbek text to the 2027 Latin alphabet (Ö, Ğ, Ş, Ç).\n\n"
                        "• Send text in Cyrillic or the old Latin alphabet and get it back in the new one\n"
                        "• Buttons switch it to the old Latin alphabet or Cyrillic\n"
                        "• Converts Word (.docx) files keeping their formatting, plus PDF, .txt and photos (screenshots)\n"
                        "• In any chat: @yozuv_official_bot followed by your text\n"
                        "• Website and AI assistants (Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                        "The new alphabet takes effect on 22 April 2027. Your texts are not stored."),
        "short": "Converts Uzbek text between the new alphabet (Ö Ğ Ş Ç), the old Latin alphabet and Cyrillic. Word files too.",
        "commands": [("start", "About the bot"), ("app", "Open the app"), ("yangi", "To the new alphabet (also as a reply)"),
                     ("lotin", "To old Latin"), ("kirill", "To Cyrillic"), ("lang", "Language / Til / Язык"), ("help", "How to use it")],
    },
}


def configure_profile(api_fn=None) -> dict:
    """Set the bot's name, descriptions and commands in every language. Returns Telegram's answers."""
    api_fn = api_fn or api
    results = {}
    for lang, p in PROFILE.items():
        extra = {"language_code": lang} if lang else {}
        results[lang or "default"] = {
            "name": api_fn("setMyName", name=p["name"], **extra).get("ok"),
            "description": api_fn("setMyDescription", description=p["description"], **extra).get("ok"),
            "short_description": api_fn("setMyShortDescription", short_description=p["short"], **extra).get("ok"),
            "commands": api_fn("setMyCommands", commands=[{"command": c, "description": d} for c, d in p["commands"]], **extra).get("ok"),
        }
    # The button left of the message box opens the converter app inside Telegram.
    results["menu_button"] = api_fn("setChatMenuButton", menu_button={
        "type": "web_app", "text": "Ilova", "web_app": {"url": APP_URL}}).get("ok")
    return results


def app_button(lang: str = "uz") -> dict:
    return {"inline_keyboard": [[{"text": t(lang, "app_button"), "web_app": {"url": APP_URL}}]]}


def start_buttons(lang: str = "uz", private: bool = True) -> dict:
    """Under /start: try an example, read more, and (private chats only) open the app."""
    rows = [[{"text": t(lang, "demo_button"), "callback_data": "demo"},
             {"text": t(lang, "help_button"), "callback_data": "help"}]]
    if private:
        rows.append([{"text": t(lang, "app_button"), "web_app": {"url": APP_URL}}])
    return {"inline_keyboard": rows}


# --------------------------------------------------------------------------- Bot API transport
def api(method: str, **params):
    """Call the Bot API. Telegram's error replies (400, 401, …) are returned as dicts, not raised."""
    req = urllib.request.Request(f"{API}/{method}", data=json.dumps(params).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except ValueError:
            return {"ok": False, "error_code": e.code, "description": e.reason}


def api_upload(method: str, field: str, filename: str, data: bytes, **params):
    boundary = uuid.uuid4().hex
    body = b""
    for k, v in params.items():
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
             f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"{API}/{method}", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def download(file_id: str, api_fn=api) -> bytes:
    path = api_fn("getFile", file_id=file_id)["result"]["file_path"]
    with urllib.request.urlopen(f"https://api.telegram.org/file/bot{TOKEN}/{path}", timeout=30) as r:
        return r.read()


# --------------------------------------------------------------------------- helpers
def keyboard(current: str, lang: str = "uz", prefix: str = "to") -> dict:
    """Buttons for the three scripts; prefix "to" re-converts a text, "f" a file."""
    labels = TEXTS[lang]["labels"]
    return {"inline_keyboard": [[{"text": ("✓ " if k == current else "") + labels[k], "callback_data": f"{prefix}:{k}"}
                                 for k in TARGETS]]}


def chunks(text: str):
    """Pieces of at most LIMIT characters, cut at a line break or space where possible."""
    while len(text) > LIMIT:
        cut = text.rfind("\n", 0, LIMIT)
        if cut < LIMIT // 2:
            cut = text.rfind(" ", 0, LIMIT)
        if cut <= 0:
            cut = LIMIT
        yield text[:cut]
        text = text[cut + 1:] if text[cut] in " \n" else text[cut:]
    yield text


def _word_at(text: str, start: int, end: int) -> str:
    """The whole word around text[start:end] (an issue can mark one letter, such as Щ)."""
    inside = lambda c: c.isalpha() or c in "'ʻʼ‘’`\u201b"
    while start > 0 and inside(text[start - 1]):
        start -= 1
    while end < len(text) and inside(text[end]):
        end += 1
    return text[start:end]


def review_note(issues, source: str = "", lang: str = "uz") -> str:
    """Names the words to check (up to five)."""
    words = []
    for i in issues:
        if i.kind in ("ambiguous", "mixed_script"):
            w = _word_at(source, i.start, i.end) if source else i.suggestion or "?"
            if w and f"«{w}»" not in words:
                words.append(f"«{w}»")
    if not words:
        return ""
    more = f" +{len(words) - 5}" if len(words) > 5 else ""
    return "\n\n" + t(lang, "review", words=", ".join(words[:5]) + more)


def message_text(msg: dict | None) -> str:
    """The text of a message, or the caption of a photo or video."""
    msg = msg or {}
    return msg.get("text") or msg.get("caption") or ""


def strip_command(text: str) -> str:
    return text.split(maxsplit=1)[1] if text.startswith("/") and len(text.split(maxsplit=1)) > 1 else (
        "" if text.startswith("/") else text)


def send_converted(api_fn, chat, text: str, target: str, lang: str, reply_to: int, already_note: bool = False):
    """Send `text` converted to `target`; buttons switch scripts when it fits in one message."""
    res = convert(text, target)
    if already_note and res.text == text:
        api_fn("sendMessage", chat_id=chat, text=t(lang, "already"), reply_to_message_id=reply_to,
               reply_markup=keyboard(target, lang))
        return
    parts = list(chunks(res.text + review_note(res.issues, text, lang)))
    for j, part in enumerate(parts):
        extra = {"reply_markup": keyboard(target, lang)} if len(parts) == 1 else {}
        api_fn("sendMessage", chat_id=chat, text=part, reply_to_message_id=reply_to, **extra)


def has_letters(text: str) -> bool:
    return any(c.isalpha() for c in text)


# --------------------------------------------------------------------------- handlers
def handle(update: dict, api_fn=api, upload_fn=api_upload, download_fn=download) -> None:
    if "message" in update:
        handle_message(update["message"], api_fn, upload_fn, download_fn)
    elif "callback_query" in update:
        handle_callback(update["callback_query"], api_fn, upload_fn, download_fn)
    elif "inline_query" in update:
        handle_inline(update["inline_query"], api_fn)
    elif "channel_post" in update or "edited_channel_post" in update:
        handle_channel_post(update.get("channel_post") or update["edited_channel_post"], api_fn)


def handle_message(msg: dict, api_fn, upload_fn, download_fn) -> None:
    chat = msg["chat"]["id"]
    private = msg["chat"].get("type", "private") == "private"
    picked = chosen_lang(chat, api_fn) if private else None
    lang = picked or lang_of(msg.get("from"))
    text = msg.get("text") or ""

    if text.startswith("/"):
        command = text.split()[0].split("@")[0].lower()
        button = {"reply_markup": app_button(lang)} if private else {}   # Mini App buttons: private chats only
        if command in ("/lang", "/language", "/til") or (command == "/start" and private and not picked):
            api_fn("sendMessage", chat_id=chat, text=t(lang, "choose_lang"), reply_markup=LANG_BUTTONS)
        elif command == "/start":
            api_fn("sendMessage", chat_id=chat, text=t(lang, "start"), reply_markup=start_buttons(lang, private))
        elif command == "/help":
            api_fn("sendMessage", chat_id=chat, text=t(lang, "help").replace("{bot}", BOT_USERNAME), **button)
        elif command == "/app":
            api_fn("sendMessage", chat_id=chat, **button,
                   text=t(lang, "app") if button else f"{t(lang, 'app_button')}: {APP_URL}")
        elif command in COMMANDS:
            target = COMMANDS[command]
            replied = msg.get("reply_to_message")
            if strip_command(text):                      # /kirill matn
                send_converted(api_fn, chat, strip_command(text), target, lang, msg["message_id"])
            elif message_text(replied):                  # /kirill as a reply: convert that message
                send_converted(api_fn, chat, message_text(replied), target, lang, replied["message_id"])
            elif replied and replied.get("document"):    # /kirill as a reply to a file
                handle_document(replied, api_fn, upload_fn, download_fn, target, lang)
            else:
                api_fn("sendMessage", chat_id=chat, text=t(lang, "usage", cmd=command),
                       reply_to_message_id=msg["message_id"])
        return

    # In groups only commands are answered, so the bot never floods a conversation.
    if not private:
        return
    if "document" in msg and is_image(msg["document"]):
        handle_photo(msg, msg["document"]["file_id"], api_fn, download_fn, lang)
    elif "document" in msg:
        handle_document(msg, api_fn, upload_fn, download_fn, "new", lang)
    elif message_text(msg) and has_letters(message_text(msg)):
        send_converted(api_fn, chat, message_text(msg), "new", lang, msg["message_id"], already_note=True)
    elif "photo" in msg:
        handle_photo(msg, msg["photo"][-1]["file_id"], api_fn, download_fn, lang)
    else:                                                 # voice, sticker, emoji only…: say what works
        api_fn("sendMessage", chat_id=chat, text=t(lang, "send_text"), reply_to_message_id=msg["message_id"])


def _current(cq: dict) -> str | None:
    """The script marked ✓ on the pressed message, if any."""
    for row in ((cq.get("message") or {}).get("reply_markup") or {}).get("inline_keyboard", []):
        for b in row:
            if b.get("text", "").startswith("✓ "):
                return b.get("callback_data", "").split(":")[-1]
    return None


def handle_callback(cq: dict, api_fn, upload_fn, download_fn) -> None:
    kind, _, target = cq.get("data", "").partition(":")
    message = cq.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    private = (message.get("chat") or {}).get("type", "private") == "private"
    lang = (chosen_lang(chat_id, api_fn) if chat_id and private else None) or lang_of(cq.get("from"))
    if kind == "lang" and target in ("uz", "ru", "en") and chat_id:
        save_lang(chat_id, target, api_fn)
        api_fn("answerCallbackQuery", callback_query_id=cq["id"])
        api_fn("editMessageText", chat_id=chat_id, message_id=message["message_id"], text=t(target, "lang_saved"))
        api_fn("sendMessage", chat_id=chat_id, text=t(target, "start"), reply_markup=start_buttons(target, private))
        return
    original = message.get("reply_to_message") or {}
    if kind in ("demo", "help") and message.get("chat"):
        api_fn("answerCallbackQuery", callback_query_id=cq["id"])
        chat = message["chat"]["id"]
        if kind == "help":
            api_fn("sendMessage", chat_id=chat, text=t(lang, "help").replace("{bot}", BOT_USERNAME))
            return
        sent = api_fn("sendMessage", chat_id=chat, text=t(lang, "demo"))   # the example, then its conversion
        example_id = (sent.get("result") or {}).get("message_id")
        if example_id:
            send_converted(api_fn, chat, t(lang, "demo"), "new", lang, example_id)
        else:
            api_fn("sendMessage", chat_id=chat, text=convert(t(lang, "demo"), "new").text)
        return
    if target not in TARGETS:
        api_fn("answerCallbackQuery", callback_query_id=cq["id"])
        return

    if kind == "f":                                       # a converted file: convert the original again
        if not original.get("document"):
            api_fn("answerCallbackQuery", callback_query_id=cq["id"], text=t(lang, "lost_file"), show_alert=True)
            return
        api_fn("answerCallbackQuery", callback_query_id=cq["id"])
        handle_document(original, api_fn, upload_fn, download_fn, target, lang)
        return

    source = strip_command(message_text(original))       # "/kirill matn" -> "matn"
    if not source:
        api_fn("answerCallbackQuery", callback_query_id=cq["id"], text=t(lang, "lost_text"), show_alert=True)
        return
    if _current(cq) == target:                            # already showing this script
        api_fn("answerCallbackQuery", callback_query_id=cq["id"])
        return
    res = convert(source, target)
    api_fn("editMessageText", chat_id=message["chat"]["id"], message_id=message["message_id"],
           text=next(chunks(res.text + review_note(res.issues, source, lang))), reply_markup=keyboard(target, lang))
    api_fn("answerCallbackQuery", callback_query_id=cq["id"])


def handle_inline(iq: dict, api_fn) -> None:
    lang = lang_of(iq.get("from"))
    q = iq.get("query", "").strip()
    if not q:
        api_fn("answerInlineQuery", inline_query_id=iq["id"], results=[], cache_time=300)
        return
    results = []
    for k in TARGETS:
        out = convert(q, k).text
        results.append({"type": "article", "id": k, "title": TEXTS[lang]["labels"][k], "description": out[:100],
                        "input_message_content": {"message_text": out}})
    api_fn("answerInlineQuery", inline_query_id=iq["id"], results=results, cache_time=30, is_personal=False)



# --------------------------------------------------------------------------- Channels
# Added to a channel as an admin with "Edit messages", the bot rewrites every post (text or caption)
# in the new alphabet, keeping its formatting. A post that starts with /lotin or /kirill is rewritten
# in that script instead, and a post with #asl is left as written.
KEEP_ENTITIES = {"code", "pre", "url", "email", "mention", "hashtag", "cashtag", "bot_command", "phone_number"}
SKIP_TAG = "#asl"


def _u16(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def _split_u16(text: str, cuts: list[int]) -> list[str]:
    """Cut text at UTF-16 offsets (how Telegram counts)."""
    pieces, pos16, start, i = [], 0, 0, 0
    cuts = sorted(set(c for c in cuts if 0 < c))
    for idx, ch in enumerate(text):
        while i < len(cuts) and pos16 >= cuts[i]:
            pieces.append(text[start:idx]); start = idx; i += 1
        pos16 += _u16(ch)
    pieces.append(text[start:])
    return pieces


def convert_entities(text: str, entities: list | None, target: str) -> tuple[str, list]:
    """Convert text keeping Telegram formatting: each entity keeps covering the same words."""
    entities = entities or []
    cuts = sorted({b for e in entities for b in (e["offset"], e["offset"] + e["length"])})
    pieces = _split_u16(text, cuts)
    bounds, pos = [0], 0                                   # old UTF-16 start of every piece
    for p in pieces:
        pos += _u16(p); bounds.append(pos)
    kept = [any(e["type"] in KEEP_ENTITIES and e["offset"] <= bounds[k] and bounds[k + 1] <= e["offset"] + e["length"]
                for e in entities) for k in range(len(pieces))]
    converted = convert_runs(pieces, target)
    out = [p if keep else c for p, c, keep in zip(pieces, converted, kept)]
    new_bounds, pos = [0], 0
    for p in out:
        pos += _u16(p); new_bounds.append(pos)
    where = {b: new_bounds[k] for k, b in enumerate(bounds)}
    fixed = []
    for e in entities:
        start, end = where.get(e["offset"]), where.get(e["offset"] + e["length"])
        if start is not None and end is not None and end > start:
            fixed.append({**e, "offset": start, "length": end - start})
    return "".join(out), fixed


def handle_channel_post(post: dict, api_fn) -> None:
    is_text = post.get("text") is not None
    body = post.get("text") if is_text else post.get("caption")
    if not body or SKIP_TAG in body:
        return
    entities = post.get("entities" if is_text else "caption_entities") or []
    target = "new"
    first = body.split(maxsplit=1)[0].split("@")[0].lower() if body.strip() else ""
    if first in COMMANDS:                                  # "/kirill matn": convert to that script
        target = COMMANDS[first]
        cut = len(body) - len(body.lstrip()) + len(body.split(maxsplit=1)[0])
        rest = body[cut:]
        cut += len(rest) - len(rest.lstrip())
        shift = _u16(body[:cut])
        body = body[cut:]
        entities = [{**e, "offset": e["offset"] - shift} for e in entities
                    if e["type"] != "bot_command" and e["offset"] >= shift]
        if not body:
            return
        changed_command = True
    else:
        changed_command = False
    new, new_entities = convert_entities(body, entities, target)
    if new == body and not changed_command:
        return
    ids = {"chat_id": post["chat"]["id"], "message_id": post["message_id"]}
    if post.get("reply_markup"):
        ids["reply_markup"] = post["reply_markup"]
    if is_text:
        api_fn("editMessageText", text=new, entities=new_entities, **ids)
    else:
        api_fn("editMessageCaption", caption=new, caption_entities=new_entities, **ids)


# --------------------------------------------------------------------------- Photos and screenshots
OCR_URL = os.environ.get("OCR_URL", "https://yozuv-bot.vercel.app/api/ocr")   # api/ocr.js on the same site
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}


def is_image(doc: dict) -> bool:
    return (doc.get("mime_type") or "").startswith("image/") or Path(doc.get("file_name") or "").suffix.lower() in IMAGE_SUFFIXES


def ocr(data: bytes) -> str:
    req = urllib.request.Request(OCR_URL, data=data, headers={"Content-Type": "application/octet-stream"})
    with urllib.request.urlopen(req, timeout=55) as r:
        return json.loads(r.read()).get("text", "")


def handle_photo(msg: dict, file_id: str, api_fn, download_fn, lang: str, ocr_fn=None) -> None:
    """Read the text in a photo, show it, then reply to it with the conversion (buttons work on it)."""
    chat = msg["chat"]["id"]
    api_fn("sendChatAction", chat_id=chat, action="typing")
    try:
        text = (ocr_fn or ocr)(download_fn(file_id, api_fn)).strip()
    except Exception as e:
        print("ocr error:", type(e).__name__)
        text = ""
    if not has_letters(text):
        api_fn("sendMessage", chat_id=chat, text=t(lang, "ocr_fail"), reply_to_message_id=msg["message_id"])
        return
    sent = api_fn("sendMessage", chat_id=chat, text=next(chunks(text)), reply_to_message_id=msg["message_id"])
    shown = (sent.get("result") or {}).get("message_id") if isinstance(sent, dict) else None
    send_converted(api_fn, chat, text, "new", lang, shown or msg["message_id"])


def pdf_text(data: bytes) -> str:
    """The text of a PDF, page by page (empty for a scanned PDF)."""
    import io
    from pypdf import PdfReader
    pages = [(page.extract_text() or "").strip() for page in PdfReader(io.BytesIO(data)).pages]
    return "\n\n".join(p for p in pages if p)


def text_to_docx(text: str) -> bytes:
    """A Word file with one paragraph per line of `text`."""
    import io
    from docx import Document
    doc = Document()
    for line in text.split("\n"):
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def decode_text(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):    # UTF-16 (Windows "Unicode")
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1251")                      # older Windows Cyrillic files


def handle_document(msg: dict, api_fn, upload_fn, download_fn, target: str = "new", lang: str = "uz") -> None:
    chat = msg["chat"]["id"]
    doc = msg["document"]
    name = doc.get("file_name") or "matn.txt"
    suffix = Path(name).suffix.lower()
    if suffix == ".doc":
        api_fn("sendMessage", chat_id=chat, text=t(lang, "old_word"), reply_to_message_id=msg["message_id"])
        return
    if suffix not in (".docx", ".pptx", ".pdf") and suffix not in TEXT_FILES:
        api_fn("sendMessage", chat_id=chat, text=t(lang, "only_files"), reply_to_message_id=msg["message_id"])
        return
    if doc.get("file_size", 0) > MAX_FILE:
        api_fn("sendMessage", chat_id=chat, text=t(lang, "too_big"), reply_to_message_id=msg["message_id"])
        return
    api_fn("sendChatAction", chat_id=chat, action="upload_document")
    stem = Path(name).stem
    for tag in FILE_TAG.values():                         # a_yangi.txt -> a_kirill.txt, not a_yangi_kirill.txt
        stem = stem.removesuffix(f"_{tag}")
    out_name = f"{stem}_{FILE_TAG[target]}{'.docx' if suffix == '.pdf' else suffix}"
    try:
        data = download_fn(doc["file_id"], api_fn)
        if suffix == ".pdf":
            text = pdf_text(data)
            if not has_letters(text):
                api_fn("sendMessage", chat_id=chat, text=t(lang, "pdf_scanned"), reply_to_message_id=msg["message_id"])
                return
            res = convert(text, target)
            out = text_to_docx(res.text)
            note = "\n" + t(lang, "pdf_note") + review_note(res.issues, text, lang)
        elif suffix in TEXT_FILES:
            text = decode_text(data)
            res = convert(text, target)
            out = res.text.encode("utf-8-sig" if suffix == ".csv" else "utf-8")   # Excel needs the BOM
            note = review_note(res.issues, text, lang)
        elif suffix == ".pptx":
            with tempfile.TemporaryDirectory() as d:
                src, dst = Path(d) / "in.pptx", Path(d) / "out.pptx"
                src.write_bytes(data)
                convert_pptx(str(src), str(dst), target)
                out, note = dst.read_bytes(), ""
        else:
            with tempfile.TemporaryDirectory() as d:
                src, dst = Path(d) / "in.docx", Path(d) / "out.docx"
                src.write_bytes(data)
                convert_docx(str(src), str(dst), target)
                out, note = dst.read_bytes(), ""
    except Exception as e:  # damaged or not really a .docx; log the type only, never content
        print("file error:", type(e).__name__)
        api_fn("sendMessage", chat_id=chat, text=t(lang, "bad_file"), reply_to_message_id=msg["message_id"])
        return
    caption = (t(lang, "done", label=TEXTS[lang]["labels"][target]) + note)[:1024]
    upload_fn("sendDocument", "document", out_name, out, chat_id=chat, reply_to_message_id=msg["message_id"],
              caption=caption, reply_markup=json.dumps(keyboard(target, lang, "f")))
