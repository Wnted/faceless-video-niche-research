"""Castle, short version: 12b, 12c, 17, 18, 19, 19b, 20 and 21 (docs/castle-short.md), and the sound of the cloud in 3. Stills, or a small moving draft:
    python3 src/castle_short_end.py --pic 12b --out DIR [--at 16.4,16.95] [--scale .5625] [--samples 10]
    python3 src/castle_film.py draft --film short --shots 12b --out DIR
Every function builds its picture once and returns frame(t); t = seconds of the short version.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_base import *
import castle_people as P
import castle_props as Q
import castle_shots_open as O   # no_sign()
from castle_film import sound, SR, _t, _band, _grains
ANGLE = 38   # 12b: how far the camera stands to the right, in degrees


class Arm(P.Sleeve):
    """Her yellow sleeve with the silver band, and her hand, without the rest of her. pose() as P.Sleeve."""
    def __init__(s, h=.005):
        s.root = empty(); c = P.Council; s.sleeve = P.cloth(c.YELLOW, .20, 130.0, .62, .1, dust="#6f672c"); s.arm = Tube(s.sleeve, s.root); s.bare = wrist_tube(skin_mat(), c.SKIN, s.root); s.rings = {"l": [], "r": []}; c._cuffs(s, "r"); s.hands = {"r": empty(parent=s.root)}; s._grips = {}; s.h, s.skin, s.SKIN, s.NAILS = h, skin_mat(), c.SKIN, c.NAILS
        s.J = dict(hand=1.02); s.p = dict(shoulder=(0, 0, 1), hand=((.3, 0, .5), (0, 0, -1), (0, -1, 0)), grip="flat", elbow=(0, 0, 1))
    def pose(s, **kw):
        p = s.p; bad = set(kw) - set(p); assert not bad, bad; p.update(kw); a, b, c = p["hand"]; k = s.J["hand"]; R = frame_(palm=V(b), finger=V(c)); w = V(a) - R @ V(0, .088, -.038) * k; sh = V(p["shoulder"]); s.reach = float(np.linalg.norm(w - sh)); s.grip("r", p["grip"]); s._put(s.hands["r"], R, w, k); rr = P.Council.J["arms"]
        d = unit(w - sh); hint = V(p["elbow"]); hint = unit(hint - d * (hint @ d)); el = (sh + w) / 2 + hint * math.sqrt(max(0, .30 ** 2 - (s.reach / 2) ** 2)) * .92; X, T = bend_arm(s.arm, s.bare, sh, el, w, R, k, rr, (0, .3, 1))
        for o, u, off in s.rings["r"]: i = int(round(u * (len(X) - 1))); s._put(o, K.frame(y=np.cross(T[i], [.3, .1, .9]), z=T[i]), X[i] - T[i] * off, np.interp(u, np.linspace(0, 1, len(rr)), rr))
        bpy.context.view_layer.update(); return s


def one_brow(who, i, up):   # lifts one brow alone; call it after face(). i: 0 = the left one in the picture
    who.brows[i].location.z += up; who.brows[i].rotation_euler.y += (1 if i else -1) * -.10


def reach(who, q):   # shoulder to wrist in metres, for the rule of 0.60
    J = getattr(who, "J", None); a = V(who.torso.matrix_world @ Vector(tuple(V(J["shoulder"]) * [1 if q == "l" else -1, 1, 1]) if J else ((.225 if q == "l" else -.225), 0, .985))); return float(np.linalg.norm(V(who.hands[q].matrix_world.translation) - a))


def glow(at, aim, power=30, size=.8, c="#ffe6c8"):   # a soft lamp beside the camera, for a face the sun does not reach; the camera itself does not see it
    l = bpy.data.lights.new("face light", "AREA"); l.energy, l.size, l.color = power, size, col(c); o = link(bpy.data.objects.new("face light", l)); o.location = tuple(at); o.rotation_euler = Vector(tuple(V(aim) - V(at))).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = o.visible_glossy = False; return o


def lane_side(): countryside(((-17, 11), (-9, 7.5), (-1, 6.8)), 1.25, ((-8.2, 14, 5.5, 5.0), (-13, 21, 6.5, 6.0), (-4.4, 27, 5.5, 5.5)), 8)   # the hedge and trees picture 1 sees past the left corner


# ================================================================ 12b
class Reel:
    """Her labels as a flat, wide reel of tape: a thick ring of brown cardboard, round it many turns of white label tape with a red line along both edges. Origin: its middle, axis up (z). Radius .165, tape .15 wide.
    pull(end, up): the tape runs from the front of the reel to the world point end. tear(): a short tongue is left. .off is the piece she has torn off: .off.along(points, up)."""
    R, H = .165, .150
    def __init__(s):
        s.root = empty(); H, R, r = s.H, s.R, .100; N = Nodes("reel"); v = attr(N, "rest"); x, y, z = N.n("SeparateXYZ", {0: v}).outputs; d = N.math("SQRT", N.math("ADD", N.math("POWER", x, 2.0), N.math("POWER", y, 2.0))); w = N.math("ADD", N.math("MULTIPLY", N.math("SINE", N.math("MULTIPLY", d, 900.0)), .5), .5)
        side = N.n("MapRange", {0: N.math("ABSOLUTE", z), 1: H / 2 - .006, 2: H / 2 - .003}, clamp=True).outputs[0]; k = mix(N, N.math("MULTIPLY", side, N.math("MULTIPLY", w, .55)), rgb("#f3f0e8"), rgb("#a7a190")); red = N.math("MULTIPLY", N.n("MapRange", {0: N.math("ABSOLUTE", z), 1: .050, 2: .0505}, clamp=True).outputs[0], N.n("MapRange", {0: N.math("ABSOLUTE", z), 1: .0615, 2: .061}, clamp=True).outputs[0]); k = mix(N, red, k, rgb("#c3271d"))
        m = N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .38, "Specular IOR Level": .45, "Normal": bump(N, w, .3, .002)})); lathe([(r, -H / 2 + .002), (R - .004, -H / 2), (R, -H / 2 + .004), (R, H / 2 - .004), (R - .004, H / 2), (r, H / 2 - .002)], m, parent=s.root, n=96)
        C = Nodes("cardboard"); v = attr(C, "rest"); q = tint(C, rgb("#a9743e"), noise(C, v, 1, 5, (60, 60, 200)), .75, 1.2); card = C.done(C.n("BsdfPrincipled", {"Base Color": q, "Roughness": .9, "Specular IOR Level": .15})); lathe([(.066, -H / 2 - .004), (r + .001, -H / 2 - .004), (r + .001, H / 2 + .004), (.066, H / 2 + .004), (.066, -H / 2 - .004)], card, parent=s.root, n=72)
        s.strip, s.off, s.tongue = Q.Label(None, 1.0, words=False), Q.Label(None, .60, words=False), Q.Label(s.root, .12, words=False); paper = s._paper()
        for l in (s.strip, s.off, s.tongue): l.v = l.v * H / Q.Label.H; l.o.data.materials[0] = paper; [f.__setattr__("use_smooth", True) for f in l.o.data.polygons]
        for l, sg in ((s.strip, 0), (s.off, 1), (s.tongue, 1)):   # where it was torn: a row of teeth, as from a tape cutter
            if sg: e = np.clip((sg * l.u - l.len / 2 + .020) / .020, 0, 1); l.u = l.u + sg * e * np.where(np.arange(len(l.u)) % l.nv % 2, .011, -.011)
        s.tongue.along([(.075, -R - .050, -.012), (.035, -R - .016, 0), (-.045, -R + .010, 0)])
    def _paper(s):   # both sides white, a red line near both edges, thick enough that nothing shines through
        N = Nodes("tape paper"); z = N.math("ABSOLUTE", N.n("SeparateXYZ", {0: attr(N, "rest")}).outputs[2]); a, b = [q / s.H * Q.Label.H for q in (.050, .061)]; red = N.math("MULTIPLY", N.n("MapRange", {0: z, 1: a, 2: a + .001}, clamp=True).outputs[0], N.n("MapRange", {0: z, 1: b + .001, 2: b}, clamp=True).outputs[0]); return N.done(N.n("BsdfPrincipled", {"Base Color": mix(N, red, rgb("#f6f3ea"), rgb("#c3271d")), "Roughness": .40, "Specular IOR Level": .45}))
    def pull(s, end, up=(0, 0, 1), sag=0.0):
        s.strip.show(True); s.off.show(False); s.tongue.show(False); bpy.context.view_layer.update(); M = np.array(s.root.matrix_world.to_3x3()); c = V(s.root.matrix_world.translation); ax = M[:, 2]; e = V(end); d = e - c; d = unit(d - ax * (d @ ax)); o = np.cross(d, ax); a = c + o * (s.R + .002); u = np.linspace(0, 1, 9)[:, None]; P = a + (e - a) * u; P[:, 2] -= sag * 4 * (u * (1 - u))[:, 0]; w = [c + (o * math.cos(q) - d * math.sin(q)) * (s.R + .002) for q in (.75, .5, .25)]; P = np.r_[w, P]; u = np.r_[np.zeros((3, 1)), u]   # it leaves the reel along its round side
        n = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()); s.strip.u *= n / s.strip.len; s.strip.len = n; s.strip.along(P, [tuple(ax + (V(up) - ax) * min(1, k * 1.6)) for k in u[:, 0] ** 1.3])
    def tear(s, pts, up): s.strip.show(False); s.off.show(True); s.tongue.show(True); s.off.along(pts, up)


def picture_12b():
    """Two faces, close, seen from the right so that the tower slides out of the picture. She tears a long white label off a flat reel, right through under his nose; the smile goes."""
    c, a = V(-.02, -2.62, 0), math.radians(ANGLE); r, away = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0); W = lambda x, y, z=0.0: c + r * x + away * y + [0, 0, z]; D = lambda x, y, z=0.0: tuple(r * x + away * y + [0, 0, z])
    yard("open"); cam, aim = tuple(W(.030, -3.3, 1.60)), tuple(W(.030, 0, 1.335)); grass(cam[:2], aim=PI / 2 + a, angle=24, holes=((-6, 6, -.6, 4),), flowers=20)
    tw = Q.YearTower((.10, -1.95), short=True); tw.set(4, 4, 0, 1)
    w = P.Council(front=True); f = Q.grips(Farmer(), l="hang", r="hang"); reel = Reel(); PULL, TEAR = 16.60, 16.89
    camera(cam, aim, 45.5, focus=tuple(W(0, -.25, 1.7)), fstop=2.0); glow(W(.75, -1.9, 1.75), W(.33, 0, 1.62), 26, .7)

    def frame(t):
        k = keys(t, (15.94, .06), (PULL, .90, "io"), (TEAR - .06, .90), (TEAR, 1.0, "out")); torn = t >= TEAR; x = max(0, t - TEAR); swing = math.exp(-x * 5) * math.sin(x * 16); jerk = keys(t, (TEAR - .001, 0), (TEAR + .04, 1, "out"), (TEAR + .22, .35))
        tip = W(-.18 + .30 * k + .02 * jerk, -.46, 1.30 + .035 * k + .055 * jerk); at = W(-.50, -.03); mid = W(-.37, -.41, .975 - .01 * jerk); ax = unit(V(D(.10, -.62, .78))); hz = V(D(-1, 0, .05)); hz = unit(hz - ax * (hz @ ax)); reel.root.matrix_world = Matrix.Translation(Vector(tuple(mid))) @ Matrix(np.stack([np.cross(np.cross(ax, -hz), ax), np.cross(ax, -hz), ax], 1).tolist()).to_4x4() @ Matrix.Rotation(-2.2 * k, 4, "Z")
        if torn: reel.root.matrix_world = reel.root.matrix_world @ Matrix.Rotation(2.2 * k + .15, 4, "Z")
        # her right hand carries the reel from below and behind, the fingers come round its lower edge
        under = mid - ax * (reel.H / 2 + .004) + hz * .045; w.pose(at=tuple(at[:2]), yaw=ANGLE + 14, lean=3, side=-2 * jerk, head=(16, 6, 3 + 3 * jerk), hand_l=(tuple(tip), D(-.40, .12, -.92), D(.92, -.05, -.40)), grip_l="pinch", elbow_l=D(.1, -.2, -1), hand_r=(tuple(under), tuple(ax), D(.80, -.45, -.10)), grip_r="open", elbow_r=D(-1, .1, -.4))
        bpy.context.view_layer.update(); e = w.tip("l"); face_up = tuple(unit(V(D(0, -.10, 1))))
        if not torn: reel.pull(e, face_up, .010)
        else: q = lambda x_, y, z: e + D(x_, y, z); h = ease(t, TEAR, TEAR + .17); swing *= .16; pull_ = [q(.020, -.02, -.070), q(-.10, -.035, -.100), q(-.22, -.05, -.150), q(-.36, -.05, -.21), q(-.50, -.04, -.27)]; hang = [q(.010, -.02, -.020), q(-.005 + swing * .2, -.035, -.16), q(-.03 + swing * .6, -.05, -.31), q(-.045 + swing, -.045, -.46), q(-.03 + swing * 1.3, -.03, -.60)]; reel.tear([p + (z - p) * h for p, z in zip(pull_, hang)], tuple(unit(V(face_up) * (1 - h) + V(D(1, -.25, 0)) * h)))   # torn off it drops and swings from her fingers
        g = ease(t, TEAR - .02, TEAR + .06, "out"); w.face(look=(.80, .02), lid=.34, low=.15, brow=(-.1, -.1), mouth="flat"); one_brow(w, 0, .026 * ease(t, TEAR, TEAR + .1) + .010)
        f.pose(at=tuple(W(.35, .10)[:2]), yaw=ANGLE - 12, lean=2 - 5 * g, head=(-16 + 6 * g, 5 + 3 * g, -4 * g)); follow = keys(t, (15.94, -.75), (PULL, -.15)); f.face(look=blend((follow, -.55), (-.35, -.80), g), wide=.92 + .14 * g, pupil=.78 - .14 * g, lid=.34 * (1 - g), brow=blend((.5, -.35), (1.5, .55), g), mouth="oh" if t >= TEAR + .02 else "smirk")
        print("12b reach", {q: round(reach(w, q), 2) for q in "lr"}, "label end", np.round(e, 2))
    return frame


# ================================================================ 12c
def picture_12c():
    """Only the foot of the tower. He has crawled up to it on all fours, his whole face beside the START board. A flat hand slaps the label under START and strokes it smooth; he reads it, snaps his eyes to us, and his jaw drops."""
    X, Y = .10, -1.95; yard("open"); d = 3.4; cam, aim = (X + .32, Y - .04 - d, .62), (X - .050, Y - .04, .465); a_ = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); grass(cam[:2], aim=a_, angle=26, near=.9, holes=((-6, 6, -.6, 4),), flowers=16, clear=((X, Y - .15, .46), (X - .45, Y - .75, .40), (X + .08, Y - 2.12, .36)))
    tw = Q.YearTower((X, Y), short=True); tw.set(4, 4, 0, 1, label=True); arm = Arm(); lab = tw.label; f = Q.grips(Farmer(head_size=.98), l="flat", r="flat"); SLAP, SMOOTH, SNAP = 17.72, 17.95, 18.10; camera(cam, aim, 42, focus=(X - .1, Y - .3, .4), fstop=5.6); glow((X + .15, Y - 2.0, 1.15), (X - .35, Y - .5, .45), 14, .6)
    small_bale = O.small_bale; small_bale(X + .52, Y - 1.45, .35, .60); small_bale(X + .08, Y - 2.12, -.22, .62); loose_straw([(X - .1, Y - .9, .8, .3, 260), (X + .4, Y - 1.4, .5, .25, 200)], z=.03)

    def frame(t):
        on = t >= SLAP; a = ease(t, 17.42, SLAP, "in"); s = ease(t, SLAP + .05, SMOOTH + .02); off = ease(t, SMOOTH + .01, SMOOTH + .15); hit = keys(t, (SLAP - .001, 0), (SLAP + .03, 1, "out"), (SLAP + .20, 0)); q = V(.66, -.30, .16) * (1 - a); shiver = math.exp(-max(0, t - SLAP) * 6) * math.sin(max(0, t - SLAP) * 30) * on
        tw.set(4, 4, 0, 1, bell=7 * shiver, label=t > 17.40); tw.root.rotation_euler = (0, math.radians(.35 * shiver), 0)
        if on: lab.flat((.215, -.0415, .285), 1.6)
        else: lab.along([V(-.065, -.060 - .10 * (1 - a), .277) + q, V(.215, -.055, .285) + q, V(.495, -.060, .293) + q])
        # the palm carries the paper in from the right, hits it flat and strokes it to the right, over the corner and away
        p = V(X + .30 + .22 * s + .40 * off, Y - .048 - .10 * off, .285 + .02 * s + .05 * off) + (0 if on else q); arm.pose(shoulder=tuple(p + [.55, -.17, .20]), hand=(tuple(p), (-.06, 1, -.02), tuple(unit(V(-1, .02, -.12 - .10 * s)))), grip="flat", elbow=(.3, -.8, .3))
        # he is on hands and knees, from the left, his chin just above the grass
        g = ease(t, SNAP, SNAP + .05, "out"); jaw = ease(t, SNAP + .06, SNAP + .22, "out"); more = ease(t, SNAP + .22, 18.62, "lin"); inn = keys(t, (17.19, .10), (17.40, 0)); hx, hy, yw = X - .392 - inn, Y - .56, 68; dr = turn(yw) @ V(0, -1, 0); LEAN = 96; back = 1.255 - .50
        f.pose(at=(hx - dr[0] * back, hy - dr[1] * back), yaw=yw, lean=LEAN, low=.33 + .03 * hit, head=(keys(t, (17.19, 34), (SLAP - .02, 34), (SLAP + .05, 28), (18.0, 36), (SNAP, 36), (SNAP + .06, 14, "out")) - yw, keys(t, (17.19, 4), (SLAP + .05, 6), (SNAP, 6), (SNAP + .06, -2, "out")) + 4 * hit - 3 * jaw, 5 * (1 - g)), hand_l=((X - .40, Y - .80, .035), (0, 0, -1), (.4, -1, 0)), elbow_l=(.2, .3, 1), hand_r=((X - .74, Y - .72, .035), (0, 0, -1), (.2, -1, 0)), elbow_r=(-1, .1, .5), foot_l=(X - 1.75, Y - .25, 90, 0, 40), foot_r=(X - 1.75, Y - .60, 90, 0, 40))
        read = keys(t, (SLAP + .04, (.30, .02)), (SLAP + .14, (.35, -.10)), (18.02, (.88, -.22)), (SNAP, (.88, -.22)), (SNAP + .034, (.0, .04), "lin")); f.face(look=(.62, .12) if t < SLAP - .06 else read, wide=.95 + .12 * hit + .22 * g, pupil=.74 - .20 * g, lid=max(.30 * (1 - ease(t, SLAP - .04, SLAP)), .9 * hit * (t > SLAP)), brow=blend(blend((.5, -.3), (.6, -.5), ease(t, SLAP, SLAP + .1)), (1.75, 1.0), g), low=.18 * (1 - g), mouth="smirk" if t < SLAP + .02 else "flat" if t < SNAP + .05 else "oh")
        if t >= SNAP + .05:   # the jaw drops
            for i, o in enumerate(f._mouths["oh"]): k = .55 + .95 * jaw + .12 * more; w_ = .75 + .45 * jaw; o.scale = (w_, 1, k); o.location = (0, -.002 * i, .137 - .137 * k + .004 * (1 - jaw))
        print("12c reach", round(arm.reach, 2), {q_: round(reach(f, q_), 2) for q_ in "lr"}, "head", np.round(V(f.head.matrix_world.translation), 2))
    return frame


# ================================================================ 17
def stalks(b, seed, n=230):   # thick single stalks lying across a bale; from far away its own fine straw looks like fur
    r = np.random.RandomState(seed + 400); h = np.array((.5, .25, .21)); ax = r.choice(3, n, p=(.16, .42, .42)); sg = r.choice((-1.0, 1.0), n); p = r.uniform(-.94, .94, (n, 3)) * h; i = np.arange(n); p[i, ax] = sg * (h[ax] - .004); N_ = np.zeros((n, 3)); N_[i, ax] = sg
    d = r.normal(size=(n, 3)) * (1.0, .8, .8); d[i, ax] = sg * r.uniform(-.04, .30, n); d /= np.linalg.norm(d, axis=1, keepdims=True); L = r.uniform(.12, .30, n); strands(p - d * (L * .5)[:, None], d, N_, L, r.uniform(.0050, .0080, n), straw_colours(r, n) * 1.08, straw_mat(), r.uniform(.01, .05, n), name="stalks on a bale", rings=4, parent=b); return b


def picture_17():
    """From above: the bare castle, and in front of it all the straw that hid it. He stands in it to his knees; the armful he flung up comes down on his cap."""
    cam, aim = (-1.95, -6.55, 3.95), (-.06, -1.75, 1.27); c = yard("open"); a = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); grass(cam[:2], aim=a, angle=34, holes=((-6, 6, -.6, 4),), flowers=16, near=2.0, clear=((0, -2.6, 2.2),))
    X, Y = -.50, -2.45; f = Q.grips(Farmer(), l="open", r="open"); r = np.random.RandomState(4)
    door = Q.OakDoor((.80, -.52, 0), size=.98); nt = Q.demolish_notice(door.leaf); nt.location, nt.scale = (0, -.10, 1.62), (1.2,) * 3   # the one she slapped on in 11
    for i in range(34):   # the bales as they fell, thrown over each other, thicker towards the castle
        x, y = r.uniform(-1.75, 1.75), r.uniform(-3.35, -1.15)
        if math.hypot(x - X, (y - Y) * 1.1) < .74 or (x < -.9 and y < -3.0): continue
        stalks(bale((x, y, .20 + .26 * r.rand() * (y > -2.2) + .05), (r.normal() * .22, r.normal() * .20, r.uniform(0, PI)), i, size=r.uniform(.72, .92), old=r.uniform(.3, .9)), i)
    for x, y, rx, ry, h, n in ((X, Y - .10, .78, .62, .40, 2600), (-1.0, -2.75, .75, .55, .30, 1500), (1.0, -2.65, .75, .60, .32, 1500), (.1, -3.25, .95, .45, .22, 1500), (-.6, -1.55, .9, .5, .42, 1500), (.9, -1.6, .8, .5, .42, 1300)): straw_heap((x, y, .02), (rx, ry, h), n, seed=int(n + x * 10), hang=.10)
    loose_straw([(0, -2.6, 1.3, .75, 2600), (0, -3.6, 1.2, .35, 700)], z=.03, thick=1.3); camera(cam, aim, 57)
    fall = Falling([(25.02, (X - .04, Y + .02, 2.45), (.30, .16, .14), (-.15, -.2, 1.3), (.55, .4, .5), 230), (25.06, (X - .06, Y + .04, 2.70), (.26, .16, .12), (-.15, -.2, 1.3), (.5, .4, .5), 90)], seed=11, thick=1.9, sink=(2.9, 4.2), floor=.36)
    CAP = [(Vector((-.10, -.10, .600)), .5), (Vector((.12, -.16, .575)), -.7), (Vector((.02, .08, .640)), 1.5), (Vector((-.02, -.33, .505)), .1)]; bits = strands(np.zeros((4, 3)), np.array([(math.cos(a_), math.sin(a_), -.10) for _, a_ in CAP]), np.tile((0, 0, 1.0), (4, 1)), np.array([.30, .26, .28, .32]), np.full(4, .0062), straw_colours(r, 4), straw_mat(), .02, name="straw on his cap", rings=5, parent=f.head)
    v0 = np.empty(len(bits.data.vertices) * 3, np.float32); bits.data.vertices.foreach_get("co", v0); v0 = v0.reshape(4, -1, 3); LAND = [25.62, 25.74, 25.88, 26.02]

    def frame(t):
        wave_flags(t); fall.set(t); dn = ease(t, 25.42, 26.10); hits = sum(keys(t, (l - .001, 0), (l + .035, 1, "out"), (l + .14, 0)) for l in LAND)   # arms still up from the throw; they sink as the straw comes back
        up = lambda sg: ((X + sg * .48, Y - .30, 1.60), (sg * -.15, -.35, 1), (sg * .45, -.45, .75)); low = lambda sg: ((X + sg * .52, Y - .22, .92), (sg * .1, -.5, .75), (sg * .55, -.75, -.25))
        f.pose(at=(X, Y), yaw=-16, lean=-7 + 9 * dn, low=.03 + .03 * dn + .012 * hits, head=(-3, lerp(-26, 4, ease(t, 25.46, 25.95)) + 5 * hits, 3 * dn), hand_l=blend(up(1), low(1), dn), hand_r=blend(up(-1), low(-1), dn), elbow_l=(1, .1, -.6), elbow_r=(-1, .1, -.6))
        k = ease(t, 26.06, 26.20); f.face(look=(-.15 - .1 * k, lerp(.65, .15, dn)), wide=.96, pupil=.74, lid=min(1, .22 + .16 * k + .6 * min(1, hits)), brow=(.7 - .3 * k, 1.15), mouth="sad" if dn < .5 else "flat")
        v = v0.copy()
        for i, (o, _) in enumerate(CAP): v[i] += np.array(o) if t >= LAND[i] else (0, 0, -9)
        bits.data.vertices.foreach_set("co", v.ravel()); bits.data.update(); print("17 reach", {q: round(reach(f, q), 2) for q in "lr"})
    return frame


# ================================================================ 18
def picture_18():
    """His face fills the picture, a straw across his nose, dead still. On "all" one eyelid twitches, then one slow blink, and the straw tips off his nose and drops."""
    yard("open"); cam, aim = (.0, -4.62, 1.70), (0, -3.1, 1.50); grass(cam[:2], aim=PI / 2, angle=26, holes=((-6, 6, -.6, 4),), flowers=6); f = Farmer(); camera(cam, aim, 50, focus=(0, -3.35, 1.6), fstop=4.0); glow((.55, -4.6, 1.9), (0, -3.2, 1.6), 9, .7); r = np.random.RandomState(2)
    f.pose(at=(0, -3.1), yaw=0, head=(0, 3, 0)); strands(np.array([(-.16, -.13, .600), (.13, -.18, .575), (.05, -.08, .630)]), np.array([(.9, .3, -.12), (.7, -.5, -.2), (-.6, .7, .05)]), np.tile((0, -.5, 1.0), (3, 1)), np.array([.30, .26, .3]), np.full(3, .0052), straw_colours(r, 3), straw_mat(), .02, name="straw on his cap", rings=5, parent=f.head)
    one = strands(np.zeros((1, 3)), np.array([(1, .0, .12)]), np.array([(0, -.5, 1.0)]), np.array([.27]), np.full(1, .0052), straw_colours(np.random.RandomState(2), 1), straw_mat(), np.array([.022]), name="straw on his nose", rings=7, parent=f.head); TWITCH, BLINK, SLIP = 27.42, 27.54, 27.60

    def frame(t):
        shut = keys(t, (BLINK, 0), (BLINK + .10, 1), (BLINK + .15, 1), (27.80, 0)); tw = keys(t, (TWITCH - .001, 0), (TWITCH + .034, 1, "out"), (TWITCH + .067, .35), (TWITCH + .10, .9), (BLINK, 0)); f.face(look=(0, .02), wide=1.0, pupil=.86, lid=.25 + .75 * shut, low=.10 + .25 * shut, brow=(-.15 - .25 * shut, .10), mouth="flat")
        for i, sg in enumerate((1, -1)): f.pupils[i].location.x += sg * .013; f.glints[i].location.x += sg * .013   # this close both eyes have to meet in the lens
        L = f.lows[0]; k = .10 + .48 * tw; lh = lerp(.050, .103, k); L.scale = (.088, .0505, lh); L.location = (0, .006, .103 - .185 * (1 - k) - lh); L = f.lids[0]; k = .25 + .22 * tw + .75 * shut; k = min(1, k); lh = lerp(.058, .103, k); L.scale = (.088, .051, lh); L.location = (0, .006 - .013 * min(1, max(0, (k - .6) / .35)), .185 * (1 - k) - .103 + lh); f.brows[0].location.z -= .004 * tw   # only the left one in the picture
        x = max(0, t - SLIP); tip = ease(t, SLIP, SLIP + .14, "in"); q = max(0, t - SLIP - .10); one.location = (.012 + .075 * tip + .16 * q, -.418 - .05 * tip - .10 * q, .232 - .020 * tip - 4.9 * q * q); one.rotation_euler = (0, .95 * tip + 3.0 * q, 0)   # its heavy end sinks, it slides off to the right and drops
    return frame


# ================================================================ 19
def tower_pieces(top, cuts=(.92, 1.72), planes=(None, 25, -20)):
    """The loose tower of castle_down() in big pieces: cut at these heights above its crack along its own joints, ragged; planes: a section is also split upright, seen from above in this direction (degrees), or stays whole. Everything hangs in its old place under empties whose origin is the middle of the piece.
    -> [(empty, place in the tower, radius of the piece)]"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    import bmesh
    r = CASTLE["r"]; H_ = CASTLE["h"][0] - top["home"][2]; rnd = np.random.RandomState(5); jag = lambda v, i: .10 * math.sin(math.atan2(v[1], v[0]) * 3 + i * 2) + rnd.uniform(-.05, .05); out = []
    N = Nodes("inside of the wall"); v_ = attr(N, "rest"); n_ = noise(N, v_, 9, 6); inside = N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, mix(N, noise(N, v_, 22, 3), rgb("#8d7d63"), rgb("#b3a88f")), n_, .55, 1.35), "Roughness": .95, "Specular IOR Level": .1, "Normal": bump(N, n_, 1.0, .05)}))
    for i, pl in enumerate(planes):
        lo, hi = (0 if i == 0 else cuts[i - 1]), (H_ if i == len(planes) - 1 else cuts[i])
        for sg in (0,) if pl is None else (1, -1): nrm = V(0, 0, 0) if pl is None else V(math.cos(math.radians(pl)), math.sin(math.radians(pl)), 0) * sg; c = nrm * r * .42 + [0, 0, (lo + hi) / 2]; e = empty(tuple(c), parent=top); out.append((e, c, i, nrm, lo, hi))
    def cut_mesh(o, keep, wide, nrm, e, c, basis):   # a copy of o with only these points; whole rings are cut through
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(basis); bm.verts.ensure_lookup_table()
        if wide.any() and nrm.any(): ge = [x for q in (bm.verts, bm.edges, bm.faces) for x in q if all(wide[k.index] for k in getattr(x, "verts", [x]))]; bmesh.ops.bisect_plane(bm, geom=ge, plane_co=(0, 0, 0), plane_no=tuple(nrm), clear_inner=True); bm.verts.ensure_lookup_table(); drop = [w for w in bm.verts if w.index < len(keep) and w.index >= 0 and not keep[w.index]]
        else: drop = [bm.verts[k] for k in np.nonzero(~keep)[0]]
        bmesh.ops.delete(bm, geom=drop, context="VERTS"); bm.transform(Matrix.Translation(tuple(-V(c)))); m = o.data.copy(); bm.to_mesh(m); bm.free()
        if len(m.vertices): link(bpy.data.objects.new(o.name + " piece", m), e)
    bpy.context.view_layer.update()
    for o in [q for q in top.children if q not in [x[0] for x in out]]:
        if o.type == "MESH" and o.data.materials and len(o.data.vertices) < 400 and o.dimensions.z > .8 and o.dimensions.x > r: bpy.data.objects.remove(o); continue   # the dark core: every piece gets its own
        if o.type != "MESH":   # an arrow slit: goes with the piece it sits on
            m = V(o.matrix_basis.translation); m = m if np.hypot(*m[:2]) > .1 or not o.children else V((Matrix(o.matrix_basis) @ o.children[0].matrix_basis).translation); best = min(out, key=lambda x: (abs(np.clip(m[2], x[4], x[5]) - m[2]), -float(x[3] @ m))); w = o.matrix_basis.copy(); o.parent = best[0]; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Translation(tuple(-V(best[1]))) @ w; continue
        n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get("co", v); v = (np.asarray(o.matrix_basis.to_3x3()) @ v.reshape(-1, 3).T).T + V(o.matrix_basis.translation); d = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", d); d = d.reshape(-1, 2); k, lab = connected_components(coo_matrix((np.ones(len(d)), d.T), (n, n)), False); cen = np.stack([np.bincount(lab, v[:, j]) / np.bincount(lab) for j in range(3)], 1); big = np.array([np.ptp(v[lab == j][:, 0]) > r for j in range(k)]) if k < 40 else np.zeros(k, bool); sec = np.array([sum(q[2] > z + jag(q, 1 + j) for j, z in enumerate(cuts)) for q in cen])
        for e, c, i, nrm, lo, hi in out:
            mine = (sec == i) & (big | (cen @ nrm >= 0)) if nrm.any() else sec == i
            if mine.any(): cut_mesh(o, mine[lab], (big & mine)[lab], nrm, e, c, o.matrix_basis)
        bpy.data.objects.remove(o)
    for e, c, i, nrm, lo, hi in out:   # the filling of the wall, broken open
        q = K.cyl(r - .035, hi - lo - .05, inside, (0, 0, (lo + hi) / 2)); bm = bmesh.new(); bm.from_mesh(q.data); bm.transform(q.matrix_basis)
        bmesh.ops.subdivide_edges(bm, edges=[x for x in bm.edges if x.calc_length() > .2], cuts=5, use_grid_fill=True)
        if nrm.any(): x = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0, 0), plane_no=tuple(nrm), clear_inner=True); bmesh.ops.holes_fill(bm, edges=[y for y in bm.edges if y.is_boundary])
        bm.transform(Matrix.Translation(tuple(-c))); bm.to_mesh(q.data); bm.free(); q.matrix_basis = Matrix.Identity(4); q.parent = e
        for j in range(9): u = rnd.uniform(-.40, .40); w = V(-nrm[1], nrm[0], 0) * u + [0, 0, rnd.uniform(lo + .1, hi - .1)] if nrm.any() else V(rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), hi - .04); g = rnd.uniform(.12, .24); stone_piece((g * 1.3, g, g * .8), tuple(w - c), e, tuple(rnd.uniform(0, 3, 3)), STONE[j % 6], g * .16)   # stones that stick out of the break
    bpy.context.view_layer.update(); return out


