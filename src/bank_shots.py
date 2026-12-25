"""The shots of the bank story and the renderer.
  python src/bank_shots.py --words work/words.json --plan                         list of shots with times
  python src/bank_shots.py --words work/words.json --out frames --frames 3::20    every 20th frame from the 3rd
  python src/bank_shots.py --words work/words.json --out look --look 2 --scale .3 --samples 12 [--only a,b]   small pictures of every shot
A shot is a function that builds its set once and returns up(q, t): q runs from 0 to 1 over the shot, t in seconds."""
import argparse, json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import bmesh   # comes with bpy, so after it
import numpy as np
from mathutils import Vector
from bank_props import *
from bank_people import FACES

FPS = 30
cl = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ez(x): x = cl(x); return x * x * (3 - 2 * x)
def ph(q, a, b): return ez((q - a) / (b - a))
def lin(q, a, b): return cl((q - a) / (b - a))
def mix(a, b, x): return tuple(p + (r - p) * x for p, r in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * x
def fmix(a, b, x): a, b = (FACES[k] if isinstance(k, str) else k for k in (a, b)); return {k: a.get(k, 0) * (1 - x) + b.get(k, 0) * x for k in {*a, *b}}
def hit(q, at, n=.06): return max(0.0, 1 - abs(q - at) / n) if q >= at else 0.0   # shake after a blow
def drop(q, at, h, fall=.12):   # height of a thing that lands at `at`
    return h * (1 - (cl((q - at + fall) / fall)) ** 2) if q < at else h * .06 * max(0, math.sin((q - at) * 28)) * math.exp(-(q - at) * 16)
SIT = {"upperleg01.L": (-86, 4, 0), "upperleg01.R": (-86, -4, 0), "lowerleg01.L": (84, 0, 0), "lowerleg01.R": (84, 0, 0)}
def body(t, lean=0, nod=0, turn=0, tilt=0, sit=False, twist=0, ph_=0):
    b = .6 * math.sin(t * 1.9 + ph_); return {**(SIT if sit else {}), "spine03": (lean * .5 + b * .3, twist * .5, 0), "spine02": (lean * .5, twist * .5, 0), "neck01": (nod * .3, turn * .35, tilt * .3), "head": (nod * .7 + .5 * math.sin(t * 1.3 + ph_), turn * .65, tilt * .7)}
def blink(face, t, at=(1.1,), d=.07):
    k = max((max(0, 1 - abs(t - a) / d) for a in at), default=0); return {**face, "eye-left-closure": max(face.get("eye-left-closure", 0), k), "eye-right-closure": max(face.get("eye-right-closure", 0), k)}
DOWN = dict(dir=(0, -1, -.1), palm=(0, 0, -1))
def rest(sd, x=.2, y=-.42, z=.80, **k): s = 1 if sd == "L" else -1; return {**dict(to=(s * x, y, z), pole=(s * .55, .1, .6), dir=(-s * .35, -1, -.12), palm=(0, 0, -1), curl=.25), **k}
def cam(lens=50): return camera(lens)
def dim(c="#0b111d", s=.5): world(c, s)
SZ = -.47   # a seated figure is this much lower

def grip(f, w, arm, other=None, sd="R", pose=None, face=None, gaze=(0, 0), tips=("finger1-3", "finger2-3", "finger3-3"), n=4):
    """Pose the figure so that the tips of thumb and fingers close round the point w of the room."""
    M, h = f._m(), Vector(arm["to"]); o = "L" if sd == "R" else "R"; t_ = [f"{x}.{sd}" for x in tips]; th, rest_ = t_[0], t_[1:]
    for i in range(n):
        a = {sd: {**arm, "to": tuple(h)}}
        if other: a[o] = other
        f.p.solve(pose, a) if i < n - 1 else f.pose(pose, a, face, gaze)
        if i < n - 1: r, q_ = f.p.solve(pose, a); f.p.R, f.p.P = r, q_; m = (Vector(f.p.tip(th)) + sum((Vector(f.p.tip(x)) for x in rest_), Vector()) / len(rest_)) / 2; h += Vector(f.L(w)) - m
    return M @ h
FIST = dict(to=(0, -.5, 1.2), pole=(-.6, .1, 1.3), dir=(.05, -.86, -.50), palm=(.10, -.42, -.90), curl=[.55, .64, .66, .64, .56], thumb=.8)   # a hand round a knob
FOLDER = lambda c="#7c6a45": box(.24, .012, .32, mat(c, .8), bev=.002)
S = {}
CUR = {"q": []}   # the shot being drawn; W(i, x) = the moment its word i is said
def W(i, x=.4): return CUR["q"][i] if i < len(CUR["q"]) else x
def shot(f): S[f.__name__] = f; return f


# ---------------------------------------------------------------- his flat
def desk(lamp_on=True, glow="#8fb8e6", mon=True, kb=True):
    flat(); dim("#0d1420", .35); mo = mon and monitor(loc=(.17, -.84, .76), rot=PI + .12, glow=glow, s=3.2)
    if lamp_on: lamp(loc=(.56, -.52, .76), at=(-.55, -.05, 0), power=22)
    kb and keyboard(loc=(0, -.55, .762)); mug(loc=(-.42, -.50, .76)); stack(None, (-.62, -.78, .76), 9, 3); area((-1.1, .3, 2.1), (0, 0, 1.2), 14, .8, "#5f8fe0"); area((.1, -.80, 1.12), (0, 0, 1.15), 3.4, .34, "#a9ccff"); return mo

@shot
def rewrite():
    """The first picture: 45% is struck out and 0% lands in its place. Works without sound."""
    dim("#141a20", .45); box(3, 3, .04, wood("#3b2314", .35), (0, 0, -.021), bev=0); d = contract(); z = .0012; r = ink("#c3130b"); k = ink(); e = empty((0, 0, 0)); box(.200, .092, .0004, paper("#e2dccb"), (0, .012, z - .0006), parent=e, bev=0)
    text("INTEREST PER YEAR", .0125, k, (0, .046, z), parent=e, f=SANS); a = text("45%", .064, ink("#3b3d43"), (0, .004, z), parent=e, f=BLACK); st = box(.170, .0075, .0004, r, (0, .004, z + .0004), (0, 0, .07), parent=e, bev=0); b = text("0%", .078, r, (0, .003, z), parent=e, f=BLACK)
    area((-.35, .25, .30), (0, 0, 0), 4.6, .16, "#ffd9a2"); area((.4, -.1, .4), (0, 0, 0), 2.6, .3, "#8fb0f0"); c = cam(60)
    def up(q, t):
        x = .30 + .70 * lin(t, 0, .16); on = t >= .36; st.hide_render = a.hide_render = on; st.scale = (x, 1, 1); st.location.x = -.085 * (1 - x); b.hide_render = not on; g = lin(t, .36, .46); b.location.z = z + .10 * (1 - g) ** 2; sh = max(0, 1 - abs(t - .47) / .16) if t > .44 else 0
        aim(c, mix((-.035, -.250, .285), (.012, -.205, .262), ez(q)), (.0 + .002 * sh * math.sin(t * 95), .008 + .002 * sh * math.sin(t * 70), 0), roll=mix(-7, 2, ez(q)), fstop=9, focus=(0, .005, 0))
    return up

@shot
def signed():
    """The stamp comes down with a fist round it and leaves BANK on the paper."""
    dim("#1b2222", .5); box(3, 3, .04, wood("#3b2314", .35), (0, 0, -.021), bev=0); contract(rows=[("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")], signed=1)
    st = stamp(); se = seal(None, (.055, -.098, .0022), .03); f = Figure("clerk", loc=(.03, .56, -1.02), turn=0, hair=False); area((-.5, .3, .6), (0, 0, 0), 9, .4, "#ffe2b8"); area((.7, -.2, .5), (0, 0, 0), 4, .4, "#8fb7ff"); c = cam(55)
    def up(q, t):
        h0 = .36; z = .13 * (1 - lin(q, h0 - .16, h0) ** 2) if q < h0 else .075 * ph(q, h0 + .20, h0 + .52); y = .085 * ph(q, h0 + .20, h0 + .6); st.location = (.055, -.098 + y, .003 + z); se.scale = (1, 1, 1) if q >= h0 else (.001,) * 3
        grip(f, Vector((.055, -.098 + y, z + .068)), FIST, dict(to=(.5, 0, .9)), pose=body(t, 40, 10)); s = hit(q, h0, .2)
        aim(c, (-.10 + .005 * s * math.sin(t * 90), -.48, .36 + .007 * s * math.sin(t * 77)), (.035, -.070, .030), focus=(.05, -.1, .01), fstop=5.6, lens=46 + 4 * ez(q))
    return up

@shot
def hero():
    """Him: tired, unshaven, lit by an old screen, and he can't believe it either."""
    desk(); f = Figure("man", loc=(0, 0, SZ)); area((-.9, -1.1, 1.75), (0, -.1, 1.2), 11, .35, "#ffd0a0"); c = cam(80)
    def up(q, t):
        k = ph(q, .30, .55); f.pose(body(t, mix(14, 7, k), mix(12, 0, k), mix(-10, 6, k), 4 * k, True), {"L": rest("L", .14, -.46, 1.28), "R": rest("R", .14, -.46, 1.28)}, blink(fmix("focus", {"mouth-corner-puller": .30, "eyebrows-left-up": .9, "eyebrows-right-up": .35}, k), t, (.42,)), (mix(4, 12, k), mix(16, 0, k))); aim(c, mix((-.22, -1.42, 1.22), (-.14, -1.16, 1.21), ez(q)), (.0, -.12, 1.13), roll=-2, fstop=3.2, focus=(0, -.16, 1.2))
    return up

@shot
def block():
    dim("#1a2742", .55); gr = mat("#6f7480", .95, bump=.2, scale=6, var=.15); box(60, 60, .2, mat("#b4c0d2", .9, bump=.6, scale=1.2), (0, 0, -.1), bev=0); q0 = random.Random(5); d = mat("#0b0f18", .15); wm = emis("#ffb765", 3.2); bl = emis("#5e7fae", .35)
    box(16, 6, 24, gr, (0, 9, 12), bev=0); box(16, 6, 20, mat("#545a68", .95, bump=.2, scale=6), (19, 17, 10), bev=0); fr = mat("#a7abb0", .8)
    for i in range(9):
        for j in range(8):
            x, z = (i - 4) * 1.75, 1.7 + j * 2.8; lit = (i, j) == (5, 3); box(1.0, .1, 1.35, wm if lit else (bl if q0.random() < .10 else d), (x, 5.97, z), bev=0); box(1.14, .12, .08, fr, (x, 5.93, z - .72), bev=0); box(.05, .1, 1.35, fr, (x, 5.92, z), bev=0)
            if i % 3 == 1: box(1.7, .9, .08, gr, (x, 5.6, z - .85), bev=0); box(1.7, .06, .75, mat("#5a5f6b", .9, bump=.3, scale=9), (x, 5.15, z - .5), bev=0)
    for j in range(8): box(16, .04, .06, mat("#4b505c", .9), (0, 5.98, .3 + j * 2.8), bev=0)
    man = box(.32, .02, .7, mat("#07080b", .9), (1.83, 5.94, 9.95), bev=.1); hd = lathe([(0, -.13), (.09, -.09), (.12, 0), (.09, .1), (0, .13)], mat("#07080b", .9), (1.83, 5.93, 10.42)); box(1.6, .9, 1.4, mat("#30353f", .5, .3), (-3.4, 1.2, .7), bev=.25); box(1.7, 1.0, .16, mat("#c3cddd", .9), (-3.4, 1.2, 1.46), bev=.07)
    tube([(3.1, 2.2, 0), (3.1, 2.2, 5.2), (2.5, 2.0, 5.5)], .06, mat("#22252b", .5), None); spot((2.4, 2.0, 5.4), (2.2, 1.6, 0), 900, 100, "#ffb56a", r=.1); area((-12, -14, 18), (0, 6, 8), 5200, 9, "#6c8fd0"); sn = snow(700, (-6, -8, 0), (6, 5.5, 14)); c = cam(40)
    def up(q, t): sn(t); aim(c, mix((-1.6, -13.5, 3.2), (-.6, -11, 4.2), ez(q)), mix((.9, 6, 8.0), (1.35, 6, 9.2), ez(q)))
    return up

@shot
def letter():
    dim("#0c1018", .5); box(4, 4, .04, wood("#3a2416", .42), (0, 0, -.02), bev=0); mt = mat("#4a4238", 1, bump=1, scale=220); box(.70, .42, .015, mt, (0, .16, .008)); box(1.05, .06, 2.1, wood("#2f1d13", .5), (0, .46, 1.05)); box(.30, .012, .05, mat("#9a7a3a", .3, 1), (0, .424, .62)); box(.25, .02, .025, mat("#000000", 1), (0, .421, .62), bev=0); box(4, .1, .12, mat("#8d8a80", .6), (0, .47, .06), bev=.01)
    e = envelope(); f = Figure("man", loc=(.32, -.16, 0), turn=200); area((0, .3, .0), (0, -1, 0), 1.5, .8, "#ffcf95", .02); area((-1.0, -1.0, 1.4), (0, .1, 0), 60, .6, "#ffd3a0"); area((1.6, .2, 1.4), (0, 0, 0), 16, .8, "#6f9be8"); c = cam(40)
    def up(q, t):
        k = lin(q, 0, .40); z = mix(.62, .02, k * k); e.location = (.01, mix(.40, .10, ph(k, 0, .8)), z if k < 1 else .017 + .02 * max(0, math.sin((q - .4) * 26)) * math.exp(-(q - .4) * 9)); e.rotation_euler = (mix(1.0, 0, k) * (k < 1), .5 * math.sin(k * 3.14), .35 * k)
        f.pose(body(t)); aim(c, mix((-.40, -1.15, .80), (-.26, -.88, .62), ez(q)), (.05, .06, mix(.22, .09, ez(q * 1.6))), fstop=5.6, focus=(0, .1, .03))
    return up

def advert_():
    dim("#141a22", .6); flat(); e = empty((.0, -.36, .985), (math.radians(74), 0, 0)); w, h = .21, .297; sheet(w, h, mat("#b8191b", .35, coat=.5), parent=e, curl=.05); z = .012
    text("A CARD FOR YOU", .0165, mat("#f4e9d2", .5, emit=.15), (0, .118, z), parent=e, f=BLACK); text("ONLY", .017, mat("#ffd66b", .5, emit=.2), (0, .086, z), parent=e, f=BLACK); text("12.9%", .058, mat("#ffffff", .5, emit=.35), (-.007, .040, z), parent=e, f=BLACK); text("*", .04, mat("#ffd66b", .5, emit=.3), (.088, .050, z), parent=e, f=BLACK); k = card(e); k.location = (0, -.052, z + .004); k.rotation_euler = (0, 0, .14); text("* see the tiny print", .0062, mat("#f0c9bd", .6, emit=.1), (0, -.135, z), parent=e, f=SANS)
    f = Figure("man", loc=(0, 0, SZ)); area((-.6, -1.2, 1.7), (0, -.2, 1.1), 14, .5, "#ffd9b0"); area((.9, .5, 1.9), (0, 0, 1.2), 22, .5, "#6b9cf2"); c = cam(60)
    return c, lambda t, face: f.pose(body(t, 4, 12, 0, 6, True), {sd: dict(to=(s * .150, -.225, 1.40), pole=(s * .6, .1, 1.0), dir=(-s * .15, -.75, .65), palm=(-s * 1, 0, .1), curl=.45, thumb=.5) for sd, s in (("L", 1), ("R", -1))}, face, (0, 14))

@shot
def advert():
    c, hold = advert_()
    def up(q, t): hold(t, fmix("hm", "smile", ph(q, .3, .9))); aim(c, mix((.14, -1.62, 1.30), (.05, -1.32, 1.24), ez(q)), (0, -.3, 1.04), roll=mix(-3, 1, q), fstop=5, focus=(0, -.34, 1.05))
    return up

@shot
def percent():
    """Close on the number he was promised; on the last word the look drops to the line under it."""
    c, hold = advert_()
    def up(q, t):
        k = ph(q, .66, .90); hold(t, FACES["smile"]); a = mix((.05, -.99, 1.18), (.035, -.88, 1.145), ez(q / .66)); b = (.012, -.70, .985); aim(c, mix(a, b, k), mix((.008, -.355, 1.020), (.0, -.398, .858), k), roll=mix(mix(-6, -3, q), 2, k), fstop=5, focus=mix((0, -.35, 1.02), (0, -.398, .858), k), lens=mix(60, 82, k))
    return up

def glass(parent, r=.05):
    e = empty(parent=parent); b = mat("#1d1e21", .3, metal=.6); tube([(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, 6.2832, 49)], .005, mat("#b08b45", .25, 1), e); tube([(0, -r - .003, 0), (0, -r - .11, 0)], .008, b, e); return e

@shot
def tiny():
    dim("#12151c", .5); box(3, 3, .04, wood("#3b2314", .35), (0, 0, -.021), bev=0); contract(small=True); g = glass(None, .046); p = cyl(.045, .001, paper("#e6e0cf"), (0, 0, .02), parent=g, bev=0); p.location = (0, 0, -.001); m = ink(); lines = [("45%", .033, .006, ink("#a5140e"), BLACK), ("a year. good luck.", .0082, -.019, m, SERIF)]
    for s, z, y, mm, ff in lines: text(s, z, mm, (0, y, .0005), parent=g, f=ff)
    f = Figure("man", loc=(.12, -.62, -1.02), turn=180, hair=False); area((-.4, .4, .5), (0, 0, 0), 7, .3, "#ffd9a6"); area((.6, .1, .5), (0, 0, 0), 3, .4, "#7fa8ff"); c = cam(60)
    def up(q, t):
        x = ph(q, .0, .42); g.location = mix((.11, -.08, .045), (.0, .025, .045), x); s = 1 + .25 * ph(q, .45, .6); g.scale = (s, s, 1); w = Vector(g.location) + Vector((0, -.12 * s, 0)); l = f.root.matrix_world.inverted() @ w if False else Vector((-(w.x - .12), -(w.y + .62), w.z + 1.02))
        f.pose(body(t, 35, 10), {"R": dict(to=(l.x - .03, l.y + .095, l.z + .035), pole=(-.6, 0, .9), dir=(.25, -.95, -.25), palm=(.2, 0, -1), curl=.75), "L": dict(to=(.45, 0, .9))}); aim(c, mix((-.06, -.30, .44), (.0, -.16, .30), ez(q)), mix((.03, -.02, .02), (0, .022, .04), x), fstop=5.6, focus=(0, .02, .045))
    return up

@shot
def bin_():
    """What most people do: a hand drops the letter in the bin."""
    dim("#0d1118", .5); box(6, 6, .04, wood("#3a2416", .42), (0, 0, -.02), bev=0); box(6, .1, 3, mat("#4b5148", .9, bump=.12, scale=40, var=.12), (0, .55, 1.5), bev=0); box(6, .04, .12, mat("#8d8a80", .6), (0, .49, .06), bev=.01); m = mat("#565b60", .3, metal=1, bump=.05, scale=200); lathe([(0, .005), (.12, .005), (.155, .33), (.162, .335), (.155, .34), (.148, .33), (.115, .012), (0, .012)], m); [crumple(None, (.085 * math.cos(a) * r, .085 * math.sin(a) * r, z), .05, int(a * 10 + z * 100)) for a, r, z in ((0, 1, .25), (2, 1, .24), (4, 1.0, .26), (1, .3, .27), (3, .8, .19), (5.2, .9, .2))]
    e = envelope(); o2 = envelope(); o2.location = (.03, .02, .315); o2.rotation_euler = (.25, -.25, 1.2); f = Figure("junior", loc=(.50, .05, -.28), turn=-90, hair=False); area((-.8, -.7, 1.4), (0, 0, .3), 26, .4, "#ffd9a6"); area((1, -.7, 1.1), (0, 0, .4), 12, .5, "#6b96ea"); c = cam(45)
    def up(q, t):
        rel = .34; k = ph(q, 0, .26); w = Vector(mix((.16, -.06, .78), (.07, -.02, .60), k)) + Vector((.10, 0, .10)) * ph(q, rel + .05, .8); x = cl((q - rel) / .20); hang = Vector((-.02, 0, -.085))
        if q < rel: e.location = w + hang; e.rotation_euler = (PI / 2 - .25, .0, .5); s_ = 0
        else: p0 = Vector((.05, -.02, .515)); e.location = p0.lerp(Vector((-.02, -.01, .345)), x * x); e.rotation_euler = mix((PI / 2 - .25, 0, .5), (.35, -.22, .1), x)
        grip(f, w, dict(to=(-.1, -.4, 1.0), pole=(-.7, .3, 1.3), dir=(.0, -.75, -.65), palm=(.2, .6, -.75), curl=[.35, .45, .48, .5, .5] if q < rel else [.1, .15, .15, .2, .2], thumb=.7 if q < rel else .1), dict(to=(.27, 0, .9)), pose=body(t, 16, 14)); aim(c, mix((-.55, -1.05, .82), (-.46, -.92, .74), ez(q)), (.03, 0, .42), roll=3)
    return up

@shot
def scanner_():
    dim("#0a0e16", .35); flat(); s = scanner(loc=(0, -.62, .76)); f = Figure("man", loc=(0, .02, -.12)); area((-.8, -1.5, 1.7), (0, -.6, .8), 20, .4, "#ffcb98"); area((1.1, .5, 1.6), (0, -.1, 1.3), 26, .4, "#5b8df0"); l = area((0, -.62, .845), (0, -.3, 2), .01, .22, "#c9f3ff"); c = cam(36)
    def up(q, t):
        o = ph(q, .18, .7); s["lid"].rotation_euler = (math.radians(-6 - 34 * o), 0, 0); s["bar"].location = (0, mix(-.13, .17, .5 + .5 * math.sin(t * 5)), .0735); l.data.energy = 3 + 7 * o
        f.pose(body(t, 24, 14, 0, 0), {"L": rest("L", .23, -.36, .93, curl=.3), "R": rest("R", .23, -.36, .93, curl=.3)}, blink(fmix("focus", "sly", o), t, (1.2,)), (0, 16)); aim(c, mix((-.16, -1.62, .86), (-.10, -1.42, .92), ez(q)), (0, -.3, 1.10), roll=-2)
    return up

@shot
def scanlight():
    dim("#06090f", .3); flat(); f = Figure("man", loc=(0, 0, -.42)); l = area((0, -.42, .98), (0, -.05, 1.2), 1, .5, "#b4ecff", .05); area((.9, .4, 1.7), (0, 0, 1.2), 14, .4, "#466fc4"); area((-.9, .1, 1.5), (0, 0, 1.2), 6, .3, "#ff9d55"); area((-.3, -1.4, 1.5), (0, 0, 1.2), 2.2, .5, "#9fd0ff"); c = cam(58)
    def up(q, t):
        x = mix(-.42, .42, lin(q, .05, .95)); l.location = (x, -.46, .96); l.data.energy = 2.2; l.rotation_euler = (Vector((x * .2, -.1, 1.25)) - Vector(l.location)).to_track_quat("-Z", "Y").to_euler()
        f.pose(body(t, 16, 10), {"L": rest("L", .3, -.2, .9), "R": rest("R", .3, -.2, .9)}, blink(fmix("focus", "sly", ph(q, .4, .7)), t, (1.3,)), (x * 40, 12)); aim(c, (0.03, -1.38, 1.02 + .04 * q), (0, -.1, 1.14), roll=2)
    return up

def screen(rows):
    """The contract on his screen, one big entry under the other. rows as in contract()."""
    mo = monitor(glow="#dfe6ea", s=.9); d = mo["face"]; z = .0016; box(.375, .020, .001, emis("#27406e", .9), (0, .140, z), parent=d, bev=0); text("contract_FINAL_final.doc", .010, emis("#ffffff", .8), (0, .140, z + .001), parent=d, f=SANS)
    for i, (a, _b, _c) in enumerate(rows): y = ROWY[i]; text(a, .016, emis("#22252d", .8), (0, y + .027, z), parent=d, f=SANS); box(.30, .0009, .0004, emis("#8b919b", .8), (0, y - .034, z), parent=d, bev=0)
    mo["z"] = z; return mo
ROWY = (.088, .006, -.080)
ROWS = [("INTEREST", "45%", "0%"), ("FEES", "lots", "0"), ("CREDIT LIMIT", "tiny", "NONE")]

@shot
def terms():
    """On his screen: each value is deleted and typed again on its word."""
    dim("#0a0f18", .4); rows = screen(ROWS); d = rows["face"]; z = rows["z"]; old, new = [], []
    for i, (_a, b, n) in enumerate(ROWS): old.append(text(b, .040, emis("#5a6069", .8), (0, ROWY[i] - .006, z), parent=d, f=BLACK)); new.append(text(n, .050, emis("#b01810", 1.3), (0, ROWY[i] - .006, z), parent=d, f=BLACK))
    st = [box(.11, .004, .001, emis("#b01810", 1.3), (0, ROWY[i] - .006, z + .0006), parent=d, bev=0) for i in range(3)]; box(3, 1, .04, wood("#4d2f1c"), (0, -.3, -.02), bev=0); keyboard(loc=(0, -.28, 0)); area((-.8, -.5, .9), (0, 0, .3), 7, .3, "#ffb877"); c = cam(50); at = (W(2), W(5), W(9)); cuts = (0, W(3) - .01, W(6) - .01, 1)
    def up(q, t):
        w = sum(q >= a for a in cuts[1:3])
        for i in range(3): k = ph(q, at[i] - .01, at[i] + .05); old[i].hide_render = q >= at[i]; st[i].hide_render = q >= at[i] or q < at[i] - .09; st[i].scale = (max(.01, lin(q, at[i] - .09, at[i] - .02)), 1, 1); new[i].hide_render = q < at[i]; s = 1 + .9 * (1 - k); new[i].scale = (s, s, 1)
        x = lin(q, cuts[w], cuts[w + 1]); zc = .335 + ROWY[w]; loc = ((-.09, -.50, zc + .02), (.09, -.46, zc + .03), (-.05, -.42, zc - .02))[w]; aim(c, (loc[0], loc[1] + .10 * ez(x), loc[2]), (0, 0, zc - .012), roll=(-5, 4, -2)[w])
    return up

@shot
def creative():
    """Late, second coffee, and an idea."""
    desk(); g = mug(None, c="#8a2f22"); f = Figure("man", loc=(0, 0, SZ)); area((-.9, -1.1, 1.75), (0, -.1, 1.2), 8, .35, "#ffd0a0"); c = cam(70)
    def up(q, t):
        k = ph(q, .05, .42); h = Vector(mix((-.20, -.42, .90), (-.112, -.240, .995), k)); g.location = h; g.rotation_euler = (-.12 * k, 0, PI * .85)
        grip(f, h + Vector((0, .0, .050)), dict(to=(-.2, -.4, 1.3), pole=(-.6, 0, 1.2), dir=(.82, -.55, .10), palm=(.45, .85, 0), curl=[.30, .55, .55, .55, .55], thumb=.55), rest("L", .15, -.45, 1.27), pose=body(t, 6, 0, -8 * k, -4, True), face=fmix("sly", "hm", ph(q, .6, 1)), gaze=(14, -2), tips=("finger1-3", "finger2-2", "finger3-2", "finger4-2")); aim(c, mix((-.40, -1.50, 1.24), (-.30, -1.28, 1.22), ez(q)), (-.0, -.1, 1.10), roll=2, fstop=2.8, focus=(0, -.12, 1.18))
    return up

@shot
def fine():
    """A bank in a grey Russian office block gets a parking ticket. The name on the sign is invented."""
    dim("#17233d", .6); st = mat("#74767a", .92, bump=.25, scale=6, var=.18); st2 = mat("#55585d", .9, bump=.2, scale=8, var=.12); fr = mat("#2b2e33", .4, .5); gl = mat("#0c121b", .12, coat=.5); wm = emis("#ffcf8a", 1.6); q0 = random.Random(11); box(40, 30, .2, mat("#a3adbc", .9, bump=.6, scale=1.6, var=.15), (0, -6, -.1), bev=0); box(16, 2, 16, st, (0, 2.2, 8), bev=0)
    for j in range(5):
        for i in range(9): x, z = (i - 4) * 1.55, 5.1 + j * 2.1; box(1.05, .06, 1.25, wm if q0.random() < .22 else gl, (x, 1.19, z), bev=0); box(.05, .08, 1.25, fr, (x, 1.17, z), bev=0); box(1.25, .16, .07, st2, (x, 1.15, z - .68), bev=0)
        box(16, .06, .5, st2, (0, 1.19, 4.1 + j * 2.1), bev=0)
    box(4.6, 1.5, .22, st2, (0, .75, 3.45), bev=.03); box(3.2, .10, .95, mat("#0f1420", .5), (0, .02, 4.05), bev=.02); text("БАНК", .62, emis("#ff3b26", 2.6), (0, -.045, 4.17), (PI / 2, 0, 0), ext=.02, f=BLACK); text("СКРЕПКА", .20, emis("#ffd9b0", 1.6), (0, -.045, 3.73), (PI / 2, 0, 0), f=BLACK, ext=.01); [cyl(.07, 3.4, st2, (x, .15, 1.7)) for x in (-2.1, 2.1)]
    for x in (-.62, .62): box(1.16, .06, 2.7, gl, (x, 1.15, 1.45), bev=0); [box(.07, .09, 2.75, fr, (x + a, 1.12, 1.45), bev=0) for a in (-.58, .58)]; box(1.2, .09, .08, fr, (x, 1.12, 2.8), bev=0); cyl(.018, .6, mat("#b9bec4", .25, 1), (x * .22, 1.04, 1.4))
    [box(1.5, .06, 2.4, wm if x > 0 else gl, (x, 1.19, 1.6), bev=0) for x in (-2.9, 2.9)]; box(4.4, .6, .15, st2, (0, .75, .07), bev=.02); [box(1.1, .7, .55 + .1 * i, mat("#c5cedb", .95, bump=.6, scale=5), (x, .2, .2), bev=.2) for i, x in enumerate((-3.2, 3.4))]
    e = empty(); box(.86, .012, 1.12, mat("#e4ddc6", .85, emit=.22), parent=e, bev=0); r = mat("#a9140d", .7, emit=.1); z = -.0075; e.scale = (1.35, 1, 1.35); text("FINE", .24, r, (0, z, .33), (PI / 2, 0, 0), e, BLACK); text("$90,000", .175, ink(), (0, z, .04), (PI / 2, 0, 0), e, BLACK); text("each time the Bank\nbreaks the rules", .07, ink(), (0, z, -.28), (PI / 2, 0, 0), e, SERIFB)
    spot((-2.5, -4, 5), (0, 1, 2.0), 1300, 60, "#ffb56a", r=.2); spot((4, -5, 7), (0, 1, 3), 1300, 70, "#7ba4f0", r=.4); area((0, .2, 3.2), (0, .5, 0), 60, 2.4, "#ffe0b8", .3); sn = snow(300, (-4, -4.5, 0), (4, .1, 6), r=.013); c = cam(42)
    def up(q, t): sn(t); k = lin(q, -.04, .38); e.location = (.02, mix(-4.0, 1.00, k * k), mix(1.6, 1.95, k)); e.rotation_euler = (0, mix(-1.2, .07, k), 0); s = hit(q, .38, .15); x = ph(q, .42, .8); aim(c, mix((-.7 + .02 * s * math.sin(t * 80), -8.4, 1.2), (-.15, -2.5 + .35 * lin(q, .6, 1), 1.75), x), mix((0, .5, 2.95), (0, .8, 1.80), x), roll=mix(-3, 1, x), fstop=11, focus=(0, .9, 2))
    return up

def pile(n, seed):
    """Places for bundles of 100 notes of 5,000 rubles, six (3 million) to a heap: [(x, y, z, turn)]."""
    q = random.Random(seed); return [((i % 3 - 1) * .0 + q.uniform(-.01, .01) + (0 if n == 6 else (-.095 if i < 6 else .095)), (i % 3 - 1) * .074 + q.uniform(-.004, .004), i % 6 // 3 * .0168, q.uniform(-.10, .10)) for i in range(n)]
def cash_table():
    dim("#0e131b", .4); box(4, 3, .04, wood("#3b2314", .32), (0, 0, -.021), bev=0); area((-.9, -.4, 1.1), (0, 0, .1), 26, .35, "#ffcf95"); area((1.0, .5, .9), (0, 0, .1), 24, .5, "#6d9bf0")

CASH = (0, .16, .30, .43, .55, .66)   # when each bundle lands; the first one on the cut, so the table is never empty
@shot
def cash9():
    cash_table(); pl = pile(6, 1); o = [cash(None, i) for i in range(6)]; c = cam(50)
    def up(q, t):
        for i, (x, y, z, r) in enumerate(pl): at = CASH[i]; h = drop(q, at, .6, .14); o[i].location = (x, y, z + h); o[i].rotation_euler = (h * .8, h * .5, r + h)
        aim(c, mix((-.30, -.52, .40), (-.20, -.38, .30), ez(q)), (0, 0, .025), roll=-3)
    return up

@shot
def cut():
    dim("#1a2230", .6); box(3, 3, .04, mat("#6f6a5e", .6, bump=.05), (0, 0, -.12), bev=0); s = scissors(); a, b = card(), card(); 
    for o, sg in ((a, 1), (b, -1)):   # the same card twice, each half kept by a boolean
        cb = box(.12, .1, .02, None, (sg * .0605, 0, 0), parent=o, bev=0); cb.hide_render = True; cb.hide_viewport = True
        for ch in list(o.children):
            if ch is not cb and ch.type in ("MESH",): m = ch.modifiers.new("c", "BOOLEAN"); m.object, m.operation, m.solver = cb, "INTERSECT", "EXACT"
    for o, keep in ((a, ("CREDIT", "....")), (b, ("THE BANK", "...."))):
        for ch in list(o.children):
            if ch.type == "FONT" and ch.data.body not in keep[:1]: bpy.data.objects.remove(ch)
    area((-.5, -.3, .6), (0, 0, 0), 9, .5, "#ffd9b0"); area((.5, .5, .5), (0, 0, 0), 7, .5, "#9dbcff"); c = cam(60)
    def up(q, t):
        k = ph(q, .60, .74); op = mix(17 + 3 * math.sin(t * 5), 1, k); s["root"].location = (.0, mix(-.105, -.06, ph(q, 0, .6)), .0045); s["a"].rotation_euler = (0, 0, math.radians(op)); s["b"].rotation_euler = (0, 0, math.radians(-op)); g = ph(q, .72, .86); fall = max(0, q - .78); a.location = (.012 * g, 0, -.0004 - fall * .16); b.location = (-.012 * g, 0, -.0004 - fall * .16); a.rotation_euler = (0, .5 * g, -.25 * g); b.rotation_euler = (0, -.5 * g, .25 * g)
        aim(c, mix((-.05, -.17, .33), (-.03, -.13, .27), ez(q)), (0, .012, 0), fstop=11, focus=(0, 0, 0), roll=-5)
    return up

@shot
def double():
    """Twelve bundles: the fine twice."""
    cash_table(); pl = pile(12, 2); o = [cash(None, i) for i in range(12)]; c = cam(46)
    def up(q, t):
        for i, (x, y, z, r) in enumerate(pl): h = 0 if i < 6 else drop(q, .16 + .015 * (i - 6), 1.0, .20); o[i].location = (x, y, z + h); o[i].rotation_euler = (h * .3, h * .2, r + h * .4)
        s = hit(q, .24, .25); aim(c, (mix(-.26, -.22, q), mix(-.80, -.70, q), .44 + .012 * s * math.sin(t * 80)), (.012, 0, .03), roll=2)
    return up

@shot
def signs():
    """The pen writes his line. Nobody's real signature: it is a random wave."""
    dim("#0e1420", .5); box(3, 3, .04, wood("#4d2f1c", .35), (0, 0, -.021), bev=0); contract(rows=[("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")]); g = empty(); n = 24; at = Vector((-.0504, -.1084, .0014)); sc = [scribble(g, tuple(at), .055, "#12236b", 3, part=(i + 1) / n) for i in range(n)]
    pen = empty(); cyl(.0042, .115, mat("#14181f", .25, coat=1), (0, 0, .072), parent=pen); lathe([(.0004, 0), (.0042, .015)], mat("#c9a24a", .25, 1), parent=pen); cyl(.0046, .004, mat("#c9a24a", .25, 1), (0, 0, .085), parent=pen); f = Figure("man", loc=(.34, -.46, -1.06), turn=-125); area((-.5, .3, .5), (0, 0, 0), 7, .3, "#ffd2a0"); area((.3, .5, .5), (0, -.1, 0), 5, .3, "#8fb0ff"); c = cam(58)
    def up(q, t):
        k = lin(q, .05, .9); i = min(n - 1, int(k * n))
        for j, o in enumerate(sc): o.hide_render = j != i or q < .05
        p = at + Vector(((k - .5) * .055, .008 * math.sin(k * 40), 0)); pen.location = p; pen.rotation_euler = (math.radians(-14), math.radians(38), 0); h = p + Vector((.115, .03, .055)); up_pen = pen.rotation_euler.to_matrix() @ Vector((0, 0, 1))
        for _ in range(3):   # the hand moves until thumb and first finger meet round the pen
            f.pose(body(t, 30, 6), {"R": dict(to=f.L(h), pole=f.L((.7, .1, .1)), dir=f.Ld((-1, -.1, -.25)), palm=f.Ld((-.1, -.6, -.75)), curl=[.2, .5, .6, .7, .75], thumb=.8), "L": dict(to=(.5, 0, .9))}); h += p + up_pen * .030 - f._m() @ Vector((f.p.tip("finger1-3.R") + f.p.tip("finger2-3.R")) / 2)
        aim(c, mix((-.20, -.34, .27), (-.14, -.30, .22), ez(q)), (-.02, -.085, .01), roll=-5, fstop=9, focus=(-.03, -.1, .01))
    return up

@shot
def mails():
    """A blue Russian post box in a street at night. ПОЧТА = post."""
    dim("#141f38", .6); box(40, 40, .2, mat("#a9b4c6", .9, bump=.6, scale=2.5, var=.12), (0, 8, -.1), bev=0); wl = mat("#5b5048", .95, bump=.4, scale=7, var=.2); box(3.0, .4, 6, wl, (-1.75, 1.0, 3), bev=0); b = mat("#1f4f9e", .4, coat=.4, bump=.03, scale=80); w_ = mat("#e6e7e4", .45, coat=.3); q0 = random.Random(3); d = mat("#0f141d", .3)
    for bx, by, h in ((3.4, 13, 13), (-4.5, 16, 17), (9, 11, 10)):
        box(6.4, 3, h, mat("#4d525d", .95, bump=.2, scale=5, emit=.10), (bx, by, h / 2), bev=0)
        for i in range(5):
            for j in range(int(h / 2.6)): q0.random() < .4 and box(.8, .05, 1.1, emis(q0.choice(("#ffbf73", "#ffd59a", "#a9c7ff")), 2.4), (bx + (i - 2) * 1.2, by - 1.53, 1.8 + j * 2.6), bev=0)
    tube([(1.9, 5.5, 0), (1.9, 5.5, 4.6), (1.2, 5.3, 4.9)], .05, mat("#22252b", .5), None); lathe([(0, -.10), (.13, 0), (0, .06)], emis("#ffb765", 30), (1.15, 5.3, 4.8), n=20); point((1.15, 5.2, 4.6), 260, "#ffb56a", .15)
    lathe([(0, 0), (.0, 0)], b) if False else None; box(.40, .26, .50, b, (0, .62, 1.24), bev=.035); lathe([(.0, .0), (.19, .0), (.20, .02), (.0, .09)], b, (0, .62, 1.485), n=4).rotation_euler = (0, 0, PI / 4); box(.402, .262, .13, w_, (0, .62, 1.20), bev=.004); text("ПОЧТА", .085, mat("#1f4f9e", .5), (0, .486, 1.20), (PI / 2, 0, 0), f=BLACK, ext=.002); box(.28, .02, .030, mat("#02040a", .9), (0, .488, 1.41), bev=0); box(.31, .05, .012, b, (0, .47, 1.438), (.5, 0, 0)); box(.42, .28, .05, mat("#d5deeb", .9, bump=.4, scale=20), (0, .62, 1.55), bev=.024); cyl(.035, 1.0, mat("#2b2f36", .5, .4), (0, .66, .5)); box(.30, .30, .05, mat("#2b2f36", .6), (0, .64, .97))
    e = envelope(c="#ddd6c2", face="TO: THE BANK"); f = Figure("man", "court", loc=(.40, -.10, 0), turn=212); spot((-1.6, -1.6, 4), (0, .5, 1.3), 420, 50, "#ffb56a", r=.12); area((2.4, -1.5, 2.6), (.2, 0, 1.4), 60, 1, "#6f9cf0"); sn = snow(130, (-1.6, -.9, .2), (1.6, .9, 3.2), r=.0042); sn2 = snow(420, (-7, 1.5, 0), (7, 9, 8), seed=4, r=.014); c = cam(46)
    def up(q, t):
        sn(t); sn2(t); k = ph(q, .12, .60); y = mix(.10, .50, k); e.location = (0, y, 1.41); e.rotation_euler = (0, 0, PI / 2); e.hide_render = False
        l = Vector((.02, min(y, .47) - .075, 1.412)); grip(f, l, dict(to=f.L((.06, .1, 1.45)), pole=f.L((.9, .1, 1.0)), dir=f.Ld((-.25, .95, -.05)), palm=f.Ld((.1, .1, -1)), curl=[.15, .22, .25, .30, .35], thumb=.75), dict(to=(-.27, -.05, .86)), sd="L", pose=body(t, 6, 6, 8), face=fmix("sly", {"mouth-corner-puller": .5}, k), gaze=(0, 6)); aim(c, mix((-1.25, -1.35, 1.62), (-1.05, -1.05, 1.60), ez(q)), (.10, .24, 1.36), roll=-2, fstop=2.4, focus=(.15, .1, 1.45))
    return up



# ---------------------------------------------------------------- the bank
def towers(): [stack(None, (x, y, .76), n, i, dz=.007) for i, (x, y, n) in enumerate(((-.52, -.62, 62), (.50, -.60, 74), (-.76, -.48, 95), (.76, -.42, 88), (.40, -.90, 30), (-.40, -.92, 24)))]
def office_light(k=1): k *= .62; dim("#18211f", .4); area((-.9, -.4, 2.7), (-.5, -.4, 0), 70 * k, .3, "#dcffe6", 1.3); area((.9, -.4, 2.7), (.5, -.4, 0), 70 * k, .3, "#dcffe6", 1.3); area((-.7, -2.0, 1.8), (0, 0, 1.1), 13, .6, "#ffd9ac")

@shot
def office_():
    office(); office_light(); towers(); st = stamp(); d = contract(); d["root"].location = (0, -.52, .7625); f = Figure("clerk", loc=(0, 0, SZ + .02)); c = cam(36)
    def up(q, t):
        k = abs(math.sin(t * 5.2)); z = .005 + .10 * k; st.location = (-.02, -.55, .762 + z); grip(f, Vector((-.02, -.55, .762 + z + .068)), FIST, rest("L", .22, -.4, 1.27), pose=body(t, 4, 6, 0, -5, True), face=FACES["dead"], gaze=(0, 6)); aim(c, mix((-.4, -2.7, 1.62), (-.22, -1.95, 1.42), ez(q)), (0, -.1, 1.10), roll=0)
    return up

@shot
def unread():
    ck = office(); office_light(); towers(); st = stamp(); f = Figure("clerk", loc=(0, 0, SZ + .02)); d = contract(); d["root"].location = (0, -.52, .7625); c = cam(66)
    def up(q, t):
        k = abs(math.sin(t * 5.2 + .6)); z = .005 + .10 * k; st.location = (-.02, -.55, .762 + z); g = ph(q, .1, .3); fc = {**FACES["dead"], "eye-left-closure": .42 + .4 * ph(q, .5, .7) * (1 - ph(q, .85, .95)), "eye-right-closure": .42 + .4 * ph(q, .5, .7) * (1 - ph(q, .85, .95))}
        grip(f, Vector((-.02, -.55, .762 + z + .068)), FIST, rest("L", .22, -.4, 1.27), pose=body(t, 8, mix(8, -8, g), -24 * g, -8 * g, True), face=fc, gaze=(-22 * g, -10 * g)); aim(c, mix((-.32, -1.62, 1.22), (-.24, -1.32, 1.22), ez(q)), (-.02, -.12, 1.07), roll=-3, fstop=4, focus=(0, -.15, 1.18))
    return up

@shot
def card_lands():
    """He tips the bank's envelope, the card slides out on the desk."""
    desk(mon=False, kb=False); k = card(); e = empty((0, -.33, .905), (math.radians(30), 0, 0)); en = envelope(e, w=.20, h=.105); f = Figure("man", loc=(0, .06, SZ - .02)); c = cam(48); spot((.5, -.4, 1.5), (0, -.5, .80), 16, 40, "#ffe0b0").visible_glossy = False; area((0, -1.2, 1.3), (0, -.4, .9), 4, .4, "#dfe9ff")
    def up(q, t):
        x = lin(q, .10, .30); y = lin(q, .30, .42); a, b, d_ = Vector((0, -.335, .897)), Vector((0, -.425, .845)), Vector((-.01, -.47, .7612)); k.location = a.lerp(b, x * x) if q < .30 else b.lerp(d_, y); k.rotation_euler = (math.radians(30) * (1 - y), 0, .12 * y); k.scale = (1.15,) * 3; g = ph(q, .42, .62); tilt = 30 + 6 * math.sin(t * 16) * (q < .3); e.rotation_euler = (math.radians(mix(tilt, 8, ph(q, .5, .8))), 0, 0)
        f.pose(body(t, 14, 16, 0, 0, True), {sd: dict(to=(s_ * .150, -.235, 1.385 + .01), pole=(s_ * .6, .1, 1.0), dir=(-s_ * .25, -.95, -.05), palm=(-s_ * .9, 0, -.35), curl=.40, thumb=.55) for sd, s_ in (("L", 1), ("R", -1))}, blink(fmix("focus", {"eyebrows-left-up": .9, "eyebrows-right-up": .8, "mouth-corner-puller": .35, "eye-left-opened-up": .3, "eye-right-opened-up": .3}, g), t, (.95,)), (0, 20)); aim(c, mix((.20, -1.46, 1.36), (.10, -1.24, 1.26), ez(q)), (0, -.15, 1.00), roll=4)
    return up

@shot
def overdue():
    dim("#0c1018", .5); box(4, 4, .04, wood("#3a2416", .42), (0, 0, -.02), bev=0); box(.70, .42, .015, mat("#4a4238", 1, bump=1, scale=220), (0, .16, .008)); box(1.05, .06, 2.1, wood("#2f1d13", .5), (0, .46, 1.05)); box(.30, .012, .05, mat("#9a7a3a", .3, 1), (0, .424, .62)); box(4, .1, .12, mat("#8d8a80", .6), (0, .47, .06), bev=.01); q0 = random.Random(3); e = [envelope(stamp=("OVERDUE", "LAST NOTICE", "OVERDUE", "PAY NOW")[i % 4] if i % 4 != 1 else "PAY UP", c=q0.choice(("#cfc8b4", "#d9d5c8", "#c9b48c"))) for i in range(16)]; at = [(q0.uniform(-.17, .17), q0.uniform(-.08, .15), .018 + .0065 * i, q0.uniform(-1.0, 1.0)) for i in range(16)]; at[-1] = (.0, .03, .125, .12)
    f = Figure("man", loc=(.34, -.20, 0), turn=205); area((-1.4, -1.2, 1.6), (0, .1, 0), 42, .8, "#ffc27a"); area((1.6, .2, 1.4), (0, 0, 0), 18, .8, "#6f9be8"); c = cam(42)
    def up(q, t):
        for i, o in enumerate(e): h = drop(q, .04 + .05 * i, .62, .16) if i else 0; x, y, z, r = at[i]; o.location = (x, mix(y, .36, cl(h / .62)), z + h); o.rotation_euler = (h * 1.5, .05 * (-1) ** i, r)
        f.pose(body(t)); aim(c, mix((-.36, -1.05, .95), (-.20, -.80, .76), ez(q)), (.03, .05, .06), roll=2)
    return up

@shot
def kill():
    dim("#131a19", .5); office_light(.6); m = mat("#3a3d3f", .4, bump=.04, scale=500); box(3, 3, .04, mat("#8a8676", .5), (0, 0, -.02), bev=0); box(.40, .24, .20, m, (0, 0, .10), bev=.02); box(.42, .26, .05, mat("#22252a", .35), (0, 0, .225), bev=.012); box(.24, .014, .004, mat("#000000", 1), (0, 0, .2505), bev=0); box(.02, .02, .004, mat("#d0261a", .4, emit=5), (.17, -.08, .251), bev=0); box(6, .1, 3, mat("#6c736c", .9, bump=.05, scale=50), (0, 1.5, .9), bev=0); q9 = random.Random(6); [box(3.2, .30, .03, mat("#50554f", .5, .3), (0, 1.25, z), bev=0) for z in (.35, .80, 1.25)]; [binder(None, (-1.5 + .085 * i, 1.22, z + .015), q9.choice(("#2d3a3a", "#4a3b30", "#5b5f58", "#6a2f26"))) for i in range(36) for z in (.35, .80)]; area((-.6, -.6, 1.6), (0, .8, .7), 22, .6, "#dcffe6"); k = card(); cut_ = box(.2, .2, .2, None, (0, 0, .35), bev=0); cut_.hide_render = cut_.hide_viewport = True
    for ch in k.children:
        if ch.type == "MESH": b = ch.modifiers.new("c", "BOOLEAN"); b.object, b.operation, b.solver = cut_, "INTERSECT", "EXACT"
    box(.26, .004, .018, mat("#000000", 1), (0, -.1205, .13), bev=0); st = [box(.0036, .0008, .075, mat("#24508f", .35, emit=.05), (0, 0, 0), bev=0) for i in range(19)]; f = Figure("clerk", loc=(-.02, .52, -.86)); spot((-.5, -.6, 1.1), (0, 0, .25), 26, 40, "#ffe2b8"); c = cam(52)
    def up(q, t):
        x = lin(q, .12, .72); z = mix(.315, .19, x) + .0015 * math.sin(t * 110) * (0 < x < 1); k.location = (.001 * math.sin(t * 90), 0, z); k.rotation_euler = (PI / 2, 0, PI / 2 * 0)
        for i, o in enumerate(st): y = max(0, x * 1.2 - .1 - .02 * (i * 7 % 5)); y = min(y, 1); o.scale = (1, 1, max(.02, y * .85)); o.location = ((i - 9) * .0052 * (1 + .25 * y), -.1235 - .008 * y, .131 - .034 * y); o.rotation_euler = (-.17 * y, .025 * y * math.sin(i * 5), 0); o.hide_render = y <= 0
        grip(f, Vector((-.012, 0, max(z + .020, .262))) + Vector((0, .03, .05)) * ph(q, .5, .7), dict(to=(-.1, -.4, 1.2), pole=(-.6, 0, 1.2), dir=(.25, -.62, -.74), palm=(.35, -.65, -.66), curl=[.25, .50, .55, .62, .68], thumb=.85), dict(to=(.4, 0, .95)), pose=body(t, 14, 18), face=FACES["dead"], gaze=(0, 14), tips=("finger1-3", "finger2-3")); aim(c, mix((-.40, -1.42, .66), (-.30, -1.20, .60), ez(q)), (0, .12, .42), roll=-4)
    return up


# ---------------------------------------------------------------- court
def court_light(k=1): dim("#141519", .45); a = area((-4.6, -1.2, 3.6), (0, -.5, .9), 620 * k, 1.6, "#ffcf93", 3); area((3.4, -4.5, 3.4), (0, 0, 1.2), 150 * k, 1.5, "#7f9fd8"); area((0, 2.0, 5.2), (0, 3.2, 1.2), 90 * k, 1.2, "#ffe1b4")
SUITS = (("lawyer", -.10, 0), ("junior", .50, .12), ("clerk", -.66, .10))

@shot
def court_():
    court(); court_light(); table(-1.25, -1.2, 1.2); table(1.15, -1.2, 2.0); j = Figure("judge", loc=(0, 3.55, .30)); m = Figure("man", "court", loc=(-1.25, -1.95, 0), turn=180); L = [Figure(n, loc=(1.15 + x, -1.95 + y, 0), turn=180 + 14 * (i - 1)) for i, (n, x, y) in enumerate(SUITS)]; [stack(None, (1.15 + x, -1.2, .785), n, n) for x, n in ((-.7, 40), (.0, 55), (.7, 34))]; [binder(None, (1.5 + .07 * i, -1.1, .785), c) for i, c in enumerate(("#4d1c17", "#22303f", "#22303f"))]; c = cam(34)
    def up(q, t):
        j.pose(body(t, 14, 14), {"L": rest("L", .28, -.34, 1.16), "R": rest("R", .28, -.34, 1.16)}, FACES["stern"]); m.pose(body(t, 0, 2), {"L": dict(to=(.27, -.06, .84)), "R": dict(to=(-.27, -.06, .84))}); [f.pose(body(t, 2, 0, 25, 0, ph_=i), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}) for i, f in enumerate(L)]; aim(c, mix((-.35, -6.6, 2.35), (-.55, -5.6, 2.05), ez(q)), (0.05, 0, 1.55))
    return up

def bench_side(): court(); court_light(1.1); table(0, -.62, 2.0)
HISROWS = [("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")]
STAND = {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}
def across(his=(0, -1.30), bank=(.0, .12)):
    """Seen from the side: he stands left of the table, the bank's people right of it. Two sides, no doubt who is who."""
    court(); court_light(1.0); table(0, -.62, 2.0); m = Figure("man", "court", loc=(.05, his[1], 0), turn=180); l = Figure("lawyer", loc=(-.05, bank[1], 0)); g = Figure("junior", loc=(.62, bank[1] + .30, 0), turn=-14); area((2.6, -2.2, 2.4), (0, -.6, 1.4), 95, .9, "#ffd9ac"); area((1.6, 2.2, 2.4), (0, 0, 1.5), 40, .6, "#7fa3e6"); return m, l, g
@shot
def slide():
    """He pushes his contract over the table to the bank's lawyers."""
    m, l, g = across(); d = contract(rows=HISROWS, signed=2); fo = FOLDER(); c = cam(41)
    def up(q, t):
        k = ph(q, .16, .62); y = mix(-.90, -.46, k); d["root"].location = (.0, y, .7865); d["root"].rotation_euler = (0, 0, PI + .06); w = (.03, y - .17, .806)
        m.pose(body(t, mix(8, 24, k), mix(8, 2, k)), {"R": dict(to=m.L(w), pole=m.L((.7, -1.5, 1.1)), dir=m.Ld((-.1, 1, -.10)), palm=(0, 0, -1), curl=.08), "L": dict(to=(.27, -.05, .86))}, fmix("none", "smug", ph(q, .5, .8)), (0, mix(18, -2, ph(q, .5, .7))))
        l.pose(body(t, 4, mix(0, 16, ph(q, .35, .7))), STAND, fmix("smug", "hm", ph(q, .5, .8)), (0, mix(0, 16, ph(q, .35, .7)))); g.pose(body(t, 0, 4, -8, 0, ph_=2), {"L": dict(to=(.10, -.20, 1.10), dir=(-.9, -.3, .1), palm=(0, 1, 0), curl=.5), "R": STAND["R"]}, FACES["smug"], (-10, 6)); fo.location = tuple(g._m() @ Vector((.02, -.215, 1.16))); fo.rotation_euler = (.1, .08, g.root.rotation_euler.z)
        aim(c, mix((2.75, -2.55, 1.72), (2.35, -2.25, 1.66), ez(q)), (0, -.62, 1.22), roll=-2)
    return up

@shot
def realize():
    """The bank's lawyer reads it. The red zeros shine through the paper. His face drops."""
    bench_side(); d = contract(rows=HISROWS, signed=2, curl=-.10); d["sheet"].data.materials[0] = mat(PAPER, .85, emit=.14); f, g = Figure("lawyer", loc=(0, .1, 0)), Figure("junior", loc=(.50, .42, 0), turn=-10); area((-1.2, -2.0, 2.2), (0, 0, 1.5), 46, .8, "#ffd9ac"); c = cam(66); fo = FOLDER()
    bk = empty((0, 0, -.0012), (0, PI, 0), d["root"]); ghost = mat("#b0584c", .9, emit=.10)   # seen from behind: mirrored, paler, as ink through paper
    for i, (_a, b_, _c) in enumerate(HISROWS): o = text(b_, .046, ghost, (0, .297 * (.24 - .20 * i), .010), parent=bk, f=BLACK); o.scale = (-1, 1, 1)
    def up(q, t):
        k = ph(q, .35, .6); e = d["root"]; e.location = (.0, -.34, 1.345); e.rotation_euler = (math.radians(52), 0, PI); f.pose(body(t, 8, 16, 0, 0), {sd: dict(to=(s * .128, -.210, 1.300), pole=(s * .6, .1, .9), dir=(-s * .1, -.85, .45), palm=(-s * .9, 0, .5), curl=.5) for sd, s in (("L", 1), ("R", -1))}, blink(fmix("hm", {**FACES["worry"], "mouth-open": .22, "eye-left-opened-up": .35, "eye-right-opened-up": .35}, k), t, (.35,)), (18 * math.sin(t * 7) * (1 - k), 14))
        g.pose(body(t, 0, 4, 14, 0, ph_=2), {"L": STAND["L"], "R": dict(to=(-.08, -.20, 1.10), dir=(.9, -.3, .1), palm=(0, 1, 0), curl=.5)}, fmix("smug", "worry", ph(q, .6, .9)), (14, 4)); fo.location = tuple(g._m() @ Vector((.02, -.215, 1.16))); fo.rotation_euler = (.1, -.08, g.root.rotation_euler.z); aim(c, mix((.20, -1.85, 1.62), (.12, -1.42, 1.60), ez(q)), (-.02, -.05, 1.46), roll=2, fstop=3.5, focus=(0, -.1, 1.62))
    return up

@shot
def signature():
    dim("#1a1815", .5); box(3, 3, .04, wood("#43230f", .33), (0, 0, -.021), bev=0); d = contract(rows=[("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")], signed=2); area((-.4, .3, .25), (0, 0, 0), 3.2, .15, "#ffd49a"); area((.5, -.3, .5), (0, 0, 0), 2, .3, "#8fb0f0"); c = cam(60)
    def up(q, t): k = ez(q); aim(c, mix((-.03, -.36, .30), (.035, -.235, .115), k), mix((0, -.03, 0), (.052, -.103, 0), k), roll=mix(-8, 5, k), fstop=9, focus=(.05, -.1, 0))
    return up

@shot
def judge_():
    court(); court_light(.9); f = Figure("judge", loc=(0, 3.42, .34)); g = gavel(); cyl(.07, .025, wood("#32180d"), (.02, 2.72, 1.43)); area((-1.4, 1.0, 2.9), (0, 3.4, 1.9), 60, .5, "#ffd6a0"); area((1.8, 3.6, 3.0), (0, 3.4, 1.9), 40, .5, "#7fa3e6"); c = cam(50)
    def up(q, t):
        a = W(4, .7) + .05; k = lin(q, a - .14, a); up_ = mix(38, -2, k * k) if q < a else 34 * ph(q, a + .12, a + .5) * .4; hz = 1.475 + .0; base = Vector((.02, 2.98, 1.50 + .10 * math.sin(math.radians(max(0, up_))))); an = math.radians(up_); g.rotation_euler = (-an, 0, PI) if False else (0, 0, 0); g.rotation_mode = "XYZ"; g.rotation_euler = (an * -1, 0, 0); g.location = Vector((.02, 2.72, 1.472)) + Vector((0, 0, .26 * math.sin(max(0, an)))) ; g.rotation_euler = (an, 0, PI); w = g.location + Vector((0, .20 * math.cos(an), -.20 * math.sin(an) * 1)); l = w - Vector(f.root.location); s = hit(q, a, .2)
        f.pose(body(t, 12, 12), {"R": dict(to=(l.x - .02, l.y + .09, l.z + .02), pole=(-.6, 0, 1.0), dir=(.2, -1, -.05), palm=(.8, 0, -.6), curl=.8), "L": rest("L", .24, -.38, 1.12)}, blink(FACES["stern"], t, (.95,)), (0, 8)); aim(c, (-.30, mix(1.05, 1.35, ez(q)), 1.58 + .012 * s * math.sin(t * 85)), (.0, 3.3, 1.72), roll=-3)
    return up

@shot
def pays():
    """19,000 rubles: three notes of 5,000, four of 1,000, and the last coins out of his fist."""
    bench_side(); f = Figure("man", "court", loc=(0, .06, 0)); L = [Figure(n, loc=(x, 1.35, 0), turn=t_) for n, x, t_ in (("lawyer", -.42, 10), ("junior", .42, -8))]; note = []; fo = FOLDER()
    for i in range(7): v_, a_, b_ = ("5000", "#b0604a", "#c98a70") if i < 3 else ("1000", "#4f8a86", "#7fb0a8"); n = box(.157, .069, .0006, mat(a_, .85), (0, 0, 0), bev=0); box(.149, .061, .0002, mat(b_, .85), (0, 0, .0004), parent=n, bev=0); text(v_, .0215, ink("#2a1c18"), (-.0475, 0, .0008), parent=n, f=BLACK); box(.040, .045, .0002, mat(a_, .85), (.045, 0, .0006), parent=n, bev=0); note.append(n)
    coins = [cyl(.0125, .002, mat("#b9a46a", .3, 1), (0, 0, -9), bev=0) for _ in range(5)]; area((-1.2, -2.0, 2.0), (0, 0, 1.3), 50, .7, "#ffd9ac"); c = cam(42); AT = [(-.17 + .072 * i + (.0 if i < 3 else .01), -.60 - .012 * (i % 2)) for i in range(7)]; AT = [(-.15 + .062 * i, -.60 - .010 * (i % 2)) for i in range(7)]
    def up(q, t):
        near = q >= W(8) - .012; w8 = W(8); n = cl(q / max(.05, w8 - .02)) * 7
        for i, o in enumerate(note): k = cl(n - i); o.location = mix((-.10, -.36, 1.00), (AT[i][0], AT[i][1], .7875 + .0010 * i), ez(k)); o.rotation_euler = (0, 0, -.20 + .07 * i); o.location.z -= 9 * (k <= 0)
        for i, o in enumerate(coins): at = w8 + (1 - w8) * (.16 + .12 * i); x = cl((q - at) / .035); h = .20 * (1 - x * x) + .015 * max(0, math.sin((q - at - .035) * 60)) * math.exp(-(q - at) * 30) * (x >= 1); o.location = (.085 + .022 * math.sin(i * 2.1), -.70 + .018 * math.cos(i * 2.1), .7885 + .0021 * (i // 2) + h); o.hide_render = q < at
        if near: arm = dict(to=(.02, -.50, 1.10), pole=(-.7, .1, 1.0), dir=(.35, -.75, -.60), palm=(.3, .35, -.9), curl=[.25, .45, .5, .55, .55], thumb=.6); grip(f, Vector((.085, -.70, .7885 + .215)), arm, dict(to=(.28, -.24, .98), pole=(.7, .1, .9), dir=(-.2, -.8, -.5), palm=(0, 0, -1), curl=.3), pose=body(t, 18, 16), face=FACES["smug"], gaze=(-6, 18))
        else:
            p = n % 1; w = Vector(mix((-.10, -.30, 1.02), (AT[min(6, int(n))][0], AT[min(6, int(n))][1], .80), math.sin(p * PI / 2) if p < .8 else 1 - (p - .8) * 5)); grip(f, w + Vector((0, .02, .012)), dict(to=(-.1, -.3, 1.1), pole=(-.7, .1, 1.0), dir=(.25, -.85, -.45), palm=(.2, .1, -1), curl=[.2, .35, .4, .5, .5], thumb=.7), dict(to=(.28, -.24, .98), pole=(.7, .1, .9), dir=(-.2, -.8, -.5), palm=(0, 0, -1), curl=.3), pose=body(t, 14, 16), face=blink(FACES["smug"], t, (1.0, 2.1)), gaze=(-6, 18))
        L[0].pose(body(t, 4, 4, 8), STAND, FACES["angry"], (0, 6)); L[1].pose(body(t, 4, 4, -8, 0, ph_=1), {"L": STAND["L"], "R": dict(to=(-.08, -.20, 1.10), dir=(.9, -.3, .1), palm=(0, 1, 0), curl=.5)}, FACES["angry"], (0, 6)); fo.location = tuple(L[1]._m() @ Vector((.02, -.215, 1.16))); fo.rotation_euler = (.1, -.08, L[1].root.rotation_euler.z); x = lin(q, w8, 1)
        if near: aim(c, mix((-.26, -1.52, 1.24), (-.14, -1.38, 1.15), ez(x)), (.04, -.60, .83), roll=-4, fstop=5, focus=(.05, -.64, .79))
        else: aim(c, mix((.42, -2.35, 1.72), (.32, -2.05, 1.62), ez(q)), (.0, -.1, 1.20), roll=2, fstop=4, focus=(0, 0, 1.4))
    return up

@shot
def door():
    dim("#100e0c", .35); w = wood("#4a2614", .38); box(3.0, .2, 4, mat("#5d574b", .9), (-2.35, 0, 2), bev=0); box(3.0, .2, 4, mat("#5d574b", .9), (2.35, 0, 2), bev=0); box(2, .2, 1.4, mat("#5d574b", .9), (0, 0, 3.2), bev=0); box(8, 8, .1, wood("#3a2214", .3, .4), (0, -3, -.05), bev=0); box(6, .1, 5, emis("#ffe3b5", 5), (0, 2.6, 2), bev=0); [box(.09, .26, 2.5, w, (x, 0, 1.25)) for x in (-.88, .88)]; box(1.9, .26, .12, w, (0, 0, 2.5)); dr = empty((.84, 0, 0)); box(1.66 / 2, .06, 2.4, w, (-.42, 0, 1.2), parent=dr); [box(.5, .07, .8, wood("#32180d"), (-.42, 0, z), parent=dr, bev=.03) for z in (.65, 1.75)]; cyl(.03, .05, mat("#b98f3c", .25, 1), (-.74, -.05, 1.08), (PI / 2, 0, 0), dr); dl = empty((-.84, 0, 0)); box(.83, .06, 2.4, w, (.42, 0, 1.2), parent=dl); dl.rotation_euler = (0, 0, math.radians(100))
    dr.rotation_euler = (0, 0, math.radians(-62)); f = Figure("man", "court", loc=(-.05, -.75, 0), turn=180); d = contract(rows=[("INTEREST", "0%", "#8c1610")]); area((-1.8, -2.6, 2.3), (0, -.7, 1.4), 26, .8, "#7f9fd8"); c = cam(40)
    def up(q, t):
        k = ph(q, .0, .5); y = mix(-1.35, -.75, k); f.root.location = (-.05, y, .02 * abs(math.sin(q * 14)) * (1 - k)); tw = ph(q, .66, .95); f.pose(body(t, 2, 2, 62 * tw, 0, twist=14 * tw), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.25, -.16, .92), dir=(0, -.5, -1), palm=(1, 0, 0), curl=.5)}, FACES["sly"], (22 * tw, 0)); d["root"].location = (.25, y + .14, .80); d["root"].rotation_euler = (PI / 2, 0, PI / 2 + .3); aim(c, mix((.0, -3.9, 1.35), (.0, -3.3, 1.38), ez(q)), (0, -.5, 1.28))
    return up

PAGE2 = dict(rows=[("IF THE BANK BREAKS A RULE", "$90,000", "#15161a"), ("IF THE BANK CANCELS", "DOUBLE", "#a5140e")], title="PAGE TWO")
class Leaf:
    """A page that can be turned over its left side like in a book. Everything printed on it bends with it."""
    def __init__(s, d, w=.21, h=.297, z=.0024):
        s.w, s.h, s.z, s.o = w, h, z, []; bpy.data.objects.remove(d["sheet"]); sheet(w, h, paper(), parent=d["root"], n=60); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); inv = d["root"].matrix_world.inverted()
        for o in [x for x in d["root"].children_recursive if x.type in ("MESH", "FONT", "CURVE")]:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(inv @ o.matrix_world)
            if len(me.vertices) < 60: b = bmesh.new(); b.from_mesh(me); bmesh.ops.subdivide_edges(b, edges=[x for x in b.edges if x.calc_length() > .01], cuts=30, use_grid_fill=True); b.to_mesh(me); b.free()   # a long line needs points to bend
            n = link(bpy.data.objects.new("leaf", me)); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); s.o.append((me, v.reshape(-1, 3).copy())); bpy.data.objects.remove(o)
    def bend(s, p, k):
        """p = points on the flat page, k = 0 flat .. 1 turned. The outer lower corner goes first, the fold follows."""
        p = np.asarray(p, float); a = np.clip(p[:, 0] + s.w / 2, 0, s.w); v = p[:, 1] / s.h + .5; u = (np.arange(24) + .5) / 24
        def ang(r, v): x = np.clip(k * 2.0 - .30 * v - .70 * (1 - r), 0, 1); return math.pi * x * x * (3 - 2 * x)
        A = ang(a[:, None] * u / s.w, v[:, None]); e = ang(a / s.w, v); return np.stack([-s.w / 2 + a * np.cos(A).mean(1) - p[:, 2] * np.sin(e), p[:, 1], s.z + a * np.sin(A).mean(1) + p[:, 2] * np.cos(e)], 1)
    def turn(s, k):
        for me, v in s.o: me.vertices.foreach_set("co", s.bend(v, k).astype(np.float32).ravel()); me.update()

