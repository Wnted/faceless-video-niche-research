"""Diagram cards that make a spoken number visible: the provider for "card:<key>" specs (interface: src/clip_source.py).

A script defines its cards itself: "cards": {"sun-light": {"card": "distance", ...}}, and a line asks for one with
"clips": ["card:sun-light", "card:sun-light@2", <footage>]. "@2" and "@3" go on where the part before stopped (facts.build cuts a line
over ~4 s into 2-3 pieces); the movement ends within the first two (on the last line in the first), so give a line of 13 words or more both. A card shows its own big
number: leave out the line's "label", which would lie on top of it. "card:<script id>/<key>" uses another script's card.

CARDS (all take "label": {"num"|"text", "unit", "sub"}, "note", "scale")
  size      which is bigger        {"shape": "disc"|"bar", "items": [{"name", "num", "unit", "look"|"color"}, ...]}  2-3 items
            disc = the width across is to scale, bar = the length is to scale
  distance  a line with a moving dot  {"from", "to", "num": the whole line, "marks": [{"num", "name"}], "start": 0, "end": num}
            the dot goes from "start" to "end" on the line's own scale; "label": {"count": true} counts along with it
  share     parts of one whole     {"parts": [{"name", "num", "color"}, ...], "unit"}  2-3 parts, first one at the left
TRUE SCALE: everything is drawn in proportion to its number (tests/test_fact_cards.py measures the pixels). A picture that cannot be
to scale needs "scale": false and a "draw" number for each item; the card then says NOT TO SCALE. The end points of a distance line are
only markers, and the card says so.
"""
import functools, json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parent))
import clip_source
import map_scenes as M
from map_scenes import COL, ease, span, rgb

ROOT = M.ROOT
AREA = {False: (110, 640, 880, 1010), True: (110, 420, 1810, 745)}   # below the big number, above the captions
DARK, TRACK = (9, 16, 38), (74, 92, 132)
LOOKS = {"sun": ((255, 226, 120), (255, 176, 50)), "saturn": ((236, 214, 170), (196, 160, 110)), "earth": ((92, 160, 226), (28, 84, 150)), "mars": ((226, 132, 92), (160, 74, 48)), "jupiter": ((232, 204, 172), (176, 128, 92)), "moon": ((222, 224, 232), (160, 164, 180))}


