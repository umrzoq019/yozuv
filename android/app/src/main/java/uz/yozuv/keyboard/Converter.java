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
    static final String APOSTROPHES = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b";
    private static final String UZ_LATIN = "abcdefghijklmnopqrstuvwxyzöğşç";
    private static final String[] S_H_STEMS = {"ishoq", "ashob", "ishol", "mushaf", "tashih"};
    // yozuv/_brands.py (a test keeps them the same)
    static final Set<String> BRANDS = new HashSet<>(Arrays.asList(new String[]{"bosch", "chanel", "changan", "chatgpt", "chery", "chevrolet", "chrome", "chromebook", "chromecast", "chromium", "deutsche", "porsche", "sharp", "shazam", "shein", "shell", "shopee", "shopify", "shutterstock", "snapchat"}));
    // Common English / developer words with sh or ch that are not Uzbek words.
    // Filtered from MIT-licensed yangicha-alifbo english_reject.txt against Uzbek dictionaries.
    static final Set<String> ENGLISH_WORDS = new HashSet<>(Arrays.asList((
        "achieve achieved achievement achievements achieving anchor apache approach approached approaches " +
        "arch archive archived archives ash ashley attach attached attachment attachments bachelor bash " +
        "batch beach beaches bench benchmark biotechnology bishop branch branches breach british brochure " +
        "brochures brush bunch bush chain chains chair chairman chairs chalk challenge challenged " +
        "challenges challenging chamber chambers champagne champion champions championship championships " +
        "change changed changelog changes changing channel channels chaos chapel chapter chapters char " +
        "charge charged charger chargers charges charging charitable charity charles charleston charlie " +
        "charlotte charming charms chars chart charts chase chased chassis chat chatbot chats chatting " +
        "cheap cheaper cheapest cheat cheats cheek cheer cheers cheese chef chelsea chem chemistry cheque " +
        "cherry chess chest chester chevy chief chiefs child childhood children chinese chips chmod choir " +
        "cholesterol choose chooses choosing chorus chose chosen chris christ christian christianity " +
        "christians christina christine christmas chroot chrysler chubby chunk chunks church churches " +
        "danish dash dashboard detach detached deutsch deutschland discharge dish dishes dispatch " +
        "dispatched distinguished dutch each echo echoes english enrich epoch establish established " +
        "establishing establishment exchange exchanges fashion fetch fetched fetches fetching finished " +
        "finishes finishing finnish fish fisher fisheries fishes fishing flash flashers flashing flesh " +
        "flush franchise french fresh friendship furnished furnishings hampshire hash hatch hierarchy " +
        "hitachi hotpatch inch inches internship josh joshua kitchen latch launch launched launches " +
        "leadership liechtenstein logitech lunch machine machinery machines manchester march marshall " +
        "massachusetts matched matches matching mechanism mechanisms membership merchandise merchant " +
        "merchants michael michel michelle michigan mismatch mitchell mitsubishi monarch much munich " +
        "nashville nicholas notch nvarchar offshore orchestra outreach parish partnership partnerships " +
        "patch patched patches peach pitch polish polished preach prefetch psychiatry psychology publish " +
        "published publisher publishers publishing punch punish punishment purchase purchased purchases " +
        "purchasing push pushed pushes pushing rachel ranch rash reach reached reaches reaching refetch " +
        "refresh refurbished relationship relationships relaunch research researcher researchers rich " +
        "richard richards richardson richer richest richmond rochester rush rushed rushes rushing " +
        "schedule scheduled schedules scheduling schema scheme schemes scholar scholars scholarship " +
        "scholarships school schools search searched searches searching shade shades shaft shake shaken " +
        "shakes shakespeare shaking shakira shall shame shannon shape shaped shapes shaping share shared " +
        "shareholders shares sharing shark sharon sharper sharpest sharply shatter shave shaved shaving " +
        "she shed sheep sheer sheet sheets sheffield shelf shells shelter shelters shelves sheriff " +
        "sherman shield shields shift shifted shifting shifts shine shined shining shiny ship shipment " +
        "shipments shipped shipping ships shirt shirts shoe shoes shook shoot shooting shoots shop " +
        "shopped shopper shoppers shopping shops shore shores short shorter shortest shortly shorts shot " +
        "shots should shoulder shoulders shout shouted shouting shouts shred shrink shrinks shrug " +
        "shrugged shrugs shrunk shut shuts shutting shuttle shy sketch slash slashed slashes smash " +
        "snapshot snatch spanish speech speeches splash sponsorship squash ssh stash stitch stomach " +
        "stretch stretched stylesheet stylish subbranch such sunshine teach teacher teachers teaches " +
        "teaching tech technique techniques techno technologies technology toshiba touch touched touches " +
        "touching trash troubleshooting turkish unmatched unshift unstash vanish varchar yacht yorkshire " +
        "zsh cash chick chicken chill chilled chilling coach couch crash crashed crush crushed flashback screenshot screenshots shit shock shocked shocking shoutout show showed showing shows"
    ).split(" ")));
    private static final Pattern UZ_SUFFIX = Pattern.compile("^(?:da|ga|qa|ka|ta|ni|dan|ning|dagi|gacha|dek|day|siz|lik|lar[a-z]*)$");
    private static boolean isQuotePair(char open, char close) {
        if (open == 0 || close == 0 || close == TURNED_COMMA || close == TUTUQ) return false;
        return (open == close && (open == '\'' || open == '`' || open == '\u2019' || open == '\u201b'))
            || ((open == '\u2018' || open == '\u201b') && (close == '\u2019' || close == '\''));
    }
    private static final Pattern WORD;
    private static final Pattern UZBEK_MARK;
    private static final Pattern FOREIGN = Pattern.compile("w|th|ph|gh|c(?!h)");
    private static final String TLD = "(?:com|org|net|uz|ru|io|dev|app|me|ai|edu|gov|info|biz|co|uk|de|kz|kg|tj|tm|az|tr|tv|gg|cc|ly|xyz|tech|site|online)";
    private static final Pattern PROTECT = Pattern.compile(
        "(?:https?://|www\\.)\\S+|[\\w.+-]+@[\\w-]+\\.[\\w.-]+|(?<!\\w)@\\w+|`[^`]*`"
        + "|(?<![A-Za-z0-9._/-])(?:[A-Za-z0-9-]+\\.)+(?:[a-z]{2,24}/[^\\s<>\")\\]]*|" + TLD + "(?![A-Za-z0-9_-]))"
        + "|(?<![A-Za-z0-9_])[A-Za-z0-9_-]+(?:\\.[A-Za-z0-9_-]+)*\\.(?:sh|bash|zsh|fish|csh|patch|chm|cshtml|shtml|py|js|mjs|ts|tsx|jsx|json|yml|yaml|toml|md|txt|csv|html|css|xml|php|java|exe|apk|zip|rar|pdf|doc|docx|xls|xlsx|ppt|pptx|png|jpg|jpeg|gif|svg|webp|mp3|mp4)(?![A-Za-z0-9_-])"
        + "|(?<![A-Za-z0-9_\\\\])(?:[A-Za-z]:|\\\\\\\\[A-Za-z0-9_.$-]+)\\\\[^\\s\"<>|]*|(?<![A-Za-z0-9_./<-])(?:~|\\.\\.?)?/(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]*|</?[A-Za-z][A-Za-z0-9-]*\\s*/?>|<[A-Za-z][A-Za-z0-9-]*\\s[^<>]*=[^<>]*>|\\$\\{[^{}\\s]*\\}|\\{\\{?[A-Za-z_][A-Za-z0-9_.]*\\}\\}?",
        Pattern.UNICODE_CHARACTER_CLASS);

    static {
        String apClass = "['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b]";
        WORD = Pattern.compile("\\p{L}(?:\\p{L}|" + apClass + "(?=\\p{L}))*" + apClass + "?");
        UZBEK_MARK = Pattern.compile("[og]['\u2018\u2019\u02bb`\u00b4\u02b9\u2032\u201b].|[öğ]");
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
        if (ENGLISH_WORDS.contains(lw)) return true;
        String[] parts = lw.split("['\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b]", -1);
        if (parts.length == 2 && UZ_SUFFIX.matcher(parts[1]).matches() && ENGLISH_WORDS.contains(parts[0])) return true;
        StringBuilder letters = new StringBuilder();
        for (char c : lw.toCharArray()) if (Character.isLetter(c) && !isApostrophe(c)) letters.append(c);
        boolean lowerThenUpper = !word.isEmpty() && Character.isLowerCase(word.charAt(0));
        boolean anyUpper = false;
        for (int i = 1; i < word.length(); i++) if (Character.isUpperCase(word.charAt(i))) anyUpper = true;
        if (lowerThenUpper && anyUpper && (letters.length() >= 4 || "ie".indexOf(lw.charAt(0)) >= 0)) return true;
        for (char c : letters.toString().toCharArray()) if (UZ_LATIN.indexOf(c) < 0) return true;
        return FOREIGN.matcher(lw).find();
    }

    private static final Set<String> ENGLISH_CONTEXT = new HashSet<>(Arrays.asList((
        "and are been but could did does for from have his how is its just like love my our should some than that the their them then there these they this those very was we were what when where which who why will with would you your").split(" ")));
    private static final Set<String> UZBEK_CONTEXT = new HashSet<>(Arrays.asList("baland bu emas juda oq past shu uy va xona".split(" ")));
    private static final Pattern UZBEK_ENDING = Pattern.compile("(?:ning|ni|da|ga|dan|lar)$");
    private static final Pattern NEAR = Pattern.compile("[ \\t,;:()«»“”\"-]*");

    /** looksForeign, helped by the words right before and after for words with sh or ch. */
    static boolean foreignHere(String word, String text, int s, int e) {
        String lw = word.toLowerCase();
        boolean foreign = looksForeign(word);
        if (UZBEK_MARK.matcher(lw).find() || (!lw.contains("sh") && !lw.contains("ch"))) return foreign;
        java.util.List<String> near = new java.util.ArrayList<>();
        int from = Math.max(0, s - 40);
        Matcher before = WORD.matcher(text.substring(from, s));
        String previous = null;
        int end = 0;
        while (before.find()) { previous = before.group(); end = before.end(); }
        if (previous != null && NEAR.matcher(text.substring(from + end, s)).matches()) near.add(previous.toLowerCase());
        Matcher after = WORD.matcher(text);
        if (after.find(e) && NEAR.matcher(text.substring(e, after.start())).matches()) near.add(after.group().toLowerCase());
        boolean english = false, uzbek = false;
        for (String n : near) {
            if (ENGLISH_CONTEXT.contains(n)) english = true;
            else if (!looksForeign(n) && (UZBEK_MARK.matcher(n).find() || n.indexOf('ş') >= 0 || n.indexOf('ç') >= 0
                    || UZBEK_CONTEXT.contains(n) || UZBEK_ENDING.matcher(n).find())) uzbek = true;
        }
        if (lw.equals("shift")) return english || !uzbek;
        return foreign || (english && !uzbek);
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
        return wordToNew(word, word, 0);
    }

    /** As wordToNew(word), with the text around it: {@code word} starts at {@code s} in {@code text}. */
    static String wordToNew(String word, String text, int s) {
        boolean cyr = false, lat = false;
        for (char c : word.toCharArray()) { if (isCyrillic(c)) cyr = true; else if (Character.isLetter(c) && !isApostrophe(c)) lat = true; }
        if (cyr || !lat || isBrand(word) || foreignHere(word, text, s, s + word.length())) return word;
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
            out.append(isApostrophe(ch) && (ch == TUTUQ || i < n - 1) ? TUTUQ : ch);
            i++;
        }
        return out.toString();
    }

    private static String[] splitWordTail(String text, int s, int e, String w) {
        int n = w.length();
        char last = w.charAt(n - 1);
        char prev = n >= 2 ? Character.toLowerCase(w.charAt(n - 2)) : 0;
        char nxt = e < text.length() ? text.charAt(e) : 0;
        boolean quotedOg = s > 0 && isApostrophe(last) && nxt != 0 && isQuotePair(text.charAt(s - 1), nxt)
            && (prev == 'g' || (prev == 'o' && (last == TURNED_COMMA || last == '\u2018')));
        if (quotedOg) return new String[]{w, ""};
        if (isApostrophe(last) && nxt != 0 && isApostrophe(nxt)) {
            return new String[]{w.substring(0, n - 1), String.valueOf(last)};
        }
        if (s > 0 && n >= 2 && isQuotePair(text.charAt(s - 1), last) && prev != 'o') {
            return new String[]{w.substring(0, n - 1), String.valueOf(last)};
        }
        return new String[]{w, ""};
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
            String[] parts = splitWordTail(text, s, e, word);
            out.append(wordToNew(parts[0], text, s)).append(parts[1]);
        }
        out.append(text.substring(pos));
        return out.toString();
    }
}
