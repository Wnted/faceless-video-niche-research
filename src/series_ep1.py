"""Craig, part one. Every shot of the script as a function of its length; the numbers in LENGTH are the script's and are re-timed to the real voice."""
from series_film import *
from series_donna import cap_hair

LENGTH = dict(s1=.8, s2=1.4, s3=1.1, s4=2.0, talk=2.6)
WORDS = [(0, "Craig's a"), (.36, "lobster", "lobster"), (.8, "a customer's"), (1.32, "just picked"), (1.72, "just picked him"), (2.2, "out of"), (2.55, "out of the tank"), (3.3, "and he thinks"), (4.0, "he got"), (4.32, "the job", "job"), (5.05, "")]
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


def aquarium(wide=.80, n=5200, plants=True, front=-.50):
    x = wide - .02; pebbles(n, (-x + .18, x - .18) if wide <= .8 else (-x, x), (front, .42), cs=("#6f6a60", "#4d4f50", "#8b8171", "#39434a", "#a3957c")); box((2 * wide + .1, .75 - front + .2, .05), mat("#5d5344", .8), (0, (.55 + front) / 2 - .05, -.028)); w = []
    if plants: castle((-.150, .27, 0), .66, "#9A6F72", .25); w = [weed((.200, .27, 0), 7, .22, ("#1b4a33", "#5f8f45"), seed=1), weed((-.245, .18, 0), 5, .16, ("#1b4a33", "#6d8a3c"), 4)]
    Clay("#8c9aa3").add(ell((.125, -.115, .012), (.034, .027, .018))).tint(free(lambda P: np.abs(np.hypot(P[:, 0] - .121, P[:, 1] + .122) - .014) - .0020, *anything), "#4a2a16", .001).mesh(mat(None, .4, coat=.3), .0015)
    for q in (-wide, wide): box((.03, .92, 1.0), mat("#0f2a2c", .3), (q, .05, .4))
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
def tank_light(front=1.0):
    r = ripples((-.25, -.55, 1.5), (0, 0, .25), 20); area((-.65, -1.1, .85), (0, 0, .36), 21 * front, .40, "#fff3e2"); area((.55, -1.0, .20), (0, 0, .30), 5 * front, .7, "#ffe0c8"); area((.42, .46, .62), (0, 0, .34), 17, .24, "#ff8a3a"); area((-.45, .44, .55), (0, 0, .36), 6, .24, "#bfe6ff"); area((0, .5, .72), (0, .15, 0), 2.5, .8, "#3FA58A"); return r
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
    box((7, .1, 4), mat("#1f4a3a", .7, feel="paper"), (0, y, z + 1.7)); box((7, .06, .9), mat("#4a2a18", .4, coat=.3, feel="wood"), (0, y + .06, z + .45)); box((7, .09, .05), mat("#b98a4a", .3, metal=.7), (0, y + .08, z + .92)); box((7, 5, .04), mat("#3a2216", .35, coat=.3), (0, y + 2, z - .02))
    for i, (x, q) in enumerate(((-1.05, .55), (.95, .45), (-.10, .22))):
        cyl(.36, .03, mat("#f2ede2", .8, feel="cloth"), (x, y + .5 + q, z + .74)); cyl(.38, .30, mat("#e9e3d5", .8, feel="cloth"), (x, y + .5 + q, z + .45), r2=.36); cyl(.012, .16, mat("#f6ecd6", .5, sss=.3), (x, y + .5 + q, z + .77)); ball((.010, .010, .026), glowing("#ffb347", 26), (x, y + .5 + q, z + .96), n=12); point((x, y + .62 + q, z + 1.02), 3.5, "#ffb060", .04)
    for x in (-1.0, 0, 1.0): lathe([(.02, .16), (.05, .14), (.17, 0), (.165, 0), (.045, .13)], mat("#b98a4a", .3, metal=.8), (x, y + .75, z + 1.95)); ball(.05, glowing("#ffc27a", 12), (x, y + .75, z + 1.97), n=16); spot((x, y + .75, z + 1.95), (x, y + .6, z), 60, 110, "#ffbe7a", .8, .06)
    for x, w, c in ((-.72, .50, "#c9b27a"), (.62, .42, "#8fb0a0")): box((w, .03, w * 1.25), mat("#b98a4a", .35, metal=.6), (x, y + .07, z + 1.62)); box((w - .06, .035, w * 1.25 - .06), mat(c, .7, feel="paper"), (x, y + .075, z + 1.62), bev=0)


