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
        "zachariah zachary zechariah zilch zsh zucchini zurich").split(" ")));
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

    // English and Irish words whose apostrophe only looks like oʻ or gʻ: O'Brien, o'clock, dog's
    private static final Pattern NOT_UZBEK =
        Pattern.compile("^O['\u2019][A-Z][a-z]|^[Oo]['\u2019](?:clock|er)$|[A-Za-z][Gg]['\u2019][Ss]$");

    static boolean looksForeign(String word) {
        String lw = word.toLowerCase();
        if (NOT_UZBEK.matcher(word).find()) return true;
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
