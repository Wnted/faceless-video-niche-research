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


SB27 = mk("superbowl-2027")  # the Super Bowl comes first in the shared window (tests further down)


@pytest.mark.parametrize("day,made,kind", [(d(1, 9, 2027), SB27, None), (d(1, 10, 2027), SB27, "valentines"),
                                           (d(1, 13, 2027), SB27, "valentines"), (d(2, 14, 2027), SB27, "valentines"),
                                           (d(2, 15, 2027), SB27, None),
                                           (d(1, 13, 2027), mk("superbowl-2027", "valentines-2027"), None)])
def test_valentines_window(day, made, kind):
    assert L.season_due(day, made) == kind


def test_valentines_forced_flag():
    assert L.season_due(d(7, 1), [], "valentines") == "valentines"
    assert not L.newyear_due(d(12, 27), [], "valentines") and not L.christmas_due(d(12, 10), [], "valentines")


def test_valentines_bank_same_validator_as_newyear():
    import json, re
    bank = json.loads(L.VAL_BANK.read_text(encoding="utf-8"))
    names = [r["name"] for r in bank]
    assert len(bank) == 6 and len(set(names)) == 6 and set(L.VAL_DROP) <= set(names)
    rank = {"easy": 0, "medium": 1, "hard": 2}
    seen = set()
    for r in bank:
        qs = r["questions"]
        assert len(qs) == 10, r["name"]
        assert [rank[q["difficulty"]] for q in qs] == sorted(rank[q["difficulty"]] for q in qs), r["name"]
        for q in qs:
            assert q["answer"] in q["options"] and len(set(q["options"])) == 4 and q["source"].startswith("https://"), q["q"]
            assert q["q"] not in seen; seen.add(q["q"])
    qs = [q for r in bank for q in r["questions"]]
    norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower())
    bad = [(qs[j]["answer"], qs[i]["q"]) for j in range(len(qs)) for i in range(j)
           if len(norm(qs[j]["answer"])) >= 4 and re.search(r"\b" + re.escape(norm(qs[j]["answer"])) + r"\b", norm(qs[i]["q"]))]
    assert not bad, bad


def test_valentines_spec_and_thumbnail(tmp_path):
    sp = L.SEASON_SPECS["valentines"]
    assert sp["title"].format(n=60, y=2027) == "60 Valentine's Day Trivia Questions | Couples & Family Quiz 2027"
    assert [t.format(y=2027) for t in sp["tags"]] == ["valentines day trivia", "valentines quiz 2027", "couples quiz",
                                                      "valentines day quiz for kids", "family trivia"]
    assert "subscribe" in sp["es"]["say_out"].lower()
    p = tmp_path / "v.jpg"
    L.valentines_thumbnail(p, 60, 3, 2027)
    from PIL import Image
    assert Image.open(p).size == (1280, 720)


def test_valentines_year_never_past():
    tag = L.SEASON_SPECS["valentines"]["tag"]
    assert tag(d(1, 13, 2027)) == tag(d(2, 14, 2027)) == "valentines-2027"
    assert tag(d(12, 21)) == "valentines-2027"  # a forced December run plays for the coming Feb 14, not 2026's


def test_every_special_hook_fits_the_intro_pill():
    from PIL import Image, ImageDraw
    dr = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for k, sp, *_ in L.SEASONS:
        for h in sp["es"]["hooks"]:  # pill(..., font Black 70, padx 50) must stay inside the 1920 frame (30 px margin)
            assert dr.textlength(h.upper(), font=L.font("Black", 70)) + 2 * 50 <= L.W - 60, (k, h)


def test_heart_has_no_cleft_gap():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (400, 400)); dr = ImageDraw.Draw(im)
    L._heart(dr, 200, 200, 150, (0, 0, 255)); L._heart(dr, 200, 200, 142, (255, 255, 255))
    # the inner heart's centre column, from just below the lobes' touching point to above the tip, is all white
    assert all(im.getpixel((200, y)) == (255, 255, 255) for y in range(200 - int(142 * 0.3) + 2, 200 + int(142 * 1.1)))


# --- Super Bowl (LXI Sun Feb 14 2027): Jan 6-Feb 14, before Valentine's in SEASONS
@pytest.mark.parametrize("day,made,kind", [(d(1, 5, 2027), [], None), (d(1, 6, 2027), [], "superbowl"), (d(1, 9, 2027), [], "superbowl"),
                                           (d(1, 13, 2027), [], "superbowl"), (d(2, 14, 2027), [], "superbowl"),
                                           (d(2, 15, 2027), [], None),
                                           (d(1, 13, 2027), mk("superbowl-2027"), "valentines"),
                                           (d(1, 13, 2027), mk("valentines-2027"), "superbowl"),
                                           (d(1, 13, 2027), mk("superbowl-2027", "valentines-2027"), None)])
def test_superbowl_window_and_order(day, made, kind):
    assert L.season_due(day, made) == kind


def test_superbowl_before_valentines_in_seasons():
    kinds = [k for k, *_ in L.SEASONS]
    assert kinds.index("superbowl") < kinds.index("valentines")


def test_superbowl_then_valentines_once_per_cycle():
    made = []
    for day in [d(1, 13, 2027), d(1, 16, 2027), d(1, 20, 2027), d(2, 13, 2027), d(2, 14, 2027)]:
        k = L.season_due(day, made)
        if k: made.append({"special": L.SEASON_SPECS[k]["tag"](day)})
    assert [m["special"] for m in made] == ["superbowl-2027", "valentines-2027"]
    assert L.season_due(d(1, 13, 2028), made) == "superbowl"  # next cycle


def test_superbowl_forced_flag_and_year():
    assert L.season_due(d(7, 1), [], "superbowl") == "superbowl"
    tag = L.SEASON_SPECS["superbowl"]["tag"]
    assert tag(d(1, 13, 2027)) == tag(d(2, 14, 2027)) == tag(d(12, 21)) == "superbowl-2027"


def test_superbowl_bank_same_validator_as_valentines(monkeypatch):
    monkeypatch.setattr(L, "VAL_BANK", L.SB_BANK)
    monkeypatch.setattr(L, "VAL_DROP", L.SB_DROP)
    test_valentines_bank_same_validator_as_newyear()


def test_superbowl_spec_and_thumbnail(tmp_path):
    sp = L.SEASON_SPECS["superbowl"]
    assert sp["title"].format(n=60, y=2027) == "60 Super Bowl Trivia Questions | Football Quiz for Game Day 2027"
    assert [t.format(y=2027) for t in sp["tags"]] == ["super bowl trivia", "super bowl quiz 2027", "football trivia",
                                                      "nfl trivia questions", "game day quiz"]
    assert "Put it on the TV before kickoff" in sp["desc_top"] and "subscribe" in sp["es"]["say_out"].lower()
    p = tmp_path / "sb.jpg"
    L.superbowl_thumbnail(p, 60, 3, 2027)
    from PIL import Image
    assert Image.open(p).size == (1280, 720)


def test_superbowl_rounds_trim_drop_first():
    import json, numpy as np
    bank = json.loads(L.SB_BANK.read_text(encoding="utf-8"))
    names = [r[0] for r in L.special_rounds(np.random.default_rng(1), 4, None, bank=bank, drop=L.SB_DROP)]
    assert len(names) == 4 and not set(L.SB_DROP) & set(names)
