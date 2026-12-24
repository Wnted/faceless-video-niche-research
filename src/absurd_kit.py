"""Figures, animals, things and rooms for the absurd 3D stories (src/absurd_scenes.py). Runs inside Blender and builds on the kit of
src/sim_scenes.py: the same little figure, with brows, a mouth and clothes. Everything is modelled from simple shapes, no pictures."""
import math, random
import bpy
from mathutils import Vector, Matrix
import sim_scenes as S
from sim_scenes import tube, empty, ball, box, cyl, capsule, mesh_ob, link, smooth, lerp, vlerp, person, torus, sun, cloud

PI = math.pi
ACTORS = []   # figures of the shot being built, so the dispatcher can let them blink and breathe
C = {"cream": (.93, .83, .66), "mint": (.45, .74, .62), "rose": (.86, .50, .46), "sky": (.42, .68, .90), "lilac": (.60, .50, .82), "floor": (.46, .26, .13), "grass": (.20, .50, .09), "road": (.13, .13, .16), "pave": (.55, .55, .58),
     "gravity": (.03, .02, .06), "corn": (1.0, .72, .06), "fox": (.90, .28, .05), "dog": (.52, .29, .12), "milk": (.88, .90, .95), "ice": (.72, .84, .95), "cheese": (1.0, .68, .10), "soup": (1.0, .36, .04), "steel": (.55, .58, .62), "beak": (1.0, .45, .03), "lime": (.42, .70, .12)}


def mat(c, rough=.55, **k): return S.mat(C.get(c, c) if isinstance(c, str) and c not in S.COL else c, rough, **k)
M = mat
def hide(e): e.location = (0, 0, -9000)
def osc(t, f=1.0, a=1.0, ph=0.0): return a * math.sin(math.tau * f * t + ph)
def pulse(t, at, width=.18): return max(0.0, 1 - abs(t - at) / width)
def drop(x, bounce=.12):
    """1 -> 0 like something that falls and bounces once, x from 0 to 1."""
    if x <= 0: return 1.0
    if x < .6: return 1 - (x / .6) ** 2
    y = (x - .6) / .4; return 4 * bounce * y * (1 - y) if y < 1 else 0.0
