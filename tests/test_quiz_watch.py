"""Fixes from watching the quiz Shorts on 2026-12-23: giveaway rounds, answer slots, clue openers, headline break, closing question."""
import json, random, sys
from pathlib import Path
import numpy as np, pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import flags as F, questions as Q, quiz_bank as B, quiz_formats as QF, render as R, worksheet as WS


@pytest.fixture(autouse=True)
def no_state(monkeypatch, tmp_path):
    monkeypatch.setattr(F, "RECENT", tmp_path / "recent.json"); monkeypatch.setattr(Q, "STATE", tmp_path / "used.json")


@pytest.mark.parametrize("n,videos", [(4, 60), (6, 25)])
def test_no_giveaway_flag_round(n, videos):
    for seed in range(videos):
        d = [r["vis"] for r in F.make_rounds(random.Random(seed), n)]
        assert len(d) == n and d[-1] == min(d) and d[1:] == sorted(d[1:], reverse=True) and d[0] <= d[1], seed
        assert F.MIN_VIS <= min(d) and max(d) <= F.MAX_VIS  # also the opener: round 1 is a real search
    assert [round(F.round_cd(i, n), 1) for i in range(1, n + 1)][-1] == 3.8 and F.round_cd(2, n) == 2.5


def test_sacred_text_is_never_altered():
    """Saudi Arabia upside down was the last round of 13% of flag Shorts, Iraq with "Allahu akbar" erased came up in 17%."""
    for k in F.KINDS:
        assert F.alter("sa", k, random.Random(1)) == (None, None), k
        for c in ("iq", "ir"): assert (F.alter(c, k, random.Random(1))[0] is None) == (k != "shade"), (c, k)
    assert WS.fake_check("sa", "vflip") and not [q for p in WS.load_packs() for q in p["questions"]
        if (q.get("img") or {}).get("fake") and WS.fake_check(q["img"]["flag"], q["img"]["fake"])]
    seen = [(r["code"], r["kind"]) for seed in range(300) for r in F.make_rounds(random.Random(seed))]
    assert len(seen) == 1200 and not [x for x in seen if x[0] == "sa" or x[0] in ("iq", "ir") and x[1] != "shade"]
    assert not {("gb", "mirror"), ("gb", "vflip")} & set(seen)  # only thin diagonals move: too hard for 2.5 s


@pytest.mark.parametrize("chained", [True, False])
def test_six_rounds_never_run_out_of_flags(chained):
    """Five tricks have flags, so round 6 repeats one. It raised in 26 of 1000 videos."""
    for seed in range(300):
        if not chained: F.RECENT.unlink(missing_ok=True)
        rs = F.make_rounds(random.Random(seed), 6)
        assert len({r["code"] for r in rs}) == 6 and len({r["kind"] for r in rs}) >= 4, seed


def test_visibility_catches_what_changed_pixels_missed():
    """Few changed pixels, seen at once: a missing emblem or tree, a whole tile in brown. Many changed pixels, still a search: the US mirrored."""
    def vis(code, odd): return F.visibility(F.load(code, odd.size), odd)
    def shade(code, rgb):  # the biggest colour of the flag -> rgb
        a = np.asarray(F.load(code, (300, 200))).copy(); a[(np.abs(a.astype(int) - F.FLAG_COLORS[code]["red"]).sum(2) < 60)] = rgb
        return Image.fromarray(a)
    gone = {c: F.load(o, (300, 200)) for c, o in (("mx", "it"), ("ec", "co"), ("md", "ro"))}
    gone["lb"] = F.alter("lb", "missing", random.Random(0))[0]; gone["cn"] = shade("cn", (180, 60, 20))
    for c, im in gone.items(): assert vis(c, im) > F.MAX_VIS + 10 and F._diff(F.load(c, im.size), im) < 0.25, c
    us = F.alter("us", "mirror", random.Random(0))[0]
    assert F.MIN_VIS < vis("us", us) <= F.MAX_VIS and F._diff(F.load("us", us.size), us) > 0.15
    assert vis("us", F.load("us", us.size)) == 0


def test_answer_slots():
    for seed in range(2000):
        n = 4 + seed % 3; s = QF.answer_slots(n, random.Random(seed))
        assert len(s) == n and all(a != b for a, b in zip(s, s[1:])) and max(map(s.count, s)) <= 2


@pytest.mark.parametrize("fn", [QF.emoji_questions, QF.fakeflag_questions])
def test_answers_never_sit_in_the_same_tile(fn):
    for seed in range(25):
        qs = fn(4, random.Random(seed)); s = [q["options"].index(q["answer"]) for q in qs]
        assert len(qs) == 4 and all(a != b for a, b in zip(s, s[1:])) and max(map(s.count, s)) <= 2, (seed, s)
        assert all(len(set(q["options"])) == 4 for q in qs)


