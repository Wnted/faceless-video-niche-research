"""Castle, short version: 13, 14, 15 and 16, the ruling (docs/castle-short.md).
    python3 src/castle_short_court.py --pic 14 --out DIR [--at 20.8,21.5] [--scale .5625] [--samples 10]
Every function builds its picture once and returns frame(t); t = seconds of the short version. SHORT and CUES_SHORT are what the film program takes.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_base import *
import castle_people as P
import castle_props as Q
from castle_props import cyl
from castle_film import sound, _band, _grains, _t, SR
from castle_short_end import one_brow, reach
TOP = 2.2                       # top of the bench
TOY = (-.475, .02)              # where the toy castle stands on it, the same in 13 to 16
HINGE = (TOY[0], -.082, 2.222)  # its drawbridge turns here
ARM = .075                      # length of the two brass arms between hinge and plate
FLAP = 2.283                    # height of the middle of a toy bale that lies on the drawbridge
LAST = (-.378, -.165, FLAP)     # the last bale, 13 (end) to 15 (start)
FACE = (-.40, .055, 3.12)       # his head in 13 and 15
REST = ((-.875, .15, TOP + .10), (0, -.45, -1), (-.10, -1, -.55))   # his other hand, on the bench beside the board of the toy


class Toy:
    """The toy castle: two towers and the front between them, with a flat back and no flag (his chest has to fit behind it and his nose over it), and its drawbridge on two chains.
    set(k): 0 = the bridge is down, planks up, and carries the straw; 1 = it has snapped up against the front, and its underside is the plate JUST FINISHED."""
    def __init__(s, up=0.0):   # up: it stands on something that high
        s.at = V(HINGE) + [0, 0, up]; s.g = Q.toy_castle((*TOY, TOP + up), 0, w=.54, tag=False, wings=(0, 0), flags=()); s.g.scale.y = .58; s.h = empty(tuple(s.at)); brass, oak = Q.metal_mat("#c9973c"), Q.wood_mat("#5a3418", "#9a6436", 1.0, 2)
        Q.finished_plate((0, -.006, ARM + .105), parent=s.h); cyl(.0065, .40, brass, (-.20, 0, 0), (0, PI / 2, 0), s.h, n=16)
        for i in range(7): box((.0585, .010, .206), oak, (-.18 + .06 * i, .0045, ARM + .105), parent=s.h, bev=.002)
        for x in (-.15, .15): box((.016, .007, ARM + .18), brass, (x, .012, ARM / 2 + .085), parent=s.h, bev=.002); box((.034, .014, .022), brass, (TOY[0] + x, HINGE[1] + .008, s.at[2] - .004), bev=.003); [cyl(.004, .004, brass, (x, .017, ARM + z), (PI / 2, 0, 0), s.h, n=10) for z in (.03, .12)]
        m = Q.metal_mat("#6f6a60", .35, .5, "#2d2620"); s.chain = []; a = np.arange(14) * 2 * PI / 14; link = tubes([([(.0062 * math.cos(u), 0, .0105 * math.sin(u)) for u in np.r_[a, a[:2]]], .0021, "#ffffff")], m, 8); link = hide(link)
        for sg in (-1, 1):
            hook = V(TOY[0] + sg * .204, -.004, 2.612 + up); ring_ = tubes([([(hook[0] + .014 * math.cos(u), hook[1] - .004, hook[2] + .014 * math.sin(u)) for u in np.r_[a, a[:2]]], .0038, "#ffffff")], brass, 8); cyl(.021, .006, brass, tuple(hook + [0, .004, 0]), (PI / 2, 0, 0), n=20); s.chain.append((sg, hook, [K.link(bpy.data.objects.new("link", link.data), None) for _ in range(38)]))
            tubes([([(sg * .205 + .009 * math.cos(u), -.004 + .009 * math.sin(u), ARM + .206) for u in np.r_[a, a[:2]]], .0028, "#ffffff")], brass, 8, s.h)
        s.set(0)

    def set(s, k, shake=0.0):   # the chain runs into the tower as the bridge goes up, so only the links between the two rings show
        a = PI / 2 * (1 - k) + shake; s.h.rotation_euler = (a, 0, 0); c, q = math.cos(a), math.sin(a)
        for sg, hook, links in s.chain:
            y, z = -.004, ARM + .212; end = s.at + [sg * .205, y * c - z * q, y * q + z * c]; d = hook - end; l = float(np.linalg.norm(d)); u = d / l; R = np.array(Vector(u).to_track_quat("Z", "Y").to_matrix())
            for i, o in enumerate(links):
                p = .008 + .0165 * i; o.hide_render = o.hide_viewport = p > l - .006; place(o, R @ turn(90 * (i % 2)), end + u * p)
        return s


DAINTY = {**{k: GRIPS["pinch"][3][k] for k in (0,)}, 1: [(.112, .002), (.158, .006), (.190, -.012), (.208, -.038)], 2: [(.110, .004), (.156, .016), (.192, .010), (.218, -.008)], 3: [(.108, .006), (.142, .026), (.172, .030), (.196, .020)]}


def dainty(j, q):   # grip "dainty": thumb and first finger meet at the same point as in "pinch", the other three stand off: he does not want straw on his robe
    old = GRIPS["pinch"]; GRIPS["pinch"] = (*old[:3], DAINTY); j._grips[q, "dainty"] = hand(1 if q == "l" else -1, "pinch", j.SKIN, j.skin, j.h * .68, j.hands[q]); GRIPS["pinch"] = old


def judge(mouth=.072):   # for close pictures: a wider mouth, a little lower, or his nose hides it
    j = P.Judge(); j.M = dict(z=.072, w=mouth, r=.0105, c="#8a3c38"); [dainty(j, q) for q in "l"]; return j


HOLD = (.110, 0, .047)   # where on the bale he pinches it: the upper corner of its right end


def takes(j, T, k, face=FACE, **kw):   # the judge over the toy with the last bale in his left hand. T: the point he pinches; k: 0 = he reaches in from the side, 1 = he holds it up. His chest is turned so that this shoulder comes forward
    up = lambda p, q: tuple(blend(p, q, k))
    j.over_bench(tuple(face), **{**dict(lean=55, yaw=-31, work="l", hand=j.pinch("l", tuple(T), (-1, .05, -.35), up((-.36, -.20, -1), (-.30, -.25, -1))), grip="dainty", elbow=up((1, 0, .35), (1, .1, .7)), rest=REST), **kw})


def hang(o, T, R):   # puts a bale so that its pinched edge is at T
    o.rotation_euler = Matrix(np.asarray(R).tolist()).to_euler(); o.location = tuple(V(T) - np.asarray(R) @ V(HOLD))


# ================================================================ 13
def picture_13():
    """He leans over the toy castle, whose front is hidden behind five toy bales, and wipes the straw off with the back of his hand. Four fall over the edge, one stays."""
    Q.court(table=False, chair=False, back=False, pews=False, beam=(-1.6, -1.2)); toy = Toy(); j = judge(); camera((-1.75, -2.5, 2.75), (-.42, .1, 2.5), 46); X, Y, Z = TOY[0], LAST[1], FLAP; h = .098
    last = Q.toy_bale(LAST, (0, 0, .10), 1); W = [((X - .108, Y + .004, Z), .03, 0), ((X + .100, Y - .004, Z + h), -.07, 2), ((X - .106, Y + .006, Z + h), .10, 1), ((X - .01, Y, Z + 2 * h), .05, 0)]; bales = [Q.toy_bale(p, (0, 0, a), i) for p, a, i in W]
    S0, S1 = 19.58, 19.90; hx = lambda t: lerp(-.20, -1.00, ease(t, S0, S1)); r = np.random.default_rng(4); fly = []
    for p, a, i in W:   # the moment the back of his hand gets to each of them
        ts = np.linspace(S0, S1, 200); c = ts[np.argmax([hx(t) - .06 < p[0] + .095 for t in ts])]; fly.append((c, V(r.uniform(-1.5, -1.1), r.uniform(-1.05, -.75), .55 + 2.2 * (p[2] - Z)), V(r.uniform(-7, -3), r.uniform(-9, -4), r.uniform(-4, 4))))

    fall = Falling([(c, tuple(V(W[i][0]) + [-.08, -.03, 0]), (.05, .03, .04), (-1.3, -.8, 1.5), (.5, .4, .6), 28) for i, (c, _, _) in enumerate(fly)], seed=6, floor=-3, thick=.42, sink=(3.2, 4.6))   # loose stalks go with them

    def frame(t):
        fall.set(t); toy.set(0, .012 * math.sin(max(0, t - S1) * 40) * math.exp(-max(0, t - S1) * 9) * (t > S1)); lean = ease(t, 18.78, 19.36); up = ease(t, 19.20, 19.56); back = ease(t, S1 + .02, S1 + .42)
        x = hx(t); s = ease(t, S0, S1); p = blend((-.80, -.02, 2.52), (-.20, -.19, 2.475), up) if t < S0 else (x, -.19 - .06 * math.sin(PI * s), 2.475 + .065 * s - .05 * math.sin(PI * s)); p = V(p) + V(0, -.05, .20) * math.sin(PI * up) * (t < S0); p = blend(tuple(p), (-.96, -.12, 2.50), back)   # over the straw on the way there
        j.over_bench(tuple(blend((-.40, .22, 3.20), FACE, lean)), lean=lerp(46, 55, lean), yaw=lerp(10, 27, up) - 11 * back, look_at=(-.50 - .15 * back, -1.0, 2.35), work="r", hand=(tuple(p), (1, -.15, .1), (.12, -.75, -.75)), grip="flat", elbow=(-1, .1, .6), rest=((lerp(-.11, -.055, lean), lerp(.22, .10, lean), TOP + .045), (0, 0, -1), (-.25, -1, -.06)))
        j.face(look=(.1 - .35 * s, -.55), lid=.48, brow=(.55, .05), mouth="flat")
        for o, (q, a, i), (c, v, w) in zip(bales, W, fly):
            u = max(0, t - c); o.location = tuple(V(q) + v * u - [0, 0, 4.905 * u * u]); o.rotation_euler = (w[0] * u, w[1] * u, a + w[2] * u)
        print("13 reach", {q: round(j.reach(q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("r"), 2), "low", round(min(o.location.z for o in bales), 2))
    return frame


# ================================================================ 14
def step(x, y0, y1, w=.78, h=.35):   # oak step in front of the bench: two boards with a nosing, a panelled front
    g = empty((x, 0, 0)); a, m = Q.wood_mat("#9a642f", "#d9a868", 1.0, 0), Q.wood_mat("#a8713a", "#e4b67c", 1.0, 2); d = y1 - y0; box((w, d, h - .04), m, (0, (y0 + y1) / 2, (h - .04) / 2), parent=g, bev=.004); Q.panelling(-w / 2, w / 2, h - .05, y0, g, n=2, d=.03)
    for i in range(2): box((w + .07, d / 2 + .02 - .004, .045), a, (0, y0 - .02 + (d / 2 + .02) * (i + .5), h - .0225), parent=g, bev=.010)


def armful(L=.60, W=.24, H=.31, n=7000, seed=5):   # the bale he holds: as the toy ones, but big enough to show that it is straw. Origin: its middle
    r = np.random.RandomState(seed); f = r.randint(0, 6, n); q = r.uniform(-.5, .5, (n, 3)); ax = f // 2; q[np.arange(n), ax] = np.where(f % 2, .5, -.5) * r.uniform(.93, 1.02, n); S = V(L, W, H); D = r.normal(size=(n, 3)) * [1.4, .75, .6]; D[np.arange(n), ax] *= .28; no = np.zeros((n, 3)); no[np.arange(n), ax] = np.sign(q[np.arange(n), ax]); g = empty()
    strands(q * S, D, -no, r.uniform(.05, .13, n), r.uniform(.0015, .0027, n), straw_colours(r, n), straw_mat(), r.uniform(0, .005, n), rings=4, name="armful", parent=g); box(S * .94, core_mat(), parent=g, bev=.012); T = []
    for x in (-.27, .27): y, z = W / 2 + .003, H / 2 + .003; T.append(([(x * L, -y, -z), (x * L, -y, z), (x * L, y, z), (x * L, y, -z), (x * L, -y, -z)], .0034, "#c8401f"))
    tubes(T, K.mat("#c8401f", .7), 8, g); return g


X14 = -.30


def picture_14():
    """Both faces: the farmer on a low step in front of the bench, the judge leaning out beside him. The judge's own hand sets a builder's helmet on his cap by its rim; he holds the straw that is labelled BUILDING WORK."""
    Q.court(table=False, chair=False, pews=False, beam=(-.6, -1.6)); step(X14, -.98, -.10); j = P.Judge(); f = Q.grips(P.Farmer(), l="flat", r="flat"); b = armful(); lab = Q.building_label(w=.48, string=.04); lab.parent = b; lab.location = (.01, -.137, -.028); lab.rotation_euler = (-.03, .035, 0); hat = Q.helmet(size=1.06); ON = 21.15
    for p, e, i, o in (((.62, -.62, .21), (0, 0, .06), 1, .3), ((.86, -.60, .63), (0, 0, -.10), 2, .3), ((.98, -.98, .21), (0, 0, 1.45), 0, .3), ((.84, -.60, 1.05), (0, 0, .13), 0, .3)): bale(p, e, i, old=o)   # the straw itself, brought into court
    camera((.85, -4.35, 1.86), (.05, -.4, 1.795), 44)

    def frame(t):
        k = ease(t, 20.86, ON, "in"); hit = max(0, t - ON); bump = math.exp(-hit * 12) * (t >= ON); c = V(X14 + .03, -.93, 1.545 - .012 * bump); sq = lambda x: tuple(c + [x, .02, -.03])
        f.pose(at=(X14, -.46), z=.35, foot_l=(X14 + .17, -.44, 24, .35), foot_r=(X14 - .17, -.49, -8, .35), yaw=8, lean=-2, head=(4, 2 + 4 * bump, 0), low=.018 * bump, hand_l=(sq(.295), (-1, 0, .05), (-.1, -1, .25)), hand_r=(sq(-.295), (1, 0, .05), (.1, -1, .25)), elbow_l=(1, .3, -.8), elbow_r=(-1, .3, -.8)); f.face(look=(lerp(0, .25, ease(t, ON, ON + .08)), lerp(-.05, .85, ease(t, ON, ON + .08))), lid=.25, brow=(.3 + .7 * ease(t, ON, ON + .06), .35), mouth="flat")
        b.location, b.rotation_euler = c, (0, 0, .13)
        H = f.head.matrix_world; g = V(H @ Vector((0, .01, .585))) + V(.13, -.02, .24) * (1 - k); hat.location = g; e = H.to_euler(); hat.rotation_euler = (e.x, e.y + .30 * (1 - k), e.z); bpy.context.view_layer.update(); rim = V(hat.matrix_world @ Vector((.352, -.06, .012)))
        j.over_bench((.44, -.12, 3.05), lean=70, yaw=32, look_at=(X14 + .1, -1.5, 2.45), work="r", hand=j.pinch("r", tuple(rim), (-.75, .05, .55), (-.55, -.15, -.80)), grip="pinch", elbow=(1, .2, .1), rest=((.75, .0, TOP + .045), (0, 0, -1), (.1, -1, -.06))); j.face(look=(-.35, -.55), lid=.4, brow=(.2, .1), mouth="smug")
        print("14 reach", {q: round(j.reach(q), 2) for q in "lr"}, {q: round(reach(f, q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("r"), 2), "rim", np.round(rim, 2))
    return frame


# ================================================================ 15
TAKE, OFF, SNAP = 22.06, 22.28, 22.19
UP15 = V(-.125, -.27, 2.69)     # where he holds up the end of the bale


def picture_15():
    """Close: his face right above the toy castle. Two fingers take the last bale off the drawbridge; without the weight it snaps up, and its underside says JUST FINISHED."""
    Q.court(table=False, chair=False, back=False, pews=False, beam=(-1.6, -1.2)); toy = Toy(); j = judge(); last = Q.toy_bale(kind=1); camera((-.82, -2.9, 2.60), (-.34, .02, 2.585), 55); T0 = V(LAST) + turn(5.7) @ V(HOLD)

    def frame(t):
        k = ease(t, TAKE, OFF); T = T0 * (1 - k) + UP15 * k + V(.05, -.17, .04) * math.sin(PI * k); sw = math.exp(-max(0, t - OFF) * 15) * math.sin(max(0, t - OFF) * 24) * 8
        takes(j, T, k, look_at=(-.50, -2.0, 2.60)); j.face(look=(-.05, -.75), lid=.42, brow=(-.2, -.1), mouth="flat")
        u = max(0, t - SNAP); toy.set(ease(t, SNAP, SNAP + .10, "in"), .16 * math.exp(-max(0, u - .10) * 16) * abs(math.sin(max(0, u - .10) * 30)))
        hang(last, T, turn(5.7 * (1 - k) - 14 * k) @ turn(0, 0, -66 * k + sw)); print("15 reach", {q: round(j.reach(q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("l"), 2))
    return frame


# ================================================================ 16
FALL, LAND = 23.62, 24.12


def picture_16():
    """The same bench a moment later, the year tower beside the toy castle on it. The straw is gone, so the little castle falls back to START and lands on her label WHEN IT'S FINISHED, right beside JUST FINISHED."""
    Q.court(table=False, chair=False, back=False, pews=False, beam=(-.6, -1.6)); toy = Toy(.06); toy.set(1); box((.72, .30, .06), Q.wood_mat("#5a3418", "#9a6436", 1.0, 0), (TOY[0] + .01, .07, TOP + .03), bev=.008); k = .885; tw = Q.YearTower((.402, .16), z=TOP + .06, mud=False, legs=False, short=True); tw.root.scale = (k,) * 3; q = 1.08; tw.label.root.scale = (q, 1, q); tw.label.root.location = (.03 * (1 - q), 0, .42 * (1 - q));   # her label a tenth bigger: 40 pixels high on the phone
    box((.80, .26, .06), Q.wood_mat("#5a3418", "#9a6436", 1.0, 0), (.402, .20, TOP + .03), bev=.008); j = judge(); last = Q.toy_bale(kind=1); camera((.65, -4.15, 2.94), (.195, .07, 2.905), 45.8)

    def frame(t):
        pos = 4 * (1 - ease(t, FALL, LAND, "lin") ** 1.7); lit = [1.0 if pos >= i + .5 else 0.0 for i in range(4)]; jolt = math.exp(-max(0, t - LAND) * 14) * (t >= LAND)
        tw.set(pos, lit, float(t >= 24.69), float(t < 23.49), 0, 5 * jolt, 0, float(t >= 24.15), True); g = ease(t, 24.15, 24.42); T = V(-.09, -.28, 3.05)
        takes(j, T, 1, face=V(FACE) + [0, .0, .11], elbow=(0, 1, .6), look_at=tuple(blend((-.50, -2.0, 2.60), (.38, -1.7, 2.50), g))); j.face(look=blend((-.05, -.75), (.75, -.75), ease(t, 24.13, 24.25)), lid=.42 - .12 * g, brow=(-.2, -.1), mouth="flat"); one_brow(j, 0, .03 * g)
        hang(last, T, turn(-14) @ turn(0, 0, -66)); print("16 reach", {q: round(j.reach(q), 2) for q in "lr"})
    return frame


