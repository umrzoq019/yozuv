"""Core conversion between Uzbek Cyrillic, the 1995 Latin alphabet and the 2027 alphabet.

The 2027 alphabet (Law ÖRQ-1184, in force 22 April 2027) replaces Oʻ, Gʻ, Sh, Ch with Ö, Ğ, Ş, Ç.
Every input is first converted to the 2027 alphabet (the internal form), then to the target.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from ._cyrillic_words import WORDS as CYRILLIC_WORDS
from ._brands import BRANDS

# --------------------------------------------------------------------------- characters
TUTUQ = "\u02bc"          # ʼ  MODIFIER LETTER APOSTROPHE: the official tutuq sign
TURNED_COMMA = "\u02bb"   # ʻ  MODIFIER LETTER TURNED COMMA: the mark in oʻ and gʻ (1995 alphabet)
APOSTROPHES = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b"   # every mark people type for ʻ or ʼ
_AP = re.escape(APOSTROPHES)

# Official order of the 2027 alphabet (Article 1 of the law), then the tutuq sign.
ALPHABET = ["a", "b", "d", "e", "f", "g", "ğ", "h", "i", "j", "k", "l", "m", "n", "o", "ö",
            "p", "q", "r", "s", "ş", "ç", "t", "u", "v", "x", "y", "z", TUTUQ]
_ORDER = {c: i for i, c in enumerate(ALPHABET)}

CYR_VOWELS = set("аеёиоуэюяўАЕЁИОУЭЮЯЎ")
LAT_VOWELS = set("aeiouöAEIOUÖ")

_CYR_SIMPLE = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ж": "j", "з": "z", "и": "i", "й": "y",
    "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ч": "ç", "ш": "ş", "щ": "şç", "э": "e", "ё": "yo", "ю": "yu",
    "я": "ya", "ў": "ö", "қ": "q", "ғ": "ğ", "ҳ": "h", "ы": "i",
}

_LAT_TO_CYR = {
    "a": "а", "b": "б", "d": "д", "e": "е", "f": "ф", "g": "г", "ğ": "ғ", "h": "ҳ", "i": "и",
    "j": "ж", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "ö": "ў", "p": "п", "q": "қ",
    "r": "р", "s": "с", "ş": "ш", "ç": "ч", "t": "т", "u": "у", "v": "в", "x": "х", "y": "й",
    "z": "з", TUTUQ: "ъ",
}

# Romanian s-comma is often typed for ş; the dotless/dotted Turkish i are left alone.
_LOOKALIKE = str.maketrans({"\u0219": "ş", "\u0218": "Ş"})

# Text that must never be changed: URLs (including bare domains), e-mail addresses, @handles,
# #hashtags, Markdown link targets, file paths and names, HTML tags, {template} placeholders,
# inline code and fenced code blocks.
_TLD = r"(?:com|org|net|uz|ru|io|dev|app|me|ai|edu|gov|info|biz|co|uk|de|kz|kg|tj|tm|az|tr|tv|gg|cc|ly|xyz|tech|site|online)"
_PROTECT = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]+"
    r"|(?<!\w)@\w+"
    rf"|(?<!\w)#\w+(?:[{_AP}]\w+)*"
    r"|(?<=\]\()[^\s()]+"
    r"|`[^`]*`"
    r"|(?<![\w./-])[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+){2,}"
    r"|(?<![\w./-])[A-Za-z0-9_.-]+/[A-Za-z0-9_-]+\.[A-Za-z0-9]{1,8}(?![A-Za-z0-9_-])"
    rf"|(?<![A-Za-z0-9._/-])(?:[A-Za-z0-9-]+\.)+(?:[a-z]{{2,24}}/[^\s<>\")\]]*|{_TLD}(?![A-Za-z0-9_-]))"
    r"|(?<![A-Za-z0-9_])[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.(?:sh|bash|zsh|fish|csh|patch|chm|cshtml|shtml|py|js|mjs|ts|tsx|jsx|json|yml|yaml|toml|md|txt|csv|html|css|xml|php|java|exe|apk|zip|rar|pdf|doc|docx|xls|xlsx|ppt|pptx|png|jpg|jpeg|gif|svg|webp|mp3|mp4)(?![A-Za-z0-9_-])"
    r"|(?<![A-Za-z0-9_\\])(?:[A-Za-z]:|\\\\[A-Za-z0-9_.$-]+)\\[^\s\x22<>|]*|(?<![A-Za-z0-9_./<-])(?:~|\.\.?)?/(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]*|</?[A-Za-z][A-Za-z0-9-]*\s*/?>|<[A-Za-z][A-Za-z0-9-]*\s[^<>]*=[^<>]*>|\$\{[^{}\s]*\}|\{\{?[A-Za-z_][A-Za-z0-9_.]*\}\}?"
)
# II–XXXIX stay Latin in Cyrillic text (XIX аср); a lone I, V or X only before "asr".
_ROMAN = re.compile(r"(?=[IVX])X{0,3}(?:IX|IV|V?I{0,3})")
_BEFORE_ASR = re.compile(r"[\s-]*asr", re.IGNORECASE)


def _is_roman(word: str, text: str, end: int) -> bool:
    return bool(_ROMAN.fullmatch(word)) and (len(word) > 1 or bool(_BEFORE_ASR.match(text, end)))


_FENCE_OPEN = re.compile(r"^[ \t]*(`{3,}|~{3,})", re.M)
# Turkish/non-Uzbek Latin letters often leaked by keyboards or LLMs into 2027-alphabet text.
_FOREIGN_LATIN = re.compile(r"[\u0130\u0131\u00fc\u00dc]")


def _fenced_code_spans(text: str) -> list[tuple[int, int]]:
    """Linear scan for Markdown fenced code blocks (``` or ~~~) so inner backticks never break out."""
    spans: list[tuple[int, int]] = []
    pos = 0
    n = len(text)
    while pos < n:
        m = _FENCE_OPEN.search(text, pos)
        if not m:
            break
        fence = m.group(1)
        ch = fence[0]
        flen = len(fence)
        start = m.start()
        nl = text.find("\n", m.end())
        if nl == -1:
            break
        cur = nl + 1
        end = n
        closed = False
        while cur <= n:
            line_end = text.find("\n", cur)
            if line_end == -1:
                line_end = n
            stripped = text[cur:line_end].lstrip(" \t")
            k = 0
            while k < len(stripped) and stripped[k] == ch:
                k += 1
            if k >= flen and stripped[k:].strip(" \t\r") == "":
                end = line_end
                closed = True
                break
            if line_end == n:
                break
            cur = line_end + 1
        if closed:
            spans.append((start, end))
            pos = end + (1 if end < n and text[end] == "\n" else 0)
        else:
            pos = nl + 1
    return spans


def _protected_spans(text: str) -> list[tuple[int, int]]:
    spans = _fenced_code_spans(text)
    if not spans:
        return [(m.start(), m.end()) for m in _PROTECT.finditer(text)]
    # Only scan outside fenced blocks so inner backticks cannot escape or skew subsequent matches.
    out: list[tuple[int, int]] = []
    cur = 0
    for fs, fe in spans:
        if cur < fs:
            out.extend((cur + m.start(), cur + m.end()) for m in _PROTECT.finditer(text[cur:fs]))
        out.append((fs, fe))
        cur = fe
    if cur < len(text):
        out.extend((cur + m.start(), cur + m.end()) for m in _PROTECT.finditer(text[cur:]))
    return out


def _in_snake_id(text: str, s: int, e: int) -> bool:
    """True if the word is part of a snake_case identifier (word_word), not Markdown _italic_."""
    return (
        (s >= 2 and text[s - 1] == "_" and text[s - 2].isalnum())
        or (e + 1 < len(text) and text[e] == "_" and text[e + 1].isalnum())
    )


def _in_protected(spans: list[tuple[int, int]], s: int, e: int) -> bool:
    return any(ps <= s < pe or ps < e <= pe for ps, pe in spans)


def _numeric_ranges() -> str:
    """Characters Python's \\w counts but that are not letters: ² ₆ ½ Ⅻ (as JavaScript's \\p{L} sees it)."""
    cps = [c for c in range(0x30000) if chr(c).isnumeric() and not chr(c).isdecimal()]
    out, start = [], cps[0]
    for prev, cur in zip(cps, cps[1:] + [None]):
        if cur != prev + 1 if cur is not None else True:
            out.append(re.escape(chr(start)) + ("-" + re.escape(chr(prev)) if prev != start else ""))
            start = cur
    return "".join(out)


_L = rf"[^\W\d_{_numeric_ranges()}]"   # a letter, as \p{L}
# A word: letters (any script), optionally joined by apostrophes, with an optional trailing apostrophe.
_WORD = re.compile(rf"{_L}(?:{_L}|[{_AP}](?={_L}))*[{_AP}]?")


@dataclass
class Issue:
    start: int
    end: int
    kind: str
    message: str
    suggestion: str | None = None


@dataclass
class Result:
    text: str
    issues: list[Issue] = field(default_factory=list)

    def __str__(self) -> str:
        return self.text


# --------------------------------------------------------------------------- helpers
def _is_cyr(ch: str) -> bool:
    return "\u0400" <= ch <= "\u04ff"


def _word_script(word: str) -> str:
    cyr = sum(_is_cyr(c) for c in word)
    lat = sum(c.isalpha() and not _is_cyr(c) for c in word)
    if cyr and lat:
        return "mixed"
    return "cyrillic" if cyr else "latin"


_UZ_LATIN = set("abcdefghijklmnopqrstuvwxyzöğşç")
_UZBEK_MARK = re.compile(rf"[og][{_AP.replace(TUTUQ, '')}].|[öğ]")


def _is_brand(word: str) -> bool:
    """ChatGPT, Chrome, Chevrolet… also with a suffix after an apostrophe (Chrome’da)."""
    return re.split(f"[{_AP}]", word.lower(), maxsplit=1)[0] in BRANDS


# Common English / developer words with sh or ch that are not Uzbek words.
# Filtered from MIT-licensed yangicha-alifbo english_reject.txt against Uzbek dictionaries.
_ENGLISH_WORDS = frozenset("""
abolish abolished abolishing ache aches achievable achieve achieved achievement achievements
achieves achieving achilles aching alchemist alchemy aldrich ambush ambushed amish anarchism
anarchist anarchists anarchy anchor anchorage anchored anchors anguish antichrist antioch apache
appalachian approach approached approaches approaching arch archaeologist archaeologists
archaeology archbishop arched archer archers archery arches archibald archie archipelago
archival archive archived archives armchair ash ashamed ashe asher ashes asheville ashland
ashley ashore ashton asshole assholes astonished astonishing attach attached attaches attaching
attachment attachments avalanche ayrshire bach bachelor bachelorette bachelors balochistan
banish banished bash bashed bashing batch batches battleship beach beaches beech bench benches
benchmark benchmarks berkshire biochemistry biotech biotechnology birch bishop bishops bitch
bitches bitching bitchy blanchard blanche bleach bleached bleaching bloodshed blush blushing
bombshell bookshop bosch botched branch branched branches branching breach breached breaches
british brochure brochures brooch brunch brush brushed brushes brushing buchanan bucharest
bullish bullshit bunch busch bush bushes butch butcher butchered butchers cash chain chained
chains chair chaired chairman chairmen chairperson chairs chakra chalet chalk challenge
challenged challenger challengers challenges challenging chalmers chamber chamberlain chambers
chameleon champ champagne champaign champion championed champions championship championships
champs chandelier chandler chandra chanel change changed changelog changer changes changing
channel channeling channels channing chant chanting chants chaos chapel chaplain chaplin chaps
chapter chapters char charge charged charger chargers charges charging chariot charisma
charitable charities charity charles charleston charley charlie charlotte charlottesville
charlton charmed charming charms charred chars chart charter chartered charters charting charts
chas chase chased chaser chases chasing chassis chastity chat chatbot chateau chats chattanooga
chatted chatter chatting chauffeur chavez cheap cheaper cheapest cheaply cheat cheated cheater
cheaters cheating cheats cheddar cheek cheeks cheeky cheer cheered cheerful cheering cheerleader
cheerleaders cheerleading cheers cheery cheese cheeseburger cheeses cheesy cheetah chef chefs
chelsea cheltenham chem chemist chemistry chemists chemo chen cheney cheng chennai cheque
cheques cher cherish cherished chernobyl cherokee cherries cherry cheryl chesapeake cheshire
chess chest chester chesterfield chestnut chests cheung chevrolet chevron chevy cheyenne
chichester chick chicken chief chiefly chiefs chihuahua child childhood childish childless
children childrens childs chile chilean chill chilled chilli chilling chills chilly chime chimes
chimney chimneys china chinese chip chipotle chipped chipping chips chivalry chloe chloride
chlorine chmod choir choke choked choking cholera cholesterol chomsky choose chooses choosing
chopped chopper chopping chopra chops choral chord chords chore chores chorus chose chosen chris
chrissy christ christchurch christensen christi christian christianity christians christie
christina christine christmas christy chrome chromium chromosome chromosomes chronology chroot
chrysler chubby chunk chunks chunky church churches churchill churn churning chute coach couch
crash crashed crush crushed danish dash dashboard dashed dashing dealership dealerships demolish
demolished derbyshire detach detached detachment deutsch deutsche deutschland dichotomy dietrich
diminish diminished diminishes diminishing discharge discharged discharges dish dishes dishonest
dishonesty dispatch dispatched dispatcher dispatches distinguish distinguished distinguishes
distinguishing ditch ditched ditches ditching dorchester douche drenched duchess duchy dutch
dutchman each echo echoed echoes echoing embellished enchanted enchanting english englishman
enoch enrich enriched enriching enrichment enshrined entrenched entrepreneurship epoch establish
established establishes establishing establishment establishments etched etching eucharist
exchange exchanged exchanges exchanging exchequer extinguish extinguished eyelashes fashion
fashionable fashioned fashions fetch fetched fetches fetching fetish finch finish finished
finisher finishes finishing finnish fischer fish fished fisher fisheries fisherman fishermen
fishery fishes fishing fishy fitch flagship flash flashback flashed flashers flashes flashing
flashy flemish flesh fletcher flourish flourished flourishing flush flushed flushing foolish
foolishness franchise franchises french frenchman fresh fresher freshly freshman freshmen
freshness friedrich friendship friendships fukushima furnish furnished furnishing furnishings
garnish glitch glitches goldfish gorbachev gosh gotcha grandchild grandchildren grasshopper
greenish gretchen gunshot gunshots hamish hampshire handkerchief handshake hardship hardships
harsh harsher harshly hash hashtag hashtags hatch hatched hatches hatchet hatching headache
headaches heartache heinrich hershey hertfordshire hierarchy hiroshima hirsch hitachi hitch
horseshoe hotpatch hunch hutch hutchinson impeach impeached impeachment impoverished inch inches
indistinguishable interchange interchangeable internship internships irish irishman itch itching
itchy jellyfish jericho joachim josh joshua kardashian ketchup kinship kitchen kitchens koch
kosher lash lashed lashes lashing latch launch launched launcher launchers launches launching
lavish leach leadership leash leech liechtenstein loch logitech lordship lunch luncheon lunches
lunchtime lush lynch lynching machado machete machine machinery machines machining macho
maharashtra makeshift manchester march marched marches marching marsh marsha marshal marshall
marshals marshes mash mashed massachusetts masterchef match matched matches matching matchmaking
matchup mech mechanism mechanisms melancholy membership memberships merch merchandise
merchandising merchant merchants mesh mich michael michaels michel michelangelo michele michelin
michelle michigan milkshake mischief mischievous mishap mismatch mitch mitchell mitochondria
mitochondrial mitsubishi monarch monarchs monarchy monochrome moustache much munch munich
murdoch mushroom mushrooms mustache nacho nanotechnology nash nashville natasha niche niches
nicholas nicholls nichols nicholson nietzsche notch notched nourishment nutshell nvarchar
offshore orchard orchards orchestra orchestral orchestrated orchid orchids ostrich ouch
outlandish outreach overarching oxfordshire parachute parchment parish parishes parishioners
parochial parrish partnership partnerships patch patched patches patriarch patriarchal
patriarchy peach peaches penchant perch perched perish perished pikachu pinch pinched pinching
pitch pitched pitcher pitchers pitches pitchfork pitching plush poaching polish polished
polishing porch porsche posh pouch pradesh preach preached preacher preachers preaching prefetch
premiership preschool pritchard psych psyche psychiatrist psychiatrists psychiatry psycho
psychoanalysis psychologist psychologists psychology psychosis publish published publisher
publishers publishes publishing punch punched punches punching punish punishable punished
punishing punishment punishments purchase purchased purchaser purchasers purchases purchasing
push pushed pushes pushing pushy rachael rachel ranch rancher ranchers rancho rash ratchet reach
reached reaches reaching readership recharge reddish refetch refresh refreshed refreshing
refreshments refurbished refurbishment reich relationship relationships relaunch relinquish
relish rematch replenish rescheduled research researched researcher researchers researches
researching rich richard richards richardson richer riches richest richie richly richmond
richness richter ritchie roach rochdale roche rochelle rochester rubbish rush rushed rushes
rushing sachs sanchez sash sch schedule scheduled schedules scheduling schema scheme schemes
scheming schiff schiller schism schmidt schneider scholar scholarly scholars scholarship
scholarships scholes school schoolboy schooled schoolers schoolgirl schooling schools schooner
schroeder schultz schulz schumacher schumer schuster screenshot screenshots search searched
searches searching selfish selfishness shabby shade shaded shades shading shady shaft shafts
shag shaggy shake shaken shakes shakespeare shaking shakira shaky shall shalom shalt shambles
shame shamed shameful shameless shampoo shannon shape shaped shapes shaping shapiro shaq shard
shards share shared shareholder shareholders shares sharing shark sharks sharon sharp sharpe
sharpen sharpened sharpening sharper sharpest sharply sharpness shatter shattered shattering
shaun shave shaved shaving she shear shed shedding sheds sheehan sheen sheep sheer sheeran sheet
sheets sheffield sheila shelby sheldon shelf shell shelled shelley shellfish shelling shells
shelly shelter sheltered shelters shelton shelved shelves shenanigans shenzhen shepard sheppard
sheridan sheriff sheriffs sherman sherry sheryl shetland shield shielded shielding shields shift
shifted shifter shifting shifts shilling shillings shine shined shines shingles shining shinji
shiny ship shipbuilding shipment shipments shipped shipper shippers shipping ships shipyard
shire shirley shirt shirtless shirts shit shite shits shitting shitty shiver shivering shock
shocked shocking shoddy shoe shoemaker shoes shone shook shoot shooter shooters shooting
shootings shootout shoots shop shopped shopper shoppers shopping shops shore shoreline shores
short shortage shortages shorten shortened shortening shorter shortest shortfall shortlist
shortlisted shortly shorts shortstop shorty shot shotgun shotguns shots should shoulda shoulder
shoulders shouldnt shout shouted shouting shoutout shouts shove shoved shovel shoving show
showed showing shows shrapnel shred shredded shreds shrek shrimp shrine shrines shrink shrinking
shrinks shropshire shroud shrub shrubs shrug shrugged shrugs shrunk shudder shuffle shuffling
shunned shut shutout shuts shutter shutters shutting shuttle shy sichuan sketch sketches
sketching sketchy skirmish slash slashed slashes slashing sluggish smash smashed smashes
smashing snapchat snapshot snapshots snatch snatched snitch spanish speech speeches speechless
spinach splash splashed splashing sponsorship sportsmanship spreadsheet squash squishy ssh
staffordshire starch starfish starship stash staunch steamship stench stitch stitched stitches
stitching stomach stomachs stretch stretched stretcher stretches stretching stylesheet stylish
subbranch such sunshine surcharge synchronization synchronized synchronous teach teacher
teachers teaches teaching teachings tech technique techniques techno technologies technology
torch torches toshiba touch touched touches touching touchy trash trashed trashy treacherous
treachery trench trenches trish troubleshooting turkish ulrich unchanged uncharted unfinished
unleash unleashed unmatched unpublished unshift unstash untouchable untouched usher ushered
vanish vanished vanishes vanishing varchar varnish vouch voucher vouchers yacht yachts yiddish
yorkshire zach zachary zsh zurich
""".split())
# Neighbours that show a sentence is English, or Uzbek. Words Uzbek also uses (it, or, on, had) are left out.
_ENGLISH_CONTEXT = frozenset("and are been but could did does for from have his how is its just like love my our should some than that the their them then there these they this those very was we were what when where which who why will with would you your".split())
_UZBEK_CONTEXT = frozenset("baland bu emas juda oq past shu uy va xona".split())
_BOTH_LANGUAGES = frozenset(("shift",))           # listed English words that are also Uzbek (shift = ceiling)
_UZBEK_ENDING = re.compile(r"(?:ning|ni|da|ga|dan|lar)$")
_NEAR = re.compile(r"[ \t,;:()«»“”\"-]*")             # what may stand between neighbours of one sentence
_UZ_SUFFIX = re.compile(r"^(?:da|ga|qa|ka|ta|ni|dan|ning|dagi|gacha|dek|day|siz|lik|lar[a-z]*)$")


def _is_quote_pair(open_ch: str, close_ch: str) -> bool:
    if not open_ch or not close_ch or close_ch in (TURNED_COMMA, TUTUQ):
        return False
    return (open_ch == close_ch and open_ch in ("'", "`", "\u2019", "\u201b")) or (
        open_ch in ("\u2018", "\u201b") and close_ch in ("\u2019", "'")
    )


