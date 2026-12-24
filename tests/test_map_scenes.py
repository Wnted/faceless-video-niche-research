import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import check_scripts
import clip_source
import map_scenes as M

FILES = sorted((ROOT / "scripts" / "facts").glob("*/map-*.json"))
STORIES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in FILES}
SCENES = {**M.DEMO, **{k: s for d in STORIES.values() for k, s in d["maps"].items()}}
# land area in thousand square km, CIA World Factbook figures as listed by Wikipedia (read 2026-12-23)
PUBLISHED = {"GRL": 2166.086, "AUS": 7682.3, "BRA": 8460.415, "ARG": 2736.69, "DZA": 2381.741, "MNG": 1557.507, "MEX": 1943.95, "MDG": 581.54, "EGY": 995.45, "IRN": 1622.5, "PER": 1279.996}


def scene_area(code, land):
    """Square km of a country as the size scene really draws it, from the pixels of the outline."""
    s = {"scene": "size", "move": code, "over": ["AUS" if code != "AUS" else "BRA"], "at": [0, 20], "km": 9000}; w, h = (1920, 1080) if land else (1080, 1920)
    page = type("P", (), {"w": w, "h": h, "land": land}); return sum(M.area_km2(q, M.px(page, s["km"])) for which, _, q in M.size_shapes(s, w, h, land)[0] if which == "move")


@pytest.mark.parametrize("code", sorted(PUBLISHED))
def test_true_size_areas_within_3_percent(code):
    for land in (False, True): assert scene_area(code, land) / 1000 == pytest.approx(PUBLISHED[code], rel=.03)


def test_every_country_a_size_scene_may_use_is_checked():
    assert len(M.SIZE_OK) >= 10
    for code, area in M.SIZE_OK.items(): assert scene_area(code, False) / 1000 == pytest.approx(area, rel=.03), code
    assert any("SIZE_OK" in e for e in M.problems({"scene": "size", "move": "SAU", "over": ["AUS"], "at": [0, 0], "km": 9000}))


def test_true_size_does_not_depend_on_where_a_shape_is_put():
    s = {"scene": "size", "move": "GRL", "over": "AFRICA", "km": 9500}; got = []
    for at, to in (([9, 17], [6, 21]), ([-30, 100], [50, -20])):
        parts, *_ = M.size_shapes({**s, "at": at, "to": to}, 1080, 1920, False); page = type("P", (), {"w": 1080, "h": 1920, "land": False}); k = M.px(page, s["km"])
        got.append(sum(M.area_km2(q, k) for a in ("over",) for which, _, q in parts if which == a) / sum(M.area_km2(q, k) for which, _, q in parts if which == "move"))
    assert got[0] == pytest.approx(got[1], rel=.005) and 13.4 < got[0] < 14.2   # Africa is about 14 Greenlands


def test_moon_disc_is_to_scale_with_australia():
    s = {"scene": "size", "move": {"circle_km": 3474.8}, "over": ["AUS"], "at": [-26, 134], "km": 5000}; parts, *_ = M.size_shapes(s, 1080, 1920, False)
    q = next(q for which, _, q in parts if which == "move"); assert (q[:, 0].max() - q[:, 0].min()) / 1080 * 5000 == pytest.approx(3474.8, rel=.01)


@pytest.mark.parametrize("wide", [False, True])
def test_labels_stay_inside_the_safe_area(wide):
    w, h = (1920, 1080) if wide else (1080, 1920); x0, y0, x1, y1 = M.SAFE[wide]; seen = 0
    # facts.py zooms a clip by up to 1.1 around its middle: the picture's own edge must hold then too
    for k, s in SCENES.items():
        for u, t, zoom in ((.3, 1.2, 1.0), (1, 6, 1.0), (1, 8, 1.12)):
            for text, (a, b, c, d) in M.frame(s, u, t, w, h, zoom, .25).texts:
                seen += 1; assert x0 - 1 <= a and y0 - 1 <= b and c <= x1 + 1 and d <= y1 + 1, (k, text)
                assert all(0 < (v - m) * 1.1 + m < n for v, m, n in ((a, w / 2, w), (c, w / 2, w), (b, h / 2, h), (d, h / 2, h))), (k, text)
    assert seen > 200


def test_no_name_stands_where_the_spoken_words_are_shown():
    for k, s in SCENES.items():
        for u in (.3, .7, 1):
            for text, (_, y0, _, y1) in M.frame(s, u, 6 * u, 1080, 1920, 1.0, .25).texts: assert y1 <= M.CAPTIONS[0] + 1 or y0 >= M.CAPTIONS[1] - 1, (k, text)


def test_scenes_of_the_stories_can_be_drawn_and_names_do_not_overlap():
    for k, s in SCENES.items(): assert M.problems(s) == [], k


def test_stories_pass_the_checker_rules():   # a story that scores under 7 may be dropped, so no fixed number
    assert STORIES
    keys = [k for d in STORIES.values() for k in d["maps"]]; assert len(keys) == len(set(keys))
    for i, d in STORIES.items():
        assert d["pattern"] == "map_story" and 4 <= len(d["lines"]) <= 7 and d["insight"]["math"] and "map" in d["topic"], i
        assert check_scripts.check_drawn(d) == [], i
        used = {c.split(":")[1].split("@")[0] for l in [{"clips": d["hook_clips"]}] + d["lines"] for c in l["clips"]}; assert used == set(d["maps"]), i


