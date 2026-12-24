"""Donna, who has to win things that are not competitions: figure, the office and her pictures. python src/series_donna.py --out DIR"""
from series_people import *

SKIN, PALM, WOOL, RED = "#8A5A3E", "#B9805C", "#3B3F58", "#E5262B"
DONNA = dict(w=.40, h=.38, d=.37, skin=SKIN, jaw=.93, jaw_z=-.42, jaw_h=.57, chin=.50, cheek=.30, nose=(.030, .032, -.14), nose_w=1.22, eye=(.43, .13, .0385), lip="#8d4038", lip_t=.0105, mouth=(-.55, .135), ear=.050, neck=(.095, .03), brow=("#2E1C14", .0105, 1.10), brow_z=1.42, flat=True,
             liner=.0022, age=.55, blush="#9a5a44", iris="#D08A1E", pupil=.27, ring=.56, gap=.010, scar=1, hc=1.36, sh=(.325, 1.115, .085), hip=(.30, .50), chest=(.36, .22), belly=(.33, .21), arm=(.25, .235), armr=(.080, .074, .060), hand=.200, top=WOOL, sleeve=1.0, foot=.26, cuff="#f3f1ea", seed=4)


def hair(r):   # scraped to the skull, one elastic, then a stiff brush with a flat cut top
    a, b, c = .20, .185, .19; base = r["base"]; C = Clay("#F3E3A1"); line = free(lambda P: -((P[:, 2] * .80 + P[:, 1]) + .060 - .34 * np.abs(P[:, 0]) - .012 * np.cos(P[:, 0] * 30)), [-9] * 3, [9] * 3)
    shell_hair(C, base, r["s"], .011, both(line, half((0, 0, -.115), (0, .25, 1)), free(lambda P: .02 - np.linalg.norm((P - (0, .1, 0)) * (1, 1, 0), axis=1), [-9] * 3, [9] * 3)), "#F3E3A1"); C.add(cap((0, .025, c * .9), (0, .025, c * 1.10), .050, .036), k=.03)
    C.tint(free(lambda P: line.f(P) + .050 + .018 * np.sin(np.arctan2(P[:, 0], P[:, 1] - .025) * 23), [-9] * 3, [9] * 3), "#F3E3A1", .001, 0); C.tint(free(lambda P: -line.f(P) - .040 + .006 * np.sin(np.arctan2(P[:, 0], P[:, 1] - .025) * 58 + 2 * wob(P, .03, 2)), [-9] * 3, [9] * 3), "#3A2A1E", .075, .97)
    C.bump(lambda P: .0018 * np.clip(-line.f(P) * 22, 0, 1) * np.sin(np.arctan2(P[:, 0], P[:, 1] - .025) * 58 + 1.2 * np.sin(P[:, 2] * 25))); C.mesh(mat(None, .36, coat=.25), .0026, r["head"], "scalp"); Clay("#111114").add(ring((0, .025, c * 1.10), .040, .0135)).add(ring((0, .025, c * 1.10 + .016), .038, .010), k=.004).mesh(mat(None, .7, feel="knit"), .0025, r["head"], "elastic")
    rnd = np.random.RandomState(3); P = []; z0, z1 = c * 1.12, c + .385
    for i in range(620):
        k = math.sqrt((i + .5) / 620); t = i * 2.39996; x, y = k * math.cos(t), k * math.sin(t); u = np.linspace(0, 1, 9); flare = u ** 1.12; X = x * (.028 + .182 * flare) + rnd.normal() * .004 * u; Y = .025 + y * (.028 + .110 * flare) + rnd.normal() * .004 * u; top = z1 + rnd.uniform(-.003, .003)
        P.append((np.stack([X + .004 * np.sin(u * 6 + i), Y, z0 + (top - z0) * u], 1), np.linspace(.0050, .0098, 9) * (1 if i % 5 else .7), np.array([V(col("#3A2A1E")), V(col("#8a6a3c")), V(col("#F3E3A1")) * .95, V(col("#F3E3A1")), V(col("#FFF3C4"))]) * rnd.uniform(.72, 1.08)))
    tubes(P, mat(None, .38, coat=.2), 6, r["head"], "brush")


