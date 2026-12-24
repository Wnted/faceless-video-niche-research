"""The shots of the bank story and the renderer.
  python src/bank_shots.py --words work/words.json --plan                         list of shots with times
  python src/bank_shots.py --words work/words.json --out frames --frames 3::20    every 20th frame from the 3rd
  python src/bank_shots.py --words work/words.json --out look --look 2 --scale .3 --samples 12 [--only a,b]   small pictures of every shot
A shot is a function that builds its set once and returns up(q, t): q runs from 0 to 1 over the shot, t in seconds."""
import argparse, json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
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

S = {}
CUR = {"q": []}   # the shot being drawn; W(i, x) = the moment its word i is said
def W(i, x=.4): return CUR["q"][i] if i < len(CUR["q"]) else x
def shot(f): S[f.__name__] = f; return f


# ---------------------------------------------------------------- his flat
def desk(lamp_on=True, glow="#8fb8e6", mon=True):
    flat(); dim("#0d1420", .35); mo = mon and monitor(loc=(.17, -.84, .76), rot=PI + .12, glow=glow, s=3.2)
    if lamp_on: lamp(loc=(.56, -.52, .76), at=(-.55, -.05, 0), power=22)
    keyboard(loc=(0, -.55, .762)); mug(loc=(-.42, -.50, .76)); stack(None, (-.62, -.78, .76), 9, 3); area((-1.1, .3, 2.1), (0, 0, 1.2), 14, .8, "#5f8fe0"); area((.1, -.80, 1.12), (0, 0, 1.15), 3.4, .34, "#a9ccff"); return mo

@shot
def hook():
    desk(); f = Figure("man", loc=(0, 0, SZ)); area((-1.0, -1.3, 1.7), (0, -.1, 1.15), 9, .5, "#ffd3a6"); c = cam(60)
    def up(q, t):
        look = ph(q, .34, .46) - ph(q, .72, .82); k = math.sin(t * 23) * .5 + .5; k2 = math.sin(t * 19 + 1) * .5 + .5
        f.pose(body(t, 12, 3 - 3 * look, -8 + 26 * look, 0, True), {"L": rest("L", .12, -.47, 1.29 + .012 * k, curl=.45 + .12 * k), "R": rest("R", .12, -.47, 1.29 + .012 * k2, curl=.45 + .12 * k2)}, blink(fmix("sly", "grin", ph(q, .55, .85)), t, (.62,)), (30 * look, 5 - 5 * look))
        aim(c, mix((-.34, -1.62, 1.24), (-.24, -1.22, 1.22), ez(q)), (.0, -.10, 1.05), roll=-2, focus=(0, -.2, 1.15), fstop=3.5)
    return up

@shot
def signed():
    dim("#1b2222", .5); box(3, 3, .04, wood("#3b2314", .35), (0, 0, -.021), bev=0); contract(rows=[("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")], signed=1)
    st = stamp(); se = seal(None, (.055, -.098, .0022), .03); f = Figure("clerk", loc=(0, .60, -1.02), turn=0); area((-.5, .3, .6), (0, 0, 0), 9, .4, "#ffe2b8"); area((.7, -.2, .5), (0, 0, 0), 4, .4, "#8fb7ff"); c = cam(55); L = f.root
    def up(q, t):
        h0 = min(.55, W(3)); z = drop(q, h0, .16, .13) if q < h0 + .24 else .13 * ph(q, h0 + .24, h0 + .5); st.location = (.055, -.098, .003 + z); se.scale = (1, 1, 1) if q >= h0 else (.001,) * 3; h = Vector((.055, -.098, .003 + z + .062)) - Vector(f.root.location)
        f.pose(body(t, 40, 10), {"R": dict(to=tuple(h + Vector((-.008, .088, .066))), pole=(-.6, 0, 1.0), dir=(.05, -.97, -.22), palm=(.25, -.2, -.95), curl=.72, thumb=.9), "L": dict(to=(.5, 0, .9))}); s = hit(q, h0, .2)
        aim(c, (-.10 + .004 * s * math.sin(t * 90), -.44, .34 + .006 * s * math.sin(t * 77)), (.025, -.075, .035), focus=(.05, -.1, .01), fstop=5.6, lens=48 + 6 * ez(q))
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

@shot
def advert():
    dim("#141a22", .6); flat(); e = empty((.0, -.36, .985), (math.radians(74), 0, 0)); w, h = .21, .297; sheet(w, h, mat("#b8191b", .35, coat=.5), parent=e, curl=.05); z = .012
    text("A CARD FOR YOU", .0165, mat("#f4e9d2", .5, emit=.15), (0, .118, z), parent=e, f=BLACK); text("ONLY", .017, mat("#ffd66b", .5, emit=.2), (0, .086, z), parent=e, f=BLACK); text("12.9%", .058, mat("#ffffff", .5, emit=.35), (-.007, .040, z), parent=e, f=BLACK); text("*", .04, mat("#ffd66b", .5, emit=.3), (.088, .050, z), parent=e, f=BLACK); k = card(e); k.location = (0, -.052, z + .004); k.rotation_euler = (0, 0, .14); text("* see the tiny print", .0062, mat("#f0c9bd", .6, emit=.1), (0, -.135, z), parent=e, f=SANS)
    f = Figure("man", loc=(0, 0, SZ)); area((-.6, -1.2, 1.7), (0, -.2, 1.1), 14, .5, "#ffd9b0"); area((.9, .5, 1.9), (0, 0, 1.2), 22, .5, "#6b9cf2"); c = cam(60)
    def up(q, t):
        f.pose(body(t, 4, 12, 0, 6, True), {sd: dict(to=(s * .150, -.225, 1.40), pole=(s * .6, .1, 1.0), dir=(-s * .15, -.75, .65), palm=(-s * 1, 0, .1), curl=.45, thumb=.5) for sd, s in (("L", 1), ("R", -1))}, blink(fmix("hm", "smile", ph(q, .2, .7)), t, (.9,)), (0, 14)); aim(c, mix((.14, -1.62, 1.30), (.05, -1.32, 1.24), ez(q)), (0, -.3, 1.04), roll=mix(-3, 1, q), fstop=5, focus=(0, -.34, 1.05))
    return up

def glass(parent, r=.05):
    e = empty(parent=parent); b = mat("#1d1e21", .3, metal=.6); tube([(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, 6.2832, 49)], .005, mat("#b08b45", .25, 1), e); tube([(0, -r - .003, 0), (0, -r - .11, 0)], .008, b, e); return e

@shot
def tiny():
    dim("#12151c", .5); box(3, 3, .04, wood("#3b2314", .35), (0, 0, -.021), bev=0); contract(small=True); g = glass(None, .046); p = cyl(.045, .001, paper("#e6e0cf"), (0, 0, .02), parent=g, bev=0); p.location = (0, 0, -.001); m = ink(); lines = [("the actual rate is", .0072, .021, m, SERIF), ("45%", .031, .000, ink("#a5140e"), BLACK), ("a year, and good luck", .0066, -.022, m, SERIF)]
    for s, z, y, mm, ff in lines: text(s, z, mm, (0, y, .0005), parent=g, f=ff)
    f = Figure("man", loc=(.12, -.62, -1.02), turn=180); area((-.4, .4, .5), (0, 0, 0), 7, .3, "#ffd9a6"); area((.6, .1, .5), (0, 0, 0), 3, .4, "#7fa8ff"); c = cam(60)
    def up(q, t):
        x = ph(q, .0, .42); g.location = mix((.11, -.08, .045), (.0, .025, .045), x); s = 1 + .25 * ph(q, .45, .6); g.scale = (s, s, 1); w = Vector(g.location) + Vector((0, -.12 * s, 0)); l = f.root.matrix_world.inverted() @ w if False else Vector((-(w.x - .12), -(w.y + .62), w.z + 1.02))
        f.pose(body(t, 35, 10), {"R": dict(to=(l.x - .03, l.y + .095, l.z + .035), pole=(-.6, 0, .9), dir=(.25, -.95, -.25), palm=(.2, 0, -1), curl=.75), "L": dict(to=(.45, 0, .9))}); aim(c, mix((-.06, -.30, .44), (.0, -.16, .30), ez(q)), mix((.03, -.02, .02), (0, .022, .04), x), fstop=5.6, focus=(0, .02, .045))
    return up

