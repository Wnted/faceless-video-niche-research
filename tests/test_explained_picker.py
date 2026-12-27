"""Explained picker (order, alternation, used, date gate) and the title/thumbnail/insight rules of check_explained.py."""
import datetime as dt, json, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import check_explained as C, fact_cards as F, longform_explained as L

NOW = dt.datetime(2027, 3, 20, 14, 17, tzinfo=dt.timezone.utc)
E, S = [{"id": "x", "style": "explained"}], [{"id": "x", "style": "scene"}]


def sc(i, order=None, style=None, **kw):
    return {"id": i, **({"order": order} if order is not None else {}), **({"style": style} if style else {}), **kw}


def test_order_beats_id_and_missing_order_goes_last():
    q = [sc("001"), sc("005", 20), sc("012", 10), sc("002")]
    used, got = [], []
    while (s := L.pick(q, used, S, NOW)): used.append(s["id"]); got.append(s["id"])
    assert got == ["012", "005", "001", "002"]


def test_alternates_styles_then_falls_back():
    q = [sc("012", 10), sc("005", 20), sc("013", 110, "scene"), sc("014", 120, "scene"), sc("011", 30)]
    used, made, got = [], list(E), []
    while (s := L.pick(q, used, made, NOW)):
        used.append(s["id"]); made.append({"id": s["id"], "style": s.get("style", "explained")}); got.append(s["id"])
    assert got == ["013", "012", "014", "005", "011"]


def test_first_upload_is_explained():
    assert L.pick([sc("013", 1, "scene"), sc("012", 10)], [], [], NOW)["id"] == "012"


def test_used_is_skipped_and_empty_queue_gives_none():
    assert L.pick([sc("012", 10), sc("005", 20)], ["012"], S, NOW)["id"] == "005"
    assert L.pick([sc("012", 10)], ["012"], S, NOW) is None
    assert L.pick([], [], [], NOW) is None


@pytest.mark.parametrize("now,want", [("2027-03-13T23:59", "005"), ("2027-03-14T00:00", "021"), ("2027-08-02T09:00", "021"), ("2027-08-03T00:00", "005")])
def test_date_gate(now, want):
    q = [sc("005", 20), sc("021", 60, post_from="2027-03-14", post_until="2027-08-02")]
    assert L.pick(q, [], S, dt.datetime.fromisoformat(now).replace(tzinfo=dt.timezone.utc))["id"] == want


def test_due_script_ignores_alternation_and_bad_date_is_never_made():
    due = sc("021", 60, post_from="2027-03-14", post_until="2027-08-02")
    assert L.pick([sc("013", 1, "scene"), due], [], E, NOW)["id"] == "021"
    assert L.pick([sc("013", 1, "scene"), due], ["021"], E, NOW)["id"] == "013"
    assert L.pick([sc("005", 20, post_from="next spring")], [], S, NOW) is None


def test_window_that_closes_first_wins():
    q = [sc("030", 1, post_from="2027-03-01", post_until="2027-05-01"), sc("031", 2, post_from="2027-03-01", post_until="2027-03-25")]
    assert L.pick(q, [], S, NOW)["id"] == "031"


@pytest.mark.parametrize("fc,made", [({"pass": 1}, False), ({}, False), (None, False), ({"pass": "2"}, False), ({"pass": 2, "by": "x"}, True)])
def test_script_waits_for_its_second_fact_check(fc, made):
    for dates in ({}, {"post_from": "2027-03-14", "post_until": "2027-08-02"}):  # a dated script inside its window waits as well
        got = L.pick([sc("019", 1, fact_check=fc, **dates), sc("009", 90)], [], S, NOW)["id"]
        assert got == ("019" if made else "009")
    assert (L.pick([sc("019", 1, fact_check=fc)], [], S, NOW) is not None) is made


def test_named_unchecked_script_is_not_made_for_upload(tmp_path, monkeypatch, capsys):
    (tmp_path / "019.json").write_text(json.dumps(sc("019", fact_check={"pass": 1}, chapters=[])))
    monkeypatch.setattr(L, "QUEUE", tmp_path); monkeypatch.setattr(L, "STATE", tmp_path / "none.json")
    monkeypatch.setattr(sys, "argv", ["x", "--id", "019"])
    L.main()
    assert "waiting for the second fact check, not made: 019" in capsys.readouterr().out


