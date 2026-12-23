import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import funnel


class Req:
    def __init__(s, f): s.f = f
    def execute(s): return s.f()


class YT:
    """Stub: videos.list returns status items for ids not in `missing`."""
    def __init__(s, missing=(), upload=None, fail=False):
        s.missing, s.upload, s.fail, s.calls = set(missing), upload or {}, fail, 0
    def videos(s): return s
    def commentThreads(s): return s
    def insert(s, part, body): return Req(lambda: None)
    def list(s, part, id):
        s.calls += 1
        if s.fail: raise RuntimeError("quota")
        return Req(lambda: {"items": [{"id": i, "snippet": {"description": "d"}, "status": {
            "uploadStatus": s.upload.get(i, "processed"), "privacyStatus": "public"}} for i in id.split(",") if i not in s.missing]})


def setup(tmp_path, monkeypatch, cur="9BgcRsURKWA"):
    monkeypatch.setattr(funnel, "VDIR", tmp_path); monkeypatch.setattr(funnel, "STATE", tmp_path / "funnel.json")
    monkeypatch.setenv("CHANNEL", "quiz"); monkeypatch.setenv("YT_LANG", "en"); monkeypatch.delenv("YT_TOKEN_CHANNEL", raising=False)
    (tmp_path / "videos_quiz_long.json").write_text(json.dumps([
        {"id": "bQq_ktoKkbQ", "published": "2026-12-19T15:15:57+00:00", "title": "49 Trivia", "views": None},
        {"id": "9BgcRsURKWA", "published": "2026-12-19T18:10:58+00:00", "title": "96 Trivia", "views": None}]))
    funnel.save({"quiz": {"id": cur, "title": "x", "lang": "en", "comment": "c", "commented": True}})


def test_dead_stored_id_falls_back_to_newest_live(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    d = funnel.short_desc({"description": "Q #shorts", "duration": 30}, YT(missing={"9BgcRsURKWA"}))
    assert d.startswith("Full video: https://youtu.be/bQq_ktoKkbQ\n\n")
    assert funnel.load()["quiz"]["id"] == "bQq_ktoKkbQ"
    recs = json.loads((tmp_path / "videos_quiz_long.json").read_text())
    assert recs[1].get("dead") is True and not recs[0].get("dead")


def test_watch_next_skips_dead(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch); monkeypatch.setenv("CHANNEL", "quiz_long")
    m = {"duration": 900, "description": "Intro\n\n0:00 Intro\n1:00 R1"}
    wn = funnel.watch_next(m, tmp_path / "videos_quiz_long.json", YT(missing={"9BgcRsURKWA"}))
    assert "youtu.be/bQq_ktoKkbQ" in wn and "9BgcRsURKWA" not in wn
    recs = json.loads((tmp_path / "videos_quiz_long.json").read_text()); recs[0]["dead"] = True
    (tmp_path / "videos_quiz_long.json").write_text(json.dumps(recs))
    assert funnel.watch_next(m, tmp_path / "videos_quiz_long.json", YT()) == m["description"]


def test_api_error_keeps_stored_id(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    d = funnel.short_desc({"description": "Q", "duration": 30}, YT(fail=True))
    assert "youtu.be/9BgcRsURKWA" in d and funnel.load()["quiz"]["id"] == "9BgcRsURKWA"


def test_processing_id_kept_but_live_one_linked(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    d = funnel.short_desc({"description": "Q", "duration": 30}, YT(upload={"9BgcRsURKWA": "uploaded"}))
    assert "youtu.be/bQq_ktoKkbQ" in d and funnel.load()["quiz"]["id"] == "9BgcRsURKWA"  # not dead, just not ready


def test_refresh_uses_live_fallback(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    (tmp_path / "videos.json").write_text(json.dumps([{"id": f"S{i}"} for i in range(3)]))
    upd = []
    yt = YT(missing={"9BgcRsURKWA"})
    yt.update = lambda part, body: Req(lambda: upd.append(body))
    assert funnel.refresh("quiz", 20, yt) == 3
    assert all(b["snippet"]["description"].startswith("Full video: https://youtu.be/bQq_ktoKkbQ") for b in upd)


def test_after_upload_skips_dead(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, cur="bQq_ktoKkbQ"); monkeypatch.setenv("CHANNEL", "quiz_long")
    funnel.after_upload("GONE", {"duration": 900, "description": "x"}, YT(upload={"GONE": "rejected"}))
    assert funnel.load()["quiz"]["id"] == "bQq_ktoKkbQ"
    # not returned right after upload may be API lag: stored, and current() falls back if it stays gone
    funnel.after_upload("LAG", {"duration": 900, "description": "x"}, YT(missing={"LAG"}))
    assert funnel.load()["quiz"]["id"] == "LAG"
    monkeypatch.setenv("CHANNEL", "quiz")
    d = funnel.short_desc({"description": "Q", "duration": 30}, YT(missing={"LAG", "9BgcRsURKWA"}))
    assert d.startswith("Full video: https://youtu.be/bQq_ktoKkbQ") and funnel.load()["quiz"]["replaced"] == "LAG"
    monkeypatch.setenv("CHANNEL", "quiz_long")
    funnel.after_upload("NEW", {"duration": 900, "description": "x"}, YT(upload={"NEW": "uploaded"}))
    assert funnel.load()["quiz"]["id"] == "NEW"


def test_selftest(monkeypatch):
    for k in ("STATE", "VDIR"): monkeypatch.setattr(funnel, k, getattr(funnel, k))  # selftest swaps these globals
    monkeypatch.setenv("CHANNEL", "quiz"); monkeypatch.setenv("YT_LANG", "en")
    funnel.selftest()


def test_report_marks_not_returned_long_dead(tmp_path, monkeypatch):
    import report
    p = tmp_path / "videos_quiz_long.json"
    p.write_text(json.dumps([{"id": "A"}, {"id": "B"}]))
    monkeypatch.setattr(report, "vids_path", lambda ch: p)
    report.mark_dead_long([("quiz_long", "A", "t", None), ("quiz_long", "B", "t", {"upload": "processed"}), ("quiz", "S", "t", None)])
    assert [v.get("dead") for v in json.loads(p.read_text())] == [True, None]


def test_watch_next_skips_a_special_outside_its_season(tmp_path, monkeypatch):
    """In January the Christmas quiz can still be the most viewed long-form. Every new description linked it."""
    monkeypatch.setenv("CHANNEL", "quiz_long"); monkeypatch.setenv("YT_LANG", "en")
    import datetime as dt, channel_layout
    vf = tmp_path / "videos_quiz_long.json"
    xmas = {"id": "X", "published": "2026-12-20T14:00:00+00:00", "title": "Christmas", "views": 900, "arms": {"special": "christmas-2026"}}
    vf.write_text(json.dumps([xmas, {"id": "N", "published": "2026-12-26T14:00:00+00:00", "title": "Animals", "views": 5}]))
    meta = {"duration": 900, "description": "Intro\n\n0:00 A\n\n#quiz"}
    monkeypatch.setattr(channel_layout, "season_tags", lambda now: [])
    assert "youtu.be/N" in funnel.watch_next(meta, vf, YT())
    monkeypatch.setattr(channel_layout, "season_tags", lambda now: ["christmas-2026"])
    assert "youtu.be/X" in funnel.watch_next(meta, vf, YT())
    monkeypatch.setattr(channel_layout, "season_tags", lambda now: []); vf.write_text(json.dumps([xmas]))
    assert "youtu.be/X" in funnel.watch_next(meta, vf, YT())  # nothing else: better than no link