# ---------------------------------------------------------------- shots
def s1(T):   # his face, the sign, and a finger that comes for him
    ambient("#2c5560", .22); w = aquarium(); st = back_kitchen(); water(.738, 2.4, 1.0, .15); n = notice(z=.668)
    c = CraigRig((0, 0, 0), seed=1); base = dict(turn=-3, lean=(3, 0, 0), stalks=((-.14, -.08, 1), (.20, -.08, 1)), lids=(30, -58), gaze=(-14, 2), claws=FACEUP, feel=(((.128, -.070, .004), (.150, -.064, .034), (.176, -.040, .100), (.186, -.020, .200), (.160, .0, .300)), ((.108, -.064, .076), (.118, -.050, .130), (.106, -.030, .190), (.124, -.010, .238), (.175, .010, .252))))
    c.blink_at = (.10,); c.act([(0, base), (.20, dict(gaze=(26, -8), head=(0, 4, 7), lean=(2, 2, 0))), (.34, dict(lids=(50, -64), stalks=((-.02, -.18, 1), (.40, -.20, 1)))), (.62, dict(gaze=((14, -2), (10, -2))))], T)
    y = yv((-.325, 1.90, -.90), seed=3); y.blink_at = (.46,); y.act([(0, dict(turn=14, head=(8, 0, 0), lids=(28, -34), gaze=(6, -14), brow=(-.003, -7, -.003, -7), smile=-.10)), (.35, dict(gaze=(26, -10), head=(8, 0, 10), brow=(.004, -9, -.004, -6)))], T)
    e = empty(); A = Clay("#d99f7c"); q = V(.207, -.270, .262); d = unit((-1, .10, .28)); hand(A, q, d, (-.1, .75, -.7), "point", 1, .120, nail="#f2c9b4", k=.004); A.add(cap(q - d * .13, q + d * .01, .023, .020), k=.02); A.mesh(skin(), .0018, e)
    B = Clay(MUSTARD); B.add(cap(q - d * .20, q - d * .040, .038, .031)).add(ring(q - d * .036, .0265, .0075, frame(x=np.cross(d, (0, 1, .1)), z=d)), "#A86F14", k=.004); B.bump(lambda P: .0012 * np.sin(np.arctan2((P - q) @ np.cross(d, (0, 1, 0)), P[:, 1] - q[1]) * 26)).mesh(mat(None, .75, feel="cloth", scale=2), .0016, e)
    tip, big = V(.088, -.258, .295), 1.45   # huge, and low enough to be clear of his face and of the app's buttons
    f = Move(e, lambda t: ((lambda k: tip * (1 - big) + V(lerp(-.004, -.050, k) + .004 * math.sin(9 * t), -.03 * (1 - k), lerp(-.040, -.030, k) + .003 * math.sin(7 * t)))(sm((t + .10) / .9)), None, big))
    r = tank_light(); area((-1.05, 1.0, 1.05), (-.325, 1.88, .80), 38, .4, "#fff0dc"); area((.15, 2.45, 1.05), (-.325, 1.88, .80), 12, .3, "#ff8a3a")
    return dict(act=[c, y, f, st, n, Bubbles(), Sway(w, [r])], cam=lambda t: ((.010, lerp(-1.47, -1.36, sm(t / T * .8 + .1)), .165), (.010, 0, lerp(.320, .330, t / T)), 72, 0), focus=(0, -.05, .38), fstop=8.0)


