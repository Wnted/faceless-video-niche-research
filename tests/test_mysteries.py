"""data/mysteries.json: every case is proven, its printed reasoning is the solver's, and the video shows the same thing."""
import itertools, re, sys
from collections import Counter
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "products")]
import mystery_gen as G
import mystery_video as V

CASES = G.load()["cases"]
IDS = [c["id"] for c in CASES]
each = pytest.mark.parametrize("case", CASES, ids=IDS)


# ---- a second solver that shares no code with mystery_gen: plain dicts, one arrangement at a time ----
def holds(e, w, case):
    P = lambda x: w["culprit"] if x == "culprit" else x if x in w["room"] else next(s for s in w["room"] if x in (w["room"][s], w["thing"][s]))
    order = [r["id"] for r in case["rooms"]]; tags = {x["id"]: x["tags"] for x in case["rooms"] + case["objects"]}; at = lambda x: order.index(w["room"][P(x)])
    k = e[0]
    if k == "same": return P(e[1]) == P(e[2])
    if k == "has": return e[2] in tags[w["room"][P(e[1])]] + tags[w["thing"][P(e[1])]]
    if k == "next": return abs(at(e[1]) - at(e[2])) == 1
    if k == "left": return at(e[1]) < at(e[2])
    if k == "not": return not holds(e[1], w, case)
    if k == "says": return holds(e[2], w, case) != (w["wrong"] == e[1])
    a, b = holds(e[1], w, case), holds(e[2], w, case)
    return {"and": a and b, "or": a or b, "xor": a != b, "iff": a == b, "if": (not a) or b}[k]


def answers(case, clues):
    S = [s["id"] for s in case["suspects"]]; out = set()
    for r in itertools.permutations([x["id"] for x in case["rooms"]]):
        for o in itertools.permutations([x["id"] for x in case["objects"]]):
            for c in S:
                for wrong in S if case["statements"] else [None]:
                    w = {"room": dict(zip(S, r)), "thing": dict(zip(S, o)), "culprit": c, "wrong": wrong}
                    if all(holds(e, w, case) for e in clues): out.add((r, o, c))
    return out


def test_set_is_15_cases_5_6_4():
    assert len(CASES) == 15 and len(set(IDS)) == 15
    assert Counter(c["difficulty"] for c in CASES) == {"easy": 5, "medium": 6, "hard": 4}


@each
def test_solver_proof_and_reasoning(case):
    assert G.check_case(case) == []


@each
def test_second_solver_agrees_and_every_clue_is_needed(case):
    ex = [c["expr"] for c in case["clues"]]; S = [s["id"] for s in case["suspects"]]; g = case["solution"]["grid"]
    assert answers(case, ex) == {(tuple(g[s][0] for s in S), tuple(g[s][1] for s in S), case["solution"]["culprit"][0])}
    assert case["solution"]["culprit"][1:] == g[case["solution"]["culprit"][0]]
    for i in range(len(ex)): assert len(answers(case, ex[:i] + ex[i + 1:])) > 1, f"clue {i + 1} is spare"


@each
def test_text(case):
    assert 80 <= len(case["story"].split()) <= 140 and len(case["hints"]) == 2 and case["fact"] and case["source"]["url"].startswith("https://")
    blob = str(case); assert "—" not in blob and "–" not in blob and "murdle" not in blob.lower()
    by = {x["id"]: x["name"] for k in ("suspects", "rooms", "objects") for x in case[k]}
    assert all(G.mentions(case["reveal"], G.words_for(case)[x]) for x in case["solution"]["culprit"]), case["reveal"]
    out = G.printed(case); assert case["reveal"] not in out and all(n in out for n in by.values())


def test_a_wrong_reasoning_text_is_caught():
    import copy
    c = copy.deepcopy(CASES[0]); c["steps"][1]["text"] = "Clue 2 gives Nora the lantern."
    assert G.check_case(c)
    c = copy.deepcopy(CASES[0]); c["clues"].pop(1)
    assert G.check_case(c) == ["not exactly one solution"]


def test_no_sentence_template_in_more_than_3_cases():
    assert G.repeats(CASES) == {}


def test_generator_makes_proven_cases():
    base = next(c for c in CASES if c["id"] == "wombat"); skel = {k: base[k] for k in ("difficulty", "corridor", "statements", "suspects", "rooms", "objects")}
    x = next(G.make(skel, seed=3)); c = G.Case({**skel, "clues": [{"expr": e} for e in x["clues"]]})
    assert c.solution() == x["solution"] and c.redundant() == [] and x["rate"][1] == "easy"


