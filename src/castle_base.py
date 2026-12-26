"""Castle in a haystack: everything the picture teams share. Made from castle_b_kit.py (which stays as it is).
World: metres, castle front in the plane y = 0, yard at negative y, x along the wall, z up. The farmer is 2.1 m to the cap.
    from castle_base import *            # also gives K (series_kit), V, np, math, PI, bpy
    reset(); yard("hidden"); f = Farmer(); f.pose(at=(.6, -1.5), yaw=220); f.face(mouth="clench"); K.camera(CAM1, AIM1, LENS1); render("a.png", 720, 1280)
Moving pictures: ease, keys, blend, Falling, wave_flags, slide_bale. A picture for the film is a function with @shot, see castle_film.py.
"""
import math, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))

CACHE = Path(os.environ.get("CASTLE_CACHE", Path(__file__).resolve().parent.parent / "out/castle/cache"))


# ---------------------------------------------------------------- clouds (own simulation, no photograph, so no licence)
CLOUDS = [(.25, .12, .34, .14), (.66, .09, .48, .20), (.30, .41, .42, .22), (.76, .49, .36, .20), (.47, .74, .40, .16), (.15, .81, .18, .08), (.84, .84, .20, .08)]   # none touches the left or right edge, so the picture can be laid side by side without a seam


def cloud_plate(path=None, seed=3, clouds=None, W=960, H=960, D=128, sun=(.62, -.38, .68)):
    """Cumulus clouds as a picture with a see-through background: a block of fog is lit by the sun slice by slice and then looked through.
    clouds: (x, z of the flat base, width, height) in shares of the picture, z from below. Made once, then read from the cache."""
    from scipy import ndimage as nd
    from PIL import Image
    path = Path(path or CACHE / f"clouds_sq_{seed}.png")
    if path.exists(): return path
    path.parent.mkdir(parents=True, exist_ok=True); r = np.random.RandomState(seed)
    clouds = clouds or CLOUDS
    X = (np.arange(W) / W).astype(np.float32); Z = (np.arange(H) / W).astype(np.float32); Y = ((np.arange(D) - D / 2) / W).astype(np.float32); asp = H / W
    S = np.zeros((W, D, H), np.float32)   # puffs that melt together
    for cx, cz, w, h in clouds:
        cz *= asp; h *= asp; n = 80
        for i in range(n):
            u = r.normal() * .36; u = np.clip(u, -1, 1); top = (1 - abs(u) ** 1.6); q = r.rand() ** .8 * top; R = h * r.uniform(.13, .33) * (1.15 - .55 * q)
            c = (cx + u * w * .5, r.normal() * .014, cz + R * .55 + q * (h - R))
            i0, i1 = [int(np.clip(v, 0, 1) * W) for v in (c[0] - 2 * R, c[0] + 2 * R)]; k0, k1 = [int(np.clip(v * W, 0, H)) for v in (c[2] - 2 * R, c[2] + 2 * R)]
            if i1 <= i0 or k1 <= k0: continue
            d = ((X[i0:i1, None, None] - c[0]) ** 2 + (Y[None, :, None] - c[1]) ** 2 + (Z[None, None, k0:k1] - c[2]) ** 2) / R ** 2
            S[i0:i1, :, k0:k1] += np.exp(-2.3 * d) * np.clip((Z[None, None, k0:k1] - cz) / (h * .22) + .55, 0, 1)
    N = np.zeros_like(S); amp = .62
    for step in (90, 45, 22, 11, 5.5):   # billows: folded noise, five sizes
        g = r.rand(int(W / step) + 3, int(D / step) + 3, int(H / step) + 3).astype(np.float32); g = nd.gaussian_filter(g, .7); g = (g - g.mean()) / g.std()
        if step > 6: q = max(2, step / 4); g = nd.zoom(g, step / q, order=3, output=np.float32); step = q   # round first, then straight up to full size
        big = nd.zoom(g, step, order=1, output=np.float32, grid_mode=False)[:W, :D, :H]; big = np.pad(big, [(0, a - b) for a, b in zip(S.shape, big.shape)], mode="edge")
        N += amp * (.55 - np.abs(big)); amp *= .60; del big
    S = np.sqrt(S) - .62 + .52 * N * (S > .004); S = np.clip(S * 2.2, 0, 1); S = S ** 1.6 * .16
    s = np.array(sun) / np.linalg.norm(sun); T = np.zeros_like(S); a = np.zeros((D, H), np.float32); dy, dz = s[1] / s[0], s[2] / s[0]   # how much cloud lies between here and the sun
    for i in range(W - 1, -1, -1): a = nd.shift(a, (-dy, -dz), order=1, mode="constant") + S[i] / s[0]; T[i] = a
    lit = .74 * np.exp(-T * .62) + .30 * np.exp(-T * .10); lit *= 1 - .35 * np.exp(-S * 14); up = np.clip((Z[None, None] * W / H), 0, 1)
    V = np.cumsum(S, 1); A = np.exp(-(V - S)) * (1 - np.exp(-S)); al = A.sum(1); L = (A * lit).sum(1) / (al + 1e-6)
    from numpy import stack; al = np.clip(al * 1.03, 0, 1); shade = np.array([.60, .69, .82]); white = np.array([1.0, .985, .955])
    C = shade * .92 + (white * 1.0 - shade * .92) * np.clip((L - .16) / .62, 0, 1)[..., None] ** .85
    im = np.concatenate([C, al[..., None]], 2).transpose(1, 0, 2)[::-1]; k = 2; im = np.stack([nd.zoom(im[..., i], k, order=1) for i in range(4)], 2); h, w = im.shape[:2]
    def fbm(sd, sizes):   # soft 2D noise, about -1 to 1
        q = np.random.RandomState(sd); o = 0; amp = 1
        for z in sizes: g = nd.zoom(q.normal(size=(int(h / z) + 4, int(w / z) + 4)), z, order=3)[:h, :w]; o = o + amp * g; amp *= .62
        return o / 1.6
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); dx, dy_ = fbm(1, (64, 28, 12, 6)) * 11, fbm(2, (64, 28, 12, 6)) * 9   # torn sideways and up: the billows lose their straight lines
    im = np.stack([nd.map_coordinates(im[..., i], [yy + dy_, xx + dx], order=1, mode="nearest") for i in range(4)], 2); f = fbm(3, (48, 22, 10, 5)); al = im[..., 3]; edge = np.clip(1 - np.abs(al - .5) * 1.6, 0, 1); im[..., 3] = np.clip(al + f * .30 * edge - .06 * edge, 0, 1) ** 1.15
    im[..., :3] = np.clip(im[..., :3] * (1 + .045 * fbm(4, (60, 26, 11, 5)))[..., None], 0, 1); Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8"), "RGBA").save(path); return path


# ================================================================ base
import bpy
from mathutils import Euler, Matrix, Vector
import series_kit as K
from series_kit import PI, V, Clay, Nodes, both, box, camera, cap, col, ell, empty, free, grow, lathe, link, look, mesh, rbox, tubes, unit, lerp, bez
Z3 = np.array([0, 0, 1.0]); QUAL = {"straw": 1.0, "grass": 1.0, "fine": 1.0}   # lower numbers build faster while testing
_made = {}


def reset(): s = K.reset(); _made.clear(); return s
def rgb(c, k=1.0): return (*[min(q * k, 4) for q in col(c)], 1)
def pal(cs): return np.array([col(c) for c in cs])
def hide(o):   # a pattern to copy from: never in the picture itself
    c = bpy.data.collections.get("patterns") or bpy.data.collections.new("patterns")
    for k in list(o.users_collection): k.objects.unlink(o)
    c.objects.link(o); return o


def strands(P, D, U, L, W, C, m, bend=0.0, name="straw", rings=3, seg=3, tip=1.0, flat=1.0, parent=None):
    """Thousands of thin stalks in one mesh. P middle, D direction, U side they bend to, L length, W radius, C colour, one row per stalk."""
    n = len(P); D = D / np.linalg.norm(D, axis=1)[:, None]; U = U - D * (U * D).sum(1)[:, None]; U /= np.linalg.norm(U, axis=1)[:, None] + 1e-9; A = np.cross(D, U)
    t = np.linspace(-.5, .5, rings); f = lambda v: np.broadcast_to(np.asarray(v, float), (n,))[:, None, None]
    cen = P[:, None] + D[:, None] * t[None, :, None] * f(L) + U[:, None] * (t ** 2 * 4)[None, :, None] * f(bend)
    a = np.arange(seg) * 2 * PI / seg; w = np.interp(t, [-.5, .5], [1, tip])
    off = U[:, None] * np.cos(a)[None, :, None] * flat + A[:, None] * np.sin(a)[None, :, None]
    v = (cen[:, :, None] + off[:, None] * w[None, :, None, None] * f(W)[..., None]).reshape(-1, 3)
    i = np.arange(rings - 1)[:, None] * seg; j = np.arange(seg)[None]; q = np.stack([i + j, i + (j + 1) % seg, i + seg + (j + 1) % seg, i + seg + j], -1).reshape(-1, 4)
    F = (np.arange(n)[:, None, None] * rings * seg + q[None]).reshape(-1, 4); cc = np.repeat(np.broadcast_to(C, (n, 3)), rings * seg, 0)
    return mesh(name, v, F.astype(np.int32), m, cc, parent)


def scatter(protos, pos, rot, size, pick=None, parent=None, name="many", old=None):
    """Copies of patterns on points without extra memory. protos: hidden objects, rot: turns (x, y, z), size: one number or three per point."""
    n = len(pos); size = np.asarray(size, float); size = np.repeat(size[:, None], 3, 1) if size.ndim == 1 else size
    pick = np.random.RandomState(1).randint(0, len(protos), n) if pick is None else pick
    me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set("co", np.asarray(pos, np.float32).ravel())
    for k, v in (("rot", rot), ("size", size)): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(v, np.float32).ravel())
    if old is not None: me.attributes.new("old", "FLOAT", "POINT").data.foreach_set("value", np.asarray(old, np.float32))
    me.attributes.new("pick", "INT", "POINT").data.foreach_set("value", np.asarray(pick, np.int32)); o = link(bpy.data.objects.new(name, me), parent)
    c = bpy.data.collections.new(name + "_p")
    for i, p in enumerate(protos): p.name = f"{name}_{i:03d}"; c.objects.link(p)
    order = np.argsort([p.name for p in protos]); assert (order == np.arange(len(protos))).all()
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = lambda k, **kw: (lambda x: ([setattr(x, a, b) for a, b in kw.items()], x)[1])(g.nodes.new(k)); L = g.links.new
    gi, go, ip, ci = N("NodeGroupInput"), N("NodeGroupOutput"), N("GeometryNodeInstanceOnPoints"), N("GeometryNodeCollectionInfo", transform_space="ORIGINAL")
    ci.inputs[0].default_value = c; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True; ip.inputs["Pick Instance"].default_value = True
    for k, d, s in (("rot", "FLOAT_VECTOR", "Rotation"), ("size", "FLOAT_VECTOR", "Scale"), ("pick", "INT", "Instance Index")):
        a = N("GeometryNodeInputNamedAttribute", data_type=d); a.inputs[0].default_value = k; L(a.outputs[0], ip.inputs[s])
    L(gi.outputs[0], ip.inputs["Points"]); L(ci.outputs[0], ip.inputs["Instance"]); L(ip.outputs[0], go.inputs[0]); o.modifiers.new("many", "NODES").node_group = g; return o


# ================================================================ surfaces
def memo(f):
    def g(*a, **k):
        key = (f.__name__, str(a), str(k))
        if key not in _made: _made[key] = f(*a, **k)
        return _made[key]
    return g


def ramp(N, f, stops):   # colour or grey from a number
    r = N.n("ValToRGB", {0: f}); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position, q.color = p, (rgb(c) if isinstance(c, str) else (c, c, c, 1))
    return r.outputs[0]
def noise(N, vec, scale, detail=3, xyz=None, dis=0.0, rough=.55):
    if xyz: vec = N.n("Mapping", {"Vector": vec, "Scale": xyz}).outputs[0]
    return N.n("TexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Distortion": dis, "Roughness": rough}).outputs[0]
def mix(N, f, a, b, how="MIX"): return N.n("Mix", {0: f, 6: a, 7: b}, data_type="RGBA", blend_type=how).outputs[2]
def tint(N, c, f, lo, hi): return N.n("HueSaturation", {"Color": c, "Value": N.n("MapRange", {0: f, 1: 0.0, 2: 1.0, 3: lo, 4: hi}).outputs[0]}).outputs[0]
def bump(N, h, strength=.3, dist=.01): return N.n("Bump", {"Height": h, "Strength": strength, "Distance": dist}).outputs[0]
def attr(N, k, out="Vector"): return N.n("Attribute", attribute_name=k).outputs[out]


def dull(N, c, k=.65): return mix(N, N.math("MULTIPLY", N.n("LightPath").outputs["Is Diffuse Ray"], k), c, (.155, .150, .115, 1))   # the lawn throws less green light on faces than it really would


FRESH = (1.35, 1.42, 1.75)   # new straw, pale: the bale that matters must stand out from the wall on a phone
OLD = (.55, .50, .53)   # what a bale loses when it has stood outside for a year


@memo
def straw_mat(glow=.30):
    N = Nodes("straw"); c = tint(N, attr(N, "Col", "Color"), N.n("ObjectInfo").outputs["Random"], .80, 1.08)
    old = N.n("Attribute", attribute_name="old", attribute_type="INSTANCER").outputs["Fac"]; own = N.n("Attribute", attribute_name="aged", attribute_type="OBJECT").outputs["Fac"]; c = mix(N, N.math("ADD", old, own), c, mix(N, 1.0, c, (*OLD, 1), "MULTIPLY"))   # weathered bales, see scatter(old=...) and bale(old=...)
    c = mix(N, N.n("Attribute", attribute_name="fresh", attribute_type="OBJECT").outputs["Fac"], c, mix(N, 1.0, c, (*FRESH, 1), "MULTIPLY"))
    return thin(N, c, c, glow, .42, .055)


def thin(N, c, through, share, rough, shine):   # stalks and blades fill most of every picture: three plain layers cost a good deal less than the big "Principled" one and look the same
    d = N.n("MixShader", {0: share, 1: N.n("BsdfDiffuse", {"Color": c}).outputs[0], 2: N.n("BsdfTranslucent", {"Color": through}).outputs[0]}); return N.done(N.n("MixShader", {0: shine, 1: d.outputs[0], 2: N.n("BsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": rough}).outputs[0]}))


@memo
def core_mat():   # the dark inside of a bale, seen between the stalks
    N = Nodes("core"); v = attr(N, "rest"); a = noise(N, v, 1, 5, (9, 120, 120)); return N.done(N.n("BsdfPrincipled", {"Base Color": ramp(N, a, [(.3, "#33200a"), (.7, "#80581c")]), "Roughness": .9, "Normal": bump(N, a, .8, .02)}))


@memo
def stone_mat(moss=.35):
    N = Nodes("stone"); v = attr(N, "rest"); a, b, f = noise(N, v, 5, 6), noise(N, v, 38, 5), noise(N, v, 150, 3)
    c = tint(N, attr(N, "Col", "Color"), a, .60, 1.34); c = tint(N, c, b, .66, 1.30)
    li = N.math("MULTIPLY", ramp(N, noise(N, v, 9, 6, dis=.6), [(.60, 0.0), (.66, 1.0)]), moss); c = mix(N, li, c, rgb("#b9ac74"))   # lichen
    st = ramp(N, noise(N, v, 1, 4, (9, 9, .7)), [(.48, 0.0), (.74, .62)]); c = mix(N, st, c, rgb("#4d4637"))   # rain streaks
    h = N.math("ADD", N.math("MULTIPLY", b, 1.0), N.math("MULTIPLY", f, .45)); return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .86, "Specular IOR Level": .3, "Normal": bump(N, h, 1.0, .016)}))


@memo
def brick_mat():
    N = Nodes("brick"); x, y, z = N.n("SeparateXYZ", {0: attr(N, "rest")}).outputs; v = N.n("CombineXYZ", {0: N.math("ADD", x, y), 1: z}).outputs[0]
    b = N.n("TexBrick", {"Vector": v, "Color1": rgb("#a8432b"), "Color2": rgb("#8a2f20"), "Mortar": rgb("#a89a82"), "Scale": 1.0, "Mortar Size": .0065, "Mortar Smooth": .25, "Bias": 0.0, "Brick Width": .15, "Row Height": .052}, offset=.5)
    n = noise(N, v, 60, 4); c = tint(N, b.outputs[0], n, .55, 1.4); c = tint(N, c, noise(N, v, 5, 5), .55, 1.35); h = N.math("ADD", N.math("MULTIPLY", N.math("SUBTRACT", 1.0, b.outputs[1]), 1.0), N.math("MULTIPLY", n, .35))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .85, "Specular IOR Level": .3, "Normal": bump(N, h, .8, .012)}))


@memo
def plaster_mat(c="#f0e4c8"):
    N = Nodes("plaster"); v = attr(N, "rest"); a = noise(N, v, 3, 5); b = noise(N, v, 45, 5); k = tint(N, rgb(c), a, .82, 1.12); k = mix(N, ramp(N, noise(N, v, 1, 4, (7, 7, .8)), [(.5, 0.0), (.8, .4)]), k, rgb("#a08e68"))
    return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .9, "Specular IOR Level": .25, "Normal": bump(N, b, .5, .01)}))


@memo
def timber_mat(dark="#2a1a10", light="#6a452a", s=1.0, along=0):   # grain runs along local x (0), y (1) or z (2)
    ax = lambda a, b: tuple(a if i == along else b for i in range(3)); N = Nodes("timber"); v = N.n("VectorMath", {0: attr(N, "rest"), 1: N.n("ObjectInfo").outputs["Random"]}, operation="ADD").outputs[0]; g = noise(N, v, s, 6, ax(3.5, 70), 1.2); k = noise(N, v, s, 3, ax(2, 14), 2.0)
    c = mix(N, N.math("MULTIPLY", g, k), rgb(dark), rgb(light)); c = mix(N, ramp(N, g, [(.30, 1.0), (.42, 0.0)]), c, rgb("#120a06"))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .62, "Specular IOR Level": .4, "Normal": bump(N, g, .7, .008)}))


@memo
def roof_mat():
    N = Nodes("roof"); v = attr(N, "rest"); c = tint(N, attr(N, "Col", "Color"), noise(N, v, 30, 5), .7, 1.3); c = mix(N, ramp(N, noise(N, v, 7, 5), [(.58, 0.0), (.68, .5)]), c, rgb("#7d7a45"))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .8, "Normal": bump(N, noise(N, v, 60, 4), .5, .008)}))


@memo
def iron_mat(c="#17181a", rust=.25, rough=.38):
    N = Nodes("iron"); v = attr(N, "rest"); r = N.math("MULTIPLY", ramp(N, noise(N, v, 14, 6), [(.58, 0.0), (.72, 1.0)]), rust); a = noise(N, v, 120, 3)
    return N.done(N.n("BsdfPrincipled", {"Base Color": mix(N, r, rgb(c), rgb("#6d3a1c")), "Metallic": N.math("MULTIPLY_ADD", r, -.6, .75), "Roughness": N.math("MULTIPLY_ADD", r, .4, rough), "Normal": bump(N, a, .15, .004)}))


@memo
def leaf_mat(a="#2f5a1c", b="#6f9a35", through=.35, vary=(.75, 1.2)):   # vary: how much one copy may differ from the next (little for lawn, or its squares show)
    N = Nodes("leaf"); c = tint(N, attr(N, "Col", "Color"), N.n("ObjectInfo").outputs["Random"], *vary); c = dull(N, c)
    return thin(N, c, mix(N, 1.0, c, (1.3, 1.25, .55, 1), "MULTIPLY"), through, .48, .045)


@memo
def vinyl(c=None, rough=.38, coat=.25, sss=0.0, spec=.5):   # smooth toy surface with a trace of wear, c=None takes the painted colours
    N = Nodes("vinyl"); v = attr(N, "rest"); b = attr(N, "Col", "Color") if c is None else rgb(c); a = noise(N, v, 7, 3)
    return N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, b, a, .95, 1.05), "Roughness": N.math("MULTIPLY_ADD", a, .16, rough - .08), "Specular IOR Level": spec, "Coat Weight": coat, "Coat Roughness": .16, "Subsurface Weight": sss, "Subsurface Radius": (1, .35, .2), "Subsurface Scale": .02, "Normal": bump(N, noise(N, v, 260, 2), .035, .003)}))


