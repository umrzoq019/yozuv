<!-- Source of README.uz.md, in the 1995 Latin alphabet. Edit this file, then run: python tools/make_readme_uz.py -->
<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="280"></p>

# yozuv: kirill, lotin va yangi alifbo

Oʻzbekcha matnni kirill, 1995-yilgi lotin [[(Oʻ Gʻ Sh Ch)]] va 2027-yilgi yangi alifbo (Ö Ğ Ş Ç) orasida oʻgiradigan bepul va ochiq kodli vosita. Yangi alifbo 2027-yil 22-apreldan kuchga kiradi (OʻRQ-1184-son qonun). Saytlar, ilovalar va maʼlumotlar bazalarida matn yillar davomida uchala koʻrinishda boʻladi: yozuv ular orasida oʻgiradi, qidiruv va saralashda esa ularni bir xil soʻz deb biladi.

**[Onlayn sinab koʻring](https://yozuv-bot.vercel.app)** · [Telegram bot](https://t.me/yozuv_official_bot) · [[[English](README.md)]] · [[[Русский](README.ru.md)]]

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="yozuv" width="720"></p>

## Qayerdan olish mumkin

- **Sayt:** [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app). Hech narsa oʻrnatish shart emas.
- **Windows, macOS, Linux:** [oʻrnatish fayllari](https://github.com/umrzoq019/yozuv/releases/latest).
- **Android klaviaturasi:** [yozuv-keyboard.apk](https://github.com/umrzoq019/yozuv/releases/latest/download/yozuv-keyboard.apk).
- **iPhone, iPad:** [veb-ilova](https://yozuv-bot.vercel.app/app/), soʻng «Bosh ekranga qoʻshish».
- **Brauzer kengaytmasi** (Chrome, Edge, Yandex, Opera, Brave): [zip fayl](https://github.com/umrzoq019/yozuv/releases/latest).
- **Microsoft Word:** [yozuv-bot.vercel.app/word](https://yozuv-bot.vercel.app/word/).
- **Telegram:** [@yozuv_official_bot](https://t.me/yozuv_official_bot).
- **AI yordamchilar** (Claude, ChatGPT, Cursor, VS Code): MCP server manzili `https://yozuv-bot.vercel.app/mcp`.

## Eskicha yozing, yangicha chiqadi

Kompyuter ilovasi, Android klaviaturasi va brauzer kengaytmasi telefon klaviaturasi kabi tuzatadi:

- Soʻz aniq oʻzbekcha boʻlsa (`shahar`), boʻsh joy bosilmasdanoq tuzatiladi. Boshqa soʻzlar boʻsh joydan keyin tuzatiladi.
- Darhol Backspace bossangiz, yozganingiz qaytadi va oʻsha joyda qoladi.
- Xatoni tuzatsangiz yoki soʻzni boshqa joyda yozsangiz, yana tuzatiladi.
- Tuzatilgan harfni oʻchirib, eskicha qayta yozsangiz, tegilmaydi.

## Fayllar

Word, PowerPoint, Excel, OpenDocument, PDF (faqat matni), `.txt`, `.srt`, `.md`, `.csv`. Office fayllarida format saqlanadi, Excel formulalari oʻzgarmaydi.

Sayt, ilovalar, klaviatura, kengaytma va Word qoʻshimchasi matnni qurilmangizning oʻzida oʻgiradi. Telegram bot, API va onlayn MCP server serverda ishlaydi, lekin matnni saqlamaydi.

## Dasturchilar uchun

```bash
pip install yozuv        # yoki: npm install yozuv
```

```python
import yozuv
yozuv.to_new("Ўзбекистон, Тошкент шаҳри")     # 'Özbekiston, Toşkent şahri'
yozuv.to_cyrillic("Oʻzbekiston")             # 'Ўзбекистон'
yozuv.search_key("shahar") == yozuv.search_key("шаҳар") == yozuv.search_key("şahar")   # True
sorted(["çoy", "şahar", "sabzi", "özbek"], key=yozuv.sort_key)   # yangi alifbo tartibida
```

```js
import { toNew, toCyrillic, compare } from "yozuv";
toNew("Oʻzbekiston");                         // "Özbekiston"
```

Python va JavaScript bir xil qoidalar va bir xil testlarga ega. Oʻzbek tili korpusidagi 6,6 million soʻzda sinalgan; batafsil: [README.md](README.md#quality).

## Hissa qoʻshing

Notoʻgʻri oʻgirilgan soʻz topdingizmi? [Xabar bering](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml) yoki soʻzni `tests/vectors.json` fayliga qoʻshing: Python va JavaScript testlari shu faylni oʻqiydi. Batafsil: [CONTRIBUTING.md](CONTRIBUTING.md).

Loyiha foydali boʻlsa, GitHub’da ⭐ bosing: boshqalar ham topishiga yordam beradi.

## Litsenziya

MIT. Muallif: Umrzoq Primqulov. Claude (Anthropic) yordamida yaratilgan.
