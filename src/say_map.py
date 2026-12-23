"""Respellings for words the English voices (Kokoro + espeak) read wrong. Only the sound changes: on-screen text stays as written.

say(text) runs inside make_video.tts_factory for every English voice. Keep the list small: a word goes in only when its
phonemes were checked before and after (voice test 2026-12-23). A line's own "say" field still works and is read first.
"""
import re

# whole words, any capitalisation
WORDS = {
    "adenosine": "uh-denna-seen", "aldebaran": "Al-debberan", "chandrasekhar": "Chandra-shaykar", "ophiuchus": "Offy-yookus",
    "friedrich": "Friedrick", "johannes": "Joe-hanniss", "jocelyn": "Josslin", "sagan": "Saygan", "supernovae": "supernovee",
    "mizar": "Myzar", "arcturus": "Ark-toorus", "ekirch": "Eekirch", "drowsy": "drowzy", "carrauntoohil": "Carrantooal",
    "leinster": "Lenster", "connacht": "con-ut", "narcissus": "nar-sissus"}
# words that are only wrong in one sense or phrase
_WHO = r"\b(scientists|researchers|astronomers|experts|geologists)"
PHRASES = [(r"\bTycho Brahe\b", "Tycho Brah-hee"), (r"\bSagittarius A star\b", "Sagittarius A-star"),
           (r"\b(denser|heavier|softer) than lead\b", r"\1 than led"), (r"\bstars live\b(?! on| at)", "stars liv"), (r"\bpeople who read (on a glowing|a paper)\b", r"people who red \1"),
           (_WHO + r" estimate\b", r"\1 estimait"), (_WHO + r" use\b", r"\1 yooze")]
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


_WORDS_RX = re.compile(r"\b(" + "|".join(WORDS) + r")\b", re.I)


def _word(m):
    new = WORDS[m[0].lower()]
    return new if m[0][0].islower() else new[0].upper() + new[1:]


def say(text):
    """Text as the English voice should get it."""
    text = str(text)
    for rx, new in PHRASES: text = re.sub(rx, new, text, flags=re.I)
    text = _WORDS_RX.sub(_word, text)
    text = _DECADE_RX.sub(_decade, text)
    text = _NAMED_RX.sub(lambda m: "the " + year(m[1]), text)
    return _YEAR_RX.sub(lambda m: m[1] + year(m[2]), text)
