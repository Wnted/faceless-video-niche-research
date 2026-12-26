"""People for the 3D story series, all made from one set of numbers: head with real lids and mouth, hands with fingers, arms and legs that reach a
point, clothes. A face is a dict (up, lo: how far the lids are open in degrees; tilt; gaze; brow; mouth) and so is a pose, so both can be blended."""
import math
import numpy as np
from series_kit import *

FACE = dict(up=52, lo=-48, tilt=0, gaze=(0, 0), brow=(0, 0), wide=1.0, open=0.0, smile=.0, skew=0.0, teeth=False, tongue=False, round=0.0)
HEAD = dict(w=.30, h=.34, d=.30, skin="#C98F62", jaw=.86, jaw_z=-.42, jaw_h=.56, chin=.34, cheek=.30, nose=(.030, .050, -.12), nose_w=1.0, bump=0.0, eye=(.42, .10, .036), lip="#a5564a", lip_t=.008, mouth=(-.52, .085),
            ear=.075, neck=(.055, .10), brow=("#1c1410", .009, 1.0), liner=0, shadow=None, age=0.0, blush="#d9583b", stubble=None, gap=0.0, brow_z=1.45, flat=False, iris="#5a3418", pupil=.34, ring=.62)


def head(sp, face=None, parent=None, h=.0028):
    s = {**HEAD, **sp}; f = {**FACE, **(face or {})}; a, b, c = s["w"] / 2, s["d"] / 2, s["h"] / 2; R = empty(parent=parent); C = Clay(s["skin"]); sk = V(col(s["skin"])); dark = tuple(sk * .45)
    C.add(ell((0, 0, .16 * c), (a, b, .84 * c))).add(ell((0, -.08 * b, s["jaw_z"] * c), (s["jaw"] * a, .80 * b, s["jaw_h"] * c)), k=.25 * c)
    C.add(ell((0, -.62 * b, -.83 * c), (s["chin"] * a, .20 * b, .17 * c)), k=.26 * c)
    for q in (-1, 1): C.add(ell((q * .56 * a, -.60 * b, -.20 * c), (s["cheek"] * a, .24 * b, .24 * c)), k=.2 * c)
    ex, ez, er = s["eye"][0] * a, s["eye"][1] * c, s["eye"][2]; ey = float(C.front(ex, ez)) + er * .42; W = f["wide"]
    for q in (-1, 1):
        er_, M = s["ear"], frame(x=unit((q, -.55, 0)), z=(0, .12, 1)); o = V(q * a * .985, .10 * b, -.06 * c)
        C.add(ell(o, (er_ * .30, er_ * .52, er_), M), k=.014).add(ell(o - V(-q * er_ * .02, 0, er_ * .62), (er_ * .26, er_ * .34, er_ * .40), M), k=.01); C.cut(ell(o + M @ V(er_ * .34, 0, er_ * .10), (er_ * .24, er_ * .32, er_ * .66), M), tuple(sk * .62), .010)
        C.add(cap(o + M @ V(er_ * .10, -er_ * .10, -er_ * .30), o + M @ V(er_ * .14, er_ * .12, er_ * .34), er_ * .11, er_ * .07), k=.008)
    C.add(cap((0, .16 * b, -.6 * c), (0, .22 * b, -c - s["neck"][1]), s["neck"][0], s["neck"][0] * 1.08), k=.03)
    nr, nl, nz = s["nose"]; nz *= c; y1 = float(C.front(0, .16 * c)); y2 = float(C.front(0, nz)); nw = s["nose_w"]
    C.add(cap((0, y1 + nr * .5, .20 * c), (0, y2 - nl * .55, nz + nr * .2), nr * .42, nr * .75), k=.018)
    if s["bump"]: C.add(ell((0, (y1 + y2 - nl * .5) / 2 + nr * .1, .05 * c), (nr * .5, nr * s["bump"], nr * .8)), k=.012)
    C.add(ell((0, y2 - nl * .62, nz), (nr * nw, nr * .95, nr * .88)), tuple(lerp(sk, V(col(s["blush"])), .16)), k=.014)
    for q in (-1, 1): C.add(ell((q * nr * nw * .9, y2 - nl * .30, nz - nr * .12), (nr * .55 * nw, nr * .75, nr * .58)), k=.008); C.cut(ell((q * nr * nw * .55, y2 - nl * .60, nz - nr * .82), (nr * .30 * nw, nr * .42, nr * .30)), dark, .004)
    base = Clay(); base.ops = list(C.ops)
    # lids: a ball over the eye, with a wedge cut out between the two lid lines
    side = lambda k, q: k[0 if q < 0 else 1] if hasattr(k, "__len__") else k
    for q in (-1, 1):
        o = V(q * ex, ey, ez); up, lo, ti = math.radians(side(f["up"], q)), math.radians(side(f["lo"], q)), math.radians(side(f["tilt"], q)) * q; M = rot((0, ti, 0))
        def rel(P, o=o, M=M): return (P - o) @ M
        su = lambda P, up=up, rel=rel: (lambda p: p[:, 2] * math.cos(up) + p[:, 1] * math.sin(up))(rel(P)); sl = lambda P, lo=lo, rel=rel: (lambda p: -p[:, 2] * math.cos(lo) - p[:, 1] * math.sin(lo))(rel(P))
        lid = tuple(sk * .80) if not s["shadow"] else col(s["shadow"])
        C.add(ell(o, er * 1.17), None, k=er * .55); C.tint(both(ell(o, er * 1.24), free(lambda P, su=su: -su(P), [-9] * 3, [9] * 3)), lid, er * .5, .75)
        C.cut(free(lambda P, su=su, sl=sl, o=o: np.max([su(P), sl(P), np.linalg.norm(P - o, axis=1) - er * 1.6, np.hypot(P[:, 0] - o[0], P[:, 2] - o[2]) - er * 1.05, P[:, 1] - o[1] + er * .15], 0), o - er * 1.6, o + er * 1.6), dark, er * .10)
        if up <= lo:   # closed: one dark line of lashes
            an = np.linspace(-1.25, 1.25, 11); m_ = (up + lo) / 2 - .12; L_ = np.stack([np.sin(an), -np.cos(an) * math.cos(m_), np.cos(an) * math.sin(m_)], 1) @ M.T * er * 1.175 + o; C.cut(path(L_, er * .055), "#1a0f0c", .003)
        if s["liner"]:
            t = s["liner"]; C.tint(free(lambda P, su=su, o=o, t=t: np.max([np.abs(su(P)) - t, np.linalg.norm(P - o, axis=1) - er * 1.35], 0), o - er * 2, o + er * 2), "#0b0709", .003)
            e = o + M @ V(q * er * 1.10, -er * .30, er * .06); C.tint(path([e - V(q * er * .25, er * .3, 0), e + V(q * er * .62, er * .30, er * .42)], [t * 1.5, t * .3]), "#0b0709", .003)
        if s["age"]:
            for i, (dz, k) in enumerate(((.42, 1), (.10, 1.1))):
                p0 = o + V(q * er * 1.22, 0, er * (dz - .2)); p1 = p0 + V(q * er * .45, 0, er * (dz - .12) * .8); p0[1], p1[1] = base.front(p0[0], p0[2]), base.front(p1[0], p1[2]); C.cut(cap(p0, p1, .0022 * s["age"], .001), tuple(sk * .6), .004)
        E = ball(er, eye_mat(iris=s["iris"], pupil=s["pupil"], ring=s["ring"]), o, parent=R, n=64); g = f["gaze"]; E.rotation_euler = (math.radians(-g[1]), 0, math.radians(g[0]))
        for d, k in (((-.42, -.80, .44), .15), ((.42, -.80, -.36), .07)): ball(er * k, glowing("#ffffff", 2.2), o + unit(d) * er * .99, parent=R, n=16)
    # mouth
    mz, mw = s["mouth"][0] * c, s["mouth"][1] * W / 2; op, sm, sq = f["open"], f["smile"] * mw, f["skew"] * mw; rd = f["round"]
    mid = lambda u: mz + sm * (u * u - .35) + sq * u; arch = lambda u: np.maximum(1 - np.abs(u) ** lerp(2.4, 2.0, rd), 0)
    top = lambda u: mid(u) + .0012 + op * lerp(.38, .5, rd) * arch(u); bot = lambda u: mid(u) - .0012 - op * lerp(.62, .5, rd) * arch(u)
    U = np.linspace(-1, 1, 15); yt, yb = base.front(U * mw, top(U)), base.front(U * mw, bot(U)); lt = s["lip_t"] * (1 - .62 * np.abs(U) ** 2.2)
    C.add(path(np.stack([U * mw, yt + lt * .35, top(U) + lt * .55], 1), lt * .85, .003), s["lip"], k=.007, kc=.004); C.add(path(np.stack([U * mw * .94, yb + lt * .25, bot(U) - lt * .65], 1), lt * 1.08, .003), s["lip"], k=.007, kc=.004)
    y0 = float(yt.min()); deep = .055 if op > .004 else .012
    def cav(P): u = np.clip(P[:, 0] / mw, -1.2, 1.2); t, b_ = top(u), bot(u); return np.max([np.abs(P[:, 2] - (t + b_) / 2) - (t - b_) / 2, (np.abs(P[:, 0]) - mw * .985) * .6, P[:, 1] - y0 - deep], 0) * .75
    C.cut(free(cav, (-mw, y0 - .05, mz - op - .03), (mw, y0 + deep, mz + op + .03)), "#4a0f14" if op > .004 else tuple(V(col(s["lip"])) * .35), .003)
    for q in (-1, 1):   # small crease at the corners
        u = V(q * mw * 1.04, 0, float(mid(1.0 * q))); u[1] = float(base.front(u[0], u[2])); C.cut(ell(u, .005), tuple(sk * .7), .006)
        if s["age"] > .8: p = [V(q * nr * nw * 1.5, 0, nz), V(q * mw * 1.12, 0, mz + .022), V(q * mw * 1.18, 0, mz - .012)]; p = [V(k[0], base.front(k[0], k[2]), k[2]) for k in p]; C.cut(path(p, .003), tuple(sk * .72), .010)
        C.tint(ell((q * .60 * a, -.80 * b, -.26 * c), (.30 * a, .4 * b, .20 * c)), s["blush"], .05, s.get("blush_a", .20))
    if s.get("scar"): q = s["scar"]; zb = ez + er * s["brow_z"]; C.tint(both(free(lambda P: np.abs(P[:, 0] * q - ex - er * .15 - (P[:, 2] - zb) * .5) - .0030, [-9] * 3, [9] * 3), ell((q * (ex + er * .15), ey, zb), (.05, .2, .030))), tuple(np.minimum(sk * 1.9 + .06, 1)), .002)
    if s["stubble"]: C.tint(both(ell((0, .05 * b, .42 * c), V(a * 1.06, b * 1.06, .80 * c) * s.get("stubble_r", 1)), free(lambda P: -(P[:, 2] * .75 + P[:, 1] + b * .34 - .42 * np.abs(P[:, 0])), [-9] * 3, [9] * 3)), s["stubble"], .02, .8)
    o = C.mesh(skin(), h, R, "head")
    if op > .004 and f["teeth"]:
        T = Clay("#fbf5ea"); n = 8; tw = mw * 1.7 / n; th = max(op * .52, .010) if f["teeth"] != "both" else op * .5
        for r in ((1, -1) if f["teeth"] == "both" else (1,)):
            for i in range(n):
                u = (i - (n - 1) / 2) * tw / mw; x = u * mw + (np.sign(u) * s["gap"] / 2); zz = (top(np.clip(u, -.9, .9)) + th * .15 - th / 2) if f["teeth"] != "both" else mid(np.clip(u, -.9, .9)) - op * .12 * arch(u) + r * th * .62   # clenched: the rows meet in one line
                T.add(rbox((x, float(base.front(x, mz)) + .011 + .012 * u * u, float(zz)), (tw * .515, .0045, th * .62), .0030), k=.0004)
        T.mesh(mat(None, .2, coat=.6, sss=.1), min(h, .0014), R, "teeth")
    if op > .012 and f["tongue"]: ball((mw * .55, .025, op * .26), mat("#c8434a", .35, sss=.2), (0, y0 + .034, mz - op * .50), parent=R)
    # brows
    def scar(q): return cap(V(ex * q + q * er * .02, -.4, ez + er * s["brow_z"] - .03), V(ex * q + q * er * .40, -.4, ez + er * s["brow_z"] + .03), .004) if s.get("scar") != q else free(lambda P: np.hypot(np.abs(P[:, 0] * q - ex - er * .15 - (P[:, 2] - ez - er * s["brow_z"] - f0) * .5), 0) - .0042, [-1] * 3, [1] * 3)
    f0 = float(np.mean(f["brow"][0]))
    bc, bt, bl = s["brow"]
    for q in (-1, 1):
        dz, an = (side(f["brow"][0], q), side(f["brow"][1], q)); X = np.linspace(-.95, 1.05, 9) * er * bl; t = np.linspace(-1, 1, 9); Z = ez + er * s["brow_z"] + dz + X * math.tan(math.radians(-an)) + (0 if s["flat"] else -er * .22 * t * t); x = q * (ex + X); y = C.front(x, Z)
        rr = bt * (1 - .45 * np.maximum(t, 0) ** 1.5) * (1 - .25 * np.maximum(-t, 0) ** 3); Clay(bc).add(path(np.stack([x, y + bt * .30, Z], 1), rr * .92, .002)).cut(scar(q), k=.001).mesh(mat(None, .7), min(h, .002), R, "brow"); rnd = np.random.RandomState(5); H_ = []
        for i in range(90 if h < .0035 else 40):   # short hairs lying outwards
            k = rnd.uniform(-1, .92); g = rnd.uniform(-1.5, 1.5); r = np.interp(k, t, rr); o = V(np.interp(k, t, x * q) * q, np.interp(k, t, y) + bt * .30 - math.cos(g) * r * .90, np.interp(k, t, Z) + math.sin(g) * r * .90); d = unit((q * 1.0, .12, math.tan(math.radians(-an)) + .30 - .5 * (k + 1) / 2 - .25 * math.sin(g))); l = bt * rnd.uniform(1.3, 2.2)
            if s.get("scar") == q and abs(k - .15 - (o[2] - np.interp(k, t, Z)) / (er * bl) * .5) < .16: continue
            H_.append((np.array([o - d * l * .5, o + V(0, -r * .10, 0), o + d * l * .5]), np.array([.10, .15, .03]) * bt, tuple(V(col(bc)) * rnd.uniform(.7, 1.8))))
        tubes(H_, mat(None, .45), 5, R, "hairs")
    R["ey"] = ey; return R, base, s


