"""Simulated what-if Shorts: numbers, counter, rules, the switch and the place in make_video. No Blender, no voice."""
import copy, hashlib, json, random, sys
from pathlib import Path
from types import SimpleNamespace
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import sim_core as C

SCRIPTS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for d in ("queue", "done") for p in sorted((C.QUEUE.parent / d).glob("*.json"))}
COW = SCRIPTS["sim-001"]


def checked(s):
    s = copy.deepcopy(s); s["fact_check"] = {"date": "2026-12-24", "pass": 2, "by": "tester", "key": C.facts_key(s)}; return s


@pytest.mark.parametrize("sid", sorted(SCRIPTS))
def test_script_is_complete(sid):
    s = SCRIPTS[sid]
    assert s["id"] == sid and C.check(s, final=False) == []
    slow = [] if s.get("hook_shots") else ["no shot list: too slow for the pace rule, rebuild it first (docs/sim-shorts.md)"]
    assert C.check(checked(s)) == slow and (not slow or not C.approved(s))   # an old slow one can never be posted


def test_every_scene_has_code_and_a_script():
    src = (ROOT / "src/sim_scenes.py").read_text(encoding="utf-8")
    body = src[src.index("\nSCENES ="):].split("\n\n")[0] + (ROOT / "src/sim_fast_scenes.py").read_text(encoding="utf-8").split("\nSCENES =")[1]
    assert all(f'"{x}"' in body for x in C.SCENES)
    assert {s["scene"] for s in SCRIPTS.values()} == set(C.SCENES)


def test_unchecked_script_never_final():
    s = copy.deepcopy(COW); s["fact_check"] = {"pass": 1, "by": "writer"}
    assert any("second fact check" in x for x in C.check(s))


def _bad(change):
    s = checked(COW); change(s); return " ".join(C.check(s, final=False))


def test_check_catches_wrong_numbers():
    assert "calculation gives" in _bad(lambda s: s["calc"]["inputs"][3].update(value="900"))          # another cow, same text
    assert "does not say" in _bad(lambda s: s["lines"][6].update(text="So keep tying. At 80,000, her feet leave the grass."))
    assert "is not 56000" in _bad(lambda s: (s["lines"][6].update(text="So keep tying. At 80,000, her feet leave the grass."), s["calc"]["says"][5].update(phrase="80,000")))
    assert "has no calculation" in _bad(lambda s: s["lines"][4].update(text="Down in the field, 7 more cows are already asking."))
    assert "was not opened" in _bad(lambda s: s["sources"][0].update(checked="search"))
    assert "dashes" in _bad(lambda s: s["lines"][4].update(text="Down in the field \u2014 the next cow is already asking."))
    assert "must be the question" in _bad(lambda s: s.update(hook="This is how many balloons lift a cow."))


def test_claim_title_note_and_number_words_need_their_calculation():
    assert "line claim: 90 has no calculation" in _bad(lambda s: s.update(claim=s["claim"] + ", and it flies for 90 years"))
    assert "does not say" in _bad(lambda s: s.update(claim=s["claim"].replace("56,000", "66,000")))
    assert "line title: Five has no" in _bad(lambda s: s.update(title="How Many Balloons Would Lift Five Cows?")) and "line note: 9 has" in _bad(lambda s: s.update(note="9 BALLOONS SHOWN"))
    assert "ninety has no calculation" in _bad(lambda s: s["lines"][3].update(text="Goodbye, ninety million dogs."))
    for t, v in {"ninety million people": 9e7, "4.2 trillion years": 4.2e12, "one thousandth": .001, "two hundred five": 205, "ten minutes": 10, "a tenth": .1, "56,000 balloons": 56000, "the cow": None}.items(): assert C.number_in(t) == (v if v is None else pytest.approx(v)), t


def test_an_edit_after_the_second_check_needs_a_new_check():
    ok = checked(COW); assert C.check(ok) == []
    for change in (lambda s: s["sources"][0].update(url="https://example.org/other"), lambda s: s.update(claim=s["claim"].replace("party ", "")), lambda s: s["calc"]["inputs"][0].update(quote="other words"), lambda s: s["lines"][3].update(text="So long, dog.")):
        s = copy.deepcopy(ok); change(s); assert any("after the second fact check" in x for x in C.check(s))
    s = copy.deepcopy(ok); del s["fact_check"]["key"]; assert any("after the second" in x for x in C.check(s))


