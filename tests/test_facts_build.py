"""What a facts video shows when: hook on one clip, loop ending, caption sizes. ffmpeg is faked except where a clip length is read."""
import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import blender3d, clip_source as CS, facts, render as R


@pytest.fixture
def run(monkeypatch, tmp_path):
    """build() without rendering. sec(text) = spoken seconds; returns (log rows, filter graph, hook card end, searches)."""
    def go(sc, sec, clip_len=60.0, **kw):
        out, asked = {}, []
        def clip(q, dur, tmp, used, rng, land=False):
            asked.append(q); p = Path(tmp) / f"s{len(asked)}.mp4"; p.write_bytes(b"x"); return CS.register(p, f"px:{len(asked)}")
        class Done: stdout, returncode = str(clip_len), 0
        def sp(cmd, **k):
            if "-filter_complex_script" in cmd: out.update(cmd=cmd, graph=Path(cmd[cmd.index("-filter_complex_script") + 1]).read_text())
            return Done()
        monkeypatch.setattr(facts, "pexels_clip", clip); monkeypatch.setattr(facts.subprocess, "run", sp)
        monkeypatch.setattr(CS, "look", lambda *a: None); monkeypatch.setattr(CS, "finish", lambda *a, **k: None)
        facts.build(sc, "x", 0, tmp_path / "o.mp4", lambda t, v: np.zeros(int(sec(t) * R.SR), np.float32), 3, badge=None, cta=False, whoosh=False, **kw)
        return facts.LAST_CLIPS, out["graph"], out["cmd"], asked
    return go


def script(**kw):
    return {"hook": "The hook.", "hook_text": "HOOK", "topic": "cats", "hook_visual": "cat", "question": {"a": "Yes", "b": "No"},
            "lines": [{"text": "Line one.", "visual": "dog"}, {"text": "Line two.", "visual": "bird"}], **kw}


LAND = dict(size=(1920, 1080))


def hook_rows(rows): return [r for r in rows if r["line"] == "The hook."]


def test_portrait_hook_is_one_clip_up_to_5_s(run):
    rows, *_ = run(script(), lambda t: 4.6)
    assert len(hook_rows(rows)) == 1


def test_longer_portrait_hook_cuts_to_the_same_clip_closer_in(run):
    rows, graph, *_ = run(script(), lambda t: 7.0)
    h = hook_rows(rows)
    assert len(h) > 1 and len({r["spec"] for r in h}) == 1
    parts = graph.split(";"); assert "scale=1080:1920:" in parts[0] and "scale=1350:2400:" in parts[1] and "trim=start=0.000" not in parts[1]


@pytest.mark.parametrize("spoken,left,want", [(4.6, 300, 5.0), (4.6, 40, 3.0), (8.0, 300, 8.5)])
def test_3d_shot_fills_the_hook(run, monkeypatch, tmp_path, spoken, left, want):
    asked = []
    def shot(spec, seconds, out, **k): asked.append(seconds); Path(out).write_bytes(b"x"); return Path(out)
    monkeypatch.setattr(blender3d, "render", shot); monkeypatch.setattr(facts, "B3D_BUDGET", left)
    rows, graph, *_ = run(script(hook_visual="planet saturn"), lambda t: spoken, clip_len=want, visual_3d="on")
    assert asked[0] == want and {r["how"] for r in hook_rows(rows)} == {"3d"}
    assert ("setpts=PTS*1.6167" in graph) == (want == 3.0)  # 4.85 s of hook from a 3 s shot: slowed, never started again


def test_landscape_hook_changes_picture_every_3_s_and_drops_the_card(run):
    rows, graph, *_ = run(script(), lambda t: 13.0, **LAND)
    assert len(hook_rows(rows)) == 5 and len({r["spec"] for r in hook_rows(rows)}) == 5
    assert "between(t,0.000,4.000)" in graph and len(hook_rows(run(script(), lambda t: 40.0, **LAND)[0])) == 6
    assert len(hook_rows(run(script(), lambda t: 13.0, fast=True, **LAND)[0])) == 2  # sleep episodes stay calm


@pytest.mark.parametrize("sec,back", [(6.0, 2.0), (2.6, 1.7), (2.0, 2.1)])
def test_ending_shows_the_hook_clip_again(run, sec, back):
    rows, _, cmd, asked = run(script(), lambda t: sec)
    last = rows[-1]; end = 3 * (sec + .25) - .15
    assert last["how"] == "loop" and last["spec"] == rows[0]["spec"] and last["line"] == "Line two."
    assert end - last["t"] == pytest.approx(back, abs=.02) and "warn" not in last
    assert asked.count("cat") == 1  # shown again, not searched again


def test_short_hook_card_never_covers_the_first_label(run):
    sc = script(); sc["lines"][0]["label"] = "88 DAYS"
    assert "between(t,0.000,2.050)" in run(sc, lambda t: 1.8, labels="on")[1] and "between(t,0.000,2.500)" in run(sc, lambda t: 1.8)[1]


def test_no_loop_for_a_question_or_landscape(run):
    assert "loop" not in {r["how"] for r in run(script(), lambda t: 6.0, ending="comment_q")[0]}
    assert "loop" not in {r["how"] for r in run(script(), lambda t: 6.0, **LAND)[0]}


def test_every_part_adds_up(run):
    import re
    for sec in (2.0, 4.6, 7.0):
        _, graph, *_ = run(script(), lambda t: sec)
        assert sum(float(x) for x in re.findall(r"trim=start=[\d.]+:duration=([\d.]+)", graph)) == pytest.approx(3 * (sec + .25) - .15, abs=.01)


def test_captions_keep_their_size():
    words = "It rains glass sideways at thousands of miles per hour, counterintuitively".split()
    c = facts.big_chunks(words, 760)
    assert sum(c, []) == words and max(map(len, c)) == 3 and ["at", "thousands", "of"] not in c
    assert all(len(x) == 1 or facts.fits(x, facts.BIG_MIN, 760, True) for x in c)
    s = facts.small_chunks("Extraordinarily counterintuitive thermodynamics, unquestionably. So it goes.".split())
    assert sum(s, []) == "Extraordinarily counterintuitive thermodynamics, unquestionably. So it goes.".split()
    assert all(len(x) == 1 or facts.fits(x, facts.SMALL_MIN, 760) for x in s)


def test_master_reaches_the_target(tmp_path):
    t = np.arange(R.SR * 6) / R.SR; voice = np.sin(2 * np.pi * 180 * t) * (np.sin(2 * np.pi * 2 * t) > -.3) * .12
    wav = tmp_path / "a.wav"; R.write_wav(wav, voice.astype(np.float32)); r = facts.master(wav)
    assert r == [] and wav.exists()
    e = facts.subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    assert abs(float(e.rsplit("I:", 1)[1].split()[0]) + 14) < 1 and abs(float(e.rsplit("Duration: ", 1)[1].split(",")[0].split(":")[-1]) - 6) < .05
    bad = tmp_path / "b.wav"; bad.write_bytes(b"no"); assert facts.master(bad) == ["-af", R.LOUDNORM]
