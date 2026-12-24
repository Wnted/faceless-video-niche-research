"""tools/longform_demand.py: the unit limit is hard, finished parts are not asked again. Scripts in to_check: valid, never picked."""
import datetime as dt, json, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in ("src", "tools"): sys.path.insert(0, str(ROOT / d))
import check_explained as C, longform_demand as D

NOW = dt.datetime(2026, 12, 23, tzinfo=dt.timezone.utc)
PLAN = {"searches": [{"name": "a", "q": "x"}, {"name": "b", "q": "y"}, {"name": "c", "q": "z"}], "channels": ["UCabc"]}


@pytest.fixture
def calls(monkeypatch):
    seen = []
    def get(kind, **p):
        seen.append(kind)
        if kind == "search": return {"items": [{"id": {"videoId": "v1"}}]}
        if kind == "playlistItems": return {"items": [{"contentDetails": {"videoId": "v1"}}]}
        if kind == "channels": return {"items": [{"id": "UC1", "statistics": {"subscriberCount": "7"}, "snippet": {"title": "T", "publishedAt": "2026-01-01T00:00:00Z"}}]}
        return {"items": [{"id": "v1", "statistics": {"viewCount": "5"}, "contentDetails": {"duration": "PT10M"},
                           "snippet": {"title": "How it works", "channelId": "UC1", "publishedAt": "2026-12-13T00:00:00Z"}}]}
    monkeypatch.setattr(D.W, "get", get); return seen


def test_every_unit_is_counted_and_a_second_run_costs_nothing(calls):
    res = {}; D.run(PLAN, res, "k", NOW, lambda: None)
    cost = {"search": 100, "videos": 1, "channels": 1, "playlistItems": 1}
    assert res["units"] == sum(cost[c] for c in calls) == 306 and res["searches"]["a"]["rows"][0]["age"] == 10 and res["channel_info"]["UC1"]["subs"] == 7
    n = len(calls); D.run(PLAN, res, "k", NOW, lambda: None); assert len(calls) == n and res["units"] == 306


def test_the_limit_is_never_passed(calls):
    res = {}; D.run({**PLAN, "max_units": 210}, res, "k", NOW, lambda: None)
    assert res["units"] <= 210 and calls.count("search") == 2 and "c" not in res["searches"]


def test_the_committed_measurement_stayed_within_its_limit():
    res = json.loads((D.DIR / "results.json").read_text(encoding="utf-8")); assert 0 < res["units"] <= 1500


def test_new_scripts_wait_for_their_second_check():
    got = sorted((C.QUEUE.parent / "to_check").glob("*.json")); ids = {p.stem for d in ("queue", "parked") for p in (C.QUEUE.parent / d).glob("*.json")}
    used = {s for p in C.QUEUE.glob("*.json") for s in C.pictures(json.loads(p.read_text(encoding="utf-8")).get("thumb_subject"))}
    for p in got:  # empty after the second check moved them to queue
        s = json.loads(p.read_text(encoding="utf-8")); assert C.check(p) == [] and p.stem not in ids and s["fact_check"]["pass"] == 1 and s["evidence"], p
        assert not C.pictures(s["thumb_subject"]) & used, p
