"""Scene long-form (src/scene.py): when stills change, what is drawn large, and the labels. No network, no voice model."""
import json, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import longform_explained as LE
import render as R
import scene

QUEUE = Path(__file__).resolve().parents[1] / "scripts/longform_explained/queue"


@pytest.fixture
def run(monkeypatch, tmp_path):
    """build() without ffmpeg: returns (stills as (visual, sentence), frames as (kind, title, seconds), spoken texts)."""
    def go(script, sec=4.0, **kw):
        stills, frames, said = [], [], []
        def tts(text, voice): said.append(text); return np.zeros(int(sec * R.SR), np.float32)
        def still(visual, *a, **k): stills.append((visual, len(said))); return Image.new("RGB", (scene.W, scene.H)), None
        monkeypatch.setattr(scene, "still", still)
        monkeypatch.setattr(scene, "frame", lambda bg, words, k, title=None: frames.append(["line", title]) or Image.new("RGB", (8, 8)))
        monkeypatch.setattr(scene, "heading_card", lambda bg, text, part=None: frames.append(["heading", (text, part)]) or Image.new("RGB", (8, 8)))
        real = scene.Path.write_text
        def keep(p, text, *a, **k):
            if p.name == "frames.txt":
                for f, l in zip(frames, [x for x in text.splitlines() if x.startswith("duration")]): f.append(float(l.split()[1]))
            return real(p, text, *a, **k)
        monkeypatch.setattr(scene.Path, "write_text", keep)
        monkeypatch.setattr(scene.subprocess, "run", lambda *a, **k: None); monkeypatch.setattr(scene.CS, "finish", lambda *a, **k: None)
        total = scene.build(script, "x", tmp_path / "o.mp4", tts, 1, **kw)
        return stills, frames, said, total
    return go


def _script(n=10):
    return {"hook": "One two. Three four! Five six?", "hook_text": "BIG HOOK",
            "lines": [{"text": f"Line {i} a. Line {i} b.", "visual": f"v{i}", "visual2": f"w{i}"} for i in range(n)]}


def test_hook_is_split_and_keeps_one_still(run):
    stills, _, said, _ = run(_script())
    assert said[:4] == ["One two.", "Three four!", "Five six?", "Line 0 a."]
    assert stills[0] == ("v0", 0) and stills[1] == ("w0", 3)  # line 0 uses its second search: v0 was the hook


def test_stills_change_only_at_line_starts(run):
    s = _script()
    stills, _, said, _ = run(s)
    starts = [0] + [i for i, t in enumerate(said) if t.endswith("a.")]
    at = [n for _, n in stills]
    assert set(at) <= set(starts)
    assert [round((b - a) * 4.6, 1) for a, b in zip(at, at[1:])] == [13.8, 18.4, 27.6, 27.6, 27.6][:len(at) - 1]  # early ones, then calm
    stills, _, said, _ = run(s, heading="Two", part=(2, 5))
    gaps = [(b - a) * 4.6 for (_, a), (_, b) in zip(stills, stills[1:])]
    assert min(gaps) >= scene.STILL_S


def test_hook_text_only_at_the_start_of_chapter_1(run):
    _, frames, _, total = run(_script())
    assert sum(d for _, t, d in frames if t == "BIG HOOK") == pytest.approx(scene.TITLE_S, abs=.01)
    assert all(t is None for _, t, _ in frames[[t for _, t, _ in frames].index(None):])  # gone and never back
    assert sum(d for *_, d in frames) == pytest.approx(total, abs=.1)
    _, frames, said, _ = run(_script(), heading="The second thing", part=(2, 5))
    assert "BIG HOOK" not in [t for _, t, _ in frames] and frames[0][0] == "heading" and frames[0][2] == pytest.approx(4.6)
    assert [k for k, *_ in frames].count("heading") == 1


def test_big_text_never_touches_the_sentence_box():
    bg = Image.new("RGB", (scene.W, scene.H), (90, 90, 90)); words = ("extraordinarily " * 14).split()
    box = np.abs(np.asarray(scene.frame(bg, words, 0), int) - 90).sum(2)
    both = np.asarray(scene.frame(bg, words, 0, "WHAT YOUR BODY DOES WHEN YOU HOLD YOUR BREATH FOR LONG"), int)
    top = np.flatnonzero(box.any(1))[0]
    diff = np.flatnonzero((np.abs(both - np.asarray(scene.frame(bg, words, 0), int)).sum(2) > 0).any(1))
    assert diff.size and diff[-1] < top - 20 and diff[0] > 20


