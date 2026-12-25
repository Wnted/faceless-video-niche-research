"""Movement for the 3D story series. A figure is built once in a quiet pose and then bent: every point knows which bones it hangs on, so one picture costs
milliseconds instead of the forty seconds it takes to build him. What a figure does is a short list of (time, changed numbers); springs turn that into movement
with a small wind-up before and an overshoot after, and breathing, drifting eyes and swinging feelers keep everybody alive between the changes.
    a = CraigRig(hands=dict(L="open")); a.act([(0, dict(stalks="droop")), (.4, dict(stalks="up"))], 2.0); a.apply(.5)"""
from series_craig import *
from series_voice import visemes

HZ = 120
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


# ---------------------------------------------------------------- time
def bake(keys, T, freq, zeta, wind=.14, lead=.10, pre=.6):
    """keys: [(t, value)]. Gives the value at every 1/120 s from -pre to T: a damped spring that chases the last key, with a wind-up the other way just before each jump."""
    n = int((T + pre) * HZ) + 2; t = np.arange(n) / HZ - pre; keys = [(k, np.atleast_1d(V(v)) if np.ndim(v) else V([v])) for k, v in keys]; X = np.tile(keys[0][1], (n, 1)); prev = keys[0][1]
    for k, v in keys[1:]: X[t >= k] = v; a = (t >= k - lead) & (t < k); X[a] = prev - wind * (v - prev); prev = v
    if not freq: return X
    w = 2 * PI * freq; x, u = X[0].copy(), np.zeros(X.shape[1]); out = np.empty_like(X)
    for i in range(n):
        for _ in range(2): u = u + (w * w * (X[i] - x) - 2 * zeta * w * u) / HZ / 2; x = x + u / HZ / 2
        out[i] = x
    return out
def at(A, t, pre=.6): i = np.clip((t + pre) * HZ, 0, len(A) - 1.001); j = int(i); return A[j] + (A[j + 1] - A[j]) * (i - j)
def drift(t, seed, amp=1.0, hz=.45):   # slow, never repeating
    r = np.random.RandomState(seed); return amp * sum(math.sin(2 * PI * hz * k * t + r.rand() * 6.28) / k for k in (1, 1.73, 2.9)) / 1.6
def loudness(wav, fps=HZ, floor=.06):
    """Opening of the mouth from 0 to 1 at every 1/120 s: how loud the voice is, opened fast and closed a bit slower, so quiet consonants shut it."""
    import wave
    w = wave.open(str(wav)); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768; r = w.getframerate(); n = int(len(a) / r * fps) + 1
    e = np.array([math.sqrt(np.mean(a[max(int((i / fps - .012) * r), 0):int((i / fps + .012) * r) + 1] ** 2) + 1e-12) for i in range(n)]); e = e / (np.percentile(e, 95) + 1e-9); e = np.clip((e - floor) / (1 - floor), 0, 1) ** .7; o = np.zeros(n); y = 0
    for i in range(n): y += (e[min(i + int(.02 * fps), n - 1)] - y) * (.35 if e[min(i + int(.02 * fps), n - 1)] > y else .16); o[i] = y
    return o


# ---------------------------------------------------------------- bones
def align(a, b):   # smallest turn from a to b
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b
    if c < -.9999: return rot((PI, 0, 0))
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def aff(R, p0, p1): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = V(p1) - R @ V(p0); return M   # turns about p0 and moves p0 to p1
def seg(P, a, b, r):   # distance to a bone with thickness r
    a, b = V(a), V(b); d = b - a; t = np.clip((P - a) @ d / (d @ d + 1e-12), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1) - r
def soft(D, s): D = np.stack(D, 1); W = np.exp(-(D - D.min(1, keepdims=True)) / s); W[W < .01] = 0; return W / W.sum(1, keepdims=True)
def along(P, pts):   # hat weights: every point hangs on the two nearest nodes of a line
    pts = V(pts); n = len(pts); best = np.full(len(P), 9.0); u = np.zeros(len(P))
    for i in range(n - 1):
        d = pts[i + 1] - pts[i]; t = np.clip((P - pts[i]) @ d / (d @ d + 1e-12), 0, 1); q = np.linalg.norm(P - pts[i] - t[:, None] * d, axis=1); m = q < best; best[m], u[m] = q[m], i + t[m]
    W = np.zeros((len(P), n)); j = np.minimum(u.astype(int), n - 2); W[np.arange(len(P)), j] = 1 - (u - j); W[np.arange(len(P)), j + 1] = u - j; return W
def chain(p0, p1, end=None):   # one matrix for each node of a line that goes from p0 to p1; end = turn of the last node
    p0, p1 = V(p0), V(p1); t0, t1 = np.gradient(p0, axis=0), np.gradient(p1, axis=0); return [aff(align(a, b) if end is None or i < len(p0) - 1 else end, x, y) for i, (a, b, x, y) in enumerate(zip(t0, t1, p0, p1))]


class Skin:
    """A mesh whose points follow bones. Weights once, matrices for every picture."""
    def __init__(s, o, W=None):
        s.o = o; me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); s.v = v.reshape(-1, 3).astype(float); s.W = W(s.v) if callable(W) else W; s.col = None
    def set(s, v): s.o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); s.o.data.update()
    def pose(s, Ms, v=None):
        v = s.v if v is None else v; M = np.tensordot(s.W, np.stack(Ms)[:, :3], 1); s.set(np.einsum("nij,nj->ni", M[:, :, :3], v) + M[:, :, 3])
    def colour(s, f):   # f(old colours) -> new
        a = s.o.data.color_attributes["Col"]
        if s.col is None: c = np.empty(len(s.v) * 4, np.float32); a.data.foreach_get("color", c); s.col = c.reshape(-1, 4)
        a.data.foreach_set("color", f(s.col.copy()).ravel())
def mouth_warp(v, mw, c0, h0, c1, h1, y0, y1, wide=1.0, reach=.030):
    """Moves the opened mouth a head was built with to another opening. c, h = middle and half height of the opening for u from -1 to 1, before and after."""
    out = v.copy(); u = np.clip(v[:, 0] / mw, -1, 1); C0, H0, C1, H1 = c0(u), h0(u), c1(u), h1(u); d = v[:, 2] - C0; a = np.abs(d); k = 1 - sm((a - H0) / reach); front = (1 - sm((v[:, 1] - y0) / (y1 - y0))) * (1 - sm((np.abs(v[:, 0]) - mw) / (mw * .9)))
    nd = np.where(a < H0, d * H1 / np.maximum(H0, 1e-5), d + np.sign(d) * (H1 - H0) * k); out[:, 2] += front * (nd + C0 + (C1 - C0) * k - v[:, 2]); out[:, 0] += front * k * v[:, 0] * (wide - 1); return out
def lid(er, m, parent, k=1.07):   # half a shell that turns about the middle of the eye; upper lid as built, lower lid upside down
    p = [(math.cos(t) * er * k, math.sin(t) * er * k) for t in np.linspace(PI / 2, 0, 14)] + [(er * (k - .015), -er * .035), (er * 1.012, -er * .02), (er * 1.010, er * .06)]; p[0] = (1e-4, p[0][1]); o = lathe(p[::-1], m, parent=parent, n=40); o.modifiers.clear(); return o
