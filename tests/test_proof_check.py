import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import proof_check as K

PAGE = [("NASA", "The Sun is a star. This radiation bounces around the radiative zone, taking about 170,000 years to get from the core to the top. It is hot.")]
Q = "taking about 170,000 years to get from the core to the top"


def test_proof_must_stand_on_the_page_word_for_word():
    assert K.cheap("It takes about 170,000 years.", [Q], PAGE)[0] == []
    assert "word for word" in K.cheap("It takes 170,000 years.", [Q.replace("170", "190")], PAGE)[0][0]
    assert "word for word" in K.cheap("It is hot.", ["It is hot"], PAGE)[0][0]      # too short to prove anything
    assert K.cheap("It takes years.", [], PAGE)[0]


def test_number_must_be_in_the_proof():
    assert "9 million" in K.cheap("It takes 9 million years.", [Q], PAGE)[0][0]


def test_surroundings_come_along():
    n, w = K.locate(Q, PAGE); assert n == "NASA" and w.startswith("The Sun is a star") and "It is hot" in w


def test_code_checks_the_model():
    v = lambda x: [{"compare": "c", "verdict": x}]
    assert K.decide("It takes years.", v("same"), [Q]) == []
    assert K.decide("It takes years.", v("differs"), [Q]) and K.decide("It takes years.", None, [Q])
    assert K.decide("Imagine 40 cars.", v("no fact"), [Q])                              # a number is never "no fact"
    assert K.decide("That is 11 billion times.", v("same"), [], "", True, "1 / 2 = 0.5")      # our own line: the number needs the sum
    assert K.decide("That is 11 billion times.", v("same"), [], "", True, "89 / 8 = 11200000000 times") == []


def test_format_of_the_proof_field():
    s = {"lines": [{"text": "a"}, {"text": "b"}], "insight": {"line": 2}, "proof": {"0": [Q], "1": [Q]}}
    assert K.format_faults(s) == []                                                       # line 2 is our own sum
    assert K.format_faults({**s, "proof": {"0": [Q]}}) == ["no proof sentence for line 1"]
    assert "at least" in K.format_faults({**s, "proof": {"0": ["too short"], "1": [Q]}})[0]
    assert "no such line" in K.format_faults({**s, "proof": {"0": [Q], "1": [Q], "7": [Q]}})[0]
    assert "missing proof" in K.format_faults({k: v for k, v in s.items() if k != "proof"})[0]


def test_proof_is_looked_up_on_the_pages_of_that_line(monkeypatch):
    import fact_pages as P
    pages = {"u1": PAGE[0][1], "u2": "Another page about something else entirely."}
    def text(u):
        if u not in pages: raise P.PageError("HTTP 404")
        return pages[u]
    monkeypatch.setattr(P, "text", text)
    s = {"title": "t", "hook": "It takes 170,000 years.", "lines": [{"text": "It takes 170,000 years."}], "insight": {}, "proof": {"0": [Q], "1": [Q]},
         "sources": [{"name": "a", "url": "u1", "lines": [0]}, {"name": "b", "url": "u2", "lines": [1]}]}
    got = K.by_code(s); assert got[0][0] == [] and "word for word" in got[1][0][0]
    s["sources"][1]["url"] = "u3"; assert "does not open" in K.by_code(s)[1][0][0]
