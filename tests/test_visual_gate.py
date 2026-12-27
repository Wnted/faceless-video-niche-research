import datetime as dt, json, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import facts
import visual_gate as G

SC = {"id": "1", "topic": "space", "title": "t", "fact_check": {"pass": 2}, "cards": {"a": {"card": "share"}}}


def scored(sc, n=7, **more): return {**sc, "visual_check": {"by": "second viewer", "score": n, "of": G.code(sc), **more}}


def test_only_a_fresh_score_of_7_lets_drawings_through():
    assert G.hold({"title": "stock clips only"}) == "" and "no score" in G.hold(SC) and G.hold(scored(SC)) == ""
    assert "under 7" in G.hold(scored(SC, 6)) and "no score" in G.hold(scored(SC, True)) and "no score" in G.hold(scored(SC, by=" "))
    assert "changed" in G.hold({**scored(SC), "cards": {"a": {"card": "size"}}}) and G.hold({**scored(SC), "title": "other words"}) == ""


def test_the_picker_skips_held_scripts(monkeypatch, tmp_path):
    q = tmp_path / "scripts" / "facts" / "queue"; q.mkdir(parents=True); monkeypatch.setattr(facts, "ROOT", tmp_path)
    (q / "1.json").write_text(json.dumps(SC))
    with pytest.raises(SystemExit, match="1 for a look at their drawings"): facts.next_script("facts")
    (q / "2.json").write_text(json.dumps({**SC, "id": "2", "cards": {}})); assert facts.next_script("facts")[1]["id"] == "2"
    (q / "2.json").unlink(); (q / "1.json").write_text(json.dumps(scored(SC))); assert facts.next_script("facts")[1]["id"] == "1"


def test_undated_short_waits_until_its_clips_are_picked():
    line = {"text": "a", "visual": "newborn baby feet"}
    bare = {"id": "103", "lines": [dict(line), dict(line)]}
    assert "3 of 3" in G.unpicked(bare)
    picked = {"id": "103", "hook_clips": ["pb:1"], "lines": [{**line, "clips": ["pb:2"]}, {**line, "clips": ["pb:3"]}]}
    assert G.unpicked(picked) == ""
    assert G.unpicked({**picked, "hook_clips": []})  # the first frame counts most
    assert G.unpicked({**bare, "post_until": "2027-01-04"}) == ""  # a dated script goes out before its window closes
    assert G.unpicked({**bare, "maps": {"m": {}}}) == ""  # drawn pictures have their own score, see hold()


def test_next_script_takes_picked_clips_first_and_unpicked_only_when_nothing_else_is_left():
    import facts
    q = facts.ROOT / "scripts/facts/queue"; skip = []
    while True:  # the real queue, slot after slot
        p, sc = facts.next_script("facts", skip=tuple(skip))
        if G.unpicked(sc): break
        skip.append(p)
        if len(skip) == len(list(q.glob("*.json"))): return  # everything is picked: nothing to test
    left = [json.loads(f.read_text(encoding="utf-8")) for f in q.glob("*.json") if f not in skip]
    assert all(G.unpicked(s) or G.hold(s) or not facts.second_checked(s) or facts.date_gate(s, dt.datetime.now(dt.timezone.utc)) not in ("due", "open") for s in left)


def test_long_script_waits_until_its_clips_are_picked():
    import datetime as dt, longform_explained as L
    def long(i, order, *clips, **kw): return {"id": i, "order": order, "chapters": [{"lines": [{"text": "a", **({"clips": [c]} if c else {})} for c in clips]}], **kw}
    bare, half, first = long("1", 1, "", "", ""), long("2", 2, "pb:1", "pb:2", ""), long("3", 3, "", "pb:1", "pb:2")
    assert "3 of 3" in G.unpicked_long(bare) and G.unpicked_long(half) == "" and G.unpicked_long(first)  # the first line is the first frame
    assert G.unpicked_long({**bare, "post_until": "2027-01-04"}) == ""
    now = dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)
    assert L.pick([bare, half], [], [], now)["id"] == "2" and L.pick([bare, half], ["2"], [], now)["id"] == "1"
