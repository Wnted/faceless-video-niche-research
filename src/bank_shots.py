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
def desk(lamp_on=True, glow="#8fb8e6"):
    flat(); dim("#0d1420", .35); mo = monitor(loc=(.10, -.84, .76), rot=PI + .12, glow=glow, s=3.2)
    if lamp_on: lamp(loc=(.56, -.52, .76), at=(-.55, -.05, 0), power=22)
    keyboard(loc=(0, -.55, .762)); mug(loc=(-.42, -.50, .76)); stack(None, (-.62, -.78, .76), 9, 3); area((-1.1, .3, 2.1), (0, 0, 1.2), 14, .8, "#5f8fe0"); area((.1, -.80, 1.12), (0, 0, 1.15), 5.5, .34, "#a9ccff"); return mo

@shot
def hook():
    desk(); f = Figure("man", loc=(0, 0, SZ)); c = cam(62)
    def up(q, t):
        look = ph(q, .30, .42) - ph(q, .70, .8); k = math.sin(t * 23) * .5 + .5; k2 = math.sin(t * 19 + 1) * .5 + .5
        f.pose(body(t, 12, 4 - 3 * look, 34 * look, 0, True), {"L": rest("L", .12, -.47, 1.29 + .012 * k, curl=.45 + .12 * k), "R": rest("R", .12, -.47, 1.29 + .012 * k2, curl=.45 + .12 * k2)}, blink(fmix("focus", "sly", ph(q, .55, .85)), t, (.62,)), (26 * look, 4 - 4 * look))
        aim(c, mix((-.62, -1.45, 1.22), (-.50, -1.20, 1.20), ez(q)), (.0, -.08, 1.07), roll=-2, focus=(0, -.2, 1.15), fstop=2.8)
    return up

@shot
def signed():
    dim("#1b2222", .5); box(3, 3, .04, wood("#3b2314", .35), (0, 0, -.021), bev=0); contract(rows=[("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")], signed=1)
    st = stamp(); se = seal(None, (.055, -.098, .0022), .03); f = Figure("clerk", loc=(0, .60, -1.02), turn=0); area((-.5, .3, .6), (0, 0, 0), 9, .4, "#ffe2b8"); area((.7, -.2, .5), (0, 0, 0), 4, .4, "#8fb7ff"); c = cam(55); L = f.root
    def up(q, t):
        h0 = min(.55, W(3)); z = drop(q, h0, .16, .13) if q < h0 + .24 else .13 * ph(q, h0 + .24, h0 + .5); st.location = (.055, -.098, .003 + z); se.scale = (1, 1, 1) if q >= h0 else (.001,) * 3; h = Vector((.055, -.098, .003 + z + .062)) - Vector(f.root.location)
        f.pose(body(t, 40, 10), {"R": dict(to=tuple(h + Vector((-.045, .085, .028))), pole=(-.6, 0, 1.0), dir=(.42, -.85, -.30), palm=(.35, .1, -1), curl=.62), "L": dict(to=(.5, 0, .9))}); s = hit(q, h0, .2)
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
    e = envelope(); f = Figure("man", loc=(.05, -.42, 0), turn=180); area((0, .3, .0), (0, -1, 0), 1.5, .8, "#ffcf95", .02); area((-1.4, -1.2, 1.6), (0, .1, 0), 40, .8, "#ffc27a"); area((1.6, .2, 1.4), (0, 0, 0), 16, .8, "#6f9be8"); c = cam(40)
    def up(q, t):
        k = lin(q, 0, .40); z = mix(.62, .02, k * k); e.location = (.01, mix(.40, .10, ph(k, 0, .8)), z if k < 1 else .017 + .02 * max(0, math.sin((q - .4) * 26)) * math.exp(-(q - .4) * 9)); e.rotation_euler = (mix(1.0, 0, k) * (k < 1), .5 * math.sin(k * 3.14), .35 * k)
        f.pose(body(t)); aim(c, mix((-.42, -.95, .62), (-.30, -.72, .52), ez(q)), (.02, .02, mix(.18, .06, ez(q * 1.6))), fstop=5.6, focus=(0, .1, .03))
    return up

@shot
def advert():
    dim("#141a22", .6); flat(); e = empty((0, -.34, 1.12), (math.radians(78), 0, 0)); w, h = .21, .297; sheet(w, h, mat("#b8191b", .35, coat=.5), parent=e, curl=.05); z = .012
    text("A CARD FOR YOU", .0165, mat("#f4e9d2", .5, emit=.15), (0, .118, z), parent=e, f=BLACK); text("ONLY", .015, mat("#ffd66b", .5, emit=.2), (-.062, .078, z), parent=e, f=BLACK); text("12.9%", .068, mat("#ffffff", .5, emit=.35), (0, .034, z), parent=e, f=BLACK); text("*", .035, mat("#ffd66b", .5, emit=.3), (.097, .052, z), parent=e, f=BLACK); k = card(e, c="#101420"); k.location = (0, -.052, z + .004); k.rotation_euler = (0, 0, .14); text("* see other side", .0052, mat("#e9b7a8", .6, emit=.1), (0, -.135, z), parent=e, f=SANS)
    f = Figure("man", loc=(0, 0, SZ)); area((-.6, -1.2, 1.7), (0, -.2, 1.1), 13, .5, "#ffd2a0"); area((.9, .5, 1.9), (0, 0, 1.2), 22, .5, "#6b9cf2"); c = cam(60)
    def up(q, t):
        f.pose(body(t, 4, 10, 0, 6, True), {sd: dict(to=(s * .135, -.235, 1.475), pole=(s * .6, .1, 1.0), dir=(-s * .15, -.75, .65), palm=(-s * 1, 0, .1), curl=.45) for sd, s in (("L", 1), ("R", -1))}, blink(fmix("hm", "smile", ph(q, .2, .7)), t, (.9,)), (0, 10)); aim(c, mix((.10, -1.42, 1.28), (.05, -1.18, 1.24), ez(q)), (0, -.3, 1.13), roll=mix(-3, 1, q), fstop=4, focus=(0, -.36, 1.12))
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
    sm = mat("#7a4a14", .7); tube([(-.07, .02, .31), (-.10, -.05, .345), (-.13, -.10, .30), (-.15, -.13, .24)], .013, mat("#a98a22", .6), None); e = [envelope() for _ in range(4)]; area((-.8, -.7, 1.4), (0, 0, .3), 26, .4, "#ffd9a6"); area((1, .5, .9), (0, 0, .3), 14, .5, "#6b96ea"); c = cam(45)
    def up(q, t):
        for i, o in enumerate(e): at = .22 + .2 * i; h = drop(q, at, .75, .2); o.location = (-.02 + .035 * (i % 2), .02 * i - .03, .335 + .012 * i + h); o.rotation_euler = (.35 - .1 * i + h * 2, .3 * (-1) ** i, i * 1.3 + h * 3)
        aim(c, mix((-.50, -.92, .86), (-.40, -.80, .74), ez(q)), (0, 0, .32), roll=3)
    return up

@shot
def scanner_():
    dim("#0a0e16", .35); flat(); s = scanner(loc=(0, -.62, .76)); f = Figure("man", loc=(0, .02, -.12)); area((-.8, -.1, 1.9), (0, -.6, .8), 12, .3, "#ffb877"); area((1.1, .5, 1.6), (0, -.1, 1.3), 26, .4, "#5b8df0"); l = area((0, -.62, .845), (0, -.3, 2), .01, .22, "#c9f3ff"); c = cam(32)
    def up(q, t):
        o = ph(q, .18, .7); s["lid"].rotation_euler = (math.radians(-0 - 62 * o) * -1, 0, 0); s["bar"].location = (0, mix(-.13, .17, .5 + .5 * math.sin(t * 5)), .0735); l.data.energy = 9 * o
        f.pose(body(t, 24, 14, 0, 0), {"L": rest("L", .23, -.36, .93, curl=.3), "R": dict(to=(-.17, -.33, 1.0 + .12 * o), pole=(-.6, 0, .9), dir=(.1, -1, -.2), palm=(.3, 0, -1), curl=.5)}, blink(fmix("focus", "grin", o), t, (1.2,)), (0, 16)); aim(c, mix((-.16, -1.62, .86), (-.10, -1.42, .92), ez(q)), (0, -.3, 1.10), roll=-2)
    return up

