"""Respellings for words the English voices (Kokoro + espeak) read wrong. Only the sound changes: on-screen text stays as written.

say(text) runs inside make_video.tts_factory for every English voice, so this is the one shared place for every channel and format.
A line's own "say" field still works and is read first.
  data/voice_respellings.tsv   whole words: word, respelling, the sound it must have (American IPA) and where that sound comes from
  PHRASES below                words that are only wrong in one sense ("melt lead") or phrase
Add a word only after comparing phonemes: python tools/voice_words.py say WORD, then respell WORD IPA. tests/test_voice_check.py
re-reads every row with both voices. src/voice_check.py warns about words nobody has checked yet.
"""
import re
from pathlib import Path

# whole words, any capitalisation: {word: respelling}
ROWS = [l.split("\t") for l in (Path(__file__).resolve().parent.parent / "data/voice_respellings.tsv").read_text(encoding="utf-8").splitlines()[1:]]
WORDS = {r[0]: r[1] for r in ROWS}
# words that are only wrong in one sense or phrase
# what follows the verb "live": "live on the bottom", "live very close together"
_LIVE_AT = (r"(?:on|in|at|under|among|for|near|nearby|through|out|by|with|to|and|naturally|commonly|deeper|longer|close|here|there|beside|fewer|the shortest|very|far|"
            r"alone|together|inside|outside|within|along|between|below|above|around|only)\b")
_SHOW_RX = re.compile(r"\b(watch\w*|show\w*|see|seen|saw|broadcast|stream\w*|air\w*|perform\w*|play\w*)\b[^.!?]*$", re.I)  # "watch two of them live on TV"
_WHO = r"\b(scientists|researchers|astronomers|experts|geologists|historians usually)"
PHRASES = [(r"\bTycho Brahe\b", "Tycho Brah-hee"), (r"\bNotre-Dame\b", "Nohtra Dahm"), (r"\ball the (?-i:Cs)\b", "all the sees"), (r"\bSagittarius A star\b", "Sagittarius A-star"),
           (r"\bpeople read (on a glowing|a paper)\b", r"people red \1"), (r"\bpeople who read (on a glowing|a paper)\b", r"people who red \1"),
           (_WHO + r" estimate\b", r"\1 estimait"), (r"\bestimates (it|they|that|the) (has|have|had)\b", r"estimaits \1 \2"),
           (r"\b(?-i:AD) (?=\d)", "A.D. "), (r"\bHurricane Helene\b", "Hurricane Heleen"), (r"\bLyon County\b", "Lion County"), (r"\bDia dos\b", "Dee-ah doss"), (r"\bUC (?=Berkeley|Davis|San|Los|Irvine)", "U-C "), (r"\bCosta Rica(n?)\b", r"Coasta Reeka\1"), (r"\bTimor-Leste\b", "Teemor Lestay"),
           # one spelling, two sounds: the verb or the noun is respelled where espeak picks the other one
           (r"\b(of them|that|who|which|stars) live (?=" + _LIVE_AT + r")", lambda m: m[0] if _SHOW_RX.search(m.string[:m.start()]) else m[1] + " liv "),
           (r"(?<![\w'])([\w']+ )live (?=" + _LIVE_AT + r")", lambda m: m[0] if m[1].lower().strip() in _SHOWN else m[1] + "liv "),
           (r"\b(born, |zone, )live\b", r"\1liv"), (r"\b(where (?:\w+ ){1,3})live(?=[,.?!;]|$)", lambda m: m[0] if _SHOW_RX.search(m[1]) or m[1].lower().split()[-1] in _SHOWN else m[1] + "liv"),
           (r"(^|[.!?:] )live (?=(?:by|each|every|as|like|well|simply|your)\b|(?:a|the) (?:\w+ )?life\b)", r"\1Liv "),
           (r"\b([\w']+ )lives (?=(?:on|in|at|under|for|near|about|a|another|fast|farther|longer|only|alone|with|by|inside)\b)",
            lambda m: m[0] if m[1].lower().strip() in _OWNERS else m[1] + "livz "),
           (r"\bas long as (the \w+) lives\b", r"as long as \1 livz"),
           (r"\b((?:melts?|melted|molten|any|made of|kind of|sort of|lifted|into|measuring|denser than|heavier than|softer than|like|word for|there (?:is|was)) \"?)lead\b(?! (?:to|over|by \d|at (?:the )?(?:half|halftime|break)|times?|changes?|singers?|vocals?|vocalists?|roles?|parts?|actors?|actress\w*|guitar\w*|in the (?:polls?|race|game|match|series|standings|table))\b)", r"\1led"),
           (r"\b(the \")lead(?=\" in)", r"\1led"), (r"\blead(?= (?:pipes?|weights?|paint|acid|poisoning|sheets?|atoms?|isotopes?|ore|inside (?:it|them|the (?:rocks?|crystals?|grains?)))\b)", "led"),
           (r"\b(\w+ )?(he|she) read\b", lambda m: m[0] if (m[1] or "").lower().strip() in _ASKS else (m[1] or "") + m[2] + " red"), (r"\bmost read (?=books?\b)", "most red "),
           (r"\bjudges read\b", "judges red"), (r"\bThey read (?=Homer\b)", "They red "), (r"\blog, and read\b", "log, and red"),
           (r"\b(to|must|and|will) wind (it|them|the clock\w*|back|down|up)\b", r"\1 wined \2"), (r"\bthen wind spread\b", "then winned spread"),
           (r"\bclose (?=(?:this|your|the) (?:video|app|book|eyes|door|tab|laptop)\b)", "cloze "),
           (r"\bwound (?=(?:it|them|the clockwork|the clock|the machine|among|around|up)\b)", "wownd "),
           (r"\b(polish) (?=(?:brass|the|it|them|metal|glass)\b)", "paallish "), (r"\bseparate (?=(?:them|it|Spain|the)\b)", "seperayt "),
           (r"\bcontent (?=(?:not|to|with)\b)", "conntennt "), (r"\b(Earth|gravity|it|that) tears (?=(?:it|them|the)\b)", r"\1 tairs "),
           (r"\b(band|river|road|path|magnetism and) winds (around|between|through|them|down)\b", r"\1 wineds \2"), (r"\brecord them\b", "rekord them"),
           (r"\b(turn(?:s|ed|ing)? (?:in)?to) desert\b", r"\1 dezzert"),
           (r"\b(?:([\w']+) )?(use|uses)\b(?:(?= (\w+)))?", lambda m: _use(m))]