def gable(loc, e, parent=None, size=1.0):   # the timber gable of the castle as it lies in the stones: oak, cream plaster, one broken corner. Origin: middle of its lower beam
    g = empty(loc, e, parent); g.scale = (size,) * 3; w, h = .92, .80; L = lambda x: h * (1 - abs(x) / w)
    pl = [(-.80, .03), (.55, .03), (.42, .30), (.24, .50), (0, h - .06)]; mesh("plaster", [(x, y, z) for y in (-.01, .05) for x, z in pl], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9), *[(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]], K.mat("#e6dcc2", .9), None, g, False)
    for a, b, q in (((-1.04, -.09), (.04, h + .03), .12), ((-.03, h + .02), (.72, .20), .12), ((-1.0, 0), (.78, 0), .12), ((0, .02), (0, h - .04), .085), ((-.46, .02), (-.46, L(-.46) - .05), .075), ((.40, .02), (.40, L(.4) - .06), .075), ((-.44, .32), (-.04, .05), .065), ((.36, .30), (.04, .05), .065)): beam(a, b, q, -.03, .10, g, int(abs(a[0]) * 50))
    return g


def picture_19():
    """Years later: gable, roof and the other tower are a heap, only the left tower still stands. One full swing with the big mallet: the tower cracks, leans over towards us and comes down past him in five big pieces. Dust only where they land."""
    cam, aim = (1.42, -5.05, .86), (-.41, .0, 1.50); sky(**SUN); ground(); countryside(); lane_side()
    root, top = castle_down(); f = Q.grips(P.Farmer(hair=GREY_HAIR), l="grip", r="grip"); Q.helmet((0, .01, .565), (-.05, 0, 0), f.head, .98); m = Q.mallet(size=1.12); LIFT, TAP, TIP, GO = 28.68, 29.15, 29.20, 29.42
    s, lamp = O.no_sign(); s.scale = (.58,) * 3; s.location = (-2.42, 2.6, 1.42); s.rotation_euler = (.02, .10, .32); lamp.set(.3); box((.06, .06, 1.0), timber_mat("#8a6a42", "#c9a066"), (-2.46, 2.66, .45), bev=.01)   # far behind the tower: it comes into view when the tower is gone
    # what is left of the house stands high behind him: the gable leaning in its own stones, the flag, and in front the cannon
    rubble_heap((.05, 2.00), (1.35, .85, 1.62), 620, 15, .34, .18, beams=3, loose=40); gable((.02, 1.38, 1.42), (-.20, .16, .20), size=1.28); flag((-.62, 1.35, 1.05), t=.4, turn=.25, pole=2.10, w=.74, h=.46, c=CASTLE["flag_c"]).rotation_euler = (.06, .13, .25)
    rubble_heap((.70, -1.75), (.42, .28, .16), 90, 12, .15, .05, (.09, .18), beams=0, loose=20); cannon((.60, -1.78, .34), (.30, .42, .95), .80); loose_straw([(-.6, -1.6, 1.2, .5, 120)], z=.03)
    grass(cam[:2], aim=PI / 2 + .35, angle=30, holes=((-1.75, 2.2, -.25, 2.4),), flowers=26, far=30, clear=((.70, -1.75, .50),)); camera(cam, aim, 50); glow((.9, -2.6, 2.1), (0, 0, 1.6), 30, .9)
    foot = V(CASTLE["x"][0], .30, .34); hitp = V(-.90, -.17, 1.02); r = np.random.RandomState(9); G_ = 15.0; parts = tower_pieces(top)
    # where each piece comes to rest: place, height of its middle, how it has turned on the way (axis, degrees)
    REST = [((-1.42, .40), .44, (.8, -.5, 0), 52), ((-.80, -.42), .30, (1, -.35, .2), 78), ((-1.62, -.30), .34, (.8, -.6, .1), 96), ((-1.02, -1.12), .38, (1, .20, -.2), 100), ((-1.75, 1.0), .46, (.6, -1, 0), 84)]
    lean = lambda t: 20 * min(1, max(0, (t - TIP) / (GO - TIP))) ** 1.9; ax = unit(V(.90, -.44, 0)); piv = V(foot) + V(-.22, -.46, 0)   # it goes over towards us and to the left
    def whole(t):   # the tower while it is still one: turned about the edge of its foot
        x = max(0, t - TAP); a = math.radians(lean(t) + .9 * math.exp(-x * 9) * math.sin(x * 62) * (t >= TAP) + 1.0 * ease(t, TAP, TAP + .04)); R = Matrix.Rotation(a, 4, Vector(tuple(ax))); return Matrix.Translation(tuple(piv)) @ R @ Matrix.Translation(tuple(V(foot) - piv))
    start = []
    for i, (e, c, *_) in enumerate(parts):
        go = GO + (.05, .0, .02, -.02, .01)[i]; M = whole(go) @ Matrix.Translation(tuple(c)); M2 = whole(go - .01) @ Matrix.Translation(tuple(c)); p0 = V(M.translation); vz = (p0 - V(M2.translation))[2] / .01; (x1, y1), z1, axis, deg = REST[i]; T = (vz + math.sqrt(vz * vz + 2 * G_ * max(.05, p0[2] - z1))) / G_; start.append((e, c, go, M.to_3x3(), p0, vz, T, V(x1, y1, z1), Vector(axis).normalized(), math.radians(deg)))
    land = sorted((go + T, i) for i, (_, _, go, _, _, _, T, *_) in enumerate(start)); print("19 pieces land", [(round(a, 2), i) for a, i in land])
    puff = [(TAP, hitp + [0, .10, 0], (.05, .04, .06), (.2, -.5, .4), (.3, .2, .3), 7, .09), (TIP, foot + [0, .55, -.1], (.40, .10, .06), (0, .8, .4), (.5, .3, .3), 16, .26)]
    for a, i in land: q = V(REST[i][0][0], REST[i][0][1], .06); puff += [(a - .02, q + [0, .22, -.02], (.42, .12, .02), (0, .3, .16), (1.6, .4, .10), 14, .12), (a, q + [-.1, .95, .05], (.45, .20, .08), (-.1, .7, .7), (.5, .3, .3), 10, .30)]
    dust = Dust(puff, life=1.5, thick=2.2)
    def bits(n, at, t0, v, vs, size, sp=.05): return [(stone_piece((k * 1.5, k, k * .9), (0, 0, -9), e=(0, 0, 0), c=STONE[i % 6], bev=k * .15), t0, V(at) + r.normal(size=3) * sp, V(v) + r.normal(size=3) * V(vs), r.uniform(-14, 14, 3), k) for i, k in enumerate(r.uniform(*size, n).tolist())]
    chips = bits(14, hitp + [0, -.06, 0], TAP, (.2, -1.9, 1.6), (.8, .6, .9), (.035, .09)) + bits(12, foot + [0, -.45, .05], TIP, (-.6, -1.3, 1.0), (.9, .5, .6), (.05, .13), .16) + bits(16, foot + [-.2, -.5, 1.1], GO, (-.5, -1.2, 1.0), (.8, .5, .8), (.07, .16), .25)

    def frame(t):
        wave_flags(t); wind = ease(t, 28.30, LIFT + .22); x = max(0, t - TAP); W0 = whole(t); crack = ease(t, TAP, TAP + .05, "out"); open_ = ease(t, TIP, GO, "in"); dust.set(t); after = ease(t, TAP + .05, TAP + .28)
        for i, (e, c, go, R0, p0, vz, T, end, axis, deg) in enumerate(start):
            if t < go: sg = (0, 1, -1, 1, -1)[i]; lv = (0, 1, 1, 2, 2)[i]; M = W0 @ Matrix.Translation(tuple(V(c) + V(.018 * sg * crack + .05 * sg * open_, -.022 * lv * crack - .05 * lv * open_, .012 * lv * crack + .05 * lv * open_))) @ Matrix.Rotation(math.radians(1.2 * (lv % 2) * crack + 5 * sg * open_), 4, "Y")
            else:
                q = t - go; u = min(1, q / T); c0 = V(whole(go) @ Vector(tuple(V(c) + V(.068 * (0, 1, -1, 1, -1)[i], -.072 * (0, 1, 1, 2, 2)[i], .062 * (0, 1, 1, 2, 2)[i])))); z = c0[2] + vz * q - G_ / 2 * q * q; h = max(0, q - T); hop = .07 * math.sin(PI * min(1, h / .16)); tw = math.radians(1.2 * ((0, 1, 1, 2, 2)[i] % 2) + 5 * (0, 1, -1, 1, -1)[i])
                p_ = V(*(c0[:2] + (end[:2] - c0[:2]) * u ** .9), max(end[2], z) + hop); M = Matrix.Translation(tuple(p_)) @ Matrix.Rotation(deg * (u * .92 + .08 * min(1, h / .12)), 4, axis) @ R0.to_4x4() @ Matrix.Rotation(tw * (1 - u), 4, "Y")
            e.matrix_world = M
        for o, t0, p0, v, spin, k in chips: q = t - t0; o.hide_render = q <= 0; q = max(q, 0); z = p0[2] + v[2] * q - 4.9 * q * q; ld = (v[2] + math.sqrt(v[2] ** 2 + 19.6 * max(.01, p0[2] - k * .5))) / 9.8; u = min(q, ld); o.location = (p0[0] + v[0] * u, p0[1] + v[1] * u, max(k * .5 + .01, z) if q < ld else k * .5 + .01); o.rotation_euler = tuple(spin * u)
        # the swing: phi = where the handle points from his hands to the head, seen from above (0 = right, -90 = towards us, -186 = the tower); it winds up behind his left shoulder, comes round in front of him, and after the hit he pulls it back out of the way
        phi = math.radians(keys(t, (27.93, -168), (28.28, -168), (LIFT + .22, 22, "io"), (28.98, 30, "out"), (TAP, -186, "in"), (TAP + .05, -182, "out"), (TAP + .32, -74, "io"))); el = math.radians(keys(t, (27.93, -38), (28.28, -38), (LIFT + .16, 40, "io"), (28.98, 40), (29.05, 6), (TAP, 0, "in"), (TAP + .05, 2, "out"), (TAP + .32, -46, "io")))
        sw = (min(30, math.degrees(phi)) - 30) / -216 if t < TAP + .05 else 1.0; back = ease(t, TAP + .05, TAP + .32); H_ = V(keys(sw, (0, (.27, -.24, 1.20)), (.45, (.10, -.46, 1.08), "lin"), (1, (-.13, -.43, 1.02), "lin"))) - [0, 0, .12 * (1 - ease(t, 28.28, LIFT))] + V(.10, .10, -.09) * back
        u = V(math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el)); tan = V(math.sin(phi), -math.cos(phi), 0); head = H_ + u * .76; place(m, np.stack([tan, u, np.cross(tan, u)], 1) * 1.12, head)
        turn_ = keys(sw, (0, 34), (.45, 0, "lin"), (1, -36, "lin")) + 22 * back; shut = ease(t, TAP - .04, TAP + .03) * (1 - ease(t, 29.40, 29.48)); br = 1 - ease(t, 27.93, 28.30); see = ease(t, 29.40, 29.50); f.pose(at=(.02 + .05 * back, .02 + .05 * back), yaw=turn_, lean=keys(sw, (0, -7), (1, 9)) - 13 * back, side=keys(sw, (0, 5), (1, -5)) + 9 * back, low=.05 + .05 * keys(sw, (0, .3), (1, 1)) + .02 * math.sin(t * 9) * br, head=(keys(sw, (0, -52), (.5, -34), (1, -4)) - 18 * back + 50 * ease(t, 29.92, 30.04), 4 + 8 * shut + 6 * br - 8 * see + 14 * ease(t, 29.62, 29.90) - 10 * ease(t, 29.92, 30.04), 6 * back), foot_l=(.30, .02, 20, 0, 0), foot_r=(-.24, -.06, -34, 0, 0))
        hands = {}
        for q, g in (("r", .60 + .12 * (1 - sw) + .10 * back), ("l", .86)):   # the lower hand slides along the handle
            sh = V(f.torso.matrix_world @ Vector(((.225 if q == "l" else -.225), 0, .985))); far = head - sh; al = float(far @ u); g = max(g, al - math.sqrt(max(0, .60 ** 2 - max(0, float(far @ far) - al * al)))) if q == "r" else g; at = head - u * g; fd = at - sh; fd = unit(fd - u * (fd @ u)); pd = np.cross(u, fd); pd = pd if pd[2] < 0 else -pd; hands[q] = (tuple(at - pd * .026), tuple(pd), tuple(fd))
        f.pose(hand_l=hands["l"], hand_r=hands["r"], elbow_l=(.8, .2, -.7), elbow_r=(-.8, .2, -.7)); us = ease(t, 29.92, 30.02); f.face(look=(lerp(-.55 - .15 * see, 0, us), lerp(.1 + .35 * see - .7 * ease(t, 29.60, 29.92), .03, us)), wide=.92 + .20 * see * (1 - us), pupil=.8 - .16 * see * (1 - us), lid=max(lerp(.42 - .15 * wind, 1.0, shut) * (1 - see), .36 * us), low=.45 * shut + .15 * us, brow=blend(blend(blend(blend((.0, .5), (-.5, -.3), wind), (-1.1, .2), shut), (1.4, 1.0), see), (.2, .9), us), mouth="flat" if t > 29.95 else "oh" if t > 29.44 else "grimace" if t > 28.96 else "flat")   # and last of all a tired look at us
        print("19 reach", {q: round(reach(f, q), 2) for q in "lr"}, "lean", round(lean(t), 1), "mallet", np.round(head, 2))
    return frame


