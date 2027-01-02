"""Offline tests: fake Bot API, no network."""
import io
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bot  # noqa: E402


class Fake:
    """Records Bot API calls. picked: the language the chat chose earlier (None = never chose)."""
    def __init__(self, picked="uz"):
        self.calls, self.picked = [], picked
        bot._LANG_CACHE.clear()
    def api(self, method, **p):
        if method == "getMyCommands":   # where the chosen language is kept; not recorded
            return {"ok": True, "result": bot._menu(self.picked) if self.picked else []}
        self.calls.append((method, p)); return {"ok": True}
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
    msg = {"message_id": 4, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "c.exe", "file_size": 10}}
    bot.handle({"message": msg}, f.api, f.upload, lambda *a: b"")
    assert "oʻgira olmayman" in f.calls[0][1]["text"] and "PDF" in f.calls[0][1]["text"]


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
        if not lang:
            assert len(p["name"]) <= 64 and len(p["description"]) <= 512 and len(p["short"]) <= 120
        assert all(len(d) <= 256 for _, d in p["commands"])


def test_configure_profile_sets_every_language():
    f = Fake()
    out = bot.configure_profile(f.api)
    assert set(out) == {"default", "ru", "en", "menu_button"}
    methods = [m for m, _ in f.calls]
    assert methods.count("setMyCommands") == 1 and methods.count("deleteMyCommands") == 2
    # ru/en profiles are cleared, so every Telegram app shows the Uzbek one
    assert all(p["description"] == "" for m, p in f.calls if m == "setMyDescription" and p.get("language_code"))


def test_app_button_in_private_chats_only():
    f = Fake()
    bot.handle({"message": {"message_id": 1, "chat": {"id": 1, "type": "private"}, "text": "/start"}}, f.api)
    bot.handle({"message": {"message_id": 2, "chat": {"id": 1, "type": "private"}, "text": "/app"}}, f.api)
    bot.handle({"message": {"message_id": 3, "chat": {"id": -5, "type": "group"}, "text": "/app@yozuvbot"}}, f.api)
    (_, start), (_, app), (_, group) = f.calls
    url = start["reply_markup"]["inline_keyboard"][-1][0]["web_app"]["url"]
    assert url == bot.APP_URL and url.startswith("https://")
    assert app["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"] == bot.APP_URL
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


def test_uzbek_by_default_whatever_the_telegram_language():
    f = Fake(picked=None)
    bot.handle(_msg("/help", lang="ru"), f.api)
    bot.handle(_msg("Toshkent", lang="en"), f.api)
    assert f.calls[0][1]["text"].startswith("Assalomu alaykum")
    assert f.calls[1][1]["reply_markup"]["inline_keyboard"][0][0]["text"].endswith("Yangi alifbo")


def test_picked_language_is_used():
    f = Fake(picked="ru")
    bot.handle(_msg("/help"), f.api)
    assert f.calls[0][1]["text"].startswith("Здравствуйте")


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


