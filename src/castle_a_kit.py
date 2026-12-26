"""Castle in a haystack, look A: everything the pictures share. Soft round toy farmer (posable), straw bales of real single straws, towers, castle, cannon,
farm yard, sun, clouds. Blender 5 (`pip install bpy`), Cycles. Units: metres, Z up, the camera looks towards +Y, things face -Y.
Use: scene() -> sun_sky() -> yard() -> castle() -> bale(...)/bale_wall(...) -> f = Farmer(); f.pose(...) -> camera() -> render()."""
import math, os, time
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
from scipy.ndimage import gaussian_filter, gaussian_filter1d, zoom
from scipy.spatial import cKDTree
import series_kit as K

PI, col, Nodes, link, empty, bez, look, area = math.pi, K.col, K.Nodes, K.link, K.empty, K.bez, K.look, K.area
CACHE = Path(os.environ.get("CASTLE_CACHE", "/tmp/claude-0/s/731195567246/scratchpad/castle_a"))   # the painted clouds are made once and kept here
rgba = lambda c, k=1.0: (*[min(1, x * k) for x in col(c)], 1)
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
sstep = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
SUN = unit((-.60, -.62, .66))   # towards the sun


# ---------------------------------------------------------------- meshes
def mk(name, v, f, mats, uv=None, C=None, parent=None, smooth=True, idx=None, obj=True):
    """Mesh from arrays. uv: per point, metres. C: colour per point. idx: which of the mats each face has."""
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); n, k = f.shape
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(n * k); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32)); me.update(calc_edges=True)
    if uv is not None:
        a = me.attributes.new("uvm", "FLOAT2", "CORNER"); a.data.foreach_set("vector", np.asarray(uv if len(uv) == n * k else np.asarray(uv)[f.ravel()], np.float32).ravel())
    if C is not None:
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
    a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", v.ravel())
    for m in mats if isinstance(mats, (list, tuple)) else [mats]: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set("material_index", np.asarray(idx, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(n, smooth)); return link(bpy.data.objects.new(name, me), parent) if obj else me


def put(me, loc=(0, 0, 0), e=(0, 0, 0), s=1.0, parent=None):   # one more copy of a mesh that exists already (costs no memory)
    o = link(bpy.data.objects.new(me.name, me), parent); o.location, o.rotation_euler, o.scale = loc, e, (s,) * 3 if not hasattr(s, "__len__") else s; return o


def move(o, v): o.data.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); o.data.update()


def grid(nu, nv, closed=False):   # faces of a net of nu x nv points, point (i, j) has number i * nv + j; closed = the u direction runs round
    i, j = np.meshgrid(np.arange(nu if closed else nu - 1), np.arange(nv - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); k = (i + 1) % nu
    return np.stack([i * nv + j, k * nv + j, k * nv + j + 1, i * nv + j + 1], 1)


def strands(P, r, C, sides=3, flat=False):
    """Many thin things in one mesh. P: (n, rings, 3), r: (n, rings) or (n, 1), C: (n, 3) or (n, rings, 3). flat = a blade of two points per ring instead of a tube."""
    n, m = P.shape[:2]; T = unit(np.gradient(P, axis=1)); ref = np.where(np.abs(T[:, :1, 2:3]) < .8, np.array([[[0, 0, 1.]]]), np.array([[[1., 0, 0]]])); U = unit(np.cross(T, ref)); W = np.cross(T, U); r = np.broadcast_to(r, (n, m))
    a = np.array([0, PI]) if flat else np.arange(sides) * 2 * PI / sides; s = len(a)
    if flat: q = np.random.RandomState(1).rand(n) * 2 * PI; H = unit(np.stack([np.cos(q), np.sin(q), 0 * q], 1))[:, None]; U = unit(H - (H * T).sum(-1, keepdims=True) * T); W = U
    v = P[:, :, None] + r[..., None, None] * (np.cos(a)[None, None, :, None] * U[:, :, None] + (0 if flat else np.sin(a)[None, None, :, None] * W[:, :, None]))
    C = np.broadcast_to(C[:, None] if C.ndim == 2 else C, (n, m, 3)); C = np.repeat(C[:, :, None], s, 2).reshape(-1, 3)
    i, j, k = np.meshgrid(np.arange(n), np.arange(m - 1), np.arange(1 if flat else s), indexing="ij"); b = (i * m + j) * s; k2 = (k + 1) % s
    return v.reshape(-1, 3), np.stack([b + k, b + k2, b + s + k2, b + s + k], -1).reshape(-1, 4), C


def tube(P, r, seg=20, up=(0, 0, 1)):   # one tube with round ends as points; returns points, uv (metres round, metres along)
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(r, n).astype(float); T = unit(np.gradient(P, axis=0)); u = unit(np.cross(T[0], up)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    rows, ls = [], []; t = np.linspace(0, PI / 2, 5)[:-1]
    for c, d, rr, l in [(P[0] - T[0] * r[0] * math.cos(x), T[0], r[0] * max(math.sin(x), 1e-3), -r[0] * math.cos(x)) for x in t] + list(zip(P, T, r, L)) + [(P[-1] + T[-1] * r[-1] * math.cos(x), T[-1], r[-1] * max(math.sin(x), 1e-3), L[-1] + r[-1] * math.cos(x)) for x in t[::-1]]:
        u = unit(u - d * (u @ d)); w = np.cross(d, u); a = np.arange(seg + 1) * 2 * PI / seg; rows.append(c + rr * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)); ls.append(np.stack([a * r.mean(), np.full(seg + 1, l)], 1))
    return np.concatenate(rows), np.concatenate(ls), grid(len(rows), seg + 1)


def tube_obj(name, P, r, m, parent=None, seg=20, C=None): v, uv, f = tube(P, r, seg); return mk(name, v, f, m, uv, None if C is None else np.broadcast_to(col(C), (len(v), 3)), parent)


def block(size, m, loc=(0, 0, 0), e=(0, 0, 0), parent=None, bev=.012, seg=2):   # box with worn edges and a uv in metres on every side
    x, y, z = (k / 2 for k in size); v = np.array([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]); f = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ax = [(1, 2), (1, 2), (0, 2), (0, 2), (0, 1), (0, 1)]; off = np.asarray(loc, float); w = v + off
    uv = np.concatenate([w[q][:, ax[i]] for i, q in enumerate(f)]); o = mk("block", v, f, m, uv, None, parent); o.location, o.rotation_euler = loc, e
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width, b.segments = min(bev, min(size) * .49), seg; b.harden_normals = True
    else: o.data.polygons.foreach_set("use_smooth", [False] * 6)
    return o


def turned(prof, m, loc=(0, 0, 0), e=(0, 0, 0), parent=None, n=64, sharp=True):   # lathe with a uv in metres; prof: (radius, height)
    a = np.linspace(0, 2 * PI, n + 1); p = np.array(prof, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; R = max(p[:, 0]); L = L + p[0, 1]
    if sharp: p, L = np.repeat(p, 2, 0)[1:-1], np.repeat(L, 2)[1:-1]
    v = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1) for r, z in p]); uv = np.concatenate([np.stack([a * R, 0 * a + l], 1) for l in L]); f = grid(len(p), n + 1)
    if sharp: f = f.reshape(len(p) - 1, n, 4)[::2].reshape(-1, 4)
    o = mk("turned", v, f, m, uv, None, parent); o.location, o.rotation_euler = loc, e; return o


# ---------------------------------------------------------------- surfaces
class Mat(Nodes):
    """Short words for shader nodes: noise, mix, ramp, bump."""
    def at(s, name="rest"): return s.n("Attribute", attribute_name=name).outputs["Color" if name == "Col" else "Vector"]
    def uv(s): return s.n("Attribute", attribute_name="uvm").outputs["Vector"]
    def stretch(s, v, k, off=(0, 0, 0)): return s.n("Mapping", {"Vector": v, "Scale": k, "Location": off}).outputs[0]
    def noise(s, v, sc, det=3.0, rough=.55, dis=0.0): return s.n("TexNoise", {"Vector": v, "Scale": sc, "Detail": det, "Roughness": rough, "Distortion": dis}).outputs[0]
    def mix(s, f, a, b, how="MIX"): return s.n("Mix", {0: f, 6: a if not isinstance(a, str) else rgba(a), 7: b if not isinstance(b, str) else rgba(b)}, data_type="RGBA", blend_type=how).outputs[2]
    def rng(s, v, a, b, c=0.0, d=1.0): return s.n("MapRange", {0: v, 1: a, 2: b, 3: c, 4: d}, clamp=True).outputs[0]
    def bump(s, h, st=.3, dist=.004, on=None): return s.n("Bump", {"Height": h, "Strength": st, "Distance": dist, **({"Normal": on} if on else {})}).outputs[0]
    def end(s, c, rough=.5, normal=None, **k):
        i = {"Base Color": c if not isinstance(c, str) else rgba(c), "Roughness": rough, **{a.replace("_", " ").title().replace("Ior", "IOR"): b for a, b in k.items()}}
        if normal: i["Normal"] = normal
        return s.done(s.n("BsdfPrincipled", i))