def _looks_foreign(word: str) -> bool:
    """Latin words Uzbek spelling never produces are left alone: ones with w, th, ph, gh,
    c outside ch, or letters outside the Uzbek alphabet (WhatsApp, Shanghai, Photoshop, Açaí),
    and brand names that start with a small i or e followed by a capital, or with any small
    letter followed by a capital in words of 4+ letters (iPhone, iOS, eBay, xBet; not kVt).
    A word with oʻ, gʻ, ö or ğ is always Uzbek (koʻphad)."""
    lw = word.lower()
    if _UZBEK_MARK.search(lw):
        return False
    if lw in _ENGLISH_WORDS:
        return True
    parts = re.split(f"[{_AP}]", lw)
    if len(parts) == 2 and _UZ_SUFFIX.match(parts[1]) and parts[0] in _ENGLISH_WORDS:
        return True
    letters = [c for c in lw if c.isalpha() and c not in APOSTROPHES]
    if word[:1].islower() and any(c.isupper() for c in word[1:]) and (len(letters) >= 4 or lw[0] in "ie"):
        return True
    if any(c not in _UZ_LATIN for c in letters):
        return True
    return re.search(r"w|th|ph|gh|c(?!h)", lw) is not None


def _neighbours(text: str, s: int, e: int) -> list[str]:
    """The words right before and after text[s:e] in the same sentence, lowercased."""
    found = []
    before = None
    for m in _WORD.finditer(text, max(0, s - 40), s):
        before = m
    if before and _NEAR.fullmatch(text[before.end():s]):
        found.append(before.group().lower())
    after = _WORD.search(text, e)
    if after and _NEAR.fullmatch(text[e:after.start()]):
        found.append(after.group().lower())
    return found


