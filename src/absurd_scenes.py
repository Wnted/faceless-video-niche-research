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
    room("lilac", window=-1.35, pictures=((1.15, 1.75, "orange"),)); g = fig("grandma", (0, .1, 0)); r, roll = receipt(g["root"], (0, -.34, .40), "GRAVITY", "4.50"); sofa((1.6, 1.3, 0), "rose", 1.5); lampe = cyl(.16, .2, mat("yellow", .8, emit=.4), None, (-.62, 1.65, 1.02), r2=.10); cyl(.02, .95, M("steel"), None, (-.62, 1.65, .47))
    cat = quad("cat", (.72, .5, 0), .5)
    def look(u, s):
        reach(g, 1.25, 1.25, -.12, -.12); g["brows"](0, 1); g["head"].rotation_euler = (.16 - .12 * smooth(s, .5, .9), 0, .10 * math.sin(s * 2)); g["mouth"](.026, .010 + .012 * abs(math.sin(s * 9)) * (s < 1.6)); roll(.35 + .65 * smooth(s, 0, 1.0), s, -.385); r.location.z = .40 + .012 * math.sin(s * 5)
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
        for i, o in enumerate(coins): q = max(0, s - .10 * i); o.location = (.22 - .13 * i + .05 * math.sin(q * 2 + i), -.34 - .03 * i, 1.12 + .05 * i + .20 * q); o.rotation_euler = (1.3 + q * 2.0, q * 1.4 + i, 0)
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
    f = [fig("grandma", (-.36, -.10, 0), PI - .15), fig("you", (.36, -.08, 0), PI + .15), fig("clerk", (1.0, .25, .3), PI * .25)]
    def look(u, s):
        q = u - .63; sg.location.z = 1.42 + 2.4 * drop(q / .12, .10) if q < .12 else 1.42; sg.rotation_euler = (0, .20 * math.exp(-max(0, q) * 9) * math.sin(max(0, q) * 40), 0)
        for i, d in enumerate(f[:2]): d["root"].location.z = .10 + .06 * math.sin(s * 1.3 + i * 2); d["root"].rotation_euler.y = .16 * math.sin(s + i * 2); flail(d, s, .3); d["head"].rotation_euler = (-.1, 0, .25 * math.sin(s * 2 + i))
        f[2]["root"].location = (2, 2, -9)
        return (.0, -2.9 + .8 * smooth(u), 1.15), (0, .5, .76 + .06 * u), 40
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
    lounge("mint", 1.5); mesh_ob(S.torus(.52, .14), M("corn", .95), None, (0, 0, .10)); eg = ball(.52, M("cream", .4), None, (0, 0, .68), scale=(1, 1, 1.25), seg=44); h = hen((0, 0, 0), .5, 1.15); y = fig("you", (-.95, .75, 0), .8); d = fig("dad", (.95, .75, 0), -.8); sw = [ball(.022, mat((.4, .75, 1.0), .2), None, scale=(1, 1, 1.5), seg=8) for _ in range(4)]; lab = empty(eg, (0, -.53, .02)); 
    def look(u, s):
        w = .05 * math.sin(s * 5); eg.rotation_euler = (0, w, 0); h["root"].location = (.65 * w * 1.2, 0, 1.315); h["root"].rotation_euler = (0, w * 1.4, .5); h["legL"].rotation_euler = (-.8, .5, 0); h["legR"].rotation_euler = (-.8, -.5, 0); b = .5 + .5 * math.sin(s * 7); h["body"].scale = (1 + .06 * b, 1 + .05 * b, 1 - .05 * b); h["head"].rotation_euler = (.45, .12 * math.sin(s * 3), .1); h["wingL"].rotation_euler = (0, .9, 0); h["wingR"].rotation_euler = (0, -.9, 0)
        for e in h["eyes"]: e.scale = (1, 1, .35)
        for i, o in enumerate(sw): q = (s * 1.4 + i * .25) % 1; o.location = (.05 + (-1) ** i * (.12 + .25 * q), -.30, 1.95 + .15 * q - .5 * q * q)
        for f in (y, d): f["head"].rotation_euler = (-.30, 0, 0); f["brows"](-.5, 1); f["mouth"](.03, .025)
        return (.1, -4.1 + .3 * u, 1.3), (0, 0, .92), 38
    return look


@shot("skateboard", DAY)
def _():
    street(1.8, 9, -14); b = empty(); box((.62, .22, .03), mat("purple", .5), b, (0, 0, .11), .012); [cyl(.045, .24, mat("yellow", .5), b, (x, 0, .05), seg=16).__setattr__("rotation_euler", (PI / 2, 0, 0)) for x in (-.2, .2)]; h = hen((0, 0, .125), -PI / 2, 1.25); h["root"].parent = b; hl = ball(.095, mat("red", .3), h["head"], (0, .005, .045), scale=(1, 1.05, .75), seg=18); f = [fig(w, (0, 0, 0)) for w in ("dad", "sister", "you")]; ls = [laptop(d["root"], (0, -.30, .36), PI, size=.85) for d in f]; dust = [ball(.06, mat("white", .95), None, seg=10) for _ in range(8)]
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
    lawn(tufts=260, spread=5, avoid=1.0); coop((0, 1.3, 0)); hs = [hen((x, .72, .12), x * -.5, .9) for x in (-.2, .2)]; d = quad("dog", (0, -.15, 0), .12, 1.75); h = d["head"]; box((.29, .03, .085), mat("black", .15, spec=.9), h, (0, -.148, .035), .02); cap = empty(h, (0, 0, .09)); cyl(.135, .09, mat("navy", .6), cap, (0, .01, .02), seg=26, r2=.15); ball(.12, mat("navy", .5), cap, (0, -.10, -.005), scale=(1, .9, .14), seg=16); ball(.028, mat("yellow", .3), cap, (0, -.14, .035), scale=(1, .5, 1), seg=10); sg = empty(None, (.0, -.62, 1.25)); box((.62, .04, .22), mat("white", .7), sg, bevel=.02); text("BRUNO", .15, mat("black"), sg, (0, -.028, 0))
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


