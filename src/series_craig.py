"""Craig, the lobster with a lanyard: figure, his tank and his pictures. python src/series_craig.py --out DIR"""
from series_people import *

SHELL, SPOT, RUST, CREAM, SHIRT, PINK, BAND = "#2F5266", "#131C22", "#A8542A", "#D3C39C", "#E6E4DC", "#E0218A", "#FFC61A"
STALKS = dict(up=((-.16, -.10, 1), (.16, -.10, 1)), lean=((-.10, -.80, .75), (.10, -.80, .75)), cross=((.80, -.45, .62), (-.80, .05, .80)), back=((-.35, .95, .35), (.35, .95, .35)), droop=((-.95, -.35, -.05), (.95, -.35, -.05)))
FEEL = dict(rest=((.120, -.064, .060), (.150, -.050, .150), (.205, -.030, .205), (.270, .000, .205), (.315, .030, .165)), up=((.114, -.064, .066), (.128, -.052, .150), (.150, -.034, .225), (.196, -.010, .280), (.250, .020, .300)),
            droop=((.118, -.076, .010), (.165, -.080, .030), (.205, -.080, -.020), (.222, -.078, -.100), (.214, -.070, -.175)), fwd=((.112, -.084, .050), (.118, -.150, .110), (.130, -.230, .130), (.150, -.300, .110), (.175, -.350, .060)),
            stiff=((.104, -.064, .074), (.112, -.056, .150), (.118, -.050, .220), (.124, -.044, .262), (.114, -.040, .300)), back=((.118, -.040, .046), (.165, .020, .095), (.215, .100, .110), (.255, .180, .085), (.280, .240, .040)))
anything = ([-9] * 3, [9] * 3)
MW, PUPIL, LIP = .035, (.36, .46), "#A5825F"   # half the width of his mouth; half width and height of the standing pupil at rest (the eye reads them from its object colour, so they can grow and shrink); his lips

HANDL = .054   # length of his hand


def dots(P, size, seed, lo=.10, hi=.42):   # distance to the nearest of many scattered spots, every one its own size
    q = P / size + .22 * np.stack([wob(P, size * .55, seed + i) for i in range(3)], 1); c = np.floor(q); best = np.full(len(P), 9.0)
    for d in np.ndindex(3, 3, 3):
        k = c + np.array(d) - 1; h = np.modf(np.abs(np.sin(k @ np.array([[127.1, 269.5, 113.5, 71.7], [311.7, 183.3, 271.9, 219.3], [74.7, 246.1, 124.6, 157.9]]) + seed) * 43758.5453))[0]; best = np.minimum(best, np.linalg.norm(q - k - .15 - .7 * h[:, :3], axis=1) - lerp(lo, hi, h[:, 3] ** 2))
    return best * size
def speckle(C, m, amt=.0, size=.0105): return C.tint(free(lambda P: dots(P, size, 4) - amt, *anything), SPOT, .0022, .82).tint(free(lambda P: dots(P, size * .8, 11, .02, .30), *anything), "#9A6A3A", .0022, .80)
def shade(C, z0, z1, c, a): return C.tint(free(lambda P: P[:, 2] - (z0 + z1) / 2, *anything), c, abs(z1 - z0), a)   # colour that fades in downwards


def necktie(parent, base, c="#8E2F1C", stripe="#E9C9A4"):   # a flat woven tie: slim under the knot, broad and pointed below, a dent where it is tied
    zs = np.linspace(.040, .172, 23); y0 = np.minimum.accumulate((base.front(0 * zs, zs) - np.interp(zs, (.084, .112), (.0215, .0125)))[::-1])[::-1]; T = Clay(c); wide = lambda z: np.interp(z, (.040, .058, .150, .172), (0, .0195, .0078, .0070))
    T.add(free(lambda P: (lambda q: np.sqrt((np.maximum(q, 0) ** 2).sum(1)) + np.minimum(q.max(1), 0) - .0011)(np.stack([(np.maximum(np.abs(P[:, 0]) - wide(P[:, 2]), P[:, 2] - .165) + .0011) * .80, np.abs(P[:, 1] - np.interp(P[:, 2], zs, y0) - 9 * P[:, 0] ** 2 - .0022 * np.exp(-(P[:, 0] / .0028) ** 2) * np.clip((P[:, 2] - .120) / .03, 0, 1)) - .0009], 1)), (-.024, float(y0.min()) - .006, .038), (.024, float(y0.max()) + .012, .172)))
    band = lambda P: np.abs(((P[:, 2] + P[:, 0] * .9) / .026) % 1 - .5) * .026 - .0032; T.tint(free(lambda P: np.where(P[:, 2] < .1575, band(P), 1.0), *anything), stripe, .0009)
    y = float(np.interp(.166, zs, y0)); T.add(rbox((0, y - .0025, .1655), (.0108, .0058, .0088), .0034, (.10, 0, 0), -.30), k=.0008); T.mesh(mat(None, .55, feel="cloth", scale=4, amount=.5), .0009, parent, "tie")


