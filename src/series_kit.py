"""Shared kit for the 3D story series: clay (shapes that melt together, with their own colours), cloth, skin, eyes, things, rooms, light,
camera, render and caption. Runs in Blender 4.0+ or `pip install bpy` (that one has the denoiser). Units: metres. Figures look towards -Y,
+X is the right side of the picture. Everything is rebuilt from numbers, so a pose or a feeling is only a few numbers that can be blended over time."""
import math, os, time
from pathlib import Path
import bpy, numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "assets/fonts"
PI = math.pi
V = lambda *a: np.array(a[0] if len(a) == 1 else a, float)
unit = lambda v: V(v) / (np.linalg.norm(v) + 1e-12)
lerp = lambda a, b, t: a + (b - a) * t


def col(c):
    if not isinstance(c, str): return tuple(c)[:3]
    c = c.lstrip("#"); c = c if len(c) == 6 else "".join(k * 2 for k in c); f = lambda x: x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(f(int(c[i:i + 2], 16) / 255) for i in (0, 2, 4))


def rot(e): return np.array(Euler(e).to_matrix()) if len(e) == 3 and not hasattr(e[0], "__len__") else np.array(e)
def frame(x=None, y=None, z=None):   # rotation whose columns are the given directions, the missing one is worked out
    if z is None: z = np.cross(x, y)
    if y is None: y = np.cross(z, x)
    if x is None: x = np.cross(y, z)
    return np.stack([unit(x), unit(y), unit(z)], 1)


# ---------------------------------------------------------------- clay
class Prim:
    def __init__(s, f, lo, hi): s.f, s.lo, s.hi = f, V(lo), V(hi)


def ell(c, r, e=(0, 0, 0)):
    c, r = V(c), V(r) if hasattr(r, "__len__") else V(r, r, r); R = rot(e); m = r.max() * 1.02
    def f(P):
        q = (P - c) @ R; q2 = q * q; a = np.sqrt(q2 @ (1 / r ** 2)); b = np.sqrt(q2 @ (1 / r ** 4)); return a * (a - 1) / (b + 1e-9)
    return Prim(f, c - m, c + m)


def cap(a, b, ra, rb=None):
    a, b = V(a), V(b); rb = ra if rb is None else rb; d = b - a; dd = d @ d + 1e-12; m = max(ra, rb)
    def f(P):
        q = P - a; t = np.clip(q @ d / dd, 0, 1); q -= t[:, None] * d; return np.sqrt(np.einsum("ij,ij->i", q, q)) - (ra + (rb - ra) * t)
    return Prim(f, np.minimum(a, b) - m, np.maximum(a, b) + m)


def rbox(c, half, r=.01, e=(0, 0, 0), taper=0.0):   # rounded box; taper: how much wider (+) the bottom is than the top, as a share
    c, half = V(c), V(half); R = rot(e); m = np.linalg.norm(half) * (1 + abs(taper))
    def f(P):
        q = (P - c) @ R
        if taper: k = 1 - taper * np.clip(q[:, 2] / half[2], -1, 1); q = q / np.stack([k, k * .5 + .5, np.ones_like(k)], 1)
        a = np.abs(q) - (half - r); return np.sqrt((np.maximum(a, 0) ** 2).sum(1)) + np.minimum(a.max(1), 0) - r
    return Prim(f, c - m, c + m)


def path(pts, rr, k=0.0):
    ps = [cap(pts[i], pts[i + 1], rr[i] if hasattr(rr, "__len__") else rr, rr[i + 1] if hasattr(rr, "__len__") else rr) for i in range(len(pts) - 1)]
    def f(P):
        d = ps[0].f(P)
        for p in ps[1:]: d = smin(d, p.f(P), k)[0] if k else np.minimum(d, p.f(P))
        return d
    return Prim(f, np.min([p.lo for p in ps], 0), np.max([p.hi for p in ps], 0))


def ring(c, R_, r, e=(0, 0, 0), flat=(1, 1)):   # torus around local z, flat = squeeze in x and y
    c = V(c); R = rot(e); m = R_ * max(flat) + r
    def f(P):
        q = (P - c) @ R; x, y = q[:, 0] / flat[0], q[:, 1] / flat[1]; return np.sqrt((np.sqrt(x * x + y * y) - R_) ** 2 + q[:, 2] ** 2) - r
    return Prim(f, c - m, c + m)


def half(p, n):   # everything on the side n points to
    p, n = V(p), unit(n); return Prim(lambda P: -((P - p) @ n), [-9] * 3, [9] * 3)
