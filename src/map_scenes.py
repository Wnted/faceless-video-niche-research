"""Animated maps drawn by us: the provider for "map:<key>" specs (interface: src/clip_source.py). Pillow and numpy only.

A script defines its scenes itself: "maps": {"nemo-zoom": {"scene": "zoom", ...}}, and a line asks for one with
"clips": ["map:nemo-zoom", "map:nemo-zoom@2", "map:nemo-zoom@3"]. "@2" and "@3" go on where the part before stopped, a little closer
in, because facts.build cuts a line over ~4 s into 2-3 pieces and asks for one clip per piece. Give a line of 13 words or more all
three (the action ends just before the second piece does), a line of up to 9 words one. "map:<script id>/<key>" uses another script's
scene, for example in a long-form. Keys must differ between scripts: the clip log and the repeat guard compare them.

SCENES (all take "label", "items", "glow", "borders", "names")
  zoom     from the whole globe to one place             {"to": [lat, lon], "km": 600, "from": [lat, lon], "start_km": 14000, "out": true = backwards}
  fill     countries fill with colour one after another  {"ids": ["CMR", ...], "at": [lat, lon], "km": 8000, "hold": 0.4 = the first one stands alone until then}
  route    a route being drawn, distance counted along   {"paths": [{"from", "to", "how": "arc"|"straight", "long": true, "when", "until", "part": [0, 0.5] = this stretch}], "proj": "globe"|"flat", "at", "km"}
           arc = the shortest way over the globe ("long": the other way round), straight = a straight line on a Mercator map
  size     true size: both start as a Mercator wall map shows them, then the mover slides over the other at one scale, equal area
           {"move": "GRL", "over": ["AUS"]|"AFRICA", "at": [lat, lon], "km": 9500}; "move": {"circle_km": 3474, "name": "THE MOON"} = a disc
  borders  things fade in or out on a still view         {"at", "km", "items": [...]} plus "shift": {"km": [east, north], "when", "until", "back"}
           (shift: California and Baja California leave the coast, as old maps drew them)
PLAIN  "plain": true = coloured countries without a line between them (a whole continent in one colour).
NOTE   "note": "SIMPLIFIED SHAPES" = a small line at the bottom.
ITEMS  each has "when" / "until" (0-1 of the action): dateline (the international date line), text {"at", "name"}, state {"id": "MIN"} (Minnesota,
  only with "detail": "woods"), pin {"at", "name", "side": "r"|"l"|"t"|"b"}, line {"pts" (great-circle pieces), "dash", "name"},
  circle {"at", "km" radius, "fill", "name", "rough": 0.2 = an uneven shore}, area {"id" country}, border {"ids"} (country outlines).
LABEL  the big text on top: {"num": 2688, "unit": "KM", "sub": "to the nearest land"} counts up, {"text": "1 DAY"} does not.
Shapes: Natural Earth, public domain (assets/geo/README.md). They hold no heights, so there is no sea-level scene. Outlines of
countries appear only when a scene names them: leave out borders that are disputed. Sizes are checked against published
land areas in tests/test_map_scenes.py; size only accepts countries in SIZE_OK.

  python src/map_scenes.py <spec or demo name> [--seconds 8] [--landscape] [--sheet]     -> out/map-<key>.mp4 (and a 12-frame sheet)
"""
import functools, gzip, json, math, os, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import render as R
import clip_source

ROOT = Path(__file__).resolve().parent.parent
GEO = ROOT / "assets" / "geo" / "world.json.gz"
KM = 6371.0088
FPS, SS = 30, 2
# text stays inside: clear of the Shorts buttons and of the title / hook / captions of facts.py, also after its slow zoom (up to 1.1x)
SAFE = {False: (100, 350, 890, 1500), True: (110, 190, 1810, 760)}
FOCUS = {False: (540, 800), True: (960, 520)}
CAPTIONS = (1000, 1425)   # portrait: the spoken words of facts.py, big or small, stand here; no name may
SEA, SEA2, GRID, SHORE, LAND, LAKE, EDGE = (17, 56, 100), (9, 32, 64), (30, 74, 122), (40, 104, 158), (112, 150, 126), (26, 78, 128), (52, 82, 70)
COL = {"yellow": (255, 205, 50), "red": (255, 92, 82), "cyan": (70, 222, 240), "white": (255, 255, 255), "green": (94, 220, 130), "orange": (255, 150, 50), "land": LAND, "sea": SEA}
RAMP = [(255, 205, 50), (255, 158, 64), (255, 110, 86), (232, 92, 140), (160, 110, 226), (84, 150, 246), (60, 205, 200)]
AFRICA = ("DZA AGO BEN BWA BFA BDI CMR CPV CAF TCD COM COD COG CIV DJI EGY GNQ ERI SWZ ETH GAB GMB GHA GIN GNB KEN LSO LBR LBY MDG MWI MLI MRT MUS MAR MOZ NAM NER "
          "NGA RWA STP SEN SYC SLE SOM SOL ZAF SDS SDN TZA TGO TUN UGA SAH ZMB ZWE").split()
# published land area, thousand square km (CIA World Factbook figures as listed by Wikipedia, "List of countries and dependencies by
# area", read 2026-12-23). Our shapes are within 3% of these. Not here, because they are further off: Saudi Arabia, Libya, Ethiopia, France (overseas parts), South Africa (its outline goes around Lesotho).
SIZE_OK = {"GRL": 2166.086, "AUS": 7682.3, "BRA": 8460.415, "ARG": 2736.69, "DZA": 2381.741, "MNG": 1557.507, "MEX": 1943.95, "MDG": 581.54,
           "EGY": 995.45, "AFG": 652.23, "CHL": 743.812, "PER": 1279.996, "TUR": 769.632, "BOL": 1083.3, "IRN": 1622.5}
GROUPS = {"AFRICA": AFRICA, "SOMALIA": ["SOM", "SOL"]}   # the 1960 Somali Republic covered both shapes


# ---------- shapes ----------

class Shapes:
    """Many rings in one array, so that a whole world is projected in one go."""
    def __init__(self, items):  # items: [(key, poly)], poly = [ring, ...], ring = flat list of 1/1000 degrees
        self.key, self.hole, self.poly, pts, cut = [], [], [], [], [0]
        for n, (k, poly) in enumerate(items):
            for i, r in enumerate(poly):
                a = np.array(r, np.float64).reshape(-1, 2) / 1000
                if len(a) < 3: continue
                self.key.append(k); self.hole.append(i > 0); self.poly.append(n); pts.append(a); cut.append(cut[-1] + len(a))
        self.pts = np.concatenate(pts); self.cut = cut
        self.size = [float(np.ptp(a[:, 0]) * np.ptp(a[:, 1])) for a in pts]

    def __len__(self): return len(self.key)