_SHOWN = set("""it them this that on shown broadcast streamed playing played performed recorded sung goes went seen watched is are am was were be been being go going gone
air airs aired airing stream streams streaming watch watching see show shows appear appears appeared perform performs performing sing sang tour happen happens happened
happening released filmed taped debuted premiered we're they're you're i'm it's he's she's""".split())  # "show it live on Sunday", "we are live on YouTube"
_ASKS = set("did does do could can will would should shall may might must let make made help helped see saw hear heard watch watched".split())  # "does she read"
_OWNERS = set("""their our your his her my its whose people's other's others' own whole short long quiet patient steady daily busy most many million
billion thousand hundred human all both nine two three save saves saved saving of the past lost real ordinary everyday""".split())  # "their lives in Rome"
# "use" the noun: after one of these words ...
_USE_NOUN = set("""a an the of in into no any one another first little great practical real good common daily everyday regular personal single its their his her
my your our for water energy fuel power land drug phone many other several two three four five new main best
make makes made making full heavy wide widespread modern medical general human home public constant further military
different multiple various possible special intended original early later medicinal industrial commercial agricultural domestic household culinary recreational
internet electricity tobacco alcohol caffeine nicotine opioid cannabis medication antibiotic pesticide fertilizer screen tool computer smartphone tv media
device social gas oil coal resource data car helmet seatbelt sunscreen language such much more less rising falling increased growing repeated long prolonged
official actual only under out end active peak average total has have had with""".split())
# ... or in front of one of these, unless a pronoun or a plural in front of it makes it a verb: "the uses of ice", "energy use fell", but "the ones we use are old"
_USE_NEXT = set("of is was has had were are rose fell grew doubled tripled dropped increased decreased declined among".split())
_USE_VERB = set("i you we they he she it that who which people men women children to can could will would may might must should do did does don't didn't can't cannot".split())


def _use(m):
    before, word, after = (m[1] or "").lower(), m[2].lower(), (m[3] or "").lower()
    noun = before in _USE_NOUN or before.endswith("'s") or (after in _USE_NEXT and before not in _USE_VERB and not re.search(r"[^s]s$", before))
    if noun or m.string[max(0, m.start(2) - 1):m.start(2)] == "-" or re.search(r"\bput (?:it |them |this |that )?to $", m.string[:m.start(2)], re.I): return m[0]
    a, b = m.span(2); a, b = a - m.start(), b - m.start()
    return m[0][:a] + ("yoozes" if word == "uses" else "yooze") + m[0][b:]


_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
         "eighteen nineteen").split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