def _foreign_here(word: str, text: str, s: int, e: int) -> bool:
    """_looks_foreign, helped by the neighbouring words for words with sh or ch."""
    lw = word.lower()
    foreign = _looks_foreign(word)
    if _UZBEK_MARK.search(lw) or ("sh" not in lw and "ch" not in lw):
        return foreign
    near = _neighbours(text, s, e)
    english = any(w in _ENGLISH_CONTEXT for w in near)
    uzbek = any(_UZBEK_MARK.search(w) or "ş" in w or "ç" in w or w in _UZBEK_CONTEXT or _UZBEK_ENDING.search(w)
                for w in near if w not in _ENGLISH_CONTEXT and not _looks_foreign(w))
    if lw in _BOTH_LANGUAGES:
        return english or not uzbek
    return foreign or (english and not uzbek)


def _apply_case(src: str, out: str, all_caps: bool) -> str:
    """Give `out` (lowercase, 1-2 letters) the case of the source letter `src`."""
    if not src.isupper():
        return out
    return out.upper() if all_caps else out[:1].upper() + out[1:]


def _same_case(src: str, out: str) -> str:
    """Give a lowercase word the case pattern of `src`: ALL CAPS, Capitalised or lowercase."""
    if _caps_word(src):
        return out.upper()
    return out[:1].upper() + out[1:] if src[:1].isupper() else out


