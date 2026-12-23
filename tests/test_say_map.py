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
    for t in ("Pipes made of lead", "an estimate", "the use of ice", "where do bears live", "Who read it?"): assert say(t) == t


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
