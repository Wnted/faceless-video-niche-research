import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import say_map
from say_map import say


def test_words_keep_capitals_and_neighbours():
    assert say("Adenosine builds up. More adenosine.") == "Uh-denna-seen builds up. More uh-denna-seen."
    assert say("Leinster, Munster, Connacht and which other?") == "Lenster, Munster, Con-ut and which other?"
    assert say("the Chandrasekhar limit") == "the Chandra-shaykar limit"


def test_words_with_two_readings_change_only_in_their_phrase():
    assert say("much denser than lead, though") == "much denser than led, though"
    assert say("Scientists estimate that astronomers use the same one") == "Scientists estimait that astronomers yooze the same one"
    for t in ("The lead singer", "an estimate", "the use of ice", "where to watch it live?", "Who read it?"): assert say(t) == t


def test_years_and_decades():
    for a, b in {"In 1969, it": "In nineteen sixty nine, it", "On August 29, 1893, he": "On August 29, eighteen ninety three, he",
                 "in 1604.": "in sixteen oh four.", "until 1900?": "until nineteen hundred?", "in 2015": "in twenty fifteen",
                 "the 1970s": "the nineteen seventies", "the 1700s": "the seventeen hundreds", "the 1910s": "the nineteen tens",
                 "the 1951 Nobel Prize": "the nineteen fifty one Nobel Prize", "in 1997 and 1999": "in nineteen ninety seven and 1999"}.items():
        assert say(a) == b


def test_amounts_stay_numbers():
    for t in ("in 1500 people", "in 1,969 cases", "in 1200 degrees", "over 1500 miles", "from 1200 to 1500 meters", "in 2007",
              "the 2000s", "1969", "in 1969.5 units", "The 1500 meters"): assert say(t) == t


def test_only_english_voices_are_respelled(monkeypatch):
    import types, make_video
    got = []
    class K:
        def __init__(self, *a): pass
        def create(self, text, **k): got.append(text); return np.ones(2400, np.float32), 24000
    monkeypatch.setitem(sys.modules, "kokoro_onnx", types.SimpleNamespace(Kokoro=K))
    tts = make_video.tts_factory()
    for v in ("am_michael", "bf_emma", "ef_dora"): tts("Sagan in 1969.", v)
    assert got == ["Saygan in nineteen sixty nine."] * 2 + ["Sagan in 1969."]


def test_bank_respellings_from_the_voice_test():
    say_fields = {q.get(k) for f in ("easter", "stpatricks") for p in json.loads((ROOT / f"data/{f}_trivia.json").read_text(encoding="utf-8"))
                  for q in p["questions"] for k in ("say", "say_answer")}
    assert {"Carrantooal", "slawncha", "nineteen sixteen"} <= say_fields and any("poska-krim" in str(x) for x in say_fields)


def test_live_lead_read_and_other_words_with_two_sounds():
    for a, b in {"Small animals live on these nodules.": "Small animals liv on these nodules.", "hot enough to melt lead": "hot enough to melt led",
                 "Pipes made of lead": "Pipes made of led", "They read Homer": "They red Homer", "a cell lives about four months": "a cell livz about four months",
                 "Close this video now": "cloze this video now", "turn to desert": "turn to dezzert", "The brain uses it": "The brain yoozes it"}.items():
        assert say(a) == b
    for t in ("Watch it live on Sunday", "a live volcano", "their lives in Rome", "She got the lead role", "the lead to win", "close to the sea", "no use at all", "make use of it", "put it to use",
              "He could read it", "the desert is dry", "strong winds"): assert say(t) == t


def test_roman_numerals_are_read_as_people_say_them():
    for a, b in {"Super Bowl LVIII halftime": "Super Bowl fifty eight halftime", "World War II": "World War two", "Henry VIII": "Henry the eighth",
                 "Pope Gregory XIII": "Pope Gregory the thirteenth", "Louis XX": "Louis the twentieth", "Super Bowl XLIX?": "Super Bowl forty nine?"}.items():
        assert say(a) == b
    for t in ("Explorer, or MMX, landed", "like LX?", "Super Bowl IIII"): assert say(t) == t
    assert say("in AD 79") == "in A.D. 79" and say("At UC Berkeley") == "At U-C Berkeley"


def test_live_is_the_verb_after_that_them_and_at_the_start_and_an_adverb_on_air():
    for a, b in {"exist only because two stars live very close together.": "liv very", "The animals that live here are built for it.": "that liv here",
                 "A few thousand of them live on an island": "them liv on", "where the emperors live, and": "emperors liv,", "the twilight zone, live giant squid": "zone, liv giant",
                 "Live by your own standard": "Liv by", "Live each day": "Liv each", "bacteria that live naturally in flour": "that liv naturally",
                 "so the lead inside them works": "the led inside", "because there was lead everywhere": "was led everywhere", "turns into lead at a steady rate": "into led at"}.items():
        assert b in say(a), a
    for t in ("We are live on YouTube", "We're live on YouTube", "The stream is live on Friday", "The game was live on TV", "It aired live in Rome", "Watch them live on TV", "Live from New York",
              "Live music", "any lead over the rest", "any lead in the polls", "into lead roles", "Does she read the news?", "Should he read it?", "an ad 30 seconds long",
              "Internet use is up", "tool use", "screen use", "electricity use doubled", "tobacco use fell", "medicinal uses", "single-use bottles", "social media use"): assert say(t) == t
    assert say("the ones we use are old") == "the ones we yooze are old" and say("the tools humans use are old") == "the tools humans yooze are old"


def test_only_rulers_and_people_get_the_eighth():
    for a, b in {"Voyager II": "Voyager two", "Apollo XI landed": "Apollo eleven landed", "Titan II rocket": "Titan two rocket", "Rocky IV": "Rocky four", "Title IX": "Title nine",
                 "Kenneth Walker III": "Kenneth Walker the third", "Louis XIV": "Louis the fourteenth"}.items(): assert say(a) == b
    assert say("two XX chromosomes") == "two XX chromosomes"
    assert say("Hurricane Helene") == "Hurricane Heleen" and say("Lyon County") == "Lion County"
