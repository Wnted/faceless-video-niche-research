"""Craig, the lobster with a lanyard: figure, his tank and his pictures. python src/series_craig.py --out DIR"""
from series_people import *

SHELL, SPOT, RUST, CREAM, SHIRT, TEAL, BAND = "#BE8C48", "#5A3C20", "#D0662A", "#E9DBB8", "#F7F7F2", "#00A7A0", "#FFC61A"
STALKS = dict(up=((-.062, .0, 1), (.062, .0, 1)), lean=((-.055, -.75, .8), (.055, -.75, .8)), cross=((.62, -.12, .8), (-.62, .12, .8)), back=((-.2, .95, .25), (.2, .95, .25)), droop=((-.95, -.35, .05), (.95, -.35, .05)))


def speckle(C, m, amt=.42, size=.0075): return C.tint(free(lambda P: (amt - wob(P, size, 4)) * .01, [-9] * 3, [9] * 3), SPOT, .003, .85)


def craig(at=(0, 0, 0), turn=0, stalks="up", gaze=(0, 0), mouth=(.0, .0), hands=None, claws=None, tie_=False, h=.0013, blush=0.0, feel=None, lean=(0, 0, 0), size=1.0, head_e=(0, 0, 0), wide=1.0):
    """mouth = (open, smile). hands = {L/R: (target, palm, name)}. claws = {L/R: (wrist, direction)}. stalks = a name or two directions."""
    root = empty(at, (0, 0, math.radians(turn)), size=size); up = empty((0, 0, .10), [math.radians(k) for k in lean], root); Z = lambda *q: V(*q) - V(0, 0, .10); sh, paint = mat(None, .33, coat=.55, feel="shell", sss=.06, radius=.004), mat(None, .33, coat=.5)
    # body under the shirt, two legs, tail that curls out to the right
    B = Clay(SHELL); B.add(ell(Z(0, .005, .13), (.066, .058, .050)))
    for i in range(3): B.add(ring(Z(0, .005, .125 - .017 * i), .060 - .008 * i, .008, (0, 0, 0), (1, .88)), CREAM if i % 2 else SHELL, k=.004)
    for q in (-1, 1):   # the folded middle legs, lying flat on the belly
        for i in range(2): z = .122 - .022 * i; B.add(path([Z(q * .058, -.020, z), Z(q * .036, -.050 + .004 * i, z - .004), Z(q * .012, -.054 + .006 * i, z + .006)], [.0065, .0055, .0035]), RUST, k=.002)
    T = [V(.01, .05, .118), V(.050, .088, .088), V(.098, .098, .064), V(.140, .088, .054), V(.172, .070, .056)]
    for i, (p, r) in enumerate(zip(bez(T, 6), np.linspace(.043, .024, 6))): B.add(ell(Z(p), (r * .80, r, r), frame(x=unit(bez(T, 6)[min(i + 1, 5)] - bez(T, 6)[max(i - 1, 0)]), z=(0, 0, 1))), k=.003); B.add(ring(Z(p), r * .97, .0032, frame(x=(0, 1, 0), z=unit(bez(T, 6)[min(i + 1, 5)] - bez(T, 6)[max(i - 1, 0)]))), RUST, k=.002)
    for i, a in enumerate((-62, -30, 0, 30, 62)):
        d = V(math.cos(math.radians(a)), -.25, math.sin(math.radians(a))); c = V(.186, .062, .060) + d * .034; B.add(ell(Z(c), (.036, .0055 + .001 * (i == 2), .0175), frame(x=d, y=(.25, 1, 0))), RUST if i % 2 else SHELL, k=.0015); B.add(cap(Z(c - d * .02), Z(c + d * .028), .0032, .002), SPOT, k=.004)
    speckle(B, 0).mesh(sh, h, up, "body"); G = Clay(SHELL)
    for q in (-1, 1): a, k, f = V(q * .034, .005, .105), V(q * .050, -.012, .060), V(q * .044, -.006, .010); G.add(cap(a, k, .013, .011)).add(ell(k, .0125), RUST, k=.004).add(cap(k, f, .0105, .008), k=.004).add(ell((q * .046, -.020, .008), (.014, .024, .008)), RUST, k=.005)
    speckle(G, 0).mesh(sh, h, root, "legs")
    # shirt
    S = Clay(SHIRT); S.add(rbox(Z(0, .004, .205), (.075, .064, .088), .058, (0, 0, 0), .12)); S.cut(half(Z(0, 0, .128), (0, 0, -1)), k=.002)
    for q in (-1, 1): S.add(cap(Z(q * .050, .004, .262), Z(q * .104, -.012, .236), .030, .034), k=.018); S.cut(both(half(Z(q * .110, -.014, .232), (q * .9, -.1, -.35)), half(Z(q * .06, 0, .2), (q, 0, 0))), "#cfcfca", k=.0015)
    base = Clay(SHIRT); base.ops = list(S.ops); S.add(path([V(0, base.front(0, z), z) for z in np.linspace(.026, .165, 9)], .0035), k=.003); 0
    y = base.front(.040, .108); S.add(rbox((.040, y, .108), (.019, .0025, .020), .002, (0, 0, .42)), k=.0015).add(rbox((.040, y - .0008, .125), (.0195, .003, .003), .002, (0, 0, .42)), k=.0008)
    folds(S, .0016, .030, 2).mesh(mat(None, .62, feel="cloth", scale=3.2, amount=.8), h, up, "shirt")
    for z in (.045, .078, .140): cyl(.0042, .0018, mat("#d9d6cb", .3, coat=.5), (0, base.front(0, z) - .0028, z), (PI / 2, 0, 0), up)
    cyl(.0032, .040, mat("#1d3fae", .25, coat=.6), (.033, y - .0065, .104), (.10, .02, 0), up); box((.0022, .002, .020), mat("#e8e8ee", .2, metal=1), (.033, y - .0108, .134), parent=up, bev=.0008)
    K = Clay(SHIRT); K.add(ring(Z(0, .002, .283), .050, .0065, (0, 0, 0), (1, .9)))
    for q in (-1, 1): K.add(rbox(Z(q * .027, -.054, .268), (.021, .0028, .020), .0025, (-.40, q * .62, q * -.38)), k=.004)
    K.mesh(mat(None, .62, feel="cloth", scale=3.2, amount=.8), h, up, "collar")
    if tie_: tie(up, base, .162, .050, "#A8442A", .020, .0105, "#d9793f")
    # lanyard and badge
    zz = np.linspace(.170, .066, 9); L = Clay(TEAL)
    for q in (-1, 1): X = q * (.040 * (1 - np.linspace(0, 1, 9) ** 1.1) + .004); Y = base.front(X, zz) - .0035; pts = np.stack([X, Y, zz], 1); L.add(path(np.vstack([[q * .044, -.020, .186], pts]), .0043), k=0)
    yb = float(base.front(0, .060)) - .006; L.mesh(mat(None, .5, feel="cloth", scale=4), .0011, up, "lanyard"); bd = empty((0, yb - .003, .066), (-.10, .10, 0), up); box((.010, .004, .012), mat("#cfd4da", .2, metal=1), (0, 0, -.001), parent=bd, bev=.001)
    box((.064, .004, .082), mat("#ffffff", .35, coat=.5), (0, 0, -.046), parent=bd, bev=.003); box((.064, .0045, .017), mat(TEAL, .35, coat=.5), (0, -.0004, -.0135), parent=bd, bev=.002); ink = mat("#14131f", .6)
    text("CRAI", .0225, ink, (-.0085, -.0030, -.046), (PI / 2, .05, 0), bd, "PermanentMarker.ttf"); text("G", .0180, ink, (.0240, -.0030, -.0435), (PI / 2, -.22, 0), bd, "PermanentMarker.ttf")
    # head
    he = empty(Z(0, 0, .345), [math.radians(k) for k in head_e], up); H = Clay(SHELL); H.add(ell((0, 0, .008), (.082, .070, .060))).add(ell((0, -.014, -.024), (.070, .060, .036)), k=.02).add(cap((0, .006, -.03), (0, .006, -.075), .045), CREAM, k=.01)
    H.add(ell((0, .012, .050), (.026, .044, .016)), k=.016).add(cap((0, -.045, .052), (0, -.078, .046), .0095, .0035), RUST, k=.007); H.tint(ell((0, -.040, -.045), (.060, .055, .026)), CREAM, .012); speckle(H, 0)
    op, sm = mouth; mw, mz = .030 * wide, -.018; mid = lambda u: mz + sm * mw * (u * u - .4); hb = Clay(); hb.ops = list(H.ops); arch = lambda u: np.maximum(1 - np.abs(u) ** 5, 0); yy = float(hb.front(0, mz))
    U = np.linspace(-1, 1, 13); H.add(path(np.stack([U * mw * 1.08, hb.front(U * mw * 1.08, mid(U) - op * .6) + .001, mid(U) - op * .55 * arch(U) - .003], 1), .0035), k=.004)
    H.cut(free(lambda P: np.max([np.abs(P[:, 2] - mid(np.clip(P[:, 0] / mw, -1.1, 1.1)) + op * .1) - (.0014 + op / 2) * np.maximum(arch(np.clip(P[:, 0] / mw, -1.1, 1.1)), .02), np.abs(P[:, 0]) - mw, P[:, 1] - yy - .020], 0) * .8, (-mw, yy - .03, mz - .03), (mw, yy + .02, mz + .03)), "#33110f", .0025)
    for q in (-1, 1): H.add(ell((q * .062, -.028, -.012), (.016, .018, .013)), k=.010)   # cheeks where the feelers sit
    H.mesh(sh, min(h, .0011), he, "head"); D = STALKS[stalks] if isinstance(stalks, str) else stalks; em = eye_mat("#FFF6DC", box_=(.46, .27)); F_ = Clay(SHELL)
    if op > .012: ball((.017 * wide, .012, op * .22), mat("#c9654a", .35, sss=.2), (0, yy + .016, mz - op * .46), parent=he)
    for q, d in zip((-1, 1), D):
        a, d = V(q * .046, -.018, .050), unit(d); e = a + d * .080 + V(0, -.010, 0) * (d[2] > .5); m = (a + e) / 2 + V(q * .006, .006, 0); F_.add(ell(a, (.014, .014, .010)), RUST, k=.006).add(path(bez([a, m, e], 7), np.linspace(.0085, .0068, 7), .004), k=.004).add(ell(e - d * .014, .0105), RUST, k=.004)
        g = V(gaze[0 if q < 0 else 1]) if hasattr(gaze[0], "__len__") else V(gaze); o = e + d * .010; b = ball(.0268, em, o, (math.radians(-g[1]), 0, math.radians(g[0])), he, 64); ball(.0036, glowing("#ffffff", 2.4), o + unit((-.56, -.52, .72)) * .0262, parent=he, n=16); ball(.0018, glowing("#ffffff", 2), o + unit((.35, -.90, -.25)) * .0268, parent=he, n=12)
    speckle(F_, 0).mesh(sh, h, he, "stalks"); fe = feel or (((-.068, -.045, -.004), (-.125, -.065, .090), (-.250, -.040, .250)), ((.068, -.045, -.004), (.125, -.065, .090), (.250, -.040, .250)))
    for p in fe: pts = bez(p, 22); tubes([(pts, np.linspace(.0052, .0030, 22) * (1 + .10 * np.cos(np.arange(22) * PI)), [RUST, SPOT, RUST, "#e58a45"])], mat(None, .4, coat=.4), 12, he); ball(.0095, paint if False else mat(RUST, .35, coat=.5), p[0], parent=he, n=24)
    # claws, held up like a man showing two fish
    cw = {**dict(L=((-.150, -.040, .235), (-.22, -.05, 1)), R=((.150, -.040, .235), (.22, -.05, 1))), **(claws or {})}
    for q, n, w, hh in ((-1, "L", .130, .200), (1, "R", .055, .150)):
        o, d = cw[n]; o, d = Z(o), unit(d); M = frame(y=unit(V(0, 1, 0) - d * d[1]), z=d); s_ = Z(q * .100, -.012, .238); C = Clay(SHELL); e = (s_ + o) / 2 + V(q * .010, .004, -.034); fat = w > .1
        C.add(cap(s_, e, .013, .0145)).add(ell(e, .0165), RUST, k=.004).add(cap(e, o, .014, .016), k=.004).add(ell(o, .0185 if fat else .015), RUST, k=.004); g = lambda x, y, z: o + M @ V(x, y, z)
        C.add(ell(g(0, 0, hh * .34), (w * .47, w * .27, hh * .34), M), k=.008).add(ell(g(q * w * .12, 0, hh * .66), (w * .33, w * .215, hh * .345), M @ rot((0, q * -.10, 0))), k=.012); t = ell(g(-q * w * .26, -.002, hh * .64), (w * .19, w * .17, hh * .30), M @ rot((0, q * .10, 0)))   # hand, big finger, thumb
        gap = path([g(-q * w * .06, -w * .3, hh * .38), g(-q * w * .13, -w * .3, hh * .62), g(-q * w * .06, -w * .3, hh * .97)], w * .035); gp = path([g(-q * w * .06, 0, hh * .40), g(-q * w * .13, 0, hh * .62), g(-q * w * .05, 0, hh * .99)], w * .030); C.add(t, k=.006); C.cut(free(lambda P, g_=gp.f, M=M, o=o: g_(((P - o) @ M * (1, 0, 1)) @ M.T + o), gp.lo - .05, gp.hi + .05), SPOT, k=.004)
        for i in range(5 if fat else 4): z = hh * (.47 + .095 * i); C.add(ell(g(-q * w * (.085 if i % 2 else .115), -w * .17, z), w * (.035 if fat else .05)), CREAM, k=.002)
        C.tint(free(lambda P, o=o, d=d, hh=hh: hh * .96 - (P - o) @ d, [-9] * 3, [9] * 3), RUST, .035, .75); C.tint(ell(g(0, w * -.25, hh * .12), (w * .4, w * .2, hh * .10), M), CREAM, .02, .5); speckle(C, 0, .36)
        if blush: C.tint(free(lambda P, o=o, d=d, hh=hh: hh * .72 - (P - o) @ d, [-9] * 3, [9] * 3), "#D9583B", .05, blush)
        C.mesh(sh, h * (1.1 if fat else 1), up, "claw"); R = Clay(BAND); zz = hh * .62; f = V(w * .485 if fat else w * .50, w * .275 if fat else w * .30)
        R.add(free(lambda P, o=o, M=M, f=f, zz=zz: (lambda k: np.sqrt(np.maximum(np.abs(np.sqrt((k[:, 0] / f[0]) ** 2 + (k[:, 1] / f[1]) ** 2) - 1) * f.min() - .0022, 0) ** 2 + np.maximum(np.abs(k[:, 2] - zz) - (.0125 if fat else .009), 0) ** 2) - .0016)((P - o) @ M), o + M @ V(0, 0, zz) - .09, o + M @ V(0, 0, zz) + .09)); R.mesh(mat(None, .42, sss=.15, radius=.004), .0012, up, "band")
    # the tiny arms that do all the fine work
    A = Clay(CREAM); hd = {**dict(L=((-.030, -.105, .200), (.6, .2, -.3), "relax"), R=((.030, -.105, .200), (-.6, .2, -.3), "relax")), **(hands or {})}
    for q, n in ((-1, "L"), (1, "R")): t, pn, nm = hd[n]; s_ = V(q * .052, base.front(q * .052, .115) + .004, .115); t = Z(t); e, w = elbow(s_, t, .048, .046, (q, -.3, -.8)); A.add(cap(s_, e, .0095, .0085), RUST, k=.003).add(ell(e, .0095), RUST, k=.002).add(cap(e, w, .008, .0065), k=.003); dd = unit(w - e); hand(A, w, dd, pn, nm, q, .042, k=.0015)
    A.mesh(mat(None, .38, coat=.4, sss=.15, radius=.004), .0010, up, "little arms"); return dict(root=root, up=up, head=he)