# ---------------------------------------------------------------- hands and limbs
CURL = dict(fist=(78, 86, 88, 88, 60), open=(6, 4, 5, 9, 5), relax=(24, 32, 38, 44, 20), point=(4, 82, 88, 88, 60), hold=(48, 50, 52, 54, 34), flat=(2, 2, 2, 2, 0), pinch=(58, 40, 30, 24, 48), thumb=(80, 88, 88, 88, -35), grip=(62, 64, 66, 68, 52), offer=(14, 20, 26, 32, 8), count=(4, 6, 88, 88, 60))
def digits(w, d, n, side, L, cu, spread=1.0):   # the four fingers and the thumb as (points, radii, back of the last joint) for the curls cu
    s = np.cross(n, d) * side; out = []
    for i in range(4):
        r = L * (.082, .086, .082, .070)[i]; l = L * (.46, .50, .46, .36)[i]; o = w + d * L * (.50, .53, .51, .46)[i] + s * L * (.185, .062, -.062, -.18)[i]; D = unit(d + s * (.16, .05, -.06, -.18)[i] * spread); P = [o - D * L * .06]; q = 0
        for j, z in enumerate((.42, .32, .26)): q += math.radians(cu[i]) * (.75, 1.0, .75)[j]; P.append(P[-1] + (D * math.cos(q) + n * math.sin(q)) * l * z)
        out.append((P, [r * 1.05, r, r * .96, r * .84], unit(D * math.sin(q) - n * math.cos(q))))
    q = math.radians(cu[4]); D = unit(s * .85 + d * .75); a = w + d * L * .14 + s * L * .16; b = a + unit(s * .75 + d * .6 + n * .15) * L * .20; e = b + unit(D * math.cos(q) + (n * .7 - s * .7) * math.sin(q)) * L * .18; g = e + unit(D * math.cos(q * 1.6) + (n * .6 - s * .8) * math.sin(q * 1.6)) * L * .13
    out.append(([a, b, e, g], [L * .10, L * .098, L * .088, L * .075], None)); return out
