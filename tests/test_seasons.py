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
                                           (d(2, 15, 2027), SB27, "stpatricks"),  # Valentine's closed, St. Patrick's opens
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
                                           (d(2, 15, 2027), [], "stpatricks"),  # Super Bowl closed, St. Patrick's opens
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


# --- St. Patrick's Day (Wed Mar 17 2027): Feb 15-Mar 17. Easter (Sun Mar 28 2027): 27 days before -> Easter Sunday,
# computed per year. Both after Valentine's in SEASONS, St. Patrick's before Easter (earlier event).
@pytest.mark.parametrize("year,date", [(2027, (3, 28)), (2028, (4, 16)), (2029, (4, 1)), (2026, (4, 5)), (2025, (4, 20))])
def test_easter_date(year, date):
    assert L.easter_date(year) == dt.date(year, *date)
    import channel_layout
    assert channel_layout._easter(year) == L.easter_date(year)


def test_easter_window_derived_from_date():
    assert L.easter_open(2027) == (3, 1) and L.easter_close(2027) == (3, 28)
    assert L.easter_open(2028) == (3, 20) and L.easter_close(2028) == (4, 16)
    assert L.easter_open(2029) == (3, 5) and L.easter_close(2029) == (4, 1)


@pytest.mark.parametrize("day,made,kind", [(d(2, 14, 2027), mk("superbowl-2027", "valentines-2027"), None),
                                           (d(2, 15, 2027), mk("superbowl-2027", "valentines-2027"), "stpatricks"),
                                           (d(2, 15, 2027), [], "stpatricks"),  # Valentine's window closed: no late one
                                           (d(3, 17, 2027), [], "stpatricks"),
                                           (d(3, 18, 2027), mk("stpatricks-2027"), "easter"),
                                           (d(3, 18, 2027), mk("easter-2027"), None)])  # St. Patrick's closed
def test_stpatricks_window(day, made, kind):
    assert L.season_due(day, made) == kind


@pytest.mark.parametrize("day,made,kind", [(d(2, 28, 2027), mk("stpatricks-2027"), None), (d(3, 1, 2027), mk("stpatricks-2027"), "easter"),
                                           (d(3, 28, 2027), [], "easter"), (d(3, 29, 2027), [], None),
                                           (d(3, 19, 2028), mk("stpatricks-2028"), None), (d(3, 20, 2028), mk("stpatricks-2028"), "easter"),
                                           (d(4, 16, 2028), [], "easter"), (d(4, 17, 2028), [], None),
                                           (d(3, 4, 2029), mk("stpatricks-2029"), None), (d(4, 1, 2029), [], "easter")])
def test_easter_window(day, made, kind):
    assert L.season_due(day, made) == kind


def test_mar_10_2027_stpatricks_first_then_easter():
    assert L.season_due(d(3, 10, 2027), []) == "stpatricks"
    assert L.season_due(d(3, 10, 2027), mk("stpatricks-2027")) == "easter"
    assert L.season_due(d(3, 10, 2027), mk("easter-2027")) == "stpatricks"
    assert L.season_due(d(3, 10, 2027), mk("stpatricks-2027", "easter-2027")) is None
    kinds = [k for k, *_ in L.SEASONS]
    assert kinds.index("valentines") < kinds.index("stpatricks") < kinds.index("easter")


def test_spring_specials_once_per_cycle():
    made = []
    for day in [d(2, 17, 2027), d(2, 20, 2027), d(3, 3, 2027), d(3, 6, 2027), d(3, 10, 2027), d(3, 17, 2027), d(3, 27, 2027)]:
        k = L.season_due(day, made)
        if k: made.append({"special": L.SEASON_SPECS[k]["tag"](day)})
    assert [m["special"] for m in made] == ["stpatricks-2027", "easter-2027"]
    assert L.season_due(d(2, 17, 2028), made) == "stpatricks"  # next cycle
    assert L.season_due(d(3, 22, 2028), made + [{"special": "stpatricks-2028"}]) == "easter"


def test_spring_forced_flags_and_years():
    assert L.season_due(d(7, 1), [], "stpatricks") == "stpatricks" and L.season_due(d(7, 1), [], "easter") == "easter"
    sp, ea = L.SEASON_SPECS["stpatricks"]["tag"], L.SEASON_SPECS["easter"]["tag"]
    assert sp(d(2, 15, 2027)) == sp(d(3, 17, 2027)) == sp(d(12, 21)) == "stpatricks-2027"
    assert sp(d(3, 18, 2027)) == "stpatricks-2028"
    assert ea(d(3, 1, 2027)) == ea(d(3, 28, 2027)) == ea(d(12, 21)) == "easter-2027"
    assert ea(d(3, 29, 2027)) == "easter-2028" and ea(d(4, 10, 2028)) == "easter-2028"


