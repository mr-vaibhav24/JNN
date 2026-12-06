"""What kind of problem the caller means, in the official categories of the Nagar Nigam portal.

Codes are the portal's own numbers: N101 is category 101, N101_10 its sub-category 10
("Dog is dead"). The full list is apps/api/app/data/nigam_categories.json.

How Neha uses it:
1. The caller's first words are matched against every choice. A choice needs all its word
   groups, so "kutta mar gaya" (dog + dead) wins over "kutte" (stray dogs).
2. If only the topic is clear ("safai karwani hai"), Neha asks the topic's question.
3. The answer is matched against that topic's choices only. Nothing fits: the topic's "Other".
"""

import re
import unicodedata
from dataclasses import dataclass

Group = frozenset[str]


def group(words: str) -> Group:
    return frozenset(unicodedata.normalize("NFC", w) for w in words.split())


# ---------- words (Latin Hinglish, Devanagari and English) ----------
DEAD = group("mara mari mare mar maraa marr dead died मरा मरी मरे मर मृत मुर्दा")
DOG = group("kutta kutte kuta kute kutiya dog dogs कुत्ता कुत्ते कुतिया")
CAT = group("billi billa cat बिल्ली बिल्ला")
MONKEY = group("bandar bandaro monkey monkeys बंदर बन्दर बंदरों")
PIG = group("suar suwar suvar sooar pig pigs सूअर सुअर सुवर")
COW = group("gaay gay gai gaye cow गाय")
BULL = group("bail saand sand saandh bull बैल सांड सांड़ साँड")
HORSE = group("ghoda ghoda horse घोड़ा घोडा")
CALF = group("bachda bachhda calf बछड़ा बछडा")
CATTLE = COW | BULL | group("bhains maweshi cattle buffalo भैंस मवेशी")
ANIMAL = group("janwar jaanwar janvar pashu animal जानवर पशु")
SMALL = group("chhota chota small छोटा")
STRAY = group("awara aawara stray आवारा")
BITE = group("kaat kaata katne kaatne kaatta bite aggressive khatarnak काट काटा काटने खतरनाक")
DAIRY = group("dairy dairi डेयरी डेरी")

GARBAGE = group("kachra kachara kooda kuda kudaa garbage trash waste कचरा कचरे कूड़ा कूडा")
PILE = group("dher dhair pile heap ढेर")
PLOT = group("plot plat khali प्लॉट प्लाट खाली")
DUSTBIN = group("dustbin peti container डस्टबिन पेटी")
DEPOT = group("depot dipo डिपो")
HOUSE = group("ghar house घर")
VEHICLE = group("gaadi gadi vehicle tipper truck गाड़ी गाडी")
COME = group("aati aayi aaya aata aai aate come comes came आती आई आया आता आते")
LATE = group("time late der samay टाइम समय देर")
SONG = group("gana gaana song jingle गाना")
STOP = group("rukti rukta stop रुकती रूकती रुकता")
HELPER = group("helper हेल्पर हैल्पर")
MONEY = group("paise paisa money पैसे पैसा")
SWEEPER = group("jamadar jamaadar sweeper safaikarmi जमादार")
CLEAN = group("safai saaf saf clean cleaning सफाई सफ़ाई साफ")
DIRTY = group("ganda gandi gande dirty गंदा गन्दा गंदी गन्दी")
WATER = group("pani paani water पानी")
STREET = group("gali galli street गली")
ROAD = group("road sadak sarak रोड सड़क सडक")
DRAIN = group("nali naali drain नाली")
NALA = group("nala naala नाला नाले")
DEBRIS = group("malba malwa debris मलबा मलवा")
MATERIAL = group("material maal मटेरियल")
GRAVEL = group("bajri gravel ret बजरी रेत")
URINE = group("peshab urine urination पेशाब")
LATRINE = group("shauch latrine defecation शौच")