@shot
def scanlight():
    dim("#06090f", .25); flat(); f = Figure("man", loc=(0, 0, -.42)); l = area((0, -.5, .92), (0, -.05, 1.2), 1, .5, "#c4f1ff", .06); r = area((.9, .4, 1.7), (0, 0, 1.2), 12, .4, "#466fc4"); area((-.9, .1, 1.5), (0, 0, 1.2), 4, .3, "#ff9d55"); b = box(.5, .02, .012, emis("#d9f8ff", 40), (0, -.5, .925), bev=0); c = cam(58)
    def up(q, t):
        x = mix(-.42, .42, lin(q, .05, .95)); l.location = (x, -.42, .98); l.data.energy = 16; b.location = (x * .7, -.62, .955); b.rotation_euler = (0, 0, PI / 2); l.rotation_euler = (Vector((0, -.1, 1.27)) - Vector(l.location)).to_track_quat("-Z", "Y").to_euler()
        f.pose(body(t, 16, 12), {"L": rest("L", .3, -.2, .9), "R": rest("R", .3, -.2, .9)}, blink(FACES["sly"], t, (1.3,)), (x * 40, 14)); aim(c, (0.03, -1.25, .98 + .04 * q), (0, -.1, 1.17), roll=2)
    return up

def screen(rows, title=None, zoom=1):
    """The contract on his screen. rows as in contract()."""
    mo = monitor(glow="#dfe6ea", s=.9); d = mo["face"]; k = {}; z = .0016; bk = lambda c: emis(c, .8); box(.375, .022, .001, emis("#27406e", .9), (0, .139, z), parent=d, bev=0); text("contract_FINAL_final.doc", .0105, emis("#ffffff", .8), (-.178, .139, z + .001), parent=d, f=SANS, align="LEFT")
    if title: text(title, .019, bk("#14161c"), (0, .103, z), parent=d, f=SERIFB)
    for i, (a, _b, _c) in enumerate(rows): y = .052 - .062 * i; text(a, .019, bk("#22252d"), (-.168, y, z), parent=d, f=SANS, align="LEFT"); box(.336, .0008, .0004, bk("#8b919b"), (0, y - .030, z), parent=d, bev=0)
    mo["z"] = z; return mo
ROWS = [("INTEREST", "45%", "0%"), ("FEES", "lots", "0"), ("CREDIT LIMIT", "tiny", "NONE")]

@shot
def terms():
    """On his screen: each value is deleted and typed again on its word."""
    dim("#0a0f18", .4); rows = screen(ROWS, "CREDIT CARD AGREEMENT"); d = rows["face"]; z = rows["z"]; old, new = [], []
    for i, (_a, b, n) in enumerate(ROWS): y = .052 - .062 * i; old.append(text(b, .030, emis("#5a6069", .8), (.168, y, z), parent=d, f=BLACK, align="RIGHT")); new.append(text(n, .040, emis("#b01810", 1.2), (.168, y, z), parent=d, f=BLACK, align="RIGHT"))
    cu = box(.003, .036, .001, emis("#14161c", 1), (0, 0, z), parent=d, bev=0); box(3, 1, .04, wood("#4d2f1c"), (0, -.3, -.02), bev=0); keyboard(loc=(0, -.28, 0)); area((-.8, -.5, .9), (0, 0, .3), 7, .3, "#ffb877"); c = cam(50)
    def up(q, t):
        at = (W(1), W(3), W(6)); w = sum(q >= a - .13 for a in at) - 1; w = max(0, w)
        for i in range(3): k = ph(q, at[i] - .015, at[i] + .05); old[i].hide_render = q >= at[i] - .05; new[i].hide_render = k <= 0; s = 1 + .8 * (1 - k); new[i].scale = (s, s, 1)
        y = .052 - .062 * w; cu.location = (.173, y, z); cu.hide_render = int(t * 5) % 2 == 1; f = [(.03, .040), (.03, -.02), (.0, -.07)][w]; loc = [(-.10, -.52, .40), (.10, -.46, .34), (-.05, -.42, .25)][w]; x = cl((q - (0, at[1] - .13, at[2] - .13)[w]) / .4); aim(c, (loc[0], loc[1] + .06 * x, loc[2]), (f[0], 0, .335 + f[1]), roll=(-4, 3, -2)[w])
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
        k = ph(q, .05, .45); h = mix((-.22, -.40, .86), (-.05, -.235, 1.055), k); g.location = h; g.rotation_euler = (-.45 * ph(q, .4, .7), 0, PI); w = Vector(h) + Vector((-.085, .035, .05 - SZ)); f.pose(body(t, 6, 0, -8 * k, -4, True), {"R": dict(to=tuple(w), pole=(-.6, 0, 1.2), dir=(.75, -.6, .05), palm=(.6, .75, 0), curl=.55), "L": rest("L", .15, -.45, 1.27)}, fmix("sly", "hm", ph(q, .6, 1)), (14, -2)); aim(c, mix((-.40, -1.50, 1.24), (-.30, -1.28, 1.22), ez(q)), (-.0, -.1, 1.10), roll=2, fstop=2.8, focus=(0, -.12, 1.18))
    return up

@shot
def fine():
    """The bank gets a parking ticket."""
    dim("#17233d", .6); st = mat("#7c7a72", .85, bump=.15, scale=12, var=.1); box(30, 20, .2, mat("#aeb9ca", .9, bump=.5, scale=2), (0, -6, -.1), bev=0); box(9, 2, 7, st, (0, 2, 3.5), bev=.05); [box(6 - .5 * i, .5, .18, st, (0, .55 - .35 * (2 - i) + .1, .09 + .18 * i), bev=.02) for i in range(3)]
    for x in (-2.3, -1.15, 1.15, 2.3): lathe([(.30, .5), (.30, .62), (.235, .68), (.20, 4.3), (.27, 4.4), (.27, 4.5)], st, (x, .55, 0)); box(.66, .66, .16, st, (x, .55, .56), bev=.02); box(.62, .62, .14, st, (x, .55, 4.55), bev=.02)
    box(6, 1.3, .5, st, (0, .55, 4.87), bev=.03); text("BANK", .5, mat("#c79a3e", .3, 1), (0, -.13, 4.86), (PI / 2, 0, 0), ext=.03, f=BLACK); d = wood("#2c1810", .35); box(1.5, .1, 2.9, d, (0, .98, 1.95)); [box(.55, .05, 1.1, wood("#3a2115", .35), (x, .92, z), bev=.03) for x in (-.36, .36) for z in (1.3, 2.6)]; [cyl(.03, .5, mat("#b98f3c", .25, 1), (x, .86, 1.9)) for x in (-.08, .08)]
    e = empty(); box(.86, .012, 1.12, paper("#e4ddc6"), parent=e, bev=0); r = mat("#a9140d", .7, emit=.1); z = -.0075; text("FINE", .24, r, (0, z, .33), (PI / 2, 0, 0), e, BLACK); text("$90,000", .175, ink(), (0, z, .04), (PI / 2, 0, 0), e, BLACK); text("each time the Bank\nbreaks the rules", .07, ink(), (0, z, -.28), (PI / 2, 0, 0), e, SERIFB)
    spot((-2.5, -4, 5), (0, 1, 2.2), 1500, 60, "#ffb56a", r=.2); spot((4, -5, 7), (0, 1, 3), 1200, 60, "#7ba4f0", r=.4); [point((x, .1, 1.0), 30, "#ffb56a") for x in (-1.7, 1.7)]; sn = snow(260, (-4, -6, 0), (4, .1, 6), r=.011); c = cam(42)
    def up(q, t): sn(t); k = lin(q, .25, .38); e.location = (.02, mix(-4.0, .82, k * k), mix(1.6, 2.15, k)); e.rotation_euler = (0, mix(-1.2, .07, k), 0); s = hit(q, .38, .15); x = ph(q, .42, .8); aim(c, mix((-.9 + .02 * s * math.sin(t * 80), -8.2, 1.3), (-.15, -3.3, 1.9), x), mix((0, .5, 2.75), (0, .8, 2.02), x), roll=mix(-3, 1, x))
    return up

