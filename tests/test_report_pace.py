"""report.py YPP pace, long-form cadence, queue runway and duds. Fake numbers only, no network."""
import sys, json, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import report

UTC = dt.timezone.utc
TODAY = dt.date(2026, 12, 19)
NOW = dt.datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
DAYS_LEFT = (report.LAUNCH - TODAY).days  # 204


def vid(i, days_ago=0, hours_ago=0, **kw):
    return {"id": i, "published": (NOW - dt.timedelta(days=days_ago, hours=hours_ago)).isoformat(), **kw}


def test_required_and_projected_math():
    p = report.ypp_pace(1880.0, 840.0, 100, TODAY, [vid("L", 40)], NOW)
    assert p["req_per_day"] == round((8000 - 1880) / DAYS_LEFT, 2) == 30.0
    assert p["rate"] == 30.0 and p["status"] == "on track" and not p["off_track"]
    assert p["projected"] == TODAY + dt.timedelta(days=204) and p["projected_txt"] == "2027-07-11"
    slow = report.ypp_pace(1000.0, 280.0, 100, TODAY, [vid("L", 40)], NOW)  # 10 h/day: 700 days to go
    assert slow["projected"] == TODAY + dt.timedelta(days=700) and slow["projected_txt"].startswith("not reached by launch")
    assert report.ypp_pace(8000.0, 0.0, 1000, TODAY, [vid("L", 40)], NOW)["req_per_day"] == 0
    assert report.projected_date(10, 0, TODAY) is None and report.projected_date(0, 0, TODAY) == TODAY


def test_off_track_threshold():
    req = (8000 - 0) / DAYS_LEFT
    under = report.ypp_pace(0.0, 28 * req * 0.69, 0, TODAY, [vid("L", 40)], NOW)
    over = report.ypp_pace(0.0, 28 * req * 0.71, 0, TODAY, [vid("L", 40)], NOW)
    assert under["off_track"] and under["status"] == "OFF TRACK"
    assert not over["off_track"] and over["status"] == "on track"
    blk, head, rec = report.ypp_block("quiz", {"h365": 50.0, "h28": 28.0, "subs": 40}, {}, TODAY.isoformat(), [vid("L", 40)], {}, NOW)
    assert head.startswith("OFF TRACK: quiz at 1.00 h/day, needs ") and rec["subs"] == 40 and rec["h28"] == 28.0
    assert any("OFF TRACK" in l for l in blk)


def test_waiting_for_data():
    p = report.ypp_pace(0.0, 0.0, 12, TODAY, [vid("L", 10)], NOW)  # zero data, newest long-form only 10 days old
    assert p["waiting"] and not p["off_track"] and p["status"] == "pace: waiting for data" and p["projected_txt"] == "no data yet"
    assert report.ypp_pace(0.0, 0.0, 12, TODAY, [], NOW)["waiting"]
    assert report.ypp_pace(0.0, 0.0, 12, TODAY, [vid("L", 30)], NOW)["off_track"]  # 28+ days old and still 0: flag
    none = report.ypp_pace(None, None, None, TODAY, [], NOW)
    assert not none["off_track"] and "no Analytics data" in none["status"]
    blk, head, rec = report.ypp_block("facts", {}, {}, TODAY.isoformat(), [], {}, NOW)
    assert "facts:" in head and "OFF TRACK" not in head and rec == {"subs": None, "h365": None, "h28": None, "req_per_day": rec["req_per_day"]}


def test_subs_pace_from_history():
    hist = {"2026-11-21": {"_ypp_quiz": {"subs": 20}}, "2026-12-01": {"_ypp_quiz": {"subs": 30}}, "2026-12-18": {"quiz": {}}}
    rate, days = report.subs_rate(hist, "quiz", TODAY, 76)
    assert days == 28 and abs(rate - 2.0) < 1e-9
    assert report.subs_rate({}, "quiz", TODAY, 76) == (None, 0)
    blk, _, _ = report.ypp_block("quiz", {"h365": 0.0, "h28": 0.0, "subs": 76}, hist, TODAY.isoformat(), [], {}, NOW)
    assert any("76 of 1,000" in l and "+2.0/day over 28 d" in l for l in blk)


def test_arm_watch_lines():
    lv = [vid("A", 9, arms={"format": "longform"}), vid("B", 9, arms={"format": "longform_native", "lq_len": "12"}),
          vid("C", 9, arms={"format": "longform_native", "lq_len": "20"})]
    out = "\n".join(report.arm_watch_lines(lv, {"A": 60, "B": 120, "C": 240}))
    assert "native 6.0 h (2 videos)" in out and "compilation 1.0 h (1 videos)" in out and "lq_len: 20 4.0 h" in out
    assert "no per-video" in report.arm_watch_lines(lv, {})[0]


