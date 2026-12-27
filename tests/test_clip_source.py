"""Exact clips per line (src/clip_source.py) and their use in facts.build / scene.still. No network: HTTP is faked."""
import importlib.util
import json, random, subprocess, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import clip_source as CS, facts, scene, render as R


def make_clip(path, color="0x808080", size="320x568", dur=2, pattern=None):
    src = pattern or f"color=c={color}:s={size}:d={dur}:r=30"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src, "-t", str(dur), "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


class Resp:
    def __init__(s, js=None, content=b"", code=200): s.js, s.content, s.status_code, s.ok = js, content, code, code < 400
    def json(s): return s.js
    def raise_for_status(s): assert s.ok


class Web:
    """Fake Pexels + Pixabay. clips: {id: file bytes}; deleted ids answer 404."""
    def __init__(s, clips, search=(), deleted=(), tags=None, dark=()):
        s.clips, s.search, s.deleted, s.tags, s.calls = clips, list(search), set(deleted), tags or {}, []

    def video(s, i):
        return {"id": i, "url": f"https://www.pexels.com/video/{s.tags.get(i, 'a nice clip').replace(' ', '-')}-{i}/", "duration": 9, "user": {"name": f"maker{i}"},
                "video_files": [{"height": 1920, "width": 1080, "link": f"file:{i}"}, {"height": 1080, "width": 1920, "link": f"file:{i}"}]}

    def get(s, url, params=None, headers=None, timeout=None):
        s.calls.append(url if url.startswith("file:") else (url, (params or {}).get("query")))
        if url.startswith("file:"): return Resp(content=s.clips[int(url[5:])])
        if "pixabay" in url: return Resp({"hits": []})
        if url.endswith("/search"): return Resp({"videos": [s.video(i) for i in s.search]})
        i = int(url.rsplit("/", 1)[1])
        return Resp(code=404) if i in s.deleted or i not in s.clips else Resp(s.video(i))


@pytest.fixture(scope="module")
def stock(tmp_path_factory):
    """Noisy test patterns: different from each other, bright, > 20 kB; 9 is near-black."""
    d = tmp_path_factory.mktemp("stock"); z = "s=640x1136:r=30"
    pats = {1: f"testsrc2={z}", 2: f"mandelbrot={z}", 3: f"rgbtestsrc={z},noise=alls=40", 4: f"smptebars={z},noise=alls=40", 9: f"color=c=0x040404:{z},noise=alls=12"}
    return {i: make_clip(d / f"s{i}.mp4", pattern=p).read_bytes() for i, p in pats.items()}


@pytest.fixture
def world(tmp_path, monkeypatch, stock):
    monkeypatch.setattr(CS, "STATE", tmp_path / "state"); monkeypatch.setattr(CS, "BANS", tmp_path / "bans.json")
    for d in ("NOTES", "PATHS"): monkeypatch.setattr(CS, d, {})
    monkeypatch.setattr(CS, "REPEATS", set())
    monkeypatch.setattr(CS, "SOURCES", []); monkeypatch.setattr(CS, "_run", {})
    monkeypatch.setattr(sys, "argv", ["make_video.py", "--channel", "facts"]); monkeypatch.delenv("CLIP_CHANNEL", raising=False)
    monkeypatch.setenv("PEXELS_API_KEY", "k"); monkeypatch.delenv("PIXABAY_API_KEY", raising=False)
    def web(**kw):
        w = Web(stock, **kw); monkeypatch.setattr(CS.requests, "get", w.get); return w
    web.tmp = tmp_path
    return web


def tts(text, voice): return np.zeros(int(R.SR * 1.6), np.float32) + 0.01


def script(**line):
    return {"id": "t1", "topic": "cats", "title": "T", "hook": "Hook line here", "hook_text": "HOOK", "hook_visual": "cat",
            "lines": [{"text": "First spoken line", "visual": "dog", **line}, {"text": "Second one", "visual": "bird"}]}


def build(world, sc, name="v.mp4", **kw):
    out = world.tmp / name
    d = facts.build(sc, "x", 0, out, tts, 5, badge=None, size=(270, 480), cta=False, **kw)
    assert out.exists() and d > 3
    return out, CS.load("facts")


# ---------- specs and resolve ----------

def test_specs_clean():
    assert CS.specs("px:1") == ["px:1"] and CS.specs(["px:1", "moon", 3, " map:a "]) == ["px:1", "map:a"] and CS.specs(None) == []
    assert not CS.is_spec("dog: a video") and not CS.is_spec("px:")


def test_resolve_pexels_notes_creator(world):
    world()
    p = CS.resolve("px:1", 3, world.tmp, False)
    assert p and Path(p).exists() and CS.spec_of(p) == "px:1"
    assert CS.NOTES["px:1"]["creator"] == "maker1" and CS.NOTES["px:1"]["url"].endswith("-1/")