# ================================================================ story 3: the man in the fridge
def pantry(yy=0.0, all_=True):
    """Food on Colin's shelf."""
    milk((-1.45, 1.1, 0), .98, .15); jar((1.35, 1.35, 0), size=1.15)
    if all_: broccoli((.55, 1.55, 0), 1.0); ch, _e = cheese(None, (-.35, 1.35, 0), .95); return ch


def lever(at, turn=0.0):
    """The switch for the light. pull(x): 0 = off, 1 = on."""
    e = empty(None, at); e.rotation_euler = (0, 0, turn); box((.42, .16, .62), M("steel", .4), e, (0, 0, .62), .03); box((.10, .17, .40), mat("black", .6), e, (0, -.004, .62), .01); cyl(.05, .34, M("steel"), e, (0, .02, .17)); a = empty(e, (0, -.06, .62)); capsule(.022, .24, mat("white", .3), a, (0, -.13, 0), 10).rotation_euler = (PI / 2, 0, 0); ball(.055, mat("red", .3), a, (0, -.28, 0), seg=16); return e, lambda x: setattr(a, "rotation_euler", (lerp(.65, -.65, x), 0, 0))


def cold(x):
    """Light in the fridge: 0 = dark and blue, 1 = on."""
    ENV["strength"] = lerp(.30, .66, x); ENV["sun"] = lerp(.22, 2.1, x); ENV["amb"] = vlerp((.16, .26, .62), (.88, .92, 1.0), x)


@shot("fridge_open", ROOM)
def _():
    """From the kitchen: you pull the door open and catch him at his switch."""
    room("mint", "pave", d=1.9, h=5); box((3, .7, .9), mat("teal", .7), None, (-2.35, 1.5, .45), .02); box((3.1, .8, .06), mat("wood", .6), None, (-2.35, 1.48, .93), .01); f = empty(None, (.06, 1.35, 0)); w, ice = mat("white", .4), mat((.60, .76, .90), .5)
    for a, p in (((.09, .95, 2.35), (-.62, 0, 1.18)), ((.09, .95, 2.35), (.62, 0, 1.18)), ((1.33, .95, .10), (0, 0, 2.33)), ((1.33, .95, .14), (0, 0, .07))): box(a, w, f, p, .02)
    lm = bpy.data.materials.new("back"); lm.use_nodes = True; b = lm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.55, .74, .92, 1); b.inputs["Emission Color"].default_value = (.95, .90, .72, 1); box((1.2, .06, 2.2), lm, f, (0, .42, 1.2))
    for z in (.62, 1.06, 1.86): box((1.17, .72, .035), ice, f, (0, .02, z), .008)
    for o, p in ((milk((0, 0, 0), .24, .2), (-.42, .15, .64)), (jar((0, 0, 0), size=.32), (.36, .1, .64)), (jar((0, 0, 0), (.1, .4, .12), .28, "PEAS"), (.02, .12, .64)), (cheese(None, (0, 0, 0), .36)[0], (.36, .1, 1.08)), (broccoli((0, 0, 0), .30), (-.34, .15, 1.88)), (jar((0, 0, 0), (.9, .5, .05), .26, "HONEY"), (.3, .1, 1.88)), (cheese(None, (0, 0, 0), .5)[0], (-.25, .05, .16)), (broccoli((0, 0, 0), .34), (.30, .05, .16))): o.parent = f; o.location = p
    c = fig("colin", (-.17, 1.18, 1.08), 1.15, .56); e, pull = lever((.115, 1.20, 1.08)); e.scale = (.56,) * 3; d = empty(None, (.70, .86, 0)); box((1.30, .10, 2.35), w, d, (-.65, 0, 1.18), .04); box((.05, .07, .7), mat("grey", .3), d, (-1.18, -.08, 1.25), .02); y = fig("you", (-.72, .25, 0), PI - .5)
    def look(u, s):
        o = smooth(s, .0, .50); d.rotation_euler = (0, 0, 1.95 * o); x = smooth(s, .72, .84); b.inputs["Emission Strength"].default_value = .02 + .50 * x; pull(x); reach(c, .1, lerp(1.95, 1.1, x), .1, -.12); c["brows"](0, 1.0 * smooth(s, .3, .45)); c["head"].rotation_euler = (0, 0, -.9 * smooth(s, .95, 1.15)); c["mouth"](.03, .006 + .018 * (.3 < s < .8))
        y["armR"].rotation_euler = (-1.5, -.2, 0); y["head"].rotation_euler = (-.12, 0, -.25); y["root"].location.x = -.72 - .45 * smooth(s, .4, 1.2); ENV["strength"] = .50 + .16 * x; q = smooth(s, .35, 1.5)
        return (.25 * (1 - q) - .02, lerp(-3.0, -1.0, q), lerp(1.45, 1.55, q)), (lerp(.0, -.02, q), 1.0, lerp(1.12, 1.26, q)), 38
    return look


