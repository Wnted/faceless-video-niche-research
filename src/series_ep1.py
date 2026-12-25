"""Craig, part one. Every shot of the script as a function of its length; the numbers in LENGTH are the script's and are re-timed to the real voice."""
from series_film import *
from series_donna import cap_hair

LENGTH = dict(s1=.8, s2=1.4, s3=1.1, s4=2.0, talk=2.6, faces=3.0)
WORDS = [(0, "Craig's a"), (.36, "lobster", "lobster"), (.8, "some guy's"), (1.28, "just picked"), (1.72, "just picked him"), (2.2, "for", None, None, 1490), (2.36, "for fucking", None, "fucking", 1490), (2.86, "dinner", "dinner", None, 1490), (3.3, "and he thinks", None, None, 1440), (4.0, "he got", None, None, 1440), (4.32, "the job", "job", None, 1440), (5.05, "")]
MUSTARD = "#C98A1E"
FACEUP = dict(L=((-.150, -.050, .165), (-.16, -.05, 1)), R=((.146, -.050, .085), (.16, -.05, 1)))


def film_mat():   # a bubble under water: clear in the middle, bright at the rim. No real refraction, which costs time and disappears in front of a face
    N = Nodes("bubble"); f = N.math("ADD", N.math("POWER", N.n("LayerWeight", {"Blend": .5}).outputs["Facing"], 2.2), .05); g = N.n("AddShader", {0: N.n("Emission", {"Color": (*col("#bff5ea"), 1), "Strength": .55}).outputs[0], 1: N.n("BsdfGlossy", {"Roughness": .06}).outputs[0]}); return N.done(N.n("MixShader", {0: f, 1: N.n("BsdfTransparent").outputs[0], 2: g.outputs[0]}))
class Bubbles:   # rise, wobble and grow a little, each at its own speed, and start again below
    def __init__(s, n=30, seed=8, x=(.13, .30), y=(.0, .24), top=.70):
        r = np.random.RandomState(seed); g = film_mat(); s.top = top; s.b = [(ball(1.0, g, n=16), r.uniform(.0022, .0065), r.choice((-1, 1)) * r.uniform(*x), r.uniform(*y), r.uniform(0, top), r.uniform(.10, .20), r.uniform(0, 6.3)) for _ in range(n)]
    def apply(s, t):
        for o, r, x, y, z, v, p in s.b: h = (z + v * t) % s.top; q = r * (.8 + .5 * h / s.top); o.location = (x + .006 * math.sin(7 * t + p + h * 20), y, h); o.scale = (q * (1 + .12 * math.sin(16 * t + p)), q, q * (1 - .12 * math.sin(16 * t + p)))
class Sway:   # plants, water light
    def __init__(s, obs, lights=()): s.v = [Skin(o) for o in obs]; s.l = [(o, o.rotation_euler.copy()) for o in lights]
    def apply(s, t):
        for i, k in enumerate(s.v): h = np.maximum(k.v[:, 2] - .02, 0); k.set(k.v + np.stack([.30 * h * math.sin(1.9 * t + i) * (.4 + h * 3) + .10 * h * np.sin(5 * t + 14 * k.v[:, 2] + i), .14 * h * math.cos(1.5 * t + i), 0 * h], 1))
        for i, (o, e) in enumerate(s.l): o.rotation_euler = (e[0] + .05 * math.sin(1.1 * t + i), e[1] + .05 * math.cos(.9 * t), e[2] + .22 * t)
class Move:   # one thing on a path: f(t) -> (place, turn, size) or any of them None
    def __init__(s, o, f): s.o, s.f = o, f
    def apply(s, t):
        l, e, z = s.f(t)
        if l is not None: s.o.location = l
        if e is not None: s.o.rotation_euler = e
        if z is not None: s.o.scale = z if hasattr(z, "__len__") else (z,) * 3


