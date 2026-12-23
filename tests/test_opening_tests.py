"""First-seconds tests (learn.OPENING_TESTS): one at a time, paired versions, honest reading; the facts "guess" opening and the fast worksheet row."""
import json, random, sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import facts, learn, worksheet as WS
from test_facts_build import run, script  # noqa: F401 (fixture)

ROOT = Path(__file__).resolve().parents[1]


def made(**arms): return {"arms": arms}


def store(facts_made=(), quiz_made=()): return lambda ch: {"facts": list(facts_made), "quiz": list(quiz_made)}[ch]


FACTS_DONE = [made(opening=v) for v in ("std", "guess")] * 12
QUIZ_DONE = [made(test=k) for k, t in learn.TESTS.items() if not t.get("only") for _ in range(t["n"])]


def test_versions_are_dealt_in_pairs():
    got, rng = [], random.Random(5)
    for i in range(24):
        got.append(made(opening=learn.opening_arm("opening", rng, store(got))))
        c = learn.opening_counts("opening", got); assert abs(c["std"] - c["guess"]) <= 1
    assert c == {"std": 12, "guess": 12} and learn.opening_state("opening", store(got)) == "done"
    assert len({learn.opening_arm("opening", random.Random(s), store()) for s in range(20)}) == 2


@pytest.mark.parametrize("f,q,want", [([], [], "queued"), (FACTS_DONE, [], "queued"), ([], QUIZ_DONE, "queued"), (FACTS_DONE, QUIZ_DONE, "running")])
def test_second_test_waits_for_the_first_and_for_the_quiz_content_tests(f, q, want):
    assert learn.opening_state("row1", store(f, q)) == want
    assert (learn.opening_arm("row1", random.Random(1), store(f, q)) is None) == (want == "queued")