def test_calc_is_plain_arithmetic():
    assert C.calc("2 * sqrt(x) ** 2", {"x": 9}) == pytest.approx(18)
    for e in ("__import__('os')", "x.real", "open('a')", "True"):
        with pytest.raises((ValueError, KeyError)): C.calc(e, {"x": 1})


@pytest.mark.parametrize("sid", sorted(SCRIPTS))
def test_counter_runs_up_and_ends_on_the_spoken_number(sid):
    s = SCRIPTS[sid]; plan = C.counter(s); beats = [[i * 5.0, i * 5.0 + 5] for i in range(len(plan))]
    assert C.count_at(plan, beats, 0) is None or s.get("hook_num")   # the question owns the first second
    for i, p in enumerate(plan):
        if not p or p.get("hold"): continue
        got = [r[1] for k in range(50) if (r := C.count_at(plan, beats, i * 5 + k * .1)) or not p.get("wait")] + [C.count_at(plan, beats, i * 5 + 4.99999)[1]]
        up = p["to"] >= p["from"]
        assert all((b >= a - 1e-30) if up else (b <= a + 1e-30) for a, b in zip(got, got[1:])) and got[-1] == pytest.approx(p["to"], rel=1e-3)
    said = {round(y["is"], 12) for y in s["calc"]["says"]}
    ends = [p["to"] for p in plan if p and not p.get("hold")]
    assert any(abs(e - x) <= .06 * abs(x) for e in ends for x in said if x), "no counter ends near a spoken number"


def test_tiny_numbers_are_written_out():
    assert C.fmt(2.531e-14, "tiny") == "0.000000000000025" and C.fmt(0, "tiny") == "0" and C.fmt(56000.4) == "56,000"