# ================================================================ 19b
def picture_19b():
    """She looks for the castle with big binoculars. Lawn, hedge, sky. She lowers them, a small "oh", one brow goes up, and she looks at us."""
    a = math.radians(16); cam, aim = (2.30 * math.sin(a), -2.30 * math.cos(a), 1.30), (.0, -.05, 1.395); sky(**SUN); ground(); countryside(); lane_side(); grass(cam[:2], aim=PI / 2 + a, angle=26, flowers=26, far=30)
    w = P.Council(front=True); b = Q.binoculars(size=1.25, strap=False); camera(cam, aim, 43.5); GO, STOP, DOWN, BROW = 30.18, 30.66, 30.96, 31.06; glow((.15, -1.75, 1.95), (0, -.1, 1.78), 9, .6); small = None

    def frame(t):
        sw = keys(t, (GO, -34), (STOP, 30, "io"), (30.76, 30), (DOWN, 10)); k = ease(t, 30.74, DOWN); w.pose(at=(0, 0), yaw=2 + sw * .35, lean=2 - 2 * k, head=(sw * .65 + 6 * k, 2 - 4 * k, 6 * ease(t, BROW - .04, BROW + .08))); H = w.head.matrix_world; R = np.array(H.to_3x3()); R /= np.linalg.norm(R[:, 0]); eye = V(H @ Vector((0, -.262, .305))); low = V(w.torso.matrix_world @ Vector((.0, -.250, 1.385)))
        Rb = turn(*(np.array([lerp(p, q, k) for p, q in ((w.p["yaw"] + w.p["head"][0], w.p["yaw"] + 8), (13, 20))]))); p = eye + (low - eye) * k; b.matrix_world = Matrix.Translation(Vector(tuple(p))) @ Matrix(Rb.tolist()).to_4x4() @ Matrix.Scale(1.25, 4)
        side = lambda q: (tuple(p + Rb @ (V(q * .118, -.095, -.030) * 1.25)), tuple(Rb @ V(-q, .0, .42)), tuple(Rb @ V(-q * .18, -.80, .55))); w.pose(hand_l=side(1), hand_r=side(-1), grip_l="hold", grip_r="hold", elbow_l=(.7, .1, -1), elbow_r=(-.7, .1, -1))
        up = ease(t, BROW - .03, BROW + .06); w.face(look=(.22 * k, .10), lid=.06 + .20 * up, wide=1.0 + .10 * k, pupil=1.0 - .12 * k, brow=blend(blend((.5, .15), (1.3, .25), k), (-.55, -.20), up), mouth="oh"); one_brow(w, 1, .050 * up); z = w.M["z"]; c = V(0, float(w.H.front(0, z)), z); q = .62 if k > .4 else .5
        for o in w._mouths["oh"]: o.scale = (q, 1, q); o.location = (0, 0, z * (1 - q))
        print("19b reach", {q: round(reach(w, q), 2) for q in "lr"})
    return frame