def aquarium(wide=.80, n=5200, plants=True, front=-.50, sides=True):
    x = wide - .02; pebbles(n, (-x + .18, x - .18) if wide <= .8 else (-x, x), (front, .42), cs=("#6f6a60", "#4d4f50", "#8b8171", "#39434a", "#a3957c")); box((2 * wide + .1, .75 - front + .2, .05), mat("#5d5344", .8), (0, (.55 + front) / 2 - .05, -.028)); w = []
    if plants: castle((-.150, .27, 0), .66, "#9A6F72", .25); w = [weed((.200, .27, 0), 7, .22, ("#1b4a33", "#5f8f45"), seed=1), weed((-.245, .18, 0), 5, .16, ("#1b4a33", "#6d8a3c"), 4)]
    Clay("#8c9aa3").add(ell((.125, -.115, .012), (.034, .027, .018))).tint(free(lambda P: np.abs(np.hypot(P[:, 0] - .121, P[:, 1] + .122) - .014) - .0020, *anything), "#4a2a16", .001).mesh(mat(None, .4, coat=.3), .0015)
    for q in (-wide, wide) if sides else (): box((.03, .92, 1.0), mat("#0f2a2c", .3), (q, .05, .4))
    return w
def notice(x=.010, y=.16, z=.652, k=1.0):
    r = sign("NOBODY\nLEAVES HERE", .200 * k, .076 * k, "#d8bd88", "#1c1524", (x, y, z), (.06, -.05, 0), font="PermanentMarker.ttf", size=.034 * k, thick=.004, line=.80); [tubes([(np.array([(q * k, 0, .038 * k), (q * k * .9, 0, .15)]), .0013, "#e8e2d0")], mat(None, .6), parent=r) for q in (-.08, .08)]; return Move(r, lambda t: (None, (.06 + drift(t, 31, .02, .5), -.05 + drift(t, 32, .03, .4), 0), None))
def back_kitchen(steam_=True):
    st = kitchen(.6); box((.34, .34, .13), mat("#1b1d22", .4, metal=.6), (.36, 1.26, .075)); pot((.36, 1.26, .17), st, .20, .37); area((.75, .95, .75), (.36, 1.26, .45), 16, .3, "#ffd9b0"); have = set(bpy.data.objects)
    if steam_: steam((.36, 1.26, .54), 14, a=.18)
    S = [(o, V(o.location), i) for i, o in enumerate(o for o in bpy.data.objects if o not in have)]
    class St:
        def apply(s, t):
            for o, p, i in S: h = (p[2] - .60 + .16 * t) % .60; o.location = p * (1, 1, 0) + (.03 * math.sin(4 * h * 5 + i), 0, .60 + h); o.scale = (.09 * (1 + 2.0 * h),) * 3
    return St()
def haze(y=.47, w=4, top=.90, a=(1, 1)):   # the back of the tank: green water that hides the kitchen, so nothing behind him asks for attention
    N = Nodes("haze"); z = N.n("SeparateXYZ", {0: N.n("NewGeometry").outputs["Position"]}).outputs[2]; k = N.n("MapRange", {0: z, 1: 0.0, 2: top}, clamp=True).outputs[0]; c = N.n("Mix", {0: k, 6: (*col("#0b2523"), 1), 7: (*col("#2f6a5c"), 1)}, data_type="RGBA").outputs[2]
    m = N.done(N.n("MixShader", {0: N.n("MapRange", {0: k, 3: a[1], 4: a[0]}).outputs[0], 1: N.n("BsdfTransparent").outputs[0], 2: N.n("Emission", {"Color": c, "Strength": .55}).outputs[0]})); return mesh("haze", [(-w, y, -.6), (w, y, -.6), (w, y, 1.4), (-w, y, 1.4)], [(0, 1, 2, 3)], m, smooth=False)
def pointing(d, big, seed=0):   # the customer's hand, finger, ribbed cuff and sleeve. The fingertip is the middle; d = where the finger points
    e = empty(); d = unit(d); A = Clay("#d99f7c"); L = .120; q = -d * L * 1.02; hand(A, q, d, (-.25, .85, -.35), "point", 1, L, nail="#f2c9b4", k=.004); A.add(cap(q - d * .10, q + d * .01, .0215, .0195), k=.02).mesh(skin(), .0016, e)
    B = Clay(MUSTARD); f = frame(x=np.cross(d, (0, 1, .1)), z=d); u = q - d * .020; B.add(cap(u - d * .22, u - d * .030, .040, .029)); B.bump(lambda P: .0022 * np.sin(P @ d * 95 + 2 * np.sin(P[:, 0] * 40))); K = Clay("#A86F14"); K.add(cap(u - d * .034, u, .0275, .0265), k=.004)
    K.bump(lambda P: .0011 * np.sin(np.arctan2((P - u) @ f[:, 0], (P - u) @ f[:, 1]) * 24)); m = mat(None, .8, feel="cloth", scale=2); B.mesh(m, .0016, e); K.mesh(m, .0012, e); return e, big
