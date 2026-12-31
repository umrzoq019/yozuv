package uz.yozuv.keyboard;

import java.util.regex.Pattern;

/** Which finished word to correct, and to what. The same rules as the browser extension's autotype.js. */
final class AutoCorrect {
    private static final Pattern OLD = Pattern.compile("sh|ch|[oOgG]['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b]", Pattern.CASE_INSENSITIVE);
    private static final Pattern SKIP = Pattern.compile("[\u0400-\u04FF@/\\\\_]");
    private static final Pattern DIGIT = Pattern.compile("[0-9]");
    private static final Pattern ORDINAL = Pattern.compile(
        "^[0-9]+-(?:chi|chisi|chidan|chiga|chida|chinchi|o['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b]rin)$",
        Pattern.CASE_INSENSITIVE);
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
        String converted = Converter.toNew(context + word);
        String out = lastWord(converted);
        return out.equals(word) ? null : out;
    }
}