def test_never_two_at_once():
    for nf in range(0, 25, 4):
        for nq in range(0, 25, 4):
            m = store(FACTS_DONE[:nf], QUIZ_DONE + [made(row1=v) for v in ("std", "fast")] * (nq // 2))
            assert [learn.opening_state(d, m) for d in learn.OPENING_TESTS].count("running") <= 1


def test_broken_state_never_blocks_an_upload():
    assert learn.opening_arm("opening", random.Random(1), lambda ch: 1 / 0) is None


def vid(o, share, s=20): return {"arms": {"opening": o}, "eng_share": share, "avg_s": s}


def test_reading():
    assert learn.opening_read("opening", [{"arms": {}}]) is None
    few = [vid("std", .3)] * 3 + [vid("guess", .5)] * 3
    assert learn.opening_read("opening", few)["verdict"] == "waiting"
    r = lambda a, b, sa=20, sb=20: learn.opening_read("opening", [vid("std", a + i * .01, sa) for i in range(12)] + [vid("guess", b + i * .01, sb) for i in range(12)])
    assert r(.3, .45)["verdict"] == "keep guess" and r(.45, .3)["verdict"] == "keep std" and r(.3, .305)["verdict"] == "no clear difference"
    assert r(.3, .45, 30, 5)["verdict"] == "no clear difference"  # fewer swipes but less watched per view
    dud = {**vid("guess", 1.0), "dud": True}; assert learn.opening_read("opening", few + [dud])["n"]["guess"] == 3
    assert any("verdict: waiting" in l for l in learn.opening_lines("opening", few, store([made(opening="std")])))


def test_list_only_names_real_checked_hooks():
    ok = json.loads(facts.GUESS_OK.read_text(encoding="utf-8"))["hooks"]; seen = 0
    for d in ("queue", "done"):
        for f in (ROOT / "scripts/facts" / d).glob("*.json"):
            sc = json.loads(f.read_text(encoding="utf-8"))
            if facts.guess_ok(sc):
                seen += 1; h = " " + sc["hook"].lower() + " "
                assert not any(w in h for w in (" if ", " would ", "'d ", " could ", " might ", "probably", " maybe ")), sc["hook"]
    assert seen >= 20 and len(ok) >= 24
    sc = {"id": "258", "hook": ok["258"], "sources": [{"checked": "opened"}]}
    assert facts.guess_ok(sc) and not facts.guess_ok({**sc, "hook": "On Mars, the sunset might be blue."}) and not facts.guess_ok({**sc, "sources": []})


def test_std_opening_is_untouched(run):
    a = run(script(), lambda t: 3.0); b = run(script(), lambda t: 3.0, opening="std")
    assert a[1] == b[1] and [r["line"] for r in a[0]] == [r["line"] for r in b[0]]


def test_guess_asks_and_answers(run):
    said = []
    sc = script(); sc["lines"][0]["label"] = "88 DAYS"
    rows, graph, *_ = run(sc, lambda t: said.append(t) or 3.0, opening="guess", labels="on")
    assert said[0] == "The hook. Real or fake?" and said[1] == "It's real. Line one." and said[2] == "Line two."
    assert graph.count("between(t,0.000,3.250)") == 2  # card and pills leave when the answer comes
    assert "between(t,3.350,4.550)" in graph and "between(t,4.550,4.600)" in graph  # stamp, and only then the label pill
    assert sc["hook"] == "The hook." and sc["lines"][0]["text"] == "Line one."  # the script itself is not changed
    say = script(hook_say="The huk."); said.clear(); run(say, lambda t: said.append(t) or 3.0, opening="guess")
    assert said[0] == "The huk. Real or fake?"
    said.clear(); run(script(), lambda t: said.append(t) or 3.0, opening="guess", size=(1920, 1080)); assert said[0] == "The hook."


def test_fast_row1_only_moves_the_first_answer():
    pack = next(p for p in WS.load_packs() if WS._renderable(p)); rng = random.Random(3); qs = WS.pick_questions(pack, rng, 10, opener=True)
    a, b = (WS.timeline(pack["titles"][0], qs, "none", None, row1=r) for r in WS.ROW1)
    d = lambda tl: [s["dur"] for s in tl["segs"]]
    assert d(b)[0] < d(a)[0] and d(a)[1:] == d(b)[1:] and [t for _, t in a["said"]] == [t for _, t in b["said"]]
    assert b["segs"][0]["dur"] == pytest.approx(max(WS.ROW1_MIN, b["segs"][0]["cd_from"] + WS.ROW1_AFTER), abs=.01)
    q = WS.timeline(pack["titles"][0], qs, "none", None, "question_first", row1="fast")["segs"][0]["dur"]; assert q >= WS.ROW1_MIN - .01


def test_seconds_per_view_prefer_measured_minutes():
    r = learn.opening_read("opening", [{**vid("std", .3), "view_s": 9.0}, vid("guess", .5)])
    assert r["sec"] == {"std": 9.0, "guess": 10.0}


def test_report_names_uneven_arms_and_says_what_to_do():
    def lines(gap, on): return "\n".join(learn.opening_lines("opening", [{**vid(o, s + i * .01), "arms": {"opening": o, "visual_3d": "on" if o == "guess" and i < on else "off"}}
                                         for o, s in (("std", .3), ("guess", .3 + gap)) for i in range(12)], store(FACTS_DONE)))
    a = lines(.15, 6); assert "visual_3d=on (std 0, guess 6)" in a and '"opening": "guess" to FROZEN' in a
    b = lines(.005, 2); assert "uneven" not in b and '"opening": "std" to FROZEN' in b


def test_frozen_winner_stops_the_draw(monkeypatch):
    monkeypatch.setitem(learn.FROZEN, "opening", "guess")
    assert {learn.opening_arm("opening", random.Random(s), store(FACTS_DONE)) for s in range(20)} == {"guess"}
    assert not any("to do" in l for l in learn.opening_lines("opening", [vid(o, .3) for o in ("std", "guess")] * 12, store(FACTS_DONE)))
