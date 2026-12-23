"""Find-it puzzles: one provable answer per seed, visible at phone size, clear of YouTube's buttons, 12-15 s, loops. No network."""
import json, random, shutil, subprocess, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_quiz, claims_lint, find_it as F, learn, make_video as MV, quiz_formats as QF, render as R

SEEDS = 500


def solutions(p):
    """Every object a viewer could rightly name, worked out from the picture's contents and not from p["target"]."""
    it = p["items"]
    if p["kind"] == "odd":  # drawn differently from the majority: compare the drawings themselves
        im = [F.master(q["name"], q["odd"]).tobytes() for q in it]; common = max(set(im), key=im.count)
        return [i for i, x in enumerate(im) if x != common]
    if p["kind"] == "hidden":
        want = p["prompt"].removeprefix("Find the "); return [i for i, q in enumerate(it) if q["name"] == want]
    where = lambda st: [F.placed(q, st if i == p["target"] else 0, p["to"])[1:] for i, q in enumerate(it)]
    return [i for i, (a, b) in enumerate(zip(where(0), where(1))) if a != b]


@pytest.mark.parametrize("kind", F.KINDS)
def test_500_seeds_have_one_visible_answer_in_the_safe_area(kind):
    asked, spots = set(), set()
    for s in range(SEEDS):
        p = F.make(kind, s); t = p["items"][p["target"]]
        assert F.check(p) == [] if s % 25 == 0 else True  # make() already checked it; a sample proves check() is repeatable
        assert solutions(p) == [p["target"]], (kind, s)
        assert p["px"] >= F.MIN_PX[kind], (kind, s, p["px"])
        for x0, y0, x1, y1 in F.answer_boxes(p):
            assert 60 <= x0 and x1 <= 960 and 120 <= y0 and y1 <= 1600, (kind, s)  # right: like / comment buttons, below: caption
        assert 12 <= F.LENGTH[kind] <= 15
        asked.add((t["name"], p.get("place"))); spots.add((t["x"] // 150, t["y"] // 150))
    assert len(asked) >= 10 and len(spots) >= 20  # not always the same object or corner


def test_check_rejects_broken_puzzles():
    p = F.make("odd", 1); q = next(i for i in range(len(p["items"])) if i != p["target"])
    two = json.loads(json.dumps(p)); two["items"][q]["odd"] = True; assert F.check(two)
    none = json.loads(json.dumps(p)); none["items"][p["target"]]["odd"] = False; assert F.check(none)
    p = F.make("hidden", 1); q = next(i for i in range(len(p["items"])) if i != p["target"])
    two = json.loads(json.dumps(p)); two["items"][q]["name"] = p["items"][p["target"]]["name"]; assert F.check(two)
    under = json.loads(json.dumps(p)); under["items"][p["target"]].update(x=1010, y=1300); assert any("safe" in e for e in F.check(under))
    p = F.make("moved", 1); still = json.loads(json.dumps(p)); t = still["items"][p["target"]]; still["to"] = [t["x"], t["y"]]; assert F.check(still)


@pytest.mark.parametrize("kind", F.KINDS)
def test_first_and_last_frame_match_and_the_answer_waits(kind):
    p = F.make(kind, 5); f = F.frame_maker(p); n = round(F.LENGTH[kind] * F.FPS); at = lambda i: np.asarray(f(i / F.FPS), np.int16)
    a = at(0); assert (a == at(n - 1)).all()                       # exact loop
    assert np.abs(a - at(15)).mean() > .5                          # something moves at once
    assert np.abs(at(n - 2) - a).mean() < np.abs(at(n - 9) - a).mean()  # and it fades there, no hard cut
    think = round((F.LENGTH[kind] - F.ANSWER) * F.FPS); card = lambda x: x[F.CARD[1]:F.CARD[3], F.CARD[0]:F.CARD[2]]
    plain = np.asarray(F.picture(p, 1 if kind == "moved" else 0), np.int16)
    assert np.abs(card(at(think - 1)) - plain).mean() < 1          # no hint before the answer
    assert np.abs(card(at(think + 12)) - plain).mean() > 20        # answer on screen for the last 2.5 s
    assert F.ANSWER == 2.5


def test_video_file(tmp_path):
    if not shutil.which("ffmpeg"): pytest.skip("no ffmpeg")
    p = F.make("odd", 2); out = tmp_path / "x.mp4"; said = []
    def tts(text, voice, speed=1.15): said.append(text); return np.sin(np.arange(int(R.SR * 1.2)) / 9).astype(np.float32) * .3
    assert F.build(p, "af_bella", out, tts, 2) == F.LENGTH["odd"] and said == [p["say"], p["say_answer"]]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout)
    assert 12 <= dur <= 15
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-vf", "scale=360:640", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, 640, 360).astype(np.int16)
    assert len(v) == round(F.LENGTH["odd"] * F.FPS) and np.abs(v[0] - v[-1]).mean() < 2


def test_long_speech_is_cut_to_fit():
    slow = lambda text, voice, speed=1.15: np.ones(int(R.SR * 4 / speed), np.float32)
    assert len(F.fit_say(slow, "x", "v", 2.6)) / R.SR <= 2.6 and len(F.fit_say(slow, "x", "v", 1)) == 0


def test_launch_puzzles_differ():
    ps = [F.nth(k, 99) for k in range(6)]
    assert [p["kind"] for p in ps] == F.KINDS * 2 and ps[0] == F.nth(0, 7)  # fixed, whatever the seed
    small = [np.asarray(F.page(p).resize((36, 64), Image.BOX), np.int16) for p in ps]
    for i in range(6):
        for j in range(i): assert np.abs(small[i] - small[j]).mean() > 25, (i, j)
    later = F.nth(6, 3); assert later["kind"] == "odd" and F.nth(6, 3, later["titles"])["titles"] != later["titles"]


def test_first_uploads_have_80_changed_pixels(monkeypatch):
    assert (F.FIRST_N, F.FIRST_PX) == (15, 80)
    for k in range(F.FIRST_N):
        for seed in ((0,) if k < len(F.LAUNCH) else range(15)): assert F.nth(k, seed)["px"] >= 80, (k, seed)
    px = {0: 79, 1: 80}; monkeypatch.setattr(F, "make", lambda kind, seed: dict(px=px.get(seed, 99), seed=seed, titles=["t"]))
    assert F.nth(6, 0)["seed"] == 1 and F.nth(F.FIRST_N, 0)["seed"] == 0  # 79 is skipped at first, allowed later
    assert F.nth(6, 0, ["t"])["px"] >= 80


def test_words():
    titles = F.all_titles(); assert len(titles) == len(set(titles)) > 80
    for t in titles: assert not claims_lint.claims(t) and len(t) <= 60
    for k in F.KINDS:
        for s in range(20): assert set(F.make(k, s)["titles"]) <= set(titles)
    assert set(F.ODD) <= set(F.OBJ) and set(F.TARGETS) <= set(F.OBJ)


def test_reasons_name_one_place_and_the_whole_direction():
    for s in range(60):
        p = F.make("hidden", s); near = p["reason"].removeprefix("Next to the "); t = p["items"][p["target"]]
        q = [q for q in p["items"] if q["name"] == near]; assert len(q) == 1  # "next to the rocket" with three rockets says nothing
        assert np.hypot(q[0]["x"] - t["x"], q[0]["y"] - t["y"]) < 1.75 * t["size"]
        p = F.make("moved", s); t = p["items"][p["target"]]; dx, dy = p["to"][0] - t["x"], p["to"][1] - t["y"]; way = set(p["reason"].split(" moved ")[1].split(" and "))
        assert way == {w for w, on in (("up", dy < -100), ("down", dy > 100), ("left", dx < -100), ("right", dx > 100)) if on} and way


def test_odd_details_are_not_tiny():
    assert F.MIN_PX["odd"] >= 70  # 50-52 changed pixels (one ladybug spot, one mushroom spot) could not be found at phone size
    for thing in F.ODD: assert F.odd_grids(thing), thing


def test_solve_test_page(tmp_path):
    key = F.review(tmp_path); html = (tmp_path / "solve-test.html").read_text(encoding="utf-8")
    assert len(key) == 12 and html.count("data:image/png") == 16 and "DATA" not in html.split("data:image")[0] and "F=[0.0, 3.6" in html


def test_registered_with_15_percent_until_8_are_made():
    assert "findit" in learn.QUIZ_FORMATS and "findit" in QF.FORMATS and set(QF.HOOKS["findit"]) == set(F.all_titles())
    t = learn.TESTS["find_it"]; assert (t["share"], t["n"], t["format"]) == (.15, 8, "findit")
    rng = random.Random(4); got = [learn.pick_test([], rng) for _ in range(5000)]; assert abs(got.count("find_it") / 5000 - .15) < .02
    made = [{"arms": {"test": "find_it", "format": "findit"}}] * 7
    assert "findit" not in learn.draw_formats(made) and "clues" in learn.draw_formats([])  # only through its test until then
    made = made + made[:1]
    assert learn.draw_formats(made) == learn.QUIZ_FORMATS and "find_it" not in {learn.pick_test(made, rng) for _ in range(1000)}


def test_bank_check_runs_in_check_quiz():
    assert "find_it.bank_errors" in Path(check_quiz.__file__).read_text(encoding="utf-8")
    e, n = F.bank_errors(1); assert e == [] and n > 40


def _run(monkeypatch, tmp_path, argv, made):
    p = tmp_path / "made.json"; p.write_text(json.dumps(made)); monkeypatch.setattr(learn, "sp", lambda name, ch="quiz": tmp_path / f"{name}.json")
    monkeypatch.setattr(MV, "ROOT", tmp_path); monkeypatch.setattr(MV, "tts_factory", lambda *a: None); monkeypatch.setattr(sys, "argv", ["x", *argv])
    seen = []
    def fake(p, *a, **k): seen.append(p); R.build.last_render_s = 1.0; return 13.0
    monkeypatch.setattr(F, "build", fake); MV.main()
    return seen[0], json.loads(next((tmp_path / "out").glob("*.json")).read_text()), json.loads(p.read_text())


def test_make_video_posts_the_launch_puzzles_in_order(monkeypatch, tmp_path):
    p, meta, made = _run(monkeypatch, tmp_path, ["--format", "findit", "--seed", "11"], [{"title": "a", "arms": {"format": "findit"}, "ep": 1}])
    assert p == F.nth(1, 0) and meta["arms"]["format"] == "findit" and meta["arms"]["puzzle"] == "hidden" and "hook_style" not in meta["arms"]
    assert meta["title"].startswith(tuple(p["titles"])) and len(made) == 2


def test_make_video_tags_the_test(monkeypatch, tmp_path):
    monkeypatch.setattr(learn, "pick_test", lambda *a: "find_it")
    p, meta, _ = _run(monkeypatch, tmp_path, ["--seed", "11"], []); assert p == F.nth(0, 0) and meta["arms"]["test"] == "find_it"
