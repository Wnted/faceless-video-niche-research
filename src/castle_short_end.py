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
    yard("open"); cam, aim = tuple(W(-.045, -3.3, 1.60)), tuple(W(-.045, 0, 1.335)); grass(cam[:2], aim=PI / 2 + a, angle=24, holes=((-6, 6, -.6, 4),), flowers=20)
    tw = Q.YearTower((.10, -1.95), short=True); tw.set(4, 4, 0, 1)
    w = P.Council(front=True); f = Q.grips(Farmer(), l="hang", r="hang"); reel = Reel(); PULL, TEAR = 16.60, 16.89
    camera(cam, aim, 50, focus=tuple(W(0, -.25, 1.7)), fstop=2.0); glow(W(.75, -1.9, 1.75), W(.33, 0, 1.62), 26, .7)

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
    """Only the foot of the tower. A flat hand slaps the label under START and strokes it smooth; at the left edge the farmer, down on the lawn, reads it, and his face falls."""
    X, Y = .10, -1.95; yard("open"); d = 1.38; cam, aim = (X + .0925, Y - .04 - d, .37), (X + .0925, Y - .04, .300); grass(cam[:2], aim=PI / 2, angle=34, near=.42, holes=((-6, 6, -.6, 4),), flowers=9, clear=((X, Y - .15, .42), (cam[0], cam[1] + .6, .32)))
    tw = Q.YearTower((X, Y), short=True); tw.set(4, 4, 0, 1, label=True); arm = Arm(); lab = tw.label; f = Q.grips(Farmer(), l="flat", r="flat"); SLAP, SMOOTH, FALLS = 17.72, 17.95, 18.06; camera(cam, aim, 24.3, focus=(X, Y - .15, .4), fstop=5.6); glow((X + .05, Y - 1.5, .95), (X - .30, Y - .35, .45), 6, .5)
    reel = Reel(); reel.pull(tuple(V(0, 0, 0))); reel.tear([V(0, 0, -3), V(.3, 0, -3), V(.6, 0, -3)], (0, 0, 1)); gx, gy = X + .205, cam[1] + .56; reel.root.scale = (.52,) * 3; reel.root.location = (gx, gy, float(ground_z(gx, gy)) + .082); reel.root.rotation_euler = (.72, -.20, 0)   # put down in the grass, she needs her hand

    def frame(t):
        on = t >= SLAP; a = ease(t, 17.42, SLAP, "in"); s = ease(t, SLAP + .05, SMOOTH + .02); off = ease(t, SMOOTH + .03, SMOOTH + .20); hit = keys(t, (SLAP - .001, 0), (SLAP + .03, 1, "out"), (SLAP + .20, 0)); q = V(.46, -.36, .12) * (1 - a)
        tw.set(4, 4, 0, 1, bell=7 * math.exp(-max(0, t - SLAP) * 6) * math.sin(max(0, t - SLAP) * 30) * on, label=t > 17.40)
        if on: lab.flat((.215, -.0415, .285), 1.6)
        else: lab.along([V(-.065, -.060 - .10 * (1 - a), .277) + q, V(.215, -.055, .285) + q, V(.495, -.060, .293) + q])
        # the palm carries the paper in, hits it flat and strokes it to the right, over the corner and away
        p = V(X + .17 + .30 * s + .16 * off, Y - .048 - .10 * off, .285 + .02 * s + .05 * off) + (0 if on else q); arm.pose(shoulder=tuple(p + [.50, -.31, .35]), hand=(tuple(p), (-.06, 1, -.02), tuple(unit(V(-1, .02, -.12 - .10 * s)))), grip="flat", elbow=(.5, -.7, .3))
        # he lies there on his side of the tower: his face comes in from the left at the height of the label
        g = ease(t, FALLS, FALLS + .16); inn = keys(t, (17.19, .12), (17.42, 0)); f.pose(at=(X - 1.205 - .025 * g - inn, Y - .36), yaw=0, side=80, lean=0, low=.68 - .03 * hit + .012 * g, head=(33 - 4 * g, 2 + 7 * g, 6 + 6 * g), hand_l=((X - .055, Y - .77, .065), (0, 0, -1), (.75, -.6, 0)), elbow_l=(-.2, -.4, 1), hand_r=((X - 1.2, Y - .7, .3), (0, 0, -1), (0, -1, 0)), foot_l=(X - 2.0, Y - .3), foot_r=(X - 2.0, Y - .7))
        read = keys(t, (SLAP + .06, (.25, .05)), (SLAP + .16, (.45, -.15)), (18.00, (.85, -.25)), (FALLS + .10, (.0, .05))); f.face(look=(.65, .25) if t < SLAP - .10 else read, wide=.95 + .15 * hit + .06 * g, pupil=.72 - .10 * g, lid=max(.30 * (1 - ease(t, SLAP - .04, SLAP)), .9 * hit * (t > SLAP), .10 * g), brow=blend(blend((.5, -.3), (.9, .2), ease(t, SLAP, SLAP + .1)), (1.3, 1.25), g), low=.18 * (1 - g), mouth="smirk" if t < SLAP + .02 else "flat" if t < FALLS + .03 else "sad"); print("12c reach", round(arm.reach, 2), "head", np.round(V(f.head.matrix_world.translation), 2))
    return frame