def tank_light(front=1.0, back=True):
    r = ripples((-.25, -.55, 1.5), (0, 0, .25), 20); area((-.65, -1.1, .85), (0, 0, .36), 21 * front, .40, "#fff3e2"); area((.55, -1.0, .20), (0, 0, .30), 5 * front, .7, "#ffe0c8")
    if not back: return r
    area((.42, .46, .62), (0, 0, .34), 17, .24, "#ff8a3a"); area((-.45, .44, .55), (0, 0, .36), 6, .24, "#bfe6ff"); area((0, .5, .72), (0, .15, 0), 2.5, .8, "#3FA58A"); return r
def yv(at, h=.005, **k): return HumanRig(lambda p, f: yvonne((0, 0, 0), 0, p, f, h=h), at, **k)


def customer(p, f, h=.0036):
    """Small, soft and friendly: mustard cardigan with ribbed cuffs over a white shirt, thin side hair, round glasses."""
    sp = dict(w=.30, h=.315, d=.29, skin="#d9a27e", jaw=.94, jaw_z=-.36, jaw_h=.58, chin=.36, cheek=.36, nose=(.026, .042, -.12), nose_w=1.15, eye=(.38, .10, .032), brow=("#6b5440", .0068, 1.0), lip="#a85a50", mouth=(-.50, .100), hc=1.42, sh=(.165, 1.17, .066), chest=(.175, .135), belly=(.195, .165), hip=(.165, .80), arm=(.27, .27), armr=(.050, .042, .031), top=MUSTARD, bottom="#4a4a3e", shoe="#3a2a20", hand=.190, sleeve=1.0, cuff="#A86F14", iris="#4a5f7a", age=.5, nail="#f2c9b4", blush_a=.30, cloth=.78)
    def extra(r):
        cap_hair("#7a6248", d=.016, wave=.004, bald=.145)(r); b, Z = r["torso"], r["Z"]; z1, z0 = Z((0, 0, 1.15))[2], Z((0, 0, .94))[2]; k = mat(None, .7, feel="cloth"); W = Clay("#efece2"); W.add(free(lambda P: np.max([np.abs(b.field(P) - .003) - .003, P[:, 1] + .02, np.abs(P[:, 0]) - np.interp(P[:, 2], (z0, z1), (.002, .070)), z0 - P[:, 2], P[:, 2] - z1 - .05], 0), (-.12, -.3, z0 - .01), (.12, 0, z1 + .06))); W.mesh(k, .003, r["up"], "shirt front")
        R = Clay("#A86F14"); R.add(free(lambda P: np.max([np.abs(b.field(P) - .005) - .005, P[:, 1] + .02, np.abs(np.abs(P[:, 0]) - np.interp(P[:, 2], (z0 - .3, z0, z1), (.006, .006, .076))) - .011, P[:, 2] - z1 - .03], 0), (-.14, -.35, z0 - .25), (.14, 0, z1 + .04))); R.mesh(k, .003, r["up"], "ribbed edge")
        for i in range(3): z = z0 - .035 - .07 * i; ball((.010, .005, .010), mat("#6b4a1c", .3, coat=.6), (.004, float(b.front(0, z)) - .012, z), parent=r["up"], n=16)
        collar(r["up"], z1 + .035, .064, "#efece2", h=.045); s = r["s"]; e = s["eye"]; gl = mat("#5b3a22", .25, coat=.6); y = r["head"].children[0]["ey"] - e[2] * 1.75
        for q in (-1, 1): x, z = q * e[0] * s["w"] / 2, e[1] * s["h"] / 2; tubes([(np.array([(x + .039 * math.cos(a), y + .004 * math.cos(a * 2), z + .004 + .037 * math.sin(a)) for a in np.linspace(0, 2 * PI, 29)]), .0032, "#5b3a22"), (np.array([(x + q * .039, y, z), (q * s["w"] * .5, y + .10, z + .005), (q * s["w"] * .5, .0, z)]), .0028, "#5b3a22")], gl, 8, r["head"])
        tubes([(np.array([(-.019, y, e[1] * s["h"] / 2 + .006), (0, y - .004, e[1] * s["h"] / 2 + .011), (.019, y, e[1] * s["h"] / 2 + .006)]), .003, "#5b3a22")], gl, 8, r["head"])
    return human(sp, p, f, (0, 0, 0), 0, h, extra=extra)
