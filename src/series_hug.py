"""Pictures 6 to 9: he'll never forget any of them, and hugs his best friend Dan. It's Dennis. Also Dennis, the brown ones and a tank that glows, for everybody who needs them.
  python src/series_film.py hug --out OUT --samples 8 --blur .35"""
from series_tools import *
from series_voice import Voice

VO = Voice(); NS = [6, 7, 8, 9]; LENGTH = {f"x{n}": VO.length(n) for n in NS}; WORDS = VO.captions(NS, hot=("dan", "dennis", "never"))
GREEN = dict(SHELL="#667F36", SPOT="#1c2114", CREAM="#CFC68F"); BROWN = dict(SHELL="#6A5240", SPOT="#201812", CREAM="#C2AF8C"); NAKED = dict(naked=True, badge="none")
CLOSE = ((-.03, -.07, 1), (.03, -.07, 1))   # Dennis: his eyes stand close together
def craig_(at=(0, 0, 0)): c = cast("craig", lambda: CraigRig((0, 0, 0), seed=1)); c.at = V(at); c.blink_at = (); return c
def dennis(at=(0, 0, 0), size=.92): d = cast("dennis", lambda: CraigRig((0, 0, 0), seed=14, short="R", pal=GREEN, **NAKED)); d.at, d.size = V(at), size; d.blink_at = (); return d
def brown(i, at=(0, 0, 0), size=.88):
    b = cast("brown0", lambda: CraigRig((0, 0, 0), seed=11, pal=BROWN, h=.0018, **NAKED))
    if i: a = b; b = cast(f"brown{i}", lambda: a.copy((0, 0, 0), 21 + 6 * i))
    b.at, b.size = V(at), size; return b


# ---------------------------------------------------------------- the tank with light in it
class Shafts:   # the back of the tank: light falls in from above, slants and wanders
    def __init__(s, y=.55, w=2.2, lo="#06201f", mid="#0f5a55", hi="#3fc7ad", warm="#ff9a4a", ray_="#b8ffe6", k=1.0):
        N = Nodes("deep water"); g = N.n("SeparateXYZ", {0: N.n("NewGeometry").outputs["Position"]}); x, z = g.outputs[0], g.outputs[2]; h = N.n("MapRange", {0: z, 1: -.05, 2: .95}, clamp=True).outputs[0]
        c = N.n("Mix", {0: N.n("MapRange", {0: h, 1: 0, 2: .55}, clamp=True).outputs[0], 6: (*col(lo), 1), 7: (*col(mid), 1)}, data_type="RGBA").outputs[2]; c = N.n("Mix", {0: N.n("MapRange", {0: h, 1: .45, 2: 1.0}, clamp=True).outputs[0], 6: c, 7: (*col(hi), 1)}, data_type="RGBA").outputs[2]
        s.v = N.n("Value"); q = N.n("CombineXYZ", {0: N.math("MULTIPLY", N.math("ADD", x, N.math("MULTIPLY", z, .42)), 5.5), 1: s.v.outputs[0]}); n = N.n("TexNoise", {"Vector": q.outputs[0], "Scale": 1.0, "Detail": 1.5}).outputs[0]; ray = N.math("MULTIPLY", N.n("MapRange", {0: n, 1: .50, 2: .72}, clamp=True).outputs[0], N.math("POWER", h, 1.3))
        e1 = N.n("Emission", {"Color": c, "Strength": .62 * k}); e2 = N.n("Emission", {"Color": (*col(ray_), 1), "Strength": N.math("MULTIPLY", ray, .55 * k)}); a = N.n("AddShader", {0: e1.outputs[0], 1: e2.outputs[0]})
        for px, pz, r in ((-.52, .62, .20), (.60, .50, .24)):   # the heat lamps of the kitchen behind the water
            dx, dz = N.math("DIVIDE", N.math("SUBTRACT", x, px), r), N.math("DIVIDE", N.math("SUBTRACT", z, pz), r); f = N.math("EXPONENT", N.math("MULTIPLY", N.math("ADD", N.math("MULTIPLY", dx, dx), N.math("MULTIPLY", dz, dz)), -1.6)); a = N.n("AddShader", {0: a.outputs[0], 1: N.n("Emission", {"Color": (*col(warm), 1), "Strength": N.math("MULTIPLY", f, .75 * k)}).outputs[0]})
        mesh("deep water", [(-w, y, -.6), (w, y, -.6), (w, y, 1.6), (-w, y, 1.6)], [(0, 1, 2, 3)], N.done(a), smooth=False)
    def apply(s, t): s.v.outputs[0].default_value = 3 + .55 * t
