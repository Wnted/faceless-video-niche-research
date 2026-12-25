"""Craig part one, first proof of team B: the potato says it (45, 46) and Craig understands it his way (60, 61 and 62 without a cut).
  python src/series_film.py b --out OUT --samples 8 --blur .35      sound: python src/series_b_sound.py"""
from series_kitchen import *
from series_voice import Voice

VO = Voice(); NS = [45, 46, 60, 61, 62]
LENGTH = dict(x45=VO.length(45), x46=VO.length(46), x60=VO.length(60), x61=VO.length(61) + VO.length(62))
WORDS = VO.captions(NS, hot=("food", "pot", "hiring", "snaps", "gets"))
LOW = dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.150, -.02, .110), (.35, -.05, .7)))
UPC = dict(L=((-.150, -.060, .245), (-.05, -.12, 1)), R=((.146, -.060, .260), (.05, -.12, 1)))
def says(n, k, first=None): return VO.words(n)[k]["a"] - VO.start(n)
def frame_(keys, lens=55):
    """The camera as a list of (time, x and z of the point in the middle of the picture, width of the picture there in metres, from the side, from above, tilt); it glides from one to the next. A fourth word "cut" makes it a jump."""
    def f(t):
        i = max([j for j, k in enumerate(keys) if k[0] <= t] or [0]); a, b = keys[i], keys[min(i + 1, len(keys) - 1)]; u = float(sm((t - a[0]) / (b[0] - a[0]))) if b[0] > a[0] else 0; x, z, w, az, el, ro = (lerp(p, q, u) for p, q in zip(a[1:7], b[1:7])); d = w * lens / 20.25; az, el = math.radians(az), math.radians(el); return (x + d * math.sin(az) * math.cos(el), -d * math.cos(az) * math.cos(el), z + d * math.sin(el)), (x, 0, z), lens, ro
    return f
def wobble(A, key, f, simulate=True):   # adds f(t) to a movement that is already worked out
    B = A.B[key] = A.B[key].copy(); n = len(B); B += np.array([np.atleast_1d(f(i / HZ - .6)) for i in range(n)]).reshape(n, -1)


# ---------------------------------------------------------------- the office at night, as much as 45 and 46 see of it
def office():
    ambient("#2a2560", .55); [(box((.52, .03, .26), mat("#a32c74", .25, coat=.6), (x, -.235, -.20), bev=.012), ball(.020, mat("#ffcf5a", .2, metal=1), (x, -.262, -.20), n=24)) for x in (-.56, 0, .56)]; area((0, -1.2, -.05), (0, -.2, -.2), 5, .6, "#ff9ad0"); box((3, .9, .06), mat("#8a2362", .22, coat=.7), (0, .16, -.03), bev=.02); box((2.9, .8, .85), mat("#5e1a4b", .35, coat=.4), (0, .18, -.48)); fr = mat("#e9e2ee", .4); [box((.035, .06, 2.6), fr, (x, 1.45, .7)) for x in (-.62, .58)]; box((4, .06, .035), fr, (0, 1.45, -.30))
    r = np.random.RandomState(4); g = [glowing(c, k) for c, k in (("#ffcf86", 3.0), ("#ff8fc8", 2.4), ("#8fd0ff", 2.2))]; tw = mat("#141238", .7)
    for i in range(16): w, h = r.uniform(.5, .9), r.uniform(1.6, 3.4); x = -3.4 + 6.8 * (i + .5) / 16; y = r.uniform(5, 6.5); box((w, .5, h), tw, (x, y, -2.2 + h / 2), bev=0); [box((.05, .02, .065), g[r.choice(3, p=(.7, .15, .15))], (x + r.uniform(-.42, .42) * w, y - .27, -2.2 + h * r.uniform(.3, .97)), bev=0) for _ in range(13)]
    ball(.52, mat("#fff3d6", .9, emit=1.5), (.95, 7.5, 2.15), n=48); [ball(q, mat("#d9cba6", .9, emit=1.0), p, n=20) for q, p in ((.11, (.80, 7.05, 2.30)), (.08, (1.10, 7.03, 2.02)), (.06, (.92, 7.0, 1.90)))]; box((14, .02, 9), glowing("#1a1650", .55), (0, 9, 1))
    e = empty((-.20, -.17, 0), (0, 0, .5)); lathe([(1e-3, 0), (.036, 0), (.038, .008), (.038, .088), (.034, .088), (.033, .010), (1e-3, .009)], mat("#ffd23c", .25, coat=.8), parent=e); tubes([(bez([(.036, 0, .070), (.062, 0, .066), (.062, 0, .028), (.036, 0, .022)], 12), .006, "#ffd23c")], mat(None, .25, coat=.8), 10, e); cyl(.033, .002, mat("#2b160c", .1, coat=1), (0, 0, .076), parent=e)
    area((-.75, -1.15, .95), (.05, 0, .25), 25, .45, "#ffdcae"); area((.75, .65, .75), (.05, 0, .28), 20, .35, "#ff7ac4"); area((-.7, .6, .8), (-.1, 0, .3), 12, .35, "#7fb0ff"); area((.7, -1.0, .15), (0, 0, .2), 3.5, .6, "#cfd8ff")