def dining(y=-2.9, z=-.90):   # the guests' side, seen through the glass: green walls, white cloths, small lamps
    box((18, .1, 8), mat("#1f4a3a", .7, feel="paper"), (0, y, z + 3.7)); box((18, .06, .9), mat("#4a2a18", .4, coat=.3, feel="wood"), (0, y + .06, z + .45)); box((18, .09, .05), mat("#b98a4a", .3, metal=.7), (0, y + .08, z + .92)); box((18, 5, .04), mat("#3a2216", .35, coat=.3), (0, y + 2, z - .02))
    for i, (x, q) in enumerate(((-1.05, .55), (.95, .45), (-.10, .22))):
        cyl(.36, .03, mat("#f2ede2", .8, feel="cloth"), (x, y + .5 + q, z + .74)); cyl(.38, .30, mat("#e9e3d5", .8, feel="cloth"), (x, y + .5 + q, z + .45), r2=.36); cyl(.012, .16, mat("#f6ecd6", .5, sss=.3), (x, y + .5 + q, z + .77)); ball((.010, .010, .026), glowing("#ffb347", 26), (x, y + .5 + q, z + .96), n=12); point((x, y + .62 + q, z + 1.02), 3.5, "#ffb060", .04)
    for x in (-1.0, 0, 1.0): lathe([(.02, .16), (.05, .14), (.17, 0), (.165, 0), (.045, .13)], mat("#b98a4a", .3, metal=.8), (x, y + .75, z + 1.95)); ball(.05, glowing("#ffc27a", 12), (x, y + .75, z + 1.97), n=16); spot((x, y + .75, z + 1.95), (x, y + .6, z), 60, 110, "#ffbe7a", .8, .06)
    for x, w, c in ((-.72, .50, "#c9b27a"), (.62, .42, "#8fb0a0")): box((w, .03, w * 1.25), mat("#b98a4a", .35, metal=.6), (x, y + .07, z + 1.62)); box((w - .06, .035, w * 1.25 - .06), mat(c, .7, feel="paper"), (x, y + .075, z + 1.62), bev=0)


# ---------------------------------------------------------------- shots
def s1(T):   # his face, and a finger that comes down for him. All he feels is hope
    ambient("#2c5560", .22); w = aquarium(); haze(); water(.90, 2.4, 1.0, .15)
    c = CraigRig((-.020, 0, 0), seed=1); base = dict(face="calm", turn=2, lean=(2, 0, 0), stalks=((-.16, -.10, 1), (.16, -.10, 1)), gaze=(4, 4), claws=FACEUP, feel=(((.128, -.040, .004), (.156, -.030, .034), (.186, .0, .100), (.206, .030, .180), (.200, .06, .260)), ((.118, -.030, .010), (.160, -.010, .030), (.200, .030, .070), (.240, .070, .130), (.262, .10, .190))))
    c.act([(0, base), (.14, dict(gaze=((24, 20), (4, 20)), head=(-4, 0, 5), stalks=((-.08, -.22, 1), (.20, -.26, 1)))), (.24, dict(face="hope", stalks=((-.06, -.34, 1), (.16, -.36, 1)), reach=1.12)), (.56, dict(mouth=.42, curve=.55, head=(-7, 0, 6), lean=(-2, 0, 0)))], T)
    e, big = pointing((-.66, .16, -.76), 1.0); f = Move(e, lambda t: (V(lerp(.050, .022, sm((t + .15) / .85)), -.268, lerp(.585, .522, sm((t + .15) / .85))) + V(.002 * math.sin(9 * t), 0, .002 * math.sin(7 * t)), None, big))
    r = tank_light(); area((.10, -1.0, .95), (.10, -.27, .50), 7, .25, "#fff0dc")
    return dict(act=[c, f, Bubbles(14), Sway(w, [r])], cam=lambda t: ((.0, lerp(-1.50, -1.40, sm(t / T * .8 + .1)), .30), (.0, 0, lerp(.418, .424, t / T)), 71, 0), focus=(0, -.06, .42), fstop=2.2)