@shot("switch_close", COLD, rot=(.55, .1, .2))
def _():
    lamp = fridge(); pantry(); e, pull = lever((.10, .02, 0)); c = fig("colin", (-.38, .10, 0), .9)
    def look(u, s):
        q = s / .55; k = q % 2; x = smooth(k, 0, .15) if k < 1 else 1 - smooth(k, 1, 1.15); cold(max(.08, x)); lamp(max(.02, x)); pull(x); reach(c, .1, lerp(1.95, 1.2, x), .1, -.12); c["head"].rotation_euler = (0, 0, .1); c["brows"](0, 0); c["mouth"](.026, .005)
        return (.0, -1.95, .92), (-.08, .1, .66), 40
    return look


@shot("colin_badge", COLD, rot=(.55, .1, .2))
def _():
    lamp = fridge(); pantry(); c = fig("colin", (0, -.1, 0), 0); b = empty(c["body"], (.0, -.135, .115)); box((.235, .014, .11), mat("white", .6), b, bevel=.012); box((.235, .016, .032), mat("red", .6), b, (0, 0, .040), .004); text("COLIN", .062, mat("black"), b, (0, -.011, -.016))
    def look(u, s):
        lamp(1); reach(c, .1, .1 + 2.6 * smooth(s, .35, .6) * (1 - smooth(s, 1.7, 1.9)), .15, .35); c["armR"].rotation_euler.y += -.35 * math.sin(s * 14) * smooth(s, .5, .6); c["head"].rotation_euler = (.14 * pulse(s, .35, .3), .06 * math.sin(s * 3), 0); c["mouth"](.034, .006); c["brows"](0, .3)
        return (.12 - .1 * u, -2.3 + .5 * smooth(u), .88), (0, 0, .43), 43
    return look


def giant(y0=-3.4, z=-3.55, k=6.2, who="you"):
    """The one who opens the fridge, seen from the shelf. Head at about z = .8."""
    return fig(who, (0, y0, z), PI, k)


def kitchen_out():
    """The kitchen beyond the open door."""
    box((40, .2, 30), mat("mint", .9), None, (0, -17, 4)); box((40, .3, 5), mat("teal", .7), None, (0, -16.7, -3)); box((40, .5, .5), mat("wood", .6), None, (0, -16.6, -.4)); box((6, .2, 6), mat("white", .5), None, (-6.3, -16.8, 5.0), .05); [box((2.4, .1, 2.4), mat((.35, .68, 1.0), .5, emit=.25), None, (-6.3 + 1.4 * x, -16.66, 5.0 + 1.4 * z)) for x in (-1, 1) for z in (-1, 1)]; box((5.4, 1.0, .25), mat("wood", .6), None, (5.6, -16.4, 3.6)); [cyl(.55, 1.3, mat(c, .5), None, (4.0 + 1.6 * i, -16.4, 4.4), seg=24) for i, c in enumerate(("red", "yellow", "purple"))]; d = empty(None, (2.75, -2.6, 0)); box((5.5, .7, 9), mat("white", .4), d, (-2.75, -.36, 1.5), .10); box((5.0, .2, 8.5), M("ice", .5), d, (-2.75, .02, 1.5), .05); return d


@shot("forty_times", COLD, rot=(-.6, .1, .2))
def _():
    lamp = fridge(out=True); d = kitchen_out(); g = giant(); c = fig("colin", (-.76, .75, 0), PI + .0); e, pull = lever((-.24, .55, 0), PI); milk((1.35, .6, 0), .55, 2.9)
    def look(u, s):
        k = (s * 1.45 + .12) % 1; o = smooth(k, .0, .22) * (1 - smooth(k, .74, .95)); d.rotation_euler = (0, 0, 1.75 * o); g["root"].location.z = -3.55 - 9 * (1 - smooth(o, .60, .92)); cold(max(.10, smooth(o, .15, .4))); lamp(max(.02, smooth(o, .15, .4))); pull(smooth(o, .15, .4)); g["root"].location.y = -4.75; g["head"].rotation_euler = (.12, 0, .12 * math.sin(s * 4)); g["brows"](.1, .4); reach(c, 1.9 - .8 * o, .2); c["root"].rotation_euler = (0, 0, PI + .55)
        return (.10, 3.6, 1.05), (-.05, 0, .82), 28
    return look


@shot("you_look", COLD, rot=(-.6, .1, .2))
def _():
    lamp = fridge(out=True); d = kitchen_out(); d.rotation_euler = (0, 0, 1.75); g = giant(); c = fig("colin", (-.62, .55, 0), PI); jar((.95, .5, 0), size=.8)
    def look(u, s):
        lamp(1); g["root"].location.y = -4.6 + .7 * smooth(u); g["head"].rotation_euler = (.08, .06 * math.sin(s * 1.3), .22 * math.sin(s * 1.6)); g["brows"](-.1, .8); g["mouth"](.022, .012); c["head"].rotation_euler = (-.28, 0, -.2); c["brows"](.0); reach(c, .1, .1)
        for e in g["eyes"]: e.location.x += 0
        return (.2, 3.4, 1.05), (-.02, 0, .84), 30
    return look


@shot("stare_back", COLD, rot=(.55, .1, .2))
def _():
    lamp = fridge(); pantry(); c = fig("colin", (0, -.35, 0), 0)
    def look(u, s):
        lamp(1); c["head"].rotation_euler = (-.10, 0, 0); c["brows"](.35 * smooth(u, .5, .7)); c["mouth"](.026, .005); reach(c, .05, .05)
        return (0, -1.75 + .35 * smooth(u), .84), (0, 0, .70), 44
    return look