def both(*ps): return Prim(lambda P: np.max([p.f(P) for p in ps], 0), np.max([p.lo for p in ps], 0), np.min([p.hi for p in ps], 0))
def grow(p, r): return Prim(lambda P: p.f(P) - r, p.lo - r, p.hi + r)
def free(f, lo, hi): return Prim(f, lo, hi)


def poly(pts, y=0.0):   # everything in front of y that lies inside a drawn outline (x, z)
    A = V(pts); B = np.roll(A, -1, 0)
    def f(P):
        q = P[:, [0, 2]]; d = np.full(len(P), 9.0); s = np.ones(len(P))
        for a, b in zip(A, B):
            e = b - a; w = q - a; t = np.clip(w @ e / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(w - t[:, None] * e, axis=1)); c = np.stack([q[:, 1] >= a[1], q[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]]); s = np.where(c.all(0) | (~c).all(0), -s, s)
        return np.maximum(s * d, P[:, 1] - y)
    return Prim(f, (A[:, 0].min(), -9, A[:, 1].min()), (A[:, 0].max(), y, A[:, 1].max()))
def patch(base, pts, thick=.007, soft=.0): return both(free(lambda P: base.field(P) - thick, [-9] * 3, [9] * 3), grow(poly(pts), soft))   # a flat piece of cloth lying on a shape
def lay(C, base, prim, size=.6): o = prim.f; return C.add(Prim(o, np.maximum(prim.lo, -size), np.minimum(prim.hi, size)))


def smin(a, b, k):
    if k <= 0: h = (b < a).astype(float); return np.minimum(a, b), h
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return a + (b - a) * h - k * h * (1 - h), h


def wob(P, s, seed=0):   # cheap smooth noise from -1 to 1, s = size of the lumps
    r = np.random.RandomState(seed); o = 0
    for i in range(5):
        w = r.normal(size=3); w *= (1 + .5 * i) * 2.2 / np.linalg.norm(w); u = r.normal(size=3) * 1.5
        o = o + np.sin(P @ w / s + r.rand() * 6 + 1.3 * np.sin(P @ u / s + r.rand() * 6)) / (1 + .4 * i)
    return o / 3