def blazer(T, s, Z):
    T.add(rbox(Z((0, 0, .845)), (.345, .205, .335), .13, (0, 0, 0), -.09)).add(cap(Z((-.30, 0, 1.085)), Z((.30, 0, 1.085)), .100), k=.06); T.cut(half(Z((0, 0, .545)), (0, 0, -1)), k=.010)


def donna(at=(0, 0, 0), turn=0, pose=None, face=None, h=.0045, number=True, size=1.0, hh=.0026):
    def legs(s, root, h):
        S = Clay(WOOL).add(rbox((0, .005, .47), (.268, .178, .150), .09, (0, 0, 0), .04)); S.cut(half((0, 0, .355), (0, 0, -1)), k=.006); folds(S, .003, .10, 7).mesh(mat(None, .62, feel="cloth"), h, root, "skirt"); L = Clay(SKIN); K = Clay("#f4f3ee"); H = Clay(RED)
        for q in (-1, 1):
            x = q * .150; L.add(cap((x, 0, .42), (x, -.01, .345), .085, .066), k=.01).add(ell((x + q * .006, .012, .230), (.120, .112, .105)), k=.05).add(cap((x, .0, .16), (x, .0, .07), .056, .042), k=.04); L.add(ell((x, -.058, .345), (.040, .020, .036)), k=.02)
            K.add(cap((x, 0, .085), (x, 0, .125), .050, .050)).add(ring((x, 0, .128), .047, .0085), k=.003); shoe(H, (x, -.01, .028), q * .12, .27, RED, RED, "#ffffff", .035); H.add(ell((x + q * .003, -.085, .022), (.062, .082, .030)), "#ffffff", k=.002, kc=.001).add(ell((x, .045, .022), (.054, .075, .030)), "#ffffff", k=.01, kc=.001); H.add(ell((x - .018, -.052, .135), (.020, .007, .010), (0, .5, 0)), "#ffffff", k=.001).add(ell((x + .018, -.052, .135), (.020, .007, .010), (0, -.5, 0)), "#ffffff", k=.001)
        H.cut(half((0, 0, 0), (0, 0, -1)), k=.002); L.mesh(skin(), .004, root, "legs"); K.mesh(mat(None, .8, feel="knit", scale=2), .003, root, "socks"); H.mesh(mat(None, .42, coat=.2), .0028, root, "shoes")
    def dress(r):
        [ball(.0085, mat("#f1c35a", .2, metal=1), (q * .205, -.012, -.062), parent=r["head"], n=20) for q in (-1, 1)]
        Z, up, b = r["Z"], r["up"], r["torso"]; hair(r); m = mat(None, .62, feel="cloth"); f = lambda x, z: b.front(x, np.asarray(z) - .50)
        B = Clay("#f3f1ea"); B.add(both(free(lambda P: b.field(P) - .004, (-.4, -.4, -.2), (.4, .4, .7)), free(lambda P: np.maximum(np.abs(P[:, 0]) - .30 * (P[:, 2] - Z((0, 0, .965))[2]) - .004, P[:, 1]), (-.14, -.4, .3), (.14, .1, .75)))); B.mesh(mat(None, .5, feel="cloth"), .0035, up, "blouse")
        L = Clay(WOOL)   # lapels, front edge, buttons, pocket
        for q in (-1, 1):
            up_ = lambda *k: [(q * x, z - .50) for x, z in k]; lay(L, b, patch(b, up_((.014, .955), (.066, 1.135), (.062, 1.21), (.118, 1.21), (.150, 1.135), (.128, 1.105), (.168, 1.090)), .010, .002)); lay(L, b, patch(b, up_((.13, .672), (.275, .672), (.275, .636), (.13, .636)), .007, .003))
        L.add(path([V(.004, float(f(.004, z)) - .001, z - .50) for z in np.linspace(.96, .56, 8)], .0045), k=.002); L.mesh(m, .003, up, "lapels")
        cyl(.012, .006, mat("#c9a34a", .25, metal=1), (.03, float(f(.03, .625)) - .008, .125), (PI / 2, 0, 0), up)
        if number:
            n, w, hh_ = 15, .36, .26; x, z = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-hh_ / 2, hh_ / 2, n), indexing="ij"); zc = .835; y = b.front(x.ravel(), z.ravel() + zc - .50).reshape(n, n); y = y.min(1, keepdims=True) * .6 + y * .4 - .010 - .010 * np.abs(np.sin(z * 9 + x * 5)); y -= .012 * (np.abs(x) / .18) ** 4 * (np.abs(z) / .13) ** 4 * -1
            i = np.arange(n * n).reshape(n, n); o = mesh("number", np.stack([x, y, z + zc - .50], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), mat("#ffffff", .75, feel="paper", sss=.05), None, up); o.modifiers.new("s", "SOLIDIFY").thickness = .0015; o.modifiers.new("u", "SUBSURF").render_levels = 1
            yy = float(y.min()) - .001; k_ = zc - .50; M_ = Clay("#121118").add(path([(-.062, yy, k_ + .046), (-.020, yy, k_ + .074), (.010, yy, k_ + .100)], (.010, .013, .015))).add(path(bez([(.010, yy, k_ + .100), (.004, yy, k_ + .02), (.006, yy, k_ - .088)], 8), np.linspace(.017, .014, 8))).add(path([(-.062, yy, k_ - .088), (.010, yy, k_ - .094), (.072, yy, k_ - .084)], (.011, .013, .010)))
            M_.cut(half((0, yy - .0035, 0), (0, -1, 0)), k=.002); M_.bump(lambda P: .0010 * wob(P, .006, 3)); M_.mesh(mat(None, .6), .003, up, "one")
            for qx in (-1, 1):
                for qz in (-1, 1):
                    p = V(qx * .160, float(np.interp(qx * .160, x[:, 0], y[:, 0 if qz < 0 else -1])) - .006, zc - .50 + qz * .112); k = V(.020, 0, .006 * qx); g = mat("#d7dbe2", .15, metal=1); tubes([(bez([p - k, p, p + k], 5), .0018, "#ffffff"), (bez([p - k + (0, 0, .009), p + (0, -.001, .010), p + k + (0, 0, .009)], 5), .0018, "#ffffff")], g, 6, up); ball(.0062, g, p + k + (0, 0, .005), parent=up, n=12); ball(.0045, g, p - k + (0, 0, .005), parent=up, n=12)
    base = dict(hands=dict(L=((-.455, -.09, .735), (-1, .35, 0), (.12, -.25, -1), (1, 0, -.1), "fist"), R=((.455, -.09, .735), (1, .35, 0), (-.12, -.25, -1), (-1, 0, -.1), "fist")))
    return human(DONNA, {**base, **(pose or {}), "hands": {**base["hands"], **(pose or {}).get("hands", {})}}, {**dict(up=50, lo=-42, gaze=(0, 3), brow=(0, 0), smile=-.03), **(face or {})}, at, turn, h, torso=blazer, legs=legs, extra=dress, size=size, hh=hh)