def pile(n, seed, r=.32):
    """Places for bundles of cash in a heap: [(x, y, z, turn)]."""
    q = random.Random(seed); out = []; lay = 0; left = n
    while left > 0:
        nx = max(1, 5 - lay // 2)
        for i in range(nx):
            for j in range(3):
                if left > 0: out.append(((i - (nx - 1) / 2) * .166 + q.uniform(-.008, .008), (j - 1) * .074 + q.uniform(-.005, .005), lay * .0168, q.uniform(-.09, .09))); left -= 1
        lay += 1
    return out
def cash_table():
    dim("#0e131b", .4); box(4, 3, .04, wood("#3b2314", .32), (0, 0, -.021), bev=0); area((-.9, -.4, 1.1), (0, 0, .1), 26, .35, "#ffcf95"); area((1.0, .5, .9), (0, 0, .1), 24, .5, "#6d9bf0")

@shot
def cash9():
    cash_table(); pl = pile(9, 1); o = [cash(None, i) for i in range(9)]; c = cam(48)
    def up(q, t):
        for i, (x, y, z, r) in enumerate(pl): at = .10 + .075 * i; h = drop(q, at, .6, .16); o[i].location = (x * .9, y, z + h); o[i].rotation_euler = (h * .8, h * .5, r + h)
        aim(c, mix((-.46, -.80, .40), (-.34, -.62, .34), ez(q)), (0, 0, .04), roll=-3)
    return up

@shot
def cut():
    dim("#0c1119", .4); box(3, 3, .04, wood("#2f1c10", .3), (0, 0, -.12), bev=0); s = scissors(); a, b = card(), card(); 
    for o, sg in ((a, 1), (b, -1)):   # the same card twice, each half kept by a boolean
        cb = box(.12, .1, .02, None, (sg * .0605, 0, 0), parent=o, bev=0); cb.hide_render = True; cb.hide_viewport = True
        for ch in list(o.children):
            if ch is not cb and ch.type in ("MESH",): m = ch.modifiers.new("c", "BOOLEAN"); m.object, m.operation, m.solver = cb, "INTERSECT", "EXACT"
    for o, keep in ((a, ("CREDIT", "....")), (b, ("THE BANK", "...."))):
        for ch in list(o.children):
            if ch.type == "FONT" and ch.data.body not in keep[:1]: bpy.data.objects.remove(ch)
    f = Figure("clerk", loc=(.1, -.62, -1.16), turn=180); area((-.4, -.2, .5), (0, 0, 0), 6, .25, "#ffd0a0"); area((.4, .4, .4), (0, 0, 0), 6, .25, "#79a5ff"); c = cam(60)
    def up(q, t):
        k = ph(q, .30, .46); op = mix(17, 1, k); s["root"].location = (.0, mix(-.105, -.06, ph(q, 0, .4)), .0045); s["a"].rotation_euler = (0, 0, math.radians(op)); s["b"].rotation_euler = (0, 0, math.radians(-op)); g = ph(q, .44, .62); fall = max(0, q - .5); a.location = (.012 * g, 0, -.0004 - fall * .16); b.location = (-.012 * g, 0, -.0004 - fall * .16); a.rotation_euler = (0, .5 * g, -.25 * g); b.rotation_euler = (0, -.5 * g, .25 * g)
        l = Vector((-(0 - .1), -(-.17 + .62), 1.16 + .03)); f.pose(body(t, 30, 10), {"R": dict(to=(l.x - .01, l.y + .10, l.z + .01), pole=(-.7, 0, .9), dir=(.1, -1, -.1), palm=(1, 0, -.2), curl=.7), "L": dict(to=(.5, 0, .9))}); aim(c, mix((-.09, -.22, .22), (-.05, -.17, .18), ez(q)), (0, -.005, 0), fstop=8, focus=(0, 0, 0), roll=-5)
    return up

@shot
def double():
    cash_table(); pl = pile(36, 2); o = [cash(None, i) for i in range(36)]; c = cam(48)
    def up(q, t):
        for i, (x, y, z, r) in enumerate(pl): h = 0 if i < 9 else drop(q, .28 + .006 * (i - 9), 1.0, .22); o[i].location = (x * .9, y, z + h); o[i].rotation_euler = (h * .3, h * .2, r + h * .4)
        s = hit(q, .42, .25); aim(c, (mix(-.40, -.34, q), mix(-.95, -.80, q), .34 + .012 * s * math.sin(t * 80)), (0, 0, .09), roll=2)
    return up

@shot
def prints():
    desk(False); p = printer(loc=(-.28, -.56, .76)); d = contract(rows=[("INTEREST", "0%", "#8c1610"), ("FEES", "0", "#8c1610"), ("LIMIT", "NONE", "#8c1610")]); d["root"].scale = (1, 1, 1); f = Figure("man", loc=(-.1, .10, SZ)); area((-1.0, -1.2, 1.5), (-.28, -.7, .9), 11, .3, "#ffca90"); c = cam(48)
    def up(q, t):
        k = lin(q, .0, .85) + .012 * math.sin(t * 40); d["root"].location = (-.28, mix(-.555, -.80, k), mix(.885, .862, k)); d["root"].rotation_euler = (math.radians(-8), 0, PI); f.pose(body(t, 16, 14, -12, 0, True), {"L": rest("L", .2, -.3, 1.27), "R": rest("R", .1, -.30, 1.45, curl=.4)}, blink(FACES["sly"], t, (.8,)), (-6, 16)); aim(c, mix((-.60, -1.50, 1.32), (-.50, -1.34, 1.25), ez(q)), (-.24, -.55, .97), roll=3)
    return up

@shot
def mails():
    dim("#141f38", .6); box(20, 20, .2, mat("#b3bfd1", .9, bump=.6, scale=2.5), (0, 0, -.1), bev=0); wl = mat("#5b5048", .95, bump=.4, scale=7, var=.2); box(12, .4, 6, wl, (0, 1.0, 3), bev=0); b = mat("#1c3f7c", .4, coat=.4, bump=.03, scale=80); box(.46, .34, .62, b, (0, .62, 1.22), bev=.04); box(.48, .36, .05, b, (0, .62, 1.55), bev=.02); box(.50, .38, .045, mat("#d5deeb", .9, bump=.3, scale=20), (0, .62, 1.59), bev=.02); box(.34, .02, .035, mat("#02040a", .9), (0, .447, 1.42), bev=0); box(.36, .05, .012, b, (0, .43, 1.45), (.5, 0, 0)); text("MAIL", .11, mat("#e8e4d6", .5), (0, .446, 1.2), (PI / 2, 0, 0), f=BLACK, ext=.002); [box(.05, .05, 1, b, (x, .62, .5)) for x in (-.18, .18)]
    e = envelope(c="#ddd6c2", face="TO: THE BANK"); f = Figure("man", "court", loc=(.36, -.36, 0), turn=148); spot((-1.6, -1.6, 4), (0, .5, 1.3), 420, 50, "#ffb56a", r=.12); area((2.4, -1.5, 2.6), (.2, 0, 1.4), 60, 1, "#6f9cf0"); sn = snow(240, (-1.6, -2.2, .2), (1.6, .8, 3.2), r=.006); c = cam(46)
    def up(q, t):
        sn(t); k = ph(q, .15, .62); y = mix(.16, .50, k); e.location = (0, y, 1.42); e.rotation_euler = (0, 0, PI / 2); e.scale = (1, 1, 1); a = math.radians(-148); w = Vector((.0 - .36, min(y, .42) - .19 + .36, 1.43)); l = (w.x * math.cos(a) - w.y * math.sin(a), w.x * math.sin(a) + w.y * math.cos(a), w.z); dx, dy = -math.sin(a), math.cos(a)
        f.pose(body(t, 6, 6, 8), {"R": dict(to=l, pole=(-.5, .2, .9), dir=(dx, dy, 0), palm=(.2, 0, -1), curl=.3), "L": dict(to=(.30, -.05, .82))}, fmix("sly", "smile", k), (0, 6)); aim(c, mix((-1.25, -1.75, 1.62), (-1.05, -1.45, 1.58), ez(q)), (.12, .25, 1.36), roll=-2)
    return up


# ---------------------------------------------------------------- the bank
def towers(): [stack(None, (x, y, .76), n, i, dz=.007) for i, (x, y, n) in enumerate(((-.52, -.62, 62), (.50, -.60, 74), (-.76, -.48, 95), (.76, -.42, 88), (.40, -.90, 30), (-.40, -.92, 24)))]
def office_light(k=1): dim("#18211f", .55); area((-.9, -.4, 2.7), (-.5, -.4, 0), 70 * k, .3, "#dcffe6", 1.3); area((.9, -.4, 2.7), (.5, -.4, 0), 70 * k, .3, "#dcffe6", 1.3); area((-.5, -2.2, 1.7), (0, 0, 1.2), 14, .8, "#ffe6c4")

@shot
def office_():
    office(); office_light(); towers(); st = stamp(); d = contract(); d["root"].location = (0, -.52, .7625); f = Figure("clerk", loc=(0, 0, SZ + .02)); c = cam(36)
    def up(q, t):
        k = abs(math.sin(t * 5.2)); z = .005 + .10 * k; st.location = (-.02, -.55, .762 + z); h = (-.02 - .045, -.55 + .085, .762 + z + .09 - SZ - .02); f.pose(body(t, 10, 14, 0, -5, True), {"R": dict(to=h, pole=(-.6, .1, 1.2), dir=(.42, -.85, -.30), palm=(.35, .1, -1), curl=.62), "L": dict(to=(.13, -.40, 1.33), pole=(.6, .1, .9), dir=(-.3, .1, 1), palm=(-.6, .7, 0), curl=.5)}, FACES["dead"], (0, 6)); aim(c, mix((-.5, -3.3, 1.75), (-.32, -2.5, 1.55), ez(q)), (0, -.1, 1.18), roll=0)
    return up

@shot
def unread():
    ck = office(); office_light(); towers(); st = stamp(); f = Figure("clerk", loc=(0, 0, SZ + .02)); d = contract(); d["root"].location = (0, -.52, .7625); c = cam(66)
    def up(q, t):
        k = abs(math.sin(t * 5.2 + .6)); z = .005 + .10 * k; st.location = (-.02, -.55, .762 + z); h = (-.02 - .045, -.55 + .085, .762 + z + .09 - SZ - .02); g = ph(q, .1, .3); fc = {**FACES["dead"], "mouth-open": .75 * ph(q, .52, .68) * (1 - ph(q, .82, .95)), "eye-left-closure": .42 + .4 * ph(q, .5, .7) * (1 - ph(q, .85, .95)), "eye-right-closure": .42 + .4 * ph(q, .5, .7) * (1 - ph(q, .85, .95))}
        f.pose(body(t, 8, mix(8, -8, g), -24 * g, -8 * g, True), {"R": dict(to=h, pole=(-.6, .1, 1.2), dir=(.42, -.85, -.30), palm=(.35, .1, -1), curl=.62), "L": rest("L", .22, -.4, 1.27)}, fc, (-22 * g, -10 * g)); aim(c, mix((-.32, -1.62, 1.22), (-.24, -1.32, 1.22), ez(q)), (-.02, -.12, 1.07), roll=-3, fstop=4, focus=(0, -.15, 1.18))
    return up

@shot
def card_lands():
    desk(); k = card(); f = Figure("man", loc=(0, .12, SZ - .02)); c = cam(48); spot((.5, -.2, 1.5), (0, -.5, .78), 14, 40, "#ffe0b0")
    def up(q, t):
        x = lin(q, .0, .30); k.location = mix((.05, -.95, 1.25), (-.02, -.40, .786), x * x) if q < .3 else (-.02, -.40, .7865); k.rotation_euler = (mix(5.5, .0, x), 0, mix(1, .16, x)); g = ph(q, .34, .6); f.pose(body(t, mix(8, 26, g), mix(10, 20, g), 0, 0, True), {"L": rest("L", .27, -.42, 1.27), "R": rest("R", .27, -.42, 1.27)}, blink(fmix("shock", "grin", ph(q, .55, .85)), t, (.95,)), (0, 18)); aim(c, mix((.16, -1.02, 1.52), (.10, -.95, 1.40), ez(q)), (0, -.15, 1.02), roll=4)
    return up

@shot
def overdue():
    dim("#0c1018", .5); box(4, 4, .04, wood("#3a2416", .42), (0, 0, -.02), bev=0); box(.70, .42, .015, mat("#4a4238", 1, bump=1, scale=220), (0, .16, .008)); box(1.05, .06, 2.1, wood("#2f1d13", .5), (0, .46, 1.05)); box(.30, .012, .05, mat("#9a7a3a", .3, 1), (0, .424, .62)); box(4, .1, .12, mat("#8d8a80", .6), (0, .47, .06), bev=.01); q0 = random.Random(3); e = [envelope(stamp=("OVERDUE", "LAST NOTICE", "OVERDUE", "PAY NOW")[i % 4] if i % 4 != 1 else "PAY UP", c=q0.choice(("#cfc8b4", "#d9d5c8", "#c9b48c"))) for i in range(16)]; at = [(q0.uniform(-.17, .17), q0.uniform(-.08, .15), .018 + .0065 * i, q0.uniform(-1.0, 1.0)) for i in range(16)]; at[-1] = (.0, .03, .125, .12)
    f = Figure("man", loc=(.05, -.46, 0), turn=180); area((-1.4, -1.2, 1.6), (0, .1, 0), 42, .8, "#ffc27a"); area((1.6, .2, 1.4), (0, 0, 0), 18, .8, "#6f9be8"); c = cam(42)
    def up(q, t):
        for i, o in enumerate(e): h = drop(q, .04 + .05 * i, .62, .16) if i else 0; x, y, z, r = at[i]; o.location = (x, mix(y, .36, cl(h / .62)), z + h); o.rotation_euler = (h * 1.5, .05 * (-1) ** i, r)
        f.pose(body(t)); aim(c, mix((-.36, -.85, .74), (-.22, -.62, .60), ez(q)), (.0, .04, .08), roll=2)
    return up

@shot
def kill():
    dim("#131a19", .5); office_light(.6); m = mat("#3a3d3f", .4, bump=.04, scale=500); box(3, 3, .04, mat("#8a8676", .5), (0, 0, -.02), bev=0); box(.40, .24, .20, m, (0, 0, .10), bev=.02); box(.42, .26, .05, mat("#22252a", .35), (0, 0, .225), bev=.012); box(.24, .014, .004, mat("#000000", 1), (0, 0, .2505), bev=0); box(.02, .02, .004, mat("#d0261a", .4, emit=5), (.17, -.08, .251), bev=0); k = card(); cut_ = box(.2, .2, .2, None, (0, 0, .35), bev=0); cut_.hide_render = cut_.hide_viewport = True
    for ch in k.children:
        if ch.type == "MESH": b = ch.modifiers.new("c", "BOOLEAN"); b.object, b.operation, b.solver = cut_, "INTERSECT", "EXACT"
    st = [box(.0035, .0008, .06, mat("#14161c", .35), ((i - 9) * .0046, -.13, 0), bev=0) for i in range(19)]; f = Figure("clerk", loc=(-.06, .55, -.86)); spot((-.5, -.6, 1.1), (0, 0, .25), 26, 40, "#ffe2b8"); c = cam(52)
    def up(q, t):
        x = lin(q, .12, .72); z = mix(.315, .19, x) + .0015 * math.sin(t * 110) * (0 < x < 1); k.location = (.001 * math.sin(t * 90), 0, z); k.rotation_euler = (PI / 2, 0, PI / 2 * 0)
        for i, o in enumerate(st): y = max(0, x * 1.2 - .1 - .02 * (i * 7 % 5)); o.location = ((i - 9) * .0046 + .002 * math.sin(i * 9), -.135 - .03 * y, .16 - .10 * y); o.rotation_euler = (.3 + .4 * y * math.sin(i * 3), .2 * math.sin(i * 5), 0); o.hide_render = y <= 0
        f.pose(body(t, 14, 18), {"R": dict(to=(.06 - .055, -.55 + .13, .86 + max(z, .262) + .10), pole=(-.6, 0, 1.2), dir=(.25, -.7, -.75), palm=(.5, -.4, -.6), curl=.55), "L": dict(to=(.4, 0, .95))}, FACES["dead"], (0, 14)); aim(c, mix((-.44, -.95, .52), (-.34, -.78, .46), ez(q)), (0, .06, .30), roll=-4)
    return up


# ---------------------------------------------------------------- court
def court_light(k=1): dim("#141519", .45); a = area((-4.6, -1.2, 3.6), (0, -.5, .9), 620 * k, 1.6, "#ffcf93", 3); area((3.4, -4.5, 3.4), (0, 0, 1.2), 150 * k, 1.5, "#7f9fd8"); area((0, 2.0, 5.4), (0, 3.2, 1.2), 90 * k, 1.2, "#ffe1b4")
SUITS = (("lawyer", 0, 0), ("junior", .62, .05), ("clerk", -.60, .05))

@shot
def court_():
    court(); court_light(); table(-1.25, -1.2, 1.2); table(1.15, -1.2, 2.0); j = Figure("judge", loc=(0, 3.55, .30)); m = Figure("man", "court", loc=(-1.25, -1.95, 0), turn=180); L = [Figure(n, loc=(1.15 + x, -1.95 + y, 0), turn=180 + 14 * (i - 1)) for i, (n, x, y) in enumerate(SUITS)]; [stack(None, (1.15 + x, -1.2, .785), n, n) for x, n in ((-.7, 40), (.0, 55), (.7, 34))]; [binder(None, (1.5 + .07 * i, -1.1, .785), c) for i, c in enumerate(("#4d1c17", "#22303f", "#22303f"))]; c = cam(27)
    def up(q, t):
        j.pose(body(t, 14, 14), {"L": rest("L", .28, -.34, 1.16), "R": rest("R", .28, -.34, 1.16)}, FACES["stern"]); m.pose(body(t, 0, 2), {"L": dict(to=(.27, -.06, .84)), "R": dict(to=(-.27, -.06, .84))}); [f.pose(body(t, 2, 0, 25, 0, ph_=i), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}) for i, f in enumerate(L)]; aim(c, mix((-.55, -6.3, 2.35), (-.75, -5.3, 1.95), ez(q)), (0.05, 0, 1.62))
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
    bench_side(); d = contract(signed=2); f, g = Figure("junior", loc=(0, .1, 0)), Figure("lawyer", loc=(-.62, .42, 0), turn=10); area((-1.2, -2.0, 2.2), (0, 0, 1.5), 46, .8, "#ffd9ac"); c = cam(66)
    def up(q, t):
        k = ph(q, .35, .6); e = d["root"]; e.location = (.0, -.36, 1.33); e.rotation_euler = (math.radians(50) + PI, 0, 0) if False else (math.radians(38), 0, PI); f.pose(body(t, 8, 16, 0, 0), {sd: dict(to=(s * .125, -.245, 1.30), pole=(s * .6, .1, .9), dir=(-s * .1, -.85, .45), palm=(-s * .9, 0, .5), curl=.5) for sd, s in (("L", 1), ("R", -1))}, blink(fmix("hm", "dread", k), t, (.35,)), (18 * math.sin(t * 7) * (1 - k), 14)); g.pose(body(t, 0, 4, 10, 0, ph_=2), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, fmix("smug", "worry", ph(q, .6, .9)), (14, 4)); aim(c, mix((.20, -1.75, 1.68), (.12, -1.30, 1.64), ez(q)), (-.03, -.05, 1.53), roll=2, fstop=3.5, focus=(0, -.1, 1.66))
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
        f.pose(body(t, 12, 12), {"R": dict(to=(l.x - .02, l.y + .09, l.z + .02), pole=(-.6, 0, 1.0), dir=(.2, -1, -.05), palm=(.8, 0, -.6), curl=.8), "L": rest("L", .24, -.38, 1.12)}, blink(FACES["stern"], t, (.95,)), (0, 8)); aim(c, (-.38, mix(.75, 1.05, ez(q)), 1.52 + .012 * s * math.sin(t * 85)), (.0, 3.3, 1.80), roll=-3)
    return up

