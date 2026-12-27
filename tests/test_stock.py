"""stock.py: only what can really go out counts, and the first empty day is right. No network."""
import datetime as dt, json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
import facts, stock

NOW = dt.datetime(2026, 12, 30, 12, 0, tzinfo=dt.timezone.utc)   # a Wednesday
OK = {"fact_check": {"pass": 2}, "hook_clips": ["pb:1"], "lines": [{"text": "a", "clips": ["pb:2"]}]}


def tree(tmp_path, monkeypatch, wf, cron, folder, scripts):
    (tmp_path / ".github/workflows").mkdir(parents=True); (tmp_path / "state").mkdir(); (tmp_path / folder).mkdir(parents=True)
    (tmp_path / ".github/workflows" / wf).write_text(f"on:\n  schedule: [{cron}]   # note\n")
    for i, s in enumerate(scripts): (tmp_path / folder / f"{i:03}.json").write_text(json.dumps({"id": f"{i:03}", **s}))
    monkeypatch.setattr(stock, "ROOT", tmp_path)


def test_slots_follow_the_cron_lines(tmp_path, monkeypatch):
    tree(tmp_path, monkeypatch, "a.yml", '{cron: "17 14 * * 0"}, {cron: "17 14 * * 4"}', "x", [])
    assert [f"{t:%a %d %H:%M}" for t in stock.slots("a.yml", NOW, 8)] == ["Thu 31 14:17", "Sun 03 14:17", "Thu 07 14:17"]


def test_facts_count_only_what_may_be_posted(tmp_path, monkeypatch):
    tree(tmp_path, monkeypatch, "produce-facts.yml", '{cron: "7 1 * * *"}, {cron: "7 16 * * *"}', "scripts/facts/queue",
         [OK, OK, OK, {"fact_check": {"pass": 1}}, {}, {**OK, "maps": {"a": 1}}, {**OK, "hook_clips": []}, {**OK, "post_until": "2026-12-29"}])
    n, day = stock.facts_shorts(NOW)
    assert n == 3 and day == dt.datetime(2027, 1, 1, 1, 7, tzinfo=dt.timezone.utc)


def test_a_dated_script_fills_only_its_own_days(tmp_path, monkeypatch):
    late = {**OK, "post_from": "2027-01-10", "post_until": "2027-01-11"}
    tree(tmp_path, monkeypatch, "produce-facts.yml", '{cron: "7 16 * * *"}', "scripts/facts/queue", [OK, late])
    n, day = stock.facts_shorts(NOW)
    assert n == 1 and day.date() == dt.date(2026, 12, 31)   # it does not stretch the stock before its window


def test_used_long_scripts_are_not_stock(tmp_path, monkeypatch):
    tree(tmp_path, monkeypatch, "longform-explained.yml", '{cron: "17 14 * * 0,4"}', "scripts/longform_explained/queue", [{}, {}, {}, {"fact_check": {"pass": 1}}])
    (tmp_path / "state/longform_explained.json").write_text(json.dumps({"used": ["000"]}))
    n, day = stock.explained(NOW)
    assert n == 2 and day.date() == dt.date(2027, 1, 7)


def test_the_real_queues_can_be_counted_and_nothing_is_written(capsys):
    before = {p: p.stat().st_mtime_ns for p in (REPO / "state").rglob("*") if p.is_file()}
    rows = stock.table()
    assert [r["name"] for r in rows] == [n for n, _ in stock.SERIES] and not [r for r in rows if "error" in r]
    assert before == {p: p.stat().st_mtime_ns for p in (REPO / "state").rglob("*") if p.is_file()}


def test_a_series_that_cannot_be_counted_says_so(monkeypatch):
    monkeypatch.setattr(stock, "SERIES", [("X", lambda now: 1 / 0)])
    assert stock.table(NOW) == [{"name": "X", "error": "ZeroDivisionError: division by zero"}]
