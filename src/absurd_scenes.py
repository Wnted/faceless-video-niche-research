"""The shots of the absurd 3D stories (src/absurd_shorts.py), rendered by Blender without a window.

  blender -b --factory-startup -P src/absurd_scenes.py -- --plan plan.json --out frames/ [--frames 0::8] [--scale 1]
plan.json: scene "absurd", fps, total, shots [{"shot": name, "a": start, "b": end}]. The render loop and the way frames are shared between
machines are those of src/sim_scenes.py (main). A shot is a function that builds its set and returns look(u, s) -> (camera, target, lens), with u from 0 to 1 and s in
seconds since the cut; every frame is set from the time alone, so any machine can render any frame. ENV holds the light, look may change it."""
import math, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import sim_scenes as S
import absurd_kit as K
from absurd_kit import *

DAY = dict(top=(.16, .46, .90), bottom=(.74, .90, 1.0), amb=None, strength=.75, horizon=.42, stars=0.0, sun=3.6)
ROOM = dict(top=(.80, .74, .64), bottom=(.80, .74, .64), amb=(.86, .80, .78), strength=.66, horizon=.5, stars=0.0, sun=2.5)
COLD = dict(top=(.70, .84, .95), bottom=(.70, .84, .95), amb=(.80, .90, 1.0), strength=.66, horizon=.5, stars=0.0, sun=2.1)
NIGHT = dict(top=(.01, .02, .09), bottom=(.05, .08, .24), amb=(.20, .28, .62), strength=.50, horizon=.5, stars=1.0, sun=.9)
ENV, SHOTS = {}, {}


def shot(name, env, rot=(.62, .22, .3)):
    def deco(f): SHOTS[name] = (f, env, rot); return f
    return deco


def rise(o, base, s, speed=.35, delay=0.0, spin=.6, k=0):
    """o leaves the ground slowly and turns while it goes."""
    x = max(0.0, s - delay); z = speed * x * x / (x + .6); o.location = (base[0] + .10 * math.sin(x * .9 + k) * min(1, x), base[1], base[2] + z); o.rotation_euler = (.35 * spin * math.sin(x * .8 + k), .45 * spin * math.sin(x * .7 + k * 2), spin * x * (.5 if k % 2 else -.5)); return z


# ================================================================ story 1: grandma returns gravity
def receipt(parent, loc, title, price, w=.40, n=16):
    """A long receipt: a flat top part to read and a tail that rolls out. roll(x) sets how much of the tail is out."""
    e = empty(parent, loc); p = mat("white", .8); k = mat("black", .8); box((w, .008, .50), p, e, (0, 0, 0)); text("RECEIPT", .046, k, e, (0, -.010, .205)); text(title, .096 if len(title) < 8 else .066, k, e, (0, -.010, .10)); text(price, .13, mat("red", .7), e, (0, -.010, -.045))
    for z in (.160, .030, -.130): box((w * .84, .010, .006), k, e, (0, -.002, z))
    for i in range(14): box((.007 + .007 * (i * 7 % 3), .010, .06), k, e, (-.13 + .020 * i, -.002, -.19))
    tail = [box((w, .008, .135), p, e) for _ in range(n)]; lines = [box((w * (.75 - .2 * (i % 3)), .010, .014), mat((.45, .45, .48), .8), t, (0, -.002, 0)) for i, t in enumerate(tail)]
    def roll(x, t=0.0, floor=-1.0):
        y, z = 0.0, -.25
        for i, o in enumerate(tail):
            if i >= x * n: o.scale = (0, 0, 0); continue
            o.scale = (1, 1, 1); down = z - .11 > floor
            if down: a = .16 * math.sin(i * .9 + t * 2.2); o.location = (0, y - .055 * math.sin(a), z - .055 * math.cos(a)); o.rotation_euler = (-a, 0, 0); y -= .11 * math.sin(a); z -= .11 * math.cos(a)
            else: a = .22 * math.sin(i * 1.3); o.rotation_euler = (PI / 2 - .15 + a, 0, 0); o.location = (0, y - .055, z + .012 + .02 * math.sin(i * 1.3)); y -= .108
    return e, roll


@shot("receipt_gravity", ROOM)
def _():
    room("lilac", window=-1.35, pictures=((1.15, 1.75, "orange"),)); g = fig("grandma", (0, .1, 0)); r, roll = receipt(g["root"], (0, -.34, .40), "GRAVITY", "4.50"); so = sofa((1.35, 1.3, 0), "rose", 1.3); lampe = cyl(.16, .2, mat("yellow", .8, emit=.4), None, (-.62, 1.65, 1.02), r2=.10); lp = cyl(.02, .95, M("steel"), None, (-.62, 1.65, .47)); cups = [(football(None, r=.10), (-.60, .35, .10)), (box((.16, .11, .05), mat("red", .6), None, bevel=.01), (.34, .75, 1.20)), (box((.20, .13, .05), mat("blue", .6), None, bevel=.01), (-.42, .85, .55)), (ball(.07, mat("green", .4), None), (.36, .45, .35))]
    cat = quad("cat", (.50, .75, .42), .5)
    def look(u, s):
        reach(g, 1.25, 1.25, -.12, -.12); g["brows"](0, 1); g["head"].rotation_euler = (.16 - .12 * smooth(s, .5, .9), 0, .10 * math.sin(s * 2)); g["mouth"](.026, .010 + .012 * abs(math.sin(s * 9)) * (s < 1.6)); roll(.35 + .65 * smooth(s, 0, 1.0), s, -.385); r.location.z = .40 + .012 * math.sin(s * 5)
        lift = lambda k, d: .17 * k * max(0, s - d) ** 1.1
        cat["root"].location = (.50, .75, .42 + lift(1.25, .0)); cat["root"].rotation_euler = (.5 * smooth(s, .1, 1.6), .7 * smooth(s, .1, 2.2), .5 + .3 * s); so.location.z = lift(.8, .25); so.rotation_euler = (0, -.16 * smooth(s, .25, 2), 0); lampe.location.z = 1.02 + lift(1.0, .18); lp.location.z = .47 + lift(1.0, .18); lampe.rotation_euler = (0, .18 * smooth(s, .2, 2), 0)
        for i, (o, q) in enumerate(cups): o.location = (q[0], q[1], q[2] + lift(1.5 + .2 * i, .05 * i)); o.rotation_euler = (s * (1 + .2 * i), s * .8, i)
        cat["tail"].rotation_euler = (0, 0, osc(s, .8, .5)); cat["head"].rotation_euler = (0, 0, -.6)
        return (.12 - .1 * u, -2.75 + .55 * smooth(u), 1.02 - .1 * u), (0, 0, .50 - .03 * u), 44
    return look


@shot("return_counter", ROOM)
def _():
    counter, goods = shop(); g = fig("grandma", (-.44, -.80, 0), PI * .80); c = fig("clerk", (.25, .55, .12), 0); b, ring = gravity_ball(); base = [tuple(o.location) for o in goods]; bell = ball(.06, mat("yellow", .25), counter, (.85, -.3, .61), scale=(1, 1, .7)); t0 = 1.05
    def look(u, s):
        x = smooth(s, .10, .45); y = min(1, max(0, (s - .45) / .28)); z = .58 + .24 + .55 * (1 - y * y); b.location = (lerp(-.50, .05, x), lerp(-.75, -.24, x), z if s > .10 else 1.35); ring.rotation_euler = (.18, .30, s * 2)
        hit = max(0, s - .73); shake = math.exp(-hit * 6) * math.sin(hit * 40) * (hit > 0); counter.location.z = .05 * shake; counter.rotation_euler = (0, .02 * shake, 0)
        a = 2.4 - 1.2 * smooth(s, .4, .75); reach(g, a, a); g["head"].rotation_euler = (-.05, 0, -.3); c["brows"](0, 1.3 if hit else 0); c["mouth"](.03, .008 + .03 * (hit > 0))
        f = max(0, s - t0); z = rise(c["root"], (.25, .55, .12), s, .55, t0, .5, 1); flail(c, s, .8) if f > 0 else reach(c, .5 + .8 * bool(hit), .5 + .8 * bool(hit))
        rise(g["root"], (-.44, -.80, 0), s, .30, t0 + .25, .25, 2); g["root"].rotation_euler.z += PI * .80
        for i, (o, p) in enumerate(zip(goods, base)): rise(o, p, s, .30 + .25 * ((i * 37) % 10) / 10, t0 - .1 + .05 * (i % 9), .8, i); o.location.y = p[1] - .25 * min(1, f) * ((i * 13) % 5) / 5
        return (.65 - .4 * u, -3.7 + .3 * u, 1.35 + .1 * shake), (.0, .1, .72 + .02 * shake), 36
    return look


@shot("four_fifty", ROOM)
def _():
    counter, goods = shop(); g = fig("grandma", (-.42, -.42, .55), PI * .5 - .5); c = fig("clerk", (.55, .1, .65), -.7); base = [tuple(o.location) for o in goods]; coins = [cyl(.055, .016, mat("yellow", .25, spec=.9), None, seg=26, bevel=.004) for _ in range(5)]; reg = empty(counter, (.06, -.28, .58)); box((.42, .36, .24), M("steel", .5), reg, (0, 0, .12), .03); scr = box((.30, .04, .13), mat((.05, .16, .10), .3), reg, (0, -.10, .32), .01); text("4.50", .11, mat((.3, 1, .4), .5, emit=2), reg, (0, -.128, .32)); bag = empty(None); box((.24, .10, .18), mat("red", .5), bag, bevel=.03); arc(.07, .012, 0, PI, mat("red", .5), bag, (0, 0, .09))
    def look(u, s):
        for d, p, k in ((g, (-.44, -.42, .50), 0), (c, (.52, .15, .62), 2)): d["root"].location = (p[0], p[1], p[2] + .05 * math.sin(s * 1.4 + k)); d["root"].rotation_euler.y = .16 * math.sin(s * 1.1 + k) + (-.12 if k else .12); flail(d, s, .35)
        reach(g, 1.4 + .3 * math.sin(s * 5), None); reach(c, None, 1.35); g["brows"](.5, 0); g["head"].rotation_euler = (-.3 * smooth(s, .4, 1.4), 0, .4); c["head"].rotation_euler = (0, 0, -.3); bag.location = (-.52, -.72, .82 + .03 * math.sin(s * 2)); bag.rotation_euler = (0, .2 * math.sin(s), .2)
        for i, o in enumerate(coins): q = max(0, s - .10 * i); o.location = (.22 - .13 * i + .05 * math.sin(q * 2 + i), -.34 - .03 * i, 1.06 + .05 * i + .20 * q + .75 * max(0, s - 1.25 - .07 * i) ** 1.6); o.rotation_euler = (1.3 + q * 2.0, q * 1.4 + i, 0)
        for i, (o, p) in enumerate(zip(goods, base)): o.location = (p[0], p[1] - .35 - .4 * ((i * 13) % 5) / 5, p[2] + .25 + .3 * ((i * 7) % 5) / 5 + .04 * math.sin(s + i)); o.rotation_euler = (s * .3 + i, .3 * i, s * .2)
        return (.05, -3.5 + .4 * smooth(u), 1.35), (.05, 0, .92), 42
    return look


@shot("dog_kite", DAY)
def _():
    lawn(tufts=300); tree((-2.6, 5.5, 0), 1.6); tree((2.5, 7, 0), 1.9); post = lamp_post((-.42, 0, 0), 2.2); y = fig("you", (-.12, 0, .22), .1); d = quad("dog", (0, 0, 0), .9, 1.25); rope = tube((0, 0, 0), (0, 0, 1), .009, mat("red", .6)); col = d["body"]; c = mesh_ob(torus(.105, .018), mat("red", .4), d["head"], (0, .05, -.09)); cl = [cloud((-3.2, 14, 7), 1.0, 1), cloud((3.4, 16, 9), 1.2, 2), cloud((-1, 18, 12), 1.1, 4)]
    clouds = cl
    def look(u, s):
        q = (.42 + .22 * math.sin(s * 1.1), .15, 1.95 + .55 * smooth(s, 0, 2.6) + .06 * math.sin(s * 2.2)); d["root"].location = q; d["root"].rotation_euler = (.15 * math.sin(s * 1.7), .28 * math.sin(s * 1.1 + .6), -.9 + .25 * math.sin(s * .9)); gallop(d, s, 1.9, .95); d["head"].rotation_euler = (.25, 0, .3)
        y["root"].location.z = .22 + .10 * math.sin(s * 1.6); y["root"].rotation_euler = (0, .22 + .10 * math.sin(s * 1.3), .1); y["armL"].rotation_euler = (0, 1.75, 0); reach(y, None, 2.75, 0, .35); y["legL"].rotation_euler = (osc(s, .7, .5), .15, 0); y["legR"].rotation_euler = (osc(s, .7, .5, 2), -.2, 0); y["head"].rotation_euler = (-.38, 0, 0); y["brows"](-.6, 1); y["mouth"](.03, .025)
        a = y["root"].location; S.set_tube(rope, (a.x + .27, -.02, a.z + .76), (q[0] - .06, q[1] - .2, q[2] + .33), .008)
        return (.35 + .1 * u, -4.4, .75), (.10, 0, 1.38 + .12 * u), 42
    return look


@shot("soup_leaves", ROOM)
def _():
    room("sky", window=1.3, pictures=((-1.2, 1.7, "yellow"),)); t = table((0, -.15, 0), 1.3, .7, .46, "white"); bowl(t, (0, -.1, .485), .17, "teal"); g = fig("grandpa", (0, .42, .12), 0); e, wob = soup_blob(.135); sp = empty(g["armR"], (.012, -.02, -.22)); capsule(.011, .16, M("steel", .25), sp, (0, 0, -.07), 8); ball(.036, M("steel", .25), sp, (0, 0, -.18), scale=(1, .4, 1.3), seg=14)
    def look(u, s):
        z = .60 + .42 * smooth(s, .15, 2.2); e.location = (.02 * math.sin(s * 2), -.26, z); wob(s); g["head"].rotation_euler = (.30 - .55 * smooth(s, .3, 1.8), 0, 0); g["brows"](-.4, 1.2 * smooth(s, .3, .8)); g["mouth"](.03, .012 + .028 * smooth(s, .4, 1)); reach(g, .9, 1.35 + .35 * math.sin(s * 6), .1, .1)
        return (.55 - .4 * u, -2.35 + .1 * u, 1.05), (0, 0, .72 + .06 * u), 42
    return look


@shot("ceiling_lunch", ROOM)
def _():
    d = 2.2; room("sky", window=-1.0, h=3.0); no_shadow(box((11, 10, .2), mat("white", .9), None, (0, d - 3.4, 2.75))); cyl(.01, .5, mat("black"), None, (.55, .5, 2.4)); cyl(.20, .20, mat("red", .6), None, (.55, .5, 2.10), r2=.09); ball(.08, mat((1, .85, .5), .4, emit=3), None, (.55, .5, 2.02))
    g = fig("grandpa", (-.30, .3, 2.62), 0); g["root"].rotation_euler = (0, PI, 0); sit(g); e, wob = soup_blob(.13); sp = empty(g["armR"], (.012, -.02, -.22)); capsule(.011, .16, M("steel", .25), sp, (0, 0, -.07), 8); ball(.036, M("steel", .25), sp, (0, 0, -.18), scale=(1, .4, 1.3), seg=14); t = table((.35, .6, 0), 1.3, .7, .46, "white"); bowl(t, (0, -.1, .485), .17, "teal"); y = fig("you", (-.75, .75, .0), .1)
    def look(u, s):
        x = smooth(s, .2, 1.8); e.location = (-.62, -.08 + .02 * math.sin(s * 3), 1.72 + .10 * u); e.scale = (.85 - .40 * smooth(s, 1.0, 2.6),) * 3; wob(s); reach(g, .7, 1.25 + .5 * math.sin(s * 5), .1, .2); m = abs(math.sin(s * 8)); g["mouth"](.030, .008 + .022 * m); g["head"].rotation_euler = (.12, 0, .05 * math.sin(s * 3)); g["brows"](0, .3)
        y["head"].rotation_euler = (-.55, 0, 0); y["brows"](-.3, 1); return (.10, -3.5 + .5 * smooth(u), 1.25 + .1 * u), (-.10, 0, 1.38 + .20 * smooth(u)), 40
    return look