@shot
def bin_():
    dim("#0d1118", .5); box(4, 4, .04, mat("#6a675c", .5, var=.2, scale=20), (0, 0, -.02), bev=0); m = mat("#565b60", .3, metal=1, bump=.05, scale=200); lathe([(0, .005), (.12, .005), (.155, .33), (.162, .335), (.155, .34), (.148, .33), (.115, .012), (0, .012)], m); [crumple(None, (.085 * math.cos(a) * r, .085 * math.sin(a) * r, z), .05, int(a * 10 + z * 100)) for a, r, z in ((0, 1, .25), (2, 1, .24), (4, 1.0, .26), (1, .3, .29), (3, .8, .19), (5.2, .9, .2))]
    e = [envelope() for _ in range(4)]; area((-.8, -.7, 1.4), (0, 0, .3), 26, .4, "#ffd9a6"); area((1, .5, .9), (0, 0, .3), 14, .5, "#6b96ea"); c = cam(45)
    def up(q, t):
        for i, o in enumerate(e): at = .22 + .2 * i; h = drop(q, at, .75, .2); o.location = (-.02 + .035 * (i % 2), .02 * i - .03, .335 + .012 * i + h); o.rotation_euler = (.35 - .1 * i + h * 2, .3 * (-1) ** i, i * 1.3 + h * 3)
        aim(c, mix((-.50, -.92, .86), (-.40, -.80, .74), ez(q)), (0, 0, .32), roll=3)
    return up

@shot
def scanner_():
    dim("#0a0e16", .35); flat(); s = scanner(loc=(0, -.62, .76)); f = Figure("man", loc=(0, .02, -.12)); area((-.8, -1.5, 1.7), (0, -.6, .8), 20, .4, "#ffcb98"); area((1.1, .5, 1.6), (0, -.1, 1.3), 26, .4, "#5b8df0"); l = area((0, -.62, .845), (0, -.3, 2), .01, .22, "#c9f3ff"); c = cam(36)
    def up(q, t):
        o = ph(q, .18, .7); s["lid"].rotation_euler = (math.radians(-0 - 62 * o) * -1, 0, 0); s["bar"].location = (0, mix(-.13, .17, .5 + .5 * math.sin(t * 5)), .0735); l.data.energy = 9 * o
        f.pose(body(t, 24, 14, 0, 0), {"L": rest("L", .23, -.36, .93, curl=.3), "R": rest("R", .23, -.36, .93, curl=.3)}, blink(fmix("focus", "grin", o), t, (1.2,)), (0, 16)); aim(c, mix((-.16, -1.62, .86), (-.10, -1.42, .92), ez(q)), (0, -.3, 1.10), roll=-2)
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
    st = [box(.11, .004, .001, emis("#b01810", 1.3), (0, ROWY[i] - .006, z + .0006), parent=d, bev=0) for i in range(3)]; box(3, 1, .04, wood("#4d2f1c"), (0, -.3, -.02), bev=0); keyboard(loc=(0, -.28, 0)); area((-.8, -.5, .9), (0, 0, .3), 7, .3, "#ffb877"); c = cam(50); at = (W(1), W(3), W(6)); cuts = (0, W(2) - .01, W(4) - .01, 1)
    def up(q, t):
        w = sum(q >= a for a in cuts[1:3])
        for i in range(3): k = ph(q, at[i] - .01, at[i] + .05); old[i].hide_render = q >= at[i]; st[i].hide_render = q >= at[i] or q < at[i] - .09; st[i].scale = (max(.01, lin(q, at[i] - .09, at[i] - .02)), 1, 1); new[i].hide_render = q < at[i]; s = 1 + .9 * (1 - k); new[i].scale = (s, s, 1)
        x = lin(q, cuts[w], cuts[w + 1]); zc = .335 + ROWY[w]; loc = ((-.09, -.50, zc + .02), (.09, -.46, zc + .03), (-.05, -.42, zc - .02))[w]; aim(c, (loc[0], loc[1] + .10 * ez(x), loc[2]), (0, 0, zc - .012), roll=(-5, 4, -2)[w])
    return up

@shot
def nolimit():
    desk(); f = Figure("man", loc=(0, .06, SZ)); c = cam(50)
    def up(q, t): k = ph(q, .1, .6); f.pose(body(t, mix(10, -10, k), mix(2, -6, k), 6, 4 * k, True), {"L": dict(to=mix((.12, -.47, 1.28), (.10, .02, 1.02 + .47 + .32), k), pole=(.7, .1, 1.5), dir=(-.7, .5, .3), palm=(0, .5, -.8), curl=.3), "R": dict(to=mix((-.12, -.47, 1.28), (-.10, .02, 1.02 + .47 + .32), k), pole=(-.7, .1, 1.5), dir=(.7, .5, .3), palm=(0, .5, -.8), curl=.3)}, fmix("focus", "grin", k), (0, 0)); aim(c, mix((.38, -1.75, 1.12), (.32, -1.6, 1.1), q), (0, 0, 1.12), fstop=4, focus=(0, -.1, 1.2))
    return up

@shot
def creative():
    desk(); g = mug(None, c="#8a2f22"); f = Figure("man", loc=(0, 0, SZ)); c = cam(70)
    def up(q, t):
        k = ph(q, .05, .45); h = mix((-.22, -.42, .88), (-.085, -.32, .965), k); g.location = h; g.rotation_euler = (0, 0, PI); w = Vector(h) + Vector((-.085, .035, .02 - SZ)); f.pose(body(t, 6, 0, -8 * k, -4, True), {"R": dict(to=tuple(w), pole=(-.6, 0, 1.2), dir=(.75, -.6, .05), palm=(.6, .75, 0), curl=.55), "L": rest("L", .15, -.45, 1.27)}, fmix("sly", "hm", ph(q, .6, 1)), (14, -2)); aim(c, mix((-.40, -1.50, 1.24), (-.30, -1.28, 1.22), ez(q)), (-.0, -.1, 1.10), roll=2, fstop=2.8, focus=(0, -.12, 1.18))
    return up

@shot
def fine():
    """The bank gets a parking ticket."""
    dim("#17233d", .6); st = mat("#7c7a72", .85, bump=.15, scale=12, var=.1); box(30, 20, .2, mat("#aeb9ca", .9, bump=.5, scale=2), (0, -6, -.1), bev=0); box(9, 2, 7, st, (0, 2, 3.5), bev=.05); [box(6 - .5 * i, .5, .18, st, (0, .55 - .35 * (2 - i) + .1, .09 + .18 * i), bev=.02) for i in range(3)]
    for x in (-2.3, -1.15, 1.15, 2.3): lathe([(.30, .5), (.30, .62), (.235, .68), (.20, 4.3), (.27, 4.4), (.27, 4.5)], st, (x, .55, 0)); box(.66, .66, .16, st, (x, .55, .56), bev=.02); box(.62, .62, .14, st, (x, .55, 4.55), bev=.02)
    box(6, 1.3, .5, st, (0, .55, 4.87), bev=.03); text("BANK", .5, mat("#c79a3e", .3, 1), (0, -.13, 4.86), (PI / 2, 0, 0), ext=.03, f=BLACK); d = wood("#2c1810", .35); box(1.5, .1, 2.9, d, (0, .98, 1.95)); [box(.55, .05, 1.1, wood("#3a2115", .35), (x, .92, z), bev=.03) for x in (-.36, .36) for z in (1.3, 2.6)]; [cyl(.03, .5, mat("#b98f3c", .25, 1), (x, .86, 1.9)) for x in (-.08, .08)]
    e = empty(); box(.86, .012, 1.12, mat("#e4ddc6", .85, emit=.22), parent=e, bev=0); r = mat("#a9140d", .7, emit=.1); z = -.0075; e.scale = (1.35, 1, 1.35); text("FINE", .24, r, (0, z, .33), (PI / 2, 0, 0), e, BLACK); text("$90,000", .175, ink(), (0, z, .04), (PI / 2, 0, 0), e, BLACK); text("each time the Bank\nbreaks the rules", .07, ink(), (0, z, -.28), (PI / 2, 0, 0), e, SERIFB)
    spot((-2.5, -4, 5), (0, 1, 2.2), 1500, 60, "#ffb56a", r=.2); spot((4, -5, 7), (0, 1, 3), 1200, 60, "#7ba4f0", r=.4); [point((x, .1, 1.0), 30, "#ffb56a") for x in (-1.7, 1.7)]; sn = snow(260, (-4, -2.2, 0), (4, .1, 6), r=.011); c = cam(42)
    def up(q, t): sn(t); k = lin(q, .25, .38); e.location = (.02, mix(-4.0, .82, k * k), mix(1.6, 2.15, k)); e.rotation_euler = (0, mix(-1.2, .07, k), 0); s = hit(q, .38, .15); x = ph(q, .42, .8); aim(c, mix((-.7 + .02 * s * math.sin(t * 80), -8.2, 1.3), (-.15, -2.5, 1.95), x), mix((0, .5, 2.75), (0, .8, 2.0), x), roll=mix(-3, 1, x))
    return up

