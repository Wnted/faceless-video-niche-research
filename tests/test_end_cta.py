"""end_cta arm (quiz Shorts): "off" must be today's ending, "on" adds the spoken long-form pointer after the closing."""
import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import render as R
import worksheet as WS


def _qs(seed=3, pack="bible"):
    pk = WS.find_pack(pack)
    return pk["titles"][0], WS.pick_questions(pk, random.Random(seed))


def test_arm_options():
    assert R.END_CTAS == ["off", "on"] and len(R.CTA_TEXT) <= 40


def test_worksheet_off_is_default_and_on_extends_the_end():
    title, qs = _qs()
    base = WS.timeline(title, qs, "none", None)
    off = WS.timeline(title, qs, "none", None, end_cta="off")
    on = WS.timeline(title, qs, "none", None, end_cta="on")
    assert off["said"] == base["said"] and off["total"] == base["total"] and off["segs"] == base["segs"]
    assert all(t != R.CTA_SAY for _, t in off["said"]) and off["segs"][-1]["cta_at"] is None
    assert [t for _, t in on["said"]][-2:] == [WS.CLOSING, R.CTA_SAY]
    end = on["segs"][-1]
    assert end["kind"] == "end" and end["cta_at"] > 0.25
    cta_t = next(at for at, t in on["said"] if t == R.CTA_SAY)
    assert abs(cta_t - (end["start"] + end["cta_at"])) < 1e-3  # "said" times are rounded to 3 decimals
    assert on["total"] > off["total"] and end["start"] + end["dur"] == on["total"]
    assert [s["kind"] for s in on["segs"]] == [s["kind"] for s in off["segs"]]


def test_worksheet_cta_fails_soft():
    title, qs = _qs()
    calls = []
    def tts(text, voice):
        calls.append(text)
        if text == R.CTA_SAY: raise RuntimeError("tts down")
        import numpy as np
        return np.zeros(int(0.5 * WS.SR), np.float32)
    tl = WS.timeline(title, qs, "af_bella", tts, end_cta="on")
    assert R.CTA_SAY in calls and tl["segs"][-1]["cta_at"] is None