GLASS = -.262
def s2(T):   # from the side: him, the glass, the man. The fingertip lands right in front of his face
    ambient("#3a4a3c", .30); aquarium(1.2, 11000, False, -.24, False); dining(); area((-2.2, -1.4, 1.4), (-2.4, -2.9, .4), 60, 1.2, "#ffcf9a"); c = CraigRig((-.045, .0, 0), seed=2); flat_ = ((.090, .02, -.02), (.110, .10, .0), (.135, .19, .03), (.150, .27, .05), (.160, .34, .05)); low = dict(L=((-.170, .030, .120), (-.55, .10, .6)), R=((.128, .070, .090), (.35, .55, .35)))
    c.act([(0, dict(face="hope", turn=54, claws=low, stalks=((-.16, -.20, 1), (.16, -.20, 1)), gaze=(0, 6), feel=(flat_, flat_), mouth=.1)), (.30, dict(face="joy", mouth=.55, stalks=((-.26, -.24, 1), (.02, -.24, 1)), reach=1.18, lean=(1, 0, 0), squash=-.03)), (.62, dict(face="hope", gaze=(-14, -4), reach=1.0, stalks=((-.12, -.42, .9), (.02, -.42, .9)), lean=(3, 0, 0), head=(3, 0, 0), squash=.02)), (1.0, dict(mouth=.5, curve=.6))], T)
    man, turn = V(-.34, -.86, -.90), 160; u = HumanRig(customer, man, seed=5, hands=dict(L="point", R="relax")); u.F = {**u.F, "handL": (4.2, .8)}; touch = .27; taps, spot_ = (.27, .74), V(-.050, GLASS + .002, .375)
    d_ = unit((.22, 1, .06)); I = rot((0, 0, -math.radians(turn))); hold = lambda gap: dict(hands=dict(L=(tuple(I @ (spot_ + (.028, 0, .030) - d_ * (.231 + gap) - man)), (-1, .1, -.8), tuple(I @ d_), (.35, .2, -1)))); back, there = hold(.13), hold(-.004)
    u.blink_at = (.95,); back["hands"]["R"] = ((.27, -.02, .72), (1, .5, 0), (0, -.1, -1), (-.8, -.4, 0)); u.act([(0, dict(turn=turn, head=(4, 0, 8), lean=(4, 0, 0), lids=(40, -34), gaze=(0, -6), smile=.25, brow=(.004, 4, .004, 4), **back)), (.14, there), (.50, hold(.07)), (.60, there), (.64, dict(smile=.62, lids=(30, -20), head=(4, 0, 2), brow=(.012, 6, .012, 6), mouth=.35)), (1.0, dict(head=(6, 0, 12)))], T)
    N = Nodes("mark"); mk = N.done(N.n("MixShader", {0: .42, 1: N.n("BsdfTransparent").outputs[0], 2: N.n("Emission", {"Color": (*col("#fff1e4"), 1), "Strength": .95}).outputs[0]})); a_ = np.arange(40) * PI / 20; ringed = lambda r0, r1, m: mesh("mark", np.concatenate([np.stack([r_ * np.cos(a_), 0 * a_, r_ * np.sin(a_)], 1) for r_ in (r0, r1)]), [(i, (i + 1) % 40, 40 + (i + 1) % 40, 40 + i) for i in range(40)], m, smooth=False); rings = [ringed(.80, 1.0, mk), ringed(.88, 1.0, mk)]   # what a tap does to the glass
    pale = V(col("#f4d8c4"))
    def flat(s, t):   # what would go through the glass is pressed flat against it, wider and paler
        o = s.arms.o; M = np.array(s.root.matrix_basis @ s.up.matrix_basis); v = np.empty(len(s.arms.v) * 3, np.float32); o.data.vertices.foreach_get("co", v); w = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; deep = np.maximum(w[:, 1] - GLASS, 0); s.press = float(deep.max()); s.gap = GLASS - float(w[:, 1].max()); s.tip = w[w[:, 1].argmax()]
        for i, o in enumerate(rings):
            k = min((t - a - .05 * i) / .26 if t >= a + .05 * i else 9 for a in taps); o.hide_render = bool(k >= 1); o.scale = (.012 + .040 * k ** .6,) * 3; o.location = spot_
        if s.press <= 0: return
        m = deep > 0; c_ = w[m].mean(0); near = np.linalg.norm((w - c_)[:, [0, 2]], axis=1); k = np.exp(-(np.maximum(GLASS - w[:, 1], 0) / .012) ** 2) * (near < .05); w += (w - c_) * (1, 0, 1) * (k * min(s.press * 22, .30))[:, None]; w[:, 1] = np.minimum(w[:, 1], GLASS); I = np.linalg.inv(M); s.arms.set(w @ I[:3, :3].T + I[:3, 3]); s.arms.colour(lambda C: (C.__setitem__((slice(None), slice(0, 3)), C[:, :3] + (pale - C[:, :3]) * (np.exp(-((w[:, 1] - GLASS) / .0030) ** 2) * (near < .05) * .34)[:, None]), C)[1].astype(np.float32))
    u.after += [flat, lambda s, t: print(f'PRESS {t:.2f} {s.press * 1000:.1f} mm, gap {s.gap * 1000:.0f} mm, tip {s.tip.round(3)}', flush=True)] if os.environ.get('SHOW') else [flat]
    N = Nodes("glare"); gl = N.done(N.n("MixShader", {0: .075, 1: N.n("BsdfTransparent").outputs[0], 2: N.n("Emission", {"Color": (*col("#e8fff6"), 1), "Strength": 1.0}).outputs[0]}))   # two pale stripes and a steel edge: this is glass
    for x, w in ((.115, .050), (.045, .016)): mesh("glare", [(x + .22, GLASS - .006, 1.42), (x + w + .22, GLASS - .006, 1.42), (x + w - .22, GLASS - .006, .02), (x - .22, GLASS - .006, .02)], [(0, 1, 2, 3)], gl, smooth=False)
    box((2.4, .022, .040), mat("#8f9399", .28, metal=1, feel="brushed"), (0, GLASS - .012, .012), bev=.004)
    r = ripples((.3, .55, 1.4), (0, -.1, .30), 9, "#d9fff2"); area((.75, -.75, 1.25), (.05, -.90, .52), 26, .45, "#fff0dc"); area((-.8, -.6, .8), (.05, -.90, .52), 8, .4, "#ffb070"); area((.45, .50, .85), (-.1, 0, .38), 11, .35, "#e6fff4"); area((-.55, -.10, .75), (-.1, 0, .36), 9, .25, "#ffcf9a"); area((-.22, -.12, .62), (0, GLASS, .39), 1.6, .15, "#fff4e6")
    return dict(act=[c, u, Bubbles(26, 3, (.02, .24), (-.22, .10)), Sway([], [r])], cam=lambda t: ((lerp(.68, .64, sm(t / T)), lerp(.36, .33, sm(t / T)) + .008 * math.exp(-max(t - touch, 0) * 9) * math.sin(max(t - touch, 0) * 60), .45), (-.085, GLASS, .405), 35, 0), focus=lambda t: (-.05, GLASS + .04, .40), fstop=5.6)


