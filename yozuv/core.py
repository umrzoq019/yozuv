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
aachen abolish abolished abolishing accomplish accomplished accomplishes accomplishing
accomplishment accomplishments ache ached aches acheson achievable achieve achieved achievement
achievements achiever achievers achieves achieving achilles aching achy admonished aeschylus
afresh aftershave aftershock aftershocks airbrush airbrushed airship airships airshow aisha
alchemist alchemists alchemy aldrich amateurish ambush ambushed ambushes amish anachronism
anachronistic anarchic anarchism anarchist anarchists anarchy anchor anchorage anchored
anchoring anchorman anchors anchovies anchovy anguish anguished antichrist antioch apache
apaches appalachia appalachian appalachians apprenticeship apprenticeships approach approachable
approached approaches approaching arachnid arch archaeological archaeologist archaeologists
archaeology archaic archangel archangels archbishop archbishops archdeacon archdiocese archduke
arched archer archers archery arches archetypal archetype archetypes archibald archie archimedes
archipelago architect architects architectural architecturally architecture architectures
archival archive archived archives archiving archivist archivists archway armchair armchairs
artichoke artichokes ash ashamed ashanti ashcroft ashe ashen asher ashes asheville ashland
ashlee ashley ashore ashram ashton ashtray ashtrays ashy asshole assholes astonish astonished
astonishing astonishingly astonishment asynchronous attach attache attached attaches attaching
attachment attachments auschwitz authorship avalanche avalanches awash ayrshire bacchus bach
bachelor bachelorette bachelors backbench backlash balochistan baluchistan banach bangladeshis
banish banished banishing banishment banshee banshees barbershop baruch bash bashed bashes
bashful bashing batch batches bathsheba battleship battleships baywatch beach beached beaches
beachfront beachhead bearish bechtel bedchamber beech beecher belching belushi bench benched
benches benching benchmark benchmarks berkshire beseech bewitched bewitching biochemical
biochemist biochemistry biotech biotechnology bipartisanship birch bishop bishopric bishops
bitch bitched bitches bitching bitchy blackish blanch blanchard blanche blanched blankenship
bleach bleached bleacher bleachers bleaching blemish blemishes bloch blockchain blockchains
bloodshed bloodshot blotches blowtorch bluish blush blushed blushes blushing bolsheviks
bolshevism bolshoi bombshell bookish bookshelf bookshelves bookshop bookshops boorish bosch
botch botched bowditch brackish bradshaw brainchild brainwash brainwashed brainwashing branch
branched branches branching brandished brandishing brash breach breached breaches breaching
brecht breech breeches brioche britches british broach broached broadsheet brochure brochures
bronchial bronchitis brooch brooches brownish brunch brush brushed brushes brushing brutish
buchanan bucharest buckshot bullish bullshit bullshitting bunch bunched bunches burnished busch
bush bushels bushes bushings bushnell bushy butch butcher butchered butchering butchers butchery
butterscotch cache cached caches cachet caching camacho camshaft capuchin carmichael cash
cashback cashed cashes cashew cashews cashier cashiers cashing cashless cashmere catch catcher
catchers catches catching catchment catchphrase catchphrases catchy catechism catfish cauchy
cavendish censorship chadian chadwick chafe chaff chafing chagall chagrin chain chained chaining
chains chainsaw chainsaws chair chaired chairing chairlift chairman chairmanship chairmen
chairperson chairs chairwoman chaise chakra chaldean chalet chalets chalice chalk chalkboard
chalked chalky challenge challenged challenger challengers challenges challenging chalmers
chamber chambered chamberlain chambers chameleon chameleons chamois chamomile champ champagne
champaign champion championed championing champions championship championships champlain champs
chance chanced chancel chancellor chancellors chancery chances chandelier chandeliers chandigarh
chandler chandra chanel chaney change changeable changed changeling changelog changeover changer
changers changes changing changsha channel channeled channeling channels channing chant chanted
chantilly chanting chants chaos chaotic chaparral chapel chapels chaplain chaplaincy chaplains
chaplin chapped chaps chapter chapters char character characteristic characteristically
characteristics characterization characterizations characterize characterized characterizes
characterizing characters charade charades charcoal chard chardonnay charge chargeable charged
charger chargers charges charging chariot chariots charisma charismatic charitable charities
charity charlatan charlatans charlemagne charlene charles charleston charley charlie charlotte
charlottesville charlottetown charlton charmaine charmed charmer charming charmingly charms
charon charred chars chart charted charter chartered charters charting chartres chartreuse
charts chas chase chased chaser chasers chases chasing chasm chassis chaste chastise chastised
chastising chastity chat chatbot chateau chatroom chats chattanooga chatted chattel chatter
chattering chatting chatty chaucer chauffeur chauffeurs chauncey chautauqua chauvinism
chauvinist chauvinistic chavez che cheap cheaper cheapest cheaply cheat cheated cheater cheaters
cheating cheats chechnya check checkbook checkbox checked checker checkerboard checkered
checkers checking checklist checklists checkmate checkout checkpoint checkpoints checks checkup
checkups cheddar cheek cheekbone cheekbones cheeked cheeks cheeky cheep cheer cheered cheerful
cheerfully cheerfulness cheering cheerio cheerios cheerleader cheerleaders cheerleading cheers
cheery cheese cheeseburger cheeseburgers cheesecake cheeses cheesy cheetah cheetahs cheetos
cheever chef chefs chekhov chelsea cheltenham chelyabinsk chem chemical chemically chemicals
chemist chemistry chemists chemo chemotherapy chen cheney cheng chengdu chennai cheque cheques
cher cheri cherie cherish cherished cherishes cherishing chernobyl cherokee cherokees cherries
cherry cherub cheryl chesapeake cheshire chess chessboard chest chested chester chesterfield
chesterton chestnut chestnuts chests cheung chevalier chevrolet chevron chevy chew chewed
chewing chews chewy cheyenne chi chianti chiba chic chicago chicane chicano chichester chichi
chick chickasaw chicken chickenpox chickens chickpea chickpeas chicks chico chicory chided chief
chiefly chiefs chieftain chieftains chiffon chihuahua chihuahuas child childbearing childbirth
childcare childhood childhoods childish childless childlike children childrens childs chile
chilean chileans chill chilled chiller chilli chilling chills chilly chime chimed chimera chimes
chimney chimneys chimp chimpanzee chimpanzees chimps china chinatown chinchilla chine chinese
chino chinook chinos chins chip chipmunk chipmunks chipotle chipped chippendale chipper chippewa
chipping chippy chips chiquita chiropractic chiropractor chiropractors chirp chirping chirps
chisel chiseled chisels chisholm chittagong chivalrous chivalry chivas chives chlamydia chloe
chloride chlorinated chlorine chloroform chlorophyll chloroplast chloroplasts chmod choc chock
chocolate chocolates choctaw choice choices choir choirs choke choked choker chokes choking
cholera cholesterol chomp chomping chomsky chongqing choose chooses choosing choosy chopped
chopper choppers chopping choppy chopra chops chopsticks choral chorale chord chords chore
choreograph choreographed choreographer choreographers choreography chores chorus choruses chose
chosen chou chow chowder chris chrissy christ christa christchurch christen christendom
christened christening christensen christi christian christianity christians christie christina
christine christmas christmases christmastime christopher christy chromatic chromatin
chromatography chrome chromebook chromebooks chromium chromosomal chromosome chromosomes chronic
chronically chronicle chronicled chronicler chroniclers chronicles chronicling chronograph
chronological chronologically chronology chronometer chroot chrysalis chrysanthemum
chrysanthemums chrysler chrysostom chub chubby chuck chucked chucking chuckle chuckled chuckles
chuckling chucks chuffed chug chugging chum chummy chump chumps chums chung chunk chunks chunky
church churches churchill churchman churchyard churn churned churning churns chute chutes
chutney chutzpah cinch citizenship clash clashed clashes clashing clench clenched clenching
clerkship cliche cliched cliches clinch clinched clincher clinches clinching clutch clutched
clutches clutching coach coached coaches coaching coachman cochin cochise cochlear cochran
cockroach cockroaches comanche comanches companionship conch cornish cornstarch couch couched
couches courtship craftsmanship crankshaft crash crashed crashes crashing crayfish crichton
crochet crocheted crotch crouch crouched crouching crunch crunched crunches crunching crunchy
crush crushed crusher crushers crushes crushing crutch crutches cushion cushioned cushioning
cushions cushy cuttlefish czech czechoslovak czechoslovakia czechs dachau dachshund danish dash
dashboard dashboards dashed dasher dashes dashing dealership dealerships debauchery demolish
demolished demolishing derbyshire dervish detach detachable detached detaching detachment
detachments deutsch deutsche deutschland devilish dichotomous dichotomy dictatorship
dictatorships dietrich diminish diminished diminishes diminishing directorship discharge
discharged discharges discharging discipleship disenchanted disenchantment disenfranchised
disenfranchisement dish disharmony disheartened disheartening dished dishes disheveled dishing
dishonest dishonestly dishonesty dishonor dishonorable dishonored dishwasher dishwashers
dispatch dispatched dispatcher dispatchers dispatches dispatching distinguish distinguishable
distinguished distinguishes distinguishing ditch ditched ditches ditching dogfish dorchester
douche drench drenched drenching duchamp duchess duchy dutch dutchman each earshot echelon
echelons echo echoed echoes echoing echolocation echos editorship eggshell eggshells ehrlich
eichmann eldritch elisha elvish embellish embellished embellishment embellishments enchant
enchanted enchanting enchantment enchantress enchilada enchiladas encroach encroached
encroaching encroachment english englishman englishmen enmeshed enoch enrich enriched enriches
enriching enrichment enshrined entrench entrenched entrepreneurship epoch epochs erich
eschatology escher escherichia eschew eschewed eschewing establish established establishes
establishing establishment establishments etch etched etching etchings eucharist eucharistic
eunuch eunuchs exchange exchangeable exchanged exchanges exchanging exchequer extinguish
extinguished extinguisher extinguishers extinguishing eyelash eyelashes famished fashion
fashionable fashionably fashioned fashioning fashionista fashionistas fashions fellowship
fellowships fetch fetched fetches fetching fetish fetishes fetishism feverish feverishly
fiendish finch finches finish finished finisher finishers finishes finishing finnish fischer
fish fishbowl fished fisher fisheries fisherman fishermen fishers fishery fishes fishing fishnet
fishy fitch fitchburg flagship flash flashback flashbacks flashed flasher flashers flashes
flashing flashlight flashlights flashy fleischer flemish flesh fleshed fleshy fletcher flinch
flinched flinching flourish flourished flourishes flourishing flowchart flush flushed flushes
flushing flycatcher foolish foolishly foolishness foreshadow foreshadowed foreshadowing
foreshore franchise franchised franchisee franchisees franchises franchising frankish freakish
freakishly french frenchman frenchmen fresh freshen freshener fresher freshers freshest freshly
freshman freshmen freshness freshwater friedrich friendship friendships frobisher fuchs fuchsia
fukushima furnish furnished furnishing furnishings ganesha garish garnish garnished gash gauche
gaucho geisha geochemistry gershwin ghoulish gibberish gilchrist gilgamesh gingrich girlish gish
glasshouse glitch glitches glitching gnashing gnocchi goldfinch goldfish goodrich gorbachev gosh
gotcha gouache governorship grandchild grandchildren grasshopper grasshoppers grayish greenish
greenwich gresham gretchen grinch grouch grouchy guardianship gulch gunship gunships gunshot
gunshots gushed gushes gushing hairbrush hamish hampshire handkerchief handkerchiefs handshake
handshakes hardship hardships harpsichord harsh harsher harshest harshly harshness hash hashed
hashes hashing hashish hashtag hashtags hatch hatchback hatched hatchery hatches hatchet
hatching hawkish headache headaches headteacher heartache heartaches heimlich heinrich hellish
henchman henchmen herschel hershel hershey hertfordshire hierarchical hierarchies hierarchy
hiroshima hirsch hitachi hitch hitchcock hitched hitches hitchhiker hitchhikers hitchhiking
hitching hogwash homeschooling honcho honshu hooch hopscotch horsemanship horseradish horseshit
horseshoe horseshoes hotpatch hotshot hotshots hunch hunchback hunched hushed hutch hutchinson
hydrochloride hypochondriac impeach impeachable impeached impeaching impeachment impoverished
inasmuch inch inched inches inching indistinguishable indochina inshore interchange
interchangeable interchangeably interchanges internship internships ipswich irish irishman
irishmen ischemia ischemic isherwood ishmael ishtar itch itches itching itchy jellyfish jericho
jewish joachim josh joshua kalashnikov kamchatka karachi kardashian keisha kenosha ketch ketchup
khrushchev kingfisher kingfishers kingship kinship kirchner kirsch kitchen kitchener kitchens
kitsch koch kosher krishna kurdish kyushu ladyship lakshmi lancashire languish languished
languishing larch lash lashed lashes lashing latch latched latches latching launch launched
launcher launchers launches launching launchpad lavish lavished lavishly leach leaching
leadership leash leashes lech lecherous leech leeches leprechaun leprechauns librarianship
lichen lichens lichtenstein liechtenstein linchpin loch logitech longish lordship lordships
lunch lunchbox luncheon lunches lunchtime lurch lurched lush lynch lynchburg lynched lynching
lynchings mach machado machete machetes machiavelli machiavellian machinations machine machined
machinery machines machining machinist machinists machismo macho macintosh mackintosh
maharashtra makeshift malachi malachite malnourished manchester manchu manchuria manchurian
march marched marchers marches marching marchioness mariachi marksmanship marrakesh marsh marsha
marshal marshall marshals marshes marshland marshmallow marshmallows marshy mash mashed mashing
mashup masochism masochist masochistic massachusetts masterchef match matchbox matched matches
matching matchless matchmaker matchmaking matchup matriarch mech mechanic mechanical
mechanically mechanics mechanism mechanisms mechanistic mechanization mechanized melancholia
melancholic melancholy membership memberships mensch mentorship merch merchandise merchandising
merchant merchants mesh meshed meshes mich michael michaels micheal michel michelangelo michele
michelin michelle michelson michigan microchip microchips midshipman midshipmen milkshake
milkshakes mischief mischievous mishandled mishandling mishap mishaps misheard mismatch
mismatched mismatches misshapen mitch mitchel mitchell mitochondria mitochondrial mitsubishi
mogadishu moloch monarch monarchical monarchies monarchist monarchs monarchy monochromatic
monochrome mooch moonshine moorish moustache mouthwash much mugshot mulch multichannel munch
munchies munching munchkin munchkins munich murchison murdoch mushroom mushrooms mushy
musicianship mustache mustaches nacho nachos nanotechnology nash nashua nashville natasha
natchez nebuchadnezzar newsflash niche niches nicholas nichole nicholls nichols nicholson
nietzsche nightmarish nightshade nonchalant nonchalantly norwich notch notched notches notching
nourish nourished nourishes nourishing nourishment nutshell nvarchar ochoa offshoot offshoots
offshore okeechobee oligarch oligarchs oligarchy onshore orchard orchards orchestra orchestral
orchestras orchestrate orchestrated orchestrating orchestration orchid orchids oshawa oshkosh
ostrich ostriches ouch outlandish outreach outshine outstretched overarching overcharge
overcharged overcharging overreach overreaching overshadow overshadowed overshadowing
overshadows overshoot overshot ownership oxfordshire pacheco paintbrush panache parachute
parachuted parachutes parachuting parched parchment parish parishes parishioner parishioners
parochial parrish partisanship partnership partnerships paschal pasha pastiche patch patched
patches patching patchouli patchwork patchy patriarch patriarchal patriarchate patriarchs
patriarchy paycheck paychecks peach peaches peachy penchant penmanship pentateuch perch
perchance perched perches perish perishable perished perishing pershing peshawar petrochemical
petrochemicals phish phishing pikachu pinch pinched pinches pinching pinkish pinocchio pinochet
pistachio pistachios pitch pitched pitcher pitchers pitches pitchfork pitchforks pitching plush
plutarch poach poached poacher poachers poaching polish polished polishes polishing polytechnic
poncho pooch porch porches porsche posh pouch pouches pradesh pratchett preach preached preacher
preachers preaches preaching preachy prefetch premiership premierships preschool preschoolers
preschools pritchard professorship proprietorship psych psyche psyched psychedelia psychedelic
psychedelics psychiatric psychiatrist psychiatrists psychiatry psychic psychical psychics psycho
psychoactive psychoanalysis psychoanalyst psychoanalytic psychological psychologically
psychologist psychologists psychology psychometric psychopath psychopathic psychopathology
psychopaths psychopathy psychos psychosis psychosomatic psychotherapist psychotherapy psychotic
psychotropic publish published publisher publishers publishes publishing punch punched puncher
punches punching punchline punchy punish punishable punished punishes punishing punishment
punishments purchase purchased purchaser purchasers purchases purchasing purplish push pushed
pusher pushers pushes pushing pushover pushy putsch pynchon pyrotechnic pyrotechnics quash
quashed quechua quench quenched quenching quiche rachael rachel rachelle radish radishes
ramakrishna ramshackle ranch rancher ranchers ranches ranching rancho rapprochement rash rashes
rashly ratchet raunchy reach reachable reached reaches reaching readership reattach receivership
recharge rechargeable recharged recharging recheck recherche reddish redshift reestablish
reestablished refetch refresh refreshed refresher refreshes refreshing refreshingly refreshment
refreshments refurbish refurbished refurbishing refurbishment rehash reich relationship
relationships relaunch relaunched relinquish relinquished relinquishing relish relished relishes
relishing rematch replenish replenished replenishing replenishment reproach republished
repurchase repurchased reschedule rescheduled rescheduling research researched researcher
researchers researches researching reshape reshaped reshaping reshuffle retouched retouching
retrenchment rich richard richards richardson richelieu richer riches richest richie richly
richmond richness richter rickshaw ricochet ridership ritchie roach roaches roadshow rocha
rochdale roche rochelle rochester rorschach rothschild rubbish rush rushdie rushed rusher
rushers rushes rushing rushmore saatchi saccharine sachs sagebrush sanchez sancho sandwich
sandwiched sandwiches sash sashes saskatchewan sasquatch satchel sch schadenfreude schedule
scheduled scheduler schedules scheduling schema schematic schematics scheme schemes scheming
schenectady schick schiff schiller schilling schindler schism schist schizoid schizophrenia
schizophrenic schlesinger schloss schmidt schmuck schneider schnitzel schoenberg scholar
scholarly scholars scholarship scholarships scholastic scholes school schoolboy schoolboys
schoolchildren schooled schoolers schoolgirl schoolgirls schoolhouse schooling schoolmaster
schoolmate schoolmates schools schoolteacher schoolwork schoolyard schooner schooners
schopenhauer schroeder schubert schultz schulz schumacher schumann schumer schuster schuyler
schuylkill schwartz schwarzenegger schweitzer scorch scorched scorcher scorching scotch scottish
scratch scratched scratches scratching scratchy screech screeches screeching screenshot
screenshots scrunched search searchable searched searcher searchers searches searching
searchlight searchlights seashell seashells seashore selfish selfishly selfishness seychelles
shaanxi shabby shack shackle shackled shackles shackleton shacks shade shaded shades shading
shadow shadowed shadowing shadows shadowy shady shaffer shaft shafted shafts shag shagged
shagging shaggy shaka shake shakedown shaken shaker shakers shakes shakespeare shakespearean
shakeup shaking shakira shaky shale shall shallot shallots shallow shallower shallows shalom
shalt shamanic shamanism shamans shambles shame shamed shameful shamefully shameless shamelessly
shames shampoo shampoos shamrock shana shandong shandy shane shanghai shank shanks shanna
shannon shanty shanxi shape shaped shapeless shapely shapes shaping shapiro shaq shard shards
share shared shareholder shareholders shareholding shares sharia shariah sharing shark sharks
sharon sharp sharpe sharpen sharpened sharpener sharpening sharpens sharper sharpest sharpie
sharply sharpness sharps sharpshooter sharpshooters shasta shatter shattered shattering shatters
shaun shauna shave shaved shaven shaver shavers shaves shaving shavings shaw shawl shawls shawn
shawna shawnee she shea sheaf shear sheared shearer shearing shears sheath sheathed sheathing
sheaths sheaves sheba shebang sheboygan shed shedding sheds sheehan sheen sheena sheep sheepdog
sheepish sheepishly sheepskin sheer sheeran sheet sheeting sheets sheffield sheikh sheikhs
sheila shekels shelby sheldon shelf shell shellac shelled shelley shellfish shelling shells
shelly shelter sheltered sheltering shelters shelton shelve shelved shelves shelving shenandoah
shenanigans shenyang shenzhen shepard shepherd shepherds sheppard sheraton sherbet sheridan
sheriff sheriffs sherlock sherman sherpa sherri sherry sherwood sheryl shes shetland shew shh
shied shield shielded shielding shields shift shifted shifter shifting shifts shifty shiite
shiites shill shilling shillings shills shiloh shimmer shimmering shimmery shimmy shindig shine
shined shiner shines shingle shingles shining shinji shins shinto shiny ship shipboard
shipbuilder shipbuilders shipbuilding shipmates shipment shipments shipped shipper shippers
shipping ships shipwreck shipwrecked shipwrecks shipyard shipyards shiraz shire shires shirley
shirt shirtless shirts shit shite shithead shitheads shitload shits shittiest shitting shitty
shiv shiva shiver shivered shivering shivers shoal shoals shock shocked shocker shockers
shocking shockingly shocks shoddy shoe shoelace shoelaces shoemaker shoes shoestring shogun
shogunate shone shoo shook shoot shooter shooters shooting shootings shootout shootouts shoots
shop shopkeeper shopkeepers shoplifter shoplifting shoppe shopped shopper shoppers shopping
shops shore shoreline shorelines shores shoring short shortage shortages shortbread shortcake
shortcoming shortcomings shortcut shortcuts shorted shorten shortened shortening shortens
shorter shortest shortfall shortfalls shorthand shorthanded shorting shortlist shortlisted
shortly shortness shorts shortsighted shortstop shortwave shorty shoshone shot shotgun shotguns
shots should shoulda shoulder shouldered shouldering shoulders shouldnt shout shouted shouting
shoutout shouts shove shoved shovel shoveled shoveling shovels shoves shoving show showbiz
showboat showcase showcased showcases showcasing showdown showed shower showered showering
showers showgirl showgirls showground showing showings showman showmanship shown showpiece
showroom showrooms shows showstopper showtime showy shrank shrapnel shred shredded shredder
shredding shreds shrek shreveport shrew shrewd shrewdly shriek shrieked shrieking shrieks shrike
shrill shrimp shrimps shrine shrines shrink shrinkage shrinking shrinks shrivel shriveled
shropshire shroud shrouded shrouds shrub shrubbery shrubs shrug shrugged shrugging shrugs shrunk
shrunken shtick shuck shucks shudder shuddered shuddering shudders shuffle shuffled shuffles
shuffling shunned shunning shuns shunted shunting shush shut shutdown shutdowns shutout shutouts
shuts shutter shuttered shutters shutting shuttle shuttles shuttling shy shylock shyly shyness
sichuan sideshow sketch sketchbook sketched sketches sketching sketchy skirmish skirmishes
skittish slash slashed slasher slashes slashing slideshow slingshot sloshing slouch slouching
sluggish slush slushy smallish smartwatch smartwatches smash smashed smashes smashing smooch
snapchat snapshot snapshots snatch snatched snatcher snatchers snatches snatching snitch
snitches snitching snobbish snowshoe spaceship spaceships spanish speech speeches speechless
speechwriter spinach splash splashed splashes splashing sponsorship sportsmanship spreadsheet
spreadsheets squash squashed squashing squeamish squelch squish squished squishy sriracha ssh
staffordshire stagecoach standish starch starches starchy starfish starship stash stashed
stashing staunch staunchly steamship steamships steeplechase stench stepchildren stewardship
stitch stitched stitches stitching stochastic stomach stomachs stopwatch stretch stretched
stretcher stretchers stretches stretching stretchy strychnine stylesheet stylish subbranch such
sunfish sunshine supercharge supercharged supercharger surcharge surcharges sushi swashbuckling
swatch swatches sweatshirt sweatshirts sweatshop sweatshops swedish swish swisher switch
switchblade switchboard switched switcher switches switching swoosh swordfish synchronicity
synchronization synchronize synchronized synchronizing synchronous synchrony tachycardia tarnish
tarnished tarnishing tashkent tchaikovsky teach teachable teacher teachers teaches teaching
teachings tech techie techies technical technicalities technicality technically technician
technicians technicolor technique techniques techno technocratic technocrats technological
technologically technologies technologist technologists technology techs thatch thatched
thatcher thrash thrashed thrasher thrashing thresher threshing threshold thresholds thrush
ticklish timeshare toothache toothbrush toothbrushes torch torched torches torching torchlight
tortoiseshell toshiba touch touchdown touchdowns touche touched touches touching touchline
touchscreen touchstone touchy township townships trachea tracheal tranche trash trashcan trashed
trashing trashy treacherous treachery trench trenchant trenches triptych trish trisha
troubleshoot troubleshooting turbocharged turbocharger turkish twitch twitched twitches
twitching twitchy tycho ulrich unabashed unabashedly unachievable unapproachable unashamed
unashamedly unattached unblemished unchained unchallenged unchangeable unchanged unchanging
uncharacteristic uncharacteristically uncharted unchecked undistinguished unfashionable
unfinished unflinching unleash unleashed unleashes unleashing unmatched unpolished unpublished
unpunished unquenchable unreachable unscheduled unselfish unshakable unshaven unshift unstash
untouchable untouchables untouched unwashed unwatchable upshot urchin urchins usher ushered
ushering ushers utrecht vanish vanished vanishes vanishing vanquish vanquished varchar varnish
varnished vichy viewership vishnu vouch vouched voucher vouchers wabash walsh warship warships
wasatch wash washable washboard washcloth washed washer washers washes washing washington
washout washroom washy watch watchable watchdog watchdogs watched watcher watchers watches
watchful watching watchmaker watchman watchmen watchtower watershed watersheds wehrmacht welsh
welshman wenatchee wench wheelchair wheelchairs which whichever whiplash whitefish whitewash
whitewashed whitewashing whitish whoosh wichita winch winchell winches winchester windshield
windshields wish wishbone wished wishers wishes wishful wishing witch witchcraft witches
witching woodchuck worcestershire workbench workmanship worksheet worksheets workshop workshops
worship worshiped worshipers worshipful worshiping worships wrench wrenched wrenches wrenching
wretch wretched wristwatch yacht yachting yachts yellowish yeshiva yiddish yorkshire zach
zachariah zachary zechariah zilch zsh zucchini zurich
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


