"""Seasonal Christmas long-form (src/longform_quiz.py): date window, once per season, bank shape, off-season unchanged."""
import datetime as dt, json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import pytest
L = pytest.importorskip("longform_quiz")

UTC = dt.timezone.utc
d = lambda m, day, y=2026: dt.datetime(y, m, day, 14, tzinfo=UTC)


@pytest.mark.parametrize("day,due", [(d(11, 14), False), (d(11, 15), True), (d(11, 30), True), (d(12, 1), True), (d(12, 20), True), (d(12, 24), True),
                                     (d(12, 25), False), (d(12, 31), False), (d(1, 5), False), (d(7, 1), False)])
def test_window_nov_15_to_dec_24(day, due):
    assert L.christmas_due(day, []) is due


def test_once_per_season():
    made = [{"ep": 3, "arms": {"lq_len": "std"}}, {"ep": 4, "special": "christmas-2026", "arms": {"special": "christmas-2026"}}]
    assert not L.christmas_due(d(12, 23), made)
    assert not L.christmas_due(d(12, 23), [{"arms": {"special": "christmas-2026"}}])  # arms-only record counts too
    assert L.christmas_due(d(12, 5, 2027), made)  # next year is a new season


def test_flags_and_language():
    assert L.christmas_due(d(7, 1), [], "christmas") and not L.christmas_due(d(12, 10), [], "none")
    assert L.christmas_due(d(7, 1), [{"special": "christmas-2026"}], "christmas")
    assert not L.christmas_due(d(12, 10), [], "auto", "es")  # quiz_es keeps its normal episode


def test_bank_shape():
    bank = json.loads(L.XMAS_BANK.read_text(encoding="utf-8"))
    assert len(bank) == 10 and len({r["name"] for r in bank}) == 10
    rank = {"easy": 0, "medium": 1, "hard": 2}
    seen = set()
    for r in bank:
        qs = r["questions"]
        assert len(qs) == 10, r["name"]
        assert [rank[q["difficulty"]] for q in qs] == sorted(rank[q["difficulty"]] for q in qs), r["name"]  # easy -> hard
        for q in qs:
            assert len(q["options"]) == 4 and len(set(o.lower() for o in q["options"])) == 4, q["q"]
            assert q["options"].count(q["answer"]) == 1, q["q"]
            assert 10 <= len(q["q"]) <= 120 and all(0 < len(o) <= 32 for o in q["options"]), q["q"]
            assert q["q"].lower() not in seen, q["q"]; seen.add(q["q"].lower())
    assert len(seen) == 100


def test_rounds_pick_and_test_trim():
    full = L.christmas_rounds(random.Random(1))
    assert len(full) == 10 and sum(len(q) for _, q in full) == 100
    for _, qs in full:
        for q in qs: assert q["answer"] in q["options"]
    small = L.christmas_rounds(random.Random(1), 2, 3)
    assert [n for n, _ in small] == ["Christmas Movies", "Hard Mode: Only Experts"]
    assert [q["difficulty"] for q in small[0][1]] == ["easy", "medium", "hard"]
    six = L.christmas_rounds(random.Random(1), 6)
    assert len(six) == 6 and not {n for n, _ in six} & set(L.XMAS_DROP)


def test_title_count_never_overclaims():
    assert L.titles.clean_count(100) == "100" and L.titles.clean_count(64) == "60+"


def test_off_season_main_unchanged(monkeypatch, tmp_path):
    """Jan 5: no special is made; main goes straight to the normal path."""
    called = []
    monkeypatch.setattr(L, "make_christmas", lambda *a, **k: called.append(1))
    monkeypatch.setattr(L, "make_newyear", lambda *a, **k: called.append(2))
    class FakeDT(dt.datetime):
        @classmethod
        def now(cls, tz=None): return d(1, 5, 2027)
    monkeypatch.setattr(L.dt, "datetime", FakeDT)
    monkeypatch.setattr(sys, "argv", ["longform_quiz.py", "--out", str(tmp_path), "--rounds", "2", "--per-round", "3"])
    import learn
    monkeypatch.setattr(learn, "sp", lambda name, ch="quiz": tmp_path / f"{name}.json")
    class Stop(Exception): pass
    def stop(*a, **k): raise Stop
    monkeypatch.setattr(L.Q, "pick", stop)
    import make_video
    monkeypatch.setattr(make_video, "tts_factory", lambda *a, **k: None)
    with pytest.raises(Stop):
        L.main()
    assert not called


def test_in_season_main_makes_christmas(monkeypatch, tmp_path):
    got = []
    monkeypatch.setattr(L, "make_christmas", lambda a, seed, rng, ep, made, made_p, out, now: got.append((ep, now.day)))
    class FakeDT(dt.datetime):
        @classmethod
        def now(cls, tz=None): return d(12, 23)
    monkeypatch.setattr(L.dt, "datetime", FakeDT)
    monkeypatch.delenv("TEST", raising=False)
    monkeypatch.setattr(sys, "argv", ["longform_quiz.py", "--out", str(tmp_path)])
    import learn, make_video
    monkeypatch.setattr(learn, "sp", lambda name, ch="quiz": tmp_path / f"{name}.json")
    monkeypatch.setattr(make_video, "tts_factory", lambda *a, **k: None)
    assert L.main() is None and got == [(1, 23)]


def test_bank_never_gives_away_a_later_answer():
    """Rounds air in bank order (trimming keeps it): no question may name the answer of a question asked after it."""
    import re
    bank = json.loads(L.XMAS_BANK.read_text(encoding="utf-8"))
    qs = [q for r in bank for q in r["questions"]]
    norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower())
    bad = [(qs[j]["answer"], qs[i]["q"]) for j in range(len(qs)) for i in range(j)
           if len(norm(qs[j]["answer"])) >= 4 and re.search(r"\b" + re.escape(norm(qs[j]["answer"])) + r"\b", norm(qs[i]["q"]))]
    assert not bad, bad