LIGHT = dict(teal={}, amber=dict(lo="#2a1716", mid="#9a4a24", hi="#ffb45e", warm="#ffd08a", ray_="#ffe9b0", k=.95), night=dict(lo="#0a0d28", mid="#232c6c", hi="#4f6fc8", warm="#d94a9a", ray_="#b9c8ff", k=.72))   # the kitchen glass, the dining room side, the dark corner
def fronds(at, H=.30, seed=5, n=6): return weed(at, n, H, ("#0f4a33", "#4fae52"), seed)
def tank_(front=-.62, plants=((-.27, .24), (.30, .22)), near=(), castle_=(-.30, .36), light="teal"):   # light: every side of the tank has its own, so a cut looks like another place
    ambient("#2f6a70", .30); x = 1.0; pebbles(6500, (-.85, .85), (front, .50), cs=("#6f6757", "#565c5c", "#7e7159", "#47545a", "#8d7f66", "#66544a")); box((2.2, 2.4, .05), mat("#5d5344", .8), (0, -.4, -.028)); s = Shafts(**LIGHT[light])
    if castle_: castle((*castle_, 0), .95, "#B2667A", .22)
    w = [fronds((a, b, 0), .30 + .05 * i, 5 + i) for i, (a, b) in enumerate(plants)] + [fronds((a, b, 0), h, 15 + i) for i, (a, b, h) in enumerate(near)]
    r = ripples((-.25, -.55, 1.5), (0, 0, .25), 24); return [s, Sway(w, [r])]
def lit(p=(0, 0, .38), key=24, rim=20): p = V(p); area(p + (-.65, -1.05, .50), p, key, .40, "#fff0dc"); area(p + (.70, -.95, -.05), p, 6, .7, "#ffd9c0"); area(p + (.48, .42, .30), p, rim, .24, "#ff8a3a"); area(p + (-.50, .40, .28), p, rim * .6, .24, "#7ff5e0")


# ---------------------------------------------------------------- 6 to 9
LOWC = dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.160, -.02, .115), (.35, -.05, .7)))
HEART = dict(L=((-.020, -.118, .205), (.3, 1, 0), "relax", (.75, .1, .6)), R=((.030, -.118, .185), (-.3, 1, 0), "relax", (-.85, .1, .45)))
WIDEH = dict(L=((-.115, -.110, .235), (.2, -1, .2), "open", (-.7, -.3, .7)), R=((.115, -.110, .235), (-.2, -1, .2), "open", (.7, -.3, .7)))
class Tear:   # under water a tear goes up
    def __init__(s, c, t0, side="R", dx=.012): s.c, s.t0, s.n, s.dx = c, t0, side, dx; s.b = ball(1.0, film_mat(), n=28); s.p = None
    def apply(s, t):
        a = t - s.t0; e = s.c.eye[s.n][0]; bpy.context.view_layer.update(); w = V((s.c.root.matrix_basis @ s.c.up.matrix_basis @ s.c.he.matrix_basis @ e.matrix_basis).translation) + (s.dx, -.036, -.018); g = sm(a / .16); s.b.hide_render = a <= 0
        if a < .20: s.p = w
        if a <= 0: return
        k = max(a - .20, 0); r = .0105 * g; s.b.location = V(s.p) + (.008 * math.sin(k * 14), -.004, .05 * k + .75 * k * k); s.b.scale = (r * (1 + .12 * math.sin(k * 26)), r, r * (1 - .12 * math.sin(k * 26)))