def test_checker_refuses_a_map_story_without_its_maps():
    d = json.loads(json.dumps(STORIES["map-point-nemo"])); d["lines"][0]["clips"] = ["map:nowhere"]; d["lines"][1]["clips"] = ["pb:1"]
    e = " ".join(check_scripts.check_drawn(d)); assert "map:nowhere" in e and "line 2 of a map_story needs a map clip" in e


def test_checker_refuses_lines_whose_movement_would_stop_half_way():
    def wrong(clips, text="one two three four five six seven eight nine ten eleven twelve thirteen", **more):
        d = json.loads(json.dumps(STORIES["map-point-nemo"])); d["lines"][0].update({"clips": clips, "text": text, **more}); return " ".join(check_scripts.check_drawn(d))
    k = STORIES["map-point-nemo"]["lines"][0]["clips"][0]; full = [k, k + "@2", k + "@3"]
    assert not wrong(full) and not wrong([k], "Only a few words here.")
    assert "10 words and 3 map clip" in wrong(full, "one two three four five six seven eight nine ten") and "13 words and 1 map" in wrong([k])
    assert "map:nemo-zoom@4" in wrong(["map:nemo-zoom@4"]) and "in order" in wrong([k, k + "@3"]) and "mixes" in wrong(full + ["pb:1"])
    assert "not in \"maps\" of other" in wrong(["map:other/xx", "map:other/xx@2", "map:other/xx@3"])
    d = {"lines": [{"text": "short line", "label": "9", "clips": ["card:demo", "card:demo@2"]}], "cards": {"demo": {"card": "share", "parts": [{"name": "a", "num": 1}, {"name": "b", "num": 2}]}}}
    e = " ".join(check_scripts.check_drawn(d)); assert "13 words or more" in e and "leave out the label" in e


def test_a_path_that_goes_nowhere_is_refused():
    assert any("same place" in e for e in M.problems({"scene": "route", "paths": [{"from": [1, 2], "to": [1, 2]}]}))


def test_names_do_not_overlap_during_the_movement():
    for k, s in SCENES.items():
        for u in (.2, .4, .55, .65, .8, .9): assert M.crossed(M.frame(s, u, 5 * u, 1080, 1920, 1.0, .25)) == [], (k, u)


def test_fill_can_hold_its_first_country():
    s = {"scene": "fill", "ids": ["CMR", "SEN", "TGO"], "at": [12, 19], "km": 9600, "hold": .5, "label": {"count": True, "unit": "x"}}
    count = lambda u: M.frame(s, u, 3, 1080, 1920, 1.0, .25).texts[-1][0]
    assert count(.3) == count(.45) == "1 x" and count(1) == "3 x"


def test_phantom_island_is_not_in_the_shapes():
    ps = [np.array(M.world()["land"].pts[a:b]) for a, b in zip(M.world()["land"].cut[:-1], M.world()["land"].cut[1:])]
    assert not any(((p[:, 0] > 159.5) & (p[:, 0] < 160.4) & (p[:, 1] > -19.6) & (p[:, 1] < -18.8)).any() for p in ps)


def test_parts_follow_each_other(monkeypatch, tmp_path):
    d = STORIES["map-point-nemo"]; monkeypatch.setitem(clip_source.CONTEXT, "script", d); calls = []
    monkeypatch.setattr(M, "encode", lambda s, secs, out, w, h, **j: calls.append((j["t0"], j["end"], j["zoom"], w, h)) or Path(out).write_bytes(b"x"))
    key = next(l["clips"][0].split(":")[1] for l in d["lines"][:-1] if len(l["clips"]) == 3)
    for p in ("", "@2", "@3"): assert M.fetch(key + p, 3.0, tmp_path, False)
    assert [c[0] for c in calls] == [0, 3.0, 6.0] and {c[1] for c in calls} == {5.1} and calls[1][2] > 1
    assert M.fetch("not-there", 3.0, tmp_path, False) is None
    calls.clear(); assert M.fetch(d["lines"][-1]["clips"][0].split(":")[1], 3.0, tmp_path, False) and calls[0][1] < 3   # the hook comes back over the end of the last line


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")
@pytest.mark.parametrize("wide", [False, True])
def test_short_clip_through_the_provider(tmp_path, wide):
    f = M.fetch("demo-borders", .4, tmp_path, wide); v = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.split()
    assert v[0].startswith("1920,1080,30/1" if wide else "1080,1920,30/1") and float(v[1]) >= .4


@pytest.mark.skipif(not os.environ.get("MAP_TIMING"), reason="only on the runner: MAP_TIMING=1")
@pytest.mark.parametrize("name", sorted(M.DEMO))
def test_ten_seconds_render_in_under_90(tmp_path, name):
    import time
    t = time.time(); M.clip(M.DEMO[name], 10, tmp_path / "a.mp4"); took = time.time() - t; print(f"TIMING map {name} {took:.1f} s"); assert took < 90


def test_a_line_shown_in_one_piece_ends_its_action_there():
    assert M.action_end(4.1, 3) < 4.1 and M.action_end(2.4, 1) < 2.4   # one long piece, or the last line of a script
    assert 2.4 < M.action_end(2.4, 3) < 4.8                            # cut into pieces: ends in the second one