# --- made for people who are not technical -----------------------------------------------------------
def _pdf(text: str | None) -> bytes:
    """A one-page PDF with `text` in Helvetica, or with no text at all (like a scan)."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode() if text else b""
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>stream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % x for x in offsets)
    return out + b"trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)


def test_start_is_short_with_example_and_more_buttons():
    f = Fake()
    bot.handle({"message": {"message_id": 1, "chat": {"id": 1, "type": "private"}, "text": "/start"}}, f.api)
    p = f.calls[0][1]
    assert len(p["text"]) < 500 and "Excel" in p["text"] and "/download" in p["text"]
    first_row = [b["callback_data"] for b in p["reply_markup"]["inline_keyboard"][0]]
    assert first_row == ["demo", "help"]


def test_example_button_shows_a_conversion():
    class WithIds(Fake):
        def api(self, method, **p):
            super().api(method, **p)
            return {"ok": True, "result": {"message_id": 77}}
    f = WithIds()
    bot.handle({"callback_query": {"id": "q", "data": "demo", "message": {"message_id": 3, "chat": {"id": 1}}}}, f.api)
    sent = [p for m, p in f.calls if m == "sendMessage"]
    assert sent[0]["text"].startswith("Ўзбекистон")
    assert sent[1]["text"].startswith("Özbekiston") and sent[1]["reply_to_message_id"] == 77
    assert sent[1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == "to:new"


def test_more_button_sends_the_full_guide():
    f = Fake()
    bot.handle({"callback_query": {"id": "q", "data": "help", "message": {"message_id": 3, "chat": {"id": 1}}}}, f.api)
    assert "PDF" in f.calls[-1][1]["text"] and "{bot}" not in f.calls[-1][1]["text"]


def test_pdf_comes_back_as_word_file():
    from docx import Document
    f = Fake()
    msg = {"message_id": 6, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "hujjat.pdf", "file_size": 900}}
    bot.handle({"message": msg}, f.api, f.upload, lambda *a: _pdf("Toshkent shahri, choy"))
    m, p = f.calls[-1]
    assert m == "sendDocument" and p["filename"] == "hujjat_yangi.docx"
    assert "Toşkent şahri, çoy" in "\n".join(x.text for x in Document(io.BytesIO(p["data"])).paragraphs)
    assert "Word" in p["caption"]


def test_scanned_pdf_and_old_word_get_plain_advice():
    f = Fake()
    scan = {"message_id": 7, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "skan.pdf", "file_size": 500}}
    bot.handle({"message": scan}, f.api, f.upload, lambda *a: _pdf(None))
    assert "skaner" in f.calls[-1][1]["text"]
    doc = {"message_id": 8, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "eski.doc", "file_size": 500}}
    bot.handle({"message": doc}, f.api, f.upload, lambda *a: b"")
    assert ".docx" in f.calls[-1][1]["text"]


def test_photo_and_sticker_are_answered_not_ignored():
    f = Fake()
    bot.handle({"message": {"message_id": 9, "chat": {"id": 1, "type": "private"}, "photo": [{"file_id": "p"}]}}, f.api, f.upload, lambda *a: b"")
    bot.handle({"message": {"message_id": 10, "chat": {"id": 1, "type": "private"}, "sticker": {"file_id": "s"}}}, f.api)
    f.calls = [c for c in f.calls if c[0] == "sendMessage"]
    assert "Rasmda matn topilmadi" in f.calls[0][1]["text"] and "matn yoki fayl" in f.calls[1][1]["text"]
    g = Fake()   # in groups the bot stays quiet
    bot.handle({"message": {"message_id": 11, "chat": {"id": -5, "type": "group"}, "sticker": {"file_id": "s"}}}, g.api)
    assert g.calls == []


def test_first_start_asks_language_then_remembers_it():
    f = Fake(picked=None)
    bot.handle({"message": {"message_id": 1, "chat": {"id": 7, "type": "private"}, "from": {"language_code": "ru"}, "text": "/start"}}, f.api, f.upload)
    assert f.calls[0][1]["reply_markup"] == bot.LANG_BUTTONS
    bot.handle({"callback_query": {"id": "q", "data": "lang:en", "from": {"language_code": "ru"},
                "message": {"message_id": 2, "chat": {"id": 7, "type": "private"}}}}, f.api, f.upload)
    methods = [m for m, _ in f.calls]
    assert ("setMyCommands" in methods) and f.calls[-1][1]["text"] == bot.t("en", "start")
    bot.handle({"message": {"message_id": 3, "chat": {"id": 7, "type": "private"}, "from": {"language_code": "ru"}, "text": "/help"}}, f.api, f.upload)
    assert f.calls[-1][1]["text"].startswith("Hello")


def test_lang_command_shows_picker():
    f = Fake()
    bot.handle({"message": {"message_id": 1, "chat": {"id": 8, "type": "private"}, "from": {}, "text": "/lang"}}, f.api, f.upload)
    assert f.calls[0][1]["reply_markup"] == bot.LANG_BUTTONS


def test_photo_text_is_read_and_converted():
    f = Fake()
    msg = {"message_id": 5, "chat": {"id": 9, "type": "private"}, "from": {}, "photo": [{"file_id": "a"}, {"file_id": "b"}]}
    bot.handle_photo(msg, "b", f.api, lambda fid, api: b"img", "uz", ocr_fn=lambda data: "Тошкент шаҳри")
    texts = [p.get("text") for m, p in f.calls if m == "sendMessage"]
    assert texts[0] == "Тошкент шаҳри" and texts[1].startswith("Toşkent şahri")


def test_channel_post_is_rewritten_keeping_formatting():
    f = Fake()
    text = "Тошкент шаҳри, o'qituvchi https://x.uz/sh"
    post = {"message_id": 4, "chat": {"id": -100, "type": "channel"}, "text": text,
            "entities": [{"type": "bold", "offset": 0, "length": 7}, {"type": "url", "offset": 26, "length": 15}]}
    bot.handle({"channel_post": post}, f.api)
    m, p = f.calls[0]
    assert m == "editMessageText" and p["text"] == "Toşkent şahri, öqituvçi https://x.uz/sh"
    assert p["entities"][0] == {"type": "bold", "offset": 0, "length": 7}
    assert p["text"][p["entities"][1]["offset"]:][:15] == "https://x.uz/sh"


def test_channel_commands_skip_and_unchanged():
    f = Fake()
    bot.handle({"channel_post": {"message_id": 1, "chat": {"id": -1, "type": "channel"}, "text": "/kirill Toshkent",
                "entities": [{"type": "bot_command", "offset": 0, "length": 7}]}}, f.api)
    assert f.calls[0][1]["text"] == "Тошкент" and f.calls[0][1]["entities"] == []
    g = Fake()
    bot.handle({"channel_post": {"message_id": 2, "chat": {"id": -1, "type": "channel"}, "text": "Toshkent #asl"}}, g.api)
    bot.handle({"channel_post": {"message_id": 3, "chat": {"id": -1, "type": "channel"}, "text": "Toşkent"}}, g.api)
    bot.handle({"edited_channel_post": {"message_id": 5, "chat": {"id": -1, "type": "channel"}, "photo": [{}], "caption": "shahar"}}, g.api)
    assert [c[0] for c in g.calls] == ["editMessageCaption"] and g.calls[0][1]["caption"] == "şahar"


A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
P = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'


def _deck(title, bullets, cells):
    """A .pptx with a title, a bulleted list and a table, shaped like PowerPoint writes them."""
    par = lambda text, extra="": f'<a:p>{extra}<a:r><a:rPr lang="uz" b="1"/><a:t>{text}</a:t></a:r></a:p>'
    shape = lambda kind, body: (f'<p:sp><p:nvSpPr><p:nvPr><p:ph type="{kind}"/></p:nvPr></p:nvSpPr>'
                                f'<p:txBody><a:bodyPr/>{body}</p:txBody></p:sp>')
    rows = "".join('<a:tr h="1">' + "".join(f"<a:tc><a:txBody><a:bodyPr/>{par(c)}</a:txBody></a:tc>" for c in row)
                   + "</a:tr>" for row in cells)
    slide = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld {A} {P}><p:cSld><p:spTree>'
             + shape("title", par(title))
             + shape("body", "".join(par(b, '<a:pPr lvl="1"><a:buChar char="•"/></a:pPr>') for b in bullets))
             + f"<p:graphicFrame><a:graphic><a:graphicData><a:tbl>{rows}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"
             + "</p:spTree></p:cSld></p:sld>")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("ppt/presentation.xml", f"<p:presentation {P}/>")
        z.writestr("ppt/slides/slide1.xml", slide)
        z.writestr("ppt/media/image1.png", b"\x89PNG shahar")
    return out.getvalue()


@pytest.mark.parametrize("target, title, bullets, cells, expected, name", [
    ("cyrillic", "Oʻzbekiston shaharlari", ["Toshkent shahri", "Bogʻ va choy"], [["Shahar", "Aholi"], ["Guliston", "100 &amp; &lt;5"]],
     ["Ўзбекистон шаҳарлари", "Тошкент шаҳри", "Боғ ва чой", "Шаҳар", "Аҳоли", "Гулистон", "100 & <5"], "b_kirill.pptx"),
    ("latin", "Ўзбекистон шаҳарлари", ["Тошкент шаҳри", "Боғ ва чой"], [["Шаҳар", "Аҳоли"], ["Гулистон", "100 &amp; &lt;5"]],
     ["Oʻzbekiston shaharlari", "Toshkent shahri", "Bogʻ va choy", "Shahar", "Aholi", "Guliston", "100 & <5"], "b_lotin.pptx"),
])
def test_pptx_smoke_both_directions(target, title, bullets, cells, expected, name):
    deck = _deck(title, bullets, cells)
    f = Fake()
    msg = {"message_id": 3, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "b.pptx", "file_size": len(deck)}}
    bot.handle_document(msg, f.api, f.upload, lambda *a: deck, target)
    sent = f.calls[-1][1]
    assert sent["filename"] == name
    with zipfile.ZipFile(io.BytesIO(sent["data"])) as z, zipfile.ZipFile(io.BytesIO(deck)) as old:
        assert z.namelist() == old.namelist()
        for part in z.namelist():
            if part.endswith(".xml"):
                ElementTree.fromstring(z.read(part))          # still well-formed
        slide = ElementTree.fromstring(z.read("ppt/slides/slide1.xml"))
        ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
        assert [t.text for t in slide.iter(ns + "t")] == expected
        assert len(list(slide.iter(ns + "tc"))) == 4 and len(list(slide.iter(ns + "buChar"))) == 2
        assert all(r.get("b") == "1" for r in slide.iter(ns + "rPr"))
        assert z.read("ppt/media/image1.png") == old.read("ppt/media/image1.png")


def test_xlsx_document():
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    book = io.BytesIO()
    with zipfile.ZipFile(book, "w") as z:
        z.writestr("xl/workbook.xml", f"<workbook {ns}/>")
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}><si><t>shahar</t></si></sst>")
        z.writestr("xl/worksheets/sheet1.xml", f'<worksheet {ns}><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row></sheetData></worksheet>')
    f = Fake()
    msg = {"message_id": 3, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "c.xlsx", "file_size": 10}}
    bot.handle_document(msg, f.api, f.upload, lambda *a: book.getvalue())
    sent = f.calls[-1][1]
    assert sent["filename"] == "c_yangi.xlsx"
    with zipfile.ZipFile(io.BytesIO(sent["data"])) as z:
        assert "şahar" in z.read("xl/sharedStrings.xml").decode()


def test_file_with_nothing_to_convert_says_so():
    deck = _deck("2026", ["100"], [["1", "2"], ["3", "4"]])
    f = Fake()
    msg = {"message_id": 3, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "b.pptx", "file_size": len(deck)}}
    bot.handle_document(msg, f.api, f.upload, lambda *a: deck)
    assert "oʻzgarmadi" in f.calls[-1][1]["caption"]


def test_websocket_is_refused_cleanly():
    import asyncio

    sys.path.insert(0, str(Path(__file__).parent / "api"))
    import index

    sent = []

    async def receive():
        return {"type": "websocket.connect"}

    async def send(message):
        sent.append(message["type"])

    asyncio.run(index.app({"type": "websocket", "path": "/api"}, receive, send))
    assert sent == ["websocket.close"]


RELEASE = [{"tag_name": "v9.9.9", "assets": [
    {"name": n.format(v="9.9.9"), "size": 90_000_000 if k == "appimage" else 10, "browser_download_url": f"https://x/{k}"}
    for k, n in bot.APPS.items()]}]


@pytest.fixture
def release(monkeypatch):
    bot._RELEASE.clear(); bot._FILE_IDS.clear()
    monkeypatch.setattr(bot, "fetch_url", lambda url: __import__("json").dumps(RELEASE).encode() if url == bot.RELEASES_API else b"APP")
    yield
    bot._RELEASE.clear(); bot._FILE_IDS.clear()


def _command(text, kind="private"):
    return {"message": {"message_id": 1, "chat": {"id": 1, "type": kind}, "text": text}}


def _press(data):
    return {"callback_query": {"id": "q", "data": data, "message": {"message_id": 3, "chat": {"id": 1, "type": "private"}}}}


def test_start_and_about_link_the_website_and_github():
    f = Fake()
    bot.handle(_command("/start"), f.api)
    bot.handle(_command("/about"), f.api)
    for _, p in f.calls:
        urls = [b.get("url") for row in p["reply_markup"]["inline_keyboard"] for b in row]
        assert bot.SITE_URL in urls and bot.REPO_URL in urls
    assert "Excel" in f.calls[0][1]["text"] and bot.REPO_URL in f.calls[1][1]["text"]
    assert "github.com/umrzoq019/yozuv" in bot.PROFILE[""]["description"]


def test_download_menu_and_installer_is_uploaded_once(release):
    f = Fake()
    f.upload = lambda m, field, name, data, **p: f.calls.append((m, {"name": name, "data": data})) or {"ok": True, "result": {"document": {"file_id": "F1"}}}
    bot.handle(_command("/download"), f.api)
    data = [b.get("callback_data") for row in f.calls[0][1]["reply_markup"]["inline_keyboard"] for b in row]
    assert "dl:windows" in data and "dl:apk" in data
    bot.handle(_press("dl:windows"), f.api, f.upload)
    assert f.calls[-1][1] == {"name": "yozuv_9.9.9_x64-setup.exe", "data": b"APP"}
    bot.handle(_press("dl:windows"), f.api, f.upload)
    assert f.calls[-1][0] == "sendDocument" and f.calls[-1][1]["document"] == "F1"


def test_download_falls_back_to_a_link(release):
    f = Fake()
    bot.handle(_press("dl:appimage"), f.api, f.upload)          # too large for Telegram
    assert f.calls[-1][0] == "sendMessage" and "https://x/appimage" in f.calls[-1][1]["text"]

    def broken(*a, **k):
        raise OSError
    bot.handle(_press("dl:mac"), f.api, broken)
    assert "https://x/mac" in f.calls[-1][1]["text"]


def test_download_in_a_group_only_links_the_website():
    f = Fake()
    bot.handle(_command("/download", "group"), f.api)
    assert bot.SITE_URL in f.calls[0][1]["text"] and "reply_markup" not in f.calls[0][1]


def test_language_chosen_before_the_menu_changed_is_kept():
    bot._LANG_CACHE.clear()
    calls = []
    old = [{"command": "start", "description": "О боте"}, {"command": "lang", "description": "Язык / Til / Language"}]
    api = lambda m, **p: calls.append((m, p)) or {"ok": True, "result": old}
    assert bot.chosen_lang(5, api) == "ru"
    assert calls[-1][0] == "setMyCommands" and calls[-1][1]["commands"] == bot._menu("ru")
    bot._LANG_CACHE.clear()


def test_share_button_under_start_and_converted_files():
    f = Fake()
    bot.handle(_command("/start"), f.api)
    msg = {"message_id": 2, "chat": {"id": 1}, "document": {"file_id": "x", "file_name": "a.txt", "file_size": 10}}
    bot.handle({"message": msg}, f.api, f.upload, lambda *a: "choy".encode())
    for markup in (f.calls[0][1]["reply_markup"], __import__("json").loads(f.calls[-1][1]["reply_markup"])):
        urls = [b.get("url", "") for row in markup["inline_keyboard"] for b in row]
        share = next(u for u in urls if u.startswith("https://t.me/share/url?"))
        assert bot.BOT_USERNAME in share and "+" not in share