def craig(at=(0, 0, 0), turn=0, stalks="up", gaze=(0, 0), lids=(34, -62), roll=(0, 0), mouth=(.0, .0), hands=None, claws=None, tie_=False, h=.0013, blush=0.0, feel="rest", lean=(0, 0, 0), size=1.0, head_e=(0, 0, 0), wide=1.0, badge="name", skew=0.0, naked=False, rig=False):
    """mouth = (open, curve), closed and straight as he stands. lids = (upper, lower) edge of the shell cups in degrees, one pair or one for each eye; roll tips them.
    hands = {L/R: (wrist, palm, name[, the way the fingers point])}. claws = {L/R: (wrist, direction)}. stalks and feel = a name, or numbers for each side. badge = name, back or none.
    naked = no clothes (his colleagues in the tank). rig = parts for series_rig.py: named eyes, shell cups wide open, no knobs that depend on the pose."""
    root = empty(at, (0, 0, math.radians(turn)), size=size); up = empty((0, 0, .10), [math.radians(k) for k in lean], root); Z = lambda *q: V(*q) - V(0, 0, .10); sh = mat(None, .34, coat=.55, feel="shell", sss=.05, radius=.004)
    # body under the shirt, two legs, tail that curls out to the right
    B = Clay(SHELL); B.add(ell(Z(0, .005, .13), (.066, .058, .050)))
    for i in range(3): B.add(ring(Z(0, .005, .125 - .017 * i), .060 - .008 * i, .008, (0, 0, 0), (1, .88)), CREAM if i % 2 else SHELL, k=.004)
    for q in (-1, 1):   # the folded middle legs, lying flat on the belly
        for i in range(2): z = .122 - .022 * i; B.add(path([Z(q * .058, -.020, z), Z(q * .036, -.050 + .004 * i, z - .004), Z(q * .012, -.054 + .006 * i, z + .006)], [.0065, .0055, .0035]), k=.002)
    T = [V(.01, .05, .118), V(.050, .088, .088), V(.098, .098, .064), V(.140, .088, .054), V(.172, .070, .056)]; TB = bez(T, 6)
    for i, (p, r) in enumerate(zip(TB, np.linspace(.043, .024, 6))): dr = unit(TB[min(i + 1, 5)] - TB[max(i - 1, 0)]); B.add(ell(Z(p), (r * .80, r, r), frame(x=dr, z=(0, 0, 1))), k=.003); B.add(ring(Z(p), r * .97, .0032, frame(x=(0, 1, 0), z=dr)), "#22455C", k=.002)
    shade(B, .02, -.09, CREAM, .12)
    for i, a in enumerate((-62, -30, 0, 30, 62)):
        d = V(math.cos(math.radians(a)), -.25, math.sin(math.radians(a))); c = V(.186, .062, .060) + d * .034; B.add(ell(Z(c), (.036, .0055 + .001 * (i == 2), .0175), frame(x=d, y=(.25, 1, 0))), k=.0015); B.tint(ell(Z(c + d * .040), (.018, .02, .03)), RUST, .010, .8); B.add(cap(Z(c - d * .02), Z(c + d * .024), .0030, .002), "#22455C", k=.004)
    speckle(B, 0).mesh(sh, h, up, "body"); G = Clay(SHELL)
    for q in (-1, 1): a, k, f = V(q * .034, .005, .105), V(q * .050, -.012, .060), V(q * .044, -.006, .010); G.add(cap(a, k, .013, .011)).add(ell(k, .0125), RUST, k=.004).add(cap(k, f, .0105, .008), k=.004).add(ell((q * .046, -.020, .008), (.014, .024, .008)), k=.005)
    speckle(G, 0).mesh(sh, h, root, "legs")
    # shirt
    cloth = mat(None, .66, feel="cloth", scale=3.2, amount=.8); S = Clay(SHIRT); S.add(rbox(Z(0, .004, .205), (.075, .064, .088), .058, (0, 0, 0), .12)); S.cut(half(Z(0, 0, .128), (0, 0, -1)), k=.002)
    for q in (-1, 1): S.add(cap(Z(q * .050, .004, .262), Z(q * .104, -.012, .236), .030, .034), k=.018); S.cut(both(half(Z(q * .110, -.014, .232), (q * .9, -.1, -.35)), half(Z(q * .06, 0, .2), (q, 0, 0))), k=.0015); S.cut(cap(Z(q * .088, -.007, .243), Z(q * .150, -.026, .216), .0275), "#77746c", k=.002)
    base = Clay(SHIRT); base.ops = list(S.ops); S.add(path([V(0, base.front(0, z), z) for z in np.linspace(.026, .165, 9)], .0035), k=.003)
    y = base.front(.040, .108); S.add(rbox((.040, y, .108), (.019, .0025, .020), .002, (0, 0, .42)), k=.0015).add(rbox((.040, y - .0008, .125), (.0195, .003, .003), .002, (0, 0, .42)), k=.0008)
    S.tint(ell((.034, y, .090), (.008, .02, .010)), "#27408F", .006, .85)   # the pen has leaked and nobody has told him
    
    if naked:   # the same barrel as bare shell: overlapping plates, cream belly
        N_ = Clay(SHELL); N_.ops = [(m, p, col(SHELL) if m == "u" else c, k, x) for m, p, c, k, x in base.ops if not (m == "s" and c)]
        for i in range(4): z = Z(0, 0, .285 - .034 * i)[2]; N_.bump(lambda P, z=z: -.0030 * np.exp(-((P[:, 2] - z + 2.0 * P[:, 0] ** 2) / .0032) ** 2)); N_.tint(free(lambda P, z=z: np.abs(P[:, 2] - z + 2.0 * P[:, 0] ** 2) - .0014, *anything), SPOT, .005, .7)
        N_.tint(free(lambda P: np.maximum(np.abs(P[:, 0]) - .040, P[:, 1] + .01), *anything), CREAM, .030, .85); speckle(N_, 0).mesh(sh, h, up, "shirt")
    else: folds(S, .0016, .030, 2).mesh(cloth, h, up, "shirt")
    for z in (.045, .078, .140)[:0 if naked else 3]: cyl(.0042, .0018, mat("#c9c5b8", .3, coat=.5), (0, base.front(0, z) - .0028, z), (PI / 2, 0, 0), up)
    if not naked: cyl(.0032, .040, mat("#1d3fae", .25, coat=.6), (.033, y - .0065, .104), (.10, .02, 0), up); box((.0022, .002, .020), mat("#e8e8ee", .2, metal=1), (.033, y - .0108, .134), parent=up, bev=.0008)
    K = Clay("#D6D4CB"); K.add(ring(Z(0, .002, .290), .052, .0085, (0, 0, 0), (1, .9)))   # collar: a band round the neck and two flaps that lie on the shirt
    for q in (-1, 1):
        fl = grow(poly([(q * .004, .180), (q * .030, .196), (q * .062, .176), (q * .047, .124)][::q]), .0015); K.add(free(lambda P, fl=fl: np.maximum(np.abs(base.field(P) - .0060) - .0024 - .0022 * np.clip((.160 - P[:, 2]) / .03, 0, 1), fl.f(P)), (fl.lo[0], -.10, fl.lo[2]), (fl.hi[0], .0, fl.hi[2])), k=.004); K.tint(free(lambda P, fl=fl: np.maximum(np.abs(fl.f(P) + .0045) - .0006, base.field(P) - .02), fl.lo, fl.hi), "#9b9a94", .0010, .8)
    K.add(ell(Z(0, -.002, .287), (.056, .056, .022)), k=.004).add(ell(Z(0, -.004, .268), (.040, .060, .024)), k=.004)   # closed all the way round the neck, so nothing shows when he puts his head back
    if not naked: K.mesh(cloth, min(h, .0011), up, "collar")
    if tie_: necktie(up, base)
    # lanyard and badge
    if badge != "none":
        zz = np.linspace(.168, .078, 9); L = Clay(PINK)
        for q in (-1, 1): X = q * (.038 * (1 - np.linspace(0, 1, 9) ** 1.1) + .004); Y = base.front(X, zz) - np.interp(zz, (.118, .134), (.0060, .0125)); pts = np.stack([X, Y, zz], 1); L.add(path(np.vstack([[q * .050, .002, .206], [q * .046, base.front(q * .046, .186) - .012, .188], pts]), .0046), k=0)
        yb = float(base.front(0, .070)) - .007; L.mesh(mat(None, .5, feel="cloth", scale=4), .0011, up, "lanyard"); bd = empty((0, yb - .004, .076), (-.08, .10, 0), up); box((.012, .004, .014), mat("#cfd4da", .2, metal=1), (0, 0, -.001), parent=bd, bev=.001)
        box((.080, .004, .100), mat("#ffffff" if badge == "name" else "#c9ccd0", .35, coat=.5), (0, 0, -.056), parent=bd, bev=.004)
        if badge == "name":
            box((.080, .0045, .020), mat(PINK, .35, coat=.5), (0, -.0004, -.0162), parent=bd, bev=.002); ink = mat("#14131f", .6); text("CRAI", .0270, ink, (-.0085, -.0032, -.058), (PI / 2, .05, 0), bd, "PermanentMarker.ttf"); text("G", .0240, ink, (.0238, -.0032, -.0565), (PI / 2, -.22, 0), bd, "PermanentMarker.ttf")
    # head: a real lobster's front end, with a beak between the eyes and a groove across the back of it
    HS = 1.22; he = empty(Z(0, -.004, .362), [math.radians(k) for k in head_e], up, HS); H = Clay(SHELL); H.add(ell((0, .004, .008), (.082, .074, .058))).add(ell((0, -.016, -.024), (.070, .058, .034)), k=.02).add(cap((0, .006, -.03), (0, .006, -.064), .034), CREAM, k=.01)
    H.add(path([(0, .060, .048), (0, .010, .062), (0, -.040, .060)], [.004, .010, .012], .01), k=.012).add(path([(0, -.034, .058), (0, -.080, .066), (0, -.112, .084)], [.0135, .0080, .0022], .004), k=.010)
    for q in (-1, 1): H.add(cap((q * .010, -.070, .066), (q * .017, -.082, .078), .0036, .0010), k=.003).add(cap((q * .028, -.050, .050), (q * .034, -.068, .062), .0046, .0010), k=.004).add(ell((q * .064, -.030, -.010), (.017, .020, .015)), k=.010)
    H.bump(lambda P: -.0030 * np.exp(-((P[:, 1] - .016 - 3.2 * P[:, 0] ** 2) / .0035) ** 2) * np.clip(P[:, 2] / .02 + .8, 0, 1)); H.tint(free(lambda P: np.where(P[:, 2] > -.012, np.abs(P[:, 1] - .016 - 3.2 * P[:, 0] ** 2) - .002, .1), *anything), SPOT, .005, .7)
    H.tint(half((0, 0, .062), (0, .3, 1)), "#1E3F54", .05, .7); shade(H, .010, -.040, CREAM, .92); H.tint(ell((0, -.112, .084), .020), RUST, .020, .8); speckle(H, 0)
    op, sm = mouth; mw, mz = MW * wide, -.017; mid = lambda u: mz + sm * mw * (u * u - .4) + skew * mw * u; hb = Clay(); hb.ops = list(H.ops); arch = lambda u: np.maximum(1 - np.abs(u) ** 5, 0); yy = float(hb.front(0, mz))
    U = np.linspace(-1, 1, 13); rig or H.add(path(np.stack([U * mw * 1.08, hb.front(U * mw * 1.08, mid(U) - op * .6) + .001, mid(U) - op * .55 * arch(U) - .003], 1), .0032), "#B9A880", k=.004)
    H.cut(free(lambda P: np.max([np.abs(P[:, 2] - mid(np.clip(P[:, 0] / mw, -1.1, 1.1)) + op * .1) - (.0015 + op / 2) * np.maximum(arch(np.clip(P[:, 0] / mw, -1.1, 1.1)), .02), np.abs(P[:, 0]) - mw, P[:, 1] - yy - .020], 0) * .8, (-mw, yy - .03, mz - .03), (mw, yy + .02, mz + .03)), "#1c0f10", .0025)
    H.mesh(sh, min(h, .0011), he, "head")
    D = STALKS[stalks] if isinstance(stalks, str) else stalks; em = eye_mat("#F4E7BE", box_=True, gloss=.02); F_ = Clay(SHELL); er = .0290; ld = lids if hasattr(lids[0], "__len__") else (lids, lids); joints = []
    for i, (q, d) in enumerate(zip((-1, 1), D)):
        a, d = V(q * .047, -.026, .044), unit(d); e = a + d * .056 + V(0, -.008, 0) * (d[2] > .5); o = e + d * .017; m = (a + e) / 2 + V(q * .004, .004, 0)
        F_.add(ell(a, (.016, .016, .011)), k=.006).add(path(bez([a, m, e], 6), np.linspace(.0120, .0108, 6), .004), k=.004); joints.append(ring(a + d * .012, .0112, .0030, frame(x=np.cross(d, (0, 1, .1)), z=d)))
        ul, ll, ro = math.radians(ld[i][0]), math.radians(ld[i][1]), math.radians(roll[i]) * q; M = rot((0, ro, 0)); F_.add(ell(o, er * 1.13), k=.008)   # shell cup round the eye: its upper edge does the work of a lid
        def slot(P, o=o, M=M, ul=ul, ll=ll): r = (P - o) @ M; return np.max([r[:, 2] * math.cos(ul) + r[:, 1] * math.sin(ul), -r[:, 2] * math.cos(ll) - r[:, 1] * math.sin(ll), np.linalg.norm(r, axis=1) - er * 1.6, r[:, 1] + er * .12], 0)
        F_.tint(free(lambda P, sl=slot: sl(P) - .0035, o - er * 2, o + er * 2), "#1E3F54", .003, .8); F_.cut(free(slot, o - er * 1.6, o + er * 1.6), SPOT, .0022)
        g = V(gaze[i]) if hasattr(gaze[0], "__len__") else V(gaze); E_ = ball(er, em, o, (math.radians(-g[1]), 0, math.radians(g[0])), he, 64); E_.name, E_.color = "eye", (*PUPIL, 0, 1); gl = ball(er * .13, glowing("#ffffff", 2.4), o + unit((-.50, -.80, .34 if ld[i][0] > 24 else .04)) * er * .97, parent=he, n=16); gl.name = "glint"
    speckle(F_, 0).mesh(sh, h * .9, he, "stalks"); JJ = Clay(RUST); [JJ.add(j) for j in joints]; JJ.mesh(sh, .0010, he, "stalk joints")
    # feelers: three thick joints, then a whip that bends over and hangs; two pairs of short ones by the beak
    fe = [FEEL[f] if isinstance(f, str) else f for f in ((feel, feel) if isinstance(feel, str) else feel)]; P_ = Clay(RUST)
    for q, w in zip((-1, 1), fe):
        w = np.array(w, float) * (q, 1, 1); a = V(q * .066, -.040, -.004); m = lerp(a, w[0], .52) + V(q * .010, -.008, -.004); P_.add(ell(a, .0125)).add(cap(a, m, .0100, .0088), SHELL, k=.003).add(ell(m, .0098), k=.002).add(cap(m, w[0], .0082, .0066), SHELL, k=.003).add(ell(w[0], .0078), k=.002)
        pts = bez(w, 46); tubes([(pts, np.linspace(.0056, .0019, 46) * (1 + .07 * np.cos(np.arange(46) * PI)), [RUST, "#6E3018", RUST, "#C06A34", "#D98A4A"])], mat(None, .4, coat=.4), 12, he)
        tubes([(bez([V(q * .020, -.066, .044), V(q * .030, -.092, .046 + .004 * j), V(q * (.042 + .006 * j), -.112, .038 + .014 * j), V(q * (.052 + .010 * j), -.120, .020 + .024 * j)], 14), np.linspace(.0024, .0010, 14), [RUST, "#C06A34"]) for j in (0, 1)], mat(None, .4, coat=.4), 8, he)
    speckle(P_, 0).mesh(sh, h * .9, he, "feeler joints")
    # claws, held up like a man showing two fish
    cw = {**dict(L=((-.156, -.040, .215), (-.22, -.05, 1)), R=((.152, -.040, .225), (.22, -.05, 1))), **(claws or {})}
    for q, n, w, hh in ((-1, "L", .130, .195), (1, "R", .056, .150)):
        o, d = cw[n]; o, d = Z(o), unit(d); M = frame(y=unit(V(0, 1, 0) - d * d[1]), z=d) if abs(d[1]) < .9 else frame(x=(1, 0, 0), z=d); s_ = Z(q * .100, -.012, .238); C = Clay(SHELL); e = (s_ + o) / 2 + V(q * .010, .004, -.034); fat = w > .1
        C.add(ell(s_ + V(q * -.004, 0, .001), .0245)).add(cap(s_, e, .0165, .0145), k=.012).add(ell(e, .0165), RUST, k=.004).add(cap(e, o, .014, .016), k=.004); n0 = len(C.ops); g = lambda x, y, z: o + M @ V(x, y, z)
        C.add(ell(g(0, 0, hh * .34), (w * .47, w * .27, hh * .34), M), k=.008).add(ell(g(q * w * .12, 0, hh * .66), (w * .33, w * .215, hh * .345), M @ rot((0, q * -.10, 0))), k=.012); C.add(ell(g(-q * w * .26, -.002, hh * .64), (w * .19, w * .17, hh * .30), M @ rot((0, q * .10, 0))), k=.010)   # hand, big finger, thumb
        whole = Clay(); whole.ops = C.ops[n0:]; zz = hh * .60; loc = lambda P, o=o, M=M: (P - o) @ M
        line = path([(-q * w * .02, 0, hh * .30), (-q * w * .13, 0, hh * .50), (-q * w * .12, 0, hh * .66), (-q * w * .04, 0, hh * .99)], .0010); flat_ = lambda P, l=line, loc=loc: l.f(loc(P) * (1, 0, 1)) 
        C.cut(free(lambda P, f=flat_, wf=whole.field: np.maximum(f(P) - .0002, -wf(P) - .0010), o - .25, o + .25), "#22455C", k=.003)   # below the band: only a shallow seam
        C.cut(free(lambda P, f=flat_, loc=loc, zz=zz, w=w, hh=hh: (lambda z: np.maximum(f(P) - .022 * w * np.clip((z - zz) / (hh * .4), 0, 1) - .0008, zz + .004 - z))(loc(P)[:, 2]), o - .25, o + .25), SPOT, k=.003)   # above it the two fingers part
        for i in range(3): z = hh * (.75 + .075 * i); C.add(ell(g(-q * w * (.085 - .02 * i + (.045 if i % 2 else 0)), -w * .10, z), w * (.032 if fat else .045)), CREAM, k=.002)
        for i in range(4 if fat else 0): C.add(cap(g(q * w * .40, 0, hh * (.40 + .12 * i)), g(q * w * (.50 - .03 * i), -.004, hh * (.43 + .12 * i)), .008, .003), k=.006)   # knobs along the outer edge
        C.tint(free(lambda P, loc=loc, hh=hh: loc(P)[:, 2] - hh * .16, *anything), CREAM, hh * .25, .50); C.tint(free(lambda P, loc=loc, hh=hh: hh * (.86 if blush else 1) - loc(P)[:, 2], *anything), "#D9583B" if blush else "#1E3F54", hh * (.30 if blush else .5), blush or .7); C.add(ell(o, .0195 if fat else .0190), RUST, k=.004); speckle(C, 0)
        C.mesh(sh, h * (1.1 if fat else 1), up, "claw"); bh = .0125 if fat else .009
        Clay(BAND).add(free(lambda P, wf=whole.field, loc=loc, zz=zz, bh=bh: np.sqrt(np.maximum(np.abs(wf(P) - .0030) - .0012, 0) ** 2 + np.maximum(np.abs(loc(P)[:, 2] - zz) - bh, 0) ** 2) - .0014, o + d * zz - .09, o + d * zz + .09)).mesh(mat(None, .42, sss=.15, radius=.004), .0012, up, "band")   # lies tight on the claw
    # the tiny arms that do all the fine work; each hand is its own shape, so the fingers never melt together
    hd = {**dict(L=((-.027, -.112, .190), (1, -.1, -.3), "flat", (.42, -.10, .9)), R=((.027, -.112, .190), (-1, -.1, -.3), "flat", (-.42, -.10, .9))), **(hands or {})}
    for q, n in ((-1, "L"), (1, "R")):
        t, pn, nm, *fd = hd[n]; A = Clay(CREAM); s_ = V(q * .052, base.front(q * .052, .115) + .004, .115); t = Z(t); e, w = elbow(s_, t, .052, .050, (q, -.3, -.8)); A.add(cap(s_, e, .0095, .0085), SHELL, k=.003).add(ell(e, .0098), RUST, k=.002).add(cap(e, w, .0082, .0065), k=.003)
        hand(A, w, unit(fd[0]) if fd else unit(w - e), pn, nm, q, HANDL, k=.0008, spread=1.5); A.mesh(mat(None, .38, coat=.4, sss=.15, radius=.004), .0009, up, "little arm")
    return dict(root=root, up=up, head=he, base=base, bd=None if badge == "none" else bd, front=hb.front)


