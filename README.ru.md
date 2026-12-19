<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/logo.png" alt="yozuv" width="280"></p>

# yozuv: кириллица, латиница и новый узбекский алфавит

Бесплатный инструмент с открытым кодом: переводит узбекский текст между кириллицей, латиницей 1995 года (Oʻ Gʻ Sh Ch) и новым алфавитом 2027 года (Ö Ğ Ş Ç). Новый алфавит вступает в силу 22 апреля 2027 года (закон ЗРУ-1184). На сайтах, в приложениях и базах данных текст ещё годы будет во всех трёх формах: yozuv переводит между ними, а в поиске и сортировке считает их одним и тем же словом.

**[Попробовать онлайн](https://yozuv-bot.vercel.app/?hl=ru)** · [Telegram-бот](https://t.me/yozuv_official_bot) · [English](README.md) · [Özbekça](README.uz.md)

<p align="center"><img src="https://raw.githubusercontent.com/umrzoq019/yozuv/main/docs/assets/demo.gif" alt="yozuv" width="720"></p>

## Где работает

- **Сайт:** [yozuv-bot.vercel.app](https://yozuv-bot.vercel.app/?hl=ru). Пишете один раз — читаете сразу во всех трёх письменностях. Файлы Word, PDF и текстовые, без ограничений. Текст не покидает браузер.
- **Приложения для телефона и компьютера:** устанавливаются с сайта, работают без интернета.
- **Расширение для браузера** (Chrome, Edge, Яндекс, Opera, Brave): выделите текст — правая кнопка или Alt+Shift+Y.
- **Microsoft Word:** [yozuv-bot.vercel.app/word](https://yozuv-bot.vercel.app/word/?hl=ru), форматирование сохраняется.
- **Telegram:** [@yozuv_official_bot](https://t.me/yozuv_official_bot) — сообщения, файлы Word и PDF, группы и inline.
- **ИИ-ассистенты** (Claude, ChatGPT, Cursor, VS Code): адрес MCP-сервера `https://yozuv-bot.vercel.app/mcp`.
- **Разработчикам:** библиотеки Python и JavaScript, командная строка.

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

У Python и JavaScript одни и те же правила и одни и те же тесты. Проверено на 6,6 млн слов корпуса узбекского языка; сравнение с другими открытыми библиотеками — в [README.md](README.md#how-it-compares).

## Как помочь

Нашли слово, которое переводится неправильно? [Сообщите](https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml) или добавьте его в `tests/vectors.json`: этот файл читают тесты Python и JavaScript. Подробнее: [CONTRIBUTING.md](CONTRIBUTING.md).

Если проект полезен, поставьте ⭐ на GitHub — так его найдут и другие.

## Лицензия

MIT. Автор: Umrzoq Primqulov. Создано с помощью Claude (Anthropic).