def night_kitchen():
    room((.20, .28, .46), "pave", d=2.2, h=5); box((3.2, .7, .9), mat("teal", .7), None, (-2.2, 1.8, .45), .02); box((3.3, .8, .06), mat("wood", .6), None, (-2.2, 1.78, .93), .01)
    e = empty(None, (.55, 1.55, 0)); box((1.15, .9, 2.35), mat("white", .4), e, (0, .1, 1.2), .05); box((.95, .1, 1.95), mat((1, .93, .70), .5, emit=2.0), e, (0, -.33, 1.2)); 
    for z in (.62, 1.18, 1.72): box((.95, .30, .03), M("ice", .3), e, (0, -.30, z))
    for x, z, c, w, h in ((-.28, .64, "blue", .16, .34), (.15, .64, "red", .22, .22), (.02, 1.20, "yellow", .30, .16), (.32, 1.20, "green", .14, .24), (-.25, 1.74, "orange", .26, .18), (.2, 1.74, "purple", .16, .28)): box((w, .18, h), mat(c, .5), e, (x, -.33, z + h / 2), .02)
    d = empty(e, (.575, -.36, 0)); box((.10, 1.1, 2.3), mat("white", .4), d, (.02, -.54, 1.2), .04); l = bpy.data.lights.new("f", "POINT"); l.color = (1, .85, .55); l.energy = 95; o = link(bpy.data.objects.new("f", l)); o.location = (.35, .75, 1.25); return e


@shot("three_am", NIGHT)
def _():
    night_kitchen(); y = fig("you", (.12, .35, 0), PI - .15); ck = empty(None, (-1.05, 2.1, 2.05)); a = cyl(.42, .08, mat("white", .5, emit=.35), ck, seg=48, bevel=.01); a.rotation_euler = (PI / 2, 0, 0); r = mesh_ob(S.torus(.42, .045), mat("red", .5), ck); r.rotation_euler = (PI / 2, 0, 0)
    for i in range(12): b = i * math.tau / 12; box((.03, .02, .07), mat("black"), ck, (.33 * math.sin(b), -.05, .33 * math.cos(b))).rotation_euler = (0, b, 0)
    hh = empty(ck, (0, -.07, 0)); box((.045, .02, .22), mat("black"), hh, (0, 0, .10), .008); mm = empty(ck, (0, -.08, 0)); box((.030, .02, .31), mat("red"), mm, (0, 0, .15), .008); sl = [box((.11, .15, .05), mat("pink", .9), y["leg" + k], (0, -.03, -.26), .02) for k in "LR"]
    def look(u, s):
        hh.rotation_euler = (0, PI / 2 + .02 * s, 0); mm.rotation_euler = (0, .24 * s, 0); y["root"].rotation_euler = (0, .03 * math.sin(s * 1.4), PI - .15 + .1 * math.sin(s)); y["head"].rotation_euler = (.10 * math.sin(s * .9), .12 * math.sin(s * 1.1), 0); reach(y, .1, .1); y["armR"].rotation_euler = (-2.9 + .1 * math.sin(s * 11), .25, 0)
        return (-.35, -3.9 + .4 * u, 1.35), (-.20, .5, 1.05), 38
    return look


@shot("cheese_stare", COLD, rot=(-.6, .1, .2))
def _():
    lamp = fridge(out=True); d = kitchen_out(); d.rotation_euler = (0, 0, 1.75); g = giant(z=-3.3); ch, ey = cheese(None, (0, 1.0, 0), .72); ENVK = 1
    def look(u, s):
        lamp(1); g["root"].location.y = -3.7; g["head"].rotation_euler = (.10, .05 * math.sin(s * .8), 0); g["brows"](.25); g["mouth"](.020 + .012 * abs(math.sin(s * 3)), .006); ch.rotation_euler = (0, 0, PI + .25 - .10 * s); ENV["amb"] = (.70, .78, 1.0); ENV["top"] = ENV["bottom"] = (.02, .03, .08)
        return (.0, 3.6 - .5 * smooth(u), 1.0), (0, 0, .86), 31
    return look


@shot("colin_bath", COLD, rot=(.55, .1, .2))
def _():
    lamp = fridge(); pantry(all_=False); tub = empty(None, (0, .1, 0)); cyl(.62, .62, mat("white", .3), tub, (0, 0, .31), seg=48, r2=.72); cyl(.655, .30, mat("pink", .5), tub, (0, 0, .33), seg=48, r2=.71); text("YOGHURT", .17, mat("white", .5, emit=.3), tub, (0, -.715, .33)); cyl(.70, .03, mat("white", .3), tub, (0, 0, .615), seg=48); c = fig("colin", (0, .1, .28), 0); rng = random.Random(3); bb = []
    for i in range(46): a = rng.uniform(0, math.tau); r = .62 * math.sqrt(rng.uniform(.12, 1)); o = ball(rng.uniform(.05, .12), mat("white", .15, spec=.9), None, (r * math.cos(a), .1 + r * math.sin(a), .64 + rng.uniform(0, .05)), seg=14); bb.append((o, o.location.z, i))
    sc = empty(c["armR"], (.01, -.02, -.22)); capsule(.018, .22, mat("wood", .7), sc, (0, 0, -.08), 10); box((.11, .05, .05), mat("yellow", .8), sc, (0, 0, -.22), .015); fl = [ball(.05, mat("white", .1, alpha=.5), None, seg=14) for _ in range(6)]; e, pull = lever((1.05, .2, 0), .5); pull(1)
    def look(u, s):
        lamp(1); c["armR"].rotation_euler = (-1.9 + .1 * math.sin(s * 8), .55 + .35 * math.sin(s * 8), 0); reach(c, 1.0 + .1 * math.sin(s * 3)); sh = smooth(s, .9, 1.1); c["brows"](-.7 * sh, 1.2 * sh); c["mouth"](.03, .008 + .03 * sh); c["head"].rotation_euler = (-.05, .08 * math.sin(s * 5) * (1 - sh), .2 * (1 - sh))
        for o, z, i in bb: o.location.z = z + .015 * math.sin(s * 3 + i)
        for i, o in enumerate(fl): q = (s * .5 + i / 6) % 1; o.location = (-.6 + .24 * i + .06 * math.sin(q * 8), -.2, .75 + .95 * q); o.scale = (.6 + .6 * ((i * .37) % 1),) * 3
        return (.15, -2.9 + .4 * smooth(u), 1.05), (.02, 0, .74), 40
    return look