_YEAR = r"(1[1-9]\d\d|10[0-9][0-9]|20[1-9]\d)"
# a bare number is only a year after one of these words and not in front of something it could count
_YEAR_RX = re.compile(rf"\b((?:in|since|until|from|the year|early|late|Sunday|{_MONTH}(?: \d{{1,2}},)?) ){_YEAR}\b(?![,.]\d)(?!-)(?! (?:[a-z]+s|percent|feet|people|men|women|million|billion|degrees?|of|to|and a)\b)(?! ?[%°$])", re.I)
_NAMED_RX = re.compile(rf"\bthe {_YEAR}(?= [A-Z])")  # the 1951 Nobel Prize
_DECADE_RX = re.compile(r"\b(1[1-9]|20)([1-9]0|00)s\b")


def _two(n):
    return _ONES[n] if n < 20 else _TENS[n // 10 - 2] + (f" {_ONES[n % 10]}" if n % 10 else "")


def year(y):
    """1969 -> nineteen sixty nine, 1604 -> sixteen oh four, 1900 -> nineteen hundred."""
    a, b = divmod(int(y), 100)
    return _two(a) + (" hundred" if b == 0 else f" oh {_ONES[b]}" if b < 10 else f" {_two(b)}")


def _decade(m):
    a, b = int(m[1]), int(m[2])
    if (a, b) == (20, 0): return m[0]
    return _two(a) + " " + ("hundreds" if b == 0 else "tens" if b == 10 else _TENS[b // 10 - 2][:-1] + "ies")


# Super Bowl LVIII, World War II, Henry VIII: espeak reads "roman fifty eight" or spells the letters
_ROMAN_RX = re.compile(r"\b(Super Bowl|World War|Mark|Part|Chapter|Act|Volume|Type|Phase) ([IVXL]+)\b|\b([A-Z][a-z]+) ([IVX]{2,})\b")
# "the eighth" is only for rulers and popes; every other name gets the plain number: Voyager two, Apollo eleven, Rocky four
_RULERS = set("""Adrian Afonso Albert Alexander Alexios Alfonso Amenemhat Amenhotep Artaxerxes Attalus Baldwin Basil Baudouin Bayezid Benedict Boniface Carl Casimir Catherine
Celestine Charles Christian Clement Cleopatra Constantine Constantius Cyrus Darius David Edward Elizabeth Eric Erik Eugene Ferdinand Francis Franz Frederick Frederik Friedrich
George Gregory Gustav Gustavus Haakon Hadrian Harald Harold Henry Honorius Innocent Isabella Ivan James Joan John Joseph Julius Justin Justinian Karl Kenneth Khosrow Leo Leopold Louis
Magnus Malcolm Margaret Margrethe Martin Mary Maximilian Mehmed Mentuhotep Michael Mithridates Murad Mustafa Napoleon Nicholas Olaf Olav Otto Paul Pedro Pepi Peter Philip Pius
Psamtik Ptolemy Rama Ramesses Ramses Richard Robert Romanos Rudolf Selim Senusret Seti Shapur Sigismund Sixtus Stephen Suleiman Sylvester Theodosius Thutmose
Tiberius Umberto Urban Valentinian Victor Wilhelm William Xerxes""".split())
_ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}


def _roman(m):
    s, n = m[2] or m[4], 0
    if not re.fullmatch(r"(XL|L?X{0,3})(IX|IV|V?I{0,3})", s): return m[0]
    for a, b in zip(s, s[1:] + " "):
        v, w = ({"I": 1, "V": 5, "X": 10, "L": 50}.get(c, 0) for c in (a, b))
        n += -v if v < w else v
    word = _two(n)
    if m[1]: return f"{m[1]} {word}"
    first = m.string[:m.start()].split()[-1:]  # Kenneth Walker III: a given name in front makes it a person
    if not {m[3], *first} & _RULERS: return m[0] if set(s) == {"X"} else f"{m[3]} {word}"  # XX, XXX: chromosomes and sizes
    head, _, last = word.rpartition(" ")
    last = _ORD.get(last) or (last[:-1] + "ieth" if last.endswith("y") else last + "th")
    return f"{m[3]} the {head + ' ' if head else ''}{last}"


_WORDS_RX = re.compile(r"\b(" + "|".join(WORDS) + r")\b", re.I)


def _word(m):
    new = WORDS[m[0].lower()]
    return new if m[0][0].islower() else new[0].upper() + new[1:]


def say(text):
    """Text as the English voice should get it."""
    text = str(text)
    text = _ROMAN_RX.sub(_roman, text)
    for rx, new in PHRASES: text = re.sub(rx, new, text, flags=re.I)
    text = _WORDS_RX.sub(_word, text)
    text = _DECADE_RX.sub(_decade, text)
    text = _NAMED_RX.sub(lambda m: "the " + year(m[1]), text)
    return _YEAR_RX.sub(lambda m: m[1] + year(m[2]), text)