def pile(n, seed):
    """Places for bundles of 10,000 dollars, nine to a heap: [(x, y, z, turn)]."""
    q = random.Random(seed); return [((i % 3 - 1) * .0 + q.uniform(-.01, .01) + (0 if n == 9 else (-.095 if i < 9 else .095)), (i % 3 - 1) * .074 + q.uniform(-.004, .004), i % 9 // 3 * .0168, q.uniform(-.10, .10)) for i in range(n)]
def cash_table():
    dim("#0e131b", .4); box(4, 3, .04, wood("#3b2314", .32), (0, 0, -.021), bev=0); area((-.9, -.4, 1.1), (0, 0, .1), 26, .35, "#ffcf95"); area((1.0, .5, .9), (0, 0, .1), 24, .5, "#6d9bf0")

@shot
def cash9():
    cash_table(); pl = pile(9, 1); o = [cash(None, i) for i in range(9)]; c = cam(50)
    def up(q, t):
        for i, (x, y, z, r) in enumerate(pl): at = .10 + .075 * i; h = drop(q, at, .6, .16); o[i].location = (x, y, z + h); o[i].rotation_euler = (h * .8, h * .5, r + h)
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
    f = Figure("clerk", loc=(.1, -.62, -1.16), turn=180); area((-.5, -.3, .6), (0, 0, 0), 9, .5, "#ffd9b0"); area((.5, .5, .5), (0, 0, 0), 7, .5, "#9dbcff"); c = cam(60)
    def up(q, t):
        k = ph(q, .30, .46); op = mix(17, 1, k); s["root"].location = (.0, mix(-.105, -.06, ph(q, 0, .4)), .0045); s["a"].rotation_euler = (0, 0, math.radians(op)); s["b"].rotation_euler = (0, 0, math.radians(-op)); g = ph(q, .44, .62); fall = max(0, q - .5); a.location = (.012 * g, 0, -.0004 - fall * .16); b.location = (-.012 * g, 0, -.0004 - fall * .16); a.rotation_euler = (0, .5 * g, -.25 * g); b.rotation_euler = (0, -.5 * g, .25 * g)
        f.pose(body(t, 30, 10), {"R": dict(to=f.L((.0, s["root"].location.y - .155, .022)), pole=(-.7, 0, .9), dir=(0, -1, -.12), palm=(.9, 0, -.4), curl=.62), "L": dict(to=(.5, 0, .9))}); aim(c, mix((-.07, -.27, .34), (-.05, -.21, .27), ez(q)), (0, -.02, 0), fstop=11, focus=(0, 0, 0), roll=-5)
    return up

@shot
def double():
    """Eighteen bundles: the fine twice."""
    cash_table(); pl = pile(18, 2); o = [cash(None, i) for i in range(18)]; c = cam(35)
    def up(q, t):
        for i, (x, y, z, r) in enumerate(pl): h = 0 if i < 9 else drop(q, .16 + .012 * (i - 9), 1.0, .20); o[i].location = (x, y, z + h); o[i].rotation_euler = (h * .3, h * .2, r + h * .4)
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
    dim("#141f38", .6); box(20, 20, .2, mat("#b3bfd1", .9, bump=.6, scale=2.5), (0, 0, -.1), bev=0); wl = mat("#5b5048", .95, bump=.4, scale=7, var=.2); box(12, .4, 6, wl, (0, 1.0, 3), bev=0); b = mat("#1c3f7c", .4, coat=.4, bump=.03, scale=80); box(.46, .34, .62, b, (0, .62, 1.22), bev=.04); box(.48, .36, .05, b, (0, .62, 1.55), bev=.02); box(.50, .38, .045, mat("#d5deeb", .9, bump=.3, scale=20), (0, .62, 1.59), bev=.02); box(.34, .02, .035, mat("#02040a", .9), (0, .447, 1.42), bev=0); box(.36, .05, .012, b, (0, .43, 1.45), (.5, 0, 0)); text("MAIL", .11, mat("#e8e4d6", .5), (0, .446, 1.2), (PI / 2, 0, 0), f=BLACK, ext=.002); [box(.05, .05, 1, b, (x, .62, .5)) for x in (-.18, .18)]
    e = envelope(c="#ddd6c2", face="TO: THE BANK"); f = Figure("man", "court", loc=(.40, -.10, 0), turn=212); spot((-1.6, -1.6, 4), (0, .5, 1.3), 420, 50, "#ffb56a", r=.12); area((2.4, -1.5, 2.6), (.2, 0, 1.4), 60, 1, "#6f9cf0"); sn = snow(240, (-1.6, -.30, .2), (1.6, .8, 3.2), r=.0045); c = cam(46)
    def up(q, t):
        sn(t); k = ph(q, .15, .62); y = mix(.16, .50, k); e.location = (0, y, 1.42); e.rotation_euler = (0, 0, PI / 2); e.scale = (1, 1, 1); l = f.L((.06, min(y, .44) - .18, 1.435))
        f.pose(body(t, 6, 6, 8), {"L": dict(to=l, pole=f.L((.9, .1, 1.0)), dir=f.Ld((-.15, 1, -.05)), palm=f.Ld((0, 0, -1)), curl=.3), "R": dict(to=(-.27, -.05, .86))}, fmix("sly", "smile", k), (0, 6)); aim(c, mix((-1.25, -1.35, 1.62), (-1.05, -1.05, 1.60), ez(q)), (.20, .18, 1.38), roll=-2)
    return up


# ---------------------------------------------------------------- the bank
def towers(): [stack(None, (x, y, .76), n, i, dz=.007) for i, (x, y, n) in enumerate(((-.52, -.62, 62), (.50, -.60, 74), (-.76, -.48, 95), (.76, -.42, 88), (.40, -.90, 30), (-.40, -.92, 24)))]
def office_light(k=1): k *= .62; dim("#18211f", .4); area((-.9, -.4, 2.7), (-.5, -.4, 0), 70 * k, .3, "#dcffe6", 1.3); area((.9, -.4, 2.7), (.5, -.4, 0), 70 * k, .3, "#dcffe6", 1.3); area((-.7, -2.0, 1.8), (0, 0, 1.1), 13, .6, "#ffd9ac")

@shot
def office_():
    office(); office_light(); towers(); st = stamp(); d = contract(); d["root"].location = (0, -.52, .7625); f = Figure("clerk", loc=(0, 0, SZ + .02)); c = cam(36)
    def up(q, t):
        k = abs(math.sin(t * 5.2)); z = .005 + .10 * k; st.location = (-.02, -.55, .762 + z); h = (-.02 - .008, -.55 + .088, .762 + z + .128 - SZ - .02); f.pose(body(t, 4, 6, 0, -5, True), {"R": dict(to=h, pole=(-.6, .1, 1.3), dir=(.05, -.97, -.22), palm=(.25, -.2, -.95), curl=.72, thumb=.9), "L": rest("L", .22, -.4, 1.27)}, FACES["dead"], (0, 6)); aim(c, mix((-.4, -2.7, 1.62), (-.22, -1.95, 1.42), ez(q)), (0, -.1, 1.10), roll=0)
    return up

@shot
def unread():
    ck = office(); office_light(); towers(); st = stamp(); f = Figure("clerk", loc=(0, 0, SZ + .02)); d = contract(); d["root"].location = (0, -.52, .7625); c = cam(66)
    def up(q, t):
        k = abs(math.sin(t * 5.2 + .6)); z = .005 + .10 * k; st.location = (-.02, -.55, .762 + z); h = (-.02 - .008, -.55 + .088, .762 + z + .128 - SZ - .02); g = ph(q, .1, .3); fc = {**FACES["dead"], "mouth-open": .75 * ph(q, .52, .68) * (1 - ph(q, .82, .95)), "eye-left-closure": .42 + .4 * ph(q, .5, .7) * (1 - ph(q, .85, .95)), "eye-right-closure": .42 + .4 * ph(q, .5, .7) * (1 - ph(q, .85, .95))}
        f.pose(body(t, 8, mix(8, -8, g), -24 * g, -8 * g, True), {"R": dict(to=h, pole=(-.6, .1, 1.3), dir=(.05, -.97, -.22), palm=(.25, -.2, -.95), curl=.72, thumb=.9), "L": rest("L", .22, -.4, 1.27)}, fc, (-22 * g, -10 * g)); aim(c, mix((-.32, -1.62, 1.22), (-.24, -1.32, 1.22), ez(q)), (-.02, -.12, 1.07), roll=-3, fstop=4, focus=(0, -.15, 1.18))
    return up

@shot
def card_lands():
    desk(mon=False); k = card(); f = Figure("man", loc=(0, .12, SZ - .02)); c = cam(48); spot((.5, -.2, 1.5), (0, -.5, .78), 14, 40, "#ffe0b0")
    def up(q, t):
        x = lin(q, .0, .30); k.location = mix((.05, -.95, 1.25), (-.02, -.40, .786), x * x) if q < .3 else (-.02, -.40, .7865); k.rotation_euler = (mix(5.5, .0, x), 0, mix(1, .16, x)); g = ph(q, .34, .6); f.pose(body(t, mix(6, 16, g), mix(8, 10, g), 0, 0, True), {"L": rest("L", .25, -.36, 1.305, dir=(-.35, -1, -.04), curl=.18), "R": rest("R", .25, -.36, 1.305, dir=(.35, -1, -.04), curl=.18)}, blink(fmix({"eyebrows-left-up": .9, "eyebrows-right-up": .9, "eye-left-opened-up": .45, "eye-right-opened-up": .45, "mouth-pursing": .3}, "grin", ph(q, .5, .8)), t, (.95,)), (0, 18)); aim(c, mix((.18, -1.42, 1.26), (.10, -1.22, 1.16), ez(q)), (0, -.15, 1.00), roll=4)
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
    dim("#131a19", .5); office_light(.6); m = mat("#3a3d3f", .4, bump=.04, scale=500); box(3, 3, .04, mat("#8a8676", .5), (0, 0, -.02), bev=0); box(.40, .24, .20, m, (0, 0, .10), bev=.02); box(.42, .26, .05, mat("#22252a", .35), (0, 0, .225), bev=.012); box(.24, .014, .004, mat("#000000", 1), (0, 0, .2505), bev=0); box(.02, .02, .004, mat("#d0261a", .4, emit=5), (.17, -.08, .251), bev=0); k = card(); cut_ = box(.2, .2, .2, None, (0, 0, .35), bev=0); cut_.hide_render = cut_.hide_viewport = True
    for ch in k.children:
        if ch.type == "MESH": b = ch.modifiers.new("c", "BOOLEAN"); b.object, b.operation, b.solver = cut_, "INTERSECT", "EXACT"
    box(.26, .004, .018, mat("#000000", 1), (0, -.1205, .13), bev=0); st = [box(.0036, .0008, .075, mat("#24508f", .35, emit=.05), (0, 0, 0), bev=0) for i in range(19)]; f = Figure("clerk", loc=(-.02, .52, -.86)); spot((-.5, -.6, 1.1), (0, 0, .25), 26, 40, "#ffe2b8"); c = cam(52)
    def up(q, t):
        x = lin(q, .12, .72); z = mix(.315, .19, x) + .0015 * math.sin(t * 110) * (0 < x < 1); k.location = (.001 * math.sin(t * 90), 0, z); k.rotation_euler = (PI / 2, 0, PI / 2 * 0)
        for i, o in enumerate(st): y = max(0, x * 1.2 - .1 - .02 * (i * 7 % 5)); y = min(y, 1); o.scale = (1, 1, max(.02, y * 1.25)); o.location = ((i - 9) * .0052 * (1 + .25 * y), -.1235 - .008 * y, .131 - .047 * y); o.rotation_euler = (-.17 * y, .025 * y * math.sin(i * 5), 0); o.hide_render = y <= 0
        f.pose(body(t, 14, 18), {"R": dict(to=f.L((-.02, .075, max(z, .262) + .125)), pole=(-.6, 0, 1.2), dir=(.12, -.72, -.70), palm=(.6, -.35, -.5), curl=.6, thumb=1), "L": dict(to=(.4, 0, .95))}, FACES["dead"], (0, 14)); aim(c, mix((-.40, -1.42, .66), (-.30, -1.20, .60), ez(q)), (0, .12, .42), roll=-4)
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
@shot
def slap():
    bench_side(); d = contract(rows=[("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")], signed=2); f, g = Figure("lawyer", loc=(-.08, .12, 0)), Figure("junior", loc=(.58, .28, 0), turn=-12); area((-1.2, -2.2, 2.2), (0, 0, 1.4), 60, .8, "#ffd9ac"); c = cam(40)
    def up(q, t):
        k = lin(q, .22, .42); k = k * k; h = mix((-.18, -.34, 1.62), (-.10, -.36, .84), k); d["root"].location = (h[0] + .06, h[1] - .17, h[2] - .045 if k < 1 else .7875); d["root"].rotation_euler = (mix(.9, 0, k), 0, .06); s = hit(q, .42, .2)
        f.pose(body(t, mix(-2, 18, k), 4 * k, 0, 0), {"R": dict(to=h, pole=(-.8, .1, 1.1), dir=(.15, -1, mix(.35, -.1, k)), palm=(.1, 0, -1), curl=.12), "L": dict(to=(.30, -.12, 1.0), dir=(-.6, -.3, -.5), palm=(0, .7, 0), curl=.8)}, fmix("angry", "smug", ph(q, .5, .8)), (0, 0)); g.pose(body(t, 0, 0, -8, 0, ph_=2), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.1, -.16, 1.04), dir=(.8, -.1, .1), palm=(0, 1, 0), curl=.4)}, FACES["smug"], (-10, 0)); aim(c, (-.42 + .01 * s * math.sin(t * 90), mix(-2.75, -2.45, ez(q)), 1.38 + .012 * s * math.sin(t * 70)), (.08, 0, 1.24), roll=-2)
    return up

