// Interface text. Uzbek is written once in the 1995 Latin alphabet; the new-alphabet and
// Cyrillic versions are made by yozuv itself, so the site's own text always follows its rules.
import { toNew, toCyrillic } from "/yozuv/index.js";

const UZ = {
  name_new: "Yangi alifbo",
  name_latin: "Lotin, 1995",
  name_cyrillic: "Kirill",
  same_source: "Matningiz shu yozuvda",
  file_which: "Fayllar qaysi yozuvga oʻgirilsin?",
  settings: "Sozlamalar",
  attention: "Eʼtibor bering",
  fix_src: "Matnda tuzatish",
  new_letters: "Yangi harflar oltin rangda",
  more: "Yana",
  in_label: "Matningiz",
  lang_name: "Oʻzbekcha",
  detect_cyrillic: "Kirill yozuvi aniqlandi",
  detect_latin: "Lotin (1995) yozuvi aniqlandi",
  detect_new: "Yangi alifbo aniqlandi",
  detect_mixed: "Aralash matn: har bir soʻz alohida oʻgiriladi",
  to_label: "Qaysi yozuvga",
  sub_new: "yangi alifbo, 2027",
  sub_latin: "lotin, 1995",
  sub_cyrillic: "kirill",
  placeholder: "Istalgan yozuvda yozing yoki joylang: Ўзбекистон, Oʻzbekiston, Özbekiston… Faylni shu yerga tashlasangiz ham boʻladi.",
  out_empty: "Natija shu yerda chiqadi",
  keys: "Klaviaturada yoʻq harflar",
  file: "Fayl",
  file_hint: "Word (.docx), PowerPoint (.pptx), Excel (.xlsx), OpenDocument (.odt, .odp), PDF, .txt, .srt, .md, .csv. Fayl brauzerdan chiqmaydi.",
  clear: "Tozalash",
  copy: "Nusxalash",
  copied: "Nusxa olindi",
  copy_hint: "Ctrl + Enter: natijadan nusxa olish",
  download: "Yuklab olish",
  share: "Havola",
  share_copied: "Havola nusxalandi. Matn havolaning ichida: serverga yuborilmaydi.",
  share_long: "Matn havola uchun juda uzun. Faylni yuklab oling.",
  history: "Tarix",
  history_empty: "Hali hech narsa yoʻq. Tarix faqat shu qurilmada saqlanadi.",
  history_clear: "Tarixni tozalash",
  view_text: "Matn",
  view_sentences: "Jumlama-jumla",
  apostrophe: "Tutuq va oʻ, gʻ belgisi",
  ap_unicode: "ʻ ʼ (tavsiya etiladi)",
  ap_word: "‘ ’ (Word)",
  ap_plain: "' (klaviaturadagi oddiy belgi)",
  review: "Tekshirib koʻring",
  review_note: "Bu soʻzlar natijada belgilangan.",
  fix: "Tuzatish",
  kept: "Chet soʻz, nom yoki havola: yozilganicha qoldi",
  ambiguous: "Ikki xil yozilishi mumkin: tekshiring",
  mixed_script: "Soʻzda kirill va lotin harflari aralash (koʻrinishi bir xil harf)",
  report: "Xato haqida xabar berish",
  counts: "{0} belgi · {1} soʻz",
  took: "{0} ms",
  img_reading: "Rasmdagi matn oʻqilmoqda…",
  img_done: "Rasmdagi matn olindi. Xatolarini tekshiring.",
  saved_to: "Saqlandi: {0}",
  img_empty: "Rasmda matn topilmadi.",
  pdf_reading: "PDF oʻqilmoqda…",
  pdf_done: "PDF matni olindi ({0} sahifa). Rasm koʻrinishidagi (skanerlangan) sahifalardan matn olinmaydi.",
  pdf_empty: "PDF ichida matn topilmadi: skanerlangan boʻlishi mumkin.",
  file_done: "{0}: {1} ta qator yoki paragraf oʻzgardi, yuklab olindi",
  file_same: "{0}: oʻzgaradigan matn yoʻq, yuklab olindi",
  file_bad_pptx: "Bu PowerPoint (.pptx) fayl emas yoki buzilgan.",
  file_bad_docx: "Bu Word (.docx) fayl emas yoki buzilgan. Eski .doc faylni Wordda .docx qilib saqlang.",
  file_unsupported: "Bu fayl turi oʻgirilmaydi. Word (.docx), PowerPoint (.pptx), Excel (.xlsx), PDF, rasm, .txt, .srt, .md yoki .csv tanlang.",
  file_failed: "{0}: oʻgirib boʻlmadi",
  print_title: "yozuv natijasi",
  paste: "Joylash",
  paste_fail: "Brauzer ruxsat bermadi: Ctrl + V bosing.",
  file_bad_odf: "Bu fayl OpenDocument hujjati emas yoki buzilgan.",
  file_bad_xlsx: "Bu Excel (.xlsx) fayl emas yoki buzilgan.",
  preview_title: "Koʻrib chiqing: {0}",
  preview_download: "Yuklab olish",
  preview_cancel: "Bekor qilish",
  preview_more: "… yana {0} qator",
  preview_empty: "Faylda oʻgiriladigan matn topilmadi.",
  tab_text: "Matn",
  tab_file: "Fayl",
  drop_title: "Faylni shu yerga tashlang",
  file_choose: "Fayl tanlash",
  keep_label: "Oʻzgartirilmaydigan soʻzlar",
  keep_ph: "masalan: Shaxzod, Sharp",
  tab_typing: "Yozayotganda",
  typing_on: "Yozayotganda tuzatish",
  typing_note: "Istalgan dasturda soʻzni yozib, boʻsh joy bosing. Darhol Backspace bossangiz, yozganingiz qaytadi.",
  typing_off: "Oʻchirilgan.",
  typing_counts: "Yoqilgan. {0} soʻz koʻrildi, {1} tasi tuzatildi.",
  typing_blocked: "Klaviaturani kuzatib boʻlmadi. macOS: Accessibility ruxsatini bering. Linux: X11 kerak.",
  never_ph: "Masalan: Shirin",
  never_add: "Qoʻshish",
  never_title: "Tuzatilmaydigan soʻzlar",
  never_empty: "Bir soʻzni ikki marta qaytarsangiz, u shu yerga tushadi.",
  remove: "Olib tashlash",
};