@shot("colin_quits", COLD, rot=(.55, .1, .2))
def _():
    lamp = fridge(); pantry(); e, pull = lever((-.42, .25, 0)); c = fig("colin", (0, 0, 0), PI / 2); su = empty(c["armR"], (.012, 0, -.30)); box((.13, .32, .24), mat((.35, .16, .06), .6), su, (0, 0, -.08), .03); box((.135, .03, .245), mat("yellow", .5), su, (0, -.09, -.08)); box((.135, .03, .245), mat("yellow", .5), su, (0, .09, -.08)); n = empty(None, (-.42, .10, 1.10)); box((.52, .015, .28), mat("yellow", .8), n, bevel=.004); text("I QUIT", .125, mat("black"), n, (0, -.013, 0)); n.rotation_euler = (0, -.07, 0)
    def look(u, s):
        x = lerp(-.45, 1.35, max(0, s - .35) / 2.1); c["root"].location = (x, -.35, .02 * abs(math.sin(s * 9))); c["root"].rotation_euler = (0, 0, PI / 2 - .3); S.walk(c, s * 2.6, .6); c["armR"].rotation_euler = (.12 * math.sin(s * 8), -.10, 0); c["brows"](.7); c["mouth"](.03, .005); k = smooth(s, .10, .22); cold(1 - .45 * k); lamp(1 - .95 * k); pull(1 - k)
        return (.0, -3.2, 1.0), (.0, .1, .62), 38
    return look


@shot("told_others", ROOM)
def _():
    room("cream", d=2.4, h=6, w=9); ct = box((9, 2.2, 1.2), mat("wood", .55), None, (0, .7, -.6), .03); 
    for x in range(-6, 7):
        for z in range(6): box((.70, .03, .52), mat("white" if (x + z) % 2 else C["mint"], .4), None, (x * .73, 2.38, .35 + .55 * z), .02)
    kt = empty(None, (1.05, 1.35, 0)); ball(.55, mat("red", .25, spec=.8), kt, (0, 0, .5), scale=(1, 1, 1.05)); cyl(.10, .4, mat("red", .3), kt, (-.55, 0, .62), r2=.06).rotation_euler = (0, -.8, 0); ball(.08, mat("black", .4), kt, (0, 0, 1.12)); c = fig("colin", (-.35, .35, .62), .5); sp = cyl(.32, .62, mat("yellow", .5), None, (-.35, .35, .31), seg=30, bevel=.03); mg = empty(c["armR"], (.01, -.05, -.24)); cn = cyl(.035, .24, mat("red", .4), mg, (0, 0, -.10), seg=24, r2=.12); cn.rotation_euler = (PI, 0, 0); f = [fig(w, p, a) for w, p, a in (("ping", (.42, -.55, 0), PI - .6), ("sock", (.05, -.85, 0), PI - .2), ("redman", (-.75, -.80, 0), PI + .5), ("greenman", (.85, -.95, 0), PI - .8), ("amberman", (-.38, -1.15, 0), PI + .2))]
    def look(u, s):
        reach(c, .2, 1.62); c["armR"].rotation_euler = (-1.75, .30, 0); c["mouth"](.035, .010 + .035 * abs(math.sin(s * 10))); c["brows"](.9); c["armL"].rotation_euler = (-2.3 + .4 * math.sin(s * 9), .3, 0)
        for i, d in enumerate(f): x = smooth(u, .45, .6); d["armR"].rotation_euler = (-2.8 * x, -.1 - .1 * math.sin(s * 12 + i), 0); d["root"].location.z = .07 * abs(math.sin(s * 8 + i)) * x; d["head"].rotation_euler = (-.15, 0, .1 * math.sin(s * 3 + i))
        return (.2, -4.3 + .3 * u, 1.35), (.0, 0, .56), 38
    return look


