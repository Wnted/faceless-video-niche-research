"""The kitchen of the film: dark green tiles, steel, copper and orange heat. Counter top at height 0, floor at -.9, like the kitchen of the first four shots.
    st = kitchen("stove")   what is behind the stove: hood with its lamp, rail with pans and ladles, shelf with jars     (seen towards +Y)
    st = kitchen("pass")    the other way: heat lamps over the pass, order tickets, the swing door with its round window  (also built towards +Y, so the camera never has to turn)
    s = Stove((.16, .75)); p = Pot((.16, .75, .11)); both have apply(t): flames flicker, water boils, the lid rattles; p.boil = function of t from 0 (off) to 1 (about to jump), p.steam likewise
Dark by itself: every shot brings its own key light."""
from series_potato_b import *

FLOOR = -.9
STEEL = lambda: mat("#8f9399", .30, metal=1, feel="brushed")
COPPER = lambda: mat("#c26a33", .24, metal=1)
def counter(st, y=.15, depth=.80, w=5, z=0.0):   # steel top, a lip in front, drawers with handles under it
    box((w, depth, .045), st, (0, y, z - .0225), bev=.008); f = y - depth / 2; box((w, .012, .055), st, (0, f - .004, z - .030), bev=.004); box((w, depth - .06, .82), mat("#23272d", .45, metal=.5), (0, y + .02, z - .46)); d = mat("#59606a", .34, metal=.8, feel="brushed")
    for i in range(int(w / .5)):
        x = -w / 2 + .25 + .5 * i
        for zz, h in ((-.155, .17), (-.42, .32), (-.73, .26)): box((.47, .025, h), d, (x, f + .014, z + zz), bev=.006); tubes([(bez([(x - .11, f, z + zz + h * .25), (x - .11, f - .035, z + zz + h * .25), (x + .11, f - .035, z + zz + h * .25), (x + .11, f, z + zz + h * .25)], 14), .0065, "#d3d7dc")], mat(None, .2, metal=1), 8)
def pan(at, e, k=1.0, m=None):   # a frying pan hanging from its handle
    r = empty(at, e, size=k); m = m or COPPER(); lathe([(1e-3, 0), (.088, 0), (.108, .042), (.103, .042), (.084, .006), (1e-3, .006)], m, (0, 0, -.27), (PI / 2, 0, 0), r); tubes([(np.array([(0, -.030, -.165), (0, -.022, -.10), (0, 0, .0)]), (.009, .007, .006), "#2a2d33")], mat(None, .35, metal=.8), 8, r); return r
def ladle(at, k=1.0): r = empty(at, size=k); tubes([(np.array([(0, 0, 0), (0, 0, -.20)]), .0045, "#c9ced6")], mat(None, .2, metal=1), 8, r); lathe([(1e-3, -.035), (.022, -.028), (.034, 0), (.031, 0), (.020, -.024), (1e-3, -.030)], STEEL(), (0, -.022, -.205), parent=r); return r
def heatlamp(x, y, z, watts=22, bulb=7): lathe([(.018, .20), (.050, .165), (.125, 0), (.119, 0), (.045, .155)], mat("#c8702a", .3, metal=.7), (x, y, z)); cyl(.008, 1.6, mat("#15161a", .4), (x, y, z + .19)); ball(.052, glowing("#FF9A3C", bulb), (x, y, z + .035), n=20); spot((x, y, z + .01), (x, y, z - 1), watts, 95, "#FF9A3C", .8, .06)
def tickets(x0, x1, y, z, n=7, seed=3):   # the paper slips of the orders; no words, too small to read
    st = STEEL(); box((x1 - x0 + .1, .02, .03), st, ((x0 + x1) / 2, y, z), bev=.004); r = np.random.RandomState(seed); w = mat("#f4efdf", .8, feel="paper"); k = mat("#3a3a44", .8)
    for i in range(n):
        x = lerp(x0, x1, (i + .5) / n) + r.uniform(-.02, .02); h = r.uniform(.13, .22); e = empty((x, y - .016, z - .01), (r.uniform(.02, .12), 0, r.uniform(-.06, .06))); box((.085, .0015, h), w, (0, 0, -h / 2), parent=e, bev=0)
        for j in range(int(h / .025) - 1): box((r.uniform(.03, .06), .001, .005), k, (-.008, -.0015, -.025 - .022 * j), parent=e, bev=0)