@shot
def page():
    """He turns page one: his fingers take the corner, and PAGE TWO lies under it."""
    dim("#0e1016", .35); box(3, 3, .04, wood("#43230f", .33), (0, 0, -.021), bev=0); two, d1 = contract(**PAGE2), contract(rows=HISROWS, signed=2)
    for d in (two, d1):
        for o in d["root"].children: o.location.z -= .0009 * (o != d["sheet"])   # flat paper: the print lies on it and throws no shadow
    one = Leaf(d1); f = Figure("man", "court", loc=(.15, -.57, -1.04), turn=172, hair=False); area((-.35, .35, .50), (0, 0, 0), 6, .25, "#ffdca8"); area((.5, -.1, .5), (0, 0, 0), 2.6, .4, "#8fb0f0"); c = cam(50)
    def up(q, t):
        k = mix(.14, 1, ph(q, .0, .80)); one.turn(k); off = ph(q, .28, .66); w = Vector(one.bend([(.099, -.120, 0)], min(k, .46))[0]) + Vector((.22, -.30, .02)) * off; h = w + Vector((.08, -.10, .05)); pose = body(t, 38, 8)   # past the top he lets go and the page falls by itself
        for _ in range(4):   # thumb under the page, first two fingers on it
            f.pose(pose, {"R": dict(to=f.L(h), pole=f.L((1.0, -.35, .0)), dir=f.Ld((-.60, .70, -.30)), palm=f.Ld((-.20, -.35, -.90)), curl=[.25, .40, .44, .58, .64], thumb=.75), "L": dict(to=(.5, 0, .9))}); h += w - f._m() @ Vector((f.p.tip("finger1-3.R") + (f.p.tip("finger2-3.R") + f.p.tip("finger3-3.R")) / 2) / 2)
        aim(c, mix((.02, -.33, .55), (.0, -.21, .47), ez(q)), mix((.02, -.012, .01), (0, .012, 0), ez(q)), roll=mix(-5, 2, ez(q)), fstop=8, focus=(0, .02, .01))
    return up