def whole(c):   # the shared Craig still has the dark of his mouth painted on the back of his head; takes the colour from just above and below. Does nothing once that is repaired
    s = c.head; v = s.v; b = np.where((np.abs(v[:, 0]) < MW * 1.10) & (np.abs(v[:, 2] + .017) < .0100) & (v[:, 1] > .0))[0]; r = np.where((np.abs(v[:, 0]) < MW * 1.6) & (np.abs(v[:, 2] + .017) >= .0105) & (np.abs(v[:, 2] + .017) < .030) & (v[:, 1] > .0))[0]
    if not len(b): return c
    n = np.array([r[np.argmin(((v[r] - v[i]) ** 2).sum(1) + .00002 * np.random.RandomState(i % 97).rand(len(r)))] for i in b]); s.colour(lambda C: (C.__setitem__(b, C[n]), C)[1].astype(np.float32)); s.col = None; return c
SZ = 1.28
def craig2(): c = CraigRig((-.185, .055, 0), seed=1); c.blink_at = (); return c


def x45(T):   # his face, alone with it for four years. It shakes, it swells, it is about to come out. Behind him Craig has a lovely evening
    office(); p = PotatoRig((.075, -.045, 0), seed=2, size=SZ, sprouts=True); c = craig2(); s0 = says(45, 2)
    lap = dict(L=((-.040, -.128, .070), (1, .2, 0), "hold", (.5, -.3, -.2)), R=((.040, -.128, .070), (-1, .2, 0), "hold", (-.5, -.3, -.2))); fist = dict(L=((-.066, -.140, .040), (.9, .3, 0), "fist", (.35, -.1, .8)), R=((.066, -.140, .040), (-.9, .3, 0), "fist", (-.35, -.1, .8)))
    p.act([(0, dict(face="dread", shake=.25, hands=lap, wet=.35, turn=-4, gaze=(0, 2))), (.16, dict(gaze=(-19, 3), head=(0, -3, -6))), (.34, dict(gaze=(0, 0), head=(0, 2, 4), shake=.6, lids=(80, -76), wet=.7)),
           (s0, dict(face="hold", shake=1.0, puff=.17, squash=.10, turn=2, head=(-9, 0, 0), hands=fist, wet=1.0)), (s0 + .22, dict(puff=.24, squash=.15, head=(-13, 0, 0)))], T); p.tears = [(.12, "R", 1.5)]
    c.act([(0, dict(face="proud", turn=16, claws=LOW, gaze=(6, 8), feel="up", lean=(0, -6, 0), head=(-5, -7, 0), phase=0)), (.30, dict(lean=(0, 7, 0), head=(-5, 8, 0))), (.66, dict(lean=(0, -7, 0), head=(-6, -8, 0)))], T)
    return dict(act=[c, p], cam=frame_([(0, .012, .225, .50, -3, 5, -1.5), (s0, .038, .235, .425, 0, 3, .5), (T, .064, .245, .345, 2, 2, 2.0)]), focus=(.075, -.16, .27), fstop=3.2)