const RU = {
  name_new: "Новый алфавит",
  name_latin: "Латиница, 1995",
  name_cyrillic: "Кириллица",
  same_source: "Ваш текст уже в этой письменности",
  file_which: "В какую письменность перевести файлы?",
  settings: "Настройки",
  attention: "Обратите внимание",
  fix_src: "Исправить в тексте",
  new_letters: "Новые буквы выделены золотым",
  more: "Ещё",
  in_label: "Ваш текст",
  lang_name: "Русский",
  detect_cyrillic: "Определена кириллица",
  detect_latin: "Определена латиница 1995 года",
  detect_new: "Определён новый алфавит",
  detect_mixed: "Смешанный текст: каждое слово переводится отдельно",
  to_label: "В какую письменность",
  sub_new: "новый алфавит, 2027",
  sub_latin: "латиница, 1995",
  sub_cyrillic: "кириллица",
  placeholder: "Пишите или вставляйте на любой письменности: Ўзбекистон, Oʻzbekiston, Özbekiston… Можно перетащить файл.",
  out_empty: "Здесь появится результат",
  keys: "Буквы, которых нет на клавиатуре",
  file: "Файл",
  file_hint: "Word (.docx), PowerPoint (.pptx), Excel (.xlsx), OpenDocument (.odt, .odp), PDF, .txt, .srt, .md, .csv. Файл не покидает браузер.",
  clear: "Очистить",
  copy: "Копировать",
  copied: "Скопировано",
  copy_hint: "Ctrl + Enter: скопировать результат",
  download: "Скачать",
  share: "Ссылка",
  share_copied: "Ссылка скопирована. Текст внутри ссылки и на сервер не отправляется.",
  share_long: "Текст слишком длинный для ссылки. Скачайте файл.",
  history: "История",
  history_empty: "Пока пусто. История хранится только на этом устройстве.",
  history_clear: "Очистить историю",
  view_text: "Текст",
  view_sentences: "По предложениям",
  apostrophe: "Знак тутук и oʻ, gʻ",
  ap_unicode: "ʻ ʼ (рекомендуется)",
  ap_word: "‘ ’ (Word)",
  ap_plain: "' (обычный знак с клавиатуры)",
  review: "Проверьте",
  review_note: "Эти слова отмечены в результате.",
  fix: "Исправить",
  kept: "Иностранное слово, имя или ссылка: оставлено как есть",
  ambiguous: "Возможны два написания: проверьте",
  mixed_script: "В слове смешаны кириллица и латиница (похожие буквы)",
  report: "Сообщить об ошибке",
  counts: "{0} знаков · {1} слов",
  took: "{0} мс",
  img_reading: "Читаю текст на изображении…",
  img_done: "Текст с изображения получен. Проверьте ошибки распознавания.",
  saved_to: "Сохранено: {0}",
  img_empty: "На изображении нет текста.",
  pdf_reading: "Читаю PDF…",
  pdf_done: "Текст из PDF получен ({0} стр.). Из сканов текст не извлекается.",
  pdf_empty: "В PDF нет текста: возможно, это скан.",
  file_done: "{0}: изменено строк или абзацев: {1}, файл скачан",
  file_same: "{0}: менять нечего, файл скачан",
  file_bad_pptx: "Это не файл PowerPoint (.pptx) или он повреждён.",
  file_bad_docx: "Это не файл Word (.docx) или он повреждён. Старый .doc сохраните в Word как .docx.",
  file_unsupported: "Этот тип файла не поддерживается. Выберите Word (.docx), PowerPoint (.pptx), Excel (.xlsx), PDF, изображение, .txt, .srt, .md или .csv.",
  file_failed: "{0}: не удалось перевести",
  print_title: "Результат yozuv",
  paste: "Вставить",
  paste_fail: "Браузер не разрешил: нажмите Ctrl + V.",
  file_bad_odf: "Это не документ OpenDocument, или файл повреждён.",
  file_bad_xlsx: "Это не файл Excel (.xlsx) или он повреждён.",
  preview_title: "Проверьте: {0}",
  preview_download: "Скачать",
  preview_cancel: "Отмена",
  preview_more: "… ещё строк: {0}",
  preview_empty: "В файле нет текста для перевода.",
  tab_text: "Текст",
  tab_file: "Файл",
  drop_title: "Перетащите файл сюда",
  file_choose: "Выбрать файл",
  keep_label: "Не изменять эти слова",
  keep_ph: "например: Shaxzod, Sharp",
  tab_typing: "При наборе",
  typing_on: "Исправлять при наборе",
  typing_note: "Напишите слово в любой программе и нажмите пробел. Backspace сразу после этого вернёт набранное.",
  typing_off: "Выключено.",
  typing_counts: "Включено. Просмотрено слов: {0}, исправлено: {1}.",
  typing_blocked: "Не удалось следить за клавиатурой. macOS: разрешите Accessibility. Linux: нужен X11.",
  never_ph: "Например: Shirin",
  never_add: "Добавить",
  never_title: "Слова, которые не исправляются",
  never_empty: "Если дважды отменить исправление слова, оно появится здесь.",
  remove: "Убрать",
};

