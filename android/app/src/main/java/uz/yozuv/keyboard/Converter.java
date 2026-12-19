package uz.yozuv.keyboard;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Old Latin (1995) to the 2027 alphabet, for Latin text: a port of yozuv's Python rules
 * (yozuv/core.py, _to_new for Latin words). tests/ConverterTest.java checks it against
 * tests/vectors.json, the same cases the Python and JavaScript libraries pass.
 */
public final class Converter {
    private Converter() {}

    static final char TUTUQ = '\u02bc';          // ʼ the official tutuq sign
    static final char TURNED_COMMA = '\u02bb';   // ʻ the mark in oʻ and gʻ
    static final String APOSTROPHES = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032";
    private static final String UZ_LATIN = "abcdefghijklmnopqrstuvwxyzöğşç";
    private static final String[] S_H_STEMS = {"ishoq", "ashob", "ishol", "mushaf", "tashih"};
    // yozuv/_brands.py (a test keeps them the same)
    static final Set<String> BRANDS = new HashSet<>(Arrays.asList(new String[]{"bosch", "chanel", "changan", "chatgpt", "chery", "chevrolet", "chrome", "chromebook", "chromecast", "chromium", "deutsche", "porsche", "sharp", "shazam", "shein", "shell", "shopee", "shopify", "shutterstock", "snapchat"}));
    private static final Pattern WORD;
    private static final Pattern UZBEK_MARK;
    private static final Pattern FOREIGN = Pattern.compile("w|th|ph|gh|c(?!h)");
    private static final Pattern PROTECT = Pattern.compile(
        "(?:https?://|www\\.)\\S+|[\\w.+-]+@[\\w-]+\\.[\\w.-]+|(?<!\\w)@\\w+|`[^`]*`", Pattern.UNICODE_CHARACTER_CLASS);

    static {
        String apClass = "['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032]";
        WORD = Pattern.compile("\\p{L}(?:\\p{L}|" + apClass + "(?=\\p{L}))*" + apClass + "?");
        UZBEK_MARK = Pattern.compile("[og]['\u2018\u2019\u02bb`\u00b4\u02b9\u2032].|[öğ]");
    }

    static boolean isApostrophe(char c) { return APOSTROPHES.indexOf(c) >= 0; }

    static boolean isBrand(String word) {
        String lw = word.toLowerCase();
        int cut = lw.length();
        for (int i = 0; i < lw.length(); i++) if (isApostrophe(lw.charAt(i))) { cut = i; break; }
        return BRANDS.contains(lw.substring(0, cut));
    }

    static boolean looksForeign(String word) {
        String lw = word.toLowerCase();
        if (UZBEK_MARK.matcher(lw).find()) return false;
        StringBuilder letters = new StringBuilder();
        for (char c : lw.toCharArray()) if (Character.isLetter(c) && !isApostrophe(c)) letters.append(c);
        boolean lowerThenUpper = !word.isEmpty() && Character.isLowerCase(word.charAt(0));
        boolean anyUpper = false;
        for (int i = 1; i < word.length(); i++) if (Character.isUpperCase(word.charAt(i))) anyUpper = true;
        if (lowerThenUpper && anyUpper && (letters.length() >= 4 || "ie".indexOf(lw.charAt(0)) >= 0)) return true;
        for (char c : letters.toString().toCharArray()) if (UZ_LATIN.indexOf(c) < 0) return true;
        return FOREIGN.matcher(lw).find();
    }

    static boolean capsWord(String word) {
        int n = 0;
        for (char c : word.toCharArray()) {
            if (!Character.isLetter(c) || isApostrophe(c)) continue;
            n++;
            if (!Character.isUpperCase(c)) return false;
        }
        return n > 1;
    }

    private static String applyCase(char src, String out, boolean caps) {
        if (!Character.isUpperCase(src)) return out;
        return caps ? out.toUpperCase() : out.substring(0, 1).toUpperCase() + out.substring(1);
    }

    private static int sHSplit(String word) {
        String lw = word.toLowerCase();
        for (String stem : S_H_STEMS) if (lw.startsWith(stem)) return stem.indexOf("sh");
        return -1;
    }

    private static boolean isCyrillic(char c) { return c >= '\u0400' && c <= '\u04FF'; }

    /** One Latin word in the 1995 alphabet (or a mix) in the 2027 alphabet; other words unchanged. */
    public static String wordToNew(String word) {
        boolean cyr = false, lat = false;
        for (char c : word.toCharArray()) { if (isCyrillic(c)) cyr = true; else if (Character.isLetter(c) && !isApostrophe(c)) lat = true; }
        if (cyr || !lat || isBrand(word) || looksForeign(word)) return word;
        boolean caps = capsWord(word);
        int split = sHSplit(word), n = word.length();
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < n; ) {
            char ch = word.charAt(i), lo = Character.toLowerCase(ch);
            char nxt = i + 1 < n ? word.charAt(i + 1) : 0;
            if ((lo == 'o' || lo == 'g') && nxt != 0 && isApostrophe(nxt) && nxt != TUTUQ) {
                boolean atEnd = i + 2 >= n;
                if (lo == 'o' && atEnd && nxt != TURNED_COMMA) out.append(ch).append(nxt);   // "radio'": a closing quote
                else out.append(applyCase(ch, lo == 'o' ? "ö" : "ğ", caps));
                i += 2; continue;
            }
            if (i == split) { out.append(ch).append(TUTUQ); i++; continue; }
            if ((lo == 's' || lo == 'c') && Character.toLowerCase(nxt) == 'h') {
                out.append(applyCase(ch, lo == 's' ? "ş" : "ç", caps));
                i += 2; continue;
            }
            out.append(isApostrophe(ch) ? TUTUQ : ch);
            i++;
        }
        return out.toString();
    }

    /** Latin text to the 2027 alphabet; links, e-mails, @names and `code` stay as written. */
    public static String toNew(String text) {
        StringBuilder out = new StringBuilder();
        Matcher prot = PROTECT.matcher(text);
        java.util.List<int[]> spans = new java.util.ArrayList<>();
        while (prot.find()) spans.add(new int[]{prot.start(), prot.end()});
        Matcher m = WORD.matcher(text);
        int pos = 0;
        while (m.find()) {
            int s = m.start(), e = m.end();
            String word = m.group();
            out.append(text, pos, s);
            pos = e;
            boolean inProt = false;
            for (int[] sp : spans) if ((sp[0] <= s && s < sp[1]) || (sp[0] < e && e <= sp[1])) inProt = true;
            if (inProt) { out.append(word); continue; }
            String tail = "";
            if (isApostrophe(word.charAt(word.length() - 1)) && e < text.length() && isApostrophe(text.charAt(e))) {
                tail = word.substring(word.length() - 1); word = word.substring(0, word.length() - 1);
            }
            out.append(wordToNew(word)).append(tail);
        }
        out.append(text.substring(pos));
        return out.toString();
    }
}
