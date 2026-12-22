"""reach.py: Analytics accepted / refused with job fallback / no token / empty report, report rendering, retitle guard. No network.

The two refusals are the real answers of 2026-12-22 (project number replaced). The accepted Analytics rows and the CSV are
made up in the documented shape: no real one had been seen yet."""
import datetime as dt, json, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import reach, report, funnel

TODAY = dt.date(2027, 2, 1)
NOW = dt.datetime(2027, 2, 1, 12, tzinfo=dt.timezone.utc)
REFUSED = {"error": {"code": 400, "message": "The query is not supported. Check the documentation at https://developers.google.com/youtube/analytics/v2/available_reports for a list of supported queries.",
                     "errors": [{"reason": "badRequest"}]}}
LINK = "https://console.developers.google.com/apis/api/youtubereporting.googleapis.com/overview?project=123"
DISABLED = {"error": {"code": 403, "status": "PERMISSION_DENIED", "message": "YouTube Reporting API has not been used in project 123 before or it is disabled. "
                      f"Enable it by visiting {LINK} then retry. If you enabled this API recently, wait a few minutes for the action to propagate to our systems and retry."}}
SCOPE = {"error": {"code": 403, "message": "Request had insufficient authentication scopes.", "details": [{"reason": "ACCESS_TOKEN_SCOPE_INSUFFICIENT"}]}}
HEAD = "date,channel_id,video_id,video_thumbnail_impressions,video_thumbnail_impressions_ctr\n"


class Resp:
    def __init__(s, d, code=200): s.d, s.status_code, s.text = d, code, d if isinstance(d, str) else json.dumps(d)
    def json(s): return json.loads(s.text)


def vid(i, age): return {"id": i, "published": (NOW - dt.timedelta(days=age)).isoformat()}


class Google:
    """Fake of both APIs. reports: [(day, csv)] of the basic job."""
    def __init__(s, monkeypatch, analytics=REFUSED, reporting=None, reports=(), jobs=(), offered=("channel_reach_basic_a1", "channel_basic_a3")):
        s.analytics, s.reporting, s.reports, s.jobs, s.offered, s.posts, s.downloads = analytics, reporting, list(reports), list(jobs), offered, [], 0
        monkeypatch.setattr(reach.requests, "request", s.request); monkeypatch.setattr(reach.requests, "get", s.get)
    def request(s, method, url, headers=None, timeout=None, params=None, json=None):
        if "youtubeanalytics" in url:
            r = s.analytics(params) if callable(s.analytics) else s.analytics
            return Resp(r, r["error"]["code"] if "error" in r else 200)
        if s.reporting: return Resp(s.reporting, s.reporting["error"]["code"])
        if url.endswith("reportTypes"): return Resp({"reportTypes": [{"id": t} for t in s.offered]})
        if url.endswith("/reports"):
            return Resp({"reports": [{"id": f"r{d}", "startTime": f"{d}T08:00:00Z", "createTime": f"{d}T20:00:00Z", "downloadUrl": f"dl/{d}"} for d, _ in s.reports]} if s.reports else {})
        if method == "POST":
            s.posts.append(json["reportTypeId"]); j = {"id": "job-" + json["reportTypeId"], "reportTypeId": json["reportTypeId"], "createTime": "2027-02-01T00:00:00Z"}
            s.jobs.append(j); return Resp(j)
        return Resp({"jobs": s.jobs} if s.jobs else {})
    def get(s, url, headers=None, timeout=None):
        s.downloads += 1
        return Resp(dict(s.reports)[url[3:]])


def render(data, *vids, title="T"):
    rows = [{**v, "title": title, "views": 5, "avg_s": 90.0, "avg_pct": 12.0} for v in vids]
    return "\n".join(report.longform_section(rows, data, NOW))


def no_verdict(txt): return not any(f": {v} (" in txt for v in ("not shown", "shown but not clicked", "clicked"))


def test_metric_accepted(monkeypatch, tmp_path):
    def rows(params):
        assert params["dimensions"] == "day"
        i, d = params["filters"][7:], dt.date.fromisoformat(params["startDate"])
        n, c = {"LOW": (10, 5.0), "SEEN": (100, 1.0), "HIT": (100, 6.0)}[i]
        return {"rows": [[(d + dt.timedelta(days=k)).isoformat(), n, c] for k in range(8)]}
    g = Google(monkeypatch, analytics=rows)
    vids = [vid("LOW", 12), vid("SEEN", 12), vid("HIT", 12)]
    d = reach.update("quiz", "tok", vids, today=TODAY, state=tmp_path)
    assert d["source"] == "YouTube Analytics API" and not g.posts and json.loads((tmp_path / "reach_quiz.json").read_text()) == d
    out = render(d, *vids)
    assert "| 5 | 80 | 5.0% | 1.5 | 12% | 12 |" in out
    assert "day 7: not shown (80 impressions, 5.0% clicked)" in out and "day 7: shown but not clicked (800 impressions, 1.0% clicked)" in out
    assert "day 7: clicked (800 impressions, 6.0% clicked)" in out and "our own guesses" in out and "day 28" not in out


