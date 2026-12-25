"""Craig's office at night, high above the city: a lacquered desk whose edge is a bench (top at height 0, edge at y = -.055), a window with the moon he owns, a lamp, a Newton's cradle that never stops.
    A = office()                       # puts everything down and lights it; A = the things that move, they go into act=
    sit(c)                             # Craig sits on the edge with his legs over it: build him at height SEAT
Pictures 45 to 48."""
from series_cast import *
from series_potato import *

SEAT, PLUM = -.080, "#C2186F"


def night(z0=-2.2, z1=5.5):   # violet above, the glow of the city below
    N = Nodes("night"); z = N.n("SeparateXYZ", {0: N.n("NewGeometry").outputs["Position"]}).outputs[2]; k = N.n("MapRange", {0: z, 1: z0, 2: z1}, clamp=True).outputs[0]; mix = lambda a, b, f: N.n("Mix", {0: f, 6: a, 7: b}, data_type="RGBA").outputs[2]; c = mix((*col("#F0647E"), 1), (*col("#7A2E86"), 1), N.n("MapRange", {0: k, 1: 0.0, 2: .34}, clamp=True).outputs[0]); c = mix(c, (*col("#22124E"), 1), N.n("MapRange", {0: k, 1: .30, 2: .85}, clamp=True).outputs[0])
    return N.done(N.n("Emission", {"Color": c, "Strength": .62}))
class Cradle:   # five steel balls; the outer ones take turns
    beat = .46
    def __init__(s, at_, size=1.0, turn=0):
        s.r = empty(at_, (0, 0, math.radians(turn)), size=size); m = mat("#e8c06a", .18, metal=1.0); st = mat("#f2f4f8", .08, metal=1.0); [tubes([(bez([(x, y, .0), (x, y, .13), (x * .97, y, .142), (0, y, .143)], 14), .0036, "#E2B65C")], m, 10, s.r) for x in (-.075, .075) for y in (-.032, .032)]; box((.18, .09, .014), mat("#2a1020", .25, coat=.8), (0, 0, .007), parent=s.r, bev=.004); s.b = []
        for i in range(5): e = empty(((i - 2) * .0246, 0, .142), parent=s.r); ball(.0122, st, (0, 0, -.095), parent=e, n=24); tubes([(np.array([(0, y, 0), (0, 0, -.088)]), .0007, "#d8dbe2") for y in (-.032, .032)], m, 6, e); s.b.append(e)
    def apply(s, t): a = .80 * math.sin(PI * t / s.beat); s.b[0].rotation_euler = (0, max(a, 0), 0); s.b[4].rotation_euler = (0, min(a, 0), 0); [setattr(e, "rotation_euler", (0, .012 * math.sin(17 * t + i), 0)) for i, e in enumerate(s.b[1:4])]
def lamp(at_, size=1.0):
    r = empty(at_, size=size); br = mat("#E2B65C", .2, metal=1.0); lathe([(.001, 0), (.070, 0), (.070, .008), (.022, .022), (.008, .034), (.008, .30), (.001, .30)], br, parent=r); lathe([(.030, .405), (.062, .390), (.110, .290), (.106, .290), (.058, .384), (.028, .398)], mat("#FFB347", .35, emit=.75, sss=.2), parent=r); lathe([(.001, .425), (.012, .420), (.008, .404), (.030, .402)], br, parent=r); ball(.028, glowing("#fff0cf", 7), (0, 0, .315), parent=r, n=20); return r
def moon(at_=(.02, 9, 2.22), r=.86):   # with craters, and the traffic cone he left on it
    e = empty(at_); C = Clay("#FFE9B0"); C.add(ell((0, 0, 0), 1.0)); R = np.random.RandomState(8)
    for i in range(24):
        a, b = R.uniform(-1.25, 1.25), R.uniform(-1.1, 1.1); d = unit((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))); q = R.uniform(.07, .24) * (1 if i > 4 else 1.4); C.cut(ell(d * (1 + q * .72), q, (0, 0, 0)), "#D9AE6A", .05)
    C.mesh(mat(None, .9, emit=1.05), .035, e, "moon"); e.scale = (r,) * 3; k = empty((-.28, -.25, .955), (0, -.28, 0), e); lathe([(.001, .36), (.035, .36), (.060, .24), (.060, .24), (.090, .12), (.090, .12), (.125, .02), (.001, .02)], mat("#FF7A1A", .5, emit=.9), parent=k, n=24); lathe([(.064, .235), (.094, .125), (.088, .125), (.060, .235)], mat("#ffffff", .5, emit=1.0), parent=k, n=24); box((.34, .34, .03), mat("#FF7A1A", .5, emit=.8), (0, 0, .015), parent=k, bev=0); return e