class Clay:
    """add() melts a shape on, cut() takes one away, tint() only colours, bump() pushes the surface. k = how softly it melts."""
    def __init__(s, color="#cccccc"): s.ops = []; s.base = color; s.near = 0
    def add(s, p, c=None, k=.01, kc=None): s.ops.append(("u", p, col(c or s.base), k, kc)); return s
    def cut(s, p, c=None, k=.004): s.ops.append(("s", p, c and col(c), k, None)); return s
    def tint(s, p, c, soft=.004, a=1.0): s.ops.append(("t", p, col(c), soft, a)); return s
    def bump(s, f): s.ops.append(("d", f, None, 0, None)); return s
    def field(s, P, color=False):
        d = np.full(len(P), 9.0); C = np.zeros((len(P), 3)) + col(s.base) if color else None
        near = s.near; a_, b_ = (P.min(0) - near, P.max(0) + near) if near and len(P) else (None, None)
        for m, p, c, k, x in s.ops:
            if near and m != "d" and ((p.lo > b_ + k).any() or (p.hi < a_ - k).any()): continue   # too far away to matter here
            if m == "u":
                q = p.f(P)
                if color: h = np.clip(.5 + .5 * (d - q) / max(x or k * .35, 1e-5), 0, 1)[:, None]; C = C + (V(c) - C) * h
                d = smin(d, q, k)[0]
            elif m == "s":
                q = -p.f(P)
                if color and c: h = np.clip(.5 + .5 * (q - d) / max(k * .5, 1e-5), 0, 1)[:, None]; C = C + (V(c) - C) * h
                d = -smin(-d, -q, k)[0]
            elif m == "d": d = d - p(P)
            elif color: h = (np.clip(.5 - p.f(P) / k, 0, 1) * x)[:, None]; C = C + (V(c) - C) * h
        return (d, C) if color else d
    def front(s, x, z, y0=-1.0):   # y of the surface seen from the front
        x, z = np.atleast_1d(V(x) if hasattr(x, "__len__") else V([x])), np.atleast_1d(V(z) if hasattr(z, "__len__") else V([z])); y = np.full(len(x), y0)
        for _ in range(70): y = y + np.clip(s.field(np.stack([x, y, z], 1)), -.05, .2) * .8
        return y if len(y) > 1 else float(y[0])
    def mesh(s, m, h=.004, parent=None, name="clay"):
        s.near = max(12 * h, .02); us = [o[1] for o in s.ops if o[0] == "u"]; lo = np.min([p.lo for p in us], 0) - 4 * h; hi = np.max([p.hi for p in us], 0) + 4 * h
        n = (np.ceil((hi - lo) / h / 4).astype(int) + 1); B = 4
        g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3)
        Dc = chunk(s.field, lo + (g * B + (B - 1) / 2) * h).astype(np.float32).reshape(n)
        D = Dc.repeat(B, 0).repeat(B, 1).repeat(B, 2); near = np.argwhere(np.abs(Dc) < 8 * h)
        off = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing="ij"), -1).reshape(-1, 3)
        I = (near[:, None] * B + off[None]).reshape(-1, 3); D[I[:, 0], I[:, 1], I[:, 2]] = chunk(s.field, lo + I * h)
        v, f = nets(D); v = v * h + lo
        for _ in range(2):
            d = chunk(s.field, v); G = np.stack([(chunk(s.field, v + e) - chunk(s.field, v - e)) / (h) for e in np.eye(3) * h * .5], 1)
            v = v - np.clip(d / np.maximum((G ** 2).sum(1), .25), -h * .7, h * .7)[:, None] * G
        C = np.concatenate([s.field(q, True)[1] for q in np.array_split(v, max(1, len(v) // 30000))]); s.near = 0
        return mesh(name, v, f, m, C, parent)


def chunk(f, P, n=30000): return np.concatenate([f(P[i:i + n]) for i in range(0, len(P), n)])


def nets(D):   # surface nets: one point per cell that the surface passes through
    S = D < 0; c = np.zeros(tuple(k - 1 for k in D.shape), np.int8); sl = (slice(None, -1), slice(1, None))
    cor = [(a, b, e) for a in (0, 1) for b in (0, 1) for e in (0, 1)]
    for a, b, e in cor: c += S[sl[a], sl[b], sl[e]]
    I = np.argwhere((c > 0) & (c < 8)); idx = np.full(c.shape, -1, np.int64); idx[tuple(I.T)] = np.arange(len(I)); acc = np.zeros((len(I), 3)); cnt = np.zeros(len(I))
    for ax in range(3):
        e = np.eye(3, dtype=int)[ax]
        for a in cor:
            if a[ax]: continue
            p = I + a; q = p + e; va, vb = D[tuple(p.T)], D[tuple(q.T)]; x = (va < 0) != (vb < 0); t = va[x] / (va[x] - vb[x])
            acc[x] += p[x] + t[:, None] * e; cnt[x] += 1
    F = []
    for ax, b, e in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        lo = [slice(1, -1)] * 3; hi = list(lo); lo[ax], hi[ax] = slice(0, -1), slice(1, None)
        A, Bb = S[tuple(lo)], S[tuple(hi)]; J = np.argwhere(A != Bb); o = np.ones(3, int); o[ax] = 0; J = J + o
        ub, ue = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[e]; q = np.stack([idx[tuple((J - k).T)] for k in (ub + ue, ue, 0 * ub, ub)], 1)
        fl = ~S[tuple(J.T)]; q[fl] = q[fl][:, ::-1]; F.append(q)
    return acc / cnt[:, None], np.concatenate(F)


# ---------------------------------------------------------------- objects
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; MATS.clear(); return s
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def empty(loc=(0, 0, 0), e=(0, 0, 0), parent=None, size=1.0):
    o = link(bpy.data.objects.new("e", None), parent); o.location, o.rotation_euler, o.scale = loc, e, (size,) * 3; return o


def mesh(name, v, f, m, C=None, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32)
    if isinstance(f, np.ndarray):
        n, k = f.shape; me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(n * k); me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
        me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32)); me.update(calc_edges=True)
    else: me.from_pydata(v.tolist(), [], f)
    if C is not None:
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
    a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", v.ravel())   # where the texture sits, so it does not swim when the figure moves
    me.materials.append(m); me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons)); me.validate(); return link(bpy.data.objects.new(name, me), parent)