M_ = {}
def once(f):   # every surface is made one time per scene
    def g(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        if key not in M_: M_[key] = f(*a, **k)
        return M_[key]
    return g


@once
def plain(c, rough=.5, coat=0.0, metal=0.0, grain=.05, scale=180.0, glow=0.0):
    N = Mat("plain"); r = N.at(); return N.end(c, rough, N.bump(N.noise(r, scale), grain, .003), coat_weight=coat, metallic=metal, coat_roughness=.15, emission_color=rgba(c), emission_strength=glow)
@once
def painted(rough=.5, coat=0.0, grain=.04, scale=160.0, sheen=0.0, sss=0.0):   # takes the colours of the points
    N = Mat("painted"); r = N.at(); k = dict(subsurface_weight=sss, subsurface_radius=(1.0, .4, .25), subsurface_scale=.02) if sss else {}
    return N.end(N.at("Col"), rough, N.bump(N.noise(r, scale), grain, .003), coat_weight=coat, coat_roughness=.12, sheen_weight=sheen, **k)
@once
def gingham(a="#d3202b", b="#fbf6ec", size=.052):
    N = Mat("gingham"); u = N.uv(); x, y, _ = N.n("SeparateXYZ", {0: u}).outputs; sq = lambda v: N.rng(N.math("PINGPONG", N.math("DIVIDE", v, size), 1.0), .47, .53)
    f = N.math("MULTIPLY", N.math("ADD", sq(x), sq(y)), .5); c = N.mix(N.math("MULTIPLY", f, 1.0), b, a); weave = N.n("TexWave", {"Vector": u, "Scale": 130.0, "Distortion": .5}, bands_direction="DIAGONAL").outputs[1]
    return N.end(c, .75, N.bump(weave, .12, .002), sheen_weight=.2)
@once
def denim(c="#1f56c4"):
    N = Mat("denim"); u = N.uv(); r = N.at(); tw = N.n("TexWave", {"Vector": u, "Scale": 95.0, "Distortion": .8, "Detail": 1.0}, bands_direction="DIAGONAL").outputs[1]
    fade = N.noise(r, 7.0, 4); thr = N.noise(N.stretch(u, (700, 60, 1)), 1.0, 2); cc = N.mix(N.rng(fade, .35, .75, 0, .42), rgba(c), rgba(c, 1.9)); cc = N.mix(N.math("MULTIPLY", N.rng(thr, .45, .7), .12), cc, rgba("#a9c6ff"))
    return N.end(cc, .72, N.bump(tw, .18, .002), sheen_weight=.25)
@once
def tweed():
    N = Mat("tweed"); r = N.at(); x, y, z = N.n("SeparateXYZ", {0: r}).outputs
    zig = N.math("PINGPONG", N.math("MULTIPLY", x, 62.0), 1.0); h = N.math("PINGPONG", N.math("ADD", N.math("MULTIPLY", y, 115.0), N.math("MULTIPLY", zig, 1.3)), 1.0); fl = N.noise(r, 220.0, 2)
    c = N.mix(N.rng(h, .35, .65), "#3d3027", "#7d6a55"); c = N.mix(N.rng(fl, .62, .68), c, "#c9b48c"); line = lambda v, o: N.rng(N.math("PINGPONG", N.math("ADD", N.math("DIVIDE", v, .10), o), 1.0), .06, .03)
    c = N.mix(N.math("MULTIPLY", line(x, .5), .75), c, "#7f2f1c"); c = N.mix(N.math("MULTIPLY", line(y, .2), .75), c, "#7f2f1c")
    return N.end(c, .85, N.bump(N.math("ADD", h, fl), .30, .004), sheen_weight=.35)
@once
def straw_mat():
    N = Mat("straw"); r = N.at(); c = N.at("Col"); c = N.mix(.35, c, N.mix(N.noise(r, 90.0, 2), "#a8753c", "#fff6e6"), "MULTIPLY"); return N.end(c, .42, N.bump(N.noise(r, 260.0, 1), .2, .002), specular_ior_level=.45)
@once
def leaf_mat(tr=.35, rough=.45):   # grass and leaves let some light through
    N = Mat("leaf"); c = N.at("Col"); p = N.n("BsdfPrincipled", {"Base Color": c, "Roughness": rough, "Specular IOR Level": .35}); t = N.n("BsdfTranslucent", {"Color": N.mix(.5, c, "#c8e04a")})
    return N.done(N.n("MixShader", {0: tr, 1: p.outputs[0], 2: t.outputs[0]}))


def _bricks(N, v, a, b, gap, w, h, m, seed=0):
    br = N.n("TexBrick", {"Vector": v, "Color1": rgba(a), "Color2": rgba(b), "Mortar": rgba(gap), "Scale": 1.0, "Mortar Size": m, "Brick Width": w, "Row Height": h, "Mortar Smooth": .25, "Bias": 0.0}); return br.outputs[0], br.outputs[1]
@once
def stone(a="#cfc7b5", b="#a0978a", gap="#5d564a", w=.62, h=.30, m=.017):   # blocks with rubbed edges, stains and a little moss low down
    N = Mat("stone"); u = N.uv(); r = N.at(); sh = N.n("VectorMath", {0: N.n("TexNoise", {"Vector": u, "Scale": 5.0}).outputs[1], 1: (.5, .5, .5)}, operation="SUBTRACT").outputs[0]; wobble = N.n("VectorMath", {0: sh, 1: (.045,) * 3, 2: u}, operation="MULTIPLY_ADD").outputs[0]
    c, g = _bricks(N, wobble, a, b, gap, w, h, m); big = N.noise(r, 1.6, 5); fine = N.noise(r, 26.0, 5, .65); streak = N.noise(N.stretch(u, (5.0, .5, 1)), 1.0, 4)
    c = N.mix(N.math("MULTIPLY", N.rng(fine, .35, .8, 0, .5), N.math("SUBTRACT", 1.0, g)), c, "#ece4d2"); c = N.mix(N.rng(big, .5, .72, 0, .45), c, "#8d8468"); c = N.mix(N.rng(streak, .55, .8, 0, .40), c, "#5f594d")
    ht = N.math("ADD", N.math("MULTIPLY", g, -1.5), N.math("MULTIPLY", fine, .45)); return N.end(c, .85, N.bump(ht, .9, .03))
@once
def brick(a="#a5402a", b="#7c2c1e", gap="#c9b9a0", w=.225, h=.075, m=.006):
    N = Mat("brick"); u = N.uv(); r = N.at(); c, g = _bricks(N, u, a, b, gap, w, h, m); fine = N.noise(r, 40.0, 4); c = N.mix(N.rng(N.noise(r, 2.2, 4), .45, .75, 0, .5), c, "#5c241a"); c = N.mix(N.rng(fine, .5, .8, 0, .3), c, "#d98a62")
    return N.end(c, .85, N.bump(N.math("ADD", N.math("MULTIPLY", g, -1.0), N.math("MULTIPLY", fine, .4)), .7, .010))
@once
def plaster(c="#f4ead0"):
    N = Mat("plaster"); r = N.at(); f = N.noise(r, 9.0, 6, .65); cc = N.mix(N.rng(N.noise(r, 2.0, 5), .5, .8, 0, .5), c, "#cdb98c"); return N.end(cc, .9, N.bump(f, .35, .02))
@once
def wood(c="#3a2417", long="z", hi=2.1):   # long = the direction of the grain
    N = Mat("wood"); r = N.at(); k = dict(x=(1.6, 26, 26), y=(26, 1.6, 26), z=(26, 26, 1.6))[long]; g = N.noise(N.stretch(r, k), 1.0, 5, .6, 1.2); cc = N.mix(N.rng(g, .35, .7), rgba(c, .55), rgba(c, hi)); return N.end(cc, N.rng(g, .3, .7, .55, .75), N.bump(g, .6, .010))
@once
def iron(c="#15171b", rough=.38):
    N = Mat("iron"); r = N.at(); f = N.noise(r, 30.0, 4); return N.end(N.mix(N.rng(N.noise(r, 5.0, 4), .55, .75, 0, .4), c, "#4a3026"), N.rng(f, .3, .7, rough - .1, rough + .15), N.bump(f, .12, .004), metallic=.55, coat_weight=.25)
@once
def lit_window(strength=1.7, size=.13):   # leaded panes in a lattice with a warm room behind
    N = Mat("window"); u = N.uv(); x, y, _ = N.n("SeparateXYZ", {0: u}).outputs; ln = lambda q: N.rng(N.math("PINGPONG", N.math("DIVIDE", q, size), 1.0), .075, .045); d = N.math("MAXIMUM", ln(N.math("ADD", x, y)), ln(N.math("SUBTRACT", x, y)))
    cell = N.n("TexVoronoi", {"Vector": u, "Scale": 1 / size}).outputs[1]; warm = N.mix(N.rng(N.n("VectorMath", {0: N.n("VectorMath", {0: N.at(), 1: (0, 0, .1)}, operation="ADD").outputs[0]}, operation="LENGTH").outputs[1], .1, .85), "#ffc62e", "#f0560a"); warm = N.mix(.18, warm, cell, "SOFT_LIGHT")
    gl = N.n("BsdfPrincipled", {"Base Color": rgba("#3a1c05"), "Roughness": .12, "Emission Color": warm, "Emission Strength": strength}); le = N.n("BsdfPrincipled", {"Base Color": rgba("#1a1a1c"), "Metallic": .6, "Roughness": .5})
    return N.done(N.n("MixShader", {0: d, 1: gl.outputs[0], 2: le.outputs[0]}))
@once
def cloth_flag(c="#d8141c"):
    N = Mat("flag"); u = N.uv(); w = N.n("TexWave", {"Vector": u, "Scale": 60.0}, bands_direction="DIAGONAL").outputs[1]; p = N.n("BsdfPrincipled", {"Base Color": rgba(c), "Roughness": .6, "Normal": N.bump(w, .1, .003), "Sheen Weight": .2})
    return N.done(N.n("MixShader", {0: .3, 1: p.outputs[0], 2: N.n("BsdfTranslucent", {"Color": rgba(c)}).outputs[0]}))


# ---------------------------------------------------------------- straw
STRAW = [("#fbdf92", .30), ("#f5c456", .32), ("#e6a43c", .17), ("#fff0c4", .13), ("#b9823a", .06), ("#dcc574", .02)]
def straw_colours(n, rs): c = np.array([col(a) for a, _ in STRAW]); p = np.array([b for _, b in STRAW]); return c[rs.choice(len(c), n, p=p / p.sum())] * (rs.uniform(.82, 1.12, n))[:, None]


def _bale_shape(p, size, seed):   # pushes points of a sharp box into a tied, bulging bale
    L, D, H = size; h = np.array(size) / 2; r = .075; q = np.clip(p, -(h - r), h - r); d = p - q; ln = np.linalg.norm(d, axis=-1, keepdims=True); out = np.maximum(ln, 1e-9); lim = np.minimum(ln, r + np.maximum(np.abs(p) - h, 0).max(-1, keepdims=True)); w = q + d / out * lim
    n = K.wob(p.reshape(-1, 3), .16, seed).reshape(p.shape[:-1]); w = w + d / out * (n * .016)[..., None] * (ln > 1e-6)
    pin = sum(np.exp(-((p[..., 2] - s * H * .24) / .034) ** 2) for s in (-1, 1)); side = np.maximum(sstep(.6, 1, np.abs(p[..., 1]) / h[1]), sstep(.9, 1, np.abs(p[..., 0]) / h[0])); w = w - np.stack([w[..., 0] * 0 + np.sign(w[..., 0]) * .045 * sstep(.86, 1, np.abs(p[..., 0]) / h[0]), np.sign(w[..., 1]) * .034 * sstep(.6, 1, np.abs(p[..., 1]) / h[1]), 0 * w[..., 2]], -1) * (pin * side)[..., None]
    fl = np.abs(np.sin(p[..., 0] / L * PI * 9 + seed)) ** 24; return w * (1 - .022 * fl[..., None] * np.array([0, 1, 1]))


def bale_mesh(seed=0, size=(1.0, .48, .46), straws=7000, wild=.055, r=.0041):
    """One bale as a mesh: dark straw body, a coat of single straws, two orange strings. Share it between many objects with put()."""
    key = ("bale", seed, size, straws, wild, r)
    if key in M_: return M_[key]
    rs = np.random.RandomState(seed + 11); L, D, H = size; h = np.array(size) / 2; V, F, C = [], [], []; n0 = 0
    for ax in range(3):   # body: six nets
        a, b = [k for k in range(3) if k != ax]; na, nb = int(size[a] / .025) + 2, int(size[b] / .025) + 2
        for s in (-1, 1):
            A, B = np.meshgrid(np.linspace(-h[a], h[a], na), np.linspace(-h[b], h[b], nb), indexing="ij"); p = np.zeros((na * nb, 3)); p[:, a], p[:, b], p[:, ax] = A.ravel(), B.ravel(), s * h[ax]
            v = _bale_shape(p, size, seed); f = grid(na, nb); V.append(v * .988); F.append((f if (s > 0) == (ax != 1) else f[:, ::-1]) + n0); C.append(np.broadcast_to(np.array(col("#a57c33")), v.shape)); n0 += len(v)
    ar = np.array([D * H, D * H, L * H, L * H, L * D, L * D]); fc = rs.choice(6, straws, p=ar / ar.sum()); ax = fc // 2; sg = (fc % 2) * 2 - 1.; p = rs.uniform(-1, 1, (straws, 3)) * h; p[np.arange(straws), ax] = sg * h[ax]
    nn = np.zeros((straws, 3)); nn[np.arange(straws), ax] = sg; main = np.where((ax == 0)[:, None], np.array([[0, 1., 0]]), np.array([[1., 0, 0]])); oth = np.cross(nn, main)
    ang = np.where(rs.rand(straws) < .55, rs.normal(0, .38, straws), rs.uniform(-PI / 2, PI / 2, straws)); t = np.cos(ang)[:, None] * main + np.sin(ang)[:, None] * oth; ln = np.clip(rs.lognormal(-1.95, .45, straws), .05, .34); loose = rs.rand(straws) < wild
    s = np.linspace(-.5, .5, 4)[None, :, None]; bow = rs.normal(0, .014, straws)[:, None, None] * (1 - 4 * s ** 2); P = p[:, None] + t[:, None] * s * ln[:, None, None] + np.cross(nn, t)[:, None] * bow * ln[:, None, None] * 3
    over = np.abs(P) - h; P = np.where((over > .008) & ~loose[:, None, None], np.sign(P) * (h + .008 * rs.rand(straws)[:, None, None]), P)   # tame ends stop just over the edge
    P = _bale_shape(P, size, seed); near = np.exp(-((np.abs(p[:, 2]) - H * .24) / .035) ** 2) * (ax != 2); loose &= near < .3; lift = (rs.uniform(-.001, .010, straws) * (1 - .8 * near))[:, None] + np.where(loose, rs.uniform(.01, .085, straws), 0)[:, None] * np.clip(np.linspace(-.6, 1, 4), 0, 1)[None] ** 1.5; P = P + nn[:, None] * lift[..., None]; P[..., 2] -= (loose * rs.uniform(0, .03, straws))[:, None] * np.linspace(0, 1, 4)[None] ** 2
    shade = np.clip(.74 + lift[:, :1] * 40, .7, 1.1); v, f, c = strands(P, (r * rs.uniform(.65, 1.35, straws))[:, None], straw_colours(straws, rs) * shade); V.append(v); F.append(f + n0); C.append(c); n0 += len(v); nb0 = sum(len(q) for q in F)
    for sd in (-1, 1):   # strings all the way round, lengthwise
        a = np.linspace(0, 2 * PI, 160, endpoint=False); k = 1 / np.maximum(np.abs(np.cos(a)) / h[0], np.abs(np.sin(a)) / h[1]); q = np.stack([k * np.cos(a), k * np.sin(a), 0 * a + sd * H * .24], 1); w = _bale_shape(q, size, seed); w = w + unit(w * [1, 1, 0]) * .0125; w[:, 2] = gaussian_filter1d(w[:, 2] + .004 * np.sin(5 * a + sd), 2, mode="wrap")
        v, f, c = strands(np.concatenate([w, w[:1]])[None], np.array([[.0070]]), np.array([col("#ff5414")]), 6); V.append(v); F.append(f + n0); C.append(c); n0 += len(v)
    F_ = np.concatenate(F); M_[key] = mk("bale", np.concatenate(V), F_, [straw_mat(), painted(.6, 0, .3, 500.)], None, np.concatenate(C), idx=np.arange(len(F_)) >= nb0, obj=False); return M_[key]


def bale(loc, yaw=0.0, e=None, seed=0, kinds=5, parent=None, **k):   # loc = middle of the bottom
    size = k.get("size", (1.0, .48, .46)); o = put(bale_mesh(seed % kinds, **k), (loc[0], loc[1], loc[2] + size[2] / 2), e or (0, 0, yaw + (PI if (seed // kinds) % 2 else 0)), parent=parent); return o


def bale_wall(x0, x1, y, rows=4, flush="left", size=(1.0, .48, .46), seed=0, parent=None, skip=None, **k):
    """Stacked in bond, a little crooked. The side named in flush ends in a straight edge (with half bales in every other row), the other side ends in steps past x0 / x1.
    rows: a number, or a list with the length of each row in metres. skip(row, x) = True leaves a bale out. Returns the bales."""
    rs = np.random.RandomState(seed + 5); out = []; L, D, H = size; n = [x1 - x0] * rows if isinstance(rows, int) else rows; q, e = (1, x0) if flush == "left" else (-1, x1)
    for r, ln in enumerate(n):
        x = 0.0; i = 0
        while x < ln - .12:
            half = (i == 0 and r % 2) or ln - x < .76 * L; l = L / 2 if half else L; c = e + q * (x + l / 2); x += l + .022; i += 1
            if skip and skip(r, c): continue
            out.append(bale((c + rs.normal(0, .010), y + rs.normal(0, .040), r * (H + .004)), rs.normal(0, .035), seed=rs.randint(40), size=(l, D, H), parent=parent, **{**k, **(dict(straws=k.get("straws", 7000) * 11 // 20) if half else {})}))
    return out


def loose_straw(n, area, z=.0, seed=0, lift=.05, length=(.07, .24), r=.0028, fade=None, parent=None, eye=None):   # eye = y of the camera: straws close to it are drawn thinner. Straws that lie about. area: (x0, x1, y0, y1); fade(x, y) from 0 to 1 = how thick they lie
    rs = np.random.RandomState(seed + 77); x0, x1, y0, y1 = area; x, y = rs.uniform(x0, x1, n), rs.uniform(y0, y1, n)
    if fade: k = rs.rand(n) < fade(x, y); x, y = x[k], y[k]; n = len(x)
    a = rs.uniform(0, 2 * PI, n); ln = rs.uniform(*length, n); s = np.linspace(-.5, .5, 5)[None]; dx, dy = np.cos(a)[:, None] * s * ln[:, None], np.sin(a)[:, None] * s * ln[:, None]; b = rs.normal(0, .025, n)[:, None] * (1 - 4 * s ** 2) * ln[:, None]
    zz = rs.uniform(.004, lift, n)[:, None] + rs.normal(0, .10, n)[:, None] * s * ln[:, None] * 2; P = np.stack([x[:, None] + dx - np.sin(a)[:, None] * b, y[:, None] + dy + np.cos(a)[:, None] * b, z + np.maximum(zz, .004)], -1)
    v, f, c = strands(P, (r * rs.uniform(.7, 1.3, n) * (1 if eye is None else np.clip((y - eye) / 3.2, .4, 1)))[:, None], straw_colours(n, rs)); return mk("loose", v, f, straw_mat(), None, c, parent)


# ---------------------------------------------------------------- yard: grass, hedge, trees, fields
GRASS = ["#5f9a2c", "#79b338", "#4a8526", "#93c24a", "#b9c862", "#3c7424"]
def grass_mesh(seed=0, size=.6, n=2600, h=(.035, .085), w=.0028):
    key = ("grass", seed, size, n, h, w)
    if key in M_: return M_[key]
    rs = np.random.RandomState(seed + 3); x, y = rs.uniform(-size / 2, size / 2, (2, n)) * 1.08; k = K.wob(np.stack([x, y, 0 * x + seed], 1), .09, seed); hh = rs.uniform(*h, n) * (1 + .3 * k); a = rs.uniform(0, 2 * PI, n); b = rs.uniform(.15, .95, n) * hh; t = np.linspace(0, 1, 4)[None]
    P = np.stack([x[:, None] + np.cos(a)[:, None] * b[:, None] * t ** 1.8, y[:, None] + np.sin(a)[:, None] * b[:, None] * t ** 1.8, hh[:, None] * (t - .18 * t ** 3)], -1); c = np.array([col(q) for q in GRASS])[rs.choice(6, n, p=[.28, .27, .18, .14, .05, .08])] * rs.uniform(.85, 1.15, n)[:, None]
    C = c[:, None] * (.45 + .75 * t[..., None]); v, f, C = strands(P, (w * rs.uniform(.7, 1.4, n))[:, None] * np.array([[1, .95, .7, .08]]), C, flat=True); M_[key] = mk("grass", v, f, leaf_mat(), None, C, obj=False); return M_[key]


def daisy_mesh():
    key = ("daisy",)
    if key in M_: return M_[key]
    V, F, C = [], [], []; n0 = 0
    for i in range(12):
        a = i * PI / 6; d, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]); q = np.array([d * .003, d * .009 + s * .0032 + [0, 0, .0015], d * .015, d * .009 - s * .0032 + [0, 0, .0015]]); V.append(q + [0, 0, .07]); F.append(np.arange(4)[None] + n0); C.append(np.full((4, 3), .95)); n0 += 4
    t = np.linspace(0, PI / 2, 4); a = np.arange(9) * PI / 4; v = np.concatenate([np.stack([.0045 * math.cos(q) * np.cos(a), .0045 * math.cos(q) * np.sin(a), 0 * a + .071 + .0035 * math.sin(q)], 1) for q in t]); V.append(v); F.append(grid(4, 9) + n0); C.append(np.broadcast_to(col("#ffc21a"), v.shape)); n0 += len(v)
    v, f, c = strands(np.array([[[0, 0, 0], [.004, 0, .035], [0, 0, .07]]]), np.array([[.0009]]), np.array([col("#6fa03a")])); V.append(v); F.append(f + n0); C.append(c)
    M_[key] = mk("daisy", np.concatenate(V), np.concatenate(F), painted(.6), None, np.concatenate(C), obj=False); return M_[key]


def leafy_mesh(seed=0, leaves=5000, size=(1, 1, 1), leaf=.05, lumps=14, colours=("#3f7a24", "#5b9a30", "#2f6420", "#7fb043", "#24521b"), core=True):   # a bush or a crown: leaves on the outside of a heap of balls
    key = ("leafy", seed, leaves, size, leaf, lumps, colours, core)
    if key in M_: return M_[key]
    rs = np.random.RandomState(seed + 9); c = unit(rs.normal(size=(lumps, 3))) * rs.uniform(.25, .72, lumps)[:, None]; r = rs.uniform(.26, .46, lumps); i = rs.choice(lumps, leaves, p=r ** 2 / (r ** 2).sum()); d = unit(rs.normal(size=(leaves, 3))); p = c[i] + d * (r[i] * rs.uniform(.82, 1.08, leaves))[:, None]
    ins = (np.linalg.norm(p[:, None] - c[None], axis=-1) < r[None] * .8).any(1); p, d = p[~ins], d[~ins]; n = len(p); t = unit(np.cross(d, rs.normal(size=(n, 3)))); b = unit(np.cross(d, t) + d * rs.normal(0, .5, n)[:, None]); s = leaf * rs.uniform(.6, 1.4, n)[:, None]
    v = np.stack([p - t * s, p + b * s * .6, p + t * s, p - b * s * .6], 1) * np.array(size); cc = np.array([col(q) for q in colours])[rs.randint(len(colours), size=n)] * (rs.uniform(.8, 1.2, n) * np.clip(.55 + .5 * p[:, 2] + .4 * (np.linalg.norm(p, axis=1) - .6), .35, 1.2))[:, None]
    V = v.reshape(-1, 3); F = np.arange(n * 4).reshape(-1, 4); C = np.repeat(cc, 4, 0); a = np.linspace(0, 2 * PI, 9)
    for k in range(lumps if core else 0):   # dark hearts so that the sky does not shine through everywhere
        t_ = np.linspace(-PI / 2, PI / 2, 6); q = np.concatenate([np.stack([math.cos(u) * np.cos(a), math.cos(u) * np.sin(a), 0 * a + math.sin(u)], 1) for u in t_]) * r[k] * .80 + c[k]; F = np.concatenate([F, grid(6, 9) + len(V)]); V = np.concatenate([V, q * np.array(size)]); C = np.concatenate([C, np.broadcast_to(np.array(col("#1d3d14")), q.shape)])
    M_[key] = mk("leafy", V, F, leaf_mat(.25), None, C, obj=False); return M_[key]


def shade_tree(at=(-.2, -2.6), high=5.0, s=1.7, leaves=5200, seed=0, sun_dir=None):   # a tree outside the picture whose shadow falls on the grass at `at`
    d = np.asarray(SUN if sun_dir is None else sun_dir); p = np.array([*at, 0]) + d / d[2] * high; return put(leafy_mesh(40 + seed, leaves, (1, 1, .6), .042, 16, core=False), p, (0, 0, seed), s)


@once
def ground_mat():
    N = Mat("ground"); r = N.at(); x, y, z = N.n("SeparateXYZ", {0: r}).outputs; f = N.noise(r, 22.0, 5, .7); g = N.mix(N.rng(f, .3, .7), "#33591c", "#6fa334"); far = N.noise(N.stretch(r, (1, .25, 1)), .9, 4); g = N.mix(N.rng(far, .4, .7, 0, .5), g, "#8fbb48")
    rows = N.math("PINGPONG", N.math("ADD", N.math("DIVIDE", x, 1.1), N.math("MULTIPLY", N.noise(r, .15, 2), 1.2)), 1.0); wheat = N.mix(N.rng(rows, .3, .7), "#e2c25a", "#c79f3a"); wheat = N.mix(N.rng(f, .3, .8, 0, .4), wheat, "#f2dc8c")
    c = N.mix(N.rng(y, 26.0, 26.3), g, wheat); c = N.mix(N.rng(y, 60.0, 60.6), c, "#7fae44"); c = N.mix(N.rng(y, 96.0, 97.0), c, "#a9c26a"); return N.end(c, .9, N.bump(f, .6, .03))


def yard(near=(-2.6, 2.6, -3.6, 1.2), daisies=70, far=True, seed=0, blades=2600, clear=None, hill=24):
    """Grass with real blades inside near = (x0, x1, y0, y1), a lawn, a hedge, trees and fields on a low hill behind it. clear(x, y) = True where no grass patch goes."""
    rs = np.random.RandomState(seed); X = np.r_[np.linspace(-140, -8, 24), np.linspace(-7, 7, 40), np.linspace(8, 140, 24)]; Y = np.r_[np.linspace(-12, 12, 60), np.linspace(13, 220, 80)]; A, B = np.meshgrid(X, Y, indexing="ij"); G = hill * sstep(14, 150, B) + 1.2 * np.sin(A * .03 + 1) * sstep(20, 90, B)
    mk("ground", np.stack([A.ravel(), B.ravel(), G.ravel() - .004], 1), grid(len(X), len(Y)), ground_mat()); s = .6; hz = lambda x, y: float(np.interp(y, [14, 150], [0, 1]) ** 2 * (3 - 2 * np.interp(y, [14, 150], [0, 1])) * hill + 1.2 * math.sin(x * .03 + 1) * sstep(20, 90, y))
    for x in np.arange(near[0], near[1], s):
        for y in np.arange(near[2], near[3], s):
            if clear and clear(x + s / 2, y + s / 2): continue
            put(grass_mesh(rs.randint(4), n=blades), (x + s / 2, y + s / 2, 0), (0, 0, rs.randint(4) * PI / 2), (1, 1, rs.uniform(.85, 1.15)))
    for _ in range(daisies): x, y = rs.uniform(near[0], near[1]), rs.uniform(near[2] + .5, near[3] - .5); put(daisy_mesh(), (x, y, 0), (rs.normal(0, .25), rs.normal(0, .25), rs.rand() * 6), rs.uniform(.9, 1.5))
    if not far: return
    for i, x in enumerate(np.arange(-16, 17, 1.1)): put(leafy_mesh(i % 3, 5200, (1, .8, .85), .055), (x + rs.normal(0, .15), 13.5 + rs.normal(0, .25), .75), (0, 0, rs.rand() * 6), rs.uniform(.85, 1.15))   # the hedge
    for y0, st, sc in ((60, 2.6, 1.7), (97, 3.4, 2.2)):   # hedges between the fields
        for i, x in enumerate(np.arange(-60, 61, st)): put(leafy_mesh(i % 3, 5200, (1, .8, .85), .055), (x, y0, hz(x, y0) + .6), (0, 0, rs.rand() * 6), sc * rs.uniform(.7, 1.2))
    for x, y, sc in ((-9.5, 24, 3.6), (-14, 30, 4.2), (10.5, 26, 3.8), (15, 34, 4.4), (-24, 58, 5), (4, 98, 5), (22, 60, 5), (-36, 97, 6), (34, 98, 6)): tree((x, y, hz(x, y)), sc, rs.randint(3))


def tree(loc, s=3.5, seed=0): tube_obj("trunk", [(0, 0, 0), (.05, 0, .5), (0, 0, 1.0)], [.10, .075, .06], wood("#5a4632"), empty(loc, size=s)); return put(leafy_mesh(20 + seed, 9000, (.85, .85, .75), .04, 22), (loc[0], loc[1], loc[2] + 1.35 * s), s=s)


# ---------------------------------------------------------------- castle
def battlements(R, n, m, z, h=.62, w=.34, parent=None, share=.56, cap_=True):   # ring of teeth; h = height, w = thickness
    for i in range(n):
        a0 = 2 * PI * (i - share / 2) / n; a = np.linspace(a0, a0 + 2 * PI * share / n, 7)
        for r0, r1, z0, z1, ex in ((R - w, R, z, z + h, 0), (R - w - .05, R + .06, z + h, z + h + .11, .05)):
            if ex and not cap_: continue
            b = np.linspace(a[0] - ex / R, a[-1] + ex / R, 7); sec = [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]; v = np.concatenate([np.stack([r * np.cos(b), r * np.sin(b), 0 * b + q], 1) for r, q in sec]); f = [((k + 1) % 4 * 7 + j, (k + 1) % 4 * 7 + j + 1, k * 7 + j + 1, k * 7 + j)[::-1] for k in range(4) for j in range(6)] + [(0, 7, 14, 21), (27, 20, 13, 6)]
            uv = np.concatenate([np.stack([b * R, 0 * b + q + (r - R)], 1) for r, q in sec]); cu = (uv + [i * .37, i * .13])[np.array(f).ravel()]; cu[-8:-4] = [(r - R + i * .7, q) for r, q in sec]; cu[-4:] = [(r - R + i * .9, q) for r, q in sec[::-1]]; o = mk("tooth", v, f, m, cu, None, parent); q = o.modifiers.new("b", "BEVEL"); q.width, q.segments, q.limit_method = .028, 2, "ANGLE"; q.harden_normals = True


def slit(a, z, R, parent, w=.16, h=.75, glow=0):   # narrow arched opening with a stone frame, on a round tower at angle a (0 = towards the camera)
    g = empty((R * math.sin(a), -R * math.cos(a), z), (0, 0, a), parent); t = np.linspace(0, PI, 9); out = [(w / 2 + .0, 0)] + [(w / 2 * math.cos(q), h - w / 2 + w / 2 * math.sin(q)) for q in t] + [(-w / 2, 0)]
    p = np.array([(x, -.02, y) for x, y in out]); v = np.concatenate([p, [[0, -.02, h * .4]]]); f = [(i, (i + 1) % len(p), len(p), len(p)) for i in range(len(p))]
    K.mesh("hole", v, [tuple(dict.fromkeys(q)) for q in f], lit_window(glow, .11) if glow else plain("#0b0a0c", .4), None, g); q = np.array([(x * 1.35, -.02, (y - .02) * 1.05) for x, y in out]); tube_obj("frame", q, .045, stone("#ddd5c2", "#c4bba6", w=.3), g, 8); block((w * 2.1, .14, .07), stone("#ddd5c2", "#c4bba6", w=.9), (0, -.03, -.04), parent=g)


def flag(loc, w=1.5, h=.85, pole=2.15, t=0.0, c="#d8141c", parent=None):   # waves towards +X; t = time in seconds
    g = empty(loc, parent=parent); tube_obj("pole", [(0, 0, 0), (0, 0, pole)], .032, plain("#efe9dc", .4, .3), g, 10); K.ball(.07, plain("#e8b72c", .3, .2, .8), (0, 0, pole + .04), parent=g); x, y = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 18), indexing="ij"); k = x ** .8
    v = np.stack([.03 + x * w * .95, .16 * k * np.sin(x * 9.5 - 5 * t + y * .9) * w, pole - .04 - (1 - y) * h - .16 * x ** 1.5 + .05 * k * np.sin(x * 8 - 5 * t + 1)], -1).reshape(-1, 3); mk("flag", v, grid(40, 18), cloth_flag(c), np.stack([x.ravel() * w, y.ravel() * h], 1), None, g); return g


def tower(loc, R=1.55, H=6.6, parent=None, flag_=False, slits=((-.35, 4.3, 0), (.45, 2.6, 0)), t=0.0):
    """Old silo dressed as a castle tower: stone blocks, iron silo hoops, corbels, battlements. H = height of the walk behind the teeth."""
    g = empty(loc, parent=parent); s, pale = stone(), stone("#ddd5c2", "#c4bba6", w=.9, h=.4); turned([(R * 1.05, 0), (R * 1.05, .5), (R * 1.0, .62), (R, H - .7)], s, parent=g, n=96); turned([(R, H - .75), (R + .10, H - .70), (R + .10, H - .56), (R + .02, H - .5)], pale, parent=g, n=96)
    for i in range(26): a = 2 * PI * i / 26; o = block((.17, .30, .34), pale, ((R + .10) * math.cos(a), (R + .10) * math.sin(a), H - .33), (0, 0, a + PI / 2), g, .03)
    R2 = R + .22; turned([(R + .02, H - .16), (R2, H - .16), (R2, H + .14), (R2 - .34, H + .14)], pale, parent=g, n=96); turned([(R2 - .32, H + .1), (.001, H + .1)], s, parent=g, n=48); battlements(R2, 9, pale, H + .13, parent=g)
    for z in (.32 * H, .60 * H): turned([(R + .001, z - .05), (R + .035, z - .045), (R + .035, z + .045), (R + .001, z + .05)], iron("#6b6258", .6), parent=g, n=96)
    for a, z, gl in slits: slit(a, z, R, g, glow=gl)
    if flag_: flag((0, 0, H + .1), parent=g, t=t)
    return g


def cannon(loc=(0, 0, 0), e=(0, 0, 0), s=1.0, parent=None, up=.12):   # points towards -Y; old ship's gun on a wooden carriage; about 1.3 m long
    g = empty(loc, e, parent, s); b = empty((0, .10, .42), (PI / 2 - up, 0, 0), g); ir = iron()
    p = [(.001, -.50), (.055, -.50), (.07, -.46), (.055, -.42), (.035, -.40), (.10, -.37), (.165, -.34), (.17, -.28), (.155, -.27), (.150, -.05), (.162, -.045), (.162, .0), (.145, .01), (.128, .34), (.14, .345), (.14, .375), (.122, .38), (.105, .72), (.115, .75), (.145, .80), (.145, .85), (.12, .875), (.085, .875), (.078, .60), (.001, .60)]
    turned(p, ir, parent=b, n=40, sharp=False); tube_obj("trunnion", [(-.24, .10, .42), (.24, .10, .42)], .04, ir, g, 12); w = wood("#6d3a20", "y")
    for x in (-.17, .17): block((.07, .95, .17), w, (x, .16, .27), parent=g); block((.07, .5, .14), w, (x, .02, .38), parent=g)
    for y in (-.18, .50):
        tube_obj("axle", [(-.28, y, .14), (.28, y, .14)], .035, w, g, 10)
        for x in (-.27, .27): turned([(.001, -.04), (.135, -.04), (.14, -.03), (.14, .03), (.135, .04), (.001, .04)], w, (x, y, .14), (0, PI / 2, 0), g, 28)
    return g


def window(loc, w, h, parent, glow=1.7, cols=2, rows=2, frame="#2c1b11"):   # leaded window in a timber frame, on a wall that looks towards -Y; loc = middle
    g = empty(loc, parent=parent); m = wood(frame); mh = wood(frame, "x"); v = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]; mk("glass", v, [(0, 1, 2, 3)], lit_window(glow), [(a, c) for a, b, c in v], None, g)
    for i in range(cols + 1): block((.09 if i in (0, cols) else .06, .12, h + .1), m, (-w / 2 + i * w / cols, -.03, 0), parent=g)
    for i in range(rows + 1): block((w + .16, .13 if i in (0, rows) else .10, .09 if i in (0, rows) else .055), mh, (0, -.035, -h / 2 + i * h / rows), parent=g)
    block((w + .34, .24, .08), stone("#ddd5c2", "#c4bba6", w=1.2), (0, -.09, -h / 2 - .09), parent=g); return g


def hen(loc, yaw=0.0, s=1.0, head=0.0, nod=0.0, body="#f3ede0", tail="#d9cfbd", breast="#fffaf0"):   # round toy hen, 0.36 m tall, looks towards -Y; head = turn, nod = pecking down, in degrees
    g = empty(loc, (0, 0, math.radians(yaw)), None, s); m = painted(.6, .0, .25, 90.); dk, lt = tail, breast; c = K.Clay(body); c.add(K.ell((0, .0, .165), (.098, .130, .092))); c.add(K.ell((0, -.075, .205), (.068, .062, .085), (.3, 0, 0)), None, .05); c.add(K.ell((0, .125, .225), (.040, .075, .080), (-.75, 0, 0)), dk, .035, .04); c.tint(K.ell((0, -.10, .17), (.07, .06, .08)), lt, .06, .8)
    for k in (-1, 1): c.add(K.ell((k * .088, .025, .170), (.022, .085, .055), (.12, 0, k * -.12)), dk, .008, .012)
    c.bump(lambda P: .0022 * np.sin(P[:, 1] * 150 + 2 * np.sin(P[:, 2] * 120)) * np.sin(P[:, 2] * 130)); c.mesh(m, .005, g, "hen"); h = empty((0, -.085, .262), (math.radians(nod), 0, math.radians(head)), g); q = K.Clay(body); q.add(K.cap((0, .01, -.03), (0, -.005, .04), .050, .046), lt); q.add(K.ell((0, -.008, .055), (.047, .050, .046)), body, .02, .03)
    for y, z, r in ((-.030, .100, .014), (-.004, .110, .018), (.024, .103, .014)): q.add(K.ell((0, y, z), (.008, r, r * 1.2)), "#e01f22", .006, .004)
    for k in (-1, 1): q.add(K.ell((k * .010, -.052, .020), (.008, .010, .018)), "#e01f22", .004, .003)
    q.add(K.cap((0, -.045, .050), (0, -.082, .040), .014, .003), "#f3b13a", .003, .002); q.mesh(painted(.45), .0035, h, "henhead")
    for k in (-1, 1): K.ball((.0095, .0095, .012), plain("#060507", .12, 1.0, 0, 0.0), (k * .041, -.030, .062), parent=h, n=16); K.ball(.0032, K.glowing("#ffffff", 1.2), (k * .0475, -.037, .067), parent=h, n=10)
    for k in (-1, 1):
        tube_obj("leg", [(k * .04, .0, .10), (k * .042, .0, .008)], .0065, plain("#eda63a", .5), g, 8)
        for a in (-.5, 0, .5): tube_obj("toe", [(k * .042, 0, .008), (k * .042 + math.sin(a) * .045, -math.cos(a) * .045, .005)], [.006, .003], plain("#eda63a", .5), g, 6)
    return g


def pitchfork(loc, e=(0, 0, 0), parent=None, L=1.25):   # points of the tines at loc, handle up
    g = empty(loc, e, parent); tube_obj("handle", [(0, 0, .34), (.006, 0, .8), (0, 0, .34 + L * .85)], [.017, .018, .017], wood("#a9743f"), g, 12); m = iron("#5a5d63", .3)
    for x in (-.09, -.03, .03, .09): tube_obj("tine", bez([(x * .4, 0, .30), (x * .95, 0, .25), (x, -.012, .12), (x, .012, 0)], 14), np.linspace(.0075, .003, 14), m, g, 8)
    tube_obj("neck", [(0, 0, .28), (0, 0, .42)], [.013, .021], m, g, 12); return g


def gable(loc, w, h0, h1, parent):   # Tudor front: pale plaster, dark timbers, a point; from height h0 to h1
    g = empty(loc, parent=parent); mid = h0 + (h1 - h0) * .30; v = [(-w / 2, 0, h0), (w / 2, 0, h0), (w / 2, 0, mid), (0, 0, h1), (-w / 2, 0, mid)]; K.mesh("front", v, [(0, 1, 2, 3, 4)], plaster(), None, g); T = lambda a, b, k=.13, y=-.04: _beam(a, b, k, y, g); sl = lambda x: mid + (h1 - mid) * (1 - abs(x) / (w / 2))
    T((-w / 2, h0 + .07), (w / 2, h0 + .07), .17); T((-w / 2, mid), (w / 2, mid), .15)
    for x in np.linspace(-w / 2 + .07, w / 2 - .07, 6): T((x, h0), (x, mid), .12, -.03)
    T((0, mid), (0, h1), .13)
    for s in (-1, 1): T((s * w * .27, mid), (s * w * .27, sl(w * .27)), .11, -.03); T((s * w * .26, mid + .05), (s * .02, mid + (h1 - mid) * .52), .10, -.05); T((s * (w / 2 + .16), mid - .17), (s * -.03, h1 + .11), .20, -.16)
    for s in (-1, 1):   # roof
        q = [(s * (w / 2 + .28), -.32, mid - .28), (0, -.32, h1 + .16), (0, 3.4, h1 + .16), (s * (w / 2 + .28), 3.4, mid - .28)]; l = math.hypot(w / 2 + .28, h1 - mid + .44); mk("roof", q if s < 0 else q[::-1], [(0, 1, 2, 3)][::1], brick("#8a4a33", "#6a3426", "#3a211a", .22, .16, .008), [(0, 0), (0, l), (3.7, l), (3.7, 0)] if s < 0 else [(3.7, 0), (3.7, l), (0, l), (0, 0)], None, g, smooth=False)
    return g
def _beam(a, b, k, y, g): d = math.hypot(b[0] - a[0], b[1] - a[1]); return block((k, .10, d), wood("#2c1b11"), ((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2), (0, math.atan2(b[0] - a[0], b[1] - a[1]), 0), g, .014)


def castle(loc=(0, 0, 0), s=1.0, yaw=0.0, apart=2.85, H=(6.6, 6.2), t=0.0, gun=(.75, .0, 1.4), glow=1.7, wall=3.7, top=6.6, win=((.0, 1.55, 1.5, 1.25),)):
    """The house: brick below, Tudor gable above, a rampart with teeth and a cannon, a round tower on both sides. s = scale of the whole thing. Its front lies at y = 0."""
    g = empty(loc, (0, 0, yaw), None, s); w = 2 * apart; pale = stone("#ddd5c2", "#c4bba6", w=.9, h=.4); block((w, .5, wall), brick(), (0, .25, wall / 2), parent=g, bev=0); gable((0, .55, 0), w * .52, wall - .4, top, g)
    block((w, .34, .26), pale, (0, .10, wall + .02), parent=g, bev=.03); n = 7; gx = gun[0] if gun else 99
    for i in range(n):
        x = (i - (n - 1) / 2) * w * .60 / (n - 1) * 1.04
        if abs(x - gx) > .34: block((.36, .30, .46), pale, (x, .10, wall + .37), parent=g, bev=.03); block((.44, .40, .10), pale, (x, .10, wall + .64), parent=g, bev=.03)
    for x, z, a, b in win: window((x, -.02, z), a, b, g, glow)
    for x in np.arange(-w / 2 + 1.7, w / 2 - 1.6, .75): block((.14, .12, wall - .1), wood("#2c1b11"), (x, -.03, wall / 2), parent=g) if not any(abs(x - q[0]) < q[2] / 2 + .1 for q in win) else None
    block((w, .13, .16), wood("#2c1b11", "x"), (0, -.03, wall - .55), parent=g)
    tower((-apart, .9, 0), H=H[0], parent=g, flag_=True, t=t); tower((apart, .9, 0), H=H[1], parent=g, slits=((-.45, 3.9, 0), (.25, 2.3, 0)))
    if gun: cannon((gun[0], .15, wall + .14), (0, 0, gun[1]), gun[2], g)
    return g


# ---------------------------------------------------------------- the farmer
def _egg(u, p, off=0.0):   # surface of the body: u = angle round (0 = front), p = -pi/2 .. pi/2 from bottom to top
    cp = np.maximum(np.cos(p), 0) ** .82; r = (.325 + off) * cp * (1 - .20 * np.sin(p)); belly = .055 * np.exp(-((np.sin(p) + .22) / .55) ** 2) * np.maximum(np.cos(u), 0) ** 1.5
    return np.stack([r * 1.02 * np.sin(u), -(r * .96 + belly) * np.cos(u), .70 + (.31 + off) * np.sin(p)], -1)


class Farmer:
    """Toy farmer, 1.5 m, standing at (0, 0, 0) and looking towards -Y; his own left hand is at +X. Build once, then call pose() for every picture or frame.
    pose(at=(x, y, z), yaw, lean, twist, squash, head=(turn, nod, tilt), hand_l, hand_r = places in the world (or None = hanging), hand_l_e / hand_r_e = turn of the mitten,
         foot_l, foot_r = places in the world of the sole, foot_l_e / foot_r_e, elbow = how far the elbows stick out, face=dict(...) or the name of a feeling from FACES). All angles in degrees."""
    FACES = {"calm": {}, "caught": dict(brow=(.30, .30), worry=24, eye=1.12, mouth=(.088, .034, -.22), kind="teeth", sweat=1), "happy": dict(brow=(.35, .35), worry=12, eye=1.0, mouth=(.10, .055, .55), kind="open"), "sly": dict(brow=(-.25, .25), worry=-10, eye=.86, mouth=(.10, .0, .35), skew=.35),
             "angry": dict(brow=(-.35, -.35), worry=-24, eye=.9, mouth=(.085, .0, -.45)), "sad": dict(brow=(.1, .1), worry=26, eye=.92, mouth=(.075, .0, -.55)), "shock": dict(brow=(.55, .55), worry=10, eye=1.25, mouth=(.05, .07, 0), kind="open")}
    SKIN, HAIR = "#f2b48c", "#6b5a4b"

    def __init__(s, shirt=None, trousers="#1f56c4", h=.007):
        s.root = empty(); s.body = empty((0, 0, 0), parent=s.root); s.head = empty((0, 0, 1.0), parent=s.body); sh = s.shirt = shirt or gingham(); de = s.denim = denim(trousers); s._body(sh, de); s._head(h); s._boots(h); s._hands(h); S = s.sleeves, s.arms, s.legs = {}, {}, {}; P = np.linspace((0, 0, 0), (0, 0, .4), 22)
        s.cuffs = {}
        for k in "lr":
            s.sleeves[k] = tube_obj("sleeve", P, .08, sh, seg=28); s.arms[k] = tube_obj("arm", P, .06, s.skin, seg=24, C=s.SKIN); s.legs[k] = tube_obj("leg", P, .12, de, seg=32); s.cuffs[k] = tube_obj("cuff", P, .08, sh, seg=28)
        s.pose()

    # parts that never change shape
    def stick(s, pts, off=0.0, soft=2.0):   # lays points on the body; gives places and the way out
        d, i = s.tree.query(np.asarray(pts, float), k=4); p, n = s.dense[i].mean(1), unit(s.dn[i].mean(1))
        if soft and len(p) > 6: p, n = gaussian_filter1d(p, soft, axis=0, mode="nearest"), unit(gaussian_filter1d(n, soft, axis=0, mode="nearest"))
        return p + n * off, n
    def _ribbon(s, pts, w, thick, m, off=.0, n=60):   # a strap that follows the body
        P, N = s.stick(bez(pts, n), off); T = unit(np.gradient(P, axis=0)); S = unit(np.cross(N, T)); sec = [(-1, 0), (-1, .7), (-.86, 1), (.86, 1), (1, .7), (1, 0)]; v = np.stack([P + S * a * w / 2 + N * (b * thick) for a, b in sec], 1).reshape(-1, 3); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        return mk("strap", v, grid(n, 6)[:, ::-1], m, np.stack([np.tile([a * w / 2 for a, _ in sec], n), np.repeat(L, 6)], 1), None, s.body), P, N, S
    def _stitch(s, P, N, c="#f2b13c", step=.017, r=.0022):   # a line of sewing thread
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = np.arange(.004, L[-1] - .01, step); q = lambda t, A: np.stack([np.interp(t, L, A[:, k]) for k in range(3)], 1); X = np.stack([q(a, P) + q(a, N) * .0006, q(a + step * .32, P) + q(a, N) * .0024, q(a + step * .64, P) + q(a, N) * .0006], 1); v, f, C = strands(X, np.array([[r]]), np.broadcast_to(col(c), (len(a), 3)), 4); return mk("stitch", v, f, painted(.7), None, C, s.body)
    @staticmethod
    def _top(u): a = np.abs((u + PI) % (2 * PI) - PI); front = sstep(.86, .60, a); back = sstep(2.1, 2.75, a); return -.02 + front * .62 + back * .30   # upper edge of the dungarees as p
    def _body(s, sh, de):
        U, Q = np.linspace(-PI, PI, 97), np.linspace(-PI / 2, PI / 2, 60); u, p = np.meshgrid(U, Q, indexing="ij"); v = _egg(u, p).reshape(-1, 3); mk("shirt", v, grid(97, 60), sh, np.stack([(u * .325).ravel(), (p * .33).ravel()], 1), None, s.body)
        u, p = np.meshgrid(np.linspace(-PI, PI, 400), np.linspace(-PI / 2 + .01, PI / 2 - .01, 200), indexing="ij"); s.dense = _egg(u, p).reshape(-1, 3); a, b = _egg(u + 1e-3, p) - _egg(u - 1e-3, p), _egg(u, p + 1e-3) - _egg(u, p - 1e-3); s.dn = unit(np.cross(a, b)).reshape(-1, 3); s.tree = cKDTree(s.dense)
        nu, nv = 193, 40; U = np.linspace(-PI, PI, nu); top = s._top(U); t = np.linspace(0, 1, nv); R = [np.stack([_egg(U, -PI / 2 + .001 + (top + PI / 2) * k, .013) for k in t], 1)]; o = R[0][:, -1]; R += [(o + (_egg(U, top + .02, .010) - o))[:, None], _egg(U, top + .018, -.004)[:, None]]; v = np.concatenate(R, 1); L = np.concatenate([np.outer(top + PI / 2, t) * .33, ((top + PI / 2) * .33 + .01)[:, None], ((top + PI / 2) * .33 + .02)[:, None]], 1); mk("dungarees", v.reshape(-1, 3), grid(nu, nv + 2), de, np.stack([np.repeat(U * .33, nv + 2), L.ravel()], 1), None, s.body)
        for d in (.05, .078): e = _egg(U, top - d, .0142); n = unit(e - [0, 0, .7]); s._stitch(e, n)
        brass = plain("#e0a53a", .28, .3, .9); bp = lambda u, off=0: _egg(np.array([u]), s._top(np.array([u])) - off, .012)[0]
        for k in (-1, 1):   # straps, crossing on the back
            f0 = bp(k * .50, .10); r, P, N, S = s._ribbon([f0, bp(k * .50, -.14), (k * .165, -.13, .97), (k * .155, .02, 1.02), (k * .10, .17, .96), (-k * .02, .29, .84), bp(PI - k * -.20 if k < 0 else PI + .20, -.03), bp(PI - k * -.20 if k < 0 else PI + .20, .10)], .060, .012, de, .012)
            for z in (-1, 1): s._stitch(P + S * z * .023 + N * .0125, N)
            q, n = s.stick([f0], .026, 0); K.cyl(.026, .010, brass, q[0], Vector(n[0]).to_track_quat("Z", "Y").to_euler(), s.body, n=24)
        for k in (-1, 1):   # back pockets
            a, b = np.meshgrid(np.linspace(-1, 1, 14), np.linspace(-1, 1, 14), indexing="ij"); cu = PI + k * .52; pt = lambda a, b, o: _egg(cu + a * .235 * (1 - .10 * (b < 0) * -b), -.46 + b * .20 - .05 * (b < -.5) * (1 - np.abs(a)), o); v = pt(a, b, .019).reshape(-1, 3); mk("pocket", v, grid(14, 14), de, np.stack([a.ravel() * .08, b.ravel() * .07 + .3], 1), None, s.body); e = np.array([(-1, 1), (-1, -1), (1, -1), (1, 1), (-1, 1)], float); w = np.linspace(0, 4, 80); ed = np.stack([np.interp(w, range(5), e[:, i]) for i in (0, 1)], 1); P = pt(ed[:, 0], ed[:, 1], .018); mk_ = strands(P[None], np.array([[.0045]]), np.array([col("#17459f")]), 6); mk("hem", mk_[0], mk_[1], painted(.75), None, mk_[2], s.body); P = pt(ed[:, 0] * .88, ed[:, 1] * .86, .0195); s._stitch(P, unit(P - [0, 0, .7]), step=.015)
        c = K.Clay("#fbf6ec"); c.add(K.ring((0, 0, .985), .155, .030, flat=(1.15, 1.0))); o = c.mesh(sh, .008, s.body); me = o.data; n = len(me.vertices); q = np.zeros(n * 3, np.float32); me.vertices.foreach_get("co", q); q = q.reshape(-1, 3); vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); a = me.attributes.new("uvm", "FLOAT2", "CORNER"); a.data.foreach_set("vector", np.stack([np.arctan2(q[:, 0], -q[:, 1]) * .16, q[:, 2]], 1)[vi].astype(np.float32).ravel())

    HS = 1.14   # size of the whole head
    HR = np.array([.305, .280, .262]); HC = np.array([0, -.012, .225])   # the head: half sizes and middle, seen from the neck
    def on(s, az, el, off=0.0):   # place on the face; az to his left (+X), el up, in radians
        az, el = np.asarray(az, float), np.asarray(el, float); d = np.stack([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)], -1); sh = d.shape; q = d.reshape(-1, 3); g = lambda e: s.skull(e); t = np.full(len(q), .26)
        for _ in range(12): t = t - g(s.HC + q * t[:, None])
        p = s.HC + q * t[:, None]; n = unit(np.stack([g(p + k) - g(p - k) for k in np.eye(3) * .012], 1)); return (p + n * off).reshape(sh), n.reshape(sh)
    def _head(s, h):
        hat = empty((0, .012, .022), (math.radians(-5), 0, 0), s.head)
        s.skin = painted(.42, .10, .035, 240., 0, .0); c = K.Clay(s.SKIN); c.add(K.ell(s.HC, s.HR)); c.add(K.ell(s.HC + [0, -.045, -.105], (.215, .20, .135)), k=.06); s.skull = K.Clay().add(*c.ops[0][1:2], None, 0).add(c.ops[1][1], None, .06).field
        for k in (-1, 1): e = s.HC + [k * .300, .02, -.015]; c.add(K.ell(e, (.042, .055, .070), (0, 0, k * .5)), "#efa982", .012); c.cut(K.ell(e + [k * .030, -.030, .004], (.022, .026, .040)), "#d98666", .012)
        p, n = s.on(0, -.10, .024); c.add(K.ell(p, (.054, .050, .046)), "#ee8f70", .010, .03)
        for k in (-1, 1): p, n = s.on(k * .66, -.30, 0); c.tint(K.ell(p, (.085, .085, .062)), "#ee7f6a", .10, .75)
        c.mesh(s.skin, h * .75, s.head, "head")
        hc = K.Clay(s.HAIR); shell = K.ell(s.HC + [0, .012, .012], s.HR + [.018, .022, .012]); hc.add(K.both(shell, K.free(lambda P: np.maximum(-(P[:, 1] - .035 - .30 * np.maximum(P[:, 2] - .23, 0) * 0), .085 - P[:, 2] + 0 * P[:, 0]), [-9] * 3, [9] * 3)), k=0)
        for k in (-1, 1): hc.add(K.cap(s.HC + [k * .286, -.030, .090], s.HC + [k * .291, -.050, .000], .030, .016), k=.03)
        hc.bump(lambda P: .0055 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 34 + 9 * P[:, 2] + 1.5 * K.wob(P, .05, 3)) * np.ones(len(P))); hc.mesh(painted(.55, 0, .5, 120.), h, s.head, "hair")
        cp = K.Clay("#888888"); T = math.radians(6); cp.add(K.ell((0, .035, .425), (.300, .290, .092), (T, 0, 0))); cp.add(K.ell((0, .12, .435), (.27, .21, .110), (-.12, 0, 0)), k=.05); cp.add(K.ell((0, -.15, .430), (.225, .16, .060), (T + .12, 0, 0)), k=.04); s.capo = cp.mesh(tweed(), h, hat, "cap")
        pk = K.Clay("#888888"); pk.add(K.both(K.ell((0, -.262, .392), (.205, .150, .050), (T + .26, 0, 0)), K.ell((0, -.262, .364), (.30, .24, .046), (T + .20, 0, 0))), k=0); pk.mesh(tweed(), h * .8, hat, "peak"); K.ball((.022, .022, .012), tweed(), (0, .06, .552), parent=hat, n=20)
        bl, wh = plain("#060507", .12, 1.0, 0, 0.0), K.glowing("#ffffff", 1.25); s.eyes, s.glints = {}, {}; s.brows = {}; P = np.linspace((0, 0, 0), (.1, 0, 0), 14); bm = painted(.6, 0, .5, 140.)
        for k in "lr": s.eyes[k] = K.ball(1, bl, parent=s.head, n=36); s.glints[k] = [K.ball(1, wh, parent=s.head, n=16) for _ in range(2)]; s.brows[k] = tube_obj("brow", P, .02, bm, s.head, 14, "#4a3a2e")
        g = 40; s.mfill = mk("teeth", np.zeros((g * 9, 3)), grid(g, 9), [plain("#fffdf6", .22, .5, 0, 0.0, 180.0, .22), plain("#4a0f14", .5, .2, 0, 0.0)], None, None, s.head); s.mline = tube_obj("lips", np.linspace((0, 0, 0), (.1, 0, 0), 97), .008, plain("#3d100f", .45, .2, 0, 0.0), s.head, 10); s.gaps = [tube_obj("gap", np.linspace((0, 0, 0), (0, 0, .05), 6), .003, plain("#cbbcb0", .5, 0, 0, 0.0), s.head, 6) for _ in range(6)]; s.tongue = K.ball(1, plain("#e2586a", .35, .4, 0, 0.0), parent=s.head, n=24)
        N = Mat("sweat"); dm = N.end("#9fdcff", .05, None, coat_weight=1.0, specular_ior_level=.9); s.sweat = []
        for sz in (.030, .021, .017): c = K.Clay("#bfe6ff"); c.add(K.ell((0, 0, 0), (sz, sz * .7, sz))); c.add(K.cap((0, 0, sz * .5), (0, 0, sz * 2.2), sz * .55, sz * .08), k=sz * .5); s.sweat.append(c.mesh(dm, sz / 7, s.head, "drop"))
    def _boots(s, h):
        s.boots = {}; g, d = "#1f4a2a", "#e9dfc4"; m = painted(.30, .45, .03, 60.)
        for k in "lr":
            c = K.Clay(g); c.add(K.cap((0, .02, .10), (0, .025, .255), .098, .112), k=0); c.add(K.ell((0, -.085, .070), (.098, .150, .085)), k=.055); c.add(K.ell((0, .03, .07), (.092, .10, .09)), k=.03); c.cut(K.half((0, 0, .275), (0, 0, 1)), k=.012); c.cut(K.half((0, 0, .006), (0, 0, -1)), k=.004); c.add(K.ring((0, .025, .262), .108, .013), "#173a20", .006); sole = K.both(K.free(lambda P: np.minimum(np.sqrt((P[:, 0] / .108) ** 2 + ((P[:, 1] + .085) / .162) ** 2) - 1, np.sqrt((P[:, 0] / .102) ** 2 + ((P[:, 1] - .03) / .112) ** 2) - 1) * .1, [-.12, -.26, 0], [.12, .15, .03]), K.rbox((0, -.05, .016), (.13, .22, .016), .006)); c.add(sole, d, .004, .002); s.boots[k] = c.mesh(m, h * .9, None, "boot")
    def _hands(s, h):   # mitten: palm looks towards -Y, fingers up (+Z), thumb to -X on the right hand
        s.hands = {}
        for k, q in (("l", 1), ("r", -1)): c = K.Clay(s.SKIN); c.add(K.ell((0, 0, .075), (.074, .046, .092))); c.add(K.cap((0, .004, -.03), (0, .002, .05), .050, .052), k=.03); c.add(K.cap((-q * .045, -.008, .035), (-q * .100, -.016, .088), .028, .025), k=.022); c.tint(K.ell((0, 0, .15), (.09, .07, .05)), "#ee9f80", .08, .5); s.hands[k] = c.mesh(s.skin, h * .8, None, "hand")

    # what changes
    def pose(s, at=(0, 0, 0), yaw=0, lean=0, twist=0, squash=0.0, head=(0, 0, 0), hand_l=None, hand_r=None, hand_l_e=(0, 0, 0), hand_r_e=(0, 0, 0), foot_l=None, foot_r=None, foot_l_e=0, foot_r_e=0, elbow=.10, face="calm", hip=.0):
        R = math.radians; at = np.array(at, float); Y = Matrix.Rotation(R(yaw), 4, "Z"); s.root.matrix_world = Matrix.Translation(at) @ Y; s.body.matrix_basis = Matrix.Translation((0, 0, .46 + hip)) @ Matrix.Rotation(R(twist), 4, "Z") @ Matrix.Rotation(R(lean), 4, "X") @ Matrix.Diagonal((1 + squash * .5, 1 + squash * .5, 1 - squash, 1)) @ Matrix.Translation((0, 0, -.46)); s.head.matrix_basis = Matrix.Translation((0, 0, .985)) @ Matrix.Rotation(-R(lean), 4, "X") @ Matrix.Rotation(R(head[0]) - R(twist), 4, "Z") @ Matrix.Rotation(R(head[1]), 4, "X") @ Matrix.Rotation(R(head[2]), 4, "Y") @ Matrix.Scale(s.HS, 4)
        W = Matrix.Translation(at) @ Y; B = W @ s.body.matrix_basis; w = lambda M, p: np.array(M @ Vector(p)); fwd, side = np.array(Y.to_3x3() @ Vector((0, -1, 0))), np.array(Y.to_3x3() @ Vector((1, 0, 0)))
        for k, q in (("l", 1), ("r", -1)):
            H = dict(l=hand_l, r=hand_r)[k]; he = dict(l=hand_l_e, r=hand_r_e)[k]; S = w(B, (q * .215, .0, .875)); hang = H is None
            if hang: H = w(B, (q * .43, -.03, .50)); he = (180, 0, q * 90 + yaw) if he == (0, 0, 0) else he
            H = np.array(H, float); Rm = (Matrix.Rotation(R(he[2]), 4, "Z") @ Matrix.Rotation(R(he[1]), 4, "Y") @ Matrix.Rotation(R(he[0]), 4, "X")); s.hands[k].matrix_world = Matrix.Translation(H) @ Rm; wr = H + np.array(Rm.to_3x3() @ Vector((0, .006, -.045))); mid = (S + wr) / 2 + side * q * elbow * .8 + np.array([0, 0, -elbow]); P = bez([S, mid, wr], 40); c = 24; rr = np.linspace(.092, .078, 40)
            v, uv, _ = tube(np.stack([np.interp(np.linspace(0, c, 22), range(40), P[:, i]) for i in range(3)], 1), np.linspace(.095, .080, 22), 28); move(s.sleeves[k], v); v, uv, _ = tube(np.stack([np.interp(np.linspace(c - 4, 39, 22), range(40), P[:, i]) for i in range(3)], 1), np.linspace(.060, .050, 22), 24); move(s.arms[k], v); v, uv, _ = tube(np.stack([np.interp(np.linspace(c - 1.5, c + 1.5, 22), range(40), P[:, i]) for i in range(3)], 1), .088 + .006 * np.sin(np.linspace(0, PI, 22)), 28); f = s.cuffs[k]; v = v.reshape(-1, 29, 3); a, b = v[4:5].mean(1, keepdims=True), v[-5:-4].mean(1, keepdims=True); v[:4] = v[4:5]; v[-4:] = v[-5:-4]; v[:3] = a + (v[4:5] - a) * .75; v[-3:] = b + (v[-5:-4] - b) * .75; move(f, v)
            F = dict(l=foot_l, r=foot_r)[k]; F = w(W, (q * .15, 0, 0)) if F is None else np.array(F, float); fe = R(yaw + dict(l=foot_l_e, r=foot_r_e)[k]); lift = 0; s.boots[k].matrix_world = Matrix.Translation(F) @ Matrix.Rotation(fe, 4, "Z"); hp = w(B, (q * .145, .0, .47)); an = np.array(s.boots[k].matrix_world @ Vector((0, .024, .235))); rim = np.array(s.boots[k].matrix_world @ Vector((0, .025, .30))); kn = (hp + rim) / 2 + fwd * .03; v, uv, _ = tube(bez([hp, kn, rim, an], 22), np.interp(np.linspace(0, 1, 22), [0, .62, 1], [.140, .100, .094]), 32); move(s.legs[k], v)
        s.face(**({**s.FACES[face]} if isinstance(face, str) else face)); return s

    def face(s, brow=(0, 0), worry=0, eye=1.0, blink=0.0, mouth=(.085, .0, .25), kind="teeth", skew=0.0, sweat=0, gaze=(0, 0)):
        """brow: lift of his left and right eyebrow (-1..1), worry: degrees the inner ends go up, eye: size, blink: 0..1, mouth: half width, half height (0 = a line), bend (+ smile, - unhappy), kind: teeth or open, gaze: moves the glint."""
        gx, gz = gaze; Q = lambda n: Vector(n).to_track_quat("-Y", "Z").to_euler()
        for k, q in (("l", 1), ("r", -1)):
            p, n = s.on(q * .335 + gx * .06, .03 + gz * .05, -.004); o = s.eyes[k]; o.location, o.rotation_euler, o.scale = p, Q(n), (.041 * eye, .018, max(.062 * eye * (1 - blink), .006))
            for g, (a, e, r) in zip(s.glints[k], ((-.045, .105, .0145), (.040, -.075, .007))): x = q * .335 + gx * .06 + a * eye + gx * .05; p, n = s.on(x, .03 + e * eye * .95 * (1 - blink) + gz * .1, .0125); g.location, g.rotation_euler, g.scale = p, Q(n), (r * eye, .004, r * 1.25 * eye * (1 - blink) + 1e-4)
            t = np.linspace(-1, 1, 14); lift = brow[0 if k == "l" else 1]; az = q * (.335 + .175 * t); el = .375 + .13 * lift - math.tan(math.radians(worry)) * t * .175 - .05 * t ** 2; P, n = s.on(az, el, .008); v, _, _ = tube(P, .0215 * (1 - .22 * np.abs(t) ** 3), 14); move(s.brows[k], v)
        w, h, bend = mouth; c = -.44; line = h < .006; X = lambda x, z: s.on(x / .27 + skew * .18, c + z / .25 + bend * (x / max(w, 1e-3)) ** 2 * .16 * (w / .09) + skew * x, .006)
        a = np.linspace(0, 2 * PI, 97) + PI / 2; sup = lambda v, e: np.sign(v) * np.abs(v) ** e
        if line: x = np.linspace(-w, w, 97); P, n = X(x, 0 * x); v, _, _ = tube(P, .0125 * (1 - .3 * np.abs(np.linspace(-1, 1, 97)) ** 4), 10); move(s.mline, v)
        else: x, z = w * sup(np.cos(a), .55), h * sup(np.sin(a), .75 if kind == "open" else .62); P, n = X(x, z); v, _, _ = tube(P, .0068, 10); move(s.mline, v)
        s.mfill.hide_render = line; g = np.linspace(-1, 1, 40); q = np.linspace(-1, 1, 9); G, Z = np.meshgrid(g, q, indexing="ij"); zz = (1 - np.abs(G) ** (2 / .55)) ** (.62 / 2) if kind != "open" else (1 - np.abs(G) ** (2 / .55)) ** (.75 / 2); P, n = X(G.ravel() * w, (Z * np.nan_to_num(zz)).ravel() * h); move(s.mfill, P); s.mfill.data.polygons.foreach_set("material_index", np.full(len(s.mfill.data.polygons), int(kind == "open"), np.int32)); s.mfill.data.update()
        xs = np.linspace(-w * .68, w * .68, 5)
        for i, o in enumerate(s.gaps):
            o.hide_render = line or kind == "open"
            if i < 5: z = np.linspace(-h * .93, h * .93, 6); P, n = X(np.full(6, xs[i]), z)
            else: z = np.linspace(-w * .94, w * .94, 6); P, n = X(z, 0 * z); P = P + n * .001
            v, _, _ = tube(P, .0018, 6); move(o, v)
        s.tongue.hide_render = line or kind != "open"; p, n = X(np.array(0.), np.array(-h * .45)); s.tongue.location, s.tongue.rotation_euler, s.tongue.scale = p, Q(n), (w * .5, .006, max(h * .45, .001))
        for o, (az, el) in zip(s.sweat, ((-.78, .30), (-.90, -.02), (.84, .22))): o.hide_render = not sweat; p, n = s.on(az, el, .008); o.location, o.rotation_euler = p, Q(n)


# ---------------------------------------------------------------- light, clouds, camera, picture
def make_clouds(path=None, W=3000, H=1160, seed=4, n=14):
    """Real cumulus: balls on balls on balls, roughened with noise, filled with drops, and lit by a sun that has to shine through them. Written once as a picture with a clear background (120 x 46 degrees of sky)."""
    path = Path(path or CACHE / "clouds.png")
    if path.exists(): return path
    from PIL import Image
    rs = np.random.RandomState(seed); col_, alpha = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32); specs = []
    for i in range(n): far = rs.rand(); specs.append((far, rs.rand() * W, H * (.94 - .70 * (1 - far) ** 1.2 * rs.uniform(.75, 1.1)), int(rs.uniform(200, 330) * (1.75 - 1.25 * far))))
    for far, cx, base, half in sorted(specs, key=lambda q: -q[0]):
        nx, nz, ny = int(half * 3.0), int(half * 1.5), int(half * .9) ; q = 3; X = np.zeros((nx // q, ny // q, nz // q), np.float32) + 1e3; S = []
        for _ in range(9): u = rs.uniform(-.75, .75); r = half * rs.uniform(.20, .36) * (1 - .55 * u * u); S.append((nx / 2 + u * half, ny / 2 + rs.uniform(-.12, .12) * half, r * .75 + .10 * half, r))
        for lv in (0, 1):
            for x, y, z, r in list(S)[-9 if lv == 0 else -72:]:
                for _ in range(8 if lv == 0 else 5): d = unit(rs.normal(size=3)); d[2] = abs(d[2]) * 1.0 - .15; S.append((x + d[0] * r * .85, y + d[1] * r * .85, z + d[2] * r * .85, r * rs.uniform(.30, .55)))
        for x, y, z, r in S:
            lo = [max(0, int((c - r * 1.5) / q)) for c in (x, y, z)]; hi = [min(k, int((c + r * 1.5) / q) + 1) for c, k in zip((x, y, z), X.shape)]
            if any(a >= b for a, b in zip(lo, hi)): continue
            g = np.ogrid[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]; d = np.sqrt((g[0] * q - x) ** 2 + (g[1] * q - y) ** 2 + (g[2] * q - z) ** 2) - r; sl = tuple(slice(a, b) for a, b in zip(lo, hi)); X[sl] = np.minimum(X[sl], d)
        N = np.zeros_like(X)
        for sc, am in ((26, .11), (12, .085), (6, .062), (3, .050), (1.7, .036)):
            k = tuple(int(c / sc) + 4 for c in X.shape); b = zoom(gaussian_filter(rs.normal(size=k).astype(np.float32), .6) * 2.2, [(c + 2) / (j - 1) for c, j in zip(X.shape, k)], order=1)[:X.shape[0], :X.shape[1], :X.shape[2]]; N += b * am * half * .55
        zz = np.arange(X.shape[2]) * q; X = X + N; flat = (.10 * half + N[:, :, :1] * .4 - zz[None, None]) * 1.0; X = np.maximum(X, flat); rho = np.clip(-X / (half * .045), 0, 1) ** .9 * (16 * q / half); ex = np.arange(rho.shape[0]); rho *= sstep(0, .07, np.minimum(ex, ex[::-1]) / rho.shape[0])[:, None, None].astype(np.float32); tau = np.zeros_like(rho); cur = np.zeros(rho.shape[:2], np.float32)
        ox, oy = -SUN[0] / SUN[2], -SUN[1] / SUN[2]   # light falls down and away from the sun
        def sh(a, ax, d): i = int(math.floor(d)); f = d - i; return np.roll(a, i, ax) * (1 - f) + np.roll(a, i + 1, ax) * f
        for k in range(rho.shape[2] - 1, -1, -1): cur = sh(sh(cur, 0, ox), 1, oy); tau[:, :, k] = cur + rho[:, :, k] * .5; cur = cur + rho[:, :, k]
        lit = .62 * np.exp(-tau * 1.0) + .30 * np.exp(-tau * .22) + .14 * np.exp(-tau * .05); hz = np.linspace(0, 1, rho.shape[2])[None, None]; amb = .30 + .22 * hz; T = np.exp(-np.cumsum(rho, 1)); Tb = np.concatenate([np.ones_like(T[:, :1]), T[:, :-1]], 1); w = Tb - T; a = w.sum(1); L = (w * lit).sum(1); A = (w * amb).sum(1); k = 1 / np.maximum(a, 1e-4); L, A = L * k, A * k
        rgb = L[..., None] * np.array([1.0, .965, .90]) * 1.02 + A[..., None] * np.array([.70, .82, 1.0]); rgb = rgb * (1 - .35 * far) + np.array([.80, .89, .98]) * .35 * far
        up = lambda m: np.asarray(Image.fromarray(np.asarray(m, np.float32).T[::-1]).resize((nx, nz), Image.BICUBIC)); a = np.clip(up(a), 0, 1); x0, y0 = int(cx - nx / 2), int(base - nz)
        for i, dx in enumerate((-W, 0, W)):
            xs, xe, ys, ye = max(0, x0 + dx), min(W, x0 + dx + nx), max(0, y0), min(H, y0 + nz)
            if xs >= xe or ys >= ye: continue
            sl = (slice(ys, ye), slice(xs, xe)); su = (slice(ys - y0, ye - y0), slice(xs - x0 - dx, xe - x0 - dx)); aa = a[su]
            for c in range(3): col_[sl + (c,)] = col_[sl + (c,)] * (1 - aa) + up(rgb[..., c])[su] * aa
            alpha[sl] = alpha[sl] * (1 - aa) + aa
    c = col_ / np.maximum(alpha, 1e-3)[..., None]; c = np.clip(c, 0, 1.0); c = np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); path.parent.mkdir(parents=True, exist_ok=True); Image.fromarray((np.dstack([c, np.clip(alpha, 0, 1)]) * 255).astype("uint8")).save(path); return path


def sun_sky(sun=4.6, fill=1.0, clouds=True, turn=0.0, lift=0.0, sun_dir=None, zenith="#2f7fd6", horizon="#cfe6f7", white=1.05):
    """Sun lamp + blue sky. turn / lift: move the clouds sideways / up in degrees. The sky you see and the sky that lights are kept apart, so light stays calm and fast."""
    l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = sun, (1.0, .945, .86), math.radians(.7); o = link(bpy.data.objects.new("sun", l)); look(o, -Vector(SUN if sun_dir is None else sun_dir)); w = bpy.context.scene.world; t = w.node_tree; t.nodes.clear(); N = Mat.__new__(Mat); N.t = t; N.m = w; N.out = t.nodes.new("ShaderNodeOutputWorld")
    d = N.n("TexCoord").outputs["Generated"]; x, y, z = N.n("SeparateXYZ", {0: d}).outputs; el = N.math("ARCSINE", z); g = N.math("POWER", N.rng(z, 0.0, .85), .55); sky = N.mix(g, horizon, zenith); low = N.mix(N.rng(z, -.02, .0), "#6f8f4a", sky); seen = low
    if clouds:
        im = bpy.data.images.load(str(make_clouds()), check_existing=True); az = N.math("ARCTAN2", x, y); u = N.math("ADD", N.math("DIVIDE", az, math.radians(120)), .5 + turn / 120); v = N.math("SUBTRACT", N.math("DIVIDE", el, math.radians(46.67)), lift / 46.67); tx = N.n("TexImage", {"Vector": N.n("CombineXYZ", {0: u, 1: v}).outputs[0]}, image=im, extension="REPEAT", interpolation="Cubic"); a = N.math("MULTIPLY", tx.outputs[1], N.math("LESS_THAN", N.math("ABSOLUTE", N.math("SUBTRACT", v, .5)), .5)); seen = N.mix(a, low, N.mix(1.0, tx.outputs[0], (white,) * 3 + (1,), "MULTIPLY"))
    b1 = N.n("Background", {"Color": low, "Strength": .95 * fill}); b2 = N.n("Background", {"Color": seen, "Strength": 1.0}); lp = N.n("LightPath").outputs[0]; t.links.new(N.n("MixShader", {0: lp, 1: b1.outputs[0], 2: b2.outputs[0]}).outputs[0], N.out.inputs[0]); return o


def scene(): M_.clear(); return K.reset()
def camera(loc, at, lens=35, focus=None, fstop=None, shift=(0, 0)): c = K.camera(loc, at, lens, 0, focus, fstop); c.data.shift_x, c.data.shift_y = shift; return c


def render(out, w=1080, h=1920, samples=64, exposure=0.0, threads=2, view="Khronos PBR Neutral", noise=.02, bloom=.22, sat=1.05, fast=False):
    """fast = one bounce of light plus a cheap guess of the rest: about a third quicker, for the film."""
    s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; r.threads_mode, r.threads = "FIXED", threads; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; c = s.cycles; c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, noise
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 3, 2, 2, 2, 4, 3, False, False; c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST" if w < 1000 else "ACCURATE"; c.denoising_quality = "BALANCED" if w < 1000 else "HIGH"
    c.use_fast_gi, c.fast_gi_method, c.ao_bounces_render = fast, 'REPLACE', 1; s.world.light_settings.distance = 3.0
    s.view_settings.view_transform = view; s.view_settings.exposure = exposure; r.use_persistent_data = True; r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"; r.filepath = str(out); t = time.time(); bpy.ops.render.render(write_still=True); t = time.time() - t; grade(out, bloom, sat); print(f"RENDER {Path(out).name} {w}x{h} {samples}spp {t:.1f}s", flush=True); return t


def grade(p, bloom=.22, sat=1.05, vig=.08, sharp=.35):   # a little glow, colour and crispness
    from PIL import Image, ImageEnhance, ImageFilter
    a = np.asarray(Image.open(p).convert("RGB"), np.float32) / 255; H, W = a.shape[:2]; b = np.clip((a - .80) / .20, 0, 1) ** 2; g = sum(np.stack([gaussian_filter(b[..., c], q * H) for c in range(3)], -1) for q in (.005, .02)) * bloom; a = 1 - (1 - a) * (1 - np.clip(g * .5, 0, 1)); y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; a = a * (1 - vig * np.clip((x * x + y * y) / 2, 0, 1) ** 1.3)[..., None]
    im = ImageEnhance.Color(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"))).enhance(sat); im.filter(ImageFilter.UnsharpMask(H / 1200, int(sharp * 100), 2)).save(p)


def caption(src, out, words, y=.71, size=112, stroke=12, cx=.5, quality=90):
    """Words in heavy white capitals with soft corners and a thick black edge, centred at y (share of the height). The corners of Inter Black are rounded by blurring the drawn letters and cutting them sharp again."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(src).convert("RGB"); W, H = im.size; k = W / 1080; ss = 4; f = ImageFont.truetype(str(K.FONTS / "Inter-Black.otf"), int(size * k * ss)); d = ImageDraw.Draw(Image.new("L", (8, 8))); x0, y0, x1, y1 = d.textbbox((0, 0), words, font=f); m = int(60 * k * ss); q = Image.new("L", (x1 - x0 + 2 * m, y1 - y0 + 2 * m)); ImageDraw.Draw(q).text((m - x0, m - y0), words, font=f, fill=255); a = np.asarray(q, np.float32) / 255
    cut = lambda b, t, s: np.clip((b - t) * s + .5, 0, 1); body = cut(gaussian_filter(a, size * k * ss * .032), .47, 9); from scipy.ndimage import distance_transform_edt as edt; dist = edt(body < .5); edge = np.clip(stroke * k * ss - dist + .5, 0, 1); shade = gaussian_filter(np.roll(edge, int(9 * k * ss), 0), 7 * k * ss) * .45
    sm = lambda b: np.asarray(Image.fromarray((b * 255).astype("uint8")).resize((q.width // ss, q.height // ss), Image.LANCZOS), np.float32)[..., None] / 255; body, edge, shade = sm(body), sm(edge), sm(shade); h, w = body.shape[:2]; X, Y = int(W * cx - w / 2), int(H * y - h / 2); A = np.asarray(im, np.float32).copy(); s = A[Y:Y + h, X:X + w]; s = s * (1 - shade); s = s * (1 - edge) + np.array([12, 10, 14]) * edge; s = s * (1 - body) + 255 * body; A[Y:Y + h, X:X + w] = s; Image.fromarray(np.clip(A, 0, 255).astype("uint8")).save(out, quality=quality, subsampling=0); return X, Y, X + w, Y + h
