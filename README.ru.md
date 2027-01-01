<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="280"></p>

# yozuv: кириллица, латиница и новый узбекский алфавит

Бесплатный инструмент с открытым кодом: переводит узбекский текст между кириллицей, латиницей 1995 года (Oʻ Gʻ Sh Ch) и новым алфавитом 2027 года (Ö Ğ Ş Ç). Новый алфавит вступает в силу 22 апреля 2027 года (закон ЗРУ-1184). На сайтах, в приложениях и базах данных текст ещё годы будет во всех трёх формах: yozuv переводит между ними, а в поиске и сортировке считает их одним и тем же словом.

**[Попробовать онлайн](https://yozuv-bot.vercel.app/?hl=ru)** · [Telegram-бот](https://t.me/yozuv_official_bot) · [English](README.md) · [Özbekça](README.uz.md)

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="yozuv" width="720"></p>

## Где взять

- **Сайт:** [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app/?hl=ru). Ничего устанавливать не нужно.
- **Windows, macOS, Linux:** [установочные файлы](https://github.com/umrzoq019/yozuv/releases/latest).
- **Клавиатура для Android:** [yozuv-keyboard.apk](https://github.com/umrzoq019/yozuv/releases/latest/download/yozuv-keyboard.apk).
- **iPhone, iPad:** [веб-приложение](https://yozuv-bot.vercel.app/app/), затем «На экран „Домой“».
- **Расширение для браузера** (Chrome, Edge, Яндекс, Opera, Brave): [zip-файл](https://github.com/umrzoq019/yozuv/releases/latest).
- **Microsoft Word:** [yozuv-bot.vercel.app/word](https://yozuv-bot.vercel.app/word/?hl=ru).
- **Telegram:** [@yozuv_official_bot](https://t.me/yozuv_official_bot).
- **ИИ-ассистенты** (Claude, ChatGPT, Cursor, VS Code): адрес MCP-сервера `https://yozuv-bot.vercel.app/mcp`.

## Пишете по-старому — получаете по-новому

Приложение для компьютера, клавиатура Android и расширение браузера исправляют как клавиатура телефона:

- Если слово точно узбекское (`shahar`), оно исправляется ещё до пробела. Остальные — после пробела.
- Backspace сразу после исправления возвращает ваше слово, и на этом месте оно так и остаётся.
- Исправили опечатку или написали слово в другом месте — оно снова исправляется.
- Стёрли новую букву и набрали старое написание — его не трогают.

## Файлы

Word, PowerPoint, Excel, OpenDocument, PDF (только текст), `.txt`, `.srt`, `.md`, `.csv`. В файлах Office форматирование сохраняется, формулы Excel не меняются.

Сайт, приложения, клавиатура, расширение и надстройка Word переводят текст прямо на вашем устройстве. Telegram-бот, API и онлайн-сервер MCP работают на сервере, но текст не сохраняют.

## Разработчикам

```bash
pip install yozuv        # или: npm install yozuv
```

```python
import yozuv
yozuv.to_new("Ўзбекистон, Тошкент шаҳри")     # 'Özbekiston, Toşkent şahri'
yozuv.to_cyrillic("Oʻzbekiston")             # 'Ўзбекистон'
yozuv.search_key("shahar") == yozuv.search_key("шаҳар") == yozuv.search_key("şahar")   # True
sorted(["çoy", "şahar", "sabzi", "özbek"], key=yozuv.sort_key)   # в порядке нового алфавита
```

```js
import { toNew, toCyrillic, compare } from "yozuv";
toNew("Oʻzbekiston");                         // "Özbekiston"
```

У Python и JavaScript одни и те же правила и одни и те же тесты. Проверено на 6,6 млн слов корпуса узбекского языка; подробности — в [README.md](README.md#quality).

## Как помочь

Нашли слово, которое переводится неправильно? [Сообщите](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml) или добавьте его в `tests/vectors.json`: этот файл читают тесты Python и JavaScript. Подробнее: [CONTRIBUTING.md](CONTRIBUTING.md).

Если проект полезен, поставьте ⭐ на GitHub — так его найдут и другие.

## Лицензия

MIT. Автор: Umrzoq Primqulov. Создано с помощью Claude (Anthropic).