GLASS = -.262
def s2(T):   # over his shoulder: the fingertip lands on the glass
    ambient("#3a4a3c", .30); aquarium(1.2, 11000, False, -.24); dining(); c = CraigRig((-.050, .02, 0), seed=2); over = ((.098, -.064, .060), (.060, -.060, .120), (-.010, -.050, .150), (-.080, -.040, .140), (-.140, -.030, .100)); low = dict(L=((-.160, -.040, .165), (-.45, -.05, 1)), R=((.150, .010, .120), (.60, .10, .55))); c.act([(0, dict(turn=0, claws=low, lean=(0, 0, 0), stalks=((-.16, -.10, 1), (.20, -.10, 1)), gaze=(0, 4), feel=("rest", over), lids=(46, -60))), (.36, dict(stalks=((-.34, .30, .9), (.34, .30, .9)), lean=(-9, 0, 0), feel=("up", over), squash=-.05)), (.80, dict(stalks=((-.05, -.62, .85), (.12, -.62, .85)), lean=(4, 0, 0), head=(5, 0, 0), loc=(-.030, 0, 0), squash=.02))], T)
    u = HumanRig(customer, (-.25, -.818, -.86), seed=5, hands=dict(R="point", L="relax")); touch = .27; taps, spot_ = (.27, .74), V(-.024, GLASS + .002, .368)
    d_ = unit((.60, -.75, -.16)); hold = lambda y, x=0: dict(hands=dict(R=((-.318 + x, y, 1.365), (-.2, .1, -1), tuple(d_), (-.1, -.25, -1)))); back, there = hold(-.29, -.08), hold(-.44)
    u.blink_at = (.95,); u.act([(0, dict(turn=172, head=(6, 0, 8), lean=(8, 0, 0), lids=(40, -34), gaze=(0, -10), smile=.25, brow=(.004, 4, .004, 4), **back)), (.14, there), (.50, hold(-.36)), (.60, there), (.64, dict(smile=.62, lids=(30, -20), head=(4, 0, 2), brow=(.012, 6, .012, 6), mouth=.35)), (1.0, dict(head=(6, 0, 12)))], T)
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
    for x, w in ((.115, .050), (.045, .016)): mesh("glare", [(x, GLASS - .006, .72), (x + w, GLASS - .006, .72), (x + w - .22, GLASS - .006, .02), (x - .22, GLASS - .006, .02)], [(0, 1, 2, 3)], gl, smooth=False)
    box((2.4, .022, .040), mat("#8f9399", .28, metal=1, feel="brushed"), (0, GLASS - .012, .012), bev=.004)
    r = ripples((.3, .55, 1.4), (0, -.1, .30), 9, "#d9fff2"); area((.75, -.75, 1.25), (.05, -.90, .52), 26, .45, "#fff0dc"); area((-.8, -.6, .8), (.05, -.90, .52), 8, .4, "#ffb070"); area((.45, .50, .85), (-.1, 0, .38), 11, .35, "#e6fff4"); area((-.55, -.10, .75), (-.1, 0, .36), 9, .25, "#ffcf9a"); area((-.22, -.12, .62), (0, GLASS, .39), 1.6, .15, "#fff4e6")
    return dict(act=[c, u, Bubbles(26, 3, (.02, .24), (-.22, .10)), Sway([], [r])], cam=lambda t: ((lerp(.36, .335, sm(t / T)), lerp(.36, .31, sm(t / T)) + .010 * math.exp(-max(t - touch, 0) * 9) * math.sin(max(t - touch, 0) * 60), .48), (-.005, GLASS, lerp(.350, .362, t / T)), 36, 1.0), focus=lambda t: (0, GLASS, .40), fstop=5.0)


