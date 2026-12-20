import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import longform_facts as lf


def test_headline_uses_short_hook_text_not_count():
    picked = [{"title": "Octopuses are basically aliens", "hook_text": "OCTOPUSES HAVE 3 HEARTS", "lines": [{}] * 9}]
    h = lf.thumb_headline(picked, "Everyday Mysteries Finally Explained")
    assert h == "OCTOPUSES HAVE 3 HEARTS" and "FACTS" not in h


def test_headline_falls_back_to_title_then_hook():
    assert lf.thumb_headline([{"title": "Why Do Cats Purr?", "hook_text": "X"}], "Hook") == "Why Do Cats Purr"
    assert lf.thumb_headline([{"title": "a very long title that is far too long for a thumbnail"}], "Hook") == "Hook"


def test_fallback_thumbnail_renders(tmp_path):
    import numpy as np
    p = tmp_path / "t.jpg"; lf.thumbnail(p, "THE TONGUE MAP IS FAKE", np.random.default_rng(1))
    assert p.stat().st_size > 1000