def test_resolve_pixabay(world, monkeypatch):
    w = world(); monkeypatch.setenv("PIXABAY_API_KEY", "secret")
    def get(url, params=None, **k):
        if url.startswith("file:"): return w.get(url)
        assert params["id"] == "77"
        return Resp({"hits": [{"id": 77, "user": "ann", "pageURL": "https://pixabay.com/videos/id-77/", "tags": "moon", "videos": {"medium": {"url": "file:2"}}}]})
    monkeypatch.setattr(CS.requests, "get", get)
    assert CS.resolve("pb:77", 3, world.tmp, True) and CS.NOTES["pb:77"]["creator"] == "ann"


def test_unknown_or_missing_provider_is_none(world):
    world()
    assert CS.resolve("zz:1", 3, world.tmp, False) is None and CS.resolve("nonsense", 3, world.tmp, False) is None
    monkey = dict(CS.MODULES, nasa="no_such_module_here"); old = CS.MODULES; CS.MODULES = monkey
    try: assert CS.resolve("nasa:PIA1", 3, world.tmp, False) is None
    finally: CS.MODULES = old


def test_lazy_provider_module_and_credit(world, monkeypatch):
    world()
    import types
    m = types.ModuleType("nasa_fake")
    def fetch(name, seconds, tmp, landscape):
        CS.note(f"nasa:{name}", creator="NASA/JPL", url="https://x", source="NASA/JPL")
        return make_clip(Path(tmp) / "n.mp4")
    m.fetch = fetch
    monkeypatch.setitem(sys.modules, "nasa_fake", m); monkeypatch.setitem(CS.MODULES, "nasa", "nasa_fake")
    p = CS.resolve("nasa:PIA1", 3, world.tmp, False); assert p
    CS.row(p, "pinned", "a line", 0)
    monkeypatch.setattr(facts, "LAST_SOURCES", {"px", "nasa"})
    assert facts.credit() == "Video clips: Pexels and NASA/JPL."


def test_provider_error_never_leaks_key(world, monkeypatch, capsys):
    world(); monkeypatch.setenv("PIXABAY_API_KEY", "SECRET")
    def boom(*a, **k): raise RuntimeError("url /api/videos/?key=SECRET&id=3 failed")
    monkeypatch.setattr(CS.requests, "get", boom)
    assert CS.resolve("pb:3", 3, world.tmp, False) is None and "SECRET" not in capsys.readouterr().out


# ---------- build ----------

def test_pinned_id_is_used_and_logged(world):
    w = world(search=[2, 3, 4])
    out, log = build(world, script(clips=["px:1"]))
    c = log[-1]["clips"]; line1 = [x for x in c if x["line"].startswith("First")]
    assert [x["spec"] for x in line1] == ["px:1"] and line1[0]["how"] == "pinned" and line1[0]["creator"] == "maker1"
    assert {x["how"] for x in c if not x["line"].startswith("First")} == {"held", "loop"} and c[-1]["how"] == "loop" and c[-1]["spec"] == c[0]["spec"]
    assert not any("search" in str(k[0]) for k in w.calls)  # one picked clip in the script: nothing is searched any more
    assert log[-1]["script"] == "t1" and log[-1]["id"] == "v" and log[-1]["first"] == c[0]["spec"]
    assert (world.tmp / "v-sheet.jpg").exists() and Image.open(world.tmp / "v-sheet.jpg").width > 300


def test_deleted_id_falls_back_to_next_spec_then_search(world):
    world(search=[2, 3], deleted=[1])
    _, log = build(world, script(clips=["px:1", "px:4"]))
    assert [x["spec"] for x in log[-1]["clips"] if x["line"].startswith("First")] == ["px:4"]
    world(search=[2, 3], deleted=[1])
    _, log = build(world, script(clips=["px:1"]), "w.mp4")
    r = [x for x in log[-1]["clips"] if x["line"].startswith("First")][0]
    assert r["how"] == "searched" and r["query"] == "dog" and r["spec"] in ("px:2", "px:3")


def test_lines_before_the_only_picked_clip_hold_it(world):
    world(search=[2])
    sc = script(); sc["lines"][1]["clips"] = ["px:1"]
    _, log = build(world, sc); c = log[-1]["clips"]
    assert [x["spec"] for x in c] == ["px:1"] * 3 and [x["how"] for x in c] == ["held", "held", "loop"]  # the short last line is the hook again


def test_search_never_takes_a_clip_pinned_later(world, monkeypatch):
    world(search=[1]); monkeypatch.setattr(CS.Held, "nearest", lambda *a: None)  # as when no held clip can be had
    sc = script(); sc["lines"][1]["clips"] = ["px:1"]
    _, log = build(world, sc); c = log[-1]["clips"]
    assert [x["spec"] for x in c] == [None, None, "px:1"] and c[2]["how"] == "pinned"


def test_a_script_without_picks_still_searches(world):
    world(search=[2, 3, 4]); _, log = build(world, script())
    assert {x["how"] for x in log[-1]["clips"]} == {"searched", "loop"}


def held(*pins): return CS.Held([{"clips": list(p)} for p in pins])