def hand(C, w, d, n, pose="relax", side=1, L=.17, c=None, spread=1.0, k=.006, nail=None):
    """Adds a hand to a clay. w wrist, d the way the fingers point, n the way the palm looks, side +1 = thumb on n x d's side."""
    d = unit(d); n = unit(V(n) - d * (V(n) @ d)); s = np.cross(n, d) * side; cu = CURL[pose] if isinstance(pose, str) else pose; w = V(w); F = frame(x=s, y=d)
    C.add(ell(w + d * L * .27, (L * .235, L * .30, L * .125), F), c, k=.016); C.add(ell(w + d * L * .42, (L * .25, L * .13, L * .105), F), c, k=.010)
    for P, rr, g in (F5 := digits(w, d, n, side, L, cu, spread))[:4]:
        r = rr[2] / .96; C.add(path(P, rr, r * .3), c, k=k)
        if nail: f = unit(P[-1] - P[-2]); C.add(ell(P[-1] + g * r * .55 + f * r * .3, (r * .62, r * .9, r * .42), frame(y=f, z=g)), nail, k=.001)
    C.add(path(F5[4][0], F5[4][1], L * .03), c, k=.010); return C


def elbow(a, t, l1, l2, hint):   # where the elbow goes so that the hand reaches t
    a, t = V(a), V(t); D = t - a; d = min(np.linalg.norm(D), (l1 + l2) * .999); u = unit(D); x = (l1 * l1 - l2 * l2 + d * d) / (2 * d); k = V(hint) - u * (V(hint) @ u); return a + u * x + unit(k) * math.sqrt(max(l1 * l1 - x * x, 0)), a + u * d