def pitch():
    lawn(60, "grass", 0, hills=False)
    for i in range(9): box((30, 2, .012), mat((.24, .56, .12), .95), None, (0, -6 + 4 * i, 0))
    for a, b in (((14, .1, .016), (0, 6, .006)), ((.1, 12, .016), (0, 0, .006))): box(a, mat("white", .9), None, b)
    w = mat("white", .4)
    for x in (-1.6, 1.6): cyl(.05, 1.6, w, None, (x, 9, .8), seg=12)
    cyl(.05, 3.3, w, None, (0, 9, 1.6), seg=12).rotation_euler = (0, PI / 2, 0)
    for i in range(17): S.tube((-1.6 + .2 * i, 9.6, 0), (-1.6 + .2 * i, 9.05, 1.6), .006, w)
    for i in range(8): S.tube((-1.6, 9.05 + .07 * (7 - i), .2 * i), (1.6, 9.05 + .07 * (7 - i), .2 * i), .006, w)
    for z in range(3): box((24, 1, .6), mat(("navy", "blue", "navy")[z], .8), None, (0, 12.5 + z, .3 + .6 * z), .02)


@shot("match_up", DAY)
def _():
    pitch(); ps = [((-.75, .3, .25), "red"), ((.72, .9, .6), "blue"), ((-.35, 2.4, 1.1), "blue"), ((1.05, 3.4, 1.5), "red"), ((-1.4, 4.2, .7), "red"), ((.2, 5.6, 2.2), "blue"), ((-1.1, 6.6, 2.6), "blue"), ((1.7, 6.9, .8), "red")]; fs = []
    for i, (p, c) in enumerate(ps): f = fig("kevin" if c == "red" else "a", p, .4 * math.sin(i * 2.1)); fs.append((f, p))
    b = football(None, r=.15)
    def look(u, s):
        for i, (f, p) in enumerate(fs): x = smooth(s, .25 + .04 * i, 1.6 + .1 * i); f["root"].location = (p[0] + .05 * math.sin(s + i), p[1], p[2] * (.06 + 1.1 * x) + .22 * s * x); f["root"].rotation_euler = (.35 * math.sin(s * .8 + i) * x, .5 * math.sin(s * .7 + 2 * i) * x, .4 * math.sin(i * 2.1) + .3 * s * x); flail(f, s, .4 + x); f["mouth"](.03, .008 + .03 * x); f["brows"](-.4 * x, x)
        b.location = (.12 + .03 * math.sin(s), -.35, .16 + 1.55 * smooth(s, 0, 2.6) ** .8); b.rotation_euler = (s * 2.2, s, 0)
        return (.1, -3.7, .62 + .2 * u), (.05, 2, .95 + .45 * u), 36
    return look


@shot("second_half", DAY)
def _():
    cl = [cloud((x, y, z), k, i) for i, (x, y, z, k) in enumerate(((-1.7, 3, -1.1, .8), (1.8, 4, -.7, .9), (0, 5.5, -1.6, 1.2), (-2.4, 8, .6, 1.0), (2.8, 9, 1.8, 1.1), (-.3, 2.2, -1.35, .6), (0, 14, -3, 3.2), (-6, 16, -3, 3), (6, 17, -3, 3)))]; r = fig("ref", (0, 0, 0), 0); wh = empty(r["head"], (0, -.24, -.075)); ball(.035, mat("yellow", .3), wh, seg=12); box((.03, .06, .02), mat("yellow", .3), wh, (0, .03, .012), .004); ps = [(fig(w, p, a), p) for w, p, a in (("kevin", (-.72, .9, .75), .5), ("a", (.78, 1.0, -.25), -.5), ("kevin", (.62, 2.6, 1.45), -.2), ("a", (-1.0, 2.8, -.5), .3))]; b = football(None, r=.14)
    def look(u, s):
        r["root"].location = (0, 0, .05 * math.sin(s * 1.5)); r["root"].rotation_euler = (0, .15 * math.sin(s * 1.2), .15 * math.sin(s)); r["armR"].rotation_euler = (-2.9, -.1, 0); reach(r, .3); r["armL"].rotation_euler = (-1.5 + .25 * math.sin(s * 14), .2, 0); r["brows"](.7); r["legL"].rotation_euler = (osc(s, .6, .5), 0, 0); r["legR"].rotation_euler = (osc(s, .6, .5, 2), 0, 0)
        for i, (f, p) in enumerate(ps): f["root"].location = (p[0], p[1], p[2] + .10 * math.sin(s * 1.1 + i)); f["root"].rotation_euler = (s * .5 * (-1) ** i, .5 * math.sin(s * .6 + i), s * .4 + i); flail(f, s, 1.1)
        b.location = (.33, -.4, .95 + .07 * math.sin(s * 1.5)); b.rotation_euler = (s, s * .7, 0)
        return (.25 - .3 * u, -3.0, .85), (.02, .3, .42), 38
    return look


@shot("cow_scale", DAY)
def _():
    lawn(tufts=300, avoid=1.5); fence(-5, 5, 4.2, .8, "wood"); barn = empty(None, (-3.6, 9, 0)); box((4, 3, 2.4), mat("red", .8), barn, (0, 0, 1.2), .04); [setattr(box((2.9, 3.6, .18), mat((.16, .14, .16), .8), barn, (s * 1.1, 0, 2.85), .03), "rotation_euler", (0, s * .55, 0)) for s in (-1, 1)]
    c = S.cow(); sc = empty(); box((2.5, 1.3, .16), M("steel", .4), sc, (0, 0, .10), .04); box((2.2, 1.1, .02), mat("black", .8), sc, (0, 0, .19)); cyl(.06, 1.0, M("steel", .4), sc, (.0, -.78, .55)); box((1.15, .16, .52), mat("navy", .4), sc, (0, -.82, .98), .05); vals = (600, 540, 460, 370, 280, 190, 110, 50, 20, 0, 0); num = [text(f"{v} KG", .30, mat((1, .75, .1), .5, emit=2), sc, (0, -.905, .98)) for v in vals]
    def look(u, s):
        x = smooth(s, .35, 2.4); c["root"].location = (.05, .35, .20 + 1.15 * x); c["root"].rotation_euler = (0, .10 * math.sin(s * 1.3) * x, -.45 + .3 * x)
        for k, leg in enumerate(c["legs"]): leg.rotation_euler = (0, .45 * math.sin(s * 6 + k * 1.7) * x, 0)
        c["head"].rotation_euler = (0, .15 * math.sin(s * 1.7) + .2, .2 * math.sin(s)); c["tail"].rotation_euler = (.5 * math.sin(s * 3.1), 0, 0); k = min(len(num) - 1, int(smooth(s, .3, 2.0) * (len(num) - 1) + .001))
        for i, o in enumerate(num): o.scale = (1, 1, 1) if i == k else (0, 0, 0)
        return (-.9 + .2 * u, -6.6, 1.4 + .1 * u), (-.16, 0, 1.02 + .12 * u), 40
    return look


def calendar(day, loc):
    e = empty(None, loc); box((.95, .04, .80), mat("white", .8), e, bevel=.01); box((.95, .05, .22), mat("red", .7), e, (0, 0, .30), .01); text(day, .155 if len(day) > 7 else .20, mat("black"), e, (0, -.03, -.06)); return e


def cat_room(day):
    room("rose", window=None, pictures=()); calendar(day, (.0, 2.12, 2.02)); box((1.5, .42, .06), mat("wood", .6), None, (1.45, 1.75, 1.35), .01); jar((1.2, 1.7, 1.38), (.1, .4, .5), .3, "TEA"); mesh_ob(S.torus(.55, .10), mat("yellow", .9), None, (0, .0, .02)); cyl(.55, .03, mat("teal", .95), None, (0, 0, .02), seg=48); return quad("cat", (0, 0, 0), .7, 1.6)


@shot("cat_monday", ROOM)
def _():
    c = cat_room("MONDAY")
    def look(u, s):
        c["root"].location = (0, 0, 1.52 - .07 * s); c["root"].rotation_euler = (.25 * math.sin(s * .8), PI - .9 + .35 * s, .8 + .15 * s); gallop(c, s, .35, 1.0); c["head"].rotation_euler = (0, 0, .4 * math.sin(s)); c["tail"].rotation_euler = (0, 0, .5 * math.sin(s * 2))
        return (0, -3.7 + .25 * u, 1.35), (0, .2, .94), 41
    return look


@shot("cat_thursday", ROOM)
def _():
    c = cat_room("THURSDAY"); dust = [ball(.05, mat("white", .9), None, seg=10) for _ in range(10)]
    def look(u, s):
        z = .16 * (1 - smooth(s, 0, .75)); c["root"].location = (0, 0, z); q = max(0, s - .75); c["root"].rotation_euler = (0, 0, .75); c["body"].location.z = .27 - .06 * math.exp(-q * 5) * abs(math.sin(q * 9)) * (q > 0)
        for g in c["legs"]: g.rotation_euler = (.15 * (z > .01) * math.sin(s * 3), 0, 0)
        c["head"].rotation_euler = (-.10 * smooth(s, .9, 1.2), 0, -.7 * smooth(s, .9, 1.2)); c["tail"].rotation_euler = (0, 0, .4 * math.sin(s * 3))
        for i, o in enumerate(dust): a = i * .63; r = .35 + .5 * min(1, q * 1.6); o.location = (r * math.cos(a), r * math.sin(a), .05 + .06 * min(1, q * 2)) if 0 < q < .7 else (0, 0, -90); o.scale = (max(.01, 1 - q / .7),) * 3
        return (0, -3.7 + .3 * u, 1.35), (0, .2, .88 - .06 * u), 41
    return look


@shot("house_tied", DAY)
def _():
    lawn(tufts=250, spread=6, avoid=2.0); h, _w = house((0, 1.6, 0), "cream", "red", 1.05); ropes = []; pegs = []
    for sx in (-1, 1):
        for z, y in ((2.75, .6), (1.75, .6)): p = (sx * (2.05 if z > 2 else 1.75), -.9 if z > 2 else -.4, 0); q = cyl(.05, .4, mat("wood"), None, (p[0], p[1], .12), seg=10); q.rotation_euler = (0, sx * .4, 0); ropes.append((tube((0, 0, 0), (0, 0, 1), .02, mat("yellow", .8)), (sx * (.12 if z > 2 else 1.42), y, z), p))
    f = [fig("dad", (-.72, -.55, 0), PI - .3), fig("you", (.05, -.8, 0), PI), fig("sister", (.70, -.55, 0), PI + .3)]; hold = [tube((0, 0, 0), (0, 0, 1), .014, mat("yellow", .8)) for _ in f]
    def look(u, s):
        z = .16 + .10 * math.sin(s * 5) + .05 * math.sin(s * 11); h.location.z = z; h.rotation_euler = (0, .035 * math.sin(s * 4), 0)
        for r, a, b in ropes: S.set_tube(r, (a[0], a[1], a[2] + z), b, .02)
        for i, (d, r) in enumerate(zip(f, hold)): d["root"].location.z = max(0, .10 * math.sin(s * 5 + i)); d["root"].rotation_euler.x = -.28 + .06 * math.sin(s * 5 + i); reach(d, 2.4, 2.4, .02, .02); p = d["root"].location; S.set_tube(r, (p.x, p.y + .28, p.z + .80), (p.x * .9, .72, 1.75 + z), .014); run(d, s, 1.2, .35)
        return (1.5 - .5 * u, -6.0, 1.7), (0, .4, 1.02), 39
    return look


@shot("garden_leaves", DAY)
def _():
    lawn(tufts=0); h, _w = house((-.1, 2.6, 0), "cream", "red", 1.05); cyl(1, .06, mat((.20, .10, .04), .95), None, (0, 0, .01), seg=40).scale = (1.75, 1.05, 1); g = empty(); m = M("grass", .95)
    top = cyl(1, .16, m, g, (0, 0, 0), seg=40); top.scale = (1.7, 1.0, 1); e = mesh_ob(S.torus(1, .001), m, g); rng = random.Random(3)
    for i in range(26): a = rng.uniform(0, math.tau); r = math.sqrt(rng.random()) * .9; ball(rng.uniform(.18, .34), mat((.26, .13, .05), .95), g, (1.5 * r * math.cos(a), .85 * r * math.sin(a), -.18 - .35 * (1 - r)), seg=12)
    tree((-1.0, .15, .06), .95, g); fence(-.55, 1.5, .75, .5, "white", empty(g, (0, 0, .08))); sh = empty(g, (.95, .15, .08)); box((.7, .55, .7), mat("teal", .8), sh, (0, 0, .35), .02); [setattr(box((.55, .72, .06), mat("wood", .8), sh, (s * .2, 0, .80), .01), "rotation_euler", (0, s * .5, 0)) for s in (-1, 1)]; box((.24, .03, .45), mat("white", .7), sh, (0, -.28, .25), .01)
    gn = fig("grandpa", (.10, -.45, .08), 0, .55); ropes = [S.tube((.55 * k, -1.0, .02), (.55 * k, -.95, .1), .01, mat("yellow"), g) for k in (-1, 1)]; gn["root"].parent = g; fl = [ball(.05, mat(c, .7), g, (x, -.55, .22), seg=10) for x, c in ((-.5, "red"), (-.35, "yellow"), (.45, "pink"), (.62, "red"))]; st = [capsule(.008, .1, mat("green"), g, (o.location.x, -.55, .13), 6) for o in fl]; y = fig("you", (-.75, -1.55, 0), PI - .5)
    def look(u, s):
        z = 1.45 * smooth(s, .0, 2.6) + .10; g.location = (.08 * math.sin(s), 0, z); g.rotation_euler = (.03 * math.sin(s * 1.3), .06 * math.sin(s * 1.1), .10 * s); reach(gn, None, 2.6 + .3 * math.sin(s * 9), 0, .2); gn["brows"](-.4, 1); y["head"].rotation_euler = (-.45, 0, 0); reach(y, 1.9, 1.9, .3, .3)
        return (.6, -6.0, 1.0 + .1 * u), (-.02, 0, 1.28 + .2 * u), 38
    return look