def test_held_takes_own_then_nearest_then_a_less_seen_one(monkeypatch):
    monkeypatch.setattr(CS, "resolve", lambda s, *a: CS.register(s + ".mp4", s)); monkeypatch.setattr(CS, "length", lambda p: 10.0)
    h = held(["px:1"], [], ["px:3"], ["px:4", "px:5"]); near = lambda i: CS.spec_of(h.nearest(i, 3, ".", False))
    assert near(1) == "px:1" and near(2) == "px:3"  # the line before first, a line's own before all
    assert h.show(CS.resolve("px:4"), 3) == (0.0, 1.0) and near(3) == "px:5"  # its other clip, not the one just shown
    for _ in range(3): h.show("px:1.mp4", 3)
    assert near(1) == "px:3"; h.show(CS.resolve("px:3"), 3); assert near(0) == "px:1"
    assert held([], []).nearest(0, 3, ".", False) is None


def test_held_goes_further_on_and_closer_in(monkeypatch):
    monkeypatch.setattr(CS, "length", lambda p: 8.0); h = held(["px:1"]); c = CS.register("a.mp4", "px:1")
    assert [h.show(c, 3) for _ in range(4)] == [(0.0, 1.0), (1.0, 1.25), (0.5, 1.12), (0.0, 1.0)]  # stays in the 4 s that were judged
    monkeypatch.setattr(CS, "length", lambda p: 3.5); h = held(["px:1"]); h.show(c, 3); assert h.show(c, 3) == (0.5, 1.25)  # nor past the end of the file


def test_pictures_with_words_are_never_zoomed(monkeypatch):
    monkeypatch.setattr(CS, "length", lambda p: 7.0); h = held(["nasa:X"]); c = CS.register("n.mp4", "nasa:X")
    assert [h.show(c, 3) for _ in range(3)] == [(0.0, 1.0), (3.0, 1.0), (0.0, 1.0)] and not CS.lettered("pb:1") and CS.lettered("map:a")


def test_held_never_stays_on_one_clip_for_long(monkeypatch):
    monkeypatch.setattr(CS, "resolve", lambda s, *a: CS.register(s + ".mp4", s)); monkeypatch.setattr(CS, "length", lambda p: 9.0)
    h = held(["px:1"], [], ["px:3"]); h.show(CS.resolve("px:1"), 3); near = lambda i: CS.spec_of(h.nearest(i, 3, ".", False))
    assert near(1) == "px:1"; h.show(CS.resolve("px:1"), 3); assert near(1) == "px:3"  # 9 s of the same would bore
    assert near(0) == "px:1"  # but a line's own clip surely fits: never swapped for a neighbour's
    h = held(["px:1", "px:2"]); h.show(CS.resolve("px:1"), 3); h.show(CS.resolve("px:2"), 3); assert near(0) == "px:1"; h.show(CS.resolve("px:1"), 3); assert near(0) == "px:2"
    h = held(["px:1"]); [h.show(CS.resolve("px:1"), 3) for _ in range(4)]; assert CS.spec_of(h.nearest(0, 3, ".", False)) == "px:1"  # the only one


def test_held_skips_a_clip_that_does_not_load(monkeypatch):
    monkeypatch.setattr(CS, "resolve", lambda s, *a: None if s == "px:1" else CS.register(s + ".mp4", s))
    assert CS.spec_of(held(["px:1"], ["px:2"]).nearest(0, 3, ".", False)) == "px:2"


def test_too_many_requests_is_waited_out(monkeypatch):
    class A:
        def __init__(self, code, **h): self.status_code, self.headers = code, h
    todo = [A(429, **{"X-RateLimit-Reset": "12"}), A(503), A(200)]; slept = []; monkeypatch.setattr(CS, "WAITED", [0.0])
    monkeypatch.setattr(CS.requests, "get", lambda url, **k: todo.pop(0))
    assert CS.polite_get("x", sleep=slept.append).status_code == 200 and slept == [13, 10]
    monkeypatch.setattr(CS.requests, "get", lambda url, **k: A(429)); slept.clear(); monkeypatch.setattr(CS, "WAITED", [0.0])
    assert CS.polite_get("x", sleep=slept.append).status_code == 429 and slept == [5, 10, 20, 40, 65]
    monkeypatch.setattr(CS.requests, "get", lambda url, **k: A(404)); slept.clear()
    assert CS.polite_get("x", sleep=slept.append).status_code == 404 and not slept


def test_hook_pins(world):
    world(search=[4])
    sc = script(); sc["hook_clips"] = ["px:3"]
    assert facts.hook_visual(sc) == "cat" and facts.hook_visual(sc).spec == "px:3"
    _, log = build(world, sc); assert log[-1]["first"] == "px:3" and log[-1]["clips"][0]["how"] == "pinned"
    sc = script(hook_clips=["px:2"]); assert CS.hook_clips(sc) == ["px:2"]            # explained chapters pass lines only
    sc = script(clips=["px:1"]); assert CS.hook_clips(sc) == []                        # own hook search wins
    del sc["hook_visual"]; assert CS.hook_clips(sc) == ["px:1"]
    _, log = build(world, sc, "x.mp4")                                                # line 1 repeats it rather than searching
    assert [x["spec"] for x in log[-1]["clips"]][:2] == ["px:1", "px:1"] and log[-1]["clips"][1]["warn"] == "same"


