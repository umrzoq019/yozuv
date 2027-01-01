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
  "aachen abolish abolished abolishing accomplish accomplished accomplishes accomplishing " +
  "accomplishment accomplishments ache ached aches acheson achievable achieve achieved achievement " +
  "achievements achiever achievers achieves achieving achilles aching achy admonished aeschylus " +
  "afresh aftershave aftershock aftershocks airbrush airbrushed airship airships airshow aisha " +
  "alchemist alchemists alchemy aldrich amateurish ambush ambushed ambushes amish anachronism " +
  "anachronistic anarchic anarchism anarchist anarchists anarchy anchor anchorage anchored " +
  "anchoring anchorman anchors anchovies anchovy anguish anguished antichrist antioch apache " +
  "apaches appalachia appalachian appalachians apprenticeship apprenticeships approach approachable " +
  "approached approaches approaching arachnid arch archaeological archaeologist archaeologists " +
  "archaeology archaic archangel archangels archbishop archbishops archdeacon archdiocese archduke " +
  "arched archer archers archery arches archetypal archetype archetypes archibald archie archimedes " +
  "archipelago architect architects architectural architecturally architecture architectures " +
  "archival archive archived archives archiving archivist archivists archway armchair armchairs " +
  "artichoke artichokes ash ashamed ashanti ashcroft ashe ashen asher ashes asheville ashland " +
  "ashlee ashley ashore ashram ashton ashtray ashtrays ashy asshole assholes astonish astonished " +
  "astonishing astonishingly astonishment asynchronous attach attache attached attaches attaching " +
  "attachment attachments auschwitz authorship avalanche avalanches awash ayrshire bacchus bach " +
  "bachelor bachelorette bachelors backbench backlash balochistan baluchistan banach bangladeshis " +
  "banish banished banishing banishment banshee banshees barbershop baruch bash bashed bashes " +
  "bashful bashing batch batches bathsheba battleship battleships baywatch beach beached beaches " +
  "beachfront beachhead bearish bechtel bedchamber beech beecher belching belushi bench benched " +
  "benches benching benchmark benchmarks berkshire beseech bewitched bewitching biochemical " +
  "biochemist biochemistry biotech biotechnology bipartisanship birch bishop bishopric bishops " +
  "bitch bitched bitches bitching bitchy blackish blanch blanchard blanche blanched blankenship " +
  "bleach bleached bleacher bleachers bleaching blemish blemishes bloch blockchain blockchains " +
  "bloodshed bloodshot blotches blowtorch bluish blush blushed blushes blushing bolsheviks " +
  "bolshevism bolshoi bombshell bookish bookshelf bookshelves bookshop bookshops boorish bosch " +
  "botch botched bowditch brackish bradshaw brainchild brainwash brainwashed brainwashing branch " +
  "branched branches branching brandished brandishing brash breach breached breaches breaching " +
  "brecht breech breeches brioche britches british broach broached broadsheet brochure brochures " +
  "bronchial bronchitis brooch brooches brownish brunch brush brushed brushes brushing brutish " +
  "buchanan bucharest buckshot bullish bullshit bullshitting bunch bunched bunches burnished busch " +
  "bush bushels bushes bushings bushnell bushy butch butcher butchered butchering butchers butchery " +
  "butterscotch cache cached caches cachet caching camacho camshaft capuchin carmichael cash " +
  "cashback cashed cashes cashew cashews cashier cashiers cashing cashless cashmere catch catcher " +
  "catchers catches catching catchment catchphrase catchphrases catchy catechism catfish cauchy " +
  "cavendish censorship chadian chadwick chafe chaff chafing chagall chagrin chain chained chaining " +
  "chains chainsaw chainsaws chair chaired chairing chairlift chairman chairmanship chairmen " +
  "chairperson chairs chairwoman chaise chakra chaldean chalet chalets chalice chalk chalkboard " +
  "chalked chalky challenge challenged challenger challengers challenges challenging chalmers " +
  "chamber chambered chamberlain chambers chameleon chameleons chamois chamomile champ champagne " +
  "champaign champion championed championing champions championship championships champlain champs " +
  "chance chanced chancel chancellor chancellors chancery chances chandelier chandeliers chandigarh " +
  "chandler chandra chanel chaney change changeable changed changeling changelog changeover changer " +
  "changers changes changing changsha channel channeled channeling channels channing chant chanted " +
  "chantilly chanting chants chaos chaotic chaparral chapel chapels chaplain chaplaincy chaplains " +
  "chaplin chapped chaps chapter chapters char character characteristic characteristically " +
  "characteristics characterization characterizations characterize characterized characterizes " +
  "characterizing characters charade charades charcoal chard chardonnay charge chargeable charged " +
  "charger chargers charges charging chariot chariots charisma charismatic charitable charities " +
  "charity charlatan charlatans charlemagne charlene charles charleston charley charlie charlotte " +
  "charlottesville charlottetown charlton charmaine charmed charmer charming charmingly charms " +
  "charon charred chars chart charted charter chartered charters charting chartres chartreuse " +
  "charts chas chase chased chaser chasers chases chasing chasm chassis chaste chastise chastised " +
  "chastising chastity chat chatbot chateau chatroom chats chattanooga chatted chattel chatter " +
  "chattering chatting chatty chaucer chauffeur chauffeurs chauncey chautauqua chauvinism " +
  "chauvinist chauvinistic chavez che cheap cheaper cheapest cheaply cheat cheated cheater cheaters " +
  "cheating cheats chechnya check checkbook checkbox checked checker checkerboard checkered " +
  "checkers checking checklist checklists checkmate checkout checkpoint checkpoints checks checkup " +
  "checkups cheddar cheek cheekbone cheekbones cheeked cheeks cheeky cheep cheer cheered cheerful " +
  "cheerfully cheerfulness cheering cheerio cheerios cheerleader cheerleaders cheerleading cheers " +
  "cheery cheese cheeseburger cheeseburgers cheesecake cheeses cheesy cheetah cheetahs cheetos " +
  "cheever chef chefs chekhov chelsea cheltenham chelyabinsk chem chemical chemically chemicals " +
  "chemist chemistry chemists chemo chemotherapy chen cheney cheng chengdu chennai cheque cheques " +
  "cher cheri cherie cherish cherished cherishes cherishing chernobyl cherokee cherokees cherries " +
  "cherry cherub cheryl chesapeake cheshire chess chessboard chest chested chester chesterfield " +
  "chesterton chestnut chestnuts chests cheung chevalier chevrolet chevron chevy chew chewed " +
  "chewing chews chewy cheyenne chi chianti chiba chic chicago chicane chicano chichester chichi " +
  "chick chickasaw chicken chickenpox chickens chickpea chickpeas chicks chico chicory chided chief " +
  "chiefly chiefs chieftain chieftains chiffon chihuahua chihuahuas child childbearing childbirth " +
  "childcare childhood childhoods childish childless childlike children childrens childs chile " +
  "chilean chileans chill chilled chiller chilli chilling chills chilly chime chimed chimera chimes " +
  "chimney chimneys chimp chimpanzee chimpanzees chimps china chinatown chinchilla chine chinese " +
  "chino chinook chinos chins chip chipmunk chipmunks chipotle chipped chippendale chipper chippewa " +
  "chipping chippy chips chiquita chiropractic chiropractor chiropractors chirp chirping chirps " +
  "chisel chiseled chisels chisholm chittagong chivalrous chivalry chivas chives chlamydia chloe " +
  "chloride chlorinated chlorine chloroform chlorophyll chloroplast chloroplasts chmod choc chock " +
  "chocolate chocolates choctaw choice choices choir choirs choke choked choker chokes choking " +
  "cholera cholesterol chomp chomping chomsky chongqing choose chooses choosing choosy chopped " +
  "chopper choppers chopping choppy chopra chops chopsticks choral chorale chord chords chore " +
  "choreograph choreographed choreographer choreographers choreography chores chorus choruses chose " +
  "chosen chou chow chowder chris chrissy christ christa christchurch christen christendom " +
  "christened christening christensen christi christian christianity christians christie christina " +
  "christine christmas christmases christmastime christopher christy chromatic chromatin " +
  "chromatography chrome chromebook chromebooks chromium chromosomal chromosome chromosomes chronic " +
  "chronically chronicle chronicled chronicler chroniclers chronicles chronicling chronograph " +
  "chronological chronologically chronology chronometer chroot chrysalis chrysanthemum " +
  "chrysanthemums chrysler chrysostom chub chubby chuck chucked chucking chuckle chuckled chuckles " +
  "chuckling chucks chuffed chug chugging chum chummy chump chumps chums chung chunk chunks chunky " +
  "church churches churchill churchman churchyard churn churned churning churns chute chutes " +
  "chutney chutzpah cinch citizenship clash clashed clashes clashing clench clenched clenching " +
  "clerkship cliche cliched cliches clinch clinched clincher clinches clinching clutch clutched " +
  "clutches clutching coach coached coaches coaching coachman cochin cochise cochlear cochran " +
  "cockroach cockroaches comanche comanches companionship conch cornish cornstarch couch couched " +
  "couches courtship craftsmanship crankshaft crash crashed crashes crashing crayfish crichton " +
  "crochet crocheted crotch crouch crouched crouching crunch crunched crunches crunching crunchy " +
  "crush crushed crusher crushers crushes crushing crutch crutches cushion cushioned cushioning " +
  "cushions cushy cuttlefish czech czechoslovak czechoslovakia czechs dachau dachshund danish dash " +
  "dashboard dashboards dashed dasher dashes dashing dealership dealerships debauchery demolish " +
  "demolished demolishing derbyshire dervish detach detachable detached detaching detachment " +
  "detachments deutsch deutsche deutschland devilish dichotomous dichotomy dictatorship " +
  "dictatorships dietrich diminish diminished diminishes diminishing directorship discharge " +
  "discharged discharges discharging discipleship disenchanted disenchantment disenfranchised " +
  "disenfranchisement dish disharmony disheartened disheartening dished dishes disheveled dishing " +
  "dishonest dishonestly dishonesty dishonor dishonorable dishonored dishwasher dishwashers " +
  "dispatch dispatched dispatcher dispatchers dispatches dispatching distinguish distinguishable " +
  "distinguished distinguishes distinguishing ditch ditched ditches ditching dogfish dorchester " +
  "douche drench drenched drenching duchamp duchess duchy dutch dutchman each earshot echelon " +
  "echelons echo echoed echoes echoing echolocation echos editorship eggshell eggshells ehrlich " +
  "eichmann eldritch elisha elvish embellish embellished embellishment embellishments enchant " +
  "enchanted enchanting enchantment enchantress enchilada enchiladas encroach encroached " +
  "encroaching encroachment english englishman englishmen enmeshed enoch enrich enriched enriches " +
  "enriching enrichment enshrined entrench entrenched entrepreneurship epoch epochs erich " +
  "eschatology escher escherichia eschew eschewed eschewing establish established establishes " +
  "establishing establishment establishments etch etched etching etchings eucharist eucharistic " +
  "eunuch eunuchs exchange exchangeable exchanged exchanges exchanging exchequer extinguish " +
  "extinguished extinguisher extinguishers extinguishing eyelash eyelashes famished fashion " +
  "fashionable fashionably fashioned fashioning fashionista fashionistas fashions fellowship " +
  "fellowships fetch fetched fetches fetching fetish fetishes fetishism feverish feverishly " +
  "fiendish finch finches finish finished finisher finishers finishes finishing finnish fischer " +
  "fish fishbowl fished fisher fisheries fisherman fishermen fishers fishery fishes fishing fishnet " +
  "fishy fitch fitchburg flagship flash flashback flashbacks flashed flasher flashers flashes " +
  "flashing flashlight flashlights flashy fleischer flemish flesh fleshed fleshy fletcher flinch " +
  "flinched flinching flourish flourished flourishes flourishing flowchart flush flushed flushes " +
  "flushing flycatcher foolish foolishly foolishness foreshadow foreshadowed foreshadowing " +
  "foreshore franchise franchised franchisee franchisees franchises franchising frankish freakish " +
  "freakishly french frenchman frenchmen fresh freshen freshener fresher freshers freshest freshly " +
  "freshman freshmen freshness freshwater friedrich friendship friendships frobisher fuchs fuchsia " +
  "fukushima furnish furnished furnishing furnishings ganesha garish garnish garnished gash gauche " +
  "gaucho geisha geochemistry gershwin ghoulish gibberish gilchrist gilgamesh gingrich girlish gish " +
  "glasshouse glitch glitches glitching gnashing gnocchi goldfinch goldfish goodrich gorbachev gosh " +
  "gotcha gouache governorship grandchild grandchildren grasshopper grasshoppers grayish greenish " +
  "greenwich gresham gretchen grinch grouch grouchy guardianship gulch gunship gunships gunshot " +
  "gunshots gushed gushes gushing hairbrush hamish hampshire handkerchief handkerchiefs handshake " +
  "handshakes hardship hardships harpsichord harsh harsher harshest harshly harshness hash hashed " +
  "hashes hashing hashish hashtag hashtags hatch hatchback hatched hatchery hatches hatchet " +
  "hatching hawkish headache headaches headteacher heartache heartaches heimlich heinrich hellish " +
  "henchman henchmen herschel hershel hershey hertfordshire hierarchical hierarchies hierarchy " +
  "hiroshima hirsch hitachi hitch hitchcock hitched hitches hitchhiker hitchhikers hitchhiking " +
  "hitching hogwash homeschooling honcho honshu hooch hopscotch horsemanship horseradish horseshit " +
  "horseshoe horseshoes hotpatch hotshot hotshots hunch hunchback hunched hushed hutch hutchinson " +
  "hydrochloride hypochondriac impeach impeachable impeached impeaching impeachment impoverished " +
  "inasmuch inch inched inches inching indistinguishable indochina inshore interchange " +
  "interchangeable interchangeably interchanges internship internships ipswich irish irishman " +
  "irishmen ischemia ischemic isherwood ishmael ishtar itch itches itching itchy jellyfish jericho " +
  "jewish joachim josh joshua kalashnikov kamchatka karachi kardashian keisha kenosha ketch ketchup " +
  "khrushchev kingfisher kingfishers kingship kinship kirchner kirsch kitchen kitchener kitchens " +
  "kitsch koch kosher krishna kurdish kyushu ladyship lakshmi lancashire languish languished " +
  "languishing larch lash lashed lashes lashing latch latched latches latching launch launched " +
  "launcher launchers launches launching launchpad lavish lavished lavishly leach leaching " +
  "leadership leash leashes lech lecherous leech leeches leprechaun leprechauns librarianship " +
  "lichen lichens lichtenstein liechtenstein linchpin loch logitech longish lordship lordships " +
  "lunch lunchbox luncheon lunches lunchtime lurch lurched lush lynch lynchburg lynched lynching " +
  "lynchings mach machado machete machetes machiavelli machiavellian machinations machine machined " +
  "machinery machines machining machinist machinists machismo macho macintosh mackintosh " +
  "maharashtra makeshift malachi malachite malnourished manchester manchu manchuria manchurian " +
  "march marched marchers marches marching marchioness mariachi marksmanship marrakesh marsh marsha " +
  "marshal marshall marshals marshes marshland marshmallow marshmallows marshy mash mashed mashing " +
  "mashup masochism masochist masochistic massachusetts masterchef match matchbox matched matches " +
  "matching matchless matchmaker matchmaking matchup matriarch mech mechanic mechanical " +
  "mechanically mechanics mechanism mechanisms mechanistic mechanization mechanized melancholia " +
  "melancholic melancholy membership memberships mensch mentorship merch merchandise merchandising " +
  "merchant merchants mesh meshed meshes mich michael michaels micheal michel michelangelo michele " +
  "michelin michelle michelson michigan microchip microchips midshipman midshipmen milkshake " +
  "milkshakes mischief mischievous mishandled mishandling mishap mishaps misheard mismatch " +
  "mismatched mismatches misshapen mitch mitchel mitchell mitochondria mitochondrial mitsubishi " +
  "mogadishu moloch monarch monarchical monarchies monarchist monarchs monarchy monochromatic " +
  "monochrome mooch moonshine moorish moustache mouthwash much mugshot mulch multichannel munch " +
  "munchies munching munchkin munchkins munich murchison murdoch mushroom mushrooms mushy " +
  "musicianship mustache mustaches nacho nachos nanotechnology nash nashua nashville natasha " +
  "natchez nebuchadnezzar newsflash niche niches nicholas nichole nicholls nichols nicholson " +
  "nietzsche nightmarish nightshade nonchalant nonchalantly norwich notch notched notches notching " +
  "nourish nourished nourishes nourishing nourishment nutshell nvarchar ochoa offshoot offshoots " +
  "offshore okeechobee oligarch oligarchs oligarchy onshore orchard orchards orchestra orchestral " +
  "orchestras orchestrate orchestrated orchestrating orchestration orchid orchids oshawa oshkosh " +
  "ostrich ostriches ouch outlandish outreach outshine outstretched overarching overcharge " +
  "overcharged overcharging overreach overreaching overshadow overshadowed overshadowing " +
  "overshadows overshoot overshot ownership oxfordshire pacheco paintbrush panache parachute " +
  "parachuted parachutes parachuting parched parchment parish parishes parishioner parishioners " +
  "parochial parrish partisanship partnership partnerships paschal pasha pastiche patch patched " +
  "patches patching patchouli patchwork patchy patriarch patriarchal patriarchate patriarchs " +
  "patriarchy paycheck paychecks peach peaches peachy penchant penmanship pentateuch perch " +
  "perchance perched perches perish perishable perished perishing pershing peshawar petrochemical " +
  "petrochemicals phish phishing pikachu pinch pinched pinches pinching pinkish pinocchio pinochet " +
  "pistachio pistachios pitch pitched pitcher pitchers pitches pitchfork pitchforks pitching plush " +
  "plutarch poach poached poacher poachers poaching polish polished polishes polishing polytechnic " +
  "poncho pooch porch porches porsche posh pouch pouches pradesh pratchett preach preached preacher " +
  "preachers preaches preaching preachy prefetch premiership premierships preschool preschoolers " +
  "preschools pritchard professorship proprietorship psych psyche psyched psychedelia psychedelic " +
  "psychedelics psychiatric psychiatrist psychiatrists psychiatry psychic psychical psychics psycho " +
  "psychoactive psychoanalysis psychoanalyst psychoanalytic psychological psychologically " +
  "psychologist psychologists psychology psychometric psychopath psychopathic psychopathology " +
  "psychopaths psychopathy psychos psychosis psychosomatic psychotherapist psychotherapy psychotic " +
  "psychotropic publish published publisher publishers publishes publishing punch punched puncher " +
  "punches punching punchline punchy punish punishable punished punishes punishing punishment " +
  "punishments purchase purchased purchaser purchasers purchases purchasing purplish push pushed " +
  "pusher pushers pushes pushing pushover pushy putsch pynchon pyrotechnic pyrotechnics quash " +
  "quashed quechua quench quenched quenching quiche rachael rachel rachelle radish radishes " +
  "ramakrishna ramshackle ranch rancher ranchers ranches ranching rancho rapprochement rash rashes " +
  "rashly ratchet raunchy reach reachable reached reaches reaching readership reattach receivership " +
  "recharge rechargeable recharged recharging recheck recherche reddish redshift reestablish " +
  "reestablished refetch refresh refreshed refresher refreshes refreshing refreshingly refreshment " +
  "refreshments refurbish refurbished refurbishing refurbishment rehash reich relationship " +
  "relationships relaunch relaunched relinquish relinquished relinquishing relish relished relishes " +
  "relishing rematch replenish replenished replenishing replenishment reproach republished " +
  "repurchase repurchased reschedule rescheduled rescheduling research researched researcher " +
  "researchers researches researching reshape reshaped reshaping reshuffle retouched retouching " +
  "retrenchment rich richard richards richardson richelieu richer riches richest richie richly " +
  "richmond richness richter rickshaw ricochet ridership ritchie roach roaches roadshow rocha " +
  "rochdale roche rochelle rochester rorschach rothschild rubbish rush rushdie rushed rusher " +
  "rushers rushes rushing rushmore saatchi saccharine sachs sagebrush sanchez sancho sandwich " +
  "sandwiched sandwiches sash sashes saskatchewan sasquatch satchel sch schadenfreude schedule " +
  "scheduled scheduler schedules scheduling schema schematic schematics scheme schemes scheming " +
  "schenectady schick schiff schiller schilling schindler schism schist schizoid schizophrenia " +
  "schizophrenic schlesinger schloss schmidt schmuck schneider schnitzel schoenberg scholar " +
  "scholarly scholars scholarship scholarships scholastic scholes school schoolboy schoolboys " +
  "schoolchildren schooled schoolers schoolgirl schoolgirls schoolhouse schooling schoolmaster " +
  "schoolmate schoolmates schools schoolteacher schoolwork schoolyard schooner schooners " +
  "schopenhauer schroeder schubert schultz schulz schumacher schumann schumer schuster schuyler " +
  "schuylkill schwartz schwarzenegger schweitzer scorch scorched scorcher scorching scotch scottish " +
  "scratch scratched scratches scratching scratchy screech screeches screeching screenshot " +
  "screenshots scrunched search searchable searched searcher searchers searches searching " +
  "searchlight searchlights seashell seashells seashore selfish selfishly selfishness seychelles " +
  "shaanxi shabby shack shackle shackled shackles shackleton shacks shade shaded shades shading " +
  "shadow shadowed shadowing shadows shadowy shady shaffer shaft shafted shafts shag shagged " +
  "shagging shaggy shaka shake shakedown shaken shaker shakers shakes shakespeare shakespearean " +
  "shakeup shaking shakira shaky shale shall shallot shallots shallow shallower shallows shalom " +
  "shalt shamanic shamanism shamans shambles shame shamed shameful shamefully shameless shamelessly " +
  "shames shampoo shampoos shamrock shana shandong shandy shane shanghai shank shanks shanna " +
  "shannon shanty shanxi shape shaped shapeless shapely shapes shaping shapiro shaq shard shards " +
  "share shared shareholder shareholders shareholding shares sharia shariah sharing shark sharks " +
  "sharon sharp sharpe sharpen sharpened sharpener sharpening sharpens sharper sharpest sharpie " +
  "sharply sharpness sharps sharpshooter sharpshooters shasta shatter shattered shattering shatters " +
  "shaun shauna shave shaved shaven shaver shavers shaves shaving shavings shaw shawl shawls shawn " +
  "shawna shawnee she shea sheaf shear sheared shearer shearing shears sheath sheathed sheathing " +
  "sheaths sheaves sheba shebang sheboygan shed shedding sheds sheehan sheen sheena sheep sheepdog " +
  "sheepish sheepishly sheepskin sheer sheeran sheet sheeting sheets sheffield sheikh sheikhs " +
  "sheila shekels shelby sheldon shelf shell shellac shelled shelley shellfish shelling shells " +
  "shelly shelter sheltered sheltering shelters shelton shelve shelved shelves shelving shenandoah " +
  "shenanigans shenyang shenzhen shepard shepherd shepherds sheppard sheraton sherbet sheridan " +
  "sheriff sheriffs sherlock sherman sherpa sherri sherry sherwood sheryl shes shetland shew shh " +
  "shied shield shielded shielding shields shift shifted shifter shifting shifts shifty shiite " +
  "shiites shill shilling shillings shills shiloh shimmer shimmering shimmery shimmy shindig shine " +
  "shined shiner shines shingle shingles shining shinji shins shinto shiny ship shipboard " +
  "shipbuilder shipbuilders shipbuilding shipmates shipment shipments shipped shipper shippers " +
  "shipping ships shipwreck shipwrecked shipwrecks shipyard shipyards shiraz shire shires shirley " +
  "shirt shirtless shirts shit shite shithead shitheads shitload shits shittiest shitting shitty " +
  "shiv shiva shiver shivered shivering shivers shoal shoals shock shocked shocker shockers " +
  "shocking shockingly shocks shoddy shoe shoelace shoelaces shoemaker shoes shoestring shogun " +
  "shogunate shone shoo shook shoot shooter shooters shooting shootings shootout shootouts shoots " +
  "shop shopkeeper shopkeepers shoplifter shoplifting shoppe shopped shopper shoppers shopping " +
  "shops shore shoreline shorelines shores shoring short shortage shortages shortbread shortcake " +
  "shortcoming shortcomings shortcut shortcuts shorted shorten shortened shortening shortens " +
  "shorter shortest shortfall shortfalls shorthand shorthanded shorting shortlist shortlisted " +
  "shortly shortness shorts shortsighted shortstop shortwave shorty shoshone shot shotgun shotguns " +
  "shots should shoulda shoulder shouldered shouldering shoulders shouldnt shout shouted shouting " +
  "shoutout shouts shove shoved shovel shoveled shoveling shovels shoves shoving show showbiz " +
  "showboat showcase showcased showcases showcasing showdown showed shower showered showering " +
  "showers showgirl showgirls showground showing showings showman showmanship shown showpiece " +
  "showroom showrooms shows showstopper showtime showy shrank shrapnel shred shredded shredder " +
  "shredding shreds shrek shreveport shrew shrewd shrewdly shriek shrieked shrieking shrieks shrike " +
  "shrill shrimp shrimps shrine shrines shrink shrinkage shrinking shrinks shrivel shriveled " +
  "shropshire shroud shrouded shrouds shrub shrubbery shrubs shrug shrugged shrugging shrugs shrunk " +
  "shrunken shtick shuck shucks shudder shuddered shuddering shudders shuffle shuffled shuffles " +
  "shuffling shunned shunning shuns shunted shunting shush shut shutdown shutdowns shutout shutouts " +
  "shuts shutter shuttered shutters shutting shuttle shuttles shuttling shy shylock shyly shyness " +
  "sichuan sideshow sketch sketchbook sketched sketches sketching sketchy skirmish skirmishes " +
  "skittish slash slashed slasher slashes slashing slideshow slingshot sloshing slouch slouching " +
  "sluggish slush slushy smallish smartwatch smartwatches smash smashed smashes smashing smooch " +
  "snapchat snapshot snapshots snatch snatched snatcher snatchers snatches snatching snitch " +
  "snitches snitching snobbish snowshoe spaceship spaceships spanish speech speeches speechless " +
  "speechwriter spinach splash splashed splashes splashing sponsorship sportsmanship spreadsheet " +
  "spreadsheets squash squashed squashing squeamish squelch squish squished squishy sriracha ssh " +
  "staffordshire stagecoach standish starch starches starchy starfish starship stash stashed " +
  "stashing staunch staunchly steamship steamships steeplechase stench stepchildren stewardship " +
  "stitch stitched stitches stitching stochastic stomach stomachs stopwatch stretch stretched " +
  "stretcher stretchers stretches stretching stretchy strychnine stylesheet stylish subbranch such " +
  "sunfish sunshine supercharge supercharged supercharger surcharge surcharges sushi swashbuckling " +
  "swatch swatches sweatshirt sweatshirts sweatshop sweatshops swedish swish swisher switch " +
  "switchblade switchboard switched switcher switches switching swoosh swordfish synchronicity " +
  "synchronization synchronize synchronized synchronizing synchronous synchrony tachycardia tarnish " +
  "tarnished tarnishing tashkent tchaikovsky teach teachable teacher teachers teaches teaching " +
  "teachings tech techie techies technical technicalities technicality technically technician " +
  "technicians technicolor technique techniques techno technocratic technocrats technological " +
  "technologically technologies technologist technologists technology techs thatch thatched " +
  "thatcher thrash thrashed thrasher thrashing thresher threshing threshold thresholds thrush " +
  "ticklish timeshare toothache toothbrush toothbrushes torch torched torches torching torchlight " +
  "tortoiseshell toshiba touch touchdown touchdowns touche touched touches touching touchline " +
  "touchscreen touchstone touchy township townships trachea tracheal tranche trash trashcan trashed " +
  "trashing trashy treacherous treachery trench trenchant trenches triptych trish trisha " +
  "troubleshoot troubleshooting turbocharged turbocharger turkish twitch twitched twitches " +
  "twitching twitchy tycho ulrich unabashed unabashedly unachievable unapproachable unashamed " +
  "unashamedly unattached unblemished unchained unchallenged unchangeable unchanged unchanging " +
  "uncharacteristic uncharacteristically uncharted unchecked undistinguished unfashionable " +
  "unfinished unflinching unleash unleashed unleashes unleashing unmatched unpolished unpublished " +
  "unpunished unquenchable unreachable unscheduled unselfish unshakable unshaven unshift unstash " +
  "untouchable untouchables untouched unwashed unwatchable upshot urchin urchins usher ushered " +
  "ushering ushers utrecht vanish vanished vanishes vanishing vanquish vanquished varchar varnish " +
  "varnished vichy viewership vishnu vouch vouched voucher vouchers wabash walsh warship warships " +
  "wasatch wash washable washboard washcloth washed washer washers washes washing washington " +
  "washout washroom washy watch watchable watchdog watchdogs watched watcher watchers watches " +
  "watchful watching watchmaker watchman watchmen watchtower watershed watersheds wehrmacht welsh " +
  "welshman wenatchee wench wheelchair wheelchairs which whichever whiplash whitefish whitewash " +
  "whitewashed whitewashing whitish whoosh wichita winch winchell winches winchester windshield " +
  "windshields wish wishbone wished wishers wishes wishful wishing witch witchcraft witches " +
  "witching woodchuck worcestershire workbench workmanship worksheet worksheets workshop workshops " +
  "worship worshiped worshipers worshipful worshiping worships wrench wrenched wrenches wrenching " +
  "wretch wretched wristwatch yacht yachting yachts yellowish yeshiva yiddish yorkshire zach " +
  "zachariah zachary zechariah zilch zsh zucchini zurich"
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
// English and Irish words whose apostrophe only looks like oʻ or gʻ: O'Brien, o'clock, dog's
const NOT_UZBEK = /^O['\u2019][A-Z][a-z]|^[Oo]['\u2019](?:clock|er)$|[A-Za-z][Gg]['\u2019][Ss]$/;
function looksForeign(w) {
  const l = w.toLowerCase();
  if (NOT_UZBEK.test(w)) return true;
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
// Loanword spellings the corpus list lacks, from the MIT-licensed UzTransliterator word list.
const LOANS = Object.fromEntries((
  "abzas:абзац agglutinatsiya:агглютинация antisiklon:антициклон apellatsiya:апелляция artel:артель " +
  "artikulatsiya:артикуляция assimilatsiya:ассимиляция atele:ателье aviamodel:авиамодель " +
  "avianoses:авианосец avtomobil:автомобиль banderol:бандероль batalyon:батальон bill:билль " +
  "biomitsin:биомицин bosman:боцман bronenoses:броненосец brutselloz:бруцеллоз chest:честь " +
  "detal:деталь diagonal:диагональ dirijabl:дирижабль dissimilatsiya:диссимиляция " +
  "evolutsion:эволюцион evolutsiya:эволюция evropa:европа falsifikator:фальсификатор " +
  "feldmarshal:фельдмаршал fonar:фонарь gantel:гантель garmon:гармонь gospital:госпиталь " +
  "gotovalniy:готовальний grifel:грифель inventar:инвентарь izolatsiya:изоляция kalendar:календарь " +
  "kalkulator:калькулятор kastrulka:кастрюлька katapulta:катапульта knaz:князь " +
  "koeffitsient:коэффициент kompanyon:компаньон konferansye:конферансье los:лось marganes:марганец " +
  "medalyon:медальон minonoses:миноносец model:модель monastir:монастирь neft:нефть nenes:ненец " +
  "nippel:ниппель panel:панель parallel:параллель parol:пароль pasifist:пацифист pavilyon:павильон " +
  "pedal:педаль plasdarm:плацдарм plaskarta:плацкарта plastir:пластирь platskarta:плацкарта " +
  "pochtalyon:почтальон politsmeyster:полицмейстер porshen:поршень " +
  "radioinssenirovka:радиоинсценировка ranes:ранец rezba:резьба ritsar:рицарь rul:руль " +
  "ryeaksion:реакцион ryeaksioner:реакционер ryeaksiya:реакция selluloza:целлюлоза senz:ценз " +
  "seytnot:цейтнот shnitsel:шницель shpris:шприц siferblat:циферблат sirkul:циркуль spiral:спираль " +
  "tekstil:текстиль telyeinssenirovka:телеинсценировка tulen:тюлень tunnel:туннель " +
  "valeryanka:валерьянка vals:вальс valuta:валюта ventil:вентиль vidyeofilm:видеофильм "
).trim().split(" ").map((pair) => pair.split(":")));
const SPELLINGS = { ...LOANS, ...CYRILLIC_WORDS };
// first parts of compounds: avia + model (авиамодель) is spelled like its second part
const COMPOUND = ("avia avto agro aero bio geo gidro elektro radio tele termo foto kino mikro makro moto neyro psixo " +
  "zoo video mini super ultra anti").split(" ");
// -ция after a consonant and -тель in Russian loans; pensiya, vakansiya and ekspansiya keep с
const LOAN_RULES = [
  [/филм/g, "фильм"],
  [/(?<![пвкП])енси(я|ал)/g, "енци$1"],
  [/(нк|^ак|^реак|фрак)сия/g, "$1ция"],
  [/(ат|ит)ел((?:лар)?(?:ни|нинг|га|да|дан)?)$/g, "$1ель$2"],
];
// Spell an unlisted word the way its Russian source is spelled, where that is predictable.
function loanToCyr(lw, out) {
  for (const first of COMPOUND) {
    const rest = lw.slice(first.length);
    if (lw.startsWith(first) && rest.length >= 5 && Object.hasOwn(SPELLINGS, rest)) return newWordToCyr(first) + SPELLINGS[rest];
  }
  const low = LOAN_RULES.reduce((s, [pattern, spelled]) => s.replace(pattern, spelled), out.toLowerCase());
  return low === out.toLowerCase() ? out : sameCase(out, low);
}

function suffixedCyr(lw) {
  for (let i = lw.length - 2; i > 2; i--) {
    const stem = lw.slice(0, i);
    const known = Object.hasOwn(SPELLINGS, stem) ? SPELLINGS[stem] : null;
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
    const known = to !== "cyrillic" ? null : Object.hasOwn(MONTHS_CYR, lw) ? MONTHS_CYR[lw] : Object.hasOwn(SPELLINGS, lw) ? SPELLINGS[lw] : null;
    if (prot || keepL.has(stripAp(lw)) || isBrand(w) || (to === "cyrillic" && isRoman(w, nw, e)) || wordScript(w) !== "latin" || (foreignHere(w, nw, s, e) && !known)) return w;
    if (to === "latin") return newWordToOld(w);
    const word = known ?? (to === "cyrillic" ? suffixedCyr(lw) : null);
    return word ? sameCase(w, word) : loanToCyr(lw, monthStemToCyr(lw, newWordToCyr(w)));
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