# ================================================================ 17
def stalks(b, seed, n=230):   # thick single stalks lying across a bale; from far away its own fine straw looks like fur
    r = np.random.RandomState(seed + 400); h = np.array((.5, .25, .21)); ax = r.choice(3, n, p=(.16, .42, .42)); sg = r.choice((-1.0, 1.0), n); p = r.uniform(-.94, .94, (n, 3)) * h; i = np.arange(n); p[i, ax] = sg * (h[ax] - .004); N_ = np.zeros((n, 3)); N_[i, ax] = sg
    d = r.normal(size=(n, 3)) * (1.0, .8, .8); d[i, ax] = sg * r.uniform(-.04, .30, n); d /= np.linalg.norm(d, axis=1, keepdims=True); L = r.uniform(.12, .30, n); strands(p - d * (L * .5)[:, None], d, N_, L, r.uniform(.0050, .0080, n), straw_colours(r, n) * 1.08, straw_mat(), r.uniform(.01, .05, n), name="stalks on a bale", rings=4, parent=b); return b


def picture_17():
    """From above: the bare castle, and in front of it all the straw that hid it. He stands in it to his knees; the armful he flung up comes down on his cap."""
    cam, aim = (-1.95, -6.55, 3.95), (.02, -1.75, .98); c = yard("open"); a = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); grass(cam[:2], aim=a, angle=34, holes=((-6, 6, -.6, 4),), flowers=16, near=2.0, clear=((0, -2.6, 2.2),))
    X, Y = .02, -2.45; f = Q.grips(Farmer(), l="open", r="open"); r = np.random.RandomState(4)
    door = Q.OakDoor((.80, -.52, 0), size=.98); nt = Q.demolish_notice(door.leaf); nt.location, nt.scale = (0, -.10, 1.62), (1.2,) * 3   # the one she slapped on in 11
    for i in range(34):   # the bales as they fell, thrown over each other, thicker towards the castle
        x, y = r.uniform(-1.75, 1.75), r.uniform(-3.35, -1.15)
        if math.hypot(x - X, (y - Y) * 1.1) < .74 or (x < -.9 and y < -3.0): continue
        stalks(bale((x, y, .20 + .26 * r.rand() * (y > -2.2) + .05), (r.normal() * .22, r.normal() * .20, r.uniform(0, PI)), i, size=r.uniform(.72, .92), old=r.uniform(.3, .9)), i)
    for x, y, rx, ry, h, n in ((X, Y - .10, .78, .62, .40, 2600), (-1.0, -2.75, .75, .55, .30, 1500), (1.0, -2.65, .75, .60, .32, 1500), (.1, -3.25, .95, .45, .22, 1500), (-.6, -1.55, .9, .5, .42, 1500), (.9, -1.6, .8, .5, .42, 1300)): straw_heap((x, y, .02), (rx, ry, h), n, seed=int(n + x * 10), hang=.10)
    loose_straw([(0, -2.6, 1.3, .75, 2600), (0, -3.6, 1.2, .35, 700)], z=.03, thick=1.3); camera(cam, aim, 45)
    fall = Falling([(25.10, (X, Y + .05, 2.62), (.42, .20, .16), (0, 0, 1.6), (.7, .5, .6), 230), (25.16, (X - .05, Y + .10, 2.95), (.36, .20, .14), (0, 0, 1.6), (.7, .5, .6), 90)], seed=11, thick=1.9, sink=(2.4, 3.6), floor=.36)
    CAP = [(Vector((-.10, -.10, .600)), .5), (Vector((.12, -.16, .575)), -.7), (Vector((.02, .08, .640)), 1.5), (Vector((-.02, -.33, .505)), .1)]; bits = strands(np.zeros((4, 3)), np.array([(math.cos(a_), math.sin(a_), -.10) for _, a_ in CAP]), np.tile((0, 0, 1.0), (4, 1)), np.array([.30, .26, .28, .32]), np.full(4, .0062), straw_colours(r, 4), straw_mat(), .02, name="straw on his cap", rings=5, parent=f.head)
    v0 = np.empty(len(bits.data.vertices) * 3, np.float32); bits.data.vertices.foreach_get("co", v0); v0 = v0.reshape(4, -1, 3); LAND = [25.62, 25.74, 25.88, 26.02]

    def frame(t):
        wave_flags(t); fall.set(t); dn = ease(t, 25.42, 26.10); hits = sum(keys(t, (l - .001, 0), (l + .035, 1, "out"), (l + .14, 0)) for l in LAND)   # arms still up from the throw; they sink as the straw comes back
        up = lambda sg: ((X + sg * .50, Y - .30, 1.62), (sg * -.15, -.35, 1), (sg * .45, -.45, .75)); low = lambda sg: ((X + sg * .52, Y - .22, .92), (sg * .1, -.5, .75), (sg * .55, -.75, -.25))
        f.pose(at=(X, Y), yaw=-16, lean=-7 + 9 * dn, low=.03 + .03 * dn + .012 * hits, head=(-3, lerp(-26, 4, ease(t, 25.46, 25.95)) + 5 * hits, 3 * dn), hand_l=blend(up(1), low(1), dn), hand_r=blend(up(-1), low(-1), dn), elbow_l=(1, .1, -.6), elbow_r=(-1, .1, -.6))
        k = ease(t, 26.06, 26.20); f.face(look=(-.15 - .1 * k, lerp(.65, .15, dn)), wide=.96, pupil=.74, lid=min(1, .22 + .16 * k + .6 * min(1, hits)), brow=(.7 - .3 * k, 1.15), mouth="sad" if dn < .5 else "flat")
        v = v0.copy()
        for i, (o, _) in enumerate(CAP): v[i] += np.array(o) if t >= LAND[i] else (0, 0, -9)
        bits.data.vertices.foreach_set("co", v.ravel()); bits.data.update(); print("17 reach", {q: round(reach(f, q), 2) for q in "lr"})
    return frame