@shot("sold", ROOM)
def _():
    room("cream", "pave", d=1.9); box((3.4, .46, .07), mat("wood", .6), None, (0, 1.0, .62), .015); box((3.4, .46, .07), mat("wood", .6), None, (0, 1.0, 1.75), .015); box((3.4, .05, 1.2), mat((.70, .60, .45), .9), None, (0, 1.24, 1.18)); st = empty(None, (0, .86, .66)); cyl(.24, .05, mat("purple", .5), st, (0, 0, .03), seg=36, bevel=.01); lab = box((.80, .03, .17), mat("white", .8), None, (0, .765, .53), .008); text("GRAVITY  4.50", .088, mat("black"), None, (0, .745, .53)); sg = empty(None, (0, .80, 1.42)); box((.86, .03, .34), mat("red", .6), sg, (0, 0, -.38), .02); text("SOLD", .25, mat("white", .6, emit=.4), sg, (0, -.022, -.385)); [S.tube((x, 0, 0), (x * 1.0, 0, -.22), .006, mat("black"), sg) for x in (-.3, .3)]
    for x, c in ((-1.05, "teal"), (1.05, "orange")): box((.42, .3, .5), mat(c, .6), None, (x, .95, .91), .02); box((.3, .31, .15), mat("white", .8), None, (x, .945, .95), .005)
    f = [fig("grandma", (-.62, -.05, 0), PI - .35), fig("you", (.62, -.03, 0), PI + .35), fig("clerk", (1.0, .25, .3), PI * .25)]
    def look(u, s):
        q = u - .63; sg.location.z = 1.42 + 2.4 * drop(q / .12, .10) if q < .12 else 1.42; sg.rotation_euler = (0, .20 * math.exp(-max(0, q) * 9) * math.sin(max(0, q) * 40), 0)
        for i, d in enumerate(f[:2]): d["root"].location.z = .10 + .06 * math.sin(s * 1.3 + i * 2); d["root"].rotation_euler.y = .16 * math.sin(s + i * 2); flail(d, s, .3); d["head"].rotation_euler = (-.1, 0, .25 * math.sin(s * 2 + i))
        f[2]["root"].location = (2, 2, -9)
        return (.0, -3.3 + .55 * smooth(u), 1.15), (0, .5, .76 + .06 * u), 40
    return look


@shot("kevin_has_it", DAY)
def _():
    hs = street(2.1, 5, -6.9); k = fig("kevin", (0, .3, .02), 0); b, ring = gravity_ball(k["root"], (0, -.36, .34), .20); things = []; rng = random.Random(6)
    mk = [lambda: car("yellow", size=.75), lambda: car("blue", size=.75), lambda: football(None, r=.13), lambda: S.cow()["root"], lambda: tree((0, 0, 0), .8), lambda: car("teal", size=.7), lambda: hen()["root"], lambda: quad("dog")["root"], lambda: lamp_post(h=1.4), lambda: broccoli((0, 0, 0), .4), lambda: bowl(None, (0, 0, 0), .2, "teal")]
    for i, f in enumerate(mk): e = empty(); o = f(); o.parent = e; o.location = (0, 0, -.4); a = -.35 + (PI + .7) * i / (len(mk) - 1); things.append((e, a, .02 + .06 * ((i * 7) % len(mk)), i))
    def look(u, s):
        reach(k, 1.15, 1.15, -.25, -.25); k["brows"](-.2, 1); k["mouth"](.045, .016); ring.rotation_euler = (.35, .25, s * 3); k["head"].rotation_euler = (-.05, .08 * math.sin(s * 3), .1 * math.sin(s * 2))
        for e, a, d, i in things: x = min(1, max(0, (s - d) / .55)) ** 1.6; r = lerp(4.4, .98 + .22 * (i % 3), x); w = .02 * math.sin(s * 30 + i) * (x >= 1); e.location = (r * math.cos(a) * .80 + w, .55 + .25 * (i % 2), .62 + r * math.sin(a) * 1.0); e.rotation_euler = ((1 - x) * 5 + .4 * i, (1 - x) * 3 + .6 * i, i * 1.1); e.scale = (.62 if i in (0, 1, 3, 5) else .85,) * 3
        return (.3 - .3 * u, -4.3, 1.05), (0, 0, .68), 40
    return look


@shot("kevin_party", ROOM)
def _():
    room("purple", "floor", d=1.7); cs = ["red", "yellow", "teal", "orange", "pink", "blue"]; fl = []
    for i in range(16): x = -2.4 + .32 * i; fl.append(ball(.075, mat(cs[i % 6], .4, emit=.5), None, (x, 1.60, 2.32 - .25 * abs(math.sin(x * 1.3))), scale=(1, 1, 1.25), seg=16))
    k = fig("kevin", (0, .5, .02), 0); b, ring = gravity_ball(k["root"], (0, -.33, .32), .19); g = []; W = ("a", "sister", "clerk", "b", "dad", "c", "you", "sock")
    def hat(d, c): o = cyl(.10, .22, mat(c, .6), d["head"], (0, .0, .27), seg=20, r2=.004); ball(.03, mat("white"), d["head"], (0, 0, .385), seg=10)
    hat(k, "yellow")
    for i, w in enumerate(W): a = math.radians((-14, 22, 52, 78, 104, 130, 158, 194)[i]); d = fig(w, (0, 0, 0)); hat(d, cs[i % 6]); g.append((d, a, i))
    def look(u, s):
        reach(k, 1.15, 1.15, -.25, -.25); k["mouth"](.045, .020); k["brows"](-.2, 1); ring.rotation_euler = (.35, .25, s * 3); k["head"].rotation_euler = (0, .10 * math.sin(s * 6), 0)
        for d, a, i in g:
            r = .34 + .02 * math.sin(s * 9 + i)
            if i == 1: r += .75 * max(0, math.sin(min(1, max(0, (s - .5) / 1.3)) * PI)) ** .7   # one guest runs for it and slides back
            d["root"].location = (r * math.cos(a), .62 + .06 * (i % 2), .56 + r * math.sin(a) * 1.05); d["root"].rotation_euler = (0, PI / 2 - a, 0); flail(d, s * 1.6, .7); d["brows"](-.7, 1); d["mouth"](.03, .022)
            if i == 1: run(d, s, 4.0, 1.0)
        return (.1, -4.1 + .25 * u, 1.05), (0, .3, .55), 37
    return look


@shot("buy_back", DAY)
def _():
    street(2.4, 5, -7.6); g = fig("grandma", (-.40, 0, 0), .85); k = fig("kevin", (.44, 0, 0), -.85); b, ring = gravity_ball(None, (0, -.12, .52), .19); coins = [cyl(.06, .016, mat("yellow", .25, spec=.9), None, seg=26, bevel=.004) for _ in range(4)]; note = empty(None); box((.52, .02, .25), mat("white", .7), note, bevel=.01); text("4.60", .19, mat("red"), note, (0, -.016, 0))
    def look(u, s):
        x = smooth(s, .5, 1.3); b.location = (lerp(.16, -.14, x), -.22, .42); ring.rotation_euler = (.35, .25, s * 3); reach(g, 1.3, 1.3); reach(k, 1.3, 1.3); k["brows"](.3, 0); g["brows"](.5, 0); g["head"].rotation_euler = (0, 0, .15); k["head"].rotation_euler = (.12, 0, 0); note.location = (0, -.30, 1.16 + .02 * math.sin(s * 3)); note.scale = (pop(s / .3 - .4),) * 3
        for i, o in enumerate(coins): o.location = (lerp(-.16, .20, x) + .02 * i, -.30, .74 + .05 * i + .16 * math.sin(x * PI)); o.rotation_euler = (1.2, s * 4 + i, 0)
        return (0, -2.95 + .2 * u, .95), (0, 0, .56), 42
    return look


@shot("all_down", DAY)
def _():
    hs = street(2.1, 5, -6.9); T = [(lambda: S.cow()["root"], -.15, 1.5, .10), (lambda: car("yellow", size=.8), .95, .1, .45), (lambda: football(None, r=.15), .15, -.5, .30), (lambda: hen()["root"], .30, .2, .62), (lambda: tree((0, 0, 0), .9), -1.3, .9, .75), (lambda: broccoli((0, 0, 0), .45), .75, -.7, .95), (lambda: car("blue", size=.8), -.75, -.75, 1.15), (lambda: football(None, r=.15), -.15, -.9, 1.35), (lambda: hen()["root"], .62, -.3, 1.45), (lambda: bowl(None, (0, 0, 0), .2, "teal"), 0, -.6, 1.7)]; ob = [(f(), x, y, d) for f, x, y, d in T]; ps = [(fig("kevin", (0, 0, 0)), .25, .9, .55), (fig("ref", (0, 0, 0)), -.35, .15, 1.05), (fig("a", (0, 0, 0)), 1.2, .75, 1.3)]; dust = [ball(.09, mat("white", .95), None, seg=10) for _ in range(40)]; cat = quad("cat", (0, 0, 0), .5, 1.3)
    def look(u, s):
        q = 0; n = 0
        for i, (o, x, y, d) in enumerate(ob): k = (s - d) / .55; z = 3.6 * drop(k, .10); o.location = (x, y, z + (.15 if i in (2, 7) else 0)); o.rotation_euler = ((1 - min(1, max(0, k))) * 1.2, (.4 if i in (4,) else 0) + (1 - min(1, max(0, k))) * .8, .5 * i); q += math.exp(-max(0, k - .6) * 5) * (k > .6)
        for i, (p, x, y, d) in enumerate(ps): k = (s - d) / .55; z = 3.6 * drop(k, .08); p["root"].location = (x, y, z + .12); f = k > .6; p["root"].rotation_euler = (-PI / 2 if f else s, 0, .8 * i); flail(p, s * 2, 1.0 if not f else .25); p["mouth"](.03, .03)
        for j, o in enumerate(dust): i = j // 4; r = ob[i] if i < 10 else ob[0]; k = (s - r[3]) / .55 - .6; a = j * 1.6; o.location = (r[1] + (.3 + .6 * k) * math.cos(a), r[2] + .4 * math.sin(a) * (1 + k), .08 + .25 * k) if 0 < k < .8 else (0, 0, -90); o.scale = (max(.01, 1.2 * (1 - k / .8)),) * 3
        cat["root"].location = (.05, -1.75, 3.0 * (1 - smooth(u, .25, .86) ** .8)); gallop(cat, s, .4, .5 * (u < .86)); cat["head"].rotation_euler = (0, 0, -.45 * smooth(u, .88, .94)); j = .035 * math.sin(s * 60) * min(1, q)
        return (.1, -5.9, 1.35 + j), (0, 0, .82 + j), 38
    return look


@shot("soup_back", ROOM)
def _():
    room("sky", window=1.3, pictures=((-1.2, 1.7, "yellow"),)); t = table((0, -.15, 0), 1.3, .7, .46, "white"); bowl(t, (0, -.1, .485), .17, "teal"); g = fig("grandpa", (0, .42, .12), 0); e, wob = soup_blob(.14); m = M("soup", .15, spec=.9); rng = random.Random(2); h = g["head"]
    run_ = [ball(1, m, h, (x, y, z), scale=(1, 1, 1), seg=18) for x, y, z in ((0, -.03, .17), (-.13, -.13, .06), (.12, -.14, .05), (0, -.19, .09), (.17, -.02, .02), (-.18, 0, .0))]; dr = [ball(rng.uniform(.02, .045), m, None, seg=10) for _ in range(26)]; v = [(rng.uniform(-1.4, 1.4), rng.uniform(-1.2, .4), rng.uniform(.6, 2.3)) for _ in dr]; pud = cyl(.30, .008, m, t, (.05, -.08, .487), seg=30)
    def look(u, s):
        z = 2.2 - 6.5 * max(0, s) ** 2; hit = z < 1.12; t1 = math.sqrt((2.2 - 1.12) / 6.5); q = max(0, s - t1); e.location = (0, .38, z) if not hit else (0, 0, -90); wob(s)
        for i, o in enumerate(run_): k = smooth(q, 0, .12) if hit else 0; g_ = min(1, q * .8); o.scale = (max(.0001, (.19, .055, .05, .045, .05, .055)[i] * k), max(.0001, (.17, .045, .045, .035, .05, .05)[i] * k), max(.0001, (.07, .07 + .10 * g_, .06 + .13 * g_, .05 + .05 * g_, .07 + .1 * g_, .07 + .08 * g_)[i] * k))
        for o, w in zip(dr, v): o.location = (w[0] * q, .3 + w[1] * q, 1.15 + w[2] * q - 4.9 * q * q) if hit and 1.15 + w[2] * q - 4.9 * q * q > .02 else (0, 0, -90)
        pud.scale = (max(.001, smooth(q, .3, .7)), max(.001, smooth(q, .3, .7)), 1); g["head"].rotation_euler = (.12 * math.exp(-q * 4) * (q > 0) - (.35 if not hit else 0), 0, 0); g["brows"](.55 if hit else -.3, 0 if hit else 1); g["mouth"](.030, .006 if hit else .03); reach(g, .75, .75)
        return (.12, -2.45 + .35 * smooth(u), 1.05), (0, 0, .76), 41
    return look


@shot("receipt_sun", ROOM)
def _():
    room("lilac", h=4.2, window=None); w = (.82, 2.12, 1.72); box((1.3, .06, 1.5), mat("white", .5), None, w, .02); sky = box((1.14, .07, 1.34), mat((.35, .68, 1.0), .5, emit=.8), None, (w[0], w[1] - .01, w[2])); sn = empty(None, (w[0], w[1] - .06, w[2] + .12)); sunm = mat((1, .72, .08), .4, emit=2.4); ball(.24, sunm, sn, scale=(1, .1, 1), seg=36); rays = empty(sn)
    for i in range(12): a = i * math.tau / 12; r = capsule(.018, .08, sunm, rays, (.33 * math.cos(a), 0, .33 * math.sin(a)), 8); r.rotation_euler = (0, PI / 2 - a, 0)
    g = fig("grandpa", (-.22, .15, 0), .12); r, roll = receipt(g["root"], (0, -.34, .40), "THE SUN", "2.99"); gm = fig("grandma", (.72, .75, 0), -.4)
    def look(u, s):
        rays.rotation_euler = (0, s * .5, 0); reach(g, 1.25, 1.25, -.12, -.12); g["brows"](0, 1); g["mouth"](.045, .014); roll(.3 + .6 * smooth(s, .1, 1.3), s, -.385); g["head"].rotation_euler = (.10 - .1 * u, 0, .15 * math.sin(s * 2)); gm["brows"](-.6, 1.2); gm["mouth"](.03, .012 + .02 * smooth(u, .5, .8)); gm["head"].rotation_euler = (0, 0, .5); reach(gm, .3, 1.9 * smooth(u, .45, .7), .1, .1)
        return (.12, -3.1 + .3 * smooth(u), 1.10), (.14, 0, .58 - .03 * u), 38
    return look


@shot("lights_out", dict(top=(.004, .004, .010), bottom=(.004, .004, .010), amb=(.004, .004, .010), strength=.3, horizon=.5, stars=0.0, sun=0.0))
def _():
    w, k = mat("white", .5, emit=1.2), mat("black", .9, name="pupil"); ps = []
    for x, z, r in ((-.26, .82, .058), (.42, .78, .058), (.05, .28, .040)): e = empty(None, (x, 0, z)); [ball(r, w, e, (s * r * 1.15, 0, 0), scale=(1, .4, 1.15), seg=20) for s in (-1, 1)]; pu = [ball(r * .45, k, e, (s * r * 1.15, -r * .42, 0), scale=(1, .5, 1.2), seg=14) for s in (-1, 1)]; ps.append((e, pu, r))
    def look(u, s):
        for i, (e, pu, r) in enumerate(ps):
            t = s - .12 - .22 * i; b = 0 if t < 0 else smooth(t, 0, .12) * (1 - max(pulse(t, .55, .07), pulse(t, .78, .07))); e.scale = (1, 1, max(.001, b))
            for o, q in zip(pu, (-1, 1)): o.location.x = q * r * 1.15 + r * .38 * ((.0 if t < .9 else (1, -1, .2)[i]) * smooth(t, .9, 1.05))
        return (.05, -2.6, .75), (.05, 0, .66), 42
    return look


# ================================================================ story 2: the internet is a chicken
def lounge(color="mint", x=-1.35, pic=True):
    room(color, window=x, pictures=((-x, 1.8, "red"),) if pic else ())