@memo
def skin_mat(stubble=0.0):   # blotches, tiny pores, on the head a day of beard along the jaw
    N = Nodes("skin"); v = attr(N, "rest"); c = attr(N, "Col", "Color"); a = noise(N, v, 9, 4); b = noise(N, v, 55, 4); c = tint(N, c, b, .93, 1.07); c = mix(N, ramp(N, a, [(.42, 0.0), (.66, .30)]), c, rgb("#cf6f54")); h = noise(N, v, 170, 3)
    if stubble:
        x, y, z = N.n("SeparateXYZ", {0: v}).outputs; ax = N.math("ABSOLUTE", x); top = N.math("MULTIPLY_ADD", N.math("POWER", ax, 2.0), 1.5, .115); m = N.n("MapRange", {0: N.math("SUBTRACT", z, top), 1: -.035, 2: .035, 3: 1.0, 4: 0.0}, clamp=True).outputs[0]; m = N.math("MULTIPLY", m, N.n("MapRange", {0: y, 1: .06, 2: .12, 3: 1.0, 4: 0.0}, clamp=True).outputs[0])
        d = ramp(N, noise(N, v, 210, 1), [(.50, .30), (.60, 1.0)]); c = mix(N, N.math("MULTIPLY", N.math("MULTIPLY", m, d), stubble), c, rgb("#54392e"))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .50, "Specular IOR Level": .42, "Subsurface Weight": .14, "Subsurface Radius": (1, .35, .2), "Subsurface Scale": .02, "Normal": bump(N, h, .16, .003)}))


@memo
def boot_mat(mud=.13):   # rubber boot, wet mud up to the ankle and dried splashes above it
    N = Nodes("boot"); v = attr(N, "rest"); z = N.n("SeparateXYZ", {0: v}).outputs[2]; n = noise(N, v, 16, 5); e = N.math("ADD", N.math("SUBTRACT", mud, z), N.math("MULTIPLY", N.math("SUBTRACT", n, .5), .22)); m = N.n("MapRange", {0: e, 1: -.006, 2: .010}, clamp=True).outputs[0]
    m = N.math("MAXIMUM", m, N.math("MULTIPLY", ramp(N, noise(N, v, 48, 2), [(.66, 0.0), (.69, .85)]), N.n("MapRange", {0: z, 1: .14, 2: .30, 3: 1.0, 4: 0.0}, clamp=True).outputs[0])); g = noise(N, v, 60, 4)
    return N.done(N.n("BsdfPrincipled", {"Base Color": mix(N, m, tint(N, attr(N, "Col", "Color"), n, .8, 1.15), tint(N, rgb("#5a4128"), g, .6, 1.3)), "Roughness": N.math("MULTIPLY_ADD", m, .5, .30), "Coat Weight": N.math("MULTIPLY_ADD", m, -.4, .4), "Normal": bump(N, N.math("MULTIPLY", m, N.math("ADD", g, .8)), .7, .010)}))


@memo
def shirt_mat(base="#c3201c", dark="#3a0d14", line="#f4dfae", R=.40, period=.0967):
    """Checks that follow the body: around it (angle times R) and along it. 2 pi R / period must be a whole number or the check breaks at the back."""
    N = Nodes("shirt"); v = attr(N, "rest"); x, y, z = N.n("SeparateXYZ", {0: v}).outputs; k = max(1, round(2 * PI * R / period))
    u = N.math("FRACT", N.math("MULTIPLY", N.math("ARCTAN2", x, N.math("MULTIPLY", y, -1.0)), k / (2 * PI))); w = N.math("FRACT", N.math("DIVIDE", z, period))
    band = lambda q, a, b, s=.02: N.math("MULTIPLY", N.n("MapRange", {0: q, 1: a - s, 2: a + s}, clamp=True).outputs[0], N.n("MapRange", {0: q, 1: b - s, 2: b + s, 3: 1.0, 4: 0.0}, clamp=True).outputs[0])
    d = N.math("ADD", N.math("MULTIPLY", band(u, .10, .52), .48), N.math("MULTIPLY", band(w, .10, .52), .48)); c = mix(N, d, rgb(base), rgb(dark)); l = N.math("MAXIMUM", band(u, .72, .80), band(w, .72, .80)); c = mix(N, N.math("MULTIPLY", l, .85), c, rgb(line))
    f = N.math("ADD", N.n("TexWave", {"Vector": v, "Scale": 130.0, "Distortion": .4}, bands_direction="Z").outputs[1], noise(N, v, 420, 2))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .82, "Specular IOR Level": .25, "Sheen Weight": .2, "Normal": bump(N, f, .22, .003)}))


@memo
def denim_mat(c=None, wear=.8, hem=0.0):   # hem: from this far down the trouser leg it gets muddy
    N = Nodes("denim"); v = attr(N, "rest"); b = attr(N, "Col", "Color") if c is None else rgb(c); x, y, z = N.n("SeparateXYZ", {0: v}).outputs
    tw = N.n("TexWave", {"Vector": v, "Scale": 70.0, "Distortion": .5, "Detail": 1.0}, bands_direction="DIAGONAL").outputs[1]; n = noise(N, v, 8, 5)
    k = tint(N, b, n, 1 - .35 * wear, 1 + .45 * wear); k = tint(N, k, noise(N, v, 1, 4, (260, 260, 60)), .62, 1.36); k = mix(N, ramp(N, noise(N, v, 5.5, 6), [(.52, 0.0), (.80, .22 * wear)]), k, rgb("#8c98a8")); k = mix(N, ramp(N, noise(N, v, 3.1, 6, dis=.8), [(.52, 0.0), (.72, .55 * wear)]), k, rgb("#4a4236"))
    if hem: m = N.n("MapRange", {0: N.math("MULTIPLY_ADD", noise(N, v, 13, 6), .34, N.math("SUBTRACT", z, hem + .17)), 1: -.03, 2: .09, 3: 0.0, 4: .85}, clamp=True).outputs[0]; k = mix(N, m, k, tint(N, rgb("#5f4a30"), n, .6, 1.35))
    return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .85, "Specular IOR Level": .2, "Sheen Weight": .15, "Normal": bump(N, N.math("ADD", N.math("MULTIPLY", tw, .10), N.math("MULTIPLY", noise(N, v, 200, 4), 1.0)), .55, .004)}))


@memo
def tweed_mat(a="#38452c", b="#667449", fleck="#a37a3a"):
    N = Nodes("tweed"); v = attr(N, "rest"); w1, w2 = noise(N, v, 1, 2, (330, 70, 200)), noise(N, v, 1, 2, (70, 330, 200)); n = noise(N, v, 120, 2); f = noise(N, v, 14, 4)   # two sets of short threads across each other; a wave through the solid drew contour rings on the crown
    c = mix(N, ramp(N, N.math("ADD", N.math("MULTIPLY", w1, .5), N.math("MULTIPLY", w2, .5)), [(.36, 0.0), (.62, 1.0)]), rgb(a), rgb(b)); c = tint(N, c, f, .82, 1.18); c = mix(N, ramp(N, n, [(.66, 0.0), (.70, .55)]), c, rgb(fleck))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .92, "Specular IOR Level": .2, "Sheen Weight": .3, "Normal": bump(N, N.math("ADD", w1, w2), .55, .004)}))


def glow_mat(c, s): return K.glowing(c, s)


# ================================================================ straw
STRAW = ["#ffd868", "#f9bf45", "#ffefae", "#eda935", "#f6c152", "#d99431", "#ffe28a", "#cfa648"]


def straw_colours(r, n): c = pal(STRAW)[r.choice(len(STRAW), n, p=[.19, .19, .13, .14, .14, .09, .09, .03])]; return c * r.uniform(.80, 1.16, (n, 1)) * [1.08, .93, .78]


@memo
def bale_patterns(k=4, L=1.0, W=.5, H=.42, n=9500):
    """Rectangular bales of single stalks: a dark core, stalks in layers on all six sides, some sticking out, two strings."""
    out = []; n = int(n * QUAL["straw"]); half = np.array([L, W, H]) / 2 - .004; rr = .075
    for s in range(k):
        r = np.random.RandomState(s + 10); area_ = np.array([W * H, L * H, L * W]); ax = r.choice(3, n, p=area_ / area_.sum()); sg = r.choice([-1, 1], n)
        p = r.uniform(-1, 1, (n, 3)) * half; p[np.arange(n), ax] = sg * half[ax]; q = np.clip(p, -(half - rr), half - rr); nn = p - q; nn /= np.linalg.norm(nn, axis=1)[:, None]; p = q + nn * rr
        lump = K.wob(p + s * 3.1, .16, s) * .016 - .020 * np.exp(-((((p[:, 0] + .03 * p[:, 2] * 3 + r.rand() * .1) / .125 + .5) % 1 - .5) / .13) ** 2)   # pressed slices, 12 cm apart
        p = p + nn * (lump + r.uniform(-.014, .012, n))[:, None]
        g = r.normal(size=(n, 3)); main = np.zeros((n, 3)); main[:, 0] = r.choice([-1, 1], n); d = np.where((ax == 0)[:, None], g, main * 1.35 + g * [.4, .75, .75]); d -= nn * (d * nn).sum(1)[:, None]
        l = r.uniform(.07, .24, n); l[ax == 0] *= .55; wild = r.rand(n) < .055; d = d / np.linalg.norm(d, axis=1)[:, None]; d[wild] += nn[wild] * r.uniform(.25, 1.1, (wild.sum(), 1)); p[wild] += nn[wild] * .015; l[wild] = r.uniform(.10, .22, wild.sum())
        d[~wild] += nn[~wild] * r.normal(0, .07, ((~wild).sum(), 1)); c = straw_colours(r, n) * (1 + 9 * np.clip(((p - q) * nn).sum(1) - rr, -.035, .012))[:, None]
        o = strands(p, d, -nn, l, r.uniform(.0021, .0041, n), c, straw_mat(), r.uniform(0, .012, n), name=f"bale{s}", flat=.75)
        co = box((L - .045, W - .045, H - .045), core_mat(), bev=.05); tw = []
        for y in (-.11, .11):   # string runs round the long way
            a, b = L / 2 + .004, H / 2 + .003; c_ = .05; pts = [(-a + c_, -b), (0, -b + .006), (a - c_, -b), (a, -b + c_), (a - .004, 0), (a, b - c_), (a - c_, b), (0, b - .012), (-a + c_, b), (-a, b - c_), (-a + .004, 0), (-a, -b + c_), (-a + c_, -b)]
            tw.append(([(x, y + .012 * math.sin(3 * x + s + y * 9), z) for x, z in pts], .0085, "#d8542a"))
        t = tubes(tw, vinyl("#e2521f", .5, 0), 6); bpy.context.view_layer.update(); out.append(join([o, co, t], f"bale{s}"))
    return [hide(o) for o in out]


def join(obs, name="joined"):   # one mesh out of several, keeps the materials
    dg = bpy.context.evaluated_depsgraph_get(); V_, F_, C_, R_, M_, S_ = [], [], [], [], [], []; mats = []; n = 0
    for o in obs:
        e = o.evaluated_get(dg); me = e.to_mesh(); k = len(me.vertices); a = np.empty(k * 3, np.float32); me.vertices.foreach_get("co", a); mw = np.array(o.matrix_world); a = a.reshape(-1, 3); V_.append(a @ mw[:3, :3].T + mw[:3, 3])
        for lst, nm, w in ((C_, "Col", 4), (R_, "rest", 3)):
            if nm in me.attributes: b = np.empty(k * w, np.float32); me.attributes[nm].data.foreach_get("color" if w == 4 else "vector", b); lst.append(b.reshape(k, w)[:, :3])
            else: lst.append(np.ones((k, 3), np.float32) * .5 if w == 4 else a.copy())
        ls = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", ls); st = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", st); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); sm = np.empty(len(me.polygons), bool); me.polygons.foreach_get("use_smooth", sm)
        F_.append((ls + n, st)); base = len(mats); mats += [s.material for s in o.material_slots]; M_.append(mi + base); S_.append(sm); n += k; e.to_mesh_clear()
    me = bpy.data.meshes.new(name); v = np.concatenate(V_); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); ls = np.concatenate([f[0] for f in F_]); off = np.cumsum([0] + [len(f[0]) for f in F_])[:-1]; st = np.concatenate([f[1] + o for f, o in zip(F_, off)])
    me.loops.add(len(ls)); me.loops.foreach_set("vertex_index", ls); me.polygons.add(len(st)); me.polygons.foreach_set("loop_start", st); me.update(calc_edges=True)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("material_index", np.concatenate(M_)); me.polygons.foreach_set("use_smooth", np.concatenate(S_))
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[np.concatenate(C_), np.ones(len(v))].astype(np.float32).ravel()); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(R_).astype(np.float32).ravel())
    for o in obs: bpy.data.objects.remove(o)
    return link(bpy.data.objects.new(name, me))


def bale(loc=(0, 0, 0), e=(0, 0, 0), kind=0, parent=None, size=1.0, fresh=0.0, old=0.0):   # one bale that can be moved, loc = its middle. fresh: 1 = new pale straw, old: 1 = weathered like the stack
    p = bale_patterns()[kind % 4]; o = link(bpy.data.objects.new("bale", p.data), parent); o.location, o.rotation_euler, o.scale = loc, e, size if hasattr(size, "__len__") else (size,) * 3; o["fresh"], o["aged"] = float(fresh), float(old); return o


def bale_wall(x0, x1, rows=4, y=-.75, gap=None, extra=(), seed=2, L=1.0, W=.5, H=.42, step=0, skip=(), ends=.25, old=0.0, holes=()):
    """Wall of stacked bales. L, W, H: size of one bale. old: 0 fresh to 1 weathered, one number or (low, high). gap: (x from, x to, lowest row that is open[, highest]). step: how many bales shorter every row gets at the right end. x0, x1: left and right end, one number or one per row. extra: ((x, y, z, turn), ...) loose ones. skip: ((row, number), ...)."""
    r = np.random.RandomState(seed); P, R = [], []
    for k in range(rows):
        x = (x0[k] if hasattr(x0, "__len__") else x0) - (.5 * L if k % 2 else 0); i = 0
        while x < (x1[k] if hasattr(x1, "__len__") else x1 - step * k * L):
            a, b = x, x + L
            if gap and gap[2] <= k <= (gap[3] if len(gap) > 3 else rows):   # no bale may stand in the hole: move to its edge, half bales fill up
                if a < gap[0] < b: x = gap[1]; P += [((a + gap[0]) / 2, y, H * (k + .5), (gap[0] - a) / L)] if gap[0] - a > .3 * L else []; R += [(0, 0, 0)] if gap[0] - a > .3 * L else []; continue
                if gap[0] <= a < gap[1]: x = gap[1]; continue
            if (k, i) not in skip:
                z = H * (k + .5) - .004 * k
                if r.rand() < ends:   # two bales with their short end towards us
                    for s in (-1, 1): P.append(((a + b) / 2 + s * L / 4, y + (L - W) / 2 - .03 + r.normal() * .03, z, .97)); R.append((r.normal() * .02, r.normal() * .02, PI / 2 * r.choice([-1, 1]) + r.normal() * .04))
                else: P.append(((a + b) / 2 + r.normal() * .010, y + r.normal() * .045, z, .975)); R.append((r.normal() * .022, r.normal() * .016, r.normal() * .05 + (PI if r.rand() < .5 else 0)))
            x += L; i += 1
    for q in extra: P.append((*q[:3], 1)); R.append(q[3:] if len(q) == 6 else (0, 0, q[3]))
    if holes: q = [not any(a < p[0] + L * p[3] / 2 and p[0] - L * p[3] / 2 < b and lo <= int(p[2] / H) <= hi for a, b, lo, hi in holes) for p in P]; P, R = [p for p, k in zip(P, q) if k], [e for e, k in zip(R, q) if k]
    if not P: return None   # everything here is loose or a hole
    P = np.array(P, float); return scatter(bale_patterns(), P[:, :3], np.array(R, float), np.stack([P[:, 3] * L * .985, P[:, 3] * 0 + W / .5, P[:, 3] * 0 + .93 * H / .42], 1), r.randint(0, 4, len(P)), name="wall", old=r.uniform(*(old if hasattr(old, "__len__") else (old, old)), len(P)))


def loose_straw(spots, seed=5, name="loose", z=0.0, thick=1.0):
    """Single stalks lying about. spots: (x, y, spread x, spread y, how many). z: height above the ground, about .06 to lie on top of the grass."""
    r = np.random.RandomState(seed); P, D, L, U = [], [], [], []
    for x, y, a, b, n in spots:
        n = int(n * QUAL["straw"]); q = np.c_[x + r.normal(size=n) * a, y + r.normal(size=n) * b, z + np.abs(r.normal(size=n)) * .025 + .012]; P.append(q); g = r.normal(size=(n, 3)); g[:, 2] *= .22; D.append(g); L.append(r.uniform(.08, .26, n))
    P, D, L = np.concatenate(P), np.concatenate(D), np.concatenate(L); n = len(P); P[:, 2] += ground_z(P[:, 0], P[:, 1]); return strands(P, D, np.tile(-Z3, (n, 1)), L, r.uniform(.0024, .0042, n) * thick, straw_colours(r, n), straw_mat(), r.uniform(0, .008, n), name=name, rings=5)


def flying_straw(at, spread=(.5, .35, .3), n=60, seed=9, name="flying"):   # stalks in the air, for a knock or a shove
    r = np.random.RandomState(seed); P = V(at) + np.clip(r.normal(size=(n, 3)), -2, 2) * spread; D = r.normal(size=(n, 3)); return strands(P, D, np.tile(-Z3, (n, 1)), r.uniform(.05, .17, n), r.uniform(.003, .005, n), straw_colours(r, n), straw_mat(), r.uniform(0, .008, n), name=name, rings=5)


def straw_heap(loc, r=(.2, .2, .1), n=220, seed=3, hang=.12, parent=None, core=True, name="heap"):
    """An armful of straw thrown on top of something. r: half size, hang: how far the stalks at the edge droop."""
    q = np.random.RandomState(seed); n = int(n * max(.5, QUAL["straw"])); a = q.uniform(0, 2 * PI, n); d = q.rand(n) ** .6; e = np.c_[np.cos(a), np.sin(a)]; P = np.c_[e[:, 0] * d * r[0], e[:, 1] * d * r[1], r[2] * (1 - d ** 2) * q.uniform(.55, 1.15, n)]
    D = np.c_[q.normal(size=(n, 2)) * .8 + e * d[:, None], q.normal(size=n) * .25 - d ** 3 * 1.1 * q.rand(n)]; P[:, 2] -= d ** 4 * hang * q.rand(n); o = strands(P + V(loc), D, np.tile(-Z3, (n, 1)), q.uniform(.10, .24, n), q.uniform(.0024, .0042, n), straw_colours(q, n), straw_mat(), q.uniform(.005, .03, n), rings=5, name=name, parent=parent)
    if core: K.ball((r[0] * .72, r[1] * .72, r[2] * .75), core_mat(), V(loc) + [0, 0, r[2] * .05], parent=parent, n=16)
    return o


def pitchfork(loc, e=(0, 0, 0), parent=None):   # lies along x, tines at +x
    g = empty(loc, e, parent); o = K.cyl(.0135, 1.15, timber_mat("#8a6236", "#d2a566", .6, 2), (0, 0, 0), (0, PI / 2, 0), g); m = iron_mat("#3a3d42", .4, .35)
    tubes([([(1.13, 0, 0), (1.20, 0, 0)], .018, "#333333")] + [([(1.18, 0, 0), (1.22, y * .7, .0), (1.27, y, .005), (1.40, y, .02), (1.52, y * .96, .0)], [.010, .010, .009, .008, .003], "#333333") for y in (-.10, -.034, .034, .10)], m, 8, g); return g


# ================================================================ castle
STONE = ["#d3c6a8", "#beb092", "#e0d4b8", "#a99b7f", "#cfba90", "#b9b09c"]