def test_new_space_scripts_wait_until_checked():
    for i in ("019", "020", "021"):
        p = L.QUEUE / f"{i}.json"
        if p.exists():
            s = json.loads(p.read_text(encoding="utf-8")); assert "fact_check" in s and L.needs_check(s) == (s["fact_check"]["pass"] < 2)


def test_real_queue_runs_in_the_planned_order():
    q = [json.loads(p.read_text(encoding="utf-8")) for p in L.QUEUE.glob("*.json")]
    q = [{k: v for k, v in s.items() if k != "fact_check"} for s in q if s["id"] in {"012", "005", "011", "019", "020", "021", "009", "022", "023"}]  # order once all are checked
    for l in (l for s in q for c in s["chapters"] for l in c["lines"]): l["clips"] = l.get("clips") or ["pb:1"]  # ... and have picked clips (that lock: test_visual_gate.py)
    t0, used, got = dt.datetime(2026, 12, 24, 14, 17, tzinfo=dt.timezone.utc), [], []
    while (s := L.pick(q, used, S, t0)): used.append(s["id"]); got.append(s["id"])
    assert got == [i for i in ("019", "023", "020", "022", "012", "009", "005", "011") if i in {s["id"] for s in q}]  # 021 waits for its date


def test_parked_scripts_are_out_of_the_queue():
    assert not {"002", "003", "004", "008"} & {p.stem for p in L.QUEUE.glob("*.json")}


def script(**kw):
    line = {"text": "word " * 32, "visual": "sky"}
    return {"id": "019", "topic": "space", "title": "What Would Kill You First on Every Planet?", "hook": "word " * 30, "thumb_text": "15 Seconds Left", "thumb_subject": "helmet",
            "chapters": [{"heading": "h", "lines": [line] * 8} for _ in range(6)], "sources": ["a", "b"],
            "insight": {"chapter": 5, "line": 8, "math": "63 / 6.36 = 9.9"}, **kw}


@pytest.mark.parametrize("change,err", [
    ({}, None), ({"thumb_text": "First Planet Killer"}, "thumb_text repeats"), ({"thumb_text": "Every Planets First"}, "thumb_text repeats"),
    ({"thumb_text": ""}, "thumb_text must be"), ({"thumb_text": 15}, "thumb_text must be"), ({"thumb_text": "It Has Four Words"}, "thumb_text must be"), ({"thumb_subject": None}, "missing thumb_subject"),
    ({"thumb_subject": "no_such_picture"}, "is not in assets"), ({"thumb_subject": "../SOURCES"}, "is not in assets"), ({"thumb_subject": "px:123"}, None), ({"thumb_subject": ["pb:1", "sun"]}, None),
    ({"thumb_subject": "brain"}, None), ({"title": "Planets, Explained"}, "title may not"), ({"title": "Planet Compilation"}, "title may not"), ({"title": "Planets #space"}, "title may not"),
    ({"insight": None}, "needs an insight"), ({"insight": {"chapter": 7, "line": 1, "math": "1 = 1"}}, "does not exist"),
    ({"insight": {"chapter": 0, "line": 1, "math": "1 = 1"}}, "does not exist"), ({"insight": {"chapter": 1, "line": 1, "math": "because"}}, "math"),
    ({"order": "10"}, "order must be"), ({"post_from": "soon"}, "post_from / post_until"), ({"post_from": "2027-03-02", "post_until": "2027-03-01"}, "after post_until"),
    ({"chapters": [{"heading": "h", "lines": [{"text": "word " * 32, "visual": "sky"}] * 11}] + [{"heading": "h", "lines": [{"text": "word " * 32, "visual": "sky"}] * 10}] * 4}, "chapter 1 has 382 words"),
    ({"fact_check": {"pass": 1}}, None), ({"fact_check": {"pass": 2}}, 'needs "by"'), ({"fact_check": {}}, "fact_check needs pass"),
    ({"length_test": True}, "words (want 3000-4300)")])
def test_checker_rules(tmp_path, change, err):
    f = tmp_path / "019.json"; f.write_text(json.dumps(script(**change)))
    e = C.check(f)
    assert (not e) if err is None else any(err in x for x in e), e


def test_old_scripts_keep_their_title_and_need_no_insight(tmp_path):
    f = tmp_path / "001.json"; f.write_text(json.dumps(script(id="001", title="The Zipper, Explained", insight=None)))
    assert not C.check(f)