def s3(T):   # five in a row, and four of them know: one hard step back, together
    ambient("#2c5560", .26); aquarium(1.05, 9000, False, -.30); w = [weed((-.52, .40, 0), 7, .30, ("#1b4a33", "#5f8f45"), seed=1), weed((.50, .42, 0), 6, .26, ("#1b4a33", "#6d8a3c"), 4)]; haze(.70); water(1.04, 3.2, 1.2, .15)
    box((3, .030, .050), mat("#8f9399", .28, metal=1, feel="brushed"), (0, -.330, -.012), bev=.004); box((3, .05, .9), mat("#4a2a18", .5, coat=.2, feel="wood"), (0, -.330, -.488), bev=.004)   # the tank's steel edge and the counter it stands on: a quiet place for the words
    c = CraigRig((0, -.08, 0), seed=1, size=1.05); g = CraigRig((-.232, -.14, 0), seed=11, naked=True, badge="none", pal=dict(SHELL="#5A4A3E", SPOT="#201812", CREAM="#B8A688"), h=.0018, size=.60); d = CraigRig((.232, -.14, 0), seed=14, naked=True, badge="none", pal=dict(SHELL="#4F5E33", SPOT="#1c2114", CREAM="#C2B98C"), h=.0018, size=.58, short="R")
    L = [g, d, g.copy((-.352, -.12, 0), 21, size=.61), g.copy((.352, -.12, 0), 27, size=.62)]; hug = dict(L=((-.072, -.088, .150), (.10, -.10, 1)), R=((.078, -.084, .160), (-.12, -.10, 1))); up = dict(L=((-.122, -.040, .192), (-.12, -.12, -1)), R=((.124, -.040, .192), (.18, -.12, -1))); stiff = ((.092, -.05, .074), (.096, -.04, .150), (.098, -.03, .220), (.100, -.02, .262), (.092, -.01, .300))
    tall = ((.112, -.05, .070), (.128, -.04, .140), (.142, -.03, .200), (.152, -.02, .245), (.150, -.01, .285))
    c.blink_at = (.62,); c.act([(0, dict(face="calm", curve=.35, gaze=(0, 2), claws=up, feel=(tall, tall))), (.52, dict(face="doubt", gaze=(-26, -2), head=(0, 0, 7), stalks=((-.42, .04, 1), (.02, -.05, 1)))), (.80, dict(gaze=(26, -2), head=(0, 0, -7), stalks=((-.02, -.05, 1), (.42, .04, 1))))], T)
    for i, a in enumerate(L):
        s_ = .24; f = -1 if a.at[0] < 0 else 1; far = abs(a.at[0]) > .25; to = V(f * (.402 if far else .262), .42, 0) - a.at; a.blink_at = (.06 + .04 * i,)
        a.act([(0, dict(face="calm", turn=0, claws=hug, gaze=(-8 * f, 3), feel=(stiff, stiff), stalks=((-.08, -.1, 1), (.08, -.1, 1)))), (.12, dict(face="fear", squash=-.05, gaze=(-20 * f, 0))), (s_, dict(loc=tuple(to), walk=1, phase=0, lean=(-10, 0, 0), squash=.07)), (s_ + .20, dict(walk=0, lean=(3, 0, 0), squash=-.05)), (s_ + .34, dict(squash=0, lean=(0, 0, 0), stalks=((-.08 - .30 * f, -.1, 1), (.08 - .30 * f, -.1, 1))))], T); a.B["loc"] = bake([(-9, V(0, 0, 0)), (s_, to)], T, 4.6, .82, .05); a.B["phase"] = np.interp(np.arange(len(a.B["phase"])) / HZ - .6, (s_, s_ + .20), (0, 1.0))[:, None]; a.simulate()
    r = tank_light(1.0, False); area((-.30, .10, .85), (0, -.1, .35), 5, .2, "#bfe6ff"); area((-.8, -1.2, 1.1), (-.3, .0, .3), 6, .5, "#e8f6ea"); area((.8, -1.2, 1.1), (.3, .0, .3), 6, .5, "#e8f6ea"); area((0, -1.3, -.2), (0, -.33, -.25), 9, .8, "#ffcf9a")
    hit = lambda t: .012 * math.exp(-max(t - .36, 0) * 11) * math.sin(max(t - .36, 0) * 55)
    return dict(act=[c, *L, Bubbles(18, 5, (.10, .50), (-.1, .30)), Sway(w, [r])], cam=lambda t: ((0, lerp(-2.02, -1.88, sm(t / T)), .20), (0, 0, lerp(.298, .306, sm(t / T)) + hit(t)), 52, 0), focus=(0, -.12, .35), fstop=5.6)


