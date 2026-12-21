"""Long-form traffic sources: watchtime.sources parses canned Analytics JSON, report.py renders + stores '_src_<ch>_long',
learn.py copies the mix onto records; 403 / no token = no section, no exception; long-form rows link to watch?v=."""
import sys, json, tempfile, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import watchtime, report, learn, hits


class Resp:
    def __init__(s, d): s.d = d
    def json(s): return s.d


DETAIL = {"YT_SEARCH": [["new years eve trivia", 3]], "EXT_URL": [["wnted.github.io", 2]], "SHORTS": [["S1", 5]]}


def fake_get(calls, channel_ok=True):
    def get(url, params, headers, timeout):
        calls.append(params)
        f = params.get("filters", "")
        if params["dimensions"] == "insightTrafficSourceType" and f.startswith("video=="):
            return Resp({"rows": [["SHORTS", 5, 20.5], ["YT_SEARCH", 3, 12], ["EXT_URL", 2, 8], ["SUBSCRIBER", 0, 0]]})
        if params["dimensions"] == "insightTrafficSourceDetail":
            return Resp({"rows": DETAIL.get(f.split("insightTrafficSourceType==")[1], [])})
        if f == "creatorContentType==VIDEO_ON_DEMAND":
            return Resp({"rows": [["SHORTS", 5, 20.5], ["YT_SEARCH", 3, 12], ["EXT_URL", 2, 8]]} if channel_ok
                        else {"error": {"code": 400, "message": "The query is not supported."}})
        raise AssertionError(params)
    return get


def test_sources_parse(monkeypatch):
    calls = []
    monkeypatch.setattr(watchtime.requests, "get", fake_get(calls))
    s = watchtime.sources(["L1"], "tok")
    assert s["channel_level"] and s["channel"]["SHORTS"] == {"views": 5, "minutes": 20.5}
    assert s["videos"]["L1"]["YT_SEARCH"]["views"] == 3 and s["detail"]["L1"]["YT_SEARCH"] == [["new years eve trivia", 3]]
    det = [c for c in calls if c["dimensions"] == "insightTrafficSourceDetail"]
    assert {c["filters"] for c in det} == {"video==L1;insightTrafficSourceType==" + t for t in ("SHORTS", "YT_SEARCH", "EXT_URL")}
    assert all(c["sort"] == "-views" and c["maxResults"] == 10 for c in det)  # SUBSCRIBER (0 views, not a detail type) skipped
    calls.clear(); monkeypatch.setattr(watchtime.requests, "get", fake_get(calls, channel_ok=False))
    s = watchtime.sources([f"V{i}" for i in range(15)] + ["L1"], "tok")  # channel query rejected -> per-video sum, max 10 videos
    assert not s["channel_level"] and len(s["videos"]) == 10 and "L1" in s["videos"] and s["channel"]["SHORTS"]["views"] == 50
    monkeypatch.setattr(watchtime.requests, "get", lambda *a, **k: Resp({"error": {"code": 403, "message": "Forbidden"}}))
    assert watchtime.sources(["L1"], "tok") == {} and watchtime.sources(["L1"], None) == {} and watchtime.sources([], "tok") == {}


def test_traffic_section_and_url(monkeypatch):
    monkeypatch.setattr(watchtime.requests, "get", fake_get([]))
    out = "\n".join(report.traffic_section("quiz_long", watchtime.sources(["L1"], "tok"), {"S1": "Shorts teaser"}))
    assert "**Long-form traffic (28 d)**" in out and "| Shorts feed | 5 | 20 | 50% |" in out and "| YouTube search | 3 | 12 | 30% |" in out
    assert "**Top YouTube search terms**" in out and "- new years eve trivia: 3 views" in out
    assert "[Shorts teaser](https://youtube.com/watch?v=S1): 5 views" in out
    assert "Shorts -> long-form: 5 views; external (site/Pinterest): 2 views" in out
    assert report.traffic_section("quiz_long", {}) == []
    assert report.video_url("quiz_long", {"id": "A"}) == "https://youtube.com/watch?v=A"
    assert report.video_url("quiz", {"id": "A", "arms": {"format": "longform_native"}}) == "https://youtube.com/watch?v=A"
    assert report.video_url("quiz", {"id": "A", "arms": {"format": "trivia"}}) == "https://youtube.com/shorts/A"
    pub = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).isoformat()
    vids = [{"id": "LL", "published": pub, "arms": {"format": "longform_native"}}]
    sec = "\n".join(report.channel_section("quiz_long", vids, {"LL": {"title": "t", "views": 1, "likes": 0, "comments": 0}}, {}, "x"))
    assert "(https://youtube.com/watch?v=LL)" in sec and "shorts/LL" not in sec