@functools.lru_cache(None)
def world():
    w = json.loads(gzip.decompress(GEO.read_bytes()))
    c = w["countries"]; order = sorted(c, key=lambda k: -c[k]["area_km2"])   # small on top of large: Lesotho sits in a hole of South Africa
    w["land"] = Shapes([(k, p) for k in order for p in c[k]["polys"]]); w["water"] = Shapes([("lake", p) for p in w["lakes"]])
    w["split"] = Shapes([(k, p) for k, ps in w["states"].items() if k != "MIN" for p in ps]); w["state"] = {k: Shapes([(k, p) for p in ps]) for k, ps in w["states"].items()}
    for d in w["detail"].values(): d["coast"] = Shapes([("land", p) for p in d["land"]]); d["water"] = Shapes([("lake", p) for p in d["lakes"]])
    return w


def codes(v):
    out = []
    for k in [v] if isinstance(v, str) else v or []: out += GROUPS.get(k, [k])
    bad = [k for k in out if k not in world()["countries"]]
    if bad: raise ValueError(f"unknown country code {bad}")
    return out


def area_km2(xy, k):
    """Area in square km of a flat polygon in pixels at k pixels per radian (equal-area projection)."""
    x, y = xy[:, 0], xy[:, 1]
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2 / k ** 2 * KM ** 2


# ---------- projections (lon/lat in degrees -> pixels) ----------

class Cam:
    """kind: globe (seen from space, orthographic), flat (Mercator), true (Lambert azimuthal equal area). k = pixels per radian."""
    def __init__(self, kind, lat, lon, k, focus): self.kind, self.lat, self.lon, self.k, self.focus = kind, lat, lon, k, focus

    def xy(self, p):
        """(points, hidden mask). Hidden points of a globe are moved to its rim, so a cut country still closes."""
        p = np.asarray(p, np.float64).reshape(-1, 2); fx, fy = self.focus
        if self.kind == "flat":
            f = lambda la: np.log(np.tan(np.pi / 4 + np.radians(np.clip(la, -84, 84)) / 2))
            return np.stack([fx + self.k * np.radians(p[:, 0] - self.lon), fy - self.k * (f(p[:, 1]) - f(self.lat))], 1), np.zeros(len(p), bool)
        la, lo, a, o = np.radians(p[:, 1]), np.radians(p[:, 0]), math.radians(self.lat), math.radians(self.lon)
        x = np.cos(la) * np.sin(lo - o); y = math.cos(a) * np.sin(la) - math.sin(a) * np.cos(la) * np.cos(lo - o)
        z = math.sin(a) * np.sin(la) + math.cos(a) * np.cos(la) * np.cos(lo - o)
        if self.kind == "true": s = np.sqrt(2 / np.maximum(1 + z, 1e-6)); hid = z < -0.9
        else:
            hid = z < 0; r = np.maximum(np.hypot(x, y), 1e-9); s = np.where(hid, 1 / r, 1.0)
        return np.stack([fx + self.k * x * s, fy - self.k * y * s], 1), hid


def ease(t): t = min(1.0, max(0.0, t)); return t * t * t * (t * (6 * t - 15) + 10)
def span(u, a, b): return min(1.0, max(0.0, (u - a) / max(1e-6, b - a)))


def vec(at): la, lo = map(math.radians, at); return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
def latlon(v): v = np.asarray(v); return np.stack([np.degrees(np.arctan2(v[..., 2], np.hypot(v[..., 0], v[..., 1]))), np.degrees(np.arctan2(v[..., 1], v[..., 0]))], -1)


def arc(a, b, n=240, long=False):
    """(lat, lon) points of the great circle a -> b, and its length in km."""
    p, q = vec(a), vec(b); w = math.atan2(float(np.linalg.norm(np.cross(p, q))), float(p @ q)); side = q - p * float(p @ q); side /= np.linalg.norm(side)
    if long: side, w = -side, 2 * math.pi - w
    t = np.linspace(0, w, n)[:, None]
    return latlon(p * np.cos(t) + side * np.sin(t)), w * KM


def straight(a, b, n=240):
    """(lat, lon) points of the straight Mercator line a -> b (constant compass course), and its real length in km."""
    f = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2)); dl = (b[1] - a[1] + 180) % 360 - 180
    psi = np.linspace(f(a[0]), f(b[0]), n); lat = np.degrees(2 * np.arctan(np.exp(psi)) - np.pi / 2); lon = np.linspace(a[1], a[1] + dl, n)
    d, dp = math.radians(b[0] - a[0]), f(b[0]) - f(a[0]); q = d / dp if abs(dp) > 1e-9 else math.cos(math.radians(a[0]))
    return np.stack([lat, lon], 1), math.hypot(d, q * math.radians(dl)) * KM


def move_on_globe(p, frm, to):
    """Points (lon, lat) turned on the globe so that `frm` lands on `to` with north still up: size and shape do not change."""
    la, lo = np.radians(p[:, 1]), np.radians(p[:, 0] - frm[1]); v = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
    t = math.radians(to[0] - frm[0]); x, z = v[:, 0] * math.cos(t) - v[:, 2] * math.sin(t), v[:, 0] * math.sin(t) + v[:, 2] * math.cos(t)
    out = latlon(np.stack([x, v[:, 1], z], 1)); return np.stack([out[:, 1] + to[1], out[:, 0]], 1)


# ---------- drawing ----------