def s4(T):   # only his face. A second of doubt, then it dawns on him, then he's proud
    ambient("#2c5560", .22); w = aquarium(); haze(); water(1.0, 2.4, 1.0, .15); c = CraigRig((0, 0, 0), seed=1); tips = dict(L=((-.140, -.060, .190), (-.10, -.10, 1)), R=((.136, -.060, .205), (.10, -.10, 1))); back = ((.118, -.030, .010), (.160, -.010, .040), (.196, .030, .090), (.225, .070, .160), (.235, .10, .230))
    c.blink_at = (.30,); c.act([(0, dict(face="doubt", stalks=((-.34, -.15, .80), (.10, -.10, 1)), reach=1.0, gaze=(-16, 4), head=(3, 0, 7), feel=(back, back), claws=tips)), (.34, dict(gaze=(16, 12), head=(2, 0, -6), stalks=((-.10, -.10, 1), (.34, -.15, .80)))), (.62, dict(squash=-.07, stalks=((-.22, -.40, .60), (.22, -.40, .60)), reach=.84, lids=(12, -34), roll=(0, 0), pupil=(.8, .8), curve=.05, skew=0, gaze=(0, 0), head=(5, 0, 0))),
        (.82, dict(face="joy", squash=.07, stalks=((-.10, .02, 1), (.10, .02, 1)), reach=1.40, feel="up", head=(-5, 0, 0), blush=1.0, claws=dict(L=((-.144, -.060, .230), (-.02, -.12, 1)), R=((.140, -.060, .245), (.02, -.12, 1))))), (1.38, dict(face="pride", squash=.03, reach=1.12, head=(-8, 0, 4), lean=(-4, 0, 0), stalks=((-.20, .05, 1), (.20, .05, 1)), gaze=(0, -6)))], T)
    b = ball(1.0, film_mat(), n=32); bu = Move(b, lambda t: ((lambda k: ((.020 + .014 * math.sin(k * 9), -.135, .345 + .10 * k + .34 * k * k), None, .0001 if t < .95 else (.0125 * sm((t - .95) / .18) * (1 + .15 * math.sin(k * 24)), .0125 * sm((t - .95) / .18), .0125 * sm((t - .95) / .18) * (1 - .15 * math.sin(k * 24)))))(max(t - 1.0, 0))))
    r = tank_light(); return dict(act=[c, bu, Bubbles(14), Sway(w, [r])], cam=lambda t: ((0, lerp(-1.18, -1.04, sm(t / T)) + .03 * math.exp(-max(t - .84, 0) * 7) * (t > .84), .33), (0, 0, lerp(.410, .432, sm((t - .5) / .5))), 62, 0), focus=(0, -.08, .42), fstop=5.6)


