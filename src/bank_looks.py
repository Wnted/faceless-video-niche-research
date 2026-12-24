"""Real strands and living skin for the figures of the bank story: hair, stubble and brows as thousands of single hairs (Blender curves),
and masks for the skin (red nose and cheeks, tired eyes, beard shadow). All made in code from the CC0 bodies, nothing drawn from a photo."""
import math
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
import bank_people as P

STYLE = {  # n hairs, length in m, hairline (front height, temple height in degrees above the ears), how messy, colour (melanin, redness, grey share)
 "man": dict(n=30000, len=.070, front=40, temple=49, back=-32, side=-12, mess=1.0, comb=(.55, -.70, .15), lift=.85, mel=.80, red=.35, grey=.04, r=.000085, stubble=16000, sl=.0026),
 "clerk": dict(n=30000, len=.15, front=33, temple=31, back=-26, side=-4, mess=.28, comb="bun", lift=.05, mel=.55, red=.45, grey=.10, r=.00008),
 "lawyer": dict(n=11000, len=.060, front=58, temple=68, back=-30, side=-10, mess=.25, comb="side", lift=.14, mel=.35, red=.2, grey=.62, r=.00008, stubble=0),
 "junior": dict(n=26000, len=.030, front=33, temple=38, back=-30, side=-14, mess=.55, comb=(.1, -.55, .5), lift=.75, mel=.42, red=.75, grey=0, r=.00008, stubble=0),
 "judge": dict(n=24000, len=.085, front=35, temple=36, back=-30, side=-8, mess=.45, comb="set", lift=.42, mel=.12, red=.1, grey=.85, r=.00008),
}
unit = lambda a: a / np.maximum(1e-9, np.linalg.norm(a, axis=-1, keepdims=True))


def marks(p, V):
    """Places in the face of the resting figure: eyes, nose, mouth, middle of the head."""
    e = V["HighPolyEyes"]; L, R = e[e[:, 0] > 0].mean(0), e[e[:, 0] < 0].mean(0); t = V["Teeth_Base"]; b = V["body"]; mid = (L + R) / 2; h = b[(b[:, 2] > mid[2] - .06)]
    n = b[(np.abs(b[:, 0]) < .012) & (b[:, 2] < mid[2] - .01) & (b[:, 2] > mid[2] - .06)]; tip = n[np.argmin(n[:, 1])]; m = np.array([0, tip[1] + .018, t[:, 2].mean()])
    return dict(L=L, R=R, mid=mid, tip=tip, mouth=m, top=h[:, 2].max(), c=np.array([0, (h[:, 1].min() + h[:, 1].max()) / 2 + .012, mid[2] + .012]))

def masks(name, b, k):
    """Per point of the body: red, beard, dark under the eyes, forehead."""
    g = lambda c, s: np.exp(-(((b - np.asarray(c)) / np.asarray(s)) ** 2).sum(1)); z = b[:, 2]; ch = lambda s: (s * .040, k["mid"][1] + .012, k["mid"][2] - .040)
    red = .9 * g(k["tip"], (.015, .02, .014)) + .55 * (g(ch(1), (.020, .04, .018)) + g(ch(-1), (.020, .04, .018))) + .8 * (np.abs(b[:, 0]) > .080) * (np.abs(z - k["mid"][2]) < .06)
    bag = sum(g((e[0], e[1] - .008, e[2] - .017), (.017, .03, .0085)) + .55 * g((e[0] * .62, e[1], e[2] - .004), (.007, .03, .012)) for e in (k["L"], k["R"]))
    s = lambda x, a, c: np.clip((x - a) / (c - a), 0, 1); line = k["mouth"][2] + .004 + np.clip((np.abs(b[:, 0]) - .030) / .045, 0, 1.2) * .062   # the beard climbs towards the ears
    beard = s(line - z + .010, 0, .012) * s(z, k["mouth"][2] - .105, k["mouth"][2] - .055) * s(k["mid"][1] + .115 - b[:, 1], 0, .02) * (np.abs(b[:, 0]) < .085); lip = np.exp(-((b[:, 0] / .027) ** 4 + ((z - k["mouth"][2]) / .0095) ** 4)) * (b[:, 1] < k["mid"][1] + .02)
    fore = g((0, k["mid"][1] - .01, k["mid"][2] + .055), (.045, .05, .022))
    return np.stack([np.clip(x, 0, 1) for x in (red, beard * (1 - np.clip(lip * 1.4, 0, 1)), bag, fore)], 1)

def tris(f):
    a = f[:, [0, 1, 2]]; b = f[:, [0, 2, 3]]; b = b[(b[:, 0] != b[:, 2]) & (b[:, 1] != b[:, 2])]; return np.concatenate([a, b])

def scatter(V, T, w, n, rng):
    """n roots on the triangles T, more where the weight w of the corners is high."""
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ar = np.linalg.norm(np.cross(B - A, C - A), axis=1) * w[T].mean(1); i = rng.choice(len(T), n, p=ar / ar.sum()); u = rng.random((n, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); bc = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); return i, bc