# ================================================================ sounds
def _ring(d, parts, seed=1, click=.0):   # a struck thing: (Hz, loudness, how fast it dies), ... and a short click of noise
    t = _t(d); y = sum(a * np.sin(2 * PI * f * t) * np.exp(-t * k) for f, a, k in parts); return (y + click * np.random.default_rng(seed).normal(size=len(t)) * np.exp(-t * 700)) * np.minimum(t / .0008, 1) * np.minimum((d - t) / .01, 1)


@sound
def room_cough():   # one dry cough far down in the courtroom: two pushes of air, then the echo of the hall
    y = np.zeros(int(SR * .9)); r = np.random.default_rng(8)
    for at, d, a in ((0, .13, 1.0), (.19, .16, .7)): t = _t(d); n = _band(r.normal(size=len(t)), 350, 1500) + .5 * _band(r.normal(size=len(t)), 1500, 3400); v = np.sign(np.sin(2 * PI * np.cumsum(170 - 260 * t) / SR)) * .25; i = int(at * SR); y[i:i + len(t)] += a * (n + _band(v, 200, 1400)) * np.minimum(t / .006, 1) * np.exp(-t * 20)
    for at, a in ((.047, .30), (.083, .22), (.131, .14)): i = int(at * SR); y[i:] += a * y[:-i]
    return _band(y, 200, 2800)
