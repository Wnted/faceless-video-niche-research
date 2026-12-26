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
BOOKS = .30                     # two law books on the bench, the toy castle stands on them: so the caption lies over their spines and not over the toy
BASE = TOP + BOOKS
TOY = (-.475, .02)              # where the toy castle stands, the same in 13 and 15
HINGE = (TOY[0], -.082, BASE + .022)  # its drawbridge turns here
ARM = .075                      # length of the two brass arms between hinge and plate
FLAP = BASE + .083              # height of the middle of a toy bale that lies on the drawbridge
LAST = (-.572, -.165, FLAP)     # the last bale, 13 (end) to 15 (start): at the left end of the drawbridge
FACE = (-.40, .055, 3.37)       # his head in 13 and 15


def dyed(f, *a, woods=("#2b170d", "#6b3f22"), wall="#1f4a3c", cloth=None, **k):   # builds something of the props with darker wood, a green wall or another cloth
    old = Q.wood_mat, Q.wall_mat, Q.cloth_mat; Q.wood_mat = lambda d, l, *r: old[0](*woods, *r); Q.wall_mat = lambda c=None: old[1](wall)
    if cloth: Q.cloth_mat = lambda c, *r: old[2](cloth, *r)
    try: return f(*a, **k)
    finally: Q.wood_mat, Q.wall_mat, Q.cloth_mat = old


def room(rim=(-1.5, 1.7, 4.6), aim=(-.4, .1, 3.5), power=150, y=2.3, bench=True, **kw):
    """The courtroom of 13 to 16: deep green panels in dark oak with a gold line behind the judge, a dark oak bench. rim: warm lamp behind him, it draws the edge of the wig."""
    dyed(Q.court, table=False, chair=False, back=False, pews=False, front=False, bench=bench, **kw); oak = [Q.wood_mat("#2b170d", "#6b3f22", 1.0, i) for i in (0, 2)]; gold = Q.metal_mat("#c9973c", .3, .3); green = Q.wall_mat("#1d4a3a"); g = empty((0, y, 0)); w = .98
    box((7.4, .06, 6.4), green, (0, .03, 3.2), parent=g, bev=0)
    for i in range(-4, 5): box((.17, .10, 6.4), oak[1], (i * w - .12, -.04, 3.2), parent=g, bev=.012); box((.07, .13, 6.4), oak[1], (i * w - .12, -.05, 3.2), parent=g, bev=.02)
    for z, h, d in ((1.05, .16, .16), (2.62, .15, .12), (4.62, .22, .16)): box((7.4, d, h), oak[0], (0, -d / 2, z), parent=g, bev=.016)
    for i in range(-4, 4):
        c = (i + .5) * w - .12
        for a, b in ((2.80, 4.40), (1.24, 2.44)):
            for dx in (-1, 1): box((.016, .014, b - a), gold, (c + dx * .32, -.006, (a + b) / 2), parent=g, bev=.004)
            for z in (a, b): box((.656, .014, .016), gold, (c, -.006, z), parent=g, bev=.004)
    K.area(rim, aim, power, .5, "#ffc978", spread=70); return g


def books(x=-.485, y=.185):   # two fat law books with their spines to us
    g = []
    for i, (c, t) in enumerate((("#1c3f66", .03), ("#7d1418", -.02))): b = dyed(Q.law_book, cloth=c); b.matrix_world = Matrix.Translation((x + .012 * i, y, TOP + .076 + .150 * i)) @ Matrix(np.asarray(turn(math.degrees(t))).tolist()).to_4x4() @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); g.append(b)
    return g