def _caps_word(word: str) -> bool:
    letters = [c for c in word if c.isalpha() and c not in APOSTROPHES]   # ʻ ʼ count as letters in Unicode
    return len(letters) > 1 and all(c.isupper() for c in letters)


# --------------------------------------------------------------------------- to the 2027 alphabet
# Official Latin spellings that drop the y of я: сентябрь = sentabr, октябрь = oktabr (also with suffixes)
_MONTH_STEMS = (("сентябр", "sentabr", "сентабр"), ("октябр", "oktabr", "октабр"))
# Bare month names keep ь in Cyrillic; with a suffix it is dropped (сентябрда), as the rules already do
_MONTHS_CYR = {"sentabr": "сентябрь", "oktabr": "октябрь", "noyabr": "ноябрь", "yanvar": "январь"}


def _cyr_word_to_new(word: str, issues: list[Issue], offset: int) -> str:
    out = _cyr_letters_to_new(word, issues, offset)
    lw = word.lower()
    for cyr, lat, _ in _MONTH_STEMS:
        if lw.startswith(cyr):
            k = lat.index("a")          # sentyabr -> sentabr: drop the y before that a
            if out[k:k + 1].lower() == "y":
                out = out[:k] + out[k + 1:]
            break
    return out


def _cyr_letters_to_new(word: str, issues: list[Issue], offset: int) -> str:
    caps = _caps_word(word)
    out = []
    n = len(word)
    for i, ch in enumerate(word):
        lo = ch.lower()
        prev = word[i - 1].lower() if i > 0 else ""
        nxt = word[i + 1].lower() if i + 1 < n else ""
        if lo == "е":
            r = "ye" if (i == 0 or prev in "аеёиоуэюяўъь") else "e"
        elif lo == "ц":
            r = "ts" if prev and prev in "аеёиоуэюяў" else "s"
        elif lo == "ъ":
            r = "" if ((nxt and nxt in "еёюя") or prev == "ў") else TUTUQ  # kept at the end: жомеъ -> jomeʼ
        elif lo == "ь":
            r = ""
        elif lo == "с" and nxt == "ҳ":
            r = "s" + TUTUQ
        elif lo in _CYR_SIMPLE:
            r = _CYR_SIMPLE[lo]
            if lo == "щ":
                issues.append(Issue(offset + i, offset + i + 1, "ambiguous", "Щ has no fixed Uzbek Latin form; check the result", None))
        elif ch in APOSTROPHES:
            r = TUTUQ
        else:
            out.append(ch)
            continue
        out.append(_apply_case(ch, r, caps) if r else r)
    return "".join(out)


