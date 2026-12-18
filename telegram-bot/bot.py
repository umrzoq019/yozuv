"""Telegram bot logic for yozuv. Transport-agnostic: `handle(update, api)` where `api` calls the Bot API.

Features: convert messages (reply buttons switch between scripts), inline mode in any chat,
.docx/.txt file conversion. Message text is never stored or logged.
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
from yozuv.docx import convert_docx

TOKEN = os.environ.get("BOT_TOKEN", "")
BOT_USERNAME = os.environ.get("BOT_USERNAME", "yozuvbot")
API = f"https://api.telegram.org/bot{TOKEN}"
APP_URL = os.environ.get("APP_URL", "https://yozuv-bot.vercel.app/app/")   # the converter app (public/app/)
MAX_FILE = 20 * 1024 * 1024
LIMIT = 4096

START = ("Assalomu alaykum! Men özbekça matnni 2027-yilgi yangi alifboga ögirib beraman.\n\n"
         "Kirill yoki eski lotin yozuvidagi matnni yuboring — yangi alifboda (Ö, Ğ, Ş, Ç) qaytaraman. "
         "Pastdagi tugmalar bilan eski lotin yoki kirill yozuviga ham ötkaziş mumkin.\n\n"
         "Word (.docx) va .txt fayllarni ham yuboring: formatini saqlagan holda ögiraman.\n\n"
         "Istalgan çatda: @{bot} va matnni yozing.\n\n"
         "Ilova: pastdagi «Ilova» tugmasi. Telefon va kompyuterga örnatiş, AI yordamchilarga (Claude, ChatGPT) ulaş: "
         "yozuv-bot.vercel.app\n\n"
         "Yangi alifbo 2027-yil 22-apreldan kuçga kiradi (ÖRQ-1184-son qonun). Matnlaringiz saqlanmaydi.")
LABELS = {"new": "Yangi alifbo", "latin": "Eski lotin", "cyrillic": "Кирилл"}

# Bot profile shown in Telegram, per app language ("" = default, used for Uzbek and everyone else).
# Limits: name 64, description 512, short description 120 characters.
PROFILE = {
    "": {
        "name": "Yozuv — yangi alifbo",
        "description": ("Özbekça matnni 2027-yilgi yangi alifboga (Ö, Ğ, Ş, Ç) ögiradi.\n\n"
                        "• Kirill yoki eski lotin yozuvidagi matnni yuboring — yangi alifboda qaytaradi\n"
                        "• Tugmalar bilan eski lotin va kirill yozuviga ham ötkazadi\n"
                        "• Word (.docx) va .txt fayllarni formatini saqlab ögiradi\n"
                        "• Istalgan çatda: @yozuv_official_bot va matn\n"
                        "• Sayt va AI yordamchilar (Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                        "Yangi alifbo 2027-yil 22-apreldan kuçga kiradi. Matnlaringiz saqlanmaydi."),
        "short": "Özbekça matnni yangi alifboga (Ö Ğ Ş Ç), eski lotin va kirill yozuviga ögiradi. Word fayllar ham.",
        "commands": [("start", "Bot haqida"), ("app", "Ilovani ochish"), ("help", "Qanday foydalaniş")],
    },
    "ru": {
        "name": "Yozuv — новый узбекский алфавит",
        "description": ("Конвертирует узбекский текст в новый латинский алфавит 2027 года (Ö, Ğ, Ş, Ç).\n\n"
                        "• Отправьте текст на кириллице или старой латинице — бот вернёт его в новом алфавите\n"
                        "• Кнопками можно переключить на старую латиницу или кириллицу\n"
                        "• Конвертирует файлы Word (.docx) и .txt с сохранением форматирования\n"
                        "• В любом чате: @yozuv_official_bot и текст\n"
                        "• Сайт и подключение к ИИ (Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                        "Новый алфавит вступает в силу 22 апреля 2027 года. Тексты не сохраняются."),
        "short": "Узбекский текст: новый алфавит (Ö Ğ Ş Ç), старая латиница и кириллица. Файлы Word тоже.",
        "commands": [("start", "О боте"), ("app", "Открыть приложение"), ("help", "Как пользоваться")],
    },
    "en": {
        "name": "Yozuv — new Uzbek alphabet",
        "description": ("Converts Uzbek text to the 2027 Latin alphabet (Ö, Ğ, Ş, Ç).\n\n"
                        "• Send text in Cyrillic or the old Latin alphabet and get it back in the new one\n"
                        "• Buttons switch it to the old Latin alphabet or Cyrillic\n"
                        "• Converts Word (.docx) and .txt files, keeping their formatting\n"
                        "• In any chat: @yozuv_official_bot followed by your text\n"
                        "• Website and AI assistants (Claude, ChatGPT): yozuv-bot.vercel.app\n\n"
                        "The new alphabet takes effect on 22 April 2027. Your texts are not stored."),
        "short": "Converts Uzbek text between the new alphabet (Ö Ğ Ş Ç), the old Latin alphabet and Cyrillic. Word files too.",
        "commands": [("start", "About the bot"), ("app", "Open the app"), ("help", "How to use it")],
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


def app_button() -> dict:
    return {"inline_keyboard": [[{"text": "Ilovani ochish", "web_app": {"url": APP_URL}}]]}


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
def keyboard(current: str) -> dict:
    return {"inline_keyboard": [[{"text": ("✓ " if k == current else "") + v, "callback_data": f"to:{k}"}
                                 for k, v in LABELS.items()]]}


def chunks(text: str):
    for i in range(0, len(text), LIMIT):
        yield text[i:i + LIMIT]


def review_note(issues) -> str:
    n = sum(1 for i in issues if i.kind in ("ambiguous", "mixed_script"))
    return f"\n\n⚠️ {n} ta joyni tekşirib çiqing." if n else ""


# --------------------------------------------------------------------------- handlers
def handle(update: dict, api_fn=api, upload_fn=api_upload, download_fn=download) -> None:
    if "message" in update:
        msg = update["message"]
        chat = msg["chat"]["id"]
        text = msg.get("text")
        if text and text.startswith("/"):
            command = text.split()[0].split("@")[0]
            # Mini App buttons work in private chats only
            button = {"reply_markup": app_button()} if msg["chat"].get("type") == "private" else {}
            if command in ("/start", "/help"):
                api_fn("sendMessage", chat_id=chat, text=START.replace("{bot}", BOT_USERNAME), **button)
            elif command == "/app":
                api_fn("sendMessage", chat_id=chat, **button, text=(
                    "Ilovada matnni yozing yoki qöying: natija darhol chiqadi." if button
                    else f"Ilova: {APP_URL}"))
            return
        if text:
            res = convert(text, "new")
            parts = list(chunks(res.text + review_note(res.issues)))
            for j, part in enumerate(parts):
                extra = {"reply_markup": keyboard("new")} if j == len(parts) - 1 and len(parts) == 1 else {}
                api_fn("sendMessage", chat_id=chat, text=part, reply_to_message_id=msg["message_id"], **extra)
            return
        if "document" in msg:
            handle_document(msg, api_fn, upload_fn, download_fn)
        return

    if "callback_query" in update:
        cq = update["callback_query"]
        target = cq.get("data", "").removeprefix("to:")
        original = (cq.get("message") or {}).get("reply_to_message", {}).get("text")
        if target not in LABELS or not original:
            api_fn("answerCallbackQuery", callback_query_id=cq["id"], text="Asl matn topilmadi. Matnni qaytadan yuboring.")
            return
        res = convert(original, target)
        api_fn("editMessageText", chat_id=cq["message"]["chat"]["id"], message_id=cq["message"]["message_id"],
               text=(res.text + review_note(res.issues))[:LIMIT], reply_markup=keyboard(target))
        api_fn("answerCallbackQuery", callback_query_id=cq["id"])
        return

    if "inline_query" in update:
        iq = update["inline_query"]
        q = iq.get("query", "").strip()
        if not q:
            api_fn("answerInlineQuery", inline_query_id=iq["id"], results=[], cache_time=300)
            return
        results = []
        for k, label in LABELS.items():
            out = convert(q, k).text
            results.append({"type": "article", "id": k, "title": label, "description": out[:100],
                            "input_message_content": {"message_text": out}})
        api_fn("answerInlineQuery", inline_query_id=iq["id"], results=results, cache_time=30, is_personal=False)


def handle_document(msg: dict, api_fn, upload_fn, download_fn) -> None:
    chat = msg["chat"]["id"]
    doc = msg["document"]
    name = doc.get("file_name") or "matn.txt"
    suffix = Path(name).suffix.lower()
    if suffix not in (".docx", ".txt"):
        api_fn("sendMessage", chat_id=chat, text="Faqat .docx va .txt fayllar qabul qilinadi.")
        return
    if doc.get("file_size", 0) > MAX_FILE:
        api_fn("sendMessage", chat_id=chat, text="Fayl juda katta (20 MB dan oşmasin).")
        return
    data = download_fn(doc["file_id"], api_fn)
    out_name = f"{Path(name).stem}_yangi{suffix}"
    if suffix == ".txt":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1251")
        res = convert(text, "new")
        out, note = res.text.encode("utf-8"), review_note(res.issues)
    else:
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "in.docx", Path(d) / "out.docx"
            src.write_bytes(data)
            convert_docx(str(src), str(dst), "new")
            out, note = dst.read_bytes(), ""
    upload_fn("sendDocument", "document", out_name, out, chat_id=chat,
              reply_to_message_id=msg["message_id"], caption="Tayyor ✓ Yangi alifbo (Ö Ğ Ş Ç)" + note)