def x46(T):   # he grabs him, shakes him with every word, falls apart. Craig: thumb up
    office(); p = PotatoRig((.115, -.045, 0), seed=2, size=SZ, sprouts=True); c = craig2(); a = [says(46, i) for i in range(4)]; we, fu, fo = a[1], a[2], a[3]; W = VO.words(46)
    tem = dict(L=((-.138, -.070, .165), (.8, .55, 0), "relax", (.12, -.1, 1)), R=((.138, -.070, .165), (-.8, .55, 0), "relax", (-.12, -.1, 1))); mouthL = dict(L=((-.150, -.060, .235), (.4, -.9, .1), "open", (-.5, 0, 1)), R=((.150, -.060, .235), (-.4, -.9, .1), "open", (.5, 0, 1)))
    p.act([(0, dict(face="hold", turn=0, hands=mouthL, hold_on=(0, 0), puff=.2, squash=.12, wet=1, head=(-12, 0, 0))), (.02, dict(face="shout", turn=-44, hold_on=(1, 1), puff=0, squash=.02, head=(9, 0, 0), loc=(-.030, 0, 0), gaze=(-6, 10), curl=dict(L="hold", R="hold"))),
           (we - .12, dict(head=(-6, 0, 0), squash=.10, loc=(.012, 0, 0))), (we, dict(head=(12, 0, 0), squash=-.03, loc=(-.030, 0, 0))), (fu - .06, dict(squash=.13, head=(-12, 0, 0), brow=(.020, 34))), (fu, dict(head=(16, 0, 0), squash=-.05, loc=(-.045, 0, 0), brow=(.010, 36), lids=(80, -70))),
           (fo - .08, dict(hold_on=(0, 0), curl=dict(L="open", R="open"), hands=mouthL, turn=-16, squash=.16, head=(-14, 0, 0), loc=(.010, -.01, 0), lids=(88, -88), gaze=(0, 6))), (fo + .30, dict(face="sob", squash=-.09, head=(10, 5, 0), turn=-8, hands=tem, loc=(-.005, -.02, 0), gaze=(-4, -6), mouth=.8)), (fo + .56, dict(squash=-.03, head=(3, -6, 0), mouth=.5)), (fo + .52, dict(hands=dict(L=((-.060, -.135, .030), (1, .2, 0), "relax", (.5, -.4, -.3))))), (fo + .74, dict(squash=-.11, head=(11, 5, 0), mouth=.75)), (fo + .92, dict(squash=-.05, lids=(60, -48), roll=(26, 26), gaze=(-26, 12), head=(2, -8, -10), mouth=.15, curve=-.9))], T)
    ON = lambda t: float(sm((t - .10) / .12) * (1 - sm((t - fo + .06) / .10))); beat = lambda t: ON(t) * sum(q * math.exp(-max(t - b, 0) * 3.0) * (t > b) for b, q in ((.08, .75), (we, .8), (fu, 1.25), (fu + .24, 1.0)))
    wobble(p, "lean", lambda t: V(7 * beat(t) * math.sin(2 * PI * 5.2 * t), 0, 0)); wobble(p, "loc", lambda t: V(-.010 * beat(t) * math.sin(2 * PI * 5.2 * t), 0, 0)); p.say(W, VO.start(46), amp=1.7, nod=.6)
    c.act([(0, dict(face="proud", turn=16, claws=LOW, gaze=(6, 6), feel="up", lean=(0, 4, 0))), (.10, dict(turn=34, face="calm", curve=.55, lids=(86, -86), pupil=(1.1, 1.1), gaze=(8, -6), feel="back", stalks=((-.10, -.20, 1), (.26, -.20, 1)))), (we + .1, dict(face="hope", mouth=.12)), (fo, dict(lean=(-7, 0, 0), stalks="back", face="calm", curve=.4)),
           (fo + .22, dict(lean=(3, 0, 0), stalks=((-.12, -.10, 1), (.12, -.10, 1)), face="proud", gaze=(10, -10), head=(4, 6, 6))), (fo + .50, dict(squash=-.05, hands=dict(R=((.070, -.110, .170), (-.95, .1, 0), "thumb", (.0, -1, .1))))), (fo + .60, dict(face="proud", curve=1.0, blush=.5, squash=.07, turn=18, gaze=(2, 0), head=(-6, -9, 0), feel="up", hands=dict(R=((.112, -.120, .262), (-.95, .2, 0), "thumb", (-.15, -1, .1))), loc=(-.005, -.095, .0)))], T)
    sw = lambda t, ph=0: beat(t) * math.sin(2 * PI * 5.2 * t + ph); wobble(c, "lean", lambda t: V(-15 * sw(t, .5), 5 * sw(t, .2), 0)); wobble(c, "head", lambda t: V(-15 * sw(t - .035, .5), 7 * sw(t, 1.2), 0)); wobble(c, "loc", lambda t: V(-.014 * sw(t, .3), .012 * sw(t, .3), 0))
    for q in "LR": wobble(c, "stalk" + q, lambda t, q=q: V(.55 * sw(t - .06, .3 + (q == "L") * 1.3), .50 * sw(t - .07), 0))
    c.simulate(); memo = {}
    def grip_(q, l):   # the front of his shirt, wherever he is thrown
        def f(t):
            R, U, _, _ = c.body_at(t); M = np.array(R @ U); return M[:3, :3] @ (V(l) - V(0, 0, .10)) + M[:3, 3], M[:3, :3] @ V(0, 1, -.1), M[:3, :3] @ V(-.55, .25, .55)
        return f
    p.grip = dict(L=grip_("L", (.012, -.112, .168)), R=grip_("R", (.092, -.070, .185)))
    return dict(act=[c, p, Fountain(p, fu + .05, fo + 1.0, 46, v=1.0)], cam=frame_([(0, .005, .255, .58, -4, 5, 2.0), (.12, -.010, .262, .555, -6, 6, -2.0), (fu, .005, .262, .50, -3, 6, 1.5), (fo, .010, .270, .56, 0, 7, 0), (fo + .40, .012, .268, .585, 0, 7, -1.0), (T, -.006, .275, .610, 0, 7, -2.0)]), focus=lambda t: (.05, -.10, .27), fstop=4.5, hand=1.6)


