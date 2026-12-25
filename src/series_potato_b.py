"""The potato, team B (team C has its own draft in series_potato.py; one of the two must go before the film is put together): the only one who knows what this place is. One body, three versions: PotatoRig() plain, PotatoRig(sprouts=True) four years later, teeth=1 in act() his thirty-two perfect teeth.
0.30 m tall, his feet at 0, looks towards -Y. Built once (about 15 s), then only numbers, like CraigRig:
    p = PotatoRig((.1, 0, 0), sprouts=True, size=1.3); p.act([(0, dict(face="dread")), (.5, dict(face="shout", hands=...))], T); p.say(words, t0)
Keys: loc turn lean squash (as Craig); head = (forward, side, twist) bends him, his bottom stays; puff = blown up in the middle; shake = trembling, 0 to 1; gaze lids roll pupil;
brow = (height, angle) or (heightL, angleL, heightR, angleR), angle + = inner ends up = worried; mouth curve wide skew press; teeth 0 or 1; wet = water standing in his eyes, 0 to 1;
hands = {L/R: (wrist, where the palm looks, shape, where the fingers point)} in his own metres (size 1); hold_on 0 to 1 = the hands go to p.grip[L/R], a function of t that gives (place, palm, fingers) in the room.
p.tears = [(from, L/R, speed)] single drops that run down his face; Fountain(p, from, to) = jets from both eyes."""
from series_ep1 import *

SKIN, DARK, SPROUT = "#D6A25C", "#8A5A28", "#EBDDC0"
PFACE = dict(calm=dict(lids=(52, -52), roll=(8, 8), pupil=1.0, brow=(.000, 8), mouth=0, curve=-.10, wide=.85, skew=0, press=0),
             dread=dict(lids=(72, -66), roll=(20, 20), pupil=.62, brow=(.010, 26), mouth=0, curve=-.55, wide=.90, skew=0, press=.6),       # he knows
             hold=dict(lids=(88, -88), roll=(10, 10), pupil=.36, brow=(.014, 12), mouth=0, curve=-.30, wide=.70, skew=.10, press=1),        # four years of it, about to come out
             shout=dict(lids=(88, -84), roll=(20, 20), pupil=.50, brow=(.016, 30), mouth=.95, curve=-.60, wide=1.15, skew=0, press=0),
             sob=dict(lids=(24, -14), roll=(34, 34), pupil=.95, brow=(.012, 38), mouth=.55, curve=-1.0, wide=1.35, skew=0, press=0),
             empty=dict(lids=(46, -40), roll=(24, 24), pupil=.80, brow=(.004, 24), mouth=0, curve=-.75, wide=.90, skew=0, press=.2),
             smile=dict(lids=(62, -40), roll=(6, 6), pupil=1.15, brow=(.012, 6), mouth=.54, curve=.55, wide=1.45, skew=0, press=0, teeth=1))


class Rope:   # a round strand with a fixed number of rings; set() lays it somewhere else
    def __init__(s, n, m, c, parent=None, seg=8, name="rope"):
        f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]; e = n * seg; f += [((j + 1) % seg, j, e, e) for j in range(seg)] + [(e - seg + j, e - seg + (j + 1) % seg, e + 1, e + 1) for j in range(seg)]
        cc = np.array([col(k) for k in ([c] if isinstance(c, str) else c)]); C = np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(cc)), cc[:, i]) for i in range(3)], 1); C = np.vstack([np.repeat(C, seg, 0), C[:1], C[-1:]])
        P = np.stack([np.linspace(0, .01, n), np.zeros(n), np.zeros(n)], 1); s.n, s.seg = n, seg; s.o = mesh(name, s.verts(P, .001), [tuple(dict.fromkeys(q)) for q in f], m, C, parent)
    def verts(s, P, r):
        P = V(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; r = np.broadcast_to(r, s.n); u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (0, 1, 0)); a = np.arange(s.seg) * 2 * PI / s.seg; out = []
        for i in range(s.n): u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u) + 1e-12; w = np.cross(T[i], u); out.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        return np.vstack(out + [P[:1] - T[:1] * r[0] * .5, P[-1:] + T[-1:] * r[-1] * .6])
    def set(s, P, r): s.o.data.vertices.foreach_set("co", s.verts(P, r).astype(np.float32).ravel()); s.o.data.update()