def folds(C, amp=.005, size=.10, seed=0): return C.bump(lambda P: amp * (1.6 * np.exp(-(wob(P * (1, 1, .55), size, seed) / .30) ** 2) - .5 + .4 * wob(P, size * 1.7, seed + 9)) )


BODY = dict(hc=1.50, sh=(.17, 1.26, .060), chest=(.17, .115), belly=(.16, .12), hip=(.15, .84), arm=(.27, .25), armr=(.052, .042, .034), leg=(.082, .060, .045), top="#ffffff", bottom="#2b3350", shoe="#222222", sole="#eeeeee", sleeve=1.0, hand=.17, feet=.09, foot=.25, collar=None, cloth=.62)
def human(sp, pose=None, face=None, at=(0, 0, 0), turn=0.0, h=.004, torso=None, legs=None, extra=None, size=1.0, hh=None):
    """sp = head and body numbers. pose: hands {L/R: (target, hint, d, n, name)}, head (pitch, yaw, roll) in degrees, lean. L is the left side of the picture."""
    s = {**BODY, **sp}; p = pose or {}; root = empty(at, (0, 0, math.radians(turn)), size=size); up = empty((0, 0, s["hip"][1]), [math.radians(k) for k in p.get("lean", (0, 0, 0))], root); lo = V(0, 0, s["hip"][1]); Z = lambda q: V(q) - lo
    sw, sz, sr = s["sh"]; hw, hz = s["hip"]; T = Clay(s["top"]); cw, cd = s["chest"]; bw, bd = s["belly"]
    if torso: torso(T, s, Z)
    else:
        T.add(ell(Z((0, 0, lerp(hz, sz, .66))), (cw, cd, (sz - hz) * .46))).add(ell(Z((0, -.01, lerp(hz, sz, .28))), (bw, bd, (sz - hz) * .42)), k=.09).add(cap(Z((-sw, 0, sz - sr * .2)), Z((sw, 0, sz - sr * .2)), sr), k=.07)
        T.cut(half(Z((0, 0, hz - .02)), (0, 0, -1)), k=.012)
    A = Clay(s["skin"]); wr, el = {}, {}
    for q, nm in ((-1, "L"), (1, "R")):
        t, hint, d, n, name = {**dict(L=((-sw - .06, -.04, sz - s["arm"][0] - s["arm"][1] + .03), (-1, .6, 0), (0, -.1, -1), (.8, -.4, 0), "relax"), R=((sw + .06, -.04, sz - s["arm"][0] - s["arm"][1] + .03), (1, .6, 0), (0, -.1, -1), (-.8, -.4, 0), "relax")), **p.get("hands", {})}[nm]
        a = V(q * sw, 0, sz - sr * .25); e, w = elbow(a, t, *s["arm"], hint); r1, r2, r3 = s["armr"]; sl = s["sleeve"]; wr[nm], el[nm] = Z(w), Z(e); s1, s2 = s.get("sleeve_r", (r1 * 1.15, lerp(r1, r2, sl) * 1.28))
        if sl >= 1: T.add(cap(Z(a), Z(e), r1 * 1.12, r2 * 1.12), k=.03).add(cap(Z(e), Z(lerp(e, w, .93)), r2 * 1.12, r3 * 1.30), k=.012); T.add(ring(Z(lerp(e, w, .93)), r3 * 1.22, .007, frame(x=np.cross(w - e, (0, 1, .1)), z=w - e)), s.get("cuff", s["top"]), k=.004)
        else: x = lerp(a, e, min(sl * 2, 1)); x = x if sl <= .5 else lerp(e, w, sl * 2 - 1); T.add(cap(Z(a), Z(x), s1, s2), k=.03); T.add(ring(Z(x), s2 * .95, .010, frame(x=np.cross(x - a, (0, 1, .1)), z=x - a)), s.get("cuff", s["top"]), k=.004)
        A.add(cap(Z(a), Z(e), r1, r2), k=.01).add(cap(Z(e), Z(w), r2 * 1.02, r3), k=.02); hand(A, Z(w), d, n, name, -q if p.get("flip", {}).get(nm) else q, s["hand"], s.get("glove"), nail=s.get("nail"))
        if s.get("glove"): A.tint(cap(Z(lerp(e, w, .70)), Z(w) + unit(d) * .3, .085, .2), s["glove"], .002); A.add(ring(Z(lerp(e, w, .71)), r3 * 1.12, .006, frame(x=np.cross(w - e, (0, 1, .1)), z=w - e)), s["glove"], k=.004)
    if s["cloth"]: folds(T, .0045, .085, s.get("seed", 1))
    T.mesh(mat(None, s["cloth"] or .5, feel="cloth"), h, up, "top"); A.mesh(skin(), min(h, .0032), up, "arms")
    if legs: legs(s, root, h)
    else:
        G = Clay(s["bottom"]); r1, r2, r3 = s["leg"]; ft = p.get("feet", ((-s["feet"], 0), (s["feet"], 0))); G.add(ell((0, .01, hz - .01), (hw, s["belly"][1] * .95, .10))); S_ = Clay(s["shoe"])
        for (x, y), q in zip(ft, (-1, 1)): kn = V(lerp(q * hw * .5, x, .5), y * .5 - .02, hz * .52); G.add(cap((q * hw * .52, 0, hz - .06), kn, r1, r2), k=.03).add(cap(kn, (x, y, .09), r2, r3 * 1.15), k=.02); shoe(S_, (x, y, 0), q * .16, s["foot"], s["sole"], s["shoe"])
        folds(G, .004, .08, 3).mesh(mat(None, .7, feel="cloth"), h, root, "legs"); S_.mesh(mat(None, .4, coat=.25), h, root, "shoes")
    H = empty(Z((0, 0, s["hc"])), [math.radians(k) for k in (p.get("head", (0, 0, 0)))], up); hd, base, hs = head(s, face, H, hh or min(h, .0028))
    r = dict(root=root, up=up, head=H, base=base, s=hs, Z=Z, wrist=wr, elbow=el, torso=T, arms=A, body=s)
    if extra: extra(r)
    return r