# ---------------------------------------------------------------- others
def cap_hair(c, front=-.10, side=.0, d=.018, wave=.004, bald=None):   # simple short hair
    def f(r):
        b = r["s"]["d"] / 2; H = Clay(c); g = free(lambda P: -(P[:, 2] * .75 + P[:, 1] * 1.0 - front * 0 + b * .30 - .45 * np.abs(P[:, 0]) + side), [-9] * 3, [9] * 3); ps = [g, half((0, 0, -.09), (0, .3, 1))]
        if bald: ps.append(free(lambda P: bald - np.linalg.norm(P * (1, .9, 1) - (0, .02, r["s"]["h"] * .5), axis=1), [-9] * 3, [9] * 3))
        shell_hair(H, r["base"], r["s"], d, both(*ps), c); H.bump(lambda P: wave * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 26 + P[:, 2] * 40)); H.mesh(mat(None, .45, feel="hair", coat=.1), .0035, r["head"], "hair")
    return f


def raymond(at, turn=0, pose=None, face=None, h=.0045):
    sp = dict(w=.255, h=.40, d=.28, skin="#b5a79d", jaw=.80, jaw_h=.62, chin=.36, nose=(.036, .062, -.20), eye=(.44, .16, .036), brow=("#d9d6d0", .010, 1.05), iris="#6d8698", age=1.4, ear=.075, lip="#8d7570", mouth=(-.60, .09), blush="#c48a86", hc=1.60, sh=(.165, 1.32, .055), chest=(.165, .12), belly=(.165, .13), hip=(.15, .86), arm=(.29, .27), armr=(.050, .042, .032), neck=(.050, .12), top="#6F8F72", bottom="#cfdadb", shoe="#8d5a4a", sole="#5a3a30", sleeve=1, cuff="#5d7c61", hand=.18, foot=.27)
    def robe(r):
        Z, up, b = r["Z"], r["up"], r["torso"]; f = lambda x, z: float(b.front(x, Z((0, 0, z))[2])); G = Clay("#6F8F72").add(rbox((0, .01, .68), (.172, .135, .31), .09, (0, 0, 0), .10)); G.cut(free(lambda P: np.maximum(np.abs(P[:, 0] - .01) - .02 - (.86 - P[:, 2]) * .10, P[:, 1] + .02), (-.1, -.3, .3), (.1, 0, .9)), k=.01); folds(G, .006, .09, 5).mesh(mat(None, .8, feel="cloth", amount=1.6), .005, r["root"], "robe")
        L = Clay("#dfe6df"); L.add(both(free(lambda P: b.field(P) - .003, (-.2, -.3, .1), (.2, .2, .6)), free(lambda P: np.maximum(np.abs(P[:, 0]) - .28 * (P[:, 2] - Z((0, 0, 1.08))[2]), P[:, 1]), (-.09, -.3, .2), (.09, 0, .6)))); L.mesh(mat(None, .7), .004, up, "pyjamas"); C = Clay("#5d7c61")
        for q in (-1, 1): zz = np.linspace(1.36, 1.06, 7); xs = q * (.28 * (zz - 1.08) + .022); C.add(path([V(x, f(x, z) - .002, Z((0, 0, z))[2]) for x, z in zip(xs, zz)], .022), k=.004)
        C.add(ring(Z((0, .0, .985)), .158, .016, (0, 0, 0), (1, .80)), k=.004); y = -.150; C.add(cap(Z((.02, y, .985)), Z((.045, y - .01, .84)), .012, .014), k=.004).add(cap(Z((.0, y, .985)), Z((-.03, y - .01, .86)), .012, .014), k=.004).add(ell(Z((.01, y, .985)), .022), k=.004); C.mesh(mat(None, .8, feel="cloth"), .004, up, "belt")
        H = []; rnd = np.random.RandomState(2); hb = r["base"]
        for i in range(260):   # a thin grey fringe round the back and a few long ones over the top
            a = rnd.uniform(-2.2, 2.2); z = rnd.uniform(-.06, .06); p = V(math.sin(a) * .125, .02 + math.cos(a) * .135, z); H.append((np.array([p, p * (1.10, 1.08, 1) + (0, .005, -.02), p * (1.10, 1.08, 1) + (0, .010, -.055)]), .0032, tuple(V(.72, .71, .70) * rnd.uniform(.7, 1.1))))
        for i in range(9):
            q = bez([(-.118, -.01 + .010 * i, .10), (-.05, -.03 + .014 * i, .205), (.04, -.03 + .014 * i, .212), (.112, -.01 + .012 * i, .135)], 16)
            for _ in range(12): q = q - (q / np.linalg.norm(q, axis=1)[:, None]) * (hb.field(q) - .0015)[:, None]   # lay them on the scalp
            H.append((q, .0026, "#cfccc6"))
        tubes(H, mat(None, .5), 5, r["head"], "hair")
    r = human(sp, pose, face, at, turn, h, extra=robe); return r