def curves(name, pts, r, mat, parent):
    """pts n x k x 3 -> one object of curves, thin at the tip."""
    n, k = pts.shape[:2]; h = bpy.data.hair_curves.new(name); h.add_curves([k] * n); h.position_data.foreach_set("vector", pts.astype(np.float32).ravel())
    a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", np.tile(np.linspace(1, .35, k) * r, n).astype(np.float32)); h.materials.append(mat); o = bpy.data.objects.new(name, h); bpy.context.scene.collection.objects.link(o); o.parent = parent; return o

def hair_mat(mel, red, grey, rough=.32):
    m = bpy.data.materials.new("strands"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); b = t.nodes.new("ShaderNodeBsdfHairPrincipled"); b.parametrization = "MELANIN"; b.inputs["Melanin Redness"].default_value = red; b.inputs["Roughness"].default_value = rough; b.inputs["Random Roughness"].default_value = .3
    i = t.nodes.new("ShaderNodeHairInfo"); r = t.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; r.color_ramp.interpolation = "CONSTANT" if 0 < grey < 1 else "LINEAR"; e[0].color = (.05,) * 3 + (1,); e[1].position = max(.001, grey); e[1].color = (mel,) * 3 + (1,)
    if not grey: e[0].color = (mel * .85,) * 3 + (1,)
    q = t.nodes.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; s = t.nodes.new("ShaderNodeMath"); s.operation = "FRACT"; q.inputs[1].default_value, q.inputs[2].default_value = 17.3, .2; w = t.nodes.new("ShaderNodeMath"); w.operation = "MULTIPLY"; j = t.nodes.new("ShaderNodeMath"); j.operation = "MULTIPLY_ADD"; j.inputs[1].default_value, j.inputs[2].default_value = .3, .85
    L = t.links.new; L(i.outputs["Random"], r.inputs[0]); L(i.outputs["Random"], q.inputs[0]); L(q.outputs[0], s.inputs[0]); L(s.outputs[0], j.inputs[0]); L(r.outputs[0], w.inputs[0]); L(j.outputs[0], w.inputs[1]); L(w.outputs[0], b.inputs["Melanin"]); L(b.outputs[0], o.inputs[0]); return m