def x6(T):   # a speech to the whole tank: arms round everybody, then the heart, then an eye for each side
    env = tank_(front=-.85, near=((-.19, -.36, .15), (.20, -.38, .14))); lit((0, -.05, .40)); c = craig_((0, -.10, 0)); wide = dict(L=((-.205, -.050, .245), (-1, -.15, .62)), R=((.200, -.050, .255), (1, -.15, .62)))
    c.blink_at = (.44,); c.act([(0, dict(face="proud", curve=.8, lean=(10, 0, 0), squash=-.06, head=(8, 0, 0), stalks=((-.10, -.35, .9), (.10, -.35, .9)), hands=HEART, claws=LOWC, feel="back", gaze=(0, 4))),
        (.06, dict(face="joy", mouth=.72, lean=(-7, 0, 0), squash=.08, head=(-8, 0, 0), claws=wide, hands=WIDEH, stalks=((-.30, .05, 1), (.30, .05, 1)), reach=1.25, feel="up", blush=.5)),
        (.52, dict(face="proud", curve=1.0, wide=1.1, pupil=(1.38, 1.38), lean=(12, 0, 0), squash=-.04, head=(7, 0, 11), claws=LOWC, hands=HEART, stalks=((-.02, -.42, .92), (.02, -.42, .92)), reach=1.08, feel="droop", blush=.8)),
        (.92, dict(head=(-3, 0, -9), lean=(3, 0, 0), stalks=((-1.05, -.12, .80), (1.05, -.12, .80)), reach=1.34, gaze=((-20, 0), (20, 0)), feel="up")),
        (1.24, dict(head=(5, 0, 6), lean=(9, 0, 4), stalks=((-.16, -.34, .92), (.16, -.34, .92)), reach=1.10, gaze=(0, 3), pupil=(1.42, 1.42), curve=1.0, feel="rest"))], T)
    L = [(brown(0, (-.215, .10, 0)), 1), (brown(1, (-.44, .20, 0)), 1), (brown(2, (.44, .20, 0)), -1), (dennis((.215, .10, 0), .90), -1)]
    for i, (a, s) in enumerate(L):   # they stare; when his eyes come for them they duck, and look at each other
        a.blink_at = (.36,) if i < 3 else (.62,); a.act([(0, dict(face="calm", curve=-.15, turn=14 * s, claws=LOWC, gaze=(10 * s, 2), stalks=CLOSE if a.short else "up")), (.10 + .03 * i, dict(squash=-.05, stalks=((-.2, .30, 1), (.2, .30, 1)), pupil=(.8, .8))), (.55 + .02 * i, dict(squash=0, stalks=CLOSE if a.short else "up")), (.98 + .04 * i, dict(gaze=(-22 * s if i in (0, 3) else 22 * s, 0), squash=-.07 if i in (0, 3) else .03, face="fear" if i in (0, 3) else "calm", curve=-.4, mouth=0, head=(0, 0, -10 * s)))], T)
    return dict(act=[*env, c, *[a for a, _ in L], Tear(c, 1.06), Bubbles(16, 4, (.10, .34), (-.2, .3))], cam=camera_path([(0, dict(p=(0, -.10, .40), w=.52, v=.42, az=-11, el=-2, roll=-2)), (.05, dict(az=2, w=.48, roll=1)), (.50, dict(w=.40, az=6, el=1, roll=2)), (.92, dict(w=.44, az=3, roll=0)), (1.22, dict(w=.37, v=.43, roll=-2))], T), focus=(0, -.12, .44), fstop=4.0)