def pop(x):
    """0 -> 1 with a little overshoot."""
    x = min(1.0, max(0.0, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


_font = {}
def text(s, size, material, parent=None, loc=(0, 0, 0), rot=(PI / 2, 0, 0), extrude=.004, align="CENTER"):
    c = bpy.data.curves.new("text", "FONT"); c.body = s; c.size = size; c.extrude = extrude; c.align_x = align; c.align_y = "CENTER"; c.space_line = .95
    if "f" not in _font or _font["f"].name not in bpy.data.fonts: _font["f"] = bpy.data.fonts.load(str(S.ROOT / "assets/fonts/Inter-Black.otf"))
    c.font = _font["f"]; c.materials.append(material); o = link(bpy.data.objects.new("text", c), parent); o.location = loc; o.rotation_euler = rot; return o


def arc(R, r, a0, a1, material, parent=None, loc=(0, 0, 0)):
    """Piece of a ring in the x-z plane, facing the camera."""
    import bmesh
    bm = bmesh.new(); N, K = 24, 8; rows = []
    for j in range(N + 1):
        a = a0 + (a1 - a0) * j / N; rows.append([bm.verts.new(((R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a))) for b in (k * math.tau / K for k in range(K))])
    for j in range(N):
        for k in range(K): bm.faces.new((rows[j][k], rows[j + 1][k], rows[j + 1][(k + 1) % K], rows[j][(k + 1) % K]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1]); o = mesh_ob(bm, material, parent, loc)
    for a in (a0, a1): ball(r, material, o, (R * math.cos(a), 0, R * math.sin(a)), seg=8)
    return o


# ---------------------------------------------------------------- people
def fig(who="you", at=(0, 0, 0), turn=0.0, size=1.0):
    """A figure by name. Parts to pose: root, body, head, armL, armR, legL, legR, brows (function: + angry, - worried), mouth (function: width, height)."""
    L = {"you": dict(shirt="orange", trousers="navy", hair=(.10, .05, .03)), "dad": dict(shirt="teal", trousers="navy", hair=(.05, .03, .03)), "sister": dict(shirt="yellow", trousers="purple", hair=(.45, .22, .06)),
         "grandma": dict(shirt="purple", trousers="purple", hair=(.78, .78, .82)), "grandpa": dict(shirt="green", trousers=(.30, .22, .15), hair=(.82, .82, .84)), "kevin": dict(shirt="red", trousers="sand", hair=(.80, .58, .18)),
         "clerk": dict(shirt="white", trousers="black", hair=(.02, .02, .025), skin=(.36, .18, .10)), "colin": dict(shirt="yellow", trousers="blue", hair=(.30, .08, .03)), "tech": dict(shirt="navy", trousers="navy", hair=(.16, .08, .04), skin=(.62, .36, .20)),
         "ping": dict(shirt="red", trousers="black", hair=(.62, .42, .14)), "sock": dict(shirt="teal", trousers="grey", hair=(.05, .03, .03), skin=(.52, .29, .16)), "ref": dict(shirt="black", trousers="black", hair=(.10, .05, .03)),
         "redman": dict(shirt="red", trousers="red", hair=(.10, .05, .03)), "amberman": dict(shirt="yellow", trousers="yellow", hair=(.45, .22, .06), skin=(.36, .18, .10)), "greenman": dict(shirt="green", trousers="green", hair=(.62, .42, .14)),
         "a": dict(shirt="blue", trousers="white", hair=(.02, .02, .025), skin=(.62, .36, .20)), "b": dict(shirt="pink", trousers="navy", hair=(.62, .42, .14)), "c": dict(shirt="white", trousers="red", hair=(.10, .05, .03), skin=(.80, .50, .32))}[who]
    d = person(**L); d["root"].location = at; d["root"].rotation_euler = (0, 0, turn); d["root"].scale = (size,) * 3; h = d["head"]; b = d["body"]; d["who"] = who; d["size"] = size
    black = mat("black", .5); hair = mat(L["hair"], .8); skin = mat(L.get("skin", "skin"), .6)
    d["eyes"] = [o for o in d["objs"] if o.parent == h and o.data.materials[0].name.split(".")[0] == "black" and o.location.y < -.15]
    ball(.026, skin, h, (0, -.205, -.022), seg=12)
    brow = [box((.060, .016, .017), hair if who not in ("grandma", "grandpa") else mat((.55, .55, .58), .8), h, (s * .064, -.196, .072), .006) for s in (-1, 1)]
    mouth = ball(1, mat((.22, .03, .04), .7), h, (0, -.186, -.075), scale=(1, 1, 1), seg=14)
    def brows(x, up=0.0):
        for o, s in zip(brow, (-1, 1)): o.rotation_euler = (0, -s * x * .5, 0); o.location.z = .072 + up * .03 - .008 * abs(x)
    def say(w=.030, z=.007): mouth.scale = (w, .012, z)
    d["brows"], d["mouth"] = brows, say; brows(0); say()
    if who == "grandma":
        ball(.085, hair, h, (0, .05, .205), seg=16); cyl(.19, .30, mat("purple", .7), d["root"], (0, 0, .24), seg=28, r2=.12)
        for s in (-1, 1):
            g = mesh_ob(torus(.046, .008), mat("yellow", .3), h, (s * .062, -.205, .012)); g.rotation_euler = (PI / 2, 0, 0)
        for k in range(7): a = PI + (k - 3) * .34; ball(.017, mat("white", .2), b, (.115 * math.sin(a), .105 * math.cos(a) - .005, .29), seg=10)
    if who == "grandpa":
        for s in (-1, 1): capsule(.024, .05, mat((.9, .9, .92), .9), h, (s * .034, -.205, -.048), 10).rotation_euler = (0, s * 1.2, 0)
        cyl(.20, .07, mat((.35, .27, .18), .9), h, (0, .02, .145), seg=28, r2=.15); ball(.13, mat((.35, .27, .18), .9), h, (0, -.12, .125), scale=(1, .9, .16), seg=18)
    if who == "dad":
        for s in (-1, 1): capsule(.020, .04, mat((.05, .03, .03), .8), h, (s * .030, -.205, -.048), 10).rotation_euler = (0, s * 1.35, 0)
    if who == "sister":
        for s in (-1, 1): ball(.075, hair, h, (s * .19, .06, .10), seg=14)
    if who == "clerk": box((.17, .02, .20), mat("lime", .7), b, (0, -.112, .10), .01)
    if who in ("colin", "tech"):
        cap = mat("blue" if who == "colin" else "yellow", .6); ball(.203, cap, h, (0, .012, .055), scale=(1, .97, .82), seg=24); ball(.13, cap, h, (0, -.17, .09), scale=(1, .85, .14), seg=18)
    if who == "colin":
        for s in (-1, 1): box((.028, .02, .16), mat("blue", .7), b, (s * .06, -.108, .20), .005)
        box((.15, .02, .13), mat("blue", .7), b, (0, -.110, .075), .01)
    if who == "ref":
        for k in range(-1, 2): capsule(.137, .14, mat("white", .7), b, (0, 0, .14), 20, taper=.86, scale=(.12, .84, 1)).location.x = k * .075
    d["ph"] = random.Random(who + str(at)).uniform(0, 3); ACTORS.append(d); return d


def live(d, t):
    """Blink and breathe."""
    x = (t + d["ph"]) % 2.9; z = .12 if x < .11 else 1.0
    for e in d["eyes"]: e.scale = (1, 1, z)
    d["body"].scale = (1, 1, 1 + .012 * math.sin(t * 3.1 + d["ph"]))


def reach(d, l=None, r=None, lo=.05, ro=.05):
    """Arms forward: 0 = down, 1.5 = straight ahead, 3 = up. lo/ro = out to the side."""
    if l is not None: d["armL"].rotation_euler = (-l, lo, 0)
    if r is not None: d["armR"].rotation_euler = (-r, -ro, 0)


def run(d, t, f=2.6, amp=.9):
    """Legs only."""
    s = math.sin(t * f * math.tau); d["legL"].rotation_euler = (-amp * s, 0, 0); d["legR"].rotation_euler = (amp * s, 0, 0)


def flail(d, t, k=1.0):
    p = d["ph"]; d["armL"].rotation_euler = (osc(t, .9, .5 * k, p), 1.7 + osc(t, 1.1, .6 * k, p), 0); d["armR"].rotation_euler = (osc(t, .8, .5 * k, p + 1), -1.7 + osc(t, 1.0, .6 * k, p + 2), 0)
    d["legL"].rotation_euler = (osc(t, .9, .6 * k, p), 0, 0); d["legR"].rotation_euler = (osc(t, .9, .6 * k, p + 2.4), 0, 0)


def sit(d):
    d["legL"].rotation_euler = (-1.45, 0, 0); d["legR"].rotation_euler = (-1.45, 0, 0)


# ---------------------------------------------------------------- animals, all looking along -y
def hen(at=(0, 0, 0), turn=0.0, size=1.0, color="white"):
    root = empty(None, at); root.rotation_euler = (0, 0, turn); root.scale = (size,) * 3; w = mat(color, .8); d = {"root": root}; body = empty(root, (0, 0, .24)); d["body"] = body
    ball(.155, w, body, (0, 0, 0), scale=(.88, 1.18, .95)); red = mat("red", .5); y = M("beak", .5)
    for k, a in enumerate((-.45, 0, .45)): o = capsule(.034, .12, w, body, (a * .11, .19, .115 - abs(a) * .04), 12, taper=.8, scale=(1, 1, 1)); o.rotation_euler = (-.75, a * .7, 0)
    neck = empty(body, (0, -.115, .06)); d["neck"] = neck; capsule(.070, .10, w, neck, (0, -.02, .06), 16, taper=.85).rotation_euler = (.25, 0, 0)
    h = empty(neck, (0, -.045, .165)); d["head"] = h; ball(.075, w, h, seg=18); b = cyl(.030, .075, y, h, (0, -.098, -.005), seg=12, r2=.003); b.rotation_euler = (PI / 2, 0, 0)
    for k, (yy, r) in enumerate(((-.035, .022), (.002, .028), (.038, .022))): ball(r, red, h, (0, yy, .080), scale=(.6, 1, 1.25), seg=10)
    ball(.020, red, h, (0, -.075, -.055), scale=(.8, .8, 1.4), seg=10); d["eyes"] = []
    for s in (-1, 1):
        ball(.021, mat("white", .3), h, (s * .057, -.040, .015), seg=10); d["eyes"].append(ball(.014, mat("black", .1), h, (s * .068, -.050, .016), seg=8))
        wing = empty(body, (s * .125, -.03, .05)); d["wing" + "LR"[s > 0]] = wing; ball(.105, w, wing, (s * .012, .045, -.045), scale=(.28, 1.15, .75), seg=16)
        leg = empty(root, (s * .055, .01, .13)); d["leg" + "LR"[s > 0]] = leg; cyl(.011, .12, y, leg, (0, 0, -.06), seg=8)
        for a in (-.5, 0, .5): capsule(.009, .045, y, leg, (math.sin(a) * .03, -math.cos(a) * .03, -.122), 6).rotation_euler = (PI / 2, 0, a)
    return d


def cluck(d, t, k=1.0, ph=0.0):
    """Little jerks of the head, the way hens look at things."""
    q = (t * 1.6 + ph) % 1; j = math.floor(t * 1.6 + ph); r = random.Random(j); p = random.Random(j - 1); x = smooth(q, 0, .16); g = lambda o: o.uniform(-1, 1)
    d["head"].rotation_euler = (0, lerp(g(p), g(r), x) * .22 * k, lerp(g(random.Random(j + 98)), g(random.Random(j + 99)), x) * .6 * k)


def trot(d, t, f=3.5):
    s = math.sin(t * f * math.tau); d["legL"].rotation_euler = (.7 * s, 0, 0); d["legR"].rotation_euler = (-.7 * s, 0, 0); d["neck"].location.y = -.115 + .035 * math.sin(2 * t * f * math.tau); d["body"].location.z = .24 + .012 * abs(s)


def signal(parent=None, loc=(0, 0, 0), size=1.0, color="teal"):
    """Three arcs, the sign for a good connection. show(n) lights the first n."""
    e = empty(parent, loc); e.scale = (size,) * 3; m = mat(color, .4, emit=1.2); arcs = [arc(.13 + .10 * k, .024, PI * .25, PI * .75, m, e) for k in range(3)]
    def show(t, on=True):
        for k, o in enumerate(arcs):
            x = (t * 1.5 - k * .22) % 1 if on else 0; q = pop(min(1, x * 5)) if on else 0; o.scale = (max(.001, q),) * 3
    return e, show


def quad(kind, at=(0, 0, 0), turn=0.0, size=1.0):
    """Cat, dog or fox: the same simple body with other ears, snout and tail."""
    K = {"cat": ((.30, .30, .34), (.9, .9, .9)), "dog": (C["dog"], (.80, .62, .42)), "fox": (C["fox"], (.94, .92, .88))}[kind]; m, l = mat(K[0], .85), mat(K[1], .85); k = mat("black", .3)
    root = empty(None, at); root.rotation_euler = (0, 0, turn); root.scale = (size,) * 3; d = {"root": root}; body = empty(root, (0, 0, .27)); d["body"] = body
    o = capsule(.105, .24, m, body, (0, 0, 0), 20); o.rotation_euler = (PI / 2, 0, 0); ball(.095, l, body, (0, -.10, -.035), scale=(.8, 1, .9), seg=16)
    h = empty(body, (0, -.22, .13)); d["head"] = h; ball(.125, m, h, scale=(1.08, .95, .92)); sn = {"cat": .055, "dog": .11, "fox": .13}[kind]
    if kind == "fox": c = cyl(.072, .15, l, h, (0, -.15, -.035), seg=18, r2=.018); c.rotation_euler = (PI / 2, 0, 0); ball(.022, k, h, (0, -.225, -.033), seg=10)
    else: ball(.062, l, h, (0, -.10, -.035), scale=(1.1, .8 + sn * 4, .8), seg=16); ball(.020, k if kind == "dog" else mat("pink", .5), h, (0, -.115 - sn * .52, -.012), scale=(1.2, .8, .8), seg=10)
    d["eyes"] = []
    for s in (-1, 1):
        ball(.030, mat("white", .3), h, (s * .052, -.098, .030), seg=12); d["eyes"].append(ball(.018, k, h, (s * .054, -.122, .032), seg=10))
        if kind == "dog": e = ball(.06, mat((.28, .14, .06), .9), h, (s * .125, .01, .01), scale=(.4, .8, 1.5), seg=14); e.rotation_euler = (0, s * -.25, 0)
        else: e = cyl(.050, .11, m, h, (s * .072, .0, .125), seg=4 if kind == "cat" else 12, r2=.004); e.rotation_euler = (0, s * .22, PI / 4)
    if kind == "cat":
        for s in (-1, 1):
            for z in (-.02, .015): S.tube((s * .04, -.125, -.03 + z), (s * .15, -.11, -.03 + 2 * z), .0035, mat("white"), h)
    d["legs"] = []
    for y, s in ((-.14, -1), (-.14, 1), (.14, -1), (.14, 1)):
        g = empty(body, (s * .062, y, -.04)); capsule(.034, .15, m, g, (0, 0, -.10), 12); ball(.040, l if kind != "fox" else k, g, (0, -.012, -.195), scale=(.95, 1.25, .75), seg=12); d["legs"].append(g)
    t = empty(body, (0, .20, .05)); d["tail"] = t
    if kind == "fox": ball(.075, m, t, (0, .13, .04), scale=(.9, 2.0, .9), seg=16); ball(.052, l, t, (0, .27, .06), scale=(.9, 1.3, .9), seg=14)
    else: capsule(.022, .20 if kind == "cat" else .10, m, t, (0, .03, .11 if kind == "cat" else .06), 10).rotation_euler = (-.35, 0, 0)
    return d


def gallop(d, t, f=1.6, amp=.7):
    for k, g in enumerate(d["legs"]): g.rotation_euler = (amp * math.sin(t * f * math.tau + (0, 2.6, 3.1, .5)[k]), 0, 0)
    d["tail"].rotation_euler = (0, 0, .5 * math.sin(t * 9))


# ---------------------------------------------------------------- things
def gravity_ball(parent=None, loc=(0, 0, 0), r=.24):
    """What gravity looks like in a shop: a very heavy black ball with a label."""
    e = empty(parent, loc); ball(r, M("gravity", .18, spec=.9), e, seg=40); ring = mesh_ob(torus(r * 1.22, r * .05), mat("purple", .3, emit=.5), e); ring.rotation_euler = (.35, .25, 0)
    lab = empty(e, (0, -r * .985, 0)); box((r * 1.36, .012, r * .46), mat("white", .8), lab, (0, -.012, 0), .004); text("GRAVITY", r * .27, mat("black"), lab, (0, -.022, 0)); return e, ring


def laptop(parent=None, loc=(0, 0, 0), turn=0.0, screen=(.35, .75, 1.0), size=1.0):
    """Open side towards +y (towards the one who uses it, who looks along -y ... so turn it to taste)."""
    e = empty(parent, loc); e.rotation_euler = (0, 0, turn); e.scale = (size,) * 3; g = M("steel", .4); box((.34, .23, .018), g, e, (0, 0, .009), .006); box((.29, .12, .004), mat("black", .6), e, (0, .02, .02))
    lid = empty(e, (0, -.115, .018)); lid.rotation_euler = (.28, 0, 0); box((.34, .014, .23), g, lid, (0, 0, .115), .006); box((.31, .004, .20), mat(screen, .5, emit=.8), lid, (0, .0095, .115)); ball(.018, mat("white", .3), lid, (0, -.008, .115), scale=(1, .3, 1), seg=12); return e


def car(color="red", at=(0, 0, 0), turn=0.0, size=1.0):
    """Small car, long side along x, 1.9 m long at size 1."""
    e = empty(None, at); e.rotation_euler = (0, 0, turn); e.scale = (size,) * 3; m = mat(color, .3, spec=.7); box((1.9, .82, .40), m, e, (0, 0, .38), .13, 4); box((1.05, .74, .38), m, e, (.06, 0, .72), .14, 4)
    g = mat((.10, .16, .24), .15, spec=.8); box((.80, .76, .22), g, e, (.06, 0, .74), .05); box((1.07, .58, .22), g, e, (.06, 0, .74), .05)
    for x in (-.58, .58):
        for y in (-.38, .38): w = cyl(.19, .14, mat("black", .8), e, (x, y, .19), seg=22); w.rotation_euler = (PI / 2, 0, 0); w = cyl(.09, .15, M("steel", .4), e, (x, y, .19), seg=16); w.rotation_euler = (PI / 2, 0, 0)
    for y in (-.26, .26): ball(.07, mat((1, .95, .7), .3, emit=.5), e, (-.94, y, .42), scale=(.4, 1, 1), seg=12)
    return e


def tree(at=(0, 0, 0), size=1.0, parent=None, color=(.10, .42, .08)):
    e = empty(parent, at); e.scale = (size,) * 3; capsule(.09, .75, mat("wood", .9), e, (0, 0, .38), 12); m = mat(color, .95)
    for x, y, z, r in ((0, 0, 1.25, .52), (-.32, .05, 1.02, .36), (.34, -.04, 1.0, .38), (.08, -.1, 1.62, .34)): ball(r, m, e, (x, y, z), scale=(1, 1, .9), seg=20)
    return e


def house(at=(0, 0, 0), wall="white", roof="red", size=1.0, parent=None):
    """Front towards -y, 2.6 m wide, 3 m high at size 1."""
    e = empty(parent, at); e.scale = (size,) * 3; box((2.6, 2.0, 1.7), mat(wall, .85), e, (0, 0, .85), .03); import bmesh
    bm = bmesh.new(); p = [bm.verts.new(v) for v in ((-1.3, -.98, 1.68), (1.3, -.98, 1.68), (0, -.98, 2.72), (-1.3, .98, 1.68), (1.3, .98, 1.68), (0, .98, 2.72))]
    for f in ((0, 1, 2), (4, 3, 5), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)): bm.faces.new([p[i] for i in f])
    mesh_ob(bm, mat(wall, .85), e, smooth_=False)
    for s in (-1, 1): r = box((1.80, 2.4, .13), mat(roof, .8), e, (s * .72, 0, 2.17), .03); r.rotation_euler = (0, s * .675, 0)
    box((.30, .30, .8), mat((.45, .16, .10), .9), e, (.72, .2, 2.55), .02); box((.52, .06, 1.02), mat("teal", .6), e, (0, -1.0, .52), .02); ball(.035, mat("yellow", .3), e, (.17, -1.05, .52), seg=10)
    wins = []
    for x in (-.82, .82): box((.60, .05, .60), mat("white", .6), e, (x, -1.0, .98), .02); w = box((.48, .06, .48), mat((.25, .48, .70), .2), e, (x, -1.01, .98)); box((.03, .08, .5), mat("white"), e, (x, -1.01, .98)); box((.5, .08, .03), mat("white"), e, (x, -1.01, .98)); wins.append(w)
    return e, wins


def lamp_post(at=(0, 0, 0), h=2.6):
    e = empty(None, at); cyl(.045, h, mat((.06, .14, .12), .5), e, (0, 0, h / 2), seg=14); cyl(.11, .22, mat((.06, .14, .12), .5), e, (0, 0, .11), seg=16, r2=.06); ball(.15, mat((1, .88, .55), .4, emit=.7), e, (0, 0, h + .1), seg=18); cyl(.17, .06, mat((.06, .14, .12), .5), e, (0, 0, h + .24), seg=18, r2=.05); return e


def fence(x0, x1, y, h=.8, color="white", parent=None):
    n = int((x1 - x0) / .22)
    for i in range(n): box((.13, .05, h), mat(color, .8), parent, (x0 + .22 * i + .1, y, h / 2), .02)
    for z in (.25, .75): box((x1 - x0, .04, .07), mat(color, .8), parent, ((x0 + x1) / 2, y + .04, h * z), .01)


def football(parent=None, loc=(0, 0, 0), r=.14):
    e = empty(parent, loc); ball(r, mat("white", .4), e, seg=28); g = (1 + 5 ** .5) / 2
    for v in [(0, a, b * g) for a in (-1, 1) for b in (-1, 1)] + [(a, b * g, 0) for a in (-1, 1) for b in (-1, 1)] + [(b * g, 0, a) for a in (-1, 1) for b in (-1, 1)]:
        n = Vector(v).normalized(); o = cyl(r * .36, r * .08, mat("black", .5), e, tuple(n * r * .965), seg=5); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = n.to_track_quat("Z", "Y")
    return e


def cheese(parent=None, loc=(0, 0, 0), size=1.0, eyes=False):
    """A wedge, thick end towards the camera (-y)."""
    import bmesh
    e = empty(parent, loc); e.scale = (size,) * 3; bm = bmesh.new(); p = [bm.verts.new(v) for v in ((-.5, -.3, 0), (.5, -.3, 0), (0, .8, 0), (-.5, -.3, .62), (.5, -.3, .62), (0, .8, .62))]
    for f in ((2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)): bm.faces.new([p[i] for i in f])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.03, segments=3, affect="EDGES"); mesh_ob(bm, M("cheese", .5), e, smooth_=False); dk = mat((.80, .44, .03), .7); out = []
    for x, z, r in ((-.30, .16, .07), (.10, .10, .05), (.36, .20, .06), (-.02, .50, .045), (.38, .52, .035)): ball(r, dk, e, (x, -.300, z), scale=(1, .18, 1), seg=16)
    for s in (-1, 1): ball(.095, mat("white", .3) if eyes else dk, e, (s * .17, -.300, .36), scale=(1, .35 if eyes else .18, 1), seg=18)
    if eyes: out = [ball(.045, mat("black", .1), e, (s * .17, -.335, .36), scale=(1, .4, 1), seg=14) for s in (-1, 1)]
    return e, out