@shot("hen_internet", ROOM)
def _():
    lounge(); t = table((.05, .05, 0), .85, .55, .42, "white"); h = hen((.05, 0, .445), .25, 1.35); a, show = signal(None, (.05, -.05, 1.06), 1.25); sofa((-1.25, 1.25, 0), "orange", 1.6); y = fig("you", (-.72, .35, 0), 1.1); l = laptop(y["root"], (0, -.30, .36), PI, size=.9); lamp = lamp_post((5, 5, -9), 1)
    def look(u, s):
        cluck(h, s); show(s + .5); reach(y, 1.1, 1.1, -.1, -.1); y["head"].rotation_euler = (0, 0, .15); y["brows"](0, .8); y["mouth"](.04, .012); h["wingL"].rotation_euler = (0, .5 * pulse(s, .5), 0); h["wingR"].rotation_euler = (0, -.5 * pulse(s, .5), 0)
        return (.35 - .3 * u, -2.75 + .35 * smooth(u), 1.12), (-.12, .1, .78), 38
    return look


@shot("leave_room", ROOM)
def _():
    room("mint", pictures=((-1.6, 1.8, "red"), (1.7, 1.8, "yellow"))); box((1.2, .12, 2.2), mat("white", .5), None, (.0, 2.1, 1.1), .02); box((1.0, .13, 2.05), mat("teal", .6), None, (0, 2.09, 1.03), .02); h = hen((0, 0, 0), -PI / 2, 1.25); a, show = signal(None, (0, 0, 0), .8); f = [fig(w, (0, 0, 0), -PI / 2 + .0) for w in ("you", "sister", "dad")]; ls = [laptop(d["root"], (0, -.30, .36), PI, size=.85) for d in f]
    def look(u, s):
        x = 1.05 - .62 * s + .35; h["root"].rotation_euler = (0, 0, -PI / 2); h["root"].location = (x, -.25, 0); trot(h, s, 3.2); a.location = (x - .15, -.25, .66); show(s)
        for i, d in enumerate(f): px = x + .62 + .52 * i; d["root"].rotation_euler = (0, 0, -PI / 2 + .25); d["root"].location = (px, -.05 + .05 * i, .025 * abs(math.sin(s * 9 + i))); run(d, s + .2 * i, 1.5, .7); reach(d, 1.1, 1.1, -.1, -.1); d["head"].rotation_euler = (.15, 0, 0)
        return (x + .70 + .1 * u, -4.6, 1.0), (x + .72, 0, .44), 36
    return look


@shot("full_signal", ROOM)
def _():
    lounge("sky", -1.3, False); d = fig("sister", (0, .25, .06), 0); t = table((0, -.25, 0), 1.2, .6, .44, "white"); laptop(t, (-.02, -.02, .47), PI, size=1.0); h = hen((0, 0, 0), 0, .95); m = mat("green", .4, emit=1.6); bars = [box((.10, .05, .10 + .09 * i), m, None, (.42 + .135 * i, -.05, 1.12 + (.10 + .09 * i) / 2), .015) for i in range(4)]
    def look(u, s):
        q = drop(s / .45, .15); h["root"].location = (0, .27, .985 + .5 * q); cluck(h, s, 1, 3); h["legL"].rotation_euler = (-.9, 0, 0); h["legR"].rotation_euler = (-.9, 0, 0); d["head"].rotation_euler = (.05, .05 * math.sin(s * 3), 0); d["mouth"](.05, .016); d["brows"](0, 1); k = .10 * math.sin(s * 22); reach(d, 1.2 + k, 1.2 - k, .0, .0)
        for i, o in enumerate(bars): x = max(.001, pop((s - .5 - .17 * i) / .2)) if s > .5 + .17 * i else .001; o.scale = (1, 1, x); o.location.z = 1.12 + (.10 + .09 * i) / 2 * x
        return (.18, -3.0 + .2 * u, 1.18), (.18, 0, .84), 38
    return look


@shot("loading", ROOM)
def _():
    box((14, 14, .2), M("floor", .6), None, (0, 0, -.1)); [box((.012, 14, .004), mat((.42, .24, .12), .7), None, (-4 + .42 * i, 0, .001)) for i in range(20)]; cyl(1.32, .03, mat("teal", .95), None, (0, 0, .015), seg=64); cyl(1.18, .034, mat("white", .95), None, (0, 0, .018), seg=64); h = hen((0, 0, 0), 0, 1.7); dots = [cyl(.095, .02, mat("navy", .6), None, seg=24) for _ in range(9)]; y = fig("you", (0, 2.0, 0), 0, 1.15); sit(y); l = laptop(None, (0, 1.45, .0), PI, size=1.2)
    def look(u, s):
        a = -s * 3.3 + 1.2; h["root"].location = (.80 * math.cos(a), .80 * math.sin(a), .03); h["root"].rotation_euler = (0, 0, a + PI); trot(h, s, 4.0); y["root"].location.z = -.13; reach(y, .8, .8); y["head"].rotation_euler = (.3, 0, .35 * math.cos(a)); y["brows"](.6)
        for i, o in enumerate(dots): b = a + .62 + .52 * i; o.location = (.80 * math.cos(b), .80 * math.sin(b), .04); o.scale = (1 - .095 * i,) * 2 + (1,)
        return (.0, -3.0, 4.6), (0, .18, .1), 35
    return look


@shot("egg_done", ROOM)
def _():
    lounge("mint", 1.5); t = table((0, .0, 0), 1.25, .7, .42, "white"); nest = mesh_ob(S.torus(.20, .06), M("corn", .95), None, (0, -.05, .47)); h = hen((0, .0, .47), .9, 1.3); eg = ball(.085, M("cream", .4), None, scale=(1, 1, 1.28), seg=26); sg = empty(None, (0, .1, 1.50)); box((.70, .04, .28), mat("green", .5), sg, bevel=.05); text("100%", .20, mat("white", .5, emit=.6), sg, (0, -.03, 0)); y = fig("you", (-.62, .55, .06), .7); reach(y, .8, .8)
    def look(u, s):
        q = max(0, s - .75); sq = pulse(s, .62, .3); h["body"].scale = (1 + .12 * sq, 1, 1 - .18 * sq); h["root"].location.z = .47 + .22 * smooth(s, .7, .85) * (1 - .3 * smooth(s, 1.0, 1.4)); cluck(h, s, .8); fl = .8 * abs(math.sin(s * 20)) * (.7 < s < 1.2); h["wingL"].rotation_euler = (0, fl, 0); h["wingR"].rotation_euler = (0, -fl, 0)
        eg.location = (lerp(.05, .34, smooth(q, 0, .35)), -.22 - .06 * smooth(q, 0, .3), .56 - .02 * smooth(q, .1, .3)) if q > 0 else (0, 0, -90); eg.rotation_euler = (0, .9 * math.exp(-q * 2.5) * math.sin(q * 9), 0); sg.scale = (max(.001, pop((s - .95) / .25)) if s > .95 else .001,) * 3
        y["brows"](0, 1); y["mouth"](.045, .010 + .02 * (q > .2)); y["armR"].rotation_euler = (-2.6 * smooth(q, .2, .45), -.2, 0)
        return (.15, -2.9 + .2 * u, 1.18), (.02, 0, .80), 39
    return look


@shot("long_film", ROOM)
def _():
    lounge("mint", 1.5); mesh_ob(S.torus(.52, .14), M("corn", .95), None, (0, 0, .10)); eg = ball(.52, M("cream", .4), None, (0, 0, .68), scale=(1, 1, 1.25), seg=44); h = hen((0, 0, 0), .5, 1.15); y = fig("you", (-.95, .75, 0), .8); d = fig("dad", (.95, .75, 0), -.8); sw = [ball(.022, mat((.4, .75, 1.0), .2), None, scale=(1, 1, 1.5), seg=8) for _ in range(4)]; lab = empty(None); scr = box((.62, .03, .40), mat("black", .4), lab, bevel=.03); tri = cyl(.095, .03, mat("white", .5, emit=.6), lab, (0, -.012, .045), seg=3); tri.rotation_euler = (PI / 2, PI / 2, 0); box((.50, .012, .022), mat((.35, .35, .38), .6), lab, (0, -.020, -.135)); bar = box((.50, .014, .022), mat("red", .6, emit=.5), lab, (0, -.022, -.135)); text("9 HOURS", .115, mat("white", .6, emit=.4), lab, (0, -.022, -.075 + .0))
    def look(u, s):
        w = .05 * math.sin(s * 5); eg.rotation_euler = (0, w, 0); lab.location = (.45 * w, -.56, .72); lab.rotation_euler = (-.05, w, 0); bar.scale = (.04 + .10 * u, 1, 1); bar.location.x = -.25 + .25 * (.04 + .10 * u); h["root"].location = (.65 * w * 1.2, 0, 1.315); h["root"].rotation_euler = (0, w * 1.4, .5); h["legL"].rotation_euler = (-.8, .5, 0); h["legR"].rotation_euler = (-.8, -.5, 0); b = .5 + .5 * math.sin(s * 7); h["body"].scale = (1 + .06 * b, 1 + .05 * b, 1 - .05 * b); h["head"].rotation_euler = (.45, .12 * math.sin(s * 3), .1); h["wingL"].rotation_euler = (0, .9, 0); h["wingR"].rotation_euler = (0, -.9, 0)
        for e in h["eyes"]: e.scale = (1, 1, .35)
        for i, o in enumerate(sw): q = (s * 1.4 + i * .25) % 1; o.location = (.05 + (-1) ** i * (.12 + .25 * q), -.30, 1.95 + .15 * q - .5 * q * q)
        for f in (y, d): f["head"].rotation_euler = (-.30, 0, 0); f["brows"](-.5, 1); f["mouth"](.03, .025)
        return (.1, -4.1 + .3 * u, 1.3), (0, 0, .92), 38
    return look


@shot("skateboard", DAY)
def _():
    street(1.8, 9, -14); box((60, 3.6, .05), M("pave", .9), None, (0, -1.6, .005), .01); [box((60, .012, .004), mat((.42, .42, .45), .9), None, (0, -3.0 + .7 * i, .031)) for i in range(4)]; [box((.012, 3.4, .004), mat((.42, .42, .45), .9), None, (-20 + .7 * i, -1.6, .031)) for i in range(58)]; b = empty(); box((.62, .22, .03), mat("purple", .5), b, (0, 0, .11), .012); [cyl(.045, .24, mat("yellow", .5), b, (x, 0, .05), seg=16).__setattr__("rotation_euler", (PI / 2, 0, 0)) for x in (-.2, .2)]; h = hen((0, 0, .125), -PI / 2, 1.25); h["root"].parent = b; hl = ball(.095, mat("red", .3), h["head"], (0, .005, .045), scale=(1, 1.05, .75), seg=18); f = [fig(w, (0, 0, 0)) for w in ("dad", "sister", "you")]; ls = [laptop(d["root"], (0, -.30, .36), PI, size=.85) for d in f]; dust = [ball(.06, mat("white", .95), None, seg=10) for _ in range(8)]
    def look(u, s):
        x = 2.6 - 2.3 * s; b.location = (x, -1.15, .03 * abs(math.sin(s * 13))); b.rotation_euler = (0, .05 * math.sin(s * 9), 0); h["body"].rotation_euler = (.12, .10 * math.sin(s * 6), 0); h["wingL"].rotation_euler = (0, 1.1 + .2 * math.sin(s * 14), 0); h["wingR"].rotation_euler = (0, -1.1 - .2 * math.sin(s * 14), 0); cluck(h, s, .5)
        for i, d in enumerate(f): px = x + .95 + .55 * i; d["root"].location = (px, -.95 + .28 * (i % 2), .07 * abs(math.sin(s * 11 + i))); d["root"].rotation_euler = (-.0, -.18, -PI / 2 + .3); run(d, s + .13 * i, 2.6, 1.1); reach(d, 1.1, 1.1, -.1, -.1); d["mouth"](.03, .03); d["brows"](-.6, 1)
        for i, o in enumerate(dust): q = (s * 2.2 + i / 8) % 1; o.location = (x + .35 + .8 * q, -1.15 + .05 * math.sin(i * 3), .07 + .2 * q); o.scale = (max(.01, 1 - q),) * 3
        return (x + .85 + .2 * u, -5.6, 1.0), (x + .85, -.9, .42), 34
    return look


@shot("dad_5g", ROOM)
def _():
    lounge("mint"); d = fig("dad", (0, .1, 0), 0); sg = empty(d["root"], (0, -.30, 1.0)); box((.74, .04, .42), mat("yellow", .6), sg, bevel=.03); text("5G", .36, mat("black"), sg, (0, -.028, 0)); f = [fig("you", (-.75, .85, 0), .4), fig("sister", (.75, .85, 0), -.4)]
    def look(u, s):
        q = pop(s / .35); sg.location.z = 1.22 * q + .3 * (1 - q); reach(d, 2.5 * q, 2.5 * q, .15, .15); d["mouth"](.055, .022); d["brows"](-.1, 1); d["head"].rotation_euler = (0, .10 * math.sin(s * 7), 0); sg.rotation_euler = (0, .05 * math.sin(s * 7), 0)
        for i, k in enumerate(f): k["armL"].rotation_euler = (-2.5, .5 + .2 * math.sin(s * 12), 0); k["armR"].rotation_euler = (-2.5, -.5 - .2 * math.sin(s * 12), 0); k["root"].location.z = .08 * abs(math.sin(s * 8 + i)); k["mouth"](.045, .02)
        return (0, -3.3 + .3 * u, 1.05), (0, 0, .78), 38
    return look


@shot("five_hens", ROOM)
def _():
    lounge("mint"); sofa((0, .55, 0), "orange", 2.0); hs = [hen((0, 0, 0), (.25, .1, 0, -.1, -.25)[i], 1.0) for i in range(5)]; sg = [signal(None, (0, 0, 0), .55) for _ in hs]; nums = [text(str(i + 1), .22, mat("white", .5, emit=.6), None, (0, 0, 0)) for i in range(5)]
    def look(u, s):
        for i, h in enumerate(hs):
            q = (s - .16 * i) / .45; x = -.72 + .36 * i; h["root"].location = (x, .22 - .08 * (i % 2), .33 + 1.8 * drop(q, .12)); cluck(h, s if q > 1 else 0, 1, 0 if s > 1.5 else i); fl = 1.0 * abs(math.sin(s * 18)) * (q < 1); h["wingL"].rotation_euler = (0, fl, 0); h["wingR"].rotation_euler = (0, -fl, 0); h["legL"].rotation_euler = h["legR"].rotation_euler = (-.9 * (q > .6), 0, 0)
            nums[i].location = (x, -.10, .26); nums[i].scale = (max(.001, pop((q - .7) / .4)) if q > .7 else .001,) * 3; sg[i][0].location = (x, .15, .93); sg[i][1](s + .2 * i, q > 1.1)
        return (0, -3.75 + .3 * smooth(u), 1.0), (0, .2, .56), 36
    return look


@shot("neighbour", DAY)
def _():
    lawn(tufts=260, spread=5, avoid=1.0); h2, _w = house((.4, 5.2, 0), "sky", "navy", 1.2); fence(-4, 4, .45, .72, "white"); k = fig("kevin", (.28, .85, .22), .15); h = hen((-.42, -.35, 0), PI * .75, 1.3); a, show = signal(None, (-.42, -.35, .72), .85); l = laptop(k["root"], (-.02, -.33, .34), PI, size=.9); tree((-2.0, 3.4, 0), 1.5)
    def look(u, s):
        z = .02 + .30 * smooth(s, .0, .6); k["root"].location.z = z; k["head"].rotation_euler = (.15, 0, .55 * math.sin(s * 3.2)); k["brows"](.6, .5); reach(k, 1.3, 1.3); cluck(h, s); show(s); k["mouth"](.05, .010)
        return (-.15, -3.4 + .3 * u, 1.05), (-.05, .2, .58), 38
    return look