def s3(T):   # five in a row, and four of them know
    ambient("#2c5560", .26); w = aquarium(1.05, 14000, False, -1.15); w = [weed((-.62, .30, 0), 7, .26, ("#1b4a33", "#5f8f45"), seed=1), weed((.66, .24, 0), 6, .22, ("#1b4a33", "#6d8a3c"), 4)]; castle((-.60, -.05, 0), .62, "#9A6F72", .35); st = back_kitchen(); water(1.02, 3.2, 1.2, .35); n = notice(.0, .36, .80, 1.5); c = CraigRig((0, -.10, 0), seed=1); g = CraigRig((-.225, .0, 0), seed=11, naked=True, badge="none", pal=dict(SHELL="#5A4A3E", SPOT="#201812", CREAM="#B8A688"), h=.0018, size=.93); d = CraigRig((.225, .0, 0), seed=14, naked=True, badge="none", pal=dict(SHELL="#4F5E33", SPOT="#1c2114", CREAM="#C2B98C"), h=.0018, size=.90, short="R")
    L = [g, d, g.copy((-.40, .10, 0), 21, size=.97), g.copy((.41, .10, 0), 27, size=1.0)]
    c.blink_at = (.16,); c.act([(0, dict(lids=(38, -58), gaze=(0, 2), claws=dict(L=((-.140, -.060, .205), (-.10, -.05, 1)), R=((.140, -.060, .215), (.12, -.05, 1))), feel="up")), (.62, dict(squash=.05, lean=(-5, 0, 0), stalks=((-.10, .06, 1), (.10, .06, 1)), lids=(52, -62), claws=dict(L=((-.150, -.050, .235), (-.10, -.05, 1)), R=((.150, -.050, .245), (.12, -.05, 1)))))], T)
    for i, a in enumerate(L):
        s_ = .22 + .03 * (i % 3); f = -1 if a.at[0] < 0 else 1; a.blink_at = (.08 + .5 * i / 4,); low = dict(L=((-.128, -.070, .165), (-.05, -.15, 1)), R=((.126, -.070, .175), (.05, -.15, 1)))
        a.act([(0, dict(turn=-6 * f, claws=low, lids=(34, -56), gaze=(-10 * f, 3), feel="stiff" if i > 1 else "rest", stalks=((-.14, -.1, 1), (.14, -.1, 1)))), (s_ - .10, dict(gaze=(-26 * f, 0), lids=(70, -70), stalks=((-.30, .05, 1), (.30, .05, 1)))), (s_, dict(loc=(-.02 * f, .36, 0), walk=1, phase=0, lean=(-7, 0, 0))), (s_ + .34, dict(walk=0, lean=(2, 0, 0), lids=(48, -60))), (.78, dict(gaze=(-22 * f, -4), stalks=((-.14 - .5 * f, -.1, 1), (.14 - .5 * f, -.1, 1))))], T); a.B["phase"] = np.interp(np.arange(len(a.B["phase"])) / HZ - .6, (s_, s_ + .42), (0, 2.0))[:, None]; a.simulate()
    r = tank_light(1.0); area((-1.0, -1.2, 1.1), (-.4, .1, .3), 9, .5, "#fff3e2"); area((1.0, -1.2, 1.1), (.4, .1, .3), 9, .5, "#ffe9d0"); area((.9, .75, .6), (.3, .1, .3), 14, .3, "#ff8a3a"); area((-.9, .75, .6), (-.3, .1, .3), 9, .3, "#bfe6ff")
    return dict(act=[c, *L, st, n, Bubbles(40, 5, (.10, .55), (-.1, .30)), Sway(w, [r])], cam=lambda t: ((lerp(-.03, .02, sm(t / T)), lerp(-2.30, -2.14, sm(t / T)), .74), (0, 0, .325), 66, -.6), focus=(0, -.12, .35), fstop=8.0)