def kitchen(side="stove", amb=.26, lamps=1.0):
    ambient("#6f8fa0", amb); st = STEEL(); wall = tiles("#1d4a4a", "#245656", .16, "#0c1a1c", .20, False)
    if side == "stove":
        box((7, .1, 4), wall, (0, 1.50, .6)); counter(st, .15); counter(st, .92, .80); box((7, 4, .04), tiles("#33383e", "#292d32", .3), (0, 0, FLOOR - .02))
        box((1.5, .55, .10), st, (.16, 1.18, 1.18), bev=.01); H = [(-.75, .90), (.75, .90), (.75, 1.45), (-.75, 1.45)]; T = [(-.35, 1.15), (.35, 1.15), (.35, 1.45), (-.35, 1.45)]; mesh("hood", [(x + .16, y, 1.23) for x, y in H] + [(x + .16, y, 1.85) for x, y in T], [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], st, smooth=False)
        tubes([(np.array([(-1.5, 1.38, .92), (1.8, 1.38, .92)]), .010, "#b9bec6")], mat(None, .2, metal=1), 10); [pan((x, 1.37, .91), (0, 0, 0), k, m) for x, k, m in ((-.86, 1.15, None), (-.58, .92, STEEL()), (-.33, 1.05, None), (.72, 1.1, None), (1.0, .9, STEEL()))]; [ladle((x, 1.37, .91), k) for x, k in ((-.10, 1.2), (.0, 1.0), (.10, 1.3), (.44, 1.2), (.54, 1.05))]
        for i, x in enumerate((-.72, -.55, -.40, .70, .84, 1.02)): c = ("#b5462c", "#d8a13a", "#6d8a3c")[i % 3]; r = (.050, .042, .055)[i % 3]; lathe([(1e-3, 0), (r, 0), (r, .11), (r * .7, .135), (r * .7, .15), (1e-3, .15)], mat(c, .15, coat=.8), (x, 1.22, 0)); cyl(r * .78, .022, mat("#22242a", .4), (x, 1.22, .145))
        spot((.16, 1.05, 1.17), (.16, .75, .1), 26 * lamps, 88, "#ffc27a", .7, .10)
    else:
        box((7, .1, 4), wall, (0, 1.75, .6)); counter(st, .15); box((7, 4, .04), tiles("#33383e", "#292d32", .3), (0, 0, FLOOR - .02)); box((2.6, .34, .035), st, (-.25, 1.45, .30), bev=.006); box((2.6, .34, .035), st, (-.25, 1.45, .02), bev=.006); [heatlamp(x, 1.40, .72, 30 * lamps, 8 * lamps) for x in (-.62, -.22, .20, .62)]; tickets(-.75, .55, 1.33, 1.02, 9)
        for x, r, m in ((-.70, .09, 0), (-.42, .11, 1), (.02, .10, 0), (.40, .09, 1)): lathe([(1e-3, 0), (r, .0), (r * 1.25, .05), (r * 1.18, .05), (1e-3, .012)], (mat("#e8e2d4", .25, coat=.6), COPPER())[m], (x, 1.42, .32))
        door = mat("#3d6a63", .35, metal=.3, coat=.3); box((.80, .05, 1.9), door, (1.22, 1.68, .02), bev=.01); lathe([(.15, 0), (.19, 0), (.19, .03), (.15, .03)], st, (1.22, 1.655, .56), (PI / 2, 0, 0)); cyl(.15, .01, glowing("#ffdf9a", 1.6 * lamps), (1.22, 1.655, .56), (PI / 2, 0, 0))
    return st


def vapour(c="#ffe6c4", a=.30):   # steam: thin at the edges and torn by noise, so that no ball can be seen
    N = Nodes("vapour"); f = N.math("POWER", N.math("SUBTRACT", 1.0, N.n("LayerWeight", {"Blend": .5}).outputs["Facing"]), 2.4); w = N.n("TexNoise", {"Vector": N.n("NewGeometry").outputs["Position"], "Scale": 17.0, "Detail": 3.0, "Distortion": 1.2}).outputs[0]; w = N.n("MapRange", {0: w, 1: .40, 2: .68}, clamp=True).outputs[0]
    return N.done(N.n("MixShader", {0: N.math("MULTIPLY", N.math("MULTIPLY", f, w), a), 1: N.n("BsdfTransparent").outputs[0], 2: N.n("Emission", {"Color": (*col(c), 1), "Strength": .75}).outputs[0]}))
class Stove:
    def __init__(s, at_, on=1.0):
        x, y = at_; s.on = on if callable(on) else (lambda t: on); st = STEEL(); box((.66, .62, .05), mat("#14161a", .28, metal=.5, coat=.4), (x, y, .025), bev=.012); blk = mat("#0b0c0f", .5); s.fl = []; m = glowing("#3f9bff", 7); m2 = glowing("#ffb04a", 5)
        lathe([(.03, 0), (.085, 0), (.10, .018), (.03, .024)], blk, (x, y, .05))
        for i in range(24): a = i * PI / 12; o = lathe([(1e-4, -.2), (.8, .1), (1, .4), (.62, 1.1), (1e-4, 2.4)], m2 if i % 6 == 3 else m, (x + math.cos(a) * .125, y + math.sin(a) * .125, .066), n=10); o.modifiers.clear(); s.fl.append((o, a))
        for a in np.arange(4) * PI / 2 + PI / 4: box((.17, .014, .020), blk, (x + math.cos(a) * .16, y + math.sin(a) * .16, .092), (0, 0, a), bev=.004)
        s.knob = []
        for i in range(4): e = empty((x - .24 + .16 * i, y - .325, .012)); cyl(.026, .024, mat("#1b1d22", .4, coat=.4), e=(PI / 2, 0, 0), parent=e, n=24); box((.009, .010, .046), mat("#e23b2e" if i == 1 else "#e8e8ea", .4), (0, -.027, 0), parent=e, bev=.003); s.knob.append(e)
        s.glow = [point((x + dx, y - .17, .10), 1.0, "#5aa8ff", .03) for dx in (-.13, .13)]
    def apply(s, t):
        k = max(s.on(t), 0)
        for i, (o, a) in enumerate(s.fl): h = k * (1 + .35 * drift(t, 300 + i, 1, 3.1)); o.hide_render = k < .03; o.scale = (.010, .010, .016 * h); o.rotation_euler = (.25 * drift(t, 340 + i, 1, 2.3), .25 * drift(t, 370 + i, 1, 2.6), 0)
        for g in s.glow: g.data.energy = 1.3 * k * (1 + .3 * drift(t, 390, 1, 4))