@shot
def pays():
    bench_side(); f = Figure("man", "court", loc=(0, .06, 0)); L = [Figure(n, loc=(x, 1.35, 0), turn=t_) for n, x, t_ in (("lawyer", -.42, 10), ("junior", .38, -8))]; b = [cash(None, i) for i in range(1)]; note = [box(.156, .066, .0006, mat("#8b9c80", .85), (0, 0, 0), bev=0) for _ in range(6)]; [text("100", .02, ink("#24402a"), (0, 0, .0005), parent=n, f=BLACK) for n in note]; b[0].location = (0, 0, -9); coins = [cyl(.0125, .002, mat("#b9a46a", .3, 1), (0, 0, -9), bev=0) for _ in range(5)]; area((-1.2, -2.0, 2.0), (0, 0, 1.3), 50, .7, "#ffd9ac"); c = cam(42)
    def up(q, t):
        n = q * 7.5
        for i, o in enumerate(note): k = cl(n - i); o.location = mix((-.14, -.30, 1.02), (-.02 + .034 * i, -.62, .7875 + .001 * i), ez(k)); o.rotation_euler = (0, 0, -.35 + .12 * i); o.hide_render = k <= 0
        for i, o in enumerate(coins): h = drop(q, .78 + .035 * i, .28, .12); o.location = (-.17 + .026 * i, -.70 - .012 * (i % 2), .788 + h); o.hide_render = q < .62
        p = n % 1 if n < 6 else 0; h = mix((-.16, -.22, 1.03), (-.05, -.42, .86), math.sin(p * PI)); f.pose(body(t, 14, 16, 0, 0), {"R": dict(to=h, pole=(-.7, .1, 1.0), dir=(.3, -.9, -.35), palm=(.2, 0, -1), curl=.45), "L": dict(to=(.15, -.30, 1.02), pole=(.7, .1, .9), dir=(-.5, -.8, .1), palm=(0, .1, 1), curl=.5)}, blink(FACES["smug"], t, (1.0, 2.1)), (-6, 18)); [g.pose(body(t, 4, 4, -8 * s, 0, ph_=s), {"L": dict(to=(.2, -.16, 1.18), pole=(.6, .1, 1.0), dir=(-1, 0, .1), palm=(0, 1, 0), curl=.4), "R": dict(to=(-.2, -.18, 1.12), pole=(-.6, .1, 1.0), dir=(1, 0, .1), palm=(0, 1, 0), curl=.4)}, FACES["angry"], (0, 6)) for g, s in zip(L, (-1, 1))]; aim(c, mix((.42, -2.35, 1.72), (.32, -2.05, 1.62), ez(q)), (.0, -.1, 1.20), roll=2, fstop=4, focus=(0, 0, 1.4))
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
    dim("#100e0c", .35); box(6, .1, 5, mat("#3e372d", .9, var=.2), (0, 1.6, 2), bev=0); f = Figure("man", "court", loc=(0, 0, 0)); d = contract(signed=0); d2 = contract(rows=[("CANCEL ME", "$180,000", "#8c1610")], title="PAGE TWO"); area((-1.0, -1.0, 2.0), (0, -.1, 1.55), 24, .4, "#ffca8c"); area((1.1, .7, 2.0), (0, 0, 1.6), 34, .4, "#6d97ee"); l = area((0, -.5, 1.28), (0, -.1, 1.6), 1, .2, "#fff0d0"); c = cam(68)
    def up(q, t):
        k = ph(q, .22, .55); base = Vector((0, -.34, 1.31)); d2["root"].location = base; d2["root"].rotation_euler = (math.radians(32), 0, PI); d["root"].location = base + Vector((mix(0, .13, k), -.004 - .05 * math.sin(k * 3.1), .005 + .05 * math.sin(k * 3.1))); d["root"].rotation_euler = (math.radians(32), 2.4 * k, PI); d["root"].scale = (1, 1, 1) if k < .97 else (.001,) * 3; l.data.energy = 2.5 * k
        f.pose(body(t, 5, 17, 0, 0), {"R": dict(to=(-.13, -.22, 1.27), pole=(-.6, .1, .9), dir=(.1, -.85, .45), palm=(.9, 0, .5), curl=.5), "L": dict(to=mix((.13, -.22, 1.27), (.19, -.26, 1.33), k), pole=(.6, .1, .9), dir=(-.1, -.85, .45), palm=(-.9, 0, .5), curl=.45)}, fmix("hm", "sly", ph(q, .55, .8)), (mix(9, -9, ph(q, .55, .85)), 17)); aim(c, mix((-.16, -1.45, 1.60), (-.08, -1.05, 1.60), ez(q)), (0, -.08, 1.50), fstop=3.5, focus=(0, -.13, 1.6))
    return up