# ---------------------------------------------------------------- the kitchen
PX, PY = .150, .66
def x60(T):   # from behind him. Both eyes let go of Yvonne and turn to the pot; the pot answers
    st = kitchen("stove"); lk, po = says(60, 1), says(60, 4); boil = lambda t: .55 + .75 * float(sm((t - po + .02) / .10)) * math.exp(-max(t - po - .1, 0) * 1.2); s = Stove((PX, PY), lambda t: .8 + .9 * float(sm((t - po) / .08))); pt = Pot((PX, PY, .105), .23, .30, boil); c = whole(CraigRig((-.095, -.13, 0), seed=1))
    c.act([(0, dict(face="calm", turn=-118, claws=LOW, feel="rest", stalks=((-.20, -.30, 1), (.20, -.30, 1)), head=(-3, 4, 0), gaze=(0, 8), curve=.5)), (lk - .06, dict(squash=-.05, stalks=((-.10, -.50, .9), (.30, -.50, .9)))), (lk, dict(squash=.05, turn=-196, stalks=((-.30, -.55, .80), (.30, -.55, .80)), reach=1.22, head=(6, 0, 0), feel="up")), (po, dict(squash=-.05, head=(-4, 0, 0), reach=1.0, stalks=((-.34, .15, .9), (.34, .15, .9)), feel="back", loc=(0, -.022, 0)))], T)
    area((-.9, -.9, 1.1), (-.05, -.1, .35), 20, .4, "#a8ccff"); area((.9, .2, .7), (-.05, -.15, .35), 24, .3, "#ffa04a"); area((PX - .75, PY - 1.0, .95), (PX, PY, .22), 26, .35, "#ffd2a0"); area((.1, -1.0, .8), (0, -.1, 0), 8, .6, "#ffe0c0")
    return dict(act=[s, pt, c], cam=frame_([(0, -.035, .270, .60, 3, 13, 1.5), (lk, -.005, .272, .575, 2, 12, .5), (T, .040, .275, .530, 0, 10, -1.5)]), focus=lambda t: (lerp(-.05, PX, float(sm((t - lk + .1) / .30))), lerp(-.2, PY - .23, float(sm((t - lk + .1) / .30))), .35), fstop=4)