def stones(place, us, zs, depth=.035, edge=.014, seed=0, cols=STONE, mid=3, half_bond=True, miss=None):
    """Laid blocks on any surface. place(u, z, out) gives the point; us: (from, to, how many side by side); zs: heights of the joints."""
    r = np.random.RandomState(seed); VV, FF, CC = [], [], []; n = 0; u0, u1, k = us; w = (u1 - u0) / k; c = pal(cols)
    for row in range(len(zs) - 1):
        z0, z1 = zs[row], zs[row + 1]; js = np.sort(np.arange(k) + r.uniform(-.16, .16, k)) * w + u0 + (w / 2 if row % 2 and half_bond else 0)
        for i in range(k):
            a, b = js[i], js[i + 1] if i + 1 < k else js[0] + (u1 - u0)
            if miss and miss((a + b) / 2, (z0 + z1) / 2): continue
            g = .0035; e = edge; o = r.uniform(-.010, .012); su = abs(place(b, z0, 0) - place(a, z0, 0)).max() / max(b - a, 1e-6); e_u, g_u = e / su, g / su
            U = np.linspace(a + g_u, b - g_u, mid + 1); Ui = np.linspace(a + g_u + e_u, b - g_u - e_u, mid + 1); out = [place(u, z0 + g, -depth) for u in U] + [place(u, z1 - g, -depth) for u in U]
            inn = [place(u, z0 + g + e, o + r.normal() * .003) for u in Ui] + [place(u, z1 - g - e, o + r.normal() * .003) for u in Ui]; m = mid + 1; VV += out + inn
            O = lambda i_, t: n + i_ + (m if t else 0); I = lambda i_, t: n + 2 * m + i_ + (m if t else 0)
            for j in range(mid): FF += [(I(j, 0), I(j + 1, 0), I(j + 1, 1), I(j, 1)), (O(j, 0), O(j + 1, 0), I(j + 1, 0), I(j, 0)), (I(j, 1), I(j + 1, 1), O(j + 1, 1), O(j, 1))]
            FF += [(O(0, 0), I(0, 0), I(0, 1), O(0, 1)), (I(mid, 0), O(mid, 0), O(mid, 1), I(mid, 1))]; CC += [c[r.randint(len(c))] * r.uniform(.70, 1.14)] * (4 * m); n += 4 * m
    return mesh("stones", np.array(VV), np.array(FF, np.int32), stone_mat(), np.array(CC), smooth=False)


def round_block(r0, r1, a0, a1, z0, z1, c, m=None, n=5, bev=.022):   # a piece of a ring, used for battlements
    a = np.linspace(a0, a1, n); v = [(R * math.cos(t), R * math.sin(t), z) for z in (z0, z1) for R in (r0, r1) for t in a]; q = lambda z, R, i: z * 2 * n + R * n + i; f = []
    for i in range(n - 1): f += [(q(0, 0, i), q(0, 0, i + 1), q(0, 1, i + 1), q(0, 1, i)), (q(1, 0, i), q(1, 1, i), q(1, 1, i + 1), q(1, 0, i + 1)), (q(0, 1, i), q(0, 1, i + 1), q(1, 1, i + 1), q(1, 1, i)), (q(0, 0, i + 1), q(0, 0, i), q(1, 0, i), q(1, 0, i + 1))]
    f += [(q(0, 0, 0), q(0, 1, 0), q(1, 1, 0), q(1, 0, 0)), (q(0, 1, n - 1), q(0, 0, n - 1), q(1, 0, n - 1), q(1, 1, n - 1))]
    o = mesh("block", v, f, m or stone_mat(), np.tile(c, (len(v), 1))); b = o.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method, b.angle_limit = bev, 2, "ANGLE", .9; b.harden_normals = True; return o


def flag(loc, w=.98, h=.56, pole=1.5, c="#c40a14", t=0.0, turn=0.0, parent=None):
    """Red flag in the wind. t in seconds moves the waves; wave_flags(t) moves all flags of the picture later on."""
    g = empty(loc, (0, 0, turn), parent); K.cyl(.022, pole, iron_mat("#e8e2d2", .1, .45), parent=g); K.ball(.05, vinyl("#e8b32c", .25, .6), (0, 0, pole + .03), parent=g)
    nx, nz = 40, 22; v = flag_points(w, h, pole, t, nx, nz)
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]; N = Nodes("flag"); d = N.n("BsdfPrincipled", {"Base Color": rgb(c), "Roughness": .6, "Sheen Weight": .2, "Normal": bump(N, noise(N, attr(N, "rest"), 160, 2), .15, .004)}); m = N.done(N.n("MixShader", {0: .35, 1: d.outputs[0], 2: N.n("BsdfTranslucent", {"Color": rgb(c, 1.2)}).outputs[0]}))
    o = mesh("flag", v, f, m, None, g); _made.setdefault("flags", []).append((o, w, h, pole, t)); return g


def flag_points(w, h, pole, t, nx=40, nz=22):
    z, x = [q.ravel() for q in np.meshgrid(np.arange(nz + 1) / nz, np.arange(nx + 1) / nx, indexing="ij")]; k = w / .98; ph = x * 9.0 - t * 7 + z * 1.5
    return np.stack([.02 + x * w * .95, (x ** .8 * .13 * np.sin(ph) + .04 * x * np.sin(ph * 1.7 + 1 + z * 2)) * k, pole - .04 - h + z * h - .13 * x * x * w + .02 * k * x * np.sin(ph * .8)], 1)


def wave_flags(t):   # call it for every new frame, t in seconds
    for o, w, h, pole, t0 in _made.get("flags", []): o.data.vertices.foreach_set("co", flag_points(w, h, pole, t + t0).astype(np.float32).ravel()); o.data.update()


def slit(R, a, z, h=.42, w=.075, parent=None):   # arrow slit in the shape of a cross, on a round tower
    g = empty((R * math.cos(a), R * math.sin(a), z), (0, 0, a + PI / 2), parent); m = K.mat("#0b0a09", .9); fr = stone_mat()
    for s, l in (((w, .05, h), (0, .003, 0)), ((w * 2.7, .05, w * 1.0), (0, .003, h * .12))): box(s, m, l, parent=g, bev=.004)
    for s in (-1, 1): stone_piece((.07, .07, h * .36), (s * (w / 2 + .037), -.004, h * .34), g); stone_piece((.07, .07, h * .40), (s * (w / 2 + .037), -.004, -h * .24), g)
    stone_piece((w + .24, .08, .08), (0, -.006, h / 2 + .045), g); stone_piece((w + .24, .08, .07), (0, -.006, -h / 2 - .035), g); return g


def stone_piece(size, loc, parent=None, e=(0, 0, 0), c="#cfc6b2", bev=.012):
    o = box(size, stone_mat(), loc, e, parent, bev); n = len(o.data.vertices); a = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile((*col(c), 1), (n, 1)).astype(np.float32).ravel()); return o


def tower(loc=(0, 0, 0), r=.75, h=3.7, seed=0, merlons=None, parent=None, slits=((-1.9, 2.75), (-1.2, 2.1)), hoops=(1.15, 2.35)):
    """Round tower built on an old grain silo: laid stone, two steel hoops of the silo still showing, overhanging battlements. h = floor of the battlements."""
    merlons = merlons or max(6, round(r * 12)); g = empty(loc, parent=parent); rnd = np.random.RandomState(seed + 40); K.cyl(r - .02, h, K.mat("#4a4338", .95), parent=g); put = lambda u, z, o: np.array([(r + o) * math.cos(u), (r + o) * math.sin(u), z])
    zs = [0]
    while zs[-1] < h - .05: zs.append(min(zs[-1] + rnd.uniform(.15, .21), h))
    stones(put, (0, 2 * PI, int(2 * PI * r / .27)), zs, seed=seed).parent = g
    for z in hoops: lathe([(r + .012, z - .035), (r + .03, z - .03), (r + .03, z + .03), (r + .012, z + .035)], iron_mat("#5e6266", .8, .45), parent=g, n=64)
    for a, z in slits: slit(r, a, z, parent=g)
    n = int(2 * PI * r / .19); parts = []; c = pal(STONE); W = 2 * PI / n
    for i in range(n): parts.append(round_block(r - .05, r + .13, i * W + W * .2, i * W + W * .72, h - .17, h, c[rnd.randint(len(c))] * rnd.uniform(.85, 1.05), n=3, bev=.02))   # stones that carry the overhang
    parts.append(round_block(.05, r + .10, 0, 2 * PI, h, h + .05, c[1], n=49)); R = r + .15; k = int(2 * PI * R / .30)
    for j in range(2):
        for i in range(k): a = (i + j * .5 + rnd.uniform(-.04, .04)) * 2 * PI / k; parts.append(round_block(R - .15, R + rnd.uniform(-.004, .008), a, a + 2 * PI / k - .020, h + j * .13, h + j * .13 + .121, c[rnd.randint(len(c))] * rnd.uniform(.70, 1.10), n=4, bev=.014))
    parts.append(round_block(R - .14, R - .022, 0, 2 * PI, h, h + .258, pal(['#4a4338'])[0], n=49, bev=.002))
    W = 2 * PI / merlons; z = h + .26
    for i in range(merlons):
        a = i * W + .2; b = a + W * .56
        for q in range(2): parts.append(round_block(R - .15, R + rnd.uniform(-.004, .008), a, (a + b) / 2 - .006 if q else a + (b - a) * .62, z, z + .15, c[rnd.randint(len(c))] * rnd.uniform(.70, 1.10), n=3, bev=.014) if q == 9 else round_block(R - .15, R + rnd.uniform(-.004, .008), a if q == 0 else a + (b - a) * .55 + .012, a + (b - a) * .55 if q == 0 else b, z, z + .15, c[rnd.randint(len(c))] * rnd.uniform(.70, 1.10), n=3, bev=.014))
        parts.append(round_block(R - .15, R + rnd.uniform(-.004, .008), a, b, z + .154, z + .29, c[rnd.randint(len(c))] * rnd.uniform(.9, 1.12), n=5, bev=.014)); parts.append(round_block(R - .18, R + .035, a - .03, b + .03, z + .294, z + .35, c[2] * 1.05, n=5, bev=.016))
    bpy.context.view_layer.update(); join(parts, "battlements").parent = g; return g


def stone_wall(x0, x1, h, y=0.0, d=.30, seed=1, merlon=.30, parent=None):   # straight rampart with battlements
    g = empty((0, y, 0), parent=parent); rnd = np.random.RandomState(seed + 70); box((x1 - x0, d - .03, h), K.mat("#4a4338", .95), ((x0 + x1) / 2, d / 2, h / 2), parent=g, bev=0); zs = list(np.linspace(0, h, max(2, round(h / .18)) + 1))
    stones(lambda u, z, o: np.array([u, -o, z]), (x0, x1, max(1, round((x1 - x0) / .27))), zs, seed=seed, half_bond=False).parent = g; n = max(1, round((x1 - x0) / (merlon * 1.75))); w = (x1 - x0) / n; c = STONE
    stone_piece((x1 - x0 + .02, d + .07, .06), ((x0 + x1) / 2, d / 2 - .01, h + .03), g)
    for i in range(n): x = x0 + (i + .5) * w; stone_piece((merlon, d * .8, .22), (x, d / 2, h + .17), g, c=c[rnd.randint(len(c))]); stone_piece((merlon + .06, d * .8 + .06, .055), (x, d / 2, h + .305), g, c="#d8cfbb")
    return g


def lit_window(w=.8, h=.75, loc=(0, 0, 0), parent=None, power=5.0, diamonds=.105, curtains="#b3202c"):
    """Leaded window with a warm room behind it: a real hollow, so it stays deep when the camera moves."""
    g = empty(loc, parent=parent); d = .28; N = Nodes("room"); v = attr(N, "rest"); x, y, z = N.n("SeparateXYZ", {0: v}).outputs; f = N.math("SQRT", N.math("ADD", N.math("POWER", N.math("DIVIDE", x, w * .62), 2.0), N.math("POWER", N.math("DIVIDE", N.math("ADD", z, -h * .12), h * .62), 2.0)))
    c = ramp(N, f, [(0, "#ffd890"), (.35, "#ffa63a"), (.75, "#ea7420"), (1.0, "#9a3c10")]); room = N.done(N.n("Emission", {"Color": c, "Strength": power}))
    mesh("room", [(-w / 2, d, -h / 2), (w / 2, d, -h / 2), (w / 2, d, h / 2), (-w / 2, d, h / 2)], [(0, 1, 2, 3)], room, None, g)
    for a, b in (((-w / 2, -h / 2), (-w / 2, h / 2)), ((w / 2, h / 2), (w / 2, -h / 2)), ((-w / 2, h / 2), (w / 2, h / 2)), ((w / 2, -h / 2), (-w / 2, -h / 2))): mesh("side", [(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], d, b[1]), (a[0], d, a[1])], [(0, 1, 2, 3)], glow_mat("#d9771f", power * .30), None, g)
    if curtains:
        for s in (-1, 1):
            q = []; n = 24
            for j in range(7):
                for i in range(n + 1): u = i / n; t = j / 6; wd = w * lerp(.24, .12, math.sin(t * PI * .8)); q.append((s * (w / 2 - u * wd), .10 + .022 * math.sin(u * 21), h / 2 - t * h))
            Nc = Nodes("curtain"); e = Nc.n("Emission", {"Color": rgb(curtains), "Strength": power * .16}); m = Nc.done(Nc.n("AddShader", {0: e.outputs[0], 1: Nc.n("BsdfDiffuse", {"Color": rgb(curtains)}).outputs[0]}))
            mesh("curtain", q, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(6) for i in range(n)], m, None, g)
    lead = iron_mat("#2b2a28", .1, .5); P = []; dz = diamonds * 1.35; k = int((w / diamonds + h / dz)) + 2
    for s in (-1, 1):   # diamond lead lines, cut off at the edge of the window
        for i in range(-k, k + 1):
            pts = [(u, i * dz + s * u * dz / diamonds) for u in np.linspace(-w / 2, w / 2, 120)]; pts = [p for p in pts if abs(p[1]) <= h / 2]
            if len(pts) > 2: P.append(([(pts[0][0], .012, pts[0][1]), (pts[-1][0], .012, pts[-1][1])], .0052, "#222222"))
    tubes(P, lead, 5, g); G = Nodes("pane"); gl = G.n("BsdfGlossy", {"Color": (.9, .95, 1, 1), "Roughness": .04, "Normal": bump(G, noise(G, attr(G, "rest"), 9, 2), .35, .01)}); fr = G.math("MULTIPLY", G.n("Fresnel", {"IOR": 1.35}).outputs[0], .8)
    mesh("pane", [(-w / 2, .02, -h / 2), (w / 2, .02, -h / 2), (w / 2, .02, h / 2), (-w / 2, .02, h / 2)], [(0, 1, 2, 3)], G.done(G.n("MixShader", {0: fr, 1: G.n("BsdfTransparent").outputs[0], 2: gl.outputs[0]})), None, g)
    t = timber_mat(); b = .075
    for s in (-1, 1): box((h + 2 * b, .10, b), t, (s * (w / 2 + b / 2), -.01, 0), (0, PI / 2, 0), g, .010); box((w + 3.2 * b, .12, b), t, (0, -.02, s * (h / 2 + b / 2)), parent=g, bev=.010)
    box((h, .06, .042), t, (0, .0, 0), (0, PI / 2, 0), g, .008); return g


