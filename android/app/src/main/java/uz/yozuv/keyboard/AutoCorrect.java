package uz.yozuv.keyboard;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;

/** Which finished word to correct, and to what. The same rules as the browser extension's autotype.js. */
final class AutoCorrect {
    private static final Pattern OLD = Pattern.compile("sh|ch|[oOgG]['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b]", Pattern.CASE_INSENSITIVE);
    private static final Pattern SKIP = Pattern.compile("[\u0400-\u04FF@/\\\\_]");
    private static final Pattern DIGIT = Pattern.compile("[0-9]");
    private static final Pattern ORDINAL = Pattern.compile(
        "^[0-9]+-(?:chi|chisi|chidan|chiga|chida|chinchi|o['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b]rin)$",
        Pattern.CASE_INSENSITIVE);
    // Beginnings that only Uzbek words have: these are corrected without waiting for a space
    private static final String[] SURE = "shahar shaharlik boshqa boshla yaxshi yoshlar ishla ishchi ishonch tushun tushlik mashina achchiq ochiq kichik kecha kechir kechqurun uchun uchrash qancha nechta necha shuning shunday shunaqa shoshil chiroyli choyxona toshkent qishloq yaxshilik boshqacha o'zbek o'qituvchi o'quvchi o'qish o'tgan o'rta o'ylay o'rgan so'ng so'z yo'q yo'l qo'sh do'st to'g'ri to'liq bo'ladi bo'lgan bo'lsa ko'p ko'r ko'cha g'alaba g'isht tog'lar yomg'ir chiqdi chiqar chiqib chiqish chiqad qishki qishda yaxshiroq yashash yashay yoshi yoshda boshqar boshlan boshlad boshlay ishlat ishlab ishlay ishxona ishtirok shifokor shifoxona shirinlik shoshma shoshilinch shunchaki shuningdek shuncha shular shunga shundan qachon qanchalik nechanchi kechagi kechasi kechik kechqurungi uchrashuv uchinchi uchtasi ochildi ochib ochish achinar chiroq chaqir chaqaloq choynak chorshanba chegara cheklov chindan chidam ichida ichidagi ichimlik tushunar tushundim tushunch tushirish yaqinlashish mashhur mashg'ulot shanba shaxsiy shaxsan shijoat shikoyat shubha sharoit sharofat shukur pishiq pishir qoshiq qarshi qarshilik yoshlik bahsh baxsh keyingi teshik tashqari tashlab tashkil tashrif tashakkur boshqaruv boshliq boshlang'ich eshik eshit ishonarli kichkina uzoqlash o'zim o'zing o'zi o'ziga o'zbekcha o'zbekiston o'qidim o'qiyman o'quv o'ynash o'ylab o'yladim o'rin o'rtoq o'rgat o'tkaz o'tirib o'lcha o'sha o'shanda bo'yicha bo'lib bo'ldi bo'lish bo'yi ko'rdim ko'rib ko'rish ko'rsat ko'pchilik ko'nglim ko'chir so'ra so'radi so'roq qo'ng'iroq qo'llab qo'rq qo'shimcha qo'shni to'lov to'plam to'xta to'kil yo'qot yo'llanma do'kon do'stim g'oya g'ayrat g'azab og'ir og'riq sog'lom sog'liq sog'inch tug'ilgan yig'ilish".split(" ");

    // By where a word starts: what was corrected, and what the person wants left as typed
    private final Map<Integer, String[]> done = new HashMap<>();      // shown, typed
    private final Map<Integer, String> kept = new HashMap<>();
    private final List<Object[]> refused = new ArrayList<>();          // start, length typed, typed

    static boolean isSure(String word) {
        String k = key(word);
        for (String stem : SURE) if (k.startsWith(stem)) return true;
        return false;
    }

    /** A new text field (or the app emptied it). */
    void reset() { done.clear(); kept.clear(); refused.clear(); }

    void corrected(int start, String typed, String out) { done.put(start, new String[] { out, key(typed) }); }

    /** Backspace right after a correction brought the typed word back. */
    void takenBack(int start, String typed) { done.remove(start); kept.put(start, key(typed)); }

    /** Text was deleted back to {@code end} characters. */
    void erasedTo(int end) {
        for (Iterator<Map.Entry<Integer, String>> it = kept.entrySet().iterator(); it.hasNext();) {
            Map.Entry<Integer, String> k = it.next();
            if (k.getKey() + k.getValue().length() > end) it.remove();
        }
        for (Iterator<Map.Entry<Integer, String[]>> it = done.entrySet().iterator(); it.hasNext();) {
            Map.Entry<Integer, String[]> d = it.next();
            int start = d.getKey(), old = 0;                     // old: where the letter is in the typed word
            String out = d.getValue()[0];
            for (int i = 0; i < out.length(); i++) {
                boolean fresh = "öğşçÖĞŞÇ".indexOf(out.charAt(i)) >= 0;
                old += fresh ? 2 : 1;
                if (fresh && start + i >= end) refused.add(new Object[] { start, old, d.getValue()[1] });
            }
            d.getValue()[0] = out.substring(0, Math.max(0, Math.min(out.length(), end - start)));
            if (d.getValue()[0].isEmpty()) it.remove();
        }
    }

    private boolean keeps(int start, String word) {
        String w = key(word), k = kept.get(start);
        if (k != null && w.startsWith(k)) { kept.put(start, w); return true; }
        for (Object[] r : refused) {
            String typed = (String) r[2];
            if ((Integer) r[0] == start && w.length() >= (Integer) r[1] && (w.startsWith(typed) || typed.startsWith(w))) return true;
        }
        return false;
    }

    static String key(String word) {
        return word.toLowerCase(Locale.ROOT).replaceAll("['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b]", "'");
    }

    static boolean isWordChar(char c) {
        return Character.isLetter(c) || Character.getType(c) == Character.NON_SPACING_MARK || c == '-'
            || Converter.isApostrophe(c);
    }

    /** The word just before the cursor (letters, apostrophes and hyphens). */
    static String lastWord(CharSequence before) {
        if (before == null) return "";
        int end = before.length(), start = end;
        while (start > 0 && isWordChar(before.charAt(start - 1))) start--;
        return before.subSequence(start, end).toString();
    }

    /** The corrected word, or null to leave it as typed. */
    String correction(String word) {
        return correction(word, "");
    }

    /** As correction(word); {@code before} is the text typed ahead of the word, for context. */
    String correction(String word, CharSequence before) {
        String bare = word.replaceAll("^[-\u2018'`\u00b4\u02b9\u2032\u201b]+|[-\u2019'`\u00b4\u02b9\u2032\u201b]+$", "");
        if (bare.isEmpty() || !OLD.matcher(bare).find() || SKIP.matcher(word).find()) return null;
        if (DIGIT.matcher(bare).find() && !ORDINAL.matcher(bare).matches()) return null;
        String context = before == null ? "" : before.toString();
        if (keeps(context.length(), word)) return null;
        String converted = Converter.toNew(context.substring(Math.max(0, context.length() - 64)) + word);
        String out = lastWord(converted);
        return out.equals(word) ? null : out;
    }
}
