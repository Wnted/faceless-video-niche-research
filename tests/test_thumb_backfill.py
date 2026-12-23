"""tools/thumb_backfill.py with a fake YouTube client: only live records without thumb_set, re-run safe, fail soft."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "src"))
import thumb_backfill as TB
from PIL import Image

RECS = [
    {"id": "native1", "arms": {"hook": "Can You Beat the Average Score?", "format": "longform_native", "thumb_style": "frame",
                               "theme": "2", "lq_len": "std"}, "published": "2026-12-19T15:15:57+00:00", "title": "49 Trivia Questions - Can You Beat the Average Score? | Quiz #1"},
    {"id": "dead1", "arms": {"format": "longform_native"}, "published": "2026-12-19T18:10:58+00:00", "title": "96 Trivia Questions | Quiz #2", "dead": True},
    {"id": "xmas1", "arms": {"special": "christmas-2026", "format": "longform_native"}, "published": "2026-12-20T14:13:43+00:00", "title": "60 Christmas Trivia Questions | Family Christmas Quiz 2026"},
    {"id": "new1", "arms": {"hook": "Test Your Brain", "format": "longform_native", "thumb_style": "split"},  # after verification:
     "published": "2026-12-21T15:00:00+00:00", "title": "60 Trivia Questions - Test Your Brain | Quiz #3"},  # own thumbnail
    {"id": "done1", "arms": {"format": "longform_native", "thumb_style": "split"}, "published": "2026-12-19T10:00:00+00:00", "title": "50 Trivia Questions", "thumb_set": "2026-12-20"},
]
FACTS = [
    {"id": "comp1", "arms": {"hook": "Facts That Sound Fake But Are True", "format": "longform_facts"}, "published": "2026-12-19T15:20:46+00:00", "title": "97 Facts That Sound Fake But Are True | Compilation #1"},
    {"id": "expl1", "arms": {"format": "longform_explained", "script": "001"}, "published": "2026-12-20T18:39:43+00:00", "title": "The Hidden History of the Zipper, Explained"},
]


class FakeYT:
    """Fake of the googleapiclient resource: yt.thumbnails().set(videoId=..., media_body=...).execute()."""
    def __init__(self, fail=()): self.calls, self.fail, self.bodies = [], set(fail), []
    def thumbnails(self): return self
    def set(self, videoId, media_body):
        yt = self
        class Req:
            def execute(self_):
                yt.calls.append(videoId); yt.bodies.append(media_body)
                if videoId in yt.fail: raise RuntimeError("HttpError 403 forbidden")
                return {"items": [{"default": {"url": "x"}}]}
        return Req()


class FakeMedia:
    def __init__(self, filename, mimetype=None, **kw): self.filename, self.mimetype = filename, mimetype


def test_real_set_thumb_call_shape(tmp_path, monkeypatch):
    """The default setter (no setter= override) sends videoId + a JPEG upload and only marks after execute()."""
    import types
    http = types.ModuleType("googleapiclient.http"); http.MediaFileUpload = FakeMedia
    monkeypatch.setitem(sys.modules, "googleapiclient", types.ModuleType("googleapiclient"))
    monkeypatch.setitem(sys.modules, "googleapiclient.http", http)
    p, yt = _state(tmp_path, RECS), FakeYT(fail={"xmas1"})
    r = TB.run("quiz", "false", tmp_path / "out", yt=yt, path=p, frame_fn=no_frame)
    assert yt.calls == ["native1", "xmas1"] and r["set"] == ["native1"] and r["failed"] == ["xmas1"]
    assert all(b.mimetype == "image/jpeg" and Path(b.filename).name == f"{v}.jpg" for b, v in zip(yt.bodies, yt.calls))
    st = {x["id"]: x for x in json.loads(p.read_text())}
    assert st["native1"]["thumb_set"] and "thumb_set" not in st["xmas1"] and "thumb_style" not in st["xmas1"]["arms"]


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


def test_dry_plan_renders_but_never_writes(tmp_path, monkeypatch):
    import funnel
    monkeypatch.setattr(funnel, "client", lambda: (_ for _ in ()).throw(AssertionError("plan built a YouTube client")))
    p = _state(tmp_path, FACTS, "videos_facts_long.json"); before = p.read_text()
    yt = FakeYT()
    r = TB.run("facts", "plan", tmp_path / "out", path=p, frame_fn=no_frame)  # yt=None: would need funnel.client()
    r2 = TB.run("facts", "plan", tmp_path / "out2", yt=yt, path=p, frame_fn=no_frame)  # even with a client: no set()
    assert r["rendered"] == ["comp1", "expl1"] and r2["rendered"] == ["comp1", "expl1"] and not r["set"] + r2["set"]
    assert yt.calls == [] and p.read_text() == before
    for vid in ("comp1", "expl1"):
        assert Image.open(tmp_path / "out" / "facts" / f"{vid}.jpg").size == (1280, 720)


def test_kinds_and_count():
    assert TB.kind_of("quiz", RECS[0]) == "quiz_native" and TB.kind_of("quiz", RECS[2]) == "special"
    assert TB.kind_of("facts", FACTS[0]) == "facts_compilation" and TB.kind_of("facts", FACTS[1]) == "explained"
    assert TB.count_from_title("90+ Trivia Questions") == 90 and TB.count_from_title("The Zipper") is None
    assert TB.count_from_title("Only 1% Get 100/100 | 100 Question Worksheet Quiz #3") == 100
    assert TB.count_from_title("Guess the Flag & Emoji Quiz - 80 Questions | Quiz #4") == 80
    assert TB.count_from_title("How Smart Are You? 90+ Question General Knowledge Test #2") == 90


def test_dry_must_be_plan_or_false(tmp_path):
    import pytest
    with pytest.raises(SystemExit):
        TB.run("quiz", "true", tmp_path / "out", yt=FakeYT(), path=_state(tmp_path, RECS), frame_fn=no_frame)


def _five(ch):  # the real records, but still live and without round 2, whatever report.py or the backfill wrote since
    return [{k: v for k, v in r.items() if r["id"] not in TB.ROUND2 or k not in ("thumb_round", "dead")} for r in json.loads((ROOT / "state" / f"videos_{ch}_long.json").read_text())]


def test_round2_sets_the_five_live_videos_once_and_never_again(tmp_path):
    calls = []
    for ch, want in (("quiz", {"bQq_ktoKkbQ", "alTppdOlvhk"}), ("facts", {"TazmYvCIlg4", "ZEbYhM6pZ-0", "_s57BpzHYS0"})):
        recs = _five(ch); p, yt = _state(tmp_path, recs, f"videos_{ch}_long.json"), FakeYT()
        frames = lambda *a: (_ for _ in ()).throw(AssertionError("asked for YouTube's still"))
        plan = TB.run(ch, "plan", tmp_path / "plan", yt=yt, path=p, frame_fn=frames, setter=setter, rnd=2)
        assert set(plan["rendered"]) == want and yt.calls == [] and json.loads(p.read_text()) == recs
        r = TB.run(ch, "false", tmp_path / "out", yt=yt, path=p, frame_fn=frames, setter=setter, rnd=2, today=TB.dt.date(2026, 12, 24))
        assert set(r["set"]) == want and not r["failed"]; calls += yt.calls
        for x in json.loads(p.read_text()):
            if x["id"] in want: assert x["thumb_round"] == 2 and x["thumb_set"] == "2026-12-24" and x["arms"]["thumb_style"] == TB.ROUND2[x["id"]][0]
        for rnd in (1, 2): assert TB.run(ch, "false", tmp_path / "out", yt=yt, path=p, frame_fn=no_frame, setter=setter, rnd=rnd)["set"] == []  # no second write
    assert sorted(calls) == sorted(TB.ROUND2) and len(calls) == 5


def test_only_writes_the_named_videos(tmp_path):
    p, yt = _state(tmp_path, _five("facts"), "videos_facts_long.json"), FakeYT()
    r = TB.run("facts", "false", tmp_path / "out", yt=yt, path=p, setter=setter, rnd=2, only=["_s57BpzHYS0"])
    assert r["set"] == yt.calls == ["_s57BpzHYS0"]


def test_round2_keeps_the_live_thumbnail_when_the_picture_is_missing(tmp_path, monkeypatch):
    import thumbs
    monkeypatch.setattr(thumbs, "SUBJECTS", tmp_path / "none")
    recs = [{"id": "_s57BpzHYS0", "arms": {}, "published": "2026-12-20", "title": "x", "thumb_set": "2026-12-21"}]; p, yt = _state(tmp_path, recs), FakeYT()
    r = TB.run("facts", "false", tmp_path / "out", yt=yt, path=p, setter=setter, rnd=2)
    assert r["failed"] == ["_s57BpzHYS0"] and yt.calls == [] and json.loads(p.read_text()) == recs


def test_thumb_text_not_cut_mid_phrase():
    import thumbs
    assert thumbs.short_text("Can You Beat the Average Score?", 5, whole=7) == "CAN YOU BEAT THE AVERAGE SCORE?"
    assert thumbs.short_text("Facts That Sound Fake But Are True", 5, whole=7) == "FACTS THAT SOUND FAKE BUT ARE TRUE"
    assert thumbs.short_text("Facts That Sound Fake But Are Really True Ok", 5, whole=7) == "FACTS THAT SOUND FAKE"
    assert thumbs.short_text("How Smart Are You?") == "HOW SMART ARE YOU?"