# ---------------------------------------------------------------- the switch
def ready(s, folder):
    """s with a finished video in folder that somebody looked at."""
    folder.mkdir(parents=True, exist_ok=True); f = folder / f"{s['id']}.mp4"; f.write_bytes(s["id"].encode())
    return s | {"render": {"file": f.name, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "key": C.render_key(s), "seconds": 26.0, "looked": "tester", "pace": {"cuts_seen": 20},
                         "heard": {"how": "person", "by": "tester", "date": "2026-12-24", "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}}}


@pytest.fixture(autouse=True)
def _folder(tmp_path, monkeypatch): monkeypatch.setattr(C, "READY", tmp_path / "ready"); monkeypatch.setattr(C, "past_views", list)


def _queue(tmp_path, *scripts):
    for s in scripts: (tmp_path / f"{s['id']}.json").write_text(json.dumps(ready(s, tmp_path / "ready")))
    return tmp_path


def test_switch_file_names_its_rule():
    d = json.loads(C.SWITCH.read_text(encoding="utf-8"))
    assert isinstance(d["on"], bool) and d["gap"] >= 3 and d["max"] in (6, 12) and (ROOT / d["rule"]).exists()


def test_off_means_nothing_is_picked(tmp_path):
    q = _queue(tmp_path, checked(COW))
    for cfg in ({"on": False}, {"on": "true"}, {"on": 1}, {"gap": 0}): assert C.pick([], cfg, q) is None
    assert C.pick([], {"on": True, "gap": 4, "max": 6}, q)[1]["id"] == "sim-001"


def test_gap_max_and_second_check(tmp_path):
    on, sim, other = {"on": True, "gap": 4, "max": 2}, {"arms": {"format": "sim"}}, {"arms": {"voice": "x"}}
    q = _queue(tmp_path, SCRIPTS["sim-001"] | {"fact_check": {"pass": 1, "by": "writer"}}, checked(SCRIPTS["sim-002"]))
    assert C.pick([other], on, q)[1]["id"] == "sim-002"          # the one without a second check waits
    assert C.pick([sim] + [other] * 3, on, q) is None and C.pick([sim] + [other] * 4, on, q)
    assert C.pick([sim, sim] + [other] * 9, on, q) is None


def test_only_the_video_somebody_looked_at_is_posted(tmp_path):
    q = _queue(tmp_path, checked(COW)); p = q / "sim-001.json"; s = json.loads(p.read_text()); on = {"on": True}
    assert C.ready_error(s) is None and C.pick([], on, q)
    for bad in ({"render": None}, {"note": "NEW NOTE"}, {"voice": "bf_emma"}, {"render": s["render"] | {"looked": ""}}, {"render": s["render"] | {"heard": ""}}, {"render": s["render"] | {"heard": "Jacob"}}, {"render": s["render"] | {"heard": s["render"]["heard"] | {"how": "speech-to-text", "by": ", no person listened"}}}, {"render": s["render"] | {"heard": s["render"]["heard"] | {"sha256": "0"}}}, {"card_y": 500}, {"render": s["render"] | {"sha256": "0"}}):
        p.write_text(json.dumps(s | bad)); assert C.ready_error(s | bad) and C.pick([], on, q) is None
    bare = s | {"render": {k: v for k, v in s["render"].items() if k != "pace"}}; p.write_text(json.dumps(bare)); assert "pace" in C.ready_error(bare) and C.pick([], on, q) is None   # an animatic
    p.write_text(json.dumps(s)); (tmp_path / "ready/sim-001.mp4").write_bytes(b"other"); assert C.pick([], on, q) is None


def test_a_fault_in_the_next_approved_one_gives_a_normal_short(tmp_path):
    q = _queue(tmp_path, checked(COW), checked(SCRIPTS["sim-002"])); on = {"on": True}; p = q / "sim-001.json"; good = p.read_text(); assert C.pick([], on, q)[1]["id"] == "sim-001"
    s = json.loads(good)
    for bad in (json.dumps(s | {"note": "NEW"}), json.dumps(s | {"render": None}), "{broken"): p.write_text(bad); assert C.pick([], on, q) is None    # not the next simulated one
    p.write_text(json.dumps(s | {"fact_check": {"pass": 1, "by": "writer"}})); assert C.pick([], on, q)[1]["id"] == "sim-002"      # not approved yet is no fault


REAL_READY = C.READY
def test_every_approved_script_in_the_queue_can_be_posted():
    """A fault here would hold the whole test back, so it must be seen before the slot comes."""
    for p in sorted(C.QUEUE.glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        if C.approved(s): assert C.check(s) == [] and C.ready_error(s, REAL_READY) is None, p.name


def test_a_source_must_state_the_number_and_back_one():
    assert "the quote does not state" in _bad(lambda s: s["calc"]["inputs"][3].update(quote="Holstein cows are heavy"))
    assert "backs no number" in _bad(lambda s: s["sources"].append({"name": "spare", "url": "https://example.org", "checked": "opened"}))
    for v, q, u in (("12756000", "a diameter of 12,756 kilometers", "m"), ("365.25 * 86400", "365.25 days", "s"), ("8e9", "about 8 billion people", "people"), ("0.0291", "29.1 ± 2.8 g", "kg"), ("6.674184e-11", "values of 6.674184 x 10-11", ""),
                    ("1335000000 * 1e9", "1,335,000,000 cubic kilometers", "cubic metres"), ("0.30", "cumulus .25-.30 g", "g per cubic metre"), ("0.038", "3.8 cm/year", "m per year"), ("0.0035", "3.5 to 4.0 g a day", "kg a day")): assert C.in_quote(v, q, u), v
    for v, q, u in (("12756000", "12,742 kilometers", "m"), ("8e9", "billions of people", "people"), ("681", "6.81 kg", "kg"), ("6810", "681 kg", "kg"), ("1335000000 * 1e9", "about 10 oceans", "cubic metres"), ("12756", "12,756 kilometers", "m"), ("1335000000 * 1e6", "1,335,000,000 cubic kilometers", "cubic metres")): assert not C.in_quote(v, q, u), (v, q)


def test_labels_on_the_picture_say_only_what_the_voice_says():
    tag = lambda t, at=(0, 1): _bad(lambda s: s["lines"][6].update(tags=[{"text": t, "at": list(at)}]))
    assert tag("56,000 BALLOONS") == "" and "not spoken there" in tag("57,000 BALLOONS") and "not spoken there" in tag("TEN COWS") and "a time inside" in tag("COW", (.5, 1.2))
    a = copy.deepcopy(COW); a["lines"][3]["tags"] = [{"text": "COW", "at": [0, 1]}]; assert C.facts_key(a) != C.facts_key(COW) and C.render_key(a) != C.render_key(COW)


def test_a_waiting_counter_shows_no_zero():
    s = SCRIPTS["sim-010"]; plan = C.counter(s); beats = [[i * 5.0, i * 5.0 + 5] for i in range(len(plan))]
    assert C.count_at(plan, beats, 20.5) is None and C.count_at(plan, beats, 24.99)[1] == 58


def test_listening_record_names_the_model_and_the_file():
    rep = {"sha256": "a", "models": [{"name": "whisper x", "words": 60, "misheard_words": 1, "misheard": [{"second": 2.0, "script": "balloons", "heard": "baboons"}]}]}
    h = C.heard_record(rep, "a", "2026-12-24"); assert h["how"] == "speech-to-text" and "no person listened" in h["by"] and h["misheard"][0]["heard"] == "baboons"
    with pytest.raises(ValueError): C.heard_record(rep, "b", "2026-12-24")
    rep["models"][0]["misheard_words"] = 20
    with pytest.raises(ValueError): C.heard_record(rep, "a", "2026-12-24")
    for models in ([], [{"name": "", "words": 60, "misheard_words": 0, "misheard": []}], [{"name": "x", "words": 0, "misheard_words": 0, "misheard": []}]):   # nothing listened
        with pytest.raises(ValueError): C.heard_record({"sha256": "a", "models": models}, "a", "2026-12-24")
    assert C.heard_record("Anna", "a", "2026-12-24")["how"] == "person"
    for s in SCRIPTS.values():   # what is stored: an approved render, or nothing
        if s.get("fact_check", {}).get("pass") == 2 and (h := (s.get("render") or {}).get("heard")): assert h["sha256"] == s["render"]["sha256"] and h["how"] in ("speech-to-text", "person")


def test_listening_tool_lists_the_misheard_words():
    import sim_listen
    said = sim_listen.spoken(COW); words = " ".join(said).split(); heard = [(w, k * .4) for k, w in enumerate(words)]
    assert sim_listen.result("m", said, heard)["misheard"] == []
    k = next(i for i, w in enumerate(words) if w.startswith("cow")); heard[k] = ("elephant", k * .4); bad = sim_listen.result("m", said, heard)["misheard"]
    assert len(bad) == 1 and "elephant" in bad[0]["heard"] and "cow" in bad[0]["script"].lower()


def test_frames_split_in_pieces_cover_every_frame_once():
    y = (ROOT / ".github/workflows/sim-shorts.yml").read_text(encoding="utf-8"); n = 857
    assert "::8" in y and "range(8)" in y and sorted(f for k in range(8) for f in range(n)[k::8]) == list(range(n)) and "upload_youtube" not in y


def _vids(sims, others, eng=(.4, .4)):
    row = lambda i, v, fmt, e: {"published": f"2027-01-{i + 1:02d}T00:00:00+00:00", "views_24h": v, "eng_share": e, "arms": {"format": "sim"} if fmt else {}}
    return [row(k, v, True, eng[0]) for k, v in enumerate(sims)] + [row(k, v, False, eng[1]) for k, v in enumerate(others)]


def test_written_rule():
    old = [{"published": "2026-12-20T00:00:00+00:00", "views_24h": 9999, "eng_share": .9, "arms": {}}] * 9   # before the test: never compared
    w = lambda *a, **k: C.verdict(old + _vids(*a, **k))[0]
    assert C.verdict(old)[0] == "WAIT" and w([900] * 6, [500] * 5) == "WAIT" and w([900] * 5, [500] * 9) == "WAIT"
    assert w([900] * 6, [500] * 9) == "CONTINUE" and w([600] * 6, [500] * 9) == "STOP" and w([900] * 6, [500] * 9, eng=(.3, .4)) == "STOP"
    assert w([100] * 3, [500] * 9) == "STOP" and w([100, 100, 300], [500] * 9) == "WAIT"


def test_pick_obeys_the_written_rule(tmp_path):
    q = _queue(tmp_path, checked(COW)); sim, other = {"arms": {"format": "sim"}}, {"arms": {}}; six = ([sim] + [other] * 4) * 6; on = {"on": True, "gap": 4, "max": 12}
    assert C.pick(six[:15], on, q, videos=_vids([100] * 3, [500] * 9)) is None and C.pick(six[:15], on, q, videos=_vids([900] * 3, [500] * 9))   # stop early
    assert C.pick(six, on, q, videos=[]) is None and C.pick(six, on, q, videos=_vids([900] * 6, [500] * 3)) is None      # after six: not before the rule says CONTINUE
    assert C.pick(six, on, q, videos=_vids([600] * 6, [500] * 9)) is None and C.pick(six, on, q, videos=_vids([900] * 6, [500] * 9))
    assert C.pick(six, on | {"max": 6}, q, videos=_vids([900] * 6, [500] * 9)) is None


def test_a_fault_while_picking_costs_no_slot(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "SWITCH", tmp_path / "broken.json"); (tmp_path / "broken.json").write_text("{broken"); assert C.pick([]) is None
    monkeypatch.setattr(C, "verdict", lambda v: 1 / 0); assert C.pick([{"arms": {"format": "sim"}}], {"on": True}, _queue(tmp_path / "q", checked(COW)) if (tmp_path / "q").mkdir() is None else 0) is None


def test_assumption_line_is_readable_on_a_phone():
    import sim_shorts
    assert sim_shorts.NOTE_PX >= 50 and sim_shorts.NOTE_FAST_PX >= 65   # of 1080: 5 and 6% of the width


# ---------------------------------------------------------------- pace: the owner found the first ones too slow
FAST = sorted(k for k, s in SCRIPTS.items() if s.get("hook_shots"))
def _shots(*lengths):
    t, out = 0, []
    for k, d in enumerate(lengths): out.append({"view": f"v{k}", "start": round(t, 3), "end": round(t + d, 3)}); t += d
    return out, t


def test_pace_rule_stops_slow_videos():
    ok, t = _shots(*[2.0] * 12); beat = [2.0 * k for k in range(12)]; assert C.pace(ok, beat, t, 70) == [] and C.pace(ok, beat, t, 70, beat[1:]) == []
    slow, t2 = _shots(*[2.0] * 10, 3.1, 1.0); assert "over 3" in " ".join(C.pace(slow, [k for k in range(24)], t2))
    assert "11 needed" in " ".join(C.pace(*(lambda s: (s[0], beat, s[1]))(_shots(*[2.9] * 8)))) and "no shot list" in C.pace([], beat, 24)[0]
    assert "under one per 3 s" in " ".join(C.pace(ok, beat[:7], t)) and "no sound from 0.0 to 4.0" in " ".join(C.pace(ok, beat[2:], t))
    assert "no cut from 10.0 to 14.0" in " ".join(C.pace(ok, beat, t, 70, [x for x in beat[1:] if x != 12]))     # planned, but nobody can see it
    assert "words a minute" in " ".join(C.pace(ok, beat, t, 90)) and "follows itself" in " ".join(C.pace([x | {"view": "a"} for x in ok], beat, t)) and "s long" in " ".join(C.pace(ok, beat, 31))


@pytest.mark.parametrize("sid", FAST)
def test_fast_scripts_keep_the_pace_and_know_their_pictures_and_sounds(sid):
    import re, sim_shorts, sim_sounds
    s = SCRIPTS[sid]; b = sim_shorts.rough_beats(s); shots = C.shots_of(s, b); fx = sorted(e[0] for x in shots for e in x["sfx"]); scenes = (ROOT / "src/sim_fast_scenes.py").read_text(encoding="utf-8")
    assert not [e for e in C.pace(shots, fx, b[-1][1]) if "needed" in e or "sound" in e or "follows itself" in e]
    body = scenes[scenes.index(f"def scene_{s['scene']}()"):].split("\ndef scene_")[0]; assert {x["view"] for x in shots} <= set(re.findall(r'@S\.view\("(\w+)"\)', body))
    assert all(x["sfx"] and x["sfx"][0][0] - x["start"] < .2 for x in shots), "a cut without a sound"
    assert {e[1] for x in shots for e in x["sfx"]} <= set(sim_sounds.SOUNDS) | set(__import__("sfx").SFX)
    assert s["lines"][s["note_line"] - 1] and C.render_key(s) != C.render_key(s | {"note_line": 1 + s["note_line"] % len(s["lines"])})


def test_a_step_that_stands_twice_is_an_error():
    assert "twice" in _bad(lambda s: s["calc"]["steps"].append(dict(s["calc"]["steps"][-1])))


def test_word_at_and_shots_follow_the_words():
    assert C.word_at("One. Two three", "two") == pytest.approx(8 / 18) and C.word_at("x", .5) == .5
    with pytest.raises(ValueError): C.word_at("One", "two")
    assert "is not in the line" in _bad(lambda s: s["lines"][0]["shots"][1].update(at="nowhere")) and "has no shot" in _bad(lambda s: s["lines"][0].update(shots=[])) and "note_line" in _bad(lambda s: s.pop("note_line"))


def test_words_are_timed_by_what_is_said(monkeypatch):
    """"2,600" is short on paper and long in the voice; a word after a breath starts where the voice does; no caption runs over a full stop."""
    import sim_shorts as M
    w = C.word_times("Fill the living room: 2,600.", "Fill the living room. Twenty-six hundred."); assert len(w) == 5 and w[4][0] < .57 and w[4][1] == pytest.approx(1) and all(a[1] <= b[0] + 1e-9 for a, b in zip(w, w[1:]))
    w = C.word_times("350 tonnes of TNT.", "Three hundred fifty tonnes of T N T."); assert .35 < w[1][0] < .55 and w[3][0] < .85
    w = C.word_times("Then we land. 350 tonnes.", "Then we land. Three hundred fifty tonnes.", [[.28, .33], [.9, .95]]); assert w[2][1] == pytest.approx(.28) and w[3][0] == pytest.approx(.33)
    for s in (SCRIPTS[k] for k in FAST):
        b = M.rough_beats(s); caps = M.captions(s, b, M.words_of(s, b)); assert all(x[1] == pytest.approx(y[0]) for x, y in zip(caps, caps[1:])) and caps[-1][1] == b[-1][1]
        assert [c[2][c[3]] for c in caps] == " ".join(l["text"] for l in s["lines"]).split() and not any(w[-1] in ".?!:" for c in caps for w in c[2][:-1])


def test_the_cow_lifts_what_the_picture_shows():
    v = C.values(COW); assert v["hundred_g"] >= v["bell_g"] and v["room_kg"] > v["dog_kg"] and v["twenty_kg"] > v["fence_and_farmer"]


def test_long_pauses_are_cut_and_cuts_are_seen_in_the_pictures(tmp_path):
    import numpy as np, sim_shorts as M
    from PIL import Image
    sr = M.R.SR; word = np.sin(np.arange(int(.4 * sr)) * .1).astype(np.float32) * .5; x = np.concatenate([np.zeros(sr // 2), word, np.zeros(sr // 2), word, np.zeros(sr // 2)]).astype(np.float32); y = M.squeeze(x)
    assert max(d for _, d in M.silences(y)) <= C.PAUSE and .8 < len(y) / sr < 1.1
    files = []
    for k in range(30):
        im = Image.new("RGB", (54, 96), (40, 90, 200) if k < 12 else (200, 80, 30)); im.paste((250, 250, 250), (k, 20, k + 12, 40)); files.append(tmp_path / f"{k:05d}.png"); im.save(files[-1])
    assert M.find_cuts(files) == [.4]   # the moving block is no cut


def test_finish_refuses_a_slow_video(tmp_path, monkeypatch):
    import sim_shorts as M
    from PIL import Image
    s = SCRIPTS["sim-001"]; b = [[0, 1], [1, 2]]; (tmp_path / "frames").mkdir(); [Image.new("RGB", (54, 96)).save(tmp_path / f"frames/{k:05d}.jpg") for k in range(60)]
    (tmp_path / "plan.json").write_text(json.dumps({"key": C.render_key(s), "total": 2.0, "beats": b, "shots": [{"view": "a", "start": 0, "end": 2.0}], "report": {"sounds": []}}))
    with pytest.raises(ValueError, match="pace rule"): M.finish(s, tmp_path, tmp_path / "x.mp4")


# ---------------------------------------------------------------- make_video
def _make(tmp_path, monkeypatch, picked):
    import make_video as M, facts, learn, sim_shorts
    monkeypatch.setattr(M, "ROOT", tmp_path); monkeypatch.setattr(learn, "sp", lambda name, ch: tmp_path / f"{name}_{ch}.json")
    monkeypatch.setattr(facts, "next_script", lambda ch, skip=(): (tmp_path / "x.json", {"id": "900", "title": "T", **NEXT}))
    monkeypatch.setattr(C, "pick", lambda made: picked); monkeypatch.setattr(sim_shorts, "sheet", lambda *a, **k: None)
    monkeypatch.setattr(learn, "choose", lambda *a, **k: (_ for _ in ()).throw(LookupError("normal Short")))
    M.make_facts(SimpleNamespace(channel="facts", out="out", tries=1), 1, random.Random(1))


NEXT = {}


def _picked(tmp_path):
    q = tmp_path / "scripts/facts_sim/queue"; q.mkdir(parents=True); s = ready(checked(COW), tmp_path / "ready"); p = q / "sim-001.json"; p.write_text(json.dumps(s)); return p, s


def test_sim_short_is_recorded_and_its_script_moved(tmp_path, monkeypatch):
    _make(tmp_path, monkeypatch, _picked(tmp_path))
    meta = json.loads(next((tmp_path / "out").glob("*.json")).read_text()); made = json.loads((tmp_path / "made_facts.json").read_text())
    assert meta["arms"]["format"] == made[0]["arms"]["format"] == "sim" and "voice" not in meta["arms"] and meta["script"] == "sim-001" and meta["duration"] == 26.0
    assert (tmp_path / "scripts/facts_sim/done/sim-001.json").exists() and not (tmp_path / "scripts/facts_sim/queue/sim-001.json").exists()
    assert next((tmp_path / "out").glob("*.mp4")).read_bytes() == b"sim-001" and not (tmp_path / "ready/sim-001.mp4").exists()
    assert len(meta["title"]) <= 100 and len(meta["description"]) < 5000 and "\u2014" not in meta["description"] and "pubmed" in meta["description"]


def test_any_fault_falls_back_to_the_normal_short(tmp_path, monkeypatch):
    p = _picked(tmp_path); (tmp_path / "ready/sim-001.mp4").unlink()
    with pytest.raises(LookupError): _make(tmp_path, monkeypatch, p)
    assert not list((tmp_path / "out").iterdir()) and not (tmp_path / "made_facts.json").exists() and p[0].exists()


def test_dated_script_goes_before_a_sim(tmp_path, monkeypatch):
    monkeypatch.setitem(NEXT, "post_until", "2026-12-25")
    with pytest.raises(LookupError): _make(tmp_path, monkeypatch, _picked(tmp_path))


def test_every_description_is_postable():
    import sim_shorts
    for s in SCRIPTS.values():
        d = sim_shorts.description(s)
        assert len(d) < 4900 and not any(c in d for c in "<>\u2013\u2014") and all(x["url"] in d for x in s["sources"]) and "AI narration" in d
        for x in s["calc"]["inputs"]: assert f"{x['name'].replace('_', ' ')} = " in d and x.get("assumed", "") in d   # a viewer can repeat the sum
    assert "62 kg adult" in sim_shorts.description(SCRIPTS["sim-003"]) and "62 kg adult" in sim_shorts.description(SCRIPTS["sim-005"])


def test_beats_leave_no_silence_at_the_loop():
    import sim_shorts
    b = sim_shorts.beats_of(COW, [2, 3, 3])
    assert b[0][0] == 0 and all(x[1] == y[0] for x, y in zip(b, b[1:])) and b[-1][1] - b[-1][0] == pytest.approx(3.1)