@shot
def realize():
    bench_side(); d = contract(signed=2, curl=-.10); d["sheet"].data.materials[0] = mat(PAPER, .85, emit=.16); f, g = Figure("junior", loc=(0, .1, 0)), Figure("lawyer", loc=(-.62, .42, 0), turn=10); area((-1.2, -2.0, 2.2), (0, 0, 1.5), 46, .8, "#ffd9ac"); c = cam(66)
    def up(q, t):
        k = ph(q, .35, .6); e = d["root"]; e.location = (.0, -.36, 1.33); e.rotation_euler = (math.radians(50) + PI, 0, 0) if False else (math.radians(38), 0, PI); f.pose(body(t, 8, 16, 0, 0), {sd: dict(to=(s * .125, -.245, 1.265), pole=(s * .6, .1, .9), dir=(-s * .1, -.85, .45), palm=(-s * .9, 0, .5), curl=.5) for sd, s in (("L", 1), ("R", -1))}, blink(fmix("hm", "dread", k), t, (.35,)), (18 * math.sin(t * 7) * (1 - k), 14)); g.pose(body(t, 0, 4, 10, 0, ph_=2), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, fmix("smug", "worry", ph(q, .6, .9)), (14, 4)); aim(c, mix((.20, -1.75, 1.68), (.12, -1.30, 1.64), ez(q)), (-.03, -.05, 1.53), roll=2, fstop=3.5, focus=(0, -.1, 1.66))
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
    bench_side(); f = Figure("man", "court", loc=(0, .06, 0)); L = [Figure(n, loc=(x, 1.35, 0), turn=t_) for n, x, t_ in (("lawyer", -.42, 10), ("junior", .38, -8))]; b = [cash(None, i) for i in range(1)]; note = [box(.156, .066, .0006, mat("#8b9c80", .85), (0, 0, 0), bev=0) for _ in range(5)]; [(box(.148, .058, .0002, mat("#a9b99c", .85), (0, 0, .0004), parent=n, bev=0), cyl(.019, .0002, mat("#6f8566", .85), (0, 0, .0006), parent=n, bev=0), [text("100", .017, ink("#24402a"), (x, y, .0008), parent=n, f=BLACK) for x, y in ((-.052, .015), (.052, -.015))]) for n in note]; b[0].location = (0, 0, -9); coins = [cyl(.0125, .002, mat("#b9a46a", .3, 1), (0, 0, -9), bev=0) for _ in range(5)]; area((-1.2, -2.0, 2.0), (0, 0, 1.3), 50, .7, "#ffd9ac"); c = cam(42)
    def up(q, t):
        n = q * 7.5
        for i, o in enumerate(note): k = cl(n - i); o.location = mix((-.14, -.30, 1.02), (-.02 + .034 * i, -.62, .7875 + .001 * i), ez(k)); o.rotation_euler = (0, 0, -.35 + .12 * i); o.location.z -= 9 * (k <= 0)
        for i, o in enumerate(coins): h = drop(q, .78 + .035 * i, .28, .12); o.location = (-.17 + .026 * i, -.70 - .012 * (i % 2), .788 + h); o.hide_render = q < .62
        p = n % 1 if n < 5 else 0; h = mix((-.16, -.22, 1.03), (-.05, -.42, .86), math.sin(p * PI)); f.pose(body(t, 14, 16, 0, 0), {"R": dict(to=h, pole=(-.7, .1, 1.0), dir=(.3, -.9, -.35), palm=(.2, 0, -1), curl=.45), "L": dict(to=(.15, -.30, 1.02), pole=(.7, .1, .9), dir=(-.5, -.8, .1), palm=(0, .1, 1), curl=.5)}, blink(FACES["smug"], t, (1.0, 2.1)), (-6, 18)); [g.pose(body(t, 4, 4, -8 * s, 0, ph_=s), {"L": dict(to=(.2, -.16, 1.18), pole=(.6, .1, 1.0), dir=(-1, 0, .1), palm=(0, 1, 0), curl=.4), "R": dict(to=(-.2, -.18, 1.12), pole=(-.6, .1, 1.0), dir=(1, 0, .1), palm=(0, 1, 0), curl=.4)}, FACES["angry"], (0, 6)) for g, s in zip(L, (-1, 1))]; near = q >= W(8) - .012; x = lin(q, W(8), 1)
        if near: aim(c, mix((-.30, -1.42, 1.22), (-.20, -1.26, 1.12), ez(x)), (-.01, -.60, .84), roll=-4, fstop=5, focus=(0, -.62, .79))
        else: aim(c, mix((.42, -2.35, 1.72), (.32, -2.05, 1.62), ez(q)), (.0, -.1, 1.20), roll=2, fstop=4, focus=(0, 0, 1.4))
    return up