# ---------------------------------------------------------------- places
def pebbles(n, x, y, z=0, cs=("#d8b27a", "#a56a43", "#5b7f86", "#e9d9b4", "#3f5d66"), seed=1, r=(.006, .014)):
    rnd = np.random.RandomState(seed); u = np.stack([(math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)) for b in np.linspace(-1.4, 1.4, 5) for a in np.linspace(0, 2 * PI, 8, endpoint=False)]); u = np.vstack([u, (0, 0, -1), (0, 0, 1)]); F = [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(4) for j in range(8)] + [(40, (2 * j + 2) % 8, 2 * j + 1, 2 * j) for j in range(4)] + [(41, 32 + 2 * j, 33 + 2 * j, 32 + (2 * j + 2) % 8) for j in range(4)]; vv, ff, cc = [], [], []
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


def yvonne(at, turn=0, pose=None, face=None, h=.005, ladle=None):
    """46, head chef: plum scarf tied at the back over dark hair, gold hoops, black jacket with the sleeves up, plum apron."""
    PLUM = "#6B2A5C"
    sp = dict(w=.275, h=.315, d=.285, skin="#C48A66", jaw=.76, jaw_z=-.36, jaw_h=.54, chin=.30, cheek=.36, nose=(.0215, .036, -.15), nose_w=1.05, eye=(.43, .08, .0345), brow=("#2a1a12", .0052, 1.05), brow_z=1.50, lip="#9A3348", lip_t=.0115, mouth=(-.52, .072), liner=.0034, shadow="#7d4a4c", ear=.058, hc=1.70, sh=(.195, 1.43, .070), chest=(.195, .135), belly=(.185, .140), hip=(.20, .92), arm=(.30, .27), armr=(.058, .050, .037), leg=(.105, .075, .055), neck=(.056, .10), top="#23222a", sleeve=.46, bottom="#33363f", shoe="#1a1a1a", hand=.185, foot=.28, feet=.12, age=.78, iris="#4a3218", blush_a=.26, sleeve_r=(.074, .064), cuff="#2f2e38")
    def body(T, s, Z):
        T.add(ell(Z((0, 0, 1.27)), (.180, .115, .21))).add(ell(Z((0, -.005, 1.06)), (.165, .130, .17)), k=.08).add(ell(Z((0, .0, .93)), (.205, .150, .12)), k=.06).add(cap(Z((-.185, 0, 1.415)), Z((.185, 0, 1.415)), .066), k=.06)
        for q in (-1, 1): T.add(ell(Z((q * .078, -.075, 1.235)), (.082, .080, .080)), k=.035)
        T.cut(half(Z((0, 0, .88)), (0, 0, -1)), k=.012)
    def extra(r):
        b, Z = r["torso"], r["Z"]; cloth = mat(None, .65, feel="cloth"); A = Clay(PLUM); top, wst = Z((0, 0, 1.33))[2], Z((0, 0, 1.03))[2]
        A.add(free(lambda P: np.max([np.abs(b.field(P) - .008) - .005, P[:, 1] + .02, np.abs(P[:, 0]) - np.interp(P[:, 2], (wst - .06, wst, top), (.30, .19, .115)), P[:, 2] - top], 0), (-.3, -.35, -.1), (.3, 0, .50))); A.mesh(cloth, .004, r["up"], "apron")
        K = Clay("#4A1C40"); K.add(free(lambda P: np.max([np.abs(b.field(P) - .013) - .006, np.abs(P[:, 2] - wst) - .022], 0), (-.3, -.3, wst - .04), (.3, .3, wst + .04))); K.mesh(cloth, .004, r["up"], "apron band")
        S = Clay(PLUM).add(rbox((0, -.085, .66), (.200, .100, .30), .06, (0, 0, 0), .05)); folds(S, .006, .11, 6).mesh(cloth, .005, r["root"], "skirt")
        tubes([(bez([V(q * .086, b.front(q * .086, top - .03) - .007, top - .03), V(q * .086, b.front(q * .086, top + .04) - .008, top + .04), V(q * .086, b.front(q * .086, top + .085) - .008, top + .085), Z((q * .084, -.050, 1.476)), Z((q * .080, .0, 1.490)), Z((q * .072, .060, 1.465))], 18), .009, "#4A1C40") for q in (-1, 1)], mat(None, .6), 8, r["up"])
        s, hd, f = r["s"], r["head"], r["base"]; a, c = s["w"] / 2, s["h"] / 2; edge = lambda P: .084 - .36 * (P[:, 1] + .13) - P[:, 2]   # edge of the scarf: over the forehead, down to the neck behind
        HR = Clay("#241712"); HR.add(free(lambda P: np.max([f.field(P) - .009, edge(P) - .115, -(P[:, 1] + .030 + .9 * np.clip(.02 - P[:, 2], 0, .1) * -.5), -P[:, 2] - .135], 0), (-.2, -.06, -.2), (.2, .2, .15))); HR.add(ell((0, .160, -.085), (.062, .050, .052)), k=.02)
        HR.tint(free(lambda P: np.abs(((P[:, 0] * 14 + P[:, 2] * 5) % 1) - .5) - .16, *anything), "#a39c93", .05, .85).mesh(mat(None, .5, feel="hair"), .003, hd, "hair")
        W = Clay(PLUM); W.add(free(lambda P: np.maximum(f.field(P) - .015, edge(P)), (-.2, -.2, -.12), (.2, .2, .22))); W.add(free(lambda P: np.maximum(np.abs(f.field(P) - .012) - .009, np.abs(edge(P) + .014) - .015), (-.2, -.2, -.12), (.2, .2, .2)), "#4A1C40", k=.004)
        W.add(ell((0, .172, -.022), (.026, .022, .020)), "#4A1C40", k=.008)
        for q in (-1, 1): W.add(path([(q * .010, .178, -.026), (q * .040, .196, -.070), (q * .050, .190, -.130)], [.012, .020, .010], .01), "#4A1C40", k=.006)
        dot = lambda P: (lambda an, z: np.hypot(((an + .5 * (np.floor(z) % 2)) % 1 - .5), (z % 1 - .5)) - .13)(np.arctan2(P[:, 0], -P[:, 1]) * 4.2, P[:, 2] / .036); W.tint(free(lambda P: np.where(edge(P) < -.034, dot(P), 1) * .03, *anything), "#D9A441", .002); folds(W, .0022, .05, 3).mesh(cloth, .003, hd, "scarf")
        gold = mat("#f1c35a", .2, metal=1); hoop = lambda R_, r_: [(R_ + r_ * math.cos(t), r_ * math.sin(t)) for t in np.linspace(0, 2 * PI, 11)]; y = f.front(0, -.15 * c - .010); lathe(hoop(.0075, .0018), gold, (.015, y + .004, -.040), (0, PI / 2, .3), hd, 20)
        for q in (-1, 1): lathe(hoop(.0250, .0030), gold, (q * a * 1.02, .010, -.06 * c - s["ear"] * 1.00 - .022), (PI / 2, 0, q * .35), hd, 40)
        if ladle: w = r["wrist"][ladle] + V(0, -.030, .035); st = mat("#c9ccd2", .22, metal=1); cyl(.009, .36, st, w - V(0, 0, .10), parent=r["up"]); C = Clay("#c9ccd2"); C.add(ell(w + V(0, -.045, .27), (.055, .055, .040))).cut(ell(w + V(0, -.045, .285), (.049, .049, .036))).cut(half(w + V(0, 0, .280), (0, 0, 1))); C.mesh(st, .003, r["up"], "ladle")
    return human(sp, pose, face, at, turn, h, torso=body, extra=extra)