@pytest.mark.parametrize("kind", ["stpatricks", "easter"])
def test_spring_bank_same_validator_as_valentines(monkeypatch, kind):
    sp = L.SEASON_SPECS[kind]
    monkeypatch.setattr(L, "VAL_BANK", sp["bank"])
    monkeypatch.setattr(L, "VAL_DROP", sp["drop"])
    test_valentines_bank_same_validator_as_newyear()


@pytest.mark.parametrize("kind,title,tags,thumb", [
    ("stpatricks", "60 St. Patrick's Day Trivia Questions | Irish Quiz for the Whole Family 2027",
     ["st patricks day trivia", "st patricks day quiz 2027", "irish trivia", "st patricks day trivia for kids", "ireland quiz",
      "family trivia"], "stpatricks_thumbnail"),
    ("easter", "60 Easter Trivia Questions | Family Easter Quiz 2027",
     ["easter trivia", "easter quiz 2027", "easter trivia for kids", "easter games for family", "family trivia"], "easter_thumbnail")])
def test_spring_spec_and_thumbnail(tmp_path, kind, title, tags, thumb):
    sp = L.SEASON_SPECS[kind]
    assert sp["title"].format(n=60, y=2027) == title and len(title) <= 100
    assert [t.format(y=2027) for t in sp["tags"]] == tags
    assert "subscribe" in sp["es"]["say_out"].lower() and "Subscribe" in sp["desc_end"]
    p = tmp_path / f"{kind}.jpg"
    getattr(L, thumb)(p, 60, 3, 2027)
    from PIL import Image
    assert Image.open(p).size == (1280, 720)


@pytest.mark.parametrize("kind", ["stpatricks", "easter"])
def test_spring_rounds_trim_drop_first(kind):
    import json, numpy as np
    sp = L.SEASON_SPECS[kind]
    bank = json.loads(sp["bank"].read_text(encoding="utf-8"))
    names = [r[0] for r in L.special_rounds(np.random.default_rng(1), 4, None, bank=bank, drop=sp["drop"])]
    assert len(names) == 4 and not set(sp["drop"]) & set(names)


# --- question header: the round-name pill never touches the question / difficulty pills
@pytest.mark.parametrize("kind", [k for k, *_ in L.SEASONS])
def test_category_pill_clears_neighbours(kind):
    import json
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    sp = L.SEASON_SPECS[kind]
    for r in json.loads(sp["bank"].read_text(encoding="utf-8")):
        for dl in {q["difficulty"].upper() for q in r["questions"]}:
            ql, name = "QUESTION 60 / 60", r["name"].upper()
            size = L.Scene.category_size(d, ql, name, dl)
            half = d.textlength(name, font=L.font("Black", size)) / 2 + 36
            left = 300 + d.textlength(ql, font=L.font("Black", 50)) / 2 + 36
            right = L.W - 240 - d.textlength(dl, font=L.font("Black", 46)) / 2 - 36
            assert size >= 30 and left < L.W // 2 + 120 - half and L.W // 2 + 120 + half < right, (name, dl, size)


def test_respellings_are_spoken_not_shown(tmp_path):
    import numpy as np
    bank = [{"name": "Words", "questions": [
        {"q": "What's the craic?", "answer": "Sl\u00e1inte", "options": ["Sl\u00e1inte", "b", "c", "d"], "difficulty": "easy",
         "say": "What's the crack?", "say_answer": "slawn-cha"},
        {"q": "Plain?", "answer": "b", "options": ["a", "b", "c", "d"], "difficulty": "hard"}]}]
    rounds = L.special_rounds(np.random.default_rng(1), bank=bank)
    assert rounds[0][1][0]["q"] == "What's the craic?" and "say" not in rounds[0][1][1]
    spoken = []
    L.build(rounds, "Hook", "am_adam", tmp_path / "x.mp4", lambda t, v: spoken.append(t) or np.zeros(2400), 1, L.SP_THEME,
            timing_only=True, es=L.SP)
    assert "Question 1. What's the crack?" in spoken and "The answer is slawn-cha." in spoken
    assert "Question 2. Plain?" in spoken and "The answer is b." in spoken and not any("craic" in t for t in spoken)


@pytest.mark.parametrize("kind", ["stpatricks", "easter"])
def test_spring_banks_have_no_silent_blank_or_british_spelling(kind):
    import re
    text = L.SEASON_SPECS[kind]["bank"].read_text(encoding="utf-8")
    text = re.sub(r'"source": "[^"]*"', "", text)
    assert not re.search(r"___|colour|metres|autumn|ladybird|jewell|moult|modelled", text, re.I)
