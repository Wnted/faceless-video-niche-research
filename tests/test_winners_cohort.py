"""winners.py: weekly cohort of ordinary videos (filters, stats, quota swap). Fake API, no network."""
import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import winners

NOW = dt.datetime(2026, 12, 23, 4, tzinfo=dt.timezone.utc)


def v(i, title, views, dur="PT30S", ch="C1", **sn):
    return {"id": i, "snippet": {"title": title, "channelId": ch, "channelTitle": ch, "publishedAt": "2026-12-15T00:00:00Z", **sn},
            "contentDetails": {"duration": dur}, "statistics": {"viewCount": str(views)}}


class Api:
    def __init__(s, videos, chans=None): s.videos, s.units, s.searches, s.chans = videos, 0, [], chans or {}
    def get(s, path, **p):
        s.units += 100 if path == "search" else 1
        if path == "search": s.searches.append(p); return {"items": [{"id": {"videoId": x["id"]}} for x in s.videos], }
        if path == "videos": return {"items": s.videos}
        return {"items": [{"id": c, "snippet": {"publishedAt": "2026-01-01T00:00:00Z", "title": c},
                           "statistics": {"subscriberCount": "100", "viewCount": "50000", "videoCount": "20", **s.chans.get(c, {})}} for c in p["id"].split(",")]}


def test_filters_and_stats(monkeypatch):
    ok = [v(f"A{i}", "Amazing space facts", n) for i, n in enumerate([10, 100, 1000, 3000])]
    api = Api(ok + [v("LEN", "space facts", 9, "PT10M"), v("OFF", "my cat video", 9), v("BIG", "space facts", 9, ch="BIG"), v("HID", "space facts", 9, ch="HID"),
                    v("ES", "Datos del espacio space", 9, defaultAudioLanguage="es"), v("HI", "अंतरिक्ष space facts", 9), v("TE", "venus #space #telugu", 9), v("HS", "#Earth #HindiScience #SpaceFacts", 9), v("GAME", "Minecraft space facts", 9), v("TAG", "space facts", 1000, tags=["minecraft"])],
              {"BIG": {"subscriberCount": "10000"}, "HID": {"hiddenSubscriberCount": True}})
    monkeypatch.setattr(winners, "get", api.get)
    units = [0]; c = winners.cohort("k", NOW, units)
    assert units[0] == api.units == 5 * 102 and len(c) == 5
    s = c["space Shorts"]
    assert (s["n"], s["median"], s["p75"], s["share_above_bar"]) == (5, 1000, 1000, 0.2)  # 1000 itself is not above 1,000
    assert s["dropped"] == {"length": 1, "language": 4, "off_topic": 2, "channel_size": 2} and s["found"] == 14 and s["off_topic_titles"] == ["my cat video", "Minecraft space facts"]
    assert s["median_channel_videos"] == 20 and s["median_subs_per_1k_lifetime_views"] == 2.0
    q = api.searches[0]
    assert q["order"] == "date" and q["publishedAfter"] == "2026-12-09T04:00:00Z" and q["publishedBefore"] == "2026-12-16T04:00:00Z"


def test_topic_filter():
    """Off-topic titles seen in the first real cohort run (2026-12-22) plus look-alikes; the on-topic ones are from the same run."""
    import re
    spec = {c[0]: c for c in winners.COHORT}
    def keeps(name, title): c = spec[name]; return bool(re.search(c[4], title, re.I | re.S)) and not re.search(c[5], title, re.I)
    for t in ("GTA 8 Map Concept Is Crazy #shorts", "Germany Lost Again? Every Country Fights For Europe - Round 26 #shorts", "Minecraft map build",
              "Capital One credit card trick", "Find South Korea Among 5,000 Flags | Part 8 #geography #flags"): assert not keeps("map Shorts", t), t
    for t in ("France's Longest Border Is With Brazil?! #geography #maps #shorts", "Can Antarctica Cover All 44 Capitals in Europe?",
              "How many Italys fit inside Brazil #geography #countryballs", "How Big Is Australia Really? #shorts #geography #maps #australia", "Islands BIGGER Than Whole Countries #geography"): assert keeps("map Shorts", t), t
    for t in ("Find all 4 turtles in 5s Pt. 48 #shorts #emoji #puzzle #emojyfind #games #challenge", "Only 1% Find the Odd Emoji challenge", "Emoji Challenge: Find the X"):
        assert not keeps("emoji/flag quiz Shorts", t), t
    for t in ("Only 1% Can Guess All 3 Gulf Countries From Emojis", "Emoji Quiz: 3 Words, 5 Seconds Each!"): assert keeps("emoji/flag quiz Shorts", t), t
    for t in ("The Ultimate Family Quiz Book 2026: Family Trivia Fun", "YES🟢or NO🔴???🤷 | Choose One Button | quiz"): assert not keeps("quiz long-form", t), t
    assert keeps("quiz long-form", "Trivia for Seniors | 50 Fun Questions and Answers")


