"""claims_lint (no invented statistics), and the quiz Shorts rules of 2026-12-23: flag rounds, titles, decoys, clues."""
import json, random, re, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import claims_lint as CL, check_quiz as CQ, flags as F, learn, make_video as MV, quiz_bank as B, quiz_formats as QF
import worksheet as WS, worksheet_long as WL

BAD = ["Only 1% Can Pass This Quiz", "only 3 % get this", "Most people stop at number 6", "90% of adults fail this", "Top 1% only",
       "Only {n}% Get This", "9 out of 10 people miss this", "Only geniuses get all 5", "Only true Disney fans get 10/10",
       "Only true Christmas experts can pass", "Are you smarter than average?", "Can You Beat the Average Score?", "Most Adults Fail This Quiz",
       "Nobody gets 10/10", "Solo los genios aciertan las 5", "Só gênios acertam as 5", "Top 5 percent quiz",
       "99% fail this", "Only 1 in 10 can pass", "1 out of 100 can do it", "Less than 5% pass", "Most of you fail", "Doctors Pass This Quiz. Can You?",
       "Average score is 6"]
GOOD = ["Can you get 10/10?", "8 or more is a great score", "Round 4 is the hardest", "10 Capitals, Easy to Hard: Your Score?",
        "Are You a True Foodie? Prove It", "How many can you get?", "How Well Do You Know the Bible Kings and Prophets?", "All 10 in 60 seconds",
        "1 in 4 flags is wrong. Which one?", "Only one flag is fake"]


@pytest.fixture(autouse=True)
def _own_state(monkeypatch, tmp_path):
    """Drawing questions records them as used: never write the repo's state files from a test."""
    import questions as Q
    monkeypatch.setattr(Q, "STATE", tmp_path / "used_questions.json")
    monkeypatch.setattr(F, "RECENT", tmp_path / "recent_flags.json")


@pytest.mark.parametrize("line", BAD)
def test_planted_bad_lines_fail(line):
    assert CL.claims(line)
    pack = {"id": "x", "name": "X", "titles": [line]}
    assert CL.lint_items(CL.pack_items([pack])) and CL.lint_items(CL.pack_items([{**pack, "titles": [], "tags": [line]}]))
    assert not CL.lint_items(CL.pack_items([{**pack, "source": "https://example.org/survey"}]))  # a source allows it
    assert not CL.lint_items(CL.pack_items([{**pack, "titles": [{"text": line, "source": "survey"}]}]))


def test_honest_lines_pass():
    assert not [l for l in GOOD if CL.claims(l)]


def test_planted_line_in_code_is_found(tmp_path):
    f = tmp_path / "hooks.py"
    f.write_text('"""Docstring: Only 1% may be mentioned here."""\nHOOKS = ["Can you get all?", "Most people miss this"]\nT = f"Only {3}% pass"\n')
    assert len(CL.lint_items(CL.code_items(f))) == 2


def test_whole_repo_passes():
    errs, known = CL.repo_errors()
    assert errs == []
    assert known == []


def test_check_quiz_has_no_errors(capsys):
    CQ.errs.clear()
    with pytest.raises(SystemExit) as e: CQ.main()
    assert e.value.code == 0, capsys.readouterr().out


def test_200_flag_videos(monkeypatch, tmp_path):
    """No white or black in "shade", no trick twice in a video, odd flag never in an outer column."""
    monkeypatch.setattr(F, "RECENT", tmp_path / "recent.json")
    real, shades = F.alter, []
    def spy(code, kind, rng):
        img, detail = real(code, kind, rng)
        if kind == "shade" and img is not None: shades.append(detail)
        return img, detail
    monkeypatch.setattr(F, "alter", spy)
    for seed in range(200):
        rng = random.Random(seed); rounds = F.make_rounds(rng, 4)
        kinds = [r["kind"] for r in rounds]
        assert len(rounds) == 4 and len(set(kinds)) == 4, (seed, kinds)
        assert [r["vis"] for r in rounds][-1] == min(r["vis"] for r in rounds), seed  # "Round 4 is the hardest"
        for cols, rows in F.GRIDS:
            pos = F.odd_pos(cols, rows, rng)
            assert 0 < pos % cols < cols - 1 and pos < cols * rows, (seed, pos, cols)
    assert shades and not [s for s in shades if s and re.search(r"\b(white|black)\b", s, re.I)]


