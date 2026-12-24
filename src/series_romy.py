"""Romy, who lies on her resume and starts a new job every time: figure, the operating room and her pictures. python src/series_romy.py --out DIR"""
from series_people import *

SKIN, BLUE, LINING, HAIR, TAG = "#C98F62", "#2347D9", "#C9CED6", "#17141A", "#FF5A1F"
ROMY = dict(w=.27, h=.345, d=.285, skin=SKIN, jaw=.88, jaw_z=-.44, jaw_h=.56, chin=.36, cheek=.34, nose=(.0215, .046, -.16), bump=.60, nose_w=1.0, eye=(.44, .08, .0365), lip="#7B1E3A", lip_t=.0088, mouth=(-.55, .086), ear=.055, neck=(.040, .10), brow=("#0f0c10", .0088, 1.12), brow_z=1.36, flat=True,
            liner=.0042, shadow="#a2653f", iris="#3B2317", pupil=.36, ring=.62, hc=1.53, sh=(.345, 1.235, .060), chest=(.27, .12), belly=(.25, .12), hip=(.115, .80), arm=(.265, .25), armr=(.040, .036, .027), hand=.165, leg=(.070, .048, .036), stubble="#4a3530", stubble_r=1.32, feet=.085, foot=.255, top=BLUE, sleeve=.47, sleeve_r=(.080, .074), cuff=LINING, bottom="#1C1C22", shoe="#C9CED6", sole="#ffffff", cloth=.50, seed=6, nail="#7B1E3A")
FLICK = (20, 2)   # to her own left, a quarter of a second before every lie


def bob(r):   # hard and blunt: under the jaw on one side, at the top of the ear on the other, slanted fringe
    H = Clay(HAIR); b = r["base"]; low = free(lambda P: -(P[:, 2] - (-.070 + .80 * P[:, 0])) * .78, [-9] * 3, [9] * 3); top = free(lambda P: b.field(P) - .030 - .010 * np.clip(-P[:, 2] * 8, 0, 1), (-.3, -.3, -.3), (.3, .3, .3))
    side = rbox((-.137, .010, -.065), (.034, .118, .150), .016, (0, .05, 0)); vol = free(lambda P: smin(top.f(P), side.f(P), .03)[0], (-.25, -.25, -.25), (.25, .25, .25)); H.add(both(vol, low))
    H.cut(free(lambda P: np.max([P[:, 2] - (.110 + .27 * P[:, 0]), P[:, 1] + .030 + .10 * np.abs(P[:, 0]), np.abs(P[:, 0] - .012) - .128], 0), (-.2, -.4, -.4), (.2, 0, .2)), k=.003); H.cut(free(lambda P: b.field(P) + .004, (-.3,) * 3, (.3,) * 3), k=.001)
    H.bump(lambda P: .0013 * np.sin(np.arctan2(P[:, 0], P[:, 1] + .02) * 64 + 2 * wob(P * (1, 1, .15), .03, 2)) + .0008 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 150)); H.tint(free(lambda P: .55 - wob(P * (1, 1, .08), .011, 7), [-9] * 3, [9] * 3), "#3a3350", .5, .6)
    H.mesh(mat(None, .30, coat=.45, spec=.7), .0023, r["head"], "hair")


def jacket(T, s, Z):
    T.add(rbox(Z((0, .010, 1.225)), (.420, .135, .058), .026)).add(rbox(Z((0, .010, 1.02)), (.285, .135, .245), .045, (0, 0, 0), -.12), k=.045); T.cut(half(Z((0, 0, .785)), (0, 0, -1)), LINING, .004)
    T.cut(free(lambda P: np.max([np.abs(P[:, 0]) - (.030 + .20 * np.abs(P[:, 2] - Z((0, 0, .985))[2]) ** 1.05), P[:, 1] + .02], 0) * .9, (-.2, -.4, -.4), (.2, 0, .8)), LINING, .006); T.cut(ell(Z((0, .02, 1.30)), (.095, .085, .055)), LINING, .01)


