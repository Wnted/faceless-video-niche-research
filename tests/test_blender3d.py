import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import blender3d as B
import facts


def test_match_space_keywords():
    cases = {"saturn rings planet": ("planet_spin", "saturn"), "black hole space": ("black_hole", None),
             "earth core lava": ("earth_core_cutaway", None), "moon orbit earth": ("moon_orbit", None),
             "full moon craters": ("planet_spin", "moon"), "sun surface solar flare": ("sun_surface", None),
             "jupiter great red spot": ("planet_spin", "jupiter"), "mars red planet": ("planet_spin", "mars"),
             "comet tail": ("comet", None), 
             "light years stars": ("starfield_fly", None),
             "glass rain exoplanet": ("planet_spin", "blue"), "neptune diamond rain": ("planet_spin", "neptune")}
    for t in ("spiral galaxy", "orion nebula", "planet earth from space", "earth rotating"):
        assert B.match(t) is None, t
    assert B.match("earth layers")["scene"] == "earth_core_cutaway"
    for text, (scene, planet) in cases.items():
        s = B.match(text)
        assert s and s["scene"] == scene and s.get("planet") == planet, (text, s)


def test_match_rejects_non_space_and_ground_shots():
    for text in ["cat sleeping", "", None, "hot desert sun", "night sky stars", "astronaut in space", "kitchen sponge"]:
        assert B.match(text) is None, text


def test_render_fail_soft_without_blender(tmp_path, monkeypatch):
    monkeypatch.setattr(B.shutil, "which", lambda name: None)
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(B, "CACHE", tmp_path / "cache")
    assert B.render({"scene": "black_hole"}, 3, tmp_path / "x.mp4") is None
    assert B.render(None, 3, tmp_path / "x.mp4") is None


def test_render_ci_install_tried_once(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(B.shutil, "which", lambda name: None)
    monkeypatch.setenv("CI", "true")
    monkeypatch.setattr(B, "_install_tried", False)
    monkeypatch.setattr(B, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(B.subprocess, "run", lambda *a, **k: calls.append(a) or None)
    assert B.render({"scene": "comet"}, 3, tmp_path / "a.mp4") is None
    assert B.render({"scene": "comet"}, 3, tmp_path / "b.mp4") is None
    assert len(calls) == 1


def test_render_failure_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(B.shutil, "which", lambda name: "/usr/bin/blender")
    monkeypatch.setattr(B, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(B, "_run", lambda *a, **k: (3, "BLENDER_SCENES failed: boom"))
    assert B.render({"scene": "nebula"}, 3, tmp_path / "x.mp4") is None
    def boom(*a, **k): raise OSError("no exec")
    monkeypatch.setattr(B, "_run", boom)
    assert B.render({"scene": "nebula"}, 3, tmp_path / "x.mp4") is None


def test_render_uses_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "CACHE", tmp_path / "cache")
    spec = {"scene": "planet_spin", "planet": "saturn"}
    (tmp_path / "cache").mkdir()
    hit = tmp_path / "cache" / f"planet_spin-saturn-{B.cache_key(spec, 3, 5)}.mp4"
    hit.write_bytes(b"fake")
    monkeypatch.setattr(B, "_ok", lambda p, s, landscape=False: True)
    monkeypatch.setattr(B.shutil, "which", lambda name: (_ for _ in ()).throw(AssertionError("no blender needed")))
    out = B.render(spec, 3, tmp_path / "o.mp4", seed=5)
    assert out and Path(out).read_bytes() == b"fake"
    assert B.cache_key(spec, 3, 5) != B.cache_key(spec, 3, 6) != B.cache_key({"scene": "nebula"}, 3, 5)


def test_plan_3d_hook_plus_two():
    segs = [{"kind": "hook", "visual": "saturn rings"}, {"kind": "fact", "visual": "saturn planet"},
            {"kind": "fact", "visual": "black hole"}, {"kind": "fact", "visual": "cat"},
            {"kind": "fact", "visual": "earth core"}, {"kind": "fact", "visual": "comet"}]
    p = facts.plan_3d(segs)
    assert list(p) == [0, 1, 2] and p[0]["planet"] == "saturn" and p[1]["shot"] == "close"
    assert facts.plan_3d([{"kind": "hook", "visual": "kitchen"}, {"kind": "fact", "visual": "toaster"}]) == {}


def test_match_moon_orbit_from_spoken_line():
    assert B.match("full moon", "The Moon drifts about 3.8 cm farther away every year.") == {"scene": "moon_orbit"}
    assert B.match("full moon", "The Moon has no air.")["planet"] == "moon"
    assert B.match("planet rings space")["planet"] == "saturn"


def test_plan_3d_second_planet_shot_is_close():
    segs = [{"kind": "hook", "visual": "saturn planet"}, {"kind": "fact", "visual": "saturn planet"},
            {"kind": "fact", "visual": "saturn rings"}, {"kind": "fact", "visual": "ice chunks"},
            {"kind": "fact", "visual": "planet rings space"}]
    p = facts.plan_3d(segs)
    assert list(p) == [0, 2] and "shot" not in p[0] and p[2]["shot"] == "close"


def test_has_3d_gates_the_arm():
    assert facts.has_3d({"hook": "Saturn would float", "lines": [{"text": "x", "visual": "saturn rings"}]})
    assert not facts.has_3d({"hook": "Clouds are heavy", "lines": [{"text": "x", "visual": "storm clouds"}]})
    assert not facts.has_3d({})


def test_render_respects_remaining_budget(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(B.shutil, "which", lambda name: "/usr/bin/blender")
    monkeypatch.setattr(B, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(B, "_run", lambda *a, **k: seen.append(k.get("timeout")) or (1, ""))
    assert B.render({"scene": "comet"}, 3, tmp_path / "x.mp4", timeout=5) is None and seen == []  # < 20 s left: no start
    assert B.render({"scene": "comet"}, 3, tmp_path / "x.mp4", timeout=100) is None
    assert seen and seen[0] <= 100
    assert B.render({"scene": "comet"}, 3, tmp_path / "x.mp4") is None and seen[1] <= B.TIMEOUT


def test_landscape_render_has_own_cache_and_flag(tmp_path, monkeypatch):
    spec = {"scene": "planet_spin", "planet": "mars"}
    assert B.cache_key(spec, 3, 5) != B.cache_key(spec, 3, 5, landscape=True)
    monkeypatch.setattr(B, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(B, "blender_bin", lambda: "blender")
    seen = []
    monkeypatch.setattr(B, "_run", lambda *a, **k: seen.append(k.get("landscape")) or (1, ""))
    assert B.render(spec, 3, tmp_path / "o.mp4", landscape=True) is None  # render failed -> stock clip
    assert seen == [True]


def test_plan_3d_max_shots():
    segs = [{"kind": "hook", "visual": "saturn rings"}, {"kind": "fact", "visual": "black hole"}, {"kind": "fact", "visual": "comet"}]
    assert list(facts.plan_3d(segs, 1)) == [0]
    assert len(facts.plan_3d(segs)) == 3


def test_blender_scenes_landscape_arg():
    import importlib.util
    spec = importlib.util.spec_from_file_location("bs", Path(__file__).resolve().parents[1] / "src" / "blender_scenes.py")
    bs = importlib.util.module_from_spec(spec); spec.loader.exec_module(bs)
    a = bs.parse(["--scene", "comet", "--out", "x.mp4", "--landscape"])
    assert a.landscape and not bs.parse(["--scene", "comet", "--out", "x.mp4"]).landscape