const EN = {
  name_new: "New alphabet",
  name_latin: "Latin, 1995",
  name_cyrillic: "Cyrillic",
  same_source: "Your text is already in this script",
  file_which: "Convert the files to which script?",
  settings: "Settings",
  attention: "Worth a look",
  fix_src: "Fix in my text",
  new_letters: "New letters shown in gold",
  more: "More",
  in_label: "Your text",
  lang_name: "English",
  detect_cyrillic: "Cyrillic detected",
  detect_latin: "1995 Latin detected",
  detect_new: "New alphabet detected",
  detect_mixed: "Mixed text: each word is converted on its own",
  to_label: "Convert to",
  sub_new: "new alphabet, 2027",
  sub_latin: "Latin, 1995",
  sub_cyrillic: "Cyrillic",
  placeholder: "Type or paste in any script: Ўзбекистон, Oʻzbekiston, Özbekiston… or drop a file here.",
  out_empty: "The result appears here",
  keys: "Letters missing from your keyboard",
  file: "File",
  file_hint: "Word (.docx), PowerPoint (.pptx), Excel (.xlsx), OpenDocument (.odt, .odp), PDF, .txt, .srt, .md, .csv. Files never leave your browser.",
  clear: "Clear",
  copy: "Copy",
  copied: "Copied",
  copy_hint: "Ctrl + Enter copies the result",
  download: "Download",
  share: "Link",
  share_copied: "Link copied. The text is inside the link and is not sent to any server.",
  share_long: "The text is too long for a link. Download a file instead.",
  history: "History",
  history_empty: "Nothing yet. History stays on this device.",
  history_clear: "Clear history",
  view_text: "Text",
  view_sentences: "Sentence by sentence",
  apostrophe: "Tutuq and oʻ, gʻ sign",
  ap_unicode: "ʻ ʼ (recommended)",
  ap_word: "‘ ’ (Word)",
  ap_plain: "' (the plain keyboard mark)",
  review: "Worth checking",
  review_note: "These words are marked in the result.",
  fix: "Fix",
  kept: "Foreign word, name or link: kept as written",
  ambiguous: "Can be written two ways: check it",
  mixed_script: "The word mixes Cyrillic and Latin look-alike letters",
  report: "Report a mistake",
  counts: "{0} characters · {1} words",
  took: "{0} ms",
  img_reading: "Reading the text in the image…",
  img_done: "Text read from the image. Check it for recognition mistakes.",
  saved_to: "Saved: {0}",
  img_empty: "No text found in the image.",
  pdf_reading: "Reading the PDF…",
  pdf_done: "Text taken from the PDF ({0} pages). Scanned pages have no text to take.",
  pdf_empty: "No text in this PDF: it may be scanned.",
  file_done: "{0}: {1} lines or paragraphs changed, downloaded",
  file_same: "{0}: nothing to change, downloaded",
  file_bad_pptx: "This is not a PowerPoint (.pptx) file, or it is damaged.",
  file_bad_docx: "This is not a Word (.docx) file, or it is damaged. Save an old .doc file as .docx in Word.",
  file_unsupported: "This file type cannot be converted. Choose Word (.docx), PowerPoint (.pptx), Excel (.xlsx), PDF, an image, .txt, .srt, .md or .csv.",
  file_failed: "{0}: could not convert",
  print_title: "yozuv result",
  paste: "Paste",
  paste_fail: "The browser did not allow it: press Ctrl + V.",
  file_bad_odf: "This is not an OpenDocument file, or it is damaged.",
  file_bad_xlsx: "This is not an Excel (.xlsx) file, or it is damaged.",
  preview_title: "Preview: {0}",
  preview_download: "Download",
  preview_cancel: "Cancel",
  preview_more: "… {0} more lines",
  preview_empty: "No text to convert in this file.",
  tab_text: "Text",
  tab_file: "File",
  drop_title: "Drop a file here",
  file_choose: "Choose a file",
  keep_label: "Words never to change",
  keep_ph: "e.g. Shaxzod, Sharp",
  tab_typing: "As you type",
  typing_on: "Correct as I type",
  typing_note: "Type a word in any program and press space. Backspace right after brings back what you typed.",
  typing_off: "Off.",
  typing_counts: "On. {0} words seen, {1} corrected.",
  typing_blocked: "Cannot watch the keyboard. macOS: allow Accessibility. Linux: X11 is needed.",
  never_ph: "For example: Shirin",
  never_add: "Add",
  never_title: "Words left as typed",
  never_empty: "Take a correction back twice and the word appears here.",
  remove: "Remove",
};