class Page:
    """One frame: shapes at twice the size, then text at full size. Every text box is kept in .texts for the safe-area test."""
    def __init__(self, w, h, scale=1.0):
        self.w, self.h, self.land, self.s, self.texts = w, h, w > h, SS * scale, []; self.moved = []
        self.im = Image.new("RGB", (round(w * self.s), round(h * self.s)), SEA2); self.d = ImageDraw.Draw(self.im, "RGBA"); self.late = []

    def poly(self, xy, fill, edge=None, width=0):
        x0, y0 = xy.min(0); x1, y1 = xy.max(0)
        if x1 < 0 or y1 < 0 or x0 > self.w or y0 > self.h or (x1 - x0 < .4 and y1 - y0 < .4): return
        pts = [tuple(q) for q in (xy * self.s).tolist()]
        if fill: self.d.polygon(pts, fill=fill)
        if edge: self.d.line(pts + pts[:1], fill=edge, width=max(1, round(width * self.s)), joint=None)

    def line(self, xy, col, width, dash=0):
        if len(xy) < 2: return
        if dash:
            step = np.hypot(*np.diff(xy, axis=0).T); at = np.concatenate([[0], np.cumsum(step)])
            for a in np.arange(0, at[-1], 2 * dash):
                t = np.linspace(a, min(a + dash, at[-1]), 4); self.line(np.stack([np.interp(t, at, xy[:, 0]), np.interp(t, at, xy[:, 1])], 1), col, width)
            return
        self.d.line([tuple(q) for q in (xy * self.s).tolist()], fill=col, width=max(1, round(width * self.s)), joint="curve" if len(xy) < 60 else None)   # rounded corners are slow, and a dense line has none

    def disc(self, c, r, fill=None, edge=None, width=4):
        b = [(c[0] - r) * self.s, (c[1] - r) * self.s, (c[0] + r) * self.s, (c[1] + r) * self.s]
        self.d.ellipse(b, fill=fill, outline=edge, width=max(1, round(width * self.s)))

    def text(self, s, xy, size, col=(255, 255, 255), anchor="mm", weight="Bold", alpha=1.0, stroke=6, tied=False):
        """Kept inside SAFE: moved, and made smaller when it is too wide."""
        if alpha <= 0.02 or not str(s).strip(): return
        x0, y0, x1, y1 = SAFE[self.land]; f = R.font(weight, size); d = ImageDraw.Draw(self.im)
        box = lambda f: d.textbbox((0, 0), s, font=f, anchor=anchor, stroke_width=stroke)
        while size > 24 and box(f)[2] - box(f)[0] > x1 - x0: size -= 2; f = R.font(weight, size)
        b = box(f); x = min(max(xy[0], x0 - b[0]), x1 - b[2]); y = min(max(xy[1], y0 - b[1]), y1 - b[3])
        if not self.land and y + b[3] > CAPTIONS[0] and y + b[1] < CAPTIONS[1]: y = CAPTIONS[0] - b[3]
        far = math.hypot(x - xy[0], y - xy[1])
        if far > 45: self.moved.append(s)
        if tied: alpha *= min(1, max(0, 2 - far / 45))   # the name of a place fades out before it stands somewhere else
        if alpha <= 0.02: return
        self.texts.append((s, (x + b[0], y + b[1], x + b[2], y + b[3]))); self.late.append((s, x, y, f, col, anchor, alpha, stroke))

    def done(self):
        im = self.im.resize((self.w, self.h), Image.BOX) if self.s != SS else self.im.reduce(SS); d = ImageDraw.Draw(im, "RGBA")
        for s, x, y, f, col, anchor, a, stroke in self.late:
            d.text((x, y), s, font=f, fill=(*col, round(255 * a)), anchor=anchor, stroke_width=stroke, stroke_fill=(6, 14, 28, round(255 * a)))
        return im


def thin(q):
    """Drops points less than half a pixel from the one before."""
    g = np.round(q * 2); keep = np.ones(len(q), bool); keep[1:] = (g[1:] != g[:-1]).any(1); return q[keep] if keep.sum() > 2 else q[:3]


def rings(sh, cam, page):
    """(key, hole, pixels) of every ring that can be on screen."""
    xy, hid = cam.xy(sh.pts); off = [0.0]
    if cam.kind == "flat":  # the world repeats left and right
        turn = cam.k * 2 * math.pi; off = [0.0, turn, -turn]
    for i, k in enumerate(sh.key):
        a, b = sh.cut[i], sh.cut[i + 1]
        if hid[a:b].all(): continue
        q = xy[a:b]
        for o in off:
            if o and (q[:, 0].max() + o < 0 or q[:, 0].min() + o > page.w): continue
            if q[:, 1].max() < 0 or q[:, 1].min() > page.h or (not o and (q[:, 0].max() < 0 or q[:, 0].min() > page.w)): continue
            yield k, sh.hole[i], thin(q + (o, 0) if o else q)


def visible(cam, lonlat):
    """Pixel runs of a line, broken where it goes behind the globe or around the edge of a flat map."""
    p = np.array(lonlat, float)
    if cam.kind == "flat":
        p[:, 0] = np.degrees(np.unwrap(np.radians(p[:, 0]))); p[:, 0] -= 360 * round((p[:, 0].mean() - cam.lon) / 360)
    xy, hid = cam.xy(p); out, cur = [], []
    for q, h in zip(xy, hid):
        if h: out.append(cur); cur = []
        else: cur.append(q)
    return [np.array(c) for c in out + [cur] if len(c) > 1]


@functools.lru_cache(8)
def shade(d):
    """Light and shadow of a ball, d pixels wide."""
    y, x = np.mgrid[-1:1:256j, -1:1:256j]; r = np.hypot(x, y); lit = np.clip(1.0 - np.hypot(x + .35, y + .4) * .62, 0, 1)
    a = np.where(r < 1, np.clip(1 - lit, 0, .75) * 185, 0).astype(np.uint8)
    return Image.fromarray(a).resize((d, d), Image.BICUBIC)


def sea(page, cam):
    """Water and the globe's rim."""
    s = page.s
    if cam.kind == "globe" and cam.k < math.hypot(max(cam.focus[0], page.w - cam.focus[0]), max(cam.focus[1], page.h - cam.focus[1])):   # its rim is in the picture
        (cx, cy), r = cam.focus, cam.k
        for i in (3, 2, 1): page.disc((cx, cy), r + 14 * i, fill=(24 - 5 * i + 9, 78 - 14 * i, 138 - 22 * i))   # air
        page.disc((cx, cy), r, fill=SEA)
    else: page.d.rectangle((0, 0, page.im.width, page.im.height), fill=SEA)


def grid(page, cam):
    """Faint lines of latitude and longitude, over the water and the land."""
    deg = page.w / cam.k * 57.3; step = next((v for v in (1, 2, 5, 10, 15, 30) if deg / v < 9), 30); c = (190, 220, 245, 26)
    if deg < 3: return
    la, lo = np.linspace(-85, 85, 86), np.linspace(-180, 180, 181)
    if deg < 60: la, lo = np.linspace(max(-85, cam.lat - 2.2 * deg), min(85, cam.lat + 2.2 * deg), 60), np.linspace(cam.lon - 2 * deg, cam.lon + 2 * deg, 60)
    for m in range(-180, 180, step):
        if step >= 10 or abs((m - cam.lon + 180) % 360 - 180) < deg * 2:
            for q in visible(cam, np.stack([np.full(len(la), float(m)), la], 1)): page.line(q, c, 2)
    for p in range(-90 + step, 90, step):
        if step >= 10 or abs(p - cam.lat) < deg * 2.2:
            for q in ([cam.xy(np.stack([np.linspace(-180, 180, 181) + cam.lon, np.full(181, float(p))], 1))[0]] if cam.kind == "flat" else visible(cam, np.stack([lo, np.full(len(lo), float(p))], 1))): page.line(q, c, 2)