@shot
def door():
    dim("#100e0c", .35); w = wood("#4a2614", .38); box(3.0, .2, 4, mat("#5d574b", .9), (-2.35, 0, 2), bev=0); box(3.0, .2, 4, mat("#5d574b", .9), (2.35, 0, 2), bev=0); box(2, .2, 1.4, mat("#5d574b", .9), (0, 0, 3.2), bev=0); box(8, 8, .1, wood("#3a2214", .3, .4), (0, -3, -.05), bev=0); box(6, .1, 5, emis("#ffe3b5", 5), (0, 2.6, 2), bev=0); [box(.09, .26, 2.5, w, (x, 0, 1.25)) for x in (-.88, .88)]; box(1.9, .26, .12, w, (0, 0, 2.5)); dr = empty((.84, 0, 0)); box(1.66 / 2, .06, 2.4, w, (-.42, 0, 1.2), parent=dr); [box(.5, .07, .8, wood("#32180d"), (-.42, 0, z), parent=dr, bev=.03) for z in (.65, 1.75)]; cyl(.03, .05, mat("#b98f3c", .25, 1), (-.74, -.05, 1.08), (PI / 2, 0, 0), dr); dl = empty((-.84, 0, 0)); box(.83, .06, 2.4, w, (.42, 0, 1.2), parent=dl); dl.rotation_euler = (0, 0, math.radians(100))
    dr.rotation_euler = (0, 0, math.radians(-62)); f = Figure("man", "court", loc=(-.05, -.75, 0), turn=180); d = contract(rows=[("INTEREST", "0%", "#8c1610")]); area((-1.8, -2.6, 2.3), (0, -.7, 1.4), 26, .8, "#7f9fd8"); c = cam(40)
    def up(q, t):
        k = ph(q, .0, .5); y = mix(-1.35, -.75, k); f.root.location = (-.05, y, .02 * abs(math.sin(q * 14)) * (1 - k)); tw = ph(q, .66, .95); f.pose(body(t, 2, 2, 62 * tw, 0, twist=14 * tw), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.25, -.16, .92), dir=(0, -.5, -1), palm=(1, 0, 0), curl=.5)}, FACES["sly"], (22 * tw, 0)); d["root"].location = (.25, y + .14, .80); d["root"].rotation_euler = (PI / 2, 0, PI / 2 + .3); aim(c, mix((.0, -3.9, 1.35), (.0, -3.3, 1.38), ez(q)), (0, -.5, 1.28))
    return up

@shot
def page():
    dim("#100e0c", .35); box(6, .1, 5, mat("#3e372d", .9, var=.2), (0, 1.6, 2), bev=0); f = Figure("man", "court", loc=(0, 0, 0)); d = contract(signed=0, curl=-.10); d2 = contract(curl=-.10, rows=[("CANCEL ME", "$180,000", "#8c1610")], title="PAGE TWO"); [x["sheet"].data.materials.__setitem__(0, mat(PAPER, .85, emit=.10)) for x in (d, d2)]; area((-1.0, -1.0, 2.0), (0, -.1, 1.70), 7, .4, "#ffd6a8"); area((1.1, .7, 2.0), (0, 0, 1.6), 30, .4, "#6d97ee"); l = area((0, -.5, 1.28), (0, -.1, 1.6), 1, .2, "#fff0d0"); c = cam(68)
    def up(q, t):
        k = ph(q, .22, .55); base = Vector((0, -.34, 1.31)); d2["root"].location = base; d2["root"].rotation_euler = (math.radians(32), 0, PI); d["root"].location = base + Vector((mix(0, .13, k), -.004 - .05 * math.sin(k * 3.1), .005 + .05 * math.sin(k * 3.1))); d["root"].rotation_euler = (math.radians(32), 2.4 * k, PI); d["root"].scale = (1, 1, 1) if k < .97 else (.001,) * 3; l.data.energy = .7 * k
        f.pose(body(t, 5, 17, 0, 0), {"R": dict(to=(-.13, -.22, 1.27), pole=(-.6, .1, .9), dir=(.1, -.85, .45), palm=(.9, 0, .5), curl=.5), "L": dict(to=mix((.13, -.22, 1.27), (.19, -.26, 1.33), k), pole=(.6, .1, .9), dir=(-.1, -.85, .45), palm=(-.9, 0, .5), curl=.45)}, fmix("hm", "sly", ph(q, .55, .8)), (mix(9, -9, ph(q, .55, .85)), 17)); aim(c, mix((-.16, -1.45, 1.60), (-.08, -1.05, 1.60), ez(q)), (0, -.08, 1.50), fstop=3.5, focus=(0, -.13, 1.6))
    return up