def potato_eye():   # white, a thin brown ring, a round pupil whose size is the red of the object colour
    N = Nodes("potato eye"); p = N.n("VectorMath", {0: N.n("TexCoord").outputs["Object"]}, operation="NORMALIZE").outputs[0]; x, y, z = N.n("SeparateXYZ", {0: p}).outputs; F = N.math("LESS_THAN", y, 0.0); pu = N.n("SeparateColor", {0: N.n("ObjectInfo").outputs["Color"]}).outputs[0]; r = N.math("SQRT", N.math("ADD", N.math("MULTIPLY", x, x), N.math("MULTIPLY", z, z)))
    st = lambda e: N.math("MULTIPLY", F, N.n("MapRange", {0: r, 1: N.math("SUBTRACT", e, .014), 2: N.math("ADD", e, .014), 3: 1.0, 4: 0.0}, clamp=True).outputs[0]); mix = lambda f, a, b: N.n("Mix", {0: f, 6: a, 7: b}, data_type="RGBA").outputs[2]
    wh = mix(N.n("MapRange", {0: r, 1: .66, 2: .98}, clamp=True).outputs[0], (*col("#fffaf0"), 1), (*col("#e59a84"), 1)); c = mix(st(N.math("ADD", pu, .16)), wh, (*col("#6b3f16"), 1)); c = mix(st(pu), c, (*col("#050304"), 1))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .2, "Coat Weight": 1.0, "Coat Roughness": .02, "Subsurface Weight": .06, "Subsurface Scale": .004}))
def tear_mat(): return mat("#bfe6ff", .03, coat=1, emit=.42)
def drop(r, parent=None):   # a tear: round below, pointed above, 1 = its radius
    o = lathe([(1e-4, -1), (.5, -.87), (.87, -.5), (1, 0), (.86, .5), (.52, 1.1), (.2, 1.75), (1e-4, 2.1)], tear_mat(), parent=parent, n=14); o.modifiers.clear(); o.scale = (r,) * 3; return o