def lid_turn(up, lo, roll=0): R = rot((0, roll, 0)); return R @ rot((-math.radians(up), 0, 0)), R @ rot((PI - math.radians(lo), 0, 0))
def place(o, R, p): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p; o.matrix_basis = Matrix(M)
def leg(a0, k0, f0, a1, f1, hint): l1, l2 = np.linalg.norm(V(k0) - a0), np.linalg.norm(V(f0) - k0); k1, f1 = elbow(a1, f1, l1, l2, hint); return aff(align(V(k0) - a0, k1 - a1), a0, a1), aff(align(V(f0) - k0, f1 - k1), k0, k1), f1
def gait(ph, amp, stride, lift):   # where a foot is: on the floor for half the step, through the air for the other half
    p = ph % 1; return (amp * stride * (1 - 4 * p) / 2, 0) if p < .5 else (amp * stride * (4 * p - 3) / 2, amp * lift * math.sin((p - .5) * 2 * PI))


class Actor:
    """act() bakes a list of (time, changes); apply(t) puts the figure in that moment."""
    F = {}
    def __init__(s, seed=0): s.seed, s.alive, s.after = seed, 1.0, []; s.pose = dict(s.P)
    def flat(s, d):
        o = {}
        for k, v in d.items():
            for a, b in s.expand(k, v): o[a] = b
        return o
    def act(s, keys, T, wind=.14):
        keys = [(t, s.flat(d)) for t, d in keys]; s.T = T; p = {**{a: b for k, v in s.P.items() for a, b in s.expand(k, v)}, **keys[0][1]}; s.B = {}
        for k in {k for _, d in keys for k in d} | set(p): f, z = s.F.get(k, (4, .6)); s.B[k] = bake([(-9, p[k])] + [(t, d[k]) for t, d in keys[1:] if k in d], T, f, z, 0 if k in s.STRAIGHT else wind)
        s.simulate(); return s
    def g(s, k, t): v = at(s.B[k], t); return v if len(v) > 1 else float(v[0])
    def simulate(s): pass
    def say(s, words, t0=0.0, amp=1.0, nod=1.0):
        """After act(): the mouth says these words. words = Voice().words(...): dicts with a, b (seconds in the film) and ph (sounds); t0 = where this shot starts in the film. The look of the face stays, only the mouth is taken over while he speaks."""
        n = len(s.B["mouth"]); t = np.arange(n) / HZ - .6; k, op, wi, pr = visemes(words, t + t0); s.B = {a: b.copy() for a, b in s.B.items()}; mix = lambda a, v, w=1.0: s.B.__setitem__(a, s.B[a] + (v - s.B[a]) * (k * w)[:, None])
        mix("mouth", (op * amp)[:, None]); mix("wide", s.B["wide"] ** .5 * wi[:, None]); "press" in s.B and mix("press", pr[:, None]); mix("curve" if "curve" in s.B else "smile", 0, .60); s.B["head"][:, 0] -= 3.2 * nod * k * np.convolve(op, np.ones(13) / 13, "same"); s.B["squash"][:, 0] += .012 * nod * k * np.convolve(op, np.ones(13) / 13, "same"); s.simulate(); return s


# ---------------------------------------------------------------- Craig
HAND = dict(clasp=dict(L=((-.028, -.116, .200), (1, -.1, -.3), (.42, -.10, .9)), R=((.028, -.116, .200), (-1, -.1, -.3), (-.42, -.10, .9))))
# What his face says. He has no brows: the upper lids tilt instead (roll + = the outer ends hang down, worried or hopeful), the pupils grow when he wants something and shrink when he is scared.
# guard = 1: the lids never cover the pupils, whatever lids and gaze say, so he never looks sleepy or smug. Only faces that mean it have less.
FACE = dict(calm=dict(lids=(58, -62), roll=(0, 0), pupil=(1, 1), mouth=0, curve=.22, wide=1.0, skew=0, guard=1),
            hope=dict(lids=(64, -70), roll=(20, 20), pupil=(1.20, 1.20), mouth=.26, curve=.42, wide=.86, skew=0, guard=1),
            joy=dict(lids=(86, -86), roll=(8, 8), pupil=(1.32, 1.32), mouth=1.0, curve=.42, wide=1.10, skew=0, guard=1),
            pride=dict(lids=(70, -52), roll=(6, 6), pupil=(1.12, 1.12), mouth=0, curve=.95, wide=1.24, skew=0, guard=1),
            proud=dict(lids=(74, -78), roll=(4, 4), pupil=(1.16, 1.16), mouth=0, curve=.85, wide=1.20, skew=0, guard=1),   # proud and clueless: eyes wide open, a big shut smile
            doubt=dict(lids=((30, -30), (70, -66)), roll=(-14, 18), pupil=(.74, .74), mouth=0, curve=-.45, wide=.80, skew=.38, guard=.35),
            fear=dict(lids=(88, -88), roll=(16, 16), pupil=(.42, .42), mouth=.35, curve=-.75, wide=.95, skew=0, guard=1),
            angry=dict(lids=(26, -46), roll=(-30, -30), pupil=(.80, .80), mouth=0, curve=-.80, wide=1.05, skew=0, guard=0),   # only picture 26
            deadpan=dict(lids=(6, -48), roll=(0, 0), pupil=(.80, .80), mouth=0, curve=-.35, wide=.85, skew=0, guard=0))   # only Dennis, picture 9
def grip(p, axis, palm, side):
    """hands={side: grip(...)}: the hand closes round a stick through p. axis = along the stick, towards the thumb; palm = where the palm looks; side = "L" or "R". For sticks up to 5 mm thick (radius); thicker ones: say "hold" as fourth word of the result."""
    q = -1 if side == "L" else 1; s = unit(axis); n = unit(V(palm) - s * (V(palm) @ s)); d = np.cross(s, n) * q; return (tuple(V(p) - d * HANDL * GRIP[0] - n * HANDL * GRIP[1]), tuple(n), "grip", tuple(d))
def point_at(tip, d, palm, side):
    """hands={side: point_at(...)}: the tip of the first finger touches tip and points along d."""
    q = -1 if side == "L" else 1; d = unit(d); n = unit(V(palm) - d * (V(palm) @ d)); P = digits(V(0, 0, 0), d, n, q, HANDL, CURL["point"], 1.5)[0][0]; f = unit(P[-1] - P[0]); d2 = align(f, d) @ d; P = digits(V(0, 0, 0), d2, unit(n - d2 * (n @ d2)), q, HANDL, CURL["point"], 1.5)[0][0]; return (tuple(V(tip) - P[-1] - d * HANDL * .070), tuple(n), "point", tuple(d2))