def drip(loc):
    m = mat("#c9ced6", .2, metal=1); r = empty(loc)
    for a in range(5): t = a * 2 * PI / 5; tubes([(np.array([(0, 0, .09), (.20 * math.cos(t), .20 * math.sin(t), .06)]), .011, "#fff")], m, 8, r); ball(.028, mat("#22242c", .5), (.20 * math.cos(t), .20 * math.sin(t), .028), parent=r, n=20)
    cyl(.012, 1.72, m, (0, 0, .08), parent=r); tubes([(np.array([(-.12, 0, 1.76), (-.10, 0, 1.79), (.10, 0, 1.79), (.12, 0, 1.76)]), .008, "#fff")], m, 8, r); Clay("#cfeef2").add(rbox((0, 0, 0), (.062, .024, .10), .022)).mesh(mat("#cfeef2", .08, trans=.7, coat=1), .004, r).location = (-.10, 0, 1.62); box((.09, .004, .06), mat("#ffffff", .5), (-.10, -.026, 1.63), parent=r, bev=.002); tubes([(bez([(-.10, 0, 1.52), (-.12, -.05, 1.30), (-.17, -.10, 1.05), (-.22, -.12, 1.12)], 16), .005, "#dff7fa")], mat(None, .1, coat=1), 8, r); return r