@sound
def straw_tap(): t = _t(.14); y = np.sin(2 * PI * (110 * t + 2.2 * (1 - np.exp(-t * 40)))) * np.exp(-t * 48); g = _grains(.08, 60, lambda x: (1 - x) ** 2, 1200, 8000, 7); y[:len(g)] += .7 * g[:len(y)]; return y
@sound
def straw_plip(): g = _grains(.09, 46, lambda x: 1 - x, 1800, 9500, 11); y = _ring(.16, ((620, .5, 60), (1240, .2, 90)), 3); y[:len(g)] += .9 * g[:len(y)]; return y
@sound
def plastic_bonk(): return _ring(.34, ((212, 1.0, 17), (437, .75, 24), (733, .45, 34), (1190, .28, 52), (1870, .12, 80)), 5, .35)   # empty hard shell on a head
@sound
def plate_clap():   # enamel plate against stone, then the chains
    y = _ring(.5, ((890, .5, 26), (1430, .4, 30), (2310, .30, 38), (3650, .15, 55), (150, .9, 40)), 9, .5); r = np.random.default_rng(12)
    for at in (.06, .085, .12, .15, .20): c = _ring(.05, ((r.uniform(4200, 6800), .16, 130), (r.uniform(2600, 3800), .10, 140))); i = int(at * SR); y[i:i + len(c)] += c * (1 - at * 3)
    return y