def detail_for(cam, page, spec):
    """The finer coast, for a scene that ends inside its box."""
    k = spec.get("detail"); return world()["detail"][k] if k else None


def land(page, cam, colors=None, edges=(), fade=1.0, detail=None, states=(), plain=False):
    """Coast, land, lakes. colors: {country code: rgb}, edges: country codes whose outline is drawn, or {code: opacity}."""
    colors = colors or {}; w = world(); edges = edges if isinstance(edges, dict) else {k: 1.0 for k in edges}
    mix = lambda c: tuple(round(SEA[i] + (c[i] - SEA[i]) * fade) for i in range(3)) if fade < 1 else c
    rs = [r for r in rings(w["land"], cam, page) if not r[1]]
    for _, _, q in rs:
        if len(q) > 5: page.poly(q, None, mix(SHORE), 8)
    for k, _, q in rs:
        c = mix(colors.get(k, LAND)); e = k in colors and not plain and k not in GROUPS["SOMALIA"]; page.poly(q, c, mix(EDGE) if e else c, 2 if e else 1.2)
    for _, h, q in rings(w["water"], cam, page): page.poly(q, mix(LAND) if h else mix(LAKE))
    if detail:  # cover the coarse coast inside the box by the fine one
        (x0, y0, x1, y1), g = detail["box"], .004; x0, y0, x1, y1 = x0 + g, y0 + g, x1 - g, y1 - g; n = np.linspace(0, 1, 80); sh = detail["coast"]
        rim = np.concatenate([np.stack([x0 + (x1 - x0) * n, y0 + 0 * n], 1), np.stack([x1 + 0 * n, y0 + (y1 - y0) * n], 1), np.stack([x1 - (x1 - x0) * n, y1 + 0 * n], 1), np.stack([x0 + 0 * n, y1 - (y1 - y0) * n], 1)])
        page.poly(cam.xy(rim)[0], SEA)
        for i in range(len(sh)): shore(page, cam, sh.pts[sh.cut[i]:sh.cut[i + 1]], detail["box"])
        for _, h, q in rings(sh, cam, page): page.poly(q, SEA if h else LAND)
        for k, c, a in states:
            for _, h, q in rings(w["state"][k], cam, page): page.poly(q, (*c, round(255 * a)), (255, 255, 255, round(200 * a)), 3)
        for _, h, q in rings(detail["water"], cam, page): page.poly(q, LAND if h else LAKE)
        for k, c, a in states:
            for _, h, q in rings(w["state"][k], cam, page): page.poly(q, None, (255, 255, 255, round(130 * a)), 3)
    for k, _, q in rs:
        if edges.get(k, 0) > .02: page.poly(q, None, (255, 255, 255, round(210 * edges[k])), 3)


def shore(page, cam, p, box):
    """Light water along a coast, but not along the cut edge of a detail box."""
    x0, y0, x1, y1 = box; near = (abs(p[:, 0] - x0) < .002) | (abs(p[:, 0] - x1) < .002) | (abs(p[:, 1] - y0) < .002) | (abs(p[:, 1] - y1) < .002)
    q = cam.xy(p)[0]; run = []
    if q[:, 0].max() < 0 or q[:, 1].max() < 0 or q[:, 0].min() > page.w or q[:, 1].min() > page.h: return
    g = np.round(q); keep = np.ones(len(q), bool); keep[1:] = (g[1:] != g[:-1]).any(1); q, near = q[keep], near[keep]
    for i in range(len(q) + 1):
        i %= len(q)
        if near[i]: page.line(np.array(run), SHORE, 8); run = []
        else: run.append(q[i])
    page.line(np.array(run), SHORE, 8)


def rgb(c, i=0): return COL.get(c, RAMP[i % len(RAMP)]) if isinstance(c, str) or c is None else tuple(c)


def when(it, u):
    """How visible an item is: comes at "when", goes at "until"."""
    a = ease(span(u, it["when"], it["when"] + .14)) if it.get("when") else 1.0
    return a * (1 - ease(span(u, it["until"], it["until"] + .16))) if "until" in it else a


def items(page, cam, its, u, t):
    """Pins, lines and circles that appear at "when" and go at "until" (0-1 of the action)."""
    for i, it in enumerate(its or []):
        a = when(it, u)
        if a <= .02: continue
        c = rgb(it.get("color", "yellow")); kind = it.get("t", "pin"); A = lambda v: (*c, round(v * a))
        if kind == "line":
            seg = [arc(p, q, 60)[0] for p, q in zip(it["pts"], it["pts"][1:])]; pts = np.concatenate(seg)[:, ::-1]; pts = pts[: max(2, round(len(pts) * a))]
            for q in visible(cam, pts):
                page.line(q, (6, 14, 28, round(150 * a)), 13, 26 if it.get("dash") else 0); page.line(q, A(255), 7, 26 if it.get("dash") else 0)
            if it.get("name"):
                q = visible(cam, np.concatenate(seg)[:, ::-1])
                if q: m = max(q, key=len); p = m[int(len(m) * it.get("name_at", .5))]; put_name(page, p, it, a, c)
        elif kind == "dateline":
            for l in world()["dateline"]:
                for q in visible(cam, np.array(l).reshape(-1, 2) / 1000): page.line(q, (6, 14, 28, round(150 * a)), 13); page.line(q, A(255), 7)
        elif kind == "text":
            xy, hid = cam.xy([it["at"][::-1]])
            if not hid[0]: put_name(page, xy[0], {"side": "c", **it}, a, rgb(it.get("color", "white")))
        elif kind == "circle":
            la, lo = it["at"]; r = it["km"] / KM; b = np.linspace(0, 2 * np.pi, 145)[:-1]; p = vec((la, lo)); ro = it.get("rough", 0); r = r * (1 + ro * (.5 * np.sin(2 * b + 1) + .35 * np.sin(3 * b + 2.2) + .25 * np.sin(5 * b)))[:, None] if ro else r; e = np.array([-math.sin(math.radians(lo)), math.cos(math.radians(lo)), 0]); n = np.cross(p, e)
            q = latlon(p * np.cos(r) + (e * np.cos(b)[:, None] + n * np.sin(b)[:, None]) * np.sin(r)); xy, hid = cam.xy(q[:, ::-1])
            if hid.all(): continue
            page.poly(xy, A(it.get("fill", 0) * 255) if it.get("fill") else None, A(255), it.get("width", 5))
            if it.get("name"): put_name(page, xy[np.argmin(xy[:, 1])], {"side": "t", **it}, a, (255, 255, 255))
        elif kind == "pin":
            xy, hid = cam.xy([it["at"][::-1]])
            if hid[0]: continue
            q = xy[0]; pulse = (t * .8 + i * .3) % 1
            page.disc(q, 16 + 40 * pulse, edge=(*c, round(200 * (1 - pulse) * a)), width=5); page.disc(q, 19 * a, fill=(255, 255, 255, round(255 * a))); page.disc(q, 13 * a, fill=A(255))
            if it.get("name"): put_name(page, q, it, a, (255, 255, 255))