def romy(at=(0, 0, 0), turn=0, pose=None, face=None, h=.0036, tag=True, glove=None, size=1.0, hh=.0023):
    def dress(r):
        Z, up, b = r["Z"], r["up"], r["torso"]; bob(r); f = lambda x, z: b.front(x, np.asarray(z) - .80); T = Clay("#F7F7F2"); T.add(ell(Z((0, .012, 1.12)), (.150, .098, .20))).add(ell(Z((0, .010, .90)), (.140, .102, .20)), k=.08).add(cap(Z((-.075, .012, 1.215)), Z((.075, .012, 1.215)), .058), k=.05); T.add(ring(Z((0, .008, 1.290)), .052, .008, (-.15, 0, 0)), k=.006); T.cut(half(Z((0, 0, .80)), (0, 0, -1)), k=.01)
        T.bump(lambda P: .0045 * wob(P * (1, 1, .4), .05, 9) * np.clip((Z((0, 0, 1.20))[2] - P[:, 2]) * 8, 0, 1) * np.clip((P[:, 2] - Z((0, 0, .82))[2]) * 12, 0, 1)).mesh(mat(None, .7, feel="cloth"), .0035, up, "tshirt"); m = mat(None, .50, feel="cloth"); L = Clay(BLUE)
        for q in (-1, 1):   # wide lapels with a notch, flaps, buttons
            up_ = lambda *k: [(q * x, z - .80) for x, z in k]; lay(L, b, patch(b, up_((.034, .985), (.052, 1.09), (.088, 1.20), (.092, 1.27), (.150, 1.27), (.190, 1.215), (.158, 1.185), (.205, 1.165)), .009, .002)); lay(L, b, patch(b, up_((.13, .92), (.26, .92), (.255, .878), (.135, .878)), .010, .003))
            N_ = Clay("#1a37ab"); lay(N_, b, patch(b, up_((.150, 1.183), (.189, 1.209), (.191, 1.204), (.152, 1.178)), .0098)); N_.mesh(m, .002, up, "notch")
        L.add(rbox((.215, float(f(.215, 1.12)) - .001, .318), (.040, .006, .011), .005, (0, -.10, 0)), k=.002); L.mesh(m, .0026, up, "lapels"); [cyl(.013, .007, mat("#101b56", .25, coat=.8), (.062, float(f(.075, z)) - .008, z - .80), (PI / 2, 0, 0), up) for z in (.955, .865)]
        lathe([(.0125 + .0022 * math.cos(t), .0022 * math.sin(t)) for t in np.linspace(0, 2 * PI, 9)], mat("#e9edf5", .15, metal=1), (.137, .004, -.070), (0, PI / 2, .3), r["head"], 24)
        if tag:   # the price tag she is going to return the jacket with
            p = r["elbow"]["R"] + (V(r["wrist"]["R"]) - r["elbow"]["R"]) * .02; p = p + V(-.022, -.045, -.055); e = p + V(-.004, -.014, -.072); tubes([(bez([p, (p + e) / 2 + (.010, 0, 0), e], 8), .0030, "#ffffff")], mat("#ffffff", .7), 8, up); k = empty(e, (.04, .05, r.get("tag_turn", 0)), up); C = Clay(TAG).add(rbox((0, 0, -.125), (.090, .0045, .130), .004)); [C.cut(both(half((q * .058, 0, .005), (q * .8, 0, .6)), half((0, 0, -.04), (0, 0, 1))), k=.001) for q in (-1, 1)]; C.cut(cap((0, -.05, -.026), (0, .05, -.026), .012), k=.001); C.tint(free(lambda P: np.abs(np.hypot(P[:, 0], P[:, 2] + .026) - .017) - .004, [-9] * 3, [9] * 3), "#f7f5ee", .001)
            C.mesh(mat(None, .5, feel="paper", coat=.2), .0022, k, "tag"); ink = mat("#14101a", .6); text("89.99", .062, ink, (0, -.0062, -.110), parent=k); box((.10, .002, .004), ink, (0, -.0055, -.152), parent=k, bev=0); text("FINAL SALE", .0215, ink, (0, -.0062, -.180), parent=k, font="Inter-Bold.otf"); [box((.0035 if i % 3 else .006, .002, .034), ink, (-.055 + .0082 * i, -.0055, -.222), parent=k, bev=0) for i in range(14)]
    base = dict(hands=dict(L=((-.435, -.05, .80), (-1, .5, 0), (-.05, -.15, -1), (.9, -.3, 0), "relax"), R=((.545, -.26, 1.10), (.55, .35, -1), (.55, -.45, .35), (-.2, -.3, 1), "relax")), lean=(4, 0, 0), head=(-3, 0, 0)); s = {**ROMY, **({"glove": glove, "nail": None} if glove else {})}
    return human(s, {**base, **(pose or {}), "hands": {**base["hands"], **(pose or {}).get("hands", {})}}, {**dict(up=42, lo=-34, gaze=(0, 0), brow=(0, -3), smile=.14), **(face or {})}, at, turn, h, torso=jacket, extra=dress, size=size, hh=hh)


