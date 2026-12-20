import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import facts


def _setup(tmp_path, monkeypatch, last_topic, queue):
    (tmp_path / "state").mkdir()
    q = tmp_path / "scripts" / "facts" / "queue"; q.mkdir(parents=True)
    if last_topic:
        (tmp_path / "state" / "videos_facts.json").write_text(json.dumps(
            [{"published": "2026-12-19T00:00:00", "arms": {"topic": "space"}},
             {"published": "2026-12-20T00:00:00", "arms": {"topic": last_topic}}]))
    for name, topic in queue:
        (q / f"{name}.json").write_text(json.dumps({"id": name, "topic": topic}))
    monkeypatch.setattr(facts, "ROOT", tmp_path)
    import hits
    monkeypatch.setattr(hits, "recent_hit_keys", lambda ch: set())


def test_alternates_after_everyday(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, "everyday", [("201", "everyday"), ("202", "everyday"), ("246", "space")])
    assert facts.next_script("facts")[1]["id"] == "246"


def test_alternates_after_space(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, "space", [("146", "space"), ("201", "everyday")])
    assert facts.next_script("facts")[1]["id"] == "201"


def test_single_topic_queue_keeps_order(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, "everyday", [("201", "everyday"), ("202", "everyday")])
    assert facts.next_script("facts")[1]["id"] == "201"


def test_no_state_keeps_order(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, None, [("201", "everyday"), ("246", "space")])
    assert facts.next_script("facts")[1]["id"] == "201"