def broccoli(at, size=1.0):
    e = empty(None, at); e.scale = (size,) * 3; capsule(.16, .5, mat((.45, .66, .25), .8), e, (0, 0, .3), 14); rng = random.Random(4); m = mat((.09, .34, .07), .95)
    for i in range(16): a = i * 2.4; r = .42 * math.sqrt((i + .5) / 16); ball(.20, m, e, (r * math.cos(a), r * math.sin(a), .82 + .22 * (1 - r) + rng.uniform(-.04, .04)), seg=12)
    return e


def milk(at, size=1.0, turn=0.0):
    e = empty(None, at); e.scale = (size,) * 3; e.rotation_euler = (0, 0, turn); w = mat("white", .6); box((.8, .8, 1.7), w, e, (0, 0, .85), .02); box((.82, .82, .5), mat("blue", .6), e, (0, 0, .5), .02)
    for s in (-1, 1): r = box((.8, .56, .04), w, e, (0, s * .2, 1.87), .01); r.rotation_euler = (-s * .78, 0, 0)
    box((.8, .05, .22), w, e, (0, 0, 2.14), .01); text("MILK", .27, mat("white"), e, (0, -.418, .5)); return e


def jar(at, color=(.65, .03, .06), size=1.0, name="JAM"):
    e = empty(None, at); e.scale = (size,) * 3; cyl(.36, .85, mat(color, .15, spec=.8), e, (0, 0, .43), seg=32, bevel=.05); cyl(.34, .16, mat("yellow", .5), e, (0, 0, .93), seg=32, bevel=.03); box((.44, .05, .32), mat("white", .7), e, (0, -.345, .42), .01); text(name, .13, mat("black"), e, (0, -.375, .42)); return e


