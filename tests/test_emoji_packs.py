"""The six emoji packs of 2026-12-23 (worksheet + rounds of the emoji Shorts), the picture long-form with 13 picture packs, odd-flag pairs."""
import copy, datetime as dt, json, random, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import check_quiz as C, flags as F, odd_flags as O, playlists, questions as Q, quiz_bank as B, quiz_formats as QF, worksheet as WS, worksheet_long as WL

NEW = ("emoji_food", "emoji_sports", "emoji_jobs", "emoji_books", "emoji_sayings", "emoji_animals",
       "emoji_films", "emoji_word_mash", "emoji_word_mash_2", "emoji_sayings_2", "emoji_characters", "emoji_places")
no_font = pytest.mark.skipif(QF.emoji_font() is None, reason="no colour emoji font")


@pytest.fixture(autouse=True)
def no_state(monkeypatch, tmp_path):
    monkeypatch.setattr(F, "RECENT", tmp_path / "recent.json"); monkeypatch.setattr(O, "HIST", tmp_path / "odd.json")
    monkeypatch.setattr(Q, "STATE", tmp_path / "used.json")


def test_packs_are_clean_and_the_checker_catches_bad_rows():
    packs = WS.load_packs()
    assert [p["id"] for p in packs if p.get("cat")] == list(NEW) and C.pack_choice_errors(packs) == []
    assert {playlists.quiz_short_playlist({"arms": {"format": "worksheet", "pack": pid}}) for pid in NEW} == {"Emoji Quiz"}
    def errs(change):
        p = copy.deepcopy(packs); change(next(x for x in p if x["id"] == "emoji_food")["questions"]); return " ".join(C.pack_choice_errors(p))
    assert "has this answer" in errs(lambda q: q[0].update(a="Butterfly"))
    assert "has the picture" in errs(lambda q: q[0].update(img={"emoji": "🦁👑"}))
    assert "is the answer of an emoji puzzle" in errs(lambda q: q[0].update(choices=["Apple pie", "Toast", "Soup"]))
    assert "3 different choices" in errs(lambda q: q[0].update(choices=["Toast", "Soup"]))
    assert "fake-out" in errs(lambda q: q[10].update(wrong="Toast"))
    assert "needs 10 easy" in errs(lambda q: q.pop())
    assert "fewer than 3" in " ".join(C.pack_choice_errors(packs, close={"Football": ["Basketball", "Footprint", "Footstep"]}))


def test_every_row_has_its_check():
    checks = json.loads((Path(WS.ROOT) / "data" / "emoji_packs_check.json").read_text(encoding="utf-8"))
    for pid in NEW: assert {q["a"] for q in WS.find_pack(pid)["questions"]} == set(checks[pid]), pid


def test_emoji_short_tags_name_only_its_own_rounds():
    import make_video as MV
    tags = MV.format_meta("emoji", "Can you get all 4?", "x", [{"cat": "food"}, {"cat": "book"}, {"cat": "food"}], random.Random(1))[3]
    assert [t for t in tags if t.startswith("guess")] == ["guess the book", "guess the food"]


@no_font
def test_crossed_out_wrong_answer_stays_readable():
    """"The Secret Seven / Secret Garden" next to three emojis shrank to 31% (2026-12-23)."""
    for pid in NEW:
        for q in WS.find_pack(pid)["questions"]:
            for n in (7, 10):
                right = WS.answer_img(q["a"]); k = min(1, WS.ans_maxw(q, n) / right.width)
                if q.get("wrong"): k = WS.fit_pair(WS.answer_img(q["wrong"]), right, WS.ans_maxw(q, n))[1].width / right.width
                assert k >= 0.4, (pid, q["a"], n, k)


@no_font
@pytest.mark.parametrize("n", [4, 6])
def test_half_of_an_emoji_short_is_new(n):
    new = {a: d for _, _, a, d, _ in QF.pack_puzzles()}; old = {a for _, _, a in B.EMOJI}; first = []
    for seed in range(120):
        qs = QF.emoji_questions(n, random.Random(seed))
        assert len(qs) == n and sum(q["answer"] in new for q in qs) == n // 2 == sum(q["answer"] in old for q in qs)
        hard = [q["difficulty"] == "hard" for q in qs]
        assert hard == [False] * (n - round(n / 3)) + [True] * round(n / 3)  # hard ones last, as before
        assert all("\ufe0f" not in q["emoji"] and q["say"] == f"Guess the {q['cat']}." for q in qs)
        first.append(qs[0]["difficulty"])
    assert first.count("easy") < 12  # the opener makes people think


