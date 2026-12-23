import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import fix_live as F

SN = {"title": "Only 1% pass", "description": "Old: x\nlink", "tags": ["a", "Only 1% can pass"], "categoryId": "27", "channelId": "c"}

def test_applies_once_and_keeps_the_rest():
    fix = {"was": "Only 1%", "title": "Can you?", "line1": "Note.", "replace": [["Old:", "New?"]], "drop_tags": ["only 1% can pass"]}
    new, notes = F.plan(SN, fix)
    assert new == {"title": "Can you?", "description": "Note.\n\nNew? x\nlink", "tags": ["a"], "categoryId": "27"} and not notes
    assert F.plan(new, fix)[0] == new

def test_changed_live_title_is_left_alone():
    new, notes = F.plan(dict(SN, title="Something else"), {"was": "Only 1%", "title": "T"})
    assert new["title"] == "Something else" and notes

def test_shipped_list_is_well_formed():
    for f in ROOT.glob("docs/live-corrections-*.json"):
        for ch, fixes in json.loads(f.read_text(encoding="utf-8")).items():
            assert ch in ("quiz", "facts")
            for v, x in fixes.items():
                assert len(v) == 11 and len(x.get("title", "")) <= 100 and (not x.get("title") or "was" in x)
