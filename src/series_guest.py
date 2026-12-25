"""The guest at table six in his three ages, his table, and what four years of waiting did to both.
    g = guest(age=0)          # 0 = just sat down (pictures 11, 32), .5 = dust on the shoulders (42), 1 = dust, cobweb and a spider (58, 64, 65)
    A = table_six(age)        # cloth, brass 6, plate, candle: tall / half / stub / wax to the floor (0, .33, .66, 1). A = the things that move
    g.act([(0, dict(smile=.6, hands=FISTS))], T)      # knife and fork stay in his fists; every key of HumanRig works
He sits behind the table: head at height .30, table top at -.16, both looking towards -Y. He stays bald on top with brown hair at the sides and the mustard stays mustard: dust only lies on what looks up.
  python src/series_guest.py --out DIR: the three ages on one sheet"""
from series_cast import *
from series_potato import Strands, rings

TOP, SEATED = -.16, FLOOR - .20
FISTS = dict(L=((-.225, -.300, .985), (-1, .2, -.5), (.35, -.75, .55), (.90, .1, -.1)), R=((.225, -.300, .985), (1, .2, -.5), (-.35, -.75, .55), (-.90, .1, -.1)))
WAVE = dict(R=((.30, -.12, 1.42), (1, .3, -.4), (-.05, -.1, 1), (0, -1, .1)))      # asks for permission


def carry(g, q, o, at_=(0, 0, 0)):   # a thing in a closed hand: its z runs out of the fist on the side of the thumb
    o.parent = g.up; i = -1 if q == "L" else 1; L = g.bs["hand"]
    def f(s, t): _, _, w, M = s.bones(q, s.g("hand" + q, t)); d, n = M[:, 1], M[:, 2] * 1.0; z = unit(np.cross(n, d)); z = z * np.sign(z[2] or 1); y = unit(np.cross(z, (1, 0, 0))); X = np.eye(4); X[:3, :3] = frame(y=y, z=z); X[:3, 3] = w + d * L * .47 + palm(s, q, t) * L * .19 + X[:3, :3] @ V(at_); o.matrix_basis = Matrix(X)
    g.after = g.after + [f]; return o
def palm(s, q, t): k = s.g("hand" + q, t); d = unit(k[6:9]); return unit(V(k[9:12]) - d * (V(k[9:12]) @ d))
def silver(fork):
    e = empty(); m = mat("#eef0f4", .30, metal=.35, coat=.6, emit=.10); tubes([(np.array([(0, 0, -.060), (0, 0, -.02), (0, 0, .05), (0, 0, .085)]), (.0085, .0075, .0050, .0048), "#ffffff")], m, 12, e)
    if fork: Clay().add(rbox((0, 0, .108), (.0175, .0028, .026), .0026)).add(path([(q * .0135, 0, z) for q, z in ((0, .13),)] * 2, .001), k=.001).mesh(m, .0012, e); [tubes([(bez([(k * .0098, 0, .125), (k * .0098, -.003, .150), (k * .0098, .002, .178)], 7), (.0027, .0027, .0026, .0026, .0024, .002, .0012), "#ffffff")], m, 8, e) for k in (-1.5, -.5, .5, 1.5)]
    else: Clay().add(rbox((0, 0, .140), (.0125, .0018, .056), .0016)).mesh(m, .0012, e)
    return e
def napkin(g):   # tucked into his collar
    b, Z = g.r["torso"], g.r["Z"]; z1, z0 = Z((0, 0, 1.17))[2], Z((0, 0, .90))[2]; C = Clay("#FBF7EE"); w = lambda z: np.interp(z, (z0, z0 + .02, z1 - .05, z1), (.080, .125, .070, .035)); C.add(free(lambda P: np.max([np.abs(b.field(P) - .017 - .004 * np.sin(P[:, 0] * 70 + P[:, 2] * 9)) - .0032, P[:, 1] + .03, np.abs(P[:, 0]) - w(P[:, 2]), z0 - P[:, 2] + .10 * np.abs(P[:, 0]), P[:, 2] - z1], 0), (-.15, -.36, z0 - .01), (.15, 0, z1 + .01))); return C.mesh(mat(None, .85, feel="cloth"), .0032, g.up, "napkin")
def dust(objs, k, c="#C9C2B4"):   # a layer that lies on what looks up, thick on the shoulders and the crown, nothing on the front: the mustard and the face stay
    for o in objs:
        a = o.type == "MESH" and o.data.color_attributes.get("Col")
        if not a or len(o.data.vertices) < 50: continue
        n = len(o.data.vertices); C, N, v = np.empty(n * 4, np.float32), np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); a.data.foreach_get("color", C); o.data.vertices.foreach_get("normal", N); o.data.vertices.foreach_get("co", v); C, N, v = C.reshape(-1, 4), N.reshape(-1, 3), v.reshape(-1, 3); face = o.name.split(".")[0] == "head"
        w = sm((N[:, 2] + .22 * wob(v, .030, 4) - lerp(.80, .42, k)) / .22) * lerp(.7, .95, k) + .16 * k * (wob(v, .05, 9) > .1) * (N[:, 2] > -.1); w = w * (np.clip((v[:, 2] - .045) / .03, 0, 1) if face else 1); C[:, :3] += (V(col(c)) - C[:, :3]).astype(np.float32) * w[:, None].astype(np.float32); a.data.foreach_set("color", C.ravel()); v += N * (w * .0045 * k)[:, None].astype(np.float32); o.data.vertices.foreach_set("co", v.ravel()); o.data.update()