# ================================================================ 20 and 21: the empty field
def _floor(x, y):   # how far a point is outside the floor plan of the castle in metres (inside: negative): two round towers, the house between them, a doorstep
    xl, xr = CASTLE["x"]; t = np.minimum(np.hypot(x - xl, y - .30), np.hypot(x - xr, y - .30)) - .60; bx = lambda x0, x1, y0, y1: np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1)); return np.minimum(t, np.minimum(bx(xl, xr, -.42, 2.15), np.minimum(bx(-1.20, -.08, -.72, 0), bx(-2.9, 2.6, .10, .52))))


def field(cam, a, angle=30, dy=0.0, near=.9, flowers=26):
    """The yard after everything is gone: the same sky, hedge and trees as in picture 1, lawn, and a pale patch in the shape of the castle's floor where nothing has grown for years. dy: how far the patch is moved towards us."""
    sky(**SUN); ground(); countryside(); lane_side(); x0, x1, y0, y1 = -3.0, 3.0, -1.0 + dy, 2.5 + dy; grass(cam[:2], aim=a, angle=angle, near=near, far=30, holes=((x0, x1, y0, y1),), flowers=flowers, clear=((0, -.4 + dy, 1.8),))
    r = np.random.RandomState(21); n = int(12500 * (x1 - x0) * (y1 - y0) * QUAL["grass"]); p = r.uniform((x0 - .16, y0 - .16), (x1 + .16, y1 + .16), (n, 2)); d = _floor(p[:, 0], p[:, 1] - dy) + .035 * np.sin(p[:, 0] * 9 + 1) * np.sin(p[:, 1] * 11) + r.normal(size=n) * .018; bald = d < 0; keep = ~bald | (r.rand(n) < .55); p, d, bald = p[keep], d[keep], bald[keep]; n = len(p)
    hump = .5 + .5 * K.wob(np.c_[p, np.zeros(n)], .11, 2); green = pal(GRASS)[r.choice(6, n, p=[.24, .26, .2, .16, .09, .05])] * (r.uniform(.72, 1.2, n) * (.86 + .22 * hump))[:, None]; pale = pal(["#d9cf93", "#c9c07a", "#e6dcab", "#b9b96c", "#cdb983"])[r.randint(0, 5, n)] * r.uniform(.85, 1.15, (n, 1)); L = r.uniform(.045, .11, n) * (.72 + .55 * hump) * np.where(bald, .52, 1)
    blades(np.c_[p, ground_z(p[:, 0], p[:, 1]) - .004], r.uniform(0, 2 * PI, n) * .7 + .8 * hump, L, r.uniform(.0018, .0034, n), r.uniform(.05, .75, n) ** 1.3, np.where(bald[:, None], pale, green), leaf_mat(through=.38, vary=(.96, 1.04)), "lawn where it stood")
    X, Y_ = np.meshgrid(np.linspace(x0, x1, 200), np.linspace(y0, y1, 120), indexing="ij"); inside = _floor(X, Y_ - dy) < .01; k = (np.arange(199)[:, None] * 120 + np.arange(119)[None]); ok = inside[:-1, :-1] & inside[1:, :-1] & inside[1:, 1:] & inside[:-1, 1:]; k = k[ok]; N = Nodes("dry earth"); v = attr(N, "rest"); b = noise(N, v, 24, 5); m = N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, mix(N, noise(N, v, 3, 4), rgb("#c3b07c"), rgb("#a8935f")), b, .7, 1.3), "Roughness": .97, "Specular IOR Level": .1, "Normal": bump(N, b, .6, .02)}))
    mesh("dry earth", np.stack([X, Y_, ground_z(X, Y_) + .006], -1).reshape(-1, 3), np.stack([k, k + 120, k + 121, k + 1], 1).astype(np.int32), m); q = [(xl_, .30 + dy) for xl_ in CASTLE["x"]]
    for i, (x, y) in enumerate(q): ang = r.uniform(0, 6.28, 5); [stone_piece((g * 1.4, g, g * .8), (x + .5 * math.cos(b_), y + .5 * math.sin(b_), g * .25 + float(ground_z(x, y))), e=(0, 0, b_ * 3), c=STONE[(i + j) % 6], bev=g * .15) for j, (b_, g) in enumerate(zip(ang.tolist(), r.uniform(.05, .10, 5).tolist()))]   # a few stones he missed