def note_mat():   # a banknote: green, a pale frame, a pale oval
    N = Nodes("note"); x, y, z = N.n("SeparateXYZ", {0: N.n("Attribute", attribute_name="rest").outputs["Vector"]}).outputs; M = N.math; f = M("MAXIMUM", M("DIVIDE", M("ABSOLUTE", x), .062), M("DIVIDE", M("ABSOLUTE", y), .027)); o = M("SQRT", M("ADD", M("POWER", M("DIVIDE", x, .018), 2.0), M("POWER", M("DIVIDE", y, .018), 2.0))); k = M("MAXIMUM", M("MULTIPLY", M("GREATER_THAN", f, .78), M("LESS_THAN", f, .88)), M("LESS_THAN", o, 1.0))
    return N.done(N.n("BsdfPrincipled", {"Base Color": N.n("Mix", {0: k, 6: (*col("#4FA85C"), 1), 7: (*col("#D8F0C4"), 1)}, data_type="RGBA").outputs[2], "Roughness": .6}))
def money(at_):   # the drawer under Craig stands open, stuffed with what finance brought home
    e = empty(at_); pk = mat("#A81562", .28, coat=.7); box((.37, .014, .17), pk, (0, -.075, .005), parent=e, bev=.006); box((.34, .16, .01), pk, (0, .01, -.07), parent=e); [box((.010, .16, .13), pk, (q * .17, .01, -.01), parent=e, bev=.003) for q in (-1, 1)]; tubes([(bez([(-.05, -.082, .012), (-.045, -.108, .004), (0, -.114, -.002), (.045, -.108, .004), (.05, -.082, .012)], 14), .006, "#E2B65C")], mat("#E2B65C", .2, metal=1.0), 10, e)
    m, r, band = note_mat(), np.random.RandomState(5), mat("#FFE9A8", .6)
    for i in range(17):   # bundles with a paper band
        x, y, z = -.125 + .25 * (i % 5) / 4 + r.uniform(-.012, .012), .012 + .05 * (i // 5 % 2) + r.uniform(-.006, .006), .045 + .020 * (i // 5) + r.uniform(0, .008); t = (r.uniform(-.2, .35), r.uniform(-.40, .40), r.uniform(-.45, .45)); g = empty((x, y, z), t, e); box((.124, .054, .016), m, parent=g, bev=.002); box((.020, .056, .018), band, parent=g, bev=.002)
    for i in range(8):   # loose ones hang over the edge
        x = -.140 + .040 * i + r.uniform(-.010, .010); t, l = r.uniform(-.65, .65), r.uniform(.025, .095); P = bez([(0, -.025, .110), (0, -.062, .108), (0, -.090 - .001 * i, .096), (0, -.098 - .001 * i, .096 - l)], 12); w = V(math.cos(t), 0, -math.sin(t)); D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); v = [p + V(x, 0, .012 * (i % 2)) + w * q * .027 + V(math.sin(t) * -.5 * d, 0, 0) for p, d in zip(P, D) for q in (-1, 1)]; o = mesh("note", v, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(11)], m, None, e); o.data.attributes["rest"].data.foreach_set("vector", np.array([((d / D[-1] * 2 - 1) * .062, q * .027, 0) for d in D for q in (-1, 1)], np.float32).ravel())
def skyline(y=5.5, z0=-3.35):
    r = np.random.RandomState(11); B, W2 = [], []
    for i in range(46):
        w, h = r.uniform(.6, 1.3), r.uniform(2.6, 5.3) * (1 if i % 7 else 1.25); x = -9 + 18 * (i + r.rand() * .8) / 46; yy = y + r.uniform(0, 4); m = mat(("#3A1F66", "#4A2470", "#5C2C7C")[i % 3], .7, emit=.10); box((w, .6, h), m, (x, yy, z0 + h / 2), bev=0)
        if i % 5 == 0: box((.03, .03, .7), m, (x, yy, z0 + h + .3), bev=0)
        nx, nz = int(w / .12), int(h / .15)
        for a in range(nx):
            for b in range(nz):
                if r.rand() < .42: (B if r.rand() < .8 else W2).append((x + (a - nx / 2 + .5) * .12, yy - .32, z0 + h - .15 - b * .15))
    many(B, glowing("#FFC46B", 1.9), .026, sq=(1, .2, 1.35)); many(W2, glowing("#7FE3FF", 1.5), .026, sq=(1, .2, 1.35))