SEWER = group("sewer seewar gutter सीवर गटर")
CHAMBER = group("chamber manhole dhakkan cover चैंबर चेम्बर ढक्कन")
BROKEN = group("toota tuta tooti broken टूटा टूटी टूट")
SUNK = group("daba dabaa dhasa sunk दबा धंसा")
POTHOLE = group("gaddha gaddhe gadda gadde khadda pothole potholes गड्ढा गड्ढे गड्डे")
BUILD = group("banwani banani banwana naya nayi new build बनवानी बनानी नया नई")

LIGHT = group("light lights batti bulb lamp streetlight लाइट बत्ती बल्ब")
LED = group("led एलईडी")
TUBE = group("tube tubelight ट्यूब")
SODIUM = group("sodium सोडियम")
DAY = group("din day दिन")
WIRE = group("wire taar tar वायर तार")
SWITCH = group("switch स्विच स्वीच")
NEW = group("naya nayi nai new लगवानी नया नई")
PARK = group("park garden bagicha udyan पार्क बगीचा उद्यान")
WHOLE = STREET | group("puri poori sab saari sari पूरी सारी")
OFF = group("band off kharab kharaab bujhi kharaab खराब ख़राब बंद बुझी")
CONNECTION = group("connection chori कनेक्शन चोरी")
DIRECTION = group("direction disha डायरेक्शन दिशा")

TREE = group("ped tree trees branch daali पेड़ पेड डाली")
FELL = group("gir gira giri gire fallen fell गिरा गिरी गिरे")
TRIM = group("chhatai chatai trim kaatni छंटाई छटाई")
GYM = group("gym जिम")
PLAY = group("jhula jhoola swing khel equipment झूला खेल")
FOUNTAIN = group("fountain fawwara फव्वारा फवारा")
FOOTPATH = group("footpath फुटपाथ")
TOILET = group("toilet shauchalay sulabh शौचालय टॉयलेट")
BLOCK = group("block jam choke chok बंद जाम")

ENCROACH = group("atikraman kabja kabza encroachment अतिक्रमण कब्जा कब्ज़ा")
STALL = group("thela thele thadi stall cart ठेला ठेले थड़ी")
SHOP = group("dukan dukaan shop दुकान")
GOODS = group("saman samaan goods सामान")
BUILDING = group("nirman construction निर्माण")
BASEMENT = group("basement बेसमेंट")
CUTTING = group("cutting khod khudai कटिंग खोद")
PLATFORM = group("chabutra platform चबूतरा")
COMPLEX = group("complex काम्प्लेक्स कॉम्प्लेक्स")

MOSQUITO = group("machhar machar mosquito mosquitoes dengue malaria मच्छर डेंगू मलेरिया")
FOGGING = group("fogging फॉगिंग फोगिंग")
SPRAY = group("dawai dawa spray chhidkav दवाई छिड़काव")
HANDPUMP = group("handpump हैंडपंप हेंडपम्प")
BORING = group("boring tubewell बोरिंग ट्यूबवेल")
TAX = group("tax kar टैक्स")
RECEIPT = group("raseed rasid receipt रसीद")
CERTIFICATE = group("certificate praman pramanpatra प्रमाणपत्र")
NAME = group("naam name नाम")
HOARDING = group("hoarding hoardings banner होर्डिंग")
MEAT = group("meat maans मीट मांस")
COLLAPSE = group("jarjar girne collapse जर्जर गिरने")
NOISE = group("shor awaaz noise शोर")
POLYTHENE = group("polythene polithin panni पॉलिथीन पन्नी")


@dataclass(frozen=True)
class Choice:
    code: str  # a sub-category, e.g. "N101_10"
    needs: tuple[Group, ...]  # every group must be heard

    @property
    def category(self) -> str:
        return self.code.split("_")[0]


@dataclass(frozen=True)
class Topic:
    name: str
    category: str  # used when the caller's answer fits no choice
    other: str | None  # that category's "Other" sub-category, if it has one
    words: Group  # words that show the topic, without telling which choice
    ask: dict[str, str]  # the follow-up question, by language
    choices: tuple[Choice, ...]