# ================================================================ 18
def picture_18():
    """His face fills the picture. One straw lies across his nose. Nothing moves but one slow blink."""
    yard("open"); cam, aim = (.0, -4.62, 1.70), (0, -3.1, 1.50); grass(cam[:2], aim=PI / 2, angle=26, holes=((-6, 6, -.6, 4),), flowers=6); f = Farmer(); camera(cam, aim, 50, focus=(0, -3.35, 1.6), fstop=4.0); glow((.55, -4.6, 1.9), (0, -3.2, 1.6), 9, .7); r = np.random.RandomState(2)
    f.pose(at=(0, -3.1), yaw=0, head=(0, 3, 0)); strands(np.array([(.012, -.418, .232), (-.16, -.13, .600), (.13, -.18, .575), (.05, -.08, .630)]), np.array([(1, .0, .12), (.9, .3, -.12), (.7, -.5, -.2), (-.6, .7, .05)]), np.tile((0, -.5, 1.0), (4, 1)), np.array([.27, .30, .26, .3]), np.full(4, .0052), straw_colours(r, 4), straw_mat(), np.array([.022, .02, .02, .02]), name="straw on his nose", rings=7, parent=f.head)

    def frame(t):
        shut = keys(t, (27.37, 0), (27.47, 1), (27.52, 1), (27.64, 0)); f.face(look=(0, .02), wide=1.0, pupil=.86, lid=.25 + .75 * shut, low=.10 + .25 * shut, brow=(-.15 - .25 * shut, .10), mouth="flat")
        for i, sg in enumerate((1, -1)): f.pupils[i].location.x += sg * .013; f.glints[i].location.x += sg * .013   # this close both eyes have to meet in the lens
    return frame