def one_straw(l, r, seed, w=.0065):   # a single stalk that can be blown about: put(place, turn)
    q = np.random.RandomState(seed); o = strands(np.zeros((1, 3)), np.array([(1.0, .1, .05)]), np.array([(0, 0, 1.0)]), np.array([l]), np.array([w]), straw_colours(q, 1) * 1.1, straw_mat(), np.array([.03]), rings=8, name="one straw"); return o


class Hen:
    """A white toy hen, .56 m high: ball body, fan of a tail, red comb, dot eyes, orange legs. put(place on the ground, yaw (0 = she walks towards us), s = metres walked, look = degrees her head is turned, up = head raised 0 to 1, lid = 0 to 1)."""
    LEG = .150
    def __init__(s):
        s.root = empty(); s.body, s.neck, s.head = empty(parent=s.root), empty(parent=s.root), empty(parent=s.root); W_, RED, OR = "#f4efe2", "#d2241a", "#e8902a"; white, red, orange = cloth_like(), vinyl(RED, .45, .2), vinyl(OR, .5, .15)
        B_ = Clay(W_); B_.add(ell((0, .0, 0), (.128, .170, .125))); B_.add(ell((0, -.085, .055), (.090, .095, .100)), k=.05)
        for i, (x, a) in enumerate(((0, 0), (-.034, -.22), (.034, .22), (-.062, -.46), (.062, .46))): B_.add(ell((x, .185 - abs(x) * .4, .120 - abs(x) * .3), (.022, .060, .125), (-.42, a, 0)), "#e4dcc8" if i else W_, k=.012)
        for sg in (-1, 1): B_.add(ell((sg * .118, .030, .010), (.028, .115, .070), (.16, 0, sg * .10)), "#e9e2d0", k=.010); B_.tint(free(lambda P, sg=sg: np.abs(np.linalg.norm((P - [sg * .13, -.02, .01]) / [1, 1.5, 1], axis=1) - .075) - .003, [-1] * 3, [1] * 3), "#b9ad94", .004, .7)
        B_.bump(lambda P: .0022 * np.sin(P[:, 1] * 120 + 2 * np.sin(P[:, 0] * 40)) * np.sin(P[:, 2] * 110)); B_.mesh(white, .005, s.body, "hen")
        N_ = Clay(W_); N_.add(cap((0, 0, 0), (0, -.020, .150), .078, .050)); N_.mesh(white, .005, s.neck, "hen neck")
        H = Clay(W_); H.add(ell((0, 0, .02), (.062, .066, .064))); H.mesh(white, .004, s.head, "hen head"); C = Clay(RED)
        for y, z, q in ((-.042, .082, .020), (-.012, .100, .026), (.022, .094, .023), (.048, .074, .016)): C.add(ell((0, y, z), (.011, q, q * 1.15)), k=.008)
        for sg in (-1, 1): C.add(ell((sg * .013, -.066, -.035), (.011, .012, .024)), k=.004)
        C.mesh(red, .0035, s.head, "comb"); lathe([(.021, 0), (.017, .02), (.0015, .055)], orange, (0, -.058, .012), (PI / 2 + .12, 0, 0), s.head, 20)
        wh, bl, sk = K.mat("#fffdfa", .16, coat=.6, emit=.10), K.mat("#040404", .16, coat=.4), vinyl("#e9b6a0", .5, .1); s.lids = []
        for sg in (-1, 1): e = empty((sg * .040, -.040, .036), (0, 0, sg * .62), s.head); K.ball((.021, .013, .023), wh, parent=e, n=24); K.ball((.0095, .006, .0105), bl, (-sg * .004, -.0105, 0), parent=e, n=16); s.lids.append(K.ball((.023, .0155, .025), sk, parent=e, n=24))
        s.legs = [Tube(orange, s.root, seg=12) for _ in (0, 1)]; s.feet = []
        for _ in (0, 1):
            g = empty(parent=s.root); s.feet.append(g)
            for a in (-.5, 0, .5, PI): l = .062 if a != PI else .034; tubes([([(0, 0, .010), (math.sin(a) * l, -math.cos(a) * l, .008)], np.array([.009, .005]), OR)], orange, 8, g)
    def put(s, at, yaw, walked=0.0, look=0.0, up=0.0, lid=0.0, nod=0.0):
        R = turn(yaw); bob = .010 * abs(math.sin(PI * walked / .15)); p0 = V(at[0], at[1], float(ground_z(at[0], at[1])) + .030); c = p0 + [0, 0, s.LEG + .115 + bob]; place(s.root, np.eye(3), (0, 0, 0)); w = 2.5 * math.sin(PI * walked / .15); place(s.body, turn(yaw) @ turn(0, 0, w), c)
        thrust = .030 * math.sin(2 * PI * walked / .15) * (1 - up); n = c + R @ V(0, -.110, .065); h = n + R @ V(0, -.050 - thrust, .165 + .025 * up); place(s.neck, turn(yaw) @ turn(0, math.degrees(math.atan2(.03 + thrust, .165))), n); place(s.head, turn(yaw + look) @ turn(0, nod, 10 * up), h)
        for i, (sg, ph) in enumerate(((-1, 0), (1, .5))):
            u = (walked / .30 + ph) % 1; v = max(0, u - .5) * 2; fw, z = (.075 - .30 * u if u < .5 else -.075 + .15 * v), .055 * math.sin(PI * v); a = c + R @ V(sg * .050, .015, -.090); f = p0 + R @ V(sg * .050, .01 - fw, z); s.legs[i].set([a, (a + f) / 2 + R @ V(0, .020, 0), f + [0, 0, .008]], [.018, .010, .009], R @ V(1, 0, 0)); place(s.feet[i], turn(yaw) @ turn(0, -20 * math.sin(PI * v)), f)
        for L in s.lids: k = lid; lh = lerp(.004, .025, k); L.hide_render = k <= .02; L.scale = (.023, .0155, lh); L.location = (0, 0, .023 * (1 - k))


