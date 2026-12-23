"""rows arm (worksheet only): 7 bigger rows, medium first, with titles, counters and spoken lines that say 7. And no answer twice."""
import random, re, sys
from pathlib import Path
import numpy as np, pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import worksheet as WS

PACKS = WS.load_packs()
norm = lambda s: re.sub(r"[^a-z0-9.]", "", s.lower())


def _seven(p, seed=1): return WS.pick_questions(p, random.Random(seed), 7, opener=True)


def test_seven_rows_are_one_easy_three_medium_three_hard():
    for p in PACKS:
        for seed in range(12):
            qs = _seven(p, seed)
            assert [q["difficulty"] for q in qs] == ["medium", "easy", "medium", "medium", "hard", "hard", "hard"], (p["id"], seed)


def test_no_answer_twice_on_a_sheet():
    """Sports: 5 Olympic rings and 5 points for a rugby try."""
    five = {q["q"] for q in WS.find_pack("sports")["questions"] if q["a"] == "5"}
    assert len(five) == 2
    for p in PACKS:
        for seed in range(40):
            for n, opener in ((7, True), (10, True), (10, False)):
                a = [norm(q["a"]) for q in WS.pick_questions(p, random.Random(seed), n, opener)]
                assert len(a) == n and len(set(a)) == n, (p["id"], seed, a)


def test_titles_follow_the_row_count():
    for p in PACKS:
        for t in p["titles"]:
            s = WS.for_rows(t, 7)
            assert WS.for_rows(t, 10) == t and not re.search(r"\b10\b|8\+", s), s
            assert ("7" in s) == bool(re.search(r"\b10\b", t)), (t, s)
    assert WS.for_rows("Calling All 2000s Kids: Can You Get 10/10?", 7) == "Calling All 2000s Kids: Can You Get 7/7?"
    assert WS.for_rows("10 USA Questions: 8+ Is a Great Score", 7) == "7 USA Questions: 6+ Is a Great Score"
    assert WS.for_rows("Can You Pass A 5th Grade Science Test?", 7).count("5th") == 1
    assert WS.hook_read("Can You Get 7/7?") == "Can You Get 7 out of 7?"


def test_everything_shown_or_said_counts_to_seven(monkeypatch):
    p = WS.find_pack("usa"); qs = _seven(p); title = WS.for_rows(p["titles"][1], 7)
    said = [t for _, t in WS.timeline(title, qs, "none", None)["said"]]
    assert said[0] == "Can You Get 7 out of 7 On This USA Quiz?"
    assert WS.timeline(title, qs, "none", None, ws_loop="real_test")["said"][0][1] == "Number seven is the real test."
    seen = []; real = WS.ImageDraw.ImageDraw.text
    monkeypatch.setattr(WS.ImageDraw.ImageDraw, "text", lambda s, xy, t, *a, **k: (seen.append(t), real(s, xy, t, *a, **k))[1])
    WS.page(title, qs)
    assert "/7" in seen and "7." in seen and "8." not in seen and "/10" not in seen
    title, desc, cap, _ = WS.meta(p, title, qs)
    assert "7 USA questions" in desc and "10" not in title + desc + cap
    assert set(WS.TIERS) == set(WS.GEO) == set(WS.WORDS) == {int(r) for r in WS.ROWS} and "7 Perfect" in WS.TIERS[7]


def test_seven_rows_run_about_45_seconds():
    """Silent estimate; with the voice see docs/quiz-design.md. Unscramble has longer think times."""
    for p in PACKS:
        if p["id"].startswith("unscramble_"): continue
        d = [WS.timeline(WS.for_rows(p["titles"][0], 7), _seven(p, s), "none", None)["total"] for s in range(3)]
        assert 38 < min(d) and max(d) < 49, (p["id"], d)


@pytest.mark.parametrize("pid", [p["id"] for p in PACKS])
def test_seven_row_page_is_bigger_and_nothing_overlaps(pid):
    g, d = WS.geo(7), WS.ImageDraw.Draw(WS.Image.new("L", (1, 1)))
    assert WS.row_y(7, 7) <= WS.row_y(10) and g.h > 1.4 * WS.ROW_H
    p = WS.find_pack(pid)
    for q in p["questions"]:
        pic = WS.row_img(q, 7)
        if pic is not None:
            assert pic.height <= g.h - 8 and WS.ans_maxw(q, 7) >= 250 and WS.q_maxw(q, 7) >= 300, q
        drawn = []
        class D:  # what draw_question puts where
            textlength = staticmethod(d.textlength)
            def text(self, xy, t, font, **k): drawn.append((xy, t, font.size, d.textlength(t, font=font)))
        if q.get("letters") or p.get("letters"): continue
        WS.draw_question(D(), q["q"], 0, WS.q_maxw(q, 7), g)
        assert " ".join(t for _, t, _, _ in drawn) == q["q"] and len(drawn) <= 2
        for (x, y), t, size, w in drawn:
            assert w <= WS.q_maxw(q, 7) and size >= g.q2_min and y + size * 0.55 < g.line_y - 40, (q["q"], size)