def table(at=(0, 0, 0), w=1.3, d=.7, h=.46, color="wood"):
    e = empty(None, at); m = mat(color, .6); box((w, d, .05), m, e, (0, 0, h), .015)
    for x in (-1, 1):
        for y in (-1, 1): cyl(.03, h, m, e, (x * (w / 2 - .07), y * (d / 2 - .07), h / 2), seg=12)
    return e


def bowl(parent, loc, r=.15, color="white"):
    e = empty(parent, loc); cyl(r * .45, r * .55, mat(color, .3), e, (0, 0, r * .28), seg=32, r2=r); t = mesh_ob(torus(r, r * .06), mat(color, .3), e, (0, 0, r * .55)); return e


def soup_blob(r=.16):
    """Orange soup that has left its bowl: a few soft balls that wobble around each other, with two pieces of carrot."""
    e = empty(); m = M("soup", .15, spec=.9); parts = [ball(r * k, m, e, seg=26) for k in (1, .62, .5, .34, .2, .15)]; bits = [cyl(r * .2, r * .1, M("beak", .6), e, seg=12) for _ in range(2)]
    def wob(t):
        parts[0].scale = (1 + osc(t, 1.1, .13), 1 + osc(t, .9, .1, 1), 1 + osc(t, 1.1, .13, PI))
        for k, o in enumerate(parts[1:]): a = t * (.9 + .2 * k) + k * 1.9; q = r * (.78 + .12 * k + .12 * math.sin(t * 2 + k)); o.location = (q * math.cos(a), q * .5 * math.sin(a), q * math.sin(a * .8 + k))
        for k, o in enumerate(bits): a = t * 1.2 + k * 3; o.location = (r * .85 * math.cos(a), -r * .75, r * .5 * math.sin(a)); o.rotation_euler = (1.3, a, 0)
    return e, wob


