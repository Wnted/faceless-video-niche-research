"""Seasonal long-form windows (src/longform_quiz.py SEASONS / season_due): priority, once per cycle, flags."""
import datetime as dt, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import pytest
L = pytest.importorskip("longform_quiz")

UTC = dt.timezone.utc
d = lambda m, day, y=2026: dt.datetime(y, m, day, 14, tzinfo=UTC)
mk = lambda *tags: [{"ep": i + 1, "special": t, "arms": {"special": t}} for i, t in enumerate(tags)]
XM = mk("christmas-2026")


def test_dec_23_after_christmas_is_newyear():
    assert L.season_due(d(12, 23), XM) == "newyear"
    assert L.newyear_due(d(12, 23), XM) and not L.christmas_due(d(12, 23), XM)


def test_dec_23_christmas_first_while_not_made():
    assert L.season_due(d(12, 23), []) == "christmas"
    assert L.christmas_due(d(12, 23), []) and not L.newyear_due(d(12, 23), [])


def test_dec_20_after_christmas_nothing():
    assert L.season_due(d(12, 20), XM) is None


def test_dec_21_opens_newyear():
    assert L.season_due(d(12, 21), XM) == "newyear"


def test_dec_26_newyear_made_nothing():
    assert L.season_due(d(12, 26), mk("christmas-2026", "newyear-2027")) is None
    assert L.season_due(d(12, 26), mk("newyear-2027")) is None  # Christmas window closed: no late Christmas


def test_jan_1_and_jan_2():
    assert L.season_due(d(1, 1, 2027), XM) == "newyear"
    assert L.season_due(d(1, 1, 2027), mk("newyear-2027")) is None
    assert L.season_due(d(1, 2, 2027), []) is None


def test_each_tag_fires_once_per_cycle():
    made = []
    for day in [d(11, 20), d(12, 2), d(12, 23), d(12, 26), d(1, 1, 2027)]:
        k = L.season_due(day, made)
        if k: made.append({"special": L.SEASON_SPECS[k]["tag"](day)})
    assert [m["special"] for m in made] == ["christmas-2026", "newyear-2027"]
    assert L.season_due(d(11, 20, 2027), made) == "christmas"  # next cycle


def test_other_language_never():
    for day in [d(12, 1), d(12, 23), d(12, 27)]:
        assert L.season_due(day, [], lang="es") is None


def test_forced_flags():
    assert L.season_due(d(7, 1), [], "christmas") == "christmas"
    assert L.season_due(d(7, 1), [], "newyear") == "newyear"
    assert L.season_due(d(12, 10), [], "none") is None
    assert L.season_due(d(12, 23), XM, "christmas") == "christmas"  # forced ignores made
    assert not L.christmas_due(d(12, 10), [], "newyear") and not L.newyear_due(d(12, 27), [], "christmas")


def test_every_season_has_spec_and_maker():
    for k, sp, tag_fn, start, end in L.SEASONS:
        assert sp["kind"] == k and k in L.SEASON_MAKERS and tag_fn(d(12, 1)).startswith(k + "-")


def test_dec_23_main_makes_newyear_after_christmas(monkeypatch, tmp_path):
    import json
    got = []
    monkeypatch.setattr(L, "make_christmas", lambda *a, **k: got.append("xmas"))
    monkeypatch.setattr(L, "make_newyear", lambda a, seed, rng, ep, made, made_p, out, now: got.append(("ny", ep, now.day)))
    class FakeDT(dt.datetime):
        @classmethod
        def now(cls, tz=None): return d(12, 23)
    monkeypatch.setattr(L.dt, "datetime", FakeDT)
    monkeypatch.delenv("TEST", raising=False)
    monkeypatch.setattr(sys, "argv", ["longform_quiz.py", "--out", str(tmp_path)])
    import learn, make_video
    (tmp_path / "made.json").write_text(json.dumps(XM))
    monkeypatch.setattr(learn, "sp", lambda name, ch="quiz": tmp_path / f"{name}.json")
    monkeypatch.setattr(make_video, "tts_factory", lambda *a, **k: None)
    assert L.main() is None and got == [("ny", 2, 23)]