# ---------------------------------------------------------------- others
def short_hair(c, d=.024, wave=.005, line=0.0):
    def f(r):
        b = r["s"]["d"] / 2; H = Clay(c); shell_hair(H, r["base"], r["s"], d, both(free(lambda P: -(P[:, 2] * .75 + P[:, 1] + b * .30 - .45 * np.abs(P[:, 0]) + line), [-9] * 3, [9] * 3), half((0, 0, -.09), (0, .3, 1))), c); H.add(ell((.02, -b * .62, r["s"]["h"] * .47), (.085, .055, .030), (0, .25, .2)), k=.02); H.bump(lambda P: wave * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 24 + P[:, 2] * 45)); H.mesh(mat(None, .42, feel="hair", coat=.15), .003, r["head"], "hair")
    return f


def hugo(at, turn=0, pose=None, face=None, h=.0042):
    sp = dict(w=.265, h=.34, d=.28, skin="#dba888", jaw=.80, chin=.32, nose=(.024, .058, -.14), eye=(.44, .12, .036), brow=("#a8622c", .0085, 1.05), iris="#4f86a8", ear=.075, lip="#b9685c", hc=1.55, sh=(.150, 1.27, .050), chest=(.145, .10), belly=(.135, .10), hip=(.125, .82), arm=(.27, .25), armr=(.043, .037, .029), neck=(.042, .10), top="#fbfbf6", bottom="#5a6377", shoe="#7a4a2c", sole="#3a2618", seed=8, blush="#e0705a")
    def ex(r):
        short_hair("#b4682e", .024, .005)(r); Z, up = r["Z"], r["up"]; collar(up, Z((0, 0, 1.335))[2], .054, "#fbfbf6"); tie(up, r["torso"], Z((0, 0, 1.30))[2], Z((0, 0, .93))[2], "#3BAA5C", .032, .018, "#2a8446"); b = r["base"]; B = Clay("#f6f1e4"); band = lambda a, z, w, g=.031: both(free(lambda P: np.abs(b.field(P) - g) - .004, (-.3,) * 3, (.3,) * 3), free(lambda P: np.abs(P[:, 2] - z - a * P[:, 0]) - w, [-9] * 3, [9] * 3))
        for a, z, g in ((.18, .102, .028), (-.08, .112, .031), (.10, .128, .033)): B.add(band(a, z, .017, g), k=.002)
        B.tint(ell((.085, -.13, .115), (.024, .06, .017)), "#ff9e9a", .02, .0); B.mesh(mat(None, .9, feel="knit", scale=3), .003, r["head"], "bandage"); P = Clay("#efc79a"); [P.add(path([V(.070 + d_, float(b.front(.070 + d_, -.055 + e_)) - .001, -.055 + e_), V(.070 - d_, float(b.front(.070 - d_, -.055 - e_)) - .001, -.055 - e_)], .0085), k=.001) for d_, e_ in ((.022, .012), (.020, -.014))]; P.mesh(mat(None, .7, feel="paper"), .002, r["head"], "plaster")
        W = Clay("#f6f1e4"); w, e = r["wrist"]["L"], r["elbow"]["L"]; [W.add(ring(lerp(w, e, t), .040 + .002 * (i % 2), .012, frame(x=np.cross(e - w, (.1, 1, .1 * (-1) ** i)), z=e - w + V(0, .04 * (-1) ** i, .02))), k=.004) for i, t in enumerate(np.linspace(-.05, .75, 9))]; W.mesh(mat(None, .9, feel="knit", scale=3), .003, up, "cast"); tubes([(bez([lerp(w, e, .2) + (0, -.01, .03), Z((-.02, -.13, 1.22)), Z((.055, -.03, 1.34))], 12), .012, "#3a6ea8"), (bez([lerp(w, e, .75) + (0, -.02, .03), Z((-.10, -.12, 1.22)), Z((-.055, -.03, 1.34))], 12), .012, "#3a6ea8")], mat(None, .8, feel="cloth"), 8, up)
    return human(sp, pose, face, at, turn, h, extra=ex)