def put_name(page, q, it, a, col):
    if not (-20 < q[0] < page.w + 20 and -20 < q[1] < page.h + 20): return
    dx, dy, an = {"r": (32, 0, "lm"), "l": (-32, 0, "rm"), "t": (0, -44, "mm"), "b": (0, 48, "mm"), "c": (0, 0, "mm")}[it.get("side", "r")]
    page.text(it["name"], (q[0] + dx, q[1] + dy), it.get("size", 42), col if it.get("t") != "pin" else (255, 255, 255), an, "Bold", a, tied=True)


def note(page, s, a=1.0): page.text(s, (495, 1450) if not page.land else (112, 732), 40, COL["cyan"], "mm" if not page.land else "lm", "Bold", a)


def number(v, like):
    dec = len(str(like).split(".")[1]) if "." in str(like) else 0
    return f"{v:,.{dec}f}"


def label(page, lb, u, t):
    """The big number (or word) and the small line under it."""
    if not lb: return
    pop = ease(span(t, .1, .45)); cx = 495
    if pop <= .02: return
    s = str(lb.get("text") or "")
    if "num" in lb: s = f"{number(lb['num'] * ease(span(u, 0, .92)), lb['num'])} {lb.get('unit', '')}".strip()
    c = rgb(lb.get("color", "yellow")); size = round((132 if len(s) < 9 else 112 if len(s) < 13 else 92) * (.82 + .18 * pop))
    if page.land: page.text(s, (110, 260), round(size * .95), c, "lm", "Black", pop, 9); page.text(str(lb.get("sub", "")).upper(), (112, 356), 44, (255, 255, 255), "lm", "Bold", pop)
    else: page.text(s, (cx, 440), size, c, "mm", "Black", pop, 10); page.text(str(lb.get("sub", "")).upper(), (cx, 548), 44, (255, 255, 255), "mm", "Bold", pop)


# ---------- the five scenes: f(page, spec, u, t, zoom) with u = 0-1 of the action, t = seconds, zoom = closer in for later parts ----------

def px(page, km): return (page.h if page.land else page.w) / (km / KM)
def drift(t): return 1 + .012 * t


def view(page, s, zoom, t, kind="globe", km=None):
    return Cam(kind, *s["at"], px(page, km or s["km"]) * zoom * drift(t), FOCUS[page.land])


def zoom_cam(page, s, u, t, zoom):
    e = ease(1 - u if s.get("out") else u); a, b = s.get("from") or [s["to"][0] * .3, s["to"][1] - 55], s["to"]
    k = math.exp((1 - e) * math.log(px(page, s.get("start_km", 14500))) + e * math.log(px(page, s["km"])))
    if tuple(a) == tuple(b): p = b
    else:  # turn first: the place is never further from the middle than 0.3 of the picture's width
        q, far = arc(a, b, 400); u_ = 1 - u if s.get("out") else u; left = min(far * (1 - ease(u_ / .6)), .3 * page.w / k * KM); f = (1 - left / far) * 399; i = min(398, int(f)); p = q[i] + (q[i + 1] - q[i]) * (f - i)
    c = Cam("globe", p[0], p[1], k * (1 + (zoom - 1) * e) * drift(t), FOCUS[page.land])
    return c


def highlights(s): return {k: rgb(v) for k, v in ((c, col) for ks, col in ((s.get("glow") or {}) if isinstance(s.get("glow"), dict) else {c: "yellow" for c in s.get("glow") or []}).items() for c in codes(ks))}


def base(page, cam, s, u, t, colors=None):
    """World + what every scene may show."""
    its = s.get("items") or []; colors = {**highlights(s), **(colors or {})}; edges = {k: 1.0 for k in codes(s.get("borders"))}
    for it in its:
        a = when(it, u)
        if it.get("t") == "area":
            for k in codes(it["id"]): c = rgb(it.get("color", "yellow")); colors[k] = tuple(round(LAND[i] + (c[i] - LAND[i]) * a) for i in range(3))
        if it.get("t") == "border": edges.update({k: a for k in codes(it["ids"])})
    st = [(i["id"], rgb(i.get("color", "yellow")), when(i, u)) for i in its if i.get("t") == "state"]
    sea(page, cam); land(page, cam, colors, edges, detail=detail_for(cam, page, s), states=st, plain=s.get("plain", False)); grid(page, cam)
    if s.get("shift"): shifted(page, cam, s["shift"], u)
    dim = min(1.0, max(0.0, (1.3 - cam.k / page.h) / .7)) if cam.kind == "globe" else 0
    if dim > .02:  # the ball's shadow fades while the camera comes closer
        d = 2 * cam.k * page.s; m = shade(512); x, y = cam.focus[0] * page.s - d / 2, cam.focus[1] * page.s - d / 2
        a, b, c, e = max(0, round(x)), max(0, round(y)), min(page.im.width, round(x + d)), min(page.im.height, round(y + d))   # only the part in the picture
        m = m.resize((c - a, e - b), Image.BILINEAR, box=[min(512, max(0, v * 512 / d)) for v in (a - x, b - y, c - x, e - y)]).point(lambda v: v * dim)
        page.im.paste((2, 8, 22), (a, b), m); page.d = ImageDraw.Draw(page.im, "RGBA")
    items(page, cam, [i for i in its if i.get("t", "pin") not in ("area", "border", "state")], u, t)
    if s.get("note"): note(page, s["note"])


def scene_zoom(page, s, u, t, zoom): base(page, zoom_cam(page, s, u, t, zoom), s, u, t); label(page, s.get("label"), u, t)