@shot
def clause():
    dim("#0e1016", .35); box(3, 3, .04, wood("#43230f", .33), (0, 0, -.021), bev=0); d = contract(rows=[("IF THE BANK BREAKS A RULE", "$90,000", "#15161a"), ("IF THE BANK CANCELS", "DOUBLE", "#a5140e")], title="PAGE TWO"); hl = box(.192, .022, .0004, mat("#e8b92e", .8, emit=.25), (0, .297 * .13, .0008), bev=0); sp = spot((-.25, -.15, .5), (0, .04, 0), 5, 26, "#ffe2ae", r=.02); c = cam(56)
    def up(q, t): k = ph(q, .18, .45); hl.scale = (max(.001, k), 1, 1); hl.location = (-.096 * (1 - k), .297 * .13, .0008); aim(c, mix((-.09, -.22, .30), (.01, -.10, .20), ez(q)), mix((-.01, .045, 0), (.012, .04, 0), ez(q)), roll=mix(6, -3, q), fstop=8, focus=(0, .04, 0))
    return up

@shot
def lookup():
    dim("#100e0c", .35); box(6, .1, 5, mat("#3e372d", .9, var=.2), (0, 1.8, 2), bev=0); f = Figure("man", "court"); area((-1.0, -1.0, 2.0), (0, -.1, 1.55), 24, .4, "#ffca8c"); area((1.1, .7, 2.0), (0, 0, 1.6), 36, .4, "#6d97ee"); area((0, -.6, 1.2), (0, -.1, 1.6), 3, .25, "#fff0d0"); c = cam(74)
    def up(q, t): k = ph(q, .2, .5); f.pose(body(t, 4, mix(20, 1, k), 0, 3 * k), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, blink(fmix("sly", "grin", ph(q, .45, .75)), t, (.30,)), (0, mix(16, -1, k))); aim(c, mix((.0, -1.35, 1.58), (.0, -.92, 1.60), ez(q)), (0, -.08, 1.53), roll=mix(0, -4, q), fstop=2.8, focus=(0, -.17, 1.62))
    return up

