import json, os, sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import check_scripts
import fact_cards as F
import map_scenes as M

SCRIPTS = {f.stem: d for f in sorted((ROOT / "scripts" / "facts").glob("*/*.json")) if (d := json.loads(f.read_text(encoding="utf-8"))).get("cards")}
CARDS = {**F.DEMO, **{k: c for d in SCRIPTS.values() for k, c in d["cards"].items()}}


@pytest.mark.parametrize("key", sorted(CARDS))
def test_proportions_match_the_numbers_within_1_percent(key):
    s = CARDS[key]
    for land in (False, True):
        g = F.geometry(s, land)
        if s["card"] == "approach":
            px = {"body": s["body"]["num"], "mover": s["mover"]["num"], "limit": s["limit"], "start": s["start"]}
            for k, v in px.items(): assert g[k] / g["body"] == pytest.approx(v / s["body"]["num"], rel=.01)
        elif s["card"] == "distance":
            for m, x in zip(s.get("marks", []), g["marks"]): assert (x - g["x0"]) / (g["x1"] - g["x0"]) == pytest.approx(m["num"] / s["num"], rel=.01)
            assert (g["end"] - g["x0"]) / (g["x1"] - g["x0"]) == pytest.approx(s.get("end", s["num"]) / s["num"], rel=.01)
        elif s["card"] == "picture":   # nothing is to scale, but a drawing keeps its own shape
            for i, q in zip(s["items"], g): d = F.drawing(i["file"]); assert q["len"] / q["h"] == pytest.approx(d.width / d.height, rel=.01)
        else:
            v = [i["num"] for i in s.get("items") or s["parts"]]
            for a, q in zip(v, g): assert q["len"] / g[0]["len"] == pytest.approx(a / v[0], rel=.01)


def run(row, colour):
    """Longest stretch of one colour on a row of pixels."""
    hit = (abs(row.astype(int) - np.array(colour)) < 30).all(1); best = cur = 0
    for h in hit: cur = cur + 1 if h else 0; best = max(best, cur)
    return best


def test_drawn_pixels_have_the_right_length():
    red, blue = [250, 40, 40], [40, 80, 250]
    bar = {"card": "size", "shape": "bar", "items": [{"name": "a", "num": 88, "color": red}, {"name": "b", "num": 176, "color": blue}]}
    a = np.array(F.frame(bar, 1, 9, 1080, 1920).done()); g = F.geometry(bar, False); n = [run(a[round(q["y"] + q["h"] / 2)], c) for q, c in zip(g, (red, blue))]
    assert n[0] / n[1] == pytest.approx(.5, rel=.01)
    disc = {"card": "size", "shape": "disc", "items": [{"name": "a", "num": 3, "color": red}, {"name": "b", "num": 1, "color": blue}]}
    a = np.array(F.frame(disc, 1, 9, 1080, 1920).done()); g = F.geometry(disc, False); n = [run(a[round(q["y"])], c) for q, c in zip(g, (red, blue))]
    assert n[0] / n[1] == pytest.approx(3, rel=.02)   # a pixel more or less on a disc of 100
    share = {"card": "share", "unit": "%", "parts": [{"name": "a", "num": 86, "color": red}, {"name": "b", "num": 14, "color": blue}]}
    a = np.array(F.frame(share, 1, 9, 1080, 1920).done()); q = F.geometry(share, False)[0]; row = a[round(q["y"] + q["h"] / 2)]; n = [run(row, c) for c in (red, blue)]
    assert n[0] / sum(n) == pytest.approx(.86, rel=.01)


def test_labels_stay_inside_the_safe_area_and_do_not_overlap():
    for k, s in CARDS.items():
        assert F.problems(s) == [], k
        for wide, (w, h) in ((False, (1080, 1920)), (True, (1920, 1080))):
            x0, y0, x1, y1 = M.SAFE[wide]
            for u, t in ((.3, 1.5), (1, 8)):
                for text, (a, b, c, d) in F.frame(s, u, t, w, h, .25).texts: assert x0 - 1 <= a and y0 - 1 <= b and c <= x1 + 1 and d <= y1 + 1, (k, text)