def test_two_scripts_may_not_share_a_subject(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(C, "QUEUE", tmp_path)
    for i, sub in (("019", "helmet"), ("022", "helmet"), ("023", "sun")): (tmp_path / f"{i}.json").write_text(json.dumps(script(id=i, title=f"Why Is World {i} So Odd?", thumb_subject=sub)))
    with pytest.raises(SystemExit) as e: C.main()
    out = capsys.readouterr().out; assert e.value.code == 1 and "'helmet' is already used by 019.json" in out and "errors: 1" in out


def test_the_same_picture_under_another_spelling_is_still_shared(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(C, "QUEUE", tmp_path)
    for i, sub in (("019", "brain"), ("022", "quiz/brain"), ("023", ["px:123", "brain"])): (tmp_path / f"{i}.json").write_text(json.dumps(script(id=i, title=f"Why Is World {i} So Odd?", thumb_subject=sub)))
    with pytest.raises(SystemExit): C.main()
    out = capsys.readouterr().out; assert out.count("'quiz/brain' is already used by 019.json") == 2 and "errors: 2" in out


def test_sky_events_have_two_sources_and_match_their_shorts():
    ev = json.loads((ROOT / "data" / "sky_events_2027.json").read_text(encoding="utf-8"))["events"]
    assert len([e for e in ev if not e.get("extra")]) == 6
    for e in ev:
        assert len({s["url"] for s in e["sources"]}) >= 2 and (any(s["authority"] for s in e["sources"]) or (e.get("extra") and e.get("authority_open"))), e["id"]
        if "eclipse" in e["id"]: assert "ISO 12312-2" in e["eye_safety"]
        day = dt.date.fromisoformat(e["time_utc"][:10]); a, b = dt.date.fromisoformat(e["post_from"]), dt.date.fromisoformat(e["post_until"])
        assert a <= b < day
        if not e.get("extra"): assert 7 <= (day - b).days <= (day - a).days <= 10, e["id"]
        name = Path(e["short"]).name  # the second check moves it: to_check -> queue -> done
        p = next((ROOT / "scripts" / "facts" / d / name for d in ("to_check", "queue", "done", "parked") if (ROOT / "scripts" / "facts" / d / name).exists()), None)
        if p:
            s = json.loads(p.read_text(encoding="utf-8")); assert (s["post_from"], s["post_until"]) == (e["post_from"], e["post_until"]), name


def test_every_chapter_carries_the_maps_and_cards_of_the_script():
    s = {"topic": "t", "title": "T", "hook": "H", "maps": {"m": {"scene": "x"}}, "cards": {"c": {"card": "y"}}, "chapters": [{"heading": "A", "lines": []}, {"heading": "B", "lines": []}]}
    for i, ch in enumerate(s["chapters"]):
        got = L.chapter_script(s, i, ch)
        assert got["maps"] == s["maps"] and got["cards"] == s["cards"]
    assert "maps" not in L.chapter_script({"title": "T", "hook": "H"}, 0, s["chapters"][0])


def test_a_drawing_must_be_defined_and_shown():
    s = {"cards": {"a": F.DEMO["demo-share"]}, "chapters": [{"lines": [{"clips": ["card:a", "card:a@2", "pb:1"], "hook_clips": ["pb:2"]}]}]}
    assert C.check_drawn(s) == []
    s["chapters"][0]["lines"][0]["clips"] = ["card:b", "map:a"]
    assert len(C.check_drawn(s)) == 3  # card b and map a are not defined, card a is never shown
    for bad in ("card:a@4", "card:a@", "card:", "card:999/a"):
        s["chapters"][0]["lines"][0]["clips"] = ["card:a", bad]; assert len(C.check_drawn(s)) == 1, bad
    s["chapters"][0]["lines"][0]["clips"] = ["card:a"]; s["cards"]["a"] = {"card": "share", "parts": []}
    assert len(C.check_drawn(s)) >= 1  # it is defined, but it cannot be drawn


def test_every_waiting_script_has_its_drawings():
    for f in sorted((ROOT / "scripts" / "longform_explained").glob("*/*.json")):
        assert C.check_drawn(json.loads(f.read_text(encoding="utf-8"))) == [], f.name