def cloth_like():   # soft feathers: the colours of the shape, a little light through them
    N = Nodes("feathers"); v = attr(N, "rest"); n = noise(N, v, 70, 3, (1, .35, 1)); return N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, attr(N, "Col", "Color"), n, .88, 1.06), "Roughness": .82, "Sheen Weight": .25, "Specular IOR Level": .2, "Normal": bump(N, n, .35, .004)}))


CAM20, AIM20, LENS20 = (.55, -4.55, 1.50), (.04, -1.30, .36), 25.5   # the same side as picture 1, but closer, and looking down on the floor


def picture_20():
    """The place of the very first picture: no haystack, no castle, no farmer. The pale floor plan fills the middle of the picture, and a hen walks in where the door was, stops, and looks at us."""
    a = math.atan2(AIM20[1] - CAM20[1], AIM20[0] - CAM20[0]); field(CAM20, a, 40, dy=-1.3, near=1.0); camera(CAM20, AIM20, LENS20); h = Hen()
    g = float(ground_z(-.12, -3.35)); m = Q.mallet(size=1.05); place(m, turn(-112, 4, 0) * 1.05, (-.02, -3.40, g + .10)); Q.helmet((.56, -3.26, g + .02), (-.34, .20, .5), None, .88)   # his tools of picture 19 lie in the grass: he is done
    S = [(one_straw(l, None, i, w_), t0, y, v, hh, sp) for i, (l, w_, t0, y, v, hh, sp) in enumerate(((.38, .012, 31.10, -.60, 2.5, .40, 9.0), (.30, .010, 31.42, -2.85, 2.1, .25, -8.0)))]
    P0, P1, STOP = V(1.02, -2.50), V(.10, -1.88), 32.04; way = P1 - P0; long_ = float(np.hypot(*way)); yaw = math.degrees(math.atan2(way[0], -way[1]))

    def frame(t):
        k = ease(t, 31.20, STOP, "lin"); k = 1 - (1 - k) ** 1.25; at = P0 + way * k; us = ease(t, STOP + .02, STOP + .12, "out"); shut = keys(t, (STOP + .20, 0), (STOP + .24, 1), (STOP + .29, 0)); to = math.degrees(math.atan2(CAM20[0] - at[0], -(CAM20[1] - at[1]))); d = (to - yaw + 180) % 360 - 180
        h.put(at, yaw + .55 * d * us, long_ * k, .45 * d * us, us, shut, -14 * us); BIG = 1.28; h.root.scale = (BIG,) * 3; h.root.location = tuple(V(*at, float(ground_z(*at)) + .03) * (1 - BIG))   # a big hen: she is the only one in the picture
        for i, (o, t0, y, v, hh, sp) in enumerate(S): u = t - t0; x = -1.35 + v * u + .10 * math.sin(u * 7 + i); hop = abs(math.sin(u * 4.6 + i * 1.3)); o.location = (x, y + .12 * math.sin(u * 3 + i), float(ground_z(x, y)) + .09 + hh * hop); o.rotation_euler = (sp * u * .4, sp * u, .5 * math.sin(u * 5 + i))
    return frame