class Web:   # a cobweb from his ear to the fork, with a spider that goes up and down
    def __init__(s, g):
        s.g, s.m = g, mat("#F4F2EA", .5, emit=.35); s.T = Strands(s.lines(None), s.m, ["#F4F2EA"] * 13, g.up, 6, "web"); C = Clay("#2a1c22"); C.add(ell((0, 0, 0), (.010, .009, .012))).add(ell((0, -.002, -.014), (.006, .006, .006)), k=.003); s.sp = empty(parent=g.up); C.mesh(mat(None, .35, coat=.5), .0012, s.sp, "spider"); L = [(bez([(0, 0, -.006), (q * .014, -.004, .004 - i * .005), (q * .022, -.004, -.010 - i * .006)], 6), .0011, "#2a1c22") for q in (-1, 1) for i in range(4)]; tubes(L, mat(None, .5), 5, s.sp); [ball(.0030, glowing("#ffffff", 1.5), (q * .003, -.007, -.013), parent=s.sp, n=10) for q in (-1, 1)]
        s.th = Strands([(np.array([(0, 0, 0), (0, 0, -.1)]), (.0007, .0007))], s.m, ["#F4F2EA"], g.up, 5, "thread"); g.after = g.after + [lambda _, t: s.apply(t)]
    def ends(s, t):
        g = s.g; M = np.array(g.he.matrix_basis); e = lambda *p: (M @ np.append(V(*p), 1))[:3]; k = g.g("handL", t) if t is not None else g.neutral["L"]; _, _, w, H = g.bones("L", k); return e(-.165, -.03, .02), e(-.155, -.03, -.045), w + H[:, 1] * .05 + V(0, 0, .19), w + H[:, 1] * .05 + V(0, 0, .13), V(-.17, 0, g.r["Z"]((0, 0, 1.21))[2])
    def lines(s, t):
        a, b, c, d, e = s.ends(t); sag = lambda p, q, x: bez([p, (p + q) / 2 - V(0, 0, x), q], 8); r = lambda n: np.full(n, .0011); L = [sag(a, c, .018), sag(b, d, .022), sag(b, e, .004), sag(d, e, .025)]; X = [L[0], L[1], L[3][::-1]]; out = [(p, r(8)) for p in L]
        for i in range(1, 7): out.append((sag(L[0][i], L[1][i], .004), r(8) * .8))
        for i in (1, 3, 5): out.append((sag(L[1][i], L[3][7 - i], .008), r(8) * .8))
        return out
    def apply(s, t): s.T.set(s.lines(t)); a, b, c, d, e = s.ends(t); p = lerp(b, d, .45) - V(0, 0, .022); z = .075 + .035 * math.sin(2.2 * t); q = p + V(.10 * z * math.sin(3.1 * t), 0, -z); s.sp.location = q; s.sp.rotation_euler = (0, .15 * math.sin(3.1 * t), 1.0 * math.sin(.9 * t)); s.th.set([(np.array([p, q + V(0, 0, .010)]), (.0008, .0008))])
def guest(at_=(0, .47, SEATED), age=0.0, seed=5, h=.0036, bib=True, silver_=True):
    have = set(bpy.data.objects); g = HumanRig(lambda p, f: customer(p, f, h), at_, seed=seed, hands=dict(L="fist", R="fist") if silver_ else dict(L="open", R="open")); g.P = {**g.P, "smile": .62, "lids": (36, -32), "brow": (.006, 5, .006, 5)}
    if bib: napkin(g)
    if age: dust([o for o in bpy.data.objects if o not in have], age)
    if silver_: g.fork, g.knife = carry(g, "L", silver(True)), carry(g, "R", silver(False))
    if age >= 1: g.web = Web(g)
    return g