def beam(a, b, w=.10, y=0.0, d=.07, parent=None, seed=0):   # oak beam between two points of a front (x, z)
    a, b = V(a), V(b); l = np.linalg.norm(b - a); return box((l, d, w * (1 + .10 * math.sin(seed * 7.3))), timber_mat(), ((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2), (0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0), parent, .012)


def tudor(x0=-1.0, x1=1.0, floor=1.95, eave=2.75, peak=3.75, depth=2.2, parent=None, window=(-.35, 1.32, .84, .86), upper=True, power=5.0):
    """Mock Tudor house front in the plane y = 0: brick below, dark timber and pale plaster above, steep tiled gable. window: (x, z, width, height) of the lit one."""
    g = empty(parent=parent); wx, wz, ww, wh = window; a, b, c, d = wx - ww / 2, wx + ww / 2, wz - wh / 2, wz + wh / 2; q = []; f = []
    for X0, X1, Z0, Z1 in ((x0, a, 0, floor), (b, x1, 0, floor), (a, b, 0, c), (a, b, d, floor)): n = len(q); q += [(X0, 0, Z0), (X1, 0, Z0), (X1, 0, Z1), (X0, 0, Z1)]; f.append((n, n + 1, n + 2, n + 3))
    mesh("brick", q, f, brick_mat(), None, g); box((x1 - x0, .05, floor), K.mat("#2a1c14", .9), ((x0 + x1) / 2, .45, floor / 2), parent=g, bev=0); lit_window(ww, wh, (wx, .02, wz), g, power)
    y = -.10; xm = (x0 + x1) / 2; hw = (x1 - x0) / 2; mesh("plaster", [(x0, y, floor), (x1, y, floor), (x1, y, eave), (xm, y, peak), (x0, y, eave)], [(0, 1, 2, 3, 4)], plaster_mat(), None, g); Y = y - .015; T = lambda *k, **kw: beam(*k, y=Y, parent=g, **kw)
    mesh("under", [(x0, y, floor), (x1, y, floor), (x1, .05, floor), (x0, .05, floor)], [(0, 1, 2, 3)], K.mat("#2a1c14", .9), None, g); sl = (peak - eave) / hw; T((x0, floor + .05), (x1, floor + .05), .13, d=.12); T((x0, eave), (x1, eave), .11, d=.09)
    for i in range(6): box((.16, .09, .09), timber_mat(), (x0 + (i + .5) * (x1 - x0) / 6, -.06, floor - .045), (0, 0, PI / 2), g, .01)
    for i, u in enumerate(np.linspace(x0 + .05, x1 - .05, 6)): T((u, floor + .1), (u, eave - .05), .075, seed=i)
    for i, u in enumerate((-.62, -.22, .22, .62)): T((xm + u * hw, eave + .05), (xm + u * hw, peak - abs(u) * hw * sl - .08), .065, seed=i + 9)
    for s in (-1, 1): T((xm + s * hw * .95, eave - .06), (xm + s * hw * .62, floor + .12), .06, seed=s); T((xm + s * hw * .20, eave + .06), (xm + s * hw * .55, eave + .06 + hw * .30 * sl), .055, seed=s + 5)
    T((xm - hw * .52, eave + hw * .42 * sl), (xm + hw * .52, eave + hw * .42 * sl), .07)
    if upper: lit_window(.50, min(.42, eave - floor - .26), (xm, y - .005, (floor + eave) / 2 + .005), g, power * .8, .085, None)
    L = math.hypot(hw + .14, (hw + .14) * sl); ang = math.atan(sl); VV, FF, CC = [], [], []; r = np.random.RandomState(4); cc = pal(["#8a4a30", "#a35a38", "#74402c", "#93603f", "#6b4534"]); n = 0; rows, cols_ = int(L / .10), int(depth / .13)
    for s in (-1, 1):   # roof tiles, each a little loose
        up = np.array([-s * math.cos(ang), 0, math.sin(ang)]); no = np.array([s * math.sin(ang), 0, math.cos(ang)]); o = np.array([xm + s * (hw + .14), -.24, eave - .14 * sl + .03])
        for i in range(rows + 1):
            for j in range(cols_):
                p = o + up * i * .10 + V(0, 1, 0) * (j + (i % 2) * .5) * .13; k = r.normal() * .004; t0, t1 = .030 + k, .012; w = .125
                P = [p + no * t0, p + V(0, w, 0) + no * (t0 + r.normal() * .003), p + V(0, w, 0) + up * .13 + no * t1, p + up * .13 + no * t1]; VV += P + [x - no * .018 for x in P]; FF += [[n + e for e in f_] for f_ in ((0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (7, 4, 0, 3))]; CC += [cc[r.randint(5)] * r.uniform(.75, 1.2)] * 8; n += 8
        box((L + .06, .05, .13), timber_mat(), tuple(o + up * L / 2 + no * -.045 + V(0, -.02, 0)), (0, -math.atan2(up[2], up[0]), 0), g, .012)
    mesh("tiles", np.array(VV), np.array(FF, np.int32), roof_mat(), np.array(CC), g, smooth=False)
    box((.17, .10, .20), timber_mat(), (xm, -.265, peak - .035), parent=g, bev=.012)
    for j in range(int(depth / .24)): lathe([(.055, 0), (.06, .02), (.055, .235)], roof_mat(), (xm, -.24 + j * .24, peak + .055), (-PI / 2, 0, 0), g, 14)
    return g


def bay(x, z, w=1.0, h=.76, y=-.46, power=5.0, parent=None):   # bay window that stands out from the front: brick down to the ground, brick sides, stone lid
    g = empty((x, y, z), parent=parent); lit_window(w, h, (0, 0, 0), g, power); m = brick_mat(); e = .30; W = w + 2 * e + .14; d = -y; top = h / 2 + .27; sill = -h / 2 - .07
    for a in ((w / 2 + e / 2 + .07, sill, e, top - sill), (-w / 2 - e / 2 - .07, sill, e, top - sill), (0, h / 2 + .07, w + .2, .2), (0, -z - .05, W, z + .05 + sill)): box((a[2], .10, a[3]), m, (a[0], .06, a[1] + a[3] / 2), parent=g, bev=.004)
    for s in (-1, 1): box((.08, d, z + top), m, (s * (W / 2 - .042), d / 2 + .02, (top - z) / 2), parent=g, bev=.004)
    st = stone_mat(); box((W + .12, d + .10, .09), st, (0, d / 2 - .04, top + .045), parent=g, bev=.015); box((W + .08, .10, .13), st, (0, .0, -z + .065), parent=g, bev=.02); return g


def chimney(loc, h=1.3, parent=None):
    g = empty(loc, parent=parent); box((.34, .34, h), brick_mat(), (0, 0, h / 2), parent=g, bev=.006); box((.42, .42, .07), brick_mat(), (0, 0, h - .10), parent=g, bev=.008); box((.46, .46, .05), brick_mat(), (0, 0, h), parent=g, bev=.008)
    for x in (-.085, .085): lathe([(.05, 0), (.062, .02), (.05, .05), (.045, .2), (.058, .21), (.058, .24), (.04, .24), (.04, .1)], vinyl("#b5562f", .8, 0), (x, 0, h + .02), parent=g, n=20)
    return g


def cannon(loc=(0, 0, 0), e=(0, 0, 0), size=1.0, wheels=True, parent=None, tuft=False):
    """Small black cannon. The barrel points to -y, loc is the middle of the barrel."""
    g = empty(loc, e, parent, size); g.name = "cannon"; m = iron_mat("#0d0e10", .10, .30)
    lathe([(.001, -.40), (.035, -.395), (.045, -.37), (.03, -.345), (.045, -.33), (.10, -.31), (.118, -.28), (.118, -.25), (.105, -.24), (.108, -.05), (.12, -.04), (.12, -.005), (.10, .005), (.088, .30), (.098, .31), (.098, .34), (.085, .35), (.082, .42), (.108, .455), (.112, .49), (.095, .505), (.062, .505), (.058, .48), (.056, .2), (.001, .2)], m, (0, 0, 0), (PI / 2, 0, 0), g, 40)
    if tuft:   # straw that got stuck on it
        r = np.random.RandomState(3); n = 60; a = r.normal(size=n) * .7; y = -.12 - r.rand(n) * .10; P = np.c_[np.sin(a) * .115, y, np.cos(a) * .115 - .02]; D = np.c_[np.sin(a) * .9 + r.normal(size=n) * .3, r.normal(size=n) * .5, -np.abs(np.sin(a)) - .1]; strands(P, D, np.tile(-Z3, (n, 1)), r.uniform(.12, .24, n), r.uniform(.0025, .004, n), straw_colours(r, n), straw_mat(), .02, rings=5, parent=g, name="tuft")
    if wheels:
        w = timber_mat("#5a1512", "#a5302a")
        for s in (-1, 1):
            q = empty((s * .17, .03, -.10), (0, PI / 2, 0), g); lathe([(.16, -.025), (.2, -.025), (.2, .025), (.16, .025), (.16, -.025)], iron_mat("#0d0e10", .15, .35), parent=q, n=36); K.cyl(.045, .07, iron_mat("#0d0e10"), (0, 0, -.035), parent=q, n=20)
            for k in range(4): box((.34, .03, .025), w, (0, 0, 0), (0, 0, k * PI / 4), q, .006)
        box((.22, .55, .09), w, (0, .12, -.13), (-.10, 0, 0), g, .015)
    return g


def castle(loc=(0, 0, 0), x=(-1.55, 1.55), r=.72, h=(2.42, 2.52), wings=(1.6, 1.2), wing_h=1.95, window=(-.42, 1.40, .84, .80), flags=(1,), t=0.0, parent=None, power=5.0, floor=1.88, eave=2.28, peak=2.92, pole=1.46, flag_size=(.98, .56), flag_c="#c40a14", stack=True):
    """The whole house: Tudor front between two round towers, ramparts left and right. x, h: place and height of the two towers. wings: length of the ramparts, 0 = none."""
    g = empty(loc, parent=parent); tudor(x[0] + r * .72, x[1] - r * .72, parent=g, window=window, power=power, floor=floor, eave=eave, peak=peak)
    for i in (0, 1): tower((x[i], .30, 0), r, h[i], seed=i * 3, parent=g, slits=((-1.95, h[i] - .52), (-1.05, h[i] - 1.2)))
    for i in flags: flag((x[i] - .10, .10, h[i]), t=t + i * .7, parent=g, turn=PI - .12, pole=pole, w=flag_size[0], h=flag_size[1], c=flag_c)
    if wings[0]: stone_wall(x[0] - r - wings[0], x[0] - r * .9, wing_h, .25, parent=g)
    if wings[1]: stone_wall(x[1] + r * .9, x[1] + r + wings[1], wing_h, .25, seed=5, parent=g)
    if stack: chimney((-.40, 1.0, peak - .85) if stack is True else stack, 1.22, g)
    return g


# ================================================================ yard
def ground_z(x, y): x, y = np.asarray(x, float), np.asarray(y, float); far = np.clip((np.hypot(x, y + 2) - 9) / 40, 0, 1); return .022 * np.sin(x * 1.3 + .6) * np.cos(y * 1.1) + .012 * np.sin(x * 3.1 + y * 2.3) + far ** 1.3 * (2.6 + 1.3 * np.sin(x * .05 + 1.0) + 1.0 * np.sin(y * .04 + x * .02))


@memo
def ground_mat():
    N = Nodes("ground"); v = attr(N, "rest"); a, b, c = noise(N, v, .9, 4), noise(N, v, 11, 5), noise(N, v, 70, 4); k = mix(N, a, rgb("#4a6f28"), rgb("#73923f")); k = mix(N, ramp(N, noise(N, v, .16, 5), [(.42, 0.0), (.62, .75)]), k, rgb("#9c9a4e")); k = tint(N, k, b, .6, 1.35); k = tint(N, k, c, .55, 1.45)
    k = dull(N, mix(N, ramp(N, b, [(.62, 0.0), (.72, .55)]), k, rgb("#7a6236")))   # bare earth between the grass
    return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .95, "Specular IOR Level": .1, "Normal": bump(N, N.math("ADD", b, c), .8, .03)}))


GRASS = ["#5c8528", "#719a32", "#87a840", "#4c7424", "#9cb152", "#bdb066"]


def blades(P, A, L, W, lean, C, m, name="blades", rings=4):
    """Flat blades of grass, two points per ring. P foot, A direction they lean to (radians), L length, W half width, lean 0 = upright to 1, C colour."""
    n = len(P); t = np.linspace(0, 1, rings)[None, :]; d = np.stack([np.cos(A), np.sin(A), A * 0], 1); q = np.stack([-np.sin(A), np.cos(A), A * 0], 1); g = (lean[:, None] * t ** 1.8) * L[:, None]; z = L[:, None] * t * (1 - .35 * lean[:, None] * t)
    c = P[:, None] + d[:, None] * g[..., None] + Z3 * z[..., None]; w = W[:, None] * np.clip(1.05 - t ** 2.2, .06, 1); v = np.stack([c - q[:, None] * w[..., None], c + q[:, None] * w[..., None]], 2).reshape(-1, 3); i = np.arange(rings - 1)[None] * 2 + np.arange(n)[:, None] * rings * 2; i = i.reshape(-1)
    k = np.clip(.40 + z / .085, .40, 1.12); cc = (C[:, None] * k[..., None])[:, :, None].repeat(2, 2).reshape(-1, 3); return mesh(name, v, np.stack([i, i + 1, i + 3, i + 2], 1).astype(np.int32), m, cc)


TILE = .5


@memo
def grass_patterns(k=5, density=15000):   # square pieces of lawn that lie side by side: far quicker to render than tufts that overlap
    out = []
    for s in range(k):
        r = np.random.RandomState(s + 60); n = int(density * TILE ** 2 * QUAL["grass"]); h = (TILE + .05) / 2; P = np.c_[r.uniform(-h, h, (n, 2)), np.zeros(n)]; hump = .5 + .5 * K.wob(P + [s * 3.0, 0, 0], .11, s)
        c = pal(GRASS)[r.choice(6, n, p=[.24, .26, .2, .16, .09, .05])] * (r.uniform(.72, 1.2, n) * (.86 + .22 * hump))[:, None]; L = r.uniform(.045, .11, n) * (.72 + .55 * hump); out.append(hide(blades(P, r.uniform(0, 2 * PI, n) * .7 + .8 * hump, L, r.uniform(.0018, .0034, n), r.uniform(.05, .75, n) ** 1.3, c, leaf_mat(through=.38, vary=(.96, 1.04)), "lawn")))
    return out


def flower_patterns(k=3):   # daisies and buttercups
    out = []
    for s in range(k):
        P = [([(0, 0, 0), (.01, .004, .06), (.012, .01, .105)], .0022, "#5d8a22")]; c = (.012, .01, .108); yellow = s == 2
        if not yellow: P += [([c, (c[0] + .017 * math.cos(a), c[1] + .017 * math.sin(a), c[2] + .003)], .0042, "#fbfaf2") for a in np.arange(11) * 2 * PI / 11]
        else: P += [([c, (c[0] + .008 * math.cos(a), c[1] + .008 * math.sin(a), c[2] + .003), (c[0] + .015 * math.cos(a), c[1] + .015 * math.sin(a), c[2] + .011)], [.003, .008, .005], "#f8cf1c") for a in np.arange(5) * 2 * PI / 5]
        P.append(([(c[0], c[1], c[2] - .002), (c[0], c[1], c[2] + .005)], .0055 if yellow else .0075, "#eeb412")); out.append(hide(tubes(P, vinyl(None, .6, 0), 6)))
    return out


def grass(cam=(0, -6), near=.9, far=13.0, angle=36, aim=PI / 2, seed=8, holes=(), flowers=60, size=1.0, clear=()):
    """Lawn where the camera looks. clear: (x, y, radius) places without flowers, where something lies on the lawn. aim: direction of the camera in the ground plane, angle: half the width in degrees. holes: (x from, x to, y from, y to) without grass."""
    r = np.random.RandomState(seed); P = []
    for t, lo, hi in ((TILE * size, near, 6.5), (TILE * size * 2, 6.5, min(far, 13.0)), (TILE * size * 4, 13.0, far)):   # far: up to about 40, or the field behind looks like plastic
        if hi <= lo: continue
        k = np.arange(-int(max(18, far + 3) / t), int(max(18, far + 3) / t)) * t; x, y = [q.ravel() for q in np.meshgrid(k + t / 2, k + t / 2)]; d = np.hypot(x - cam[0], y - cam[1]); a = (np.degrees(np.arctan2(y - cam[1], x - cam[0]) - aim) + 180) % 360 - 180; ok = (d > lo - t * .3) & (d < hi + t * .3) & ((np.abs(a) < angle) | (d < t * 1.5))
        for x0, x1, y0, y1 in holes: ok &= ~((x > x0) & (x < x1) & (y > y0) & (y < y1))
        P.append(np.c_[x, y, x * 0 + t / TILE][ok])
    P = np.concatenate(P); n = len(P); e = .05; x, y, s = P.T; gx = (ground_z(x + e, y) - ground_z(x - e, y)) / (2 * e); gy = (ground_z(x, y + e) - ground_z(x, y - e)) / (2 * e); q = r.randint(0, 4, n) * 0; rt = [Matrix(np.stack([unit((1, 0, a)), unit(np.cross(unit((-a, -b, 1)), unit((1, 0, a)))), unit((-a, -b, 1))], 1).tolist()) @ Matrix.Rotation(w * PI / 2, 3, "Z") for a, b, w in zip(gx, gy, q)]
    o = scatter(grass_patterns(), np.c_[x, y, ground_z(x, y) - .004], np.array([tuple(m.to_euler()) for m in rt]), np.c_[s, s, np.minimum(s, 1.4)], r.randint(0, 5, n), name="grass")
    if flowers:
        d = near * 1.3 * (8 / near) ** r.rand(flowers); a = aim + np.radians(r.uniform(-angle * .6, angle * .6, flowers)); x, y = cam[0] + d * np.cos(a), cam[1] + d * np.sin(a)
        for x0, x1, y0, y1 in holes: k = ~((x > x0) & (x < x1) & (y > y0) & (y < y1)); x, y = x[k], y[k]
        for x0, y0, q in clear: k = np.hypot(x - x0, y - y0) > q; x, y = x[k], y[k]
        n = len(x); scatter(flower_patterns(), np.c_[x, y, ground_z(x, y)], np.c_[r.normal(size=(n, 2)) * .15, r.uniform(0, 6.28, n)], r.uniform(.8, 1.2, n), r.choice(3, n, p=[.5, .3, .2]), name="flowers")
    return o


@memo
def bush_patterns(k=3, leaves=2600, cols=("#2f5a1c", "#477a26", "#628f30", "#7ea63f", "#24481a")):
    out = []
    for s in range(k):
        r = np.random.RandomState(s + 90); n = int(leaves * max(.4, QUAL["grass"])); q = r.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; lump = 1 + .22 * K.wob(q, .45, s); p = q * (lump * r.uniform(.78, 1.04, n))[:, None] * .5
        d = np.cross(q, r.normal(size=(n, 3))) + q * .25; o = strands(p, d, -q, r.uniform(.045, .085, n), r.uniform(.016, .026, n), pal(cols)[r.choice(5, n, p=[.28, .3, .2, .1, .12])] * r.uniform(.8, 1.2, (n, 1)), leaf_mat(), .012, rings=4, seg=3, tip=.35, flat=.12, name="bush")
        c = K.ball(.40, K.mat("#1c3510", .95), n=20); bpy.context.view_layer.update(); out.append(hide(join([o, c], "bush")))
    return out


def tree(loc, h=4.0, w=3.0, seed=0, parts=None):   # returns the crown points so that all trees can share one scatter
    r = np.random.RandomState(seed); tubes([([(loc[0], loc[1], loc[2] - .3), (loc[0] + .05, loc[1], loc[2] + h * .3), (loc[0], loc[1], loc[2] + h * .75)], [.05 * h, .04 * h, .02 * h], "#5b4631")], timber_mat("#3a2c1e", "#7a6248"), 10)
    n = 90; q = r.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; q *= (r.rand(n) ** .33)[:, None] * (1 + .22 * K.wob(q, .8, seed))[:, None]; return [(loc[0] + x * w / 2 * (1.12 - .25 * z), loc[1] + y * w / 2, loc[2] + h * .64 + z * h * .33, r.uniform(.13, .27) * w) for x, y, z in q]   # many small boughs of uneven size, not a few big balls


@memo
def hedge_patterns(k=4, leaves=5200, cols=("#2f5a1c", "#477a26", "#628f30", "#7ea63f", "#24481a")):
    """A metre of field hedge, 1 high: cut flat once and grown out since, closed at both ends so that the pieces run into each other without a gap."""
    out = []; half = np.array([.62, .36, .50])
    for s in range(k):
        r = np.random.RandomState(s + 130); n = int(leaves * max(.4, QUAL["grass"])); a = np.array([half[1] * half[2] * .5, half[0] * half[2], half[0] * half[1]]); ax = r.choice(3, n, p=a / a.sum()); sg = np.where(ax == 2, 1, r.choice([-1, 1], n)); q = r.uniform(-1, 1, (n, 3)); q[np.arange(n), ax] = sg; p = q * half
        c = np.clip(p, -(half - .16), half - .16); c[:, 2] = np.minimum(c[:, 2], half[2] - .16); c[p[:, 2] < 0, 2] = p[p[:, 2] < 0, 2]; nn = p - c; nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-6; p = c + nn * .16; p += nn * (.085 * K.wob(p * [1, 1, 1] + s * 5.0, .22, s) + .05 * K.wob(p + s, .09, s + 3) + r.uniform(-.05, .015, n))[:, None]
        wild = r.rand(n) < .05; p[wild] += nn[wild] * r.uniform(.03, .13, (wild.sum(), 1)); d = np.cross(nn, r.normal(size=(n, 3))) + nn * .35 + [0, 0, .25]; o = strands(p, d, -nn, r.uniform(.035, .070, n), r.uniform(.012, .021, n), pal(cols)[r.choice(5, n, p=[.28, .3, .2, .1, .12])] * r.uniform(.8, 1.2, (n, 1)), leaf_mat(vary=(.90, 1.10)), .012, rings=4, seg=3, tip=.35, flat=.12, name="hedge")
        co = box((1.22, .56, .90), K.mat("#16290d", .95), (0, 0, -.05), bev=.10); bpy.context.view_layer.update(); out.append(hide(join([o, co], "hedge")))
    return out


def countryside(hedge=((3.2, 3.5), (16, 8.5)), hedge_h=1.25, trees=((9, 17, 5.5, 5.0), (14, 21, 6.5, 6.0), (4.2, 24, 6, 6)), seed=3):
    """Field, hedge and trees behind the yard. hedge: corner points on the ground. trees: (x, y, height, width)."""
    r = np.random.RandomState(seed); P, Q, R, S = [], [], [], []
    for (x0, y0), (x1, y1) in zip(hedge[:-1], hedge[1:]):
        l = math.hypot(x1 - x0, y1 - y0); n = max(1, round(l / .95)); a = math.atan2(y1 - y0, x1 - x0)
        for i in range(n): t = (i + .5) / n; x, y = lerp(x0, x1, t) + r.normal() * .03, lerp(y0, y1, t) + r.normal() * .04; h = hedge_h * r.uniform(.90, 1.10); Q.append((x, y, float(ground_z(x, y)) + h * .48)); R.append((0, 0, a + r.normal() * .05 + (PI if r.rand() < .5 else 0))); S.append((l / n / .95, r.uniform(.9, 1.15), h))
    if Q: scatter(hedge_patterns(), np.array(Q), np.array(R), np.array(S), r.randint(0, 4, len(Q)), name="hedge")
    for i, (x, y, h, w) in enumerate(trees): P += tree((x, y, float(ground_z(x, y))), h, w, i)
    if not P: return
    P = np.array(P); scatter(bush_patterns(), P[:, :3], r.uniform(0, 6.28, (len(P), 3)), P[:, 3], name="bushes")