@shot("corn", DAY)
def _():
    lawn(tufts=260, spread=4, avoid=.6); fence(-4, 4, .9, .72, "white"); arm = empty(None, (.95, .1, .34)); a = capsule(.10, 1.0, mat("red", .7), arm, (.55, 0, 0), 20); a.rotation_euler = (0, PI / 2, 0); ball(.14, mat("skin", .6), arm, (0, 0, 0), scale=(1.2, 1.05, .8)); 
    for y in (-.09, -.03, .03, .09): capsule(.032, .10, mat("skin", .6), arm, (-.16, y, -.04), 10).rotation_euler = (0, PI / 2 - .15, 0)
    rng = random.Random(2); co = [ball(.030, M("corn", .35), arm, (rng.uniform(-.17, .03), rng.uniform(-.09, .09), .085 + rng.uniform(0, .05)), scale=(1, .8, 1.2), seg=10) for _ in range(34)]; h = hen((0, 0, 0), PI / 2, 1.5)
    hs = [hen((0, 0, 0), PI / 2, 1.3) for _ in range(3)]
    def look(u, s):
        arm.location = (.62 - .25 * smooth(s, 0, .5), -.05, .36 + .01 * math.sin(s * 4)); x = smooth(s, .05, .7); h["root"].location = (lerp(-1.25, -.38, x), -.05, 0); trot(h, s, 4 if x < 1 else 0); pk = max(0, math.sin((s - 1.0) * 14)) if s > 1.05 else 0; h["neck"].rotation_euler = (.7 * pk, 0, 0); h["body"].rotation_euler = (.15 * pk, 0, 0)
        for i, o in enumerate(hs): y = smooth(s, .6 + .15 * i, 1.4 + .15 * i); o["root"].location = (lerp(-2.2, -.70 - .28 * i, y), .28 - .55 * (i % 2) + .12 * i, 0); trot(o, s + i * .2, 4 if y < 1 else 0); cluck(o, s, .7, i)
        for i, c in enumerate(co): c.scale = (1, 1, 1) if s < 1.1 + .045 * i else (0, 0, 0)
        return (-.05, -2.75 + .2 * u, 1.0), (-.06, 0, .30), 38
    return look


@shot("antivirus", DAY)
def _():
    lawn(tufts=260, spread=5, avoid=1.0); coop((0, 1.3, 0)); hs = [hen((x, .72, .12), x * -.5, .9) for x in (-.2, .2)]; d = quad("dog", (0, -.15, 0), .12, 1.75); h = d["head"]; box((.29, .03, .085), mat("black", .15, spec=.9), h, (0, -.148, .035), .02); cap = empty(h, (0, 0, .09)); cyl(.135, .09, mat("navy", .6), cap, (0, .01, .02), seg=26, r2=.15); ball(.12, mat("navy", .5), cap, (0, -.10, -.005), scale=(1, .9, .14), seg=16); ball(.028, mat("yellow", .3), cap, (0, -.14, .035), scale=(1, .5, 1), seg=10); sg = empty(None, (.0, -.62, 1.25)); box((.62, .04, .22), mat("white", .7), sg, bevel=.02); text("9 TO 5", .15, mat("black"), sg, (0, -.028, 0))
    def look(u, s):
        d["head"].rotation_euler = (.0, 0, .45 * math.sin(s * 1.5)); d["tail"].rotation_euler = (0, 0, .7 * math.sin(s * 12)); d["body"].scale = (1, 1, 1 + .02 * math.sin(s * 5)); sg.scale = (pop((s - 1.05) / .25) if s > 1.05 else .001,) * 3
        for i, o in enumerate(hs): cluck(o, s, 1, i)
        return (.25 - .2 * u, -3.4 + .35 * smooth(u), .85), (0, 0, .58), 38
    return look


@shot("fox_hack", NIGHT)
def _():
    lawn(tufts=220, spread=5, avoid=1.0, hills=True); coop((.45, 1.5, 0)); f = quad("fox", (-.12, -.15, 0), .1, 1.8); t = box((.66, .34, .30), mat("wood", .8), None, (-.12, -.72, .10), .02); l = laptop(None, (-.12, -.66, .25), PI, (.2, 1.0, .35), 1.25); scr = [box((.10 + .06 * (i * 7 % 3), .004, .012), mat((.2, 1, .35), .5, emit=3), None, seg=1) for i in range(0)]; dg = quad("dog", (.95, .35, 0), .9, 1.5); ball(1.1, mat((1, .97, .85), .8, emit=1.0), None, (-3.6, 20, 9.2), seg=32); z = [text("Z", .16 + .05 * i, mat("white", .6, emit=1.0), None) for i in range(3)]; gl = bpy.data.lights.new("g", "POINT"); gl.color = (.3, 1, .45); gl.energy = 14; go = link(bpy.data.objects.new("g", gl)); go.location = (-.12, -.68, .62)
    def look(u, s):
        w = .16 * math.sin(s * 26); f["legs"][0].rotation_euler = (-.95 + w, 0, 0); f["legs"][1].rotation_euler = (-.95 - w, 0, 0); f["head"].rotation_euler = (.22 - .25 * smooth(u, .55, .75), 0, .5 * smooth(u, .55, .75)); f["tail"].rotation_euler = (0, 0, .5 * math.sin(s * 4)); dg["body"].location.z = .12; dg["head"].rotation_euler = (.5, .4, 0); gl.energy = 14 + 5 * math.sin(s * 23)
        for g in dg["legs"]: g.rotation_euler = (-1.4, 0, 0)
        for i, o in enumerate(z): q = (s * .6 + i / 3) % 1; o.location = (.95 + .15 * math.sin(q * 5), .2, .75 + .75 * q); o.scale = (max(.01, math.sin(q * PI)),) * 3
        return (-.0, -3.7 + .3 * smooth(u), 1.0), (.22, 0, .50), 36
    return look


@shot("one_g", ROOM)
def _():
    lounge("mint"); sofa((0, .55, 0), "orange", 2.0); h = hen((.72, .18, .33), -.25, 1.0); a, show = signal(None, (.72, .12, .93), .55); fe = [box((.02, .07, .006), mat("white", .9), None, bevel=.002) for _ in range(9)]; sg = empty(None, (-.28, .02, .62)); box((.52, .03, .36), mat("yellow", .6), sg, (0, 0, 0), .02); text("1G", .30, mat("black"), sg, (0, -.025, 0)); marks = [ball(.15, mat((.72, .18, .03), .95), None, (-.72 + .36 * i, .20, .325), scale=(1, 1, .07), seg=18) for i in range(4)]
    def look(u, s):
        cluck(h, s * 1.4, 1.6); show(s * .5); 
        for e in h["eyes"]: e.scale = (1.5, 1.5, 1.5)
        for i, o in enumerate(fe): q = s + i * .3; o.location = (-.8 + .2 * i + .08 * math.sin(q * 3), -.05, 1.5 - .33 * q); o.rotation_euler = (1.2 + .5 * math.sin(q * 3), .6 * math.sin(q * 2.4), i)
        sg.scale = (pop((s - .6) / .3) if s > .6 else .001,) * 3
        return (.1 + .15 * u, -3.4 + .3 * u, 1.0), (.10, .2, .56), 37
    return look


@shot("technician", ROOM)
def _():
    lounge("sky"); t = fig("tech", (-.28, .1, 0), .25); h = hen((.42, -.05, 0), -.5, 1.35); tb = empty(None, (-.85, -.1, 0)); box((.40, .22, .22), mat("red", .5), tb, (0, 0, .11), .03); arc(.10, .015, 0, PI, M("steel"), tb, (0, 0, .22)); stool = cyl(.20, .30, mat("yellow", .6), None, (.42, -.05, .15), seg=30, bevel=.02); h["root"].location.z = .30; cb = empty(t["body"], (.0, -.19, .10)); box((.20, .015, .26), mat("wood", .7), cb, bevel=.01); box((.16, .02, .21), mat("white", .8), cb, (0, .002, -.01)); y = fig("you", (.95, .75, 0), -.6)
    def look(u, s):
        reach(t, 1.0, 1.7 + .15 * math.sin(s * 5), -.3, .25); t["head"].rotation_euler = (.12, 0, .35); t["brows"](.2, .6); t["mouth"](.026, .006 + .02 * abs(math.sin(s * 10))); cluck(h, s); h["head"].rotation_euler.z += -.5; y["brows"](-.3, .6)
        return (.1, -3.1 + .3 * u, .98), (.08, 0, .62), 39
    return look


@shot("off_on", ROOM)
def _():
    lounge("sky"); cyl(.30, .30, mat("yellow", .6), None, (0, -.05, .15), seg=36, bevel=.02); h = hen((0, -.05, .30), .35, 1.5); t = fig("tech", (-.62, .35, 0), .7); import bmesh; bm = bmesh.new(); N = 40; R_ = [(.02, .98), (.22, .97), (.34, .86), (.38, .60), (.42, .25), (.47, .01)]; rows = [[bm.verts.new((r * (1 + .06 * (k > 3) * math.sin(6 * a)) * math.cos(a), r * (1 + .06 * (k > 3) * math.sin(6 * a)) * math.sin(a), z)) for a in (j * math.tau / N for j in range(N))] for k, (r, z) in enumerate(R_)]
    for p, q in zip(rows, rows[1:]):
        for j in range(N): bm.faces.new((p[j], p[(j + 1) % N], q[(j + 1) % N], q[j]))
    bm.faces.new(rows[0][::-1]); cl = mesh_ob(bm, mat("purple", .9), None); a, show = signal(None, (0, -.05, 1.22), 1.5); off = [text(w, .26, mat(c, .5, emit=.8), None, (.0, -.55, 1.86)) for w, c in (("OFF", "red"), ("ON", "green"))]
    def look(u, s):
        n = u; dn = smooth(n, .10, .26); up = smooth(n, .60, .70); z = lerp(1.7, .28, dn) + 2.8 * up; h["root"].scale = (1.5 if n > .64 or n < .2 else 1.18,) * 3; cl.location = (0, -.05, z); q = max(0, n - .66); on = n > .66; cluck(h, s if not .2 < n < .6 else 0, 1.2); fl = 1.2 * abs(math.sin(s * 18)) * on; h["wingL"].rotation_euler = (0, fl, 0); h["wingR"].rotation_euler = (0, -fl, 0); h["root"].location.z = .30 + .22 * math.sin(min(1, q / .16) * PI) * on; show(s * 1.6, on)
        off[0].scale = (pop((n - .26) / .08) if .26 < n < .62 else .001,) * 3; off[1].scale = (pop((n - .68) / .08) if n > .68 else .001,) * 3; ENV["strength"] = .66 - .26 * smooth(n, .22, .3) * (1 - smooth(n, .62, .68)); ENV["sun"] = 2.5 - 1.4 * smooth(n, .22, .3) * (1 - smooth(n, .62, .68))
        reach(t, 1.4, 1.9 + .5 * (1 - dn) + .5 * up, -.3, .1); t["brows"](.1, .5); t["head"].rotation_euler = (0, 0, .15)
        return (.05, -3.5 + .15 * u, 1.15), (-.04, 0, .90), 38
    return look


@shot("best_ever", ROOM)
def _():
    lounge("sky"); cyl(.26, .62, mat("white", .5), None, (0, .25, .31), seg=36, bevel=.02); cyl(.30, .06, mat("yellow", .3), None, (0, .25, .64), seg=36, bevel=.02); h = hen((0, .25, .67), .2, 1.2); cr = empty(h["head"], (0, .005, .085)); cyl(.050, .035, mat("yellow", .2, spec=.9), cr, seg=20); [cyl(.014, .05, mat("yellow", .2, spec=.9), cr, (.042 * math.cos(a), .042 * math.sin(a), .035), seg=8, r2=.002) for a in (k * math.tau / 6 for k in range(6))]; a, show = signal(None, (0, .2, 1.32), 1.5); f = [fig("you", (-.62, -.05, 0), PI * .62), fig("sister", (.62, -.05, 0), -PI * .62), fig("dad", (-.95, .75, 0), .8)]; ls = [laptop(d["root"], (0, -.30, .36), PI, size=.85) for d in f[:2]]; co = [box((.045, .008, .03), mat(c, .6), None) for c in ["red", "yellow", "teal", "orange", "pink", "blue"] * 6]
    def look(u, s):
        cluck(h, s, .7); show(s * 1.5)
        for i, d in enumerate(f): d["root"].location.z = .09 * abs(math.sin(s * 7 + i)); d["mouth"](.05, .022); d["brows"](-.1, 1); d["armR"].rotation_euler = (-2.6, -.3 - .2 * math.sin(s * 10), 0); reach(d, 1.1)
        for i, o in enumerate(co): q = (s * .55 + (i * .37) % 1) % 1; o.location = (-1.2 + 2.4 * ((i * .618) % 1) + .08 * math.sin(s * 3 + i), .1 - .5 * ((i * .31) % 1), 2.3 - 2.3 * q); o.rotation_euler = (s * 4 + i, s * 3 + i, i)
        return (.0, -3.7 + .3 * u, 1.15), (0, 0, .82), 37
    return look


@shot("grandma_visits", ROOM)
def _():
    room("mint", d=1.7, pictures=((-1.5, 1.8, "red"),)); fr = empty(None, (0, 1.66, 0)); box((1.36, .12, 2.1), mat("white", .5), fr, (0, 0, 1.05), .02); box((1.12, .13, 1.98), mat((.45, .75, 1.0), .6, emit=.7), fr, (0, 0, .99)); door = empty(None, (-.56, 1.56, 0)); box((1.12, .06, 1.96), mat("teal", .6), door, (.56, 0, .98), .02); ball(.04, mat("yellow", .3), door, (1.0, -.06, .95), seg=12); g = fig("grandma", (0, 1.15, 0), 0); pot = empty(g["root"], (0, -.37, .30)); cyl(.21, .26, M("steel", .25), pot, (0, 0, .13), seg=36, bevel=.015); cyl(.215, .03, M("steel", .3), pot, (0, 0, .275), seg=36); ball(.035, mat("red", .4), pot, (0, 0, .31), seg=12); [ball(.045, mat("red", .4), pot, (s * .235, 0, .19), scale=(1.2, .7, .5), seg=12) for s in (-1, 1)]; h = hen((.55, .05, 0), -.2, 1.25)
    def look(u, s):
        door.rotation_euler = (0, 0, 1.9 * smooth(s, 0, .4) * -1); y = lerp(1.5, .28, smooth(s, .25, 1.6)); g["root"].location = (-.08, y, .03 * abs(math.sin(s * 8))); run(g, s, 1.4 if s < 1.6 else 0, .5); reach(g, 1.25, 1.25, -.05, -.05); g["mouth"](.055, .018); g["brows"](-.1, .8); g["head"].rotation_euler = (.0, 0, .55 * smooth(s, 1.3, 1.7)); cluck(h, s); h["root"].rotation_euler = (0, 0, lerp(-.2, 2.6, smooth(s, .5, .9)))
        h["root"].location.x = .55 + .25 * smooth(s, 1.7, 2.2)
        return (.1, -3.4 + .2 * u, 1.0), (.14, 0, .62), 38
    return look


