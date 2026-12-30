// yozuv: Uzbek text in Cyrillic, the 1995 Latin alphabet and the 2027 alphabet (Ö Ğ Ş Ç).
// Port of the Python package; both are tested against ../tests/vectors.json.

import CYRILLIC_WORDS from "./cyrillic-words.js";
import BRANDS from "./brands.js";

export const TUTUQ = "\u02bc"; // ʼ official tutuq sign
const TURNED_COMMA = "\u02bb"; // ʻ mark in oʻ and gʻ (1995 alphabet)
const APOSTROPHES = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b";
const AP = APOSTROPHES.replace(/[\\^\]-]/g, "\\$&");

export const ALPHABET = ["a", "b", "d", "e", "f", "g", "ğ", "h", "i", "j", "k", "l", "m", "n", "o", "ö",
  "p", "q", "r", "s", "ş", "ç", "t", "u", "v", "x", "y", "z", TUTUQ];
const ORDER = new Map(ALPHABET.map((c, i) => [c, i]));

const CYR_SIMPLE = {
  а: "a", б: "b", в: "v", г: "g", д: "d", ж: "j", з: "z", и: "i", й: "y", к: "k", л: "l", м: "m", н: "n",
  о: "o", п: "p", р: "r", с: "s", т: "t", у: "u", ф: "f", х: "x", ч: "ç", ш: "ş", щ: "şç", э: "e", ё: "yo",
  ю: "yu", я: "ya", ў: "ö", қ: "q", ғ: "ğ", ҳ: "h", ы: "i",
};
const LAT_TO_CYR = {
  a: "а", b: "б", d: "д", e: "е", f: "ф", g: "г", ğ: "ғ", h: "ҳ", i: "и", j: "ж", k: "к", l: "л", m: "м",
  n: "н", o: "о", ö: "ў", p: "п", q: "қ", r: "р", s: "с", ş: "ш", ç: "ч", t: "т", u: "у", v: "в", x: "х",
  y: "й", z: "з", [TUTUQ]: "ъ",
};
const LAT_CONSONANTS = new Set("bdfghjklmnpqrstvxzşçğ");
const NEW_TO_OLD = { ö: "o" + TURNED_COMMA, ğ: "g" + TURNED_COMMA, ş: "sh", ç: "ch" };

