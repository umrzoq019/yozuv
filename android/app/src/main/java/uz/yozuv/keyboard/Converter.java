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
        "abolish abolished abolishing ache aches achievable achieve achieved achievement achievements " +
        "achieves achieving achilles aching alchemist alchemy aldrich ambush ambushed amish anarchism " +
        "anarchist anarchists anarchy anchor anchorage anchored anchors anguish antichrist antioch apache " +
        "appalachian approach approached approaches approaching arch archaeologist archaeologists " +
        "archaeology archbishop arched archer archers archery arches archibald archie archipelago " +
        "archival archive archived archives armchair ash ashamed ashe asher ashes asheville ashland " +
        "ashley ashore ashton asshole assholes astonished astonishing attach attached attaches attaching " +
        "attachment attachments avalanche ayrshire bach bachelor bachelorette bachelors balochistan " +
        "banish banished bash bashed bashing batch batches battleship beach beaches beech bench benches " +
        "benchmark benchmarks berkshire biochemistry biotech biotechnology birch bishop bishops bitch " +
        "bitches bitching bitchy blanchard blanche bleach bleached bleaching bloodshed blush blushing " +
        "bombshell bookshop bosch botched branch branched branches branching breach breached breaches " +
        "british brochure brochures brooch brunch brush brushed brushes brushing buchanan bucharest " +
        "bullish bullshit bunch busch bush bushes butch butcher butchered butchers cash chain chained " +
        "chains chair chaired chairman chairmen chairperson chairs chakra chalet chalk challenge " +
        "challenged challenger challengers challenges challenging chalmers chamber chamberlain chambers " +
        "chameleon champ champagne champaign champion championed champions championship championships " +
        "champs chandelier chandler chandra chanel change changed changelog changer changes changing " +
        "channel channeling channels channing chant chanting chants chaos chapel chaplain chaplin chaps " +
        "chapter chapters char charge charged charger chargers charges charging chariot charisma " +
        "charitable charities charity charles charleston charley charlie charlotte charlottesville " +
        "charlton charmed charming charms charred chars chart charter chartered charters charting charts " +
        "chas chase chased chaser chases chasing chassis chastity chat chatbot chateau chats chattanooga " +
        "chatted chatter chatting chauffeur chavez cheap cheaper cheapest cheaply cheat cheated cheater " +
        "cheaters cheating cheats cheddar cheek cheeks cheeky cheer cheered cheerful cheering cheerleader " +
        "cheerleaders cheerleading cheers cheery cheese cheeseburger cheeses cheesy cheetah chef chefs " +
        "chelsea cheltenham chem chemist chemistry chemists chemo chen cheney cheng chennai cheque " +
        "cheques cher cherish cherished chernobyl cherokee cherries cherry cheryl chesapeake cheshire " +
        "chess chest chester chesterfield chestnut chests cheung chevrolet chevron chevy cheyenne " +
        "chichester chick chicken chief chiefly chiefs chihuahua child childhood childish childless " +
        "children childrens childs chile chilean chill chilled chilli chilling chills chilly chime chimes " +
        "chimney chimneys china chinese chip chipotle chipped chipping chips chivalry chloe chloride " +
        "chlorine chmod choir choke choked choking cholera cholesterol chomsky choose chooses choosing " +
        "chopped chopper chopping chopra chops choral chord chords chore chores chorus chose chosen chris " +
        "chrissy christ christchurch christensen christi christian christianity christians christie " +
        "christina christine christmas christy chrome chromium chromosome chromosomes chronology chroot " +
        "chrysler chubby chunk chunks chunky church churches churchill churn churning chute coach couch " +
        "crash crashed crush crushed danish dash dashboard dashed dashing dealership dealerships demolish " +
        "demolished derbyshire detach detached detachment deutsch deutsche deutschland dichotomy dietrich " +
        "diminish diminished diminishes diminishing discharge discharged discharges dish dishes dishonest " +
        "dishonesty dispatch dispatched dispatcher dispatches distinguish distinguished distinguishes " +
        "distinguishing ditch ditched ditches ditching dorchester douche drenched duchess duchy dutch " +
        "dutchman each echo echoed echoes echoing embellished enchanted enchanting english englishman " +
        "enoch enrich enriched enriching enrichment enshrined entrenched entrepreneurship epoch establish " +
        "established establishes establishing establishment establishments etched etching eucharist " +
        "exchange exchanged exchanges exchanging exchequer extinguish extinguished eyelashes fashion " +
        "fashionable fashioned fashions fetch fetched fetches fetching fetish finch finish finished " +
        "finisher finishes finishing finnish fischer fish fished fisher fisheries fisherman fishermen " +
        "fishery fishes fishing fishy fitch flagship flash flashback flashed flashers flashes flashing " +
        "flashy flemish flesh fletcher flourish flourished flourishing flush flushed flushing foolish " +
        "foolishness franchise franchises french frenchman fresh fresher freshly freshman freshmen " +
        "freshness friedrich friendship friendships fukushima furnish furnished furnishing furnishings " +
        "garnish glitch glitches goldfish gorbachev gosh gotcha grandchild grandchildren grasshopper " +
        "greenish gretchen gunshot gunshots hamish hampshire handkerchief handshake hardship hardships " +
        "harsh harsher harshly hash hashtag hashtags hatch hatched hatches hatchet hatching headache " +
        "headaches heartache heinrich hershey hertfordshire hierarchy hiroshima hirsch hitachi hitch " +
        "horseshoe hotpatch hunch hutch hutchinson impeach impeached impeachment impoverished inch inches " +
        "indistinguishable interchange interchangeable internship internships irish irishman itch itching " +
        "itchy jellyfish jericho joachim josh joshua kardashian ketchup kinship kitchen kitchens koch " +
        "kosher lash lashed lashes lashing latch launch launched launcher launchers launches launching " +
        "lavish leach leadership leash leech liechtenstein loch logitech lordship lunch luncheon lunches " +
        "lunchtime lush lynch lynching machado machete machine machinery machines machining macho " +
        "maharashtra makeshift manchester march marched marches marching marsh marsha marshal marshall " +
        "marshals marshes mash mashed massachusetts masterchef match matched matches matching matchmaking " +
        "matchup mech mechanism mechanisms melancholy membership memberships merch merchandise " +
        "merchandising merchant merchants mesh mich michael michaels michel michelangelo michele michelin " +
        "michelle michigan milkshake mischief mischievous mishap mismatch mitch mitchell mitochondria " +
        "mitochondrial mitsubishi monarch monarchs monarchy monochrome moustache much munch munich " +
        "murdoch mushroom mushrooms mustache nacho nanotechnology nash nashville natasha niche niches " +
        "nicholas nicholls nichols nicholson nietzsche notch notched nourishment nutshell nvarchar " +
        "offshore orchard orchards orchestra orchestral orchestrated orchid orchids ostrich ouch " +
        "outlandish outreach overarching oxfordshire parachute parchment parish parishes parishioners " +
        "parochial parrish partnership partnerships patch patched patches patriarch patriarchal " +
        "patriarchy peach peaches penchant perch perched perish perished pikachu pinch pinched pinching " +
        "pitch pitched pitcher pitchers pitches pitchfork pitching plush poaching polish polished " +
        "polishing porch porsche posh pouch pradesh preach preached preacher preachers preaching prefetch " +
        "premiership preschool pritchard psych psyche psychiatrist psychiatrists psychiatry psycho " +
        "psychoanalysis psychologist psychologists psychology psychosis publish published publisher " +
        "publishers publishes publishing punch punched punches punching punish punishable punished " +
        "punishing punishment punishments purchase purchased purchaser purchasers purchases purchasing " +
        "push pushed pushes pushing pushy rachael rachel ranch rancher ranchers rancho rash ratchet reach " +
        "reached reaches reaching readership recharge reddish refetch refresh refreshed refreshing " +
        "refreshments refurbished refurbishment reich relationship relationships relaunch relinquish " +
        "relish rematch replenish rescheduled research researched researcher researchers researches " +
        "researching rich richard richards richardson richer riches richest richie richly richmond " +
        "richness richter ritchie roach rochdale roche rochelle rochester rubbish rush rushed rushes " +
        "rushing sachs sanchez sash sch schedule scheduled schedules scheduling schema scheme schemes " +
        "scheming schiff schiller schism schmidt schneider scholar scholarly scholars scholarship " +
        "scholarships scholes school schoolboy schooled schoolers schoolgirl schooling schools schooner " +
        "schroeder schultz schulz schumacher schumer schuster screenshot screenshots search searched " +
        "searches searching selfish selfishness shabby shade shaded shades shading shady shaft shafts " +
        "shag shaggy shake shaken shakes shakespeare shaking shakira shaky shall shalom shalt shambles " +
        "shame shamed shameful shameless shampoo shannon shape shaped shapes shaping shapiro shaq shard " +
        "shards share shared shareholder shareholders shares sharing shark sharks sharon sharp sharpe " +
        "sharpen sharpened sharpening sharper sharpest sharply sharpness shatter shattered shattering " +
        "shaun shave shaved shaving she shear shed shedding sheds sheehan sheen sheep sheer sheeran sheet " +
        "sheets sheffield sheila shelby sheldon shelf shell shelled shelley shellfish shelling shells " +
        "shelly shelter sheltered shelters shelton shelved shelves shenanigans shenzhen shepard sheppard " +
        "sheridan sheriff sheriffs sherman sherry sheryl shetland shield shielded shielding shields shift " +
        "shifted shifter shifting shifts shilling shillings shine shined shines shingles shining shinji " +
        "shiny ship shipbuilding shipment shipments shipped shipper shippers shipping ships shipyard " +
        "shire shirley shirt shirtless shirts shit shite shits shitting shitty shiver shivering shock " +
        "shocked shocking shoddy shoe shoemaker shoes shone shook shoot shooter shooters shooting " +
        "shootings shootout shoots shop shopped shopper shoppers shopping shops shore shoreline shores " +
        "short shortage shortages shorten shortened shortening shorter shortest shortfall shortlist " +
        "shortlisted shortly shorts shortstop shorty shot shotgun shotguns shots should shoulda shoulder " +
        "shoulders shouldnt shout shouted shouting shoutout shouts shove shoved shovel shoving show " +
        "showed showing shows shrapnel shred shredded shreds shrek shrimp shrine shrines shrink shrinking " +
        "shrinks shropshire shroud shrub shrubs shrug shrugged shrugs shrunk shudder shuffle shuffling " +
        "shunned shut shutout shuts shutter shutters shutting shuttle shy sichuan sketch sketches " +
        "sketching sketchy skirmish slash slashed slashes slashing sluggish smash smashed smashes " +
        "smashing snapchat snapshot snapshots snatch snatched snitch spanish speech speeches speechless " +
        "spinach splash splashed splashing sponsorship sportsmanship spreadsheet squash squishy ssh " +
        "staffordshire starch starfish starship stash staunch steamship stench stitch stitched stitches " +
        "stitching stomach stomachs stretch stretched stretcher stretches stretching stylesheet stylish " +
        "subbranch such sunshine surcharge synchronization synchronized synchronous teach teacher " +
        "teachers teaches teaching teachings tech technique techniques techno technologies technology " +
        "torch torches toshiba touch touched touches touching touchy trash trashed trashy treacherous " +
        "treachery trench trenches trish troubleshooting turkish ulrich unchanged uncharted unfinished " +
        "unleash unleashed unmatched unpublished unshift unstash untouchable untouched usher ushered " +
        "vanish vanished vanishes vanishing varchar varnish vouch voucher vouchers yacht yachts yiddish " +
        "yorkshire zach zachary zsh zurich"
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