def run_main(monkeypatch, get, token="tok"):
    tmp = Path(tempfile.mkdtemp()); st = tmp / "state"; st.mkdir()
    pub = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)).isoformat()
    (st / "videos_quiz_long.json").write_text(json.dumps([{"id": "L1", "published": pub, "title": "NYE quiz", "arms": {"format": "longform_native"}},
                                                          {"id": "L0", "published": pub, "title": "gone", "arms": {}, "dead": True}]))
    (st / "videos.json").write_text(json.dumps([{"id": "S1", "published": pub, "title": "Shorts teaser", "arms": {}}]))
    monkeypatch.setattr(report, "STATE", st); monkeypatch.setattr(report, "HIST", st / "report_history.json")
    monkeypatch.setattr(report, "CHANNELS", ["quiz_long"]); monkeypatch.setattr(report, "LIVE", ())
    monkeypatch.setattr(report, "access_token", lambda ch: token)
    monkeypatch.setattr(report, "fetch", lambda ids, t, k: {"_via": "x", **{i: {"title": "NYE quiz", "views": 10, "likes": 0, "comments": 0} for i in ids}})
    monkeypatch.setattr(report, "cadence_section", lambda now=None: []); monkeypatch.setattr(report, "runway", lambda: ([], []))
    monkeypatch.setattr(report, "autothumbs_section", lambda ch, vids: [])
    monkeypatch.setattr(watchtime, "per_video", lambda ids, t: {})
    monkeypatch.setattr(watchtime.requests, "get", get)
    report.main()
    return st, (st / "report.md").read_text(), json.loads((st / "report_history.json").read_text())


def test_report_main_history_and_learn(monkeypatch):
    calls = []
    st, md, hist = run_main(monkeypatch, fake_get(calls))
    snap = hist[dt.date.today().isoformat()]
    assert snap["_src_quiz_long"]["videos"]["L1"]["SHORTS"]["views"] == 5
    assert not any("L0" in c.get("filters", "") for c in calls)  # dead record skipped
    assert "- new years eve trivia: 3 views" in md and "[Shorts teaser](https://youtube.com/watch?v=S1)" in md
    assert "(https://youtube.com/watch?v=L1)" in md
    # learn.py copies the mix onto the long-form record, reward unchanged
    monkeypatch.setattr(learn, "ROOT", st.parent); monkeypatch.setattr(hits, "HITS", st / "hits.json"); monkeypatch.setenv("YT_API_KEY", "x")
    monkeypatch.setattr(learn.requests, "get", lambda url, params, timeout: Resp({"items": [
        {"id": i, "statistics": {"viewCount": "10"}} for i in params["id"].split(",")]}))
    learn.update("quiz_long")
    got = {v["id"]: v for v in json.loads((st / "videos_quiz_long.json").read_text())}
    assert got["L1"]["src"] == {"SHORTS": 5, "YT_SEARCH": 3, "EXT_URL": 2, "SUBSCRIBER": 0}
    assert got["L1"]["reward"] == round(learn.reward(10), 3)


def test_report_main_403_and_no_token(monkeypatch):
    forbid = lambda *a, **k: Resp({"error": {"code": 403, "message": "Forbidden"}})
    _, md, hist = run_main(monkeypatch, forbid)
    assert "Long-form traffic" not in md and "_src_quiz_long" not in hist[dt.date.today().isoformat()]
    monkeypatch.setenv("YT_API_KEY", "k")
    _, md, hist = run_main(monkeypatch, forbid, token=None)
    assert "Long-form traffic" not in md


def test_channel_filter_and_shorts_links(monkeypatch):
    calls = []
    monkeypatch.setattr(watchtime.requests, "get", fake_get(calls))
    watchtime.sources(["L1"], "tok")
    chq = [c for c in calls if "creatorContentType" in c.get("filters", "")]
    assert [c["filters"] for c in chq] == ["creatorContentType==VIDEO_ON_DEMAND"]  # the API has no LONG_FORM value
    src = {"channel": {"SHORTS": {"views": 5, "minutes": 1}, "SHORTS_CONTENT_LINKS": {"views": 4, "minutes": 1}},
           "channel_level": True, "detail": {"L1": {"SHORTS_CONTENT_LINKS": [["S9", 4]]}}}
    out = "\n".join(report.traffic_section("quiz_long", src, {"S9": "Teaser"}))
    assert "Shorts -> long-form: 9 views" in out and "| Links in Shorts | 4 |" in out and "[Teaser](https://youtube.com/watch?v=S9): 4 views" in out