# ---------------------------------------------------------------- places
def pebbles(n, x, y, z=0, cs=("#d8b27a", "#a56a43", "#5b7f86", "#e9d9b4", "#3f5d66"), seed=1, r=(.006, .014)):
    rnd = np.random.RandomState(seed); u = np.stack([(math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)) for b in np.linspace(-1.4, 1.4, 5) for a in np.linspace(0, 2 * PI, 8, endpoint=False)]); F = [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(4) for j in range(8)]; vv, ff, cc = [], [], []
    for i in range(n): s = rnd.uniform(*r); vv.append(u * s * rnd.uniform(.6, 1.1, 3) * (1, 1, .7) + (rnd.uniform(*x), rnd.uniform(*y), z + s * .3 * rnd.rand())); ff.append(np.array(F) + i * len(u)); cc.append(np.tile(V(col(cs[rnd.randint(len(cs))])) * rnd.uniform(.7, 1.2), (len(u), 1)))
    return mesh("pebbles", np.concatenate(vv), np.concatenate(ff), mat(None, .3, coat=.4), np.concatenate(cc))


def castle(loc, s=1.0, c="#d58a9a", turn=0):
    C = Clay(c); C.add(rbox((0, 0, .09), (.075, .05, .09), .008))
    for x, r, z in ((-.085, .036, .20), (.085, .036, .24), (.0, .030, .29)):
        C.add(cap((x, 0, 0), (x, 0, z - .01), r)); C.add(ring((x, 0, z), r * .98, .008), k=.004); C.cut(rbox((x, 0, z + .035), (r * .72, r * .72, .04), .01), k=.002)
        for a in range(6): t = a * PI / 3; C.add(rbox((x + math.cos(t) * r, math.sin(t) * r, z + .013), (.008, .008, .012), .002, (0, 0, t)), k=.001)
        C.cut(rbox((x, -r, z - .055), (.006, .02, .016), .005), "#5a2c3c", .002)
    for i in range(5):
        for j in range(4): C.cut(cap((-.07 + .036 * i + .018 * (j % 2), -.051, .03 + .036 * j), (-.05 + .036 * i + .018 * (j % 2), -.051, .03 + .036 * j), .0016), k=.002)
    C.cut(both(cap((0, -.09, .03), (0, 0, .03), .028), half((0, 0, 0), (0, 0, 1))), "#3c1c2a", .002); C.cut(rbox((0, -.05, .01), (.028, .05, .02), .002), "#3c1c2a", .002); C.mesh(mat(None, .4, coat=.3), .003).location = loc; o = bpy.context.scene.collection.objects[-1]; o.scale = (s,) * 3; o.rotation_euler = (0, 0, turn); return o