def test_hook_pins_survive_a_long_form_that_copies_only_the_search_text(world):
    world(search=[4]); src = script(); src["hook_clips"] = ["px:3", "px:2"]
    sc = script(); sc["hook_visual"] = facts.hook_visual(src)                            # as longform_facts.cold_open does
    assert CS.hook_clips(sc) == ["px:3", "px:2"] and CS.hook_clips({**sc, "hook_visual": "cat"}) == []
    _, log = build(world, sc); assert log[-1]["first"] == "px:3" and log[-1]["clips"][0]["how"] == "pinned"


def test_only_dark_space_clips_are_lifted(world, monkeypatch):
    world(search=[1, 2, 3]); looks = iter([(30.0, np.zeros((24, 24)), 200.0), (150.0, np.full((24, 24), 90), 250.0), (30.0, np.zeros((24, 24)), 200.0)])
    monkeypatch.setattr(CS, "look", lambda *a: next(looks)); got = []; real = CS.space_grade
    monkeypatch.setattr(CS, "space_grade", lambda *a: got.append(real(*a)) or got[-1])
    build(world, {**script(), "topic": "space"})
    assert ["gamma=1.2" in g for g in got] == [True, False, True]


def test_build_without_keys(world, monkeypatch):
    w = world(); monkeypatch.delenv("PEXELS_API_KEY")
    _, log = build(world, script(clips=["px:1", "nasa:x"]))
    assert {x["how"] for x in log[-1]["clips"]} == {"gradient"} and not w.calls and facts.credit() == ""


def test_dark_clip_repicked(world, monkeypatch):
    world(search=[9, 2, 3]); monkeypatch.setattr(CS, "RECENT", 0)
    class First(random.Random):
        def choice(self, x): return x[0]
    monkeypatch.setattr(facts.random, "Random", First)
    _, log = build(world, script()); specs = [x["spec"] for x in log[-1]["clips"]]
    assert "px:9" not in specs[:1] and specs[0] == "px:2" and "warn" not in log[-1]["clips"][0]


def test_only_dark_clips_still_renders_with_warning(world):
    world(search=[9])
    _, log = build(world, script()); assert log[-1]["clips"][0]["spec"] == "px:9" and log[-1]["clips"][0]["warn"] == "dark"


def test_fault_thresholds():
    flat = lambda v, peak=0: (float(v), np.full((24, 24), v, np.float32), float(peak or v))
    assert CS.fault(flat(10), None) == "dark" and CS.fault(flat(17), None) is None and CS.fault(flat(90), None) is None
    assert CS.fault(flat(10, 180), None) is None                                       # a lit planet on black is readable
    assert CS.fault(flat(90), flat(92)) == "same" and CS.fault(flat(90), flat(140)) is None and CS.fault(None, flat(1)) is None


def test_pins_beat_3d(world, monkeypatch):
    world(search=[2, 3, 4]); got = []
    monkeypatch.setattr(facts, "plan_3d", lambda segs, m=None: got.extend(s["kind"] for s in segs) or {})
    build(world, script(clips=["px:1"]), visual_3d="on"); assert got == ["hook", "pinned", "fact"]


# ---------- what a search may use ----------

def history(n_videos, ids_, old=0):
    CS.STATE.mkdir(parents=True, exist_ok=True)
    e = [{"id": f"o{i}", "ids": ids_} for i in range(old)] + [{"id": f"n{i}", "ids": ["px:777"]} for i in range(n_videos)]
    CS.log_path("facts").write_text(json.dumps(e))


def find(rng=None): return facts.pexels_clip("q", 2, CS.STATE.parent, set(), rng or random.Random(1))


def test_60_video_skip(world):
    world(search=[1, 2])
    history(CS.RECENT - 1, ["px:1"], old=1)                                             # used 60 videos ago: still skipped
    assert {CS.spec_of(find(random.Random(i))) for i in range(8)} == {"px:2"}
    history(CS.RECENT, ["px:1"], old=1)                                                 # 61 videos ago: free again
    assert {CS.spec_of(find(random.Random(i))) for i in range(12)} == {"px:1", "px:2"}


def test_all_used_recently_takes_the_oldest(world):
    world(search=[1, 2]); CS.STATE.mkdir()
    CS.log_path("facts").write_text(json.dumps([{"id": "a", "ids": ["px:2"]}, {"id": "b", "ids": ["px:1"]}]))
    assert CS.spec_of(find()) == "px:2"


