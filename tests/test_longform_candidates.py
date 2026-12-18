import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import pytest
lf = pytest.importorskip("longform_facts")


def test_done_first_then_newest_queue_skipping_used_and_followups(tmp_path, monkeypatch):
    for sub, ids in (("done", ["001", "002"]), ("queue", ["003", "004", "005", "006"])):
        d = tmp_path / "scripts/facts" / sub; d.mkdir(parents=True)
        for i in ids:
            s = {"id": i, "lines": []}
            if i == "006": s["follows"] = "hit-x"
            (d / f"{i}.json").write_text(json.dumps(s))
    monkeypatch.setattr(lf, "ROOT", tmp_path)
    got = [s["id"] for s in lf.candidates("facts", {"used": ["002", "004"], "made": []})]
    assert got == ["001", "005", "003"]
    assert len(lf.candidates("facts", {"used": ["001"], "made": []}, everything=True)) == 6


def test_cold_open_teases_last_chapter_and_falls_back():
    L = lf.LANG["facts"]
    a = {"id": "1", "hook": "x", "lines": [{"text": "a", "visual": "cat"}, {"text": "b", "visual": "dog"}]}
    b = {"id": "2", "hook": "You can eat honey from ancient Egypt", "hook_text": "3000 year old honey",
         "hook_visual": "honey jar", "lines": [{"text": "c", "visual": "bee"}]}
    o = lf.cold_open([a, b], "Intro.", "Hook", L)
    assert o["hook"].startswith("You can eat honey from ancient Egypt. ") and o["hook_text"] == "3000 YEAR OLD HONEY"
    assert lf.facts.hook_visual(o) == "honey jar" and [l["text"] for l in o["lines"]] == ["Intro.", L["last"]]
    assert lf.cold_open([a], "Intro.", "Hook", L)["hook"] == "Intro."
    assert all("tease" in v for v in lf.LANG.values())


def test_every_language_formats():
    for ch, L in lf.LANG.items():
        assert L["intro"].format(hook="H", n=40, k=10) and L["tease"].format(t="T.")
        assert L["title"].format(n=40, hook="H", ep=1) and L["desc_top"].format(n=40, k=10)
        assert L["topic_tag"].format(t="x") and L["caption"].format(hook="H") and L["voices"]
        assert ch == "facts" or len(L.get("credit", ())) == 2