def shoe(C, o, turn, L, sole, color, laces=None, tall=.05):
    o = V(o); R = rot((0, 0, turn)); g = lambda x, y, z: o + R @ V(x, y, z)
    C.add(ell(g(0, -L * .34, .045), (L * .20, L * .27, .046 + tall * .2), R), color, k=.01).add(ell(g(0, L * .06, .055), (L * .165, L * .26, .052 + tall * .3), R), color, k=.03).add(cap(g(0, L * .12, .05), g(0, L * .12, .06 + tall), L * .15), color, k=.02)
    under = lambda z: both(half(g(0, 0, z), (0, 0, -1)), ell(g(0, 0, 0), (L * .32, L * .75, .2), R)); C.cut(under(.022), k=.001); C.add(ell(g(0, -L * .30, .016), (L * .225, L * .32, .020), R), sole, k=.004, kc=.001).add(ell(g(0, L * .10, .016), (L * .19, L * .27, .020), R), sole, k=.012, kc=.001); C.cut(under(0), k=.001)
    if laces:
        for i in range(4): y, z = -L * (.10 + .065 * i), .098 + tall * .55 - .012 * i; C.add(cap(g(-L * .11, y, z - .004), g(L * .11, y - .008, z - .004), .0065), laces, k=.002, kc=.001)
    return C


