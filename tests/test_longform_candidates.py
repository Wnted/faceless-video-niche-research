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
    assert got == ["005", "003", "001"]  # facts: queue newest first, done last (no parked dir here)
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


def _script(i, topic, title="A title", **kw):
    line = lambda n: {"text": f"Line {n} says one clear and concrete true thing about the topic here.", "visual": "clip"}
    s = {"id": i, "topic": topic, "title": f"{title} {i}", "hook": "An octopus has three hearts.",
         "hook_text": "THREE HEARTS", "lines": [line(n) for n in range(5)]}
    s.update(kw); return s


def _tree(tmp_path, ch, spec):
    for sub, scripts in spec.items():
        d = tmp_path / "scripts" / ch / sub; d.mkdir(parents=True, exist_ok=True)
        for s in scripts: (d / f"{s['id']}.json").write_text(json.dumps(s), encoding="utf-8")


def test_facts_parked_first_grouped_by_topic_then_queue_then_done(tmp_path, monkeypatch):
    spec = {"parked": [_script("101", "history"), _script("102", "animals and ocean"), _script("103", "human body"),
                       _script("104", "ocean"), _script("105", "animals"), _script("106", "body"),
                       _script("107", "space"), _script("108", "animals", lines=[]),  # invalid: no lines
                       _script("109", "history and forbidden places")],
            "queue": [_script(i, "everyday objects and technology") for i in ("201", "202", "203")]
                     + [_script("204", "everyday objects and technology", follows="hit-x")],
            "done": [_script(i, "everyday objects and technology") for i in ("301", "302")]}
    _tree(tmp_path, "facts", spec)
    monkeypatch.setattr(lf, "ROOT", tmp_path)
    got = [s["id"] for s in lf.candidates("facts", {"used": ["105", "202", "301"], "made": []})]
    # unused valid parked: animals 102+104 (105 used, 108 invalid), body 103+106, history 101+109, space 107;
    # largest group first, ties by name; then queue newest first without follow-ups; done last
    assert got == ["102", "104", "103", "106", "101", "109", "107", "203", "201", "302"]
    assert [lf.topic_group(s) for s in lf.parked("facts")][:3] == ["animals"] * 3  # 3 unused animals lead
    assert lf.topical_hook("Mind-Blowing Facts You Didn't Know", [spec["parked"][1], spec["parked"][3]], "facts") \
        == "Mind-Blowing Animal and Ocean Facts You Didn't Know"
    assert lf.topical_hook("Mind-Blowing Facts", [spec["parked"][0], spec["parked"][1]], "facts") == "Mind-Blowing Facts"
    assert len(set(got)) == len(got)


def test_facts_parked_ignores_shorts_only_title_rules(tmp_path, monkeypatch):
    _tree(tmp_path, "facts", {"parked": [_script("101", "space", title="Facts that sound fake")]})
    monkeypatch.setattr(lf, "ROOT", tmp_path)
    assert [s["id"] for s in lf.candidates("facts", {"used": [], "made": []})] == ["101"]


def test_other_languages_keep_done_then_queue_and_ignore_parked(tmp_path, monkeypatch):
    spec = {"parked": [_script("101", "animals")], "queue": [_script("201", "x"), _script("202", "x")],
            "done": [_script("301", "x"), _script("302", "x")]}
    _tree(tmp_path, "facts_es", spec)
    monkeypatch.setattr(lf, "ROOT", tmp_path)
    assert [s["id"] for s in lf.candidates("facts_es", {"used": ["302"], "made": []})] == ["301", "202", "201"]


def test_space_first_alternates_and_partitions():
    assert lf.space_turn("facts", {"used": [], "made": []})
    assert lf.space_turn("facts", {"used": [], "made": [{"ep": 1}]})  # old records have no flag
    assert not lf.space_turn("facts", {"used": [], "made": [{"ep": 3, "space": True}]})
    assert lf.space_turn("facts", {"used": [], "made": [{"ep": 3, "space": True}, {"ep": 4, "space": False}]})
    assert not lf.space_turn("facts_es", {"used": [], "made": []})
    s = [_script("1", "animals"), _script("2", "space"), _script("3", "body"), _script("4", "space, Earth and extreme nature"), _script("5", "geography", title="Countries with crazy facts"), _script("6", "animals", title="Starfish are weird"), _script("7", "body", title="Astronauts grow taller")]
    assert [x["id"] for x in lf.space_first(s)] == ["2", "4", "7", "1", "3", "5", "6"]
    assert all(titles_ok(h) for h in lf.SPACE_HOOKS)


def titles_ok(h):
    import titles
    return titles.avoid_free(h) and len(h) < 60


def test_intro_never_promises_that_every_fact_is_true():
    import longform_facts as LF
    for ch, L in LF.LANG.items():
        assert not any(w in L["intro"].lower() for w in ("is true", "are true", "son reales", "est vrai", "verdadeiros", "stimmt")), ch
