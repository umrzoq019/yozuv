// The "correct as I type" rules of the desktop app. The app runs this file itself (src/fixer.rs),
// so corrections don't wait for the window's web view, which the system slows down when hidden.
import { convert } from "./yozuv/index.js";

const AP_CLASS = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b";
const OLD = new RegExp(`sh|ch|[oOgG][${AP_CLASS}]`, "i");
const ORDINAL = new RegExp(`^\\d+-(?:chi|chisi|chidan|chiga|chida|chinchi|o[${AP_CLASS}]rin)$`, "i");
const BARE_TRIM = new RegExp(`^[-\u2018'\`\u00b4\u02b9\u2032\u201b«“"]+|[-\u2019'\`\u00b4\u02b9\u2032\u201b»”"]+$`, "g");
const AP_ALL = new RegExp(`[${AP_CLASS}]`, "g");
const TLD = "(?:com|org|net|uz|ru|io|dev|app|me|ai|edu|gov|info|biz|co|uk|de|kz|kg|tj|tm|az|tr|tv|gg|cc|ly|xyz|tech|site|online)";
const PROTECT = new RegExp(
  `(?:https?:\\/\\/|www\\.)\\S+|[\\w.+-]+@[\\w-]+\\.[\\w.-]+|(?<!\\w)@\\w+|\`[^\`]*\`` +
  `|(?<![A-Za-z0-9._/-])(?:[A-Za-z0-9-]+\\.)+(?:[a-z]{2,24}\\/[^\\s<>")\\]]*|${TLD}(?![A-Za-z0-9_-]))` +
  `|(?<![A-Za-z0-9_])[A-Za-z0-9_-]+(?:\\.[A-Za-z0-9_-]+)*\\.(?:sh|bash|zsh|fish|csh|patch|chm|cshtml|shtml)(?![A-Za-z0-9_-])`,
  "gu"
);

// Beginnings that only Uzbek words have: these are corrected without waiting for a space
const SURE = "shahar shaharlik boshqa boshla yaxshi yoshlar ishla ishchi ishonch tushun tushlik mashina achchiq ochiq kichik kecha kechir kechqurun uchun uchrash qancha nechta necha shuning shunday shunaqa shoshil chiroyli choyxona toshkent qishloq yaxshilik boshqacha o'zbek o'qituvchi o'quvchi o'qish o'tgan o'rta o'ylay o'rgan so'ng so'z yo'q yo'l qo'sh do'st to'g'ri to'liq bo'ladi bo'lgan bo'lsa ko'p ko'r ko'cha g'alaba g'isht tog'lar yomg'ir chiqdi chiqar chiqib chiqish chiqad qishki qishda yaxshiroq yashash yashay yoshi yoshda boshqar boshlan boshlad boshlay ishlat ishlab ishlay ishxona ishtirok shifokor shifoxona shirinlik shoshma shoshilinch shunchaki shuningdek shuncha shular shunga shundan qachon qanchalik nechanchi kechagi kechasi kechik kechqurungi uchrashuv uchinchi uchtasi ochildi ochib ochish achinar chiroq chaqir chaqaloq choynak chorshanba chegara cheklov chindan chidam ichida ichidagi ichimlik tushunar tushundim tushunch tushirish yaqinlashish mashhur mashg'ulot shanba shaxsiy shaxsan shijoat shikoyat shubha sharoit sharofat shukur pishiq pishir qoshiq qarshi qarshilik yoshlik bahsh baxsh keyingi teshik tashqari tashlab tashkil tashrif tashakkur boshqaruv boshliq boshlang'ich eshik eshit ishonarli kichkina uzoqlash o'zim o'zing o'zi o'ziga o'zbekcha o'zbekiston o'qidim o'qiyman o'quv o'ynash o'ylab o'yladim o'rin o'rtoq o'rgat o'tkaz o'tirib o'lcha o'sha o'shanda bo'yicha bo'lib bo'ldi bo'lish bo'yi ko'rdim ko'rib ko'rish ko'rsat ko'pchilik ko'nglim ko'chir so'ra so'radi so'roq qo'ng'iroq qo'llab qo'rq qo'shimcha qo'shni to'lov to'plam to'xta to'kil yo'qot yo'llanma do'kon do'stim g'oya g'ayrat g'azab og'ir og'riq sog'lom sog'liq sog'inch tug'ilgan yig'ilish".split(" ");
export const isSure = (word) => SURE.some((stem) => ignoreKey(word).startsWith(stem));

export function ignoreKey(word) {
  return word.replace(BARE_TRIM, "").toLowerCase().replace(AP_ALL, "'");
}

// `converted` is the word as the library writes it in its sentence (context keeps English words)
export function correction(word, converted) {
  const bare = word.replace(BARE_TRIM, "");
  if (!bare || !OLD.test(bare) || /[\u0400-\u04FF@/\\_]/.test(word)) return null;
  if (/\d/.test(bare) && !ORDINAL.test(bare)) return null;
  const out = converted ?? convert(word, "new").text;
  return out !== word ? out : null;
}

const TOKEN = new RegExp(`[\\p{L}\\p{M}\\p{N}${AP_CLASS}-]+`, "gu");


/** `text` as typed, with its finished (or certain) old-spelling words in the 2027 alphabet. */
export function fix(text, ignored = []) {
  // convert the whole stretch once, then take each word from it: neighbours decide English or Uzbek
  const typed = [...text.matchAll(TOKEN)];
  const converted = convert(text, "new").text.match(TOKEN) || [];
  const inContext = new Map(typed.length === converted.length ? typed.map((m, i) => [m.index, converted[i]]) : []);
  const never = new Set(ignored.map(ignoreKey));
  const spans = [...text.matchAll(PROTECT)].map((m) => [m.index, m.index + m[0].length]);
  const isProt = (s, e) => spans.some(([ps, pe]) => (ps <= s && s < pe) || (ps < e && e <= pe));
  return text.replace(TOKEN, (w, offset) => {
    const end = offset + w.length;
    const prev = offset > 0 ? text[offset - 1] : "";
    const next = end < text.length ? text[end] : "";
    if (isProt(offset, end) || /[@/\\_]/.test(prev) || /[@/\\_]/.test(next) || never.has(ignoreKey(w)) || (!next && !isSure(w))) return w;
    return correction(w, inContext.get(offset)) ?? w;
  });
}