def sofa(at=(0, 0, 0), color="rose", w=1.9):
    e = empty(None, at); m = M(color, .9); box((w, .75, .26), m, e, (0, 0, .20), .06); box((w, .24, .62), m, e, (0, .30, .46), .08)
    for s in (-1, 1): box((.22, .78, .46), m, e, (s * (w / 2), 0, .30), .08)
    return e


def no_shadow(o):
    """Lets the light through (a ceiling)."""
    o.visible_shadow = False; m = o.data.materials[0].copy(); S.sset(m, shadow_method="NONE"); o.data.materials[0] = m; return o


def coop(at):
    """The hens' house, front towards -y."""
    import bmesh
    e = empty(None, at); box((1.7, 1.1, 1.05), mat("red", .8), e, (0, 0, .60), .03); bm = bmesh.new(); p = [bm.verts.new(v) for v in ((-.85, -.54, 1.1), (.85, -.54, 1.1), (0, -.54, 1.70), (-.85, .54, 1.1), (.85, .54, 1.1), (0, .54, 1.70))]
    for f in ((0, 1, 2), (4, 3, 5), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)): bm.faces.new([p[i] for i in f])
    mesh_ob(bm, mat("red", .8), e, smooth_=False)
    for s in (-1, 1): r = box((1.22, 1.4, .10), mat("white", .8), e, (s * .47, 0, 1.44), .02); r.rotation_euler = (0, s * .615, 0)
    box((.62, .05, .66), mat("black", .9), e, (0, -.55, .42), .02); return e


