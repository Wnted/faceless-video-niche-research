"""Craig part one, first proof of team B: the potato says it (45, 46) and Craig understands it his way (60, 61 and 62 without a cut).
  python src/series_film.py b --out OUT --samples 8 --blur .35"""
from series_office import *
from series_breakdown import *
from series_kitchen import *
from series_tools import camera_path, cast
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


# ---------------------------------------------------------------- the office at night (team C built it; 47 goes on where 46 stops)
PZ, CX, PX_ = 1.06, -.165, .115
LAP = dict(L=((-.040, -.128, .060), (.6, .7, .1), "hold", (.6, -.2, .1)), R=((.040, -.128, .060), (-.6, .7, .1), "hold", (-.6, -.2, .1)))
WORRY = dict(L=((-.030, -.140, .085), (.6, .7, .1), "hold", (.55, -.1, .5)), R=((.030, -.140, .080), (-.6, .7, .1), "hold", (-.55, -.1, .5)))
def two(): return cast("craig", lambda: CraigRig((CX, 0, SEAT), seed=1, hands=dict(L="relax", R="relax"))), cast("potato", lambda: PotatoRig((PX_, 0, 0), seed=3, size=PZ))


def x45(T):   # his face, alone with it for four years. It shakes, it swells, it is about to come out. Behind him Craig has a lovely evening
    A = office(); c, p = two(); sit(c, 1.3, 1.2); s0 = says(45, 2); fist = dict(L=((-.070, -.135, .058), (.9, .3, 0), "fist", (.35, -.1, .8)), R=((.070, -.135, .058), (-.9, .3, 0), "fist", (-.35, -.1, .8)))
    p.act([(-.5, dict(face="dread", hands=LAP, turn=-10, gaze=(4, -6), lean=(6, 0, 0))), (-.02, dict(turn=2, gaze=(0, 2), lean=(0, 3, 0))), (.18, dict(gaze=(-24, 4), turn=-9, lean=(2, -5, 0))), (.36, dict(gaze=(0, 0), turn=3, lean=(-3, 4, 0), lids=((82, -74), (82, -74)))),
           (s0, dict(face="burst", squash=.12, turn=4, lean=(-11, 0, 0), hands=fist, perk=.8, loc=(0, 0, .01))), (s0 + .22, dict(squash=.18, lean=(-15, 3, 0), perk=1.2))], T)
    q = lambda t: .25 + .35 * float(sm((t - .3) / .2)) + .55 * float(sm((t - s0) / .1)); wobble(p, "lean", lambda t: V(1.3 * math.sin(2 * PI * 12.1 * t), 2.0 * math.sin(2 * PI * 10.3 * t + 1), 0) * q(t)); p.B["twitch"][:, 0] = [q(i / HZ - .6) for i in range(len(p.B["twitch"]))]; on = lambda t: float(sm((t - s0 - .04) / .08)); wobble(p, "lidR", lambda t: V(16, -11) * on(t) * math.sin(2 * PI * 7.5 * t)); wobble(p, "skew", lambda t: V([.22 * on(t) * math.sin(2 * PI * 5.5 * t)])); p.simulate(); wet(p, lambda t: .35 + .7 * float(sm(t / T)))
    c.act([(-.5, dict(face="proud", turn=10, claws=LOW, gaze=(-4, 14), feel="up", lean=(0, 7, 0), head=(-6, 8, 0))), (.0, dict(lean=(0, -8, 0), head=(-6, -9, 0), stalks=((-.30, -.02, 1), (.04, -.02, 1)))), (.42, dict(lean=(0, 8, 0), head=(-7, 9, 0), stalks=((-.04, -.02, 1), (.30, -.02, 1)))), (.82, dict(lean=(0, -8, 0), head=(-7, -9, 0)))], T)
    return dict(act=[c, p, *A], cam=camera_path([(-.4, dict(p=(.085, -.05, .205), w=.44, u=.60, v=.44, az=-15, el=2, roll=-3)), (.05, dict(w=.37, az=-6)), (s0 - .06, dict(w=.285, az=7, el=0, roll=3, u=.53, p=(.105, -.06, .215)))], T, 1.3, .9, ((s0, .010),)), focus=(PX_, -.10, .22), fstop=4.5)