# ================================================================ 19
def picture_19():
    """Years later: only the left tower still stands. He winds up behind his shoulder, one full swing with the big mallet: chips fly, the tower shivers, breaks at its foot and goes over to the left. His eyes are shut from the hit on."""
    cam, aim = (1.42, -5.05, .86), (-.41, .0, 1.50); sky(**SUN); ground(); countryside(); lane_side()
    root, top = castle_down(); f = Q.grips(P.Farmer(hair=GREY_HAIR), l="grip", r="grip"); Q.helmet((0, .01, .565), (-.05, 0, 0), f.head, .98); m = Q.mallet(size=1.12); LIFT, TAP, TIP, DOWN = 28.68, 29.15, 29.38, 29.95
    s, lamp = O.no_sign(); s.scale = (.58,) * 3; s.location = (-2.42, 2.6, 1.42); s.rotation_euler = (.02, .10, .32); lamp.set(.3); box((.06, .06, 1.0), timber_mat("#8a6a42", "#c9a066"), (-2.46, 2.66, .45), bev=.01)   # far behind the tower: it comes into view when the tower is gone
    rubble_heap((.62, -3.05), (.46, .30, .17), 90, 12, .15, .05, (.09, .18), beams=0, loose=20); loose_straw([(-.6, -1.6, 1.2, .5, 120)], z=.03)
    grass(cam[:2], aim=PI / 2 + .35, angle=30, holes=((-1.75, 2.2, -.25, 2.4),), flowers=26, far=30, clear=((.62, -3.05, .50),)); camera(cam, aim, 50); glow((.9, -2.6, 2.1), (0, 0, 1.6), 30, .9)
    foot = V(CASTLE["x"][0], .30, .34); hitp = V(-.90, -.17, 1.02); r = np.random.RandomState(9)
    dust = Dust([(TAP, hitp + [0, -.05, 0], (.05, .04, .06), (.5, -1.1, .5), (.5, .3, .5), 12, .13), (TIP - .02, foot + [-.10, -.42, .02], (.34, .06, .05), (-.9, -.8, .5), (.6, .3, .4), 30, .27), (TIP + .02, foot + [.45, -.15, 0], (.06, .14, .05), (.25, -.35, .7), (.2, .2, .3), 10, .19), (TIP + .22, foot + [-.65, -.10, 0], (.30, .20, .12), (-.9, -.4, .6), (.5, .3, .3), 26, .34), (DOWN - .06, foot + [-.95, -.10, -.1], (.50, .25, .15), (.6, -.4, 1.9), (1.0, .3, .8), 60, .56)], life=1.6, thick=3.0)
    def bits(n, at, t0, v, vs, size, sp=.05): return [(stone_piece((k * 1.5, k, k * .9), (0, 0, -9), e=(0, 0, 0), c=STONE[i % 6], bev=k * .15), t0, V(at) + r.normal(size=3) * sp, V(v) + r.normal(size=3) * V(vs), r.uniform(-14, 14, 3), k) for i, k in enumerate(r.uniform(*size, n).tolist())]
    chips = bits(16, hitp + [0, -.06, 0], TAP, (.7, -1.9, 1.5), (1.0, .6, .9), (.030, .085)) + bits(22, foot + [-.1, -.45, .05], TIP, (-.6, -1.3, 1.3), (1.1, .5, .7), (.05, .13), .16) + bits(12, foot + [-1.0, -.2, .1], DOWN - .05, (.3, -1.2, 2.4), (1.0, .5, .8), (.05, .12), .2)

    def frame(t):
        wind = ease(t, 28.30, LIFT + .22); x = max(0, t - TAP); d = 86 * ease(t, TIP, DOWN, "lin") ** 1.7; knock = math.exp(-x * 9) * math.sin(x * 62) * (t >= TAP); fell(top, d + 1.5 * knock + 1.2 * ease(t, TAP, TAP + .04)); dust.set(t); after = ease(t, TAP + .02, TAP + .22)
        for o, t0, p0, v, spin, k in chips: q = t - t0; o.hide_render = q <= 0; q = max(q, 0); z = p0[2] + v[2] * q - 4.9 * q * q; land = (v[2] + math.sqrt(v[2] ** 2 + 19.6 * max(.01, p0[2] - k * .5))) / 9.8; u = min(q, land); o.location = (p0[0] + v[0] * u, p0[1] + v[1] * u, max(k * .5 + .01, z) if q < land else k * .5 + .01); o.rotation_euler = tuple(spin * u)
        # the swing: phi = where the handle points from his hands to the head, seen from above (0 = right, -90 = towards us, -186 = the tower); it winds up behind his left shoulder and comes round in front of him
        phi = math.radians(keys(t, (27.93, -168), (28.28, -168), (LIFT + .22, 22, "io"), (28.98, 30, "out"), (TAP, -186, "in"), (TAP + .16, -176, "out"), (29.6, -172))); el = math.radians(keys(t, (27.93, -38), (28.28, -38), (LIFT + .16, 40, "io"), (28.98, 44), (TAP, 0, "in"), (TAP + .16, 3, "out"), (29.6, -16)))
        sw = (math.degrees(phi) - 30) / -216; H_ = V(keys(sw, (0, (.27, -.24, 1.20)), (.45, (.10, -.46, 1.08), "lin"), (1, (-.13, -.43, 1.02), "lin"))) - [0, 0, .10 * ease(t, TAP + .2, 29.6)] - [0, 0, .12 * (1 - ease(t, 28.28, LIFT))]
        u = V(math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el)); tan = V(math.sin(phi), -math.cos(phi), 0); head = H_ + u * .76; place(m, np.stack([tan, u, np.cross(tan, u)], 1) * 1.12, head)
        turn_ = keys(sw, (0, 34), (.45, 0, "lin"), (1, -36, "lin")); shut = ease(t, TAP - .04, TAP + .03); br = 1 - ease(t, 27.93, 28.30); f.pose(at=(.02, .02), yaw=turn_, lean=keys(sw, (0, -7), (1, 9)) + 3 * after, side=keys(sw, (0, 5), (1, -5)), low=.05 + .05 * keys(sw, (0, .3), (1, 1)) + .02 * math.sin(t * 9) * br, head=(keys(sw, (0, -52), (.5, -34), (1, -4)) + 14 * after, 4 + 8 * shut + 6 * br, 6 * after), foot_l=(.30, .02, 20, 0, 0), foot_r=(-.24, -.06, -34, 0, 0))
        hands = {}
        for q, g in (("r", .60), ("l", .86)):
            at = head - u * g; sh = V(f.torso.matrix_world @ Vector(((.225 if q == "l" else -.225), 0, .985))); fd = at - sh; fd = unit(fd - u * (fd @ u)); pd = np.cross(u, fd); pd = pd if pd[2] < 0 else -pd; hands[q] = (tuple(at - pd * .026), tuple(pd), tuple(fd))
        f.pose(hand_l=hands["l"], hand_r=hands["r"], elbow_l=(.8, .2, -.7), elbow_r=(-.8, .2, -.7)); f.face(look=(-.55, .1), wide=.92, pupil=.8, lid=lerp(.42 - .15 * wind, 1.0, shut), low=.45 * shut, brow=blend(blend((.0, .5), (-.5, -.3), wind), (-1.1, .2), shut), mouth="grimace" if t > 28.96 else "flat")
        print("19 reach", {q: round(reach(f, q), 2) for q in "lr"}, "tower", round(d, 1), "head", np.round(head, 2))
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
    r = np.random.RandomState(21); n = int(12500 * (x1 - x0) * (y1 - y0) * QUAL["grass"]); p = r.uniform((x0 - .03, y0 - .03), (x1 + .03, y1 + .03), (n, 2)); d = _floor(p[:, 0], p[:, 1] - dy) + .035 * np.sin(p[:, 0] * 9 + 1) * np.sin(p[:, 1] * 11) + r.normal(size=n) * .018; bald = d < 0; keep = ~bald | (r.rand(n) < .55); p, d, bald = p[keep], d[keep], bald[keep]; n = len(p)
    hump = .5 + .5 * K.wob(np.c_[p, np.zeros(n)], .11, 2); green = pal(GRASS)[r.choice(6, n, p=[.24, .26, .2, .16, .09, .05])] * (r.uniform(.72, 1.2, n) * (.86 + .22 * hump))[:, None]; pale = pal(["#d9cf93", "#c9c07a", "#e6dcab", "#b9b96c", "#cdb983"])[r.randint(0, 5, n)] * r.uniform(.85, 1.15, (n, 1)); L = r.uniform(.045, .11, n) * (.72 + .55 * hump) * np.where(bald, .52, 1)
    blades(np.c_[p, ground_z(p[:, 0], p[:, 1]) - .004], r.uniform(0, 2 * PI, n) * .7 + .8 * hump, L, r.uniform(.0018, .0034, n), r.uniform(.05, .75, n) ** 1.3, np.where(bald[:, None], pale, green), leaf_mat(through=.38, vary=(.96, 1.04)), "lawn where it stood")
    X, Y_ = np.meshgrid(np.linspace(x0, x1, 200), np.linspace(y0, y1, 120), indexing="ij"); inside = _floor(X, Y_ - dy) < .01; k = (np.arange(199)[:, None] * 120 + np.arange(119)[None]); ok = inside[:-1, :-1] & inside[1:, :-1] & inside[1:, 1:] & inside[:-1, 1:]; k = k[ok]; N = Nodes("dry earth"); v = attr(N, "rest"); b = noise(N, v, 24, 5); m = N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, mix(N, noise(N, v, 3, 4), rgb("#c3b07c"), rgb("#a8935f")), b, .7, 1.3), "Roughness": .97, "Specular IOR Level": .1, "Normal": bump(N, b, .6, .02)}))
    mesh("dry earth", np.stack([X, Y_, ground_z(X, Y_) + .006], -1).reshape(-1, 3), np.stack([k, k + 120, k + 121, k + 1], 1).astype(np.int32), m); q = [(xl_, .30 + dy) for xl_ in CASTLE["x"]]
    for i, (x, y) in enumerate(q): ang = r.uniform(0, 6.28, 5); [stone_piece((g * 1.4, g, g * .8), (x + .5 * math.cos(b_), y + .5 * math.sin(b_), g * .25 + float(ground_z(x, y))), e=(0, 0, b_ * 3), c=STONE[(i + j) % 6], bev=g * .15) for j, (b_, g) in enumerate(zip(ang.tolist(), r.uniform(.05, .10, 5).tolist()))]   # a few stones he missed