class Pot:
    """A big steel pot. boil(t) from 0 to about 1.3: the water glows and jumps, the lid lifts, puffs of steam come out from under it."""
    def __init__(s, at_, r=.22, H=.29, boil=lambda t: .6, lid=True, seed=5):
        s.at, s.r, s.H, s.boil, s.seed = V(at_), r, H, boil, seed; s.e = empty(at_); st = mat("#a9aeb6", .20, metal=1, feel="brushed"); lathe([(1e-3, 0), (r * .96, 0), (r, .02), (r, H), (r * 1.05, H + .008), (r * .97, H + .010), (r * .95, .03), (1e-3, .02)], st, parent=s.e, n=80); [lathe([(r * 1.001, 0), (r * 1.018, .006), (r * 1.001, .012)], st, (0, 0, z), parent=s.e, n=80) for z in (H * .22, H * .80)]
        for q in (-1, 1): Clay("#c9ced6").add(path(bez([V(q * r * .97, 0, H * .72), V(q * r * 1.22, 0, H * .75), V(q * r * 1.26, 0, H * .64), V(q * r * 1.22, 0, H * .53), V(q * r * .97, 0, H * .56)], 12), .0125, .006)).mesh(st, .004, s.e); [ball((.012, .02, .012), st, (q * r * 1.0, dy, H * dz), parent=s.e, n=14) for dy in (-.022, .022) for dz in (.72, .56)]
        s.water = cyl(r * .945, .004, mat("#ffb35a", .08, coat=1, emit=.5), (0, 0, H * .84), parent=s.e, n=60); s.bub = [ball(1.0, mat("#ffd9a0", .06, coat=1, emit=.4), parent=s.e, n=12) for _ in range(22)]; rn = np.random.RandomState(seed); s.bp = [(r * .86 * math.sqrt(rn.rand()), rn.uniform(0, 6.3), rn.uniform(1.3, 2.6), rn.rand(), rn.uniform(.010, .024)) for _ in s.bub]
        s.lid = empty(parent=s.e); s.hasl = lid
        if lid: lathe([(1e-3, .046), (r * .5, .040), (r * .90, .018), (r * 1.02, .010), (r * 1.04, 0), (r * .96, .002), (r * .5, .028), (1e-3, .034)], st, parent=s.lid, n=80); lathe([(1e-3, .044), (.013, .046), (.012, .064), (.030, .070), (.034, .084), (.022, .094), (1e-3, .096)], mat("#15161a", .3, coat=.6), parent=s.lid, n=32)
        m = vapour(); s.puff = [(ball(1.0, m, parent=s.e, n=28), rn.uniform(0, 6.3), rn.rand(), rn.uniform(.75, 1.25), rn.uniform(.85, 1.3)) for _ in range(26)]
        for o, *_ in s.puff: o.visible_shadow = False
    def apply(s, t):
        b = max(float(s.boil(t)), 0); j = abs(math.sin(2 * PI * 4.3 * t)) * (.6 + .4 * math.sin(2 * PI * 1.7 * t + 1)); up_ = .034 * max(b - .35, 0) * j; s.lid.location = (.004 * b * drift(t, s.seed, 1, 3), 0, s.H + .010 + up_); s.lid.rotation_euler = (.17 * max(b - .35, 0) * math.sin(2 * PI * 3.1 * t) * j, .20 * max(b - .35, 0) * math.sin(2 * PI * 4.3 * t + .8), 0)
        for o, (ra, a, v, p, q) in zip(s.bub, s.bp): x = (t * v + p) % 1; g = q * math.sin(PI * min(x * 1.15, 1)) * min(b, 1.2); o.hide_render = g < 1e-3; o.location = (ra * math.cos(a), ra * math.sin(a), s.H * .845); o.scale = (max(g, 1e-4),) * 3
        for o, a, p, v, z in s.puff:
            x = (t * .85 * v + p) % 1; k = min(b, 1.3); c = s.r * (1.02 + .30 * x if s.hasl else .75 * p); g = (.035 + .130 * x) * z * k ** .6 * min(x / .12, 1) * min((1 - x) / .35, 1); o.hide_render = g < .004; o.location = (c * math.cos(a + .5 * x), c * math.sin(a + .5 * x), s.H + .01 + .42 * x ** .8 * k); o.scale = (max(g, 1e-4), max(g, 1e-4), max(g * 1.2, 1e-4))