class Toy:
    """The toy castle: two towers and the front between them, with a flat back and no flag (his chest has to fit behind it and his nose over it), and its drawbridge on two chains.
    set(k): 0 = the bridge is down, planks up, and carries the straw; 1 = it has snapped up against the front, and its underside is the plate JUST FINISHED."""
    def __init__(s):
        s.at = V(HINGE); s.g = Q.toy_castle((*TOY, BASE), 0, w=.54, tag=False, wings=(0, 0), flags=()); s.g.scale.y = .58; s.h = empty(tuple(s.at)); brass, oak = Q.metal_mat("#c9973c"), Q.wood_mat("#5a3418", "#9a6436", 1.0, 2)
        plate = Q.finished_plate((0, -.006, ARM + .105), parent=s.h)
        for o in plate.children:   # dull ink: shiny letters turned grey in the light of the windows
            if o.type == "FONT": n = next(q for q in o.data.materials[0].node_tree.nodes if q.type == "BSDF_PRINCIPLED"); n.inputs["Coat Weight"].default_value = 0; n.inputs["Roughness"].default_value = .9; n.inputs["Specular IOR Level"].default_value = .1
        cyl(.0065, .40, brass, (-.20, 0, 0), (0, PI / 2, 0), s.h, n=16)
        for i in range(7): box((.0585, .010, .206), oak, (-.18 + .06 * i, .0045, ARM + .105), parent=s.h, bev=.002)
        for x in (-.15, .15): box((.016, .007, ARM + .18), brass, (x, .012, ARM / 2 + .085), parent=s.h, bev=.002); box((.034, .014, .022), brass, (TOY[0] + x, HINGE[1] + .008, s.at[2] - .004), bev=.003); [cyl(.004, .004, brass, (x, .017, ARM + z), (PI / 2, 0, 0), s.h, n=10) for z in (.03, .12)]
        m = Q.metal_mat("#6f6a60", .35, .5, "#2d2620"); s.chain = []; a = np.arange(14) * 2 * PI / 14; link = tubes([([(.0062 * math.cos(u), 0, .0105 * math.sin(u)) for u in np.r_[a, a[:2]]], .0021, "#ffffff")], m, 8); link = hide(link)
        for sg in (-1, 1):
            hook = V(TOY[0] + sg * .204, -.004, BASE + .412); ring_ = tubes([([(hook[0] + .014 * math.cos(u), hook[1] - .004, hook[2] + .014 * math.sin(u)) for u in np.r_[a, a[:2]]], .0038, "#ffffff")], brass, 8); cyl(.021, .006, brass, tuple(hook + [0, .004, 0]), (PI / 2, 0, 0), n=20); s.chain.append((sg, hook, [K.link(bpy.data.objects.new("link", link.data), None) for _ in range(38)]))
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


HOLD = (.110, 0, .047)   # where on the bale he pinches it: the upper corner of its end