@sound
def lamp_tink(): return _ring(.30, ((3120, .6, 30), (4870, .35, 42), (7350, .15, 70)), 2, .25)
@sound
def ratchet_click(): return _ring(.07, ((1650, .5, 110), (2700, .35, 150), (420, .6, 90)), 4, .6)
@sound
def castle_thud(): t = _t(.4); return np.sin(2 * PI * (62 * t + 1.6 * (1 - np.exp(-t * 28)))) * np.exp(-t * 13) + _ring(.4, ((340, .35, 45), (910, .18, 70)), 6, .35)
@sound
def dull_bell(): return _ring(1.4, ((233, 1.0, 3.6), (466, .35, 5.5), (554, .45, 6.5), (699, .22, 8), (1105, .10, 14)), 7, .10)


CUES_SHORT = {   # second of the film, sound, loudness
    "13": [(18.85, "creak", .5), (19.06, "room_cough", .35), (19.60, "straw_rustle", .9), (20.33, "straw_tap", .5), (20.41, "straw_tap", .4), (20.47, "straw_tap", .5), (20.56, "straw_tap", .35)],
    "14": [(20.84, "whoosh", .3), (21.15, "plastic_bonk", 1.0)],
    "15": [(22.08, "straw_plip", .6), (22.29, "plate_clap", .8)],
    "16": [(23.49, "lamp_tink", .6), (23.62, "ratchet_click", .5), (23.84, "ratchet_click", .5), (23.95, "ratchet_click", .55), (24.04, "ratchet_click", .6), (24.12, "castle_thud", .9), (24.69, "dull_bell", .8)]}


PICS = {"13": (picture_13, 19.75, 18.78, 20.76), "14": (picture_14, 21.5, 20.76, 21.88), "15": (picture_15, 22.9, 21.88, 23.40), "16": (picture_16, 24.9, 23.40, 25.35)}
SHORT = {k: v[0] for k, v in PICS.items()}
if __name__ == "__main__": short_main(PICS, __doc__)