@shot
def flip():
    bench_side(); L = [Figure(n, loc=(x, .25 + y, 0), turn=t_) for n, x, y, t_ in (("lawyer", -.32, 0, 6), ("junior", .36, .12, -8))]; m = Figure("man", "court", loc=(.05, -1.55, 0), turn=180); d = contract(rows=[("YOU OWE ME", "$$$", "#a5140e")], signed=2); area((-1.6, -1.6, 2.4), (0, 0, 1.4), 70, .8, "#ffd9ac"); c = cam(38)
    def up(q, t):
        k = lin(q, .16, .34) ** 2; s = hit(q, .34, .2); w = mix((-.02, -1.12, 1.55), (.02, -.86, .85), k); l = (-(w[0] - .05), -(w[1] + 1.55), w[2]); d["root"].location = (w[0] + .02, w[1] + .16, w[2] - .05 if k < 1 else .7875); d["root"].rotation_euler = (mix(-.8, 0, k), 0, PI); m.pose(body(t, 16 * k, 0), {"R": dict(to=l, pole=(-.8, .1, 1.1), dir=(.1, -1, mix(.4, -.1, k)), palm=(0, 0, -1), curl=.1), "L": dict(to=(.27, -.05, .86))}); j = ph(q, .34, .42)
        for i, f in enumerate(L): f.pose(body(t, -9 * j, -4 * j, 0, 0, ph_=i), {"L": dict(to=mix((.27, -.05, .86), (.22, -.24, 1.30), j), pole=(.6, .1, 1.0), dir=(-.1, -.4, 1), palm=(0, -1, 0), curl=.2), "R": dict(to=mix((-.27, -.05, .86), (-.22, -.24, 1.26), j), pole=(-.6, .1, 1.0), dir=(.1, -.4, 1), palm=(0, -1, 0), curl=.2)}, fmix("smug", "shock", j), (0, 6))
        aim(c, (.52 + .012 * s * math.sin(t * 80), mix(-3.1, -2.8, ez(q)), 1.75 + .012 * s * math.sin(t * 66)), (.0, -.2, 1.30), roll=3)
    return up

@shot
def wall():
    bench_side(); L = [Figure(n, loc=(x, .10, 0), turn=t_) for n, x, t_ in (("lawyer", -.34, 8), ("junior", .34, -8))]; area((-1.6, -1.9, 2.2), (0, 0, 1.3), 70, .8, "#ffd9ac"); src = cash(None, 3); src.location = (0, 0, -20); proto = [(o, tuple(o.location), tuple(o.rotation_euler)) for o in src.children if o.type == "MESH"]; N_ = 9 * 40; pts = [((i - 4) * .163, z * .0168, random.Random(i * 99 + z).uniform(-.006, .006), z) for z in range(40) for i in range(9)]
    bundles = []
    for i, (x, h, dy, z) in enumerate(pts):
        e = empty()
        for o, l, r in proto:
            if o.data.name.startswith("cyl"): continue
            c_ = bpy.data.objects.new("i", o.data); link(c_, e); c_.location, c_.rotation_euler = l, r
        bundles.append((e, x, h, dy, z))
    c = cam(40)
    def up(q, t):
        for e, x, h, dy, z in bundles: at = .04 + .82 * z / 40 + .008 * (abs(x) * 6 % 1); d = drop(q, at, .5, .10); vis = q > at - .10; e.location = (x + dy, -.62 + dy, .786 + h + d) if vis else (0, 0, -20); e.rotation_euler = (d, 0, dy * 4)
        k = ph(q, .3, .9); [f.pose(body(t, -4, mix(6, -16, k), 0, 0, ph_=i), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, fmix("dread", "shock", k), (0, mix(12, -8, k))) for i, f in enumerate(L)]; aim(c, mix((-.30, -2.7, 1.15), (.12, -2.9, 1.30), ez(q)), (0, 0, 1.22), roll=-2)
    return up

@shot
def tweet():
    """Nobody's face: a hand, a phone and a city at night. The figure stands for the bank, it is no likeness of anyone."""
    dim("#0a1020", .4); q0 = random.Random(8); d = mat("#0c0f16", .5)
    for i in range(46):
        x, y, h, w = q0.uniform(-26, 26), q0.uniform(24, 60), q0.uniform(6, 26), q0.uniform(3, 5); box(w, 3, h, d, (x, y, h / 2 - 10), bev=0); v = [(x + (a - 3) * w / 7, y - 1.52, b * 1.1 - 9.4) for a in range(7) for b in range(int(h / 1.1)) if q0.random() < .33]
        if v: mesh("li", [(p[0] + sx * .14, p[1], p[2] + sz * .22) for p in v for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [tuple(range(k * 4, k * 4 + 4)) for k in range(len(v))], emis(q0.choice(("#ffc37a", "#ffdca8", "#9fc3ff")), 1.6), smooth=False)
    [box(.06, .08, 4, mat("#15171b", .4, .6), (x, 1.5, 1.5), bev=0) for x in (-1.3, .0, 1.3)]; f = Figure("lawyer", loc=(.05, .20, 0), turn=180, hidden=("short04",) if False else ()); ph_ = empty(); plate(.074, .150, .009, .010, mat("#090a0c", .2, coat=1), (0, 0, 0), parent=ph_); plate(.067, .134, .0004, .004, emis("#10161f", 1), (0, 0, .009), parent=ph_, bev=0); wh = emis("#eef3f8", 1.1); bl = emis("#3e8edb", 1.2); z = .0098
    [plate(.059, h, .0003, .005, emis("#1d2733", 1), (0, y, z), parent=ph_, bev=0) for y, h in ((.018, .078),)]; cyl(.0055, .0004, bl, (-.022, .046, z + .0004), parent=ph_, bev=0); text("The bank's founder", .0052, wh, (-.013, .046, z + .0006), parent=ph_, f=SANS, align="LEFT"); a = text("NOT", .0118, wh, (0, .032, z + .0006), parent=ph_, f=BLACK); b = text("24 MILLION", .0092, wh, (0, .020, z + .0006), parent=ph_, f=BLACK); e2 = text("4 YEARS", .0135, emis("#ff5a43", 1.6), (0, .004, z + .0006), parent=ph_, f=BLACK); e3 = text("FOR FRAUD", .0088, emis("#ff5a43", 1.4), (0, -.0095, z + .0006), parent=ph_, f=BLACK); text("shortened. he meant rubles", .0036, emis("#8a97a6", 1), (0, -.030, z + .0004), parent=ph_, f=SANS)
    l = area((.0, -.2, 1.45), (0, .2, 1.6), 1.4, .1, "#a8ccff"); area((-1.6, -.9, 2.3), (0, .1, 1.4), 16, .5, "#ffb877"); area((1.6, .9, 2.3), (0, .1, 1.5), 34, .6, "#5c86dc"); c = cam(58)
    def up(q, t):
        ph_.location = (-.10, -.27, 1.37); ph_.rotation_euler = (math.radians(68), 0, math.radians(-7))
        f.pose(body(t, 0, 14, 0, 0), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}); e2.hide_render = q < W(7); e3.hide_render = q < W(9); aim(c, mix((-.16, -.95, 1.56), (-.115, -.66, 1.475), ez(q)), mix((-.04, -.2, 1.42), (-.10, -.27, 1.385), ez(q)), roll=-3, fstop=6.3, focus=(-.10, -.28, 1.38))
    return up