@functools.lru_cache(4)
def sky(w, h):
    """Night blue, a soft light in the middle, some stars."""
    y, x = np.mgrid[0:h // 8, 0:w // 8]; d = np.hypot((x * 8 - w / 2) / w, (y * 8 - h * .42) / h); g = np.clip(1 - d * 1.5, 0, 1)[..., None]
    im = Image.fromarray((np.array(DARK) + g * np.array([14, 30, 58])).astype(np.uint8)).resize((w, h), Image.BICUBIC); p = ImageDraw.Draw(im, "RGBA"); r = np.random.default_rng(7)
    for a, b, s, c in zip(r.uniform(0, w, 150), r.uniform(0, h, 150), r.uniform(.8, 2.4, 150), r.integers(40, 150, 150)): p.ellipse((a - s, b - s, a + s, b + s), fill=(200, 215, 255, int(c)))
    return im


@functools.lru_cache(16)
def ball(look, d):
    """A lit ball, d pixels wide, with an alpha edge."""
    n = 512; y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; r = np.hypot(x, y); a, b = (np.array(c, float) for c in LOOKS[look])
    k = np.clip(np.hypot(x + .3, y + .3) / 1.35, 0, 1) if look != "sun" else np.clip(r, 0, 1) ** 2
    if look in ("saturn", "jupiter"): k = np.clip(k + .16 * np.sin(y * 13) + .08 * np.sin(y * 31 + 1), 0, 1)
    c = a + (b - a) * k[..., None]; im = Image.fromarray(np.dstack([c, np.where(r < 1, 255, 0)]).astype(np.uint8), "RGBA")
    if look in ("moon", "mars", "earth"):
        p = ImageDraw.Draw(im, "RGBA"); spots = {"moon": (130, 136, 158, 110), "mars": (110, 46, 34, 90), "earth": (110, 170, 110, 220)}[look]
        for u, v, s in ((-.34, -.4, .25), (.1, -.44, .15), (.3, -.16, .19), (-.5, 0, .2), (-.24, .3, .16), (.4, .3, .12), (.05, .5, .1)): p.ellipse([(q + 1) * n / 2 for q in (u - s, v - s * .8, u + s, v + s * .8)], fill=spots)
        im.putalpha(Image.fromarray(np.where(r < 1, 255, 0).astype(np.uint8)))
    return im.resize((d, d), Image.LANCZOS)


def drawn(s, i): return i["num"] if s.get("scale", True) else i.get("draw", i["num"])


def geometry(s, land):
    """Where everything goes, in pixels, when the card is complete. Lengths are in proportion to the numbers."""
    x0, y0, x1, y1 = AREA[land]; w, h = x1 - x0, y1 - y0
    if s["card"] == "size":
        v = [drawn(s, i) for i in s["items"]]; n = len(v)
        if s.get("shape", "bar") == "bar":
            row = h / n; k = w / max(v)
            return [{"x": x0, "y": y0 + row * i + 58, "len": k * a, "h": min(70, row - 78)} for i, a in enumerate(v)]
        gap = 90; k = min((w - gap * (n - 1)) / sum(v), (h - 60) / max(v)); slot = [max(a * k, 200) for a in v]
        if sum(slot) + gap * (n - 1) > w: slot = [a * k for a in v]
        x = (x0 + x1) / 2 - (sum(slot) + gap * (n - 1)) / 2; out = []
        for a, q in zip(v, slot): out.append({"x": x + q / 2, "y": y0 + (h - 60) / 2, "len": a * k}); x += q + gap
        return out
    if s["card"] == "distance":
        a, b = x0 + 40, x1 - 40; at = lambda v: a + (b - a) * v / s["num"]; y = y0 + h * .5
        return {"x0": a, "x1": b, "y": y, "start": at(s.get("start", 0)), "end": at(s.get("end", s["num"])), "marks": [at(m["num"]) for m in s.get("marks", [])]}
    total = sum(p["num"] for p in s["parts"]); x = x0; out = []
    for p in s["parts"]: l = w * p["num"] / total; out.append({"x": x, "y": y0 + 60, "len": l, "h": 130}); x += l
    return out


def small(s): return s.get("note") or ("NOT TO SCALE" if not s.get("scale", True) else {"size": "DRAWN TO SCALE", "distance": "LINE TO SCALE, DOTS ARE NOT", "share": "DRAWN TO SCALE"}[s["card"]])


def paste(page, look, x, y, d):
    s = page.s; d = max(3, round(d * s)); b = ball(look, d)
    if look == "sun" and d > 40:
        g = Image.new("L", (d * 2, d * 2)); ImageDraw.Draw(g).ellipse((d * .42, d * .42, d * 1.58, d * 1.58), fill=110); g = g.resize((d // 2, d // 2)).filter(ImageFilter.GaussianBlur(d / 22)).resize((d * 2, d * 2))
        page.im.paste((255, 170, 60), (round(x * s) - d, round(y * s) - d), g)
    page.im.paste(b, (round(x * s - d / 2), round(y * s - d / 2)), b); page.d = ImageDraw.Draw(page.im, "RGBA")


def text_col(c): return tuple(min(255, round(v + (255 - v) * .45)) for v in c) if sum(c) < 520 else c   # dark colours are hard to read as letters


def num_text(i, s): return f"{M.number(i['num'], i['num'])} {i.get('unit', s.get('unit', ''))}".strip() if not i.get("text") else i["text"]


def card_size(page, s, g, u, t):
    bar = s.get("shape", "bar") == "bar"
    for n, (i, q) in enumerate(zip(s["items"], g)):
        c = rgb(i.get("color"), n * 5)
        if bar:
            e = ease(min(1, u * 1.15)); l = q["len"] * e   # all grow on one ruler: a shorter one is done sooner
            l = min(q["len"], max(k["len"] for k in g) * e)
            page.text(i["name"].upper(), (q["x"], q["y"] - 26), 42, (255, 255, 255), "lm", "Bold", ease(span(t, .05 + .15 * n, .4 + .15 * n)))
            page.text(num_text(i, s), (q["x"] + (AREA[page.land][2] - AREA[page.land][0]), q["y"] - 26), 42, text_col(c), "rm", "Black", ease(span(u, .5, .7)))
            if l > 1: page.d.rectangle([v * page.s for v in (q["x"], q["y"], q["x"] + l, q["y"] + q["h"])], fill=c)
        else:
            e = ease(min(1, u * 1.15)); d = q["len"] * (.35 + .65 * e)
            if i.get("look"): paste(page, i["look"], q["x"], q["y"], d)
            else: page.disc((q["x"], q["y"]), d / 2, fill=c)
            yb = AREA[page.land][3] - 16; page.text(i["name"].upper(), (q["x"], yb), 40, (255, 255, 255), "mm", "Bold", ease(span(t, .1, .5)))
            if q["len"] < 60: page.line(np.array([(q["x"], q["y"] + d / 2 + 14), (q["x"], yb - 34)]), (255, 255, 255, 150), 3)


def card_distance(page, s, g, u, t):
    y = g["y"]; x = g["start"] + (g["end"] - g["start"]) * ease(u); a = ease(span(t, 0, .4))
    page.line(np.array([(g["x0"], y), (g["x1"], y)]), TRACK, 8); page.line(np.array([(g["start"], y), (x + .01, y)]), COL["yellow"], 12)
    for v, x_, side in ((s["from"], g["x0"], "l"), (s["to"], g["x1"], "r")):
        v = v if isinstance(v, dict) else {"name": v}
        if v.get("look"): paste(page, v["look"], x_, y, 76)
        else: page.disc((x_, y), 20, fill=(255, 255, 255))
        page.text(v["name"].upper(), (x_ + (-40 if side == "l" else 40), y - 84), 44, (255, 255, 255), side + "m", "Bold", a)
    for m, mx in zip(s.get("marks", []), g["marks"]):
        k = ease(span(u, .55, .75)) if m.get("late") else a
        if k > .02: page.line(np.array([(mx, y - 34), (mx, y + 50)]), (*COL["cyan"], round(255 * k)), 6); page.text(m["name"].upper(), (mx, y + 86), 42, COL["cyan"], "mm", "Bold", k)
    page.disc((x, y), 30, fill=(255, 205, 50, 90)); page.disc((x, y), 19, fill=(255, 255, 255), edge=(255, 180, 40), width=5)


def card_share(page, s, g, u, t):
    x0, _, x1, _ = AREA[page.land]; e = ease(min(1, u * 1.1)); full = x0 + (x1 - x0) * e; page.d.rectangle([v * page.s for v in (x0, g[0]["y"], x1, g[0]["y"] + g[0]["h"])], fill=(*TRACK, 120))
    for n, (p, q) in enumerate(zip(s["parts"], g)):
        c = rgb(p.get("color"), n * 5); r = min(q["x"] + q["len"], full)
        if r > q["x"] + 1: page.d.rectangle([v * page.s for v in (q["x"], q["y"], r, q["y"] + q["h"])], fill=c)
        k = ease(span(u, .15 + .3 * n, .4 + .3 * n)); last = n == len(g) - 1; mid = q["x"] + q["len"] / 2
        ax, an = (q["x"], "l") if n == 0 else (q["x"] + q["len"], "r") if last else (mid, "m")
        page.text(num_text(p, s), (ax, q["y"] + q["h"] + 44), 56, text_col(c), an + "m", "Black", k); page.text(p["name"].upper(), (ax, q["y"] + q["h"] + 98), 38, (255, 255, 255), an + "m", "Bold", k)


CARDS = {"size": card_size, "distance": card_distance, "share": card_share}


def frame(s, u, t, w, h, scale=1.0):
    page = M.Page(w, h, scale); page.im.paste(sky(*page.im.size)); u = min(1.0, max(0.0, u))
    CARDS[s["card"]](page, s, geometry(s, page.land), u, t); lb = dict(s.get("label") or {})
    if s["card"] == "distance" and lb.pop("count", None): a, b = s.get("start", 0), s.get("end", s["num"]); lb["text"] = f"{M.number(a + (b - a) * ease(u), lb.get('like', b))} {lb.get('unit', '')}".strip()
    M.label(page, lb, u, t)
    if page.land: page.text(small(s), (1808, 262), 40, COL["cyan"], "rm")
    else: M.note(page, small(s))
    return page


def problems(s):
    """What is wrong with a card, in words (used by check_scripts.py). Empty = it can be drawn."""
    if s.get("card") not in CARDS: return [f"card must be one of {sorted(CARDS)}"]
    out = []
    try:
        its = s.get({"size": "items", "share": "parts", "distance": "marks"}[s["card"]]) or []
        if s["card"] != "distance" and not 2 <= len(its) <= 3: out.append("needs 2-3 items")
        if any(i["num"] <= 0 for i in its): out.append("numbers must be above 0")
        if s["card"] == "distance" and any(not 0 <= v <= s["num"] for v in [i["num"] for i in its] + [s.get("start", 0), s.get("end", s["num"])]): out.append("a mark, start or end lies off the line")
        if s.get("scale", True) and any("draw" in i for i in its): out.append('"draw" only goes with "scale": false')
        if s.get("scale") is False and "SCALE" not in small(s).upper(): out.append("must say that it is not to scale")
        if not out and s["card"] != "distance" and min(q["len"] for q in geometry(s, False)) < 6: out.append('the smallest part is under 6 pixels: use other numbers, or "scale": false with "draw"')
        if not out:
            for size in ((1080, 1920), (1920, 1080)): out += M.crossed(frame(s, 1.0, 9.0, *size, .25))
    except Exception as e: out.append(f"cannot be drawn: {type(e).__name__} {str(e)[:120]}")
    return out


# ---------- provider ----------

DEMO = {
    "demo-size": {"card": "size", "shape": "disc", "items": [{"name": "Earth", "num": 7918, "look": "earth"}, {"name": "Moon", "num": 2159, "look": "moon"}], "label": {"num": 3.7, "unit": "x", "sub": "as wide as the Moon"}},
    "demo-bars": {"card": "size", "shape": "bar", "unit": "DAYS", "items": [{"name": "One year", "num": 88}, {"name": "One day", "num": 176}], "label": {"num": 176, "unit": "DAYS", "sub": "from sunrise to sunrise"}},
    "demo-distance": {"card": "distance", "from": {"name": "Sun", "look": "sun"}, "to": {"name": "Earth", "look": "earth"}, "num": 93, "marks": [{"num": 67, "name": "Venus"}], "label": {"count": True, "unit": "MILLION MILES", "sub": "light needs 8 min 20 s"}},
    "demo-share": {"card": "share", "unit": "%", "parts": [{"name": "Nitrogen", "num": 78}, {"name": "all the rest", "num": 22}], "label": {"num": 78, "unit": "%", "sub": "of the air is nitrogen"}},
}


def find(name):
    """The card behind a key: in the script being rendered, "<script id>/<key>" from its file, or a demo."""
    if name in DEMO: return DEMO[name]
    sc = clip_source.CONTEXT.get("script") or {}
    if "/" in name:
        i, name = name.split("/", 1); f = next(iter(sorted((ROOT / "scripts" / "facts").glob(f"*/{i}.json"))), None); sc = json.loads(f.read_text(encoding="utf-8")) if f else {}
    return (sc.get("cards") or {}).get(name)


def picture(s, t, j): return frame(s, (j["t0"] + t) / j["end"], j["t0"] + t, j["w"], j["h"]).done()


def clip(s, seconds, out, landscape=False, part=1, parts=1, extra=0.0):
    w, h = (1920, 1080) if landscape else (1080, 1920)
    return M.encode(s, seconds + extra, out, w, h, module="fact_cards", t0=(part - 1) * seconds, end=seconds * (.82 if parts < 2 else 1.7))


def fetch(name, seconds, tmp, landscape):
    key, _, part = name.partition("@"); s = find(key)
    if not s or s.get("card") not in CARDS: print(f"card:{name} is not defined in this script"); return None
    out = Path(tmp) / f"card-{key.replace('/', '_')}-{part or 1}-{round(seconds * 100)}.mp4"; t = time.time()
    clip(s, seconds, out, landscape, int(part or 1), M.parts_of(key), .2); print(f"card:{name}: {seconds:.1f} s drawn in {time.time() - t:.0f} s")
    clip_source.note(f"card:{name}", creator="own drawing", title=f"diagram, {s['card']}", source="our own diagrams")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]; secs = float(a[a.index("--seconds") + 1]) if "--seconds" in a else 8.0; key = a[0]; d = ROOT / "out"; d.mkdir(exist_ok=True)
    s = find(key); assert s, f"no card {key}"; o = d / f"card-{key.replace('/', '_')}{'-wide' if '--landscape' in a else ''}.mp4"; t = time.time(); clip(s, secs, o, "--landscape" in a)
    print(o, f"{secs:.0f} s drawn in {time.time() - t:.1f} s")
    if "--sheet" in a: print(M.sheet(o, o.with_suffix(".jpg")))