def bucket(loc, e=(0, 0, 0), c="#f2b81f", s=1.0):
    k = empty(loc, e, size=s); lathe([(1e-3, 0), (.095, 0), (.125, .22), (.133, .225), (.133, .212), (.120, .212), (.090, .01), (1e-3, .01)], mat(c, .35, coat=.4), parent=k); tubes([(np.array([(.130 * math.cos(t), 0, .20 + .16 * math.sin(t)) for t in np.linspace(0, PI, 16)]), .0042, "#fff")], mat("#c9ced6", .2, metal=1), 8, k); return k


def nurse(at, turn=0):
    sp = dict(w=.29, h=.33, d=.29, skin="#7a4a30", jaw=.90, nose=(.024, .040, -.14), eye=(.43, .12, .037), brow=("#1c1210", .0085, 1), lip="#5c2c26", iris="#2e6b52", hc=1.46, sh=(.185, 1.20, .062), chest=(.18, .13), belly=(.18, .14), hip=(.17, .78), top="#ff8f6b", bottom="#ff8f6b", sleeve=.42, armr=(.054, .046, .034), glove="#cfe8ff", seed=5)
    def ex(r):
        b, he = r["base"], r["head"]; C = Clay("#ff8f6b"); g = free(lambda P: -(P[:, 2] * .85 + P[:, 1] * .75 - .02 - .16 * np.abs(P[:, 0]) + .02), [-9] * 3, [9] * 3); C.add(both(free(lambda P: b.field(P) - .026 - .010 * np.clip(P[:, 2] * 9, 0, 1), (-.3,) * 3, (.3,) * 3), g)); C.bump(lambda P: .0035 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 20 + 3 * wob(P, .05, 1))); C.mesh(mat(None, .8, feel="cloth"), .0035, he, "cap")
        M = Clay("#bfe6ea"); M.add(both(free(lambda P: np.abs(b.field(P) - .013) - .0035, (-.3,) * 3, (.3,) * 3), rbox((0, -.14, -.075), (.092, .10, .058), .02))); M.bump(lambda P: .0022 * np.sin(P[:, 2] * 330)); M.mesh(mat(None, .8, feel="cloth"), .003, he, "mask"); tubes([(np.array([(q * .088, float(b.front(q * .088, z)) - .010, z), (q * .148, .0, -.01)]), .003, "#ffffff") for q in (-1, 1) for z in (-.04, -.11)], mat(None, .8), 6, he); Clay("#ffffff").add(path([r["Z"]((-.08, -.125, 1.19)), r["Z"]((0, -.150, 1.06)), r["Z"]((.08, -.125, 1.19))], .008), k=0).mesh(mat(None, .7), .003, r["up"], "neckline")
    n = human(sp, dict(hands=dict(L=((-.13, -.36, 1.10), (-1, .2, -.4), (.35, -.75, .1), (.1, .1, 1), "flat"), R=((.13, -.36, 1.10), (1, .2, -.4), (-.35, -.75, .1), (-.1, .1, 1), "flat"))), dict(up=66, lo=-52, gaze=(-24, 2), brow=(.012, 12)), at, turn, .006, extra=ex, hh=.0035)
    t = empty((0, -.46, 1.125), parent=n["root"]); st = mat("#c9ced6", .22, metal=1); box((.44, .27, .012), st, parent=t, bev=.005); [box((.44, .010, .022), st, (0, q * .135, .008), parent=t, bev=.004) for q in (-1, 1)]; flower((-.12, .02, .0), t, (.25, -.22, 0), .9); flower((-.05, .04, .0), t, (.2, .10, 0), .8, "#ffd23c", "#ff8a3a"); flower((-.088, -.118, .098), n["head"], (1.15, 0, -.30), .85, stem=.012); return n