class PotatoRig(Actor):
    ER, EX, EZ, MZ, MW, OP, SLOT = .0345, .0455, .212, .122, .042, .062, .005
    P = dict(loc=(0, 0, 0), turn=0, squash=0, lean=(0, 0, 0), head=(0, 0, 0), puff=0, shake=0, gaze=(0, 0), lids=(52, -52), roll=(8, 8), pupil=1.0, brow=(0, 8), mouth=0.0, curve=-.1, wide=.85, skew=0.0, press=0.0, teeth=0, wet=0, hold_on=(0, 0),
             hands=dict(L=((-.150, -.040, .060), (1, 0, 0), "relax", (-.1, -.3, -1)), R=((.150, -.040, .060), (-1, 0, 0), "relax", (.1, -.3, -1))))
    F = dict(loc=(3.2, .55), turn=(3.6, .55), squash=(5, .28), lean=(3.2, .4), head=(3.8, .36), puff=(5, .4), shake=(6, 1), gazeL=(12, .9), gazeR=(11, .9), lidL=(9, .6), lidR=(8.4, .6), rollL=(6, .6), rollR=(6, .6), pupil=(7, .5), brow=(6, .42), mouth=(10, .75), curve=(6, .6), wide=(8, .6), skew=(6, .6), press=(0, 1), teeth=(0, 1), wet=(2, 1),
             hold_on=(6, .8), handL=(4.6, .45), handR=(4.9, .45), curlL=(6, .6), curlR=(5.6, .6))
    STRAIGHT = ("press", "mouth", "gazeL", "gazeR", "lidL", "lidR", "teeth", "wet", "hold_on", "shake")
    blink_at = (); blinks = CraigRig.blinks
    SPROUTS = ((-.090, .165, -1, .22, .095, 1), (-.080, .232, -.85, .62, .13, 2), (-.034, .286, -.42, .95, .125, 3), (.016, .298, .16, 1, .19, 4), (.056, .286, .34, 1, .125, 5), (.098, .205, .95, .55, .115, 6))
    def expand(s, k, v):
        if k == "face": return sum((s.expand(a, b) for a, b in PFACE[v].items()), [])
        if k == "brow": v = (*v, *v) if len(v) == 2 else v
        return CraigRig.expand(s, k, v)
    def __init__(s, at_=(0, 0, 0), seed=0, size=1.0, sprouts=False, h=.0020):
        super().__init__(seed); s.at, s.size = V(at_), size; s.root = empty(at_, size=size); s.up = empty(parent=s.root); s.tears, s.grip = [], {}; mz, mw = s.MZ, s.MW
        C = Clay(SKIN); C.add(ell((0, .004, .135), (.112, .092, .135))).add(ell((.016, .004, .220), (.088, .080, .090)), k=.07).add(ell((-.075, 0, .085), (.045, .060, .050)), k=.05).add(ell((.082, .010, .150), (.035, .050, .045)), k=.05); C.bump(lambda P: .0050 * wob(P, .065, 3) + .0014 * wob(P, .018, 4))   # the shape team C drew, so that nobody sees two potatoes
        for x, z, r in ((-.084, .162, .008), (.070, .055, .009), (-.052, .042, .007), (.022, .280, .008), (.094, .112, .007)): C.bump(lambda P, x=x, z=z, r=r: -.0050 * np.exp(-((P[:, 0] - x) ** 2 + (P[:, 2] - z) ** 2) / r ** 2) * (P[:, 1] < .02)); C.tint(free(lambda P, x=x, z=z, r=r: np.abs(np.hypot(P[:, 0] - x, P[:, 2] - z) - r * .9) - .0006, *anything), "#7c4d1f", .005, .55)
        C.tint(free(lambda P: dots(P, .024, 5, .03, .15) - .0006, *anything), DARK, .003, .75); C.tint(half((0, 0, .040), (0, .2, -1)), "#94662F", .06, .55); C.tint(free(lambda P: .30 - np.abs(wob(P, .05, 8)) - .22, *anything), "#B47C3A", .12, .35)
        if sprouts: C.tint(half((0, 0, .262), (0, 0, 1)), "#A9A552", .05, .5)
        [C.tint(ell((q * .080, -.07, .158), (.026, .06, .018)), "#DD6A3E", .026, .5) for q in (-1, 1)]
        gx, gz = np.linspace(-.125, .125, 61), np.linspace(-.01, .31, 79); X, Z = np.meshgrid(gx, gz, indexing="ij"); Y = np.asarray(C.front(X.ravel(), Z.ravel())).reshape(X.shape); Y = np.where(Y > .06, .03, Y); s.map = (gx, gz, Y); y0 = s.surf(0, mz); s.y0 = y0
        for q in (-1, 1): C.add(ell((q * s.EX, s.surf(q * s.EX, s.EZ) + .010, s.EZ), (s.ER * 1.16, .018, s.ER * 1.14)), k=.014)   # soft rims the eyes sit in
        C.cut(rbox((0, y0 + .010, mz), (mw, .034, s.SLOT / 2), .0022), "#3b0f0d", k=.0012); s.body = Skin(C.mesh(mat(None, .60, sss=.08, radius=.007, feel="skin", amount=3.0, scale=.8), h, s.up, "potato")); v = s.body.v
        deep = v[:, 1] - s.surf(v[:, 0], v[:, 2]); k = (np.abs(v[:, 0]) < mw * 1.05) & (np.abs(v[:, 2] - mz) < .0085); s.body.colour(lambda c: (c.__setitem__((slice(None), slice(0, 3)), c[:, :3] + (V(col("#2a0a0a")) - c[:, :3]) * (k * sm((deep - .0016) / .0018))[:, None]), c)[1].astype(np.float32)); s.body.col = None
        m = mat(None, .5, coat=.15, sss=.08, radius=.006); em = potato_eye(); lm = mat("#C48E4B", .5, sss=.08, coat=.15); s.eye, s.lid_, s.brow, s.pool, s.glint = {}, {}, {}, {}, {}
        for q, n in ((-1, "L"), (1, "R")): s.eye[n] = ball(1.0, em, parent=s.up, n=44); s.lid_[n] = (lid(s.ER, lm, s.up, 1.09), lid(s.ER, lm, s.up, 1.08)); s.brow[n] = Rope(11, mat(None, .75), "#4f2f13", s.up, 10); s.pool[n] = ball(1.0, tear_mat(), parent=s.up, n=20); s.glint[n] = ball(1.0, glowing("#ffffff", 2.6), parent=s.up, n=12)
        s.lip = [Rope(29, m, "#A9743A", s.up, 8), Rope(29, m, "#A9743A", s.up, 8)]; s.tongue = ball(1.0, mat("#c2483f", .32, coat=.6, sss=.2, radius=.004), parent=s.up, n=24)
        # thirty-two teeth in one mesh
        T = ell; g = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; o = box((1, 1, 1), mat("#fffdf6", .10, coat=1), parent=s.up, bev=.22); s.tooth = [o] + [o.copy() for _ in range(31)]; [link(q, s.up) for q in s.tooth[1:]]
        A = mat(None, .55, sss=.06, radius=.005); s.sh = {"L": V(-.098, -.030, .128), "R": V(.100, -.030, .130)}; s.arm, s.fing, s.palm = {}, {}, {}
        for n in "LR": s.arm[n] = Rope(15, A, (SKIN, "#C08A48", "#B98443"), s.up, 10); s.fing[n] = [Rope(8, A, "#C08A48", s.up, 8) for _ in range(4)]; s.palm[n] = ball(1.0, mat("#C08A48", .55, sss=.06, radius=.005), parent=s.up, n=20)
        s.leg = {n: Rope(14, A, (SKIN, "#B98443"), s.root, 10) for n in "LR"}; s.sp = [(q, Rope(18, mat(None, .38, sss=.18, coat=.25, radius=.004), (SPROUT, "#E3D3B4", "#D8DBA0", "#A9C860"), None, 8), [ball(1.0, mat("#8DB84A", .4, coat=.3, sss=.1), n=14) for _ in range(2)]) for q in (s.SPROUTS if sprouts else ())]; s.drops = []
    def surf(s, x, z):   # y of his skin seen from the front
        gx, gz, Y = s.map; a = np.clip((np.asarray(x, float) - gx[0]) / (gx[1] - gx[0]), 0, len(gx) - 1.001); b = np.clip((np.asarray(z, float) - gz[0]) / (gz[1] - gz[0]), 0, len(gz) - 1.001); i, j = a.astype(int), b.astype(int); a, b = a - i, b - j; return (Y[i, j] * (1 - a) + Y[i + 1, j] * a) * (1 - b) + (Y[i, j + 1] * (1 - a) + Y[i + 1, j + 1] * a) * b
    # ---- how he bends: every height has its own turn
    def bendat(s, t): sh = s.g("shake", t); A = s.alive; S = s.seed * 13 + 3; h = s.g("head", t) + A * V(drift(t, S, 1.6, .4), drift(t, S + 1, 2.0, .45), drift(t, S + 2, 2.0, .35)) + sh * V(1.0 * math.sin(2 * PI * 13.7 * t), 2.4 * math.sin(2 * PI * 11.3 * t + 1), 1.2 * math.sin(2 * PI * 9.1 * t)); j = at(s.jelly, t); return V(h[0] + j[0], h[1] + j[1], h[2])
    def turnat(s, z, b): a = np.radians(b * float(sm((z - .03) / .27))); return rot((0, 0, a[2])) @ rot((0, a[1], 0)) @ rot((a[0], 0, 0))
    def warp(s, P, b, puff):
        P = np.atleast_2d(V(P)); z = P[:, 2]; k = 1 + puff * np.exp(-((z - .125) / .085) ** 2); x, y, z = P[:, 0] * k, P[:, 1] * k, z - .04; w = sm((P[:, 2] - .03) / .27); a, c, e = (np.radians(q) * w for q in b)
        y, z = y * np.cos(a) - z * np.sin(a), y * np.sin(a) + z * np.cos(a); x, z = x * np.cos(c) + z * np.sin(c), -x * np.sin(c) + z * np.cos(c); x, y = x * np.cos(e) - y * np.sin(e), x * np.sin(e) + y * np.cos(e); return np.stack([x, y, z + .04], 1)
    def body_at(s, t):
        A, S = s.alive, s.seed * 13; sq = s.g("squash", t) + A * .016 * math.sin(2 * PI * (.55 * t + S * .1)); l = [math.radians(a + A * drift(t, S + 5 + i, .8)) for i, a in enumerate(s.g("lean", t))]
        return Matrix.LocRotScale(Vector(s.at + s.g("loc", t)), Euler((0, 0, math.radians(s.g("turn", t)))), Vector((s.size,) * 3)), Matrix.LocRotScale(Vector((0, 0, .012)), Euler(l), Vector((1 - sq * .55, 1 - sq * .55, 1 + sq)))
    def simulate(s):
        n = len(s.B["loc"]); T = np.arange(n) / HZ - .6; s.jelly = np.zeros((n, 2)); M = np.array([np.array(r @ u) for r, u in map(s.body_at, T)]); top = M[:, :3, :3] @ V(0, 0, .25) + M[:, :3, 3]; ac = np.gradient(np.gradient(top, axis=0), axis=0) * HZ * HZ; ac = np.stack([np.convolve(ac[:, i], np.ones(5) / 5, "same") for i in range(3)], 1); loc = np.einsum("tji,tj->ti", M[:, :3, :3], ac) / s.size; a, u = np.zeros(2), np.zeros(2); w = 2 * PI * 3.0
        for k in range(n): g = V(np.clip(loc[k, 1], -9, 9), -np.clip(loc[k, 0], -9, 9)) * 1.6; u = u + (w * w * (g - a) - 2 * .22 * w * u) / HZ; a = a + u / HZ; s.jelly[k] = np.clip(a, -22, 22)
        s.whips = []
        for (x, z, dx, dz, l, sd), _, _ in s.sp:   # shoots drag behind and swing past
            d = unit((dx, -.12, dz)); sd_ = V(d[2], 0, -d[0]); b0 = V(x, .012, z - .012); u_ = np.linspace(0, 1, 18); rest = b0 + d * (l * u_)[:, None] + sd_ * (.022 * np.sin(u_ * 4.6 + sd * 1.7) - .022 * math.sin(sd * 1.7))[:, None]; G = np.empty((n, 18, 3))
            for i, t in enumerate(T): b = s.bendat(t); p0 = s.warp(b0, b, s.g("puff", t))[0]; G[i] = ((rest - b0) @ s.turnat(z, b).T + p0) @ M[i, :3, :3].T + M[i, :3, 3]
            w = 2 * PI * np.concatenate([[60, 40], np.linspace(10, 3.0, 16)])[:, None]; X, U = G[0].copy(), np.zeros((18, 3)); out = np.empty_like(G); ln = np.linalg.norm(np.diff(G[0], axis=0), axis=1)
            for i in range(n):
                for _ in range(3): dt = 1 / HZ / 3; U = U + (w * w * (G[i] - X) - 2 * .20 * w * U) * dt; X = X + U * dt
                X[:2], U[:2] = G[i][:2], 0; e = X - G[i]; e[2:-1] = .25 * e[1:-2] + .5 * e[2:-1] + .25 * e[3:]; X = G[i] + e
                for j in range(2, 18): d_ = X[j] - X[j - 1]; X[j] = X[j - 1] + d_ / (np.linalg.norm(d_) + 1e-9) * ln[j - 1]
                out[i] = X
            s.whips.append(out)
    def apply(s, t):
        R, U = s.body_at(t); s.root.matrix_basis, s.up.matrix_basis = R, U; W = np.array(R @ U); s.W = W; b, pf = s.bendat(t), s.g("puff", t); S = s.seed * 13; A = s.alive; mz, mw = s.MZ, s.MW; s.b, s.pf = b, pf; wp = lambda P: s.warp(P, b, pf)
        op = max(s.g("mouth", t), 0) * s.OP; cu = s.g("curve", t); wi, sk, pr = s.g("wide", t), s.g("skew", t), np.clip(s.g("press", t), 0, 1); quiver = .0016 * s.g("shake", t) * math.sin(2 * PI * 12 * t); ar = lambda u: np.maximum(1 - np.abs(u) ** 2.6, 0); mid = lambda u: mz + cu * mw * .62 * (u * u - .42) + sk * mw * u - op * .22 * ar(u) + quiver * np.sin(u * 5); hh = lambda u: .0014 * (1 - .7 * pr) + op / 2 * ar(u)
        s.body.set(wp(mouth_warp(s.body.v, mw, lambda u: mz + 0 * u, lambda u: s.SLOT / 2 * np.maximum(1 - np.abs(u) ** 12, .3), mid, hh, s.y0 + .036, s.y0 + .070, wi, .046)))
        u = np.linspace(-1, 1, 29); sx = np.sign(u) * np.abs(u) ** .85; pout = max(1 - wi, 0)
        for q, L, r0 in ((1, s.lip[0], .0030), (-1, s.lip[1], .0044)): x = sx * mw * wi; z = mid(sx) + q * (hh(sx) + r0 * .55); r = r0 * (1 + .8 * pout) * (1 - .25 * pr) * (.35 + .65 * np.maximum(1 - np.abs(u) ** 5, 0)); L.set(wp(np.stack([x, s.surf(x, np.clip(z, 0, .3)) - .0006 - pout * .006 * ar(u), z], 1)), r)
        to = max(op - .014, 0); T_ = s.turnat(mz, b); s.tongue.hide_render = to <= 0; place(s.tongue, T_, wp((sk * .01, s.y0 + .024, float(mid(0.)) - op * .36))[0]); s.tongue.scale = (.026 * min(wi, 1.2), .014, .002 + to * .30)
        te = s.g("teeth", t) > .5
        for i, o in enumerate(s.tooth):
            o.hide_render = not te
            if not te: continue
            up_, k = (1 if i < 16 else -1), i % 16; uu = (k + .5) / 16 * 2 - 1; big = 1.0 - .34 * abs(uu) ** 1.5; wd = .118 * (1.30 - .60 * abs(uu)) * mw * wi * .97; uu = .93 * (1.30 * uu - .30 * uu * abs(uu)); H_ = min(op * .5, .0170) * big; x = uu * mw * wi; z = float(mid(V(uu))) + up_ * (float(hh(V(uu))) - H_ * .5 + .0006); place(o, T_ @ rot((0, 0, uu * .75)), wp((x, float(s.surf(x, z)) + .0045, z))[0]); o.scale = (wd, .006, H_)
        bl = s.blinks(t); tw = s.g("shake", t)
        for i, (q, n) in enumerate(((-1, "L"), (1, "R"))):
            p = V(q * s.EX, float(s.surf(q * s.EX, s.EZ)) + s.ER * .30, s.EZ); T_ = s.turnat(s.EZ, b); o = wp(p)[0]; ul, ll = s.g("lid" + n, t); tic = tw * (n == "R") * max(0, math.sin(2 * PI * 7.3 * t)) ** 4 * .55; k = max(bl, tic); ul, ll = lerp(ul, 2, k), lerp(ll, -6, k); a, c = lid_turn(ul, ll, math.radians(s.g("roll" + n, t)) * q); place(s.lid_[n][0], T_ @ a, o); place(s.lid_[n][1], T_ @ c, o)
            gx, gy = s.g("gaze" + n, t) + A * V(1.4 * round(drift(t, S + 90, 1, .9)), 1.0 * round(drift(t, S + 91, 1, .8))); E = s.eye[n]; place(E, T_ @ rot((math.radians(-gy), 0, math.radians(gx))), o); E.scale = (s.ER,) * 3; E.color = (min(.42 * s.g("pupil", t), .66), 0, 0, 1); s.glint[n].hide_render = bool(ul < 20); G = s.glint[n]; G.scale = (s.ER * .13,) * 3; G.location = o + T_ @ unit((-.42, -.80, min(.44, math.sin(math.radians(max(ul - 16, 3)))))) * s.ER * .99
            we = float(np.clip(s.g("wet", t), 0, 1.2)); P_ = s.pool[n]; P_.hide_render = we < .05; place(P_, T_ @ rot((0, 0, 0)), o + T_ @ V(.10 * q * s.ER, -s.ER * .74, math.sin(math.radians(ll)) * s.ER * .80 + .003)); P_.scale = (s.ER * .62 * we ** .5, s.ER * .30, s.ER * .26 * we * (1 + .25 * math.sin(2 * PI * 4.1 * t + i)))
            dz, an = s.g("brow", t)[i * 2:i * 2 + 2]; dz += -.004 * k + A * drift(t, S + 70 + i, .0014, .6) + tw * .0012 * math.sin(2 * PI * 10.1 * t + i); X = np.linspace(-.030, .030, 11); x = q * s.EX + X; z = s.EZ + s.ER * 1.28 + dz - q * X * math.tan(math.radians(an)) - 3.2 * X * X; y = np.minimum(s.surf(x, np.clip(z, 0, .285)), p[1] - .004) - .005; s.brow[n].set(wp(np.stack([x, y, z], 1)), .0064 * (1 - .45 * np.clip(q * X / .030, 0, 1) ** 1.5) * (1 - .25 * np.clip(-q * X / .030, 0, 1) ** 3))
        I = np.linalg.inv(W); L = .066
        for i, (q, n) in enumerate(((-1, "L"), (1, "R"))):
            k = s.g("hand" + n, t) + A * np.array([drift(t, S + 120 + 9 * i + j, .003 if j < 3 else .05, .6) for j in range(9)]); w, pn, d = k[:3], unit(k[3:6]), unit(k[6:9]); g = float(np.clip(s.g("hold_on", t)[i], 0, 1))
            if n in s.grip and g > .001: a, c, e = s.grip[n](t); w = lerp(w, (I @ np.append(V(a), 1))[:3], g); pn = unit(lerp(pn, unit(I[:3, :3] @ V(c)), g)); d = unit(lerp(d, unit(I[:3, :3] @ V(e)), g))
            pn = unit(pn - d * (pn @ d)); a = wp(s.sh[n])[0]; le = max(np.linalg.norm(w - a) * .515, .088); el, _ = elbow(a, w, le, le, (q * .9, .1, -.8)); c = bez([a - unit(a - V(0, 0, a[2])) * .02, a, lerp(a, el, .55), el, lerp(el, w, .5), w - d * .004, w + d * .006], 15); s.arm[n].set(c, np.interp(np.linspace(0, 1, 15), (0, .2, .5, 1), (.0125, .0108, .0088, .0082)))
            place(s.palm[n], frame(x=np.cross(pn, d) * q, y=d), w + d * L * .28); s.palm[n].scale = (L * .24, L * .31, L * .15); D = digits(w, d, pn, q, L, s.g("curl" + n, t), 1.7); [f.set(bez(D[j][0], 8), np.linspace(L * .098, L * .080, 8)) for f, j in zip(s.fing[n], (0, 1, 3, 4))]
            f0 = V(np.array(R.inverted() @ Matrix(W) @ Vector(wp((q * .046, -.020, .022))[0]))); s.leg[n].set(bez([f0 + (0, .01, .02), f0, (q * .056, -.050, .022), (q * .058, -.070, .009), (q * .064, -.112, .008)], 14), np.interp(np.linspace(0, 1, 14), (0, .4, .75, 1), (.015, .0105, .0115, .0085)))
        for (q, r, lv), X in zip(s.sp, s.whips):
            P = at(X, t); r.set(P, np.linspace(.0066, .0030, 18) * s.size); d = unit(P[-1] - P[-2])
            for j, l in enumerate(lv): sd_ = unit(np.cross(d, (0, 1, 0)) + (0, -.3, 0)) * (1 - 2 * j); l.matrix_basis = Matrix.LocRotScale(Vector(P[-1] + (sd_ * .55 + d * .45) * .012 * s.size), Matrix(frame(x=unit(sd_ + d * .5), y=np.cross(d, sd_))).to_quaternion(), Vector((.0150 * s.size, .0050 * s.size, .0085 * s.size)))
        while len(s.drops) < len(s.tears): s.drops.append(drop(1.0, s.up))
        for o, (t0, n, v) in zip(s.drops, s.tears):   # out of the eye, waits, runs, falls off his chin
            q = -1 if n == "L" else 1; a = t - t0; o.hide_render = not 0 < a < 2.0 / v
            if o.hide_render: continue
            z0 = s.EZ - s.ER * .92; z = z0 - .165 * v * max(a - .10, 0) ** 1.7; x = q * (s.EX + .012 + .010 * math.sin((z0 - z) * 40)); gone = z < .02; place(o, s.turnat(max(z, .02), b), wp((x, float(s.surf(x, max(z, .02))) - .004, max(z, .02)))[0] - V(0, 0, max(.02 - z, 0))); g = min(a / .12, 1); o.scale = (.0058 * g, .0045 * g, .0058 * g * (1 + min(2.2 * max(a - .10, 0), .6)))
        for f in s.after: f(s, t)
    def eye_at(s, n, t=None): return s.W[:3, :3] @ V(np.array(s.eye[n].matrix_basis)[:3, 3]) + s.W[:3, 3]