def table_six(age=0.0, at_=(0, 0), r=.46):
    x, y = at_; A = []; n, th = 96, np.linspace(0, 2 * PI, 97)[:-1]; P = [(1e-3, 0, 0), (.5, 0, 0), (.97, 0, 0), (1.0, .004, 0), (1.015, .02, .15), (1.03, .10, .6), (1.05, .25, .9), (1.07, .48, 1), (1.09, .70, 1)]; v = np.concatenate([np.stack([x + r * q * (1 + .045 * w * np.sin(9 * th + .8 * np.sin(2 * th))) * np.cos(th), y + r * q * (1 + .045 * w * np.sin(9 * th + .8 * np.sin(2 * th))) * np.sin(th), TOP - d + 0 * th], 1) for q, d, w in P]); j = np.arange(n); k = (j + 1) % n
    C = np.tile(V(col("#FBF6EC")), (len(v), 1)); up = np.repeat([q <= 1.0 for q, _, _ in P], n); C[up] = lerp(C[up], V(col("#C9C2B4")), .75 * age * (np.clip(.75 + .4 * wob(v[up], .06, 2), 0, 1))[:, None]); mesh("cloth", v, np.concatenate([np.stack([i * n + j, i * n + k, i * n + n + k, i * n + n + j], 1) for i in range(len(P) - 1)]), mat(None, .85, feel="cloth"), C)
    pl = mat("#ffffff" if age < 1 else "#D9D3C6", .15 if age < 1 else .7, coat=.8 if age < 1 else 0); lathe([(.001, .006), (.070, .006), (.080, .010), (.125, .020), (.128, .017), (.078, .002), (.001, .001)], pl, (x, y - .17, TOP)); br = mat("#F1C35A", .25, metal=.8, emit=.15); e = empty((x - .245, y - .225, TOP), (0, 0, .18)); lathe([(.001, 0), (.048, 0), (.048, .008), (.030, .014), (.007, .020), (.006, .060), (.001, .060)], br, parent=e); text("6", .165, br, (0, 0, .115), parent=e, ext=.010)
    c = V(x + .235, y - .175, TOP); H = float(np.interp(age, (0, .33, .66, 1), (.26, .14, .045, .022))); wm = mat(None, .42, sss=.35, radius=.012, coat=.2); lathe([(.001, 0), (.058, 0), (.062, .012), (.056, .012), (.050, .005), (.020, .006), (.018, .022), (.001, .022)], br, c); W = Clay("#FFF1D6"); W.add(cap(c + (0, 0, .012), c + (0, 0, H - .012), .0155)).cut(half(c + (0, 0, H), (0, 0, 1)), k=.004).cut(ell(c + (0, 0, H + .004), (.011, .011, .009)), k=.003); R = np.random.RandomState(3)
    for i in range(int(3 + 9 * age)): a = R.uniform(0, 6.28); l = R.uniform(.25, .9) * H; p = c + V(math.cos(a) * .0155, math.sin(a) * .0155, 0); W.add(cap(p + (0, 0, H - .006), p + (0, 0, H - l), .0035, .0048), k=.004)
    if age >= .3: W.add(ell(c + (0, 0, .012), (.032 + .05 * age, .030 + .045 * age, .012 + .008 * age)), k=.02)
    if age >= 1: W.add(path([c + (.01, -.03, .008), c + (.05, -.12, .006), c + (.075, -.215, -.005), c + (.085, -.262, -.06), c + (.090, -.275, -.22), c + (.092, -.285, -.42), c + (.10, -.30, FLOOR - TOP + .02)], [.050, .046, .042, .034, .026, .030, .050], .03), k=.03).add(ell(c + (.10, -.33, FLOOR - TOP), (.17, .13, .030)), k=.05).add(path([c + (-.02, -.03, .006), c + (-.05, -.14, .006), c + (-.055, -.245, -.012), c + (-.055, -.275, -.12)], [.036, .030, .024, .014], .02), k=.02)
    W.mesh(wm, .0035 if age >= 1 else .002); tubes([(np.array([c + (0, 0, H - .004), c + (.001, 0, H + .010)]), .0014, "#1a1210")], mat(None, .8), 6); fl = Clay("#ffb347").add(cap((0, 0, .012), (0, 0, .040), .0088, .0014)); f = fl.mesh(glowing("#FFB648", 14), .0012); L = point(c + (0, -.02, H + .06), 4.5, "#FFB060", .03); A += [Move(f, lambda t: (c + (0, 0, H + .003), (.10 * drift(t, 3, 1, 2.2), .12 * drift(t, 4, 1, 2.6), 0), (1, 1, 1 + .16 * drift(t, 5, 1, 3.1))))]
    return A


if __name__ == "__main__":
    from series_craigtest import *
    p = argparse.ArgumentParser(); p.add_argument("--out", required=True); p.add_argument("--ages", default="0,.5,1"); p.add_argument("--size", type=float, default=.5); p.add_argument("--samples", type=int, default=8); a = p.parse_args(); D = Path(a.out); D.mkdir(parents=True, exist_ok=True); F = []
    for n, x in enumerate(map(float, a.ages.split(","))):
        reset(); MATS.clear(); t = time.time(); ambient("#3a4a44", .35); dining(2.6); area((-.9, -1.3, 1.0), (0, .3, .15), 38, .5, "#FFE6C4"); area((.9, 1.3, .9), (0, .4, .2), 34, .35, "#FFC27A"); area((.8, -1.1, .2), (0, .3, .1), 8, .7, "#D8E8FF"); T6 = table_six({0: 0, .5: .66, 1: 1}[x]); g = guest(age=x); [o.apply(0) for o in T6]; print(f"BUILD {x} {time.time() - t:.0f}s", flush=True); F.append(snap(g, dict(hands=FISTS, smile=.75, mouth=0, gaze=(6, 2) if x < 1 else (0, 2), head=(0, 6 if x < 1 else 0, 3)), f"guest-{n}", D, ((.10, -1.75, .36), (0, .2, .02), 46), a))
    rows(F, D / "guest.jpg", 3)
