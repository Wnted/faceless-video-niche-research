"""watchtime: Analytics parsing, fail-soft without the scope, compilation vs native verdict, report per-arm watch column."""
import sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import watchtime, report


class Resp:
    def __init__(s, d): s.d = d
    def json(s): return s.d


def test_per_video_and_fail_soft(monkeypatch):
    monkeypatch.setattr(watchtime.requests, "get", lambda *a, **k: Resp({"rows": [["A", 120, 300, 40.5, 3]]}))
    assert watchtime.per_video(["A"], "tok") == {"A": {"minutes": 120.0, "avg_s": 300.0, "avg_pct": 40.5, "subs": 3}}
    monkeypatch.setattr(watchtime.requests, "get", lambda *a, **k: Resp({"error": {"message": "Insufficient Permission"}}))
    assert watchtime.per_video(["A"], "tok") == {} and watchtime.longform_hours("tok") is None
    monkeypatch.setattr(watchtime.requests, "get", lambda *a, **k: Resp({"rows": [["SHORTS", 6000], ["VIDEO_ON_DEMAND", 600]]}))
    assert watchtime.longform_hours("tok") == 10.0


def rows(fmt, n, views, minutes=None, age=8):
    pub = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=age)).isoformat()
    return [{"published": pub, "arms": {"format": fmt}, "views": views, "minutes": minutes} for _ in range(n)]


def test_verdict():
    assert "waiting" in "\n".join(watchtime.format_verdict(rows("longform", 4, 10) + rows("longform_native", 3, 50)))
    young = rows("longform", 4, 10) + rows("longform_native", 4, 50, age=2)
    assert "waiting" in "\n".join(watchtime.format_verdict(young))
    v = "\n".join(watchtime.format_verdict(rows("longform", 4, 100, 50) + rows("longform_native", 4, 50, 300)))
    assert "NATIVE wins" in v and "watch min" in v and "pause longform.yml" in v
    v = "\n".join(watchtime.format_verdict(rows("longform", 4, 100) + rows("longform_native", 4, 50)))
    assert "COMPILATION wins" in v and "(views)" in v


def test_report_section_with_watch():
    pub = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=9)).isoformat()
    vids = [{"id": f"V{i}", "published": pub, "arms": {"format": f}} for i, f in enumerate(["longform"] * 4 + ["longform_native"] * 4)]
    stats = {v["id"]: {"title": "t", "views": 10, "likes": 0, "comments": 0} for v in vids}
    watch = {v["id"]: {"minutes": 30.0 if i < 4 else 90.0, "subs": 0 if i < 4 else 1} for i, v in enumerate(vids)}
    out = "\n".join(report.channel_section("quiz_long", vids, stats, {}, dt.date.today().isoformat(), watch))
    assert "Avg watch min" in out and "| format | longform_native | 4 | 10 | 90 | 100.0 |" in out and "NATIVE wins" in out
    assert "Watch time: 8.0 h" in out and "Subscribers gained from these videos: 4 (50.0 per 1k views)" in out
    out = "\n".join(report.channel_section("facts", vids, stats, {}, dt.date.today().isoformat()))
    assert "| 10 | - | - |" in out and "Compilation" not in out


def test_retention_columns_and_snap():
    pub = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).isoformat()
    vids = [{"id": f"S{i}", "published": pub, "arms": {"voice": "a" if i < 3 else "b"}} for i in range(6)]
    stats = {v["id"]: {"title": "t", "views": 100 * (i + 1), "likes": 1, "comments": 0} for i, v in enumerate(vids)}
    # fake Analytics rows as watchtime.per_video returns them; S5 has no retention fields (fails soft to "-")
    watch = {v["id"]: {"minutes": 5.0, "avg_s": 10.0 + i, "avg_pct": 50.0 + 10 * i, "subs": 0} for i, v in enumerate(vids[:5])}
    watch["S5"] = {"minutes": 5.0}
    out = "\n".join(report.channel_section("facts", vids, stats, {}, dt.date.today().isoformat(), watch))
    assert "| Views | Likes | Avg % viewed | Avg s | Title | Arms |" in out
    assert "| 500 | 1 | 90% | 14 |" in out and "| 600 | 1 | - | - |" in out  # Best 5 rows
    assert "Avg % viewed | Avg s |" in out.split("Per arm")[1]
    assert "| voice | a | 3 | 200 | 5 | 0.0 | 60% | 11 |" in out and "| voice | b | 3 | 500 | 5 | 0.0 | 85% | 14 |" in out
    assert report.retention_snap(watch) == {f"S{i}": {"avg_s": 10.0 + i, "avg_pct": 50.0 + 10 * i} for i in range(5)}
    assert report.retention_snap(None) == {}