def flower(loc, parent=None, e=(0, 0, 0), s=1.0, c="#fff7ea", mid="#f0a92e", stem=.26):
    k = empty(loc, e, parent, s); tubes([(bez([(0, 0, 0), (.006, 0, stem * .5), (0, 0, stem)], 8), .0045, "#3d9a4a")], mat(None, .5), 8, k); [ball((.030, .013, .006), mat(c, .5, sss=.2), (math.cos(a) * .034, math.sin(a) * .034, stem + .006), (0, -.25, a), k, 16) for a in np.arange(9) * 2 * PI / 9]; ball((.017, .017, .010), mat(mid, .6), (0, 0, stem + .010), parent=k, n=20); ball((.012, .026, .004), mat("#3d9a4a", .5), (.018, 0, stem * .5), (0, -.6, 0), k, 16); return k


def patient(at):   # asleep, a sleeping mask on, perfectly happy
    sp = dict(w=.30, h=.33, d=.30, skin="#d99a74", jaw=.94, chin=.42, nose=(.032, .046, -.14), nose_w=1.1, ear=.070, brow=("#8b8078", .010, 1.05), lip="#b56a5c", age=1.0, stubble=None, mouth=(-.55, .09)); k = empty(at); hd = empty((.36, 0, .175), (0, 0, 0), k); hd.rotation_euler = Matrix(frame(x=(-.28, -.96, 0), z=(.94, -.27, .20))).to_euler()
    H, b, s = head(sp, dict(up=-14, lo=-9, smile=.42, brow=(.006, 6)), hd, .0030); C = Clay("#8b8078"); shell_hair(C, b, s, .012, both(free(lambda P: -(P[:, 2] * .75 + P[:, 1] + .05 - .45 * np.abs(P[:, 0])), [-9] * 3, [9] * 3), free(lambda P: .135 - np.linalg.norm(P - (0, .0, .19), axis=1), [-9] * 3, [9] * 3), half((0, 0, -.09), (0, .3, 1))), "#8b8078"); C.bump(lambda P: .003 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 30)); C.mesh(mat(None, .5, feel="hair"), .0035, H, "hair")
    P = Clay("#fdfdf8").add(rbox((.44, .02, .045), (.21, .27, .060), .055)); P.cut(ell((.42, 0, .19), (.17, .20, .10)), k=.05); folds(P, .006, .08, 3).mesh(mat(None, .8, feel="cloth"), .005, k, "pillow"); D = Clay("#e9a9d2"); D.add(rbox((-.52, .0, .055), (.70, .30, .10), .07)).add(ell((-.05, 0, .10), (.22, .24, .13)), k=.10).add(rbox((-.42, -.31, -.22), (.80, .035, .34), .03), k=.05); folds(D, .010, .13, 11).mesh(mat(None, .75, feel="cloth"), .006, k, "drape")
    G = Clay("#bfe3f2").add(cap((.10, -.16, .14), (.10, .16, .14), .085), k=.03); folds(G, .005, .07, 2).mesh(mat(None, .8, feel="cloth"), .005, k, "gown"); return k


