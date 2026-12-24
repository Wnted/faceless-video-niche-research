import json, sys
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