def test_refused_falls_back_to_jobs_and_downloads_once(monkeypatch, tmp_path, capsys):
    v = vid("L", 9)
    days = [(TODAY - dt.timedelta(days=9 - i)).isoformat() for i in range(9)]
    reps = [(d, HEAD + f"{d.replace('-', '')},UC1,L,50,4.0\n{d.replace('-', '')},UC1,SHORT,7,0\n") for d in days]
    g = Google(monkeypatch, reports=reps)
    d = reach.update("facts", "tok", [v], today=TODAY, state=tmp_path)
    assert g.posts == ["channel_reach_basic_a1"]  # combined is not offered here
    assert json.loads((tmp_path / "reach_jobs.json").read_text())["facts"]["channel_reach_basic_a1"]["id"] == "job-channel_reach_basic_a1"
    assert d["status"]["analytics"].startswith("refused, not_supported (HTTP 400): The query is not supported") and "9 new downloaded" in d["status"]["reporting"]
    assert reach.totals(d, "L", v["published"], 7) == {"impressions": 400, "ctr": pytest.approx(0.04), "complete": True}
    assert "day 7: clicked (400 impressions, 4.0% clicked)" in render(d, v)
    reach.update("facts", "tok", [v], today=TODAY, state=tmp_path)
    assert g.downloads == 9 and len(g.posts) == 1  # second run: same job, nothing downloaded twice
    # a later backfill of one day replaces that day
    g.reports.append((days[0] + "x", reps[0][1].replace(",50,", ",60,")))
    d2 = reach.update("facts", "tok", [v], today=TODAY, state=tmp_path)
    assert d2["days"]["L"][days[0]] == [60, 240.0]


def test_combined_report_kept_per_source(monkeypatch, tmp_path):
    g = Google(monkeypatch, offered=reach.JOB_TYPES)
    day = "2027-01-30"
    csvs = {"job-channel_reach_basic_a1": HEAD + "20270130,UC1,L,30,10\n",
            "job-channel_reach_combined_a1": "date,channel_id,video_id,traffic_source_type,traffic_source_detail,operating_system,device_type,video_thumbnail_impressions,video_thumbnail_impressions_ctr\n"
                                             "20270130,UC1,L,3,,1,1,10,10\n20270130,UC1,L,3,,2,1,5,0\n20270130,UC1,L,5,x,2,1,15,10\n20270130,UC1,S,5,x,2,1,15,10\n"}
    real = g.request
    def request(method, url, **k):
        if url.endswith("/reports"):
            job = url.split("/")[-2]
            return Resp({"reports": [{"id": "r-" + job, "startTime": day + "T08:00:00Z", "createTime": day, "downloadUrl": job}]})
        return real(method, url, **k)
    monkeypatch.setattr(reach.requests, "request", request); monkeypatch.setattr(reach.requests, "get", lambda url, **k: Resp(csvs[url]))
    d = reach.update("quiz", "tok", [vid("L", 5)], ["S"], today=TODAY, state=tmp_path)
    assert d["days"] == {"L": {day: [30, 300.0]}} and d["sources"] == {"L": {day: {"3": [15, 100.0], "5": [15, 150.0]}}}
    assert set(json.loads((tmp_path / "reach_jobs.json").read_text())["quiz"]) == set(reach.JOB_TYPES)


def test_api_not_enabled_prints_link(monkeypatch, tmp_path, capsys):
    Google(monkeypatch, reporting=DISABLED)
    v = vid("L", 30)
    d = reach.update("quiz", "tok", [v], today=TODAY, state=tmp_path)
    assert f"JACOB: click Enable on this page once (quiz channel): {LINK}\n" in capsys.readouterr().out
    out = render(d, v)
    assert "- Reporting API: refused, API not enabled (HTTP 403), enable it here: " + LINK + "\n" in out
    assert "day 7: no impressions data, so no verdict." in out and "day 28: no impressions data, so no verdict." in out and no_verdict(out)


def test_scope_and_crash_fail_soft(monkeypatch, tmp_path):
    Google(monkeypatch, analytics=SCOPE, reporting=SCOPE)
    d = reach.update("quiz", "tok", [vid("L", 8)], today=TODAY, state=tmp_path)
    assert d["status"]["analytics"].startswith("refused, scope") and d["status"]["reporting"].startswith("refused, scope")
    def boom(*a, **k): raise OSError("down")
    monkeypatch.setattr(reach.requests, "request", boom)
    assert reach.update("quiz", "tok", [vid("L", 8)], today=TODAY, state=tmp_path)["status"]["analytics"] == "failed, OSError"


def test_no_token(monkeypatch, tmp_path):
    g = Google(monkeypatch); v = vid("L", 8)
    d = reach.update("quiz", None, [v], today=TODAY, state=tmp_path)
    out = render(d, v)
    assert not g.posts and "- Analytics API: no token" in out and "| 5 | - | - | 1.5 | 12% | 8 |" in out and no_verdict(out)