def pixabay(monkeypatch, clips, query="planet uranus"):
    """Which clip facts._pixabay takes; clips = [(id, tags, portrait)]."""
    hits = [{"id": i, "duration": 9, "tags": t, "videos": {"medium": {"url": f"file:{i}", "width": 9 if p else 16, "height": 16 if p else 9}}} for i, t, p in clips]
    monkeypatch.setattr(CS.requests, "get", lambda url, **k: Resp({"hits": hits}))
    monkeypatch.setattr(facts, "_download", lambda url, tmp, used: Path(tmp) / url.replace(":", "-"))
    return {CS.spec_of(facts._pixabay(query, 3, CS.STATE.parent, set(), random.Random(s), False, "k")) for s in range(12)}


def test_pixabay_never_takes_a_worse_match_to_avoid_a_repeat(world, monkeypatch):
    world(); good = [(1, "planet, uranus", False), (2, "uranus, planet", False)]; bad = [(3, "planet, space", True), (4, "ocean", True)]
    assert pixabay(monkeypatch, bad + good) == {"pb:1", "pb:2"}
    history(1, ["pb:1"], old=1); assert pixabay(monkeypatch, bad + good) == {"pb:2"}     # skips the recent one inside the best tier
    history(1, ["pb:2"], old=1); CS.log_path("facts").write_text(json.dumps([{"id": "a", "ids": ["pb:2"]}, {"id": "b", "ids": ["pb:1"]}]))
    assert pixabay(monkeypatch, bad + good) == {"pb:2"} and "pb:2" in CS.REPEATS         # all used: the oldest, never pb:3
    p = CS.register("x.mp4", "pb:2"); assert CS.row(p, "searched", "l", 0, "q")["repeat"] and "repeat" not in CS.row(p, "pinned", "l", 0)


def test_pixabay_prefers_portrait_but_fresh_first(world, monkeypatch):
    world(); c = [(1, "planet, uranus", True), (2, "planet, uranus", False)]
    assert pixabay(monkeypatch, c) == {"pb:1"}
    history(1, ["pb:1"], old=1); assert pixabay(monkeypatch, c) == {"pb:2"}


def test_ban_list(world):
    world(search=[1, 2]); CS.BANS.write_text(json.dumps({"bans": {"px:1": "wrong planet"}}))
    assert {CS.spec_of(find(random.Random(i))) for i in range(8)} == {"px:2"}
    CS.BANS.write_text(json.dumps(["px:1", "px:2"])); assert find() is None
    assert CS.resolve("px:1", 2, world.tmp, False)                                      # a human's pin is not a search


def test_ai_tagged_skipped(world):
    world(search=[1, 2], tags={1: "ai generated planet"})
    assert {CS.spec_of(find(random.Random(i))) for i in range(8)} == {"px:2"}
    assert CS.ai_tagged("moon, ai generated, space") and CS.ai_tagged("made with AI") and CS.ai_tagged("x", True)
    assert CS.unfit("Venus, planet, green-screen, chroma-key") and CS.unfit("oil rig blue screen") and not CS.unfit("green forest, screen door")
    assert not CS.ai_tagged("thailand, rain, artificial intelligence, robot, maid art")


def test_drawn_clips_skipped_on_facts_channels(world, monkeypatch):
    for t in ("moon, vector, night", "cartoon planet", "brain clip-art", "heart illustration", "flat design sun", "icon, clock", "2d animation", "motion graphics, stars"):
        assert CS.unfit(t), t
    for t in ("space animation, 3d, planet", "earth 3d animation", "iconic bridge", "dog on a beach"): assert not CS.unfit(t), t
    monkeypatch.setattr(sys, "argv", ["make_video.py", "--channel", "learn"]); assert not CS.unfit("cartoon planet")
    monkeypatch.setattr(sys, "argv", ["src/longform_explained.py", "--out", "out"]); assert CS.unfit("cartoon planet")
    world(search=[1, 2], tags={1: "vector cartoon planet"})
    assert {CS.spec_of(find(random.Random(i))) for i in range(8)} == {"px:2"}
    assert CS.resolve("px:1", 2, world.tmp, False)                                      # a pinned clip is never refused


def test_repo_ban_file_is_valid():
    b = json.loads((CS.ROOT / "data" / "clip_bans.json").read_text())["bans"]
    assert all(k.split(":")[0] in ("px", "pb") and v for k, v in b.items())


# ---------- log ----------

def test_log_one_entry_per_longform_and_compacts(world, monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["src/longform_explained.py", "--out", "out"])
    r = lambda s: {"spec": s, "how": "pinned", "line": "x", "t": 0}
    CS.save(tmp_path / "p0.mp4", {}, [r("px:1")]); CS.save(tmp_path / "p1.mp4", {}, [r("px:2")]); CS.save(tmp_path / "p1.mp4", {}, [r("px:3")])
    e = CS.load("facts"); assert len(e) == 1 and CS.ids(e[0]) == ["px:1", "px:3"] and e[0]["id"].startswith("longform_explained-")
    monkeypatch.setattr(sys, "argv", ["make_video.py", "--channel", "facts_es"])
    for i in range(CS.KEEP + 5): CS.save(tmp_path / f"s{i}.mp4", {"id": i}, [r(f"px:{i}")])
    e = CS.load(); assert len(e) == CS.KEEP and "clips" in e[-1] and "clips" not in e[0] and e[0]["ids"] == ["px:5"] and e[0]["first"] == "px:5"
    assert len(CS.recent()) == CS.RECENT and len(CS.load("facts")) == 1


