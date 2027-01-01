# Chrome Web Store and Edge Add-ons listing

Upload `yozuv-extension-<version>.zip` from the GitHub release. Images are in this folder
(regenerate with `python tools/store/make_assets.py`).

| Field | Value |
|---|---|
| Category | Productivity (Chrome) / Productivity (Edge) |
| Languages | Uzbek, Russian, English (the extension carries all three) |
| Screenshots (1280×800) | `screenshot-1.png`, `screenshot-2.png`, `screenshot-3.png` |
| Small promo tile (440×280) | `promo-440x280.png` |
| Store icon (128×128) | `extension/icons/icon-128.png` |
| Homepage | https://yozuv-bot.vercel.app |
| Support | https://github.com/umrzoq019/yozuv/issues |
| Privacy policy | https://yozuv-bot.vercel.app/privacy/ |

The name and short description come from the extension itself (`extension/_locales/*/messages.json`).

## Detailed description

### Özbekça (yangi alifbo)

yozuv istalgan saytdagi özbekça matnni bir zumda ögiradi: kirill, 1995-yilgi lotin va 2027-yilgi yangi alifbo (Ö Ğ Ş Ç) orasida.

Qanday işlaydi
• Matnni belgilang, siçqonçaning öng tugmasini bosing va yozuvni tanlang yoki Alt+Shift+Y ni bosing.
• Poçta, hujjat, ijtimoiy tarmoq kabi yoziş maydonlarida matn şu joyning özida almaştiriladi.
• Oddiy sahifadagi matn ögirilgan holda nusxalanadi.
• Kengaytma tugmasi tezkor ögirgiçni oçadi.
• Ixtiyoriy: yozayotganda ögiriş. Eski yozuvdagi sözni (shahar) tugatsangiz, u yangi alifboga (şahar) almaşadi; Darhol Backspace bossangiz, yozganingiz qaytadi. Aniq özbekça sözlar boş joy kutmaydi.

Nega yozuv
• Aniq: 6,6 million sözli özbek korpusida sinalgan; ChatGPT, Chrome, iPhone kabi nomlar va havolalar özgartirilmaydi.
• Xavfsiz: matn heç qayerga yuborilmaydi, faqat siz söraganingizda va faqat oçiq sahifada işlaydi.
• Bepul va oçiq kodli, çeklovsiz.

Sayt, telefon va kompyuter ilovalari, Word qöşimçasi va Telegram bot: yozuv-bot.vercel.app

### Русский

yozuv мгновенно переводит узбекский текст на любом сайте между кириллицей, латиницей 1995 года и новым алфавитом 2027 года (Ö Ğ Ş Ç).

Как это работает
• Выделите текст, нажмите правую кнопку мыши и выберите письменность — или нажмите Alt+Shift+Y.
• В полях ввода (почта, документы, соцсети) текст заменяется прямо на месте.
• Текст на обычной странице копируется уже переведённым.
• Кнопка расширения открывает быстрый переводчик.
• По желанию: перевод при наборе. Допишите слово в старой записи (shahar) — оно станет новым алфавитом (şahar); Backspace сразу после этого возвращает ваше слово. Точно узбекские слова не ждут пробела.

Почему yozuv
• Точно: проверено на корпусе узбекского языка из 6,6 млн слов; названия вроде ChatGPT, Chrome, iPhone и ссылки не меняются.
• Безопасно: текст никуда не отправляется, расширение работает только по вашей команде и только на открытой странице.
• Бесплатно, с открытым кодом, без ограничений.

Сайт, приложения для телефона и компьютера, надстройка Word и Telegram-бот: yozuv-bot.vercel.app

### English

yozuv converts Uzbek text on any website in an instant: between Cyrillic, the 1995 Latin alphabet and the 2027 alphabet (Ö Ğ Ş Ç).

How it works
• Select text, right-click and pick a script, or press Alt+Shift+Y.
• In text fields (mail, documents, social networks) the text is replaced in place.
• Text on an ordinary page is copied, converted.
• The toolbar button opens a quick converter.
• Optional: convert as you type. Finish a word in the old spelling (shahar) and it becomes the new alphabet (şahar); Backspace right after brings your word back. Words that are certainly Uzbek do not wait for the space.

Why yozuv
• Accurate: tested on a 6.6-million-word Uzbek corpus; names like ChatGPT, Chrome and iPhone, and links, are left as written.
• Private: your text is not sent anywhere; the extension acts only when you ask, and only on the open page.
• Free, open source and unlimited.

Website, phone and computer apps, Word add-in and Telegram bot: yozuv-bot.vercel.app

## Privacy practices (Chrome Web Store form)

**Single purpose:** Convert selected Uzbek text between Cyrillic, the 1995 Latin alphabet and the 2027 alphabet.

**Permission justifications**
- `activeTab`: read the text the user selected on the current tab, only after the user chooses the menu item or presses the shortcut.
- `scripting`: run the conversion code in that tab to read the selection and write the converted text back into the field.
- `contextMenus`: add the "convert" items to the right-click menu.
- `storage`: remember whether the as-you-type mode is on and the sites where the user turned it off.
- Optional host permission `<all_urls>`: asked for only when the user turns on "Convert as I type" in the popup, so a finished word in a text field on any site can be switched to the new alphabet. The word is converted inside the extension; nothing is sent anywhere. Turning the mode off removes the permission.
- Required host permissions: none.
- Remote code: no. All code is in the package.

**Data usage:** the extension collects no user data. Tick nothing in the data categories. Certify that data is not sold, not used for unrelated purposes and not used for creditworthiness or lending.

## Edge Add-ons

The same zip, texts and images work. Edge asks for the same privacy policy URL and a short "notes for certification":
"Select Uzbek text on any page and use the right-click menu or Alt+Shift+Y to convert it. The popup converts typed text. No account or test credentials are needed."