# ---------------------------------------------------------------- places
def room(wall="mint", floor="floor", w=7, d=2.2, h=4.2, window=None, lamp=False, pictures=()):
    """Floor and back wall (inside at y = d), with skirting, floor boards, a window at x = window and pictures [(x, z, colour)]."""
    f = M(floor, .55); box((w + 4, d + 8, .2), f, None, (0, d / 2 - 4, -.1)); line = mat(tuple(c * .72 for c in C.get(floor, (.5, .3, .2))), .7)
    for i in range(int(w / .42) + 6): box((.012, d + 8, .004), line, None, (-w / 2 - 1 + .42 * i, d / 2 - 4, .001))
    m = M(wall, .9); box((w + 4, .2, h), m, None, (0, d + .1, h / 2)); box((w + 4, .05, .16), mat("white", .6), None, (0, d - .02, .08), .012)
    if window is not None:
        box((1.12, .06, 1.22), mat("white", .5), None, (window, d - .01, 1.55), .02); box((.96, .07, 1.06), mat((.35, .66, .95), .5, emit=.30), None, (window, d - .015, 1.55)); box((.04, .09, 1.06), mat("white", .5), None, (window, d - .02, 1.55)); box((.96, .09, .04), mat("white", .5), None, (window, d - .02, 1.55)); box((1.3, .2, .05), mat("white", .5), None, (window, d - .08, .92), .012)
        for s in (-1, 1): box((.26, .08, 1.5), M("rose", .9), None, (window + s * .66, d - .07, 1.52), .035)
    for x, z, c in pictures: box((.52, .05, .62), mat("wood", .6), None, (x, d - .02, z), .015); box((.42, .06, .52), mat("white", .8), None, (x, d - .022, z)); ball(.13, M(c, .8), None, (x, d - .05, z), scale=(1, .1, 1), seg=20)


