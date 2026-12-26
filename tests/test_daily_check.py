"""daily_check.py: one clear message, only when somebody must act, and never silent when a check itself breaks. No network."""
import datetime as dt, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import daily_check as D

NOW = dt.datetime(2027, 1, 20, 20, 0, tzinfo=dt.timezone.utc)
REPORT = "# Channel report\n\nGenerated 2027-01-20 09:05 UTC\n- YouTube login of quiz: works, Google reports no end date\n"
LIVE = "- YouTube login of facts: works, Google reports no end date\n"


def test_tiktok_quiz_must_be_of_today_in_the_evening_only():
    assert D.tiktok(NOW, {"day": "2027-01-20"}) == [] and D.tiktok(NOW, {"day": "2027-01-19"})
    assert D.tiktok(NOW.replace(hour=9), {"day": "2027-01-19"}) == []


def test_one_missed_video_is_no_message_two_are():
    one = ["- MISSED facts Short of Tue 19 Jan 16:07 UTC"]
    assert D.missed(NOW, one) == [] and D.missed(NOW, ["No missed uploads: every Short went up."]) == []
    got = D.missed(NOW, one + ["- MISSED facts Short of Wed 20 Jan 01:07 UTC", "- MISSED longform-sleep of Fri 15 Jan 15:23 UTC (no upload within a day; also when no script was ready)"])
    assert len(got) == 1 and got[0][0] == "missed facts Short" and "2 uploads" in got[0][1]


def test_logins_and_an_old_report():
    assert D.logins(NOW, REPORT + LIVE) == []
    assert [k for k, *_ in D.logins(NOW, REPORT)] == ["login facts"]   # not mentioned = not fine
    dead = D.logins(NOW, REPORT + "- **YouTube login of facts is DEAD (invalid_grant): no uploads until x**\n")
    assert dead[0][0] == "login facts" and "no longer accepts" in dead[0][1]
    ends = D.logins(NOW, REPORT + "- **YouTube login of facts ends in 3.2 days: run x**\n")
    assert ends[0][1] == "The YouTube login of the facts channel ends in 3.2 days."
    assert [k for k, *_ in D.logins(NOW + dt.timedelta(days=2), REPORT + LIVE)] == ["report"]


def run(name, end, at, event="schedule"): return {"name": name, "conclusion": end, "status": "completed", "created_at": at, "event": event, "html_url": "u"}


def test_only_programs_whose_last_real_run_is_red():
    runs = [run("produce", "failure", "2027-01-19T01:00:00Z"), run("produce", "success", "2027-01-20T01:00:00Z"), run("learn", "success", "2027-01-19T01:00:00Z"),
            run("learn", "failure", "2027-01-20T01:00:00Z"), run("smoke-test", "failure", "2027-01-20T01:00:00Z", "push"), run("writer", "failure", "2027-01-20T01:00:00Z")]
    assert [k for k, *_ in D.red_runs(NOW, runs)] == ["red learn"]
    assert {k for k, *_ in D.red_runs(NOW.replace(day=10), runs)} == {"red learn", "red writer"}


def test_material():
    got = D.material(NOW, [{"name": "A", "pieces": 3, "empty": "2027-01-30", "days": 10}, {"name": "B", "pieces": 30, "empty": "2027-03-30", "days": 69}, {"name": "C", "error": "x"}])
    assert [k for k, *_ in got] == ["stock A", "stock C"]


def test_a_broken_check_is_reported():
    got = D.look(NOW, [("uploads", lambda now: 1 / 0), ("x", lambda now: [])])
    assert len(got) == 1 and "itself did not work" in got[0][1]


class Hub:
    """A pretend GitHub: remembers the messages and every call."""
    def __init__(s): s.issues, s.calls = [], []
    def __call__(s, method, path, params=None, json=None):
        s.calls.append((method, path))
        if method == "GET": return [i for i in s.issues if i["state"] == "open"]
        if path == "/issues": s.issues.append({"number": 1 + len(s.issues), "state": "open", "user": {"login": "github-actions[bot]"}, **json})
        elif method == "PATCH": s.issues[int(path.split("/")[2]) - 1].update(json)


def test_one_message_that_is_refreshed_commented_and_closed():
    hub = Hub(); a, b = ("k1", "A is wrong.", "Do A."), ("k2", "B is wrong.", "Do B.")
    assert D.post([], NOW, hub) == "fine" and not hub.issues
    assert D.post([a], NOW, hub) == "opened" and "A is wrong." in hub.issues[0]["body"] and "Do A." in hub.issues[0]["body"]
    assert D.post([a], NOW, hub) == "updated" and not any("comments" in p for _, p in hub.calls)   # the same fault gives no second notification
    assert D.post([a, b], NOW, hub) == "commented" and "B is wrong." in hub.issues[0]["body"]
    assert D.post([], NOW, hub) == "closed" and hub.issues[0]["state"] == "closed" and len(hub.issues) == 1
    assert D.post([a], NOW, hub) == "opened" and len(hub.issues) == 2


def test_a_message_of_somebody_else_is_never_touched():
    hub = Hub(); hub.issues.append({"number": 1, "state": "open", "user": {"login": "stranger"}, "body": D.MARK})
    assert D.post([], NOW, hub) == "fine" and hub.issues[0]["state"] == "open"