# ================================================================ 13
def picture_13():
    """He leans over the toy castle, whose front is hidden behind five toy bales, and wipes the straw off with the edge of his left hand, from right to left. Four fly at us in the frame in which he touches them, one stays."""
    room(beam=(-1.6, -1.2)); books(); toy = Toy(); j = judge(); camera((-1.35, -2.45, 2.98), (-.40, .1, 2.875), 50); X, Y, Z = TOY[0], LAST[1], FLAP; h = .098
    last = Q.toy_bale(LAST, (0, 0, .10), 1); W = [((X + .108, Y + .004, Z), .03, 0), ((X + .104, Y - .004, Z + h), -.07, 2), ((X - .106, Y + .006, Z + h), .10, 1), ((X + .01, Y, Z + 2 * h), .05, 0)]; bales = [Q.toy_bale(p, (0, 0, a), i) for p, a, i in W]
    S0, S1 = 19.58, 19.90; hx = lambda t: lerp(.02, -.57, ease(t, S0, S1)); r = np.random.default_rng(4); fly = []
    for p, a, i in W:   # the moment the palm gets to each of them
        ts = np.linspace(S0, S1, 200); c = ts[np.argmax([hx(t) - .04 < p[0] + .105 for t in ts])]; fly.append((c, V(-1.75 + 6.5 * (X - p[0]) * -1 + r.uniform(-.2, .2), r.uniform(-4.9, -4.2), 1.2 + 4.0 * (p[2] - Z)), V(r.uniform(-9, -4), r.uniform(-6, -3), r.uniform(-6, 6))))
    fall = Falling([(c, tuple(V(W[i][0]) + [-.04, -.03, 0]), (.05, .03, .04), (-1.1, -2.6, 1.6), (.7, .9, .7), 34) for i, (c, _, _) in enumerate(fly)], seed=6, floor=-3, thick=.42, sink=(3.2, 4.6))   # loose stalks go with them

    def frame(t):
        fall.set(t); toy.set(0, .02 * math.sin(max(0, t - S1) * 40) * math.exp(-max(0, t - S1) * 9) * (t > S1)); lean = ease(t, 18.78, 19.30); up = ease(t, 19.02, 19.46); down = ease(t, 19.02, 19.16); back = ease(t, S1 + .10, S1 + .50); s = ease(t, S0, S1)
        rest = V(-.02, .37, 2.56); go = V(.02, -.13, 2.68); p = rest * (1 - up) + go * up + V(.04, -.06, .10) * math.sin(PI * up) if t < S0 else V(hx(t), -.13 - .05 * math.sin(PI * s), 2.68 + .06 * s); p = p * (1 - back) + V(.08, -.12, 2.72) * back
        j.over_bench(tuple(blend((-.44, .40, 3.50), FACE, lean)), lean=lerp(38, 55, lean), yaw=lerp(-8, -26, up) - 16 * s + 14 * back, look_at=tuple(blend((-1.0, -1.5, 3.1), (-.50, -1.1, 2.55), down)), work="l", hand=(tuple(p + V(0, -.12, 0)), (-1, -.12, -.12), (-.18, -1, -.10)), grip="flat", elbow=(1, .1, -.6), rest=False)
        j.face(look=blend((-.05, .05), (.35 - .6 * s, -.55), down), lid=.36 + .08 * down, brow=(.55, .05), mouth="flat")
        for o, (q, a, i), (c, v, w) in zip(bales, W, fly):
            u = max(0, t - c); o.location = tuple(V(q) + v * u - [0, 0, 4.905 * u * u]); o.rotation_euler = (w[0] * u, w[1] * u, a + w[2] * u)
        print("13", t, "reach", {q: round(j.reach(q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("l"), 2), "touch", [round(c, 2) for c, _, _ in fly])
    return frame


# ================================================================ 14
def armful(L=.60, W=.24, H=.31, n=7000, seed=5):   # the bale he holds: as the toy ones, but big enough to show that it is straw. Origin: its middle
    r = np.random.RandomState(seed); f = r.randint(0, 6, n); q = r.uniform(-.5, .5, (n, 3)); ax = f // 2; q[np.arange(n), ax] = np.where(f % 2, .5, -.5) * r.uniform(.93, 1.02, n); S = V(L, W, H); D = r.normal(size=(n, 3)) * [1.4, .75, .6]; D[np.arange(n), ax] *= .28; no = np.zeros((n, 3)); no[np.arange(n), ax] = np.sign(q[np.arange(n), ax]); g = empty()
    strands(q * S, D, -no, r.uniform(.05, .13, n), r.uniform(.0015, .0027, n), straw_colours(r, n), straw_mat(), r.uniform(0, .005, n), rings=4, name="armful", parent=g); box(S * .94, core_mat(), parent=g, bev=.012); T = []
    for x in (-.27, .27): y, z = W / 2 + .003, H / 2 + .003; T.append(([(x * L, -y, -z), (x * L, -y, z), (x * L, y, z), (x * L, y, -z), (x * L, -y, -z)], .0034, "#c8401f"))
    tubes(T, K.mat("#c8401f", .7), 8, g); return g


X14, Z14 = -.32, .35            # where the farmer stands, how high the step under him is (it is behind the bales)
DROP, HIT, SLIP, PUSH = 21.12, 21.23, 21.27, 21.60
LET = (-.22, -.29, 2.79)        # where he lets go of it


def picture_14():
    """Both faces: the farmer behind the straw that was brought into court, cut at his waist, the judge leaning out over the bench beside him. The judge lets a builder's helmet drop on his cap; it slides over his eyes, and he pushes it up again with one finger. He holds the straw that is labelled BUILDING WORK."""
    room(rim=(1.6, 1.7, 4.4), aim=(.4, .1, 2.9), beam=(-.6, -1.6)); j = P.Judge(); f = Q.grips(P.Farmer(), l="flat", r="flat"); flat = f.hands["l"]; poke = P.hand(1, "poke", SKIN, f.skin, .0044); b = armful(); lab = Q.building_label(w=.48, string=.04); lab.parent = b; lab.location = (.01, -.137, -.028); lab.rotation_euler = (-.03, .035, 0); hat = Q.helmet(); hat.scale = (1.13, 1.13, 1.30)
    for p, e, i, o in (((-.62, -1.40, 1.00), (0, 0, .07), 1, .2), ((.46, -1.36, 1.02), (0, 0, -.09), 2, .2), ((-.10, -1.44, .60), (0, 0, .02), 0, .3)): bale(p, e, i, old=o)   # the straw itself, brought into court
    camera((.36, -3.62, 1.92), (-.055, -.4, 1.815), 44)

    def frame(t):
        hit = max(0, t - HIT); bump = math.exp(-hit * 11) * (t >= HIT); slip = ease(t, SLIP, SLIP + .09, "in"); up = ease(t, PUSH, PUSH + .12, "out"); arm = ease(t, 21.42, PUSH); c = V(X14 + .02, -.93, 1.585 - .008 * bump); sq = lambda x: tuple(c + [x, .02, -.03])
        b.location, b.rotation_euler = c, (0, 0, .13); one = arm > .02; f.hands["l"] = poke if one else flat; flat.hide_render, poke.hide_render = one, not one
        body = dict(at=(X14, -.46), z=Z14, foot_l=(X14 + .17, -.44, 24, Z14), foot_r=(X14 - .17, -.49, -8, Z14), yaw=8, lean=-2, head=(4, 2 + 9 * bump - 6 * up, 3 * slip * (1 - up)), low=.05 * bump, hand_l=(sq(.295), (-1, 0, .05), (-.1, -1, .25)), hand_r=(sq(-.295), (1, 0, .05), (.1, -1, .25)), elbow_l=(1, .3, -.8), elbow_r=(-1, .3, -.8)); f.pose(**body)
        fall = ease(t, DROP, HIT, "in"); hz = .72 - .21 * fall - .17 * slip + .125 * up - .02 * bump * (1 - slip); nod = math.radians(-6 * (1 - fall) + 15 * slip - 24 * up); lift = V(.05, -.02, .05) * (1 - ease(t, 20.76, 21.02)); [setattr(o, "hide_render", hz < .56) for o in f.cap]
        H = f.head.matrix_world; e = H.to_euler(); hat.location = V(H @ Vector((0, .01, hz))) + lift; hat.rotation_euler = (e.x + nod, e.y + .10 * (1 - fall) + .05 * slip, e.z); bpy.context.view_layer.update()
        if one:   # one finger under the front of the rim
            R = frame_(palm=V(-.35, 1, 0), finger=V(-.12, .20, 1)); tip = V(hat.matrix_world @ Vector((.300, -.20, -.006))) - [0, 0, .012]; goal = tip - R @ (V(.054, .224, .003) - V(0, .088, -.038)) * 1.32; f.pose(hand_l=(tuple(V(sq(.36)) * (1 - arm) + goal * arm), (-.35, 1, 0), (-.12, .20, 1)), elbow_l=(1, .1, -.7))
        f.face(look=(.05, blend(blend(-.05, .7, bump), .35, up)), lid=blend(.25, .30, up), brow=(.3 + .5 * bump, .35), mouth="flat")
        top = V(hat.matrix_world @ Vector((.10, .17, .212))); q = ease(t, DROP, DROP + .26); pt = top * (1 - q) + V(-.20, -.22, 2.72) * q if t < DROP else V(LET) * (1 - q) + V(-.20, -.22, 2.72) * q   # he holds it by the ridge on top and only opens his fingers
        j.over_bench((.355, -.10, 2.87), lean=66, yaw=26, look_at=(X14 + .35, -1.9, 2.45), work="r", hand=j.pinch("r", tuple(pt), (0, -.25, -1), (-.25, -1, -.25)), grip="pinch", elbow=(-1, .5, -.3), rest=False); j.face(look=(-.45, -.45), lid=.4 - .1 * ease(t, HIT, HIT + .1), brow=(.2, .1), mouth="smug")
        print("14", t, "reach", {q: round(j.reach(q), 2) for q in "lr"}, {q: round(reach(f, q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("r"), 2), "top", np.round(top, 3))
    return frame


# ================================================================ 15
TAKE, OFF, SNAP, BLOW = 22.06, 22.56, 22.42, 22.90
HOLD_R = (-HOLD[0], 0, HOLD[2])
UP15 = V(-.775, -.27, 2.90)      # where he holds up the end of the bale


def picture_15():
    """Closer and from the other side: two fingers of his right hand take the last bale off the drawbridge; without the weight it snaps up on "just", and its underside says JUST FINISHED. Then he blows the last straw off the roof and looks at us."""
    room(rim=(.9, 1.7, 4.6), beam=(-1.6, -1.2)); books(); toy = Toy(); j = judge(); last = Q.toy_bale(kind=1); camera((.30, -2.25, 3.00), (-.455, .02, 2.905), 51); T0 = V(LAST) + turn(5.7) @ V(HOLD_R); S = []
    for i, (p, d, l, w) in enumerate((((-.30, -.055, BASE + .428), (1, -.25, .10), .24, .0050), ((-.33, -.02, BASE + .430), (.6, .5, .16), .15, .0036), ((-.62, -.05, BASE + .426), (1, .35, -.05), .17, .0040))):   # the last straw on the battlements, a thick one and two small ones
        x = np.linspace(-.5, .5, 9); d = unit(V(d)); q = np.outer(x * l, d); q[:, 2] += .012 * np.cos(x * PI); o = tubes([(q, w * np.interp(x, [-.5, -.4, .4, .5], [.7, 1, 1, .7]), "#e8b63c")], K.mat("#e3ae38", .55), 8); S.append((o, V(p), V((2.2, 2.9, -1.1)[i], (-2.5, -3.1, -2.8)[i], (1.3, 2.2, 1.6)[i]), V(5 - 3 * i, 7, (-9, 8, 11)[i])))

    def frame(t):
        k = ease(t, TAKE, OFF); T = T0 * (1 - k) + UP15 * k + V(-.03, -.12, .02) * math.sin(PI * k); sw = math.exp(-max(0, t - OFF) * 9) * math.sin(max(0, t - OFF) * 20) * 9; suck = ease(t, 22.68, BLOW - .03) * (1 - ease(t, BLOW - .03, BLOW + .04)); puff = ease(t, BLOW - .03, BLOW + .04) * (1 - ease(t, 23.06, 23.18)); us = ease(t, 23.10, 23.22); gone = ease(t, 21.88, 22.02) * (1 - k)
        up = lambda p, q: tuple(blend(p, q, k))
        j.over_bench(tuple(V(FACE) + V(.02, .05, .02) * suck + V(-.01, -.035, -.03) * puff), lean=55, yaw=24, look_at=tuple(blend((-.44, -1.3, 2.62), (.10, -1.9, 2.95), us)), work="r", hand=j.pinch("r", tuple(T), (1, .05, -.35), up((.36, -.20, -1), (.30, -.25, -1))), grip="pinch", elbow=up((-1, 0, .35), (-1, .1, .5)), rest=False)
        j.face(look=blend(blend((-.30 * gone, -.75), (.10, -.85), k), (.20, -.02), us), lid=.42 - .14 * suck + .10 * puff - .04 * us, brow=(-.2 + .9 * suck, -.1), mouth="oh" if BLOW - .05 <= t < 23.12 else "flat"); one_brow(j, 1, .03 * us)
        u = max(0, t - SNAP); toy.set(ease(t, SNAP, SNAP + .08, "in"), .16 * math.exp(-max(0, u - .08) * 16) * abs(math.sin(max(0, u - .08) * 30)))
        o, h = last, HOLD_R; R = turn(5.7 * (1 - k) + 14 * k) @ turn(0, 0, 66 * k + sw); o.rotation_euler = Matrix(R.tolist()).to_euler(); o.location = tuple(T - R @ V(h))
        for o, p, v, w in S: u = max(0, t - BLOW); o.location = tuple(p + v * u - [0, 0, 3.6 * u * u]); o.rotation_euler = tuple(w * u)
        print("15", t, "reach", {q: round(j.reach(q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("r"), 2))
    return frame


# ================================================================ 16
DARK, STEPS, CROSS, START = 23.49, (23.72, 23.94, 24.16, 24.40), 24.42, 24.70   # STAYS goes out; the little castle hits 3, 2, 1 and START; the lamps
Z16, K16, Y16 = TOP - 1.05, .885, -1.10   # the tower stands on the two law books on the table, a third nearer than it was


def picture_16():
    """The verdict, close to the year tower: STAYS goes dark, the little castle falls to START and stops with a jolt at every year; the camera goes down with it. The farmer, still in the helmet, looks round the left edge of the board and follows it with his eyes; when START lights up his mouth falls open and the helmet slips."""
    room(rim=(-1.5, 1.7, 4.6), aim=(-.4, -1, 2.4), beam=(-.3, -1.9)); dyed(Q.evidence_table, loc=(.42, -1.06), size=(1.5, .84), top=.85, baize=False); K.area((-1.7, -3.3, 3.3), (-.4, -1.3, 2.1), 16, .8, "#ffe6c8"); bale((-.72, -.80, .315), (0, 0, .1), 1, old=.2)   # the straw he stands on
    for o in books(.14, -.95): o.location.z -= TOP - .85
    tw = Q.YearTower((.14, Y16), z=Z16, mud=False, legs=False, short=True); tw.root.scale = (K16,) * 3; q = .84; tw.label.root.scale = (q, 1, q); tw.label.root.location = (.180 - .215 * q, 0, .315 - .285 * q); f = P.Farmer(); hat = Q.helmet(); hat.scale = (1.07, 1.07, 1.22); lamp = empty((0, -.38, 0), parent=tw.root); up = empty((0, 0, .22), parent=tw.root)
    for o in list(tw.root.children):   # the cross lamp comes forward on its bracket, so that it hangs in front of his chest; the bell goes up, out of the way of the helmet
        c = Matrix(o.matrix_basis) @ (sum((Vector(q) for q in o.bound_box), Vector()) / 8) if o.type != "EMPTY" else o.location
        if o in (lamp, up): continue
        if c[0] < -.40 and .2 < c[2] < .7 and c[1] < .02: o.parent = lamp
        elif o == tw.bell or (c[0] < -.34 and 1.70 < c[2] < 2.02 and c[1] < -.02): o.parent = up
    cyl(.03, .38, Q.metal_mat("#3a3632", .4, .5), (-.52, -.04, .45), (PI / 2, 0, 0), tw.root, n=20); cam = camera((.0, -4.7, 2.4), (.0, -1.1, 2.4), 55.6)

    def frame(t):
        a = 0.0; pos = 4.0; kick = 0.0; sw = 0.0
        for i, h in enumerate(STEPS):
            pos -= ease(t, h - (.16 if i == 3 else .12), h, "in"); u = t - h
            if u >= 0: m = (1, 1, 1, 2.8)[i]; kick += m * math.exp(-u * (14 if i == 3 else 22)) * math.cos(u * 75); sw += m * 5 * math.exp(-u * 5) * math.sin(u * 22 + .5)
        lit = [1.0 if pos >= i + .5 else 0.0 for i in range(4)]; tw.set(pos, lit, float(t >= START), float(t < DARK), sw, 3 * kick, 0, float(t >= CROSS), True); tw.root.location = (.14 + .004 * kick, Y16, Z16 - .012 * kick); tw.root.rotation_euler = (0, math.radians(.55 * kick), 0)
        c = ease(t, 23.52, 24.46); x, z = lerp(.070, -.010, c), lerp(2.415, 1.690, c) + .010 * kick; cam.location = (x, -4.7, z + .05); cam.rotation_euler = (math.radians(90 - .8), 0, 0)
        fall = ease(t, START + .04, START + .16); slip = ease(t, START + .10, START + .24, "in"); eye = V(.14 - .18, Y16 - 1.0, Z16 + K16 * (.45 + .3625 * pos)); at = V(lerp(-.45, -.43, c), Y16 - .10, lerp(2.28, 2.16, c) - .006 * kick)
        side, lean = lerp(14, 18, c), lerp(33, 27, c); p = dict(at=(at[0] - .25, at[1] + .4), z=.6)
        for _ in range(3): f.pose(at=p["at"], z=p["z"], yaw=6, lean=lean, side=side, look_at=tuple(eye), head=(-10, lerp(13, 0, c) + 4 * fall, -5), foot_l=(-.55, -.80, 14, .52), foot_r=(-.89, -.80, -14, .52), hand_l=(tuple(V(-.62, -.42, 1.50)), (0, -1, 0), (-1, 0, -.3)), elbow_l=(.1, 1, -.2)); d = at - V(f.head.matrix_world @ Vector((0, 0, .285))); p = dict(at=(p["at"][0] + d[0], p["at"][1] + d[1]), z=p["z"] + d[2])
        f.face(look=(.62, lerp(-.75, .62, pos / 4)), wide=1 + .10 * fall, lid=.20 * (1 - fall), brow=(.25 + .75 * fall, .5 + .4 * fall), mouth="oh" if t >= START + .06 else "flat", drops=2 if t >= STEPS[1] else 0)
        for o in f._mouth: k = .28 * fall; o.scale = (1 + k, 1, 1 + k); o.location = (0, 0, -.14 * k)
        for o in f.cap: o.hide_render = True
        H = f.head.matrix_world; e = H.to_euler(); hat.location = V(H @ Vector((0, .01, .44 + .010 * abs(kick) - .055 * slip))); hat.rotation_euler = (e.x + math.radians(-7 + 7 * slip), e.y + math.radians(-15 * slip), e.z); bpy.context.view_layer.update()
        print("16", t, "pos", round(pos, 2), "head", np.round(at, 2), "body", np.round((*p["at"], p["z"]), 2))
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
def helmet_slip(): t = _t(.13); return _band(np.random.default_rng(21).normal(size=len(t)), 500, 2600) * np.sin(PI * t / .13) ** 1.4 * (.6 + .4 * np.sin(2 * PI * 58 * t))   # hard plastic over hair
@sound
def puff(): t = _t(.30); n = np.random.default_rng(22).normal(size=len(t)); return (_band(n, 300, 1400) + .6 * _band(n, 1400, 5200)) * np.minimum(t / .025, 1) * np.exp(-np.maximum(0, t - .09) * 17) * np.minimum((.30 - t) / .03, 1)   # one short breath through round lips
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
    "13": [(18.85, "creak", .5), (19.06, "room_cough", .35), (19.71, "straw_rustle", 1.0), (19.80, "whoosh", .55), (20.44, "straw_tap", .5), (20.50, "straw_tap", .4), (20.57, "straw_tap", .5), (20.66, "straw_tap", .35)],
    "14": [(21.13, "whoosh", .35), (21.23, "plastic_bonk", 1.0), (21.28, "helmet_slip", .5), (21.60, "helmet_slip", .35), (21.71, "plastic_bonk", .22)],
    "15": [(22.10, "straw_plip", .6), (22.50, "plate_clap", .9), (22.88, "puff", .9)],
    "16": [(23.49, "lamp_tink", .6), (23.72, "ratchet_click", .8), (23.72, "straw_tap", .5), (23.94, "ratchet_click", .85), (23.94, "straw_tap", .55), (24.16, "ratchet_click", .9), (24.16, "straw_tap", .6), (24.40, "castle_thud", 1.0), (24.42, "lamp_tink", .7), (24.70, "dull_bell", .8), (24.93, "plastic_bonk", .3)]}


PICS = {"13": (picture_13, 19.83, 18.78, 20.76), "14": (picture_14, 21.5, 20.76, 21.88), "15": (picture_15, 22.96, 21.88, 23.40), "16": (picture_16, 24.9, 23.40, 25.35)}
SHORT = {k: v[0] for k, v in PICS.items()}
if __name__ == "__main__": short_main(PICS, __doc__)