@shot("ping_man", ROOM)
def _():
    room("cream", d=2.4, h=6, w=9); b = empty(None, (0, .5, 0)); m = mat((.80, .81, .84), .35); 
    for a, p in (((2.5, 1.7, .12), (0, 0, .06)), ((2.5, 1.7, .12), (0, 0, 1.62)), ((.12, 1.7, 1.6), (-1.22, 0, .84)), ((.75, 1.7, 1.6), (.90, 0, .84)), ((2.5, .1, 1.6), (0, .8, .84))): box(a, m, b, p, .02)
    box((1.72, .02, 1.4), mat((.95, .85, .55), .6, emit=.35), b, (-.33, .74, .84)); box((.52, .03, .26), mat("black", .2), b, (.90, -.86, 1.32), .01); dg = [text(x, .17, mat((.3, 1, .4), .5, emit=2), b, (.90, -.885, 1.32)) for x in ("0:01", "0:00")]
    for i in range(6): cyl(.075, .04, mat("black", .5), b, (.76 + .28 * (i % 2), -.86, 1.0 - .24 * (i // 2)), seg=18).rotation_euler = (PI / 2, 0, 0)
    pl = cyl(.62, .05, M("ice", .2), b, (-.33, -.05, .16), seg=44, bevel=.01); d = fig("ping", (-.33, .35, .18), .1); be = empty(None, (-.10, .12, .98)); tube((-.10, .12, .98), (-.10, .12, 1.6), .008, mat("wood")); bl = cyl(.13, .14, mat("yellow", .2, spec=.9), be, seg=28, r2=.05); ball(.03, mat("yellow", .3), be, (0, 0, -.08), seg=12); arcs = [mesh_ob(S.torus(.24 + .13 * i, .014), mat("yellow", .5, emit=1.2), None, (-.10, .05, .98)) for i in range(2)]; pt = text("PING", .44, mat("red", .5, emit=.5), None, (-.33, -.52, 1.98))
    def look(u, s):
        t0 = .45; on = s > t0; q = (s - t0) % .72 if on else 0; hit = math.exp(-q * 3) * math.sin(q * 26) * on; pull = max(pulse(s, t0, .2), pulse(q, .72, .2) * on); reach(d, .3, 1.75 + .75 * pull, .1, .0); be.rotation_euler = (0, .45 * hit, 0); d["mouth"](.035, .012 + .035 * (0 < q < .6)); d["brows"](0, 1 if on else 0); dg[0].scale = (0 if on else 1,) * 3; dg[1].scale = (1 if on else 0,) * 3; pl.rotation_euler = (0, 0, s * .8); pt.scale = (pop(q / .2) * (1 - .25 * smooth(q, .3, .72)) if on else .001,) * 3
        for i, o in enumerate(arcs): k = (q * 1.6 - .25 * i); o.rotation_euler = (PI / 2, 0, 0); o.scale = (max(.001, 1 + k) if on and 0 < k < .8 else .001,) * 3
        return (.05, -4.1 + .45 * u, 1.35), (.06, .2, .84), 36
    return look


@shot("sock_woman", ROOM)
def _():
    room("sky", d=2.4, h=6, w=9); w = empty(None, (0, .9, 0)); box((2.6, 1.6, 3.0), mat("white", .35), w, (0, .2, 1.1), .08); box((2.4, .05, .36), M("steel", .4), w, (0, -.62, 2.30), .02); cyl(.13, .10, mat("teal", .4), w, (.85, -.67, 2.30), seg=24).rotation_euler = (PI / 2, 0, 0); r = mesh_ob(S.torus(.86, .11), M("steel", .25), w, (0, -.62, 1.02)); r.rotation_euler = (PI / 2, 0, 0); cyl(.84, .05, mat((.10, .12, .16), .6), w, (0, -.60, 1.02), seg=56).rotation_euler = (PI / 2, 0, 0); hol = [cyl(.03, .06, mat((.03, .03, .04), .6), w, (.70 * math.cos(a), -.61, 1.02 + .70 * math.sin(a)), seg=10) for a in (k * math.tau / 14 for k in range(14))]; [setattr(o, "rotation_euler", (PI / 2, 0, 0)) for o in hol]
    d = fig("sock", (0, .02, .40), 0); sit(d)
    def sock(c1, c2, parent, loc): e = empty(parent, loc); [cyl(.062, .062, mat(c1 if i % 2 else c2, .9), e, (0, 0, -.03 - .06 * i), seg=18) for i in range(5)]; f = capsule(.062, .10, mat(c1, .9), e, (0, -.07, -.34), 16); f.rotation_euler = (PI / 2 - .2, 0, 0); return e
    a = sock("red", "white", d["head"], (0, -.23, -.07)); hs = [sock(c, "white", None, (0, 0, 0)) for c in ("yellow", "purple", "green", "orange")]
    def look(u, s):
        z = lerp(0, .26, smooth(s, .4, 2.2)); a.location = (0, -.225, -.055 + z * .8); a.rotation_euler = (-.12, .10 * math.sin(s * 9), 0); a.scale = (1, 1, 1 - .55 * smooth(s, .4, 2.2)); k = abs(math.sin(s * 9)); d["mouth"](.05, .030 + .020 * k); d["head"].rotation_euler = (-.06, .05 * math.sin(s * 9), 0); d["brows"](-.1, .6 * k); reach(d, 1.65 + .1 * k, 1.65 + .1 * k, -.25, -.25)
        for i, o in enumerate(hs): b = s * 1.5 + i * math.tau / 4; o.location = (.60 * math.cos(b), .20, 1.17 + .60 * math.sin(b)); o.rotation_euler = (0, b, 0)
        return (.12, -3.3 + .5 * smooth(u), 1.15), (0, 0, .92), 38
    return look


@shot("traffic_men", DAY)
def _():
    street(3.2, 5, -7.8); p = empty(None, (0, .55, 0)); cyl(.09, 1.0, mat((.10, .11, .12), .5), p, (0, .3, .2)); box((1.3, .9, 3.25), mat((.09, .10, .11), .5), p, (0, .3, 2.0), .08); f = []; ls = []
    for i, (w, c) in enumerate((("redman", "red"), ("amberman", "yellow"), ("greenman", "green"))):
        z = 2.98 - 1.02 * i; m = bpy.data.materials.new("tl"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*S.COL[c], 1); b.inputs["Emission Color"].default_value = (*S.COL[c], 1); cyl(.47, .06, m, p, (0, -.16, z), seg=44).rotation_euler = (PI / 2, 0, 0); h = mesh_ob(S.torus(.49, .05), mat("black", .4), p, (0, -.18, z)); h.rotation_euler = (PI / 2, 0, 0); f.append(fig(w, (0, .18, z - .42), 0, .82)); ls.append(b.inputs["Emission Strength"])
    c1 = car("blue", (1.6, -1.2, 0), 0, .8)
    def look(u, s):
        for i, (d, l) in enumerate(zip(f, ls)):
            on = 1 - smooth(s, .35 + .25 * i, .42 + .25 * i); l.default_value = 1.3 * on + .02; q = 1 - on; reach(d, .1 + 1.35 * q, .1 + 1.35 * q, -.45 * q, -.45 * q); d["brows"](.8 * q); d["head"].rotation_euler = (0, .12 * math.sin(s * 3 + i), .4 * math.sin(s * 2 + 2 * i) * q); d["mouth"](.03, .005)
        c1.location.x = 1.75 + .02 * math.sin(s * 40); return (.35 - .3 * u, -5.7 + .2 * u, 1.9), (0, .2, 1.36), 38
    return look


@shot("nothing_worked", dict(NIGHT, stars=.8))
def _():
    hs = street(2.1, 5, -6.9); lp = [lamp_post((x, .55, 0), 2.1) for x in (-1.5, 1.5)]; bl = []
    for h, w in hs:
        for o in w: bl.append(o)
    m = mat((1, .80, .38), .4, emit=2.6); dk = mat((.03, .04, .09), .3); [o.data.materials.clear() or o.data.materials.append(m) for o in bl]; order = sorted(range(len(bl)), key=lambda i: (i * 7) % 11); heads = [[o for o in e.children if o.data and o.data.materials and o.data.materials[0].name.startswith("(1, 0.88")] for e in lp]; y = fig("you", (0, -.9, 0), PI); lights = []
    def look(u, s):
        n = int(max(0, s - .25) / .16)
        for k, i in enumerate(order): bl[i].data.materials[0] = dk if k < n else m
        for i, hh in enumerate(heads):
            for o in hh: o.data.materials[0] = dk if s > .9 + .5 * i else mat((1, .88, .55), .4, emit=.7)
        y["head"].rotation_euler = (-.1, 0, .6 * math.sin(s * 2.5)); reach(y, .3 + .6 * smooth(u, .6, .8), .3 + .6 * smooth(u, .6, .8), .5, .5); ENV["strength"] = .62 - .22 * smooth(s, .3, 1.9)
        return (.1, -5.8 + .3 * u, 1.45), (0, 0, 1.02), 37
    return look


def sign_on(d, words, c="white", w=.62, h=.36, size=.13):
    e = empty(d["root"], (0, -.16, .62)); cyl(.018, .75, mat("wood", .8), e, (0, 0, .10), seg=10); box((w, .03, h), mat(c, .8), e, (0, -.02, .58), .015); text(words, size, mat("black" if c != "red" else "white"), e, (0, -.040, .58)); return e


@shot("strike", DAY)
def _():
    street(2.1, 6, -8.6); W = [("colin", "BRRR", "white"), ("ping", "NO PING", "yellow"), ("redman", "STOP", "red"), ("sock", "SOCKS", "white"), ("greenman", "GO HOME", "white"), ("amberman", "HMM", "yellow")]; P_ = [(-.42, -1.35), (.42, -1.15), (-.78, -.55), (.05, -.35), (.85, -.35), (-.35, .30)]; f = []
    for (w, t, c), p in zip(W, P_): d = fig(w, (p[0], p[1], 0), 0); f.append((d, sign_on(d, t, c, .66, .32, .115 if len(t) > 5 else .15), p))
    def look(u, s):
        for i, (d, e, p) in enumerate(f): d["root"].location = (p[0], p[1] - .28 * s + .3, .05 * abs(math.sin(s * 7 + i * 1.3))); S.walk(d, s * 2.2 + i * .4, .6); q = .12 * math.sin(s * 7 + i); reach(d, 1.5 + q, 1.5 + q, -.35, -.35); e.location.z = .62 + .08 * abs(math.sin(s * 7 + i * 1.3)); e.rotation_euler = (0, .08 * math.sin(s * 5 + i), 0); d["brows"](.9); d["mouth"](.04, .010 + .03 * abs(math.sin(s * 7 + i)))
        return (.0, -5.0, 1.25), (0, 0, .78), 36
    return look


@shot("knock_first", DAY)
def _():
    street(2.1, 5, -6.9); c = fig("colin", (0, -.6, 0), 0); e = sign_on(c, "KNOCK\nFIRST", "white", .86, .56, .22); f = [fig(w, p, 0) for w, p in (("ping", (-.62, .1, 0)), ("sock", (.62, .1, 0)), ("greenman", (0, .55, 0)))]
    def look(u, s):
        q = pop(s / .3); e.location = (0, -.16, .30 + .32 * q); reach(c, 1.6, 1.6, -.35, -.35); c["brows"](.8); c["mouth"](.028, .005); e.rotation_euler = (0, .03 * math.sin(s * 4), 0)
        for i, d in enumerate(f): reach(d, 1.45, 1.45, -.45, -.45); d["brows"](.8); d["head"].rotation_euler = (.12 * abs(math.sin(s * 5 + i)), 0, 0)
        return (.0, -3.7 + .45 * smooth(u), 1.0), (0, 0, .78), 40
    return look


@shot("you_said_no", COLD, rot=(-.6, .1, .2))
def _():
    lamp = fridge(out=True); d = kitchen_out(); d.rotation_euler = (0, 0, 1.75); g = giant(); f = [fig(w, p, PI) for w, p in (("colin", (0, .75, 0)), ("ping", (-.62, .55, 0)), ("sock", (.62, .55, 0)))]
    def look(u, s):
        lamp(1); g["root"].location.y = -4.6; g["root"].location.z = -3.05; g["head"].rotation_euler = (.10, 0, .42 * math.sin(s * 7.5)); g["brows"](.7); g["mouth"](.032, .006 + .018 * (s > .4)); 
        for i, c in enumerate(f): c["head"].rotation_euler = (-.22 + .45 * smooth(u, .65, .85), 0, 0); reach(c, .1, .1)
        return (.0, 3.8, 1.1), (0, 0, .82), 30
    return look


@shot("your_job", COLD, rot=(.55, .1, .2))
def _():
    lamp = fridge(); milk((-1.12, .75, 0), .92, .25); jar((1.18, .9, 0), size=1.0); cheese(None, (1.18, .9, 1.02), .62); broccoli((-.95, 1.5, 0), 1.6); g = fig("you", (0, .75, .08), 0, 3.0); sit(g); cap = mat("blue", .6); ball(.203, cap, g["head"], (0, .012, .055), scale=(1, .97, .82)); ball(.13, cap, g["head"], (0, -.17, .09), scale=(1, .85, .14), seg=18); e, pull = lever((.98, -.75, .0), -.3)
    def look(u, s):
        lamp(1); g["root"].location.z = -.62; k = .012 * math.sin(s * 45); g["root"].location.x = k; g["head"].rotation_euler = (.34, .16, -.05); reach(g, .75, 1.05, -.35, .35); g["brows"](-.7, .5); g["mouth"](.030, .010 + .006 * math.sin(s * 40)); pull(1); g["legL"].rotation_euler = (-1.75, .15, 0); g["legR"].rotation_euler = (-1.75, -.15, 0)
        return (.2 - .2 * u, -4.5 + .25 * u, 1.35), (0, 0, .90), 34
    return look


@shot("cheese_eyes", COLD, rot=(.55, .1, .2))
def _():
    lamp = fridge(); jar((1.5, 1.4, 0), size=1.1); broccoli((-1.45, 1.4, 0), 1.2); ch, ey = cheese(None, (0, .35, 0), 1.45, eyes=True); br = [box((.22, .03, .045), mat("wood", .8), ch, (s * .17, -.33, .505), .01) for s in (-1, 1)]; pal = [ball(.10, M("cheese", .5), ch, (s * .17, -.322, .36), scale=(1, .42, 1), seg=18) for s in (-1, 1)]
    def look(u, s):
        lamp(1); b = max(pulse(s, .75, .09), pulse(s, 1.0, .09))
        for o in pal: o.scale = (1.02, 1.05, max(.001, b))
        x = .035 * math.sin(s * .8)
        for o, k in zip(ey, (-1, 1)): o.location.x = k * .17 + lerp(-.035, .0, smooth(s, .2, .45)); o.scale = (1, 1, max(.02, 1 - b))
        for o, k in zip(br, (-1, 1)): o.rotation_euler = (0, -k * .30 * smooth(s, 1.1, 1.4), 0)
        return (0, -2.8 + .8 * smooth(u), .78), (0, 0, .42), 40
    return look


@shot("door_opens", COLD, rot=(-.6, .1, .2))
def _():
    lamp = fridge(out=True); d = kitchen_out(); y = fig("you", (-.35, .85, -.25), PI + .2, 1.9); sit(y); g = giant(who="colin")
    def look(u, s):
        o = smooth(s, .35, 1.6); d.rotation_euler = (0, 0, 1.75 * o); cold(max(.08, smooth(o, .1, .5))); lamp(max(.02, smooth(o, .1, .5))); y["head"].rotation_euler = (-.12, 0, -.15); y["armR"].rotation_euler = (-1.3, -.3, 0); reach(y, .8); g["root"].location.y = -9 + 0 * s; g["root"].location.z = -4.6 - 6 * (1 - smooth(s, 1.2, 1.9))
        return (.55, 3.9, 1.35), (-.10, 0, .80), 28
    return look


@shot("its_colin", COLD, rot=(-.6, .1, .2))
def _():
    lamp = fridge(out=True); d = kitchen_out(); d.rotation_euler = (0, 0, 1.75); g = giant(who="colin"); 
    def look(u, s):
        lamp(1); g["root"].location.y = -4.8 + .9 * smooth(s, 0, .6); g["head"].rotation_euler = (.10, 0, .10 * math.sin(s * 1.5)); g["brows"](0, .3); g["mouth"](.034, .006)
        return (.0, 3.3, 1.05), (0, 0, .90), 31
    return look


@shot("not_hungry", COLD, rot=(-.6, .1, .2))
def _():
    lamp = fridge(out=True); d = kitchen_out(); g = giant(who="colin"); y = fig("you", (-.60, .70, -.25), PI + .1, 1.55); sit(y)
    def look(u, s):
        x = smooth(u, .80, .97); lamp(max(.02, 1 - x)); cold(max(.06, 1 - x)); g["root"].location.y = -4.4; e = .16 * math.sin(s * 1.9); g["head"].rotation_euler = (.12, 0, .30 * math.sin(s * 1.9)); g["brows"](-.1, .6); g["mouth"](.024, .012); y["head"].rotation_euler = (-.30, 0, -.1); y["brows"](-.6, .5); reach(y, .8, 1.2); o = 1 - smooth(u, .70, .95); d.rotation_euler = (0, 0, 1.75 * o); g["root"].location.z = -3.55 - 9 * (1 - smooth(o, .55, .9))
        return (.30, 3.9, 1.15), (.0, 0, .84), 29
    return look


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