def dinner(kids=("you", "sister", "dad")):
    room("mint", window=1.45, pictures=((-1.35, 1.75, "red"),)); t = table((0, -.1, 0), 1.7, .85, .44, "white"); cyl(.28, .02, mat("white", .3), t, (0, 0, .475), seg=40, bevel=.006); f = [fig(kids[0], (-.55, .55, .06), .25), fig(kids[1], (.0, .68, .06), 0), fig(kids[2], (.55, .55, .06), -.25)]; b = M("cream", .8); r = empty(None, (0, -.1, .485)); sk = mat((.72, .33, .08), .25, spec=.8); ball(.165, sk, r, (0, 0, .125), scale=(1, 1.2, .78)); ball(.10, sk, r, (0, .10, .16), scale=(1.1, 1, .8))
    for s in (-1, 1): l = capsule(.055, .10, sk, r, (s * .125, -.13, .12), 16, taper=.7); l.rotation_euler = (1.0, s * .3, 0); ball(.035, b, r, (s * .145, -.235, .17), seg=12); w = ball(.075, sk, r, (s * .165, .04, .13), scale=(.45, 1.2, .8), seg=14)
    for i in range(10): a = i * math.tau / 10; ball(.045, mat((.12, .42, .08), .9), r, (.235 * math.cos(a), .235 * math.sin(a), .02), scale=(1, 1, .5), seg=10)
    clo = empty(None, (0, -.1, .485)); bm = S.bmesh.new(); S.bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=.29); S.bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.01], context="VERTS"); mesh_ob(bm, M("steel", .15, spec=1.0), clo); ball(.035, mat("yellow", .3), clo, (0, 0, .31), seg=14); return t, f, r, clo


@shot("lovely_dinner", ROOM)
def _():
    t, f, r, clo = dinner(); g = fig("grandma", (.66, 1.25, .36), -.2)
    def look(u, s):
        for i, d in enumerate(f):
            k = .12 * abs(math.sin(s * 9)); reach(d, 1.0 + k, 1.0 + k, .05, .05); d["mouth"](.05, .016); d["brows"](-.1, .8); d["head"].rotation_euler = (.12, .05 * math.sin(s * 5 + i), 0)
            for sgn, a in ((-1, "armL"), (1, "armR")):
                if not d.get("cut" + a): h = empty(d[a], (0, -.02, -.22)); capsule(.009, .13, M("steel", .25), h, (0, 0, -.07), 8); d["cut" + a] = h
        reach(g, .5, 1.6, .1, .1); g["mouth"](.055, .018); g["brows"](-.1, 1); clo.location.z = .485 + .01 * abs(math.sin(s * 5)); clo.rotation_euler = (0, .03 * math.sin(s * 13), 0)
        return (.0, -3.3 + .5 * smooth(u), 1.18), (0, .1, .60), 38
    return look


@shot("offline", ROOM)
def _():
    t, f, r, clo = dinner(); g = fig("grandma", (.66, 1.25, .36), -.2); a, show = signal(None, (0, -.1, 1.02), .95, "grey"); arcs = [o for o in bpy.data.objects if o.parent == a]; x1 = [capsule(.028, .60, mat("red", .5, emit=.6), None, (0, -.16, 1.27), 12) for _ in range(2)]
    def look(u, s):
        q = smooth(s, .10, .45); clo.location = (-.55 * q, -.1 - .1 * q, .485 + .62 * q); clo.rotation_euler = (0, -.5 * q, 0); g["armL"].rotation_euler = (-1.7, .1, 0); g["armR"].rotation_euler = (-1.7, -.1, 0); g["mouth"](.055, .018); g["brows"](-.1, 1); a.scale = (.95 * (pop((s - .55) / .25) if s > .55 else .001),) * 3; [setattr(o, "scale", (1, 1, 1)) for o in arcs]
        for i, o in enumerate(x1): o.rotation_euler = (0, (-1) ** i * PI / 4, 0); o.scale = (pop((s - .95 - .12 * i) / .15) if s > .95 + .12 * i else .001,) * 3
        for i, d in enumerate(f): reach(d, .6, .6); d["mouth"](.032, .012 + .032 * smooth(s, .5, .8)); d["brows"](-.9, 1.4); d["head"].rotation_euler = (.18, 0, 0); [setattr(e, "scale", (1.3, 1, 1.3)) for e in d["eyes"]]
        return (.0, -2.95 + .4 * smooth(u), 1.22 - .05 * u), (0, .1, .74), 38
    return look


# ================================================================ story 4: my shadow got a better job
EVE = dict(top=(.22, .22, .58), bottom=(1.0, .62, .36), amb=(.95, .72, .62), strength=.66, horizon=.42, stars=0.0, sun=3.0)


def park(x=0.0, wide=2.9):
    """A light path along x through grass, so that shadows show."""
    lawn(tufts=260, spread=6 if wide < 3 else 9, avoid=1.6 if wide < 3 else 5.2); box((60, wide, .03), mat((.62, .40, .20), .95), None, (0, 1.1 - wide / 2, .0)); [tree((x + a, 4.5 + b, 0), k) for a, b, k in ((-3.4, 0, 1.3), (-.9, 2.2, 1.5), (1.9, .4, 1.2), (4.4, 1.5, 1.5), (7.0, .5, 1.3))]


def bossy(at=(0, 0, 0), turn=0.0, size=1.0, hat=False):
    """The old shadow: black from head to toe, white eyes, a red tie."""
    d = shade_fig("you", at, turn, size); tie = box((.045, .02, .17), mat("red", .5), d["body"], (0, -.128, .13), .008); box((.05, .022, .04), mat("red", .5), d["body"], (0, -.124, .235), .008); d["tie"] = tie
    if hat: h = empty(d["head"], (0, .01, .15)); cyl(.25, .03, mat("red", .5), h, seg=30, bevel=.01); cyl(.155, .22, mat("red", .5), h, (0, 0, .12), seg=30, bevel=.02); cyl(.160, .05, mat("yellow", .4), h, (0, 0, .045), seg=30); d["hat"] = h
    return d


@shot("shadow_leaves", DAY)
def _():
    park(); y = nude_of_shadow(fig("you", (-.42, .05, .02), 0)); e = empty(None, (-.42, .0, .025)); d = bossy(); d["root"].parent = e; bag = empty(d["armR"], (.012, -.02, -.27)); box((.24, .07, .16), mat("wood", .5), bag, bevel=.02); arc(.04, .010, 0, PI, mat("wood", .5), bag, (0, 0, .08))
    def look(u, s):
        up = smooth(s, .28, .85); w = max(0, s - .85); e.rotation_euler = (lerp(PI / 2, 0, up), 0, lerp(.75, 0, up)); e.scale = (1, lerp(.012, 1, smooth(up, .3, 1)), 1); bag.scale = (max(.001, pop((s - .75) / .2)),) * 3
        e.location = (-.42 + .30 * up + .78 * w, -.35 * up - .10 * w, .025); d["root"].rotation_euler = (0, 0, 1.15 * smooth(s, .8, 1.0)); run(d, w, 1.5, .75 * min(1, w * 6)); d["root"].location.z = .02 * abs(math.sin(w * 9)); d["armL"].rotation_euler = (.6 * math.sin(w * 9.4), .1, 0)
        y["head"].rotation_euler = (.42 - .42 * up, 0, .75 * smooth(s, .6, 1.1)); y["brows"](-.6, 1.3 * smooth(s, .3, .5)); y["mouth"](.03, .008 + .026 * smooth(s, .3, .5)); reach(y, .2 + 1.0 * smooth(s, .9, 1.2), None)
        return (.0, -3.8, 1.55 - .25 * up), (.0, -.15, .52), 38
    return look


@shot("taller_man", DAY)
def _():
    park(0, 5.5); y = nude_of_shadow(fig("you", (-.95, .75, .02), .7)); m = nude_of_shadow(fig("clerk", (0, 0, .09), 0)); e = empty(None, (0, 0, .03)); d = bossy(); d["root"].parent = e; k = 4.2
    for f in (m, d):
        for q in ("legL", "legR"): f[q].scale = (1, 1, k); f[q].location.z = .28 * k
        f["body"].location.z = .28 * k + .02
    cyl(.13, .22, mat("navy", .5), m["head"], (0, .01, .24), seg=26, bevel=.02); cyl(.22, .03, mat("navy", .5), m["head"], (0, .01, .14), seg=26, bevel=.01)
    def look(u, s):
        x = .95 - .55 * s; m["root"].location = (x, .55, .02); m["root"].rotation_euler = (0, 0, -.7); run(m, s, .9, .33); m["armL"].rotation_euler = (.4 * math.sin(s * 5.6), .1, 0); m["armR"].rotation_euler = (-.4 * math.sin(s * 5.6), -.1, 0)
        e.location = (x, .42, .035); e.rotation_euler = (PI / 2, 0, .12); e.scale = (1.25, .012, 1.25); run(d, s, .9, .0); d["legL"].rotation_euler = (0, .10 * math.sin(s * 5.6), 0); d["legR"].rotation_euler = (0, -.10 * math.sin(s * 5.6), 0); d["armR"].rotation_euler = (0, -2.5 - .45 * math.sin(s * 11), 0)
        y["head"].rotation_euler = (-.25, 0, .3); y["brows"](-.7, 1); y["mouth"](.024, .012)
        return (-.05, -5.6, 3.3), (-.02, -.15, .55), 36
    return look


@shot("shadow_wanted", DAY)
def _():
    park(1); y = nude_of_shadow(fig("you", (-.42, -.05, .02), .95)); pole = cyl(.035, 1.3, mat("wood", .8), None, (.24, .25, .65)); sg = empty(None, (.22, .18, 1.22)); box((1.12, .05, .66), mat("white", .7), sg, bevel=.03); text("SHADOW", .205, mat("black"), sg, (0, -.03, .16)); text("WANTED", .205, mat("red", .6), sg, (0, -.03, -.05)); text("no experience needed", .078, mat("black"), sg, (0, -.03, -.225)); h = empty(y["armR"], (.012, -.02, -.24)); cyl(.013, .24, mat("wood", .7), h, (0, -.09, 0)).rotation_euler = (PI / 2, 0, 0); box((.05, .06, .13), M("steel", .4), h, (0, -.20, 0), .01)
    def look(u, s):
        q = (s * 1.9) % 1; hit = q < .16; a = 2.5 - 1.1 * smooth(q, .7, 1.0) if not hit else 1.4 + 1.1 * q / .16; reach(y, 1.15, a - .25, -.1, .05); sg.location.z = 1.22 - .02 * hit; sg.rotation_euler = (0, .10 * math.exp(-q * 5) * math.sin(q * 30), 0); y["head"].rotation_euler = (-.25, 0, -.35); y["brows"](.2, 0)
        return (.15 - .15 * u, -3.5 + .3 * smooth(u), 1.0), (-.08, 0, .82), 38
    return look


def big_wall(c=(.86, .52, .12)):
    room(c, "pave", w=16, d=1.5, h=7)


@shot("duck_shadow", DAY)
def _():
    big_wall(); y = nude_of_shadow(fig("you", (0, .5, 0), PI / 2)); d = duck(); e = on_wall(d["root"], 1.485, -PI / 2, 2.3); d["root"].rotation_euler.z = PI / 2
    def look(u, s):
        x = -.62 + .48 * s; y["root"].location = (x + .30, .35, .02 * abs(math.sin(s * 9))); run(y, s, 1.45, .7); y["armL"].rotation_euler = (-.5 * math.sin(s * 9), .1, 0); y["armR"].rotation_euler = (.5 * math.sin(s * 9), -.1, 0); y["head"].rotation_euler = (0, 0, -1.0 * smooth(s, .5, .9)); y["brows"](-.3, 1.0 * smooth(s, .5, .8))
        e.location.x = x - .42; e.rotation_euler = (0, .13 * math.sin(s * 9), 0); e.location.z = .03 + .05 * abs(math.sin(s * 9)); trot(d, s, 1.45); d["head"].rotation_euler = (.12 * math.sin(s * 9), 0, 0); d["bill"].rotation_euler.x = .45 * (math.sin(s * 16) > .3) * (s > .7)
        return (x * .75, -3.6, .95), (x * .75, .8, .66), 37
    return look


@shot("duck_noon", DAY, rot=(.12, .05, 0))
def _():
    park(-1); y = nude_of_shadow(fig("you", (-.72, .0, .02), .2)); b = empty(None, (.42, .35, 0)); [box((1.0, .10, .04), mat("wood", .7), b, (0, -.14 + .13 * k, .34), .01) for k in range(3)]; [box((1.0, .03, .10), mat("wood", .7), b, (0, .20, .50 + .14 * k), .01) for k in range(2)]; [box((.05, .4, .34), M("steel", .5), b, (x, 0, .17), .01) for x in (-.42, .42)]
    d = duck((.42, .30, .36), .0, 1.45); br = empty(None); box((.20, .15, .035), mat((.95, .72, .38), .8), br, (0, 0, .03), .012); box((.21, .16, .02), mat("green", .8), br, (0, 0, .005), .006); box((.20, .15, .035), mat((.95, .72, .38), .8), br, (0, 0, -.02), .012)
    cyl(.035, 1.75, M("steel", .5), None, (-.12, .75, .87)); c = empty(None, (-.12, .68, 1.82)); cyl(.30, .06, mat("red", .5), c, seg=40).rotation_euler = (PI / 2, 0, 0); cyl(.26, .07, mat("white", .6), c, (0, -.005, 0), seg=40).rotation_euler = (PI / 2, 0, 0); hand = [box((.022, .02, .20), mat("black"), c, (0, -.045, .09)), box((.034, .02, .14), mat("black"), c, (0, -.05, .06))]
    for i in range(12): a = i * math.tau / 12; box((.018, .02, .035), mat("black"), c, (.22 * math.sin(a), -.045, .22 * math.cos(a)))
    ball(1, mat((1, .85, .2), .4, emit=2.0), None, (.9, 12, 7.3), seg=30)
    def look(u, s):
        q = (s * 1.5) % 1; bite = smooth(q, .0, .25) * (1 - smooth(q, .4, .7)); br.location = (.42, .02, .80 + .02 * bite); br.scale = (1 - .16 * min(4, int(s * 1.5)),) * 3; d["neck"].rotation_euler = (.35 * bite, 0, 0); d["bill"].rotation_euler.x = .5 * (1 - bite) * (q < .5); d["head"].rotation_euler = (0, 0, .0 if u < .7 else -.7)
        y["head"].rotation_euler = (.55 * (1 - smooth(u, .45, .6)), 0, .5 * math.sin(s * 3) * (u < .45) + .75 * smooth(u, .45, .6)); y["brows"](-.4, .9); y["mouth"](.024, .010); reach(y, .3 + .5 * math.sin(min(PI, s * 2)), .3 + .5 * math.sin(min(PI, s * 2)), .5, .5)
        return (.1 - .1 * u, -3.9 + .3 * u, 1.2), (-.05, .1, .88), 38
    return look


@shot("giraffe_wall", DAY)
def _():
    big_wall((.80, .34, .32)); y = nude_of_shadow(fig("you", (-.45, .3, 0), .1)); g = giraffe(); e = on_wall(g["root"], 1.485, .22, 1.0); [box((.75, .06, .85), mat("white", .6), None, (x, 1.48, 4.0), .02) and box((.60, .08, .70), mat((.25, .48, .70), .2), None, (x, 1.48, 4.0)) for x in (-1.5, 1.6)]
    def look(u, s):
        q = smooth(u, .18, .72); y["head"].rotation_euler = (-.55 * smooth(u, .15, .5), 0, -.55 * smooth(u, .05, .3)); y["brows"](-.5, 1.2); y["mouth"](.026, .008 + .02 * smooth(u, .3, .5)); g["neck"].rotation_euler = (.10 * math.sin(s * 2), 0, 0); g["head"].rotation_euler = (.45 * smooth(u, .70, .85) + .08 * math.sin(s * 5), 0, 0); g["tail"].rotation_euler = (0, 0, .4 * math.sin(s * 6))
        return (.05, -4.0 - 1.3 * q, .85 + .75 * q), (.02, .8, .62 + .92 * q), 37
    return look