JOIN = 34.80   # 21: from here on it is the yard of picture 1 behind the straw


def picture_21():
    """In the middle of the pale patch he sits on one bale, grey, content. He turns his head to us, beams on "plan", takes the bale beside him and throws it into the lens. Behind the straw the yard changes to that of picture 1, and the bale lands in the arms of the young farmer, exactly as it lies there in the first frame of the film."""
    now = {"field": _picture_21()}

    def frame(t):
        k = "yard" if t >= JOIN - 1e-6 else "field"
        if k not in now: now.clear(); bpy.context.view_layer.update(); reset(); now[k] = _landing() if k == "yard" else _picture_21()
        now[k](t)
    return frame


def _landing():   # picture 1 before it begins: everything as in its first frame, only the bale is still on its way from the lens to his arms
    first = O.last_bale(); first(0); bpy.context.view_layer.update(); sc = bpy.context.scene; cam = sc.camera; b = min((o for o in bpy.data.objects if o.type == "MESH" and not o.parent and not o.hide_render), key=lambda o: float(np.linalg.norm(V(o.matrix_world.translation) - (.18, -2.40, .74)))); M1 = b.matrix_world.copy(); print("21: the bale of picture 1 is", b.name, np.round(V(M1.translation), 2))
    to = unit(V(AIM1) - V(CAM1)); right = unit(np.cross(to, Z3)); up = np.cross(right, to); R0 = Matrix(np.stack([up, -right, -to], 1).tolist()).to_quaternion(); p0 = V(CAM1) + to * .92 + up * .02; p1, R1 = V(M1.translation), M1.to_quaternion(); d = cam.data.dof; f0 = float((V(d.focus_object.matrix_world.translation) - V(CAM1)) @ to) if d.focus_object else d.focus_distance; d.focus_object = None; l = glow(V(CAM1) + up * .22 - right * .20, p0, 5.0, .3)   # as bright as the straw of the field, gone when the bale has landed

    def frame(t):
        first(0); u = min(1, max(0, (t - JOIN) / (35.04 - JOIN))); k = u ** 1.7; b.rotation_mode = "XYZ"; b.location = tuple(p0 + (p1 - p0) * k + up * .10 * math.sin(PI * k)); b.rotation_euler = R0.slerp(R1, k).to_euler(); d.focus_distance = lerp(.70, f0, k ** .7); l.data.energy = 5.0 * (1 - k) ** 3
    return frame


def _picture_21():
    cam, aim = V(-.78, -3.98, 1.24), V(.02, -1.45, 1.150); a = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); field(cam, a, 34, dy=-1.3, near=.7, flowers=22); X, Y = 0.0, -1.45; yaw = -14; f = Q.grips(P.Farmer(hair=GREY_HAIR), l="hold", r="hold"); lens = camera(cam, aim, 50, focus=(X, Y - .3, 1.3), fstop=4.0); gz = float(ground_z(X, Y))
    bale((X, Y + .06, gz + .205), (0, 0, math.radians(yaw)), 1, size=(.98, 1.0, .88), old=.25); b = bale((0, 0, 0), kind=2, size=(.62, .80, .80), fresh=.6); loose_straw([(0, -1.75, .7, .3, 260), (.6, -1.9, .3, .2, 120)], z=.03); glow(cam + [-.5, .5, .7], (X, Y, 1.35), 22, .8)
    FAIR, NOD, GRAB, SHOVE, END = 32.98, 33.55, 33.94, 34.38, 34.74; ex, fw = V(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0), V(math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0); C0 = V(X, Y, gz); L = lambda x, y, z: C0 + ex * x + fw * y + [0, 0, z]; to = unit(aim - cam)
    for k, z in enumerate((.205, .60)): bale(tuple(L(.93 + .02 * k, .36, z)), (0, 0, math.radians(yaw + 3 - 5 * k)), 1 + k, size=(.62, .95, .88), old=.25)   # the stack at his side
    fall = Falling([(SHOVE + .02, tuple(L(0, .75, 1.0)), (.25, .10, .15), tuple(-to * 2.0 + [0, 0, .8]), (.9, .6, .7), 150)], seed=12, thick=1.6)

    def frame(t):
        br = .006 * math.sin((t - 32.4) * 5); g = ease(t, GRAB, GRAB + .16); lift = ease(t, GRAB + .16, SHOVE - .04); s = ease(t, SHOVE - .02, SHOVE + .12, "in"); fly = ease(t, SHOVE + .06, END - .10, "lin")
        f.pose(at=(X, Y + .02), yaw=yaw, sit=.42 + br * .3, lean=3 + br * 60 + 8 * s + 3 * g * (1 - lift), side=6 * g * (1 - lift))
        # the bale: beside him, up before his chest, a shove, and into the lens
        hold = L(.0, .50, .93); c = V(keys(lift, (0, tuple(L(.88, .36, .97))), (.50, tuple(L(.50, .48, 1.06)), "lin"), (1, tuple(hold), "lin"))) + fw * .20 * s; e = V(0, 0, math.radians(yaw) + .12 * (1 - lift))
        end = cam + to * .62 + [0, 0, -.02]; k = fly ** 1.25; c = c * (1 - k) + end * k + [0, 0, .22 * math.sin(PI * min(1, fly))]; b.location = tuple(c); b.rotation_euler = (e[0] - 1.45 * k, e[1] + 1.35 * k, e[2] * (1 - k) + (a - PI / 2) * k); bx = V(math.cos(e[2]), math.sin(e[2]), 0)
        turn_ = keys(t, (32.47, -30), (FAIR, -30), (33.28, 0, "io"), (GRAB, 0), (GRAB + .18, 24), (SHOVE - .08, 2)); nod = keys(t, (32.47, 4), (NOD, -3), (33.70, 17, "io"), (33.88, 0), (GRAB, 0), (GRAB + .18, 18), (SHOVE - .08, 2)); arms = ease(t, GRAB - .06, GRAB + .12) * (1 - ease(t, END - .35, END - .10))
        kz = float((f.torso.matrix_world @ Vector((.15, -.06, .70))).z) + .125; knee = lambda sg: (tuple(L(sg * .215, .47, 0) + [0, 0, kz - gz]), (0, 0, -1), tuple(fw * .9 + ex * -sg * .10 + V(0, 0, -.30))); hw = .27; top = 1 - ease(lift, .25, .85); grab = lambda sg: (tuple(c + bx * sg * hw - [0, 0, .02]), tuple(-bx * sg), tuple(fw * .8 + V(0, 0, .35))) if sg < 0 or top <= 0 else (tuple(c + bx * lerp(hw, -.22, top) + [0, 0, lerp(-.02, .165, top)]), tuple(blend(tuple(-bx), (0, 0, -1), top)), tuple(blend(tuple(fw * .8 + V(0, 0, .35)), tuple(ex * .9 + fw * .4), top)))   # he takes it by the near edge of its top, off the stack, and his hand runs along it to the far end
        reach_ = lambda sg: tuple(blend(tuple(p), tuple(q), ease(t, SHOVE + .06, SHOVE + .16)) for p, q in zip(grab(sg), (tuple(L(sg * .20, .74, 1.02)), (sg * -.2, *(fw * .9)[1:2], .2), tuple(fw * .3 + V(0, 0, 1))))); far = reach_ if t >= SHOVE + .06 else grab
        hl = blend(knee(1), far(1), arms); hl = (tuple(V(hl[0]) + ex * .16 * math.sin(PI * arms) * (t < SHOVE)), *hl[1:]); hr = blend(knee(-1), far(-1), ease(t, GRAB + .28, SHOVE - .06) * (1 - ease(t, END - .35, END - .10)))   # the right hand waits on the knee until the bale is up in front of him
        f.pose(at=(X, Y + .02), yaw=yaw, sit=.42 + br * .3, lean=3 + br * 60 + 8 * s + 3 * g * (1 - lift), side=6 * g * (1 - lift), head=(turn_, nod, 0 if t > GRAB else 3 * ease(t, 33.9, 34)), hand_l=hl, hand_r=hr, elbow_l=(1, .2, -.5), elbow_r=(-1, .2, -.5))
        us = ease(t, FAIR, 33.18); shut = keys(t, (33.06, 0), (33.11, 1), (33.17, 0)); warm = ease(t, NOD - .05, NOD + .10); f.face(look=blend((-.35, .05), (-.05, .04), us), wide=.96 + .06 * warm, pupil=.80 + .08 * warm, lid=max(.30 - .22 * warm, shut), low=.30 + .22 * warm, brow=(.35 + .55 * warm, .05 + .25 * warm), mouth="beam" if t > NOD + .02 else "smile"); f.brows[1].location.z += .030 * us * (1 - warm); fall.set(t)
        near = float(np.linalg.norm(c - cam)) - .22; full = float((V(X, Y - .3, 1.3) - cam) @ to); lens.data.dof.focus_object = None; lens.data.dof.focus_distance = lerp(full, max(.25, near), ease(t, SHOVE + .06, SHOVE + .16))   # the lens follows the bale: the straw stays sharp to the last frame
        print("21 reach", {q: round(reach(f, q), 2) for q in "lr"}, "bale", np.round(c, 2))
    return frame


