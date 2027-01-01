<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="280"></p>

# yozuv: kirill, lotin va yangi alifbo

Özbekça matnni kirill, 1995-yilgi lotin (Oʻ Gʻ Sh Ch) va 2027-yilgi yangi alifbo (Ö Ğ Ş Ç) orasida ögiradigan bepul va oçiq kodli vosita. Yangi alifbo 2027-yil 22-apreldan kuçga kiradi (ÖRQ-1184-son qonun). Saytlar, ilovalar va maʼlumotlar bazalarida matn yillar davomida uçala körinişda böladi: yozuv ular orasida ögiradi, qidiruv va saralaşda esa ularni bir xil söz deb biladi.

**[Onlayn sinab köring](https://yozuv-bot.vercel.app)** · [Telegram bot](https://t.me/yozuv_official_bot) · [English](README.md) · [Русский](README.ru.md)

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="yozuv" width="720"></p>

## Qayerdan oliş mumkin

- **Sayt:** [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app). Heç narsa örnatiş şart emas.
- **Windows, macOS, Linux:** [örnatiş fayllari](https://github.com/umrzoq019/yozuv/releases/latest).
- **Android klaviaturasi:** [yozuv-keyboard.apk](https://github.com/umrzoq019/yozuv/releases/latest/download/yozuv-keyboard.apk).
- **iPhone, iPad:** [veb-ilova](https://yozuv-bot.vercel.app/app/), söng «Boş ekranga qöşiş».
- **Brauzer kengaytmasi** (Chrome, Edge, Yandex, Opera, Brave): [zip fayl](https://github.com/umrzoq019/yozuv/releases/latest).
- **Microsoft Word:** [yozuv-bot.vercel.app/word](https://yozuv-bot.vercel.app/word/).
- **Telegram:** [@yozuv_official_bot](https://t.me/yozuv_official_bot).
- **AI yordamçilar** (Claude, ChatGPT, Cursor, VS Code): MCP server manzili `https://yozuv-bot.vercel.app/mcp`.

## Eskiça yozing, yangiça çiqadi

Kompyuter ilovasi, Android klaviaturasi va brauzer kengaytmasi telefon klaviaturasi kabi tuzatadi:

- Söz aniq özbekça bölsa (`shahar`), böş joy bosilmasdanoq tuzatiladi. Boşqa sözlar böş joydan keyin tuzatiladi.
- Darhol Backspace bossangiz, yozganingiz qaytadi va öşa joyda qoladi.
- Xatoni tuzatsangiz yoki sözni boşqa joyda yozsangiz, yana tuzatiladi.
- Tuzatilgan harfni öçirib, eskiça qayta yozsangiz, tegilmaydi.

## Fayllar

Word, PowerPoint, Excel, OpenDocument, PDF (faqat matni), `.txt`, `.srt`, `.md`, `.csv`. Office fayllarida format saqlanadi, Excel formulalari özgarmaydi.

Sayt, ilovalar, klaviatura, kengaytma va Word qöşimçasi matnni qurilmangizning özida ögiradi. Telegram bot, API va onlayn MCP server serverda işlaydi, lekin matnni saqlamaydi.

## Dasturçilar uçun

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

Python va JavaScript bir xil qoidalar va bir xil testlarga ega. Özbek tili korpusidagi 6,6 million sözda sinalgan; batafsil: [README.md](README.md#quality).

## Hissa qöşing

Notöğri ögirilgan söz topdingizmi? [Xabar bering](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml) yoki sözni `tests/vectors.json` fayliga qöşing: Python va JavaScript testlari şu faylni öqiydi. Batafsil: [CONTRIBUTING.md](CONTRIBUTING.md).

Loyiha foydali bölsa, GitHub’da ⭐ bosing: boşqalar ham topişiga yordam beradi.

## Litsenziya

MIT. Muallif: Umrzoq Primqulov. Claude (Anthropic) yordamida yaratilgan.