def colleague(i, at, turn=0, face=None, pose=None):
    S = [dict(w=.28, h=.32, skin="#d99f7c", top="#8fb4c9", bottom="#4a4152", brow=("#8a3f1c", .008, 1), iris="#3f7a5a", nose=(.026, .055, -.12), sh=(.18, 1.26, .062)), dict(w=.30, h=.31, skin="#5f3b28", top="#c98f2e", bottom="#2d2f3c", brow=("#120c0a", .008, 1), lip="#6b3029", sh=(.165, 1.22, .056), hc=1.45), dict(w=.27, h=.35, skin="#d79f78", top="#8b4a6a", bottom="#2f3a4c", brow=("#5d5a58", .009, 1), nose=(.032, .050, -.16), age=1.1, sh=(.185, 1.30, .064), hc=1.56)][i]
    bow = dict(hands=dict(L=((-.03, -.20, .86), (-1, .2, 0), (.6, -.1, -.7), (.6, .5, .4), "relax"), R=((.04, -.235, .87), (1, .2, 0), (-.6, -.1, -.7), (-.6, .5, .4), "relax")), head=(24, 0, 0)); ha = [cap_hair("#8a3f1c", d=.026, wave=.006), cap_hair("#120c0a", d=.045, wave=.008), cap_hair("#8a8784", d=.014, bald=.13)][i]
    def ex(r): ha(r); collar(r["up"], r["Z"]((0, 0, r["body"]["sh"][1] + .055))[2], .066, "#f3f3ee"); tie(r["up"], r["torso"], r["Z"]((0, 0, r["body"]["sh"][1] + .025))[2], .10, ("#1f5c6e", "#7a2436", "#2c2f55")[i], .026, .014, ("#e8c14a", "#d98a5a", "#a9b6e8")[i])
    return human({**S, "seed": i + 2}, {**bow, **(pose or {})}, {**dict(up=-14, lo=-9, smile=-.25, brow=(.004, 8)), **(face or {})}, at, turn, .006, extra=ex, hh=.004)