@shot
def bars():
    dim("#07090d", .2); box(5, .1, 4, mat("#4a4c4e", .95, bump=.35, scale=9, var=.2), (0, .7, 1.5), bev=0); f = Figure("man", "court"); [cyl(.028, 3.4, mat("#050505", .9), ((i - 5) * .16 - 1.1, -1.2, 2.2), bev=0) for i in range(12)]; spot((-2.35, -2.3, 2.9), (0, 0, 1.45), 1500, 38, "#ffd9a0", r=.012); area((1.3, -.2, 2.0), (0, 0, 1.5), 9, .4, "#5f8ae0"); c = cam(56)
    def up(q, t): k = ph(q, .2, .5); f.pose(body(t, 0, 3, -20 * k), {"L": dict(to=(.27, -.05, .86)), "R": dict(to=(-.27, -.05, .86))}, blink(fmix("sly", "worry", k), t, (.9, 1.9)), (-16 * k, -4 * k)); aim(c, mix((.30, -2.3, 1.55), (.20, -1.75, 1.55), ez(q)), (0, 0, 1.42), roll=mix(0, 3, q))
    return up

@shot
def evidence():
    dim("#07090d", .2); box(5, .1, 4, mat("#3c4340", .95, bump=.2, scale=9), (0, 1.6, 1.5), bev=0); box(1.3, .9, .04, mat("#6f7470", .35, .8, bump=.05, scale=90), (0, 0, .74), bev=.01); s = scanner(loc=(0, 0, .76), rot=PI + .35); tg = plate(.09, .05, .0008, .004, paper("#d8b45c"), (-.05, -.235, .80), (1.25, 0, .2)); text("EVIDENCE", .0135, ink("#8c1610"), (0, .008, .001), parent=tg, f=BLACK); text("A", .02, ink(), (0, -.011, .001), parent=tg, f=BLACK); h = empty((0, 0, 2.1)); lathe([(.03, .10), (.05, .08), (.19, -.05), (.185, -.05), (.045, .07), (0, .08)], mat("#1e2a26", .4, .5), parent=h); lathe([(0, -.06), (.03, -.04), (.03, 0), (0, .03)], emis("#ffe2b0", 60), parent=h, n=20); tube([(0, 0, .1), (0, 0, 1.4)], .006, mat("#0a0a0a", .8), h); l = spot((0, 0, 2.02), (0, 0, .7), 260, 78, "#ffdca4", r=.03); area((1.6, 1.0, 1.4), (0, 0, .8), 14, .5, "#5f8ae0"); c = cam(44)
    def up(q, t): a = .06 * math.sin(t * 2.4); h.location = (a, 0, 2.1); l.location = (a, 0, 2.02); l.rotation_euler = (0, -a * .8, 0); aim(c, mix((-.55, -1.75, 1.42), (-.36, -1.2, 1.18), ez(q)), (0, 0, mix(.98, .87, ez(q))), roll=-2)
    return up

@shot
def dropped():
    dim("#131a19", .5); office_light(.7); box(6, 6, .04, mat("#4a4f4b", .7, var=.1), (0, 0, -.02), bev=0); box(4, .1, 3, mat("#6c736c", .9), (0, 1.6, 1.5), bev=0); m = mat("#8d7a52", .85, bump=.15, scale=30); [box(a, b, .36, m, (x, y, .18), bev=.004) for a, b, x, y in ((.52, .012, 0, -.2), (.52, .012, 0, .2), (.012, .40, -.26, 0), (.012, .40, .26, 0))]; text("SETTLED", .075, ink("#2a2115"), (0, -.2075, .19), (PI / 2, 0, 0), f=BLACK); f = [binder(None, (0, 0, 0), c_, t=.07) for c_ in ("#5a1f18", "#20324a", "#3f4a2e", "#5a1f18", "#20324a", "#222")] ; p = [stack(None, (0, 0, 0), 5, i) for i in range(3)]; spot((-.9, -1.1, 1.9), (0, 0, .3), 90, 40, "#ffe2b8"); c = cam(42)
    def up(q, t):
        for i, o in enumerate(f): h = drop(q, .20 + .10 * i, 1.0, .20); o.location = ((-.17 + .07 * i), .14, .02 + h); o.rotation_euler = (PI / 2 + .1 * h if False else .06 * (-1) ** i + h * .7, h * .6 * (-1) ** i, h)
        for i, o in enumerate(p): h = drop(q, .30 + .14 * i, 1.0, .20); o.location = (.05 * (i - 1), -.03, .27 + .03 * i + h); o.rotation_euler = (.3 + h, .2 * (-1) ** i, .4 * i + h)
        s = hit(q, .2, .1) + hit(q, .4, .1) + hit(q, .6, .1); aim(c, (mix(-.52, -.42, q), mix(-1.45, -1.25, q), .86 + .008 * s * math.sin(t * 80)), (0, 0, .30), roll=3)
    return up

@shot
def empty_chair():
    court(); court_light(.75); g = gavel(); g.location = (.35, 2.72, 1.446); g.rotation_euler = (0, 0, .7); box(.62, .12, .9, mat("#4a1712", .5, coat=.2), (0, 3.86, 2.0), bev=.05); q0 = np.random.default_rng(2); v = q0.uniform((-1.6, 1.2, 1.4), (1.6, 3.4, 3.2), (140, 3)); du = mesh("dust", np.repeat(v, 4, 0) + np.tile([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], (140, 1)) * .0025, [tuple(range(k * 4, k * 4 + 4)) for k in range(140)], emis("#ffdca8", .8), smooth=False); area((-1.5, 1.2, 3.4), (0, 3.6, 1.8), 50, .4, "#ffd6a0"); c = cam(42)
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
        x = ph(q, .15, .75); y = mix(-.42, -.78, x); k.location = (.0, y, .762); k.rotation_euler = (0, 0, .1); k.scale = (1.25,) * 3; f.pose(body(t, 6 + 12 * x, 8, 0, 3, True), {"R": dict(to=(-.02, y + .20, .79 - SZ - .02 + .03), pole=(-.6, .1, 1.1), dir=(.1, -1, -.16), palm=(0, 0, -1), curl=.05), "L": rest("L", .25, -.35, 1.27)}, blink(fmix("dead", "stern", .8), t, (.7,)), (0, 5)); aim(c, mix((.32, -1.85, 1.38), (.22, -1.62, 1.28), ez(q)), (.0, -.3, 1.04), roll=2)
    return up

@shot
def debit():
    dim("#10141b", .5); box(3, 3, .04, mat("#8a8676", .5), (0, 0, -.021), bev=0); k = card(None, "DEBIT", "#d9d6cc", "#2c4d8f"); a = area((-.3, .2, .3), (0, 0, 0), 2.6, .12, "#ffe0b0"); area((.3, -.2, .3), (0, 0, 0), 2.2, .2, "#8fb0ff"); c = cam(60)
    def up(q, t): a.location = (mix(-.35, .25, ez(q)), .2, .28); x = ez(q); aim(c, mix((-.05, -.18, .15), (.022, -.10, .105), x), mix((0, 0, 0), (.018, -.012, 0), x), roll=mix(-9, 4, x), fstop=11, focus=(.015, -.01, 0))
    return up