@shot
def clause():
    dim("#0e1016", .35); box(3, 3, .04, wood("#43230f", .33), (0, 0, -.021), bev=0); d = contract(**PAGE2); hl = box(.192, .022, .0004, mat("#e8b92e", .8, emit=.25), (0, .297 * .13, .0008), bev=0); sp = spot((-.25, -.15, .5), (0, .04, 0), 5, 26, "#ffe2ae", r=.02); c = cam(41)
    def up(q, t): k = ph(q, .18, .45); hl.scale = (max(.001, k), 1, 1); hl.location = (-.096 * (1 - k), .297 * .13, .0008); aim(c, mix((-.05, -.24, .40), (.0, -.13, .335), ez(q)), mix((0, .035, 0), (0, .032, 0), ez(q)), roll=mix(6, -2, q), fstop=8, focus=(0, .04, 0))
    return up

@shot
def bill():
    """Page two adds up: cancelling, plus every rule he says they broke, is the total he sues for. How many rules is not shown, the sources differ."""
    dim("#0e1016", .35); box(3, 3, .04, wood("#43230f", .33), (0, 0, -.021), bev=0); e = empty(); sheet(.21, .297, paper(), parent=e); z = .0003; k, r = ink(), ink("#b3120d"); text("WHAT THE BANK OWES ME", .0124, k, (0, .116, z), parent=e, f=BLACK); box(.186, .0010, .0002, k, (0, .104, z), parent=e, bev=0); rows = []
    for a, b, y in (("CANCELLED ME", "$180,000", .084), ("BROKEN RULES", "+ $90,000", .052), ("", "+ $90,000", .030), ("", "+ ...", .010)): g = empty(parent=e); text(a, .0112, k, (-.092, y, z), parent=g, f=BLACK, align="LEFT"); text(b, .0158, k, (.092, y, z), parent=g, f=BLACK, align="RIGHT"); rows.append(g)
    text("each time", .0105, k, (-.092, .037, z), parent=rows[1], f=SERIFB, align="LEFT"); ln = box(.186, .0018, .0003, r, (0, -.006, z), parent=e, bev=0); T_ = empty(parent=e); text("TOTAL: OVER", .0215, r, (0, -.027, z), parent=T_, f=BLACK); text("$700,000", .0360, r, (0, -.060, z), parent=T_, f=BLACK); area((-.35, .30, .42), (0, .02, 0), 6.5, .18, "#ffdca8"); area((.4, -.2, .4), (0, 0, 0), 2.6, .3, "#8fb0f0"); c = cam(50)
    def up(q, t):
        a = [.0, W(0, 0) + .10, W(3) - .02, W(3) + .10]; tt = W(7) - .01; bt = W(8) - .01
        for g, x in zip(rows, a): u = lin(q, x, x + .05); g.scale = (1, 1, 1) if q >= x or x == 0 else (.001,) * 3; g.location = (0, 0, .05 * (1 - u) ** 2 if x else 0)
        ln.scale = (max(.001, lin(q, tt - .05, tt)), 1, 1); ln.hide_render = q < tt - .05; u = lin(q, bt, bt + .05); T_.scale = (1, 1, 1) if q >= bt else (.001,) * 3; T_.location = (0, 0, .08 * (1 - u) ** 2); s = hit(q, bt + .05, .12); v = ph(q, tt - .08, bt + .06)
        aim(c, mix(mix((-.03, -.10, .60), (.0, -.06, .57), lin(q, 0, tt)), (.0, -.12, .550 - .018 * lin(q, bt, 1)), v), (.003 * s * math.sin(t * 90), mix(.034, .006, v) + .003 * s * math.sin(t * 73), 0), roll=mix(3, -2, v), fstop=11, focus=(0, .02, 0))   # the whole width of the sheet stays in the picture
    return up