def theatre():
    box((9, .1, 4.2), tiles("#2f9189", "#2a877f", .22, "#1d625e", .25, False, .008), (0, 2.3, 2.1)); box((9, .04, .10), mat("#e8623c", .4), (0, 2.24, 1.30)); box((9, 9, .02), tiles("#efe2cc", "#e4d2b6", .5, "#c8ad8c", .2, True, .006), (0, 0, -.01)); st = mat("#c9ced6", .24, metal=1)
    n = 160; x = np.linspace(1.02, 2.4, n); y = 1.75 + .055 * np.sin(x * 34) + .02 * np.sin(x * 61); v = np.concatenate([np.stack([x, y, 0 * x + z], 1) for z in (.15, 2.35)]); i = np.arange(n - 1); mesh("curtain", v, np.stack([i, i + 1, i + n + 1, i + n], 1), mat("#ee7a55", .7, feel="cloth")); box((1.7, .03, .03), st, (1.7, 1.75, 2.38))
    # the big lamp over the table
    for (x, y, z, r_, e) in ((-.40, .46, 1.99, .27, (-.62, -.12, 0)), ):
        k = empty((x, y, z), e); lathe([(1e-3, .10), (r_ * .5, .10), (r_, .02), (r_, -.015), (r_ * .95, -.02), (1e-3, -.02)], mat("#f7f7f2", .3, coat=.5), parent=k); lathe([(r_ * 1.0, .012), (r_ * 1.03, .0), (r_ * 1.0, -.012)], mat("#2a9d9a", .3), parent=k)
        for a in list(np.arange(6) * PI / 3) + [None]: p = (0, 0, -.022) if a is None else (r_ * .60 * math.cos(a), r_ * .60 * math.sin(a), -.022); cyl(r_ * .22, .004, glowing("#fff6dc", 9), p, (PI, 0, 0), k, n=32); lathe([(r_ * .22, 0), (r_ * .255, 0), (r_ * .255, -.010), (r_ * .22, -.010)], st, p, parent=k)
        tubes([(bez([(x, y + .02, z + .10), (x - .05, y + .1, z + .35), (x - .1, y + .2, z + 1.4)], 8), .026, "#ffffff")], mat("#f7f7f2", .3), 12)
    # heart monitor
    k = empty((-.78, 1.35, .98), (0, 0, .22)); box((.52, .16, .40), mat("#f3efe6", .4, coat=.3), (0, 0, .2), parent=k, bev=.03); box((.44, .012, .30), mat("#0c1c20", .15, coat=1), (0, -.080, .215), parent=k, bev=.01); w = [(-.20, 0), (-.13, 0), (-.11, .02), (-.09, 0), (-.07, 0), (-.05, .09), (-.025, -.05), (0, 0), (.05, 0), (.07, .02), (.09, 0), (.11, .09), (.135, -.05), (.155, 0), (.20, 0)]
    tubes([(np.array([(a, -.090, .245 + b) for a, b in w]), .0050, "#fff")], glowing("#59ff9e", 5), 6, k); tubes([(np.array([(a, -.090, .125 + .018 * math.sin(a * 60)) for a in np.linspace(-.20, .20, 40)]), .0038, "#fff")], glowing("#ffd23c", 4), 6, k); cyl(.02, 1.12, st, (0, 0, -1.12), parent=k); [ball(.014, mat(c, .4), (.10 + .035 * i, -.082, .035), parent=k, n=16) for i, c in enumerate(("#e8463c", "#f2b81f", "#3BAA5C"))]
    # cupboard with a coffee machine on it
    box((.85, .42, .90), mat("#f7efe0", .45, coat=.2), (.62, 2.02, .45), bev=.015); [box((.38, .015, .36), mat("#fdf8ec", .4, coat=.3), (.62 + q * .205, 1.805, .30 + .42 * j), bev=.01) for q in (-1, 1) for j in (0, 1)]; [ball((.05, .05, .07), mat(c, .2, coat=1), (.36 + .13 * i, 1.95, .97), n=24) for i, c in enumerate(("#ff8a5a", "#59b8d8", "#f2d25a", "#9a6bd0"))]
    sign("QUIET PLEASE", .94, .165, "#c93a28", "#ffffff", (.30, 2.23, 2.12), size=.108, thick=.03); sign("SURGEON SLEEPING", .94, .20, "#fbf7ec", "#17130e", (.30, 2.23, 1.935), size=.088, thick=.03)


def frame_():
    ambient("#5f8fa8", .26); theatre(); patient((.03, -.70, .52)); box((2.1, .62, .10), mat("#d9dee4", .3, metal=.6), (-.2, -.70, .44), bev=.03)
    romy((-.145, -.04, 0), 0, dict(lean=(4, 0, 0), head=(-2, 0, 5), hands=dict(L=((-.32, -.33, 1.41), (-1, .5, -.55), (.02, .05, 1), (.35, .95, 0), "open"), R=((.330, -.33, 1.41), (1, .5, -.55), (.02, .02, 1), (-.35, .95, 0), "open"))), dict(up=(62, 62), lo=-46, gaze=(23, -1), brow=((.013, .016), (13, 15)), open=.024, smile=.16, teeth="both", wide=1.42), glove="#ffb0c8", h=.0034)
    nurse((.60, .62, 0), -16)
    area((-1.5, -2.2, 2.6), (-.1, 0, 1.35), 85, .7, "#fff1dc"); spot((-.42, .40, 1.96), (.1, -.6, .7), 45, 80, "#fff3d8", .8, .2); area((1.5, .9, 2.1), (0, 0, 1.4), 60, .5, "#ff7a4a"); area((-1.5, .8, 1.7), (0, 0, 1.3), 60, .5, "#59d8ff"); area((2.0, -2.2, 1.2), (0, 0, 1.1), 12, 1.4, "#a8c8ff"); area((.3, .9, 3.0), (.3, 2.3, 1.7), 34, 1.0, "#fff0d8"); area((.2, -.9, 2.4), (.7, .85, 1.3), 16, .5, "#ffe9d0")
    camera((.0, -4.6, 1.30), (0, 0, 1.215), 80, focus=(0, -.2, 1.4), fstop=3.2); return 1080, 1920, dict(caption=dict(words="nobody checked", hot="nobody", y=1010, size=100, cx=500))


