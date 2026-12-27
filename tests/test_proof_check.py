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
