"""Offline tests: fake Bot API, no network."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bot  # noqa: E402


class Fake:
    def __init__(self): self.calls = []
    def api(self, method, **p): self.calls.append((method, p)); return {"ok": True}
    def upload(self, method, field, filename, data, **p): self.calls.append((method, {"filename": filename, "data": data, **p})); return {"ok": True}


def test_text_message():
    f = Fake()
    bot.handle({"message": {"message_id": 5, "chat": {"id": 1}, "text": "Oʻzbekiston shahar"}}, f.api)
    m, p = f.calls[0]
    assert m == "sendMessage" and p["text"] == "Özbekiston şahar" and p["reply_to_message_id"] == 5


def test_callback_switches_script():
    f = Fake()
    upd = {"callback_query": {"id": "q", "data": "to:cyrillic", "message": {"message_id": 9, "chat": {"id": 1},
           "reply_to_message": {"text": "Oʻzbekiston shahar"}}}}
    bot.handle(upd, f.api)
    assert f.calls[0][1]["text"] == "Ўзбекистон шаҳар"


def test_inline_query():
    f = Fake()
    bot.handle({"inline_query": {"id": "i", "query": "shahar"}}, f.api)
    res = f.calls[0][1]["results"]
    assert [r["input_message_content"]["message_text"] for r in res] == ["şahar", "shahar", "шаҳар"]


def test_start():
    f = Fake()
    bot.handle({"message": {"message_id": 1, "chat": {"id": 1}, "text": "/start"}}, f.api)
    assert "yangi alifbo" in f.calls[0][1]["text"]


def test_txt_document():
    f = Fake()
    msg = {"message_id": 2, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "a.txt", "file_size": 10}}
    bot.handle({"message": msg}, f.api, f.upload, lambda fid, api: "choy va bogʻ".encode())
    m, p = f.calls[-1]
    assert m == "sendDocument" and p["filename"] == "a_yangi.txt" and p["data"].decode() == "çoy va boğ"


def test_docx_document():
    from docx import Document
    d = Document(); d.add_paragraph("Oʻzbekiston shahri"); buf = io.BytesIO(); d.save(buf)
    f = Fake()
    msg = {"message_id": 3, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "b.docx", "file_size": 10}}
    bot.handle({"message": msg}, f.api, f.upload, lambda fid, api: buf.getvalue())
    out = Document(io.BytesIO(f.calls[-1][1]["data"]))
    assert out.paragraphs[0].text == "Özbekiston şahri"


def test_rejects_other_files():
    f = Fake()
    msg = {"message_id": 4, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "c.pdf", "file_size": 10}}
    bot.handle({"message": msg}, f.api, f.upload, lambda *a: b"")
    assert "Faqat" in f.calls[0][1]["text"]


def test_setup_endpoint(monkeypatch, asgi):
    from conftest import load_index
    monkeypatch.setenv("WEBHOOK_SECRET", "k1"); monkeypatch.setattr("bot.TOKEN", "x", raising=False)
    idx = load_index("idx")
    calls = []
    monkeypatch.setattr(idx.bot, "api", lambda m, **p: calls.append((m, p)) or {"ok": True})
    assert asgi(idx.app, query=b"setup=wrong")["status"] == 403
    r = asgi(idx.app, query=b"setup=k1")
    assert r["status"] == 200
    assert calls[0][0] == "setWebhook" and calls[0][1]["url"] == "https://yozuv-bot.vercel.app/api"
    assert calls[0][1]["secret_token"] == "k1"


def test_setup_rejects_bad_secret_characters(monkeypatch, asgi):
    from conftest import load_index
    monkeypatch.setenv("WEBHOOK_SECRET", "abc*def")
    idx = load_index("idx2")
    calls = []
    monkeypatch.setattr(idx.bot, "api", lambda m, **p: calls.append(m) or {"ok": True})
    r = asgi(idx.app, query=b"setup=abc*def")
    assert r["status"] == 400 and b"only letters" in r["body"]
    assert calls == []


def test_webhook_checks_secret_and_handles_update(monkeypatch, asgi):
    from conftest import load_index
    monkeypatch.setenv("WEBHOOK_SECRET", "k3")
    idx = load_index("idx3")
    seen = []
    monkeypatch.setattr(idx.bot, "handle", seen.append)
    update = {"update_id": 1, "message": {"message_id": 1, "chat": {"id": 1}, "text": "salom"}}
    assert asgi(idx.app, "POST", body=update)["status"] == 403
    r = asgi(idx.app, "POST", body=update, headers=[(b"x-telegram-bot-api-secret-token", b"k3")])
    assert r["status"] == 200 and seen == [update]
    assert asgi(idx.app)["body"] == b"yozuv bot is running"


def test_profile_texts_fit_telegram_limits():
    for lang, p in bot.PROFILE.items():
        assert len(p["name"]) <= 64 and len(p["description"]) <= 512 and len(p["short"]) <= 120, lang
        assert all(len(d) <= 256 for _, d in p["commands"])


def test_configure_profile_sets_every_language():
    f = Fake()
    out = bot.configure_profile(f.api)
    assert set(out) == {"default", "ru", "en", "menu_button"}
    methods = [m for m, _ in f.calls]
    assert methods.count("setMyDescription") == 3 and methods.count("setMyCommands") == 3
    assert {p.get("language_code") for m, p in f.calls} == {None, "ru", "en"}


def test_app_button_in_private_chats_only():
    f = Fake()
    bot.handle({"message": {"message_id": 1, "chat": {"id": 1, "type": "private"}, "text": "/start"}}, f.api)
    bot.handle({"message": {"message_id": 2, "chat": {"id": 1, "type": "private"}, "text": "/app"}}, f.api)
    bot.handle({"message": {"message_id": 3, "chat": {"id": -5, "type": "group"}, "text": "/app@yozuvbot"}}, f.api)
    (_, start), (_, app), (_, group) = f.calls
    url = start["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"]
    assert url == bot.APP_URL and url.startswith("https://")
    assert app["reply_markup"] == start["reply_markup"]
    assert "reply_markup" not in group and bot.APP_URL in group["text"]


def test_menu_button_opens_the_app():
    f = Fake()
    out = bot.configure_profile(f.api)
    assert out["menu_button"] is True
    (m, p), = [c for c in f.calls if c[0] == "setChatMenuButton"]
    assert p["menu_button"] == {"type": "web_app", "text": "Ilova", "web_app": {"url": bot.APP_URL}}


def _msg(text, chat_type="private", lang=None, **extra):
    m = {"message_id": 7, "chat": {"id": 1, "type": chat_type}, "text": text, **extra}
    if lang:
        m["from"] = {"id": 2, "language_code": lang}
    return {"message": m}


def test_text_already_in_new_alphabet_offers_buttons():
    f = Fake()
    bot.handle(_msg("Özbekiston şahri"), f.api)
    m, p = f.calls[0]
    assert p["text"] == bot.TEXTS["uz"]["already"]
    assert [b["callback_data"] for b in p["reply_markup"]["inline_keyboard"][0]] == ["to:new", "to:latin", "to:cyrillic"]


def test_replies_in_users_language():
    f = Fake()
    bot.handle(_msg("/start", lang="ru"), f.api)
    bot.handle(_msg("Toshkent", lang="en"), f.api)
    assert f.calls[0][1]["text"].startswith("Здравствуйте")
    assert f.calls[1][1]["reply_markup"]["inline_keyboard"][0][2]["text"] == "Cyrillic"


def test_groups_answer_commands_only():
    f = Fake()
    bot.handle(_msg("Toshkent shahri", chat_type="group"), f.api)
    assert f.calls == []
    replied = {"message_id": 3, "chat": {"id": 1}, "text": "Oʻzbekiston"}
    bot.handle(_msg("/kirill@yozuvbot", chat_type="group", reply_to_message=replied), f.api)
    (m, p), = f.calls
    assert p["text"] == "Ўзбекистон" and p["reply_to_message_id"] == 3


def test_command_with_text_and_usage_hint():
    f = Fake()
    bot.handle(_msg("/lotin Özbekiston şahri"), f.api)
    bot.handle(_msg("/kirill"), f.api)
    assert f.calls[0][1]["text"] == "Oʻzbekiston shahri"
    assert "/kirill" in f.calls[1][1]["text"]


def test_callback_on_command_reply_strips_command_and_skips_same_script():
    f = Fake()
    upd = {"callback_query": {"id": "q", "data": "to:cyrillic", "message": {
        "message_id": 9, "chat": {"id": 1}, "reply_to_message": {"text": "/lotin Özbekiston"},
        "reply_markup": bot.keyboard("latin")}}}
    bot.handle(upd, f.api)
    assert f.calls[0][1]["text"] == "Ўзбекистон"
    f2 = Fake()
    upd["callback_query"]["message"]["reply_markup"] = bot.keyboard("cyrillic")
    bot.handle(upd, f2.api)
    assert [m for m, _ in f2.calls] == ["answerCallbackQuery"]          # no "message is not modified" error


def test_photo_caption_is_converted():
    f = Fake()
    bot.handle({"message": {"message_id": 4, "chat": {"id": 1, "type": "private"}, "photo": [{}],
                            "caption": "Toshkent shahri"}}, f.api)
    assert f.calls[0][1]["text"] == "Toşkent şahri"


def test_review_note_names_the_words():
    f = Fake()
    bot.handle(_msg("Щётка ва тош"), f.api)
    assert "«Щётка»" in f.calls[0][1]["text"]


def test_file_buttons_convert_the_original_again():
    f = Fake()
    original = {"message_id": 2, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "a_yangi.txt", "file_size": 9}}
    upd = {"callback_query": {"id": "q", "data": "f:cyrillic", "message": {"message_id": 8, "chat": {"id": 1},
                                                                          "reply_to_message": original}}}
    bot.handle(upd, f.api, f.upload, lambda fid, api: "Toshkent".encode())
    m, p = f.calls[-1]
    assert m == "sendDocument" and p["filename"] == "a_kirill.txt" and p["data"].decode() == "Тошкент"
    assert '"f:cyrillic"' in p["reply_markup"]


def test_text_file_encodings():
    assert bot.decode_text("Тошкент".encode("utf-16")) == "Тошкент"
    assert bot.decode_text("Тошкент".encode("cp1251")) == "Тошкент"
    assert bot.decode_text("\ufeffshahar".encode("utf-8")) == "shahar"


def test_damaged_docx_gets_an_answer():
    f = Fake()
    msg = {"message_id": 3, "chat": {"id": 1, "type": "private"},
           "document": {"file_id": "x", "file_name": "b.docx", "file_size": 10}}
    bot.handle({"message": msg}, f.api, f.upload, lambda fid, api: b"not a zip")
    assert f.calls[-1][1]["text"] == bot.TEXTS["uz"]["bad_file"]


def test_long_text_splits_at_spaces_without_losing_words():
    text = ("soʻz " * 2000).strip()
    parts = list(bot.chunks(bot.convert(text, "new").text))
    assert len(parts) > 1 and all(len(p) <= bot.LIMIT for p in parts)
    assert " ".join(parts).split() == bot.convert(text, "new").text.split()