# Arabic loanwords where s and h are two sounds (Исҳоқ, асҳоб, исҳол, мусҳаф, тасҳиҳ). The 1995 spelling
# separates them (Isʼhoq), but the tutuq is often dropped, and in the 2027 alphabet sh is never ş.
_S_H_STEMS = ("ishoq", "ashob", "ishol", "mushaf", "tashih")


def _s_h_split(word: str) -> int:
    """Index of the s in a known s+h word written without the tutuq (Ishoq, ashoblar), or -1."""
    lw = word.lower()
    for stem in _S_H_STEMS:
        if lw.startswith(stem):
            return stem.index("sh")
    return -1


def _lat_word_to_new(word: str, issues: list[Issue], offset: int) -> str:
    """Normalise a Latin word written in the 1995 alphabet, the 2027 alphabet or a mix of both."""
    caps = _caps_word(word)
    out = []
    i, n = 0, len(word)
    split = _s_h_split(word)
    while i < n:
        ch = word[i]
        lo = ch.lower()
        nxt = word[i + 1] if i + 1 < n else ""
        # any apostrophe after o or g means oʻ/gʻ, except the tutuq sign itself (Moʼiz, from Моъиз)
        if lo in "og" and nxt and nxt in APOSTROPHES and nxt != TUTUQ:
            at_end = i + 2 >= n
            if lo == "o" and at_end and nxt != TURNED_COMMA:
                # "radio'" is far more often a closing quote than a word ending in oʻ; the proper ʻ is never a quote
                issues.append(Issue(offset + i, offset + i + 2, "ambiguous", "o followed by an apostrophe at the end of a word: kept as written", "ö"))
                out.append(ch + nxt)
            else:
                out.append(_apply_case(ch, "ö" if lo == "o" else "ğ", caps))
            i += 2
            continue
        if i == split:
            out.append(ch + TUTUQ)      # Ishoq -> Isʼhoq, so it comes back as Исҳоқ
            i += 1
            continue
        if lo in "sc" and nxt.lower() == "h":
            out.append(_apply_case(ch, "ş" if lo == "s" else "ç", caps))
            i += 2
            continue
        if ch in APOSTROPHES and (ch == TUTUQ or i < n - 1):
            out.append(TUTUQ)
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _to_new(text: str, issues: list[Issue], keep: set[str] | None) -> str:
    keep_l = {k.lower() for k in keep} if keep else set()
    pieces, pos = [], 0
    protected = _protected_spans(text)

    for m in _WORD.finditer(text):
        s, e = m.span()
        word = m.group()
        pieces.append(text[pos:s])
        pos = e
        if _in_protected(protected, s, e) or _in_snake_id(text, s, e) or word.lower().strip(APOSTROPHES) in keep_l or _is_brand(word):
            pieces.append(word)
            continue
        word, tail = _split_word_tail(text, s, e, word)
        pieces.append(_word_to_new(word, issues, s, text))
        pieces.append(tail)
    pieces.append(text[pos:])
    return "".join(pieces)