def c(code: str, *needs: Group) -> Choice:
    return Choice(code, needs)


TOPICS: tuple[Topic, ...] = (
    Topic(
        "dead animal",
        "N103",
        "N103_34",
        DEAD,
        {
            "hi": "कौन सा जानवर मरा है? कुत्ता, बिल्ली, बंदर, सूअर, या गाय-बैल जैसा बड़ा जानवर?",
            "en": "Which animal is dead? A dog, cat, monkey, pig, or a big animal like a cow?",
        },
        (
            c("N101_10", DEAD, DOG),
            c("N101_13", DEAD, CAT),
            c("N101_11", DEAD, MONKEY),
            c("N101_12", DEAD, PIG),
            c("N103_33", DEAD, CALF),
            c("N103_30", DEAD, COW),
            c("N103_31", DEAD, BULL),
            c("N103_32", DEAD, HORSE),
            c("N101_4", DEAD, SMALL),
            c("N103_29", DEAD, ANIMAL),
        ),
    ),
    Topic(
        "street light",
        "N148",
        "N148_233",
        LIGHT | LED | SWITCH,
        {
            "hi": "लाइट में क्या परेशानी है? लाइट बंद है, दिन में भी जलती है, तार टूटा है, या नई लाइट लगवानी है?",
            "en": "What is wrong with the light? Is it off, on all day, is a wire broken, or do you need a new light?",
        },
        (
            c("N109_74", LIGHT, NEW),
            c("N149_223", SWITCH, NEW),
            c("N149_222", SWITCH),
            c("N148_230", LIGHT, DAY),
            c("N148_231", LIGHT, CONNECTION),
            c("N148_229", LIGHT, DIRECTION),
            c("N148_227", LIGHT, WIRE),
            c("N148_228", LIGHT, PARK),
            c("N148_232", LIGHT, WHOLE),
            c("N148_225", LIGHT, OFF),
            c("N148_225", LIGHT, LED),
            c("N148_225", LED),
            c("N148_226", TUBE),
            c("N148_224", SODIUM),
        ),
    ),
    Topic(
        "garbage collection",
        "N113",
        "N113_114",
        VEHICLE | HELPER,
        {
            "hi": "कचरा गाड़ी में क्या परेशानी है? गाड़ी नहीं आती, समय पर नहीं आती, रुकती नहीं, या पैसे माँगते हैं?",
            "en": "What is wrong with the garbage vehicle? It does not come, comes late, does not stop, or they ask for money?",
        },
        (
            c("N113_108", VEHICLE, LATE),
            c("N113_109", VEHICLE, SONG),
            c("N113_110", VEHICLE, STOP),
            c("N113_112", MONEY),
            c("N113_107", VEHICLE, COME),
            c("N113_107", VEHICLE),
            c("N113_113", HELPER, GARBAGE),
            c("N113_111", HELPER),
            c("N113_104", GARBAGE, HOUSE),
            c("N113_105", GARBAGE, DEPOT),
            c("N113_106", DUSTBIN),
        ),
    ),
    Topic(
        "cleaning",
        "N101",
        "N101_18",
        CLEAN | DIRTY | group("gandagi गंदगी"),
        {
            "hi": "सफ़ाई में क्या करवाना है? कचरा उठवाना है, नाली साफ़ करनी है, गली या सड़क साफ़ करनी है, या गंदा पानी बह रहा है?",
            "en": "What cleaning is needed? Remove garbage, clean a drain, clean a street or road, or is dirty water flowing?",
        },
        (
            c("N101_8", GARBAGE, PILE),
            c("N101_17", GARBAGE, PLOT),
            c("N101_215", DUSTBIN, CLEAN),
            c("N101_3", DIRTY, WATER),
            c("N101_2", SWEEPER),
            c("N101_9", DRAIN),
            c("N101_15", ROAD, CLEAN),
            c("N101_7", STREET, CLEAN),
            c("N101_16", DEBRIS),
            c("N101_14", MATERIAL),
            c("N101_6", GRAVEL),
            c("N101_220", URINE),
            c("N101_216", LATRINE),
            c("N101_1", GARBAGE),
        ),
    ),
    Topic(
        "sewer and road",
        "N102",
        "N102_28",
        SEWER | NALA | CHAMBER | POTHOLE,
        {
            "hi": "क्या परेशानी है? सड़क में गड्ढे, सीवर लाइन ख़राब, चैंबर का ढक्कन टूटा, या नाला साफ़ करना है?",
            "en": "What is the problem? Potholes, a broken sewer line, a broken chamber lid, or a big drain to clean?",
        },
        (
            c("N116_130", SEWER, CLEAN),
            c("N102_181", CHAMBER, CLEAN),
            c("N102_24", CHAMBER, SUNK),
            c("N102_21", CHAMBER),
            c("N102_23", NALA, DEBRIS),
            c("N102_26", NALA),
            c("N102_19", POTHOLE),
            c("N102_22", ROAD, BUILD),
            c("N102_20", SEWER),
        ),
    ),
    Topic(
        "stray animals",
        "N110",
        "N110_80",
        STRAY | ANIMAL,
        {
            "hi": "कौन सा जानवर परेशान कर रहा है? कुत्ते, बंदर, सूअर, या गाय-सांड?",
            "en": "Which animal is the problem? Dogs, monkeys, pigs, or cows and bulls?",
        },
        (
            c("N110_79", DOG, BITE),
            c("N104_37", BULL),
            c("N104_36", DAIRY),
            c("N110_76", DOG),
            c("N110_77", MONKEY),
            c("N110_78", PIG),
            c("N104_35", CATTLE),
        ),
    ),
    Topic(
        "park",
        "N105",
        "N105_49",
        PARK | TREE,
        {
            "hi": "पार्क में क्या परेशानी है? सफ़ाई नहीं होती, पानी नहीं दिया जाता, पेड़ गिरा है, या झूले और जिम ख़राब हैं?",
            "en": "What is wrong in the park? Not clean, plants not watered, a fallen tree, or broken swings and gym?",
        },
        (
            c("N105_46", TREE, FELL),
            c("N105_45", TREE, TRIM),
            c("N105_43", PARK, CLEAN),
            c("N105_39", PARK, WATER),
            c("N105_41", PARK, FOOTPATH),
            c("N105_48", PARK, BUILD),
            c("N105_151", GYM),
            c("N105_42", PLAY),
            c("N105_47", FOUNTAIN),
            c("N105_46", TREE),
            c("N105_40", PARK),
        ),
    ),
    Topic(
        "public toilet",
        "N147",
        None,
        TOILET,
        {
            "hi": "शौचालय में क्या परेशानी है? सफ़ाई, पानी, बिजली, या शौचालय बंद है?",
            "en": "What is wrong with the toilet? Cleaning, water, electricity, or is it blocked?",
        },
        (
            c("N147_217", TOILET, LIGHT),
            c("N147_218", TOILET, WATER),
            c("N147_221", TOILET, BLOCK),
            c("N147_219", TOILET, CLEAN),
            c("N147_219", TOILET),
        ),
    ),
    Topic(
        "encroachment",
        "N108",
        "N108_73",
        ENCROACH | STALL,
        {
            "hi": "कैसा अतिक्रमण है? सड़क पर ठेले, दुकान का सामान बाहर, या सरकारी ज़मीन पर कब्ज़ा?",
            "en": "What kind of encroachment? Carts on the road, shop goods outside, or government land taken?",
        },
        (
            c("N108_70", STALL),
            c("N108_71", SHOP, GOODS),
            c("N108_72", SHOP, ROAD),
            c("N108_68", ENCROACH),
        ),
    ),
    Topic(
        "illegal construction",
        "N107",
        "N107_65",
        BUILDING | BASEMENT | PLATFORM,
        {
            "hi": "क्या बन रहा है? अवैध निर्माण, बेसमेंट, सड़क पर चबूतरा, या बिना अनुमति सड़क खोदी गई?",
            "en": "What is being built? An illegal building, a basement, a platform on the road, or a road dug up?",
        },
        (
            c("N107_59", BASEMENT),
            c("N107_62", PLATFORM),
            c("N107_60", ROAD, CUTTING),
            c("N107_64", COMPLEX),
            c("N107_58", BUILDING),
        ),
    ),
    Topic(
        "mosquitoes",
        "N134",
        "N134_204",
        MOSQUITO | FOGGING | SPRAY,
        {
            "hi": "फॉगिंग करवानी है या दवाई का छिड़काव?",
            "en": "Do you need fogging or medicine spraying?",
        },
        (c("N134_165", SPRAY), c("N134_166", FOGGING), c("N134_166", MOSQUITO)),
    ),
    Topic(
        "handpump and boring",
        "N136",
        "N136_205",
        HANDPUMP | BORING,
        {"hi": "हैंडपंप ख़राब है या बोरिंग?", "en": "Is it a handpump or a boring?"},
        (c("N136_175", HANDPUMP), c("N136_176", BORING)),
    ),
    Topic(
        "house tax",
        "N118",
        "N118_191",
        TAX,
        {
            "hi": "टैक्स की रसीद नहीं मिली, या टैक्स की गणना में गलती है?",
            "en": "Was the tax receipt not received, or is the tax calculation wrong?",
        },
        (c("N118_146", TAX, RECEIPT), c("N118_146", RECEIPT)),
    ),
    Topic(
        "certificate",
        "N119",
        "N119_192",
        CERTIFICATE,
        {
            "hi": "प्रमाणपत्र नहीं मिला, या उसमें नाम जुड़वाना है?",
            "en": "Was the certificate not received, or must a name be added?",
        },
        (c("N119_149", CERTIFICATE, NAME),),
    ),
    Topic(
        "other",
        "N111",
        "N111_92",
        COLLAPSE | NOISE | POLYTHENE | HOARDING | MEAT,
        {
            "hi": "कृपया थोड़ा और बताइए, क्या हुआ है?",
            "en": "Please tell me a little more: what happened?",
        },
        (
            c("N111_81", COLLAPSE),
            c("N111_90", NOISE),
            c("N111_85", POLYTHENE),
            c("N126_153", HOARDING),
            c("N138_177", MEAT),
        ),
    ),
)
BY_NAME = {t.name: t for t in TOPICS}