def test_cadence_counts(tmp_path):
    wf = tmp_path / "wf"; wf.mkdir()
    (wf / "longform-quiz.yml").write_text('on:\n  schedule: [{cron: "0 14 * * 6"}, {cron: "0 14 * * 3"}]\n# cron: "0 1 * * *"\n')
    (wf / "longform.yml").write_text('on:\n  schedule: [{cron: "23 16 * * 0"}]\n')
    (wf / "longform-facts.yml").write_text("on:\n  schedule: [{cron: '47 13 * * 3,6'}]\n")
    (wf / "longform-explained.yml").write_text('on:\n  schedule: [{cron: "17 14 * * 0"}, {cron: "17 14 * * 4"}]\n')
    (wf / "longform-sleep.yml").write_text('on:\n  schedule: [{cron: "23 15 2 * *"}]\n')
    q, f = tmp_path / "q.json", tmp_path / "f.json"
    q.write_text(json.dumps([vid("Q1", 2, arms={"format": "longform_native"}), vid("Q2", 3, arms={"format": "longform"}),
                             vid("Q3", 9, arms={"format": "longform_native"})]))
    f.write_text(json.dumps([vid("F1", 1, arms={"format": "longform_explained"}), vid("F2", 2, arms={"format": "longform_facts"}),
                             vid("F3", 4)]))
    out = "\n".join(report.cadence_section(NOW, wf, {"quiz": q, "facts": f}, last_run=lambda w: "-", created=lambda w: None))
    assert "| longform-quiz.yml | quiz | 2 | 1 | - | 2026-12-17 |" in out
    assert "| longform.yml | quiz | 1 | 1 | - | 2026-12-16 |" in out
    assert "| longform-facts.yml | facts | 2 | 1 | - | 2026-12-17 |" in out
    assert "| longform-explained.yml | facts | 2 | 1 | - | 2026-12-18 |" in out
    assert "| longform-sleep.yml | facts | 0 | 0 | - | - |" in out
    assert "| (unattributed) | facts | - | 1 | - | - |" in out
    assert "Plan quiz: 2/week · scheduled 3 · uploaded 2" in out and "uploaded 2 SHORT" not in out  # Sunday compilation paused
    assert "Plan facts: 3/week · scheduled 4 · uploaded 3" in out and "uploaded 3 SHORT" not in out
    assert report.cron_fires("0 14 * * 6", NOW - dt.timedelta(days=7), NOW) == 1


def test_compilations_without_schedule_are_not_flagged(tmp_path):
    """Real workflow files, a week with only the planned native uploads: the recut compilations show 0 scheduled and nothing is SHORT."""
    now = dt.datetime(2027, 1, 4, 6, 0, tzinfo=UTC)
    up = lambda i, d, f: {"id": i, "published": (now - dt.timedelta(days=d)).isoformat(), "arms": {"format": f}}
    q, f = tmp_path / "q.json", tmp_path / "f.json"
    q.write_text(json.dumps([up("Q1", 2, "longform_native"), up("Q2", 5, "longform_native")]))
    f.write_text(json.dumps([up("E1", 1, "longform_explained"), up("E2", 4, "longform_scene"), up("S1", 3, "longform_sleep"), up("S2", 6, "longform_sleep")]))
    out = "\n".join(report.cadence_section(now, None, {"quiz": q, "facts": f}, last_run=lambda w: "-", created=lambda w: None))
    assert "| longform.yml | quiz | 0 | 0 |" in out and "| longform-facts.yml | facts | 0 | 0 |" in out
    assert "Plan quiz: 2/week · scheduled 2 · uploaded 2" in out and f"Plan facts: {report.PLAN_WEEK['facts']}/week · scheduled 4 · uploaded 4" in out  # explained Sun + Thu, sleep Tue + Fri
    assert "SHORT" not in out


def test_cadence_clamps_to_workflow_created_and_ignores_future(tmp_path):
    wf = tmp_path / "wf"; wf.mkdir()
    (wf / "longform-facts.yml").write_text("on:\n  schedule: [{cron: '47 13 * * 3,6'}]\n")  # Sat 12-12 + Wed 12-16 in the window
    (wf / "longform-sleep.yml").write_text('on:\n  schedule: [{cron: "23 15 * * 5"}]\n')  # Fri 12-18
    f = tmp_path / "f.json"
    f.write_text(json.dumps([vid("F1", 2, arms={"format": "longform_facts"}), vid("FUT", -1, arms={"format": "longform_facts"}),
                             vid("S0", 20, arms={"format": "longform_sleep"})]))
    born = {"longform-facts.yml": NOW - dt.timedelta(days=4), "longform-sleep.yml": NOW - dt.timedelta(days=40)}
    out = "\n".join(report.cadence_section(NOW, wf, {"quiz": tmp_path / "none.json", "facts": f},
                                           last_run=lambda w: "-", created=lambda w: born.get(w)))
    assert "| longform-facts.yml | facts | 1 | 1 | - | 2026-12-17 |" in out  # only Wed 12-16 is after created_at; FUT not counted
    assert "| longform-sleep.yml | facts | 1 | 0 | - | 2026-11-29 |" in out
    def boom(w): raise OSError("api down")
    out = "\n".join(report.cadence_section(NOW, wf, {"facts": f}, last_run=lambda w: "-", created=boom))
    assert "| longform-facts.yml | facts | 2 | 1 |" in out  # fail soft: no clamp


