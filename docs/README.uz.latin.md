<!-- Source of README.uz.md, in the 1995 Latin alphabet. Edit this file, then run: python tools/make_readme_uz.py -->
<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="280"></p>

# yozuv: kirill, lotin va yangi alifbo

Oʻzbekcha matnni kirill, 1995-yilgi lotin [[(Oʻ Gʻ Sh Ch)]] va 2027-yilgi yangi alifbo (Ö Ğ Ş Ç) orasida oʻgiradigan bepul va ochiq kodli vosita. Yangi alifbo 2027-yil 22-apreldan kuchga kiradi (OʻRQ-1184-son qonun). Saytlar, ilovalar va maʼlumotlar bazalarida matn yillar davomida uchala koʻrinishda boʻladi: yozuv ular orasida oʻgiradi, qidiruv va saralashda esa ularni bir xil soʻz deb biladi.

**[Onlayn sinab koʻring](https://yozuv-bot.vercel.app)** · [Telegram bot](https://t.me/yozuv_official_bot) · [[[English](README.md)]] · [[[Русский](README.ru.md)]]

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="yozuv" width="720"></p>

## Qayerda ishlaydi

- **Sayt:** [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app). Bir marta yozing, uchala yozuvda birdan oʻqing. Word, PDF va matn fayllari, cheklovsiz. Matn brauzerdan chiqmaydi.
- **Telefon va kompyuter ilovalari:** saytdan oʻrnatiladi, internetsiz ishlaydi.
- **Brauzer kengaytmasi** (Chrome, Edge, Yandex, Opera, Brave): matnni belgilab, oʻng tugma yoki [[Alt+Shift+Y]].
- **Microsoft Word:** [yozuv-bot.vercel.app/word](https://yozuv-bot.vercel.app/word/), hujjat formati saqlanadi.
- **Telegram:** [@yozuv_official_bot](https://t.me/yozuv_official_bot), xabarlar, Word va PDF fayllar, guruhlar va inline.
- **AI yordamchilar** (Claude, ChatGPT, Cursor, VS Code): MCP server manzili `https://yozuv-bot.vercel.app/mcp`.
- **Dasturchilar uchun:** Python va JavaScript kutubxonalari, buyruq qatori.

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

Python va JavaScript bir xil qoidalar va bir xil testlarga ega. Oʻzbek tili korpusidagi 6,6 million soʻzda sinalgan; boshqa ochiq kutubxonalar bilan solishtirish: [README.md](README.md#how-it-compares).

## Hissa qoʻshing

Notoʻgʻri oʻgirilgan soʻz topdingizmi? [Xabar bering](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml) yoki soʻzni `tests/vectors.json` fayliga qoʻshing: Python va JavaScript testlari shu faylni oʻqiydi. Batafsil: [CONTRIBUTING.md](CONTRIBUTING.md).

Loyiha foydali boʻlsa, GitHub’da ⭐ bosing: boshqalar ham topishiga yordam beradi.

## Litsenziya

MIT. Muallif: Umrzoq Primqulov. Claude (Anthropic) yordamida yaratilgan.
