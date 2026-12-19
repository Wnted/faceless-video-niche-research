import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import pytest
mv = pytest.importorskip("make_video")


def test_topic_tag_short_and_clean():
    assert mv.topic_tag("space, Earth and extreme nature") == "space"
    assert mv.topic_tag("the human body and everyday science") == "humanbody"
    assert mv.topic_tag("everyday objects and technology") == "everydayobjects"
    assert mv.topic_tag("") == "facts"
    assert "," not in mv.topic_tag("a, b")


def test_fit_title_never_cuts_a_tag():
    t = mv.fit_title("x" * 90, "#everydayobjectsfacts #shorts")
    assert t == "x" * 90 + " #shorts" and len(t) <= 100
    assert mv.fit_title("Short", "#a #b #a") == "Short #a #b"


def test_unused_hooks_skips_recent_title():
    hooks = ["A", "B", "C"]
    recent = [{"category": "Geography", "hook": "B"}, {"category": "Music", "hook": "C"}]
    assert mv.unused_hooks(hooks, {"category": "Geography", "hook": "A"}, recent) == ["A", "C"]
    assert mv.unused_hooks(hooks, {"category": "Geography", "hook": "B"}, recent) == ["A", "B", "C"]  # current stays
    assert mv.unused_hooks(["A", "B"], {"category": "X", "hook": "A"}, [{"category": "X", "hook": "B"}]) == ["A"]  # only the current one left