def test_clues_open_on_a_country_that_makes_you_think():
    assert set(B.CLUE_OPENERS) <= {c[0] for c in B.CLUES}
    for seed in range(200):
        qs = QF.clues_questions(3, random.Random(seed))
        assert qs[0]["answer"] in B.CLUE_OPENERS and qs[0]["clues"][0] != "It has no land borders"
        assert qs[1]["difficulty"] != "hard" and qs[2]["difficulty"] == "hard" and len({q["answer"] for q in qs}) == 3


def test_headline_breaks_in_the_middle():
    im = R.Scene("ocean", np.random.default_rng(1)).strip_text("Can you find all 4?")
    a = np.asarray(im.getchannel("A")); h = im.height // 2
    top, bottom = (int(np.ptp(np.flatnonzero(x.max(0)))) for x in (a[:h - 8], a[h + 8:]))
    assert min(top, bottom) / max(top, bottom) > 0.5  # was "CAN YOU FIND ALL / 4?"


def _strips(monkeypatch, ask, lang="en"):
    """Every headline build() draws, and what is spoken, without encoding a video."""
    seen, said = [], []
    monkeypatch.setattr(R.Scene, "strip_text", lambda s, t: seen.append(t) or R.text_img(t, "Black", 60))
    class Pipe:
        stdin = type("I", (), {"write": lambda s, b: None, "close": lambda s: None})(); returncode = 0
        def wait(s): return 0
    monkeypatch.setattr(R, "master_audio", lambda *a: None); monkeypatch.setattr(R.subprocess, "Popen", lambda *a, **k: Pipe())
    monkeypatch.setattr(R, "FPS", 5)
    qs = [{"q": "Which?", "answer": x, "options": list("abcd"), "difficulty": "easy"} for x in "abcd"]
    def tts(text, voice): said.append(text); return np.zeros(int(0.8 * R.SR), np.float32)
    dur = R.build(qs, "X", "Hook", "v", "x.mp4", tts, 1, lang=lang, closing=ask, ask=ask)
    return set(seen), said, dur


def test_closing_question_replaces_the_score_lines(monkeypatch):
    seen, said, dur = _strips(monkeypatch, "Which one got you?")
    assert seen == {"Hook", "Which one got you?"} and said[-1].endswith("Which one got you?")
    for lang in ("en", "es"):  # without ask: as before
        old, said, dur0 = _strips(monkeypatch, None, lang); ui = R.UI[lang]
        assert old == {"Hook", ui["mid"], ui["comment"]} and said[-1].endswith(ui["closing"]) and dur0 >= dur
    assert set(QF.ASK) == {"emoji", "fakeflag", "listfill", "clues"} and all(len(a) < 26 for a in QF.ASK.values())


def test_worksheet_short_opens_on_a_medium_row():
    for p in WS.load_packs():
        d = [q["difficulty"] for q in WS.pick_questions(p, random.Random(2), opener=True)]
        assert d[0] == "medium" and d[1:3] == ["easy"] * 2 and d[1:] == sorted(d[1:], key=["easy", "medium", "hard"].index) and d.count("hard") >= 2, p["id"]
        assert [q["difficulty"] for q in WS.pick_questions(p, random.Random(2))][:2] == ["easy"] * 2  # long-form: as before
    assert not [t for p in WS.load_packs() for t in p["titles"] if "easy to" in t.lower()]


def test_unscramble_rows_get_big_letters_and_more_time():
    p = WS.find_pack("unscramble_countries"); qs = WS.pick_questions(p, random.Random(1), opener=True)
    segs = [s for s in WS.timeline("T", qs, "none", None, hook_style="question_first")["segs"] if s["kind"] == "q"]
    assert {q["difficulty"]: round(s["dur"], 1) for q, s in zip(qs, segs)} == {"easy": 3.6, "medium": 5.0, "hard": 7.0}
    other = WS.pick_questions(WS.find_pack("bible"), random.Random(1), opener=True)
    segs = [s for s in WS.timeline("T", other, "none", None, hook_style="question_first")["segs"] if s["kind"] == "q"]
    assert not any("letters" in q for q in other) and max(s["dur"] for s in segs) <= 5.6 + 0.2
    im = np.asarray(WS.page("T", qs, loop="real_test").convert("L")); wide = max(range(10), key=lambda j: len(qs[j]["q"]))
    for j in {0, wide, 9}:
        y = WS.row_y(j); ink = im[y + 6:y + 66, WS.Q_X - 4:WS.ANS_X + 720] < 90
        x = np.flatnonzero(ink.any(0)); r = np.flatnonzero(ink.any(1))
        assert x[-1] - x[0] > 350 and r[-1] - r[0] > 38, qs[j]["q"]
