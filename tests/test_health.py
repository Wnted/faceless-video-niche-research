"""health.py: missed uploads, refused thumbnails, dead logins and real queue lengths are visible in the daily report. No network."""
import datetime as dt, json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
import health

NOW = dt.datetime(2026, 12, 30, 12, 0, tzinfo=dt.timezone.utc)


def tree(tmp_path, monkeypatch):
    (tmp_path / "state").mkdir(); monkeypatch.setattr(health, "ROOT", tmp_path); return tmp_path / "state"


def test_missed_uploads_are_listed(tmp_path, monkeypatch):
    st = tree(tmp_path, monkeypatch)
    short = [{"published": f"2026-12-{d}T{h}:00:00+00:00"} for d in (26, 27, 28, 29, 30) for h in ("02", "19")]
    (st / "videos.json").write_text(json.dumps([v for v in short if v["published"] != "2026-12-29T19:00:00+00:00"]))
    (st / "videos_facts.json").write_text(json.dumps([{"published": v["published"].replace("T02", "T07").replace("T19", "T21")} for v in short]))
    out = "\n".join(health.missed_lines(NOW))
    assert "MISSED quiz Short of Tue 29 Dec 11:07" in out and out.count("Short of") == 1
    assert "MISSED longform-sleep of Fri 25 Dec 15:23" in out and "longform-quiz of Wed 30 Dec" not in out  # the 30th is not due yet


def test_refused_thumbnail_is_listed_until_it_is_set(tmp_path, monkeypatch):
    st = tree(tmp_path, monkeypatch); v = {"id": "abc", "published": "2026-12-28T15:00:00+00:00", "thumb_error": "HttpError 403"}
    (st / "videos_facts_long.json").write_text(json.dumps([v, {**v, "id": "old", "published": "2026-12-01T15:00:00+00:00"}]))
    assert [("abc" in x) for x in health.thumb_lines(NOW)] == [True]
    (st / "videos_facts_long.json").write_text(json.dumps([{**v, "thumb_set": "2026-12-29"}]))
    assert health.thumb_lines(NOW) == []


def test_dead_or_ending_login(monkeypatch):
    for ch in ("QUIZ", "FACTS"):
        for k in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"): monkeypatch.setenv(f"{ch}_{k}", "x")
    import yt_auth; monkeypatch.setattr(yt_auth, "load", lambda ch, sec: "tok")
    answers = iter([{"error": "invalid_grant"}, {"access_token": "a", "refresh_token_expires_in": 172800}])
    monkeypatch.setattr(health.requests, "post", lambda *a, **k: type("R", (), {"json": lambda s: next(answers)})())
    a, b = health.token_lines()
    assert "quiz is DEAD (invalid_grant)" in a and "facts ends in 2.0 days" in b


def test_failed_runs_are_asked_for_by_status_on_main(monkeypatch):
    """The newest 100 runs of all branches were read: 476 runs in 24 h on 12-23, so a failed upload early in the day was invisible."""
    monkeypatch.setenv("GITHUB_TOKEN", "t"); monkeypatch.setenv("GITHUB_REPOSITORY", "o/r"); seen = []
    class R:
        def __init__(s, p): s.p = p
        def raise_for_status(s): pass
        def json(s):
            hit = [{"name": "produce", "event": "schedule", "created_at": "x", "html_url": "u"}] if s.p.get("status") == "failure" else []
            return {"total_count": 476, "workflow_runs": hit}
    monkeypatch.setattr(health.requests, "get", lambda url, params=None, **k: seen.append(params) or R(params))
    out = health.failed_runs()
    assert "476 runs on main" in out[0] and "FAILED produce" in out[1] and all(p["branch"] == "main" for p in seen)


def test_queue_table_marks_what_is_low_and_what_could_not_be_counted(monkeypatch):
    import stock
    monkeypatch.setattr(stock, "table", lambda now=None: [{"name": "Facts Shorts", "pieces": 4, "empty": "2027-01-01", "days": 2}, {"name": "Pub quiz", "pieces": 9, "empty": None, "days": 400},
                                                          {"name": "Facts sleep videos", "error": "KeyError: x"}])
    out = "\n".join(health.queue_lines(NOW))
    assert "| Facts Shorts | 4 | 2027-01-01 | 2 **LOW, refill** |" in out and "| Pub quiz | 9 | none in sight | 400 |" in out and "| Facts sleep videos | **not counted** | KeyError: x | ? |" in out


def test_dead_playlist_videos_dead_links_and_broken_chapters_are_listed(monkeypatch):
    state = {"state/playlists_facts.json": {"playlists": {"P": "PL1"}}, "state/videos_facts.json": [{"id": "s" * 11}], "state/videos_facts_long.json": [{"id": "l" * 11}]}
    monkeypatch.setattr(health, "LIVE", ("facts",)); monkeypatch.setattr(health, "_json", lambda p, d: state.get(p, d))
    ok = {"privacyStatus": "public", "uploadStatus": "processed"}
    vid = lambda i, desc, st=ok: {"id": i, "status": st, "snippet": {"description": desc}, "contentDetails": {"duration": "PT10M5S"}}
    have = {"s" * 11: vid("s" * 11, "Full: https://youtu.be/" + "d" * 11), "l" * 11: vid("l" * 11, "0:00 A\n1:00 B\n10:00 C"), "p" * 11: vid("p" * 11, "", {"privacyStatus": "private"})}
    def get(what, **q):
        if what == "playlistItems": return [{"snippet": {"resourceId": {"videoId": i}}} for i in ("s" * 11, "p" * 11)]
        return [have[i] for i in q["id"].split(",") if i in have]
    out = "\n".join(health.live_lines(get=get))
    assert f"Dead video {'p' * 11}** (facts) in playlist P: private" in out and f"Dead video {'d' * 11}** (facts) in the description of" in out
    assert "a chapter is under 10 s" in out and "1 playlists, 3 videos, chapters of 1 long-forms, 3 faults" in out
    assert health.chapter_fault("0:00 A\n1:00 B\n9:00 C", 605) == "" and health.chapter_fault("text", 9) == "no chapters"


def test_an_error_from_youtube_leaves_the_weights_alone(tmp_path, monkeypatch, capsys):
    import learn
    vf, wf = tmp_path / "videos.json", tmp_path / "weights.json"
    vf.write_text(json.dumps([{"id": "a", "published": "2026-12-01T00:00:00+00:00", "arms": {"voice": "x"}}])); wf.write_text('{"voice": {"x": [5, 6.0, 1.0]}}')
    monkeypatch.setenv("YT_API_KEY", "k"); monkeypatch.setattr(learn, "sp", lambda n, ch=None: {"videos": vf, "weights": wf}[n])
    monkeypatch.setattr(learn, "sync_channel", lambda k, v, c: v)
    monkeypatch.setattr(learn.requests, "get", lambda *a, **k: type("R", (), {"json": lambda s: {"error": {"code": 403, "message": "quotaExceeded"}}})())
    learn.update("facts")
    assert json.loads(wf.read_text()) == {"voice": {"x": [5, 6.0, 1.0]}} and "::error::[facts]" in capsys.readouterr().out