def test_last_real_run_skips_push_and_branches():
    runs = [{"event": "push", "conclusion": "success", "created_at": "2026-12-20T09:00:00Z", "head_branch": "main"},
            {"event": "schedule", "conclusion": "failure", "created_at": "2026-12-19T13:00:00Z", "head_branch": "main"},
            {"event": "workflow_dispatch", "conclusion": "success", "created_at": "2026-12-19T18:00:00Z", "head_branch": "main"},
            {"event": "workflow_dispatch", "conclusion": "success", "created_at": "2026-12-20T10:00:00Z", "head_branch": "ws/x"}]
    assert report.last_real_run(runs) == "success 2026-12-19"
    assert report.last_real_run(runs[:1]) == "no runs"


def test_upload_problems_section():
    items = [("quiz_long", "A", "ok", {"upload": "processed", "title": "ok"}),
             ("facts_long", "B", "x", {"upload": "rejected", "reason": "duplicate", "title": "Dup"}),
             ("quiz", "C", "gone", None), ("facts", "D", "?", {"upload": None})]
    out = "\n".join(report.upload_problems_section(items))
    assert "## Upload problems" in out and "| facts_long | [B](https://youtube.com/watch?v=B) | rejected | duplicate | Dup |" in out
    assert "| quiz | [C](https://youtube.com/watch?v=C) | not returned (deleted or private) |" in out
    assert "[A]" not in out and "[D]" not in out
    assert "All 1 long-form uploads and duds are processed" in "\n".join(report.upload_problems_section(items[:1]))


def test_fetch_requests_status_and_keeps_reason(monkeypatch):
    seen = {}
    class R:
        def json(self):
            return {"items": [{"id": "A", "snippet": {"title": "T"}, "statistics": {"viewCount": "5"},
                               "status": {"uploadStatus": "rejected", "rejectionReason": "copyright"}}]}
    def get(url, params=None, headers=None, timeout=None): seen.update(params); return R()
    monkeypatch.setattr(report.requests, "get", get)
    out = report.fetch(["A"], None, "k")
    assert seen["part"] == "statistics,snippet,status,contentDetails"
    assert out["A"]["upload"] == "rejected" and out["A"]["reason"] == "copyright" and out["A"]["views"] == 5


def test_runway(tmp_path):
    sd = tmp_path / "scripts"
    for d, n in (("facts/queue", 10), ("facts/parked", 3), ("longform_explained/queue", 18)):
        (sd / d).mkdir(parents=True)
        for i in range(n): (sd / d / f"{i}.json").write_text("{}")
    wf = tmp_path / "wf"; wf.mkdir()
    (wf / "longform-explained.yml").write_text('schedule: [{cron: "17 14 * * 0"}, {cron: "17 14 * * 4"}]\n')
    lines, low = report.runway(sd, wf)
    assert "facts queue 10 (5 days at 2 Shorts/day) LOW" in lines[0] and "facts parked 3" in lines[0]
    assert "explained queue 18 (63 days at 2/week)" in lines[0] and "explained queue 18 (63 days at 2/week) LOW" not in lines[0]
    assert low == ["LOW: facts queue 10 scripts = 5 days"]


def test_duds():
    vids = [vid("D1", 2, title="Geo", fp={"title_pattern": "geo|L2", "hook_layout": "h", "voice": "v"}, arms={"format": "trivia"}),
            vid("D2", 0, hours_ago=13, title="x"), vid("YOUNG", 0, hours_ago=3), vid("OK", 3),
            vid("V24", 1, views_24h=5), vid("OLD", 9), vid("OLDOK", 10), vid("UNKNOWN", 2)]
    views = {"D1": 0, "D2": 3, "YOUNG": 0, "OK": 500, "V24": 900, "OLD": 1, "OLDOK": 50}
    ids = {d["id"] for d in report.find_duds(vids, views, NOW)}
    assert ids == {"D1", "D2", "V24", "OLD"}
    assert report.dud_rate(vids, views, NOW, 0, 7) == (3, 4)
    assert report.dud_rate(vids, views, NOW, 7, 14) == (1, 2)
    out = "\n".join(report.duds_section({"quiz": (vids, views)}, NOW))
    assert "**quiz**: 4 duds · dud rate this week 3/4 (75%) vs last week 1/2 (50%)" in out
    assert "| [D1](https://youtube.com/shorts/D1) | 0 | 2 d | Geo | geo/L2 | h | v | trivia | - |" in out
    assert "YOUNG" not in out


def test_latest_views_and_watch_fallback():
    hist = {"2026-12-18": {"quiz": {"A": 3}, "_watch_quiz_long": {"L": 12.5}}, "2026-12-19": {"facts": {}}}
    assert report.latest_views(hist, "quiz") == {"A": 3} and report.latest_views(hist, "quiz", {"A": 9}) == {"A": 9}
    assert report.latest_watch(hist, "quiz_long") == {"L": 12.5}
    assert report.latest_watch(hist, "quiz_long", {"L": {"minutes": 1.0}}) == {"L": 1.0}