const TLD = "(?:com|org|net|uz|ru|io|dev|app|me|ai|edu|gov|info|biz|co|uk|de|kz|kg|tj|tm|az|tr|tv|gg|cc|ly|xyz|tech|site|online)";
const PROTECT = new RegExp(
  `(?:https?:\\/\\/|www\\.)\\S+` +
  `|(?<![\\w.+-])[\\w.+-]+@[\\w-]+\\.[\\w.-]+` +
  `|(?<!\\w)@\\w+` +
  `|(?<![\\p{L}\\p{N}_])#[\\p{L}\\p{M}\\p{N}_]+(?:[${AP}][\\p{L}\\p{M}\\p{N}_]+)*` +
  `|(?<=\\]\\()[^\\s()]+` +
  `|\`[^\`]*\`` +
  `|(?<![\\w./-])[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+){2,}` +
  `|(?<![\\w./-])[A-Za-z0-9_.-]+/[A-Za-z0-9_-]+\\.[A-Za-z0-9]{1,8}(?![A-Za-z0-9_-])` +
  `|(?<![A-Za-z0-9._/-])(?:[A-Za-z0-9-]+\\.)+(?:[a-z]{2,24}\\/[^\\s<>")\\]]*|${TLD}(?![A-Za-z0-9_-]))` +
  `|(?<![A-Za-z0-9_])[A-Za-z0-9_-]+(?:\\.[A-Za-z0-9_-]+)*\\.(?:sh|bash|zsh|fish|csh|patch|chm|cshtml|shtml|py|js|mjs|ts|tsx|jsx|json|yml|yaml|toml|md|txt|csv|html|css|xml|php|java|exe|apk|zip|rar|pdf|doc|docx|xls|xlsx|ppt|pptx|png|jpg|jpeg|gif|svg|webp|mp3|mp4)(?![A-Za-z0-9_-])` +
  `|(?<![A-Za-z0-9_\\\\])(?:[A-Za-z]:|\\\\\\\\[A-Za-z0-9_.$-]+)\\\\[^\\s"<>|]*|(?<![A-Za-z0-9_./<-])(?:~|\\.\\.?)?/(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]*|</?[A-Za-z][A-Za-z0-9-]*\\s*/?>|<[A-Za-z][A-Za-z0-9-]*\\s[^<>]*=[^<>]*>|\\$\\{[^{}\\s]*\\}|\\{\\{?[A-Za-z_][A-Za-z0-9_.]*\\}\\}?`,
  "gu"
);
// II–XXXIX stay Latin in Cyrillic text (XIX аср); a lone I, V or X only before "asr".
const ROMAN = /^(?=[IVX])X{0,3}(?:IX|IV|V?I{0,3})$/u;
const isRoman = (w, text, end) => ROMAN.test(w) && (w.length > 1 || /^[\s-]*asr/iu.test(text.slice(end)));
const FENCE_OPEN = /^[ \t]*(`{3,}|~{3,})/gm;
const FOREIGN_LATIN = /[\u0130\u0131\u00fc\u00dc]/u;
const WORD = new RegExp(`\\p{L}(?:\\p{L}|[${AP}](?=\\p{L}))*[${AP}]?`, "gu");
const AP_RE = new RegExp(`[${AP}]`, "gu");
const AP_TRIM = new RegExp(`^[${AP}]+|[${AP}]+$`, "gu");
const stripAp = (w) => w.replace(AP_TRIM, "");
const ALNUM = /[\p{L}\p{N}]/u;
const inSnakeId = (text, s, e) =>
  (s >= 2 && text[s - 1] === "_" && ALNUM.test(text[s - 2])) ||
  (e + 1 < text.length && text[e] === "_" && ALNUM.test(text[e + 1]));

/** ChatGPT, Chrome, Chevrolet… also with a suffix after an apostrophe (Chrome’da). */
const AP_SPLIT = new RegExp(`[${AP}]`, "u");
const isBrand = (w) => BRANDS.has(w.toLowerCase().split(AP_SPLIT)[0]);

// Common English / developer words with sh or ch that are not Uzbek words.
// Filtered from MIT-licensed yangicha-alifbo english_reject.txt against Uzbek dictionaries.
const ENGLISH_WORDS = new Set((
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
).split(" "));
const UZ_SUFFIX = /^(?:da|ga|qa|ka|ta|ni|dan|ning|dagi|gacha|dek|day|siz|lik|lar[a-z]*)$/;
const isQuotePair = (open, close) => {
  if (!open || !close || close === TURNED_COMMA || close === TUTUQ) return false;
  return (open === close && (open === "'" || open === "`" || open === "\u2019" || open === "\u201b"))
    || ((open === "\u2018" || open === "\u201b") && (close === "\u2019" || close === "'"));
};
function splitWordTail(text, s, e, w) {
  const chars = [...w];
  const last = chars.at(-1);
  const prev = chars.at(-2)?.toLowerCase();
  const nxt = text.slice(e, e + 1);
  const quotedOg = s > 0 && isAp(last) && Boolean(nxt) && isQuotePair(text[s - 1], nxt)
    && (prev === "g" || (prev === "o" && (last === TURNED_COMMA || last === "\u2018")));
  if (quotedOg) return [w, ""];
  // x'' (double prime): keep the trailing apostrophe as written
  if (isAp(last) && isAp(nxt)) return [chars.slice(0, -1).join(""), last];
  // 'shahar', 'bog', 'o'z': keep a closing quote matching an opening quote before the word
  if (s > 0 && isQuotePair(text[s - 1], last) && prev !== "o") return [chars.slice(0, -1).join(""), last];
  return [w, ""];
}


const isCyr = (c) => c >= "\u0400" && c <= "\u04ff";
const isAlpha = (c) => /\p{L}/u.test(c);
const isUpper = (c) => c !== c.toLowerCase() && c === c.toUpperCase();
const isAp = (c) => c !== "" && APOSTROPHES.includes(c);