def one_straw(l, r, seed, w=.0065):   # a single stalk that can be blown about: put(place, turn)
    q = np.random.RandomState(seed); o = strands(np.zeros((1, 3)), np.array([(1.0, .1, .05)]), np.array([(0, 0, 1.0)]), np.array([l]), np.array([w]), straw_colours(q, 1) * 1.1, straw_mat(), np.array([.03]), rings=8, name="one straw"); return o


def picture_20():
    """The very first view again: no haystack, no castle, no farmer. A pale patch, and three straws in the wind."""
    a = math.atan2(AIM1[1] - CAM1[1], AIM1[0] - CAM1[0]); field(CAM1, a, dy=-1.3); camera(CAM1, AIM1, LENS1); S = [(one_straw(l, None, i, w_), t0, y, v, h, sp) for i, (l, w_, t0, y, v, h, sp) in enumerate(((.38, .012, 31.16, -2.55, 2.5, .40, 9.0), (.30, .010, 31.42, -3.05, 2.1, .30, -8.0), (.42, .013, 30.98, -1.75, 2.5, .62, 7.0)))]

    def frame(t):
        for i, (o, t0, y, v, h, sp) in enumerate(S): u = t - t0; x = -1.35 + v * u + .10 * math.sin(u * 7 + i); hop = abs(math.sin(u * 4.6 + i * 1.3)); o.location = (x, y + .12 * math.sin(u * 3 + i), float(ground_z(x, y)) + .09 + h * hop); o.rotation_euler = (sp * u * .4, sp * u, .5 * math.sin(u * 5 + i))
    return frame