@shot("giraffe_lift", ROOM)
def _():
    room("sky", "pave", d=1.0, h=5); ink = K.INK(); box((1.9, .10, 2.55), M("steel", .4), None, (0, .96, 1.27), .02); box((1.52, .06, 2.12), mat((.98, .86, .60), .7, emit=.35), None, (0, .93, 1.06)); y = nude_of_shadow(fig("you", (-.36, .52, 0), 0, 1.0)); g = empty(None, (.18, .62, 0))
    for x, yy in ((-.10, 0), (.10, .05), (.32, 0), (.46, .05)): capsule(.040, .56, ink, g, (x, yy, .30), 12)
    ball(.25, ink, g, (.18, 0, .72), scale=(1.45, .55, .85)); nk = [tube((0, 0, 0), (0, 0, 1), .07, ink) for _ in range(4)]; [setattr(o, "parent", g) for o in nk]; j = [ball(.075, ink, g) for _ in range(4)]; h = empty(g); ball(.115, ink, h, scale=(1, .8, .85)); ball(.075, ink, h, (0, -.06, -.10), scale=(1, 1, 1.4)); [ball(.026, mat("white", .3, emit=1.0), h, (s * .06, -.09, .02), seg=12) for s in (-1, 1)]; [ball(.012, mat("black"), h, (s * .06, -.114, .02), seg=8) for s in (-1, 1)]; [capsule(.014, .08, ink, h, (s * .045, 0, .12), 8) for s in (-1, 1)]
    door = [box((.78, .05, 2.12), M("steel", .3, spec=.8), None, (0, .10, 1.06), .01) for _ in range(2)]; [box((1.0, .5, 2.6), M("sky", .9), None, (s * 1.27, .55, 1.3), .01) for s in (-1, 1)]; box((3.6, .5, 2.4), M("sky", .9), None, (0, .55, 3.33), .01); pl = box((.50, .05, .30), mat("black", .5), None, (0, .28, 2.38), .02); text("4", .20, mat((1, .3, .1), .5, emit=2), None, (0, .245, 2.38))
    def look(u, s):
        o = smooth(s, .15, .60); door[0].location.x = -.39 - .80 * o; door[1].location.x = .39 + .80 * o; w = .02 * math.sin(s * 2.4); P_ = [(-.02, -.05, .85), (.40, -.08, 1.50 + w), (.30, -.12, 1.94), (-.36, -.20, 1.92 + w), (-.42, -.22, 1.52 + w)]
        for t, a, b in zip(nk, P_, P_[1:]): S.set_tube(t, a, b, .07)
        for b, p in zip(j, P_[1:]): b.location = p
        h.location = (-.43, -.26, 1.42 + w); h.rotation_euler = (.25, -.10, .15 * math.sin(s * 2)); y["head"].rotation_euler = (-.25 * smooth(s, .8, 1.1), 0, -.25 * smooth(s, .8, 1.1)); y["brows"](-.2, .3); y["mouth"](.028, .005)
        return (0, -3.6 + .35 * smooth(u), 1.15), (0, .4, 1.10), 36
    return look


def flat_cow():
    c = S.cow(); [eye(c["head"], (-.17, s * .2, .09), .055).__setitem__("eye", 2) for s in (-1, 1)]; return c


@shot("cow_shadow", DAY)
def _():
    big_wall((.20, .50, .78)); y = nude_of_shadow(fig("you", (-.72, .35, 0), .1)); c = flat_cow(); e = on_wall(c["root"], 1.485, .35, 1.12, turn=0); f = empty(c["body"], (0, 0, 0))
    def look(u, s):
        c["tail"].rotation_euler = (0, .6 * math.sin(s * 5), 0); c["head"].rotation_euler = (0, .22 * math.sin(s * 2.4), 0); c["neck"].rotation_euler = (0, -.25 * smooth(s, .5, 1.1), 0); y["head"].rotation_euler = (-.10, 0, -.9 * smooth(s, .35, .7) + .9 * smooth(s, 1.15, 1.4)); y["brows"](.1, .2); y["mouth"](.028, .005); reach(y, .1, .1)
        return (.05, -4.3 + .3 * u, 1.05), (.05, .8, .80), 34
    return look


@shot("race_sit", DAY)
def _():
    box((30, 40, .1), mat((.72, .22, .12), .95), None, (0, -10, -.05)); [box((.05, 40, .004), mat("white", .9), None, (-2.7 + .9 * i, -10, .002)) for i in range(7)]; box((30, .09, .004), mat("white", .9), None, (0, -.38, .003)); box((30, .2, 2.9), mat((.20, .50, .78), .9), None, (0, 2.1, 1.45)); box((30, .25, .14), mat("red", .7), None, (0, 2.1, 2.95)); [cloud((x, 14, z), 1.1, k) for x, z, k in ((-3, 6.2, 1), (3, 7, 2))]
    y = nude_of_shadow(fig("you", (0, .0, 0), 0)); rs = [fig("a", (-.9, .0, 0), 0), fig("b", (.9, .0, 0), 0)]; c = flat_cow(); e = on_wall(c["root"], 1.98, .25, 1.05, turn=0); no = [box((.17, .012, .15), mat("white", .7), d["body"], (0, -.128, .13), .005) for d in [y] + rs]; [text(str(i + 1), .12, mat("black"), b, (0, -.012, 0)) for i, b in enumerate(no)]
    def look(u, s):
        q = smooth(s, .30, .75); e.location.z = -.62 * q * 1.05; [setattr(g, "scale", (1, 1, max(.2, 1 - .72 * q))) for g in c["legs"]]; [setattr(g.location, "z", .86) for g in c["legs"]]; c["tail"].rotation_euler = (0, .4 * math.sin(s * 4), 0); go = max(0, s - 1.15)
        q2 = smooth(s, 1.25, 1.55); y["root"].location.z = -.20 * q2; a = 1.45 * q2; y["legL"].rotation_euler = (-a, .15 * q2, 0); y["legR"].rotation_euler = (-a, -.15 * q2, 0); reach(y, .5 * (1 - q2), .5 * (1 - q2)); y["head"].rotation_euler = (0, 0, .5 * math.sin(max(0, s - 1.6) * 3) * (s > 1.6)); y["brows"](-.2, .3)
        for i, d in enumerate(rs): d["root"].location = ((-.9, .9)[i], -2.6 * go * go - .8 * go, .03 * abs(math.sin(s * 14 + i)) * (go > 0)); run(d, go + .1 * i, 2.6, 1.0 if go > 0 else 0); reach(d, .5 + (1.0 * math.sin(go * 16) if go else 0), .5 - (1.0 * math.sin(go * 16) if go else 0)); d["brows"](.6); d["mouth"](.03, .016 if go else .005); d["root"].rotation_euler.x = .18 if go or s > .9 else 0
        return (.15 - .15 * u, -4.3 + .5 * smooth(u), 1.05), (0, .4, .72), 34
    return look


@shot("night_bus", NIGHT)
def _():
    street(2.4, 5, -7.0); y = nude_of_shadow(fig("you", (-.60, -1.95, .06), PI)); box((60, 1.7, .08), M("pave", .9), None, (0, -2.45, .02), .02); lamp_post((-1.05, .45, .09), 2.3); b = empty(); box((4.6, 1.2, 1.55), mat("red", .4), b, (0, 0, 1.05), .12, 4); box((4.62, 1.0, .12), mat("white", .5), b, (0, 0, .62), .02); gl = mat((1.0, .80, .36), .5, emit=1.5)
    for k in range(5): box((.74, .05, .66), gl, b, (-1.72 + .86 * k, -.60, 1.30), .05)
    for x in (-1.45, 1.45): cyl(.30, .2, mat("black", .8), b, (x, -.52, .30), seg=26).rotation_euler = (PI / 2, 0, 0); cyl(.14, .22, M("steel", .4), b, (x, -.52, .30), seg=20).rotation_euler = (PI / 2, 0, 0)
    ps = []
    for k, (f, z, sc) in enumerate(((lambda: bossy()["root"], .72, .82), (lambda: duck()["root"], .98, 1.0), (lambda: flat_cow()["root"], .74, .82), (lambda: bossy()["root"], .72, .82))): r = f(); e = empty(b, (-1.72 + .86 * (k + (k > 2)), -.632, z)); e.scale = (sc, .012, sc); r.parent = e; ps.append((e, z)); r.rotation_euler = (0, 0, 0 if k == 2 else -PI / 2 if k == 1 else 0); r.location = (0, 0, 0); ink_of(r) if k == 2 else None; eyes_out(r) if k in (1, 2) else None; [o.__setitem__("leg", 1) for o in (r.children if k != 1 else ()) if abs(o.location.z - (.86 if k == 2 else .28)) < .01]
    ps[2][0].scale = (.42, .012, .56); ps[2][0].location.x = 0; [setattr(o, 'scale', (0, 0, 0)) for e, _z in ps for o in e.children_recursive if o.get('leg')]; ink = K.INK(); nk = [capsule(.085, 1.15, ink, b, (.95, 0, 2.35), 16), ]; hd = empty(b, (.95, -.03, 3.02)); ball(.15, ink, hd, scale=(1.0, .8, .8)); ball(.09, ink, hd, (-.15, 0, -.05), scale=(1.4, 1, .9)); [capsule(.018, .1, ink, hd, (.05, s * .05, .15), 8) for s in (-1, 1)]; ball(.032, mat("white", .3, emit=1.6), hd, (-.05, -.115, .03), seg=12); cyl(.17, .05, mat("yellow", .5), b, (.95, 0, 1.84), seg=26)
    def look(u, s):
        x = 1.75 - 1.02 * s; b.location = (x, .05 - .55, .02 + .015 * abs(math.sin(s * 11))); hd.rotation_euler = (0, .08 * math.sin(s * 8), 0)
        for i, (e, z) in enumerate(ps): e.location.z = z + .02 * abs(math.sin(s * 9 + i))
        y["head"].rotation_euler = (-.25, 0, -.45 + .7 * u); reach(y, None, 2.5 + .3 * math.sin(s * 11), 0, .3)
        return (.1, -5.9, 1.25), (.05, 0, 1.42), 32
    return look


@shot("share_shadow", DAY)
def _():
    park(2, 4.5); y = nude_of_shadow(fig("you", (-.46, .15, .02), 0)); n = nude_of_shadow(fig("kevin", (.46, .15, .02), 0)); e = empty(None, (0, .05, .03)); d = shade_fig("you"); d["root"].parent = e; [setattr(o, "scale", (0, 0, 0)) for o in d["eyes"]]; d["eyes"] = []
    def look(u, s):
        w = s * 1.3; side = math.sin(s * 2.6)
        for f in (y, n): run(f, w, 1.0, .6); a = 2.6 * smooth(s, .9, 1.2) * (1 - smooth(s, 1.7, 2.0)); f["armL"].rotation_euler = (-a - .4 * math.sin(w * 6.28), .1, 0); f["armR"].rotation_euler = (-a + .4 * math.sin(w * 6.28), -.1, 0); f["root"].location.z = .02 + .02 * abs(math.sin(w * 6.28))
        y["head"].rotation_euler = (.10, 0, .55 * smooth(s, .3, .6)); n["head"].rotation_euler = (.10, 0, -.55 * smooth(s, .3, .6)); y["brows"](.4); n["brows"](.4); e.rotation_euler = (PI / 2, 0, .30 * side); e.scale = (1.35, .012, 1.75); a = 2.6 * smooth(s, .9, 1.2) * (1 - smooth(s, 1.7, 2.0)); d["armL"].rotation_euler = (0, .25 + a * .95, 0); d["armR"].rotation_euler = (0, -.25 - a * .95, 0); d["legL"].rotation_euler = (0, .35 + .2 * math.sin(w * 6.28), 0); d["legR"].rotation_euler = (0, -.35 + .2 * math.sin(w * 6.28), 0)
        return (0, -4.6 + .2 * u, 3.2), (0, -.45, .28), 38
    return look


def lie_back(d, x=1.0):
    """The dentist pose: leaning back, legs out, mouth as wide as it goes."""
    d["root"].rotation_euler.x = -.95 * x; d["legL"].rotation_euler = (-.55 * x, 0, 0); d["legR"].rotation_euler = (-.55 * x, 0, 0); reach(d, .55 * x, .55 * x, .1, .1); d["head"].rotation_euler.x = -.10 * x; d["mouth"](.030 + .045 * x, .007 + .068 * x); d["brows"](-.7 * x, 1.2 * x)


@shot("dentist", ROOM)
def _():
    room("mint", "pave", window=1.25, d=2.0); n = fig("kevin", (-.15, -.2, .42), .95); ch = empty(None, (.30, -.2, .0)); ch.rotation_euler = (0, 0, .95); a = box((.50, 1.05, .12), mat("teal", .5), ch, (0, .50, .66), .05); a.rotation_euler = (.62, 0, 0); box((.46, .62, .12), mat("teal", .5), ch, (0, -.16, .40), .05); cyl(.09, .36, M("steel", .4), ch, (0, .1, .18), seg=20); cyl(.30, .05, M("steel", .4), ch, (0, .1, .03), seg=30); d = fig("c", (-.18, .78, .34), -.10); d2 = d["body"]; box((.25, .02, .24), mat("white", .7), d2, (0, -.118, .14), .01); box((.17, .03, .10), mat("sky" if "sky" in S.COL else (.6, .85, 1), .8), d["head"], (0, -.185, -.07), .015); lamp = empty(None, (-.20, .35, 1.85)); cyl(.22, .10, mat("white", .5), lamp, seg=30, r2=.10); ball(.16, mat((1, .97, .8), .4, emit=2.5), lamp, (0, 0, -.04), scale=(1, 1, .3)); cyl(.02, 1.6, M("steel"), None, (-.20, .35, 2.7)); dr = empty(d["armR"], (.012, -.02, -.22)); cyl(.022, .20, M("steel", .3), dr, (0, 0, -.06), seg=14); cyl(.010, .12, mat("yellow", .4), dr, (0, 0, -.21), seg=10, r2=.002)
    def look(u, s):
        n["root"].location = (.30, -.2, .30); lie_back(n, smooth(s, .0, .35)); n["root"].rotation_euler.z = .95; n["head"].rotation_euler.y = .05 * math.sin(s * 34); reach(d, .75, .95 + .05 * math.sin(s * 38), -.1, -.1); d["root"].rotation_euler.x = .28; d["head"].rotation_euler = (.30, .10 * math.sin(s * 3), 0); d["head"].location.z = .47; d["brows"](.2)
        return (-.10 + .1 * u, -3.2 + .25 * smooth(u), 1.55), (-.05, .15, .80), 38
    return look