def portrait(loc, e, size=1.0):   # Keith, with a black ribbon over the corner
    k = empty(loc, e, size=size); box((.34, .03, .42), mat("#c9962e", .3, metal=.8), (0, 0, .22), parent=k, bev=.012); box((.27, .01, .35), mat("#a9c9d6", .6), (0, -.016, .22), parent=k, bev=.002); ball((.070, .010, .088), mat("#e2ab88", .5), (0, -.024, .24), parent=k); ball((.115, .010, .075), mat("#6b7280", .7), (0, -.022, .095), parent=k); ball((.074, .010, .045), mat("#5b4630", .7), (0, -.022, .300), parent=k)
    for q in (-1, 1): ball((.022, .006, .022), mat("#33343c", .3), (q * .030, -.034, .245), parent=k, n=20); ball((.018, .006, .018), mat("#fbfaf4", .3), (q * .030, -.037, .245), parent=k, n=20); ball((.006, .004, .006), mat("#14131f", .3), (q * .030, -.043, .245), parent=k, n=12)
    box((.034, .006, .004), mat("#7a3a30", .5), (0, -.034, .195), parent=k, bev=.001); box((.235, .012, .036), mat("#0d0d12", .35), (.102, -.030, .362), (0, .78, 0), parent=k, bev=.003)