def tubes(paths, m, seg=10, parent=None, name="tubes"):
    """Many round strands in one mesh. paths: (points, radii, colours at the points)."""
    VV, FF, CC = [], [], []; n0 = 0
    for pts, rr, cc in paths:
        P = np.asarray(pts, float); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
        u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (0, 1, 0)); a = np.arange(seg) * 2 * PI / seg; rr = np.broadcast_to(rr, n)
        cc = col(cc) if isinstance(cc, str) else cc; cc = np.array([col(c) for c in cc]) if isinstance(cc, (list, tuple)) and isinstance(cc[0], str) else np.asarray(cc, float); cc = np.broadcast_to(cc, (n, 3)) if cc.ndim == 1 else cc
        if len(cc) != n: cc = np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(cc)), cc[:, i]) for i in range(3)], 1)
        for i in range(n):
            u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u); VV.append(P[i] + rr[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)); CC.append(np.repeat(cc[i:i + 1], seg, 0))
        j = np.arange(seg); k = (j + 1) % seg
        for i in range(n - 1): o = n0 + i * seg; FF.append(np.stack([o + j, o + k, o + seg + k, o + seg + j], 1))
        for o, fl in ((n0, 1), (n0 + (n - 1) * seg, 0)):
            e = P[0] if fl else P[-1]; VV.append(e[None]); CC.append(cc[:1] if fl else cc[-1:])
        c0, c1 = n0 + n * seg, n0 + n * seg + 1
        FF.append(np.stack([n0 + k, n0 + j, j * 0 + c0, j * 0 + c0], 1)); o = c0 - seg; FF.append(np.stack([o + j, o + k, j * 0 + c1, j * 0 + c1], 1)); n0 += n * seg + 2
    f = [tuple(dict.fromkeys(q)) for q in np.concatenate(FF).tolist()]
    return mesh(name, np.concatenate(VV), f, m, np.concatenate(CC), parent)


def bez(p, n=12):   # smooth line through points
    p = np.asarray(p, float); t = np.linspace(0, len(p) - 1, n); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for x in t:
        i = min(int(x), len(p) - 2); u = x - i; a, b, c, d = q[i:i + 4]; out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def box(size, m, loc=(0, 0, 0), e=(0, 0, 0), parent=None, bev=.01):
    x, y, z = (k / 2 for k in size); v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    o = mesh("box", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, None, parent, smooth=bev > 0); o.location, o.rotation_euler = loc, e
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width, b.segments = min(bev, min(size) * .49), 3; b.harden_normals = True
    return o


def lathe(prof, m, loc=(0, 0, 0), e=(0, 0, 0), parent=None, n=48, smooth=True):   # turned shape from (radius, height) points
    a = np.arange(n) * 2 * PI / n; v = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), a * 0 + z], 1) for r, z in prof]); j = np.arange(n); k = (j + 1) % n
    f = np.concatenate([np.stack([i * n + j, i * n + k, i * n + n + k, i * n + n + j], 1) for i in range(len(prof) - 1)])
    o = mesh("lathe", v, f, m, None, parent, smooth); o.location, o.rotation_euler = loc, e
    if smooth: b = o.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method, b.angle_limit = .0025, 2, "ANGLE", .6; b.harden_normals = True
    return o