def kitchen(y):   # the working side of the glass: black tiles, bare steel, knives, order slips, two heat lamps
    steel = mat("#8f9399", .30, metal=1, feel="brushed"); dark = mat("#1b1d22", .42, metal=.5); box((5, .1, 3.2), tiles("#1c2a33", "#22333d", .16, "#0c1418", .25, False), (0, y + 1.9, 1.0)); box((5, .75, .06), steel, (0, y + .75, -.02)); box((5, .7, .9), mat("#2a2d33", .4, metal=.6), (0, y + .8, -.5)); box((5, .30, .04), steel, (0, y + 1.65, 1.02))
    for i, x in enumerate((-1.1, -.75, -.42, .5, .82, 1.2)): lathe([(1e-3, 0), (.10, 0), (.12, .16 + .04 * (i % 3)), (.115, .16 + .04 * (i % 3)), (1e-3, .15)], mat(("#7d5228", "#8f9399", "#5c6066")[i % 3], .28, metal=1), (x, y + 1.62, 1.04))
    box((.80, .02, .035), dark, (.42, y + 1.83, .80))
    for i, x in enumerate((.12, .22, .32, .43, .55, .66, .75)): l = (.17, .24, .20, .26, .15, .22, .18)[i]; box((.030 + .022 * (i == 3), .004, l), mat("#c9ced6", .18, metal=1), (x, y + 1.815, .80 - l / 2 + .02), bev=.0015); box((.022, .018, .11), dark, (x, y + 1.81, .875), bev=.005)
    box((1.3, .02, .03), steel, (0, y + .55, .915))
    for i, x in enumerate((-.62, -.50, .62, .74, .86)): box((.085, .002, .14 + .03 * (i % 2)), mat("#8f8a7c", .7), (x, y + .54, .835), (.06, 0, .05 * (i - 2)), bev=0)
    for x in (-.80, .10, .80): cyl(.012, 1.2, mat("#22242a", .4), (x, y + .85, 1.02)); lathe([(.03, .16), (.05, .13), (.13, 0), (.125, 0), (.045, .125)], dark, (x, y + .85, .88)); ball(.05, glowing("#FF9A3C", 9), (x, y + .85, .91)); spot((x, y + .85, .88), (x, y + .75, 0), 38, 95, "#FF9A3C", .8, .05)
    return steel