def collar(parent, z, r, c, y=0.0, h=.05, m=None, open_=.35, flat=1.0):   # shirt collar with two points
    C = Clay(c); C.add(ring((0, y, z), r, .009, (-.12, 0, 0), (1, flat)))
    for q in (-1, 1): C.add(rbox((q * r * (.42 + open_ * .3), y - r * flat * .93 - .012, z - h * .42), (r * .40, .006, h * .52), .005, (-.35, q * .50, q * -.35)), k=.008)
    return C.mesh(m or mat(None, .6, feel="cloth"), .0025, parent, "collar")


def tie(parent, base, z0, z1, c, w=.032, knot=.020, stripe=None):   # hangs on the front of the shape in `base`
    C = Clay(c); zs = np.linspace(z0, z1, 7); y = base.front(zs * 0, zs) - .010; ww = np.interp(np.linspace(0, 1, 7), (0, .8, 1), (.42, 1, .15)) * w
    for i in range(6): a, b = (zs[i], y[i]), (zs[i + 1], y[i + 1]); C.add(rbox((0, (a[1] + b[1]) / 2, (a[0] + b[0]) / 2), ((ww[i] + ww[i + 1]) / 2, .007, abs(a[0] - b[0]) * .56), .005, (0, 0, 0), (ww[i + 1] - ww[i]) / (ww[i] + ww[i + 1])), k=.012)
    C.add(rbox((0, y[0] - .008, z0 + .004), (knot, .014, knot * .9), .009, (0, 0, 0), -.25), k=.003)
    if stripe: C.tint(free(lambda P: np.abs(((P[:, 2] + P[:, 0] * .8) / .045) % 1 - .5) * .045 - .006, [-9] * 3, [9] * 3), stripe, .002)
    return C.mesh(mat(None, .42, feel="cloth"), .0025, parent, "tie")


def shell_hair(C, base, s, d, face_cut, c):   # hair as a thick layer over the skull, with the face cut out
    p = free(lambda P: base.field(P) - np.clip(.0040 - face_cut.f(P) * .45, .0030, d), (-.4, -.4, -.4), (.4, .4, .4)); C.add(both(p, face_cut), c); return C