function wordScript(w) {
  let cyr = 0, lat = 0;
  for (const c of w) { if (isCyr(c)) cyr++; else if (isAlpha(c)) lat++; }
  if (cyr && lat) return "mixed";
  return cyr ? "cyrillic" : "latin";
}
const UZ_LATIN = new Set("abcdefghijklmnopqrstuvwxyzöğşç");
const AP_NO_TUTUQ = AP.replace(TUTUQ, "");
const UZBEK_MARK = new RegExp(`[og][${AP_NO_TUTUQ}].|[öğ]`, "u");
// Spellings Uzbek never produces (w, th, ph, gh, c outside ch, letters outside the Uzbek
// alphabet), and brand names: small i or e then a capital, or any small letter then a
// capital in words of 4+ letters (iPhone, iOS, eBay, xBet; not kVt). oʻ gʻ ö ğ mean Uzbek.
function looksForeign(w) {
  const l = w.toLowerCase();
  if (UZBEK_MARK.test(l)) return false;
  if (ENGLISH_WORDS.has(l)) return true;
  const parts = l.split(AP_SPLIT);
  if (parts.length === 2 && UZ_SUFFIX.test(parts[1]) && ENGLISH_WORDS.has(parts[0])) return true;
  const letters = [...l].filter((c) => isAlpha(c) && !isAp(c));
  const [first, ...rest] = [...w];
  if (first !== first.toUpperCase() && rest.some(isUpper) && (letters.length >= 4 || "ie".includes(l[0]))) return true;
  if (letters.some((c) => !UZ_LATIN.has(c))) return true;
  return /w|th|ph|gh|c(?!h)/u.test(l);
}
// Neighbours that show a sentence is English, or Uzbek. Words Uzbek also uses (it, or, on, had) are left out.
const ENGLISH_CONTEXT = new Set("and are been but could did does for from have his how is its just like love my our should some than that the their them then there these they this those very was we were what when where which who why will with would you your".split(" "));
const UZBEK_CONTEXT = new Set("baland bu emas juda oq past shu uy va xona".split(" "));
const BOTH_LANGUAGES = new Set(["shift"]); // listed English words that are also Uzbek (shift = ceiling)
const UZBEK_ENDING = /(?:ning|ni|da|ga|dan|lar)$/u;
const NEAR = /^[ \t,;:()«»“”"-]*$/u; // what may stand between neighbours of one sentence

// The words right before and after text[s:e] in the same sentence, lowercased.
function neighbours(text, s, e) {
  const found = [];
  const head = text.slice(Math.max(0, s - 40), s);
  const before = [...head.matchAll(new RegExp(WORD.source, "gu"))].pop();
  if (before && NEAR.test(head.slice(before.index + before[0].length))) found.push(before[0].toLowerCase());
  const after = new RegExp(WORD.source, "gu");
  after.lastIndex = e;
  const m = after.exec(text);
  if (m && NEAR.test(text.slice(e, m.index))) found.push(m[0].toLowerCase());
  return found;
}

// looksForeign, helped by the neighbouring words for words with sh or ch.
function foreignHere(w, text, s, e) {
  const l = w.toLowerCase();
  const foreign = looksForeign(w);
  if (UZBEK_MARK.test(l) || !/sh|ch/u.test(l)) return foreign;
  const near = neighbours(text, s, e);
  const english = near.some((n) => ENGLISH_CONTEXT.has(n));
  const uzbek = near.some((n) => !ENGLISH_CONTEXT.has(n) && !looksForeign(n)
    && (UZBEK_MARK.test(n) || /[şç]/u.test(n) || UZBEK_CONTEXT.has(n) || UZBEK_ENDING.test(n)));
  if (BOTH_LANGUAGES.has(l)) return english || !uzbek;
  return foreign || (english && !uzbek);
}
const MONTH_ENDINGS = /(?:январь|февраль|апрель|июнь|июль|сентябрь|октябрь|ноябрь|декабрь)$/u; // апрелда drops it
const SOFT_SUFFIX = /^(?:(?:lar)?(?:ni|ning|ga|da|dan|dagi)|lar)$/u; // before these, ь stays: rolni = рольни
// A listed word spelled with a final ь, followed by a case or plural ending.
function suffixedCyr(lw) {
  for (let i = lw.length - 2; i > 2; i--) {
    const stem = lw.slice(0, i);
    const known = Object.hasOwn(CYRILLIC_WORDS, stem) ? CYRILLIC_WORDS[stem] : null;
    if (known?.endsWith("ь") && !MONTH_ENDINGS.test(known) && SOFT_SUFFIX.test(lw.slice(i))) return known + newWordToCyr(lw.slice(i));
  }
  return null;
}
function capsWord(w) {
  const letters = [...w].filter((c) => isAlpha(c) && !isAp(c)); // ʻ ʼ count as letters in Unicode
  return letters.length > 1 && letters.every(isUpper);
}
function sameCase(src, out) {
  if (capsWord(src)) return out.toUpperCase();
  return isUpper([...src][0]) ? out[0].toUpperCase() + out.slice(1) : out;
}
function applyCase(src, out, caps) {
  if (!isUpper(src)) return out;
  return caps ? out.toUpperCase() : out[0].toUpperCase() + out.slice(1);
}
function fencedCodeSpans(text) {
  const spans = [];
  const n = text.length;
  let pos = 0;
  while (pos < n) {
    FENCE_OPEN.lastIndex = pos;
    const m = FENCE_OPEN.exec(text);
    if (!m) break;
    const fence = m[1];
    const ch = fence[0];
    const flen = fence.length;
    const start = m.index;
    const nl = text.indexOf("\n", m.index + m[0].length);
    if (nl === -1) break;
    let cur = nl + 1, end = n, closed = false;
    while (cur <= n) {
      let lineEnd = text.indexOf("\n", cur);
      if (lineEnd === -1) lineEnd = n;
      const stripped = text.slice(cur, lineEnd).replace(/^[ \t]+/, "");
      let k = 0;
      while (k < stripped.length && stripped[k] === ch) k++;
      if (k >= flen && stripped.slice(k).trim() === "") {
        end = lineEnd;
        closed = true;
        break;
      }
      if (lineEnd === n) break;
      cur = lineEnd + 1;
    }
    if (closed) {
      spans.push([start, end]);
      pos = end + (end < n && text[end] === "\n" ? 1 : 0);
    } else {
      pos = nl + 1;
    }
  }
  return spans;
}

function protectedSpans(text) {
  const fenced = fencedCodeSpans(text);
  if (!fenced.length) return [...text.matchAll(PROTECT)].map((m) => [m.index, m.index + m[0].length]);
  const out = [];
  let cur = 0;
  for (const [fs, fe] of fenced) {
    if (cur < fs) {
      for (const m of text.slice(cur, fs).matchAll(PROTECT)) out.push([cur + m.index, cur + m.index + m[0].length]);
    }
    out.push([fs, fe]);
    cur = fe;
  }
  if (cur < text.length) {
    for (const m of text.slice(cur).matchAll(PROTECT)) out.push([cur + m.index, cur + m.index + m[0].length]);
  }
  return out;
}
const inSpans = (spans, s, e) => spans.some(([ps, pe]) => (ps <= s && s < pe) || (ps < e && e <= pe));

// Official Latin spellings that drop the y of я: сентябрь = sentabr, октябрь = oktabr (also with suffixes)
const MONTH_STEMS = [["сентябр", "sentabr", "сентабр"], ["октябр", "oktabr", "октабр"]];
// Bare month names keep ь in Cyrillic; with a suffix it is dropped (сентябрда), as the rules already do
const MONTHS_CYR = { sentabr: "сентябрь", oktabr: "октябрь", noyabr: "ноябрь", yanvar: "январь" };

function cyrWordToNew(word, issues, offset) {
  let out = cyrLettersToNew(word, issues, offset);
  const lw = word.toLowerCase();
  for (const [cyr, lat] of MONTH_STEMS) {
    if (lw.startsWith(cyr)) {
      const k = lat.indexOf("a"); // sentyabr -> sentabr: drop the y before that a
      if (out.slice(k, k + 1).toLowerCase() === "y") out = out.slice(0, k) + out.slice(k + 1);
      break;
    }
  }
  return out;
}

function monthStemToCyr(lw, out) {
  for (const [, lat, plain] of MONTH_STEMS) {
    if (lw.startsWith(lat) && out.toLowerCase().startsWith(plain)) {
      const k = plain.indexOf("а", 3); // sentabrda -> сентябрда, not сентабрда
      return out.slice(0, k) + (out[k] === out[k].toUpperCase() ? "Я" : "я") + out.slice(k + 1);
    }
  }
  return out;
}

function cyrLettersToNew(word, issues, offset) {
  const caps = capsWord(word);
  const chars = [...word];
  const out = [];
  chars.forEach((ch, i) => {
    const lo = ch.toLowerCase();
    const prev = i > 0 ? chars[i - 1].toLowerCase() : "";
    const nxt = i + 1 < chars.length ? chars[i + 1].toLowerCase() : "";
    let r;
    if (lo === "е") r = i === 0 || "аеёиоуэюяўъь".includes(prev) ? "ye" : "e";
    else if (lo === "ц") r = prev && "аеёиоуэюяў".includes(prev) ? "ts" : "s";
    else if (lo === "ъ") r = "еёюя".includes(nxt) && nxt || prev === "ў" ? "" : TUTUQ;
    else if (lo === "ь") r = "";
    else if (lo === "с" && nxt === "ҳ") r = "s" + TUTUQ; // Исҳоқ -> Isʼhoq, not Işoq
    else if (lo in CYR_SIMPLE) {
      r = CYR_SIMPLE[lo];
      if (lo === "щ") issues.push({ start: offset + i, end: offset + i + 1, kind: "ambiguous", message: "Щ has no fixed Uzbek Latin form; check the result", suggestion: null });
    } else if (isAp(ch)) r = TUTUQ;
    else { out.push(ch); return; }
    out.push(r ? applyCase(ch, r, caps) : r);
  });
  return out.join("");
}

// Arabic loanwords where s and h are two sounds (Исҳоқ, асҳоб, исҳол, мусҳаф, тасҳиҳ). The 1995 spelling
// separates them (Isʼhoq), but the tutuq is often dropped, and in the 2027 alphabet sh is never ş.
const S_H_STEMS = ["ishoq", "ashob", "ishol", "mushaf", "tashih"];
function sHSplit(word) {
  const lw = word.toLowerCase();
  for (const stem of S_H_STEMS) if (lw.startsWith(stem)) return stem.indexOf("sh");
  return -1;
}

function latWordToNew(word, issues, offset) {
  const caps = capsWord(word);
  const chars = [...word];
  const out = [];
  const split = sHSplit(word);
  let i = 0;
  while (i < chars.length) {
    const ch = chars[i], lo = ch.toLowerCase(), nxt = chars[i + 1] ?? "";
    // any apostrophe after o or g means oʻ/gʻ, except the tutuq sign itself (Moʼiz, from Моъиз)
    if ((lo === "o" || lo === "g") && isAp(nxt) && nxt !== TUTUQ) {
      if (lo === "o" && i + 2 >= chars.length && nxt !== TURNED_COMMA) { // the proper ʻ is never a closing quote
        issues.push({ start: offset + i, end: offset + i + 2, kind: "ambiguous", message: "o followed by an apostrophe at the end of a word: kept as written", suggestion: "ö" });
        out.push(ch + nxt);
      } else out.push(applyCase(ch, lo === "o" ? "ö" : "ğ", caps));
      i += 2; continue;
    }
    if (i === split) { out.push(ch + TUTUQ); i++; continue; } // Ishoq -> Isʼhoq, so it comes back as Исҳоқ
    if ((lo === "s" || lo === "c") && nxt.toLowerCase() === "h") {
      out.push(applyCase(ch, lo === "s" ? "ş" : "ç", caps));
      i += 2; continue;
    }
    out.push(isAp(ch) && (ch === TUTUQ || i < chars.length - 1) ? TUTUQ : ch);
    i++;
  }
  return out.join("");
}

function newWordToOld(word) {
  const caps = capsWord(word);
  return [...word].map((ch) => { const lo = ch.toLowerCase(); return lo in NEW_TO_OLD ? applyCase(ch, NEW_TO_OLD[lo], caps) : ch; }).join("");
}

function newWordToCyr(word) {
  const chars = [...word], lw = word.toLowerCase(), lchars = [...lw], caps = capsWord(word);
  const out = [];
  let i = 0;
  while (i < chars.length) {
    const ch = chars[i], lo = lchars[i], two = lo + (lchars[i + 1] ?? ""), prev = i > 0 ? lchars[i - 1] : "";
    const Y = { yo: "ё", yu: "ю", ya: "я", ye: "е" };
    if (two in Y) {
      let r = Y[two];
      // е after a consonant reads "e", so "ye" there was ъе or ье (объект, съезд, премьер)
      if (two === "ye" && prev && LAT_CONSONANTS.has(prev)) r = ("bsd".includes(prev) ? "ъ" : "ь") + r;
      out.push(isUpper(ch) ? (caps || r.length === 1 ? r.toUpperCase() : r[0].toUpperCase() + r.slice(1)) : r);
      i += 2; continue;
    }
    if (two === "ts" && /^ts(iya|ion|ent)/u.test(lchars.slice(i).join(""))) { out.push(isUpper(ch) ? "Ц" : "ц"); i += 2; continue; }
    if (lo === TUTUQ && prev === "s" && lchars[i + 1] === "h") { i++; continue; } // Isʼhoq -> Исҳоқ
    let r;
    if (lo === "e") r = i === 0 || "aeiouö".includes(prev) && prev ? "э" : "е";
    else if (lo in LAT_TO_CYR) r = LAT_TO_CYR[lo];
    else { out.push(ch); i++; continue; }
    out.push(isUpper(ch) || (caps && ch === TUTUQ) ? r.toUpperCase() : r);
    i++;
  }
  return out.join("");
}

function mapWords(text, fn) {
  const spans = protectedSpans(text);
  let out = "", pos = 0;
  for (const m of text.matchAll(WORD)) {
    const s = m.index, e = s + m[0].length;
    out += text.slice(pos, s) + fn(m[0], s, e, inSpans(spans, s, e) || inSnakeId(text, s, e));
    pos = e;
  }
  return out + text.slice(pos);
}

const OLD_MARK = new RegExp(`[oOgG][${AP_NO_TUTUQ}]|sh|ch|Sh|Ch|SH|CH`, "u");
export function detectScript(text) {
  let cyr = 0, lat = 0;
  for (const c of text) { if (isCyr(c)) cyr++; else if (isAlpha(c)) lat++; }
  if (!cyr && !lat) return "unknown";
  if (cyr && lat && Math.min(cyr, lat) / Math.max(cyr, lat) > 0.2) return "mixed";
  if (cyr > lat) return "cyrillic";
  let hasNew = false, hasOld = false;
  mapWords(text, (w, s, e, prot) => {
    if (prot || isBrand(w)) return w;
    const core = s > 0 && isQuotePair(text[s - 1], [...w].at(-1)) ? [...w].slice(0, -1).join("") : w;
    if (wordScript(core) !== "latin" || looksForeign(core)) return w;
    if (/[öğşçÖĞŞÇ]/u.test(core)) hasNew = true;
    const sp = sHSplit(core);
    const checkOld = sp >= 0 ? [...core].slice(0, sp).join("") + [...core].slice(sp + 2).join("") : core;
    if (OLD_MARK.test(checkOld)) hasOld = true;
    return w;
  });
  if (hasNew && hasOld) return "mixed";
  return hasNew ? "new" : "latin";
}

export function convert(text, to = "new", keep = null) {
  if (!["new", "latin", "cyrillic"].includes(to)) throw new Error("to must be 'new', 'latin' or 'cyrillic'");
  const keepL = new Set((keep ?? []).map((k) => k.toLowerCase()));
  const issues = [];
  const src = text.normalize("NFC").replace(/\u0219/gu, "ş").replace(/\u0218/gu, "Ş");
  const nw = mapWords(src, (w, s, e, prot) => {
    if (prot || keepL.has(stripAp(w.toLowerCase())) || isBrand(w)) return w;
    const [core, tail] = splitWordTail(src, s, e, w);
    return wordToNew(core, s, e - tail.length) + tail;
  });
  function wordToNew(w, s, e) {
    const script = wordScript(w);
    if (script === "mixed") { issues.push({ start: s, end: e, kind: "mixed_script", message: "Word mixes Cyrillic and Latin letters (often a look-alike letter typed by mistake)", suggestion: null }); return w; }
    if (script === "cyrillic") return cyrWordToNew(w, issues, s);
    if (foreignHere(w, src, s, e)) return w;
    return latWordToNew(w, issues, s);
  }
  if (to === "new") return { text: nw, issues };
  const out = mapWords(nw, (w, s, e, prot) => {
    // апрель, цемент: spellings Latin cannot show; also marks sath, fath as Uzbek despite "th"
    const lw = w.toLowerCase();
    const known = to !== "cyrillic" ? null : Object.hasOwn(MONTHS_CYR, lw) ? MONTHS_CYR[lw] : Object.hasOwn(CYRILLIC_WORDS, lw) ? CYRILLIC_WORDS[lw] : null;
    if (prot || keepL.has(stripAp(lw)) || isBrand(w) || (to === "cyrillic" && isRoman(w, nw, e)) || wordScript(w) !== "latin" || (foreignHere(w, nw, s, e) && !known)) return w;
    if (to === "latin") return newWordToOld(w);
    const word = known ?? (to === "cyrillic" ? suffixedCyr(lw) : null);
    return word ? sameCase(w, word) : monthStemToCyr(lw, newWordToCyr(w));
  });
  return { text: out, issues };
}

export const toNew = (text, keep) => convert(text, "new", keep).text;
export const toLatin = (text, keep) => convert(text, "latin", keep).text;
export const toCyrillic = (text, keep) => convert(text, "cyrillic", keep).text;

/** Key under which "Shahar", "şahar", "SHAHAR", "шаҳар" and "Ta'lim"/"talim" match. */
export const searchKey = (text) => toNew(text).toLowerCase().replace(AP_RE, "");

const LOOSE = { ö: "o", ğ: "g", ş: "s", ç: "c", x: "h" };
/** Forgiving key: "sahar" ~ "şahar", "xamma" ~ "hamma". */
export const looseKey = (text) => [...searchKey(text)].map((c) => LOOSE[c] ?? c).join("");

/** Array sort key in the official 2027 order (… O Ö P … S Ş Ç T …). */
export const sortKey = (text) => [...toNew(text).toLowerCase()].map((c) => ORDER.get(c) ?? ALPHABET.length + c.codePointAt(0));

/** Comparator for Array.prototype.sort. */
export function compare(a, b) {
  const ka = sortKey(a), kb = sortKey(b);
  for (let i = 0; i < Math.min(ka.length, kb.length); i++) if (ka[i] !== kb[i]) return ka[i] - kb[i];
  return ka.length - kb.length;
}

/** What would need changing for the 2027 alphabet, plus mixed-script words. */
export function check(text) {
  const issues = [];
  mapWords(text, (w, s, e, prot) => {
    if (prot || isBrand(w)) return w;
    const script = wordScript(w);
    if (script === "mixed") issues.push({ start: s, end: e, kind: "mixed_script", message: "Word mixes Cyrillic and Latin letters", suggestion: null });
    else if (script === "cyrillic") issues.push({ start: s, end: e, kind: "cyrillic", message: "Cyrillic word", suggestion: toNew(w) });
    else {
      const [core, tail] = splitWordTail(text, s, e, w);
      if (FOREIGN_LATIN.test(core)) {
        const hasI = core.includes("\u0130") || core.includes("\u0131");
        const fixed = hasI ? toNew(core.replace(/\u0131/gu, "i").replace(/\u0130/gu, "I")) + tail : null;
        const sug = fixed && fixed !== w ? fixed : null;
        issues.push({ start: s, end: e, kind: "foreign_letter", message: "Uses non-Uzbek letter (ı, İ, or ü); check spelling", suggestion: sug });
      } else if (!looksForeign(core)) {
        const n = toNew(core) + tail;
        if (n !== w) issues.push({ start: s, end: e, kind: "old_alphabet", message: "Uses the 1995 alphabet or a non-standard apostrophe", suggestion: n });
      }
    }
    return w;
  });
  return issues;
}

// ------------------------------------------------------------------ formatted pieces (Word runs)
// Same algorithm as Python's difflib.SequenceMatcher(autojunk=False), so both libraries put
// each converted character into the same piece.
function matchingBlocks(a, b) {
  const b2j = new Map();
  b.forEach((c, j) => { if (!b2j.has(c)) b2j.set(c, []); b2j.get(c).push(j); });
  const longest = (alo, ahi, blo, bhi) => {
    let bi = alo, bj = blo, size = 0, j2len = new Map();
    for (let i = alo; i < ahi; i++) {
      const next = new Map();
      for (const j of b2j.get(a[i]) ?? []) {
        if (j < blo) continue;
        if (j >= bhi) break;
        const k = (j2len.get(j - 1) ?? 0) + 1;
        next.set(j, k);
        if (k > size) { bi = i - k + 1; bj = j - k + 1; size = k; }
      }
      j2len = next;
    }
    return [bi, bj, size];
  };
  const blocks = [], queue = [[0, a.length, 0, b.length]];
  while (queue.length) {
    const [alo, ahi, blo, bhi] = queue.pop();
    const [i, j, k] = longest(alo, ahi, blo, bhi);
    if (!k) continue;
    blocks.push([i, j, k]);
    if (alo < i && blo < j) queue.push([alo, i, blo, j]);
    if (i + k < ahi && j + k < bhi) queue.push([i + k, ahi, j + k, bhi]);
  }
  blocks.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  const merged = [];
  for (const blk of blocks) {
    const last = merged.at(-1);
    if (last && last[0] + last[2] === blk[0] && last[1] + last[2] === blk[1]) last[2] += blk[2];
    else merged.push([...blk]);
  }
  merged.push([a.length, b.length, 0]);
  return merged;
}

function opcodes(a, b) {
  const ops = [];
  let i = 0, j = 0;
  for (const [ai, bj, size] of matchingBlocks(a, b)) {
    const tag = i < ai && j < bj ? "replace" : i < ai ? "delete" : j < bj ? "insert" : "";
    if (tag) ops.push([tag, i, ai, j, bj]);
    i = ai + size; j = bj + size;
    if (size) ops.push(["equal", ai, i, bj, j]);
  }
  return ops;
}

// Conversion never adds or removes whitespace, so words line up and are aligned one pair at a time.
function wordOpcodes(a, b) {
  const split = (cps) => cps.join("").split(/(\s+)/u).map((t) => [...t]);
  const ta = split(a), tb = split(b);
  const sameSpaces = ta.length === tb.length && ta.every((t, k) => k % 2 === 0 || t.join("") === tb[k].join(""));
  if (!sameSpaces) return opcodes(a, b);
  const ops = [];
  let ia = 0, ib = 0;
  ta.forEach((wa, k) => {
    const wb = tb[k];
    if (wa.join("") === wb.join("")) { if (wa.length) ops.push(["equal", ia, ia + wa.length, ib, ib + wb.length]); }
    else for (const [op, i1, i2, j1, j2] of opcodes(wa, wb)) ops.push([op, ia + i1, ia + i2, ib + j1, ib + j2]);
    ia += wa.length; ib += wb.length;
  });
  return ops;
}

/**
 * Convert text split into formatted pieces (Word runs, Google Docs text runs) as one text.
 * Words split across pieces convert as whole words (Ўзб|екистон -> Özb|ekiston), and each
 * output character goes to the piece its source character came from, so formatting stays put.
 */
export function convertRuns(texts, to = "new", keep = null) {
  const full = texts.join("");
  if (!full) return [...texts];
  const out = convert(full, to, keep).text;
  if (out === full) return [...texts];
  const owner = [];
  texts.forEach((t, i) => { for (const _ of t) owner.push(i); });
  const a = [...full], b = [...out];
  const pieces = texts.map(() => "");
  for (const [op, i1, i2, j1, j2] of wordOpcodes(a, b)) {
    if (op === "equal") for (let k = 0; k < j2 - j1; k++) pieces[owner[i1 + k]] += b[j1 + k];
    else if (op === "replace" || op === "insert") {
      const srcLen = i2 - i1;
      for (let k = 0; k < j2 - j1; k++) {
        // spread the replacement over the replaced characters (sh -> ş keeps the first run)
        const src = srcLen ? i1 + Math.floor((k * srcLen) / (j2 - j1)) : Math.max(i1 - 1, 0);
        pieces[owner[Math.min(src, owner.length - 1)]] += b[j1 + k];
      }
    }
  }
  return pieces;
}

// Opt-in informal Uzbek chat normalizer (never invoked by default in toNew/convert).
const CHAT_WORDS = new Map([
  ["kere", "kerak"], ["kerek", "kerak"], ["keremi", "kerakmi"],
  ["keyn", "keyin"], ["kegin", "keyin"],
  ["xozir", "hozir"], ["hozi", "hozir"], ["xozircha", "hozircha"], ["xozirgi", "hozirgi"],
  ["xamma", "hamma"], ["xammaga", "hammaga"], ["xammasi", "hammasi"],
  ["hursand", "xursand"], ["hohlasa", "xohlasa"], ["xoxlasa", "xohlasa"],
  ["habar", "xabar"], ["huddi", "xuddi"], ["hullas", "xullas"], ["suxbat", "suhbat"],
  ["raxmat", "rahmat"], ["xech", "hech"], ["xec", "hech"], ["hec", "hech"],
  ["nme", "nima"], ["nma", "nima"], ["nmaga", "nimaga"],
  ["qande", "qanday"], ["qandey", "qanday"], ["qanaq", "qanaqa"],
  ["shunaq", "shunaqa"], ["bunaq", "bunaqa"],
  ["qerga", "qayerga"], ["qerda", "qayerda"], ["blmadim", "bilmadim"],
  ["lkn", "lekin"], ["msln", "masalan"],
  ["sz", "siz"], ["szga", "sizga"], ["szni", "sizni"], ["szdan", "sizdan"],
  ["bogan", "boʻlgan"], ["bogani", "boʻlgani"], ["bulgan", "boʻlgan"], ["bulgani", "boʻlgani"],
  ["bomidi", "boʻlmaydi"], ["bomidimi", "boʻlmaydimi"], ["bulmaydi", "boʻlmaydi"],
  ["buldi", "boʻldi"], ["bulsa", "boʻlsa"], ["busa", "boʻlsa"],
  ["buladi", "boʻladi"], ["buladimi", "boʻladimi"], ["bopti", "boʻpti"],
  ["uzi", "oʻzi"], ["uzim", "oʻzim"], ["uziz", "oʻzingiz"],
  ["zur", "zoʻr"], ["tugri", "toʻgʻri"], ["togri", "toʻgʻri"], ["notogri", "notoʻgʻri"],
  ["kup", "koʻp"], ["kotta", "katta"],
  ["royxatdan", "roʻyxatdan"], ["ruyxatdan", "roʻyxatdan"], ["ruyhatdan", "roʻyxatdan"],
  ["oquv", "oʻquv"], ["oquvchi", "oʻquvchi"],
  ["talim", `ta${TUTUQ}lim`], ["malumot", `ma${TUTUQ}lumot`], ["etibor", `e${TUTUQ}tibor`],
  ["yani", `ya${TUTUQ}ni`], ["bazi", `ba${TUTUQ}zi`], ["maqul", `ma${TUTUQ}qul`],
  ["mano", `ma${TUTUQ}no`], ["manoli", `ma${TUTUQ}noli`],
  ["tasir", `ta${TUTUQ}sir`], ["tasirchan", `ta${TUTUQ}sirchan`],
  ["ucun", "uchun"], ["uchn", "uchun"], ["qacon", "qachon"],
  ["yaxwi", "yaxshi"], ["yahshi", "yaxshi"],
]);

/** Opt-in normalizer for common informal Uzbek chat spellings and abbreviations. */
export function normalizeChat(text, to = "new", keep) {
  const keepL = new Set((keep ?? []).map((k) => k.toLowerCase()));
  const normalized = mapWords(text, (w, s, e, prot) => {
    const lw = w.toLowerCase();
    if (prot || keepL.has(stripAp(lw)) || isBrand(w)) return w;
    const rep = CHAT_WORDS.get(lw);
    if (!rep) return w;
    if (w === w.toUpperCase() && w !== w.toLowerCase() && w.length > 1) return rep.toUpperCase();
    if (w[0] === w[0].toUpperCase() && w[0] !== w[0].toLowerCase()) return rep[0].toUpperCase() + rep.slice(1);
    return rep;
  });
  return to === null ? normalized : convert(normalized, to, keep).text;
}