def office(light=1.0, sound=None):
    ambient("#4A2C78", .42); mesh("sky", [(-16, 13, -7), (16, 13, -7), (16, 13, 12), (-16, 13, 12)], [(0, 1, 2, 3)], night(), smooth=False); skyline(); mo = moon()
    fr = mat("#3a1636", .3, coat=.6); [box((.055, .08, 3.6), fr, (x, 1.35, .8)) for x in (-1.02, 1.02)]; box((4, .08, .06), fr, (0, 1.35, 1.32)); box((6, .5, .5), mat("#5b1f4c", .5), (0, 1.55, -.62)); [box((2, .1, 4), mat("#6d2358", .6), (q * 2.02, 1.38, .8)) for q in (-1, 1)]; box((6, 5, .05), mat("#4a1c33", .7), (0, 0, FLOOR))
    top = mat(PLUM, .22, coat=.9); box((2.0, .74, .045), top, (0, .315, -.0225), bev=.012); box((1.9, .64, .80), mat("#8E1155", .32, coat=.6), (0, .325, -.445)); br = mat("#E2B65C", .2, metal=1.0)
    pink = mat("#A81562", .28, coat=.7); pull = lambda x, y, z, e=None: tubes([(bez([(x - .05, y - .004, z + .014), (x - .045, y - .026, z + .006), (x, y - .032, z), (x + .045, y - .026, z + .006), (x + .05, y - .004, z + .014)], 14), .006, "#E2B65C")], br, 10, e)
    for x in (-.61, .185, .585):
        for z, h in ((-.155, .19), (-.365, .19), (-.62, .28)): box((.37, .012, h), pink, (x, 0, z), bev=.006); pull(x, 0, z + .015)
    for z, h in ((-.365, .19), (-.62, .28)): box((.37, .012, h), pink, (-.215, 0, z), bev=.006); pull(-.215, 0, z + .015)
    money((-.215, -.075, -.175))
    lamp((-.335, .235, 0), .95); cr = Cradle((.262, .205, 0), 1.0, -8); r = np.random.RandomState(2); [box((.20, .27, .010), mat(("#FFF4E2", "#FFD9EC", "#E9F4FF")[i % 3], .7), (-.10 + r.uniform(-.012, .012), .33, .005 + i * .0105), (0, 0, r.uniform(-.14, .14)), bev=.002) for i in range(9)]
    red = ball(.035, glowing("#ff4040", 9), (0, 5.2, 2.0), n=12); wh = ball(.022, glowing("#ffffff", 5), (0, 5.2, 2.0), n=12)   # a plane goes by
    P = [Move(red, lambda t: ((-1.75 + .20 * t, 5.2, 2.28 + .03 * t), None, .035 if (t * 1.6) % 1 < .5 else .012)), Move(wh, lambda t: ((-1.86 + .20 * t, 5.2, 2.27 + .03 * t), None, .022))]
    area((-.75, -1.15, .95), (0, 0, .16), 27 * light, .42, "#FFE2BC"); area((-.34, .05, .34), (-.05, 0, .15), 3.2 * light, .16, "#FFB866"); area((.62, .62, .62), (0, 0, .22), 24 * light, .30, "#FF6FC4"); area((-.45, .70, .75), (0, 0, .3), 12 * light, .35, "#8FA2FF"); area((.65, -1.05, .05), (0, 0, .12), 5.5 * light, .7, "#D6C8FF"); area((0, -.95, -.55), (0, -.05, -.15), 3.5 * light, .8, "#FFB0D8")
    return [cr, *P]


def sit(c, swing=1.0, hz=.9):   # legs over the edge, swinging out of step; loc z .070 = he stands on the desk; after c = CraigRig((x, 0, SEAT))
    def f(s, t):
        U = np.array(s.up.matrix_basis); M = []
        for q in (-1, 1): a0, k0, f0 = s.L0[q]; a1 = (U @ np.append(a0 - V(0, 0, .10), 1))[:3]; w = swing * math.sin(2 * PI * hz * t + (q > 0) * 2.3); f1 = a1 + V(q * .010, -.062 - .018 * w, -.050 + .012 * max(w, 0)); up = float(np.clip(s.g('loc', t)[2] / .070, 0, 1)); w *= 1 - up; f1 = lerp(f1, V(a1[0] + q * .012, a1[1] - .012, max(a1[2] - .094, .010)), up); m1, m2, f1 = leg(a0, k0, f0, a1, f1, (q * .25, -1, .9)); M += [m1, m2, aff(rot((-.75 * (1 - up) - .25 * w, 0, 0)), f0, f1)]
        s.legs.pose(M)
    c.after = c.after + [f]; return c