def test_flag_colours_are_the_flags_own():
    """"The black is the wrong shade" was shown for France (navy) and "green and light blue" for Saudi Arabia (no light blue)."""
    import colorsys
    assert set(F.FLAG_COLORS) == set(F.NAMES)
    hue = {"red": (335, 16), "maroon": (330, 350), "orange": (17, 36), "yellow": (38, 62), "green": (80, 175), "blue": (195, 255), "light blue": (190, 212)}
    for code, cols in F.FLAG_COLORS.items():
        im = Image.open(F.FL / f"{code}.png").convert("RGB"); n = im.width * im.height
        flat = {rgb: k / n for k, rgb in im.getcolors(1 << 24)}
        assert not [c for c, s in flat.items() if s > 0.05 and c not in cols.values()], code  # every big area is in the list
        for name, rgb in cols.items():
            assert flat.get(rgb, 0) > 0.005, (code, name)  # a flat area of the real flag, not a blurred edge
            h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in rgb)); h *= 360
            if name == "white": assert s < 0.05 and v > 0.9, code
            elif name == "black": assert v < 0.2, code
            else:
                lo, hi = hue[name]; assert (lo <= h <= hi) if lo < hi else (h >= lo or h <= hi), (code, name, h)
    assert "black" not in F.FLAG_COLORS["fr"] and "light blue" not in F.FLAG_COLORS["fi"]


def test_reveal_line_names_only_colours_the_flag_has():
    n = 0
    for code in F.NAMES:
        for kind in ("swap", "shade", "missing"):
            for seed in range(6):
                img, detail = F.alter(code, kind, random.Random(seed))
                if img is None: continue
                n += 1; m = re.fullmatch(r"The (.+?)(?: and (.+?) are swapped| is the wrong shade| (?:part|detail) is missing)\.", detail)
                assert m and all(c in F.FLAG_COLORS[code] for c in m.groups() if c), (code, detail)
                if kind == "swap":  # the picture really shows it: the two biggest-area colours trade places
                    a, b = (F.FLAG_COLORS[code][c] for c in m.groups()); src, out = np.asarray(F.load(code, img.size)), np.asarray(img)
                    at = (src == a).all(2)
                    assert at.any() and np.abs(out[at].astype(int) - b).max(1).mean() < 25, (code, detail)
    assert n > 500


def test_fake_out_never_writes_another_rows_answer():
    qs = [{"q": str(i), "a": f"A{i}"} for i in range(10)]
    qs[4]["wrong"], qs[5]["wrong"] = "a9", "Nope"
    assert WS.fake_row(qs) == 5
    for p in WS.load_packs():
        for seed in range(30):
            q = WS.pick_questions(p, random.Random(seed)); j = WS.fake_row(q)
            if j is not None and not q[j]["a"].startswith(("REAL", "FAKE")):
                assert q[j]["wrong"].lower() not in {x["a"].lower() for x in q}, (p["id"], seed)


def test_captions_are_full_sentences():
    q = {"cat": "Movies", "thing": "baby animals"}; rng = random.Random(1)
    assert MV.ended("Round 4 is the hardest") == "Round 4 is the hardest." and MV.ended("All 4?") == "All 4?"
    for fmt in QF.FORMATS:
        for h in QF.HOOKS[fmt]:
            cap = MV.format_meta(fmt, h.format(n=4, k=4), "Science", [q] * 4, rng)[2]
            assert re.search(r"[.!?] (Comment|How|Which)", cap), cap
            if fmt in QF.ASK:  # description and caption ask what the video asks
                desc = MV.format_meta(fmt, h.format(n=4, k=4), "Science", [q] * 4, rng)[1]
                assert QF.ASK[fmt] in desc and QF.ASK[fmt] in cap and "score" not in desc + cap
    pack = WS.load_packs()[0]
    _, desc, cap, _ = WS.meta(pack, "Number 6 is the hardest", [])
    assert "hardest. Which row got you?" in cap and WS.CLOSING in desc and "score" not in desc + cap


def _words(title): return re.findall(r"[a-z0-9]+", title.lower())
SMALL = {"the", "a", "of", "you", "it", "on", "to", "is", "in", "this", "these", "10"}  # "Get 10/10"


def test_no_title_repeats_a_word():
    """"Find the odd flag! Find the odd flag" went out once."""
    titles = [MV.flag_title(h.format(n=4)) for h in MV.FLAG_HOOKS]
    q = {"cat": "Movies", "thing": "baby animals"}; rng = random.Random(1)
    for fmt in QF.FORMATS:
        for h in QF.HOOKS[fmt]:
            n = 3 if fmt == "clues" else 6
            titles.append(MV.format_meta(fmt, h.format(n=n, k=n), "Science", [q] * n, rng)[0])
    for p in WS.load_packs(): titles += p["titles"]
    for t in titles:
        w = [x for x in _words(t) if x not in SMALL]
        assert len(w) == len(set(w)), t
        assert len(t) <= 100