# English and Irish words whose apostrophe only looks like oʻ or gʻ: O'Brien, o'clock, dog's
_NOT_UZBEK = re.compile("^O['\u2019][A-Z][a-z]|^[Oo]['\u2019](?:clock|er)$|[A-Za-z][Gg]['\u2019][Ss]$")


def _looks_foreign(word: str) -> bool:
    """Latin words Uzbek spelling never produces are left alone: ones with w, th, ph, gh,
    c outside ch, or letters outside the Uzbek alphabet (WhatsApp, Shanghai, Photoshop, Açaí),
    and brand names that start with a small i or e followed by a capital, or with any small
    letter followed by a capital in words of 4+ letters (iPhone, iOS, eBay, xBet; not kVt).
    A word with oʻ, gʻ, ö or ğ is always Uzbek (koʻphad)."""
    lw = word.lower()
    if _NOT_UZBEK.search(word):
        return True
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


# Loanword spellings the corpus list lacks, from the MIT-licensed UzTransliterator word list.
_LOANS = dict(pair.split(":") for pair in """
abzas:абзац agglutinatsiya:агглютинация antisiklon:антициклон apellatsiya:апелляция artel:артель
artikulatsiya:артикуляция assimilatsiya:ассимиляция atele:ателье aviamodel:авиамодель
avianoses:авианосец avtomobil:автомобиль banderol:бандероль batalyon:батальон bill:билль
biomitsin:биомицин bosman:боцман bronenoses:броненосец brutselloz:бруцеллоз chest:честь
detal:деталь diagonal:диагональ dirijabl:дирижабль dissimilatsiya:диссимиляция
evolutsion:эволюцион evolutsiya:эволюция evropa:европа falsifikator:фальсификатор
feldmarshal:фельдмаршал fonar:фонарь gantel:гантель garmon:гармонь gospital:госпиталь
gotovalniy:готовальний grifel:грифель inventar:инвентарь izolatsiya:изоляция kalendar:календарь
kalkulator:калькулятор kastrulka:кастрюлька katapulta:катапульта knaz:князь
koeffitsient:коэффициент kompanyon:компаньон konferansye:конферансье los:лось marganes:марганец
medalyon:медальон minonoses:миноносец model:модель monastir:монастирь neft:нефть nenes:ненец
nippel:ниппель panel:панель parallel:параллель parol:пароль pasifist:пацифист pavilyon:павильон
pedal:педаль plasdarm:плацдарм plaskarta:плацкарта plastir:пластирь platskarta:плацкарта
pochtalyon:почтальон politsmeyster:полицмейстер porshen:поршень
radioinssenirovka:радиоинсценировка ranes:ранец rezba:резьба ritsar:рицарь rul:руль
ryeaksion:реакцион ryeaksioner:реакционер ryeaksiya:реакция selluloza:целлюлоза senz:ценз
seytnot:цейтнот shnitsel:шницель shpris:шприц siferblat:циферблат sirkul:циркуль spiral:спираль
tekstil:текстиль telyeinssenirovka:телеинсценировка tulen:тюлень tunnel:туннель
valeryanka:валерьянка vals:вальс valuta:валюта ventil:вентиль vidyeofilm:видеофильм
""".split())
_SPELLINGS = {**_LOANS, **CYRILLIC_WORDS}
# first parts of compounds: avia + model (авиамодель) is spelled like its second part
_COMPOUND = ("avia avto agro aero bio geo gidro elektro radio tele termo foto kino mikro makro moto neyro psixo "
             "zoo video mini super ultra anti").split()
