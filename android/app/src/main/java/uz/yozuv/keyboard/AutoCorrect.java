package uz.yozuv.keyboard;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

/** Which finished word to correct, and to what. The same rules as the browser extension's autotype.js. */
final class AutoCorrect {
    private static final Pattern OLD = Pattern.compile("sh|ch|[oOgG]['\u2018\u2019\u02bb\u02bc`]", Pattern.CASE_INSENSITIVE);
    private static final Pattern SKIP = Pattern.compile("[\u0400-\u04FF0-9@/\\\\_]");
    // Common English words that look like old-spelling Uzbek; brand names are handled by Converter
    static final Set<String> ENGLISH = new HashSet<>(Arrays.asList((
        "she shop show share should shall shell shift ship shirt shoe short shot shut sharp shape chat change chance " +
        "chair cheap chief child children choose chose chosen church much such which each rich teach reach search " +
        "english fish wish push cash flash fresh crash lunch branch match watch catch touch beach coach bash hash " +
        "dash rush brush finish publish wash dish shadow shower shoot shout chart chain chess chest chin").split(" ")));

    private final Set<String> ignored = new HashSet<>();

    static String key(String word) {
        return word.toLowerCase(Locale.ROOT).replaceAll("['\u2018\u2019\u02bb\u02bc`]", "'");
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
        String bare = word.replaceAll("^[-\u2018'`]+|[-\u2019'`]+$", "");
        if (bare.isEmpty() || !OLD.matcher(bare).find() || SKIP.matcher(word).find()) return null;
        String k = key(bare);
        if (ENGLISH.contains(k) || ignored.contains(k)) return null;
        String out = Converter.toNew(word);
        return out.equals(word) ? null : out;
    }

    /** The user took a correction back: leave this word alone from now on. */
    void ignore(String word) { ignored.add(key(word)); }
}