def test_space_grade():
    g = CS.space_grade("eq=brightness=-0.06:saturation=1.15", "space, Earth and extreme nature")
    assert "brightness=0.000" in g and "gamma=1.2" in g and "saturation=1.15" in g
    assert CS.space_grade("eq=brightness=-0.06,vignette=PI/5", "space") == "eq=brightness=0.000:gamma=1.2,vignette=PI/5"
    lk = lambda v: (v, None, 200.0)                                                     # a bright clip is not lifted
    assert CS.space_grade("eq=brightness=-0.06", "space", lk(150.0)) == "eq=brightness=-0.06" and "gamma" in CS.space_grade("eq=brightness=-0.06", "space", lk(30.0))
    assert CS.space_grade("eq=brightness=-0.06", "food") == "eq=brightness=-0.06" and "gamma=1.2" in facts._jitter(g, random.Random(1))


# ---------- scene ----------

def test_scene_still_uses_pin_then_search(world):
    world(search=[2], deleted=[4]); used = set()
    im, fp = scene.still("dog", world.tmp, used, random.Random(1), 0, ["px:3"])
    assert im.size == (1920, 1080) and fp and CS.spec_of(scene.LAST_PICK[0]) == "px:3" and scene.LAST_PICK[1] == "pinned"
    scene.still("dog", world.tmp, used, random.Random(1), 1, ["px:4"])
    assert CS.spec_of(scene.LAST_PICK[0]) == "px:2" and scene.LAST_PICK[1] == "searched"
    scene.still("dog", world.tmp, {("px", 2)}, random.Random(1), 2)
    assert scene.LAST_PICK == (None, "gradient")


def test_grab_takes_the_start_of_a_short_clip(tmp_path):
    """ffmpeg 8 ends with an error when a clip has no frame at 2 s, ffmpeg 6 without one: both must give the still at 0 s."""
    for dur in (1, 2, 5):
        out = tmp_path / f"{dur}.jpg"; out.write_bytes(b"old")
        assert Image.open(scene.grab(make_clip(tmp_path / f"{dur}.mp4", dur=dur), out)).size == (scene.W, scene.H)
    (tmp_path / "bad.mp4").write_bytes(b"no video"); out.write_bytes(b"old")
    with pytest.raises(RuntimeError, match="no still"): scene.grab(tmp_path / "bad.mp4", out)
    assert not out.exists()


def test_grab_survives_the_exit_code_of_ffmpeg_8(tmp_path, monkeypatch):
    seen = []
    def run(cmd, **k):
        at = cmd[cmd.index("-ss") + 1]; seen.append(at); assert not k.get("check")
        if at == "0": Path(cmd[-1]).write_bytes(b"jpg")
        return subprocess.CompletedProcess(cmd, 0 if at == "0" else 234, "", "Non full-range YUV is non-standard")
    monkeypatch.setattr(scene.subprocess, "run", run); assert Path(scene.grab("x.mp4", tmp_path / "a.jpg")).exists() and seen == ["2", "0"]


def test_scene_still_repicks_dark_and_reports_pins(world, monkeypatch):
    world(search=[9, 2]); monkeypatch.setattr(CS, "choose", lambda items, *a, **k: items[0] if items else None)
    b = [2]; scene.still("dog", world.tmp, set(), random.Random(1), 0, None, None, b)
    assert CS.spec_of(scene.LAST_PICK[0]) == "px:2" and scene.LAST_LOOK[1] is None and b == [1]
    scene.still("dog", world.tmp, set(), random.Random(1), 1, None, None, [0])
    assert CS.spec_of(scene.LAST_PICK[0]) == "px:9" and scene.LAST_LOOK[1] == "dark"     # no searches left: kept, only a warning
    scene.still("dog", world.tmp, set(), random.Random(1), 2, ["px:9"], None, [2])
    assert scene.LAST_PICK[1] == "pinned" and scene.LAST_LOOK[1] == "dark"


# ---------- tools/clip_candidates.py ----------

sys.path.insert(0, str(CS.ROOT / "tools"))
import argparse
import clip_candidates as CC


def cand(tmp, get, **kw):
    t = [1e9]
    def sleep(s): t[0] += s
    return CC.Search(tmp / "cache.json", get=get, now=lambda: t[0], sleep=sleep, **kw), t