SHOTS = dict(s1=s1, s2=s2, s3=s3, s4=s4)


def talk(T):   # not in the film: Yvonne walks in and speaks, to test legs, arms and the mouth. VOICE = a wav file
    room(1.9); y = yv((.30, .35, 0), h=.006, seed=3, hands=dict(L="fist", R="relax")); step = 1.1; arms = dict(L=((-.30, -.20, 1.20), (-.6, .3, -1), (.1, -.1, 1), (.5, -1, 0)), R=((.245, -.085, 1.02), (1, .35, .1), (-.75, -.62, -.25), (-.5, .8, -.3)))
    y.blink_at = (.5, 1.9); y.act([(0, dict(loc=(.55, 0, 0), turn=-62, walk=1, phase=0, lids=(30, -36))), (step, dict(walk=0, turn=-14, squash=-.02)), (step + .2, dict(hands=arms, gaze=(-24, -14), head=(6, 0, 10), brow=(.004, 6, -.003, -6)))], T); n = len(y.B["loc"]); t = np.arange(n) / HZ - .6; y.B["phase"] = np.interp(t, (0, step), (0, 1.5))[:, None]; y.B["loc"][:, 0] = np.interp(t, (0, step), (.55, 0))
    v = os.environ.get("VOICE"); L = loudness(v) if v else np.zeros(1); y.B["mouth"] = np.interp(t - step - .25, np.arange(len(L)) / HZ, L, 0, 0)[:, None]
    box((.62, .5, .94), mat("#b9b4a8", .5), (-.42, .05, .47), bev=.02); c = CraigRig((-.42, -.06, .94), seed=1, size=1.15, h=.002, hands=dict(R="open")); c.blink_at = (1.0,); c.act([(0, dict(turn=18, gaze=(30, 10), stalks=((.05, -.1, 1), (.40, -.1, 1)))), (step, dict(gaze=(22, 16), lids=(56, -62), head=(-6, 0, 6))), (step + .6, dict(stalks="lean", feel="up", hands=dict(R=((.075, -.110, .240), (-.2, -1, 0), (.3, -.2, 1))))), (step + .9, dict(hands=dict(R=((.085, -.110, .245), (-.2, -1, 0), (-.2, -.2, 1))))), (step + 1.1, dict(hands=dict(R=((.075, -.110, .240), (-.2, -1, 0), (.4, -.2, 1)))))], T)
    return dict(act=[y, c], cam=lambda t: ((0, -4.6, 1.25), (.05, 0, 1.08), 62, 0), hand=.6)
def faces(T):   # not in the film: his faces one after another, half a second each
    ambient("#2c5560", .3); tank_light(); box((4, .02, 4), mat("#1d3a3e", .8), (0, .8, 0)); c = CraigRig((0, 0, 0), seed=1); c.act([(.5 * i, dict(face=f)) for i, f in enumerate(("calm", "hope", "joy", "pride", "doubt", "fear"))], T)
    return dict(act=[c], cam=lambda t: ((0, -1.12, .36), (0, 0, .40), 66, 0), hand=0)
TESTS = dict(talk=talk, faces=faces)
