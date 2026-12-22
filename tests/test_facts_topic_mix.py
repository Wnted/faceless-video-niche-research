import datetime as dt, json, sys
from collections import Counter
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import facts

SPACE, BODY, EVERY, MAP = ("space, Earth and extreme nature", "the human body and everyday science",
                           "everyday objects and technology", "maps and geography")
NOW = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)


def _setup(tmp_path, monkeypatch, posted, queue, hits_=()):
    """posted: topics oldest first. queue: (id, topic) or (id, topic, extra fields)."""
    (tmp_path / "state").mkdir()
    q = tmp_path / "scripts" / "facts" / "queue"; q.mkdir(parents=True)
    if posted:
        t0 = dt.datetime(2026, 12, 1)
        (tmp_path / "state" / "videos_facts.json").write_text(json.dumps(
            [{"published": (t0 + dt.timedelta(hours=i)).isoformat(), "arms": {"topic": t}} for i, t in enumerate(posted)]))
    for name, topic, *extra in queue:
        (q / f"{name}.json").write_text(json.dumps({"id": name, "topic": topic, **(extra[0] if extra else {})}))
    monkeypatch.setattr(facts, "ROOT", tmp_path)
    import hits
    monkeypatch.setattr(hits, "recent_hit_keys", lambda ch: set(hits_))


def _simulate(monkeypatch, topics, n=1000):
    """n picks where every pick is posted and enters the history the next pick reads."""
    hist = []
    monkeypatch.setattr(facts, "_last_topic", lambda ch, n=facts.MIX_WINDOW: hist[-n:])
    scripts = [(Path(f"{i:03d}.json"), {"id": f"{i:03d}", "topic": t}) for i, t in enumerate(topics)]
    for _ in range(n):
        hist.append(facts.topic_bucket(facts._weighted_topic("facts", scripts)[1]["topic"]))
    return hist, {k: v / n for k, v in Counter(hist).items()}


def test_1000_picks_match_weights(monkeypatch):
    hist, share = _simulate(monkeypatch, [SPACE, BODY, EVERY])
    for k, want in (("space", .50), ("body", .35), ("other", .15)): assert abs(share[k] - want) < .05, share
    assert not any(len(set(hist[i:i + 4])) == 1 for i in range(len(hist) - 3))  # never 4 of one topic in a row


def test_1000_picks_with_maps(monkeypatch):
    _, share = _simulate(monkeypatch, [SPACE, BODY, EVERY, MAP])
    for k, want in (("map", .30), ("space", .35), ("body", .245), ("other", .105)): assert abs(share[k] - want) < .05, share


def test_empty_topic_falls_back(monkeypatch):
    _, share = _simulate(monkeypatch, [SPACE, EVERY])  # no body scripts: 50:15
    assert abs(share["space"] - .50 / .65) < .05 and "body" not in share
    _, share = _simulate(monkeypatch, [EVERY])
    assert share == {"other": 1.0}


def test_buckets():
    assert [facts.topic_bucket(t) for t in (SPACE, BODY, EVERY, MAP, "what-if", "food", None)] == \
        ["space", "body", "other", "map", "body", "other", "other"]


def test_reads_state_and_keeps_file_order(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [SPACE] * 5, [("101", SPACE), ("102", BODY), ("103", BODY)])
    assert facts.next_script("facts")[1]["id"] == "102"


def test_no_state_starts_with_space(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("201", EVERY), ("246", SPACE)])
    assert facts.next_script("facts")[1]["id"] == "246"


def test_recent_hit_without_follow_up_keeps_the_mix(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [SPACE] * 5, [("101", SPACE), ("102", BODY)], hits_=["002"])
    assert facts.next_script("facts")[1]["id"] == "102"


def test_hit_follow_up_goes_first(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [SPACE] * 5, [("101", BODY), ("102", SPACE, {"follows": "002"})], hits_=["002"])
    assert facts.next_script("facts")[1]["id"] == "102"


@pytest.mark.parametrize("hours,want", [(-1, "101"), (0, "102"), (5, "102"), (6, "101"), (500, "101")])
def test_date_gate_before_during_after(tmp_path, monkeypatch, hours, want):
    _setup(tmp_path, monkeypatch, [BODY], [("101", SPACE), ("102", BODY, {"post_from": "2026-12-24T12:00", "post_until": "2026-12-24T18:00Z"})])
    assert facts.next_script("facts", now=NOW + dt.timedelta(hours=hours))[1]["id"] == want


def test_only_expired_scripts_is_an_empty_queue(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("102", BODY, {"post_until": "2026-12-20"})])
    with pytest.raises(SystemExit, match="outside their"): facts.next_script("facts", now=NOW)


def test_unreadable_date_is_never_posted(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("101", SPACE, {"post_until": "Christmas"}), ("102", BODY)])
    assert facts.next_script("facts", now=NOW)[1]["id"] == "102"
