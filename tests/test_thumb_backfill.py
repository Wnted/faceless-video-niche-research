"""tools/thumb_backfill.py with a fake YouTube client: only live records without thumb_set, re-run safe, fail soft."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "src"))
import thumb_backfill as TB
from PIL import Image

RECS = [
    {"id": "native1", "arms": {"hook": "Can You Beat the Average Score?", "format": "longform_native", "thumb_style": "frame",
                               "theme": "2", "lq_len": "std"}, "title": "49 Trivia Questions - Can You Beat the Average Score? | Quiz #1"},
    {"id": "dead1", "arms": {"format": "longform_native"}, "title": "96 Trivia Questions | Quiz #2", "dead": True},
    {"id": "xmas1", "arms": {"special": "christmas-2026", "format": "longform_native"}, "title": "60 Christmas Trivia Questions | Family Christmas Quiz 2026"},
    {"id": "done1", "arms": {"format": "longform_native", "thumb_style": "split"}, "title": "50 Trivia Questions", "thumb_set": "2026-12-20"},
]
FACTS = [
    {"id": "comp1", "arms": {"hook": "Facts That Sound Fake But Are True", "format": "longform_facts"}, "title": "97 Facts That Sound Fake But Are True | Compilation #1"},
    {"id": "expl1", "arms": {"format": "longform_explained", "script": "001"}, "title": "The Hidden History of the Zipper, Explained"},
]


class FakeYT:
    def __init__(self, fail=()): self.calls, self.fail = [], set(fail)


def setter(yt, vid, jpg):
    yt.calls.append(vid)
    assert Image.open(jpg).size == (1280, 720) and Path(jpg).stat().st_size < 2_000_000
    if vid in yt.fail: raise RuntimeError("HttpError 403 forbidden")


def no_frame(vid, path): return None


def _state(tmp_path, recs, name="videos_quiz_long.json"):
    p = tmp_path / name; p.write_text(json.dumps(recs, indent=1)); return p


def test_picks_only_live_without_thumb_set_and_rerun_is_noop(tmp_path):
    p, yt = _state(tmp_path, RECS), FakeYT()
    r = TB.run("quiz", "false", tmp_path / "out", yt=yt, path=p, frame_fn=no_frame, setter=setter)
    assert yt.calls == ["native1", "xmas1"] and r["set"] == ["native1", "xmas1"] and not r["failed"]
    st = {x["id"]: x for x in json.loads(p.read_text())}
    assert st["native1"]["thumb_set"] and st["xmas1"]["thumb_set"]
    assert st["native1"]["arms"]["thumb_style"] == "frame"  # existing style kept
    assert st["xmas1"]["arms"]["thumb_style"] == "christmas"  # missing style filled in
    assert "thumb_set" not in st["dead1"] and st["done1"]["thumb_set"] == "2026-12-20"
    yt2 = FakeYT()
    r2 = TB.run("quiz", "false", tmp_path / "out", yt=yt2, path=p, frame_fn=no_frame, setter=setter)
    assert yt2.calls == [] and r2 == {"rendered": [], "set": [], "failed": []}


def test_failing_set_keeps_going_and_does_not_mark(tmp_path):
    p, yt = _state(tmp_path, RECS), FakeYT(fail={"native1"})
    r = TB.run("quiz", "false", tmp_path / "out", yt=yt, path=p, frame_fn=no_frame, setter=setter)
    assert yt.calls == ["native1", "xmas1"] and r["failed"] == ["native1"] and r["set"] == ["xmas1"]
    st = {x["id"]: x for x in json.loads(p.read_text())}
    assert "thumb_set" not in st["native1"] and st["xmas1"]["thumb_set"]
    yt2 = FakeYT()  # next run retries only the failed one
    TB.run("quiz", "false", tmp_path / "out", yt=yt2, path=p, frame_fn=no_frame, setter=setter)
    assert yt2.calls == ["native1"]


def test_dry_plan_renders_but_never_writes(tmp_path):
    p = _state(tmp_path, FACTS, "videos_facts_long.json"); before = p.read_text()
    called = []
    r = TB.run("facts", "plan", tmp_path / "out", yt=None, path=p, frame_fn=no_frame, setter=lambda *a: called.append(a))
    assert r["rendered"] == ["comp1", "expl1"] and not called and p.read_text() == before
    for vid in ("comp1", "expl1"):
        assert Image.open(tmp_path / "out" / "facts" / f"{vid}.jpg").size == (1280, 720)


def test_kinds_and_count():
    assert TB.kind_of("quiz", RECS[0]) == "quiz_native" and TB.kind_of("quiz", RECS[2]) == "special"
    assert TB.kind_of("facts", FACTS[0]) == "facts_compilation" and TB.kind_of("facts", FACTS[1]) == "explained"
    assert TB.count_from_title("90+ Trivia Questions") == 90 and TB.count_from_title("The Zipper") is None
