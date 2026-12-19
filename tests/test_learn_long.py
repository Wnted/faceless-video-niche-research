"""Long-form channels get views + weights from learn.update, and long-form thumbnails read <ch>_long weights."""
import sys, json, random, tempfile, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import learn, hits, thumbs


class Resp:
    def __init__(s, d): s.d = d
    def json(s): return s.d


def test_long_update_and_pick(monkeypatch):
    tmp = Path(tempfile.mkdtemp()); (tmp / "state").mkdir()
    monkeypatch.setattr(learn, "ROOT", tmp); monkeypatch.setattr(hits, "HITS", tmp / "state" / "hits.json")
    monkeypatch.setenv("YT_API_KEY", "x")
    old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)).isoformat()
    vids = [{"id": f"L{i}", "published": old, "title": f"t{i}", "arms": {"thumb_style": s, "lq_len": l}}
            for i, (s, l) in enumerate([("frame", "std"), ("frame", "long"), (thumbs.STYLES[-1], "std"), (thumbs.STYLES[-1], "long")])]
    (tmp / "state" / "videos_quiz_long.json").write_text(json.dumps(vids))
    views = {"L0": 100, "L1": 900, "L2": 50, "L3": 400}
    monkeypatch.setattr(learn.requests, "get", lambda url, params, timeout: Resp({"items": [
        {"id": i, "statistics": {"viewCount": str(views[i]), "likeCount": "0", "commentCount": "0"}} for i in params["id"].split(",")]}))
    learn.update("quiz_long")
    got = json.loads((tmp / "state" / "videos_quiz_long.json").read_text())
    assert [v["views"] for v in got] == [100, 900, 50, 400]
    w = json.loads((tmp / "state" / "weights_quiz_long.json").read_text())
    assert set(w["lq_len"]) == {"std", "long"} and w["thumb_style"]["frame"][0] == 2
    assert thumbs.pick_style(random.Random(1), "quiz") in thumbs.STYLES  # reads weights_quiz_long.json, no crash


def test_long_reward_uses_watch_minutes(monkeypatch):
    """With report.py watch minutes in report_history.json, long-form arms learn from watch time, not views."""
    tmp = Path(tempfile.mkdtemp()); (tmp / "state").mkdir()
    monkeypatch.setattr(learn, "ROOT", tmp); monkeypatch.setattr(hits, "HITS", tmp / "state" / "hits.json")
    monkeypatch.setenv("YT_API_KEY", "x")
    old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)).isoformat()
    vids = [{"id": i, "published": old, "title": i, "arms": {"lq_len": l}} for i, l in [("A", "std"), ("B", "long"), ("C", "long")]]
    (tmp / "state" / "videos_quiz_long.json").write_text(json.dumps(vids))
    (tmp / "state" / "report_history.json").write_text(json.dumps({
        "2026-12-01": {"_watch_quiz_long": {"A": 1}}, "2026-12-02": {"quiz": {}, "_watch_quiz_long": {"A": 100.0, "B": 900.0}}}))
    monkeypatch.setattr(learn.requests, "get", lambda url, params, timeout: Resp({"items": [
        {"id": i, "statistics": {"viewCount": "1000" if i == "A" else "10"}} for i in params["id"].split(",")]}))
    learn.update("quiz_long")
    w = json.loads((tmp / "state" / "weights_quiz_long.json").read_text())["lq_len"]
    assert w["long"][0] == 1 and w["long"][1] > w["std"][1]  # C has no minutes yet: skipped; B wins on watch time despite fewer views
    got = {v["id"]: v for v in json.loads((tmp / "state" / "videos_quiz_long.json").read_text())}
    assert got["B"]["watch_min"] == 900.0 and got["C"]["views"] == 10 and "watch_min" not in got["C"]