class Strands:
    """The hair of one figure. follow(V) moves it with the posed body."""
    def __init__(s, name, person, V, root, k):
        q = STYLE[name]; s.p = person; rng = np.random.default_rng(len(name) * 7 + 3); b = V["body"]; T = tris(person.f); T = T[(b[T][:, :, 2] > k["mid"][2] - .16).all(1) & (T < len(b)).all(1)]; s.obs = []
        c = k["c"]; d = b - c; az = np.degrees(np.arctan2(np.abs(d[:, 0]), -d[:, 1])); el = np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))); wob = 3.0 * np.sin(d[:, 0] * 190 + 1) + 2.2 * np.sin(d[:, 0] * 430 + d[:, 1] * 260)
        line = np.interp(az, [0, 22, 45, 66, 80, 93, 104, 125, 150, 180], [q["front"], q["front"] + 2, q["temple"], q["front"] - 8, 8, q["side"], 12, 2, q["back"] + 6, q["back"]]) + wob; soft = 7 if name != "lawyer" else 11; w = np.clip((el - line) / soft + .15, 0, 1); w *= ~((np.abs(d[:, 0]) > .078) & (el < 14) & (az > 84) & (az < 118))
        if name == "man": w *= 1 - .45 * np.exp(-((az - 38) / 14) ** 2) * (el < 72)
        if name == "lawyer": w *= 1 - .75 * np.clip((el - 62) / 18, 0, 1) * (d[:, 1] > -.05)
        ti, bc = scatter(b, T, w, q["n"], rng); X = (b[T[ti]] * bc[..., None]).sum(1); N_ = unit(np.cross(b[T[ti, 1]] - b[T[ti, 0]], b[T[ti, 2]] - b[T[ti, 0]])); N_ *= np.sign((N_ * (X - c)).sum(1, keepdims=True))
        bvh = BVHTree.FromPolygons(b.tolist(), T.tolist()); K = 9; ng = 420 if q["mess"] > .4 else 700; gi = rng.choice(len(X), ng, replace=False); own = np.concatenate([np.argmin(((c_[:, None] - X[gi][None]) ** 2).sum(-1), 1) for c_ in np.array_split(X, 12)])
        L = q["len"] * rng.uniform(.72, 1.1, len(X)); gn = rng.normal(0, 1, (ng, 3)); near = np.clip((el[T[ti]].mean(1) - line[T[ti]].mean(1)) / 26, 0, 1); azx = az[T[ti]].mean(1)
        if name in ("man", "junior", "lawyer"): L *= np.where(azx > 70, .30 + .70 * near, 1)   # short at the sides and the neck
        bun = c + np.array([0, .088, .012])
        if q["comb"] == "bun": D = bun - X
        elif q["comb"] == "side": D = np.stack([np.where(X[:, 0] > .032, .9, -.95), np.full(len(X), .25), -.25 * np.abs(X[:, 0]) / .06], 1)
        elif q["comb"] == "set": D = np.stack([np.sign(X[:, 0] - .02) * .55, np.full(len(X), .75), np.full(len(X), -.35)], 1)
        else: D = np.tile(np.array(q["comb"], float), (len(X), 1)); D += np.stack([np.zeros(len(X)), 1.2 * np.clip(X[:, 1] - c[1], 0, .1) / .1, -1.1 * np.clip((azx - 60) / 40, 0, 1)], 1)
        D = D + gn[own] * q["mess"] * .42 + rng.normal(0, .07 + .10 * q["mess"], D.shape); pts = np.zeros((len(X), K, 3)); pts[:, 0] = x = X - N_ * .001; n = N_; seg = (L / (K - 1))[:, None]; gap = rng.uniform(.0008, .0075 if q["mess"] > .4 else .0040, len(X)) * (1 + 1.6 * q["lift"])
        cur = rng.normal(0, 1, (ng, 3))[own] * .22 * q["mess"]
        for j in range(1, K):
            u = j / (K - 1); tan = unit(D - n * (D * n).sum(1, keepdims=True)); up = q["lift"] * (1 - u) ** 1.2 + .05; x = x + unit(tan + n * up + cur * u + np.array([0, 0, -.25 * u])) * seg; y = x.tolist(); m = np.zeros_like(x)
            if q["comb"] == "bun": D = bun - x
            for i_, z in enumerate(y):
                f = bvh.find_nearest(z); a, nn = np.array(f[0]), np.array(f[1]); nn = nn if nn @ (a - c) > 0 else -nn; h = (x[i_] - a) @ nn; mn = gap[i_] * min(1, u * 3); m[i_] = nn
                if h < mn: x[i_] += nn * (mn - h)
            n = unit(m); pts[:, j] = x
        tip = pts[gi][own]; t = (np.linspace(0, 1, K) ** 1.5 * (.55 if q["mess"] > .4 else .25))[None, :, None]; pts = pts * (1 - t) + (tip + (X - X[gi][own])[:, None] * .35) * t   # locks
        if q["comb"] == "bun":   # a tight knot at the back
            a = rng.uniform(0, 6.283, 5200); ph = rng.uniform(0, 6.283, 5200); rr = .030 * np.sqrt(rng.uniform(.55, 1, 5200)); s_ = np.linspace(0, 2.4, K); knot = np.stack([bun + np.stack([(.018 + rr * np.cos(ph + v * .8)) * np.cos(a + v), .012 + rr * np.sin(ph + v * .8) * .8, (.018 + rr * np.cos(ph + v * .8)) * np.sin(a + v)], 1) for v in s_], 1); pts = np.concatenate([pts, knot])
        i = P.IX["head"]; s.H = person.H[i]; m = hair_mat(q["mel"], q["red"], q["grey"]); s.head = P_empty(root); o = curves("hair", pts - s.H, q["r"], m, s.head); s.obs.append(o); s.st = None
        if q.get("stubble"):
            mk = masks(name, b, k)[:, 1]; Tb = tris(person.f); Tb = Tb[(mk[np.minimum(Tb, len(b) - 1)] > .02).any(1)]; ti, bc = scatter(b, Tb, mk ** 1.3, q["stubble"], rng); ln = q["sl"] * rng.uniform(.4, 1.1, len(ti)); s.st = (Tb[ti], bc, ln, rng.normal(0, .35, (len(ti), 3))); s.sob = curves("stubble", np.zeros((len(ti), 3, 3)), .00006, hair_mat(.78, .4, .12, .4), root); s.obs.append(s.sob)
    def follow(s, V):
        P0, R = s.p.bone("head"); from mathutils import Matrix, Vector; s.head.matrix_local = Matrix.Translation(Vector(P0)) @ Matrix(R.tolist()).to_4x4()
        if s.st:
            T, bc, ln, j = s.st; b = V["body"]; A, B, C = b[T[:, 0]], b[T[:, 1]], b[T[:, 2]]; X = A * bc[:, :1] + B * bc[:, 1:2] + C * bc[:, 2:]; n = unit(np.cross(B - A, C - A)); dn = R @ np.array([0, -.1, -1.0]); d = unit(n * .75 + dn * .7 + j); q = np.stack([X - n * .0004, X + n * .0003 + d * ln[:, None] * .5, X + n * .0003 + d * ln[:, None] + dn * ln[:, None] * .15], 1); s.sob.data.position_data.foreach_set("vector", q.astype(np.float32).ravel()); s.sob.data.update_tag()

def P_empty(parent): o = bpy.data.objects.new("e", None); bpy.context.scene.collection.objects.link(o); o.parent = parent; return o