def test_candidates_cache_and_limit(world, monkeypatch):
    w = world(search=[1, 2]); S, t = cand(world.tmp, w.get, per_hour=2, max_wait=1)
    assert [i["spec"] for i in S.top("px", "moon", False)] == ["px:1", "px:2"]
    n = len(w.calls); S.top("px", "Moon ", False); assert len(w.calls) == n        # cached
    S.top("px", "sun", False)
    with pytest.raises(CC.Limit): S.top("px", "mars", False)                        # allowance used, may not wait an hour
    S2 = CC.Search(world.tmp / "cache.json", per_hour=2, max_wait=1, get=w.get, now=lambda: t[0], sleep=lambda s: None)
    n = len(w.calls); S2.top("px", "sun", False); assert len(w.calls) == n          # a later run resumes from the cache
    S3, t3 = cand(world.tmp, w.get, per_hour=2, max_wait=70); S3.top("px", "mars", False)  # allowed to wait: it does
    assert t3[0] > 1e9 + 3500
    assert S.top("pb", "moon", False) == []                                          # no Pixabay key


def test_candidates_429_waits(world):
    w = world(search=[1]); left = [2]
    def get(url, **k):
        if left[0]: left[0] -= 1; return Resp(code=429)
        return w.get(url, **k)
    S, t = cand(world.tmp, get); assert len(S.top("px", "a", True)) == 1 and t[0] == 1e9 + 1200


def test_still_waits_out_a_refusal():
    import io
    b = io.BytesIO(); Image.new("RGB", (8, 8)).save(b, "PNG")
    class R:
        def __init__(self, code): self.status_code, self.ok, self.content = code, code == 200, b.getvalue()
    codes, slept = [429, 503, 200], []
    assert CC.still("https://x/a.jpg", get=lambda *a, **k: R(codes.pop(0)), sleep=slept.append).size == (8, 8) and slept == [5, 10]
    assert CC.still("https://x/a.jpg", get=lambda *a, **k: R(404), sleep=slept.append) is None and len(slept) == 2
    assert CC.still("https://x/a.jpg", get=lambda *a, **k: R(429), sleep=slept.append, tries=3) is None and len(slept) == 4


def test_candidate_rows_all_kinds():
    p = sorted((CS.ROOT / "scripts/facts/queue").glob("*.json"))[0]
    t, r = CC.rows_of("shorts", p); assert t and r[0]["where"] == "HOOK" and len(r) >= 4 and all(x["queries"] for x in r)
    p = sorted((CS.ROOT / "scripts/longform_explained/queue").glob("*.json"))[0]
    t, r = CC.rows_of("explained", p); assert len(r) > 15 and r[0]["where"] == "ch1 line 1"
    p = sorted((CS.ROOT / "scripts/sleep").glob("*.md"))[0]
    t, r = CC.rows_of("sleep", p); assert len(r) > 15 and r[0]["where"].startswith("ch1 ") and len(r[0]["queries"]) == 1
    assert CC.cuts("four little words here") == 1 and CC.cuts("word " * 20) == 3 and CC.cuts("The inner core is roughly 9,000 to 10,000 degrees Fahrenheit.") >= 2


def test_sheets_files(world, monkeypatch):
    w = world(search=[1, 2, 3], tags={3: "ai generated moon"}); S, _ = cand(world.tmp, w.get)
    p = world.tmp / "7.json"; p.write_text(json.dumps(script(visual2="wolf")))
    monkeypatch.setattr(CC, "find", lambda *a: p)
    a = argparse.Namespace(kind="shorts", channel="facts", ids=["7"], out=str(world.tmp / "o"))
    done, missing = CC.sheets(a, S, lambda url: Image.new("RGB", (400, 225), (5, 5, 5)))
    j = json.loads((world.tmp / "o" / "candidates.json").read_text())["scripts"]["7"]
    items = [i for r in j["rows"] for s in r["strips"] for i in s["items"]]
    assert not missing and [i["n"] for i in items] == list(range(1, len(items) + 1)) and {i["spec"] for i in items} == {"px:1", "px:2"}
    assert items[0]["luma"] < CS.DARK and Image.open(world.tmp / "o" / j["sheets"][0]).width == 1600


def test_with_pins():
    s = CC.with_pins(script(), {"hook": ["px:3"], "lines": [["px:1", "pb:2"], []]})
    assert s["hook_clips"] == ["px:3"] and s["lines"][0]["clips"] == ["px:1", "pb:2"] and "clips" not in s["lines"][1]
    for bad in ({"lines": [["moon"]]}, {"lines": [[], [], []]}):
        with pytest.raises(SystemExit): CC.with_pins(script(), bad)


LONG = {"id": "9", "chapters": [{"heading": "A", "lines": [{"text": "one"}, {"text": "two"}]}, {"heading": "B", "lines": [{"text": "three"}]}]}


