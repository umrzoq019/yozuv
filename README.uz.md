<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="280"></p>

# yozuv: kirill, lotin va yangi alifbo

Özbekça matnni kirill, 1995-yilgi lotin (Oʻ Gʻ Sh Ch) va 2027-yilgi yangi alifbo (Ö Ğ Ş Ç) orasida ögiradigan bepul va oçiq kodli vosita. Yangi alifbo 2027-yil 22-apreldan kuçga kiradi (ÖRQ-1184-son qonun). Saytlar, ilovalar va maʼlumotlar bazalarida matn yillar davomida uçala körinişda böladi: yozuv ular orasida ögiradi, qidiruv va saralaşda esa ularni bir xil söz deb biladi.

**[Onlayn sinab köring](https://yozuv-bot.vercel.app)** · [Telegram bot](https://t.me/yozuv_official_bot) · [English](README.md) · [Русский](README.ru.md)

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="yozuv" width="720"></p>

## Qayerda işlaydi

- **Sayt:** [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app). Bir marta yozing, uçala yozuvda birdan öqing. Word, PDF va matn fayllari, çeklovsiz. Matn brauzerdan çiqmaydi.
- **Telefon va kompyuter ilovalari:** saytdan örnatiladi, internetsiz işlaydi.
- **Brauzer kengaytmasi** (Chrome, Edge, Yandex, Opera, Brave): matnni belgilab, öng tugma yoki Alt+Shift+Y.
- **Microsoft Word:** [yozuv-bot.vercel.app/word](https://yozuv-bot.vercel.app/word/), hujjat formati saqlanadi.
- **Telegram:** [@yozuv_official_bot](https://t.me/yozuv_official_bot), xabarlar, Word va PDF fayllar, guruhlar va inline.
- **AI yordamçilar** (Claude, ChatGPT, Cursor, VS Code): MCP server manzili `https://yozuv-bot.vercel.app/mcp`.
- **Dasturçilar uçun:** Python va JavaScript kutubxonalari, buyruq qatori.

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

Python va JavaScript bir xil qoidalar va bir xil testlarga ega. Özbek tili korpusidagi 6,6 million sözda sinalgan; boşqa oçiq kutubxonalar bilan soliştiriş: [README.md](README.md#how-it-compares).

## Hissa qöşing

Notöğri ögirilgan söz topdingizmi? [Xabar bering](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml) yoki sözni `tests/vectors.json` fayliga qöşing: Python va JavaScript testlari şu faylni öqiydi. Batafsil: [CONTRIBUTING.md](CONTRIBUTING.md).

Loyiha foydali bölsa, GitHub’da ⭐ bosing: boşqalar ham topişiga yordam beradi.

## Litsenziya

MIT. Muallif: Umrzoq Primqulov. Claude (Anthropic) yordamida yaratilgan.