def test_hooks_only_name_the_last_round_as_hardest():
    """"Round 4 is the hardest" needs rounds ordered that way: hard questions come last in every format that says it."""
    for seed in range(40):
        rng = random.Random(seed)
        assert QF.emoji_questions(4, rng)[-1]["difficulty"] == "hard"
        assert QF.clues_questions(3, rng)[-1]["difficulty"] == "hard"
        assert QF.listfill_questions(6, rng)[0][-1]["difficulty"] == "hard"


def test_listfill_skips_rows_without_a_picture():
    for thing, (_, _, items) in B.LISTFILL.items():
        kept = QF.pictured(thing, items); has = [QF.listfill_visual({"thing": thing, "prompt": x[0]}, 64) is not None for x in kept]
        assert kept and (all(has) or (not any(has) and kept == items)), thing


def test_every_emoji_puzzle_has_its_own_wrong_answers():
    assert set(B.CLOSE_DECOYS) == {a for _, _, a in B.EMOJI} and CQ.decoy_errors(B.CLOSE_DECOYS, B.EMOJI, B.ALSO_FITS) == []
    also = {a: set(c) for _, _, a, _, c in QF.pack_puzzles()}
    for seed in range(200):
        qs = QF.emoji_questions(6, random.Random(seed)); answers = {q["answer"] for q in qs}
        for q in qs:
            wrong = set(q["options"]) - {q["answer"]}
            assert len(q["options"]) == 4 and len(wrong) == 3 and wrong <= set(B.CLOSE_DECOYS.get(q["answer"]) or also[q["answer"]])
            assert not wrong & answers and not wrong & set(B.ALSO_FITS.get(q["answer"], ()))  # gives no other round away, fits no better
    bank = [("country", "x", "Sri Lanka")]
    assert CQ.decoy_errors({}, bank) and CQ.decoy_errors({"Sri Lanka": ["A", "B", "B"]}, bank) and CQ.decoy_errors({"Sri Lanka": ["A", "B"]}, bank)
    assert CQ.decoy_errors({"Sri Lanka": ["A", "B", "C", "India"]}, bank, {"Sri Lanka": ["India"]})
    assert not CQ.decoy_errors({"Sri Lanka": ["A", "B", "C"]}, bank, {"Sri Lanka": ["India"]})


def test_clue_errors():
    names = json.loads((ROOT / "assets" / "flags" / "names.json").read_text(encoding="utf-8"))
    assert CQ.clue_errors(B.CLUES, names) == []
    bad = [("Japan", "easy", "It is Japan", "b", "b")]
    assert len(CQ.clue_errors(bad, names)) >= 2


def test_content_test_packs():
    """The Bible test uses only the named-theme packs, unscramble only its own; neither gets into a long-form worksheet."""
    rng = random.Random(1)
    assert {WS.choose_pack(rng, prefix="bible_")["id"] for _ in range(60)} == {"bible_women", "bible_jesus", "bible_genesis", "bible_kings"}
    assert WS.choose_pack(rng, prefix="unscramble_")["id"] == "unscramble_countries"
    recent = [{"category": n} for n in ("Women of the Bible",)]
    names = {p["name"] for p in WS.load_packs() if p.get("shorts_only")}
    for seed in range(20): assert not names & {t for t, _ in WL.pick_sheets(random.Random(seed), 10, 10)}
    pack = {"id": "unscramble_x", "name": "U", "titles": ["T"], "questions": [{"q": "NAPAK", "a": "Japan", "difficulty": "easy"}]}
    assert any("scramble" in e for e in CQ.worksheet_errors([pack]))


def test_title_underline_stays_clear_of_the_score():
    from PIL import Image
    for p in WS.load_packs():
        for t in p["titles"]:
            WS.page(t, p["questions"][:10])
            x, w = WS.underline_box(WS.page.title_w)
            assert w > 100 and x + w <= WS.SCORE_X0 - 10, t
            assert WS.TITLE_CX + WS.page.title_w / 2 <= 815, t  # left of the red counter circle


def test_worksheet_rows_never_print_another_rows_answer():
    """All 10 rows are visible at once, so "Vitamin skin makes in sunlight?" gave away "Largest organ? Skin"."""
    assert WS.gives_away({"q": "Largest organ?", "a": "Skin"}, {"q": "Vitamin skin makes?", "a": "Vitamin D"})
    for p in WS.load_packs():
        for seed in range(30):
            qs = WS.pick_questions(p, random.Random(seed))
            assert len(qs) == 10
            leaks = [(a["q"], b["q"]) for i, a in enumerate(qs) for b in qs[i + 1:] if WS.gives_away(a, b)]
            assert not leaks, (p["id"], seed, leaks)


def test_shorts_end_without_channel_pointer():
    """The same file is posted publicly on TikTok: no "Full-length quizzes on our channel"."""
    import render as R
    assert learn.choose({"end_cta": R.END_CTAS}, random.Random(3))["end_cta"] == "off"