# ================================================================ sounds
def _n(seed, d): return np.random.default_rng(seed).normal(size=int(SR * d))
def _wood(f, d=.12, k=60, seed=80): t = _t(d); return np.sin(2 * PI * f * t) * np.exp(-t * k) + .5 * np.sin(2 * PI * f * 2.7 * t) * np.exp(-t * k * 1.6) + .3 * _band(_n(seed, d), 600, 4000) * np.exp(-t * k * 2.5)
@sound
def whoomp(): t = _t(.42); f = 70 + 90 * np.exp(-t * 9); return (np.sin(2 * PI * np.cumsum(f) / SR) + .5 * _band(np.random.default_rng(71).normal(size=len(t)), 120, 900)) * np.sin(PI * np.clip(t / .42, 0, 1)) ** 1.4   # a soft cloud opens
@sound
def tape_rip():   # sticky tape comes off the reel: hundreds of tiny releases, faster and faster
    d = .66; t = _t(d); rate = 130 + 190 * t / d; saw = np.cumsum(rate) / SR % 1; return _band(_n(72, d), 900, 9000) * (.35 + np.exp(-saw * 7)) * np.interp(t, [0, .05, .5, d - .02, d], [0, .5, .8, 1, 0])
@sound
def tape_tear(): t = _t(.16); return _band(_n(73, .16), 1200, 11000) * np.exp(-t * 26) * (1 + .8 * np.sign(np.sin(2 * PI * 260 * t))) + .5 * _band(_n(74, .16), 300, 1500) * np.exp(-t * 60)
@sound
def paper_slap(): t = _t(.26); return _band(_n(75, .26), 700, 7000) * np.exp(-t * 60) + .8 * np.sin(2 * PI * 150 * t) * np.exp(-t * 34) + .35 * _band(_n(76, .26), 200, 1200) * np.exp(-t * 22)
@sound
def palm_squeak(): t = _t(.20); f = 900 + 520 * (t / .2) ** .7 + 25 * np.sin(2 * PI * 38 * t); p = 2 * PI * np.cumsum(f) / SR; return (np.sin(p) + .35 * np.sin(2 * p) + .15 * _band(_n(77, .20), 800, 4000)) * np.sin(PI * t / .20) ** .8 * (.7 + .3 * np.sin(2 * PI * 55 * t))
@sound
def crow():   # one dry caw, far away
    out = []
    for d, f0 in ((.26, 560), (.30, 520)): t = _t(d); f = f0 * (1 + .12 * np.sin(PI * t / d)) ; p = 2 * PI * np.cumsum(f) / SR; y = sum(np.sin(p * k + k) / k ** .6 for k in range(1, 9)) * (.65 + .35 * np.sin(2 * PI * 68 * t)) + .8 * _band(_n(78, d), 900, 3000); out += [_band(y, 700, 3600) * np.sin(PI * t / d) ** .6, np.zeros(int(SR * .10))]
    return np.concatenate(out)
@sound
def blink_tik(): t = _t(.05); return np.sin(2 * PI * 1650 * t) * np.exp(-t * 170) + .4 * np.sin(2 * PI * 760 * t) * np.exp(-t * 120)
@sound
def wood_grunt(): t = _t(.34); f = 92 + 34 * np.sin(PI * t / .34); p = np.cumsum(f) / SR % 1; return _band((np.exp(-p * 9) - .1) * (1 + .5 * _n(79, .34)), 160, 2600) * np.sin(PI * t / .34) ** .7   # the handle creaks as he heaves it up
@sound
def swing(): t = _t(.24); y = _band(_n(81, .24), 250, 1500) + .5 * _band(_n(82, .24), 1200, 3800) * (t / .24); return y * np.interp(t, [0, .17, .24], [0, 1, 0]) ** 2
@sound
def mallet_hit(): y = np.zeros(int(SR * .5)); a = _wood(168, .2, 26); b = np.asarray(SOUND_["stone_crack"](), float); y[:len(a)] += a; b = b[:len(y)]; y[:len(b)] += .8 * b; t = _t(.5); return y + 1.1 * np.sin(2 * PI * np.cumsum(58 + 60 * np.exp(-t * 30)) / SR) * np.exp(-t * 14)
@sound
def stone_crunch(): return _grains(.55, 150, lambda x: .3 + .7 * x, 180, 2600, 83, (.012, .05)) + .5 * _band(_n(84, .60), 60, 400) * np.interp(_t(.60), [0, .1, .5, .6], [0, .6, 1, 0])
@sound
def tower_boom():
    t = _t(1.0); y = np.sin(2 * PI * np.cumsum(34 + 46 * np.exp(-t * 12)) / SR) * np.exp(-t * 4.2) * np.minimum(t / .006, 1) + .6 * _band(_n(85, 1.0), 60, 1100) * np.exp(-t * 7); s = _grains(.8, 130, lambda x: (1 - x) ** 1.5, 250, 3600, 86, (.01, .04)); y[:len(s)] += .6 * s[:len(y)]; return y
@sound
def wind(): t = _t(1.3); return (_band(_n(87, 1.3), 180, 620) * (.6 + .4 * np.sin(2 * PI * .9 * t)) + .25 * _band(_n(88, 1.3), 700, 1300) * (.5 + .5 * np.sin(2 * PI * 1.3 * t + 1))) * np.interp(t, [0, .10, .9, 1.3], [0, 1, .8, 0])
@sound
def lens_squeak(): t = _t(.13); f = 2300 - 700 * t / .13; return np.sin(2 * PI * np.cumsum(f) / SR) * np.sin(PI * t / .13) * (.6 + .4 * np.sin(2 * PI * 90 * t))
@sound
def bird():   # three notes, a blackbird after rain
    out = []
    for f0, f1, d in ((2700, 3150, .09), (3350, 2900, .11), (2450, 2850, .15)): t = _t(d); f = f0 + (f1 - f0) * t / d + 60 * np.sin(2 * PI * 34 * t); out += [np.sin(2 * PI * np.cumsum(f) / SR) * np.sin(PI * t / d) ** .8, np.zeros(int(SR * .035))]
    return np.concatenate(out)
@sound
def pluck():   # one plucked string, a warm fourth above the ground note
    d = 1.0; n = int(SR / 196); y = np.zeros(int(SR * d)); y[:n] = np.random.default_rng(89).uniform(-1, 1, n)
    for a in range(n, len(y), n): b = y[a - n:a]; k = .993 * (.5 * b + .5 * np.roll(b, 1)); y[a:a + n] = k[:len(y) - a]
    return y * np.interp(_t(d), [0, .7, 1.0], [1, .7, 0])
@sound
def eye_pop(): t = _t(.09); return np.sin(2 * PI * np.cumsum(300 + 900 * (t / .09) ** .5) / SR) * np.exp(-t * 34) * np.clip(t * 400, 0, 1)   # his eyes jump to us


@sound
def cluck():   # a hen: two short "bok", the second a little higher
    t = _t(.30); y = np.zeros(len(t))
    for a, f0, d, v in ((0, 430, .075, .8), (.13, 520, .10, 1.0)): i = (t >= a) & (t < a + d); u = (t[i] - a) / d; ph = np.cumsum(f0 * (1 + .35 * np.sin(PI * u))) / SR; y[i] = v * np.sin(PI * u) ** .6 * (_band(2 * (ph % 1) - 1 + .15 * _n(91, 1)[:i.sum()], 380, 2600))
    return y


@sound
def nod_tok(): return _wood(420, .11, 55, 90)
from castle_film import SOUND as SOUND_   # stone_crack lives in castle_shots_open.py


SHORT = {"12b": picture_12b, "12c": picture_12c, "17": picture_17, "18": picture_18, "19": picture_19, "19b": picture_19b, "20": picture_20, "21": picture_21}
HOLD_SHORT = {"18": dict(push=0, boxes=((0, .10, 1, 1),)), "20": dict(push=0, boxes=((0, .40, 1, .84),))}
CUES_SHORT = {"3": [(2.89, "whoomp", .45)], "12b": [(15.96, "tape_rip", .42), (16.89, "tape_tear", .75)], "12c": [(17.72, "paper_slap", .85), (17.80, "palm_squeak", .22), (18.12, "eye_pop", .20)],
              "17": [(25.38, "straw_rustle", .30), (25.62, "straw_rustle", .45), (25.90, "straw_rustle", .32), (26.19, "crow", .22)], "18": [(27.42, "blink_tik", .12), (27.62, "blink_tik", .22), (27.74, "straw_rustle", .10)],
              "19": [(28.55, "wood_grunt", .38), (28.99, "swing", .55), (29.15, "mallet_hit", 1.0), (29.22, "stone_crunch", .55), (29.73, "stone_knock", .60), (29.86, "tower_boom", 1.0)], "19b": [(30.14, "wind", .28), (30.86, "lens_squeak", .16)],
              "20": [(31.39, "wind", .30), (31.50, "cluck", .30), (32.08, "cluck", .42)], "21": [(32.98, "pluck", .45), (33.70, "nod_tok", .40), (34.06, "straw_rustle", .35), (34.40, "straw_push", .75), (34.92, "straw_burst", .40), (35.00, "bale_thud", .45)]}
PICS = {"12b": (picture_12b, 16.95, 15.94, 17.19), "12c": (picture_12c, 18.30, 17.19, 18.78), "17": (picture_17, 25.9, 25.35, 26.67), "18": (picture_18, 27.0, 26.67, 27.93), "19": (picture_19, 29.50, 27.93, 30.13), "19b": (picture_19b, 31.25, 30.13, 31.39), "20": (picture_20, 31.8, 31.39, 32.47), "21": (picture_21, 33.4, 32.47, 35.04)}
if __name__ == "__main__": short_main(PICS, __doc__)
