"""Castle, short version: 12b, 12c, 19 and 19b (docs/castle-short.md). Rough stills at the moment that tells each picture:
    python3 src/castle_short_end.py --pic 12b --out DIR [--at 16.4,16.95] [--scale .5625] [--samples 10]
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


# ================================================================ 12b
def picture_12b():
    """Two faces, close, seen from the right so that the tower slides out of the picture. She tears a long white label off a fat roll, right through under his nose; the smile goes."""
    c, a = V(-.02, -2.62, 0), math.radians(ANGLE); r, away = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0); W = lambda x, y, z=0.0: c + r * x + away * y + [0, 0, z]; D = lambda x, y, z=0.0: tuple(r * x + away * y + [0, 0, z])
    yard("open"); cam, aim = tuple(W(-.02, -3.5, 1.62)), tuple(W(-.02, 0, 1.30)); grass(cam[:2], aim=PI / 2 + a, angle=24, holes=((-6, 6, -.6, 4),), flowers=20)
    tw = Q.YearTower((.10, -1.95), short=True); tw.set(4, 4, 0, 1)
    w = P.Council(front=True); f = Q.grips(Farmer(), l="hang", r="hang"); roll = Q.LabelRoll(); lab = Q.Label(torn=True); PULL, TEAR = 16.60, 16.89
    camera(cam, aim, 50, focus=tuple(W(0, -.25, 1.7)), fstop=1.4)

    def frame(t):
        k = keys(t, (15.94, .12), (PULL, .92, "io"), (TEAR - .05, .92), (TEAR, 1.0, "out")); torn = t >= TEAR; swing = math.exp(-max(0, t - TEAR) * 5) * math.sin(max(0, t - TEAR) * 16)
        tip = W(-.12 + .24 * k, -.44, 1.27 + .05 * k); at = W(-.50, -.03)
        w.pose(at=tuple(at[:2]), yaw=ANGLE + 12, lean=3, head=(18, 6, 3), hand_l=(tuple(tip), D(-.40, .12, -.92), D(.92, -.05, -.40)), grip_l="pinch", elbow_l=D(.1, -.2, -1), hand_r=(tuple(W(-.405, -.36, .945)), D(.80, -.1, .45), D(.35, -.9, .15)), grip_r="hold", elbow_r=D(-1, .1, -.1))
        roll.root.location = tuple(W(-.285, -.42, .985)); roll.root.rotation_euler = (.06, .16, a + 1.05); bpy.context.view_layer.update(); e = w.tip("l")
        if not torn: roll.pull(e, .015); lab.show(False)
        else: roll.pull(None); lab.show(True); q = lambda x, y, z: e + D(x, y, z); lab.along([q(.030, -.03, -.095), q(-.08, -.045, -.115), q(-.24 - .03 * swing, -.05, -.165 - .02 * swing), q(-.36, .0, -.27 + .05 * swing), q(-.40, .06, -.36)], (0, 0, 1))
        g = ease(t, TEAR - .02, TEAR + .06, "out"); w.face(look=(.75, .05), lid=.34, low=.15, brow=(-.1, -.1), mouth="flat"); one_brow(w, 0, .026 * ease(t, TEAR, TEAR + .1) + .010)
        f.pose(at=tuple(W(.36, .10)[:2]), yaw=ANGLE - 12, lean=1 + 2 * g, head=(-14 + 4 * g, 4 + 4 * g, -4 * g)); f.face(look=blend((-.35, -.25), (-.55, -.75), g), wide=.92 + .14 * g, pupil=.78 - .12 * g, lid=.38 * (1 - g), brow=blend((.5, -.35), (1.5, .55), g), mouth="oh" if t >= TEAR + .02 else "smirk")
        print("12b reach", {q: round(reach(w, q), 2) for q in "lr"}, "label end", np.round(e, 2))
    return frame


# ================================================================ 12c
def picture_12c():
    """Only the foot of the tower: START, the round lamp, and her hand that slaps the label under START."""
    X, Y = .10, -1.95; yard("open"); cam, aim = (X + .025, Y - 1.65, .60), (X + .025, Y, .395); grass(cam[:2], aim=PI / 2, angle=34, near=.45, holes=((-6, 6, -.6, 4),), flowers=16, clear=((X, Y - .15, .42),))
    tw = Q.YearTower((X, Y), short=True); tw.set(4, 4, 0, 1, label=True); arm = Arm(); lab = tw.label; SLAP, SMOOTH = 17.72, 17.95; camera(cam, aim, 25.5)

    def frame(t):
        on = t >= SLAP; a = ease(t, 17.45, SLAP, "in"); s = ease(t, SLAP + .04, SMOOTH)
        lab.show(t > 17.45)
        if on: lab.flat((.215, -.0415, .285), 1.6)
        else: q = V(.34, -.32, .06) * (1 - a); lab.along([V(-.065, -.0415, .277) + q, V(.215, -.06, .285) + q, V(.495, -.0415, .293) + q])
        # she stands on the right, out of the picture, and bends down: one finger presses the paper on, runs along its upper edge and stays on the corner
        tip = V(X + .24 + .243 * s, Y - .058, .398 + .008 * s) + (0 if on else V(.34, -.32, .06) * (1 - a)); pd, fd = unit(V(-.10, 1, -.30)), unit(V(-.20 - .25 * (1 - s), .22, -1)); k = arm.J["hand"]; R = frame_(palm=pd, finger=fd)
        arm.pose(shoulder=(X + .79, Y - .42, 1.02), hand=(tuple(tip - R @ (V(-.054, .2405, .003) - V(0, .088, -.038)) * k), tuple(pd), tuple(fd)), grip="poke", elbow=(.8, -.5, .1)); print("12c reach", round(arm.reach, 2))
    return frame


# ================================================================ 19
def picture_19():
    """Years later: only the left tower still stands. One tap with the big mallet, eyes shut, and it tips over to the left."""
    cam, aim = (1.9, -7.4, .7), (-.30, -.2, 1.62); sky(**SUN); ground(); countryside(); countryside(((-17, 11), (-9, 7.5), (-1, 6.8)), 1.25, ((-8.2, 14, 5.5, 5.0), (-13, 21, 6.5, 6.0), (-4.4, 27, 5.5, 5.5)), 8)
    root, top = castle_down(); f = Q.grips(P.Farmer(hair=GREY_HAIR), l="grip", r="grip"); Q.helmet((0, .01, .565), (-.05, 0, 0), f.head, .98); m = Q.mallet(); LIFT, TAP, TIP = 28.68, 29.15, 29.38
    s, lamp = O.no_sign(); s.scale = (.50,) * 3; s.location = (.78, -1.50, .56); s.rotation_euler = (.03, .10, .30); lamp.set(.25)
    rubble_heap((1.55, -5.15), (.52, .34, .20), 90, 12, .15, .05, (.10, .20), beams=0, loose=26); loose_straw([(-.6, -1.6, 1.2, .5, 120)], z=.03)
    grass(cam[:2], aim=PI / 2 + .30, angle=30, holes=((-1.75, 2.2, -.25, 2.4),), flowers=40, far=30, clear=((1.55, -5.15, .50),)); camera(cam, aim, 42)
    foot = V(CASTLE["x"][0], .30, .34); dust = Dust([(TIP - .03, foot + [.10, -.55, .02], (.40, .08, .06), (.5, -1.2, .5), (1.1, .4, .5), 16, .24), (TIP - .03, foot + [.55, -.1, .02], (.08, .2, .06), (1.6, -.6, .5), (.5, .4, .4), 8, .22), (TIP + .18, foot + [-.55, -.25, 0], (.25, .25, .12), (-.5, -.5, .4), (.5, .3, .3), 9, .24), (29.83, foot + [-1.7, -.2, -.2], (.8, .3, .15), (-.4, -1.0, 1.0), (1.0, .5, .5), 22, .38)], life=1.3, thick=1.6)

    def frame(t):
        up = keys(t, (28.40, 0), (LIFT + .22, 1, "io"), (TAP, 0, "in")); d = 84 * ease(t, TIP, 29.95, "lin") ** 1.35; knock = math.exp(-max(0, t - TAP) * 14) * math.sin(max(0, t - TAP) * 60) * (t >= TAP); fell(top, d + .5 * knock); dust.set(t); after = ease(t, TAP, TAP + .10)
        # the mallet lies across his belly, its head knocks against the front of the tower
        head = V(-.86, -.40, 1.16) + V(.36, -.28, .26) * up + V(.02, -.05, 0) * after; mid = V(-.12, -.42, 1.00) + V(.03, -.02, .20) * up; dr = unit(mid - head); n = V(-.25, .97, 0); n = unit(n - dr * (n @ dr)); place(m, np.stack([n, -dr, np.cross(n, -dr)], 1), head)
        hr, hl = head + dr * .47, head + dr * .80; on = lambda q: tuple(unit(V(q) - dr * (V(q) @ dr)))
        f.pose(at=(-.06, .02), yaw=-10, lean=5 - 6 * up + 3 * after, head=(20 - 34 * up * (1 - after) + 14 * after, 2 + 8 * after, 9 * after), hand_r=(tuple(hr + [0, -.03, .02]), on((.0, .75, -.65)), on((0, -.65, -.75))), hand_l=(tuple(hl + [0, -.03, .02]), on((.0, .75, -.65)), on((0, -.65, -.75))), elbow_r=(-1, .3, -.5), elbow_l=(1, .3, -.6))
        shut = ease(t, TAP - .03, TAP + .04); f.face(look=(-.4, .1), wide=.92, pupil=.8, lid=lerp(.42, 1.0, shut), low=.45 * shut, brow=blend((.0, .5), (-1.1, .2), shut), mouth="grimace" if shut > .5 else "flat")
        print("19 reach", {q: round(reach(f, q), 2) for q in "lr"}, "tower", round(d, 1))
    return frame


# ================================================================ 19b
def picture_19b():
    """She looks for the castle with big binoculars. Lawn, hedge, sky. She lowers them and looks at us."""
    a = math.radians(25); at = V(0, 0, 0); cam, aim = (2.45 * math.sin(a), -2.45 * math.cos(a), 1.22), (.0, -.05, 1.425); sky(**SUN); ground(); countryside(); countryside(((-17, 11), (-9, 7.5), (-1, 6.8)), 1.25, ((-8.2, 14, 5.5, 5.0), (-13, 21, 6.5, 6.0), (-4.4, 27, 5.5, 5.5)), 8); grass(cam[:2], aim=PI / 2 + a, angle=26, flowers=26, far=30)
    w = P.Council(front=True); b = Q.binoculars(size=1.25, strap=False); camera(cam, aim, 46); GO, STOP, DOWN = 30.34, 31.00, 31.21

    def frame(t):
        sw = keys(t, (GO, -30), (STOP, 34, "io"), (31.08, 34), (DOWN, 22)); k = ease(t, 31.06, DOWN); w.pose(at=(0, 0), yaw=6 + sw * .35, lean=2 - 2 * k, head=(sw * .65 + 2, 2 - 4 * k, 5 * k)); H = w.head.matrix_world; R = np.array(H.to_3x3()); R /= np.linalg.norm(R[:, 0]); eye = V(H @ Vector((0, -.262, .305))); low = V(w.torso.matrix_world @ Vector((.0, -.250, 1.350)))
        Rb = turn(*(np.array([lerp(p, q, k) for p, q in ((w.p["yaw"] + w.p["head"][0], w.p["yaw"] + 8), (13, 20))]))); p = eye + (low - eye) * k; b.matrix_world = Matrix.Translation(Vector(tuple(p))) @ Matrix(Rb.tolist()).to_4x4() @ Matrix.Scale(1.25, 4)
        side = lambda q: (tuple(p + Rb @ (V(q * .118, -.095, -.030) * 1.25)), tuple(Rb @ V(-q, .0, .42)), tuple(Rb @ V(-q * .18, -.80, .55))); w.pose(hand_l=side(1), hand_r=side(-1), grip_l="hold", grip_r="hold", elbow_l=(.7, .1, -1), elbow_r=(-.7, .1, -1))
        w.face(look=(.35 * k, .05), lid=.10 + .16 * k, wide=1.0 + .08 * k, brow=blend((.5, .15), (-.75, -.25), k), mouth="oh" if t < DOWN + .02 else "flat"); one_brow(w, 1, .044 * ease(t, DOWN - .03, DOWN + .04)); print("19b reach", {q: round(reach(w, q), 2) for q in "lr"})
    return frame


@sound
def whoomp(): t = _t(.42); f = 70 + 90 * np.exp(-t * 9); return (np.sin(2 * PI * np.cumsum(f) / SR) + .5 * _band(np.random.default_rng(71).normal(size=len(t)), 120, 900)) * np.sin(PI * np.clip(t / .42, 0, 1)) ** 1.4   # a soft cloud opens


SHORT = {"12b": picture_12b, "12c": picture_12c, "19": picture_19, "19b": picture_19b}
CUES_SHORT = {"3": [(2.89, "whoomp", .45)]}
PICS = {"12b": (picture_12b, 16.95, 15.94, 17.19), "12c": (picture_12c, 18.30, 17.19, 18.78), "19": (picture_19, 29.50, 27.93, 30.13), "19b": (picture_19b, 31.25, 30.13, 31.39)}
if __name__ == "__main__": short_main(PICS, __doc__)
