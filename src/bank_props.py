"""Things and rooms of the bank story, all modelled here from simple shapes. Real scale in metres."""
import math, random
import numpy as np
from mathutils import Vector
from bank_kit import *

INK = "#15161a"; PAPER = "#d9d4c6"; SERIF, SERIFB, SANS, BLACK, HANDW = "CrimsonText-Regular.ttf", "CrimsonText-SemiBold.ttf", "Inter-SemiBold.otf", "Inter-Black.otf", "Caveat-Variable.ttf"
def ink(c=INK): return mat(c, .9)
def paper(c=PAPER): return mat(c, .85, bump=.05, scale=900)
def rr(w, h, r, n=8):
    p = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): p += [(cx + r * math.cos(math.radians(a + 90 * i / n)), cy + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return p
def plate(w, h, t, r, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bev=.0003):
    q = rr(w, h, r); n = len(q); o = mesh("plate", [(x, y, 0) for x, y in q] + [(x, y, t) for x, y in q], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, smooth=False, parent=parent); o.location, o.rotation_euler = loc, rot; return bevel(o, bev) if bev else o

SMALL = ["The Bank may at any time and without notice change the rate, the fees, the limit and the weather.", "The Client agrees to everything above, everything below and everything on the back of this page.", "A fee applies for late payment, early payment, and for payment.", "Interest is charged on the amount owed, on the interest, and on the interest on the interest.", "Silence of the Client counts as consent. So does breathing.", "All disputes are settled in the city where the Bank has more lawyers.",
         "The Bank may cancel this agreement for any reason, or for no reason.", "By opening the envelope the Client confirms having read all of this."]
def para(y, w, size, n, seed=0):
    r = random.Random(seed); s = " ".join(r.sample(SMALL, min(n, len(SMALL)))); return s

def contract(parent=None, w=.21, h=.297, title="CREDIT CARD AGREEMENT", rows=None, signed=0, small=True, seed=1, curl=.0):
    """One page. rows = [(left, right, colour)] in the middle. signed: 1 the client, 2 the bank too. Returns the empty and the parts by name."""
    e = empty(parent=parent); d = {"root": e}; d["sheet"] = sheet(w, h, paper(), parent=e, curl=curl); z = .0012; k = w / .21
    d["title"] = text(title, .0105 * k, ink(), (0, h * .44, z), parent=e, f=SERIFB); text("No. 0000-08", .005 * k, ink("#5a1712"), (w * .33, h * .405, z), parent=e, f=SANS)
    if small:
        for j, (y0, sz, n, wd) in enumerate(((.395, .0036, 5, .88), (.05 if rows else .2, .0036, 7, .88), (-.13, .0036, 6, .88))):
            if rows and j == 1: continue
            t = text(para(0, 0, 0, n, seed + j), sz * k, ink("#2b2c31"), (-w * .43, h * y0, z), parent=e, f=SERIF, align="LEFT", width=w * wd); t.data.align_y = "TOP"
    if rows:
        for i, (a, b, c) in enumerate(rows):
            y = h * (.215 - .085 * i); box(w * .88, .0004, .0002, ink("#8a8578"), (0, y - h * .037, z), parent=e, bev=0); text(a, .0088 * k, ink(), (-w * .42, y, z), parent=e, f=SANS, align="LEFT"); d[f"row{i}"] = text(b, .0125 * k, ink(c), (w * .42, y, z), parent=e, f=BLACK, align="RIGHT")
    for x, lab in ((-w * .24, "The Client"), (w * .24, "The Bank")): box(w * .36, .0005, .0002, ink(), (x, -h * .39, z), parent=e, bev=0); text(lab, .0058 * k, ink(), (x, -h * .42, z), parent=e, f=SERIF)
    if signed >= 1: d["sig1"] = scribble(e, (-w * .24, -h * .365, z), .055 * k, "#12236b", 3)
    if signed >= 2: d["sig2"] = scribble(e, (w * .22, -h * .365, z), .055 * k, "#12236b", 8); d["seal"] = seal(e, (w * .27, -h * .34, z + .0002), .019 * k)
    return d

def scribble(parent, loc, w, c, seed, r=.00045, part=1.0):
    q = random.Random(seed); n = 90; pts = []; ph = q.random() * 6; f1, f2 = q.uniform(5, 7), q.uniform(2, 3.5)
    for i in range(int(n * part)):
        t = i / n; pts.append(((t - .5) * w + math.sin(t * 40 + ph) * w * .035, (math.sin(t * f1 * 6.283 + ph) * .16 * (1 - t * .7) + math.sin(t * f2 * 6.28) * .07) * w, 0))
    o = tube(pts or [(0, 0, 0), (0, 0, 0)], r, ink(c), parent, 1); o.location = loc; return o
def seal(parent, loc, r, c="#1d3f9e", word="BANK"):
    e = empty(loc, (0, 0, math.radians(-14)), parent); m = ink(c)
    for a, t in ((1, .0007), (.72, .0004)): tube([(a * r * math.cos(i * .1309), a * r * math.sin(i * .1309), 0) for i in range(49)], t * r / .019, m, e, 1)
    text(word, r * .52, m, parent=e, f=BLACK); [text("*", r * .3, m, (r * .86 * math.cos(a), r * .86 * math.sin(a) - r * .05, 0), parent=e, f=BLACK) for a in np.linspace(0, 6.283, 13)[:-1]]; return e

def card(parent=None, kind="CREDIT", c="#24508f", c2="#e0b659"):
    """A made-up card: no name, no number, no network."""
    e = empty(parent=parent); w, h = .0856, .054; plate(w, h, .0008, .0032, mat(c, .32, coat=.6, bump=.03, scale=1500), (0, 0, 0), parent=e); g = mat(c2, .25, metal=1); plate(.0115, .009, .0002, .0012, g, (-.026, .004, .0008), parent=e, bev=0); [box(.0003, .009, .0001, ink("#3a2c10"), (-.026 + x, .004, .0011), parent=e, bev=0) for x in (-.002, .002)]
    text("THE BANK", .0062, g, (-.037, .019, .0009), parent=e, f=BLACK, align="LEFT"); text(kind, .0095, g, (.037, -.018, .0009), parent=e, f=BLACK, align="RIGHT"); text("....  ....  ....  ....", .011, g, (-.036, -.0065, .0009), parent=e, f=BLACK, align="LEFT"); return e

def envelope(parent=None, w=.22, h=.11, stamp="", c="#cfc8b4", face="THE BANK"):
    e = empty(parent=parent); m = mat(c, .85, bump=.08, scale=500); plate(w, h, .003, .002, m, parent=e); z = .0033; text(face, .012, ink("#23314f"), (-w * .44, h * .32, z), parent=e, f=BLACK, align="LEFT")
    [box(w * a, .0014, .0002, ink("#4a4a4a"), (w * .1 + w * a / 2, -h * .02 - i * .014, z), parent=e, bev=0) for i, a in enumerate((.3, .24, .28))]; plate(.024, .028, .0003, .001, mat("#7d2320", .7), (w * .41, h * .29, z), parent=e, bev=0)
    if stamp: s = empty((-.03, -.012, z + .0003), (0, 0, .16), e); m2 = ink("#b3120d"); [box(a, b, .0002, m2, (x, y, 0), parent=s, bev=0) for a, b, x, y in ((.118, .0022, 0, .016), (.118, .0022, 0, -.016), (.0022, .034, -.058, 0), (.0022, .034, .058, 0))]; text(stamp, .0205, m2, parent=s, f=BLACK)
    return e

def cash(parent=None, seed=0):
    """A bundle of 100 made-up notes of 5,000 rubles."""
    e = empty(parent=parent); w, h, t = .156, .066, .016; q = random.Random(seed); 
    for i in range(7): box(w - q.uniform(0, .002), h - q.uniform(0, .002), t / 7 * .86, mat("#c08a72" if i % 2 else "#a86f5a", .85), (q.uniform(-.001, .001), q.uniform(-.001, .001), (i + .5) * t / 7), parent=e, bev=0)
    z = t + .0002; d = ink("#5e2416"); [box(a, b, .0001, d, (x, y, z), parent=e, bev=0) for a, b, x, y in ((w * .94, .001, 0, h * .43), (w * .94, .001, 0, -h * .43), (.001, h * .86, w * .47, 0), (.001, h * .86, -w * .47, 0))]
    [text("5000", .0125, d, (x * w * .37, y * h * .27, z), parent=e, f=BLACK) for x, y in ((-1, 1), (.15, -1))]; o = cyl(.021, .0002, ink("#8c4a38"), (0, 0, z), parent=e, bev=0); o.scale = (.85, 1, 1); box(.03, h + .002, t + .002, mat("#c9b98f", .8), (0.045, 0, t / 2), parent=e, bev=0); return e

def mug(parent=None, loc=(0, 0, 0), c="#23262c"):
    e = empty(loc, parent=parent); m = mat(c, .3, coat=.4); lathe([(0, .002), (.036, .002), (.040, .006), (.041, .095), (.0385, .097), (.036, .09), (.035, .012), (0, .010)], m, parent=e); cyl(.035, .001, mat("#1b0d06", .08), (0, 0, .08), parent=e, bev=0); tube([(.040 + .028 * math.sin(a), 0, .05 + .028 * math.cos(a)) for a in np.linspace(.15, 3.0, 14)], .005, m, e); return e

def lamp(parent=None, loc=(0, 0, 0), at=(0, -.2, 0), power=14, c="#ffb46b", col_="#1f3a2e"):
    """A desk lamp that really lights the desk."""
    e = empty(loc, parent=parent); m = mat(col_, .3, metal=.3, coat=.5); cyl(.075, .018, m, (0, 0, .009), parent=e); tube([(0, 0, .01), (0, .03, .2), (at[0] * .35, at[1] * .35 + .02, .40)], .007, mat("#8c8c8c", .3, 1), e); h = empty((at[0] * .45, at[1] * .45, .40), parent=e); d = (Vector(at) - Vector((at[0] * .45, at[1] * .45, .40))).to_track_quat("-Z", "Y").to_euler(); h.rotation_euler = d
    lathe([(.018, .05), (.03, .045), (.07, -.045), (.068, -.045), (.028, .04), (.0, .044)], m, parent=h); b = lathe([(0, -.02), (.02, -.01), (.022, .01), (0, .03)], emis(c, 40), parent=h, n=20); l = bpy.data.lights.new("s", "SPOT"); l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = power, col(c), math.radians(120), .5, .03; o = link(bpy.data.objects.new("s", l), h); o.location = (0, 0, -.03); return e

def monitor(parent=None, loc=(0, 0, 0), rot=0, glow="#9fc4e8", s=2.0):
    """An old square office screen. ["face"] is the empty in its glass, x right, y up, .37 x .29 m."""
    e = empty(loc, (0, 0, rot), parent); m = mat("#b9b5a8", .55, bump=.05, scale=600); box(.42, .055, .35, m, (0, .03, .33), parent=e, bev=.012); box(.30, .06, .24, m, (0, .07, .33), parent=e, bev=.03); box(.07, .05, .16, m, (0, .05, .10), parent=e); cyl(.12, .02, m, (0, .03, .01), parent=e); f = empty((0, .0005, .335), (PI / 2, 0, 0), e); box(.375, .30, .002, emis(glow, s), (0, 0, 0), parent=f, bev=0); return {"root": e, "face": f}

def keyboard(parent=None, loc=(0, 0, 0)):
    e = empty(loc, (math.radians(3), 0, 0), parent); box(.44, .15, .02, mat("#a9a598", .6), (0, 0, .01), parent=e, bev=.006); m = mat("#c9c5b8", .5); v, f = [], []
    for j in range(5):
        for i in range(15): x, y = (i - 7) * .0275, (j - 2) * .0265; b = len(v); v += [(x + a * .0115, y + c * .0115, .02) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x + a * .009, y + c * .009, .028) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f += [(b + 4, b + 5, b + 6, b + 7)] + [(b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k) for k in range(4)]
    mesh("keys", v, f, m, smooth=False, parent=e); return e

def scanner(parent=None, loc=(0, 0, 0), rot=0, open_=0):
    e = empty(loc, (0, 0, rot), parent); m = mat("#c9bf9f", .45, coat=.2, bump=.04, scale=700); dk = mat("#2a2b2e", .4); box(.302, .442, .016, mat("#a3271c", .5), (0, 0, .040), parent=e, bev=.004); box(.30, .44, .07, m, (0, 0, .035), parent=e, bev=.012); box(.235, .33, .004, mat("#0b0d10", .05, coat=1), (0, .02, .0705), parent=e, bev=0); box(.17, .035, .004, dk, (0, -.188, .071), parent=e); [cyl(.008, .005, mat("#5a9a58" if i == 0 else "#c4c0b4", .4, emit=1.5 if i == 0 else 0), (-.05 + i * .035, -.188, .074), parent=e) for i in range(4)]
    text("SCAN", .011, ink("#d8d4c8"), (.06, -.188, .0735), parent=e, f=BLACK); h = empty((0, .215, .073), (math.radians(open_), 0, 0), e); box(.30, .44, .022, m, (0, -.215, .013), parent=h, bev=.009); box(.24, .34, .002, mat("#cfccc4", .8), (0, -.2, .001), parent=h, bev=0); bar = box(.232, .012, .002, emis("#c9f3ff", 25), (0, -.13, .0735), parent=e, bev=0); return {"root": e, "lid": h, "bar": bar}

def printer(parent=None, loc=(0, 0, 0), rot=0):
    e = empty(loc, (0, 0, rot), parent); m = mat("#77766f", .5, bump=.05, scale=700); dk = mat("#26272a", .5); box(.42, .36, .10, m, (0, 0, .05), parent=e, bev=.012); box(.42, .30, .09, m, (0, .03, .15), parent=e, bev=.02); box(.25, .02, .03, mat("#050505", .9), (0, -.125, .125), parent=e, bev=0); box(.27, .16, .008, dk, (0, -.2, .085), (math.radians(-8), 0, 0), e); box(.05, .012, .008, mat("#59c25a", .4, emit=6), (.15, -.122, .165), parent=e, bev=0); return e

def stamp(parent=None):
    """A rubber stamp, its foot at 0, handle up."""
    e = empty(parent=parent); w = mat("#5a1f14", .3, coat=.6); lathe([(0, .0), (.024, 0), (.025, .012), (.024, .016), (.011, .024), (.0095, .045), (.013, .058), (.019, .070), (.019, .082), (.012, .092), (0, .094)], w, parent=e); cyl(.0255, .006, mat("#17181b", .7), (0, 0, .002), parent=e); return e

def gavel(parent=None):
    e = empty(parent=parent); w = mat("#3b1a0d", .28, coat=.6, var=.3, scale=30); h = lathe([(0, -.05), (.027, -.05), (.030, -.045), (.030, -.030), (.025, -.024), (.024, .024), (.030, .030), (.030, .045), (.027, .05), (0, .05)], w, parent=e); h.rotation_euler = (0, 0, 0); t = tube([(0, -.02, 0), (0, -.12, 0), (0, -.24, 0)], .008, w, e); return e

def scissors(parent=None):
    e = empty(parent=parent); s = mat("#a8adb3", .22, metal=1); r = mat("#161719", .45); out = []
    for k in (-1, 1):
        a = empty(parent=e); v = [(-.007, 0, 0), (.007, 0, 0), (.001 * k, .115, 0)]; o = mesh("bl", [(x, y, z) for z in (-.0008 + .0016 * (k > 0), .0008 + .0016 * (k > 0)) for x, y, _ in v], [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], s, smooth=False, parent=a); tube([(0, 0, 0), (k * .012, -.03, 0), (k * .018, -.05, 0)], .005, r, a); tube([(k * .026 + .017 * math.cos(q), -.075 + .026 * math.sin(q), 0) for q in np.linspace(0, 6.3, 26)], .005, r, a); out.append(a)
    cyl(.004, .006, s, parent=e); return {"root": e, "a": out[0], "b": out[1]}

def binder(parent, loc, c, h=.31, t=.06, d=.26, rot=(0, 0, 0)): e = empty(loc, rot, parent); box(t, d, h, mat(c, .6, bump=.1, scale=300), (0, 0, h / 2), parent=e, bev=.003); box(t * .7, .001, .09, paper(), (0, -d / 2 - .001, h * .68), parent=e, bev=0); return e
def stack(parent, loc, n, seed=0, w=.21, h=.297, dz=.006):
    q = random.Random(seed); e = empty(loc, parent=parent); m = [mat(c, .9) for c in ("#c9c3b2", "#d8d2c1", "#b9b39f", "#a89f86")]
    for i in range(n): box(w + q.uniform(-.006, .006), h + q.uniform(-.006, .006), dz * .94, q.choice(m), (q.uniform(-.008, .008), q.uniform(-.008, .008), (i + .5) * dz), (0, 0, q.uniform(-.09, .09)), e, bev=0)
    return e
def crumple(parent, loc, r, seed):
    q = np.random.default_rng(seed); v, f = [], []; n = 14
    for j in range(n + 1):
        for i in range(n): a, b = 2 * PI * i / n, PI * j / n; k = r * (1 + q.uniform(-.28, .2) * (0 < j < n)); v.append((k * math.sin(b) * math.cos(a), k * math.sin(b) * math.sin(a), k * math.cos(b)))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(n) for i in range(n)]; o = mesh("cr", v, f, paper(), smooth=False, parent=parent); o.location = loc; return o

# ------------------------------------------------------------ rooms
def window(parent, loc, w, h, m, frame="#3a3d42", light=None, rot=(0, 0, 0)):
    e = empty(loc, rot, parent); box(w, .01, h, m, parent=e, bev=0); f = mat(frame, .6)
    [box(.05, .06, h + .05, f, (x, -.02, 0), parent=e) for x in (-w / 2, 0, w / 2)]; [box(w + .05, .06, .05, f, (0, -.02, z), parent=e) for z in (-h / 2, h * .18, h / 2)]; return e

def flat(night=True):
    """His kitchen corner at night: desk edge at y -.25, the wall behind him at y .9. He sits at 0,0 and looks along -Y."""
    wall = mat("#4b5148", .9, bump=.12, scale=40, var=.12); box(6, .1, 3.2, wall, (0, .95, 1.6), bev=0); box(6, 6, .05, wood("#33211a", .5), (0, -1.5, -.025), bev=0); window(None, (-1.0, .89, 1.75), .95, 1.25, emis("#16325c", .9), "#8d8a80")
    box(1.7, .75, .04, wood("#4d2f1c", .42), (0, -.62, .74), bev=.008); [box(.05, .05, .72, wood("#3a2415"), (x, y, .36)) for x in (-.8, .8) for y in (-.95, -.3)]
    s = empty((.78, .78, 1.42)); box(.8, .22, .03, wood("#3e2818"), (0, 0, 0), parent=s); q = random.Random(4); x = -.36
    while x < .33: t = q.uniform(.025, .055); box(t, .16, q.uniform(.19, .27), mat(q.choice(("#54241f", "#22354a", "#3f4a2e", "#5b4a2e", "#2c2c33", "#7a6a4d")), .7), (x + t / 2, -.01, .13), parent=s, bev=.003); x += t + .003
    box(.42, .02, .55, mat("#22252a", .5), (.8, .89, 2.05)); box(.36, .022, .49, mat("#6b5b45", .8, var=.5, scale=8), (.8, .887, 2.05), bev=0)
    ch = mat("#26282c", .8); box(.44, .06, .5, ch, (0, .27, .98), bev=.03); box(.05, .05, .5, ch, (0, .3, .6))

def office():
    """The bank's back office: grey, green light, paper everywhere. Desk edge at y -.25, the clerk sits at 0,0."""
    box(8, .1, 3, mat("#6c736c", .9, bump=.05, scale=50), (0, 1.9, 1.5), bev=0); box(8, 8, .05, mat("#3d423f", .7, var=.1), (0, -1.6, -.025), bev=0); box(8, 8, .05, mat("#8b8f88", .9), (0, -1.6, 2.85), bev=0)
    box(1.9, .8, .04, mat("#8a8676", .5), (0, -.62, .74), bev=.01); box(1.8, .03, .6, mat("#6f6b5d", .6), (0, -.98, .42)); e = empty((0, 1.75, 0)); q = random.Random(7)
    for z in (.3, .75, 1.2, 1.65, 2.1):
        box(4.6, .34, .03, mat("#50554f", .5, .3), (0, 0, z), parent=e); x = -2.25
        while x < 2.2:
            t = q.uniform(.05, .08)
            if q.random() < .88: binder(e, (x + t / 2, -.02, z + .015), q.choice(("#2d3a3a", "#4a3b30", "#5b5f58", "#22282d", "#6a2f26")), t=t * .95)
            x += t
    for x in (-.9, .9): b = box(.16, 1.3, .04, emis("#dfffe9", 9), (x, -.4, 2.78), bev=0)
    box(1.2, .03, 1.15, mat("#59625d", .95, bump=.2, scale=300), (-1.35, .55, .9)); ck = empty((.62, 1.5, 2.12), (PI / 2, 0, 0)); cyl(.17, .03, mat("#1c1d1f", .4), parent=ck); cyl(.155, .032, mat("#d5d2c4", .6), parent=ck); [box(.006 if i % 3 else .012, .025, .002, ink(), (.13 * math.sin(i * PI / 6), .13 * math.cos(i * PI / 6), .017), (0, 0, -i * PI / 6), ck, bev=0) for i in range(12)]; box(.01, .085, .002, ink(), (-.02, .036, .018), (0, 0, .52), ck, bev=0); box(.007, .12, .002, ink(), (.058, .01, .02), (0, 0, -1.4), ck, bev=0); return ck

def court():
    """Court: dark wood, tall windows on the left with hard light. The judge sits high at y 3, the tables stand at y -1."""
    w = wood("#4a2614", .38); w2 = wood("#32180d", .4); wall = mat("#5d574b", .9, bump=.05, scale=30); box(12, .2, 6, wall, (0, 4.6, 3), bev=0); box(.2, 14, 6, wall, (5, -2, 3), bev=0); box(12, 14, .1, wood("#3a2214", .3, .4), (0, -2, -.05), bev=0)
    for i in range(9): box(1.05, .06, 2.7, w, ((i - 4) * 1.14, 4.48, 1.35), bev=.015); box(.80, .05, 2.2, w2, ((i - 4) * 1.14, 4.45, 1.4), bev=.03)
    box(10.6, .16, .14, w, (0, 4.45, 2.78), bev=.03)
    box(3.0, 1.0, 1.35, w, (0, 3.0, .675), bev=.02); box(3.3, 1.15, .07, w2, (0, 3.0, 1.38), bev=.02); [box(.62, .03, .9, w2, (x, 2.49, .7), bev=.03) for x in (-1.05, -.35, .35, 1.05)]; box(1.0, .16, 1.6, w2, (0, 3.98, 2.0), bev=.05)
    g = mat("#a8823a", .3, 1); e = empty((0, 4.36, 3.45)); tube([(0, 0, -.35), (0, 0, .33)], .02, g, e); tube([(-.42, 0, .2), (0, 0, .28), (.42, 0, .2)], .015, g, e); cyl(.16, .03, g, (0, 0, -.37), parent=e)
    for x in (-.42, .42): [tube([(x, 0, .2), (x + a * .13, 0, -.1)], .004, g, e) for a in (-1, 1)]; b = lathe([(0, -.05), (.08, -.035), (.14, 0), (.13, 0), (.07, -.03), (0, -.042)], g, (x, 0, -.1), e)
    box(12, 14, .1, mat("#6a6458", .9), (0, -2, 5.6), bev=0); [box(12, .22, .3, w2, (0, y, 5.45), bev=0) for y in (-4, -1.5, 1, 3.5)]
    for y in (-3, -.6, 1.8): box(.05, 1.3, 3.2, emis("#ffd9a0", 3.2), (-4.9, y, 3.0), bev=0); [box(.09, .05, 3.2, w2, (-4.86, y + a, 3.0), bev=0) for a in (-.65, 0, .65)]
    box(.2, 14, 6, wall, (-5.1, -2, 3), bev=0); 
def table(x, y, w=1.7, d=.75): m = wood("#43230f", .33); box(w, d, .05, m, (x, y, .76), bev=.01); box(w - .15, .03, .5, m, (x, y - d * .3, .5)); [box(.07, .07, .74, m, (x + a, y + b, .37)) for a in (-w / 2 + .1, w / 2 - .1) for b in (-d / 2 + .08, d / 2 - .08)]

def snow(n, lo, hi, seed=1, r=.012):
    """Falling flakes as one mesh. update(t)."""
    q = np.random.default_rng(seed); p = q.uniform(lo, hi, (n, 3)); s = q.uniform(.45, 1.0, n) ** 2 * 1.5; nu, nv = 10, 6; oct_ = np.array([(math.sin(PI * j / nv) * math.cos(2 * PI * i / nu), math.sin(PI * j / nv) * math.sin(2 * PI * i / nu), math.cos(PI * j / nv)) for j in range(nv + 1) for i in range(nu)]) * r; tri = [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv) for i in range(nu)]; K = len(oct_); o = mesh("snow", np.zeros((n * K, 3)), [tuple(i * K + a for a in f) for i in range(n) for f in tri], mat("#dfe8f5", .7, emit=.25)); lo, hi = np.array(lo, float), np.array(hi, float)
    def up(t): x = p.copy(); x[:, 2] = lo[2] + (p[:, 2] - lo[2] - t * .8 * s) % (hi[2] - lo[2]); x[:, 0] += .08 * np.sin(t * 1.3 * s + p[:, 1] * 9); o.data.vertices.foreach_set("co", (x[:, None] + oct_[None] * s[:, None, None]).astype(np.float32).ravel()); o.data.update()
    return up