@no_font
def test_emoji_shorts_repeat_nothing_for_30_videos():
    """The old bank alone starts over after 12 (6 rounds) to 21 (4 rounds) Shorts."""
    seen = []
    for seed in range(30): seen += [q["answer"] for q in QF.emoji_questions(4, random.Random(seed))]
    assert len(seen) == len(set(seen)) == 120


@no_font
def test_emoji_short_survives_a_broken_pack_file(monkeypatch, tmp_path):
    monkeypatch.setattr(QF, "WORKSHEET_PACKS", tmp_path / "gone.json")
    qs = QF.emoji_questions(4, random.Random(1)); assert len(qs) == 4 and all(q["answer"] in B.CLOSE_DECOYS for q in qs)


@no_font
def test_picture_long_form_keeps_the_packs_its_titles_name():
    names = {p["name"] for p in WS.load_packs() if p["id"] in WL.TITLE_PACKS}; others = set()
    for seed in range(4):
        sheets = [t for t, _ in WL.pick_picture_sheets(random.Random(seed), 8)]
        assert len(sheets) == 8 and names <= set(sheets) and sheets[0] in names and len(set(sheets)) == 8; others |= set(sheets) - names
    assert len(others) >= 6


def test_no_flag_pair_twice_in_30_days():
    """Two flag Shorts every three days for ten weeks, about three times today's share."""
    rng, last, day0 = random.Random(3), {}, dt.date(2027, 1, 1)
    for v in range(50):
        day = day0 + dt.timedelta(days=v * 3 // 2); rs = O.make_rounds(rng, today=day)
        assert len({r["code"] for r in rs}) == 4 and sum(r["kind"] == "shade" for r in rs) >= 1
        vis = [r["vis"] for r in rs]
        assert F.MIN_VIS <= min(vis) and max(vis) <= F.MAX_VIS and vis[-1] == min(vis) and vis[1:] == sorted(vis[1:], reverse=True)
        for r in rs:
            assert (day - last.get(r["key"], dt.date(2026, 1, 1))).days >= 30, r["key"]
            assert r["code"] != "sa" and (r["code"] not in ("iq", "ir") or r["kind"] in ("shade", "lookalike"))  # sacred text stays as it is
            last[r["key"]] = day
    assert set(O.history(day)) <= set(last) and len(json.loads(O.HIST.read_text())) == 200


def test_flag_pairs_repeat_the_oldest_when_all_were_shown():
    """A flag Short every day is more than the 24 the pairs last for: then the ones shown longest ago come back, never yesterday's."""
    rng, last, day0 = random.Random(1), {}, dt.date(2027, 1, 1)
    for v in range(40):
        rs = O.make_rounds(rng, today=day0 + dt.timedelta(days=v)); assert len({r["code"] for r in rs}) == 4
        for r in rs: assert v - last.get(r["key"], -99) >= 20, (v, r["key"]); last[r["key"]] = v
    assert O.key("us", "mirror") == "us:mirror" and O.key("td", "lookalike", "ro") == O.key("ro", "lookalike", "td")


def test_odd_flag_build_uses_these_rounds_and_restores_flags(monkeypatch):
    own = F.make_rounds; got = []
    monkeypatch.setattr(F, "build", lambda *a, **k: got.append(F.make_rounds(random.Random(1), 4)))
    O.build("hook"); assert all("key" in r for r in got[0]) and F.make_rounds is own
    monkeypatch.setattr(O, "make_rounds", lambda *a: 1 / 0)
    O.build("hook"); assert len(got[1]) == 4 and "key" not in got[1][0]  # fail soft: flags.py picks


def test_turned_flags_are_a_picture_of_their_own():
    from PIL import Image
    for c in O.TURN:
        im = F.load(c, (300, 200)); t = im.transpose(Image.Transpose.ROTATE_180)
        assert min(F._diff(t, im.transpose(x)) for x in (Image.Transpose.FLIP_LEFT_RIGHT, Image.Transpose.FLIP_TOP_BOTTOM)) > 0.01, c
        assert F.real_match(t, c) is None, c  # no other country's flag, no plain civil flag
        assert O.find("turn", [c], set(), random.Random(1))["other"] == O.TURN_SAY