@shot
def clause():
    dim("#0e1016", .35); box(3, 3, .04, wood("#43230f", .33), (0, 0, -.021), bev=0); d = contract(rows=[("IF THE BANK BREAKS A RULE", "$90,000", "#15161a"), ("IF THE BANK CANCELS", "DOUBLE", "#a5140e")], title="PAGE TWO"); hl = box(.192, .022, .0004, mat("#e8b92e", .8, emit=.25), (0, .297 * .13, .0008), bev=0); sp = spot((-.25, -.15, .5), (0, .04, 0), 5, 26, "#ffe2ae", r=.02); c = cam(37)
    def up(q, t): k = ph(q, .18, .45); hl.scale = (max(.001, k), 1, 1); hl.location = (-.096 * (1 - k), .297 * .13, .0008); aim(c, mix((-.05, -.24, .40), (.0, -.13, .335), ez(q)), mix((0, .035, 0), (0, .032, 0), ez(q)), roll=mix(6, -2, q), fstop=8, focus=(0, .04, 0))
    return up

@shot
def lookup():
    dim("#100e0c", .35); box(6, .1, 5, mat("#3e372d", .9, var=.2), (0, 1.8, 2), bev=0); f = Figure("man", "court"); area((-1.0, -1.0, 2.0), (0, -.1, 1.55), 24, .4, "#ffca8c"); area((1.1, .7, 2.0), (0, 0, 1.6), 36, .4, "#6d97ee"); area((0, -.6, 1.2), (0, -.1, 1.6), 3, .25, "#fff0d0"); c = cam(74)
    def up(q, t): k = ph(q, .2, .5); f.pose(body(t, 4, mix(20, 1, k), 0, 3 * k), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, blink(fmix("sly", "grin", ph(q, .45, .75)), t, (.30,)), (0, mix(16, -1, k))); aim(c, mix((.0, -1.35, 1.58), (.0, -.92, 1.60), ez(q)), (0, -.08, 1.53), roll=mix(0, -4, q), fstop=2.8, focus=(0, -.17, 1.62))
    return up

@shot
def flip():
    bench_side(); L = [Figure(n, loc=(x, .25 + y, 0), turn=t_) for n, x, y, t_ in (("lawyer", -.32, 0, 6), ("junior", .36, .12, -8))]; m = Figure("man", "court", loc=(-.30, -1.62, 0), turn=196); d = contract(rows=[("YOU OWE ME", "$$$", "#a5140e")], signed=2); area((-1.6, -1.6, 2.4), (0, 0, 1.4), 70, .8, "#ffd9ac"); c = cam(38)
    def up(q, t):
        k = lin(q, .16, .34) ** 2; s = hit(q, .34, .2); w = mix((-.02, -1.12, 1.55), (.02, -.86, .85), k); l = m.L(w); d["root"].location = (w[0] + .02, w[1] + .16, w[2] - .05 if k < 1 else .7875); d["root"].rotation_euler = (mix(-.8, 0, k), 0, PI); m.pose(body(t, 16 * k, 0), {"R": dict(to=l, pole=(-.8, .1, 1.1), dir=(.1, -1, mix(.4, -.1, k)), palm=(0, 0, -1), curl=.1), "L": dict(to=(.27, -.05, .86))}); j = ph(q, .34, .42)
        for i, f in enumerate(L): f.pose(body(t, -9 * j, -4 * j, 0, 0, ph_=i), {"L": dict(to=mix((.27, -.05, .86), (.22, -.24, 1.30), j), pole=(.6, .1, 1.0), dir=(-.1, -.4, 1), palm=(0, -1, 0), curl=.2), "R": dict(to=mix((-.27, -.05, .86), (-.22, -.24, 1.26), j), pole=(-.6, .1, 1.0), dir=(.1, -.4, 1), palm=(0, -1, 0), curl=.2)}, fmix("smug", "shock", j), (0, 6))
        aim(c, (.42 + .012 * s * math.sin(t * 80), mix(-3.1, -2.8, ez(q)), 1.75 + .012 * s * math.sin(t * 66)), (-.06, -.3, 1.28), roll=3)
    return up

@shot
def wall():
    bench_side(); L = [Figure(n, loc=(x, .10, 0), turn=t_) for n, x, t_ in (("lawyer", -.34, 8), ("junior", .34, -8))]; area((-1.6, -1.9, 2.2), (0, 0, 1.3), 70, .8, "#ffd9ac"); K_ = 2.3; N_ = 72; q0 = random.Random(4); bundles = []   # 72 bundles of 10,000, drawn larger than life
    for i in range(N_): e = cash(None, i % 5); e.scale = (K_,) * 3; row = i // 6; bundles.append((e, (i % 6 - 2.5) * .158 * K_ * .98, row * .0168 * K_, q0.uniform(-.012, .012), row, i % 6))
    c = cam(40)
    def up(q, t):
        for e, x, h, dy, r_, j in bundles: at = .06 + .062 * r_ + .008 * (j * 5 % 6); d = drop(q, at, .35, .06); e.location = (x + dy, -.66 + dy, .786 + h + d) if q > at - .06 else (0, 0, -20); e.rotation_euler = (0, 0, dy * 4)
        k = ph(q, .3, .9); [f.pose(body(t, -4, mix(6, -16, k), 0, 0, ph_=i), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, fmix("dread", "shock", k), (0, mix(12, -8, k))) for i, f in enumerate(L)]; aim(c, mix((-.30, -2.7, 1.15), (.12, -2.9, 1.30), ez(q)), (0, 0, 1.22), roll=-2)
    return up