def pot(loc, steel, r=.2, H=.26, lid=True):
    lathe([(1e-3, 0), (r * .96, 0), (r, .02), (r, H), (r * 1.05, H + .008), (r * .97, H + .010), (r * .95, .03), (1e-3, .02)], steel, loc)
    for q in (-1, 1): Clay("#b9bcc0").add(path([V(loc) + (q * r * .98, 0, H * .72), V(loc) + (q * r * 1.25, 0, H * .74), V(loc) + (q * r * 1.25, 0, H * .56), V(loc) + (q * r * .98, 0, H * .58)], .014, .01)).mesh(steel, .004)
    cyl(r * .94, .004, mat("#ffb35a", .1, coat=1, emit=.35), V(loc) + (0, 0, H * .88))
    for i in range(16): a = i * PI / 8; ball((.010, .010, .028), glowing("#4aa8ff", 5), V(loc) + (math.cos(a) * r * .7, math.sin(a) * r * .7, -.02), n=12)
def steam(loc, n=9, seed=2, s=.09, a=.15):
    rnd = np.random.RandomState(seed)
    m = mist(a=a)
    for i in range(n): k = i / n; ball(s * (1.0 + 1.3 * k), m, V(loc) + (rnd.normal() * .03 + .05 * math.sin(k * 5), rnd.uniform(-.05, .05), .06 + .55 * k), n=32)


