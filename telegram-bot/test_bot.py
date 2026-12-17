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


def test_setup_endpoint(monkeypatch):
    import importlib.util, threading, urllib.request
    from http.server import HTTPServer
    monkeypatch.setenv("WEBHOOK_SECRET", "k1"); monkeypatch.setattr("bot.TOKEN", "x", raising=False)
    spec = importlib.util.spec_from_file_location("idx", Path(__file__).parent / "api" / "index.py")
    idx = importlib.util.module_from_spec(spec); spec.loader.exec_module(idx)
    calls = []
    monkeypatch.setattr(idx.bot, "api", lambda m, **p: calls.append((m, p)) or {"ok": True})
    srv = HTTPServer(("127.0.0.1", 0), idx.handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}/api"
    try:
        urllib.request.urlopen(base + "?setup=wrong")
        assert False
    except urllib.error.HTTPError as e:
        assert e.code == 403
    urllib.request.urlopen(base + "?setup=k1").read()
    srv.shutdown()
    assert calls[0][0] == "setWebhook" and calls[0][1]["url"].endswith("/api") and calls[0][1]["secret_token"] == "k1"


def test_setup_rejects_bad_secret_characters(monkeypatch):
    import importlib.util, threading, urllib.request
    from http.server import HTTPServer
    monkeypatch.setenv("WEBHOOK_SECRET", "abc*def")
    spec = importlib.util.spec_from_file_location("idx2", Path(__file__).parent / "api" / "index.py")
    idx = importlib.util.module_from_spec(spec); spec.loader.exec_module(idx)
    calls = []
    monkeypatch.setattr(idx.bot, "api", lambda m, **p: calls.append(m) or {"ok": True})
    srv = HTTPServer(("127.0.0.1", 0), idx.handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/api?setup=abc*def")
        assert False
    except urllib.error.HTTPError as e:
        assert e.code == 400 and b"only letters" in e.read()
    srv.shutdown()
    assert calls == []


def test_profile_texts_fit_telegram_limits():
    for lang, p in bot.PROFILE.items():
        assert len(p["name"]) <= 64 and len(p["description"]) <= 512 and len(p["short"]) <= 120, lang
        assert all(len(d) <= 256 for _, d in p["commands"])


def test_configure_profile_sets_every_language():
    f = Fake()
    out = bot.configure_profile(f.api)
    assert set(out) == {"default", "ru", "en"}
    methods = [m for m, _ in f.calls]
    assert methods.count("setMyDescription") == 3 and methods.count("setMyCommands") == 3
    assert {p.get("language_code") for m, p in f.calls} == {None, "ru", "en"}