def test_a_card_that_is_not_to_scale_says_so():
    s = {"card": "size", "shape": "disc", "scale": False, "items": [{"name": "Sun", "num": 1392700, "draw": 5}, {"name": "Neutron star", "num": 20, "draw": 1}]}
    assert F.problems(s) == [] and "NOT TO SCALE" in [t for t, _ in F.frame(s, 1, 9, 1080, 1920, .25).texts]
    assert any("under 6 pixels" in e for e in F.problems({**s, "scale": True, "items": [{"name": "Sun", "num": 1392700}, {"name": "Neutron star", "num": 20}]}))
    assert F.problems({**s, "scale": True}) and F.problems({**s, "note": "nice"})
    assert any('needs "draw"' in e for e in F.problems({**s, "items": [{"name": "a", "num": 2}, {"name": "b", "num": 1}]}))


def test_a_picture_card_says_that_it_is_a_drawing():
    s = {"card": "picture", "items": [{"file": "thylacine"}], "label": {"text": "THYLACINE", "sub": "the Tasmanian tiger"}}
    for w, h in ((1080, 1920), (1920, 1080)): assert F.problems(s) == [] and "OUR DRAWING, NOT TO SCALE" in [t for t, _ in F.frame(s, 1, 9, w, h, .25).texts]
    assert F.problems({**s, "items": [{"file": "unicorn"}]}) and F.problems({**s, "items": []})
    assert abs(np.array(F.frame(s, 1, 9, 960, 540).done()).astype(int) - np.array(F.frame({**s, "items": [{"file": "dodo"}]}, 1, 9, 960, 540).done())).max() > 60


def test_filled_card_lays_the_small_disc_across_the_big_one():
    s = {"card": "size", "shape": "disc", "fill": True, "items": [{"name": "Saturn", "num": 35, "look": "saturn"}, {"name": "Moon", "num": 1, "look": "moon"}]}
    assert F.problems(s) == [] and "35 X MOON" in [t for t, _ in F.frame(s, 1, 9, 1080, 1920, .25).texts]
    assert F.problems({**s, "items": s["items"][::-1]})
    a = {"card": "approach", "body": {"name": "Earth", "num": 7918, "look": "earth"}, "mover": {"name": "Moon", "num": 2159, "look": "moon"}, "start": 30000, "limit": 11000, "limit_name": "here"}
    assert F.problems(a) == [] and F.problems({**a, "limit": 3000})


def test_space_scripts_use_cards_where_the_number_is_spoken():   # a card that scores under 7 may be dropped, so no fixed number
    space = {i: d for i, d in SCRIPTS.items() if d["topic"].startswith("space")}; assert space
    keys = [k for d in SCRIPTS.values() for k in d["cards"]]; assert len(keys) == len(set(keys))
    for i, d in space.items():
        assert check_scripts.check_drawn(d) == []; used = set()
        for l in d["lines"]:
            c = [x for x in l.get("clips") or [] if x.startswith("card:")]
            if not c: continue
            k = c[0][5:]; used.add(k); assert c[:2] == [f"card:{k}", f"card:{k}@2"] and len(l["text"].split()) >= 13 and "label" not in l, i
        assert used == set(d["cards"]), i


@pytest.mark.skipif(not os.environ.get("MAP_TIMING"), reason="only on the runner: MAP_TIMING=1")
@pytest.mark.parametrize("name", sorted(F.DEMO))
def test_ten_seconds_render_in_under_90(tmp_path, name):
    import time
    t = time.time(); F.clip(F.DEMO[name], 10, tmp_path / "a.mp4"); took = time.time() - t; print(f"TIMING card {name} {took:.1f} s"); assert took < 90