def potlook(c):   # the pot in both eyes: a real pot behind us that only the wet of his eyes can see
    have = set(bpy.data.objects); st = mat("#aeb8c4", .4, metal=.0, emit=.10); r, H = .30, .52; P = empty((0, -.54, .27), (-.24, 0, 0), size=.95); lathe([(1e-3, 0), (r * .94, 0), (r, .03), (r, H), (r * 1.10, H + .010), (r * 1.10, H + .026), (r * .95, H + .026), (r * .94, .05), (1e-3, .04)], st, (0, 0, -.18), parent=P); cyl(r * .94, .004, mat("#e8953a", .1, coat=1, emit=1.6), (0, 0, -.18 + H * .96), parent=P); [lathe([(r * 1.0, 0), (r * 1.03, .012), (r * 1.0, .024)], mat("#20242a", .4), (0, 0, -.18 + H * k), parent=P) for k in (.10, .62)]
    for q in (-1, 1): Clay("#c3c9d0").add(path([V(q * r * .98, 0, H * .90 - .18), V(q * r * 1.55, 0, H * .90 - .18), V(q * r * 1.55, 0, H * .48 - .18), V(q * r * .98, 0, H * .48 - .18)], .038, .01)).mesh(mat("#dfe3e8", .35, metal=.2, emit=.22), .006, P)
    F = [lathe([(1e-4, -.2), (.8, .1), (1, .4), (.62, 1.1), (1e-4, 2.4)], glowing("#6fb8ff", 3), (.045 * i - .20, -.02, -.235), parent=P, n=10) for i in range(10)]
    for x, z in ((-.7, .9), (.7, .9)): spot(V(x, .05, z), (0, -.50, .30), 50, 20, "#ffd9a0", .5, .08).visible_glossy = False
    for o in bpy.data.objects:
        if o not in have and o.type == "MESH": o.visible_camera = o.visible_shadow = o.visible_diffuse = False
    N = Nodes("wet"); k = N.n("Value"); fr = N.n("LayerWeight", {"Blend": .35}).outputs["Facing"]; m = N.done(N.n("MixShader", {0: N.math("MULTIPLY", k.outputs[0], N.n("MapRange", {0: fr, 3: .50, 4: .70}).outputs[0]), 1: N.n("BsdfTransparent").outputs[0], 2: N.n("BsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .02}).outputs[0]})); W = {q: ball(.0296, m, parent=c.he, n=64) for q in "LR"}
    for o in W.values(): o.visible_shadow = False
    def f(c_, t):
        k.outputs[0].default_value = c.shine(t); [setattr(o, "scale", (.032, .032, .045 * (1 + .4 * drift(t, 500 + i, 1, 3)))) for i, o in enumerate(F)]
        for q, o in W.items(): o.matrix_basis = Matrix.LocRotScale(c.eye[q][0].matrix_basis.translation, None, (.0296,) * 3)
    c.after.append(f)
def x61(T):   # 61 and 62 in one take. The smile goes, the eyes go, everything goes. A breath with nothing in it. Then the best idea of his life
    kitchen("pass"); c = CraigRig((0, 0, 0), seed=1); fi, ge, it = says(61, 2), says(61, 3), says(61, 4); u = VO.length(61); hi = u + says(62, 1); C1 = dict(claws=LOW)
    c.shine = lambda t: float(1 - sm((t - u + .04) / .12)); potlook(c)
    lamp = area((-.55, -1.1, .80), (0, 0, .42), 19, .35, "#ffe0b8"); lamp.visible_glossy = False; area((.7, .5, .8), (0, 0, .4), 16, .3, "#ff9a3c"); area((-.7, .5, .7), (0, 0, .4), 10, .3, "#5fd0d8"); area((.2, -.7, .8), (0, 0, 0), 5, .5, "#ffd0a0").visible_glossy = False; area((.5, -.9, .3), (0, 0, .4), 2.5, .4, "#9fc0ff").visible_glossy = False
    clasp = CraigRig.P["hands"]; tremble = lambda t: float(sm((t - it) / .2) * (1 - sm((t - u + .12) / .1)))
    c.act([(0, dict(face="proud", lids=(88, -88), pupil=(1.7, 1.9), gaze=(0, 0), feel="rest", stalks=((-.14, -.10, 1), (.14, -.10, 1)), reach=1.12, head=(-3, 5, 0), hands=clasp, **C1)), (fi - .12, dict(head=(2, -6, 0), curve=.45, wide=1.0)), (fi + .10, dict(curve=.05, wide=.85, head=(0, 3, 0), stalks=((-.22, -.14, .97), (.22, -.14, .97)), feel=("rest", "droop"))),
           (ge, dict(curve=-.35, wide=.80, roll=(14, 14), stalks=((-.42, -.30, .80), (.42, -.30, .80)), reach=1.0, head=(5, -3, 0), feel="droop")), (it, dict(curve=-.85, wide=.90, roll=(26, 26), stalks=((-.72, -.45, .36), (.72, -.45, .36)), reach=.90, squash=-.05, head=(10, 0, 0), lean=(5, 0, 0), claws=dict(L=((-.150, -.050, .150), (-.60, -.30, -.6)), R=((.150, -.050, .140), (.60, -.30, -.6))))),
           (it + .42, dict(squash=.03, head=(3, 4, 0), mouth=.12)), (it + .60, dict(squash=-.055, head=(12, -3, 0), mouth=0)), (u - .10, dict(squash=-.075)),
           (u, dict(squash=.13, face="calm", lids=(88, -88), roll=(0, 0), pupil=(.8, .8), curve=0, wide=.62, mouth=.22, reach=1.42, stalks=((-.09, .02, 1), (.09, .02, 1)), head=(-5, 0, 0), lean=(0, 0, 0), feel="stiff", loc=(0, 0, .022), claws=LOW)), (hi - .10, dict(squash=-.04, reach=1.0, loc=(0, 0, 0))),
           (hi, dict(face="joy", mouth=1.05, curve=.55, pupil=(1.6, 1.6), lids=(88, -88), blush=1.1, squash=.10, reach=1.20, loc=(0, -.01, .075), head=(-10, 7, 0), stalks=((-.26, -.06, 1), (.26, -.06, 1)), feel="up", claws=UPC, hands=dict(L=((-.075, -.110, .235), (.2, -1, 0), "open", (-.4, -.1, 1)), R=((.075, -.110, .235), (-.2, -1, 0), "open", (.4, -.1, 1))))),
           (hi + .20, dict(loc=(0, 0, 0), squash=-.07, head=(-6, -9, 0), lean=(0, -7, 0))), (hi + .40, dict(loc=(0, 0, .035), squash=.07, head=(-9, 8, 0), lean=(0, 7, 0))), (hi + .60, dict(loc=(0, 0, 0), squash=-.03, face="proud", curve=1.0, wide=1.28, lids=(88, -88), pupil=(1.35, 1.35), head=(-9, -7, 0), lean=(0, -5, 0))), (hi + .80, dict(squash=.03, head=(-11, 5, 0), lean=(0, 4, 0)))], T)
    wobble(c, "curve", lambda t: V([.13 * tremble(t) * math.sin(2 * PI * 9 * t)])); wobble(c, "skew", lambda t: V([.10 * tremble(t) * math.sin(2 * PI * 6.7 * t)])); c.blink_at = (fi - .03, it + .50)
    return dict(act=[c], cam=frame_([(0, 0, .378, .440, 0, 2, 0), (it, 0, .372, .395, 0, 1, 1.0), (u - .02, 0, .366, .365, 0, 1, 1.6), (u + .10, 0, .385, .47, 0, 2, -1.0), (hi + .10, 0, .392, .515, 0, 0, -1.5), (T, 0, .388, .455, 0, 1, 1.0)], 62), focus=(0, -.07, .42), fstop=4)
SHOTS = dict(x45=x45, x46=x46, x60=x60, x61=x61)