class Fountain:
    """Crying like a garden hose: drops in an arc from the outer corner of both eyes. After p in the list of actors, and p must have been moved first."""
    def __init__(s, p, t0, t1, n=34, seed=3, v=.95, spread=1.0):
        s.p = p; r = np.random.RandomState(seed); s.d = [(drop(1.0), "LR"[i % 2], lerp(t0, t1, (i + r.rand()) / n), r.uniform(.8, 1.15) * v, r.normal(0, .10) * spread, r.normal(0, .16) * spread, r.uniform(.0055, .0100)) for i in range(n)]; s.memo = {}
    def born(s, k, n, t0):   # where the eye was when the drop left it
        if k not in s.memo:
            p = s.p; R, U = p.body_at(t0); W = np.array(R @ U); b = p.bendat(t0); q = -1 if n == "L" else 1; o = p.warp((q * (p.EX + p.ER * .75), float(p.surf(q * p.EX, p.EZ)) - p.ER * .35, p.EZ - p.ER * .10), b, p.g("puff", t0))[0]; T = W[:3, :3] @ p.turnat(p.EZ, b); s.memo[k] = (W[:3, :3] @ o + W[:3, 3], unit(T @ V(q * .85, -.38, 0)))
        return s.memo[k]
    def apply(s, t):
        for k, (o, n, t0, v, a, b, r) in enumerate(s.d):
            x = t - t0; o.hide_render = not 0 < x < .85
            if o.hide_render: continue
            p, d = s.born(k, n, t0); vel = d * v * .62 * s.p.size ** .5 + V(a, a * .5, 1.02 * v + b); q = p + vel * x + V(0, 0, -4.4) * x * x / 2 * 1.6; w = vel + V(0, 0, -4.4 * 1.6 * x); o.matrix_basis = Matrix.LocRotScale(Vector(q), Matrix(frame(x=unit(np.cross((0, 1, .01), -w)), z=-unit(w))).to_quaternion(), Vector((r, r, r * 1.15)) * min(1, x / .05))