def test_heading_card_is_centred_with_the_number_above():
    im = np.asarray(scene.heading_card(Image.new("RGB", (scene.W, scene.H)), "Why your mind starts racing.", (3, 5)), int)
    yellow = np.argwhere((im[:, :, 0] > 200) & (im[:, :, 2] < 60)); white = np.argwhere(im.min(2) > 240)
    assert abs(yellow[:, 0].mean() - scene.H / 2) < 60 and abs(yellow[:, 1].mean() - scene.W / 2) < 60
    assert white[:, 0].max() < yellow[:, 0].min()


def test_scene_labels_have_no_history():
    for f in sorted(QUEUE.glob("*.json")):
        sc = json.loads(f.read_text(encoding="utf-8")); tags, hashes = LE.labels(sc)
        assert len(tags) == len(set(tags)) or sc.get("style") != "scene"
        if sc.get("style") != "scene":
            assert tags[:len(LE.TAGS)] == LE.TAGS and "#history" in hashes; continue
        assert "history" not in hashes and not any("history" in t or "objects" in t for t in tags), f.name
        assert 2 <= len(hashes.split()) <= 3 and all(h[1:].isalnum() for h in hashes.split()) and sc["tags"][0] in tags


def test_first_picture_of_a_sleepless_night_is_a_night():
    l0 = json.loads((QUEUE / "013.json").read_text(encoding="utf-8"))["chapters"][0]["lines"][0]
    assert "night" in l0["visual"] and "morning" not in l0["visual"] + l0["visual2"]


def test_pinned_lines_decide_where_the_picture_changes(run):
    s = _script()
    for i in (0, 1, 4): s["lines"][i]["clips"] = [f"pb:{i}"]
    for sec in (2.0, 9.0):  # a fast and a slow voice: the same pictures with the same words
        stills, _, said, _ = run(s, sec=sec)
        assert [n for _, n in stills] == [0, 3, 5, 11] and said[5] == "Line 1 a." and said[11] == "Line 4 a."
    del s["lines"][0]["clips"]; s["lines"][0]["hook_clips"] = ["pb:9"]
    stills, *_ = run(s, heading="Two", part=(2, 5))
    assert [n for _, n in stills] == [0, 3, 9]  # the heading's picture stays through the first line


def test_dark_pictures_are_dimmed_less():
    assert scene.dim(None) == scene.dim((120, None, 200)) == scene.DIM and scene.dim((15, None, 90)) == pytest.approx(scene.DIM / 4)


def test_013_is_directed_from_start_to_end():
    import clip_source as CS
    sc = json.loads((QUEUE / "013.json").read_text(encoding="utf-8")); assert CS.specs(sc["thumb_clips"])
    first = []
    for ch in sc["chapters"]:
        ls = ch["lines"]; assert CS.specs(ls[0]["hook_clips"]); first.append(ls[0]["hook_clips"][0])
        pins = [bool(CS.specs(l.get("clips"))) for l in ls[1:]]
        assert any(pins) and all(a or b for a, b in zip(pins, pins[1:]))  # no picture stays for three lines
        first += [l["clips"][0] for l in ls if l.get("clips")]
    assert len(first) == len(set(first))  # no picture twice
    pins = [l[k] for ch in sc["chapters"] for l in ch["lines"] for k in ("hook_clips", "clips") if l.get(k)]
    assert all(len(set(p)) > 1 for p in pins)  # a clip Pixabay removes has a second one, never a random search


def test_long_split_thumbnail_stays_inside_the_edges(tmp_path):
    import thumbs
    im = np.asarray(Image.open(thumbs.make(tmp_path / "t.jpg", "YOUR BRAIN AT 3 AM", "split")).convert("L"), int)[:, 40:640]
    rows = np.flatnonzero((im > 245).sum(1) > 20)
    assert rows[0] > 30 and rows[-1] < 690


def test_hook_cuts_give_each_sentence_of_the_hook_its_own_picture(run):
    s = _script()
    s["lines"][0]["clips"] = ["pb:0"]; s["lines"][0]["hook_clips"] = ["pb:8", "pb:9"]
    s["hook"] = "One. Two. Three."
    one = [n for _, n in run(s, sec=2.0)[0] if n < 3]
    s["lines"][0]["hook_cuts"] = True
    assert one == [0] and [n for _, n in run(s, sec=2.0)[0] if n < 3] == [0, 1]  # no picture for the third: the second stays