def tank():
    pebbles(5200, (-.60, .60), (-.50, .42), cs=("#6f6a60", "#4d4f50", "#8b8171", "#39434a", "#a3957c")); box((1.7, 1.5, .05), mat("#5d5344", .8), (0, -.20, -.028)); castle((-.150, .27, 0), .66, "#9A6F72", .25); weed((.200, .27, 0), 7, .22, ("#1b4a33", "#5f8f45"), seed=1); weed((-.245, .18, 0), 5, .16, ("#1b4a33", "#6d8a3c"), 4)
    Clay("#8c9aa3").add(ell((.125, -.115, .012), (.034, .027, .018))).tint(free(lambda P: np.abs(np.hypot(P[:, 0] - .121, P[:, 1] + .122) - .014) - .0020, *anything), "#4a2a16", .001).mesh(mat(None, .4, coat=.3), .0015); rnd = np.random.RandomState(8)
    g = mat("#dffcff", .02, trans=1, ior=1.12)
    for i in range(26): r = rnd.uniform(.002, .007); ball(r, g, (rnd.choice((-.185, .185)) + rnd.normal() * .012, rnd.uniform(.02, .22), rnd.uniform(.05, .62)), n=20)
    for x in (-.80, .80): box((.03, .92, 1.0), mat("#0f2a2c", .3), (x, .05, .4))


