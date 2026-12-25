package uz.yozuv.keyboard;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

/** Which finished word to correct, and to what. The same rules as the browser extension's autotype.js. */
final class AutoCorrect {
    private static final Pattern OLD = Pattern.compile("sh|ch|[oOgG]['\u2018\u2019\u02bb\u02bc`\u201b]", Pattern.CASE_INSENSITIVE);
    private static final Pattern SKIP = Pattern.compile("[\u0400-\u04FF0-9@/\\\\_]");
    private final Set<String> ignored = new HashSet<>();

    static String key(String word) {
        return word.toLowerCase(Locale.ROOT).replaceAll("['\u2018\u2019\u02bb\u02bc`\u201b]", "'");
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
        String bare = word.replaceAll("^[-\u2018'`\u201b]+|[-\u2019'`\u201b]+$", "");
        if (bare.isEmpty() || !OLD.matcher(bare).find() || SKIP.matcher(word).find()) return null;
        String k = key(bare);
        if (ignored.contains(k)) return null;
        String out = Converter.toNew(word);
        return out.equals(word) ? null : out;
    }

    /** The user took a correction back: leave this word alone from now on. */
    void ignore(String word) { ignored.add(key(word)); }
}