@pytest.mark.parametrize("kind,ids", [("long", V.LONG_IDS)] + [("short", [i]) for i in V.SHORT_IDS])
def test_video_board_ends_on_the_solution(kind, ids):
    cases = [next(c for c in CASES if c["id"] == i) for i in ids]; k = V.Look(kind)
    segs, marks, _, total = V.plan(cases, k, None); V.prepare(segs); P = V.Painter(k, len(cases))
    assert abs(sum(s["dur"] for s in segs) - total) < 1e-6
    for c in cases:
        mine = [s for s in segs if s.get("case") is c]; think = next(s for s in mine if s["kind"] == "think"); assert think["T"] == V.THINK[c["difficulty"] if kind == "long" else "short"]
        assert [s["text"] for s in mine if s["kind"] == "clue"] == [x["text"].replace(' says: "', ' says, "') for x in c["clues"]]
        steps = [s for s in mine if s["kind"] == "step"]; first, last = P.marks(steps[0], False), P.marks(steps[-1], True)
        assert first == (set(), set())
        for s, (r, o) in c["solution"]["grid"].items(): assert {(s, r), (s, o)} <= last[0]
        assert {("culprit", x) for x in c["solution"]["culprit"]} <= last[0]
        assert mine[-1]["kind"] == "fact" and any(s["kind"] == "reveal" for s in mine)  # solved in the same video


def test_frames_have_the_right_size_and_shorts_keep_the_bottom_clear():
    c = next(c for c in CASES if c["id"] == "owney"); k = V.Look("short"); segs, *_, total = V.plan([c], k, None); V.prepare(segs); P = V.Painter(k, 1)
    im = P.frame(next(s for s in segs if s["kind"] == "step"), 0.1, 30, total, None); assert im.size == (1080, 1920)
    assert max(k.board[3], k.answer[3], k.clues[3], k.cap[3]) <= 1600


def test_workflow_is_manual_and_dry_by_default():
    y = (ROOT / ".github/workflows/mystery.yml").read_text()
    assert not re.search(r"^\s+(schedule|push):", y, re.M) and "upload: {description" in y and "default: 'false'" in y


def test_a_whole_short_renders_with_sound(tmp_path, monkeypatch):
    """End to end with a stand-in voice (beeps) at 2 fps: the real audio master, frames, meta and contact sheet."""
    import shutil, subprocess
    import numpy as np
    if not shutil.which("ffmpeg"): pytest.skip("no ffmpeg")
    monkeypatch.setattr(V, "FPS", 2); c = next(c for c in CASES if c["id"] == "owney"); mp4 = tmp_path / "s.mp4"
    beep = lambda text, voice: (0.2 * np.sin(np.arange(int(V.SR * 0.2 * len(text.split()))) * 0.06)).astype(np.float32)
    total, marks = V.render([c], "short", mp4, beep)
    streams = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True).stdout.split()
    assert sorted(streams) == ["audio", "video"] and total > 20
    V.sheet(mp4, tmp_path / "s.jpg", 10); assert (tmp_path / "s.jpg").stat().st_size > 5000
    m = V.meta([c], "short", mp4, total, marks); assert c["source"]["url"] in m["description"] and len(m["title"]) <= 100


# ---- review fixes 2026-12-22 ----
@each
def test_spoken_rules_cover_everything_the_clues_rely_on(case):
    rule = V.RULES[case["id"]]; low = rule.lower()
    assert ("left to right" in low) == case["corridor"], rule
    assert ("one of the four witnesses is mistaken" in low) == case["statements"], rule
    for group in ("rooms", "objects"):
        tagged = [x for x in case[group] if x.get("tags")]
        for x in tagged:  # each tagged item is named with its property, or covered by "The other two" / "Only"
            words = G.words_for(case)[x["id"]]
            ok = any(any(case["tags"][t]["label"].split()[0] in s.lower() for t in x["tags"]) and (G.mentions(s, words) or s.startswith("The other two")) for s in V.sentences(rule))
            assert ok or "Only" in rule, (x["name"], rule)


def test_rule_test_catches_a_missing_mistaken_witness(monkeypatch):
    monkeypatch.setitem(V.RULES, "gears", "One person per room, one thing each.")
    with pytest.raises(AssertionError): test_spoken_rules_cover_everything_the_clues_rely_on(next(c for c in CASES if c["id"] == "gears"))


BY = {c["id"]: c for c in CASES}


@pytest.mark.parametrize("kind,ids", [("long", ["gears", "molasses"]), ("long", V.LONG_IDS + ["owney"]), ("long", ["leech", "pitch", "ducks", "bell", "island", "voynich"]),
                                      ("long", V.LONG_IDS[:5] + ["coffee"]), ("short", ["turk"]), ("short", ["nope"])])
def test_a_case_set_that_does_not_fit_the_script_is_refused(kind, ids):
    with pytest.raises(SystemExit): V.pick(kind, ids, BY)


def test_custom_long_form_is_sorted_and_each_witness_case_gets_its_line():
    cases = V.pick("long", ["gears", "molasses", "bell", "owney", "island", "voynich"], BY)
    assert [c["id"] for c in cases] == ["owney", "bell", "island", "voynich", "gears", "molasses"]
    segs, *_ = V.plan(cases, V.Look("long"), None)
    for s in segs:
        if s["kind"] == "think": assert (V.WITNESS_SAY in s["text"]) == s["case"]["statements"] and s["text"].startswith("Who ")