def cyl(r, h, m, loc=(0, 0, 0), e=(0, 0, 0), parent=None, r2=None, n=48): r2 = r if r2 is None else r2; return lathe([(1e-4, 0), (r, 0), (r2, h), (1e-4, h)], m, loc, e, parent, n)
def ball(r, m, loc=(0, 0, 0), e=(0, 0, 0), parent=None, n=48):
    r = (r,) * 3 if not hasattr(r, "__len__") else r; o = lathe([(max(math.cos(t), 1e-4), math.sin(t)) for t in np.linspace(-PI / 2, PI / 2, n // 2)], m, loc, e, parent, n); o.modifiers.clear(); o.scale = r; return o


def text(s, size, m, loc=(0, 0, 0), e=(PI / 2, 0, 0), parent=None, font="Inter-Black.otf", ext=0.0, align="CENTER", line=1.0, shear=0.0):
    cu = bpy.data.curves.new("t", "FONT"); cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.space_line, cu.shear = s, size, align, "CENTER", ext, line, shear
    k = FONTS / font; cu.font = bpy.data.fonts.load(str(k), check_existing=True); cu.materials.append(m); o = link(bpy.data.objects.new("t", cu), parent); o.location, o.rotation_euler = loc, e; return o


def sign(lines, w, h, back="#f3c21a", ink="#17130e", loc=(0, 0, 0), e=(0, 0, 0), parent=None, rim=None, size=None, font="Inter-Black.otf", glow=0, thick=.02, line=.95):
    r = empty(loc, e, parent); box((w, thick, h), mat(back, .45, coat=.3), parent=r, bev=.006)
    if rim: box((w + .05, thick * .7, h + .05), mat(rim, .4), (0, thick * .35, 0), parent=r, bev=.01)
    text(lines, size or h / (lines.count("\n") + 1.7), glowing(ink, glow) if glow else mat(ink, .6), (0, -thick / 2 - .002, 0), parent=r, font=font, line=line); return r


# ---------------------------------------------------------------- materials
MATS = {}
class Nodes:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def n(s, kind, inp=None, **kw):
        x = s.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in (inp or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x.inputs[k])
            else: x.inputs[k].default_value = v
        return x
    def math(s, op, a, b=0.0, c=None): return s.n("Math", {0: a, 1: b, **({2: c} if c is not None else {})}, operation=op).outputs[0]
    def done(s, sh): s.t.links.new(sh.outputs[0], s.out.inputs[0]); return s.m


def mat(c=None, rough=.5, metal=0.0, coat=0.0, sss=0.0, feel=None, amount=1.0, alpha=1.0, trans=0.0, emit=0.0, radius=.012, spec=.5, ior=1.45, scale=1.0):
    """c=None takes the colours of the clay. feel: skin, cloth, knit, hair, paper, shell, wood, brushed."""
    key = (str(c), rough, metal, coat, sss, feel, amount, alpha, trans, emit, radius, spec, ior, scale)
    if key in MATS: return MATS[key]
    N = Nodes("m"); tc = N.n("Attribute", attribute_name="rest").outputs["Vector"]; base = N.n("Attribute", attribute_name="Col").outputs["Color"] if c is None else (*col(c), 1); inp = {}
    if feel:
        noise = lambda sc, xyz=(1, 1, 1), det=2, dis=0.0: N.n("TexNoise", {"Vector": N.n("Mapping", {"Vector": tc, "Scale": xyz}).outputs[0], "Scale": sc * scale, "Detail": det, "Distortion": dis}).outputs[0]
        if feel == "skin": h, st = N.math("ADD", noise(420), N.math("MULTIPLY", noise(60), .8)), .06
        elif feel == "cloth":
            w = lambda d: N.n("TexWave", {"Vector": tc, "Scale": 95 * scale, "Distortion": .6, "Detail": 1.0, "Detail Scale": 3.0}, bands_direction=d).outputs[1]
            h, st = N.math("ADD", N.math("ADD", w("DIAGONAL"), w("Z")), N.math("MULTIPLY", noise(500), .8)), .16
        elif feel == "knit": h, st = N.math("ADD", N.n("TexWave", {"Vector": tc, "Scale": 38 * scale, "Distortion": 1.2, "Detail": 1.0}, bands_direction="X").outputs[1], N.math("MULTIPLY", noise(300), .7)), .5
        elif feel == "hair": h, st = noise(1, (150, 150, 6), 3), .55
        elif feel == "paper": h, st = noise(90, det=4), .08
        elif feel == "shell": h, st = N.math("ADD", noise(70, det=3), N.math("MULTIPLY", noise(330), .5)), .22
        elif feel == "brushed": h, st = noise(1, (4, 4, 500)), .05
        elif feel == "wood":
            g = noise(1, (2.5, 34, 34), 4, 1.5); h, st = g, .12
            dark = N.n("Mix", {0: g, 6: base, 7: tuple(k * .42 for k in base[:3]) + (1,)}, data_type="RGBA"); base = dark.outputs[2]
        inp["Normal"] = N.n("Bump", {"Height": h, "Strength": st * amount, "Distance": .004}).outputs[0]
        if feel in ("cloth", "knit"): inp["Sheen Weight"], inp["Sheen Roughness"] = .25, .45
        if feel in ("skin", "shell"): rough = N.math("MULTIPLY_ADD", noise(35), .22, rough - .11)
    inp.update({"Base Color": base, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .12, "Specular IOR Level": spec, "IOR": ior, "Alpha": alpha, "Transmission Weight": trans})
    if sss: inp.update({"Subsurface Weight": sss, "Subsurface Radius": (1.0, .38, .2), "Subsurface Scale": radius})
    if emit: inp.update({"Emission Color": base, "Emission Strength": emit})
    MATS[key] = N.done(N.n("BsdfPrincipled", inp)); return MATS[key]
def mist(c="#fff1dc", a=.2):   # soft edges, for steam
    N = Nodes("mist"); f = N.math("POWER", N.math("SUBTRACT", 1.0, N.n("LayerWeight", {"Blend": .5}).outputs["Facing"]), 3.5); return N.done(N.n("MixShader", {0: N.math("MULTIPLY", f, a), 1: N.n("BsdfTransparent").outputs[0], 2: N.n("Emission", {"Color": (*col(c), 1), "Strength": .9}).outputs[0]}))
def glowing(c, s=1.0): N = Nodes("glow"); return N.done(N.n("Emission", {"Color": (*col(c), 1), "Strength": s}))
def skin(): return mat(None, .46, sss=.28, feel="skin", coat=.08)


def tiles(a, b, size=.3, gap="#222222", rough=.25, checker=True, width=.012):   # floor or wall tiles; checker or bricks
    N = Nodes("tiles"); tc = N.n("TexCoord").outputs["Object"]; g = N.n("NewGeometry").outputs["Normal"]
    x, y, z = N.n("SeparateXYZ", {0: tc}).outputs; ny = N.math("GREATER_THAN", N.math("ABSOLUTE", N.n("SeparateXYZ", {0: g}).outputs[1]), .5); v = N.n("CombineXYZ", {0: x, 1: N.n("Mix", {0: ny, 2: y, 3: z}).outputs[0]}).outputs[0]
    br = N.n("TexBrick", {"Vector": v, "Color1": (*col(a), 1), "Color2": (*col(b), 1), "Mortar": (*col(gap), 1), "Scale": 1.0, "Mortar Size": width / 2, "Brick Width": size, "Row Height": size if checker else size * .5, "Mortar Smooth": .1}, offset=0 if checker else .5)
    c = br.outputs[0]
    if checker: ch = N.n("TexChecker", {"Vector": v, "Color1": (*col(a), 1), "Color2": (*col(b), 1), "Scale": 1 / size}).outputs[0]; c = N.n("Mix", {0: br.outputs[1], 6: ch, 7: (*col(gap), 1)}, data_type="RGBA").outputs[2]
    bu = N.n("Bump", {"Height": br.outputs[1], "Strength": .35, "Distance": .004}, invert=True).outputs[0]
    ro = N.math("ADD", N.math("MULTIPLY", br.outputs[1], .5), N.math("MULTIPLY_ADD", N.n("TexNoise", {"Vector": tc, "Scale": 5.0}).outputs[0], .2, rough - .1))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": ro, "Normal": bu}))


def eye_mat(white="#fbf7ee", iris="#7a4a1e", pupil=.36, ring=.62, box_=None, gloss=1.0):
    """Eyeball that looks towards its own -Y. ring = edge of the iris, pupil = edge of the pupil, as sine of the angle. box_ = block with round corners (half width, half height), or True to read both from the object colour."""
    N = Nodes("eye"); p = N.n("VectorMath", {0: N.n("TexCoord").outputs["Object"]}, operation="NORMALIZE").outputs[0]; x, y, z = N.n("SeparateXYZ", {0: p}).outputs; F = N.math("LESS_THAN", y, 0.0)
    st = lambda v, e, w=.012: N.n("MapRange", {0: v, 1: N.math("SUBTRACT", e, w), 2: N.math("ADD", e, w), 3: 1.0, 4: 0.0}, clamp=True).outputs[0]; mix = lambda f, a, b: N.n("Mix", {0: f, 6: a, 7: b}, data_type="RGBA").outputs[2]
    rgb = lambda c, k=1: (*[q * k for q in col(c)], 1)
    if box_: bw, bh = N.n("SeparateColor", {0: N.n("ObjectInfo").outputs["Color"]}).outputs[:2] if box_ is True else box_   # True: the size comes from the colour of the object
    if box_: c = mix(N.math("MULTIPLY", F, st(N.math("POWER", N.math("ADD", *[N.math("POWER", N.math("DIVIDE", N.math("ABSOLUTE", a), b), 4.0) for a, b in ((x, bw), (z, bh))]), .25), 1.0, .030)), rgb(white), rgb("#17130e"))
    else:
        r = N.math("SQRT", N.math("ADD", N.math("MULTIPLY", x, x), N.math("MULTIPLY", z, z))); a = N.math("ARCTAN2", z, x)
        fib = N.n("TexNoise", {"Vector": N.n("CombineXYZ", {0: N.math("MULTIPLY", N.math("SINE", a), 6.0), 1: N.math("MULTIPLY", N.math("COSINE", a), 6.0), 2: N.math("MULTIPLY", r, 1.5)}).outputs[0], "Scale": 3.0, "Detail": 3.0}).outputs[0]
        ir = mix(fib, rgb(iris, .45), rgb(iris, 1.9)); ir = mix(N.n("MapRange", {0: z, 1: -ring, 2: ring}).outputs[0], ir, mix(.55, ir, rgb(iris, .3)))
        ir = mix(st(r, ring * .86, ring * .1), rgb(iris, .16), ir); wh = mix(N.n("MapRange", {0: r, 1: .7, 2: 1.0}, clamp=True).outputs[0], rgb(white), rgb("#e8b9a4")); c = mix(N.math("MULTIPLY", F, st(r, ring)), wh, ir); c = mix(N.math("MULTIPLY", F, st(r, pupil)), c, rgb("#050304"))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": lerp(.6, .22, gloss), "Specular IOR Level": .5 * gloss, "Coat Weight": gloss, "Coat Roughness": .02, "Subsurface Weight": .08, "Subsurface Scale": .004}))


# ---------------------------------------------------------------- light, camera, picture
def look(o, at): o.rotation_euler = (Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()
def area(loc, at, power, size=1.0, c="#ffffff", size_y=None, spread=None, seen=False):
    l = bpy.data.lights.new("a", "AREA"); l.energy, l.color, l.size = power, col(c), size
    if size_y: l.shape, l.size_y = "RECTANGLE", size_y
    if spread: l.spread = math.radians(spread)
    o = link(bpy.data.objects.new("a", l)); o.location = loc; look(o, at); o.visible_camera = seen; return o
def spot(loc, at, power, angle=45, c="#ffffff", blend=.7, r=.06):
    l = bpy.data.lights.new("s", "SPOT"); l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = power, col(c), math.radians(angle), blend, r; o = link(bpy.data.objects.new("s", l)); o.location = loc; look(o, at); return o
def point(loc, power, c="#ffffff", r=.05): l = bpy.data.lights.new("p", "POINT"); l.energy, l.color, l.shadow_soft_size = power, col(c), r; o = link(bpy.data.objects.new("p", l)); o.location = loc; return o
def ambient(c, s=1.0): b = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (*col(c), 1); b.inputs[1].default_value = s
def camera(loc, at, lens=50, roll=0, focus=None, fstop=None):
    c = bpy.data.cameras.new("c"); c.lens, c.sensor_fit, c.sensor_height, c.sensor_width, c.clip_start = lens, "VERTICAL", 36, 36, .01; o = link(bpy.data.objects.new("c", c)); o.location = loc; look(o, at); o.rotation_euler.rotate_axis("Z", math.radians(roll)); bpy.context.scene.camera = o
    if fstop: c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, (Vector(focus or at) - o.location).length, fstop
    return o


def cyc(c, y=1.6, w=12, floor=None):   # seamless paper background
    a = [(-w, 0), (y - .8, 0)] + [(y - .8 + .8 * math.sin(t), .8 - .8 * math.cos(t)) for t in np.linspace(.1, PI / 2, 12)] + [(y, 9)]
    v = [(x, p, z) for p, z in a for x in (-w, w)]; return mesh("cyc", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(a) - 1)], mat(c, .7))


def render(out, w=1080, h=1920, samples=64, scale=1.0, exposure=0.0, clear=False, bloom=.35, sat=1.12):
    s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, int(scale * 100); c = s.cycles; c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, .02
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 6, 3, 3, 6, 40, 4, False, False
    try: c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    except TypeError: c.use_denoising = False
    r.film_transparent = clear; r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA" if clear else "RGB"; s.view_settings.view_transform = "AgX"
    for k in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try: s.view_settings.look = k; break
        except TypeError: pass
    s.view_settings.exposure = exposure; r.filepath = str(out); r.use_persistent_data = False; t = time.time(); bpy.ops.render.render(write_still=True); t = time.time() - t
    if not clear: grade(out, bloom, sat)
    print(f"RENDER {Path(out).name} {t:.0f}s", flush=True); return t


def grade(p, bloom=.35, sat=1.12, vig=.16):   # glow around bright things, a little more colour, darker corners
    from PIL import Image, ImageFilter, ImageEnhance
    im = Image.open(p).convert("RGB"); a = np.asarray(im, float) / 255; H, W = a.shape[:2]; b = np.clip((a - .72) / .28, 0, 1) ** 1.5; g = 0
    for q in (.008, .03): g = g + np.asarray(Image.fromarray((b * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(q * H)), float) / 255
    a = 1 - (1 - a) * (1 - np.clip(g * bloom, 0, 1)); y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; a *= (1 - vig * np.clip((x * x + y * y) / 2, 0, 1) ** 1.2)[..., None]
    ImageEnhance.Color(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"))).enhance(sat).save(p)


def caption_layer(words, size=(1080, 1920), y=1375, fs=104, hot=None, hot_color="#ffd23c", cx=520, swear=None):
    """One to three words in the round font, white with a dark edge; the word in `hot` is bigger and coloured, the one in `swear` red, in capitals, bigger still and tilted. Returns two clear pictures: shadow, words."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    k = size[0] / 1080; F = lambda s: (lambda f: (f.set_variation_by_axes([800]), f)[1])(ImageFont.truetype(str(FONTS / "Baloo2-Variable.ttf"), int(s * k))); W = []
    for w in words.split():   # every word is its own little picture, so one of them can be tilted
        bad = w == swear; f = F(fs * (1.50 if bad else 1.28 if w == hot else 1)); t = w.upper() if bad else w; c = "#ff2338" if bad else hot_color if w == hot else "#ffffff"; m = int(40 * k); l = f.getlength(t); q = Image.new("RGBA", (int(l) + 2 * m, int(fs * 2.4 * k))); by = int(fs * 1.6 * k)
        ImageDraw.Draw(q).text((m, by), t, font=f, fill=c, anchor="ls", stroke_width=int(10 * k), stroke_fill="#1a1024"); W.append((q.rotate(4.5, Image.BICUBIC, center=(q.width / 2, by)) if bad else q, l, m, by))
    gap = fs * .24 * k; x = cx * k - (sum(w[1] for w in W) + gap * (len(W) - 1)) / 2; lay = Image.new("RGBA", size)
    for q, l, m, by in W: lay.alpha_composite(q, (max(0, int(x - m)), max(0, int(y * k - by)))); x += l + gap
    sh = Image.new("RGBA", size); sh.paste((0, 0, 0, 150), (0, int(9 * k)), lay.getchannel("A").point(lambda v: v * 150 // 255)); return sh.filter(ImageFilter.GaussianBlur(9 * k)), lay
def caption(p, words, y=1375, size=104, **k):
    from PIL import Image
    im = Image.open(p).convert("RGBA"); sh, lay = caption_layer(words, im.size, y, size, **k); Image.alpha_composite(Image.alpha_composite(im, sh), lay).convert("RGB").save(p)


# ---------------------------------------------------------------- pictures of one character
def silhouette(src, px=100):   # the figure in pure black at a hundred pixels, from a picture with a clear background
    from PIL import Image
    a = Image.open(src).getchannel("A"); a = a.crop(a.point(lambda v: 255 if v > 90 else 0).getbbox()); k = px / a.height; a = a.resize((max(1, round(a.width * k)), px), Image.LANCZOS); im = Image.new("RGB", a.size, "white"); im.paste((0, 0, 0), mask=a); return im


def sheet(out, d, back="#101018"):
    """front, side, friend above; three feelings and the black shape below."""
    from PIL import Image
    im = Image.new("RGB", (2160 + 40, 1500 + 30), back); g = 10
    for n, x, y, w, h in (("front", 0, 0, 540, 960), ("side", 1, 0, 540, 960), ("friend", 2, 0, 1090, 960), ("feel1", 0, 1, 540, 540), ("feel2", 1, 1, 540, 540), ("feel3", 2, 1, 540, 540)):
        im.paste(Image.open(d / f"{n}.png").convert("RGB").resize((w, h), Image.LANCZOS), (g + x * 550, g + y * 970))
    p = Image.new("RGB", (540, 540), "white"); s = silhouette(d / "clear.png"); p.paste(s, ((540 - s.width) // 2, (540 - s.height) // 2)); im.paste(p, (g + 1650, g + 970)); im.save(out)


def run(shots, name, big=("frame", "face"), final=sheet):
    """python src/series_X.py --out DIR [--only frame,face] [--scale .4] [--samples 16]. Each shot sets its own scene and gives (width, height, options)."""
    import argparse; a = argparse.ArgumentParser(); a.add_argument("--out", required=True); a.add_argument("--only", default=""); a.add_argument("--scale", type=float, default=1); a.add_argument("--samples", type=int, default=0); a = a.parse_args()
    d = Path(a.out); tmp = d / f"parts-{name}"; tmp.mkdir(parents=True, exist_ok=True); only = a.only.split(",") if a.only else list(shots) + ["sheet"]
    for k, f in shots.items():
        if k not in only: continue
        reset(); t = time.time(); w, h, o = f(); print(f"BUILD {name} {k} {time.time() - t:.0f}s", flush=True); cp = o.pop("caption", None); top = k in big; p = d / f"{name}-{k}.png" if top else tmp / f"{k}.png"
        o.setdefault("samples", 20 if top else 24)
        if a.samples: o["samples"] = a.samples
        render(p, w, h, scale=a.scale, **o)
        if cp: caption(p, **cp)
    if "sheet" in only: final(d / f"{name}-sheet.png", tmp)