def ground(): 
    a = np.unique(np.concatenate([np.linspace(-8, 8, 90), np.sign(np.linspace(-1, 1, 81)) * np.abs(np.linspace(-1, 1, 81)) ** 2.2 * 120])); X, Y = np.meshgrid(a, a, indexing="ij"); n = len(a); v = np.stack([X, Y, ground_z(X, Y)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"); k = (i * n + j).ravel()
    return mesh("ground", v, np.stack([k, k + n, k + n + 1, k + 1], 1).astype(np.int32), ground_mat())


def sky(sun=(-.72, -.68, .95), power=4.6, fill=1.0, warm="#fff0d6", clouds=None, seed=3, turn=0.0, zoom=1.0, blue=("#a9cdec", "#5796d8", "#2c69b8"), size=.6):
    """Sun lamp and sky. sun: direction towards the sun. turn, zoom: which part of the clouds is in the picture. fill: how light the shadows are."""
    l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = power, col(warm), math.radians(size); o = link(bpy.data.objects.new("sun", l)); o.rotation_euler = Vector(sun).to_track_quat("Z", "Y").to_euler()
    w = bpy.context.scene.world; t = w.node_tree; t.nodes.clear(); N = Nodes.__new__(Nodes); N.t = t; d = N.n("VectorMath", {0: N.n("TexCoord").outputs["Generated"]}, operation="NORMALIZE").outputs[0]; x, y, z = N.n("SeparateXYZ", {0: d}).outputs
    im = bpy.data.images.load(str(cloud_plate(clouds, seed) if clouds else cloud_plate(seed=seed)), check_existing=True); az = N.math("ARCTAN2", x, y); el = N.math("ARCSINE", z); span = math.radians(50) / zoom
    uv = N.n("CombineXYZ", {0: N.math("ADD", N.math("DIVIDE", az, span), .5 + turn), 1: N.math("DIVIDE", el, span)}).outputs[0]; tx = N.n("TexImage", {"Vector": uv}, image=im, extension="REPEAT", interpolation="Cubic")
    base = ramp(N, z, [(0.0, blue[0]), (.22, blue[1]), (.62, blue[2])]); seen = mix(N, N.math("MULTIPLY", N.n("MapRange", {0: tx.outputs[1], 1: .14, 2: .92}, clamp=True).outputs[0], N.n("MapRange", {0: el, 1: .0, 2: .10}, clamp=True).outputs[0]), base, tx.outputs[0]); hz = ramp(N, z, [(0.0, "#e8edf0"), (.09, "#ffffff")])
    light = ramp(N, z, [(-.0, "#8f9a74"), (.02, "#d9e6ee"), (.5, "#7fb0e6"), (1.0, "#5d95dd")]); a = N.n("Background", {"Color": light, "Strength": fill}); b = N.n("Background", {"Color": seen, "Strength": 1.0}); m = N.n("MixShader", {0: N.n("LightPath").outputs[0], 1: a.outputs[0], 2: b.outputs[0]}); out = N.n("OutputWorld"); t.links.new(m.outputs[0], out.inputs[0]); return o


# ================================================================ farmer
SKIN, BLUSH, HAIR, DENIM, STITCH, BOOT = "#eda287", "#e4584c", "#5e2f16", "#2a4a7c", "#c9a05a", "#2a4a30"; GREY_HAIR = "#b9b5ab"


class Tube:
    """Sleeve or trouser leg that can be bent anew for every picture without building a new mesh."""
    def __init__(s, m, parent=None, n=30, seg=28): s.n, s.seg = n, seg; i = np.arange(n - 1)[:, None] * seg; j = np.arange(seg)[None]; f = np.stack([i + j, i + (j + 1) % seg, i + seg + (j + 1) % seg, i + seg + j], -1).reshape(-1, 4); s.o = mesh("tube", np.random.rand(n * seg, 3), f.astype(np.int32), m, None, parent)
    def set(s, pts, radii, side=(0, 0, 1)):
        P = bez(pts, s.n) if len(pts) != s.n else np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T[0], side); u /= np.linalg.norm(u); a = np.arange(s.seg) * 2 * PI / s.seg; rr = np.interp(np.linspace(0, 1, s.n), np.linspace(0, 1, len(radii)), radii); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; v, w = [], []
        for i in range(s.n): u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); q = np.cross(T[i], u); v.append(P[i] + rr[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * q)); w.append(np.stack([np.sin(a) * rr[0], -np.cos(a) * rr[0], a * 0 + l[i]], 1))
        s.o.data.vertices.foreach_set("co", np.concatenate(v).astype(np.float32).ravel()); s.o.data.attributes["rest"].data.foreach_set("vector", np.concatenate(w).astype(np.float32).ravel()); s.o.data.update(); return P, T


def elbow_path(a, b, c, n=30, soft=.42):
    """An arm from a over the elbow b to c: two straight bones and one rounded corner, n points evenly spaced. A curve through three points made a hose of it."""
    a, b, c = V(a), V(b), V(c); p, q = b + (a - b) * soft, b + (c - b) * soft; u = np.linspace(0, 1, 40)[:, None]; P = np.concatenate([a + (p - a) * u[:-1], p * (1 - u) ** 2 + 2 * b * u * (1 - u) + q * u ** 2, q + (c - q) * u[1:]]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; g = np.linspace(0, l[-1], n)
    return np.stack([np.interp(g, l, P[:, i]) for i in range(3)], 1)


def turn(yaw=0, nod=0, tilt=0): return np.array((Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(nod), 3, "X") @ Matrix.Rotation(math.radians(tilt), 3, "Y")))
def place(o, R, p): m = Matrix(np.asarray(R).tolist()).to_4x4(); m.translation = Vector([float(k) for k in p]); o.matrix_world = m


# ================================================================ arms and hands, the same for everybody
NAIL = "#f4b7a0"
GRIPS = {   # one line along the fingers, seen from the thumb side: knuckle, two joints, tip, as (y forward, z, minus = to the palm side) for a middle finger; how far they fan out; thumb: two joints and tip (x to the thumb side, y, z); own lines for single fingers (0 = beside the thumb)
    "open": ([(.112, 0), (.156, -.001), (.194, -.007), (.224, -.018)], 1.55, [(.084, .062, -.010), (.118, .098, -.012), (.142, .136, -.018)], {}),
    "flat": ([(.112, 0), (.156, 0), (.194, -.003), (.226, -.009)], 1.12, [(.082, .062, -.012), (.106, .100, -.014), (.112, .142, -.018)], {}),
    "hang": ([(.112, 0), (.154, -.012), (.182, -.038), (.194, -.070)], 1.06, [(.076, .064, -.022), (.088, .104, -.038), (.082, .142, -.054)], {0: [(.112, 0), (.156, -.007), (.189, -.027), (.207, -.056)]}),
    "grip": ([(.112, -.002), (.145, -.026), (.146, -.072), (.110, -.093)], 1.0, [(.074, .048, -.034), (.070, .068, -.092), (.040, .094, -.122)], {}),
    "hold": ([(.112, 0), (.157, -.016), (.181, -.054), (.177, -.094)], 1.16, [(.086, .054, -.030), (.102, .090, -.068), (.088, .124, -.100)], {}),
    "pinch": ([(.112, 0), (.153, -.020), (.158, -.062), (.132, -.086)], 1.05, [(.080, .066, -.036), (.076, .112, -.078), (.052, .152, -.096)], {0: [(.112, 0), (.160, -.010), (.189, -.044), (.187, -.082)], 1: [(.112, 0), (.158, -.016), (.176, -.056), (.160, -.090)]}),
    "poke": ([(.110, -.002), (.146, -.018), (.142, -.060), (.106, -.066)], 1.0, [(.078, .060, -.032), (.066, .096, -.074), (.026, .120, -.092)], {0: [(.108, .001), (.150, .004), (.188, .004), (.224, .003)]}),
    "fold": ([(.112, 0), (.150, -.018), (.176, -.050), (.182, -.088)], 1.04, [(.078, .068, -.004), (.094, .106, .006), (.092, .144, .010)], {})}
GRIPS["point"] = GRIPS["poke"]
FINGERS = ((.054, .92, .0182), (.018, 1.0, .0188), (-.018, .95, .0182), (-.053, .78, .0162))   # place across the palm, length, thickness


def hand(sg, grip, skin, m, h, parent=None, slim=1.0, nails=None):
    """Cartoon hand: fingers along +y, palm looks to -z, thumb on the side sg, wrist at 0. Four fingers of three bones each and a thumb with a ball of its own, darker furrows where two of them touch, pale nails. The wrist ends in a ball, wrist_tube() goes into it at any angle."""
    line, fan, th, own = GRIPS[grip]; c = Clay(skin); c.add(ell((0, .070, 0), (.070, .070, .036))); c.add(cap((sg * .036, .100, 0), (-sg * .036, .098, 0), .026), k=.02); c.add(cap((0, 0, 0), (0, .040, 0), .046 * slim, .045), k=.03); c.add(ell((sg * .040, .050, -.014), (.032, .044, .027), (0, 0, -sg * .35)), k=.018); c.add(ell((-sg * .040, .050, -.010), (.026, .044, .024)), k=.018)
    parts, tips = [], []
    for i, (x, l, r) in enumerate(FINGERS):
        q = np.array(own.get(i, line), float)
        if i not in own: q = q[0] + (q - q[0]) * (l if grip in ("open", "flat", "hang", "hold", "fold") else lerp(1, l, .35))
        k = np.linspace(0, 1, 4); X = sg * x * (1 + (fan - 1) * k) if not (grip in ("poke", "point", "pinch") and i == 0) else np.interp(k, [0, 1], [sg * x, sg * (.047 if grip == "pinch" else x)]); q[0, 0] -= .008 * (abs(x) > .05) * (i == 3); P = np.c_[X, q]; parts.append(K.path(list(P), [r * 1.05, r * 1.03, r, r * .92], .006)); tips.append((P[2], P[3], r * .92, V(0, 0, 1)))
    T = np.array([(sg * .038, .030, -.010)] + [(sg * a, b, d) for a, b, d in th]); thumb = K.path(list(T), [.029, .0255, .0225, .0200], .010)
    for q in parts: c.add(q, k=.0045)
    c.add(thumb, k=.006)
    def furrow(P): d = np.sort(np.stack([q.f(P) for q in parts + [thumb]]), 0); return np.where(P[:, 1] > .100, d[1] - d[0] - .0035, 1.0)
    c.tint(free(furrow, [-.2, .08, -.2], [.2, .3, .1]), "#bf6a50", .005, .62); o = c.mesh(m, h, None, "hand")
    # nails: thin shells that sit on the back of every last bone
    v, f, n = [], [], 0; a = np.arange(16) * 2 * PI / 16; rings = [(0, 1.0), (.45, .93), (.80, .60), (1.0, .0)]; pad = V(sg * .050, .172, -.092) if grip == "pinch" else V(0, .12, -.06)
    for j, (b, e, r, up) in enumerate(tips + [(T[2], T[3], .0200, None)]):
        d = unit(e - b); up = unit(np.cross(V(1, 0, 0), d)) if up is not None else unit((e - pad) - d * ((e - pad) @ d)) if grip in ("pinch", "grip", "hold", "poke", "point") else V(0, 0, 1); up = unit(up - d * (up @ d)); s_ = np.cross(d, up); w, l = r * .66, r * .74
        for u, z in rings:
            x, y = np.cos(a) * w * u, np.sin(a) * l * u; x, y = np.sign(x) * w * u * np.abs(np.cos(a)) ** .75, np.sign(y) * l * u * np.abs(np.sin(a)) ** .85; high = np.sqrt(np.maximum(r * r - x * x - np.maximum(0, y + .002) ** 2, 0)) + .0016 * (1 - u ** 4) - .0006 * (u == 1); v.append(e + d * (y[:, None] + .002) + s_ * x[:, None] + up * high[:, None])
        for q in range(3): i = np.arange(16); f.append(np.stack([n + q * 16 + i, n + q * 16 + (i + 1) % 16, n + q * 16 + 16 + (i + 1) % 16, n + q * 16 + 16 + i], 1))
        n += 64
    v = np.concatenate(v); C = np.tile(col(nails or NAIL), (len(v), 1)); q = mesh("nails", v, np.concatenate(f).astype(np.int32), m, C); bpy.context.view_layer.update(); o = join([o, q], "hand"); o.data.materials.pop(index=1) if len(o.data.materials) > 1 else None; o.parent = parent; return o


def wrist_tube(m, c, parent=None):   # the bare piece between cuff and hand; it bends, the hand itself never does
    t = Tube(m, parent, n=16, seg=24); a = t.o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile((*col(c), 1), (16 * 24, 1)).astype(np.float32).ravel()); return t


def bend_arm(arm, bare, sh, el, wrist, HR, size, radii, side, gap=.045, soft=.42):
    """Sleeve from the shoulder over the elbow to just before the wrist, always along the forearm; the bare wrist comes out of its middle and turns into the hand. size: of the hand, gap: length of bare skin at size 1. -> points and directions of the sleeve (its cuff goes on the last ones)"""
    sh, el, wrist = V(sh), V(el), V(wrist); d = unit(wrist - el); end = wrist - d * gap * size; r = .0464 * size; bare.set(elbow_path(end - d * .085 * size, wrist, wrist + HR @ V(0, .036, 0) * size, 16, .50), [r, r, r, r * .93], HR @ V(1, 0, 0)); return arm.set(elbow_path(sh, el, end, arm.n, soft), radii, side)