def lawn(size=60, color="grass", tufts=350, spread=7, hills=True, avoid=.9):
    cyl(size, 1, M(color, .95), None, (0, 0, -.5), seg=80)
    if tufts: S.grass(tufts, spread, avoid=avoid)
    if hills:
        for c, loc, s in (((.16, .42, .09), (-17, 46, -3), (26, 14, 9)), ((.12, .35, .08), (19, 58, -4), (30, 16, 13))): ball(1, mat(c, .95), None, loc, scale=s, seg=40)


def street(y=1.6, n=5, x0=-7.0, gap=3.3, pave=True):
    """A row of coloured houses behind a pavement and a road along x."""
    cyl(70, 1, M("grass", .95), None, (0, 0, -.52), seg=60); box((60, 3.2, .04), M("road", .9), None, (0, -1.4, -.01)); box((60, 1.3, .12), M("pave", .9), None, (0, .85, .03), .02); hs = []
    for i in range(24): box((.7, .09, .01), mat("white", .8), None, (-14 + 1.3 * i, -1.4, .018))
    for i in range(n): hs.append(house((x0 + gap * i, y + 1.4, 0), ("white", "cream", "sky", "rose", "mint")[i % 5] if i % 5 == 0 else C[("white", "cream", "sky", "rose", "mint")[i % 5]], ("red", "navy", "wood", "purple", "teal")[i % 5]))
    return hs


def shop(shelves=True):
    """Behind the counter of the shop: shelves with coloured boxes. Counter top at z = .56, y from -.45 to .05."""
    room("cream", "pave", d=1.9); counter = empty(); box((2.7, .5, .52), mat("teal", .7), counter, (0, -.2, .26), .02); box((2.85, .62, .06), mat("wood", .5), counter, (0, -.2, .55), .015); goods = []; rng = random.Random(5)
    for z in (1.25, 1.75, 2.25):
        if shelves: box((5.2, .32, .05), mat("wood", .7), None, (0, 1.7, z), .01)
    if shelves:
        cs = ["red", "yellow", "blue", "orange", "purple", "teal", "pink", "white"]
        for z in (1.28, 1.78, 2.28):
            x = -2.4
            while x < 2.4:
                w, h = rng.uniform(.14, .28), rng.uniform(.2, .36); col = mat(rng.choice(cs), .6); g = empty(None, (x + w / 2, 1.66, z)); goods.append(g)
                if rng.random() < .35: cyl(w * .42, h, col, g, (0, 0, h / 2), seg=18, bevel=.01); cyl(w * .43, h * .3, mat("white"), g, (0, 0, h / 2), seg=18)
                else: box((w, .2, h), col, g, (0, 0, h / 2), .012); box((w * .7, .21, h * .28), mat("white"), g, (0, 0, h * .6), .004)
                x += w + rng.uniform(.03, .09)
    return counter, goods