@shot("meeting", ROOM)
def _():
    room("lilac", "floor", d=2.2, window=None); b = box((1.15, .05, .70), mat("white", .7), None, (.30, 2.12, 1.72), .02); [box((.12, .06, h), mat(c, .6), None, (-.05 + .22 * i, 2.09, 1.44 + h / 2), .01) for i, (h, c) in enumerate(((.12, "red"), (.22, "orange"), (.34, "yellow"), (.48, "green")))]; table((.12, .75, 0), 1.7, .75, .46, "wood"); w = [fig("dad", (-.45, 1.40, .10), .25), fig("sister", (.15, 1.42, .10), 0), fig("clerk", (.75, 1.38, .10), -.35)]; y = fig("you", (.28, -.62, .30), .95); ch = empty(None, (.28, -.62, 0)); ch.rotation_euler = (0, 0, .95); a = box((.42, .08, .75), mat("navy", .7), ch, (0, .46, .45), .04); a.rotation_euler = (-.75, 0, 0); box((.42, .46, .08), mat("navy", .7), ch, (0, .05, .34), .03); cyl(.035, .32, M("steel"), ch, (0, .1, .16)); [setattr(cyl(.022, .26, M("steel"), ch, (.10 * math.cos(k * 2.09), .1 + .10 * math.sin(k * 2.09), .04)), "rotation_euler", (PI / 2, 0, k * 2.09 + PI / 2)) for k in range(3)]; [box((.18, .13, .012), mat("white", .8), None, (x, .75, .50)) for x in (-.2, .35, .8)]
    def look(u, s):
        lie_back(y, 1.0); y["root"].rotation_euler.z = .95; y["root"].location = (.28, -.62, .22); y["head"].rotation_euler.y = .05 * math.sin(s * 34); y["mouth"](.075, .072 + .006 * math.sin(s * 30))
        for i, d in enumerate(w): x = smooth(s, .25 + .22 * i, .5 + .22 * i); d["head"].rotation_euler = (.15 * (1 - x) + .12 * x, 0, (.25, -.1, .4)[i] * (1 - x) + (.25, 0, -.25)[i] * x); d["brows"](-.2 * x, 1.2 * x); d["mouth"](.02, .006 + .008 * x); reach(d, .8, .8, -.1, -.1)
        return (-.05 + .1 * u, -3.9 + .3 * smooth(u), 1.6), (.02, .25, .80), 37
    return look


@shot("old_shadow", DAY)
def _():
    street(2.3, 5, -7.4); box((60, 3.6, .05), M("pave", .9), None, (0, -1.6, .005), .01); y = nude_of_shadow(fig("you", (-.42, -2.35, .03), PI - .15)); d = bossy((0, 0, .09)); d["root"].scale = (1.12,) * 3; ps = [fig("sister", (1.05, 1.05, .09), .4), fig("grandpa", (-1.3, 1.1, .09), -.3)]
    def look(u, s):
        x = 1.05 - .62 * s; d["root"].location = (x, .55, .09 + .03 * abs(math.sin(s * 7))); d["root"].rotation_euler = (0, .08 * math.sin(s * 7), -PI / 2 + .55); run(d, s, 1.1, .65); d["armL"].rotation_euler = (.6 * math.sin(s * 7), .2, 0); d["armR"].rotation_euler = (-.6 * math.sin(s * 7), -.2, 0); d["head"].rotation_euler = (0, 0, .0)
        q = smooth(s, .5, .75); reach(y, None, 1.75 * q, 0, .1); y["root"].location.z = .01 + .07 * abs(math.sin(max(0, s - .5) * 9)) * (s < 1.4); y["head"].rotation_euler = (0, 0, -.3 + .35 * u)
        for i, f in enumerate(ps): f["head"].rotation_euler = (0, 0, (-.5, .6)[i]); f["brows"](-.3, 1); f["mouth"](.025, .02)
        return (.10, -5.1 + .3 * u, 1.25), (0, 0, .78), 36
    return look


@shot("shadow_hat", DAY)
def _():
    street(2.6, 5, -6.9); d = bossy((0, .45, .09), 0, 1.0, hat=True)
    def look(u, s):
        q = pop((s - .05) / .25); d["hat"].location.z = .15 + .9 * (1 - min(1, max(0, s / .25))) + .12 * math.sin(PI * smooth(s, .55, 1.0)); d["armR"].rotation_euler = (-2.75 * smooth(s, .3, .5), -.25, 0); d["armL"].rotation_euler = (0, .9, 0); d["head"].rotation_euler = (.05, .12 * math.sin(s * 3), .15 * math.sin(s * 2)); d["body"].rotation_euler = (0, 0, .15 * math.sin(s * 2))
        return (.2 - .2 * u, -2.05 + .25 * u, .95), (0, .45, .82), 40
    return look


def roadster(c="red"):
    """An open car, long side along x, front towards -x."""
    e = empty(); m = mat(c, .25, spec=.8); box((2.2, .92, .36), m, e, (0, 0, .42), .14, 4); box((.80, .90, .16), m, e, (-.62, 0, .60), .07, 4); box((.46, .88, .20), m, e, (.80, 0, .62), .08, 4); box((.72, .74, .10), mat("black", .8), e, (.16, 0, .60), .03); box((.12, .70, .42), mat("cream" if "cream" in S.COL else C["cream"], .7), e, (.50, 0, .78), .05); g = box((.03, .80, .30), mat((.65, .88, 1.0), .1, alpha=.45), e, (-.24, 0, .80), .01); g.rotation_euler = (0, .45, 0)
    for x in (-.70, .70):
        for y in (-.42, .42): cyl(.22, .15, mat("black", .8), e, (x, y, .22), seg=24).rotation_euler = (PI / 2, 0, 0); cyl(.11, .17, mat("yellow", .3), e, (x, y, .22), seg=18).rotation_euler = (PI / 2, 0, 0)
    for y in (-.28, .28): ball(.08, mat((1, .95, .7), .3, emit=.8), e, (-1.09, y, .46), scale=(.4, 1, 1), seg=14)
    return e


@shot("shadow_car", DAY)
def _():
    street(2.0, 7, -9.5); c = roadster(); d = bossy((.22, -.05, .42), -PI / 2 + .35, 1.0, hat=True); d["root"].parent = c; sit(d); w = mesh_ob(torus(.13, .020), mat("black", .6), c, (-.10, -.05, .84)); w.rotation_euler = (0, 1.1, 0); y = nude_of_shadow(fig("you", (-1.0, .85, .09), .3)); puff = [ball(.09, mat("white", .95), None, seg=12) for _ in range(6)]
    def look(u, s):
        x = 2.6 - 2.6 * smooth(s, 0, .7) - .28 * s; c.location = (x, -.85, .015 * abs(math.sin(s * 22))); c.rotation_euler = (0, .05 * math.exp(-max(0, s - .6) * 4) * math.sin(max(0, s - .6) * 18), .16); reach(d, 1.25, None); d["armR"].rotation_euler = (-2.5 - .3 * math.sin(s * 9), -.3, 0); d["head"].rotation_euler = (0, 0, .65); y["head"].rotation_euler = (0, 0, -.1); y["brows"](-.6, 1.2); y["mouth"](.035, .035)
        for i, o in enumerate(puff): q = (s * 1.8 + i / 6) % 1; o.location = (x + 1.15 + .5 * q, -.80 - .1 * (i % 2), .25 + .25 * q); o.scale = (max(.01, (1 - q) * .9),) * 3
        return (-.15, -4.7, 1.2), (-.10, 0, .68), 36
    return look


@shot("shadow_shadow", DAY)
def _():
    park(3, 4.5); d = bossy((.12, .30, .02), .15, 1.0, hat=True); e = empty(None, (.10, .22, .03)); g = shade_fig("you", ink=mat((.27, .17, .13), .95, spec=.0)); h = empty(g["head"], (0, .01, .15)); m = mat((.27, .17, .13), .95, spec=.0); cyl(.25, .03, m, h, seg=30); cyl(.155, .22, m, h, (0, 0, .12), seg=30); g["root"].parent = e; nude_of_shadow(d); y = nude_of_shadow(fig("you", (-.92, .75, .02), .6))
    def look(u, s):
        e.rotation_euler = (PI / 2, 0, -.30); e.scale = (1.15, .012, 1.65 * pop(s / .35)); w = math.sin(s * 10) * .35; d["armL"].rotation_euler = (0, .9, 0); d["armR"].rotation_euler = (0, -.9, 0); d["head"].rotation_euler = (.30, 0, -.15); g["armL"].rotation_euler = (0, .9, 0); g["armR"].rotation_euler = (0, -2.5 - w, 0); y["head"].rotation_euler = (.15, 0, .2); y["brows"](-.7, 1.2); y["mouth"](.030, .030)
        return (.0, -4.4 + .2 * u, 2.9), (-.12, -.42, .36), 38
    return look


@shot("interview", ROOM)
def _():
    room("teal" if "teal" in C else "sky", "floor", window=1.35, d=1.9, pictures=((-1.1, 1.75, "red"),)); d = bossy((.20, .62, .20), -.35, 1.05, hat=True); ds = empty(None, (.20, .12, 0)); box((1.35, .60, .07), mat("wood", .5), ds, (0, 0, .50), .02); box((1.25, .05, .48), mat("wood", .6), ds, (0, -.22, .25), .01); pl = box((.46, .04, .15), mat("yellow", .4), ds, (.30, -.30, .62), .01); text("BOSS", .12, mat("black"), pl, (0, -.026, 0)); y = nude_of_shadow(fig("you", (-.52, -.60, .10), PI - .75)); cv = empty(None, (.0, .02, .545)); box((.24, .012, .32), mat("white", .8), cv); st = empty(None, (-.52, -.60, 0)); box((.32, .32, .05), mat("red", .6), st, (0, 0, .30), .02); [cyl(.02, .3, mat("wood", .6), st, (x, z, .15)) for x in (-.12, .12) for z in (-.12, .12)]; y["root"].location.z = .10
    def look(u, s):
        sit(y); reach(y, .5, .5, -.1, -.1); y["head"].rotation_euler = (-.05, 0, .1); d["armR"].rotation_euler = (-1.0 - .3 * abs(math.sin(s * 6)), -.1, 0); cv.rotation_euler = (PI / 2 + .02, 0, .2); d["armL"].rotation_euler = (-.9 - .5 * abs(math.sin(s * 5)), .3, 0); d["head"].rotation_euler = (.10 + .10 * math.sin(s * 4), 0, -.35); y["root"].rotation_euler.y = .04 * math.sin(s * 3)
        return (-.15 + .2 * u, -3.9 + .3 * smooth(u), 1.55), (.0, .2, .74), 38
    return look


@shot("job_paper", ROOM)
def _():
    room("teal" if "teal" in C else "sky", "floor", window=None, d=1.9); p = empty(None, (0, 0, .92)); box((.92, .02, 1.12), mat("white", .8), p, bevel=.01); text("YOUR JOB", .150, mat("black"), p, (0, -.018, .42)); k = K.INK(); m = shade_fig("you"); m["root"].parent = p; m["root"].location = (.20, -.02, -.12); m["root"].scale = (.40, .012, .40); m["root"].rotation_euler = (0, 0, 0); box((.80, .004, .012), k, p, (0, -.014, -.13)); y = fig("you"); f = empty(p, (.12, -.02, -.10)); f.scale = (.40, .02, .40); f.rotation_euler = (0, -PI / 2, 0); y["root"].parent = f; y["root"].rotation_euler = (0, 0, 0); ar = empty(p, (-.12, -.02, .16)); st = empty(p, (.0, -.04, -.34)); text("YES", .24, mat("red", .6), st); [box(a, mat("red", .6), st, b) for a, b in (((.62, .008, .02), (0, 0, .14)), ((.62, .008, .02), (0, 0, -.14)), ((.02, .008, .30), (-.30, 0, 0)), ((.02, .008, .30), (.30, 0, 0)))]
    hands = [ball(.075, k, p, (s * .47, -.03, -.05), scale=(.8, .7, 1.1)) for s in (-1, 1)]; [capsule(.055, .6, k, p, (s * .56, .05, -.42), 14) for s in (-1, 1)]
    def look(u, s):
        q = min(1, max(0, (u - .60) / .07)); st.scale = (lerp(2.6, 1, q),) * 3 if q > 0 else (.001,) * 3; st.rotation_euler = (0, -.18, 0); j = .015 * math.exp(-max(0, u - .67) * 30) * (q >= 1); p.location = (0, 0, .92 + .01 * math.sin(s * 3) - j); p.rotation_euler = (.05 * math.sin(s * 2), 0, .06 * math.sin(s * 1.6)); m["legL"].rotation_euler = (0, .2 * math.sin(s * 7), 0); m["legR"].rotation_euler = (0, -.2 * math.sin(s * 7), 0); y["legL"].rotation_euler = (0, .2 * math.sin(s * 7), 0); y["legR"].rotation_euler = (0, -.2 * math.sin(s * 7), 0)
        return (.1 - .1 * u, -2.6 + .2 * u, 1.0), (0, 0, .88), 40
    return look


@shot("monday", EVE, rot=(.95, .5, .2))
def _():
    park(1.5); fence(-6, 14, 2.0, .6, "white"); d = nude_of_shadow(bossy((0, 0, .02), PI / 2 - .30, 1.0, hat=True)); e = empty(None, (0, 0, .13)); y = fig("you"); nude_of_shadow(y); y["root"].parent = e; b = quad("cat", (2.55, .75, .02), -.6, 1.15); ball(1.6, mat((1, .70, .25), .4, emit=1.8), None, (6.5, 30, 3.6), seg=36)
    def look(u, s):
        x = -.05 + .52 * s; d["root"].location = (x, -.10, .02 + .02 * abs(math.sin(s * 6.3))); w = 6.3 * s; d["root"].rotation_euler = (0, .05 * math.sin(w), PI / 2 - .30); d["legL"].rotation_euler = (.6 * math.sin(w), 0, 0); d["legR"].rotation_euler = (-.6 * math.sin(w), 0, 0); d["armL"].rotation_euler = (-.5 * math.sin(w), .15, 0); d["armR"].rotation_euler = (.5 * math.sin(w), -.15, 0)
        e.location = (x - .14, -.22, .135 + .006 * math.sin(s * 25)); e.rotation_euler = (0, -PI / 2, 0); y["root"].rotation_euler = (0, 0, PI / 2 * .55); y["legL"].rotation_euler = (.35 * math.sin(w), 0, 0); y["legR"].rotation_euler = (-.35 * math.sin(w), 0, 0); y["armL"].rotation_euler = (-.35 * math.sin(w), .12, 0); y["armR"].rotation_euler = (.35 * math.sin(w), -.12, 0); y["head"].rotation_euler = (0, 0, .15 + .25 * smooth(u, .45, .6)); y["brows"](-.3, .4); y["mouth"](.030, .005)
        b["root"].location.x = 2.4; b["head"].rotation_euler = (.25, 0, -.3 + .5 * u); b["tail"].rotation_euler = (0, 0, .5 * math.sin(s * 4)); cx = x - .40
        return (cx, -4.2 + .5 * smooth(u), 1.35), (cx, 0, .56), 38
    return look


import absurd_energy as N   # the fast shots
N.OLD.update(SHOTS); N.HELP["calendar"] = calendar; SHOTS.update(N.SHOTS)


# ---------------------------------------------------------------- the dispatcher
def scene_absurd():
    """Builds a shot the first time one of its frames is asked for and hides all others."""
    sky = S.Sky((0, 0, 0), (0, 0, 0)); suns = {}; built = {}; P = S.P["shots"]; last = [None]
    def apply(t):
        i = max(k for k, p in enumerate(P) if p["a"] <= t + 1e-6); p = P[i]
        if i not in built:
            f, env, rot = SHOTS[p["shot"]]; old = set(bpy.data.objects); K.ACTORS.clear(); su = sun(rot, env["sun"], .10, reach=30); look = f(); built[i] = (look, env, su, [o for o in bpy.data.objects if o not in old], list(K.ACTORS))
        look, env, su, objs, actors = built[i]; ENV.clear(); ENV.update(env); s = t - p["a"]
        if last[0] != i:
            for k, b in built.items():
                for o in b[3]: o.hide_render = o.hide_viewport = k != i
            last[0] = i
        for d in actors: live(d, t)
        cam = look(s / (p["b"] - p["a"]), s); sky.set(ENV["top"], ENV["bottom"], ENV["stars"], ENV["strength"], ENV["horizon"], ENV["amb"]); su.data.energy = ENV["sun"]
        return cam
    return apply


if __name__ == "__main__":
    S.SCENES["absurd"] = scene_absurd
    try: S.main(sys.argv[sys.argv.index("--") + 1:])
    except Exception:
        import os, traceback; traceback.print_exc(); sys.stdout.flush(); os._exit(1)