// Names, keys, file types and marks that stay as written in every script
const KEEP = ["", "o", "g", "PDF", "Word", "docx", "Excel", "xlsx", "SmartScreen", "More", "info", "Run", "anyway", "PowerPoint", "pptx", "txt", "srt", "md", "csv", "zip", "exe", "msi", "dmg", "deb", "rpm", "AppImage",
  "Ctrl", "Enter", "Alt", "Shift", "Y", "Unicode", "Telegram", "Claude", "ChatGPT", "Cursor", "VS", "Code", "Settings", "Connectors",
  "Apps", "Developer", "mode", "Add", "custom", "connector", "yozuv", "MCP", "uv", "Desktop", "Chrome", "Safari", "Edge", "Yandex",
  "Opera", "Brave", "Load", "unpacked", "Install", "app", "Ubuntu", "Debian", "Fedora", "Windows", "macOS", "Linux", "Apple",
  "Silicon", "Intel", "Android", "iPhone", "iPad", "Python", "JavaScript", "PyPI", "npm", "GitHub", "MIT", "inline", "chrome",
  "extensions", "convert_uzbek", "check_uzbek", "uzbek_alphabet", "claude.ai", "Anthropic", "ms", "Microsoft", "yangi", "lotin", "kirill"];
// The marks oʻ gʻ ʻ ʼ ' are what some labels talk about: convert only the text around them
const MARKS = /((?:\b[oOgG])?[ʻʼ‘’'](?![\p{L}]))/u;
const around = (v, fn) => v.split(MARKS).map((part, i) => (i % 2 ? part : fn(part, KEEP))).join("");
const mapAll = (obj, fn) => Object.fromEntries(Object.entries(obj).map(([k, v]) => [k, around(v, fn)]));

// Oʻzbekcha in each script; the language names stay in their own script
export const LANGS = {
  "uz-Latn": { ...UZ },
  "uz": { ...mapAll(UZ, toNew), lang_name: "Özbekça" },
  "uz-Cyrl": { ...mapAll(UZ, toCyrillic), lang_name: "Ўзбекча" },
  "ru": { ...RU },
  "en": { ...EN },
};

/** Add a page's own text: Uzbek in the 1995 Latin alphabet, plus Russian and English. */
export function addStrings(uzLatin, ru, en) {
  Object.assign(LANGS["uz-Latn"], uzLatin);
  Object.assign(LANGS.uz, mapAll(uzLatin, toNew));
  Object.assign(LANGS["uz-Cyrl"], mapAll(uzLatin, toCyrillic));
  Object.assign(LANGS.ru, ru);
  Object.assign(LANGS.en, en);
}

const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch {} },
};

