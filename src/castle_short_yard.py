"""Castle, short version: pictures 5 to 12 (docs/castle-short.md): the rule, the empty letter box, four years, down with the straw, too late.
    python3 src/castle_short_yard.py --pic 7 --out DIR [--at 8.5,9.4] [--scale .5625] [--samples 10]
picture_5() builds its picture once and returns frame(t); t = seconds in the whole short film. SHORT = all of them for the film program,
CUES_SHORT = their sounds: (second, name, loudness 0 to 1, 1 = as loud as the voice).
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_base import *
from castle_film import ROOT, SR, sound, _t, _band, _grains
import castle_people as P
import castle_props as Q
BURIED = ((-2.1, 2.1, -.6, 2.4),); OPEN = ((-6, 6, -.6, 4),); SHORT, CUES_SHORT, CUBE = {}, {}, 1.32   # CUBE: size of the farmer's hands


def view(cam, aim, lens, angle=32, holes=BURIED, focus=None, fstop=None, **kw):   # camera and the lawn it sees
    a = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); grass(tuple(cam)[:2], aim=a, angle=angle, holes=holes, **{"flowers": 26, "far": 24, **kw}); return camera(tuple(cam), tuple(aim), lens, focus=focus, fstop=fstop)


def grip(f, **q):   # grip(f, l="fold", r="hang"): another shape for the farmer's hands, may change from frame to frame; call it before pose()
    g = f.__dict__.setdefault("_grip", {("l", "open"): f.hands["l"], ("r", "open"): f.hands["r"]})
    for k, kind in q.items():
        if (k, kind) not in g: g[k, kind] = hand(1 if k == "l" else -1, kind, SKIN, f.skin, .0044)
        for (a, b), o in g.items():
            if a == k: o.hide_render = o.hide_viewport = b != kind
        f.hands[k] = g[k, kind]
    return f


def poke(q, tip, palm, finger):   # -> hand_l / hand_r of the farmer so that the end of his straight finger (grip "poke") is at the point tip
    sg = 1 if q == "l" else -1; return tuple(V(tip) - frame_(palm=V(palm), finger=V(finger)) @ (V(sg * .054, .2405, .003) - V(0, .088, -.038)) * CUBE), tuple(palm), tuple(finger)


def eyes_to(f, p, much=1.25):   # both pupils really look at the point p, each eye on its own; call it after face()
    for i in range(2):
        d = V(f.eyes[i].matrix_world.inverted() @ Vector(tuple(float(k) for k in p))); lx, lz = np.clip(d[0] / -min(d[1], -1e-3) * much, -1, 1), np.clip(d[2] / -min(d[1], -1e-3) * much, -1, 1)
        x, z = lx * .040, lz * .048; y = -.046 * math.sqrt(max(0, 1 - (x / .083) ** 2 - (z / .098) ** 2)); n = unit(V(x / .083 ** 2, y / .046 ** 2, z / .098 ** 2)); f.pupils[i].location = (x, y + .004, z); f.pupils[i].rotation_euler = (math.asin(np.clip(-n[2], -1, 1)) * -1, 0, math.atan2(n[0], -n[1])); f.glints[i].location = (x + .012, y - .009, z + .015)


def one_brow(f, i, up): f.brows[i].location.z += up; f.brows[i].rotation_euler.y += (1 if i else -1) * -.10   # lifts one brow alone; i: 0 = the left one in the picture


def reach(n, who):   # shoulder to wrist in metres, printed once per picture and frame: at most 0.60
    J = getattr(who, "J", None); r = {}
    for q, sg in (("l", 1), ("r", -1)): a = V(who.torso.matrix_world @ Vector(tuple(V(J["shoulder"]) * [sg, 1, 1]) if J else (sg * .225, 0, .985))); r[q] = round(float(np.linalg.norm(V(who.hands[q].matrix_world.translation) - a)), 2)
    print(f"  {n} reach {type(who).__name__} {r}" + ("   TOO LONG" if max(r.values()) > .605 else ""), flush=True)


# ================================================================ 5
def picture_5():
    """He hugs a huge law book, over his head the cloud with the end of picture 4. A look at the book, and he swats the cloud to wisps with it. PLANNING LAW ends beside a sly face."""
    X, Y = -.42, -2.20; cam, aim = (1.05, -5.95, 1.25), (.10, -2.1, 1.93); yard("buried"); cam1, aim1 = V(.58, -5.12, 1.42), V(-.10, -2.2, 1.70); view(cam, aim, 35, focus=(X, Y - .4, 1.7), fstop=5.6, clear=((X, Y, .4),)); eye = bpy.context.scene.camera; loose_straw([(-.3, -1.5, 1.2, .25, 420), (.4, -2.6, .9, .5, 220)], z=.03)
    f = Farmer(); book = Q.law_book(); C0 = V(.36, -2.30, 2.86); cloud = Q.ThoughtCloud(C0, sorted((ROOT / "assets/castle/cloud").glob("*.jpg")), yaw=.12); HIT, POP = 6.565, 6.625; GX = -.10
    puff = Dust([(POP, C0 + [.1, -.1, -.1], (.45, .10, .32), (1.6, -.4, .5), (1.1, .5, .8), 44, .30)], life=.36, c="#ffffff", thick=1.5, glow=1.1)

    def frame(t):
        wave_flags(t); hop = keys(t, (6.49, 0), (6.60, .13, "out"), (6.72, 0, "in")); squat = keys(t, (6.30, 0), (6.47, .11), (6.56, 0), (6.70, 0), (6.75, .07, "out"), (6.92, 0)); shiver = .007 * math.sin(t * 62) * (1 - ease(t, 6.08, 6.22)); thump = keys(t, (6.74, 0), (6.78, 1, "out"), (6.96, 0))
        go = ease(t, 6.60, 6.96); eye.location = tuple(blend(cam, tuple(cam1), go)); look(eye, blend(aim, tuple(aim1), go))   # with the swing the camera comes closer: his face and the book are what counts now
        # the book: where the palm lies under its lower edge, how far it leans to the side (roll), turns (yaw) and tips (nod)
        G = V(keys(t, (5.91, (X - .02, Y - .47, .86)), (6.22, (X + .01, Y - .48, .80)), (6.47, (X - .12, Y - .46, .97)), (6.535, (X + .02, Y - .52, 1.33), "in"), (6.60, (X + .34, Y - .40, 1.56), "lin"), (6.68, (X + .52, Y - .34, 1.52), "out"), (6.77, (X + .52, Y - .30, 1.36), "io"), (6.98, (X + .51, Y - .30, 1.40)))) + [shiver, 0, hop - .5 * squat]
        roll = keys(t, (5.91, -.04), (6.22, -.06), (6.47, -.85), (6.535, -.65, "in"), (6.60, .05, "lin"), (6.68, .62, "out"), (6.78, .02), (6.98, .09)); yaw = keys(t, (5.91, .20), (6.25, .20), (6.50, -.30), (6.60, -.45), (6.70, .10), (6.80, .28)); nod = keys(t, (5.91, -.10), (6.47, .0), (6.60, .25), (6.72, .10), (6.80, -.05))
        R = np.array((Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(roll, 3, "Y") @ Matrix.Rotation(nod, 3, "X"))); book.matrix_world = Matrix.Translation(Vector(tuple(G + R @ V(-GX, 0, .345)))) @ Matrix(R.tolist()).to_4x4(); on = lambda x, y, z: G + R @ V(x - GX, y, z + .345)
        cloud_burst = None if t < POP else t - POP; hitting = ease(t, HIT, POP, "lin"); cp = C0 + [.16 * hitting, 0, .03 * hitting]
        c0 = V(X + .25, Y - .06, 2.26); cloud.set(film=(t - 5.91) / (POP - 5.91), push=(.16 * hitting, .03 * hitting), burst=cloud_burst, t=t, white=.75 * hitting, puffs=(c0 + (C0 - c0) * .26 + [.10, 0, .02], c0 + [0, 0, .01])); puff.set(t)
        side = lambda sg, h=0: (X + sg * .19, Y - .03 * sg, 16 * sg + 4, hop * (1.25 if sg > 0 else .9), 18 * hop / .13 if hop > 0 else 0)
        free_ = ease(t, 6.28, 6.46); hipT = (X - .35, Y - .24, .87); hug = (tuple(on(-w2 - .012, .035, .10)), tuple(R @ V(1, 0, 0)), tuple(R @ V(0, -1, 0)))
        swing = (X - .60, Y - .10, 1.02); hr = blend(hug, (swing, (.8, -.2, -.5), (-.2, -.8, -.4)), free_) if t < 6.62 else blend((swing, (.8, -.2, -.5), (-.2, -.8, -.4)), (hipT, (.9, .45, .1), (.25, -.45, -.85)), ease(t, 6.66, 6.90))
        grip(f, l="fold", r="fold" if t < 6.30 else "hang" if t < 6.70 else "flat")
        f.pose(at=(X + shiver, Y), z=hop, low=.02 + squat + .02 * (1 - free_), yaw=keys(t, (5.91, 4), (6.22, 4), (6.47, -30), (6.60, 14, "in"), (6.72, 24, "out"), (6.96, 8)), lean=keys(t, (5.91, -5), (6.22, 2), (6.47, 10), (6.60, -7), (6.78, 1), (6.98, -3)), side=keys(t, (6.22, 0), (6.47, -5), (6.60, 6), (6.80, 0)),
               head=keys(t, (5.91, (14, -24, -5)), (6.14, (14, -24, -5)), (6.27, (4, 7, 2)), (6.38, (4, 7, 2)), (6.48, (40, -20, -4)), (6.60, (4, -24, -6)), (6.70, (-8, -16, 0)), (6.84, (6, 2, -7))), hand_l=(tuple(on(GX, .035, -.345)), tuple(R @ V(0, 0, 1)), tuple(R @ V(0, -1, 0))), hand_r=hr, elbow_l=(.7, .2, -1), elbow_r=(-1, .3, -.4), foot_l=side(1), foot_r=side(-1))
        a, b, c = ease(t, 6.12, 6.24), ease(t, 6.40, 6.50), ease(t, 6.72, 6.86); f.face(look=keys(t, (6.14, (.55, .90)), (6.24, (.10, -.85)), (6.38, (.10, -.85)), (6.47, (.55, .8)), (6.66, (.4, .8)), (6.80, (0, 0))), wide=lerp(1.10, .92, max(a, 0)), pupil=lerp(.52, .80, a), lid=keys(t, (6.14, 0), (6.26, .30), (6.44, .30), (6.52, .12), (6.60, .75), (6.70, .55), (6.84, .33)), low=keys(t, (6.14, 0), (6.26, .22), (6.56, .30), (6.60, .5), (6.86, .20)), brow=blend(blend((1.5, 1.2), (.7, .1), a), blend((-.9, -.7), (.15, -.45), c), b), mouth="wobble" if t < 6.17 else "smirk" if t < 6.50 else "clench" if t < 6.72 else "smirk", drops=2 if t < 6.60 else 0, slide=ease(t, 5.91, 6.6, "lin"))
        if c > 0: eyes_to(f, V(cam) + [0, 0, .1]); one_brow(f, 1, .040 * c)
        reach(5, f)
    w2 = .28; return frame


# ================================================================ 6
def picture_6():
    """The tower from below to above: his finger runs from the red cross at START past 1, 2, 3 and 4 YEARS and just reaches STAYS on tiptoe."""
    X, Y = -.52, -2.13; TX, TY = .45, -2.0; cam, aim = (-1.50, -5.75, .66), (.09, -1.95, .90); yard("buried"); view(cam, aim, 35, focus=(-.1, -2.1, 1.5), fstop=5.6, clear=((X, Y, .4), (TX, TY - .1, .5), (-1.08, -4.12, .5))); loose_straw([(-.4, -1.5, 1.1, .25, 420), (.3, -2.7, .9, .5, 200)], z=.03); Q.near_things(("bale", -1.08, -4.12, .35, .60)); loose_straw([(-.75, -4.25, .45, .22, 160)], z=.05); tw = Q.YearTower((TX, TY), short=True); f = grip(Farmer(), r="hang")

    def frame(t):
        wave_flags(t); tw.set(0, 0, cross=1); up = ease(t, 7.62, 8.00); br = .10 * (t - 7.18); tick = keys(t, (7.99, 0), (8.02, 1, "out"), (8.11, 0)); tr = .004 * math.sin(t * 40) * ease(t, 7.98, 8.05)
        tip = V(keys(t, (7.18, (-.05, .50)), (7.30, (.03, .60), "in"), (7.43, (.200, .84), "lin"), (7.53, (.215, 1.17), "lin"), (7.63, (.215, 1.53), "lin"), (7.76, (.215, 1.90), "out"), (7.84, (.215, 1.92)), (8.00, (.100, 2.068), "in"))); tip = V(tip[0] + tr, TY - .062 - .02 * (tip[0] < .1), tip[1] + .010 * tick)
        toe = .178 * up; fd = unit(blend((.55, .10, -1), (.42, .42, 1), ease(t, 7.24, 7.55)) if t < 7.60 else blend((.42, .42, 1), (.16, .55, 1), up)); feet = [(X + sg * .16 - .04, Y - .02 * sg, sg * 14 - 6, toe * .35, 34 * up) for sg in (1, -1)]
        grip(f, l="poke"); f.pose(at=(X, Y), z=toe, yaw=keys(t, (7.18, 14), (7.55, 8), (8.0, 14)), lean=keys(t, (7.18, 13), (7.5, 4), (8.0, 1)), side=keys(t, (7.18, 11), (7.45, 6), (7.75, -3), (8.0, -11)), low=keys(t, (7.18, .10), (7.55, .0)), head=keys(t, (7.18, (-24, 0, 7)), (7.45, (-20, -4, 4)), (7.66, (10, -16, 0)), (7.98, (4, -24, 6)), (8.09, (-26, -4, 8))),
               hand_l=poke("l", tip, unit(V(.05, 1, -.3)), fd), elbow_l=(.0, -1, -.5), hand_r=(tuple(V(X - .40, Y - .16, .88) + [-.10 * up, 0, .12 * up]), (.8, .3, -.4), (-.3, -.5, -.8)), elbow_r=(-1, .3, -.2), foot_l=feet[0], foot_r=feet[1])
        done = ease(t, 8.00, 8.09); f.face(look=(0, 0), wide=1.0, pupil=.76, lid=.10 + .14 * done, low=.30 * done, brow=blend((1.0, .1), (.7, -.35), done), mouth="oh" if t < 7.98 else "smirk"); eyes_to(f, tip * (1 - done) + V(cam) * done if t > 7.60 else blend(tuple(V(cam)), tuple(tip), ease(t, 7.28, 7.42)))
        reach(6, f)
    return frame


# ================================================================ 7
def picture_7():
    """From above into a red letter box, OBJECTIONS on its front: empty to its bare bottom, but for one moth. He looks in, worried, then delighted."""
    cam, aim = (-1.62, -4.22, 3.72), (-.27, -2.12, 1.17); a = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); yard("buried"); grass(cam[:2], aim=a, angle=44, holes=BURIED, flowers=30, near=.8); loose_straw([(-.4, -1.5, 1.0, .25, 420), (.3, -2.6, .9, .5, 260)], z=.03)
    Q.YearTower((.36, -2.0), short=True).set(0, 0, cross=1); box_ = Q.LetterBox((-1.02, -2.30, 0), -36, words="OBJECTIONS", inside=True); f = grip(Farmer(), r="hold", l="hang"); moth = P.Moth(3.0, c=("#f4ead2", "#fffaf0", "#8a6a44")); camera(cam, aim, 34, focus=(-.95, -2.3, 1.5), fstop=5.6); Q.near_things(("fork", -.72, -3.36, 2.72)); B0 = V(-1.02, -2.30, 0); R = turn(-36); W = lambda x, y, z: B0 + R @ V(x, y, z)

    def frame(t):
        wave_flags(t); k = keys(t, (8.38, 0), (8.59, 1, "over")); joy = ease(t, 9.24, 9.40); inn = keys(t, (8.38, .5), (8.66, 1, "out"), (9.12, 1), (9.36, .30)); box_.lid(1.04 * k)
        hr = W(.30, -.03, 1.505) + R @ V(-.02, .02, .10) * math.sin(PI * ease(t, 8.38, 8.60, "lin")) * .32
        f.pose(at=tuple(W(.735, .35, 0)[:2]), yaw=-33, lean=5 + 5 * inn, side=-6 - 9 * inn, head=(lerp(-30 * inn, 6, joy), lerp(-6 + 2 * inn, -22, joy), lerp(-12, 7, joy)), hand_r=(tuple(hr), (0, 0, -1), tuple(R @ V(-1, .15, 0))), elbow_r=tuple(R @ V(.1, -.7, -1)))
        m = keys(t, (8.69, 0), (9.21, 1, "out")); u = m + .10 * max(0, t - 9.21); p = W(.02, .0, 1.27) + (R @ V(-.12, -.02, 0) + V(0, 0, .62)) * u + V(.05 * math.sin(t * 13), 0, .035 * math.sin(t * 17)) * min(1, m * 3); q = unit(V(cam) - p); moth.pose(tuple(p), (.75, .1, -.55 + .3 * math.sin(t * 7)), 14 + 34 * math.sin(t * 2 * PI * 11)); moth.root.scale = (3.0 if t >= 8.60 else 1e-4,) * 3
        f.face(look=(-.2, -.8), wide=1.0, pupil=lerp(.80, 1.0, joy), lid=.04 * joy, low=.30 * joy, brow=blend((.9, 1.0), (1.35, .25), joy), mouth="beam" if t >= 9.34 else "wobble"); eyes_to(f, blend(tuple(W(-.05, .0, 1.18) if t < 8.72 else p), tuple(V(cam)), ease(t, 9.20, 9.34)))
        reach(7, f)
    return frame


# ================================================================ 8
def picture_8():
    """Four years in time-lapse: letter box, folded arms, tower. The little castle climbs from START to 4, everything grows and fades, he does not move."""
    X, Y = -.44, -1.93; cam, aim = (.38, -6.45, .66), (-.165, -1.98, 1.02); c = yard("buried"); view(cam, aim, 36, focus=(-.1, -2.1, 1.4), fstop=6, clear=((X, Y, .4), (.45, -2.1, .5), (-1.10, -2.2, .3))); loose_straw([(-.4, -1.5, 1.1, .25, 420)], z=.03)
    tw = Q.YearTower((.45, -2.0), short=True); lb = Q.LetterBox((-1.08, -2.12, 0), 12, words="OBJECTIONS"); web = Q.Cobweb(lb); f = grip(Farmer(), l="fold", r="fold"); Q.arms_folded(f, (X, Y), 8, lean=3, head=(2, 0, 0)); Q.near_things(("bale", .62, -4.75, -.35, .60)); weed = [Q.weeds([(X - .20, Y - .04, .17, .56), (X + .20, Y - .06, .17, .60)], n=90), Q.weeds([(-1.08, -2.16, .15, .95), (.10, -2.06, .15, .52), (.86, -2.10, .16, .70)], 9, 95), Q.weeds([(-.75, -2.55, .30, .34), (.42, -2.45, .30, .30)], 11, 90), Q.weeds([(.62, -5.02, .30, .36), (.18, -4.75, .16, .42), (-.30, -4.9, .22, .22)], 13, 80)]
    hay = bpy.data.objects["haystack"]; at = hay.data.attributes["old"]; o0 = np.empty(len(at.data), np.float32); at.data.foreach_get("value", o0); s0 = bpy.data.objects["sun"]; e0 = V(SUN["sun"]); CL = (10.03, 10.17, 10.31, 10.50)

    def frame(t):
        wave_flags(t); k = ease(t, 9.88, 10.60, "lin"); pos = sum(ease(t, c - .09 if i < 3 else c - .10, c + .01, "in") for i, c in enumerate(CL)); st = [ease(t, c, c + .034) for c in CL]; tw.set(pos, st, cross=1 - ease(t, CL[3], CL[3] + .07), tilt=5 * math.sin(k * 40) * (1 - k)); web.set(ease(t, 9.95, 10.60, "lin"), 6 * math.sin(t * 9))
        for i, w in enumerate(weed): g = ease(t, 9.88 + .05 * i, 10.55 + .04 * i, "lin"); w.scale = (1, 1, max(.02, g ** .8))
        at.data.foreach_set("value", np.clip(o0 * .55 + (1.25 - o0 * .55) * k, 0, 1.25).astype(np.float32)); hay.data.update_tag(); hay.update_tag()
        # one long shadow goes once over the lawn: the sun sinks on the left, runs round behind us and comes back to its place
        q = ease(t, 9.90, 10.60, "lin"); a = math.sin(PI * q); az = math.atan2(e0[1], e0[0]) + 1.35 * math.sin(2 * PI * q) * .55 + .30 * a; el = math.asin(unit(e0)[2]) * (1 - .55 * a * (q < .5) - .35 * a * (q >= .5)); s0.rotation_euler = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).to_track_quat("Z", "Y").to_euler()
        f.face(look=(0, 0), wide=.95, pupil=.80, lid=.10, low=.24, brow=(.55, .35), mouth="grin"); eyes_to(f, cam); reach(8, f)
    return frame


# ================================================================ 9
def picture_9():
    """The bell rings, STAYS lights up. He chokes the bell with one hand and lays a finger on his lips with the other."""
    X, Y = -.52, -2.06; cam, aim = (-1.05, -4.85, 1.32), (.06, -2.02, 1.68); yard("buried"); view(cam, aim, 32, focus=(X + .2, Y - .3, 1.7), fstop=5.6); tw = Q.YearTower((.45, -2.0), short=True); f = Farmer(); RING, GRAB = 10.78, 10.97; bell = V(-.06, -2.17, 1.75)

    def frame(t):
        wave_flags(t); x = max(0, t - RING); sw = 20 * math.exp(-x * 1.5) * math.sin(x * 2 * PI * 5.6) if t < GRAB else 0; on = ease(t, RING, RING + .034); tw.set(4, 4, stays=on * (1 + .15 * math.exp(-x * 9)), bell=sw); jump = keys(t, (RING, 0), (10.83, 1, "out"), (10.93, .1)); go = ease(t, 10.85, GRAB, "in"); hush = ease(t, 10.94, 11.07); tight = keys(t, (GRAB, 0), (GRAB + .035, 1, "out"), (11.10, .3))
        Yw = turn(10); d = lambda *q: Yw @ V(*q); w = lambda a, b, c: V(X, Y + .06 * jump, .06 * jump) + Yw @ V(a, b, c)   # folded arms of the picture before
        fold_r, fold_l = (tuple(w(.12, -.35, 1.13)), tuple(d(-.1, 1, 0)), tuple(d(1, .42, .05))), (tuple(w(-.10, -.46, 1.08)), tuple(d(.1, 1, 0)), tuple(d(-1, .42, .06)))
        grab = (tuple(bell + [-.045 - .15 * math.sin(PI * go), -.140 - .10 * math.sin(PI * go), -.030]), tuple(unit(V(.25, 1, -.02))), tuple(unit(V(.30, .10, 1))))
        grip(f, l="fold" if go < .5 else "hold", r="fold" if hush < .35 else "poke")
        kw = dict(at=(X, Y), z=.05 * jump, yaw=lerp(10, -4, go), lean=-4 * jump + 3 * go, side=5 * go, low=.02 - .02 * tight, head=(lerp(-4, -12, go), -8 * jump + 2 * go, lerp(0, -5, go)), foot_l=(X + .18, Y - .02, 14, .05 * jump, 0), foot_r=(X - .18, Y - .01, -14, .05 * jump, 0)); f.pose(hand_l=blend(fold_l, grab, go), elbow_l=blend(tuple(d(1, -.4, -.6)), (.9, -.5, -.9), go), hand_r=fold_r, elbow_r=tuple(d(-1, -.4, -.6)), **kw)
        if hush > 0: M = np.array(f.head.matrix_world); R = M[:3, :3] / np.linalg.norm(M[:3, 0]); q = M[:3, :3] @ V(.0, -.345, .128) + M[:3, 3]; f.pose(hand_r=blend(fold_r, poke("r", q, R @ V(.30, 1, 0), R @ V(.42, -.05, 1)), hush), elbow_r=blend(tuple(d(-1, -.4, -.6)), (-1, -.35, -.8), hush), **kw)
        f.face(look=(0, 0), wide=lerp(.95, 1.18, ease(t, RING, 10.82)), pupil=lerp(.8, .52, ease(t, RING, 10.82)), lid=.10 * (1 - on), low=.24 * (1 - on), brow=blend((.55, .35), (1.8, 1.0), on), mouth="grin" if t < RING + .02 else "oh"); eyes_to(f, blend(tuple(bell), tuple(V(cam)), ease(t, 10.91, 10.96)) if t > 10.83 else cam); reach(9, f)
    return frame


# ================================================================ 10
class Topple:
    """The front of the haystack comes over towards us in one piece, like a wall, and breaks up into its bales, which stay lying. He stands where the wall has its hole: those bales go past him on both sides. set(t): same picture for the same t."""
    def __init__(s, bales, t0, man, r=.66, seed=6):
        q = np.random.RandomState(seed); s.q = []; s.t0 = t0; free = []   # places where a bale can come to rest: one layer on the lawn, two only far out at the sides, none in front of him
        for k in range(6):
            for x in np.arange(-3.3, 3.4, 1.10) + (.30 if k % 2 else -.25):
                y = -1.22 - .60 * k
                if not (abs(x - man[0]) < (r + .52 if k < 2 else .75 if k == 2 else 0)): free += [(x, y, 0)] + ([(x, y, 1)] if abs(x) > 1.75 else [])
        for o in sorted(bales, key=lambda o: -o.location.z):   # the highest one lands farthest from the wall
            p, e = V(o.location), V(o.rotation_euler); z = p[2]; want = V(p[0] * 1.10, -1.10 - z * 1.36)
            x, y, up = min((c for c in free if not c[2] or (c[0], c[1], 0) not in free), key=lambda c: abs(c[0] - want[0]) * 1.3 + abs(c[1] - want[1]) + .5 * c[2]); free.remove((x, y, up)); side = (1 if x > man[0] else -1) if abs(p[0] - man[0]) < r + .5 else 0
            end = V(x + q.normal() * .05, y + q.normal() * .04, 0); end[2] = float(ground_z(end[0], end[1])) + .25 + .46 * up
            s.q.append((o, p, e, end, t0 + .025 * q.rand() + .02 * abs(p[0] - man[0]), .28 + .15 * z + .03 * q.rand(), V(PI / 2 + q.normal() * .07, q.normal() * .06, q.normal() * .20), side))
        s.land = sorted((a + d, tuple(end)) for _, _, _, end, a, d, _, _ in s.q)
    def set(s, t):
        for o, p, e, end, a, d, turn_, side in s.q:
            u = min(1, max(0, (t - a) / d)); th = PI / 2 * u ** 2.0; r = p[2]; h = max(0, t - a - d) / .15; b = V(p[0], p[1] - r * math.sin(th), r * math.cos(th)); k = u ** 1.6; x = b * (1 - k) + end * k; x[2] = max(x[2], end[2]) if u < 1 else end[2]; x[0] = p[0] + (end[0] - p[0]) * (u ** .6 if side else k)
            if h < 1 and u >= 1: x[2] += .07 * math.sin(PI * h)
            o.location = tuple(x); o.rotation_euler = tuple(e * (1 - k) + turn_ * np.array([th / (PI / 2), k, k]))


def picture_10():
    """From the grass. Whistling he tugs one bale out, and the whole front of the haystack comes over like a wall, all round him, up to our noses. The castle stands bare."""
    X, Y = .36, -1.42; cam, aim = (-.35, -6.1, .95), (.0, -1, 1.46); TUG, FALL = 11.67, 11.90; yard("buried", cover=False, bay_window=True, bay_z=1.20, stack=dict(loose=lambda p: p[1] < .35 and -2.6 < p[0] < 2.6)); f = Farmer(); gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)
    b = min(LOOSE, key=lambda o: abs(o.location.x + .20) + 2 * abs(o.location.z - .73)); b0, eb = V(b.location), V(b.rotation_euler); rest = [o for o in LOOSE if o is not b]; wall = Topple(rest, FALL, (X, Y))
    view(cam, aim, 33, focus=(X, Y, 1.4), fstop=6, near=.6, clear=((-.4, -4.2, 1.2), (.6, -4.2, 1.0))); loose_straw([(-.3, -1.7, 1.2, .5, 420), (-.2, -3.6, 1.2, .8, 420)], z=.035); n = len(rest)
    fall = Falling([(TUG, (b0[0], -1.02, .8), (.45, .05, .2), (0, -.9, .6), (.6, .4, .5), 90), (FALL + .02, (-.2, -1.1, 2.3), (.95, .12, .35), (0, -2.0, .9), (1.0, .9, .8), 420), (FALL + .15, (-.2, -1.6, 1.5), (1.0, .2, .5), (0, -2.4, .6), (1.0, .8, .8), 330), (12.36, (-.2, -3.2, .5), (1.0, .7, .12), (0, -.8, 1.7), (1.2, .7, .7), 320)], seed=5, last=.14, thick=1.6, sink=(1.8, 3.2))
    dust = Dust([(FALL + .30, (-.1, -1.5, .5), (.9, .2, .4), (0, -.9, .3), (.6, .3, .4), 14, .28), (12.34, (-.2, -3.0, .25), (1.0, .6, .1), (0, -.7, .6), (.9, .4, .3), 18, .28)], life=.75, c="#ecd9a6", thick=.62)

    def frame(t):
        wave_flags(t); pull = keys(t, (11.52, 0), (TUG, .10, "in"), (11.80, .62, "out"), (11.90, .66)); j = max(0, t - FALL); gun.rotation_euler = (e0[0] + .10 * math.exp(-j * 4) * math.sin(j * 26), e0[1], e0[2]); fall.set(t); dust.set(t); wall.set(t); q = ease(t, 11.80, 12.02, "in"); b.location = tuple(b0 + V(.04, -1, 0) * pull + V(-.62, -.26, .30 - b0[2] - 0) * q); b.rotation_euler = tuple(eb + V(.0, .05, .10) * pull + V(.05, .0, .30) * q)
        shudder = keys(t, (TUG, 0), (11.74, 1), (FALL, 1.6), (FALL + .02, 0)) * .012 * math.sin(t * 70)
        if t < FALL:
            for o, p, *_ in wall.q: o.location.y = p[1] + shudder - .10 * ease(t, 11.74, FALL, "in") * p[2] / 2.4
        turn_ = ease(t, 11.96, 12.12, "out"); oh = ease(t, 12.02, 12.10); duck = keys(t, (11.95, 0), (12.08, 1, "out"), (12.46, .9), (12.66, .25)); rat = .014 * math.sin(t * 66) * keys(t, (12.05, 0), (12.12, 1), (12.45, 1), (12.6, 0)); tug = keys(t, (11.50, 0), (TUG, -.4), (11.80, 1, "out"), (11.95, .8)); let = ease(t, 11.80, 11.92)
        hand_ = (tuple(V(b.location) + V(.545, -.320, .09)), (-.10, 1, -.05), (-1, .05, .25)); loose_ = (tuple(V(X - .34, Y - .30, 1.00 + .16 * duck)), (.1, -.3, -1), (-.5, -1, .3)); rest_r = (tuple(V(X + .40, Y - .30, .92 + .2 * duck)), (-.2, -.3, -1), (.5, -1, .3)); hip_ = (tuple(V(X + .20, Y - .36, .92)), (-.4, .9, .1), (-.75, -.1, -.6))
        grip(f, l="hold" if t < 11.86 else "open", r="hang" if t < 11.96 else "open")
        f.pose(at=(X + rat + .05 * tug, Y - .06 * tug), yaw=lerp(-116, -14, turn_), lean=lerp(12 - 16 * tug, -2 + 5 * duck, turn_), side=-6 * tug * (1 - turn_), low=.05 + .10 * duck, head=(lerp(62, 4, turn_), lerp(-4, -6 + 10 * duck, turn_), lerp(5, 0, turn_)), hand_l=blend(hand_, loose_, let if t < 11.96 else 1), elbow_l=(.2, -.6, -1), hand_r=blend(None, rest_r, turn_) if turn_ > .5 else None, elbow_r=(.8, .1, -.8), foot_l=(X - .16 + .02, Y - .10, lerp(-96, 6, turn_), 0, 0), foot_r=(X + .18, Y + .02, lerp(-130, -26, turn_), 0, 0))
        f.face(look=(0, 0), wide=lerp(.92, 1.16, oh), pupil=lerp(.76, .50, oh), lid=.30 * (1 - oh), low=.22 * (1 - oh), brow=blend((1.0, .4), (1.8, 1.0), oh), mouth="oh"); eyes_to(f, cam); reach(10, f)
    return frame


# ================================================================ 11
def picture_11():
    """Much later: two of the bales, grey, sunken, grass grown through them. The council woman slaps DEMOLISH on the oak door. The castle shivers, one tile drops."""
    cam, aim = (.42, -4.05, 1.90), (.03, -.1, 1.34); SLAP, LAND = 13.31, 13.70; c = yard("open", bay_window=False, window=(.05, 1.0, .30, .30)); door = Q.OakDoor((.05, -.10, 0), parent=c); paper = Q.demolish_notice(); w = P.Council(); BX, BY = -.93, -.72
    view(cam, aim, 34, holes=((-6, 6, -.30, 4), (-.55, .65, -9, -.2)), focus=(.0, -.2, 1.5), fstop=5.6, near=.6); O_path(); old = [bale((BX, BY, .19), (.02, .04, .10), 1, size=(.98, 1.05, .88), old=1.0), bale((BX + .06, BY + .02, .57), (-.05, -.10, -.16), 2, size=(.92, 1.0, .84), old=1.0)]
    Q.weeds([(BX - .30, BY - .32, .16, .72), (BX + .10, BY - .34, .17, .84), (BX + .46, BY - .30, .13, .62)], 6, 95); Q.weeds([(BX, BY - .04, .30, 1.10), (BX + .30, BY + .02, .16, 1.0)], 8, 42); Q.weeds([(.74, -.30, .10, .55), (-.62, -.24, .09, .60)], 12, 50); tile = Q.roof_tile(size=1.15); T0 = V(-.635, -.34, 2.47); fin = V(.0, -.178, 1.55)

    def frame(t):
        wave_flags(t); x = max(0, t - SLAP); sh = .020 * math.exp(-x * 11) * math.sin(x * 2 * PI * 17) * (t >= SLAP); c.location = (sh, 0, .35 * abs(sh)); go = ease(t, 12.86, 13.16, "out"); wind = keys(t, (12.90, 0), (13.19, 1), (SLAP, 0, "in")); jolt = keys(t, (SLAP, 0), (SLAP + .034, 1, "out"), (13.45, 0)); s = -.62 * (1 - go); L_, R_ = P_feet(s + .62)
        at = V(.80 + .30 * (1 - go), -.66 - .50 * (1 - go), 0); yaw = 214; yr = math.radians(yaw); fw, sd = V(math.sin(yr), -math.cos(yr), 0), V(math.cos(yr), math.sin(yr), 0); foot = lambda q, sg: (*(at + fw * q[0] * (1 - go) + sd * sg * .10)[:2], yaw + sg * 9, q[1] * (1 - go), q[2] * (1 - go))
        pp = fin + V(.16, -.36, .02) * wind + V(.33, -.51, 0) * (1 - go) + V(sh, 0, .35 * abs(sh)); ry = Matrix.Rotation(.50 * wind, 3, "Z") @ Matrix.Rotation(-.10 * wind, 3, "X"); R = np.array(ry); paper.matrix_world = Matrix.Translation(Vector(tuple(pp))) @ ry.to_4x4(); hold = pp + R @ V(.262, -.030, .05)
        w.pose(at=tuple(at[:2]), yaw=yaw, lean=2 + 7 * (1 - wind) * ease(t, 13.18, SLAP) - 3 * jolt, side=0, head=(4, 2 + 5 * jolt, 0), hand_l=(tuple(hold), tuple(R @ V(0, 1, 0)), tuple(unit(R @ V(-.72, .0, .70)))), grip_l="flat", elbow_l=(.8, -.6, -.1), foot_l=foot(L_, 1), foot_r=foot(R_, -1)); w.face(mouth="flat")
        a = max(0, t - SLAP - .05); q = min(1, a / (LAND - SLAP - .05)); hop = min(1, max(0, t - LAND) / .10); top = .84; v0 = 2.2; T = LAND - SLAP - .05; g = (T0[2] - top - v0 * T) / T ** 2; z = T0[2] - v0 * a - g * a * a if q < 1 else top + .10 * math.sin(PI * hop); tile.location = tuple(V(T0[0] - .22 * q - .04 * hop, T0[1] - .38 * q, max(z, top - .001))) if a > 0 else tuple(T0 + [sh, .0, 0]); tile.rotation_euler = (6.34 * q, -.72 + 1.0 * q, 1.3 * q) if q < 1 else (.06, -.10 + .4 * math.sin(PI * hop), 1.3 + .3 * hop)
        reach(11, w)
    return frame


def P_feet(s, L=.52):   # walking: how far in front of the body each foot is, how high, how far the heel is up
    out = []
    for ph in (0, .5): u = (s / (2 * L) + ph) % 1; v = max(0, u - .5) * 2; out.append((L / 2 - 2 * L * u if u < .5 else -L / 2 + L * v, .09 * math.sin(PI * v), 26 * math.sin(PI * v) * (1 - v)))
    return out


def O_path():   # a trodden gravel path to the door
    N = Nodes("path"); v = attr(N, "rest"); a, b, c = noise(N, v, 2, 4), noise(N, v, 60, 4), noise(N, v, 170, 2); k = mix(N, a, rgb("#9a8c72"), rgb("#c2b394")); k = tint(N, k, b, .55, 1.35); k = tint(N, k, c, .7, 1.3); m = N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .95, "Normal": bump(N, b, .8, .02)}))
    y, u = np.meshgrid(np.linspace(-5.5, .1, 60), np.linspace(-1, 1, 14), indexing="ij"); x = .05 + u * (.62 + .04 * np.sin(y * 5)); i, j = np.meshgrid(np.arange(59), np.arange(13), indexing="ij"); k = (i * 14 + j).ravel(); mesh("path", np.stack([x, y, ground_z(x, y) + .018 * (1 - np.abs(u) ** 4) + .002], -1).reshape(-1, 3), np.stack([k, k + 1, k + 15, k + 14], 1).astype(np.int32), m)


# ================================================================ 12
def picture_12():
    """Two against each other: she holds out the order, he bangs the tower down between them, on "four" STAYS lights up. She shakes her head and the order does not sink."""
    cam, aim = (-1.00, -6.35, .95), (.10, -1.9, 1.43); yard("open"); view(cam, aim, 37, holes=OPEN, focus=(0, -2.0, 1.6), fstop=6, clear=((-.95, -3.55, .5), (.25, -3.90, .45))); loose_straw([(-.6, -1.5, 1.2, .5, 200), (-.6, -4.1, .9, .4, 260)], z=.03); Q.near_things(("bale", -.95, -3.55, .30, .80), ("bale", .25, -3.90, -.40, .65)); tw = Q.YearTower((.10, -1.95), short=True, mud=False); f = Farmer(); w = P.Council(front=True); order = Q.council_order(); BANG, FOUR = 14.39, 15.04; X, Y = .90, -1.93; dust = Dust([(BANG, (.10, -2.0, .06), (.40, .10, .03), (0, -.8, .4), (1.2, .4, .3), 16, .15)], life=.6)

    def frame(t):
        wave_flags(t); dust.set(t); up = keys(t, (13.85, .55), (14.18, 1, "out"), (14.24, 1), (BANG, 0, "in")); x = max(0, t - BANG); buzz = math.exp(-x * 13) * math.sin(x * 2 * PI * 13) * (t >= BANG); tx, tz, ang = .10 + .10 * up, .30 * up, 7 * up + 1.6 * buzz; tw.root.location = (tx, -1.95 - .06 * up, tz + .02 * abs(buzz)); tw.root.rotation_euler = (0, math.radians(ang), 0); on = ease(t, FOUR, FOUR + .034); d = max(0, t - FOUR); tw.set(4, 4, stays=on, bell=18 * math.exp(-d * 2.6) * math.sin(d * 2 * PI * 5) * on, tilt=5 * buzz)
        A = math.radians(ang); T = lambda a, b, c: V(tx + a * math.cos(A) + c * math.sin(A), -1.95 - .06 * up + b, tz - a * math.sin(A) + c * math.cos(A)); sm = ease(t, 14.52, 14.76); crack = ease(t, 15.64, 15.74); cough = keys(t, (15.57, 0), (15.61, 1, "out"), (15.70, 0)); jolt = keys(t, (BANG, 0), (BANG + .05, 1, "out"), (BANG + .2, 0))
        hr = (tuple(T(.412, -.01, 1.10 - .20 * up)), (-1, .05, 0), (-.05, -1, .25)); hl0 = (tuple(T(.40, -.06, .84 - .06 * up)), (-1, .15, 0), (-.1, -1, .1)); hl1 = (X + .37, Y - .20, .86), (-.9, .45, .1), (-.25, -.45, -.85)
        grip(f, r="fold", l="fold" if sm < .3 else "hang"); f.pose(at=(X, Y), yaw=lerp(-34, -16, sm), lean=keys(t, (13.85, 2), (14.2, -7), (BANG, 11, "in"), (14.6, 0), (14.8, -4)) + 7 * cough, low=.03 + .04 * jolt + .02 * up, side=-2, head=(lerp(-14, -16, sm), lerp(0, -6, sm) + 7 * cough - 3 * crack, lerp(0, 6, sm)), hand_r=hr, hand_l=blend(hl0, hl1, sm), elbow_r=(.3, -.3, -1), elbow_l=blend((.5, -.7, -.8), (1, .35, .25), sm))
        f.face(look=blend((-.75, .15), (-.70, .10), sm), wide=lerp(.95, 1.0, crack), pupil=lerp(.8, .62, crack), lid=keys(t, (13.85, .20), (14.30, .35), (BANG, .6), (14.55, .45), (15.62, .45), (15.72, .06)), low=lerp(.25, .08, crack), brow=blend(blend((-.4, -.6), (.6, -.4), sm), (1.4, 1.0), crack), mouth="clench" if t < BANG + .08 else "smirk" if t < 15.60 else "oh" if t < 15.64 else "wobble", drops=1 if t > 15.66 else 0, slide=ease(t, 15.66, 16.0))
        flinch = keys(t, (BANG, 0), (BANG + .05, 1, "out"), (BANG + .22, 0)); sh = keys(t, (15.26, 0), (15.34, -17), (15.46, 15), (15.58, -13), (15.68, 9), (15.78, 0)); WX, WY = -.90, -1.80; op = V(-.505, -2.30, 1.735 + .012 * flinch); R = turn(-9, -4, -2); m = Matrix(R.tolist()).to_4x4(); order.matrix_world = Matrix.Translation(Vector(tuple(op))) @ m @ Matrix.Scale(1.17, 4); low_ = op + R @ V(-.075, .041, -.372)
        w.pose(at=(WX, WY), yaw=10, lean=1, head=(4 + sh, -2, 2 * math.sin(math.radians(sh * 4))), hand_l=(tuple(low_), tuple(R @ V(0, 0, 1)), tuple(R @ V(0, -1, 0))), grip_l="fold", elbow_l=(.5, .1, -1)); w.face(look=(.55, -.05), lid=lerp(.45, .52, ease(t, 15.2, 15.3)), low=.18, brow=(-.2, -.2), mouth="flat"); reach(12, f); reach(12, w)
    return frame


# ================================================================ sounds, all made here
def _r(n, d): return np.random.default_rng(n).normal(size=int(SR * d))
def _sweep(f): return np.sin(2 * PI * np.cumsum(f) / SR)
def _up(t, a=.002): return np.minimum(t / a, 1)
def _ring(t, parts): return sum(a * np.sin(2 * PI * f * t + i) * np.exp(-t * k) for i, (f, a, k) in enumerate(parts))
@sound
def rumble_cut():   # the giant of the picture before, cut off as if a door shut
    t = _t(.34); y = _band(_r(41, .34), 30, 260) * 3 * np.interp(t, [0, .05, .16, .175, .34], [.7, 1, .8, 0, 0]); d = np.maximum(0, t - .170); return y + (t > .170) * (np.sin(2 * PI * 74 * d) * np.exp(-d * 30) + .5 * _band(_r(42, .34), 120, 1400) * np.exp(-d * 55))
@sound
def book_whoosh(): t = _t(.26); e = np.sin(PI * np.clip(t / .26, 0, 1)) ** 2.2; return (_band(_r(43, .26), 250, 1500) + .6 * _band(_r(44, .26), 900, 4200) * np.clip(t / .26, 0, 1)) * e
@sound
def soft_puff(): t = _t(.42); return (_band(_r(45, .42), 180, 1600) * np.exp(-t * 9) + .35 * _band(_r(46, .42), 2500, 9000) * np.exp(-t * 14)) * _up(t, .012) + .5 * _sweep(190 * np.exp(-t * 9) + 55) * np.exp(-t * 18) * _up(t)
@sound
def book_thump(): t = _t(.32); return _sweep(62 + 70 * np.exp(-t * 40)) * np.exp(-t * 17) * _up(t) + .55 * _band(_r(47, .32), 300, 2600) * np.exp(-t * 60)
def _tick(k): t = _t(.09); f = 880 * 2 ** (k / 12); return (_ring(t, ((f, 1, 60), (f * 2.76, .5, 90))) + .5 * _band(_r(49, .09), 2000, 9000) * np.exp(-t * 260)) * _up(t, .0008)
@sound
def tick_1(): return _tick(0)
@sound
def tick_2(): return _tick(4)
@sound
def tick_3(): return _tick(7)
@sound
def tick_4(): return _tick(12)
def _click(k): t = _t(.13); f = 320 * 2 ** (k / 12); return (_ring(t, ((f, 1, 42), (f * 2.4, .45, 70), (f * 5.1, .25, 120))) + .9 * _band(_r(50 + k, .13), 1200, 7000) * np.exp(-t * 190)) * _up(t, .0008)   # an iron pawl falls into the next notch
@sound
def climb_1(): return _click(0)
@sound
def climb_2(): return _click(3)
@sound
def climb_3(): return _click(7)
@sound
def climb_4(): return _click(12)
@sound
def wood_knock(): t = _t(.16); return (_ring(t, ((410, 1, 48), (985, .5, 75), (1620, .22, 110))) + .6 * _band(_r(55, .16), 400, 3500) * np.exp(-t * 170)) * _up(t, .001)
@sound
def tin_squeak(): t = _t(.21); f = np.interp(t, [0, .06, .13, .21], [820, 1150, 980, 1640]) * (1 + .03 * np.sin(2 * PI * 47 * t)); return (np.sign(_sweep(f)) * .25 + .8 * _sweep(f * 2.02) * .5 + .5 * _sweep(f)) * np.sin(PI * t / .21) ** .8 * (.55 + .45 * np.sin(2 * PI * 39 * t))
@sound
def tin_clank(): t = _t(.40); return (_ring(t, ((523, 1, 16), (1187, .8, 20), (1893, .6, 26), (2760, .45, 34), (4120, .3, 45))) + .8 * _band(_r(56, .40), 800, 8000) * np.exp(-t * 70)) * _up(t, .0008)
@sound
def moth_flutter(): t = _t(.52); return _band(_r(57, .52), 500, 3800) * np.clip(np.sin(2 * PI * 22 * t), 0, 1) ** 2 * np.interp(t, [0, .08, .4, .52], [.3, 1, .6, 0])
@sound
def happy_tick(): t = _t(.42); a = _ring(t, ((1318, 1, 13), (2637, .35, 22))) * _up(t); d = np.maximum(0, t - .085); return a + (t > .085) * 1.1 * _ring(d, ((1976, 1, 11), (3952, .3, 22))) * _up(d)
@sound
def years_wind(): t = _t(.90); y = _r(58, .90); return (_band(y, 250, 700) * (.6 + .4 * np.sin(2 * PI * 1.7 * t)) + .5 * _band(y, 700, 1500) * np.sin(PI * t / .9)) * np.interp(t, [0, .25, .65, .90], [0, 1, .9, 0])
BRASS = ((740, 1, 2.2), (1483, .55, 3.0), (2010, .42, 4.5), (2954, .30, 6), (4130, .2, 9), (742.6, .6, 2.2))
def _bell(d, stop=None): t = _t(d); y = (_ring(t, BRASS) + .5 * _band(_r(59, d), 2500, 9000) * np.exp(-t * 200)) * _up(t, .0008); return y if stop is None else y * np.interp(t, [0, stop, stop + .022, d], [1, 1, .05, 0]) + .5 * (t > stop) * _band(_r(60, d), 150, 900) * np.exp(-np.maximum(0, t - stop) * 60)
@sound
def bell_choked(): return _bell(.34, .19)   # 10.78 to 10.97: then a hand is on it
@sound
def bell_far(): t = _t(1.1); return _band(_bell(1.1), 200, 5200) * np.interp(t, [0, .8, 1.1], [1, .6, 0])   # rings behind her order
@sound
def straw_creak(): t = _t(.26); f = 95 + 45 * t / .26; return _band(np.clip(np.sin(2 * PI * np.cumsum(f) / SR), .72, 1) - .8, 120, 2200) * 5 * np.sin(PI * t / .26) + _grains(.21, 120, lambda x: .4 + .6 * x, 900, 7000, 61)[:len(t)]
@sound
def gust(): t = _t(.85); return (_band(_r(62, .85), 90, 700) + .6 * _band(_r(63, .85), 700, 5000)) * np.interp(t, [0, .10, .30, .85], [0, 1, .55, 0]) ** 1.3
@sound
def straw_wall(): return _grains(.75, 900, lambda x: math.sin(PI * min(1, x * 1.15)) ** .7 if x < .87 else .05, 600, 8500, 64) + .35 * _band(_r(65, .80), 120, 900) * np.interp(_t(.80), [0, .1, .6, .8], [.2, .5, 1, 0])
@sound
def paper_slap(): t = _t(.22); return (_band(_r(66, .22), 700, 9000) * np.exp(-t * 75) + .8 * _sweep(105 + 90 * np.exp(-t * 70)) * np.exp(-t * 32) + .35 * _band(_r(67, .22), 200, 900) * np.exp(-t * 38)) * _up(t, .0006)
@sound
def door_shiver(): t = _t(.30); return _band(_r(68, .30), 60, 420) * np.exp(-t * 12) * (.5 + .5 * np.abs(np.sin(2 * PI * 17 * t))) * 1.4 + .2 * _band(_r(69, .30), 900, 2600) * np.exp(-t * 15) * np.abs(np.sin(2 * PI * 17 * t))
@sound
def tile_tock(): t = _t(.24); d = np.maximum(0, t - .105); a = lambda q: _ring(q, ((1240, 1, 55), (2310, .6, 80), (3890, .3, 120))) * _up(q, .0008); return a(t) + .45 * (t > .105) * a(d) + .4 * _band(_r(70, .24), 250, 1200) * np.exp(-t * 60)
@sound
def gravel_step(): return _grains(.17, 150, lambda x: math.sin(PI * x) ** .8, 700, 7000, 71, (.003, .014))
@sound
def tower_thump(): t = _t(.55); return _sweep(48 + 62 * np.exp(-t * 30)) * np.exp(-t * 10) * _up(t) * 1.2 + .5 * _ring(t, ((212, 1, 22), (388, .6, 30), (655, .35, 40))) + .5 * _band(_r(72, .55), 250, 3000) * np.exp(-t * 48) + .10 * _ring(np.maximum(0, t - .06), BRASS) * (t > .06) * np.exp(-t * 6)
@sound
def dry_cough():   # "ahem": two short bursts of breath through a tight throat
    out = []
    for d, f0, k in ((.11, 150, 73), (.17, 128, 74)): t = _t(d); v = np.clip(_sweep(f0 * (1 - .25 * t / d)), .3, 1) - .5; e = np.minimum(t / .006, 1) * np.exp(-t * 16); out += [(1.3 * _band(v, 250, 2600) + .9 * _band(_r(k, d), 500, 3200)) * e, np.zeros(int(SR * .035))]
    return np.concatenate(out)


CUES_SHORT.update({
    "5": [(5.91, "rumble_cut", .55), (6.53, "book_whoosh", .8), (6.63, "soft_puff", .7), (6.77, "book_thump", .8)],
    "6": [(7.44, "tick_1", .35), (7.53, "tick_2", .35), (7.63, "tick_3", .35), (7.74, "tick_4", .4), (8.00, "wood_knock", .55)],
    "7": [(8.38, "tin_squeak", .35), (8.59, "tin_clank", .6), (8.70, "moth_flutter", .3), (9.36, "happy_tick", .4)],
    "8": [(9.88, "years_wind", .3), (10.04, "climb_1", .5), (10.18, "climb_2", .5), (10.32, "climb_3", .5), (10.51, "climb_4", .6)],
    "9": [(10.78, "bell_choked", .8)],
    "10": [(11.67, "straw_creak", .4), (11.90, "straw_wall", .7), (11.96, "gust", .4), (12.22, "bale_thud", .5), (12.28, "bale_thud", .55), (12.35, "bale_thud", .7), (12.43, "bale_thud", .6), (12.50, "bale_thud", .75), (12.60, "bale_thud", .5)],
    "11": [(12.88, "gravel_step", .4), (13.05, "gravel_step", .3), (13.31, "paper_slap", .9), (13.33, "door_shiver", .5), (13.70, "tile_tock", .55)],
    "12": [(14.39, "tower_thump", .9), (15.04, "bell_far", .65), (15.58, "dry_cough", .45)]})


# ================================================================ for the film program
PICS = {"5": (picture_5, 7.0, 5.91, 7.18), "6": (picture_6, 8.1, 7.18, 8.38), "7": (picture_7, 9.40, 8.38, 9.88), "8": (picture_8, 10.6, 9.88, 10.72), "9": (picture_9, 11.08, 10.72, 11.50), "10": (picture_10, 12.6, 11.50, 12.86), "11": (picture_11, 13.80, 12.86, 13.85), "12": (picture_12, 15.4, 13.85, 15.94)}   # picture, the moment that tells it, from, to
SHORT.update({k: v[0] for k, v in PICS.items()})
if __name__ == "__main__": short_main(PICS, __doc__)