# "street light" is the name of the thing; its "street" does not mean the whole street.
NAMES = re.compile(r"(?<!\w)(street|स्ट्रीट)\s+(lights?|लाइट|लाईट)", re.IGNORECASE)


def heard(text: str) -> set[str]:
    text = NAMES.sub("streetlight", unicodedata.normalize("NFC", text.lower()))
    return {w.strip(".,!?।\"'()") for w in text.split()} - {""}


def _best(words: set[str], choices: tuple[Choice, ...], partly: bool) -> Choice | None:
    """More word groups heard wins; a choice heard in full wins over one heard in part."""
    best, score = None, 0
    for choice in choices:
        hits = sum(1 for g in choice.needs if words & g)
        whole = hits == len(choice.needs)
        if not whole and not (partly and hits):
            continue
        if hits * 2 + whole > score:
            best, score = choice, hits * 2 + whole
    return best


def match(text: str) -> tuple[Topic, Choice | None] | None:
    """The caller's first words: a topic, and the choice if it is already clear."""
    words = heard(text)
    found = _best(words, tuple(ch for t in TOPICS for ch in t.choices), partly=False)
    if found is not None:
        return next(t for t in TOPICS if found in t.choices), found
    return next(((t, None) for t in TOPICS if words & t.words), None)


def choose(topic: Topic, text: str) -> str | None:
    """The caller's answer to the topic's question: a sub-category, or the topic's "Other"."""
    found = _best(heard(text), topic.choices, partly=True)
    return found.code if found else topic.other