@shot
def lookup():
    """The smallest smirk he has."""
    dim("#100e0c", .35); box(6, .1, 5, mat("#3e372d", .9, var=.2), (0, 1.8, 2), bev=0); f = Figure("man", "court"); area((-1.0, -1.0, 2.0), (0, -.1, 1.55), 13, .4, "#ffca8c"); area((1.1, .7, 2.0), (0, 0, 1.6), 30, .4, "#6d97ee"); c = cam(74)
    def up(q, t): k = ph(q, .08, .40); f.pose(body(t, 4, mix(18, 2, k), -6, 3 * k), STAND, fmix("none", {"mouth-corner-puller": .28, "eyebrows-left-up": .55, "eye-left-slit": .3, "eye-right-slit": .4}, ph(q, .35, .75)), (mix(0, 6, k), mix(16, -1, k))); aim(c, mix((-.12, -1.42, 1.58), (-.06, -1.12, 1.59), ez(q)), (0, -.08, 1.53), roll=mix(0, -3, q), fstop=2.8, focus=(0, -.17, 1.62))
    return up

@shot
def wall():
    bench_side(); L = [Figure(n, loc=(x, .10, 0), turn=t_) for n, x, t_ in (("lawyer", -.34, 8), ("junior", .34, -8))]; area((-1.6, -1.9, 2.2), (0, 0, 1.3), 70, .8, "#ffd9ac"); K_ = 2.3; N_ = 48; q0 = random.Random(4); bundles = []   # 48 bundles of 100 notes of 5,000 rubles are the 24 million he sued for; drawn larger than life
    for i in range(N_): e = cash(None, i % 5); e.scale = (K_,) * 3; row = i // 6; bundles.append((e, (i % 6 - 2.5) * .158 * K_ * .98, row * .0168 * K_, q0.uniform(-.012, .012), row, i % 6))
    c = cam(40)
    def up(q, t):
        for e, x, h, dy, r_, j in bundles: at = .06 + .085 * r_ + .010 * (j * 5 % 6); d = drop(q, at, .35, .06); e.location = (x + dy, -.66 + dy, .786 + h + d) if q > at - .06 else (0, 0, -20); e.rotation_euler = (0, 0, dy * 4)
        k = ph(q, .3, .9); [f.pose(body(t, -4, mix(8, 0, k), 0, 0, ph_=i), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, {**fmix("stern", "worry", k), "mouth-compression": .8 * max(0, math.sin(q * 9 + i)) * k, "neck-platysma": .5 * k}, ((26 if i == 0 else -26) * ph(q, .55, .75), mix(12, 4, k))) for i, f in enumerate(L)]; aim(c, mix((-.30, -2.7, 1.15), (.12, -2.9, 1.30), ez(q)), (0, 0, 1.22), roll=-2)
    return up