def _split_word_tail(text: str, s: int, e: int, word: str) -> tuple[str, str]:
    """Separate a closing quote or double-prime mark from the end of a matched word."""
    nxt = text[e:e + 1]
    quoted_og = (
        s > 0
        and word[-1] in APOSTROPHES
        and bool(nxt)
        and _is_quote_pair(text[s - 1], nxt)
        and (
            word[-2:-1].lower() == "g"
            or (word[-2:-1].lower() == "o" and word[-1] in (TURNED_COMMA, "\u2018"))
        )
    )
    if quoted_og:
        return word, ""
    if word[-1] in APOSTROPHES and nxt and nxt in APOSTROPHES:   # x'' (double prime): keep as written
        return word[:-1], word[-1]
    if s > 0 and _is_quote_pair(text[s - 1], word[-1]) and word[-2:-1].lower() != "o":   # 'shahar', 'bog', 'o'z': keep closing quote
        return word[:-1], word[-1]
    return word, ""


def _word_to_new(word: str, issues: list[Issue], s: int, text: str) -> str:
    script = _word_script(word)
    if script == "mixed":
        issues.append(Issue(s, s + len(word), "mixed_script", "Word mixes Cyrillic and Latin letters (often a look-alike letter typed by mistake)", None))
        return word
    if script == "cyrillic":
        return _cyr_word_to_new(word, issues, s)
    if _foreign_here(word, text, s, s + len(word)):
        return word
    return _lat_word_to_new(word, issues, s)


# --------------------------------------------------------------------------- from the 2027 alphabet
_LAT_CONSONANTS = set("bdfghjklmnpqrstvxzşçğ")
_NEW_TO_OLD = {"ö": "o" + TURNED_COMMA, "ğ": "g" + TURNED_COMMA, "ş": "sh", "ç": "ch"}


def _new_word_to_old(word: str) -> str:
    caps = _caps_word(word)
    out = []
    for ch in word:
        lo = ch.lower()
        if lo in _NEW_TO_OLD:
            out.append(_apply_case(ch, _NEW_TO_OLD[lo], caps))
        else:
            out.append(ch)
    return "".join(out)


def _month_stem_to_cyr(lw: str, out: str) -> str:
    """sentabrda -> сентябрда, not сентабрда."""
    for _, lat, plain in _MONTH_STEMS:
        if lw.startswith(lat) and out.lower().startswith(plain):
            k = plain.index("а", 3)
            return out[:k] + ("Я" if out[k].isupper() else "я") + out[k + 1:]
    return out


def _new_word_to_cyr(word: str, issues: list[Issue], offset: int) -> str:
    caps = _caps_word(word)
    lw = word.lower()
    out = []
    i, n = 0, len(word)
    while i < n:
        ch, lo = word[i], lw[i]
        two = lw[i:i + 2]
        prev = lw[i - 1] if i > 0 else ""
        if two in ("yo", "yu", "ya", "ye"):
            r = {"yo": "ё", "yu": "ю", "ya": "я", "ye": "е"}[two]
            if two == "ye" and prev in _LAT_CONSONANTS:
                # е after a consonant reads "e", so "ye" there was ъе or ье (объект, съезд, премьер)
                r = ("ъ" if prev in "bsd" else "ь") + r
            out.append(r.upper() if (ch.isupper() and (caps or len(r) == 1)) else (r[0].upper() + r[1:] if ch.isupper() else r))
            i += 2
            continue
        if two == "ts" and re.match(r"ts(iya|ion|ent)", lw[i:]):
            out.append("Ц" if ch.isupper() else "ц")
            i += 2
            continue
        if lo == TUTUQ and prev == "s" and lw[i + 1:i + 2] == "h":
            i += 1
            continue
        if lo == "e":
            r = "э" if (i == 0 or prev in "aeiouö") else "е"
        elif lo in _LAT_TO_CYR:
            r = _LAT_TO_CYR[lo]
        else:
            out.append(ch)
            i += 1
            continue
        out.append(r.upper() if (ch.isupper() or (caps and ch == TUTUQ)) else r)
        i += 1
    return "".join(out)