def office():
    wall, dark, wood_ = mat("#2f8a84", .75, feel="paper"), mat("#1d5a5c", .6), mat("#b06a35", .4, coat=.2, feel="wood"); box((9, .1, 3.4), wall, (0, 2.6, 1.7)); box((9, .04, .95), dark, (0, 2.53, .47)); box((9, .05, .05), mat("#e9dcc0", .5), (0, 2.51, .96)); box((9, .06, .12), mat("#e9dcc0", .5), (0, 2.51, .06)); box((9, 9, .02), tiles("#6a4a72", "#5b3f66", .5, "#4d3558", .9, True, .006), (0, 0, -.01))
    metal, grey, scr = mat("#c9ced6", .3, metal=1), mat("#e6e2d8", .45, coat=.2), mat("#15202c", .15, coat=1)
    def desk(x, y, tidy=True):
        box((1.25, .62, .045), wood_, (x, y, .74), bev=.012); box((.40, .56, .70), grey, (x + .38, y, .36), bev=.01)
        for i in range(3): box((.36, .012, .19), mat("#f3efe6", .45), (x + .38, y - .285, .14 + .22 * i), bev=.006); box((.12, .02, .014), metal, (x + .38, y - .295, .18 + .22 * i), bev=.004)
        for q in (-1, 1): box((.04, .04, .72), metal, (x - .56, y + q * .25, .36))
    desk(-1.30, 1.75); desk(1.28, 1.75); desk(-.05, 2.10)
    for x, g in ((-1.42, 1), (1.12, 1)):
        box((.56, .035, .36), mat("#262a35", .35), (x, 1.86, 1.06), bev=.012); box((.51, .01, .31), scr, (x, 1.839, 1.065), bev=.004); box((.05, .04, .2), mat("#262a35", .35), (x, 1.88, .86)); box((.24, .16, .015), mat("#262a35", .35), (x, 1.86, .77)); box((.44, .15, .02), grey, (x, 1.60, .775), bev=.006)
        for i in range(5): box((.10 + .06 * ((i * 7) % 4), .004, .016), glowing(("#66e0c0", "#ffd36a", "#7fb4ff")[i % 3], 1.6), (x - .15 + .02 * (i % 2), 1.832, 1.17 - .045 * i), bev=0)
    # the shrine: portrait with a black ribbon, candles, lilies, his mug
    for x, h_ in ((-.66, .13), (-.12, .10), (-.05, .16)): cyl(.030, h_, mat("#f6ecd6", .5, sss=.3), (x, 1.93, .765)); ball((.008, .008, .020), glowing("#ffb347", 22), (x, 1.93, .765 + h_ + .022), n=16); point((x, 1.90, .80 + h_ + .03), .9, "#ff9a3c", .02)
    for (x, y) in ((.45, 2.05),): lathe([(1e-3, 0), (.05, 0), (.065, .10), (.045, .20), (.055, .24)], mat("#dfe7f2", .1, coat=1), (x, y, .765)); [tubes([(bez([(x, y, .95), (x + dx * .5, y, 1.08), (x + dx, y - .04, 1.20 + dz)], 8), .006, "#2f7d3c")], mat(None, .5)) or [ball((.022, .055, .018), mat("#fffaf0", .5, sss=.2), V(x + dx, y - .04, 1.22 + dz) + V(math.cos(a), -.3, math.sin(a)) * .040, (0, -a, math.pi / 2)) for a in np.arange(5) * 1.257] + [ball(.012, mat("#f0a92e", .5), (x + dx, y - .075, 1.22 + dz))] for dx, dz in ((-.12, .0), (.02, .09), (.14, .02))]
    sign("DAYS\nSINCE\nKEITH", .50, .44, "#f3c21a", "#17130e", (-.53, 2.52, 2.27), size=.140, thick=.03, line=.84); sign("4", .50, .25, "#f7f5ee", "#d21f2c", (-.53, 2.52, 1.925), size=.25, thick=.03); portrait((.56, 2.50, 1.86), (0, 0, 0), 1.45)
    for x in (-1.75, 1.75): box((.80, .05, 1.15), mat("#f3efe6", .5), (x, 2.53, 1.85)); box((.70, .055, 1.05), glowing("#ffcf8a", 1.7), (x, 2.525, 1.85), bev=0); [box((.74, .05, .012), mat("#f6efe0", .5), (x, 2.46, 1.36 + .062 * i), (.5, 0, 0), bev=.003) for i in range(17)]
    for x, y in ((1.95, 1.6),): cyl(.14, .26, mat("#e8dcc6", .5), (x, y, 0), r2=.17); [tubes([(bez([(x, y, .24), (x + .22 * math.cos(a), y + .16 * math.sin(a), .80), (x + .46 * math.cos(a), y + .32 * math.sin(a), .90 + .1 * (i % 3))], 10), .030 * np.sin(np.linspace(.4, 3.1, 10)) + .002, ("#1f6a3c", "#58b04a"))], mat(None, .4, coat=.2), 8) for i, a in enumerate(np.linspace(0, 6.0, 11))]
    for x in (-1.1, 1.1): box((.9, .22, .05), glowing("#eaf4ff", 2.0), (x, 1.3, 3.0), bev=.01)


def frame_():
    ambient("#5a7fa8", .30); office(); donna((.045, -.10, 0), 0, dict(head=(-5, 0, 3)), dict(up=(40, 46), lo=-34, gaze=(0, 6), brow=((0, .010), (0, -4)), smile=.36, skew=.20, wide=1.15), h=.0042)
    colleague(0, (-.56, .95, 0), 12); colleague(1, (.64, .85, 0), -14, dict(up=(74, 60), lo=-62, gaze=(-34, -2), brow=(.022, 14), open=.020, round=1, wide=.5, smile=0), dict(head=(8, 0, 12))); colleague(2, (1.18, 1.45, 0), -20)
    spot((-3.0, -2.2, 2.35), (.2, .8, 1.25), 1300, 42, "#FFC98A", .5, .035); [box((1.3, .012, .075), mat("#e9dcc0", .6), V(-2.35, -1.60, 1.72 + .125 * i) , (0, 0, math.atan2(-2.35 + 3.0, 1) * -1), bev=0) for i in range(9)]   # low sun through a blind
    area((-1.5, -2.8, 2.0), (.1, 0, 1.3), 66, .8, "#ffe6c4"); area((1.5, 1.2, 2.3), (0, 0, 1.4), 75, .5, "#ff7f3a"); area((-1.6, .3, 1.7), (0, -.1, 1.2), 34, .4, "#3fd6e0"); area((2.2, -2.4, 1.0), (0, 0, .9), 12, 1.4, "#8fb0ff"); area((0, .6, 2.9), (0, 2.5, 1.9), 42, 1.4, "#fff0d8")
    area((-.3, -1.5, 2.9), (.05, -.1, 1.8), 8, .4, "#fff1c8", spread=40)
    camera((0, -4.7, 1.02), (0, 0, 1.105), 78, focus=(0, -.3, 1.2), fstop=3.2); return 1080, 1920, dict(caption=dict(words="forty seconds", hot="forty", y=1058, cx=560))