HOLD = np.stack([(0, 0, -1), (0, 1, 0), (1, 0, 0)], 1).astype(float)
GRIP = (.50, .235)   # middle of the closed hand, in hand lengths from the wrist: along the hand, out of the palm
class CraigRig(Actor):
    P = dict(loc=(0, 0, 0), turn=0, squash=0, lean=(0, 0, 0), head=(0, 0, 0), stalks="up", reach=1.0, gaze=(0, 0), lids=(34, -58), roll=(0, 0), pupil=(1, 1), mouth=0.0, curve=0.0, wide=1.0, skew=0.0, claws=dict(L=((-.156, -.040, .215), (-.22, -.05, 1)), R=((.152, -.040, .225), (.22, -.05, 1))),
             hands=HAND["clasp"], feel="rest", wag=0, blush=0, walk=0, phase=0, guard=1.0, press=0.0)
    F = dict(loc=(2.6, .75), turn=(3, .7), squash=(5, .32), lean=(2.8, .45), head=(3.4, .45), stalkL=(4.2, .34), stalkR=(3.9, .34), reach=(4.6, .33), gazeL=(11, .9), gazeR=(11, .9), lidL=(9, .62), lidR=(8.4, .62), rollL=(5, .6), rollR=(5, .6), pupil=(6, .55), mouth=(9, .8), curve=(6, .6), wide=(8, .7), skew=(6, .6),
             clawL=(2.6, .42), clawR=(3.1, .42), handL=(4.4, .5), handR=(4.7, .5), feelL=(3.0, .5), feelR=(2.8, .5), wag=(2, .4), blush=(1.6, 1), walk=(5, 1), phase=(0, 1), guard=(6, 1), press=(0, 1), curlL=(5.5, .6), curlR=(5.2, .6))
    STRAIGHT = ("guard", "press", "mouth", "gazeL", "gazeR", "lidL", "lidR", "blush", "walk", "phase", "loc", "feelL", "feelR")
    def expand(s, k, v):
        two = lambda x: x if hasattr(x[0], "__len__") else (x, x)
        if k == "face": return sum((s.expand(a, b) for a, b in FACE[v].items()), [])
        if k == "stalks": v = STALKS[v] if isinstance(v, str) else v; return [("stalkL", unit(v[0])), ("stalkR", unit(v[1]))]
        if k == "feel": v = (v, v) if isinstance(v, str) or len(v) != 2 else v; return [("feel" + q, np.ravel(V(FEEL[x] if isinstance(x, str) else x) * (i, 1, 1))) for q, i, x in zip("LR", (-1, 1), v)]
        if k == "gaze": v = two(v); return [("gazeL", v[0]), ("gazeR", v[1])]
        if k == "lids": v = two(v); return [("lidL", v[0]), ("lidR", v[1])]
        if k == "roll": return [("rollL", v[0]), ("rollR", v[1])]
        if k in ("claws", "hands"): return [(k[:-1] + q, np.ravel(V(x[0]).tolist() + sum([unit(y).tolist() for y in x[1:] if not isinstance(y, str)], []))) for q, x in v.items()] + [("curl" + q, V(CURL[y])) for q, x in v.items() for y in x if isinstance(y, str)]
        if k == "curl": return [("curl" + q, V(CURL[x] if isinstance(x, str) else x)) for q, x in v.items()]
        return [(k, v)]
    REST = dict(claws=dict(L=((-.185, -.050, .205), (-.45, -.05, 1)), R=((.180, -.050, .215), (.40, -.05, 1))), wrist=dict(L=((-.060, -.125, .165), (.9, -.2, -.3), (-.05, -.75, .65)), R=((.060, -.125, .165), (-.9, -.2, -.3), (.05, -.75, .65))))
    OP, SLOT = .036, .005   # widest opening; opening he is built with (nearly shut, so the shut mouth is the clean one)
    def __init__(s, at=(0, 0, 0), hands=None, seed=0, short=None, pal=None, size=1.0, h=.0013, **k):
        """hands = shape of the hands when nothing else is asked for, {L/R: name}; any name in CURL can follow at any time: act([(0, dict(curl=dict(R="fist")))]). short = side of a feeler that is only half as long. pal = other colours, {"SHELL": ...}."""
        super().__init__(seed); G = globals(); import series_craig as mod; old = {a: getattr(mod, a) for a in (pal or {})}; [setattr(mod, a, b) for a, b in (pal or {}).items()]; have = set(bpy.data.objects); nm = {**dict(L="flat", R="flat"), **(hands or {})}; s.short = short
        try: r = craig(at, 0, stalks="up", lids=(80, -80), mouth=(s.SLOT, 0), claws=s.REST["claws"], hands={q: (w[0], w[1], "flat", w[2]) for q, w in s.REST["wrist"].items()}, size=size, h=h, rig=True, **k); shell, lipc = mod.SHELL, mod.LIP
        finally: [setattr(mod, a, b) for a, b in old.items()]
        s.root, s.up, s.he, s.bd, s.at, s.size = r["root"], r["up"], r["head"], r["bd"], V(at), size; new = s.objs = [o for o in bpy.data.objects if o not in have]; by = lambda n: sorted([o for o in new if o.name.split(".")[0] == n], key=lambda o: o.name); Z = lambda *q: V(*q) - V(0, 0, .10); s.Z = Z; s.hs = s.he.scale[0]
        # tail and body
        T = bez([V(.01, .05, .118), V(.050, .088, .088), V(.098, .098, .064), V(.140, .088, .054), V(.172, .070, .056)], 6); s.T0 = np.array([Z(p) for p in np.vstack([T, [.215, .052, .060]])]); s.body = Skin(by("body")[0])
        W = along(s.body.v, s.T0); d = np.min([seg(s.body.v, s.T0[i], s.T0[i + 1], .036) for i in range(6)], 0); k_ = sm((seg(s.body.v, Z(0, .005, .15), Z(0, .005, .085), .050) - d + .012) / .024)[:, None]; W = W * k_; W[:, 0] += 1 - k_[:, 0]; s.body.W = W
        s.legs = Skin(by("legs")[0]); s.L0 = {q: (V(q * .034, .005, .105), V(q * .050, -.012, .060), V(q * .044, -.006, .010)) for q in (-1, 1)}
        def lw(P): a = [seg(P, *s.L0[q][:2], .012) for q in (-1, 1)]; b = [seg(P, *s.L0[q][1:], .010) for q in (-1, 1)]; f = [seg(P, (q * .046, -.036, .006), (q * .046, .0, .006), .012) for q in (-1, 1)]; return soft([a[0], b[0], f[0], a[1], b[1], f[1]], .003)
        s.legs.W = lw(s.legs.v)
        # head: mouth, stalks, eyes with lids, feelers
        s.head = Skin(by("head")[0]); s.y0 = float(s.head.v[(np.abs(s.head.v[:, 0]) < .02) & (np.abs(s.head.v[:, 2] + .017) < .02)][:, 1].min()); s.er = .0290; s.eye = {}; sh = mat(shell, .34, coat=.5, sss=.05, radius=.004); V_ = Skin(by("stalks")[0]); J_ = Skin(by("stalk joints")[0]); eyes, gl = by("eye"), by("glint"); s.stalk, s.S0, s.lids = {}, {}, {}
        for i, (q, n) in enumerate(((-1, "L"), (1, "R"))): s.S0[n] = s.stalkline(q, unit(STALKS["up"][i])); s.eye[n] = (eyes[i], gl[i]); s.lids[n] = (lid(s.er, sh, s.he), lid(s.er, sh, s.he, 1.06))
        def sw(P): out = np.zeros((len(P), 14)); [out.__setitem__((slice(None), slice(i * 7, i * 7 + 7)), (lambda A, k: A * (1 - k) + np.eye(7)[6] * k)(along(P, s.S0[n]), sm((s.er * 1.50 - np.linalg.norm(P - s.S0[n][-1], axis=1)) / (s.er * .32))[:, None]) * ((P[:, 0] < 0) == (i == 0))[:, None]) for i, n in enumerate("LR")]; return out
        s.stalks = V_; s.sj = J_; V_.W, J_.W = sw(V_.v), sw(J_.v); w = [o for o in by("tubes") if o.parent == s.he]; s.whip, s.F0 = {}, {}
        for i, n in enumerate("LR"): s.F0[n] = s.feelerline(n, np.ravel(V(FEEL["rest"]) * ((-1, 1)[i], 1, 1)), cut=False); s.whip[n] = Skin(w[i * 2], along(np.empty((0, 3)), s.F0[n])); s.whip[n].W = along(s.whip[n].v, s.F0[n])
        s.objs += [o for q in s.lids.values() for o in q]
        s.fj = Skin(by("feeler joints")[0]); s.fj.W = np.concatenate([along(s.fj.v, s.F0[n]) * ((s.fj.v[:, 0] < 0) == (n == "L"))[:, None] for n in "LR"], 1)
        s.tongue = ball(1.0, mat("#a8483c", .35, coat=.5, sss=.2, radius=.004), parent=s.he, n=24); s.objs.append(s.tongue); s.coll = [Skin(o) for n in ("collar", "lanyard") for o in by(n)]
        for k_ in s.coll: k_.k = sm((k_.v[:, 2] - Z(0, 0, .262)[2]) / .030)[:, None]   # the band round the neck goes with the head, the points stay on the shirt
        # claws and the tiny arms
        s.claw, s.band, s.arm = {}, {}, {}; c, b, a = by("claw"), by("band"), by("little arm"); base = r["base"]
        for i, (q, n, w, hh) in enumerate(((-1, "L", .130, .195), (1, "R", .056, .150))):
            o, d = s.REST["claws"][n]; s.claw[n] = Skin(c[i]); j = s.clawbones(q, V(o), unit(d)); s.claw[n].b0 = j; s.claw[n].W = soft([seg(s.claw[n].v, j[0], j[1], .014), seg(s.claw[n].v, j[1], j[2], .016), np.minimum(seg(s.claw[n].v, j[2] + j[3][:, 2] * .03, j[2] + j[3][:, 2] * hh * .8, w * .34), seg(s.claw[n].v, j[2], j[2] + j[3][:, 2] * .03, .017))], .0035); s.band[n] = b[i]
            s.claw[n].z = ((s.claw[n].v - j[2]) @ j[3])[:, 2] / hh * s.claw[n].W[:, 2]
            s.arm[n] = Skin(a[i]); s.arm[n].sh = V(q * .052, base.front(q * .052, .115) + .004, .115); j = s.armbones(q, n, np.ravel([s.REST["wrist"][n][0], *map(unit, s.REST["wrist"][n][1:])])); s.arm[n].b0 = j; s.arm[n].W = soft([seg(s.arm[n].v, j[0], j[1], .009), seg(s.arm[n].v, j[1], j[2], .008), seg(s.arm[n].v, j[2] + j[3][:, 1] * .010, j[2] + j[3][:, 1] * .050, .010)], .0022)
            # fingers: five little chains that live in the hand
            H = np.eye(4); H[:3, :3], H[:3, 3] = j[3], j[2]; s.arm[n].H = H; s.arm[n].D0 = D0 = s.fingers(q, CURL["flat"]); v = (s.arm[n].v - j[2]) @ j[3]; pal = np.minimum(ell((0, HANDL * .27, 0), (HANDL * .235, HANDL * .30, HANDL * .125)).f(v), ell((0, HANDL * .42, 0), (HANDL * .25, HANDL * .13, HANDL * .105)).f(v))
            Q = soft([pal] + [np.min([seg(v, P[i_], P[i_ + 1], HANDL * .078) for i_ in range(3)], 0) for P in D0], .0007); s.arm[n].F = np.concatenate([Q[:, :1]] + [Q[:, i_ + 1:i_ + 2] * along(v, P) for i_, P in enumerate(D0)], 1); s.arm[n].W = np.concatenate([s.arm[n].W[:, :2], s.arm[n].W[:, 2:3] * s.arm[n].F], 1)
        s.P = {**s.P, **{"curl" + q: V(CURL[nm[q]]) for q in "LR"}}; s.grab = {}
        # lips: a rim that is laid round the opening again for every picture
        u = np.linspace(-1, 1, 33); s.lipy = r["front"](u * MW, 0 * u - .017); f = [(i_ * 10 + j_, i_ * 10 + (j_ + 1) % 10, i_ * 10 + 10 + (j_ + 1) % 10, i_ * 10 + 10 + j_) for i_ in range(32) for j_ in range(10)]; f = np.array(f + [(a_ + 330, b_ + 330, c_ + 330, d_ + 330) for a_, b_, c_, d_ in f]); s.lip = Skin(mesh("lips", s.lipline(0, .1, 1, 0, 0), f, mat(None, .30, coat=.45, sss=.12, radius=.004), np.tile(V(col(lipc)), (660, 1)), s.he)); s.objs.append(s.lip.o)
        g = 33; s.maw = Skin(mesh("maw", s.mawsheet(.1, 0, 1, 0), [(j * g + i_, j * g + i_ + 1, j * g + g + i_ + 1, j * g + g + i_) for j in range(6) for i_ in range(g - 1)], mat("#3a1216", .75), parent=s.he)); s.objs.append(s.maw.o)   # a smooth dark throat right behind the lips, whatever the shell does there
        v = s.head.v; deep = v[:, 1] - np.interp(v[:, 0], u * MW, s.lipy); k_ = (np.abs(v[:, 0]) < MW * 1.06) & (np.abs(v[:, 2] + .017) < .0085) & (deep < .045); s.head.colour(lambda C: (C.__setitem__((slice(None), slice(0, 3)), C[:, :3] + (V(col("#1c0f10")) - C[:, :3]) * (k_ * sm((deep - .0010) / .0012))[:, None]), C)[1].astype(np.float32)); s.head.col = None   # the walls of the mouth are dark, so no light edge shows when it opens
        s.ties = by("tie"); s.short = short
    def tie(s, on=True): [setattr(o, "hide_render", not on) for o in s.ties]; return s   # needs CraigRig(tie_=True)
    @staticmethod
    def fingers(q, cu): return [np.array(P) for P, _, _ in digits(V(0, 0, 0), V(0, 1, 0), V(0, 0, -q), q, HANDL, cu, 1.5)]
    def lipline(s, op, cu, wi, sk, pr):   # points of the upper and the lower lip
        u = np.linspace(-1, 1, 33); a2 = np.maximum(1 - np.abs(u) ** 2.4, 0); c = -.017 + cu * MW * (u * u - .4) + sk * MW * u - op * .15 * a2; h = (.0023 - .0017 * pr) * np.maximum(1 - np.abs(u) ** 6, 0) + op / 2 * a2; out = []; pout = max(1 - wi, 0); a = np.arange(10) * PI / 5
        for q, r0 in ((1, .0019), (-1, .0032)):
            r = r0 * (1 + .9 * pout) * (1 - .35 * pr) * (.34 + .66 * np.maximum(1 - np.abs(u) ** 5, 0)); P = np.stack([u * MW * wi, s.lipy - .0004 - pout * .006 * a2 + pr * .0012, c + q * (h + r * .75 * (1 - .4 * pr))], 1); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; A = np.cross(T, (0, 1, 0)); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(T, A); out.append((P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3))
        return np.concatenate(out)
    def mawsheet(s, op, cu, wi, sk):
        u = np.linspace(-1, 1, 33); a2 = np.maximum(1 - np.abs(u) ** 2.4, 0); c = -.017 + cu * MW * (u * u - .4) + sk * MW * u - op * .15 * a2; h = op / 2 * a2 + .0008; return np.concatenate([np.stack([u * MW * wi, s.lipy + .0025 + .016 * a2 * math.sqrt(1 - q * q) * min(op / .02, 1), c + q * h], 1) for q in np.linspace(1, -1, 7)])
    def hold(s, side, o, at=(0, 0, 0), e=(0, 0, 0)):
        """The thing o stays in that hand from now on: its own origin sits in the middle of the grip, its own z runs along the stick towards the thumb."""
        o.parent = s.up; s.grab[side] = s.grab.get(side, []) + [(o, V(at), rot(e))]; return s
    def drop(s, side): s.grab.pop(side, None); return s
    def copy(s, at, seed, short=None, size=None):   # the same animal once more, without building it again
        import copy; new = {o: o.copy() for o in s.objs}; n = copy.copy(s); n.seed, n.at, n.short, n.after, n.size, n.grab = seed, V(at), short, [], size or s.size, {}; done = {}
        for a, b in new.items(): b.data = a.data.copy() if a.data else None; bpy.context.scene.collection.objects.link(b); b.parent = new.get(a.parent); b.matrix_parent_inverse = a.matrix_parent_inverse.copy()
        def m(x):
            if isinstance(x, bpy.types.Object): return new.get(x, x)
            if isinstance(x, Skin): k = copy.copy(x); k.o = new[x.o]; return k
            if isinstance(x, dict): return {a: m(b) for a, b in x.items()}
            return type(x)(m(b) for b in x) if isinstance(x, (tuple, list)) else x
        [setattr(n, a, m(b)) for a, b in vars(s).items() if a not in ("objs", "after", "grab", "B", "fee", "swing", "seed", "at", "short", "size")]; n.objs = list(new.values()); return n
    def stalkline(s, q, d, reach=1.0): a = V(q * .047, -.026, .044); d = unit(d); e = a + d * .056 * reach + V(0, -.008, 0) * sm((d[2] - .3) / .4); o = e + d * .017; m = (a + e) / 2 + V(q * .004, .004, 0); return np.vstack([bez([a, m, e], 6), o])
    def feelerline(s, n, w, cut=True):
        q = -1 if n == "L" else 1; w = V(w).reshape(-1, 3); a = V(q * .066, -.040, -.004); m = lerp(a, w[0], .52) + V(q * .010, -.008, -.004); p = bez(w, 14)
        if cut and s.short == n: p = p[0] + (p - p[0]) * .45
        return np.vstack([a, m, p])
    def clawbones(s, q, o, d):
        o, d = s.Z(o), unit(d); sh = s.Z(q * .100, -.012, .238); M = frame(y=unit(V(0, 1, 0) - d * d[1]), z=d); far = np.linalg.norm(o - sh); o = sh + (o - sh) * min(1, .115 / max(far, 1e-6)) if far > .115 else o; e, w = elbow(sh, o, .056, .064, (q * .25, .10, -1)); return sh, e, w, M
    def armbones(s, q, n, k): t, pn, d = V(k[:3]), V(k[3:6]), unit(k[6:9]); sh = s.arm[n].sh; e, w = elbow(sh, s.Z(t), .052, .050, (q, -.3, -.8)); pn = unit(pn - d * (pn @ d)); return sh, e, w, frame(x=np.cross(pn, d) * q, y=d)
    def body_at(s, t):   # root, waist and head as matrices, with breathing and swaying on top of what was asked for
        A = s.alive; S = s.seed * 17; sq = s.g("squash", t) + A * .012 * math.sin(2 * PI * (.42 * t + S * .13)); wk, ph = s.g("walk", t), s.g("phase", t); loc = s.at + s.g("loc", t); bob = -.006 * wk * (1 - math.cos(4 * PI * ph)) / 2
        R = Matrix.LocRotScale(Vector(loc), Euler((0, 0, math.radians(s.g("turn", t)))), Vector((s.size,) * 3)); l = [math.radians(a + A * drift(t, S + 1 + i, (.8, 1.1, .8)[i])) for i, a in enumerate(s.g("lean", t))]; l[1] += .07 * wk * math.sin(2 * PI * ph)
        U = Matrix.LocRotScale(Vector((0, 0, .10 + bob - .02 * max(-sq, 0))), Euler(l), Vector((1 - sq * .5, 1 - sq * .5, 1 + sq))); h = [math.radians(a + A * drift(t, S + 5 + i, (1.3, 1.6, 1.6)[i], .38)) for i, a in enumerate(s.g("head", t))]
        return R, U, Matrix.LocRotScale(s.he.location, Euler(h), Vector((s.hs * (1 - sq * .25), s.hs * (1 - sq * .25), s.hs * (1 + sq * .4)))), (wk, ph, bob)
    def simulate(s):   # feelers and badge drag behind and swing past: springs in the room, softer towards the tip
        n = len(s.B["loc"]); t = np.arange(n) / HZ - .6; W = [s.body_at(x) for x in t]; H = np.array([np.array(r @ u @ h) for r, u, h, _ in W]); s.fee = {}
        for i, q in enumerate("LR"):
            L = np.array([s.feelerline(q, at(s.B["feel" + q], x) + s.alive * .010 * np.repeat(np.linspace(0, 1, 5) ** 1.5, 3) * [drift(x, s.seed * 17 + 40 + 5 * i + j % 3, 1, .5) for j in range(15)]) for x in t]); G = np.einsum("tij,tnj->tni", H[:, :3, :3], L) + H[:, None, :3, 3]; m = L.shape[1]
            f = np.concatenate([[99, 99, 99], np.linspace(9, 2.3, m - 3)])[:, None]; w = 2 * PI * f; X = G[0].copy(); U = np.zeros_like(X); out = np.empty_like(G); ln = np.linalg.norm(np.diff(L, axis=1), axis=2) * s.hs * s.size
            for k in range(n):
                for _ in range(3): dt = 1 / HZ / 3; U = U + (w * w * (G[k] - X) - 2 * .34 * w * U) * dt; X = X + U * dt
                e = X - G[k]; e[3:-1] = .25 * e[2:-2] + .5 * e[3:-1] + .25 * e[4:]; X = G[k] + e   # stiff enough to bend in one arc, never in a zigzag
                X[:3], U[:3] = G[k][:3], 0
                for j in range(3, m): d = X[j] - X[j - 1]; X[j] = X[j - 1] + d / (np.linalg.norm(d) + 1e-9) * ln[k, j - 1]
                out[k] = X
            I = np.linalg.inv(H); s.fee[q] = np.einsum("tij,tnj->tni", I[:, :3, :3], out) + I[:, None, :3, 3]
        hip = np.array([np.array(r @ u)[:3, 3] for r, u, _, _ in W]); ac = np.gradient(np.gradient(hip, axis=0), axis=0) * HZ * HZ; ly = np.array([math.radians(at(s.B["lean"], x)[1]) for x in t]); lx = np.array([math.radians(at(s.B["lean"], x)[0]) for x in t]); a = np.zeros(2); u = np.zeros(2); s.swing = np.zeros((n, 2)); w = 2 * PI * 2.1
        for k in range(n): g = V(-np.clip(ac[k, 1], -6, 6) * .05 - lx[k], np.clip(ac[k, 0], -6, 6) * .05 - ly[k]); u = u + (w * w * (g - a) - 2 * .16 * w * u) / HZ; a = a + u / HZ; s.swing[k] = np.clip(a, -.5, .5)
    def apply(s, t):
        R, U, H, (wk, ph, bob) = s.body_at(t); s.root.matrix_basis, s.up.matrix_basis, s.he.matrix_basis = R, U, H; A, S = s.alive, s.seed * 17; Z = s.Z
        g = [s.g("wag", t - .05 * i) + A * drift(t - .09 * i, S + 60, 5, .5) for i in range(7)]; p = [s.T0[0]]; r = np.eye(3)
        for i in range(6): r = rot((0, math.radians(-.35 * g[i] * i / 5), math.radians(g[i] * (.3 + i / 6)))) @ r; p.append(p[-1] + r @ (s.T0[i + 1] - s.T0[i]))
        M = chain(s.T0, p); M[0] = np.eye(4); s.body.pose(M); up = np.array(U); M = []
        for q in (-1, 1):
            a0, k0, f0 = s.L0[q]; y, z = gait(ph + (q > 0) * .5, wk, .075, .026); sw = V(0, 0, 0); a1 = (up @ np.append(a0 - V(0, 0, .10), 1))[:3]; m1, m2, f1 = leg(a0, k0, f0, a1, f0 + V(0, y, z), (q * .5, -1, 0)); M += [m1, m2, aff(rot((-z * 14, 0, 0)), f0, f1)]
        s.legs.pose(M)
        # face
        op = max(s.g("mouth", t), 0) * s.OP; cu = s.g("curve", t) + A * drift(t, S + 70, .03); wi, sk = s.g("wide", t), s.g("skew", t); cu *= min(wi, 1) ** 2.5; mw = MW; mz = -.017; ar = lambda u: np.maximum(1 - np.abs(u) ** 5, 0); a2 = lambda u: np.maximum(1 - np.abs(u) ** 2.4, 0)
        s.head.set(mouth_warp(s.head.v, mw, lambda u: mz - s.SLOT * .1 + 0 * u, lambda u: .0015 + s.SLOT / 2 * ar(u), lambda u: mz + cu * mw * (u * u - .4) + sk * mw * u - op * .15 * a2(u), lambda u: .0019 * (1 - .75 * s.g('press', t)) + op / 2 * a2(u), s.y0 + .024, s.y0 + .046, wi)); s.lip.set(s.lipline(op, cu, wi, sk, s.g("press", t))); s.maw.set(s.mawsheet(op, cu, wi, sk)); s.maw.o.hide_render = op < .0012; Ms = []; to = max(op - .010, 0); s.tongue.hide_render = to <= 0; s.tongue.location = (sk * .01, s.y0 + .0150, mz - op * .55 + cu * mw * -.4); s.tongue.scale = (.0200 * wi, .0075, .001 + to * .38)
        if s.coll: M = np.array(H) @ np.linalg.inv(np.array(Matrix.LocRotScale(s.he.location, None, Vector((s.hs,) * 3)))); [k_.set(k_.v + (k_.v @ M[:3, :3].T + M[:3, 3] - k_.v) * k_.k) for k_ in s.coll]
        for i, (q, n) in enumerate(((-1, "L"), (1, "R"))):
            d = unit(s.g("stalk" + n, t)) + A * V(drift(t, S + 80 + i, .035, .7), drift(t, S + 84 + i, .035, .6), 0); re = s.g("reach", t) * (1 + A * drift(t, S + 88 + i, .015, .8)); p = s.stalkline(q, d, re); tl = align(unit(STALKS["up"][i]), unit(d)); tl = np.array(Matrix(tl).to_quaternion().slerp(Matrix(np.eye(3)).to_quaternion(), .75).to_matrix()); Ms += chain(s.S0[n], p, tl)
            o = p[-1]; ul, ll = s.g("lid" + n, t); blink = s.blinks(t); gu, pz, gz = s.g("guard", t), math.degrees(math.asin(min(PUPIL[1] * s.g("pupil", t)[i], .66))), s.g("gaze" + n, t)[1]; ul, ll = lerp(ul, max(ul, min(gz + pz + 9, 88)), gu), lerp(ll, min(ll, max(gz - pz - 7, -88)), gu); ro = math.radians(s.g("roll" + n, t)) * q; ul, ll = lerp(ul, -8, blink), lerp(ll, -10, blink); up_, lo_ = lid_turn(ul, ll, ro); place(s.lids[n][0], tl @ up_, o); place(s.lids[n][1], tl @ lo_, o)
            gx, gy = s.g("gaze" + n, t) + A * V(1.2 * round(drift(t, S + 90, 1, .9)), .8 * round(drift(t, S + 91, 1, .8))); E, G = s.eye[n]; place(E, tl @ rot((math.radians(-gy), 0, math.radians(gx))), o); E.scale = (s.er,) * 3; pu = s.g("pupil", t)[i]; E.color = (min(PUPIL[0] * pu, .66), min(PUPIL[1] * pu, .66), 0, 1); h_ = min(.50, math.sin(math.radians(max(ul - 13, 3)))); G.location = o + tl @ unit((-.50, -.80, h_)) * s.er * .97; G.hide_render = bool(ul < 16)
        s.stalks.pose(Ms); s.sj.pose(Ms); Ms = []
        for n in "LR": m = chain(s.F0[n], at(s.fee[n], t)); s.whip[n].pose(m); Ms += m
        s.fj.pose(Ms); bl = s.g("blush", t)
        for i, (q, n) in enumerate(((-1, "L"), (1, "R"))):
            k = s.g("claw" + n, t) + A * np.concatenate([[drift(t, S + 100 + 6 * i + j, .003) for j in range(3)], [drift(t, S + 103 + 6 * i + j, .035) for j in range(3)]]); a, b = s.claw[n].b0, s.clawbones(q, k[:3], k[3:]); sw = .10 * wk * math.sin(2 * PI * (ph + i * .5)); hand_ = aff(b[3] @ a[3].T, a[2], b[2]); s.claw[n].pose([aff(align(a[1] - a[0], b[1] - b[0]), a[0], b[0]), aff(align(a[2] - a[1], b[2] - b[1]), a[1], b[1]), hand_]); s.band[n].matrix_basis = Matrix(hand_)
            if abs(bl - getattr(s, "bl" + n, 0)) > .002: z = s.claw[n].z; s.claw[n].colour(lambda C: (C.__setitem__((slice(None), slice(0, 3)), C[:, :3] + (V(col("#D9583B")) - C[:, :3]) * (np.clip(bl, 0, 1.1) * .85 * sm((z - .62) / .30))[:, None]), C)[1].astype(np.float32)); setattr(s, "bl" + n, bl)
            k = s.g("hand" + n, t) + A * np.array([drift(t, S + 120 + 9 * i + j, .0018 if j < 3 else .03, .6) for j in range(9)]); a, b = s.arm[n].b0, s.armbones(q, n, k); N_ = np.eye(4); N_[:3, :3], N_[:3, 3] = b[3], b[2]; I_ = np.linalg.inv(s.arm[n].H); Ms = [aff(align(a[1] - a[0], b[1] - b[0]), a[0], b[0]), aff(align(a[2] - a[1], b[2] - b[1]), a[1], b[1]), N_ @ I_]
            for P, X in zip(s.arm[n].D0, s.fingers(q, s.g("curl" + n, t))): M = chain(P, X); M[0] = np.eye(4); Ms += [N_ @ m_ @ I_ for m_ in M]
            s.arm[n].pose(Ms)
            for o, at_, e_ in s.grab.get(n, []): M = np.eye(4); M[:3, :3] = HOLD @ e_; M[:3, 3] = V(0, HANDL * GRIP[0], -q * HANDL * GRIP[1]) + HOLD @ at_; o.matrix_basis = Matrix(N_ @ M)
        if s.bd: w = at(s.swing, t); s.bd.rotation_euler = (-.08 + min(w[0], .10 * math.tanh(max(w[0], 0) / .10)), .10 + w[1], 0)
        if s.ties and not s.ties[0].hide_render:   # hangs from the knot
            M = np.eye(4); M[:3, :3] = rot((min(at(s.swing, t)[0], 0) * .5, at(s.swing, t)[1] * .45, 0)); p = V(0, -.075, .165); M[:3, 3] = p - M[:3, :3] @ p; [setattr(o, "matrix_basis", Matrix(M)) for o in s.ties]
        for f in s.after: f(s, t)
    blink_at = ()
    def blinks(s, t): return max([0] + [1 - abs(t - b) / .075 for b in s.blink_at if abs(t - b) < .075])