# --------------------------------------------------------------------------- public API
def detect_script(text: str) -> str:
    """Return 'cyrillic', 'new' (2027 alphabet), 'latin' (1995 alphabet), 'mixed' or 'unknown'."""
    cyr = sum(_is_cyr(c) for c in text)
    lat = sum(c.isalpha() and not _is_cyr(c) for c in text)
    if not cyr and not lat:
        return "unknown"
    if cyr and lat and min(cyr, lat) / max(cyr, lat) > 0.2:
        return "mixed"
    if cyr > lat:
        return "cyrillic"
    protected = _protected_spans(text)
    has_new = False
    has_old = False
    old_re = re.compile(rf"[oOgG][{_AP.replace(TUTUQ, '')}]|sh|ch|Sh|Ch|SH|CH")
    for m in _WORD.finditer(text):
        s, e = m.span()
        if _in_protected(protected, s, e) or _in_snake_id(text, s, e):
            continue
        word = m.group()
        if _is_brand(word):
            continue
        core = word[:-1] if s > 0 and _is_quote_pair(text[s - 1], word[-1]) else word
        if _word_script(core) != "latin" or _looks_foreign(core):
            continue
        if re.search(r"[öğşçÖĞŞÇ]", core):
            has_new = True
        sp = _s_h_split(core)
        chk = core[:sp] + core[sp + 2:] if sp >= 0 else core
        if old_re.search(chk):
            has_old = True
    if has_new and has_old:
        return "mixed"
    return "new" if has_new else "latin"


_MONTH_ENDINGS = ("январь", "февраль", "апрель", "июнь", "июль", "сентябрь", "октябрь", "ноябрь", "декабрь")   # апрелда drops it
_SOFT_SUFFIX = re.compile(r"(?:lar)?(?:ni|ning|ga|da|dan|dagi)|lar")   # before these, ь stays: rolni = рольни


def _suffixed_cyr(lw: str) -> str | None:
    """A listed word spelled with a final ь, followed by a case or plural ending."""
    for i in range(len(lw) - 2, 2, -1):
        known = CYRILLIC_WORDS.get(lw[:i])
        if known and known.endswith("ь") and not known.endswith(_MONTH_ENDINGS) and _SOFT_SUFFIX.fullmatch(lw[i:]):
            return known + _new_word_to_cyr(lw[i:], [], 0)
    return None


def convert(text: str, to: str = "new", keep: set[str] | list[str] | None = None) -> Result:
    """Convert Uzbek text in any script to `to`: 'new' (2027), 'latin' (1995) or 'cyrillic'.

    Words in `keep` (brand names, foreign words) are left unchanged, as are URLs,
    e-mail addresses, @handles, #hashtags, Markdown link targets, file paths, code blocks,
    snake_case identifiers and Latin words containing w or a c outside ch.
    """
    if to not in ("new", "latin", "cyrillic"):
        raise ValueError("to must be 'new', 'latin' or 'cyrillic'")
    issues: list[Issue] = []
    keep_set = set(keep) if keep else None
    new = _to_new(unicodedata.normalize("NFC", text).translate(_LOOKALIKE), issues, keep_set)
    if to == "new":
        return Result(new, issues)
    # second pass over the 2027-alphabet text, word by word, with the same protections
    protected = _protected_spans(new)
    keep_l = {k.lower() for k in keep_set} if keep_set else set()
    pieces, pos = [], 0
    for m in _WORD.finditer(new):
        s, e = m.span()
        word = m.group()
        pieces.append(new[pos:s])
        pos = e
        known_uzbek = to == "cyrillic" and word.lower() in CYRILLIC_WORDS   # sath, fath: Uzbek despite "th"
        skip = (_in_protected(protected, s, e) or _in_snake_id(new, s, e)
                or word.lower().strip(APOSTROPHES) in keep_l or _is_brand(word)
                or (to == "cyrillic" and _is_roman(word, new, e))
                or _word_script(word) != "latin" or (_looks_foreign(word) and not known_uzbek))
        if skip:
            pieces.append(word)
        elif to == "latin":
            pieces.append(_new_word_to_old(word))
        else:
            lw = word.lower()
            known = _MONTHS_CYR.get(lw) or CYRILLIC_WORDS.get(lw)   # апрель, цемент, объект: spellings Latin cannot show
            known = known or _suffixed_cyr(lw)
            pieces.append(_same_case(word, known) if known else _month_stem_to_cyr(lw, _new_word_to_cyr(word, issues, s)))
    pieces.append(new[pos:])
    return Result("".join(pieces), issues)


def to_new(text: str, keep=None) -> str:
    """Any Uzbek script → 2027 alphabet (Ö Ğ Ş Ç)."""
    return convert(text, "new", keep).text


def to_latin(text: str, keep=None) -> str:
    """Any Uzbek script → 1995 Latin alphabet (Oʻ Gʻ Sh Ch)."""
    return convert(text, "latin", keep).text


def to_cyrillic(text: str, keep=None) -> str:
    """Any Uzbek script → Cyrillic. Best effort: Latin s/ц and the soft sign cannot always be recovered."""
    return convert(text, "cyrillic", keep).text


def search_key(text: str) -> str:
    """Key under which 'Shahar', 'şahar', 'SHAHAR', 'шаҳар' and "Ta'lim"/'talim' match.

    Lowercase, converted to the 2027 alphabet, apostrophes and tutuq removed.
    """
    s = to_new(text).lower()
    return re.sub(rf"[{_AP}]", "", s)


_LOOSE = str.maketrans({"ö": "o", "ğ": "g", "ş": "s", "ç": "c", "x": "h"})


def loose_key(text: str) -> str:
    """Forgiving key: also matches text typed without the new letters ('sahar' ~ 'şahar')
    and the common h/x confusion ('xamma' ~ 'hamma')."""
    return search_key(text).translate(_LOOSE)


def sort_key(text: str) -> tuple:
    """Sort key following the official 2027 alphabetical order (… O Ö P … S Ş Ç T …)."""
    s = to_new(text).lower()
    return tuple((_ORDER.get(c, len(ALPHABET) + ord(c))) for c in s)