BG = "#79b8a6"
def studio(z=1.1, w=1.9): cyc(BG, 1.8); ambient("#c0a890", .30); area((-1.7, -3.0, 2.6), (.15, 0, z), 150, 1.2, "#fff0dc"); area((1.6, .9, 1.9), (0, 0, z), 55, .6, "#ff8a5a"); area((-1.5, 1.0, 1.4), (0, 0, z), 45, .6, "#46d0e8"); area((1.8, -2.4, .9), (0, 0, z * .7), 11, 1.6, "#a8c8ff")
def face(): studio(1.36); donna(turn=-10, face=dict(up=54, lo=-46, gaze=(6, 5), smile=.10, skew=.10), hh=.0020); camera((-.05, -3.2, 1.42), (0, 0, 1.46), 125); return 1080, 1080, {}
def front(clear=False):
    if clear: ambient("#ffffff", 1)
    else: studio()
    donna(); camera((0, -6.0, 1.0), (0, 0, .97), 98); return 540, 960, dict(clear=clear, samples=4) if clear else {}
def side(): studio(); donna(turn=-90); camera((0, -6.0, 1.0), (0, 0, .97), 98); return 540, 960, {}
def feel(n):
    studio(1.36)
    if n == 1: donna(turn=8, face=dict(up=60, lo=-34, gaze=(-8, 4), open=.052, smile=.42, teeth=True, tongue=True, brow=(.007, -3)), pose=dict(head=(-6, 0, -4)))
    if n == 2: donna(turn=-6, face=dict(up=30, lo=-26, gaze=(12, 0), brow=(-.010, -14), smile=-.10, wide=.85), pose=dict(head=(8, 0, 0)))
    if n == 3: donna(turn=3, face=dict(up=40, lo=-46, tilt=12, gaze=(0, -3), brow=(.010, 20), smile=-.42, open=.004, wide=.80), pose=dict(head=(3, 0, 6)))
    camera((0, -3.2, 1.40), (0, 0, 1.385), 122); return 540, 540, {}
def friend():
    studio(1.3); donna((-.36, 0, 0), 8, face=dict(up=52, lo=-48, gaze=(20, 8), smile=-.06), pose=dict(head=(0, 6, 0))); raymond((.42, .12, 0), -10, dict(head=(4, 0, 5), hands=dict(R=((.33, -.24, 1.16), (1, .2, -.4), (.55, -.45, .7), (-.6, -.5, 0), "hold"), L=((-.14, -.36, 1.24), (-1, .1, -.6), (-.10, -.12, 1), (0, -1, -.1), "thumb"))), dict(up=22, lo=-38, tilt=10, gaze=(-18, -6), smile=.38, open=.012, teeth=True, brow=(.012, 14))); drip((.80, -.02, 0)); camera((0, -6.0, 1.10), (.06, 0, 1.06), 98); return 1090, 960, {}


if __name__ == "__main__": run(dict(frame=frame_, face=face, front=front, side=side, friend=friend, feel1=lambda: feel(1), feel2=lambda: feel(2), feel3=lambda: feel(3), clear=lambda: front(True)), "B")