def test_pins_of_a_long_script(tmp_path, monkeypatch):
    ok = {"chapters": [[["pb:1"], []], [["pb:2", "pb:3"]]], "text": [["one", "two"], ["three"]]}
    p = tmp_path / "9.json"; p.write_text(json.dumps(LONG)); monkeypatch.setattr(CC, "find", lambda kind, *a: {"explained": p}[kind]); monkeypatch.setattr(CC, "ROOT", tmp_path)
    (tmp_path / "pins.json").write_text(json.dumps({"9": ok})); CC.apply(argparse.Namespace(kind="explained", channel="facts", pins=str(tmp_path / "pins.json")))
    l = [x for c in json.loads(p.read_text())["chapters"] for x in c["lines"]]
    assert [x.get("clips") for x in l] == [["pb:1"], None, ["pb:2", "pb:3"]]
    for bad in ({"chapters": [[["pb:1"]], [[]]]}, {"chapters": [[["moon"], []], [[]]]}, {}, {**ok, "text": [["one", "2"], ["three"]]}):
        with pytest.raises(SystemExit): CC.with_pins(LONG, bad)


def test_frames_of_picked_clips(tmp_path, monkeypatch):
    v = tmp_path / "v.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:s=320x180:d=1", str(v)], check=True)
    p = tmp_path / "9.json"; p.write_text(json.dumps(LONG)); monkeypatch.setattr(CC, "find", lambda *a: p)
    (tmp_path / "pins.json").write_text(json.dumps({"9": {"chapters": [[["pb:1"], []], [["pb:2"]]]}}))
    a = argparse.Namespace(kind="explained", channel="facts", ids=["9"], pins=str(tmp_path / "pins.json"), out=str(tmp_path / "o"))
    r = CC.frames(a, lambda spec, *x: v if spec == "pb:1" else None)["9"]
    assert r["dead"] == [["ch2 line 1", "pb:2"]] and r["empty"] == ["ch1 line 2"]
    im = Image.open(tmp_path / "o" / r["sheets"][0]).convert("RGB")
    assert all(im.getpixel((n * 324 + 160, 46 + 90))[0] > 200 for n in range(3))   # a 1 s clip is looped, so the third frame exists too


def test_proof_pins_belong_to_their_words():
    p = json.loads((CS.ROOT / "tests/fixtures/clip_pins_space5.json").read_text(encoding="utf-8"))
    for id_, pins in p.items():  # the queue scripts may be reworded since, so check against the words the clips were picked for
        sc = {"id": id_, "hook": pins["text"][0], "lines": [{"text": t} for t in pins["text"][1:]]}
        s = CC.with_pins(sc, pins); assert s["hook_clips"] and all(l["clips"] for l in s["lines"])
        sc["lines"][0]["text"] += " Reworded."
        with pytest.raises(SystemExit): CC.with_pins(sc, pins)


def test_sheet_skips_a_time_after_the_last_frame(tmp_path):
    v = tmp_path / "v.mp4"  # picture ends at 2.0 s, sound a little later, as in a 12.0 s quiz sampled at 12 s
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=90x160:d=2:r=30", "-f", "lavfi", "-i", "sine=d=2.05",
                    "-pix_fmt", "yuv420p", str(v)], check=True)
    cs = importlib.util.module_from_spec(s := importlib.util.spec_from_file_location("cs_t", CS.ROOT / "tools/contact_sheet.py")); s.loader.exec_module(cs)
    cs.sheet(v, tmp_path / "s.jpg", [0, 1, 2]); assert (tmp_path / "s.jpg").exists()


def test_pin_arm_and_unpinned_warning(capsys, monkeypatch, tmp_path):
    import inspect, check_scripts as K, learn, make_video
    L = lambda **k: {"text": "t", "visual": "v", **k}
    s = {"id": "1", "hook": "h", "hook_clips": ["pb:1"], "lines": [L(clips=["pb:2"]), L(clips=["nasa:x"]), L(clips=["pb:4"]), L(needs_visual="no free clip of knuckles")]}
    assert CS.pin_state(s) == (5, 4, 0) and CS.pin_arm(s) == "no" and K.unpinned(s) == []   # 80%: a reason is not a picked clip
    s["lines"][3] = L(clips=["blender:saturn"]); assert CS.pin_arm(s) == "yes"
    s["lines"][3] = L(clips=["moon"], needs_visual=" "); assert K.unpinned(s) == [4] and CS.pin_state(s) == (5, 3 + 1, 1)
    s["lines"][3] = L(clips=["pb:9"]); del s["hook_clips"]; s["hook_visual"] = "moon"; assert CS.pin_arm(s) == "no" and K.unpinned(s) == [0]
    long = {"hook": "h", "hook_visual": "x", "chapters": [{"lines": [L(clips=["pb:1"], hook_clips=["pb:3"]), L(clips=["pb:2"])]}]}
    assert CS.pin_state(long) == (3, 3, 0) and CS.pin_arm(long) == "yes"   # a long-form keeps its hook clips on the first line
    f = tmp_path / "1.json"; f.write_text(json.dumps(s)); K.print_unpinned([f]); assert "1(1)" in capsys.readouterr().out
    assert "pinned" not in inspect.getsource(learn)   # recorded only: nothing chooses on it
    assert 'arms["pinned"] = facts.CS.pin_arm(sc)' in inspect.getsource(make_video.make_fact)