def weed(loc, n=7, H=.35, cs=("#1f7a4a", "#7ccf5a"), seed=0):
    rnd = np.random.RandomState(seed); P = []
    for i in range(n): a = rnd.uniform(0, 6.3); l = H * rnd.uniform(.6, 1); q = V(math.cos(a), math.sin(a) * .5, 0) * .04; ph = rnd.rand() * 6; P.append((np.array([V(loc) + q * (.3 + t * 1.6) + V(.018 * math.sin(ph + t * 7), 0, l * t) for t in np.linspace(0, 1, 14)]), .010 * np.sin(np.linspace(.5, 3.05, 14)) + .0015, cs))
    return tubes(P, mat(None, .35, coat=.3, sss=.2, radius=.01), 8)


def water(z, w=3, d=1.4, y=0):   # the surface seen from below
    n = 90; x, yy = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(y - d / 2, y + d / 2, n), indexing="ij"); P = np.stack([x.ravel(), yy.ravel(), 0 * x.ravel()], 1); P[:, 2] = z + .010 * wob(P, .05, 3) + .006 * wob(P, .02, 5); i = np.arange(n * n).reshape(n, n)
    return mesh("water", P, np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), mat("#7fe3d0", .06, coat=1, emit=.25))


def ripples(loc, at, power, c="#aef5e6", angle=70):   # light that has been through moving water
    o = spot(loc, at, power, angle, c, .8, .01); o.data.use_nodes = True; t = o.data.node_tree; e = next(n for n in t.nodes if n.type == "EMISSION"); tc = t.nodes.new("ShaderNodeTexCoord"); v = t.nodes.new("ShaderNodeTexVoronoi"); v.feature = "SMOOTH_F1"; v.inputs["Scale"].default_value = 9; m = t.nodes.new("ShaderNodeMath"); m.operation = "POWER"; m.inputs[1].default_value = 3.5; k = t.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY_ADD"; k.inputs[1].default_value, k.inputs[2].default_value = 9, .25
    n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 4; mx = t.nodes.new("ShaderNodeVectorMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = (.25,) * 3; t.links.new(tc.outputs["Normal"], n.inputs["Vector"]); t.links.new(n.outputs[1], mx.inputs[0]); t.links.new(tc.outputs["Normal"], mx.inputs[2]); t.links.new(mx.outputs[0], v.inputs["Vector"]); t.links.new(v.outputs["Distance"], m.inputs[0]); t.links.new(m.outputs[0], k.inputs[0]); t.links.new(k.outputs[0], e.inputs["Strength"]); return o


def yvonne(at, turn=0, pose=None, face=None, h=.005):
    sp = dict(w=.29, h=.32, d=.30, skin="#C48A66", jaw=.92, chin=.42, nose=(.029, .045, -.14), eye=(.42, .12, .032), brow=("#2a1a12", .008, 1.0), stubble="#7d5641", lip="#9c4f45", hc=1.69, sh=(.235, 1.44, .085), chest=(.235, .15), belly=(.215, .155), hip=(.19, .92), arm=(.30, .28), armr=(.070, .060, .044), leg=(.105, .075, .055), neck=(.075, .08), top="#1b1a20", sleeve=.42, bottom="#33363f", shoe="#1a1a1a", hand=.20, foot=.28, feet=.12, age=.7, iris="#4a3218")
    def ap(r):
        A = Clay("#5E2750"); b, Z = r["torso"], r["Z"]; f = free(lambda P: np.max([b.field(P) - .012, P[:, 1] + .02, np.abs(P[:, 0]) - np.where(P[:, 2] > Z((0, 0, 1.16))[2], .135, .30), P[:, 2] - Z((0, 0, 1.40))[2]], 0), (-.3, -.35, -.1), (.3, 0, .55)); A.add(f); A.mesh(mat(None, .65, feel="cloth"), .005, r["up"], "apron")
        S = Clay("#5E2750").add(rbox((0, -.10, .66), (.20, .095, .28), .05, (0, 0, 0), .06)); folds(S, .006, .11, 6).mesh(mat(None, .65, feel="cloth"), .005, r["root"], "skirt"); tubes([(bez([Z((q * .11, -.155, 1.38)), Z((q * .10, -.11, 1.50)), Z((q * .07, .04, 1.55))], 8), .010, "#451a3a") for q in (-1, 1)], mat(None, .6), 8, r["up"])
        s = r["s"]; y = r["base"].front(0, -.155 * .16 - .012); lathe([(.0085 + .0022 * math.cos(t), .0022 * math.sin(t)) for t in np.linspace(0, 2 * PI, 9)], mat("#f1c35a", .2, metal=1), (.018, y + .004, -.052), (0, PI / 2, .3), r["head"], 20)
    return human(sp, pose, face, at, turn, h, extra=ap)


def kitchen(y):   # hot steel kitchen on the other side of the glass
    steel = mat("#b9bcc0", .28, metal=1, feel="brushed"); box((5, .1, 3.2), tiles("#c9623a", "#d8743f", .16, "#7a3220", .25, False), (0, y + 1.9, 1.0)); box((5, .75, .06), steel, (0, y + .75, -.02)); box((5, .7, .9), mat("#4a4e57", .4, metal=.6), (0, y + .8, -.5)); box((5, .30, .04), steel, (0, y + 1.65, 1.02))
    for i, x in enumerate((-1.1, -.75, -.42, .5, .82, 1.2)): lathe([(1e-3, 0), (.10, 0), (.12, .16 + .04 * (i % 3)), (.115, .16 + .04 * (i % 3)), (1e-3, .15)], mat(("#c98a3a", "#b9bcc0", "#d9d4c8")[i % 3], .25, metal=1), (x, y + 1.62, 1.04))
    for x in (-.62, 0, .62): cyl(.012, 1.2, mat("#22242a", .4), (x, y + .85, .80)); lathe([(.03, .16), (.05, .13), (.13, 0), (.125, 0), (.045, .125)], mat("#d8472a", .3, coat=.6), (x, y + .85, .66)); ball(.05, glowing("#FF9A3C", 14), (x, y + .85, .69)); spot((x, y + .85, .66), (x, y + .75, 0), 45, 95, "#FF9A3C", .8, .05)
    return steel


def pot(loc, steel, r=.2, H=.26, lid=True):
    lathe([(1e-3, 0), (r * .96, 0), (r, .02), (r, H), (r * 1.05, H + .008), (r * .97, H + .010), (r * .95, .03), (1e-3, .02)], steel, loc)
    for q in (-1, 1): Clay("#b9bcc0").add(path([V(loc) + (q * r * .98, 0, H * .72), V(loc) + (q * r * 1.25, 0, H * .74), V(loc) + (q * r * 1.25, 0, H * .56), V(loc) + (q * r * .98, 0, H * .58)], .014, .01)).mesh(steel, .004)
    cyl(r * .94, .004, mat("#ffb35a", .1, coat=1, emit=.35), V(loc) + (0, 0, H * .88))
    for i in range(16): a = i * PI / 8; ball((.010, .010, .028), glowing("#4aa8ff", 5), V(loc) + (math.cos(a) * r * .7, math.sin(a) * r * .7, -.02), n=12)
def steam(loc, n=9, seed=2, s=.09):
    rnd = np.random.RandomState(seed)
    for i in range(n): k = i / n; ball(s * (.6 + k), mat("#fff1dc", 1, alpha=.10 * (1 - k * .5), emit=.3), V(loc) + (rnd.uniform(-.1, .1), rnd.uniform(-.05, .05), .08 + .42 * k), n=24)


def tank():
    pebbles(7600, (-.75, .75), (-.72, .42)); box((1.7, 1.5, .05), mat("#c9a06a", .8), (0, -.20, -.028)); castle((-.215, .26, 0), .95, "#e0708a", .25); weed((.255, .25, 0), 9, .40, seed=1); weed((-.40, .16, 0), 7, .34, ("#a02c6c", "#ff7ab0"), 4); weed((.40, .05, 0), 7, .28, ("#1f7a4a", "#b8e05a"), 6)
    Clay("#8c9aa3").add(ell((.17, -.10, .012), (.038, .030, .020))).tint(free(lambda P: np.abs(np.hypot(P[:, 0] - .165, P[:, 1] + .108) - .016) - .0022, [-9] * 3, [9] * 3), "#4a2a16", .001).mesh(mat(None, .4, coat=.3), .0015); rnd = np.random.RandomState(8)
    g = mat("#dffcff", .02, trans=1, ior=1.12)
    for i in range(46): r = rnd.uniform(.003, .010); x = rnd.choice((-.27, .225, .30, -.16)) + rnd.normal() * .015; ball(r, g, (x, rnd.uniform(-.12, .22), rnd.uniform(.05, .72)), n=20)
    for x in (-.80, .80): box((.03, .92, 1.0), mat("#0f2a2c", .3), (x, .05, .4))


def frame_():
    ambient("#2f8f86", .28); craig(stalks=((-.16, -.05, 1), (.16, -.05, 1)), gaze=((9, 4), (3, 4)), mouth=(.030, .50), wide=1.35, blush=.55, hands=dict(L=((-.010, -.108, .252), (.9, .3, 0), "flat"), R=((.012, -.116, .250), (-.9, .3, 0), "flat")), turn=-3, lean=(3, 0, 0), claws=dict(L=((-.140, -.040, .222), (-.10, -.05, 1)), R=((.140, -.040, .240), (.20, -.05, 1))),
          feel=(((-.068, -.045, -.004), (-.115, -.065, .105), (-.205, -.040, .275)), ((.068, -.045, -.004), (.110, -.065, .105), (.195, -.040, .280))))
    tank(); st = kitchen(.6); pot((.20, 1.26, .03), st, .19, .25); steam((.20, 1.26, .28)); water(.80, 2.4, 1.2, .1)
    yvonne((-.36, 1.72, -1.02), 14, dict(head=(8, 0, 0), hands=dict(R=((-.02, -.52, 1.30), (1, 0, -.6), (.5, -.6, .3), (0, 0, -1), "fist"))), dict(up=36, lo=-34, gaze=(12, -10), brow=(-.004, -9), smile=-.15))
    b = sign("NOBODY\nLEAVES HERE", .250, .098, "#e8c98e", "#1c1524", (.012, .20, .632), (.06, -.05, 0), font="PermanentMarker.ttf", size=.043, thick=.004, line=.80); tubes([(np.array([(x, .20, .68), (x * .8, .20, .82)]), .0016, "#e8e2d0") for x in (-.10, .10)], mat(None, .6))
    # the customer's finger on the glass
    A = Clay("#e2ab88"); w = V(.262, -.270, .492); d = unit((-1, .10, -.40)); hand(A, w, d, (-.1, .75, -.7), "point", 1, .165, nail="#f2c9b4", k=.005); A.add(cap(w - d * .13, w + d * .01, .030, .026), k=.02); A.mesh(skin(), .002); C = Clay("#7b2436").add(cap(w - d * .24, w - d * .055, .050, .042)).add(ring(w - d * .058, .040, .006, frame(x=(0, 1, 0), z=d)), "#f3efe6", k=.003); folds(C, .003, .04).mesh(mat(None, .7, feel="cloth"), .003)
    ripples((-.25, -.55, 1.5), (0, 0, .25), 34); area((-.75, -1.0, .85), (0, 0, .33), 24, .45, "#fff3dc"); area((-1.0, 1.0, 1.0), (-.36, 1.75, .70), 20, .35, "#ffe2c0"); area((.1, 2.3, 1.1), (-.36, 1.7, .70), 14, .3, "#ff8a3a"); area((.55, .42, .62), (0, 0, .30), 13, .28, "#ff8a3a"); area((-.60, .40, .50), (0, 0, .32), 9, .28, "#35f0d0"); area((.6, -1.1, .15), (0, 0, .30), 4.5, .8, "#ffd9c0"); area((0, .5, .78), (0, .15, 0), 5, .9, "#3FA58A")
    camera((0, -1.42, .325), (0, 0, .322), 55, focus=(0, -.05, .36), fstop=4.5); return 1080, 1920, dict(caption=dict(words="got the job", hot="job", y=1278))


def studio(w=1.0, bg="#d9a441"):
    cyc(bg, 1.0 * w); ambient("#c0a890", .30); area((-.9 * w, -1.2 * w, 1.35 * w), (0, 0, .28 * w), 22 * w * w, .55 * w, "#fff2de"); area((.85 * w, .55 * w, .8 * w), (0, 0, .3 * w), 16 * w * w, .35 * w, "#ff8a4a"); area((-.8 * w, .6 * w, .5 * w), (0, 0, .3 * w), 11 * w * w, .35 * w, "#3fe0d8"); area((.9 * w, -1.2 * w, .4 * w), (0, 0, .2 * w), 3 * w * w, .9 * w, "#a8c8ff")
BG = "#2f7f86"
def face():
    studio(1, BG); craig(stalks="up", gaze=((5, 3), (-3, 3)), mouth=(.026, .55), wide=1.3, blush=.6, turn=-8, h=.0011); camera((-.02, -1.1, .40), (0, 0, .405), 95); return 1080, 1080, {}
def front(clear=False):
    if not clear: studio(1, BG)
    else: ambient("#ffffff", 1)
    craig(); camera((0, -2.2, .33), (.01, 0, .315), 88); return 540, 960, dict(clear=clear, samples=4) if clear else {}
def side(): studio(1, BG); craig(turn=-90); camera((0, -2.2, .33), (.01, 0, .315), 88); return 540, 960, {}
def feel(n):
    studio(1, BG)
    if n == 1: craig(stalks=((.30, -.55, .8), (-.30, -.55, .8)), gaze=(0, -4), mouth=(.018, .5), wide=1.2, hands=dict(L=((-.012, -.14, .245), (.9, .1, .2), "flat"), R=((.012, -.14, .245), (-.9, .1, .2), "flat")), turn=6)
    if n == 2: craig(stalks="cross", gaze=((-14, 14), (14, 14)), mouth=(.004, -.10), wide=.8, hands=dict(L=((-.004, -.118, .272), (0, 1, 0), "point")), head_e=(0, 7, 0), turn=-6)
    if n == 3: craig(stalks="droop", gaze=((-6, -22), (6, -22)), mouth=(.010, -.75), wide=.95, turn=4, head_e=(12, 0, 0), claws=dict(L=((-.150, -.055, .190), (-.55, -.45, .6)), R=((.150, -.055, .190), (.55, -.45, .6))), feel=(((-.068, -.045, -.004), (-.15, -.075, .03), (-.21, -.10, -.10)), ((.068, -.045, -.004), (.15, -.075, .03), (.21, -.10, -.10))))
    camera((0, -1.5, .40), (0, 0, .375), 92); return 540, 540, {}
def friend():
    studio(1.9, BG); yvonne((.33, .30, 0), -10, dict(head=(4, 0, 6), lean=(0, 0, 0), hands=dict(L=((-.08, -.34, 1.10), (-1, 0, -.6), (-.7, -.5, .1), (0, 0, 1), "flat"), R=((.42, -.04, 1.00), (1, .3, 0), (-1, -.2, -.3), (0, 1, 0), "fist"))), dict(up=(34, 34), lo=-34, gaze=(-24, -14), brow=((.004, -.004), (6, -10)), skew=.10, smile=.12), h=.004)
    box((.62, .5, .94), mat("#e9dcc3", .5), (-.40, .05, .47), bev=.02); craig((-.40, -.06, .94), 20, stalks=((.25, -.1, 1), (.40, -.1, 1)), gaze=(22, 12), mouth=(.022, .5), wide=1.2, tie_=True, size=1.15); camera((0, -4.0, 1.38), (0, 0, 1.36), 100); return 1090, 960, {}


if __name__ == "__main__": run(dict(frame=frame_, face=face, front=front, side=side, friend=friend, feel1=lambda: feel(1), feel2=lambda: feel(2), feel3=lambda: feel(3), clear=lambda: front(True)), "A")