function initial() {
  const hl = new URLSearchParams(location.search).get("hl");      // links like /?hl=ru choose the language
  if (hl && LANGS[hl]) { store.set("yozuv-lang", hl); return hl; }
  const saved = store.get("yozuv-lang");
  if (saved && LANGS[saved]) return saved;
  return "uz-Latn";                                               // Uzbek until the visitor picks another
}

let current = initial();
const listeners = new Set();

export const getLang = () => current;
export function setLang(lang) {
  if (!LANGS[lang] || lang === current) return;
  current = lang;
  store.set("yozuv-lang", lang);
  document.documentElement.lang = lang;
  listeners.forEach((fn) => fn(lang));
}
export const onLang = (fn) => listeners.add(fn);

/** Text for key, with {0}, {1}… filled in. */
export function t(key, ...args) {
  const s = LANGS[current][key] ?? LANGS["uz-Latn"][key] ?? key;
  return s.replace(/\{(\d)\}/g, (_, i) => String(args[+i] ?? ""));
}

/** Fill [data-i] text, [data-i-ph] placeholders and [data-i-title] titles under root. */
export function applyI18n(root = document) {
  root.querySelectorAll("[data-i]").forEach((el) => (el.textContent = t(el.dataset.i)));
  root.querySelectorAll("[data-i-ph]").forEach((el) => (el.placeholder = t(el.dataset.iPh)));
  root.querySelectorAll("[data-i-title]").forEach((el) => (el.title = t(el.dataset.iTitle)));
}

/** A <select> that switches the interface language. */
export function languageSelect() {
  const sel = document.createElement("select");
  sel.className = "yz-lang";
  sel.setAttribute("aria-label", "Til / Язык / Language");
  for (const [code, s] of Object.entries(LANGS)) sel.append(new Option(s.lang_name, code, false, code === current));
  sel.addEventListener("change", () => setLang(sel.value));
  onLang((l) => (sel.value = l));
  return sel;
}

document.documentElement.lang = current;
