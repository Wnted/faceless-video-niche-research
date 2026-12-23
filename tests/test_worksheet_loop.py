"""ws_loop arm (worksheet only): "off" must be today's worksheet, "real_test" adds the row-10 stamp + spoken hook."""
import random, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import worksheet as WS


def _qs(seed=3, pack="bible"):
    pk = next(p for p in WS.load_packs() if p["id"] == pack)
    return pk["titles"][0], WS.pick_questions(pk, random.Random(seed))


def _plain(tl):  # comparable plan (audio arrays out)
    return {k: tl[k] for k in ("segs", "sfx", "total", "hook_end", "said", "fj", "stamp_row")}


def test_off_is_the_default_plan():
    title, qs = _qs()
    for style in ("challenge", "question_first"):
        a = WS.timeline(title, qs, "none", None, style)
        b = WS.timeline(title, qs, "none", None, style, ws_loop="off")
        assert _plain(a) == _plain(b) and b["stamp_row"] is None
        assert all(text != WS.real_test_say() for _, text in b["said"])
    assert WS.timeline(title, qs, "none", None)["said"][0] == (0.1, title)  # challenge hook reads the title
    p0, p1 = WS.page(title, qs), WS.page(title, qs, loop="off")
    assert np.array_equal(np.asarray(p0), np.asarray(p1))


def test_real_test_adds_stamp_and_hook():
    title, qs = _qs()
    assert [q["difficulty"] for q in qs][-1] == "hard"  # row 10 is the hardest (pick_questions sorts easy -> hard)
    off = WS.timeline(title, qs, "none", None)
    for style in ("challenge", "question_first"):
        rt = WS.timeline(title, qs, "none", None, style, ws_loop="real_test")
        assert rt["stamp_row"] == len(qs) - 1
        assert rt["said"][0] == (0.1, WS.real_test_say())
        assert sum(t == WS.real_test_say() for _, t in rt["said"]) == 1
        assert [s["kind"] for s in rt["segs"]] == [s["kind"] for s in off["segs"]]
        assert (rt["segs"][-3]["start"] + 0.05, "stamp") in rt["sfx"]  # the pulse's sound on row 10
    # page: only row 10 changes (HARD tag gone), the rest is pixel-identical
    a, b = np.asarray(WS.page(title, qs)), np.asarray(WS.page(title, qs, loop="real_test"))
    diff = np.argwhere((a != b).any(2))
    assert len(diff) and diff[:, 0].min() >= WS.row_y(len(qs) - 1)


def test_stamp_clear_of_answer_and_ui_zone():
    x0, y0, x1, y1 = WS.stamp_box(WS.N_Q - 1)
    assert y1 < 1600 and x1 < WS.TICK_X - 62  # above the platform UI zone, left of the ring / tick column
    assert 30 <= WS.stamp_img().height and 300 < WS.stamp_img().width < 420
    # the row-10 answer (capped at stamp_ans_max) ends left of the stamp, also at the 1.15 pulse
    assert WS.ANS_X + WS.stamp_ans_max() < WS.STAMP_CX - WS.stamp_img().width * 1.15 / 2
    assert 250 <= WS.stamp_ans_max() and 450 <= WS.stamp_qmax() <= WS.Q_MAXW


def test_hook_line_fits_1_2_s():
    calls = []
    def tts(text, voice, speed=1.15):
        calls.append(speed); return np.zeros(int(WS.SR * 1.6 * 1.15 / speed), np.float32)
    a = WS.hook_line(tts, "af_bella", WS.real_test_say())
    assert len(a) / WS.SR <= WS.REAL_TEST_MAX_S and calls[0] == 1.15
    short = WS.hook_line(lambda t, v: np.zeros(WS.SR, np.float32), "af_bella", "x")  # no speed knob: no crash
    assert len(short) == WS.SR