@shot
def tweet():
    """Nobody's face: a hand, a phone and a city at night. The figure stands for the bank's founder, it is no likeness of anyone."""
    dim("#0a1020", .4); q0 = random.Random(8); d = mat("#0c0f16", .5)
    for i in range(46):
        x, y, h, w = q0.uniform(-26, 26), q0.uniform(24, 60), q0.uniform(6, 26), q0.uniform(3, 5); box(w, 3, h, d, (x, y, h / 2 - 10), bev=0); v = [(x + (a - 3) * w / 7, y - 1.52, b * 1.1 - 9.4) for a in range(7) for b in range(int(h / 1.1)) if q0.random() < .33]
        if v: mesh("li", [(p[0] + sx * .14, p[1], p[2] + sz * .22) for p in v for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [tuple(range(k * 4, k * 4 + 4)) for k in range(len(v))], emis(q0.choice(("#ffc37a", "#ffdca8", "#9fc3ff")), 1.6), smooth=False)
    [box(.06, .08, 4, mat("#15171b", .4, .6), (x, 1.5, 1.5), bev=0) for x in (-.75, .75)]; f = Figure("lawyer", loc=(.30, -.56, 0), turn=180); po = empty((-.03, -.165, 1.50), (math.radians(80), 0, 0)); plate(.078, .158, .009, .010, mat("#090a0c", .2, coat=1), (0, 0, 0), parent=po); plate(.071, .144, .0004, .004, emis("#10161f", 1), (0, 0, .009), parent=po, bev=0); wh, rd, z = emis("#eef3f8", 1.1), emis("#ff5a43", 1.7), .0098
    plate(.068, .100, .0003, .005, emis("#1d2733", 1), (0, .010, z), parent=po, bev=0); cyl(.0052, .0004, emis("#3e8edb", 1.2), (-.0265, .050, z + .0004), parent=po, bev=0); text("the bank's founder", .0062, wh, (-.019, .050, z + .0006), parent=po, f=SANS, align="LEFT"); text("NOT 24 MILLION", .0080, wh, (0, .0345, z + .0006), parent=po, f=BLACK); text("RUBLES.", .0080, wh, (0, .0245, z + .0006), parent=po, f=BLACK); e2 = text("4 YEARS", .0165, rd, (0, .0075, z + .0006), parent=po, f=BLACK); e3 = text("FOR FRAUD", .0112, rd, (0, -.0090, z + .0006), parent=po, f=BLACK); text("translated, shortened", .0056, emis("#a9b7c6", 1), (0, -.0265, z + .0004), parent=po, f=SANS)
    area((-.03, -.30, 1.62), (.05, -.2, 1.35), 1.0, .1, "#a8ccff"); area((-1.6, -1.2, 2.3), (0, -.2, 1.4), 14, .5, "#ffc490"); area((1.4, .6, 2.3), (.2, -.4, 1.5), 30, .6, "#5c86dc"); c = cam(58)
    def up(q, t):
        f.pose(body(t, 0, 10, 12, 0), {"L": dict(to=f.L((-.040, -.095, 1.350)), pole=f.L((-.5, -.5, 1.0)), dir=f.Ld((.28, .12, .95)), palm=f.Ld((.15, -.97, .1)), curl=[.55, .42, .42, .42, .42]), "R": dict(to=(-.27, -.05, .86))}); e2.hide_render = q < W(8, .7) - .01; e3.hide_render = q < W(9, .85) - .01; aim(c, mix((-.10, -.66, 1.585), (-.035, -.510 + .035 * lin(q, .4, 1), 1.540), ez(q * 1.6)), mix((-.02, -.13, 1.475), (-.03, -.165, 1.488), ez(q * 1.6)), roll=-3, fstop=6.3, focus=(-.03, -.165, 1.5))
    return up

@shot
def bars():
    dim("#07090d", .2); box(5, .1, 4, mat("#4a4c4e", .95, bump=.35, scale=9, var=.2), (0, .7, 1.5), bev=0); f = Figure("man", "court"); [cyl(.028, 3.4, mat("#050505", .9), ((i - 5) * .16 - 1.1, -1.2, 2.2), bev=0) for i in range(12)]; [cyl(.020, 5, mat("#050505", .9), (-.1, -1.2, z), (0, PI / 2, 0), bev=0) for z in (.85, 2.05)]; box(1.9, .7, .10, mat("#59605e", .9, bump=.6, scale=12), (.75, .30, .52), bev=.03); box(1.95, .74, .05, mat("#2c3033", .5, .4), (.75, .30, .44)); box(.46, .46, .09, mat("#a39f92", .9, bump=.5, scale=9), (1.05, .32, .60), bev=.04); [tube([(x, -.06, 0), (x, -.06, 1.7)], .018, mat("#2c3033", .5, .4), None) for x in (-.2, 1.7)]; spot((-2.35, -2.3, 2.9), (0, 0, 1.45), 1500, 38, "#ffd9a0", r=.012); area((1.3, -.2, 2.0), (0, 0, 1.5), 9, .4, "#5f8ae0"); c = cam(56)
    def up(q, t): k = ph(q, .2, .5); f.pose(body(t, 0, 3, -20 * k), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, blink(fmix("sly", "worry", k), t, (.9, 1.9)), (-16 * k, -4 * k)); aim(c, mix((.30, -2.3, 1.55), (.20, -1.75, 1.55), ez(q)), (0, 0, 1.42), roll=mix(0, 3, q))
    return up

@shot
def evidence():
    dim("#07090d", .2); box(5, .1, 4, mat("#3c4340", .95, bump=.2, scale=9), (0, 1.6, 1.5), bev=0); box(2.6, 1.9, .04, mat("#6f7470", .35, .8, bump=.05, scale=90), (0, -.5, .74), bev=.01); s = scanner(loc=(0, 0, .76), rot=.30, open_=-34); area((.0, .05, .86), (0, -.5, .8), 1.2, .2, "#a8ecff"); tg = plate(.13, .072, .0008, .004, paper("#d8b45c"), (-.03, -.285, .795), (1.15, 0, .30)); tg.scale = (1, 1, 1); text("EVIDENCE", .0205, ink("#8c1610"), (0, .012, .001), parent=tg, f=BLACK); text("A", .028, ink(), (0, -.016, .001), parent=tg, f=BLACK); h = empty((0, 0, 2.1)); lathe([(.03, .10), (.05, .08), (.19, -.05), (.185, -.05), (.045, .07), (0, .08)], mat("#1e2a26", .4, .5), parent=h); lathe([(0, -.06), (.03, -.04), (.03, 0), (0, .03)], emis("#ffe2b0", 60), parent=h, n=20); tube([(0, 0, .1), (0, 0, 1.4)], .006, mat("#0a0a0a", .8), h); l = spot((0, 0, 2.02), (0, 0, .7), 260, 78, "#ffdca4", r=.03); area((1.6, 1.0, 1.4), (0, 0, .8), 14, .5, "#5f8ae0"); c = cam(44)
    def up(q, t): a = .06 * math.sin(t * 2.4); h.location = (a, 0, 2.1); l.location = (a, 0, 2.02); l.rotation_euler = (0, -a * .8, 0); aim(c, mix((-.42, -1.55, 1.50), (-.26, -1.08, 1.26), ez(q)), (0, 0, mix(1.02, .88, ez(q))), roll=-2)
    return up

@shot
def dropped():
    """Both sides pull their papers back over the table."""
    m, l, g = across(); a, b = stack(None, (0, 0, -9), 14, 3), stack(None, (0, 0, -9), 26, 5); fo = FOLDER("#5a1f18"); c = cam(44)
    def up(q, t):
        k = ph(q, .18, .62); ya, yb = mix(-.74, -1.02, k), mix(-.46, -.26, k); a.location = (.06, ya, .786); a.rotation_euler = (0, 0, .12 * k); b.location = (-.10, yb, .786); b.rotation_euler = (0, 0, -.10 * k)
        m.pose(body(t, mix(24, 6, k), mix(10, 4, k)), {"R": dict(to=m.L((.16, ya - .13, .905)), pole=m.L((.8, -1.7, 1.0)), dir=m.Ld((-.15, 1, -.35)), palm=(0, 0, -1), curl=.18), "L": dict(to=m.L((-.03, ya - .13, .905)), pole=m.L((-.7, -1.7, 1.0)), dir=m.Ld((.15, 1, -.35)), palm=(0, 0, -1), curl=.18)}, fmix("focus", "smug", k), (mix(0, 8, k), mix(14, -2, k)))
        l.pose(body(t, mix(24, 6, k), mix(10, 4, k)), {"R": dict(to=l.L((-.20, yb + .13, .975)), pole=l.L((-.8, .5, 1.0)), dir=l.Ld((.15, -1, -.35)), palm=(0, 0, -1), curl=.18), "L": dict(to=l.L((.0, yb + .13, .975)), pole=l.L((.7, .5, 1.0)), dir=l.Ld((-.15, -1, -.35)), palm=(0, 0, -1), curl=.18)}, FACES["stern"], (0, mix(14, 0, k)))
        g.pose(body(t, 0, 4, -8, 0, ph_=2), {"L": dict(to=(.10, -.20, 1.10), dir=(-.9, -.3, .1), palm=(0, 1, 0), curl=.5), "R": STAND["R"]}, FACES["worry"], (-10, 6)); fo.location = tuple(g._m() @ Vector((.02, -.215, 1.16))); fo.rotation_euler = (.1, .08, g.root.rotation_euler.z); aim(c, mix((2.55, -2.30, 1.80), (2.75, -2.00, 1.74), ez(q)), (0, -.55, 1.20), roll=2)
    return up

@shot
def secret():
    dim("#0f1514", .4); m = mat("#4f5a55", .4, .6, bump=.05, scale=60); box(4, .1, 3, mat("#59605a", .9), (0, .72, 1.5), bev=0); box(2.6, .62, 2.6, mat("#3c4541", .4, .6), (0, .36, 1.0), bev=0)
    for x in (-.52, 0, .52):
        for z in (.55, .95, 1.35, 1.75):
            if (x, z) == (0, 1.35): continue
            box(.49, .02, .37, m, (x, .04, z), bev=.008); box(.12, .03, .015, mat("#b8b8b0", .25, 1), (x, .02, z + .02)); box(.10, .006, .05, paper(), (x, .028, z + .10), bev=0)
    e = empty((0, .04, 1.35)); box(.49, .02, .37, m, parent=e, bev=.008); box(.12, .03, .015, mat("#b8b8b0", .25, 1), (0, -.02, .02), parent=e); [box(.012, .5, .26, m, (x, .25, -.03), parent=e, bev=0) for x in (-.22, .22)]; box(.44, .5, .01, m, (0, .25, -.15), parent=e, bev=0); q0 = random.Random(1); [box(.40, .006, .27, mat(q0.choice(("#c9a55a", "#b8954b", "#d0b06a")), .85), (0, .03 + .022 * i, .0 + q0.uniform(-.004, .01)), (q0.uniform(-.05, .05), 0, 0), e, bev=0) for i in range(20)]; fo = empty(parent=e); box(.36, .008, .27, mat("#c9a55a", .85), parent=fo, bev=0); text("SECRET", .062, ink("#a5140e"), (0, -.0055, .05), (PI / 2, 0, 0), fo, BLACK); box(.12, .03, .09, paper(), (0, .012, .10), parent=e, bev=0) if False else None; spot((-.8, -1.4, 2.3), (0, -.1, 1.4), 70, 36, "#ffe2b8", r=.04); area((1.2, -.8, 1.8), (0, 0, 1.4), 12, .4, "#6f9be8"); c = cam(46)
    def up(q, t): k = ph(q, .58, .84); fo.location = (0, mix(-.0, .012, 1) + .0, mix(.24, .03, ph(q, .22, .56))); y = mix(-.42, .04, k * k); e.location = (0, y, 1.35); s = hit(q, .84, .2); aim(c, (mix(-.42, -.34, q), mix(-1.62, -1.35, ez(q)), 1.80 + .008 * s * math.sin(t * 80)), (0, mix(-.25, 0, k), 1.38), roll=-2)
    return up

@shot
def newcard():
    office(); office_light(); [stack(None, (x, y, .76), n, i, dz=.007) for i, (x, y, n) in enumerate(((-.62, -.55, 50), (.66, -.50, 64)))]; k = card(None, "DEBIT", "#d9d6cc", "#2c4d8f"); f = Figure("clerk", loc=(0, 0, SZ + .02)); c = cam(46); spot((-.4, -1.4, 1.9), (0, -.75, .77), 16, 30, "#fff0d0")
    def up(q, t):
        x = ph(q, .15, .75); y = mix(-.42, -.65, x); k.location = (.0, y, .762); k.rotation_euler = (0, 0, .1); k.scale = (1.25,) * 3; grip(f, Vector((0, y + .012, .770)), dict(to=(-.02, y + .20, 1.27), pole=(-.6, .1, 1.1), dir=(.1, -1, -.22), palm=(0, 0, -1), curl=[.1, .12, .12, .16, .2], thumb=.2), rest("L", .25, -.35, 1.27), pose=body(t, 6 + 12 * x, 8, 0, 3, True), face=blink(fmix("dead", "stern", .8), t, (.7,)), gaze=(0, 5), tips=("finger2-3", "finger2-3", "finger3-3")); aim(c, mix((.30, -1.80, 1.50), (.16, -1.62, 1.50), ez(q)), (.0, -.34, mix(.96, .87, ez(q))), roll=2)
    return up

@shot
def debit():
    dim("#10141b", .5); box(3, 3, .04, mat("#8a8676", .5), (0, 0, -.021), bev=0); k = card(None, "DEBIT", "#d9d6cc", "#2c4d8f"); a = area((-.3, .2, .3), (0, 0, 0), 2.6, .12, "#ffe0b0"); area((.3, -.2, .3), (0, 0, 0), 2.2, .2, "#8fb0ff"); c = cam(60)
    def up(q, t): a.location = (mix(-.35, .25, ez(q)), .2, .28); x = ez(q); aim(c, mix((-.03, -.25, .22), (.006, -.185, .20), x), mix((.004, -.006, 0), (.004, -.010, 0), x), roll=mix(-8, 3, x), fstop=11, focus=(.015, -.01, 0))
    return up

@shot
def readers():
    """Everybody at the bank reads. The lens really bends the light, so her eye is as big as it looks."""
    office(); office_light(); d = contract(title="NEW AGREEMENT"); d["root"].location = (0, -.62, .7625); d["root"].rotation_euler = (0, 0, PI); fs = [Figure("clerk", loc=(0, 0, SZ + .02)), Figure("lawyer", loc=(-.33, .30, -.10), turn=14), Figure("junior", loc=(.33, .30, -.16), turn=-14)]; gl = [glass(None, .052) for _ in range(3)]; area((-.5, -1.9, 1.7), (0, 0, 1.2), 16, .6, "#ffe2b8"); spot((0, -.9, 2.2), (0, -.5, .78), 40, 40, "#fff3d8"); c = cam(52)
    def up(q, t):
        for i, (f, g) in enumerate(zip(fs, gl)):
            ps = body(t, (6, 26, 26)[i], (10, 8, 8)[i], (0, 6, -6)[i], (4, 6, -6)[i], i == 0, ph_=i); fc = blink({**FACES["focus"], "eye-right-slit": 0, "eye-right-opened-up": .9} if i == 0 else FACES["focus"], t, (1.0 + i * .45,)); gz = (8 * math.sin(t * 3.1 + i), 10); L = rest("L", .19, -.42, 1.295, pole=(.75, .1, 1.45), dir=(-.35, -1, -.05)) if i == 0 else rest("L", .16, -.38, .95); f.pose(ps, {"L": L}, fc, gz)
            v = np.array([p.co for p in f.obs["HighPolyEyes"].data.vertices]); e = f._m() @ Vector(v[v[:, 0] < v[:, 0].mean()].mean(0)); k = ph(q, .0, .28) if i == 0 else 1
            if i == 0: w = e + Vector((.004 + .006 * math.sin(t * 2), -mix(.30, .105, k), mix(-.12, .0, k))); g.rotation_euler = (PI / 2, 0, 0); hd = w + Vector((0, .0, -.165)); dr, pm = (.15, -.35, .9), (.7, -.6, -.2)
            else: w = e + Vector((.02 * math.sin(t * 1.7 + i), -.20, -.16 + .01 * math.sin(t * 2.3))); g.rotation_euler = (PI / 2 - .75, 0, 0); hd = w + Vector((0, -.11, -.125)); dr, pm = (.15, -.2, .9), (.7, -.6, -.2)
            g.location = w; hd = hd + Vector((-.045, .055, -.045)); f.pose(ps, {"R": dict(to=f.L(hd), pole=(-.7, .0, .8 if i else 1.35), dir=dr, palm=pm, curl=.72, thumb=.9), "L": L}, fc, gz)
        aim(c, mix((.10, -2.35, 1.42), (-.03, -1.80, 1.34), ez(q * 1.25)), (-.01, -.12, 1.12), roll=mix(2, -1, q))
    return up


@shot
def theend():
    """He waits, pen in hand, next to a scanner."""
    office(); office_light(.8); f = Figure("man", "court", loc=(0, 0, SZ + .02)); s = scanner(loc=(.40, -.62, .76), rot=.25); d = contract(title="NEW AGREEMENT"); d["root"].location = (-.10, -.60, .7625); d["root"].rotation_euler = (0, 0, PI); pn = empty(); cyl(.0045, .14, mat("#14213f", .3, coat=.6), parent=pn); cyl(.0046, .02, mat("#b8933f", .25, 1), (0, 0, .03), parent=pn); area((-.9, -1.6, 1.8), (0, 0, 1.2), 26, .5, "#ffd9ac"); area((1.0, .6, 1.8), (0, 0, 1.2), 24, .4, "#7fa8ff"); c = cam(50)
    def up(q, t):
        k = ph(q, .35, .6); w = Vector((-.10 + .030 * lin(q, 0, .5) + .004 * math.sin(t * 30) * (q < .5), -.58 + .006 * math.sin(t * 23) * (q < .5), .765 + .05 * ph(q, .52, .7))); pn.rotation_euler = (.50, -.45, 0); ax_ = pn.rotation_euler.to_matrix() @ Vector((0, 0, 1)); pn.location = w + ax_ * .070; grip(f, w + ax_ * .032, dict(to=(-.2, -.42, 1.30), pole=(-.7, .1, 1.2), dir=(.35, -.85, -.35), palm=(.55, .1, -.8), curl=[.2, .5, .6, .7, .75], thumb=.8), rest("L", .20, -.44, 1.27, curl=.15), pose=body(t, mix(18, 6, k), mix(14, 2, k), 10 * k, 4 * k, True), face=blink(fmix("none", "smug", k), t, (.25, 1.1)), gaze=(mix(0, 10, k), mix(16, 0, k)), tips=("finger1-3", "finger2-3")); aim(c, mix((-.26, -1.75, 1.30), (-.18, -1.42, 1.26), ez(q)), (.03, -.20, .99), roll=2, fstop=4, focus=(0, -.14, 1.18))
    return up


# (line, word) where each shot begins
CUTS = [("rewrite", 0, 0), ("signed", 0, 3), ("hero", 0, 7), ("block", 1, 0), ("letter", 1, 2), ("advert", 1, 8), ("percent", 2, 4), ("tiny", 2, 9), ("bin_", 3, 0), ("scanner_", 3, 6), ("scanlight", 4, 0), ("terms", 5, 0), ("creative", 6, 0), ("fine", 6, 4), ("cash9", 6, 11), ("cut", 7, 0), ("double", 8, 0), ("signs", 9, 0),
        ("mails", 9, 4), ("office_", 10, 0), ("unread", 10, 8), ("card_lands", 11, 0), ("overdue", 12, 0), ("kill", 12, 7), ("court_", 12, 13), ("slide", 13, 0), ("realize", 13, 5), ("signature", 13, 9), ("judge_", 14, 0), ("pays", 15, 0), ("door", 16, 0), ("page", 17, 0), ("clause", 18, 0), ("bill", 18, 4), ("lookup", 19, 5),
        ("wall", 19, 9), ("tweet", 20, 0), ("bars", 20, 10), ("evidence", 21, 0), ("dropped", 22, 0), ("secret", 22, 7), ("newcard", 23, 0), ("debit", 24, 0), ("theend", 25, 0), ("readers", 25, 4)]

def plan(words):
    L = words["lines"]; at = [0.0 if i == 0 else L[l]["words"][w][1] - .03 for i, (_n, l, w) in enumerate(CUTS)]; end = words["total"]; f = [round(a * FPS) for a in at] + [round(end * FPS)]
    ws = [w for l in L for w in l["words"]]   # q = where each word of the shot begins, 0..1
    return [{"shot": c[0], "f0": a, "f1": b, "q": [round((w[1] * FPS - a) / (b - a), 3) for w in ws if a - 2 <= w[1] * FPS < b - 1]} for c, a, b in zip(CUTS, f, f[1:])]

# The picture moved up (part of its height) and the lens widened, so that what matters stays over the captions and the app's own text
FRAME = {"hero": (.10, 1), "unread": (.13, 1), "rewrite": (.07, 1), "signed": (.10, 1), "realize": (.11, 1), "signature": (.10, 1), "bill": (.12, 1), "clause": (.06, 1), "mails": (.05, 1), "double": (.04, 1), "advert": (.06, 1), "percent": (.10, 1), "page": (.08, 1), "scanner_": (.20, .74), "creative": (.12, 1), "signs": (.08, 1), "office_": (.13, 1), "card_lands": (.27, .84), "overdue": (.05, 1), "kill": (.24, .80), "readers": (.10, 1), "slide": (.12, 1), "judge_": (.17, 1), "wall": (.10, 1), "evidence": (.17, 1), "dropped": (.12, 1), "theend": (.06, 1), "newcard": (.18, 1)}

def render(pl, ks, out, scale, samples, only=()):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); by = {}
    for k in ks:
        p = next(p for p in pl if p["f0"] <= k < p["f1"])
        if not only or p["shot"] in only: by.setdefault(p["shot"], (p, []))[1].append(k)
    for name, (p, fr) in by.items():
        t0 = time.time(); CUR["q"] = p["q"]; reset(); up = S[name](); lens0 = bpy.context.scene.camera.data.lens; s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, round(100 * scale); r.use_persistent_data = True; cy = s.cycles; cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transparent_max_bounces, cy.transmission_bounces = 6, 3, 3, 12, 4; cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False; cy.seed = 7
        s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = .95; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 95
        for k in fr:
            t = (k - p["f0"]) / FPS; up((k - p["f0"]) / max(1, p["f1"] - p["f0"] - 1), t); up_, wide = FRAME.get(name, (0, 1)); cd = s.camera.data; cd.shift_y = -up_
            if wide != 1: cd.lens = lens0 * wide
            r.filepath = str(out / f"{k:05d}.jpg"); bpy.ops.render.render(write_still=True)
        print(f"SHOT {name} {len(fr)} frames {(time.time() - t0) / len(fr):.1f} s each", flush=True)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--words", required=True); a.add_argument("--out", default="frames"); a.add_argument("--frames", default="::1"); a.add_argument("--scale", type=float, default=1); a.add_argument("--samples", type=int, default=20); a.add_argument("--look", type=int, default=0); a.add_argument("--only", default=""); a.add_argument("--part", default="0/1"); a.add_argument("--plan", action="store_true"); a = a.parse_args(); pl = plan(json.loads(Path(a.words).read_text()))
    if a.plan: (Path(a.words).parent / "plan.json").write_text(json.dumps(pl)); print(len(pl), "shots,", pl[-1]["f1"] / FPS, "s"); [print(f"{p['f0'] / FPS:6.2f} {(p['f1'] - p['f0']) / FPS:5.2f} {p['shot']}") for p in pl]; sys.exit()
    n = pl[-1]["f1"]
    if a.look: ks = [int(p["f0"] + (i + .5) / a.look * (p["f1"] - p["f0"])) for p in pl for i in range(a.look)]; i, m = map(int, a.part.split("/")); shots = [p["shot"] for p in pl][i::m]; only = [x for x in (a.only.split(",") if a.only else shots) if x in shots]; ks = [k for k in ks if only]
    else: s0, s1, s2 = (a.frames.split(":") + ["", ""])[:3]; ks = list(range(int(s0 or 0), int(s1 or n), int(s2 or 1))); only = a.only.split(",") if a.only else ()
    if ks: render(pl, ks, a.out, a.scale, a.samples, only)