def scene_fill(page, s, u, t, zoom):
    ids = s["ids"]; n = len(ids); h = s.get("hold"); f = span(u, .04, .96) * n if not h else min(1, span(u, .04, .14)) + span(u, h, .96) * (n - 1); col, names = {}, None; cam = view(page, s, zoom, t, s.get("proj", "true"))
    for i, k in enumerate(ids):
        a = ease(span(f, i, i + .8)); c = RAMP[i * len(RAMP) // n] if not s.get("color") else rgb(s["color"])
        if a > 0:
            c = tuple(round(c[j] + (255 - c[j]) * .75 * max(0, 1 - (f - i) / 1.3)) for j in range(3))   # a flash, then its colour
            for q in codes(k): col[q] = tuple(round(LAND[j] + (c[j] - LAND[j]) * a) for j in range(3))
            names = i if a > .3 else names
    base(page, cam, s, u, t, col)
    if names is not None and s.get("names", True) and u < .999:
        cs = codes(ids[names]); q = max((r for r in rings(world()["land"], cam, page) if r[0] in cs), key=lambda r: np.ptp(r[2][:, 0]) * np.ptp(r[2][:, 1]), default=None)
        if q: page.text(short(cs[0]).upper(), tuple((q[2].min(0) + q[2].max(0)) / 2), 46, (255, 255, 255), "mm", "Black", 1.0, 8, tied=True)   # no name rather than one on the wrong country
    lb = dict(s.get("label") or {}); done = sum(f >= i + .4 for i in range(n))
    if lb.pop("count", False): lb = {**lb, "text": f"{done} {lb.get('unit', '')}".strip(), "num": None}; lb.pop("num")
    label(page, lb, u, t)


def short(k): return {"COD": "DR Congo", "COG": "Rep. of the Congo", "CAF": "Central African Rep.", "SOM": "Somalia"}.get(k, world()["countries"][k]["name"])


def path_of(p): return straight(p["from"], p["to"]) if p.get("how") == "straight" else arc(p["from"], p["to"], long=p.get("long", False))


def piece(p):
    """The path, or its stretch "part": [0.3, 0.6], the km before it and the km of it."""
    q, km = path_of(p); a, b = p.get("part", (0, 1)); n = len(q) - 1; i, j = round(a * n), round(b * n)
    return q[i:j + 1], km * i / n, km * (j - i) / n


def scene_route(page, s, u, t, zoom):
    ps = [(p, *piece(p)) for p in s["paths"]]; flat = s.get("proj") == "flat"; n = len(ps); at = []
    for i, (p, *_) in enumerate(ps): a, b = p.get("when", i / n), p.get("until", (i + 1) / n); at.append(ease(span(u, a, b)))
    now = max((i for i in range(n) if at[i] > 0), default=0); pts = ps[now][1]
    if flat or s.get("still"): cam = view(page, s, zoom, t, "flat" if flat else "globe")
    else:  # the globe turns along with the tip of the line
        h = min(1, at[now] * .94 + .03); la, lo = pts[round(h * (len(pts) - 1))]; cam = Cam("globe", float(la) * .8, float(lo), px(page, s.get("km", 14500)) * zoom * drift(t), FOCUS[page.land])
    base(page, cam, s, u, t); shown = 0.0
    for i, (p, q, km0, km) in enumerate(ps):
        if at[i] <= 0: continue
        c = rgb(p.get("color"), i); m = at[i] * (len(q) - 1); j = int(m); part = q[: j + 1]
        if j < len(q) - 1: part = np.vstack([part, q[j] + (q[j + 1] - q[j]) * (m - j)]) if abs(q[j + 1][1] - q[j][1]) < 90 else part
        if len(part) > 1:
            for v in visible(cam, part[:, ::-1]): page.line(v, (6, 14, 28, 170), 20); page.line(v, c, 12)
            run = visible(cam, part[:, ::-1]); xy = run[-1][-1] if run and not cam.xy(part[-1:, ::-1])[1][0] else None
            if xy is not None and at[i] < 1: page.disc(xy, 24, fill=(255, 255, 255)); page.disc(xy, 15, fill=c)
        if p.get("part", (0, 1))[0] > 0:
            for v in visible(cam, path_of(p)[0][: round(p["part"][0] * 239) + 1, ::-1]): page.line(v, (6, 14, 28, 170), 20); page.line(v, c, 12)
        if i == now: shown = km0 + km * at[i]
        if p.get("name") and at[i] > .55:
            run = visible(cam, q[:, ::-1])
            if run: m = max(run, key=len); put_name(page, m[int(len(m) * p.get("name_at", .5))], {"side": p.get("side", "t"), "name": p["name"], "t": "line"}, ease(span(at[i], .55, .75)), c)
    lb = dict(s.get("label") or {})
    if lb.pop("count", False):
        mi = lb.get("unit", "MILES").upper().startswith("MI"); v = shown / (1.609344 if mi else 1); r = lb.pop("round", 10)
        lb["text"] = f"{round(v / r) * r:,.0f} {lb.get('unit', 'MILES')}"; lb["color"] = rgb(ps[now][0].get("color"), now)
    label(page, lb, u, t)


def size_shapes(s, page_w, page_h, land_, zoom=1.0):
    """The flat (Mercator) and the true-size pixels of both shapes: [(which, ring index, start, end)], and the scale of the end."""
    w = world(); over = codes(s["over"]); mv = s["move"]; dummy = type("P", (), {"w": page_w, "h": page_h, "land": land_})
    k2 = px(dummy, s["km"]) * zoom; fx, fy = FOCUS[land_]; cen = s["at"]
    end = Cam("true", *cen, k2, (fx, fy)); m = s.get("start") or {}
    flat = Cam("flat", *(m.get("at") or cen), px(dummy, m.get("km") or s["km"] * 1.6), (fx, fy + (m.get("dy") or 0))); out = []
    def rs(ids):
        sh = w["land"]
        return [sh.pts[sh.cut[i]:sh.cut[i + 1]] for i in range(len(sh)) if sh.key[i] in ids and not sh.hole[i]]
    for r in rs(over): out.append(("over", flat.xy(r)[0], end.xy(r)[0]))
    if isinstance(mv, dict):  # a disc, true to scale at the end, coming from above
        r = mv["circle_km"] / 2 / KM; b = np.linspace(0, 2 * np.pi, 181)[:-1]; to = s.get("to") or cen; c = end.xy([to[::-1]])[0][0]
        q = np.stack([c[0] + np.cos(b) * r * k2, c[1] + np.sin(b) * r * k2], 1); out.append(("move", q if s.get("still") else q - (0, page_h * .4), q))
    else:
        big = [r for r in rs(codes(mv))]; main = max(big, key=lambda r: np.ptp(r[:, 0]) * np.ptp(r[:, 1])); mid = (float(main[:, 1].min() + main[:, 1].max()) / 2, float(main[:, 0].min() + main[:, 0].max()) / 2)
        for r in big: out.append(("move", flat.xy(r)[0], end.xy(move_on_globe(r, mid, s.get("to") or cen))[0]))
    return out, k2, flat


def moon(page, q):
    """A grey disc with a few darker plains, see-through enough for the coast below."""
    lo, hi = q.min(0), q.max(0); c, r = (lo + hi) / 2, float(hi[0] - lo[0]) / 2; page.disc(c, r, fill=(222, 224, 232, 226))
    for x, y, s_, a in ((-.38, -.42, .27, 90), (.08, -.46, .16, 90), (.32, -.2, .2, 95), (.5, .06, .15, 85), (-.55, -.02, .24, 80), (-.3, .3, .15, 75), (.62, -.32, .1, 90), (-.12, -.1, .1, 60), (.12, .62, .06, 60), (-.02, .78, .04, 50)):
        page.disc(c + (x * r, y * r), s_ * r, fill=(150, 156, 176, a))
    page.disc(c, r, edge=(255, 255, 255), width=6)


def scene_size(page, s, u, t, zoom):
    parts, k2, flat = size_shapes(s, page.w, page.h, page.land, zoom); disc = isinstance(s["move"], dict); e = ease(span(u, .0 if disc else .22, .85)); g = drift(t); f = np.array(FOCUS[page.land])
    if disc: sea(page, Cam("true", *s["at"], k2, tuple(f)))
    else:
        sea(page, flat); land(page, flat, fade=1 - ease(span(u, .15, .4)))
        if u < .4: grid(page, flat)
    c1, c2 = LAND, rgb(s.get("color", "yellow")); hi = tuple(min(255, v + 26) for v in c1)
    for which, a, b in parts:
        if which == "over": q = b if disc else a + (b - a) * e; page.poly(f + (q - f) * g, hi, hi, 1.2)
    for which, a, b in parts:
        if which == "move":
            q = f + (a + (b - a) * e - f) * g
            if disc: moon(page, q)
            else: page.poly(q, (*c2, 205 if e > .02 else 255), (255, 255, 255), 4)
    if disc:
        for which, a, b in parts:
            if which == "over": page.poly(f + (b - f) * g, None, (20, 60, 50, 220), 4)
    for which, txt in (("over", s.get("over_name")), ("move", s["move"].get("name") if disc else s.get("move_name"))):
        q = max((f + ((a + (b - a) * e if not disc or which == "move" else b) - f) * g for w_, a, b in parts if w_ == which), key=lambda r: np.ptp(r[:, 0]) * np.ptp(r[:, 1])); mid = (q.min(0) + q.max(0)) / 2
        off = np.array(s.get(f"{which}_off", (0, 0))) * e
        if txt and 0 < mid[1] < page.h: page.text(txt, tuple(mid + off), 50, (255, 255, 255), "mm", "Black", 1.0, 8)
    note(page, "SAME SCALE, TRUE SIZE" if u > .85 or disc else "AS A WALL MAP SHOWS IT" if u < .2 else "")
    lb = s.get("label"); label(page, lb, span(u, .4, 1), t if s.get("still") else (0 if u < .7 else 9 if u > .8 else (u - .7) * 5))


def scene_borders(page, s, u, t, zoom): base(page, view(page, s, zoom, t, s.get("proj", "globe")), s, u, t); label(page, s.get("label"), u, t)


def shifted(page, cam, sh, u):
    """California and Baja California as an island: the real shape moved off the coast by km [east, north]."""
    a = ease(span(u, sh.get("when", .1), sh.get("until", .6)))
    if "back" in sh: a *= 1 - ease(span(u, sh["back"], min(1, sh["back"] + .3)))
    if sh.get("start"): a = 1 - a   # an island first, then it goes back to the coast
    rs = [r for r in rings(world()["split"], cam, page) if not r[1]]; k = cam.k / KM; off = np.array([sh["km"][0] * k, -sh["km"][1] * k]) * a
    for _, _, q in rs: page.poly(q, SEA, SEA, 11)
    c = rgb(sh.get("color", "yellow"))
    for _, _, q in rs: page.poly(q + off, None, SHORE, 9 * a + .5)
    for _, _, q in rs: page.poly(q + off, c, c, 1.5)


SCENES = {"zoom": scene_zoom, "fill": scene_fill, "route": scene_route, "size": scene_size, "borders": scene_borders}

# one plain example per scene, for the tests and for a look at the engine
DEMO = {
    "demo-zoom": {"scene": "zoom", "to": [-48.877, -123.393], "km": 9000, "from": [10, -60], "label": {"num": 2688, "unit": "KM", "sub": "to the nearest land"}, "items": [{"at": [-48.877, -123.393], "name": "POINT NEMO", "side": "b"}]},
    "demo-fill": {"scene": "fill", "ids": ["MRT", "SEN", "MLI", "NER", "TCD", "CMR", "GAB"], "at": [9, 8], "km": 7400, "label": {"count": True, "sub": "countries"}},
    "demo-route": {"scene": "route", "proj": "flat", "at": [44, -147], "km": 19500, "paths": [{"from": [40.64, -73.78], "to": [35.55, 139.78], "how": "straight", "color": "red"}, {"from": [40.64, -73.78], "to": [35.55, 139.78], "color": "yellow"}], "label": {"count": True, "unit": "MILES"}},
    "demo-size": {"scene": "size", "move": "GRL", "over": "AFRICA", "at": [9, 17], "to": [6, 21], "km": 9800, "start": {"at": [42, 0], "km": 19500}, "label": {"text": "14x", "sub": "Africa against Greenland"}},
    "demo-borders": {"scene": "borders", "at": [32, -114], "km": 3000, "detail": "california", "shift": {"km": [-330, 40], "when": .05, "until": .7}, "label": {"text": "1653", "sub": "California, an island"}},
}


# ---------- provider ----------

NEED = {"zoom": ("to", "km"), "fill": ("ids", "at", "km"), "route": ("paths",), "size": ("move", "over", "at", "km"), "borders": ("at", "km")}


def problems(s):
    """What is wrong with a scene, in words (used by check_scripts.py). Empty = it can be drawn."""
    if s.get("scene") not in SCENES: return [f"scene must be one of {sorted(SCENES)}"]
    out = [f"{s['scene']} needs {k}" for k in NEED[s["scene"]] if k not in s]
    try:
        codes(s.get("borders")); codes([k for k in (s.get("glow") or [])]); codes(s.get("ids"))
        if s["scene"] == "size":
            codes(s.get("over")); bad = [k for k in ([] if isinstance(s.get("move"), dict) else [s.get("move")]) + [k for k in ([s["over"]] if isinstance(s["over"], str) else s["over"]) if k != "AFRICA"] if k not in SIZE_OK]
            if bad: out.append(f"size of {bad} is not checked against a published area (SIZE_OK)")
        if s["scene"] == "route" and any(p.get("from") == p.get("to") for p in s.get("paths") or []): out.append("a path starts and ends at the same place")
        if s.get("detail") and s["detail"] not in world()["detail"]: out.append(f"no detail box {s['detail']}")
        if not out:
            for size in ((1080, 1920), (1920, 1080)): out += crossed(frame(s, 1.0, 5.0, *size, scale=.25))
            out += [f'"{n}" does not fit where it belongs (captions or the edge are in the way)' for n in frame(s, 1.0, 5.0, 1080, 1920, scale=.25).moved]
    except Exception as e: out.append(f"cannot be drawn: {str(e)[:120]}")
    return out


def crossed(page):
    """Names of texts that lie on top of each other."""
    b = page.texts; hit = lambda a, c: min(a[2], c[2]) - max(a[0], c[0]) > 8 and min(a[3], c[3]) - max(a[1], c[1]) > 14
    return [f'"{b[i][0]}" and "{b[j][0]}" overlap' for i in range(len(b)) for j in range(i) if hit(b[i][1], b[j][1])]


def find(name):
    """The scene behind a key: in the script being rendered, "<script id>/<key>" from its file, or a demo."""
    if name in DEMO: return DEMO[name]
    sc = clip_source.CONTEXT.get("script") or {}
    if "/" in name:
        i, name = name.split("/", 1); f = next(iter(sorted((ROOT / "scripts" / "facts").glob(f"*/{i}.json"))), None); sc = json.loads(f.read_text(encoding="utf-8")) if f else {}
    return (sc.get("maps") or {}).get(name)


def parts_of(name):
    """How many pieces of this scene the script lists on one line: the action must end within the first two of them. On the last line
    it must end in the first one, because facts.build shows the hook again over the end of that line."""
    sc = clip_source.CONTEXT.get("script") or {}; ls = list(sc.get("lines") or [])
    count = lambda l: sum(1 for c in clip_source.specs(l.get("clips")) if ":" in c and c.split(":", 1)[1].split("@")[0] == name)
    return 1 if ls and count(ls[-1]) else max([1] + [count(l) for l in [{"clips": sc.get("hook_clips")}] + ls])


def frame(s, u, t, w, h, zoom=1.0, scale=1.0):
    """One picture. u: how far the action is (0-1), t: seconds on the clock."""
    page = Page(w, h, scale); SCENES[s["scene"]](page, s, min(1.0, max(0.0, u)), t, zoom); return page


def worker(module, job):
    """Runs in its own Python: every n-th picture, raw, to stdout."""
    import importlib
    j = json.loads(job); m = importlib.import_module(module); out = sys.stdout.buffer
    for i in range(j["first"], j["count"], j["step"]): out.write(m.picture(j["scene"], i / FPS, j).tobytes())


def encode(scene, seconds, out, w, h, module="map_scenes", **job):
    """30 pictures a second into an mp4. The pictures are drawn by separate Python processes, one per core (max 4), not by a fork
    of the caller: facts.build has the voice model and its threads loaded."""
    n = max(1, min(4, os.cpu_count() or 1)); count = math.ceil(seconds * FPS); size = w * h * 3
    job = {"scene": scene, "w": w, "h": h, "count": count, "step": n, **job}
    code = "import sys; sys.path.insert(0, sys.argv[1]); import map_scenes; map_scenes.worker(sys.argv[2], sys.argv[3])"
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    ws = [subprocess.Popen([sys.executable, "-c", code, str(Path(__file__).parent), module, json.dumps({**job, "first": i})], stdout=subprocess.PIPE, env=env) for i in range(n)]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    try:
        for i in range(count):
            b = ws[i % n].stdout.read(size)
            if len(b) != size: raise RuntimeError(f"picture {i} is missing")
            p.stdin.write(b)
    except Exception:
        Path(out).unlink(missing_ok=True); raise
    finally:
        p.stdin.close(); p.wait()
        for x in ws: x.stdout.close(); x.kill(); x.wait()
    if p.returncode: raise RuntimeError(f"ffmpeg {p.returncode}")
    return out


def picture(s, t, j): return frame(s, (j["t0"] + t) / j["end"], j["t0"] + t, j["w"], j["h"], j["zoom"]).done()


def action_end(seconds, parts):
    """When the action is done, in seconds from the start of the first piece. facts.build cuts a line over 4.2 s into pieces of at most
    ~3.6 s; a piece of 3.4 s or more is usually a line that fitted in one piece, so nothing comes after it."""
    return seconds * (.82 if parts < 2 or seconds >= 3.4 else 1.7)


def clip(s, seconds, out, landscape=False, part=1, parts=1, extra=0.0):
    w, h = (1920, 1080) if landscape else (1080, 1920)
    return encode(s, seconds + extra, out, w, h, t0=(part - 1) * seconds, end=action_end(seconds, parts), zoom=1.12 if part == 2 else 1.0)


def fetch(name, seconds, tmp, landscape):
    key, _, part = name.partition("@"); s = find(key)
    if not s or s.get("scene") not in SCENES: print(f"map:{name} is not defined in this script"); return None
    out = Path(tmp) / f"map-{key.replace('/', '_')}-{part or 1}-{round(seconds * 100)}.mp4"; t = time.time()
    clip(s, seconds, out, landscape, int(part or 1), parts_of(key), .2); print(f"map:{name}: {seconds:.1f} s drawn in {time.time() - t:.0f} s")
    clip_source.note(f"map:{name}", creator="own drawing", title=f"map, {s['scene']}", source="our own maps (shapes: Natural Earth)")
    return out


def sheet(video, out, cols=6, n=12, width=240):
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf", f"fps={n}/{d:.3f},scale={width}:-2,tile={cols}x{math.ceil(n / cols)}:padding=6", "-frames:v", "1", "-q:v", "3", str(out)], check=True)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]; secs = float(a[a.index("--seconds") + 1]) if "--seconds" in a else 8.0; key = a[0]; d = ROOT / "out"; d.mkdir(exist_ok=True)
    s = find(key); assert s, f"no scene {key}"; o = d / f"map-{key.replace('/', '_')}{'-wide' if '--landscape' in a else ''}.mp4"; t = time.time(); clip(s, secs, o, "--landscape" in a)
    print(o, f"{secs:.0f} s drawn in {time.time() - t:.1f} s")
    if "--sheet" in a: print(sheet(o, o.with_suffix(".jpg")))