BG = "#e48fa6"
def studio(z=1.15): cyc(BG, 1.8); ambient("#c0a890", .32); area((-1.7, -3.0, 2.6), (.15, 0, z), 140, 1.2, "#fff0dc"); area((1.6, .9, 1.9), (0, 0, z), 60, .6, "#ff7a5a"); area((-1.5, 1.0, 1.5), (0, 0, z), 55, .6, "#5ad8f0"); area((1.8, -2.4, 1.0), (0, 0, z * .7), 12, 1.6, "#c8d8ff")
def face(): studio(1.5); romy(turn=-8, face=dict(up=52, lo=-40, gaze=(20, 0), brow=((.006, .012), (6, 8)), open=.016, smile=.26, teeth="both", wide=1.25), hh=.0019); camera((-.03, -3.0, 1.56), (-.01, -.02, 1.535), 172); return 1080, 1080, {}
def front(clear=False):
    if clear: ambient("#ffffff", 1)
    else: studio()
    romy(); camera((0, -6.0, 1.0), (.05, 0, .88), 94); return 540, 960, dict(clear=clear, samples=4) if clear else {}
def side(): studio(); romy(turn=-90); camera((0, -6.0, 1.0), (0, 0, .88), 94); return 540, 960, {}
def feel(n):
    studio(1.5)
    if n == 1: romy(turn=8, face=dict(up=38, lo=-24, gaze=(-8, 0), open=.016, smile=.46, teeth=True, wide=1.25, brow=((.004, .012), (-4, 4))), pose=dict(head=(-3, 4, 0)))
    if n == 2: romy(turn=0, face=dict(up=66, lo=-58, gaze=(0, 0), brow=(.018, 16), open=.040, round=1, wide=.62, smile=0), pose=dict(head=(6, 0, 0), lean=(-4, 0, 0)))
    if n == 3: romy(turn=-14, face=dict(up=(20, 26), lo=-26, gaze=(16, 2), brow=((-.007, .010), (-10, -4)), smile=-.05, skew=.22, wide=.85), pose=dict(head=(2, -5, 0)))
    camera((0, -3.0, 1.52), (0, 0, 1.485), 125); return 540, 540, {}
def friend():
    studio(1.3); romy((-.40, 0, 0), 14, dict(head=(0, 0, 8)), dict(up=50, lo=-40, gaze=(16, -16), brow=(.010, 12), open=.012, smile=-.10, teeth="both", wide=1.0)); hugo((.50, -.02, 0), -12, dict(head=(3, 0, 6), hands=dict(L=((.02, -.22, 1.08), (-1, .1, -.7), (.95, -.25, .15), (0, 1, 0), "relax"), R=((.16, -.44, 1.06), (.7, .3, -1), (-.55, -.75, -.1), (0, 0, -1), "fist"))), dict(up=24, lo=-36, tilt=10, gaze=(-16, -4), smile=.42, brow=(.010, 14))); bucket((.50 + .02, -.60, .74)); camera((0, -6.0, 1.25), (.05, 0, 1.18), 118); return 1090, 960, {}


if __name__ == "__main__": run(dict(frame=frame_, face=face, front=front, side=side, friend=friend, feel1=lambda: feel(1), feel2=lambda: feel(2), feel3=lambda: feel(3), clear=lambda: front(True)), "C")
