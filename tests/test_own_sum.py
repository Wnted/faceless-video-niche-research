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


def test_checker_wants_the_sum_only_from_new_scripts():
    import check_scripts as K
    s = {"lines": [{"text": "That is about 24 tonnes more."}], "insight": {"line": 1, "math": "684 - 660 = 24"}}
    assert K.check_calc(s, False) == [] and K.check_calc(s, True)
    s["insight"]["calc"] = [{"sum": "684 - 660", "gives": 24}]
    assert K.check_calc(s, True) == []
    s["insight"]["calc"] = [{"sum": "684 - 660", "gives": 25}]
    assert "not 25" in K.check_calc(s, False)[0]          # an old script that has a sum must have a right one
    s["insight"]["calc"] = [{"sum": "684 / 2", "gives": 342}]
    assert "no result" in K.check_calc(s, True)[0]


def test_checker_percent():
    import check_scripts as K
    s = {"lines": [{"text": "That is 25 percent."}], "insight": {"line": 1, "calc": [{"sum": "1 / 4", "gives": .25}]}}
    assert K.check_calc(s, True) == []


def test_only_the_script_that_breaks_a_queue_rule_goes_back(tmp_path, monkeypatch):
    import json
    for d in ("to_check", "queue"): (tmp_path / d).mkdir()
    monkeypatch.setattr(C, "FOLDER", tmp_path); monkeypatch.setattr(C, "rules", lambda f: ["9 words"] if f.name == "2.json" else [])
    for n in ("1", "2", "3"):
        s = {"title": n, "hook": n, "lines": [], "sources": [{"checked": "search excerpt"}], "fact_check": {"pass": 1}}
        f = tmp_path / "to_check" / f"{n}.json"; f.write_text(json.dumps(s))
        why = C.finish(f, s, ["line 1: x"] if n == "3" else [], "2026-12-27")
        assert bool(why) == (n != "1")
    assert [f.name for f in (tmp_path / "queue").iterdir()] == ["1.json"]
    back = json.loads((tmp_path / "to_check" / "2.json").read_text())
    assert back["fact_check"]["pass"] == 1 and "9 words" in back["fact_check"]["refused"]["why"][0] and back["sources"][0]["checked"] == "search excerpt"
    assert [f.name for f, _ in C.waiting()] == []          # refused ones are not read again before a repair
    back["title"] = "new"; (tmp_path / "to_check" / "2.json").write_text(json.dumps(back))
    assert [f.name for f, _ in C.waiting()] == ["2.json"]