def picture_21():
    """In the middle of the pale patch he sits on one bale, grey, content. He turns his head to us, nods once, takes the bale beside him and throws it into the lens: straw from edge to edge, as picture 1 begins."""
    cam, aim = V(-.86, -4.28, 1.12), V(.02, -1.45, .955); a = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); field(cam, a, 34, dy=-1.3, near=.7, flowers=22); X, Y = 0.0, -1.45; yaw = -14; f = Q.grips(P.Farmer(hair=GREY_HAIR), l="hold", r="hold"); camera(cam, aim, 40, focus=(X, Y - .3, 1.3), fstop=4.0); gz = float(ground_z(X, Y))
    bale((X, Y + .06, gz + .205), (0, 0, math.radians(yaw)), 1, size=(.98, 1.0, .88), old=.25); b = bale((0, 0, 0), kind=2, size=(.62, .80, .80), fresh=.6); loose_straw([(0, -1.75, .7, .3, 260), (.6, -1.9, .3, .2, 120)], z=.03); glow(cam + [-.5, .5, .7], (X, Y, 1.35), 22, .8)
    FAIR, NOD, GRAB, SHOVE, END = 32.98, 33.55, 33.92, 34.40, 34.93; ex, fw = V(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0), V(math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0); C0 = V(X, Y, gz); L = lambda x, y, z: C0 + ex * x + fw * y + [0, 0, z]; to = unit(aim - cam)
    fall = Falling([(SHOVE + .02, tuple(L(0, .75, 1.0)), (.25, .10, .15), tuple(-to * 2.0 + [0, 0, .8]), (.9, .6, .7), 150)], seed=12, thick=1.6)

    def frame(t):
        br = .006 * math.sin((t - 32.4) * 5); g = ease(t, GRAB, GRAB + .16); lift = ease(t, GRAB + .16, SHOVE - .04); s = ease(t, SHOVE - .02, SHOVE + .12, "in"); fly = ease(t, SHOVE + .06, END - .10, "lin")
        f.pose(at=(X, Y + .02), yaw=yaw, sit=.42 + br * .3, lean=3 + br * 60 + 8 * s + 3 * g * (1 - lift), side=11 * g * (1 - lift))
        # the bale: beside him, up before his chest, a shove, and into the lens
        hold = L(.0, .50, .93); c = V(keys(lift, (0, tuple(L(.72, .10, .21))), (.50, tuple(L(.70, .46, .84)), "lin"), (1, tuple(hold), "lin"))) + fw * .20 * s; e = V(0, 0, math.radians(yaw) + .25 * (1 - lift))
        end = cam + to * .62 + [0, 0, -.02]; k = fly ** 1.25; c = c * (1 - k) + end * k + [0, 0, .22 * math.sin(PI * min(1, fly))]; b.location = tuple(c); b.rotation_euler = (e[0] - 1.45 * k, e[1] + 1.35 * k, e[2] * (1 - k) + (a - PI / 2) * k); bx = V(math.cos(e[2]), math.sin(e[2]), 0)
        turn_ = keys(t, (32.47, -30), (FAIR, -30), (33.28, 0, "io"), (GRAB, 0), (GRAB + .18, 48), (SHOVE - .08, 2)); nod = keys(t, (32.47, 4), (NOD, -3), (33.70, 17, "io"), (33.88, 0), (GRAB, 0), (GRAB + .18, 18), (SHOVE - .08, 2)); arms = ease(t, GRAB - .06, GRAB + .12) * (1 - ease(t, END - .35, END - .10))
        kz = float((f.torso.matrix_world @ Vector((.15, -.06, .70))).z) + .125; knee = lambda sg: (tuple(L(sg * .215, .47, 0) + [0, 0, kz - gz]), (0, 0, -1), tuple(fw * .9 + ex * -sg * .10 + V(0, 0, -.30))); hw = .27; grab = lambda sg: (tuple(c + bx * sg * hw - [0, 0, .02]), tuple(-bx * sg), tuple(fw * .8 + V(0, 0, .35)))
        reach_ = lambda sg: tuple(blend(tuple(p), tuple(q), ease(t, SHOVE + .06, SHOVE + .16)) for p, q in zip(grab(sg), (tuple(L(sg * .20, .74, 1.02)), (sg * -.2, *(fw * .9)[1:2], .2), tuple(fw * .3 + V(0, 0, 1))))); far = reach_ if t >= SHOVE + .06 else grab
        hl = blend(knee(1), far(1), arms); hl = (tuple(V(hl[0]) + ex * .16 * math.sin(PI * arms) * (t < SHOVE)), *hl[1:]); hr = blend(knee(-1), far(-1), ease(t, GRAB + .28, SHOVE - .06) * (1 - ease(t, END - .35, END - .10)))   # the right hand waits on the knee until the bale is up in front of him
        f.pose(at=(X, Y + .02), yaw=yaw, sit=.42 + br * .3, lean=3 + br * 60 + 8 * s + 3 * g * (1 - lift), side=11 * g * (1 - lift), head=(turn_, nod, 0 if t > GRAB else 3 * ease(t, 33.9, 34)), hand_l=hl, hand_r=hr, elbow_l=(1, .2, -.5), elbow_r=(-1, .2, -.5))
        us = ease(t, FAIR, 33.18); shut = keys(t, (33.06, 0), (33.11, 1), (33.17, 0)); f.face(look=blend((-.35, .05), (-.05, .04), us), wide=.96, pupil=.80, lid=max(.30, shut), low=.30, brow=(.35, .05), mouth="smile"); f.brows[1].location.z += .030 * us; fall.set(t)
        if t < GRAB or t > GRAB + .3: print("21 reach", {q: round(reach(f, q), 2) for q in "lr"}, "bale", np.round(c, 2))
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
def nod_tok(): return _wood(420, .11, 55, 90)
from castle_film import SOUND as SOUND_   # stone_crack lives in castle_shots_open.py