# ---------------------------------------------------------------- shadows that have their own life
def INK(): return mat((.018, .014, .035), .95, spec=0.0)


def meshes(root): return [o for o in [root, *root.children_recursive] if o.type in ("MESH", "CURVE", "FONT") and o.data.materials]


def ink_of(root, ink=None):
    """Everything of a thing in one dark colour. Returns the thing."""
    for o in meshes(root):
        if not o.get("eye"): o.data.materials.clear(); o.data.materials.append(ink or INK())
    return root


def eye(parent, loc, r=.022):
    """A white eye that stays white; on_wall moves it in front of the flat body."""
    o = ball(r, mat("white", .3, emit=1.2), parent, loc, seg=12); o["eye"] = 1; return o


def shade_fig(who="you", at=(0, 0, 0), turn=0.0, size=1.0, ink=None):
    """A figure as a shadow: dark all over, only the eyes are white."""
    d = fig(who, at, turn, size); ink_of(d["root"], ink)
    for e in d["eyes"]: e.data.materials.clear(); e.data.materials.append(mat("white", .3, emit=1.2)); e.location.y = -.205; e.location.x *= 1.05
    return d


def nude_of_shadow(d):
    """A figure that has lost its shadow: its materials let the light through."""
    for o in meshes(d["root"]):
        m = o.data.materials[0]; n = m.name + " no shadow"
        if n not in bpy.data.materials: c = m.copy(); c.name = n; S.sset(c, shadow_method="NONE")
        o.data.materials[0] = bpy.data.materials[n]
    return d


def on_wall(root, y, x=0.0, size=1.0, turn=-PI / 2):
    """Presses a thing flat on a wall at depth y, seen from the side."""
    e = empty(None, (x, y, .03)); e.scale = (size, .012, size); root.parent = e; root.location = (0, 0, 0); root.rotation_euler = (0, 0, turn); ink_of(root); eyes_out(root); return e


def eyes_out(root):
    """The sideways distance of the eyes times 12, because the body is pressed flat."""
    for o in root.children_recursive:
        if o.get("eye"): k = 1 if abs(o.location.y) > abs(o.location.x) and o["eye"] == 2 else 0; o.location[k] *= 14


def duck(at=(0, 0, 0), turn=0.0, size=1.0):
    """All black, with a flat bill. Looks along -y, poses like the hen."""
    root = empty(None, at); root.rotation_euler = (0, 0, turn); root.scale = (size,) * 3; k = INK(); d = {"root": root}; body = empty(root, (0, 0, .22)); d["body"] = body
    ball(.15, k, body, scale=(.85, 1.35, .85)); t = cyl(.075, .17, k, body, (0, .22, .07), seg=14, r2=.01); t.rotation_euler = (-1.0, 0, 0); neck = empty(body, (0, -.13, .06)); d["neck"] = neck; capsule(.050, .17, k, neck, (0, -.02, .09), 14); h = empty(neck, (0, -.04, .22)); d["head"] = h; ball(.085, k, h, seg=20)
    ball(.055, k, h, (0, -.115, -.015), scale=(1, 1.35, .22), seg=16); d["bill"] = empty(h, (0, -.06, -.035)); ball(.050, k, d["bill"], (0, -.055, 0), scale=(1, 1.35, .20), seg=16)
    for s in (-1, 1): eye(h, (s * .070, -.040, .025), .018); leg = empty(root, (s * .05, 0, .12)); d["leg" + "LR"[s > 0]] = leg; cyl(.013, .12, k, leg, (0, 0, -.05), seg=8); ball(.05, k, leg, (0, -.03, -.11), scale=(.9, 1.4, .2), seg=12)
    return d


def giraffe():
    """About 3.1 m high, looks along -y."""
    root = empty(); k = INK(); d = {"root": root, "legs": []}
    for y in (-.30, -.20, .28, .38): g = empty(root, (0, y, 1.15)); capsule(.050, .95, k, g, (0, 0, -.55), 12); d["legs"].append(g)
    o = ball(.30, k, root, (0, .04, 1.32), scale=(.7, 1.6, .85)); o.rotation_euler = (-.22, 0, 0); n = empty(root, (0, -.32, 1.45)); d["neck"] = n; c = capsule(.090, 1.25, k, n, (0, -.17, .62), 16, taper=.7); c.rotation_euler = (.26, 0, 0); h = empty(n, (0, -.36, 1.32)); d["head"] = h
    ball(.115, k, h, scale=(.8, 1.15, .85)); ball(.080, k, h, (0, -.15, -.05), scale=(.85, 1.5, .8))
    for s in (-1, 1): eye(h, (s * .075, -.05, .03), .026); capsule(.016, .10, k, h, (s * .03, .03 + s * .02, .14), 8); ball(.022, k, h, (s * .03, .03 + s * .02, .21), seg=8); ball(.04, k, h, (s * .06, .10, .07), scale=(.6, 1.7, .6), seg=10)
    t = empty(root, (0, .50, 1.38)); d["tail"] = t; capsule(.018, .5, k, t, (0, .06, -.25), 8); ball(.045, k, t, (0, .08, -.55), scale=(.8, .8, 1.6), seg=10); return d
