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
_WHO = r"\b(scientists|researchers|astronomers|experts|geologists|historians usually)"
PHRASES = [(r"\bTycho Brahe\b", "Tycho Brah-hee"), (r"\bSagittarius A star\b", "Sagittarius A-star"),
           (r"\bpeople read (on a glowing|a paper)\b", r"people red \1"), (r"\bpeople who read (on a glowing|a paper)\b", r"people who red \1"),
           (_WHO + r" estimate\b", r"\1 estimait"), (r"\bestimates (it|they|that|the) (has|have|had)\b", r"estimaits \1 \2"),
           (r"\bAD (?=\d)", "A.D. "), (r"\bDia dos\b", "Dee-ah doss"), (r"\bUC (?=Berkeley|Davis|San|Los|Irvine)", "U-C "), (r"\bCosta Rica(n?)\b", r"Coasta Reeka\1"), (r"\bTimor-Leste\b", "Teemor Lestay"),
           # one spelling, two sounds: the verb or the noun is respelled where espeak picks the other one
           (r"\b(\w+ )live (?=(?:on|in|at|under|among|for|near|nearby|through|out|by|with|to|and|naturally|commonly|deeper|longer|close|here|there|beside|fewer|the shortest)\b)",
            lambda m: m[0] if m[1].lower().strip() in _SHOWN else m[1] + "liv "),
           (r"\b(born, )live\b", r"\1liv"),
           (r"\b([\w']+ )lives (?=(?:on|in|at|under|for|near|about|a|another|fast|farther|longer|only|alone|with|by|inside)\b)",
            lambda m: m[0] if m[1].lower().strip() in _OWNERS else m[1] + "livz "),
           (r"\bas long as (the \w+) lives\b", r"as long as \1 livz"),
           (r"\b((?:melts?|melted|molten|any|made of|kind of|sort of|lifted|into|measuring|denser than|heavier than|softer than|like|word for) \"?)lead\b(?! (?:to|singer|role|actor|guitar\w*)\b)", r"\1led"),
           (r"\b(the \")lead(?=\" in)", r"\1led"), (r"\blead(?= (?:pipes?|weights?|paint|acid|poisoning|sheets?)\b)", "led"),
           (r"(?<!did )(?<!could )(?<!can )(?<!will )(?<!would )\b(he|she) read\b", r"\1 red"), (r"\bmost read (?=books?\b)", "most red "),
           (r"\bjudges read\b", "judges red"), (r"\bThey read (?=Homer\b)", "They red "), (r"\blog, and read\b", "log, and red"),
           (r"\b(to|must|and|will) wind (it|them|the clock\w*|back|down|up)\b", r"\1 wined \2"), (r"\bthen wind spread\b", "then winned spread"),
           (r"\bclose (?=(?:this|your|the) (?:video|app|book|eyes|door|tab|laptop)\b)", "cloze "),
           (r"\bwound (?=(?:it|them|the clockwork|the clock|the machine|among|around|up)\b)", "wownd "),
           (r"\b(polish) (?=(?:brass|the|it|them|metal|glass)\b)", "paallish "), (r"\bseparate (?=(?:them|it|Spain|the)\b)", "seperayt "),
           (r"\bcontent (?=(?:not|to|with)\b)", "conntennt "), (r"\b(Earth|gravity|it|that) tears (?=(?:it|them|the)\b)", r"\1 tairs "),
           (r"\b(band|river|road|path|magnetism and) winds (around|between|through|them|down)\b", r"\1 wineds \2"), (r"\brecord them\b", "rekord them"),
           (r"\b(turn(?:s|ed|ing)? (?:in)?to) desert\b", r"\1 dezzert"),
           (r"\b([\w']+ )?(use|uses)\b", lambda m: m[0] if (m[1] or "").lower().strip() in _USE_NOUN or (m[1] or "").strip().endswith("'s")
            or re.search(r"\bput (?:it |them |this |that )?to $", m.string[:m.start(2)], re.I) else (m[1] or "") + ("yoozes" if m[2].lower() == "uses" else "yooze"))]
_SHOWN = set("it them this that on shown broadcast streamed playing played performed recorded sung goes went seen watched".split())  # "show it live on Sunday"
_OWNERS = set("""their our your his her my its whose people's other's others' own whole short long quiet patient steady daily busy most many million
billion thousand hundred human all both nine two three save saves saved saving of the past lost real ordinary everyday""".split())  # "their lives in Rome"
_USE_NOUN = set("""a an the of in into no any one another first little great practical real good common daily everyday regular personal single its their his her
my your our for water energy fuel power land drug phone many other several two three four five new main best
make makes made making full heavy wide widespread modern medical general human home public constant further military""".split())  # "the use of ice"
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
_ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}


def _roman(m):
    s, n = m[2] or m[4], 0
    if not re.fullmatch(r"(XL|L?X{0,3})(IX|IV|V?I{0,3})", s): return m[0]
    for a, b in zip(s, s[1:] + " "):
        v, w = ({"I": 1, "V": 5, "X": 10, "L": 50}.get(c, 0) for c in (a, b))
        n += -v if v < w else v
    word = _two(n)
    if m[1]: return f"{m[1]} {word}"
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