# -ция after a consonant and -тель in Russian loans; pensiya, vakansiya and ekspansiya keep с
_LOAN_RULES = tuple((re.compile(a), b) for a, b in (
    ("филм", "фильм"),
    ("(?<![пвкП])енси(я|ал)", r"енци\1"),
    ("(нк|^ак|^реак|фрак)сия", r"\1ция"),
    (r"(ат|ит)ел((?:лар)?(?:ни|нинг|га|да|дан)?)$", r"\1ель\2"),
))


def _loan_to_cyr(lw: str, out: str) -> str:
    """Spell an unlisted word the way its Russian source is spelled, where that is predictable."""
    for first in _COMPOUND:
        rest = lw[len(first):]
        if lw.startswith(first) and len(rest) >= 5 and rest in _SPELLINGS:
            return _new_word_to_cyr(first, [], 0) + _SPELLINGS[rest]
    low = out.lower()
    for pattern, spelled in _LOAN_RULES:
        low = pattern.sub(spelled, low)
    return out if low == out.lower() else _same_case(out, low)


def _suffixed_cyr(lw: str) -> str | None:
    """A listed word spelled with a final ь, followed by a case or plural ending."""
    for i in range(len(lw) - 2, 2, -1):
        known = _SPELLINGS.get(lw[:i])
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
        known_uzbek = to == "cyrillic" and word.lower() in _SPELLINGS   # sath, fath: Uzbek despite "th"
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
            known = _MONTHS_CYR.get(lw) or _SPELLINGS.get(lw)   # апрель, цемент, объект: spellings Latin cannot show
            known = known or _suffixed_cyr(lw)
            pieces.append(_same_case(word, known) if known else _loan_to_cyr(lw, _month_stem_to_cyr(lw, _new_word_to_cyr(word, issues, s))))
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
