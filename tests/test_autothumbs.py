"""report.autothumbs_section: downloads once per id, fails soft, links in the long-form section. Stubbed downloader, no network."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import report


def test_downloads_once_and_links(tmp_path):
    calls = []
    def get(url):
        calls.append(url); return b"jpg"
    vids = [{"id": "AAA", "title": "Old | quiz"}, {"id": "BBB", "title": "New"}]
    L = report.autothumbs_section("quiz_long", vids, tmp_path, get)
    assert len(calls) == 8 and "https://i.ytimg.com/vi/AAA/hqdefault.jpg" in calls and "https://i.ytimg.com/vi/BBB/3.jpg" in calls
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(f"{i}-{k}.jpg" for i in ("AAA", "BBB") for k in ("hq", "1", "2", "3"))
    text = "\n".join(L)
    assert "![hq](https://i.ytimg.com/vi/BBB/hqdefault.jpg)" in text and "Old / quiz" in text
    assert text.index("BBB") < text.index("AAA")  # newest first
    calls.clear()
    report.autothumbs_section("quiz_long", vids, tmp_path, get)
    assert calls == []  # already present: no re-download


def test_fails_soft(tmp_path):
    def boom(url):
        if url.endswith("/2.jpg"): raise ConnectionError("blocked")
        return b"x"
    L = report.autothumbs_section("facts_long", [{"id": "CCC"}, {"title": "no id"}], tmp_path, boom)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["CCC-1.jpg", "CCC-3.jpg", "CCC-hq.jpg"]
    assert any("CCC" in l for l in L)
    assert report.autothumbs_section("facts_long", [], tmp_path, boom) == []