def x46(T):   # he grabs him, shakes him with every word, falls apart. Craig: thumb up
    A = office(); c, p = two(); sit(c, 1.0, 1.2); a = [says(46, i) for i in range(4)]; we, fu, fo = a[1], a[2], a[3]; W = VO.words(46)
    up_ = dict(L=((-.150, -.060, .225), (.4, -.9, .1), "open", (-.4, 0, 1)), R=((.150, -.060, .225), (-.4, -.9, .1), "open", (.4, 0, 1))); tem = dict(L=((-.128, -.075, .165), (.8, .55, 0), "relax", (.12, -.1, 1)), R=((.128, -.075, .165), (-.8, .55, 0), "relax", (-.12, -.1, 1)))
    p.act([(-.5, dict(face="burst", turn=8, hands=up_, squash=.14, lean=(-12, 6, 0), perk=1)), (-.03, dict(face="shout", turn=-32, squash=.0, lean=(8, -6, 0), loc=(-.062, -.03, 0), gaze=(-22, 14), curlL=V(CURL["hold"]), curlR=V(CURL["hold"]), perk=.2)),
           (we - .12, dict(lean=(-7, 0, 0), squash=.11, loc=(-.035, -.03, 0), turn=-20)), (we, dict(lean=(11, -5, 0), squash=-.04, loc=(-.068, -.03, 0), turn=-36)), (fu - .08, dict(squash=.15, lean=(-13, 4, 0), brow=(.018, 34, .018, 34), turn=-16)), (fu, dict(lean=(15, -6, 0), squash=-.05, loc=(-.076, -.03, 0), turn=-38, brow=(.006, 36, .006, 36))),
           (fo - .08, dict(hands=up_, turn=-8, squash=.17, lean=(-14, 0, 0), loc=(-.005, 0, .012), lids=((88, -88), (88, -88)), gaze=(0, 8), perk=1.2)), (fo + .28, dict(face="sob", squash=-.10, lean=(14, 5, 0), turn=-4, hands=tem, loc=(0, 0, 0), gaze=(-4, -6), perk=-.6)), (fo + .46, dict(squash=.02, lean=(5, -7, 0), mouth=.55)), (fo + .60, dict(squash=-.11, lean=(14, 5, 0), mouth=.95, hands=WORRY)),
           (fo + .80, dict(face="plead", mouth=.42, wide=.85, squash=.05, gaze=(-24, 16), turn=-24, lean=(2, -3, 0), perk=0))], T)
    ON = lambda t: float(sm((t - .04) / .09) * (1 - sm((t - fo + .08) / .09))); beat = lambda t: ON(t) * sum(q * math.exp(-max(t - b, 0) * 3.0) * (t > b) for b, q in ((.06, .8), (we, .8), (fu, 1.25), (fu + .24, 1.0))); sw = lambda t, ph=0: beat(t) * math.sin(2 * PI * 5.2 * t + ph)
    wobble(p, "lean", lambda t: V(7 * sw(t), 0, 0)); wobble(p, "loc", lambda t: V(-.010 * sw(t), 0, 0)); p.say(W, VO.start(46), amp=2.0, nod=.6)
    c.act([(-.5, dict(face="proud", turn=10, claws=LOW, gaze=(4, 10), feel="up", lean=(0, 6, 0))), (.06, dict(turn=34, face="calm", curve=.6, lids=(86, -86), pupil=(1.15, 1.15), gaze=(10, -8), feel="back", stalks=((-.10, -.20, 1), (.26, -.20, 1)))), (we + .1, dict(face="hope", mouth=.12)), (fo, dict(lean=(-8, 0, 0), face="calm", curve=.5, stalks=((-.35, .5, .8), (.35, .5, .8)))),
           (fo + .20, dict(lean=(4, 4, 0), stalks=((-.02, -.20, 1), (.30, -.20, 1)), face="proud", gaze=(14, -12), head=(5, 8, 6), turn=20)), (fo + .40, dict(squash=-.07, hands=dict(R=((.050, -.130, .150), (-.95, .1, 0), "thumb", (.0, -1, .1))))), (fo + .52, dict(face="proud", curve=1.0, blush=.5, squash=.08, turn=6, gaze=(2, 0), lean=(0, -5, 0), head=(-6, -10, 0), feel="up", claws=dict(R=((.120, .060, .110), (.3, .5, .6))), hands=dict(R=((.092, -.165, .292), (-.95, .2, 0), "thumb", (-.10, -1, .1))))), (fo + .80, dict(head=(-6, 8, 0), lean=(0, 4, 0)))], T)
    wobble(c, "lean", lambda t: V(-15 * sw(t, .5), 5 * sw(t, .2), 0)); wobble(c, "head", lambda t: V(-15 * sw(t - .035, .5), 7 * sw(t, 1.2), 0)); wobble(c, "loc", lambda t: V(-.014 * sw(t, .3), .012 * sw(t, .3), 0))
    for q in "LR": wobble(c, "stalk" + q, lambda t, q=q: V(.55 * sw(t - .06, .3 + (q == "L") * 1.3), .50 * sw(t - .07), 0))
    c.simulate()
    def shirt(l):   # the front of his shirt, wherever he is thrown
        def f(t): R, U, _, _ = c.body_at(t); M = np.array(R @ U); return M[:3, :3] @ (V(l) - V(0, 0, .10)) + M[:3, 3], M[:3, :3] @ V(-.3, 1, -.1), M[:3, :3] @ V(-.75, .15, .45)
        return f
    grab(p, "L", shirt((.030, -.120, .170)), ON); grab(p, "R", shirt((.098, -.070, .190)), ON); wet(p, lambda t: 1.1 - .5 * float(sm((t - fo - .6) / .3)))
    return dict(act=[c, p, *A, Fountain(p, fu + .05, fo + .95, 46, v=.95)], cam=camera_path([(-.5, dict(p=(-.02, -.05, .215), w=.42, u=.52, v=.42, az=-14, el=3, roll=-3)), (.05, dict(w=.44, az=8, roll=3)), (we, dict(az=-6, roll=-3, w=.42)), (fu - .05, dict(w=.36, az=10, roll=4, p=(-.015, -.06, .222))), (fo - .05, dict(w=.48, az=-8, roll=-3, p=(.066, -.03, .205))), (fo + .36, dict(w=.44, az=6, roll=2, p=(.054, -.05, .220)))], T, 1.3, .9, ((.05, .014), (we, .010), (fu, .020), (fo, .012))), focus=lambda t: (0, -.10, .22), fstop=5, hand=1.4)


