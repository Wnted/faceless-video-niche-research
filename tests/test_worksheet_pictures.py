"""Picture rows on the worksheet (img: emoji / flag / fake flag) and the pack checker for them."""
import json, random, sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import worksheet as WS
import check_quiz as C
import quiz_formats as QF

NAMES = json.loads((Path(WS.ROOT) / "assets" / "flags" / "names.json").read_text())
PICTURE_PACKS = ("flags_by_sight", "real_or_fake_flags", "emoji_movies")


def _qs(pid, seed=1):
    pk = WS.find_pack(pid)
    return pk["titles"][0], WS.pick_questions(pk, random.Random(seed))


@pytest.mark.parametrize("pid", PICTURE_PACKS)
def test_picture_pages_render(pid):
    if pid == "emoji_movies" and QF.emoji_font() is None: pytest.skip("no colour emoji font")
    title, qs = _qs(pid)
    assert len(qs) == WS.N_Q and all(q.get("img") for q in qs)
    for loop in ("off", "real_test"):
        im = WS.page(title, qs, loop=loop)
        assert im.size == (WS.W, WS.H)
    for j, q in enumerate(qs):  # picture inside its row, right of the answer space, left of the ring
        pic = WS.row_img(q)
        assert pic.height <= WS.ROW_H - 8 and WS.img_x(pic) > WS.ANS_X + 300 and WS.IMG_RIGHT < WS.TICK_X - 62
        assert WS.ans_maxw(q) >= 300 and WS.q_maxw(q) >= 300
    st, x, y = WS.stamp_place(qs[-1], WS.N_Q - 1)  # picture row 10 stamp: on the answer line, inside the row
    assert x + st.width / 2 < WS.img_x(WS.row_img(qs[-1])) and y + st.height / 2 <= WS.row_y(WS.N_Q - 1) + WS.ROW_H + 6


def test_emoji_row_is_colour():
    if QF.emoji_font() is None: pytest.skip("no colour emoji font")
    a = np.asarray(WS.row_img({"img": {"emoji": "🦁👑"}}).convert("RGB")).astype(int)
    assert (a.max(2) - a.min(2)).max() > 100  # saturated pixels, not grey tofu boxes


def test_fake_flags_differ_and_are_deterministic():
    import flags as F
    for code, kind in (("it", "mirror"), ("ua", "vflip"), ("ca", "swap")):
        real, _ = WS.flag_img(code)
        fake, why = WS.flag_img(code, kind)
        assert fake.size == real.size and why
        assert F._diff(real, fake) > 0.05
        WS.R._img_cache.pop(("ws_flag", code, kind), None)  # same fake again from scratch (seed-independent)
        assert np.array_equal(np.asarray(WS.flag_img(code, kind)[0]), np.asarray(fake))
        assert WS.fake_check(code, kind) is None
    assert "Ivory Coast" in NAMES.values() and WS.fake_check("ie", "mirror")  # mirrored Ireland IS Ivory Coast
    assert WS.fake_check("jp", "mirror")  # invisible change


def test_real_fake_spoken_reveal():
    assert WS.say_answer({"a": "REAL - Chad", "img": {"flag": "td"}}) == "Real! That is the Chad flag."
    assert WS.say_answer({"a": "FAKE - Italy", "img": {"flag": "it", "fake": "mirror"}}).startswith("Fake!")
    assert WS.say_answer({"a": "Japan", "img": {"flag": "jp"}}) is None


def test_fake_out_row_works_on_picture_rows():
    title, qs = _qs("real_or_fake_flags")
    tl = WS.timeline(title, qs, "none", None)
    fj = tl["fj"]
    assert fj is not None and qs[fj].get("img") and qs[fj]["wrong"] in ("REAL", "FAKE")
    rev = next(s for s in tl["segs"] if s["kind"] == "reveal" and s["i"] == fj)
    assert [s["what"] for s in rev["strokes"]] == ["wrong", "strike", "right"]


def test_checker_accepts_packs_and_rejects_bad_img_rows():
    packs = WS.load_packs()
    assert C.worksheet_errors(packs) == []
    def errs(q):
        p = {"id": "t", "name": "T", "titles": ["T"], "questions": [q] + [
            {"q": f"Q{i}?", "a": "A", "difficulty": "easy"} for i in range(9)]}
        return C.worksheet_errors([p])
    assert any("not in assets/flags" in e for e in errs({"q": "Which?", "a": "Atlantis", "difficulty": "easy", "img": {"flag": "zz"}}))
    assert any("emoji is empty" in e for e in errs({"q": "Movie?", "a": "Up", "difficulty": "easy", "img": {"emoji": " "}}))
    assert any("is 'Japan'" in e for e in errs({"q": "Which?", "a": "China", "difficulty": "easy", "img": {"flag": "jp"}}))
    assert any("should be" in e for e in errs({"q": "Real?", "a": "REAL - Italy", "difficulty": "easy", "img": {"flag": "it", "fake": "mirror"}}))
    assert any("bad fake" in e for e in errs({"q": "Real?", "a": "FAKE - Ireland", "difficulty": "easy", "img": {"flag": "ie", "fake": "mirror"}}))
    assert errs({"q": "Real?", "a": "FAKE - Italy", "difficulty": "easy", "img": {"flag": "it", "fake": "mirror"}}) == []


def test_new_packs_shape():
    for pid in PICTURE_PACKS:
        pk = WS.find_pack(pid)
        assert WS.PACK_PRIOR[pid] == 0.6 and WS.is_picture_pack(pk)
        assert [q["difficulty"] for q in WS.pick_questions(pk, random.Random(3))] == ["easy"] * 3 + ["medium"] * 4 + ["hard"] * 3
        assert all(q.get("wrong") for q in pk["questions"] if q["difficulty"] == "medium")
    rof = WS.find_pack("real_or_fake_flags")["questions"]
    assert sum(1 for q in rof if q["img"].get("fake")) == 5 and sum(1 for q in rof if not q["img"].get("fake")) == 5