SHORT = {"12b": picture_12b, "12c": picture_12c, "17": picture_17, "18": picture_18, "19": picture_19, "19b": picture_19b, "20": picture_20, "21": picture_21}
HOLD_SHORT = {"18": dict(push=0, boxes=((.05, .10, .95, .43),)), "20": dict(push=0)}
CUES_SHORT = {"3": [(2.89, "whoomp", .45)], "12b": [(15.96, "tape_rip", .42), (16.89, "tape_tear", .75)], "12c": [(17.72, "paper_slap", .85), (17.80, "palm_squeak", .22)],
              "17": [(25.38, "straw_rustle", .30), (25.62, "straw_rustle", .45), (25.90, "straw_rustle", .32), (26.19, "crow", .22)], "18": [(27.42, "blink_tik", .22)],
              "19": [(28.55, "wood_grunt", .38), (28.99, "swing", .55), (29.15, "mallet_hit", 1.0), (29.38, "stone_crunch", .55), (29.86, "tower_boom", 1.0)], "19b": [(30.14, "wind", .28), (30.86, "lens_squeak", .16)],
              "20": [(31.39, "wind", .30), (31.95, "bird", .22)], "21": [(32.98, "pluck", .45), (33.70, "nod_tok", .40), (34.06, "straw_rustle", .35), (34.44, "straw_push", .75)]}
PICS = {"12b": (picture_12b, 16.95, 15.94, 17.19), "12c": (picture_12c, 18.30, 17.19, 18.78), "17": (picture_17, 25.9, 25.35, 26.67), "18": (picture_18, 27.0, 26.67, 27.93), "19": (picture_19, 29.50, 27.93, 30.13), "19b": (picture_19b, 31.25, 30.13, 31.39), "20": (picture_20, 31.8, 31.39, 32.47), "21": (picture_21, 33.4, 32.47, 35.04)}
if __name__ == "__main__": short_main(PICS, __doc__)