def test_uploaded_cases_come_from_the_upload_records(tmp_path, monkeypatch):
    import json
    p = tmp_path / "videos.json"; monkeypatch.setitem(V.VIDEOS, "short", p); assert V.uploaded("short") == set()
    m = V.meta([BY["owney"]], "short", tmp_path / "x.mp4", 60.0, [])
    p.write_text(json.dumps([{"id": "a", "arms": m["arms"]}, {"id": "b", "arms": {"format": "flags", "case": "moth"}}, {"id": "c"}]))
    assert V.uploaded("short") == {"owney"}


def test_upload_refuses_the_hours_around_a_quiz_slot(monkeypatch):
    import datetime as dt, catchup
    monkeypatch.setattr(catchup, "crons_of", lambda wf: {"produce.yml": ["7 15 * * *", "37 22 * * *"], "longform-quiz.yml": ["0 14 * * 3,6"]}[wf])
    at = lambda d, h, m=0: dt.datetime(2026, 12, d, h, m, tzinfo=dt.timezone.utc)
    assert V.slot_clash("long", at(23, 13)) == at(23, 14) and V.slot_clash("long", at(24, 13)) == at(23, 14)  # 23 Dec 2026 is a Wednesday
    assert V.slot_clash("long", at(24, 15)) is None and V.slot_clash("long", at(23, 11)) is None
    assert V.slot_clash("short", at(24, 13)) and V.slot_clash("short", at(24, 19)) and V.slot_clash("short", at(25, 2)) and V.slot_clash("short", at(24, 9)) is None


def test_workflow_saves_state_even_when_an_upload_fails():
    y = (ROOT / ".github/workflows/mystery.yml").read_text(); save = y[y.index("- name: Save state"):]  # no yaml module in the CI job
    assert re.search(r"^        if: always\(\) && env.UPLOAD == 'true'", save, re.M)
    assert re.search(r"actions/checkout@v4\n +with: \{ref: .*'main'", y)  # a re-run must see what the first try already uploaded


# ---- launch pass 2026-12-23 ----
def test_shorts_open_with_the_challenge_and_long_chapters_are_valid():
    for i in V.SHORT_IDS:
        segs, *_ = V.plan([BY[i]], V.Look("short"), None); assert segs[0]["kind"] == "hook" and segs[0]["text"] == V.HOOK[i]
        assert not any(x["name"] in V.HOOK[i] for x in BY[i]["suspects"])  # no spoiler
    assert set(V.HOOK) == {i for i in BY if "short_steps" in BY[i]} & set(V.HOOK) >= set(V.SHORT_IDS)
    _, marks, _, total = V.plan([BY[i] for i in V.LONG_IDS], V.Look("long"), None); t = [m[0] for m in marks]
    assert t[0] == 0 and len(t) == 6 and all(b - a >= 10 for a, b in zip(t, t[1:] + [total]))  # YouTube's chapter rules


def test_a_short_without_its_own_hook_is_refused():
    for i in BY:
        if "short_steps" in BY[i] and i not in V.HOOK:
            with pytest.raises(SystemExit): V.pick("short", [i], BY)


def test_a_mystery_short_waits_for_the_quiz_short_of_the_last_slot(monkeypatch):
    import datetime as dt, catchup
    monkeypatch.setattr(catchup, "crons_of", lambda wf: ["7 11 * * *", "37 22 * * *"])
    now = dt.datetime(2026, 12, 26, 8, 0, tzinfo=dt.timezone.utc); v = lambda t, f="flags": {"published": t, "arms": {"format": f}}
    assert "slot is not out" in V.short_wait(now, [v("2026-12-25T20:00:00+00:00")])
    assert "slot is not out" in V.short_wait(now, [v("2026-12-26T01:00:00+00:00", "mystery")])
    assert "under 5 h" in V.short_wait(now, [v("2026-12-26T04:00:00+00:00")])
    assert V.short_wait(now, [v("2026-12-26T02:30:00+00:00")]) is None


# ---- review fixes 2026-12-23 ----
def test_a_short_shows_the_words_it_speaks_and_moves_in_the_first_second():
    import numpy as np
    k = V.Look("short"); segs, _, _, total = V.plan([BY["bulb"]], k, None); V.prepare(segs); P = V.Painter(k, 1); caps = []
    P.caption = lambda im, text, *a, **kw: caps.append(text)
    think = next(s for s in segs if s["kind"] == "think"); P.frame(think, 1.0, think["start"], total, None); assert caps == [think["text"]]
    a, b = (np.asarray(P.frame(segs[0], t, t, total, None).convert("L").resize((108, 192)), dtype=int) for t in (0.7, 1.2))
    assert (abs(a - b) > 6).mean() > 0.05  # the light and the lit suspect, not only the progress bar


def test_dry_run_cleanup_only_touches_older_mystery_drafts():
    y = (ROOT / ".github/workflows/mystery.yml").read_text(); step = y[y.index("- name: Dry run, copy"):y.index("- name: Upload to YouTube")]
    assert "if: env.UPLOAD != 'true'" in step and "select(.draft and" in step and "^mystery-dry-[0-9]+-" in step and y.count("-X DELETE") == 1