# ---------------------------------------------------------------- people
class HumanRig(Actor):
    """Any figure made with human(): head, gaze, lids, brows, mouth, arms with elbows, legs that walk. make(pose, face) must build it, e.g. lambda pose, face: yvonne((0, 0, 0), 0, pose, face)."""
    P = dict(loc=(0, 0, 0), turn=0, squash=0, lean=(0, 0, 0), head=(0, 0, 0), gaze=(0, 0), lids=(30, -36), brow=(0, 0, 0, 0), mouth=0.0, smile=0.0, skew=0.0, wide=1.0, walk=0, phase=0)
    F = dict(loc=(2, .8), turn=(2.4, .7), squash=(4, .4), lean=(2, .5), head=(2.6, .5), gazeL=(11, .9), gazeR=(11, .9), lidL=(8, .65), lidR=(8, .65), brow=(5, .5), mouth=(0, 1), smile=(5, .6), skew=(5, .6), wide=(7, .7), handL=(2.8, .5), handR=(2.6, .5), walk=(4, 1), phase=(0, 1))
    STRAIGHT = CraigRig.STRAIGHT; OP = .030; expand = CraigRig.expand; blink_at = (); blinks = CraigRig.blinks
    def __init__(s, make, at=(0, 0, 0), seed=0, hands=None):
        """hands = {L/R: name of the hand shape}; they hang beside the body when nothing else is asked for."""
        super().__init__(seed); have = set(bpy.data.objects); nm = {**dict(L="relax", R="relax"), **(hands or {})}; p0 = None; probe = dict(L=((-.42, -.06, 1.02), (-1, .5, 0), (-.35, -.1, -1), (.8, -.4, 0)), R=((.42, -.06, 1.02), (1, .5, 0), (.35, -.1, -1), (-.8, -.4, 0)))
        r = make(dict(hands={q: (*v, nm[q]) for q, v in probe.items()}), dict(up=62, lo=-56, open=s.OP)); s.r, sp, bs = r, r["s"], r["body"]; s.sp, s.bs = sp, bs; s.root, s.up, s.he, s.at = r["root"], r["up"], r["head"], V(at); new = [o for o in bpy.data.objects if o not in have]; by = lambda n: sorted([o for o in new if o.name.split(".")[0] == n], key=lambda o: o.name)
        s.up0, s.he0, s.sc = V(s.up.location), V(s.he.location), s.root.scale[0]; Z = r["Z"]; sw, sz, sr = bs["sh"]; s.top, s.arms = Skin(by("top")[0]), Skin(by("arms")[0]); s.b0 = {q: s.bones(q, np.ravel([probe[q][0], *map(unit, probe[q][1:])])) for q in "LR"}; s.neutral = {q: np.ravel([probe[q][0], *map(unit, probe[q][1:])]) for q in "LR"}; r1, r2, r3 = bs["armr"]
        def W(P):
            D = [];
            for q in "LR": a, e, w, M = s.b0[q]; D += [seg(P, a, e, r1), seg(P, e, w, r2), seg(P, w + M[:, 1] * .03, w + M[:, 1] * bs["hand"] * .9, r3 * 1.3)]
            X = soft(D, .010); k = sm((np.abs(P[:, 0]) - sw * .72) / (sw * .55)) * sm((.10 - np.minimum(np.min(D[:3], 0), np.min(D[3:], 0))) / .05); side = P[:, 0] > 0; X[side, :3] = 0; X[~side, 3:] = 0; X /= X.sum(1, keepdims=True) + 1e-9; return np.concatenate([(1 - k)[:, None], X * k[:, None]], 1)
        s.top.W, s.arms.W = W(s.top.v), W(s.arms.v); s.arms.W[:, 1:] /= s.arms.W[:, 1:].sum(1, keepdims=True) + 1e-9; s.arms.W[:, 0] = 0; s.legs = None
        if by("legs") and by("shoes"):
            hw, hz = bs["hip"]; f = bs["feet"]; s.legs, s.shoes = Skin(by("legs")[0]), Skin(by("shoes")[0]); s.L0 = {q: (V(q * hw * .52, 0, hz - .06), V(lerp(q * hw * .5, q * f, .5), -.02, hz * .52), V(q * f, 0, .09)) for q in (-1, 1)}
            D = []; [D.extend([seg(s.legs.v, *s.L0[q][:2], bs["leg"][0]), seg(s.legs.v, *s.L0[q][1:], bs["leg"][1])]) for q in (-1, 1)]; X = soft(D, .012); side = s.legs.v[:, 0] > 0; X[side, :2] = 0; X[~side, 2:] = 0; X /= X.sum(1, keepdims=True) + 1e-9; k = sm((hz + .02 - s.legs.v[:, 2]) / .16)[:, None]; s.legs.W = np.concatenate([1 - k, X * k], 1); s.shoes.W = np.stack([s.shoes.v[:, 0] < 0, s.shoes.v[:, 0] >= 0], 1).astype(float)
        s.skirt = Skin(by("skirt")[0]) if s.legs and by("skirt") else None
        if s.skirt: v = s.skirt.v; k = sm((bs["hip"][1] - .04 - v[:, 2]) / .30); q = sm((v[:, 0] + .10) / .20); s.skirt.W = np.stack([1 - k, k * (1 - q), k * q], 1)   # an apron is carried by the thighs
        R = by("head")[0].parent; s.head = Skin(by("head")[0]); a, b, c = sp["w"] / 2, sp["d"] / 2, sp["h"] / 2; s.er = sp["eye"][2]; s.mz, s.mw = sp["mouth"][0] * c, sp["mouth"][1] / 2; s.y0 = float(s.head.v[(np.abs(s.head.v[:, 0]) < s.mw) & (np.abs(s.head.v[:, 2] - s.mz) < .02)][:, 1].min()); ey = R["ey"]; s.eo = {n: V(q * sp["eye"][0] * a, ey, sp["eye"][1] * c) for q, n in ((-1, "L"), (1, "R"))}; m = mat(tuple(V(col(sp["skin"])) * .82) if not sp["shadow"] else sp["shadow"], .5, sss=.1)
        s.lids = {n: (lid(s.er, m, R, 1.10), lid(s.er, m, R, 1.09)) for n in "LR"}; e = sorted([o for o in new if o.parent == R and o.type == "MESH" and abs(o.scale[0] - s.er) < 1e-5], key=lambda o: o.location.x); s.eyes = dict(L=e[0], R=e[1]); s.gl = [o for o in new if o.parent == R and o.name.startswith("lathe") and o.scale[0] < s.er * .2]; s.brows = {n: [Skin(o) for k in ("brow", "hairs") for o in by(k) if (np.mean([v.co.x for v in o.data.vertices]) < 0) == (n == "L")] for n in "LR"}
    def bones(s, q, k): sw, sz, sr = s.bs["sh"]; i = -1 if q == "L" else 1; a = V(i * sw, 0, sz - sr * .25); e, w = elbow(a, k[:3], *s.bs["arm"], k[3:6]); d = unit(k[6:9]); n = unit(V(k[9:12]) - d * (V(k[9:12]) @ d)); Z = s.r["Z"]; return Z(a), Z(e), Z(w), frame(x=np.cross(n, d) * i, y=d)
    def act(s, keys, T, wind=.12): s.P = {**s.P, **{}}; keys = [(t, dict(d)) for t, d in keys]; s.extra = {"hand" + q: s.neutral[q] for q in "LR"}; keys[0] = (keys[0][0], {**{"hands": {q: (v[:3], v[3:6], v[6:9], v[9:12]) for q, v in s.neutral.items()}}, **keys[0][1]}); h = keys[0][1]["hands"]; keys[0][1]["hands"] = {**{q: (v[:3], v[3:6], v[6:9], v[9:12]) for q, v in s.neutral.items()}, **h}; return super().act(keys, T, wind)
    def apply(s, t):
        A, S = s.alive, s.seed * 31 + 7; wk, ph = s.g("walk", t), s.g("phase", t); br = A * math.sin(2 * PI * (.30 * t + S * .17)); sq = s.g("squash", t) + .006 * br; bob = .028 * wk * abs(math.sin(2 * PI * ph)) - .028 * wk
        s.root.matrix_basis = Matrix.LocRotScale(Vector(s.at + s.g("loc", t)), Euler((0, 0, math.radians(s.g("turn", t)))), Vector((s.sc,) * 3)); l = [math.radians(a + A * drift(t, S + i, (.6, .8, .7)[i], .3)) for i, a in enumerate(s.g("lean", t))]; l[1] += .035 * wk * math.sin(2 * PI * ph); U = Matrix.LocRotScale(Vector(s.up0 + (0, 0, bob)), Euler(l), Vector((1 - sq * .5, 1 - sq * .5, 1 + sq))); s.up.matrix_basis = U
        h = [math.radians(a + A * drift(t, S + 5 + i, (1.2, 1.5, 1.8)[i], .33)) for i, a in enumerate(s.g("head", t))]; s.he.matrix_basis = Matrix.LocRotScale(Vector(s.he0), Euler(h), Vector((1 - sq * .3, 1 - sq * .3, 1 + sq * .6))); M = [np.eye(4)]
        for i, q in enumerate("LR"):
            k = s.g("hand" + q, t) + A * np.array([drift(t, S + 20 + 12 * i + j, .004 if j < 3 else .03, .35) for j in range(12)]); k[1] += .10 * wk * math.sin(2 * PI * (ph + i * .5)); a, b = s.b0[q], s.bones(q, k); M += [aff(align(a[1] - a[0], b[1] - b[0]), a[0], b[0]), aff(align(a[2] - a[1], b[2] - b[1]), a[1], b[1]), aff(b[3] @ a[3].T, a[2], b[2])]
        s.top.pose(M); s.arms.pose(M)
        if s.legs:
            up = np.array(U); M, F = [aff(np.eye(3), (0, 0, 0), V(0, 0, bob))], []
            for q in (-1, 1): a0, k0, f0 = s.L0[q]; y, z = gait(ph + (q > 0) * .5, wk, .42, .10); m1, m2, f1 = leg(a0, k0, f0, a0 + V(0, 0, bob), f0 + V(0, y, z), (0, -1, 0)); M += [m1, m2]; F.append(aff(rot((-z * 3.5, 0, 0)), f0, f1))
            s.legs.pose(M); s.shoes.pose(F)
            if s.skirt: s.skirt.pose([M[0], M[1], M[3]])
        op = max(s.g("mouth", t), 0) * s.OP; sm_, sk, wi = s.g("smile", t) + A * drift(t, S + 50, .03), s.g("skew", t), s.g("wide", t); mw, mz = s.mw, s.mz; ar = lambda u: np.maximum(1 - np.abs(u) ** 2.4, 0); s.head.set(mouth_warp(s.head.v, mw, lambda u: mz - s.OP * .12 * ar(u), lambda u: .0012 + s.OP / 2 * ar(u), lambda u: mz + sm_ * mw * (u * u - .35) + sk * mw * u - op * .12 * ar(u), lambda u: .0009 + op / 2 * ar(u), s.y0 + .045, s.y0 + .085, wi, .045)); bl = s.blinks(t)
        for i, (q, n) in enumerate(((-1, "L"), (1, "R"))):
            ul, ll = s.g("lid" + n, t); gx, gy = s.g("gaze" + n, t) + A * V(1.5 * round(drift(t, S + 60, 1, .7)), round(drift(t, S + 61, 1, .6))); ul, ll = lerp(ul + gy * .4, -26, bl), lerp(ll, -28, bl); a, b = lid_turn(ul, ll); place(s.lids[n][0], a, s.eo[n]); place(s.lids[n][1], b, s.eo[n]); s.eyes[n].rotation_euler = (math.radians(-gy), 0, math.radians(gx)); dz, an = s.g("brow", t)[i * 2:i * 2 + 2]; dz += bl * -.003 + A * drift(t, S + 70 + i, .0012, .5)
            for B in s.brows[n]: m = B.v.mean(0) if not hasattr(B, "m") else B.m; B.m = m; R = rot((0, math.radians(an) * q, 0)); B.set((B.v - m) @ R.T + m + V(0, 0, dz))
        for o in s.gl: o.hide_render = bool(bl > .4 or s.g("lidL", t)[0] < 14)
        for f in s.after: f(s, t)