def check(text: str) -> list[Issue]:
    """Find what would need changing for the 2027 alphabet, plus mixed-script and Turkish-leak letters."""
    issues: list[Issue] = []
    protected = _protected_spans(text)
    for m in _WORD.finditer(text):
        s, e = m.span()
        word = m.group()
        if _in_protected(protected, s, e) or _in_snake_id(text, s, e) or _is_brand(word):
            continue
        script = _word_script(word)
        if script == "mixed":
            issues.append(Issue(s, e, "mixed_script", "Word mixes Cyrillic and Latin letters", None))
        elif script == "cyrillic":
            issues.append(Issue(s, e, "cyrillic", "Cyrillic word", to_new(word)))
        else:
            core, tail = _split_word_tail(text, s, e, word)
            if _FOREIGN_LATIN.search(core):
                if "\u0130" in core or "\u0131" in core:
                    fixed = to_new(core.replace("\u0131", "i").replace("\u0130", "I")) + tail
                    sug = fixed if fixed != word else None
                else:
                    sug = None
                issues.append(Issue(s, e, "foreign_letter", "Uses non-Uzbek letter (ı, İ, or ü); check spelling", sug))
            elif not _looks_foreign(core):
                new = to_new(core) + tail
                if new != word:
                    issues.append(Issue(s, e, "old_alphabet", "Uses the 1995 alphabet or a non-standard apostrophe", new))
    return issues

# Opt-in informal Uzbek chat normalizer (never invoked by default in to_new/convert).
_CHAT_WORDS: dict[str, str] = {
    "kere": "kerak", "kerek": "kerak", "keremi": "kerakmi",
    "keyn": "keyin", "kegin": "keyin",
    "xozir": "hozir", "hozi": "hozir", "xozircha": "hozircha", "xozirgi": "hozirgi",
    "xamma": "hamma", "xammaga": "hammaga", "xammasi": "hammasi",
    "hursand": "xursand", "hohlasa": "xohlasa", "xoxlasa": "xohlasa",
    "habar": "xabar", "huddi": "xuddi", "hullas": "xullas", "suxbat": "suhbat",
    "raxmat": "rahmat", "xech": "hech", "xec": "hech", "hec": "hech",
    "nme": "nima", "nma": "nima", "nmaga": "nimaga",
    "qande": "qanday", "qandey": "qanday", "qanaq": "qanaqa",
    "shunaq": "shunaqa", "bunaq": "bunaqa",
    "qerga": "qayerga", "qerda": "qayerda", "blmadim": "bilmadim",
    "lkn": "lekin", "msln": "masalan",
    "sz": "siz", "szga": "sizga", "szni": "sizni", "szdan": "sizdan",
    "bogan": "boʻlgan", "bogani": "boʻlgani", "bulgan": "boʻlgan", "bulgani": "boʻlgani",
    "bomidi": "boʻlmaydi", "bomidimi": "boʻlmaydimi", "bulmaydi": "boʻlmaydi",
    "buldi": "boʻldi", "bulsa": "boʻlsa", "busa": "boʻlsa",
    "buladi": "boʻladi", "buladimi": "boʻladimi", "bopti": "boʻpti",
    "uzi": "oʻzi", "uzim": "oʻzim", "uziz": "oʻzingiz",
    "zur": "zoʻr", "tugri": "toʻgʻri", "togri": "toʻgʻri", "notogri": "notoʻgʻri",
    "kup": "koʻp", "kotta": "katta",
    "royxatdan": "roʻyxatdan", "ruyxatdan": "roʻyxatdan", "ruyhatdan": "roʻyxatdan",
    "oquv": "oʻquv", "oquvchi": "oʻquvchi",
    "talim": f"ta{TUTUQ}lim", "malumot": f"ma{TUTUQ}lumot", "etibor": f"e{TUTUQ}tibor",
    "yani": f"ya{TUTUQ}ni", "bazi": f"ba{TUTUQ}zi", "maqul": f"ma{TUTUQ}qul",
    "mano": f"ma{TUTUQ}no", "manoli": f"ma{TUTUQ}noli",
    "tasir": f"ta{TUTUQ}sir", "tasirchan": f"ta{TUTUQ}sirchan",
    "ucun": "uchun", "uchn": "uchun", "qacon": "qachon",
    "yaxwi": "yaxshi", "yahshi": "yaxshi",
}


def normalize_chat(text: str, to: str | None = "new", keep: set[str] | list[str] | None = None) -> str:
    """Opt-in normalizer for common informal Uzbek chat spellings and abbreviations.

    Protected spans (URLs, bare domains, script filenames, emails, @handles, #hashtags,
    Markdown link targets, paths, code blocks, snake_case identifiers), brands, and `keep`
    words are left untouched. Pass `to=None` for normalized 1995 Latin only, or `"new"` /
    `"latin"` / `"cyrillic"` to also convert scripts.
    """
    keep_l = {k.lower() for k in keep} if keep else set()
    protected = _protected_spans(text)
    pieces: list[str] = []
    pos = 0
    for m in _WORD.finditer(text):
        s, e = m.span()
        word = m.group()
        pieces.append(text[pos:s])
        pos = e
        lw = word.lower()
        if _in_protected(protected, s, e) or _in_snake_id(text, s, e) or lw.strip(APOSTROPHES) in keep_l or _is_brand(word):
            pieces.append(word)
            continue
        rep = _CHAT_WORDS.get(lw)
        if rep is None:
            pieces.append(word)
        elif word.isupper() and len(word) > 1:
            pieces.append(rep.upper())
        elif word[0].isupper():
            pieces.append(rep[0].upper() + rep[1:])
        else:
            pieces.append(rep)
    pieces.append(text[pos:])
    normalized = "".join(pieces)
    if to is None:
        return normalized
    return convert(normalized, to, keep).text