@shot
def tweet():
    """Nobody's face: a hand, a phone and a city at night. The figure stands for the bank's founder, it is no likeness of anyone."""
    dim("#0a1020", .4); q0 = random.Random(8); d = mat("#0c0f16", .5)
    for i in range(46):
        x, y, h, w = q0.uniform(-26, 26), q0.uniform(24, 60), q0.uniform(6, 26), q0.uniform(3, 5); box(w, 3, h, d, (x, y, h / 2 - 10), bev=0); v = [(x + (a - 3) * w / 7, y - 1.52, b * 1.1 - 9.4) for a in range(7) for b in range(int(h / 1.1)) if q0.random() < .33]
        if v: mesh("li", [(p[0] + sx * .14, p[1], p[2] + sz * .22) for p in v for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [tuple(range(k * 4, k * 4 + 4)) for k in range(len(v))], emis(q0.choice(("#ffc37a", "#ffdca8", "#9fc3ff")), 1.6), smooth=False)
    [box(.06, .08, 4, mat("#15171b", .4, .6), (x, 1.5, 1.5), bev=0) for x in (-.75, .75)]; f = Figure("lawyer", loc=(.30, -.56, 0), turn=180); po = empty((-.03, -.165, 1.50), (math.radians(80), 0, 0)); plate(.078, .158, .009, .010, mat("#090a0c", .2, coat=1), (0, 0, 0), parent=po); plate(.071, .144, .0004, .004, emis("#10161f", 1), (0, 0, .009), parent=po, bev=0); wh, rd, z = emis("#eef3f8", 1.1), emis("#ff5a43", 1.7), .0098
    plate(.064, .092, .0003, .005, emis("#1d2733", 1), (0, .010, z), parent=po, bev=0); cyl(.0050, .0004, emis("#3e8edb", 1.2), (-.0245, .046, z + .0004), parent=po, bev=0); text("the bank's founder", .0056, wh, (-.017, .046, z + .0006), parent=po, f=SANS, align="LEFT"); text("NOT", .0118, wh, (0, .032, z + .0006), parent=po, f=BLACK); text("24 MILLION", .0100, wh, (0, .020, z + .0006), parent=po, f=BLACK); e2 = text("4 YEARS", .0150, rd, (0, .003, z + .0006), parent=po, f=BLACK); e3 = text("FOR FRAUD", .0100, rd, (0, -.0125, z + .0006), parent=po, f=BLACK); text("shortened, amount in rubles", .0036, emis("#8a97a6", 1), (0, -.0285, z + .0004), parent=po, f=SANS)
    area((-.03, -.30, 1.62), (.05, -.2, 1.35), 1.0, .1, "#a8ccff"); area((-1.6, -1.2, 2.3), (0, -.2, 1.4), 14, .5, "#ffc490"); area((1.4, .6, 2.3), (.2, -.4, 1.5), 30, .6, "#5c86dc"); c = cam(58)
    def up(q, t):
        f.pose(body(t, 0, 10, 12, 0), {"L": dict(to=f.L((-.040, -.095, 1.350)), pole=f.L((-.5, -.5, 1.0)), dir=f.Ld((.28, .12, .95)), palm=f.Ld((.15, -.97, .1)), curl=[.55, .42, .42, .42, .42]), "R": dict(to=(-.27, -.05, .86))}); e2.hide_render = q < W(7); e3.hide_render = q < W(8); aim(c, mix((-.12, -.98, 1.60), (-.05, -.66, 1.535), ez(q)), mix((-.01, -.13, 1.47), (-.03, -.13, 1.488), ez(q)), roll=-3, fstop=6.3, focus=(-.03, -.165, 1.5))
    return up

@shot
def bars():
    dim("#07090d", .2); box(5, .1, 4, mat("#4a4c4e", .95, bump=.35, scale=9, var=.2), (0, .7, 1.5), bev=0); f = Figure("man", "court"); [cyl(.028, 3.4, mat("#050505", .9), ((i - 5) * .16 - 1.1, -1.2, 2.2), bev=0) for i in range(12)]; spot((-2.35, -2.3, 2.9), (0, 0, 1.45), 1500, 38, "#ffd9a0", r=.012); area((1.3, -.2, 2.0), (0, 0, 1.5), 9, .4, "#5f8ae0"); c = cam(56)
    def up(q, t): k = ph(q, .2, .5); f.pose(body(t, 0, 3, -20 * k), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, blink(fmix("sly", "worry", k), t, (.9, 1.9)), (-16 * k, -4 * k)); aim(c, mix((.30, -2.3, 1.55), (.20, -1.75, 1.55), ez(q)), (0, 0, 1.42), roll=mix(0, 3, q))
    return up

@shot
def evidence():
    dim("#07090d", .2); box(5, .1, 4, mat("#3c4340", .95, bump=.2, scale=9), (0, 1.6, 1.5), bev=0); box(1.3, .9, .04, mat("#6f7470", .35, .8, bump=.05, scale=90), (0, 0, .74), bev=.01); s = scanner(loc=(0, 0, .76), rot=.42, open_=-16); area((.0, .05, .86), (0, -.5, .8), 1.2, .2, "#a8ecff"); tg = plate(.13, .072, .0008, .004, paper("#d8b45c"), (-.03, -.285, .795), (1.15, 0, .30)); tg.scale = (1, 1, 1); text("EVIDENCE", .0205, ink("#8c1610"), (0, .012, .001), parent=tg, f=BLACK); text("A", .028, ink(), (0, -.016, .001), parent=tg, f=BLACK); h = empty((0, 0, 2.1)); lathe([(.03, .10), (.05, .08), (.19, -.05), (.185, -.05), (.045, .07), (0, .08)], mat("#1e2a26", .4, .5), parent=h); lathe([(0, -.06), (.03, -.04), (.03, 0), (0, .03)], emis("#ffe2b0", 60), parent=h, n=20); tube([(0, 0, .1), (0, 0, 1.4)], .006, mat("#0a0a0a", .8), h); l = spot((0, 0, 2.02), (0, 0, .7), 260, 78, "#ffdca4", r=.03); area((1.6, 1.0, 1.4), (0, 0, .8), 14, .5, "#5f8ae0"); c = cam(44)
    def up(q, t): a = .06 * math.sin(t * 2.4); h.location = (a, 0, 2.1); l.location = (a, 0, 2.02); l.rotation_euler = (0, -a * .8, 0); aim(c, mix((-.42, -1.55, 1.50), (-.26, -1.08, 1.26), ez(q)), (0, 0, mix(1.02, .88, ez(q))), roll=-2)
    return up

@shot
def dropped():
    dim("#131a19", .5); office_light(.7); box(6, 6, .04, mat("#4a4f4b", .7, var=.1), (0, 0, -.02), bev=0); box(4, .1, 3, mat("#6c736c", .9), (0, 1.6, 1.5), bev=0); m = mat("#8d7a52", .85, bump=.15, scale=30); [box(a, b, .36, m, (x, y, .18), bev=.004) for a, b, x, y in ((.52, .012, 0, -.2), (.52, .012, 0, .2), (.012, .40, -.26, 0), (.012, .40, .26, 0))]; text("SETTLED", .075, ink("#2a2115"), (0, -.2075, .19), (PI / 2, 0, 0), f=BLACK); f = [binder(None, (0, 0, 0), c_, t=.07) for c_ in ("#5a1f18", "#20324a", "#3f4a2e", "#5a1f18", "#20324a", "#222222")] ; p = [stack(None, (0, 0, 0), 5, i) for i in range(3)]; spot((-.9, -1.1, 1.9), (0, 0, .3), 90, 40, "#ffe2b8"); c = cam(42)
    def up(q, t):
        for i, o in enumerate(f): h = drop(q, .20 + .10 * i, 1.0, .20); o.location = ((-.17 + .07 * i), .14, .02 + h); o.rotation_euler = (PI / 2 + .1 * h if False else .06 * (-1) ** i + h * .7, h * .6 * (-1) ** i, h)
        for i, o in enumerate(p): h = drop(q, .30 + .14 * i, 1.0, .20); o.location = (.04 * (i - 1), .0, .285 + .034 * i + h); o.rotation_euler = (.10 + h, .10 * (-1) ** i, .12 * (i - 1) + h)
        s = hit(q, .2, .1) + hit(q, .4, .1) + hit(q, .6, .1); aim(c, (mix(-.52, -.42, q), mix(-1.45, -1.25, q), .86 + .008 * s * math.sin(t * 80)), (0, 0, .30), roll=3)
    return up

@shot
def empty_chair():
    court(); court_light(.75); g = gavel(); g.location = (.35, 2.72, 1.446); g.rotation_euler = (0, 0, .7); box(.74, .10, 1.06, wood("#32180d"), (0, 3.88, 2.0), bev=.05); box(.60, .12, .90, mat("#5a1a14", .42, coat=.3, bump=.12, scale=90), (0, 3.85, 2.0), bev=.055); [cyl(.013, .02, mat("#b98f3c", .3, 1), (x, 3.79, z), (PI / 2, 0, 0)) for x in (-.19, 0, .19) for z in (1.75, 2.0, 2.25)]; [box(.07, .40, .06, wood("#32180d"), (x, 3.68, 1.66), bev=.02) for x in (-.36, .36)]; q0 = np.random.default_rng(2); v = q0.uniform((-1.6, 1.2, 1.4), (1.6, 3.4, 3.2), (140, 3)); du = mesh("dust", np.repeat(v, 4, 0) + np.tile([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], (140, 1)) * .0025, [tuple(range(k * 4, k * 4 + 4)) for k in range(140)], emis("#ffdca8", .8), smooth=False); area((-1.5, 1.2, 3.4), (0, 3.6, 1.8), 50, .4, "#ffd6a0"); c = cam(42)
    def up(q, t): du.location = (.03 * t, 0, -.03 * t); aim(c, mix((-.7, -.35, 1.95), (-.45, .45, 1.85), ez(q)), (.02, 3.3, 1.84), roll=1)
    return up

@shot
def secret():
    dim("#0f1514", .4); m = mat("#4f5a55", .4, .6, bump=.05, scale=60); box(4, .1, 3, mat("#59605a", .9), (0, .72, 1.5), bev=0); box(2.6, .62, 2.6, mat("#3c4541", .4, .6), (0, .36, 1.0), bev=0)
    for x in (-.52, 0, .52):
        for z in (.55, .95, 1.35, 1.75):
            if (x, z) == (0, 1.35): continue
            box(.49, .02, .37, m, (x, .04, z), bev=.008); box(.12, .03, .015, mat("#b8b8b0", .25, 1), (x, .02, z + .02)); box(.10, .006, .05, paper(), (x, .028, z + .10), bev=0)
    e = empty((0, .04, 1.35)); box(.49, .02, .37, m, parent=e, bev=.008); box(.12, .03, .015, mat("#b8b8b0", .25, 1), (0, -.02, .02), parent=e); [box(.012, .5, .26, m, (x, .25, -.03), parent=e, bev=0) for x in (-.22, .22)]; box(.44, .5, .01, m, (0, .25, -.15), parent=e, bev=0); q0 = random.Random(1); [box(.40, .006, .27, mat(q0.choice(("#c9a55a", "#b8954b", "#d0b06a")), .85), (0, .03 + .022 * i, .0 + q0.uniform(-.004, .01)), (q0.uniform(-.05, .05), 0, 0), e, bev=0) for i in range(20)]; fo = empty(parent=e); box(.36, .008, .27, mat("#c9a55a", .85), parent=fo, bev=0); text("SECRET", .062, ink("#a5140e"), (0, -.0055, .05), (PI / 2, 0, 0), fo, BLACK); box(.12, .03, .09, paper(), (0, .012, .10), parent=e, bev=0) if False else None; spot((-.8, -1.4, 2.3), (0, -.1, 1.4), 70, 36, "#ffe2b8", r=.04); area((1.2, -.8, 1.8), (0, 0, 1.4), 12, .4, "#6f9be8"); c = cam(46)
    def up(q, t): k = ph(q, .42, .72); fo.location = (0, mix(-.0, .012, 1) + .0, mix(.24, .03, ph(q, .0, .34))); y = mix(-.42, .04, k * k); e.location = (0, y, 1.35); s = hit(q, .72, .2); aim(c, (mix(-.42, -.34, q), mix(-1.62, -1.35, ez(q)), 1.80 + .008 * s * math.sin(t * 80)), (0, mix(-.25, 0, k), 1.38), roll=-2)
    return up

@shot
def newcard():
    office(); office_light(); [stack(None, (x, y, .76), n, i, dz=.007) for i, (x, y, n) in enumerate(((-.62, -.55, 50), (.66, -.50, 64)))]; k = card(None, "DEBIT", "#d9d6cc", "#2c4d8f"); f = Figure("clerk", loc=(0, 0, SZ + .02)); c = cam(46); spot((-.4, -1.4, 1.9), (0, -.75, .77), 16, 30, "#fff0d0")
    def up(q, t):
        x = ph(q, .15, .75); y = mix(-.42, -.65, x); k.location = (.0, y, .762); k.rotation_euler = (0, 0, .1); k.scale = (1.25,) * 3; f.pose(body(t, 6 + 12 * x, 8, 0, 3, True), {"R": dict(to=(-.02, y + .20, .79 - SZ - .02 + .03), pole=(-.6, .1, 1.1), dir=(.1, -1, -.16), palm=(0, 0, -1), curl=.05), "L": rest("L", .25, -.35, 1.27)}, blink(fmix("dead", "stern", .8), t, (.7,)), (0, 5)); aim(c, mix((.30, -1.80, 1.50), (.16, -1.62, 1.50), ez(q)), (.0, -.34, mix(.96, .87, ez(q))), roll=2)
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
        aim(c, mix((.10, -2.35, 1.42), (-.03, -1.62, 1.32), ez(q)), (-.01, -.12, 1.12), roll=mix(2, -1, q))
    return up


@shot
def theend():
    """He waits, pen in hand, next to a scanner."""
    office(); office_light(.8); f = Figure("man", "court", loc=(0, 0, SZ + .02)); s = scanner(loc=(.36, -.66, .76), rot=PI - .3); pn = empty(); cyl(.0045, .14, mat("#14213f", .3, coat=.6), parent=pn); cyl(.0046, .02, mat("#b8933f", .25, 1), (0, 0, .03), parent=pn); area((-.9, -1.6, 1.8), (0, 0, 1.2), 26, .5, "#ffd9ac"); area((1.0, .6, 1.8), (0, 0, 1.2), 24, .4, "#7fa8ff"); c = cam(58)
    def up(q, t):
        k = ph(q, .35, .6); h = (-.17, -.36, .92 + .02 * math.sin(t * 9)); pn.location = (-.10, -.44, .985); pn.rotation_euler = (.5 + .5 * math.sin(t * 11), .5, 0); f.pose(body(t, 2, 4, 14 * k, 5 * k, True), {"R": dict(to=(h[0], h[1], h[2] - SZ - .02), pole=(-.6, .1, 1.0), dir=(.5, -.75, .35), palm=(.6, .2, -.6), curl=.6, thumb=1), "L": rest("L", .30, -.44, 1.36, curl=.1)}, blink(fmix("none", "smug", k), t, (.25, 1.1)), (mix(0, 12, k), mix(0, 8, k) - 6 * ph(q, .72, .85))); aim(c, mix((-.26, -1.75, 1.30), (-.18, -1.42, 1.26), ez(q)), (.06, -.12, 1.06), roll=2, fstop=4, focus=(0, -.14, 1.18))
    return up


# (line, word) where each shot begins
CUTS = [("hook", 0, 0), ("signed", 0, 6), ("block", 1, 0), ("letter", 1, 2), ("advert", 2, 0), ("tiny", 2, 9), ("bin_", 3, 0), ("scanner_", 3, 6), ("scanlight", 4, 0), ("terms", 5, 0), ("creative", 6, 0), ("fine", 6, 4), ("cash9", 6, 11), ("cut", 7, 0), ("double", 7, 5), ("signs", 8, 0),
        ("mails", 8, 4), ("office_", 9, 0), ("unread", 9, 8), ("card_lands", 10, 0), ("overdue", 11, 0), ("kill", 11, 7), ("court_", 11, 13), ("slap", 12, 0), ("realize", 12, 6), ("signature", 12, 9), ("judge_", 13, 0), ("pays", 14, 0), ("door", 15, 0), ("page", 16, 0), ("clause", 17, 0), ("lookup", 17, 6),
        ("flip", 18, 0), ("wall", 18, 6), ("tweet", 19, 0), ("bars", 19, 10), ("evidence", 20, 2), ("dropped", 21, 0), ("empty_chair", 21, 7), ("secret", 21, 15), ("newcard", 22, 0), ("debit", 23, 0), ("theend", 24, 0), ("readers", 24, 4)]

def plan(words):
    L = words["lines"]; at = [0.0 if i == 0 else L[l]["words"][w][1] - .03 for i, (_n, l, w) in enumerate(CUTS)]; end = words["total"]; f = [round(a * FPS) for a in at] + [round(end * FPS)]
    ws = [w for l in L for w in l["words"]]   # q = where each word of the shot begins, 0..1
    return [{"shot": c[0], "f0": a, "f1": b, "q": [round((w[1] * FPS - a) / (b - a), 3) for w in ws if a - 2 <= w[1] * FPS < b - 1]} for c, a, b in zip(CUTS, f, f[1:])]

# The picture moved up (part of its height) and the lens widened, so that what matters stays over the captions and the app's own text
FRAME = {"hook": (.07, 1), "advert": (.06, 1), "scanner_": (.20, .74), "creative": (.12, 1), "signs": (.08, 1), "office_": (.13, 1), "card_lands": (.18, .80), "overdue": (.05, 1), "kill": (.15, .85), "slap": (.17, 1), "judge_": (.17, 1), "flip": (.17, 1), "wall": (.10, 1), "evidence": (.17, 1), "dropped": (.20, 1), "newcard": (.18, 1)}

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
