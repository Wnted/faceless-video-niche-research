"""Makes assets/geo/world.json.gz from Natural Earth (see README.md next to this file).

  python assets/geo/build.py <directory with the ne_*.geojson files>

Contents: {"version", "countries": {code: {"name", "area_km2", "polys"}}, "lakes": [polys], "states": {code: polys}, "dateline": [flat lines], "detail": {box: {...}}}
A poly is a list of rings (outer ring first, then holes); a ring is a flat list lon, lat, lon, lat ... in 1/1000 degree.
Detail boxes hold the finer 1:10m coast and lakes, cut to the box, for the few places a scene zooms into.
"""
import gzip, json, math, sys
from pathlib import Path

VERSION = "5.1.2"
# name: (west, south, east, north), only where a map scene goes closer than the 1:50m data can stand
BOXES = {"bering": (-173.0, 64.0, -164.0, 68.0), "woods": (-98.5, 46.5, -91.5, 51.0), "luzon": (118.5, 12.0, 123.5, 17.5), "california": (-126.0, 21.0, -103.0, 43.5)}
# id fields of ne_10m_admin_1: Minnesota, California and the two Mexican states of the Baja California peninsula
STATES = {"US-MN": "MIN", "US-CA": "CAL", "MX-BCN": "BCN", "MX-BCS": "BCS"}


def polys(g):
    return [] if not g else g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]


def area(ring):
    """Area in square km on a sphere of 6371.0088 km, by the line integral of sin(latitude)."""
    s = 0.0
    for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:] + ring[:1]):
        s += math.radians(x2 - x1) * (2 + math.sin(math.radians(y1)) + math.sin(math.radians(y2)))
    return abs(s / 2) * 6371.0088 ** 2


def phantom(ring):
    """Sandy Island (19.22 S, 159.93 E), which does not exist, is still in Natural Earth as part of New Caledonia. Left out."""
    return all(159.5 < p[0] < 160.4 and -19.6 < p[1] < -18.8 for p in ring)


def flat(ring, scale=1000):
    out = []
    for p in ring:
        q = [round(p[0] * scale), round(p[1] * scale)]
        if out[-2:] != q: out += q
    return out


def pack(ps): return [r for r in ([flat(ring) for ring in p] for p in ps) if len(r[0]) >= 6]


def clip(ring, box):
    """Sutherland-Hodgman: the part of a ring inside the box."""
    w, s, e, n = box
    for axis, lim, keep in ((0, w, 1), (0, e, -1), (1, s, 1), (1, n, -1)):
        out = []
        for a, b in zip(ring, ring[1:] + ring[:1]):
            ia, ib = (a[axis] - lim) * keep >= 0, (b[axis] - lim) * keep >= 0
            if ia: out.append(a)
            if ia != ib:
                t = (lim - a[axis]) / (b[axis] - a[axis]); q = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]; q[axis] = lim; out.append(q)
        ring = out
        if not ring: return []
    return ring


def dense(ring, box):
    """Extra points along the cut edges, so that they stay on the edge of the box on a round map."""
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        out.append(a)
        if any(a[x] == b[x] == lim for x, lim in ((0, box[0]), (1, box[1]), (0, box[2]), (1, box[3]))):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / .25); out += [[a[0] + (b[0] - a[0]) * i / (n + 1), a[1] + (b[1] - a[1]) * i / (n + 1)] for i in range(1, n + 1)]
    return out


def smooth(ring, box, limit=60):
    """Rounds the corners of a small, coarse ring (Chaikin, twice) that lies fully inside the box."""
    if len(ring) > limit or any(p[0] in (box[0], box[2]) or p[1] in (box[1], box[3]) for p in ring): return ring
    ring = ring[:-1] if ring[0] == ring[-1] else ring
    for _ in range(2): ring = [q for a, b in zip(ring, ring[1:] + ring[:1]) for q in ([.75 * a[0] + .25 * b[0], .75 * a[1] + .25 * b[1]], [.25 * a[0] + .75 * b[0], .25 * a[1] + .75 * b[1]])]
    return ring


def cut(ps, box):
    out = []
    for p in ps:
        rs = [c for c in (clip([q[:2] for q in r], box) for r in p) if len(c) > 2]
        if rs and len(clip([q[:2] for q in p[0]], box)) > 2: out.append([smooth(dense(r, box), box) for r in rs])
    return out


def main(src):
    load = lambda n: json.loads((Path(src) / f"ne_{n}.geojson").read_text(encoding="utf-8"))["features"]
    world = {"version": VERSION, "countries": {}, "lakes": [], "states": {}, "detail": {}}
    for f in load("50m_admin_0_countries"):
        p, ps = f["properties"], polys(f["geometry"])
        world["countries"][p["ADM0_A3"]] = {"name": p["NAME_EN"], "area_km2": round(sum(area([q[:2] for q in r]) * (1 if i == 0 else -1) for x in ps for i, r in enumerate(x))), "polys": pack([x for x in ps if not phantom(x[0])])}
    for f in load("50m_lakes"):
        if (f["properties"].get("scalerank") or 0) <= 4: world["lakes"] += pack(polys(f["geometry"]))
    for f in load("10m_admin_1_states_provinces"):
        k = STATES.get(f["properties"]["iso_3166_2"])
        if k: world["states"][k] = pack(polys(f["geometry"]))
    assert set(world["states"]) == set(STATES.values()), world["states"].keys()
    land = [p for n in ("10m_land", "10m_minor_islands") for f in load(n) for p in polys(f["geometry"])]
    lakes = [p for f in load("10m_lakes") for p in polys(f["geometry"])]
    for k, b in BOXES.items(): world["detail"][k] = {"box": b, "land": pack(cut(land, b)), "lakes": pack(cut(lakes, b))}
    line = next(f for f in load("10m_geographic_lines") if "Date" in f["properties"]["name"])["geometry"]
    world["dateline"] = [flat(p) for p in (line["coordinates"] if line["type"] == "MultiLineString" else [line["coordinates"]])]
    out = Path(__file__).with_name("world.json.gz")
    with open(out, "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", compresslevel=9, mtime=0) as z: z.write(json.dumps(world, separators=(",", ":"), ensure_ascii=False).encode())
    print(out, out.stat().st_size, {k: (len(v["land"]), len(v["lakes"])) for k, v in world["detail"].items()})


if __name__ == "__main__":
    main(sys.argv[1])
