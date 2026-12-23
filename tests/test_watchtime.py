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
    vids = [{"id": f"V{i}", "published": pub, "arms": {"format": f}} for i, f in enumerate(["longform"] * 8 + ["longform_native"] * 8)]
    stats = {v["id"]: {"title": "t", "views": 10, "likes": 0, "comments": 0} for v in vids}
    watch = {v["id"]: {"minutes": 30.0 if i < 8 else 90.0, "subs": 0 if i < 8 else 1} for i, v in enumerate(vids)}
    out = "\n".join(report.channel_section("quiz_long", vids, stats, {}, dt.date.today().isoformat(), watch))
    assert "Avg watch min" in out and "| format | longform_native | 8 | 10 | 90 | 100.0 |" in out and "NATIVE wins" in out
    assert "Watch time: 16.0 h" in out and "Subscribers gained from these videos: 8 (50.0 per 1k views)" in out
    out = "\n".join(report.channel_section("facts", vids, stats, {}, dt.date.today().isoformat()))
    assert "| 10 | - | - |" in out and "Compilation" not in out


def shorts(n_a=8, n_b=8, extra=None):
    pub = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).isoformat()
    vids = [{"id": f"S{i}", "published": pub, "arms": {"voice": "a" if i < n_a else "b", **(extra or {}).get(i, {})}} for i in range(n_a + n_b)]
    return vids, {v["id"]: {"title": "t", "views": 100 * (i + 1), "likes": 1, "comments": 0} for i, v in enumerate(vids)}


def test_retention_columns_and_snap():
    vids, stats = shorts()
    # fake Analytics rows as watchtime.per_video returns them; S15 has no retention fields (fails soft to "-")
    watch = {v["id"]: {"minutes": 5.0, "avg_s": 10.0 + i, "avg_pct": 50.0 + i, "subs": 0} for i, v in enumerate(vids[:15])}
    watch["S15"] = {"minutes": 5.0}
    out = "\n".join(report.channel_section("facts", vids, stats, {}, dt.date.today().isoformat(), watch))
    assert "| Views | Likes | Avg % viewed | Avg s | Engaged | Title | Arms |" in out
    assert "| 1,500 | 1 | 64% | 24 | - |" in out and "| 1,600 | 1 | - | - | - |" in out  # Best 5 rows
    assert "Avg % viewed | Avg s | Engaged |" in out.split("Per arm")[1]
    assert "| voice | a | 8 | 450 | 5 | 0.0 | 54% | 14 | - |" in out and "| voice | b | 8 | 1,250 | 5 | 0.0 | 61% | 21 | - |" in out
    assert report.retention_snap(watch) == {f"S{i}": {"avg_s": 10.0 + i, "avg_pct": 50.0 + i} for i in range(15)}
    assert report.retention_snap(None) == {}


def test_engaged_separate_call_and_refusal(monkeypatch, capsys):
    calls = []
    def get(url, params=None, **k):
        calls.append(params["metrics"])
        if "engagedViews" in params["metrics"]:
            return Resp({"error": {"message": "Unknown identifier (engagedViews)"}}) if refuse else Resp({"rows": [["A", 40, 100], ["B", 0, 0]]})
        return Resp({"rows": [["A", 120, 300, 40.5, 3]]})
    monkeypatch.setattr(watchtime.requests, "get", get)
    refuse = False
    assert watchtime.engaged(["A", "B"], "tok") == {"A": {"engaged": 40, "views": 100, "share": 0.4}}
    refuse = True
    assert watchtime.engaged(["A"], "tok") == {} and "engagedViews unavailable: Unknown identifier" in capsys.readouterr().out
    assert watchtime.per_video(["A"], "tok")["A"]["minutes"] == 120.0  # old call still works
    assert calls.count("engagedViews,views") == 2 and not any("engagedViews" in c and "Watched" in c for c in calls)
    assert watchtime.engaged(["A"], None) == {} == watchtime.engaged([], "tok")


def test_engaged_columns():
    vids, stats = shorts()
    eng = {f"S{i}": {"engaged": 40, "views": 100, "share": 0.4 if i < 8 else 0.6} for i in range(16)}
    out = "\n".join(report.channel_section("quiz", vids, stats, {}, dt.date.today().isoformat(), {}, eng))
    assert "Engaged share: 40% of views (16 videos)" in out
    assert "| 1,600 | 1 | - | - | 60% |" in out and "| voice | a | 8 | 450 | - | - | - | - | 40% |" in out


def test_small_arms_hidden_and_counted():
    vids, stats = shorts(8, 7, {0: {"x": "1"}, 1: {"x": "2"}})
    out = "\n".join(report.channel_section("quiz", vids, stats, {}, dt.date.today().isoformat()))
    assert "| voice | a | 8 |" in out and "| voice | b |" not in out and "| x |" not in out
    assert "3 rows with fewer than 8 videos hidden" in out
    vids, stats = shorts(3, 0)
    out = "\n".join(report.channel_section("quiz", vids, stats, {}, dt.date.today().isoformat()))
    assert "| Dimension |" not in out and "1 rows with fewer than 8 videos hidden" in out