def test_empty_and_error_fail_soft(monkeypatch, capsys):
    monkeypatch.setattr(winners, "get", Api([]).get)
    c = winners.cohort("k", NOW, [0])
    winners.print_cohort(c)
    assert all(x["n"] == 0 for x in c.values()) and capsys.readouterr().out.count("n=0") == 5
    def boom(*a, **k): raise RuntimeError("quotaExceeded")
    monkeypatch.setattr(winners, "get", boom)
    assert all(x["error"] == "quotaExceeded" for x in winners.cohort("k", NOW, [0]).values())


def run(monkeypatch, tmp_path, *argv):
    api = Api([v("A", "space quiz facts", 5000)])
    monkeypatch.setattr(winners, "get", api.get); monkeypatch.setattr(winners, "OUT", tmp_path)
    monkeypatch.setenv("YT_API_KEY", "k"); monkeypatch.setattr(winners, "watch", lambda *a: {})
    monkeypatch.setattr(sys, "argv", ["winners.py", "--no-captions", "--no-tiktok", *argv])
    winners.main()
    return api, json.loads(next(tmp_path.glob("*.json")).read_text())


def test_full_run_quota_with_and_without_cohort(monkeypatch, tmp_path, capsys):
    api, d = run(monkeypatch, tmp_path)
    assert len(api.searches) == 25 and api.units <= 2546 and d["quota_units"] <= 2546 and len(d["cohort"]) == 5
    assert not winners.COHORT_SKIPS & set(d["shorts"]) and len(winners.COHORT_SKIPS) == len(winners.COHORT)
    out = capsys.readouterr().out
    assert "median of the 25 most viewed" in out and "map Shorts" in out
    api, d2 = run(monkeypatch, tmp_path)  # same day again: cohort not due, not lost, all 23 lists back
    assert len(api.searches) == 25 and api.units <= 2546 and d2["cohort"] == d["cohort"] and winners.COHORT_SKIPS <= set(d2["shorts"])


def test_due_weekly(monkeypatch, tmp_path):
    monkeypatch.setattr(winners, "OUT", tmp_path)
    assert winners.cohort_due("2026-12-23")
    (tmp_path / "2026-12-17.json").write_text(json.dumps({"cohort": {"a": {"n": 3}}}))
    assert not winners.cohort_due("2026-12-23") and winners.cohort_due("2026-12-24")
    (tmp_path / "2026-12-20.json").write_text(json.dumps({"cohort": {"a": {"error": "x"}}}))
    assert winners.cohort_due("2026-12-24")  # a failed cohort is retried


def test_cohort_only_keeps_todays_file(monkeypatch, tmp_path):
    (tmp_path / f"{dt.date.today().isoformat()}.json").write_text(json.dumps({"shorts": {"facts": {}}}))
    api, d = run(monkeypatch, tmp_path, "--cohort-only")
    assert api.units == 510 and d["shorts"] == {"facts": {}} and len(d["cohort"]) == 5


def test_queries_swapped():
    qs = {q for _, q, _, _ in winners.LONG}
    assert {"space documentary for sleep", "trivia quiz long"} <= qs and not {"stoicism", "explained"} & qs