SQUEEZE = dict(L=((-.075, -.125, .185), (.62, -.80, .10)), R=((.105, -.110, .205), (.05, -.98, .10)))   # both claws round the other one's back
UPARMS = dict(L=((-.170, -.010, .270), (-.55, .10, .85)), R=((.165, -.010, .270), (.55, .10, .85)))
def near_of(a, turn, p): return tuple(rot((0, 0, -math.radians(turn))) @ (V(p) - a.at) / a.size)   # a place in the room, in the numbers of a figure that is turned
def away(turn, d): return tuple(rot((0, 0, -math.radians(turn))) @ V(d))
def x7(T):   # he flies in, picks him up and wrings the air out of him
    env = tank_(front=-.85, castle_=(.34, .40), near=((-.24, -.30, .13), (.25, -.34, .15))); lit((0, 0, .40)); c, d = craig_((-.100, -.045, 0)), dennis((.098, .030, 0)); hit = .22; hug_ = dict(L=((-.02, -.115, .12), (1, 0, 0), "flat", (.2, -.9, .1)), R=((.02, -.115, .12), (-1, 0, 0), "flat", (-.2, -.9, .1)))
    fly = dict(L=((-.200, -.040, .270), (-.9, -.45, .55)), R=((.195, -.040, .275), (.9, -.45, .55)))
    c.act([(-.5, dict(face="joy", mouth=.9, turn=46, loc=(-.30, -.03, .015), lean=(-8, 0, 0), squash=.05, claws=fly, hands=WIDEH, stalks=((-.10, -.45, .9), (.10, -.45, .9)), feel="back", gaze=(10, 0), reach=1.15)),
        (-.04, dict(loc=(0, 0, 0), lean=(12, 0, 0), turn=50)), (hit - .06, dict(claws=SQUEEZE, hands=hug_)), (hit + .02, dict(face="proud", curve=1.0, wide=1.25, pupil=(1.4, 1.4), squash=-.07, stalks=((-.50, .02, 1), (-.22, .02, 1)), reach=1.0, blush=.6, gaze=(-6, 0))),
        (hit + .16, dict(squash=.06, lean=(-8, 4, 0), head=(2, 8, -18), feel=("up", "stiff"), wag=16, reach=1.12)), (.62, dict(lean=(-5, -9, 0), head=(4, 14, -20), squash=-.04, wag=-16, gaze=(4, 0))), (.90, dict(lean=(-4, 3, 0), squash=.05, head=(2, 10, -20), wag=12, gaze=(-8, 0), reach=1.2))], T)
    d.act([(-.5, dict(face="calm", turn=-24, claws=LOWC, gaze=(-16, 2), stalks=CLOSE, curve=0)), (.0, dict(face="fear", mouth=.2, stalks=((.10, .30, 1), (.26, .30, 1)), lean=(-10, 0, 0), squash=-.05, turn=-44, claws=UPARMS)),
        (hit, dict(squash=.13, mouth=.85, wide=.60, curve=0, claws=UPARMS, stalks=((-.12, .10, 1), (.70, .10, .8)), reach=1.34, pupil=(.42, .42), feel="stiff", lean=(-3, 0, 0), gaze=(0, 0), turn=-14)),
        (hit + .16, dict(loc=(.012, 0, .066), lean=(0, 9, 0), squash=.06, wag=-20, head=(0, 4, 4))), (.62, dict(lean=(0, -6, 0), mouth=.22, stalks=((-.02, -.05, 1), (.30, -.05, 1)), reach=1.05, wag=24, squash=.0, gaze=(12, 0))),
        (.86, dict(squash=.15, lean=(0, 10, 0), stalks=((-.30, .0, 1), (.75, .0, .8)), reach=1.42, mouth=.95, wide=.62, pupil=(.38, .38), wag=-18, gaze=((-6, 2), (6, 2)), claws=dict(L=((-.180, -.010, .285), (-.8, .10, .7)), R=((.175, -.010, .285), (.8, .10, .7)))))], T)
    B = [(ball(1.0, film_mat(), n=20), a, np.random.RandomState(40 + i)) for i, a in enumerate([hit + .02 + .012 * k for k in range(9)] + [.88 + .012 * k for k in range(10)])]; B = [(o, a, r.uniform(-.09, .05), r.uniform(.05, .16), r.uniform(.005, .013), r.uniform(-.06, .0)) for o, a, r in B]
    def puff(t):   # the air that leaves him
        m = V((d.root.matrix_basis @ d.up.matrix_basis @ d.he.matrix_basis) @ Vector((0, -.095, -.02)))
        for o, a, x, z, r, y in B: k = t - a; o.hide_render = k <= 0; o.location = m + (x * (1 - math.exp(-k * 7)) * 1.6, y - .03, z * k * 2.2 + .5 * k * k); o.scale = (r * min(max(k, .001) / .05, 1),) * 3
    return dict(act=[*env, c, d, Follow(puff), Bubbles(14, 6, (.16, .36), (-.2, .3))], cam=camera_path([(-.3, dict(p=(-.03, 0, .40), w=.58, v=.44, az=-9, el=0, roll=-3)), (hit - .05, dict(p=(.022, 0, .43), w=.54, v=.455, az=2, roll=2, el=2)), (.60, dict(az=6, roll=-1)), (.88, dict(az=4, w=.50, roll=2, v=.45, p=(.022, 0, .455)))], T, 1.7, shake=((hit, .014), (.90, .007))), focus=(0, -.04, .42), fstop=5.6)