class Farmer:
    """The farmer. Everything about a pose is in .p, everything about the face in .f; both can be blended between two pictures.

    pose(at=(x, y), yaw=degrees he faces (0 = towards -y, + = to his left), lean=forward, side=to his left, low=how far the hips sink,
         head=(turn, nod, tilt) from his body, or look_at=(x, y, z) for the head,
         hand_l / hand_r = (point the palm touches, direction the palm pushes, direction of the fingers) or None = hanging,
         foot_l / foot_r = (x, y, toe direction in degrees, height, heel up in degrees) or None = standing, elbow_l / elbow_r = where the elbow points)
    face(look=(x, y) from -1 to 1 seen from the front, wide=size of the eyes, lid=0 open to 1 shut, brow=(height, worry), low=lower lid 0 to 1, slide=how far the sweat has run down 0 to 1, mouth="grin" (forced, crooked, lots of teeth: caught) | "wobble" (tight, trembling line) | "clench" (dry, small teeth) | "grimace" (big teeth) | "flat" | "smile" | "smirk" | "sad" | "oh" | "beam" (open, delighted), drops=sweat)"""
    REST = dict(at=(0, 0), yaw=0, lean=0, side=0, low=0, z=0, head=(0, 0, 0), look_at=None, hand_l=None, hand_r=None, foot_l=None, foot_r=None, elbow_l=None, elbow_r=None)
    FACE = dict(look=(0, 0), wide=1.0, lid=0.0, brow=(0, 0), mouth="flat", drops=0, pupil=1.0, low=0.0, slide=0.0); EYE = .72   # EYE: size of the eyeballs; at 1 he had goggle eyes, two viewers said "for small children"

    def __init__(s, shirt=("#a8281f", "#35101a", "#e6d2a6"), denim=DENIM, boots=BOOT, head_size=1.06, h=.0065, leg=.17, hair=HAIR):   # hair: also moustache and brows; GREY_HAIR = years later
        s.hair = hair; s.p, s.f, s.k, s.leg, h = dict(s.REST), dict(s.FACE), head_size, leg, h / QUAL["fine"]; s.root = empty(); s.shirt = shirt_mat(*shirt); s.sleeve = shirt_mat(*shirt, R=.105, period=.0943); s._mouth, s._mouths, s._drops = [], {}, []
        s.torso, s.head = empty(), empty(); s._torso(denim, h); s._head(h); s.hands, s.boots, s.arms, s.legs, s.cuffs, s.wrists = {}, {}, {}, {}, {}, {}
        for q, sg in (("l", 1), ("r", -1)):
            s.hands[q] = s._hand(sg, h); s.boots[q] = s._boot(boots, h); s.arms[q] = Tube(s.sleeve); s.legs[q] = Tube(denim_mat(denim, hem=.47), seg=32); s.wrists[q] = wrist_tube(s.skin, SKIN); s.cuffs[q] = K.lathe([(.078, -.034), (.096, -.032), (.100, -.026), (.101, 0), (.099, .020), (.093, .028), (.083, .030), (.073, .024), (.062, .008), (.050, -.02)], s.sleeve, n=32)   # the hem turns in and closes round the wrist
        s.face(); s.pose()

    # ---- body
    def _torso(s, denim, h):
        B = Clay("#c3201c"); B.add(ell((0, -.045, .74), (.380, .382, .330))); B.add(rbox((0, .0, .98), (.345, .235, .20), .17), k=.16); s.body = B
        o = B.mesh(s.shirt, h * 1.2, s.torso, "shirt"); D = Clay(denim); up = lambda P: P[:, 2]; g = free(lambda P: B.field(P) - .016, [-.5, -.5, .3], [.5, .5, 1.3])
        bibz = lambda P: np.where(P[:, 1] < 0, 1.02, .93); w_ = lambda P: np.where(P[:, 1] < 0, .205, .17)
        def region(P):   # trousers up to the waist, a bib in front, a smaller piece at the back, two straps
            z = up(P); x = np.abs(P[:, 0]); waist = z - (.80 + .03 * np.cos(np.arctan2(P[:, 0], -P[:, 1]))); bib = np.maximum(z - bibz(P), x - w_(P) - .10 * np.clip(.95 - z, 0, 1)); k = np.clip((P[:, 1] + .20) / .40, 0, 1); strap = np.maximum(np.abs(x - lerp(.165, .085, k)) - .034, .9 - z)
            return K.smin(K.smin(waist, bib, .05)[0], strap, .01)[0]
        D.add(both(g, free(region, [-.5, -.5, .3], [.5, .5, 1.3])), denim)
        edge = lambda P: np.abs(region(P) + .014) - .0036
        D.tint(free(edge, [-.5, -.5, .3], [.5, .5, 1.3]), STITCH, .0025, .9)   # stitching along every edge
        for z0 in (.805,): D.tint(free(lambda P: np.maximum(np.abs(up(P) - .775) - .0034, 0 * P[:, 0]), [-.5, -.5, .3], [.5, .5, 1.3]), STITCH, .002, .7)
        for o_ in (-.012, .012): D.tint(free(lambda P, o_=o_: np.maximum(np.maximum(np.abs(P[:, 1] - o_ + .02) - .0030, .06 - np.abs(P[:, 0])), P[:, 2] - .775), [-.5, -.5, .3], [.5, .5, 1.3]), STITCH if o_ > 0 else "#173c7c", .0025, .85)   # side seam
        D.mesh(denim_mat(), h * 1.1, s.torso, "dungarees"); brass = K.mat("#d9a33a", .28, 1.0)
        for sg in (-1, 1): y = B.front(sg * .165, .975); K.lathe([(.001, .014), (.018, .013), (.028, .006), (.030, 0), (.001, -.01)], brass, (sg * .165, float(y) - .020, .975), (PI / 2, 0, 0), s.torso, 24)
        P = Clay(denim); fr = free(lambda P_: B.field(P_) - .030, [-.5, -.5, .3], [.5, .5, 1.3]); P.add(both(fr, rbox((0, -.4, .87), (.105, .4, .075), .025)), denim); P.tint(free(lambda P_: np.abs(rbox((0, -.4, .87), (.105, .4, .075), .025).f(P_) + .011) - .0034, [-1] * 3, [1.5] * 3), STITCH, .0025, .9); P.mesh(denim_mat(), h, s.torso, "pocket")
        Q = Clay(denim)
        for sg in (-1, 1): Q.add(both(fr, rbox((sg * .17, .4, .66), (.085, .4, .085), .025)), denim)
        Q.tint(free(lambda P_: np.minimum(*[np.abs(rbox((sg * .17, .4, .66), (.085, .4, .085), .025).f(P_) + .011) for sg in (-1, 1)]) - .0034, [-1] * 3, [1.5] * 3), STITCH, .0025, .9); Q.mesh(denim_mat(), h, s.torso, "back pockets")
        C = Clay("#c3201c"); C.add(K.ring((0, -.02, 1.150), .150, .038, (.10, 0, 0), (1.12, .95))); C.mesh(s.shirt, h, s.torso, "collar"); N_ = Clay(SKIN); N_.add(cap((0, -.015, 1.06), (0, -.045, 1.31), .128, .118)); N_.mesh(skin_mat(), h, s.torso, "neck")

    # ---- head: origin at the bottom of the head
    def _head(s, h, stubble=.80):
        H = Clay(SKIN); H.add(rbox((0, 0, .275), (.292, .245, .280), .165, taper=.05)); H.near = 0; h0 = H.ops[0][1]
        for sg in (-1, 1): H.add(ell((sg * .175, -.175, .155), (.105, .085, .085)), k=.09); H.add(ell((sg * .300, .02, .245), (.040, .062, .080), (0, 0, -sg * .25)), k=.02); H.cut(ell((sg * .336, -.012, .248), (.022, .034, .050)), "#d98a6c", k=.02)
        for sg in (-1, 1): H.tint(free(lambda P, sg=sg: np.linalg.norm((P - [sg * .195, -.25, .165]) / [1, 2, .8], axis=1) - .040, [-1] * 3, [1] * 3), BLUSH, .11, .75)
        for sg in (-1, 1): H.tint(free(lambda P, sg=sg: np.linalg.norm((P - [sg * .102, -.25, .222]) / [1.6, 2, .45], axis=1) - .022, [-1] * 3, [1] * 3), "#b5654f", .035, .6)   # tired rings under the eyes: a man who has been stacking bales all night, not a boy
        s.H = H; g = s.head; s.skin = skin_mat(); H.mesh(skin_mat(stubble), h, g, "head")
        nose = Clay("#e88d70"); nose.add(ell((0, -.285, .225), (.064, .060, .056))); nose.tint(ell((0, -.33, .215), (.05, .03, .04)), "#e06a55", .06, .7); nose.mesh(s.skin, h * .8, g, "nose")
        hair = vinyl(s.hair, .5, .1); M = Clay(s.hair)
        for sg in (-1, 1): M.add(K.path([(sg * .012, -.262, .180), (sg * .065, -.262, .176), (sg * .118, -.245, .152), (sg * .150, -.226, .150)], [.024, .035, .024, .008], .01), k=.012)
        M.bump(lambda P: .0035 * np.sin(np.abs(P[:, 0]) * 210 + P[:, 2] * 150)); M.mesh(hair, h * .7, g, "moustache")
        W = Clay(s.hair); lo = lambda P: .215 + .05 * np.clip((P[:, 1] + .05) / -.10, 0, 1); reg = lambda P: np.maximum(np.maximum(-(P[:, 1] + .085), lo(P) - P[:, 2]), P[:, 2] - .56); W.add(both(free(lambda P: H.field(P) - .017, [-.4] * 3, [.4, .4, .6]), free(reg, [-.4, -.1, .15], [.4, .4, .58])))
        for sg in (-1, 1): W.cut(ell((sg * .33, .02, .235), (.16, .078, .100)), k=.012)   # room for the ear
        W.bump(lambda P: (lambda a, z: .0017 * np.sin(a * 61 + 2.0 * np.sin(z * 17 + a * 5)) + .0013 * np.sin(a * 103 + 1.5 * np.sin(z * 23 - a * 7)) + .0020 * np.sin(a * 23 + 1.1 * np.sin(z * 11)))(np.arctan2(P[:, 0], P[:, 1] - .02), P[:, 2]))   # strands of uneven width: seen from behind in picture 3 an even comb looked like carved wood
        W.mesh(vinyl(s.hair, .62, 0), h * .8, g, "hair")
        # flat cap: soft crown pulled forward over a stiff peak
        C = Clay("#38452c"); C.add(ell((0, .035, .545), (.322, .295, .115), (-.10, 0, 0))); C.add(ell((0, -.115, .565), (.262, .185, .080), (.10, 0, 0)), k=.07); C.cut(free(lambda P: P[:, 2] - (.505 - .10 * P[:, 1]), [-1] * 3, [1] * 3), k=.02)
        C.bump(lambda P: .004 * np.cos(np.arctan2(P[:, 0], P[:, 1]) * 8) * np.clip((P[:, 2] - .55) / .1, 0, 1)); tw = tweed_mat(); s.cap = [C.mesh(tw, h, g, "cap")]; s.brim = Clay("#38452c")
        def peak(P): x, y, z = P.T; yy = y + .195; zz = z - (.536 - .20 * np.clip(-yy, -.05, 1) - .60 * x * x); q = np.sqrt((x / .232) ** 2 + (np.minimum(yy, 0) / .175) ** 2) - 1; return np.maximum(np.maximum(q * .15, yy - .10), np.abs(zz) - .012) - .004
        s.brim.add(free(peak, [-.27, -.42, .38], [.27, -.05, .57])); s.cap += [s.brim.mesh(tw, h * .8, g, "peak"), K.ball((.022, .022, .014), tw, (0, .03, .668), parent=g, n=20)]
        s.eyes, s.pupils, s.glints, s.lids, s.lows, s.brows = [], [], [], [], [], []; wh = K.mat("#fffdfa", .16, coat=.6, emit=.10); bl = K.mat("#040404", .16, coat=.4, spec=.3); gl = glow_mat("#ffffff", 1.6)
        for sg in (-1, 1):
            e = empty((sg * .100, -.231, .300), (0, 0, sg * .10), g); s.eyes.append(e); K.ball((.083, .046, .098), wh, parent=e, n=48); s.pupils.append(K.ball(1, bl, parent=e, n=32)); s.glints.append(K.ball(.0095, gl, parent=e, n=12)); L = K.ball((.088, .051, .103), s.skin, parent=e, n=40); a = L.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile((*col("#d98e70"), 1), (len(L.data.vertices), 1)).astype(np.float32).ravel()); s.lids.append(L)
            M_ = K.ball((.088, .051, .103), s.skin, parent=e, n=40); a = M_.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile((*col("#d08266"), 1), (len(M_.data.vertices), 1)).astype(np.float32).ravel()); s.lows.append(M_)
            b = empty((0, 0, 0), parent=g); tb = Clay(s.hair); tb.add(K.path([(-.070, .010, -.010), (-.02, -.004, .006), (.03, -.004, .006), (.072, .012, -.012)], [.014, .023, .023, .012], .01)); tb.bump(lambda P: .002 * np.sin(P[:, 0] * 260 + P[:, 2] * 120)); tb.mesh(hair, h * .6, b, "brow"); s.brows.append(b)
        s.sweat = []; q = np.random.RandomState(11); n = 9; a = q.uniform(-2.6, .4, n); d = q.uniform(.4, .95, n); P = np.c_[np.cos(a) * d * .27, np.sin(a) * d * .25, .706 - .070 * d ** 2]; o_c = strands(P, np.c_[q.normal(size=(n, 2)), q.normal(size=n) * .18], np.tile(-Z3, (n, 1)), q.uniform(.07, .15, n), q.uniform(.0026, .0038, n), straw_colours(q, n), straw_mat(), .02, rings=5, parent=g, name="caught"); s.cap.append(o_c); s.cap0 = [(V(o.location), V(o.scale)) for o in s.cap]

    def _hand(s, sg, h, grip="open"): return hand(sg, grip, SKIN, s.skin, h * .68)

    def _boot(s, color, h):
        c = Clay(color); c.add(cap((0, .02, .07), (0, .015, .30), .096, .118)); c.add(ell((0, -.085, .070), (.098, .170, .080)), k=.06); c.add(ell((0, .03, .06), (.092, .10, .07)), k=.05); c.cut(free(lambda P: P[:, 2] - .034, [-1] * 3, [1] * 3), k=.004)
        c.tint(K.ring((0, .015, .285), .118, .016), "#17402a", .003); c.cut(cap((0, .015, .27), (0, .015, .5), .100, .108), "#0d1f15", k=.008); o = c.mesh(boot_mat(), h, None, "boot")
        q = Clay("#141614"); q.add(both(free(lambda P: np.maximum(np.abs(P[:, 2] - .019) - .015, -9), [-.13, -.28, 0], [.13, .15, .04]), free(lambda P: np.minimum(ell((0, -.085, .02), (.104, .178, .2)).f(P * [1, 1, 0] + [0, 0, .02]), ell((0, .03, .02), (.098, .106, .2)).f(P * [1, 1, 0] + [0, 0, .02])), [-.13, -.28, 0], [.13, .15, .04]))); q.mesh(vinyl("#141614", .6, 0), h, o, "sole")
        b = K.box((.010, .026, .034), K.mat("#b9bcc0", .3, 1.0), (.124, .0, .235), parent=o, bev=.004); st = Clay("#17402a"); st.add(both(free(lambda P: cap((0, .02, .07), (0, .015, .30), .096, .118).f(P) - .007, [-.15, -.15, .2], [.15, .15, .27]), rbox((.1, .0, .235), (.10, .075, .011), .004))); st.mesh(vinyl("#143a24", .3, .5), h * .8, o, "strap"); return o

    # ---- put everything in place
    def pose(s, **kw):
        p = s.p; bad = set(kw) - set(p); assert not bad, bad; p.update(kw); Y = turn(p["yaw"]); at = V(*p["at"], float(ground_z(*p["at"])) + p["z"] + s.leg); hip = V(0, 0, .50); R = Y @ turn(0, p["lean"], p["side"]); T = lambda q: at + Y @ (hip - [0, 0, p["low"]]) + R @ (V(q) - hip); place(s.torso, R, T((0, 0, 0)))
        n = T((0, -.050, 1.255)) + [0, 0, .030 * min(1, abs(p["lean"]) / 25)]
        if p["look_at"] is not None: d = unit(V(p["look_at"]) - n - [0, 0, .25 * s.k]); yaw = math.degrees(math.atan2(d[0], -d[1])); HR = turn(yaw + p["head"][0], -math.degrees(math.asin(d[2])) + p["head"][1], p["head"][2])
        else: HR = turn(p["yaw"] + p["head"][0], p["head"][1], p["head"][2])
        place(s.head, HR * s.k, n)
        for q, sg in (("l", 1), ("r", -1)):
            f = p["foot_" + q] or (*(at + Y @ V(sg * .17, .0, 0))[:2], p["yaw"] + sg * 14, 0, 0); f = tuple(f) + (0,) * (5 - len(f)); BR = turn(f[2]) @ turn(0, f[4]); toe = BR @ V(0, -.16, 0); b0 = V(f[0], f[1], float(ground_z(f[0], f[1])) + f[3]) - (V(0, 0, toe[2]) if f[4] else 0); place(s.boots[q], BR, b0)
            a, c = T((sg * .140, -.01, .76)), b0 + BR @ V(0, .015, .255); mid = (a + c) / 2 + Y @ V(sg * .02, -.05, 0); s.legs[q].set([a, a * .6 + c * .4 + (mid - (a + c) / 2), c], [.150, .196, .160, .124, .104], Y @ V(0, -1, 0))
            sh = T((sg * .225, .0, .985)); hd = p["hand_" + q]
            if hd is None: w = T((sg * .47, -.03, .60)); HRt = frame_(palm=Y @ V(-sg, 0, 0), finger=Y @ V(0, -.15, -1)); wrist = w; hint = Y @ V(sg * .3, .3, 0)
            else: HRt = frame_(palm=V(hd[1]), finger=V(hd[2])); wrist = V(hd[0]) - HRt @ V(0, .088, -.038) * 1.32; hint = Y @ V(sg * .4, .1, -1)
            if p["elbow_" + q] is not None: hint = V(p["elbow_" + q])
            place(s.hands[q], HRt * 1.32, wrist); L = .60; dist = np.linalg.norm(wrist - sh); d = unit(wrist - sh); hint = unit(hint - d * (hint @ d)); el = (sh + wrist) / 2 + hint * math.sqrt(max(0, (L / 2) ** 2 - (dist / 2) ** 2)) * .85
            P, Tn = bend_arm(s.arms[q], s.wrists[q], sh, el, wrist, HRt, 1.32, [.135, .112, .088], Y @ V(0, .3, 1), soft=.62); place(s.cuffs[q], K.frame(y=np.cross(Tn[-1], [.3, .1, .9]), z=Tn[-1]), P[-1] - Tn[-1] * .012)
        bpy.context.view_layer.update(); return s

    def cap_down(s, k=0.0, tilt=0.0):   # 0 = as he wears it, 1 = knocked down over his eyes
        for i, (o, (a, z_)) in enumerate(zip(s.cap, s.cap0)):   # crown (is pulled long, the skull stays covered), peak, button, the straw on it
            o.location = tuple(a + [0, 0, (-.68, -.175, -.015, -.015)[i] * k]); o.rotation_euler = (tilt * k if i == 1 else 0, 0, 0); o.scale = tuple(z_ * ([1 + .07 * k, 1 + .07 * k, 1 + k] if i == 0 else [1 + .07 * k] * 3 if i == 1 else [1, 1, 1]))
    def face(s, **kw):
        f = s.f; bad = set(kw) - set(f); assert not bad, bad; f.update(kw); lx, lz = f["look"]; pr = .036 * f["pupil"]
        for i, sg in enumerate((-1, 1)):
            e = s.eyes[i]; e.scale = (f["wide"] * s.EYE,) * 3; x, z = lx * .040, lz * .048; y = -.046 * math.sqrt(max(0, 1 - (x / .083) ** 2 - (z / .098) ** 2)); nr = unit(V(x / .083 ** 2, y / .046 ** 2, z / .098 ** 2)); s.pupils[i].location = (x, y + .004, z); s.pupils[i].scale = (pr, .009, pr * 1.08); s.pupils[i].rotation_euler = (math.asin(np.clip(-nr[2], -1, 1)) * -1, 0, math.atan2(nr[0], -nr[1])); s.glints[i].location = (x + .012, y - .009, z + .015); s.glints[i].hide_render = f["lid"] > .8
            L = s.lids[i]; L.hide_render = f["lid"] <= 0; lh = lerp(.058, .103, max(0, f["lid"])); L.scale = (.088, .051, lh); L.location = (0, .006 - .013 * min(1, max(0, (f["lid"] - .6) / .35)), .185 * (1 - f["lid"]) - .103 + lh); M_ = s.lows[i]; M_.hide_render = f["low"] <= 0; lh = lerp(.050, .103, max(0, f["low"])); M_.scale = (.088, .0505, lh); M_.location = (0, .006, .103 - .185 * (1 - f["low"]) - lh); b = s.brows[i]; h, w = f["brow"]; b.location = (sg * .108, -.262, .404 + .030 * h); b.rotation_euler = (0, sg * w * .42, sg * .16)
        if f["mouth"] not in s._mouths: s._mouths[f["mouth"]] = s._make_mouth(f["mouth"])   # built once, then only shown or hidden
        s._mouth = s._mouths[f["mouth"]]
        for k, q in s._mouths.items():
            for o in q: o.hide_render = k != f["mouth"]
        for i, o in enumerate(s._drops): o.hide_render = i >= f["drops"]
        s.sweat = s._drops[:f["drops"]]
        for o in s._drops: h_ = o["home"]; o.location = (h_[0], h_[1] - .035 * f["slide"], h_[2] - .230 * f["slide"])
        if len(s._drops) >= f["drops"]: return s
        N = K.mat("#bfe9ff", .06, trans=.25, ior=1.33, coat=1.0, emit=.10)
        for x, y, z, r in [(.236, -.200, .385, .021), (-.246, -.183, .415, .025), (-.262, -.163, .265, .017)][len(s._drops):f["drops"]]: s._drops.append(lathe([(.0005, r * 2.6), (r * .28, r * 1.7), (r * .75, r * .7), (r, 0), (r * .8, -r * .62), (r * .4, -r * .93), (.0005, -r)], N, (x, y, z), parent=s.head, n=20)); s._drops[-1]["home"] = (x, y, z); s._drops[-1].scale = (.80, .55, .92)   # flat on the skin: round ones looked like beads stuck on
        s.sweat = s._drops[:f["drops"]]; return s

    def _make_mouth(s, kind, z=.090):
        out = []; H = s.H; dark = "#4a1210"; bd = ([-.3, -.4, 0], [.3, -.05, .25]); shell = lambda g: free(lambda P: H.field(P) - g, *bd); m = vinyl(None, .3, .4)
        if kind in ("grimace", "clench", "grin"):   # clenched teeth, corners pulled wide and down; grin: the smile of somebody who has been caught, one corner higher
            big = kind == "grimace"; W_, H_, R_ = (.112, .034, .030) if big else (.116, .025, .022) if kind == "grin" else (.092, .023, .020); G_ = .012 if big else .009; bow = (lambda x: z - .012 + 1.9 * x * x + .13 * x) if kind == "grin" else (lambda x: z - 1.4 * x * x)
            def shape(P, w=W_, h=H_, r=R_): x, y, q = P.T; zz = q - bow(x); a = np.abs(np.stack([x, zz], 1)) - [w - r, h - min(r, h * .95)]; r = min(r, h * .95); return np.sqrt((np.maximum(a, 0) ** 2).sum(1)) + np.minimum(a.max(1), 0) - r
            A = Clay(dark); A.add(both(shell(.004), free(lambda P: shape(P, W_ + G_, H_ + G_, R_ + G_), *bd)), dark); out.append(A.mesh(m, .0035, s.head, "lips"))
            B = Clay("#fffdf6"); B.add(both(shell(.010), free(shape, *bd)), "#fffdf6", k=.006); B.tint(free(lambda P: np.minimum(np.abs(P[:, 2] - bow(P[:, 0])) - .0022, np.abs((P[:, 0] / .036 + .5) % 1 - .5) * .036 - .0016), *bd), "#6b2a24", .0022, .9); out.append(B.mesh(vinyl(None, .18, .6), .0028, s.head, "teeth"))
        elif kind == "beam":   # open, delighted smile: a half moon, teeth along its upper edge
            top = lambda x: z + .008 + 2.6 * x * x; low = lambda x, k: z - .046 * k + 9.0 * x * x; moon = lambda P, k: np.maximum(P[:, 2] - top(P[:, 0]) - .06 * (k - 1), low(P[:, 0], k) - P[:, 2]) * .7
            A = Clay(dark); A.add(both(shell(.005), free(lambda P: moon(P, 1.16), *bd)), dark); out.append(A.mesh(m, .003, s.head, "mouth")); T = Clay("#fffdf6"); T.add(both(shell(.009), free(lambda P: np.maximum(moon(P, .92), top(P[:, 0]) - .024 - P[:, 2]), *bd)), "#fffdf6", k=.004); out.append(T.mesh(vinyl(None, .18, .6), .0026, s.head, "teeth"))
        elif kind == "oh":
            for g, r, c in ((.004, 1.0, dark), (.007, .72, "#1a0505")): A = Clay(c); A.add(both(shell(g), free(lambda P, r=r: (np.sqrt((P[:, 0] / .045) ** 2 + ((P[:, 2] - z) / .050) ** 2) - r) * .045, *bd)), c); out.append(A.mesh(m, .0035, s.head, "mouth"))
        else:   # smirk: one corner up, the other stays where it is
            k = {"flat": 0, "smile": 3.2, "sad": -3.0, "smirk": 0, "wobble": -1.2}[kind]; xs = np.linspace(-.085, .085, 15); zz = z - .006 + k * xs ** 2 - (.012 if k > 0 else -.008 if k < 0 else 0) + (.030 * np.clip((xs + .02) / .105, 0, 1) ** 1.7 if kind == "smirk" else 0) + (.0065 * np.sin(xs * 74 + .8) if kind == "wobble" else 0); y = H.front(xs, zz); out.append(tubes([(np.stack([xs, y + .001, zz], 1), np.r_[.006, np.full(13, .0105), .006], dark)], m, 10, s.head))
        return out


def frame_(palm, finger): y = unit(finger); z = -unit(palm); z = unit(z - y * (z @ y)); return np.stack([np.cross(y, z), y, z], 1)


# ================================================================ picture
def render(out, w=1080, h=1920, samples=48, scale=1.0, exposure=.92, threads=2, look_="Medium High Contrast", view="Filmic", bounces=4, noise_limit=.03, bloom=.22, sat=1.0, crop=None, quick=1, finish=True):
    """One picture, denoised. finish: bloom, colour and darker corners afterwards (off for pieces that are put together later, see castle_film.py). crop: (left, top, right, bottom) in shares of the picture, for a close look. quick: after this many bounces the light is only estimated (0 = never), saves about a third. Returns the seconds it took."""
    import time
    s = bpy.context.scene; r = s.render; r.use_border = r.use_crop_to_border = bool(crop)
    if crop: r.border_min_x, r.border_max_y, r.border_max_x, r.border_min_y = crop[0], 1 - crop[1], crop[2], 1 - crop[3]
    r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, int(scale * 100); r.threads_mode, r.threads = "FIXED", threads; c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = samples, True, noise_limit, 5; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = bounces, 2, 2, 4, 48; c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 3, False, False
    c.seed, c.use_animated_seed = 7, False; c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"; c.use_light_tree = False; c.use_fast_gi, c.fast_gi_method, c.ao_bounces, c.ao_bounces_render = quick > 0, "REPLACE", quick, quick; s.world.light_settings.distance, s.world.light_settings.ao_factor = .6, .45; r.use_persistent_data = True; v = s.view_settings; v.view_transform = view; names = [q.identifier for q in v.bl_rna.properties["look"].enum_items]
    for k in (f"{view} - {look_}", look_, "None"):
        try: v.look = k; break
        except TypeError: pass
    v.exposure = exposure; r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"; r.filepath = str(out); t = time.time(); bpy.ops.render.render(write_still=True); t = time.time() - t; finish and K.grade(out, bloom, sat, .08); print(f"RENDER {Path(out).name} {t:.1f}s", flush=True); return t


