import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import own_sum as O, second_check as C

PAGE = "The sphere is 5.5 m wide. Steel weighs 7,850 kg per cubic metre. The ball weighs 660 metric tons and hangs from the 92nd floor."


def test_right_sum_passes():
    bad, words = O.check([{"sum": "4/3 * pi * (5.5/2)**3 * 7850 / 1000", "gives": 684, "unit": "tonnes"}, {"sum": "684 - 660", "gives": 24, "unit": "tonnes"}], PAGE)
    assert bad == [] and "684 tonnes" in words


def test_wrong_result_and_unknown_number_are_refused():
    assert "not 700" in O.check([{"sum": "4/3 * pi * (5.5/2)**3 * 7850 / 1000", "gives": 700}], PAGE)[0][0]
    assert "8123 in" in O.check([{"sum": "8123 * 2", "gives": 16246}], PAGE)[0][0]


def test_nothing_but_sums_runs():
    for t in ("__import__('os')", "open('x')", "9**9**9", "(-8)**0.5", "1/0", "a+1", "[1]"):
        assert O.check([{"sum": t, "gives": 1}], PAGE)[0]


def test_empty_calc_is_refused():
    assert O.check(None, PAGE)[0] and O.check([], PAGE)[0]


FOUND = [("page", PAGE)]
def part(v, q="The ball weighs 660 metric tons"): return [{"quote": q, "compare": "x", "verdict": v}]


def test_code_checks_the_model():
    line = "The ball weighs 660 tonnes."
    assert C.decide(line, part("proved"), FOUND) == []
    assert C.decide(line, part("differs"), FOUND)
    assert C.decide(line, None, FOUND)
    assert C.decide(line, part("proved", "The ball is made of pure gold and silver"), FOUND)      # invented quote
    assert C.decide("The ball weighs 990 tonnes.", part("proved"), FOUND)                          # number not on the page
    assert C.decide(line, part("no fact"), FOUND)                                                  # a number is never "no fact"


def test_unreadable_answers_are_no_answer():
    assert C.read("no json", 1) is None and C.read('{"parts": []}', 1) is None and C.read('{"parts": [{"verdict": "yes"}]}', 1) is None