def x8(T):   # arm's length, one look at him, and out with the wrong name
    env = tank_(front=-.7, near=((-.20, -.26, .12),), castle_=(-.26, .36), light="amber"); lit((-.02, 0, .42), 26); c, d = craig_((-.045, 0, .02)), dennis((.150, -.205, .0)); hold_ = dict(L=((-.120, -.100, .160), (.60, -.80, -.05)), R=((.150, -.080, .185), (.35, -.92, .20))); up_ = dict(L=((-.045, -.118, .215), (.5, .3, .6), "open", (.3, -.5, .8)), R=((.045, -.118, .215), (-.5, .3, .6), "open", (-.3, -.5, .8))); W = VO.said(8, "Dan")
    c.act([(-.5, dict(face="proud", curve=1.0, wide=1.2, pupil=(1.4, 1.4), turn=14, lean=(14, 9, 0), head=(12, 0, 16), squash=-.08, claws=hold_, hands=up_, stalks=((-.15, -.35, .9), (.10, -.35, .9)), gaze=(12, -4), feel="back", blush=.7)),
        (-.03, dict(face="joy", mouth=.7, lean=(-8, -6, 0), head=(-8, 0, -6), squash=.09, stalks=((-.16, -.05, 1), (.16, -.05, 1)), reach=1.38, gaze=(7, -2), feel="up", blush=1.0)), (.36, dict(face="proud", curve=1.0, wide=1.30, pupil=(1.4, 1.4), head=(1, -8, 6), lean=(0, -2, 0), squash=-.02, reach=1.20)), (.50, dict(head=(-4, -8, 2), squash=.03))], T); c.say(W, VO.start(8), amp=1.2, nod=.6)
    d.act([(-.5, dict(face="calm", turn=170, claws=LOWC, stalks=CLOSE, lean=(-4, 0, 0), feel="droop")), (.02, dict(lean=(6, 7, 0), stalks=((-.25, .3, 1), (.25, .3, 1)))), (.20, dict(lean=(-4, -6, 0), stalks=CLOSE)), (.40, dict(lean=(3, 5, 0), head=(0, 0, 8)))], T)
    return dict(act=[*env, c, d, Bubbles(12, 9, (.12, .30), (-.1, .3))], cam=camera_path([(-.4, dict(p=(-.030, 0, .43), w=.46, v=.44, az=-9, el=3, roll=4)), (-.02, dict(w=.40, az=2, roll=-2, p=(-.040, 0, .462))), (.38, dict(w=.355, az=5, roll=2, p=(-.038, 0, .452)))], T, 1.8), focus=(-.03, -.09, .46), fstop=3.5)


def x9(T):   # Craig rocks him and pats him. Only Dennis's body goes along: his head stays where it is, and his eyes find us
    env = tank_(front=-.7, near=((.21, -.26, .13),), castle_=(.30, .38), plants=((-.33, .26), (.18, .30)), light="night"); lit((.03, 0, .42), 26); d, c = dennis((.050, .02, .035), .96), craig_((-.155, -.185, -.035)); arms = dict(L=((-.150, -.02, .150), (-.45, -.10, .8)), R=((.150, .0, .130), (.65, .20, .7)))
    rock = [(-.5, 0), (-.10, 9), (.22, -9), (.54, 8), (.86, -7), (1.10, 5)]; pats = (.60, .92)
    d.act([(-.5, dict(face="calm", curve=-.05, wide=.9, mouth=0, turn=-6, claws=arms, stalks=CLOSE, gaze=(-24, -2), pupil=(.95, .95), head=(-3, 0, -8))), (-.10, dict(lean=(-2, 9, 0))), (.15, dict(gaze=(0, 0), head=(0, 0, 0))), (.22, dict(lean=(-2, -9, 0))), (.40, dict(lids=(10, -50), guard=0, curve=-.45, wide=.80, pupil=(.85, .85))), (.54, dict(lean=(-2, 8, 0))), (.62, dict(squash=-.06)), (.72, dict(squash=0)), (.86, dict(lean=(-2, -7, 0))),
        (.94, dict(squash=-.06)), (1.04, dict(squash=0, feel=("droop", "droop"))), (1.10, dict(lean=(-2, 5, 0)))], T)
    l = d.B["lean"][:, 1]; d.B["head"][:, 1] -= l; d.B["loc"][:, 0] -= np.sin(np.radians(l)) * .25 * d.size; d.B["loc"][:, 2] -= .7 * d.B["squash"][:, 0] * .26 * d.size; d.simulate()   # the pats go into his body; the face hardly moves, that is the joke
    U = 200; R_ = ((.100, -.100, .190), (.30, -.93, .10)); arm = lambda up: dict(L=(near_of(c, U, V(.062 + .014 * up, -.112, .196 + .014 * up)), away(U, (.85, .48, -.14 + .42 * up))), R=R_)
    c.act([(-.5, dict(face="proud", turn=U, claws=arm(.1), stalks=((.40, .15, 1), (.50, .15, 1)), feel=("stiff", "back"), blush=1.0))] + [(a, dict(lean=(3, -b * .8, 0), head=(4, 0, b * 1.3))) for a, b in rock[1:]] + [(x, dict(claws=arm(u))) for p in pats for x, u in ((p - .16, 1), (p - .03, -.1))], T)
    return dict(act=[*env, c, d, Bubbles(12, 12, (.14, .30), (-.1, .3))], cam=camera_path([(-.4, dict(p=(.045, 0, .47), w=.46, v=.42, u=.54, az=7, el=2, roll=-3)), (.05, dict(w=.40, az=1, roll=0)), (.36, dict(w=.335, p=(.045, 0, .468), u=.555))], T, 1.0), focus=(.045, -.08, .47), fstop=3.2)
SHOTS = dict(x6=x6, x7=x7, x8=x8, x9=x9)