def caption(src, words, out, y=1363, size=118, font=None):
    """Channel caption: heavy white round capitals with a thick black edge, middle at 71 % of the height."""
    import subprocess
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    f = Path(font or K.FONTS / "Baloo2-Variable.ttf")
    if not f.exists():   # the channel font was taken out of the working tree but is still in the history of the repo
        f = CACHE / "Baloo2-Variable.ttf"; f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists(): f.write_bytes(subprocess.run(["git", "-C", str(K.ROOT), "show", "95983247:assets/fonts/Baloo2-Variable.ttf"], check=True, capture_output=True).stdout)
    im = Image.open(src).convert("RGBA"); k = im.width / 1080; t = ImageFont.truetype(str(f), int(size * k)); t.set_variation_by_axes([800]); b = t.getbbox(words, anchor="ls"); yy = y * k - (b[1] + b[3]) / 2; lay = Image.new("RGBA", im.size); ImageDraw.Draw(lay).text((im.width / 2, yy), words, font=t, fill="#ffffff", anchor="ms", stroke_width=int(13 * k), stroke_fill="#0c0a10")
    sh = Image.new("RGBA", im.size); sh.paste((0, 0, 0, 130), (0, int(8 * k)), lay.getchannel("A").point(lambda q: q * 130 // 255)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9 * k))); im.alpha_composite(lay); im.convert("RGB").save(out, **({"quality": 90} if str(out).endswith("jpg") else {})); return out


# ================================================================ the yard of pictures 1 and 2 and of everybody else
CAM1, AIM1, LENS1 = (.86, -5.35, .92), (.10, -.70, 1.45), 32   # camera of picture 1
SUN = dict(turn=-.35, sun=(-.88, -.34, .62), warm="#ffe0b0", power=6.4, fill=1.0)   # the sun of the whole film
GAP, BH, BL, WALL_Y = (-1.17, -.04), .485, 1.09, -.70   # the hole in the near wall, height and length of a bale, middle of the wall
CASTLE = dict(power=7, x=(-1.13, 1.17), r=.52, h=(2.50, 2.42), wings=(1.6, 1.2), window=(-.46, 1.24, .86, .84), eave=2.26, peak=2.94, pole=1.30, flag_size=(.70, .42), flag_c="#d3201a", stack=(.30, 1.0, 2.1))
WIDE = 1.45


def gun_deck(x, y, z, w=1.18, d=.66, parent=None):   # planks laid across the battlements, the cannon stands on them; z = top of the battlements
    g = empty((x, y, z), parent=parent); r = np.random.RandomState(5); m = timber_mat("#4a3524", "#8d6b49")
    for i in (-1, 1): box((.09, d + .10, .07), m, (i * w * .33, 0, .035), parent=g, bev=.008)
    for i in range(4): box((w * r.uniform(.96, 1.04), d / 4 - .012, .045), m, (r.normal() * .02, (i - 1.5) * d / 4, .0925), (0, r.normal() * .008, r.normal() * .012), g, .007)
    return g


def castle_near(parent=None, bay_window=True, gun=True, straw=True, bay_z=1.20, **kw):
    """The castle as every picture shows it: two towers, flag, cannon standing on planks on the left tower. Returns one empty that moves or scales all of it."""
    root = empty(parent=parent); c = {**CASTLE, **kw}; castle(parent=root, **c); xl, xr = c["x"]; hl, hr = c["h"]
    if bay_window: bay(-.64, bay_z, 1.10, .74, y=-.55, power=c["power"] * .38, parent=root)
    if gun:
        z = hl + .61; gun_deck(xl, .16, z, parent=root); size = 1.12; cannon((xl - .06, .10, z + .115 + .292 * size), (-.12, 0, 1.70), size, parent=root)
        if straw: straw_heap((xl - .28, .08, z + .12), (.26, .20, .07), 260, hang=.30, parent=root); straw_heap((xl - .14, .10, z + .56), (.15, .10, .06), 150, hang=.26, seed=6, parent=root, core=False)
    if straw: straw_heap((xr - .22, -.22, hr + .60), (.20, .12, .10), 260, hang=.24, seed=8, parent=root)
    return root


def break_tower(root, z=1.70, side=0, seed=4):
    """Splits one tower of castle_near() along its own joints, stone by stone, so the edge is ragged. Call it with castle_near(gun=False): the cannon must fly on its own. side: 0 = left, 1 = right.
    Returns the loose upper part: an empty in the middle of the crack (its .home = place in the castle); move and turn it, everything above the crack follows."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    import bmesh
    bpy.context.view_layer.update(); x = root.get("tower_x", CASTLE["x"])[side]; g = next(o for o in root.children_recursive if o.type == "EMPTY" and o.children and abs(o.location.x - x) < 1e-3 and abs(o.location.y - .30) < 1e-3 and any(q.name.startswith("battlements") for q in o.children)); r = CASTLE["r"]
    top = empty((0, 0, z), parent=g); rnd = np.random.RandomState(seed); up = Matrix.Translation((0, 0, -z)); D = lambda v: z + .10 * np.sin(np.arctan2(v[1], v[0]) * 3 + .6) + rnd.uniform(-.07, .07)
    for o in list(g.children):
        if o == top: continue
        if o.type != "MESH": h = o.location.z
        else: v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = (np.asarray(o.matrix_basis.to_3x3()) @ v.reshape(-1, 3).T).T + np.array(o.location); h = (v[:, 2].min() + v[:, 2].max()) / 2
        if o.type == "MESH" and v[:, 2].min() < z - .3 and v[:, 2].max() > z + .3:
            e = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); k, lab = connected_components(coo_matrix((np.ones(len(e)), e.T), (len(v), len(v))), False)
            if k == 1:   # the dark core
                m = o.data.materials[0]; bpy.data.objects.remove(o); K.cyl(r - .05, z - .06, m, parent=g); K.cyl(r - .05, CASTLE["h"][side] - z - .06, m, (0, 0, .06), parent=top); continue
            c = np.stack([np.bincount(lab, v[:, i]) / np.bincount(lab) for i in range(3)], 1); high = np.array([q[2] > D(q) for q in c])[lab]; b = link(bpy.data.objects.new("top stones", o.data.copy()), top); b.matrix_basis = up @ o.matrix_basis
            for ob, drop in ((o, high), (b, ~high)):
                bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(drop)[0]], context="VERTS"); bm.to_mesh(ob.data); bm.free()
        elif h > z: w = o.matrix_basis.copy(); o.parent = top; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = up @ w
    top["home"] = tuple(top.location); bpy.context.view_layer.update(); return top


TOWER_STACK = -.42   # straw goes this far above (here: below) the floor of the battlements: the whole crown of the tower looks out, so it reads as a castle and not as loose posts
SLIDER = dict(at=(-1.50, -.10, 3.47), e=(.06, .05, .16), kind=1, size=(.86, .98, 1.0))   # the bale that covers the carriage of the cannon; picture 2 lets it slide off


LOOSE = []   # the bales that haystack(loose=...) left out, as objects


def haystack(k=1.0, gap=None, seed=11, x=(-2.36, 2.36), y=(WALL_Y, 2.5), old=(.45, 1.0), wisps=1.0, holes=(), loose=None):
    """The castle buried in straw: bales up to the battlements all round, put there by a man in a hurry. Lying, standing, short end out, crooked, pushed in or half out, straw hanging over the edges.
    k: size of the castle (1 or WIDE), the bales stay as big as they are. gap: (x from, x to, lowest row, highest row) in the front, as in bale_wall(); holes: more of them. loose: (x, y, z) -> True for bales that must move: they are not in the stack but come back as single objects, in the list LOOSE."""
    LOOSE.clear(); holes = (*((gap,) if gap else ()), *holes); r = np.random.RandomState(seed); P, R, S = [], [], []; W, H, L = .55, BH, BL; xl, xr = CASTLE["x"]; hl, hr = CASTLE["h"]; Yf, Yb, X0, X1 = y[0] if k == 1 else y[0] * k - .10, y[1] * k, x[0] * k, x[1] * k
    def top(u):   # how high the straw goes at the place u along the front
        u = u / k; low = 2.10 - .5 * max(0, abs(u) - 1.95); return k * (hl + TOWER_STACK if abs(u - xl) < .62 else hr + TOWER_STACK if abs(u - xr) < .62 else 2.76 if xl < u < xr else low)
    def put(p, l=1.0, e=(0, 0, 0), w=1.0, h=1.0): P.append(p); R.append(e); S.append((l * L * .985, w * W / .5, h * .95 * H / .42))
    def face(a, b, at, back, holes=(), hi=None):   # one side of the stack: from a to b, at(u, depth) -> x, y; back: turn of a bale that lies along it
        rows = int(max(top(u) for u in np.linspace(X0, X1, 40)) / H) + 1; stand = []
        for j in range(rows):
            u = a - r.uniform(0, .5) * L; z = H * (j + .5)
            while u < b:
                hole = next((q for q in sorted(holes) if q[2] <= j <= q[3] and u < q[1]), None); q = r.rand(); kind = "end" if q < .24 else "up" if q > .90 and not hole and j + 1 < rows else "crook" if q > .58 else "long"; l = {"end": .53, "up": .50, "crook": 1.02, "long": r.choice([1.0, 1.0, .72])}[kind]
                if hole and u < hole[0] < u + l * L * 1.02: l = (hole[0] - u) / L; kind = "long"
                if hole and hole[0] - .02 <= u < hole[1]: u = hole[1]; continue
                m = u + l * L / 2; u += l * L * .985
                if l < .16 or any(abs(m - s0) < .42 and j == s1 for s0, s1 in stand): continue
                t = (hi or top)(m)
                if z - H * .42 > t - .10 or (kind == "up" and z + H * 1.4 > t): continue
                zz = min(z + .050 * math.sin(m * 1.9 + j * 1.3) + r.normal() * .022, t - H * .36); d = r.normal() * .045 + (r.uniform(.10, .19) if r.rand() < .16 else 0); wild = 0 if hole else 1; near_hole = hole and min(abs(m - hole[0]), abs(m - hole[1])) < .8
                if near_hole or any(q[2] - 1 <= j <= q[3] + 1 and q[0] - .6 < m < q[1] + .6 for q in holes): d = min(d, .02); kind = "long" if kind in ("up", "crook") else kind
                if kind == "end": put((*at(m, d - (L - W) / 2 + r.uniform(0, .10)), zz), 1.0, (r.normal() * .05, r.normal() * .05, back + PI / 2 * r.choice([-1, 1]) + r.normal() * .09), .98)
                elif kind == "up": put((*at(m, d + .03), zz + H * .5), .95, (0, PI / 2 + r.normal() * .10, back + r.normal() * .12), 1.0, 1.02); stand.append((m, j + 1))
                else: tilt = r.choice([-1, 1]) * r.uniform(.10, .27) if kind == "crook" else r.normal() * .022; put((*at(m, d), zz), l, (r.normal() * .05, tilt, back + (r.normal() * .11 if not near_hole else 0) + (PI if r.rand() < .5 else 0)))
        return stand
    face(X0 + .2, X1 - .2, lambda u, d: (u, Yf - d), 0, holes); side = lambda s: (lambda v: k * (2.10 + .22 * math.sin(v * 2.1 + s)))
    face(Yf + .25, Yb, lambda u, d: (X0 + .28 - d, u), PI / 2, hi=side(1)); face(Yf + .25, Yb, lambda u, d: (X1 - .28 + d, u), PI / 2, hi=side(2)); face(X0 + .3, X1 - .3, lambda u, d: (u, Yb + d), 0, hi=side(3))
    c = core_mat(); yc = Yf + .34; put_core = lambda x0, x1, z0, z1: box((x1 - x0, .16, z1 - z0), c, ((x0 + x1) / 2, yc, (z0 + z1) / 2), bev=0)   # dark straw behind the front, so no stone shows between two bales
    hs = 2.0 * k if k > 1 else 1.90; cut0 = X0 + .3
    if loose: cut0 = max([cut0] + [q for q in np.arange(X0 + .3, X1 - .3, .1) if loose((q, Yf, 1.0)) or loose((q, Yf, 1.8))]) + .1   # where the front will fall there is no dark core: the castle is really behind it
    xs = sorted({cut0, X1 - .3, *[q for h_ in holes for q in (h_[0] - .02, h_[1] + .02)]}); zs = sorted({0, hs, *[q for h_ in holes for q in (h_[2] * H, (h_[3] + 1) * H)]})
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            if x0 >= cut0 and not any(h_[0] - .03 < (x0 + x1) / 2 < h_[1] + .03 and h_[2] * H < (z0 + z1) / 2 < (h_[3] + 1) * H for h_ in holes): put_core(x0, x1, z0, min(z1, hs))
    bale_wall(max(X0 + .5, cut0), X1 - .9, rows=int(2.44 * k / H + .01), y=Yf + .36, gap=(gap[0] - .05, gap[1] + .05, *gap[2:]) if gap else None, L=L, W=W, H=H, old=old, ends=0, seed=seed + 1, holes=holes[1 if gap else 0:])   # a second row behind, seen through the holes
    for v in np.arange(Yf + .5, Yb - .1, .56):   # what lies on top, round the towers and over the roof
        for u in np.arange(X0 + .5, X1 - .2, 1.0):
            u_, v_ = u + r.normal() * .10, v + r.normal() * .06
            if any(math.hypot(u_ - q * k, v_ - .30 * k) < .52 * k + .34 for q in (xl, xr)): continue
            mid = xl * k < u_ < xr * k; roof = k * (2.94 - 1.02 * abs(u_ / k - (xl + xr) / 2)) if mid else 0; put((u_, v_, max(top(u_) - H * .55, roof + H * .12 if mid else 0) + r.normal() * .05), 1.0, (r.normal() * .10, r.normal() * .10, r.choice([0, PI / 2]) + r.normal() * .25))
            if mid: put((u_, v_, max(top(u_) - H * 1.5, .3)), 1.0, (0, 0, r.normal() * .2))
    P = np.array(P, float); pick, age = r.randint(0, 4, len(P)), r.uniform(*old, len(P)); free_ = np.array([bool(loose and loose(tuple(p))) for p in P]); fix = ~free_; R, S = np.array(R, float), np.array(S, float)
    LOOSE.extend(bale(tuple(P[i]), tuple(R[i]), int(pick[i]), size=tuple(S[i]), old=age[i]) for i in np.nonzero(free_)[0]); o = scatter(bale_patterns(), P[fix], R[fix], S[fix], pick[fix], name="haystack", old=age[fix])
    if wisps:   # handfuls pushed between the bales and thrown over the top
        for i, u in enumerate(np.linspace(X0 + .5, X1 - .5, int(9 * k))): u += r.normal() * .12; w_ = (r.uniform(.30, .46), .24, r.uniform(.08, .15)); hg = r.uniform(.25, .5); y_ = Yf + .02 + r.normal() * .05; (loose and loose((u, Yf, top(u) - .1))) or straw_heap((u, y_, top(u) - .03), w_, int(520 * wisps), seed=40 + i, hang=hg, core=False)
        for q, h in ((xl, hl), (xr, hr)):
            if loose and loose((q, Yf, 1.9)): continue
            for i, a in enumerate((-2.35, -1.57, -.8, .3, 2.6)): straw_heap((q * k + math.cos(a) * .60 * k, .30 * k + math.sin(a) * .60 * k, k * (h + TOWER_STACK) - .02), (.28 * k, .20 * k, .07), int(330 * wisps), seed=70 + i, hang=.30, core=False)
        loose_straw([(0, Yf - .42, 1.5 * k, .13, int(1500 * wisps)), (0, Yf - .8, 1.4 * k, .3, int(500 * wisps))], seed=seed, z=.03, thick=1.15)
    return o


class Rubble:
    """The loose top from break_tower() falls apart into its own stones, with real weight and real bumps (Blender's rigid bodies, run once and written down, so every t gives the same picture).
    top: what break_tower() returned. boom: the second it breaks. push: metres a second at the upper edge, burst: how much they fly apart (0 = they only fall). things: other objects that come down too (cannon, planks), solid: boxes nothing falls through, ((x0, x1, y0, y1, z0, z1), ...).
    Before boom the whole top stands there and you may move it (a knock, a shiver); from boom on only the stones are seen. Call set(t) for every frame."""
    def __init__(s, top, boom, secs=1.2, push=(-1.2, -1.2, .5), things=(), solid=(), roof=None, seed=3, speed=1.2, fill=40, burst=.5):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        sc = bpy.context.scene; bpy.context.view_layer.update(); r = np.random.RandomState(seed); s.top, s.boom = top, boom; s.whole = [o for o in top.children_recursive if o.type == "MESH"]; c0 = V(top.matrix_world.translation); blocks = []; dg = bpy.context.evaluated_depsgraph_get(); R = CASTLE["r"]
        for o in s.whole:
            j = join([o_ for o_ in [link(bpy.data.objects.new("copy", o.data.copy()))] if setattr(o_, "matrix_world", o.matrix_world) is None and bpy.context.view_layer.update() is None]); me = j.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); k, lab = connected_components(coo_matrix((np.ones(len(e)), e.T), (n, n)), False)
            C = np.empty(n * 4, np.float32); me.color_attributes["Col"].data.foreach_get("color", C); C = C.reshape(-1, 4)[:, :3]; Q = np.empty(n * 3, np.float32); me.attributes["rest"].data.foreach_get("vector", Q); Q = Q.reshape(-1, 3); F = [[] for _ in range(k)]
            for p in me.polygons: F[lab[p.vertices[0]]].append((tuple(p.vertices), p.material_index, p.use_smooth))
            for i in range(k):
                ix = np.nonzero(lab == i)[0]; size = np.ptp(v[ix], axis=0)
                if len(ix) < 8 or max(size[:2]) > .75: continue   # full rings and the core: chunks take their place
                m = v[ix].mean(0); at = np.full(n, -1); at[ix] = np.arange(len(ix)); b = mesh("stone", v[ix] - m, [[int(at[q]) for q in f[0]] for f in F[i]], me.materials[F[i][0][1]], C[ix], smooth=F[i][0][2]); b.data.attributes["rest"].data.foreach_set("vector", Q[ix].ravel()); b.location = tuple(m); blocks.append(b)
            bpy.data.objects.remove(j)
        hi = max(b.location.z for b in blocks)
        for i in range(fill): a = r.uniform(0, 6.28); q = r.rand() ** .5 * R * .72; z = r.uniform(.04, 1) * (hi - c0[2] - .25); k = r.uniform(.07, .15); blocks.append(stone_piece((k * 1.5, k, k * .9), (c0[0] + math.cos(a) * q, c0[1] + math.sin(a) * q, c0[2] + z), e=tuple(r.uniform(0, 3, 3)), c=STONE[i % 6], bev=k * .14))
        bpy.context.view_layer.update(); s.things = []
        for o in things:   # a box with the same weight falls, the thing rides on it
            P = np.array([o_.matrix_world @ Vector(q) for o_ in [o, *o.children_recursive] if o_.type == "MESH" for q in o_.bound_box]); lo, hi_ = P.min(0), P.max(0); b = box(tuple(np.maximum(hi_ - lo, .03) * .70), stone_mat(), tuple((lo + hi_) / 2), bev=0); s.things.append((o, b, o.matrix_world.copy())); blocks.append(b)
        walls = [box((x1 - x0, y1 - y0, z1 - z0), stone_mat(), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), bev=0) for x0, x1, y0, y1, z0, z1 in (*solid, (-20, 20, -20, 20, -1.0, .035))]; walls.append(K.cyl(R - .04, c0[2] - .14, stone_mat(), (c0[0], c0[1], 0), n=20))
        if roof: x0, x1, y0, y1, z0, z1 = roof; m = (x0 + x1) / 2; walls.append(mesh("roof", [(x0, y0, z0), (x1, y0, z0), (m, y0, z1), (x0, y1, z0), (x1, y1, z0), (m, y1, z1)], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], stone_mat()))
        bpy.context.view_layer.update(); old = sc.frame_current; s.fps = 60; N = int(secs * s.fps) + 6; pre = bpy.context.preferences.edit; kind = pre.keyframe_new_interpolation_type; pre.keyframe_new_interpolation_type = "LINEAR"; fps = sc.render.fps; sc.render.fps = s.fps
        bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.time_scale, w.substeps_per_frame, w.solver_iterations = speed, 8, 20; w.point_cache.frame_start, w.point_cache.frame_end = 1, N + 4
        for group, typ in ((blocks, "ACTIVE"), (walls, "PASSIVE")):
            with bpy.context.temp_override(selected_objects=group, selected_editable_objects=group, active_object=group[0], object=group[0]): bpy.ops.rigidbody.objects_add(type=typ)
        dt = speed / s.fps
        for b in walls: b.rigid_body.collision_shape, b.rigid_body.friction, b.rigid_body.restitution, b.rigid_body.use_margin, b.rigid_body.collision_margin = "CONVEX_HULL", .8, .12, True, .002; b.hide_render = True
        for b in blocks:
            q = b.rigid_body; d = b.dimensions; q.collision_shape, q.friction, q.restitution, q.use_margin, q.collision_margin, q.mass, q.linear_damping, q.angular_damping = "CONVEX_HULL", .75, .12, True, .001, max(.05, d.x * d.y * d.z * 1200), .02, .12
            p = V(b.location); u = np.clip((p[2] - c0[2]) / 1.1, .05, 1.4); vel = V(push) * (u ** .8) * r.uniform(.65, 1.35) + r.normal(size=3) * .22 + (p - c0) * [burst, burst, 0]; vel = vel * [.30, .85, .8] if any(b is q_ for _, q_, _ in s.things) else vel; e = np.array(b.rotation_euler); spin = r.normal(size=3) * 1.4 + [-vel[1], vel[0], 0]
            for f, x in ((1, -2.0), (3, 0.0)): b.location = tuple(p + vel * dt * x); b.rotation_euler = tuple(e + spin * dt * x); b.keyframe_insert("location", frame=f); b.keyframe_insert("rotation_euler", frame=f)
            for f, on in ((1, True), (3, True), (4, False)): q.kinematic = on; q.keyframe_insert("kinematic", frame=f)
        s.track = np.empty((N, len(blocks), 4, 4))
        for f in range(1, N + 4):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            if f >= 4: s.track[f - 4] = [np.array(b.evaluated_get(dg).matrix_world) for b in blocks]
        for g in (blocks, walls):
            with bpy.context.temp_override(selected_objects=g, selected_editable_objects=g, active_object=g[0], object=g[0]): bpy.ops.rigidbody.objects_remove()
        bpy.ops.rigidbody.world_remove(); [b.animation_data_clear() for b in blocks]; [bpy.data.objects.remove(b) for b in walls]; sc.render.fps = fps; pre.keyframe_new_interpolation_type = kind; sc.frame_set(old); s.blocks = blocks; s.ride = [b for _, b, _ in s.things]
        for o, b, m in s.things: k = blocks.index(b); s.track0 = None; o["rubble"] = k
        s.start = {o["rubble"]: Matrix.Translation(b_loc) for (o, b, m), b_loc in zip(s.things, [Vector(tuple((np.array([o_.matrix_world @ Vector(q) for o_ in [o, *o.children_recursive] if o_.type == "MESH" for q in o_.bound_box]).min(0) + np.array([o_.matrix_world @ Vector(q) for o_ in [o, *o.children_recursive] if o_.type == "MESH" for q in o_.bound_box]).max(0)) / 2)) for o, _, _ in s.things])}
        for b in s.ride: b.hide_render = b.hide_viewport = True
        s.set(-9)
    def set(s, t):
        x = (t - s.boom) * s.fps; on = x >= 0
        for o in s.whole: o.hide_render = on
        i = int(np.clip(x, 0, len(s.track) - 2)); u = float(np.clip(x - i, 0, 1)); A, B_ = s.track[i], s.track[i + 1]
        for k, b in enumerate(s.blocks):
            if b in s.ride: continue
            b.hide_render = not on
            if on: b.matrix_world = Matrix(A[k].tolist()).lerp(Matrix(B_[k].tolist()), u)
        for o, b, m in s.things:
            k = o["rubble"]; o.matrix_world = (Matrix(A[k].tolist()).lerp(Matrix(B_[k].tolist()), u) @ s.start[k].inverted() @ m) if on else m


def yard(state="hidden", size="near", gap=None, rows=None, hedge=True, cover=True, stack=None, **kw):
    """Castle, wall, sky, ground and hedge in one go (grass and camera come per picture). state: "buried" = straw up to the battlements all round, only the silly bits look out (pictures 1, 2, 3 and every later one where he hides it), "hidden" = the old low wall of bales, "open" = no bales.
    With "buried": cover=False leaves out the bale on the cannon's carriage (SLIDER), stack={...} goes to haystack().
    size: "near" as in picture 1, "wide" = castle 1.45 times as big and a wall of five rows at y = -1.1. gap: (x from, x to, lowest row, highest row). Returns the castle."""
    sky(**SUN); ground(); k = WIDE if size == "wide" else 1.0; buried = state == "buried"; c = castle_near(**{**(dict(wings=(0, 0), bay_window=bool(gap), stack=(.26, .42, 2.62)) if buried else {}), **kw}); c.scale = (k,) * 3
    if buried:
        haystack(k, gap, **(stack or {}))
        if cover: bale(tuple(q * k for q in SLIDER["at"]), SLIDER["e"], SLIDER["kind"], size=tuple(q * k for q in SLIDER["size"]), old=.35)
    if state == "hidden":
        if size == "near": bale_wall((-3.4, -3.4, -3.35, -1.22), (3.2, 3.2, 3.2, 1.2), rows=rows or 4, y=WALL_Y, gap=gap, L=BL, W=.55, H=BH, old=(.2, .7), ends=.12)
        else: bale_wall(-5.2, 5.0, rows=rows or 5, y=-1.1, gap=gap, L=BL, W=.55, H=BH, old=(.2, .7), ends=.12, seed=4)
    if hedge: countryside()
    if hedge and buried: countryside(((-17, 11), (-9, 7.5), (-1, 6.8)), 1.25, ((-8.2, 14, 5.5, 5.0), (-13, 21, 6.5, 6.0), (-4.4, 27, 5.5, 5.5)), 8)   # the lane side, seen past the left corner
    return c


def _mound(x, y, r, seed):   # height of a heap at x, y (0 to 1), lumpy
    q = np.hypot(x / r[0], y / r[1]); return np.clip(1 - q ** 1.35, 0, 1) * (1 + .16 * np.sin(x * 5.1 + seed) + .13 * np.sin(y * 6.3 + seed * 2.1) + .08 * np.sin(x * 11 - y * 9))


def rubble_heap(loc=(0, 0), r=(1.0, .8, .75), n=420, seed=1, bricks=.25, tiles=.10, size=(.10, .30), beams=3, loose=60, parent=None):
    """What is left of a wall: a heap of its own stones, some bricks and roof tiles, dust between them, oak beams sticking out. loc: middle on the ground, r: half width, half depth, height. loose: single stones round its foot."""
    g = empty((*loc, 0), parent=parent); rnd = np.random.RandomState(seed + 60); m = 40; u, a = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 2 * PI, 2 * m, endpoint=False), indexing="ij"); x, y = u * r[0] * np.cos(a), u * r[1] * np.sin(a); z = _mound(x, y, r, seed) * r[2] - .05 + .022 * np.sin(x * 31) * np.sin(y * 27); i, j = np.meshgrid(np.arange(m - 1), np.arange(2 * m), indexing="ij"); k = lambda p, q: (p * 2 * m + q % (2 * m)).ravel()
    core = mesh("rubble core", np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)], 1).astype(np.int32), stone_mat(0.0), np.tile(V(col("#8d806a")), (2 * m * m, 1)), g)
    P = []; protos = []
    for q in range(12):   # patterns: 7 stones, 3 bricks, 2 tiles
        c, d = (STONE[q % len(STONE)], tuple(rnd.uniform((.85, .55, .50), (1.25, .85, .75)))) if q < 7 else (("#9c4b35", "#7f3a2a", "#a85c42")[q - 7], (1.05, .50, .34)) if q < 10 else (("#8a3f2c", "#6f3426")[q - 10], (.95, .70, .07)); o = stone_piece(d, (0, 0, 0), None, (0, 0, 0), c, .055 if q < 7 else .03); mo = o.modifiers[0]
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.modifier_apply(modifier=mo.name)
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); q < 7 and o.data.vertices.foreach_set("co", (v * (1 + .10 * np.sin(v[:, [1, 2, 0]] * 7 + q))).ravel()); protos.append(hide(o))
    u = np.sqrt(rnd.uniform(0, 1, n)); a = rnd.uniform(0, 2 * PI, n); x, y = u * r[0] * np.cos(a), u * r[1] * np.sin(a); s_ = rnd.uniform(*size, n) * (1 - .25 * (1 - u)); z = _mound(x, y, r, seed) * r[2] + s_ * rnd.uniform(-.16, .20, n)
    b = rnd.uniform(0, 2 * PI, loose); d = 1 + np.abs(rnd.normal(size=loose)) * .30; X, Y = d * r[0] * np.cos(b), d * r[1] * np.sin(b); S = rnd.uniform(size[0] * .6, size[1] * .75, loose); Z = ground_z(X + loc[0], Y + loc[1]) + S * .26
    pos, sz = np.r_[np.c_[x, y, z], np.c_[X, Y, Z]], np.r_[s_, S]; t = rnd.uniform(size=n + loose); pick = np.where(t < bricks, rnd.randint(7, 10, n + loose), np.where(t < bricks + tiles, rnd.randint(10, 12, n + loose), rnd.randint(0, 7, n + loose))); sz = np.where(pick >= 7, np.clip(sz, .14, .22), sz)
    rot = np.c_[rnd.normal(size=(n + loose, 2)) * np.r_[np.full(n, .55), np.full(loose, .12)][:, None], rnd.uniform(0, 6.28, n + loose)]; scatter(protos, pos, rot, sz, pick, g, "rubble heap")
    for q in range(beams):
        a = rnd.uniform(-2.9, -.2); l = rnd.uniform(.9, 1.5); d = V(math.cos(a) * .75, math.sin(a) * .55, rnd.uniform(.25, .85)); d = d / np.linalg.norm(d); p = V(rnd.uniform(-.45, .45) * r[0], rnd.uniform(-.5, .0) * r[1], 0); p[2] = _mound(p[0], p[1], r, seed) * r[2]; o = box((l, .085, .105), timber_mat(), tuple(p + d * l * .22), parent=g, bev=.010); o.rotation_euler = Vector(d).to_track_quat("X", "Z").to_euler()
    return g


def castle_down(crack=.34, stump=.62, flag_=True):
    """The castle mostly down (picture 19): only the left tower still stands, with a crack at its foot; the gable and the right tower are heaps of their own stones, bricks, tiles and beams, with the stump of the right tower in them.
    Returns (all of it, the loose tower): fell(tower, degrees) tips it over its left edge."""
    root = empty(); x = CASTLE["x"]; root["tower_x"] = x; h, r = CASTLE["h"], CASTLE["r"]
    for i in (0, 1): tower((x[i], .30, 0), r, h[i], seed=i * 3, parent=root, slits=((-1.95, h[i] - .52), (-1.05, h[i] - 1.2)))
    top = break_tower(root, crack, 0); gone = break_tower(root, stump, 1, 9); [bpy.data.objects.remove(o) for o in [*gone.children_recursive, gone]]
    rubble_heap((.12, 1.05), (.90, .80, .95), 460, 3, .34, .16, beams=4, parent=root); rubble_heap((1.38, .30), (.98, .85, .66), 460, 5, .08, .02, beams=1, parent=root); rubble_heap((2.55, .75), (.85, .60, .36), 220, 8, .05, .0, beams=0, parent=root); rubble_heap((-2.15, .75), (.75, .55, .30), 200, 9, .05, .0, beams=0, loose=40, parent=root)
    if flag_: p = empty((1.02, .02, .55), (-.18, .62, .1), root); flag((0, 0, 0), t=.4, parent=p, turn=PI - .12, pole=.95, w=.62, h=.38, c=CASTLE["flag_c"])   # the flag of the right tower, still stuck in the stones
    return root, top


def fell(top, deg, r=None):   # tips the upper part of a tower to the left, over the edge of its foot
    a = math.radians(deg); r = r or CASTLE["r"]; h = V(top["home"]); top.location = (h[0] - r + r * math.cos(a), h[1], h[2] + r * math.sin(a)); top.rotation_euler = (0, -a, 0); return top


# ================================================================ movement
def ease(t, a, b, kind="io"):
    """0 before a, 1 after b. kind: "io" soft at both ends, "in" starts slowly and hits hard, "out" starts fast and stops softly, "over" shoots a little past the end and comes back, "lin"."""
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return {"io": lambda: x * x * (3 - 2 * x), "in": lambda: x ** 2.4, "out": lambda: 1 - (1 - x) ** 2.4, "over": lambda: 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2, "lin": lambda: x}[kind]()


def blend(a, b, k):
    """Between two numbers, points, or whole poses {name: value}. What cannot be mixed (None, words) changes half way."""
    if isinstance(a, dict): return {q: blend(a.get(q, b.get(q)), b.get(q, a.get(q)), k) for q in {**a, **b}}
    if a is None or b is None or isinstance(a, (str, bool)): return a if k < .5 else b
    if hasattr(a, "__len__"): return tuple(blend(p, q, k) for p, q in zip(a, b, strict=True))
    return a + (b - a) * k


def keys(t, *frames):
    """keys(t, (time, value), (time, value, kind), ...): the value at time t; every key says how the way to it feels (see ease)."""
    if t <= frames[0][0]: return frames[0][1]
    for p, q in zip(frames, frames[1:]):
        if t < q[0]: return blend(p[1], q[1], ease(t, p[0], q[0], q[2] if len(q) > 2 else "io"))
    return frames[-1][1]


@memo
def dust_mat(c="#efe5cf", glow=.62):   # a soft ball of dust: nothing at the rim, lumps inside; how thick it is comes from the colour (alpha) of the object
    N = Nodes("dust"); v = N.n("TexCoord").outputs["Object"]; f = N.math("POWER", N.math("SUBTRACT", 1.0, N.n("LayerWeight", {"Blend": .5}).outputs["Facing"]), 3.5); n = noise(N, v, 1.7, 5); k = N.math("MULTIPLY", f, ramp(N, n, [(.34, .0), (.80, 1.0)])); k = N.math("MULTIPLY", k, N.n("ObjectInfo").outputs["Alpha"])
    d = N.n("BsdfDiffuse", {"Color": rgb(c)}); g = N.n("BsdfTranslucent", {"Color": rgb(c)}); e = N.n("Emission", {"Color": rgb(c), "Strength": glow}); m = N.n("MixShader", {0: .72, 1: N.n("MixShader", {0: .4, 1: d.outputs[0], 2: g.outputs[0]}).outputs[0], 2: e.outputs[0]});   # mostly its own light: thin dust in the sun has no dark side
    return N.done(N.n("MixShader", {0: k, 1: N.n("BsdfTransparent").outputs[0], 2: m.outputs[0]}))


class Dust:
    """Puffs of dust that shoot out, slow down, swell and thin out. bursts: ((time, place, spread, speed, speed spread, how many, size), ...); life: seconds until it is gone. glow: how much light of its own, 6 = fire. Call set(t) for every frame."""
    def __init__(s, bursts, seed=2, life=1.1, c="#efe5cf", thick=1.0, glow=.62):
        r = np.random.RandomState(seed); s.q = []; s.life, s.thick = life, thick
        for t, at, sp, v, vs, n, size in bursts:
            for _ in range(n): o = K.ball(1, dust_mat(c, glow), n=32); o.rotation_euler = tuple(r.uniform(0, 6, 3)); o.visible_shadow = False; s.q.append((o, t + r.rand() * .04, V(at) + r.normal(size=3) * V(sp), V(v) + r.normal(size=3) * V(vs), size * r.uniform(.6, 1.3)))
        s.set(-9)
    def set(s, t):
        for o, t0, p, v, size in s.q: a = t - t0; o.hide_render = not 0 < a < s.life; x = max(a, 0); o.location = tuple(p + v * .22 * (1 - math.exp(-x / .22)) + [0, 0, .10 * x]); o.scale = (size * (.35 + 1.0 * (1 - math.exp(-x / .25)) + .35 * x),) * 3; o.color = (1, 1, 1, s.thick * max(0, 1 - x / s.life) ** 1.3)


class Falling:
    """Straw (or anything thin) in the air: thrown, slowed down by the air, lies still where it lands. Same picture for the same t, whatever was drawn before.
    bursts: ((time, place, spread, speed, speed spread, how many), ...). thick: 1.5 to be seen on a phone. sink: metres a second at which it comes down. Call set(t) for every frame."""
    def __init__(s, bursts, seed=3, floor=.05, last=.0, thick=1.0, sink=(.9, 1.9), name="falling"):
        r = np.random.RandomState(seed); P, S, T = [], [], []
        for t, at, sp, v, vs, n in bursts: P.append(V(at) + np.clip(r.normal(size=(n, 3)), -1.8, 1.8) * V(sp)); S.append(V(v) + r.normal(size=(n, 3)) * V(vs)); T.append(t + r.rand(n) * last)
        s.P, s.S, s.T = np.concatenate(P), np.concatenate(S), np.concatenate(T); n = len(s.P); D = r.normal(size=(n, 3)); s.sink = r.uniform(*sink, n); s.axis = r.normal(size=(n, 3)); s.axis /= np.linalg.norm(s.axis, axis=1)[:, None]; s.spin = r.uniform(-9, 9, n)
        s.o = strands(np.zeros((n, 3)), D, np.tile(-Z3, (n, 1)), r.uniform(.07, .19, n), r.uniform(.0028, .0046, n) * thick, straw_colours(r, n), straw_mat(), r.uniform(0, .010, n), name=name, rings=5)
        q = np.empty(len(s.o.data.vertices) * 3, np.float32); s.o.data.vertices.foreach_get("co", q); s.v = q.reshape(n, -1, 3); s.floor = floor; g = np.linspace(0, 6, 400); z = np.stack([s._z(x) for x in g], 1); hit = z < s._ground()[:, None]; s.land = np.where(hit.any(1), g[hit.argmax(1)], 99.0); s.set(-9)
    def _z(s, x): tau = s.sink / 9.81; return s.P[:, 2] - s.sink * x + (s.S[:, 2] + s.sink) * tau * (1 - np.exp(-x / tau))
    def _ground(s): tau = s.sink / 9.81; q = s.P + s.S * tau[:, None]; return ground_z(q[:, 0], q[:, 1]) + s.floor
    def set(s, t):
        a = t - s.T; x = np.clip(a, 0, s.land); tau = s.sink / 9.81; c = s.P + s.S * (tau * (1 - np.exp(-x / tau)))[:, None]; c[:, 2] = s._z(x); w = (s.spin * x)[:, None, None]; k = s.axis[:, None]; v = s.v
        v = v * np.cos(w) + np.cross(np.broadcast_to(k, v.shape), v) * np.sin(w) + k * (v * k).sum(-1, keepdims=True) * (1 - np.cos(w)); v = (v * (a >= 0)[:, None, None] + c[:, None]); v[a < 0] = (0, 0, -9); s.o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); s.o.data.update()


def short_main(pics, doc=""):
    """Stills of the short version. pics: {"12b": (picture function, the moment that tells it, second of its cut, second of its end)}. A picture function builds everything once and gives back frame(t), t = seconds of docs/castle-short.md.
    python src/castle_short_end.py --pic 12b [--at 16.95] --out FILE_OR_FOLDER [--scale .5625] [--samples 10] [--threads 2] [--crop l,t,r,b]"""
    import argparse
    a = argparse.ArgumentParser(description=doc); a.add_argument("--pic", required=True); a.add_argument("--at"); a.add_argument("--out", required=True); a.add_argument("--scale", type=float, default=.5625); a.add_argument("--samples", type=int, default=10); a.add_argument("--noise", type=float, default=.08); a.add_argument("--threads", type=int, default=2); a.add_argument("--crop", type=lambda s: [float(k) for k in s.split(",")]); a = a.parse_args(); out = Path(a.out)
    for k in a.pic.split(","):
        make, tell, t0, t1 = pics[k]; reset(); frame = make()
        for t in [float(q) for q in a.at.split(",")] if a.at else [tell]: assert t0 - 1e-6 <= t <= t1, (k, t); frame(t); render(out if out.suffix == ".png" else out / f"{k}_{t:05.2f}.png", 720, 1280, samples=a.samples, scale=a.scale, threads=a.threads, noise_limit=a.noise, crop=a.crop)