@shot
def readers():
    office(); office_light(); d = contract(title="NEW AGREEMENT"); d["root"].location = (0, -.50, .785); d["root"].rotation_euler = (math.radians(6), 0, PI); fs = [Figure("clerk", loc=(0, 0, SZ + .02)), Figure("lawyer", loc=(-.46, .30, -.16), turn=22), Figure("junior", loc=(.46, .30, -.20), turn=-22)]; gl = [glass(None, .047) for _ in range(3)]; area((-.5, -1.9, 1.7), (0, 0, 1.2), 22, .6, "#ffe2b8"); spot((0, -.9, 2.2), (0, -.45, .78), 60, 40, "#fff3d8"); c = cam(44); pos = ((0.0, -.47, 1.02), (-.20, -.42, 1.10), (.20, -.42, 1.06))
    bs = [lathe([(0, 0), (.047, 0), (.047, .001), (0, .001)], mat("#dfe9f2", .02, trans=1), parent=g) for g in gl]
    def up(q, t):
        for i, (f, g, p) in enumerate(zip(fs, gl, pos)):
            w = (p[0] + .03 * math.sin(t * 1.7 + i * 2), p[1], p[2] - .06 + .01 * math.sin(t * 2.3 + i)); g.location = w; g.rotation_euler = (.35, 0, PI * (0) + (.9, .5, -.5)[i]); a = f.root.rotation_euler[2]; r = Vector(w) - Vector(f.root.location); hx = Vector((math.sin((.9, .5, -.5)[i]) * .15, -math.cos((.9, .5, -.5)[i]) * .13, -.03)); r = r + hx; l = (r.x * math.cos(-a) - r.y * math.sin(-a) - .03, r.x * math.sin(-a) + r.y * math.cos(-a) + .08, r.z)
            f.pose(body(t, (18, 34, 32)[i], (22, 12, 12)[i], 0, (0, 6, -6)[i], i == 0, ph_=i), {"R": dict(to=l, pole=(-.6, .1, .9), dir=(.3, -.95, .1), palm=(.7, 0, -.7), curl=.75), "L": rest("L", .16, -.38, 1.27 if i == 0 else .97)}, blink(FACES["focus"], t, (.8 + i * .5,)), (12 * math.sin(t * 2.6 + i), 20))
        aim(c, mix((.12, -2.05, 1.62), (.02, -1.45, 1.38), ez(q)), (0, -.15, 1.06), roll=mix(2, -1, q))
    return up

@shot
def theend():
    """He waits, pen in hand, next to a scanner."""
    office(); office_light(.8); f = Figure("man", "court", loc=(0, 0, SZ + .02)); s = scanner(loc=(.36, -.66, .76), rot=PI - .3); pn = empty(); cyl(.0045, .14, mat("#14213f", .3, coat=.6), parent=pn); cyl(.0046, .02, mat("#b8933f", .25, 1), (0, 0, .03), parent=pn); area((-.9, -1.6, 1.8), (0, 0, 1.2), 26, .5, "#ffd9ac"); area((1.0, .6, 1.8), (0, 0, 1.2), 24, .4, "#7fa8ff"); c = cam(58)
    def up(q, t):
        k = ph(q, .35, .6); h = (-.17, -.36, .92 + .02 * math.sin(t * 9)); pn.location = (-.10, -.44, .985); pn.rotation_euler = (.5 + .5 * math.sin(t * 11), .5, 0); f.pose(body(t, 2, 4, 14 * k, 5 * k, True), {"R": dict(to=(h[0], h[1], h[2] - SZ - .02), pole=(-.6, .1, 1.0), dir=(.5, -.75, .35), palm=(.6, .2, -.6), curl=.65), "L": rest("L", .30, -.44, 1.36, curl=.1)}, blink(fmix("none", "smug", k), t, (.25, 1.1)), (mix(0, 12, k), mix(0, 8, k) - 6 * ph(q, .72, .85))); aim(c, mix((-.26, -1.75, 1.30), (-.18, -1.42, 1.26), ez(q)), (.06, -.12, 1.06), roll=2, fstop=4, focus=(0, -.14, 1.18))
    return up


# (line, word) where each shot begins
CUTS = [("hook", 0, 0), ("signed", 0, 6), ("block", 1, 0), ("letter", 1, 2), ("advert", 2, 0), ("tiny", 2, 9), ("bin_", 3, 0), ("scanner_", 3, 6), ("scanlight", 4, 0), ("terms", 5, 0), ("creative", 6, 0), ("fine", 6, 4), ("cash9", 6, 11), ("cut", 7, 0), ("double", 7, 5), ("prints", 8, 0),
        ("mails", 8, 3), ("office_", 9, 0), ("unread", 9, 8), ("card_lands", 10, 0), ("overdue", 11, 0), ("kill", 11, 7), ("court_", 11, 13), ("slap", 12, 0), ("realize", 12, 7), ("signature", 12, 9), ("judge_", 13, 0), ("pays", 14, 0), ("door", 15, 0), ("page", 16, 0), ("clause", 17, 0), ("lookup", 17, 6),
        ("flip", 18, 0), ("wall", 18, 6), ("tweet", 19, 0), ("bars", 19, 10), ("evidence", 20, 2), ("dropped", 21, 0), ("empty_chair", 21, 7), ("secret", 21, 15), ("newcard", 22, 0), ("debit", 23, 0), ("theend", 24, 0), ("readers", 24, 4)]

def plan(words):
    L = words["lines"]; at = [0.0 if i == 0 else L[l]["words"][w][1] - .03 for i, (_n, l, w) in enumerate(CUTS)]; end = words["total"]; f = [round(a * FPS) for a in at] + [round(end * FPS)]
    ws = [w for l in L for w in l["words"]]   # q = where each word of the shot begins, 0..1
    return [{"shot": c[0], "f0": a, "f1": b, "q": [round((w[1] * FPS - a) / (b - a), 3) for w in ws if a - 2 <= w[1] * FPS < b - 1]} for c, a, b in zip(CUTS, f, f[1:])]

def render(pl, ks, out, scale, samples, only=()):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); by = {}
    for k in ks:
        p = next(p for p in pl if p["f0"] <= k < p["f1"])
        if not only or p["shot"] in only: by.setdefault(p["shot"], (p, []))[1].append(k)
    for name, (p, fr) in by.items():
        t0 = time.time(); CUR["q"] = p["q"]; reset(); up = S[name](); s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, round(100 * scale); r.use_persistent_data = True; cy = s.cycles; cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transparent_max_bounces, cy.transmission_bounces = 6, 3, 3, 12, 4; cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False; cy.seed = 7
        s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = .35; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 95
        for k in fr:
            t = (k - p["f0"]) / FPS; up((k - p["f0"]) / max(1, p["f1"] - p["f0"] - 1), t); r.filepath = str(out / f"{k:05d}.jpg"); bpy.ops.render.render(write_still=True)
        print(f"SHOT {name} {len(fr)} frames {(time.time() - t0) / len(fr):.1f} s each", flush=True)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--words", required=True); a.add_argument("--out", default="frames"); a.add_argument("--frames", default="::1"); a.add_argument("--scale", type=float, default=1); a.add_argument("--samples", type=int, default=20); a.add_argument("--look", type=int, default=0); a.add_argument("--only", default=""); a.add_argument("--part", default="0/1"); a.add_argument("--plan", action="store_true"); a = a.parse_args(); pl = plan(json.loads(Path(a.words).read_text()))
    if a.plan: (Path(a.words).parent / "plan.json").write_text(json.dumps(pl)); print(len(pl), "shots,", pl[-1]["f1"] / FPS, "s"); [print(f"{p['f0'] / FPS:6.2f} {(p['f1'] - p['f0']) / FPS:5.2f} {p['shot']}") for p in pl]; sys.exit()
    n = pl[-1]["f1"]
    if a.look: ks = [int(p["f0"] + (i + .5) / a.look * (p["f1"] - p["f0"])) for p in pl for i in range(a.look)]; i, m = map(int, a.part.split("/")); shots = [p["shot"] for p in pl][i::m]; only = [x for x in (a.only.split(",") if a.only else shots) if x in shots]; ks = [k for k in ks if only]
    else: s0, s1, s2 = (a.frames.split(":") + ["", ""])[:3]; ks = list(range(int(s0 or 0), int(s1 or n), int(s2 or 1))); only = a.only.split(",") if a.only else ()
    if ks: render(pl, ks, a.out, a.scale, a.samples, only)