def s4(T):   # only his face: the best moment of his life
    ambient("#2c5560", .22); w = aquarium(); st = back_kitchen(); water(.80, 2.4, 1.0, .15); c = CraigRig((0, 0, 0), seed=1, hands=dict(L="flat", R="flat")); tips = dict(L=((-.128, -.095, .185), (-.02, -.10, 1)), R=((.122, -.095, .205), (-.04, -.10, 1)))
    c.blink_at = (.16, 1.52); c.act([(0, dict(stalks=((-.30, -.55, .62), (.30, -.55, .62)), lids=(18, -46), gaze=(0, 0), feel="rest", claws=tips, reach=.92, head=(3, 0, 0), curve=0)), (.42, dict(squash=-.07, stalks=((-.55, -.50, .35), (.55, -.50, .35)), lids=(8, -34), reach=.82, feel="droop")), (.70, dict(squash=.06, stalks=((-.10, .02, 1), (.10, .02, 1)), reach=1.42, lids=(84, -84), feel="up", head=(-5, 0, 0), blush=1.0, curve=.30, wide=1.15, claws=dict(L=((-.132, -.090, .225), (.06, -.12, 1)), R=((.126, -.090, .245), (-.10, -.12, 1))))), (1.15, dict(squash=.02, reach=1.22, lids=(60, -64), head=(-2, 0, 5), gaze=(4, 8))), (1.60, dict(head=(-2, 0, -4), lids=(40, -52), curve=.36))], T)
    b = ball(1.0, film_mat(), n=32); bu = Move(b, lambda t: ((lambda k: ((.012 + .010 * math.sin(k * 9), -.105 - .02 * min(k * 4, 1), .349 + .05 * k + .30 * k * k), None, .0001 if t < 1.0 else (.0125 * sm((t - 1.0) / .18) * (1 + .15 * math.sin(k * 24)), .0125 * sm((t - 1.0) / .18), .0125 * sm((t - 1.0) / .18) * (1 - .15 * math.sin(k * 24)))))(max(t - 1.12, 0))))
    r = tank_light(); return dict(act=[c, bu, st, Bubbles(), Sway(w, [r])], cam=lambda t: ((0, lerp(-1.12, -1.02, sm(t / T)) + .03 * math.exp(-max(t - .72, 0) * 7) * (t > .72), .30), (0, 0, lerp(.395, .425, sm((t - .5) / .5))), 70, 0), focus=(0, -.06, .42), fstop=7.0)


SHOTS = dict(s1=s1, s2=s2, s3=s3, s4=s4)


def talk(T):   # not in the film: Yvonne walks in and speaks, to test legs, arms and the mouth. VOICE = a wav file
    room(1.9); y = yv((.30, .35, 0), h=.006, seed=3, hands=dict(L="fist", R="relax")); step = 1.1; arms = dict(L=((-.30, -.20, 1.20), (-.6, .3, -1), (.1, -.1, 1), (.5, -1, 0)), R=((.245, -.085, 1.02), (1, .35, .1), (-.75, -.62, -.25), (-.5, .8, -.3)))
    y.blink_at = (.5, 1.9); y.act([(0, dict(loc=(.55, 0, 0), turn=-62, walk=1, phase=0, lids=(30, -36))), (step, dict(walk=0, turn=-14, squash=-.02)), (step + .2, dict(hands=arms, gaze=(-24, -14), head=(6, 0, 10), brow=(.004, 6, -.003, -6)))], T); n = len(y.B["loc"]); t = np.arange(n) / HZ - .6; y.B["phase"] = np.interp(t, (0, step), (0, 1.5))[:, None]; y.B["loc"][:, 0] = np.interp(t, (0, step), (.55, 0))
    v = os.environ.get("VOICE"); L = loudness(v) if v else np.zeros(1); y.B["mouth"] = np.interp(t - step - .25, np.arange(len(L)) / HZ, L, 0, 0)[:, None]
    box((.62, .5, .94), mat("#b9b4a8", .5), (-.42, .05, .47), bev=.02); c = CraigRig((-.42, -.06, .94), seed=1, size=1.15, h=.002, hands=dict(R="open")); c.blink_at = (1.0,); c.act([(0, dict(turn=18, gaze=(30, 10), stalks=((.05, -.1, 1), (.40, -.1, 1)))), (step, dict(gaze=(22, 16), lids=(56, -62), head=(-6, 0, 6))), (step + .6, dict(stalks="lean", feel="up", hands=dict(R=((.075, -.110, .240), (-.2, -1, 0), (.3, -.2, 1))))), (step + .9, dict(hands=dict(R=((.085, -.110, .245), (-.2, -1, 0), (-.2, -.2, 1))))), (step + 1.1, dict(hands=dict(R=((.075, -.110, .240), (-.2, -1, 0), (.4, -.2, 1)))))], T)
    return dict(act=[y, c], cam=lambda t: ((0, -4.6, 1.25), (.05, 0, 1.08), 62, 0), hand=.6)
TESTS = dict(talk=talk)