@pytest.mark.parametrize("reports", [[], [((TODAY - dt.timedelta(days=9 - i)).isoformat(), HEAD) for i in range(9)]])
def test_empty_report(monkeypatch, tmp_path, reports):
    Google(monkeypatch, analytics={"rows": []}, reports=reports); v = vid("L", 9)
    d = reach.update("quiz", "tok", [v], today=TODAY, state=tmp_path)
    assert d["status"]["reporting"].startswith("ok, 1 jobs") and reach.totals(d, "L", v["published"]) is None
    out = render(d, v)
    assert "no impressions data, so no verdict" in out and no_verdict(out)


def test_incomplete_days_give_no_verdict():
    v = vid("L", 9)
    d = {"days": {"L": {"2027-01-29": [40, 0.0]}}, "covered": ["2027-01-29", "2027-01-31"]}
    out = render(d, v)
    assert "| 5 | 40+ | 0.0% |" in out and "incomplete for these days, so no verdict" in out and no_verdict(out)
    late = render({**d, "covered": ["2027-01-29"]}, v)  # published 01-23, so day 7 ends 01-30: not in yet
    assert "day 7: impressions only run to 2027-01-29 so far, so no verdict yet." in late and no_verdict(late)
    assert "No long-form is 7 days old yet" in render(d, vid("L", 3))


def test_ctr_scale():
    f = lambda *xs: {"days": {"A": {str(i): list(x) for i, x in enumerate(xs)}}}
    assert reach.ctr_scale(f([100, 400.0])) == 100    # 4.0 = 4%
    assert reach.ctr_scale(f([1000, 500.0])) == 100   # 0.5 = 0.5%, not 50%
    assert reach.ctr_scale(f([100, 4.0])) == 1        # 0.04 = 4%
    assert reach.ctr_scale({}) == 1
    assert reach.ctr_scale(f([1000, 200.0], [500, 0.0])) == 100  # 0.2 = 0.2% (2 clicks), a low rate
    assert reach.ctr_scale(f([1000, 200.0], [40, 1.0])) == 1     # the 1-click day shows these are fractions: 20%


def test_low_percentage_is_not_clicked():
    cov = [(TODAY - dt.timedelta(days=i)).isoformat() for i in range(10)]
    for w, txt in ((200.0, "shown but not clicked (1,000 impressions, 0.2% clicked)"), (1990.0, "shown but not clicked (1,000 impressions, 1.9% clicked)"),
                   (2000.0, "clicked (1,000 impressions, 2.0% clicked)")):
        out = render({"covered": cov, "days": {"L": {cov[5]: [1000, w]}}}, vid("L", 9))
        assert "day 7: " + txt in out


def test_zero_impressions_is_not_shown():
    """No rows on covered days while another video has rows: 0 impressions, not unknown."""
    cov = [(TODAY - dt.timedelta(days=i)).isoformat() for i in range(40)]
    v, d = vid("L", 34), {"covered": cov, "days": {"OTHER": {cov[20]: [300, 9.0]}}}
    out = render(d, v)
    assert "day 28: not shown (0 impressions, 0.0% clicked)" in out and "| 5 | 0 | - |" in out
    assert not reach.retitle_ok(v, d, NOW)
    gap = {**d, "covered": cov[:20] + cov[21:]}  # one day missing: unknown again
    assert reach.totals(gap, "L", v["published"]) is None and reach.retitle_ok(v, gap, NOW)
    assert reach.totals({"covered": cov}, "L", v["published"]) is None  # the reports themselves are empty


def test_retitle_guard():
    cov = [(TODAY - dt.timedelta(days=i)).isoformat() for i in range(40)]
    d = lambda n: {"covered": cov, "days": {"L": {"2027-01-31": [n, 1.0]}}}
    assert not reach.retitle_ok(vid("L", 10), {}, NOW) and reach.retitle_ok(vid("L", 28), {}, NOW)
    assert not reach.retitle_ok(vid("L", 35), d(199), NOW) and reach.retitle_ok(vid("L", 10), d(200), NOW)
    partial = {"covered": cov[:2], "days": {"L": {"2027-01-31": [50, 1.0]}}}  # early days missing: impressions count as unknown
    assert not reach.retitle_ok(vid("L", 10), partial, NOW) and reach.retitle_ok(vid("L", 30), partial, NOW)


def test_funnel_retitle_respects_guard(monkeypatch, tmp_path):
    monkeypatch.setattr(funnel, "VDIR", tmp_path)
    (tmp_path / "videos_quiz_long.json").write_text(json.dumps([{**vid("L", 10), "title": "a", "alt_title": "b"}]))
    class NoCalls:
        def videos(s): raise AssertionError("no API call when nothing may be swapped")
    assert funnel.retitle("quiz", NoCalls(), now=NOW) == 0
    assert "retitled" not in (tmp_path / "videos_quiz_long.json").read_text()