def frame_():
    ambient("#2c5560", .22)
    craig(stalks=((-.14, -.08, 1), (.20, -.08, 1)), gaze=((12, 4), (9, 4)), lids=(44, -60), blush=.7, turn=-3, lean=(3, 0, 0), claws=dict(L=((-.150, -.050, .165), (-.16, -.05, 1)), R=((.146, -.050, .085), (.16, -.05, 1))), hands=dict(L=((-.028, -.116, .212), (1, -.1, -.3), "flat", (.42, -.10, .9)), R=((.028, -.116, .212), (-1, -.1, -.3), "flat", (-.42, -.10, .9))),
          feel=(((.128, -.070, .004), (.150, -.064, .034), (.176, -.040, .100), (.186, -.020, .200), (.160, .0, .300)), ((.108, -.064, .076), (.118, -.050, .130), (.106, -.030, .190), (.124, -.010, .238), (.175, .010, .252))))
    tank(); st = kitchen(.6); box((.34, .34, .13), mat("#1b1d22", .4, metal=.6), (.36, 1.26, .075)); pot((.36, 1.26, .17), st, .20, .37); steam((.36, 1.26, .54), 14, a=.18); area((.75, .95, .75), (.36, 1.26, .45), 16, .3, "#ffd9b0"); water(.738, 2.4, 1.0, .15)
    yvonne((-.325, 1.90, -.90), 14, dict(head=(8, 0, 0)), dict(up=26, lo=-34, gaze=(12, -10), brow=(-.003, -7), smile=-.10))
    sign("NOBODY\nLEAVES HERE", .200, .076, "#d8bd88", "#1c1524", (.010, .16, .652), (.06, -.05, 0), font="PermanentMarker.ttf", size=.034, thick=.004, line=.80); tubes([(np.array([(x, .16, .69), (x * .9, .16, .80)]), .0013, "#e8e2d0") for x in (-.08, .08)], mat(None, .6))
    # the customer's finger on the glass
    A = Clay("#d99f7c"); w = V(.207, -.270, .262); d = unit((-1, .10, .28)); hand(A, w, d, (-.1, .75, -.7), "point", 1, .120, nail="#f2c9b4", k=.004); A.add(cap(w - d * .13, w + d * .01, .023, .020), k=.02); A.mesh(skin(), .0018)
    ripples((-.25, -.55, 1.5), (0, 0, .25), 20); area((-.65, -1.1, .85), (0, 0, .36), 21, .40, "#fff3e2"); area((.55, -1.0, .20), (0, 0, .30), 5, .7, "#ffe0c8"); area((.42, .46, .62), (0, 0, .34), 17, .24, "#ff8a3a"); area((-.45, .44, .55), (0, 0, .36), 6, .24, "#bfe6ff"); area((0, .5, .72), (0, .15, 0), 2.5, .8, "#3FA58A")
    area((-1.05, 1.0, 1.05), (-.325, 1.88, .80), 38, .4, "#fff0dc"); area((.15, 2.45, 1.05), (-.325, 1.88, .80), 12, .3, "#ff8a3a")
    camera((.010, -1.42, .165), (.010, 0, .320), 72, focus=(0, -.05, .38), fstop=8.0); return 1080, 1920, dict(caption=dict(words="got the job", hot="job"))


