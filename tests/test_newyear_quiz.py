"""Seasonal New Year's Eve long-form (src/longform_quiz.py): Dec 25-Jan 1 window, once per season, bank shape."""
import datetime as dt, json, random, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import pytest
L = pytest.importorskip("longform_quiz")

UTC = dt.timezone.utc
d = lambda m, day, y=2026: dt.datetime(y, m, day, 14, tzinfo=UTC)


@pytest.mark.parametrize("day,due", [(d(12, 24), False), (d(12, 25), True), (d(12, 26), True), (d(12, 31), True),
                                     (d(1, 1, 2027), True), (d(1, 2, 2027), False), (d(7, 1), False)])
def test_window_dec_25_to_jan_1(day, due):
    assert L.newyear_due(day, []) is due


def test_once_per_season_spans_the_year_change():
    made = [{"ep": 5, "special": "newyear-2027", "arms": {"special": "newyear-2027"}}]
    assert L.newyear_year(d(12, 26)) == 2027 and L.newyear_year(d(1, 1, 2027)) == 2027
    assert not L.newyear_due(d(12, 30), made) and not L.newyear_due(d(1, 1, 2027), made)
    assert not L.newyear_due(d(12, 30), [{"arms": {"special": "newyear-2027"}}])
    assert L.newyear_due(d(12, 26, 2027), made)  # next season


def test_flags_and_language():
    assert L.newyear_due(d(7, 1), [], "newyear") and not L.newyear_due(d(12, 27), [], "none")
    assert not L.newyear_due(d(12, 27), [], "christmas") and not L.newyear_due(d(12, 27), [], "auto", "es")
    assert not L.christmas_due(d(12, 27), [], "newyear")  # forcing newyear never makes Christmas


def test_bank_shape():
    bank = json.loads(L.NY_BANK.read_text(encoding="utf-8"))
    names = [r["name"] for r in bank]
    assert len(bank) == 6 and len(set(names)) == 6 and set(L.NY_DROP) <= set(names)
    rank = {"easy": 0, "medium": 1, "hard": 2}
    seen = set()
    for r in bank:
        qs = r["questions"]
        assert len(qs) == 10, r["name"]
        assert [rank[q["difficulty"]] for q in qs] == sorted(rank[q["difficulty"]] for q in qs), r["name"]
        for q in qs:
            assert q["answer"] in q["options"] and len(set(q["options"])) == 4 and q["source"], q["q"]
            assert q["q"] not in seen; seen.add(q["q"])


def test_bank_never_gives_away_a_later_answer():
    bank = json.loads(L.NY_BANK.read_text(encoding="utf-8"))
    qs = [q for r in bank for q in r["questions"]]
    norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower())
    bad = [(qs[j]["answer"], qs[i]["q"]) for j in range(len(qs)) for i in range(j)
           if len(norm(qs[j]["answer"])) >= 4 and re.search(r"\b" + re.escape(norm(qs[j]["answer"])) + r"\b", norm(qs[i]["q"]))]
    assert not bad, bad


def test_rounds_trim_drops_ny_rounds_first():
    bank = json.loads(L.NY_BANK.read_text(encoding="utf-8"))
    four = L.special_rounds(random.Random(1), 4, bank=bank, drop=L.NY_DROP)
    assert len(four) == 4 and not {n for n, _ in four} & set(L.NY_DROP)
    assert len(L.christmas_rounds(random.Random(1))) == 10  # Christmas path unchanged


def test_dec_26_main_makes_newyear(monkeypatch, tmp_path):
    got = []
    monkeypatch.setattr(L, "make_christmas", lambda *a, **k: got.append("xmas"))
    monkeypatch.setattr(L, "make_newyear", lambda a, seed, rng, ep, made, made_p, out, now: got.append((ep, now.day)))
    class FakeDT(dt.datetime):
        @classmethod
        def now(cls, tz=None): return d(12, 26)
    monkeypatch.setattr(L.dt, "datetime", FakeDT)
    monkeypatch.delenv("TEST", raising=False)
    monkeypatch.setattr(sys, "argv", ["longform_quiz.py", "--out", str(tmp_path)])
    import learn, make_video
    monkeypatch.setattr(learn, "sp", lambda name, ch="quiz": tmp_path / f"{name}.json")
    monkeypatch.setattr(make_video, "tts_factory", lambda *a, **k: None)
    assert L.main() is None and got == [(1, 26)]


def test_thumbnail_renders(tmp_path):
    p = tmp_path / "t.jpg"
    L.newyear_thumbnail(p, 60, 3, 2027)
    from PIL import Image
    assert Image.open(p).size == (1280, 720)