# ---------------------------------------------------------------- the kitchen
PX, PY = .150, .66
def x60(T):   # from behind him. Both eyes let go of Yvonne and turn to the pot; the pot answers
    st = kitchen("stove"); lk, po = says(60, 1), says(60, 4); boil = lambda t: .55 + .75 * float(sm((t - po + .02) / .10)) * math.exp(-max(t - po - .1, 0) * 1.2); s = Stove((PX, PY), lambda t: .8 + .9 * float(sm((t - po) / .08))); pt = Pot((PX, PY, .105), .23, .30, boil); c = CraigRig((-.095, -.13, 0), seed=1)
    c.act([(-.5, dict(face="calm", turn=-88, claws=LOW, feel="rest", stalks=((-.34, -.30, 1), (.06, -.30, 1)), head=(-3, 14, 0), lean=(0, 8, 0), gaze=(0, 8), curve=.5)), (-.02, dict(turn=-122, head=(5, -12, 0), lean=(0, -8, 0), squash=.05, feel="up", stalks=((-.06, -.30, 1), (.34, -.30, 1)))), (.20, dict(turn=-108, head=(-6, 9, 0), lean=(0, 6, 0), squash=-.05, feel="rest", stalks=((-.30, -.20, 1), (.10, -.20, 1)))), (lk - .06, dict(squash=-.05, stalks=((-.10, -.50, .9), (.30, -.50, .9)))), (lk, dict(squash=.05, lean=(0, 0, 0), turn=-196, stalks=((-.30, -.55, .80), (.30, -.55, .80)), reach=1.22, head=(6, 0, 0), feel="up")), (po, dict(squash=-.05, head=(-4, 0, 0), reach=1.0, stalks=((-.34, .15, .9), (.34, .15, .9)), feel="back", loc=(0, -.022, 0)))], T)
    area((-.9, -.9, 1.1), (-.05, -.1, .35), 20, .4, "#a8ccff"); area((.9, .2, .7), (-.05, -.15, .35), 24, .3, "#ffa04a"); area((PX - .75, PY - 1.0, .95), (PX, PY, .22), 26, .35, "#ffd2a0"); area((.1, -1.0, .8), (0, -.1, 0), 8, .6, "#ffe0c0")
    return dict(act=[s, pt, c], cam=frame_([(0, -.045, .272, .58, 13, 14, 3), (lk, -.010, .274, .56, 6, 12, 1), (po, .020, .278, .53, -2, 10, -1.5), (po + .12, .028, .278, .56, -3, 10, -2), (T, .050, .282, .50, -5, 8, -3.5)]), focus=lambda t: (lerp(-.05, PX, float(sm((t - lk + .1) / .30))), lerp(-.2, PY - .23, float(sm((t - lk + .1) / .30))), .35), fstop=4)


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
    kitchen("pass", .34, 1.9); area((-.5, .75, .75), (-.5, 1.75, .62), 34, .5, "#ff9d4a").visible_glossy = False; area((.8, .75, .9), (.9, 1.75, .6), 26, .5, "#48d2c4").visible_glossy = False; c = CraigRig((0, 0, 0), seed=1); fi, ge, it = says(61, 2), says(61, 3), says(61, 4); u = VO.length(61); hi = u + says(62, 1); C1 = dict(claws=LOW)
    c.shine = lambda t: float((1 - .80 * sm((t - ge - .10) / .30)) * (1 - sm((t - u + .04) / .12))); potlook(c)
    lamp = area((-.55, -1.1, .80), (0, 0, .42), 19, .35, "#ffe0b8"); lamp.visible_glossy = False; area((.7, .5, .8), (0, 0, .4), 16, .3, "#ff9a3c"); area((-.7, .5, .7), (0, 0, .4), 10, .3, "#5fd0d8"); area((.2, -.7, .8), (0, 0, 0), 5, .5, "#ffd0a0").visible_glossy = False; area((.5, -.9, .3), (0, 0, .4), 2.5, .4, "#9fc0ff").visible_glossy = False
    clasp = CraigRig.P["hands"]; tremble = lambda t: float(sm((t - it) / .2) * (1 - sm((t - u + .12) / .1)))
    c.act([(0, dict(face="proud", lids=(88, -88), pupil=(1.7, 1.9), gaze=(0, 0), feel="rest", stalks=((-.14, -.10, 1), (.14, -.10, 1)), reach=1.12, head=(-3, 5, 0), hands=clasp, **C1)), (fi - .12, dict(head=(2, -6, 0), curve=.45, wide=1.0)), (fi + .10, dict(curve=.05, wide=.85, head=(0, 3, 0), stalks=((-.22, -.14, .97), (.22, -.14, .97)), feel=("rest", "droop"))),
           (ge, dict(curve=-.35, wide=.80, roll=(14, 14), stalks=((-.42, -.30, .80), (.42, -.30, .80)), reach=1.0, head=(5, -3, 0), feel="droop")), (it, dict(curve=-.85, wide=.90, roll=(26, 26), stalks=((-.72, -.45, .36), (.72, -.45, .36)), reach=.90, squash=-.05, head=(10, 0, 0), lean=(5, 0, 0), claws=dict(L=((-.150, -.050, .150), (-.60, -.30, -.6)), R=((.150, -.050, .140), (.60, -.30, -.6))))),
           (it + .42, dict(squash=.03, head=(3, 4, 0), mouth=.12)), (it + .60, dict(squash=-.055, head=(12, -3, 0), mouth=0)), (u - .10, dict(squash=-.075)),
           (u, dict(squash=.13, face="calm", lids=(88, -88), roll=(0, 0), pupil=(.8, .8), curve=0, wide=.62, mouth=.22, reach=1.42, stalks=((-.09, .02, 1), (.09, .02, 1)), head=(-5, 0, 0), lean=(0, 0, 0), feel="stiff", loc=(0, 0, .022), claws=LOW)), (hi - .10, dict(squash=-.04, reach=1.0, loc=(0, 0, 0))),
           (hi, dict(face="joy", mouth=1.05, curve=.55, pupil=(1.6, 1.6), lids=(88, -88), blush=1.1, squash=.10, reach=1.20, loc=(0, -.01, .075), head=(-10, 7, 0), stalks=((-.26, -.06, 1), (.26, -.06, 1)), feel="up", claws=UPC, hands=dict(L=((-.075, -.110, .235), (.2, -1, 0), "open", (-.4, -.1, 1)), R=((.075, -.110, .235), (-.2, -1, 0), "open", (.4, -.1, 1))))),
           (hi + .20, dict(loc=(0, 0, 0), squash=-.07, head=(-6, -9, 0), lean=(0, -7, 0))), (hi + .40, dict(loc=(0, 0, .035), squash=.07, head=(-9, 8, 0), lean=(0, 7, 0))), (hi + .60, dict(loc=(0, 0, 0), squash=-.03, face="proud", curve=1.0, wide=1.28, lids=(88, -88), pupil=(1.35, 1.35), head=(-9, -7, 0), lean=(0, -5, 0))), (hi + .80, dict(squash=.03, head=(-11, 5, 0), lean=(0, 4, 0)))], T)
    wobble(c, "curve", lambda t: V([.13 * tremble(t) * math.sin(2 * PI * 9 * t)])); wobble(c, "skew", lambda t: V([.10 * tremble(t) * math.sin(2 * PI * 6.7 * t)])); c.blink_at = (fi - .03, it + .50)
    return dict(act=[c], cam=frame_([(0, 0, .378, .420, -9, 3, -2), (ge, 0, .374, .395, 4, 1, 1.5), (it + .25, -.004, .368, .392, 7, 0, 3), (u - .02, -.003, .364, .378, 5, 0, 3.5), (u + .10, 0, .388, .440, -4, 2, -2.5), (hi - .02, 0, .390, .470, -7, 1, -3), (hi + .22, 0, .392, .500, 6, -1, 2.5), (hi + .55, 0, .392, .450, -5, 0, -2.5), (T, 0, .392, .415, 5, 1, 1.5)], 62), focus=(0, -.07, .42), fstop=4)
SHOTS = dict(x45=x45, x46=x46, x60=x60, x61=x61)