BG = "#8d9296"   # neutral grey room


def room(w=1.0): cyc(BG, 1.0 * w); ambient("#c8ccd2", .34); area((-.9 * w, -1.2 * w, 1.35 * w), (0, 0, .28 * w), 34 * w * w, .55 * w, "#fff3e4"); area((.85 * w, .60 * w, .8 * w), (0, 0, .3 * w), 12 * w * w, .35 * w, "#fff0e2"); area((-.8 * w, .6 * w, .55 * w), (0, 0, .3 * w), 10 * w * w, .35 * w, "#cfe4ff"); area((.9 * w, -1.2 * w, .4 * w), (0, 0, .2 * w), 4 * w * w, .9 * w, "#dfe8ff")
def plain(): room(); craig(badge="back"); camera((0, -2.2, .36), (0, 0, .325), 100); return 1080, 1080, {}
def side(): room(); craig(turn=-90); camera((0, -2.2, .36), (0, 0, .325), 100); return 720, 720, {}
def back(): room(); craig(turn=180); camera((0, -2.2, .36), (0, 0, .325), 100); return 720, 720, {}


FEELINGS = dict(
    honoured=dict(stalks=((-.12, .10, 1), (.12, .10, 1)), lids=(46, -60), gaze=(0, 8), feel="up", blush=.9, lean=(-6, 0, 0), head_e=(-5, 0, 0), claws=dict(L=((-.158, -.030, .212), (-.32, -.05, -1)), R=((.182, -.050, .285), (-.42, -.30, 1))), hands=dict(L=((-.030, -.100, .225), (.2, 1, 0), "flat", (.95, .1, .35)), R=((.050, -.085, .165), (0, 1, 0), "relax", (-.5, 0, -1)))),
    networking=dict(stalks="lean", lids=(20, -50), gaze=((8, 2), (8, 2)), feel="fwd", turn=16, lean=(12, 0, 0), head_e=(0, 9, 0), mouth=(.010, 0), skew=.12, hands=dict(R=((.050, -.150, .180), (-1, 0, 0), "flat", (.15, -1, .15)))),
    thinking=dict(stalks=((-.10, .05, 1), (.72, -.45, .42)), lids=((40, -50), (6, -40)), gaze=((-12, 14), (-14, 10)), feel=("rest", "up"), head_e=(0, 10, 0), wide=.7, skew=-.10, hands=dict(L=((-.018, -.110, .262), (0, 1, 0), "point", (.1, -.1, 1)))),
    fired=dict(stalks="droop", lids=(10, -50), roll=(-24, -24), gaze=(0, -14), feel="droop", head_e=(14, 0, 0), lean=(8, 0, 0), mouth=(.0, -.45), claws=dict(L=((-.150, -.060, .168), (-.60, -.45, -.62)), R=((.150, -.060, .160), (.60, -.40, -.72))), hands=dict(L=((-.030, -.115, .175), (.6, .6, 0), "hold", (.3, -.1, -.9)), R=((.030, -.115, .175), (-.6, .6, 0), "hold", (-.3, -.1, -.9)))),
    cooked=dict(stalks=((-.40, -.25, 1), (.40, -.25, 1)), lids=(88, -88), gaze=(0, 0), feel="stiff", mouth=(.026, 0), wide=.62, head_e=(-4, 0, 0), claws=dict(L=((-.170, -.030, .260), (-.55, -.05, 1)), R=((.165, -.030, .265), (.60, -.05, 1))), hands=dict(L=((-.070, -.110, .240), (.2, -1, 0), "open", (-.4, -.2, 1)), R=((.070, -.110, .240), (-.2, -1, 0), "open", (.4, -.2, 1)))))
def feel(n): room(); craig(**FEELINGS[n]); camera((0, -1.9, .40), (0, 0, .378), 86); return 540, 540, {}
def friend():
    room(1.9); yvonne((.30, .30, 0), -10, dict(head=(5, 0, 8), hands=dict(L=((-.30, -.20, 1.20), (-.6, .3, -1), (.1, -.1, 1), (.5, -1, 0), "fist"), R=((.245, -.085, 1.02), (1, .35, .1), (-.75, -.62, -.25), (-.5, .8, -.3), "relax"))), dict(up=(40, 40), lo=-38, gaze=(-24, -12), brow=((.004, -.004), (4, -8)), skew=.12, smile=.10), h=.004, ladle="L")
    box((.62, .5, .94), mat("#b9b4a8", .5), (-.42, .05, .47), bev=.02); craig((-.42, -.06, .94), 18, stalks=((.20, -.1, 1), (.40, -.1, 1)), gaze=(22, 14), lids=(40, -60), tie_=True, size=1.15); camera((0, -4.2, 1.45), (.0, 0, 1.40), 96); return 1080, 1080, dict(caption=dict(words="he's fucking delicious", swear="fucking", y=1010, size=78, cx=540))


def look_sheet(out, d, back_="#101018"):   # five feelings above; side, back and Yvonne below
    from PIL import Image
    im = Image.new("RGB", (5 * 436 + 6 * 10, 436 + 720 + 30), back_)
    for i, n in enumerate(FEELINGS): im.paste(Image.open(d / f"{n}.png").convert("RGB").resize((436, 436), Image.LANCZOS), (10 + 446 * i, 10))
    for i, n in enumerate(("side", "back", "friend")): im.paste(Image.open(d / f"{n}.png").convert("RGB").resize((720, 720), Image.LANCZOS), (10 + 733 * i, 456))
    im.save(out)


if __name__ == "__main__":
    import sys; d = Path(sys.argv[sys.argv.index("--out") + 1])
    run(dict(frame=frame_, plain=plain, side=side, back=back, friend=friend, **{n: (lambda n=n: feel(n)) for n in FEELINGS}), "look", big=("frame", "plain"), final=lambda out, tmp: look_sheet(out, tmp))
