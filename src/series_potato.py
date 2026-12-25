"""The potato as a figure that moves: one build, then bones, springs and lips, like Craig (docs/craig-guide.md).
    p = PotatoRig((.12, 0, 0), seed=3, sprouts=True); p.act([(0, dict(face="worn")), (.5, dict(grin=1, squash=.1))], T); p.say(words, t0); p.apply(t)
Sits on an edge (his seat is at height 0, the edge at y = -.055, legs over it) or stands (stand=True). 0.30 tall without the sprouts, looks towards -Y. sprouts: False = fresh, .35 = first shoots, 1 = four years.
Keys: loc turn squash lean head gaze pupil lids brow mouth smile wide skew press as for Craig and people; grin 0..1 (thirty-two teeth); hands = {L/R: (wrist, palm, shape, fingers)}; feet = {L/R: place}; tear = (left, right) 0 to 1 down the cheek; perk = how far the sprouts stand up."""
from series_ep1 import *

SKIN_, RIM, BROW = "#D2A05C", "#A8722F", "#4A2B12"
OP, MZ, HL = .044, .112, .060
PFACE = dict(worn=dict(lids=((44, -46), (44, -46)), brow=(.000, 17, .000, 17), pupil=1.0, smile=-.55, wide=1.0, skew=0),       # tired and worried, his face since 2021
             plead=dict(lids=((64, -62), (64, -62)), brow=(.007, 26, .007, 26), pupil=1.22, smile=-.35, wide=.95, skew=0),
             done=dict(lids=((17, -42), (17, -42)), brow=(-.003, 0, -.003, 0), pupil=.92, smile=-.12, wide=1.12, skew=0),          # looks at us: you heard that too
             think=dict(lids=((48, -40), (36, -34)), brow=(.010, 4, -.002, -4), pupil=1.0, smile=-.15, wide=.80, skew=.22),
             bright=dict(lids=((74, -66), (74, -66)), brow=(.014, 8, .014, 8), pupil=1.25, smile=.35, wide=1.1, skew=0))


def smooth_ends(P, r):   # a line that gets round ends
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), len(P)); a, b = unit(P[0] - P[1]), unit(P[-1] - P[-2]); k = np.array([.98, .80, .45])
    return np.vstack([[P[0] + a * r[0] * x for x in k], P, [P[-1] + b * r[-1] * x for x in k[::-1]]]), np.concatenate([r[0] * np.sqrt(1 - k ** 2) + 1e-5, r, r[-1] * np.sqrt(1 - k[::-1] ** 2) + 1e-5])
def rings(P, r, seg):   # points of a round strand
    P, r = smooth_ends(P, r); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (0, 1, 0)); a = np.arange(seg) * 2 * PI / seg; c, s = np.cos(a)[:, None], np.sin(a)[:, None]; out = []
    for i in range(len(P)): u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u) + 1e-12; out.append(P[i] + r[i] * (c * u + s * np.cross(T[i], u)))
    return np.concatenate(out)
class Strands:
    """Round strands in one mesh that are laid anew for every picture. first = list of (points, radii); every later list has the same lengths."""
    def __init__(s, first, m, cols, parent=None, seg=12, name="strands"):
        F, C, n = [], [], 0; s.seg = seg; V_ = [rings(P, r, seg) for P, r in first]
        for v, c in zip(V_, cols):
            k = len(v) // seg; j = np.arange(seg); F += [np.stack([n + i * seg + j, n + i * seg + (j + 1) % seg, n + (i + 1) * seg + (j + 1) % seg, n + (i + 1) * seg + j], 1) for i in range(k - 1)]; n += len(v); c = np.array([col(x) for x in (c if isinstance(c, (list, tuple)) else (c, c))]); q = np.linspace(0, 1, k); C.append(np.repeat(np.stack([np.interp(q, np.linspace(0, 1, len(c)), c[:, i]) for i in range(3)], 1), seg, 0))
        s.o = mesh(name, np.concatenate(V_), np.concatenate(F), m, np.concatenate(C), parent)
    def set(s, L): s.o.data.vertices.foreach_set("co", np.concatenate([rings(P, r, s.seg) for P, r in L]).astype(np.float32).ravel()); s.o.data.update()


def potato_skin():
    """Skin with a mouth in it: the opening is worked out in the material from five numbers, so it can take any shape without pulling at the skin. Behind it are a throat and teeth."""
    N = Nodes("potato"); M = N.math; at_ = N.n("Attribute", attribute_name="rest").outputs["Vector"]; x, y, z = N.n("SeparateXYZ", {0: at_}).outputs; v = {k: N.n("Value") for k in ("w", "o", "cu", "sk", "p")}; O = {k: n.outputs[0] for k, n in v.items()}
    u = M("DIVIDE", x, O["w"]); uu = M("MULTIPLY", u, u); arch = M("MAXIMUM", M("SUBTRACT", 1.0, M("POWER", M("ABSOLUTE", u), O["p"])), 0.0); mid = M("ADD", M("ADD", MZ, M("MULTIPLY", M("MULTIPLY", O["cu"], O["w"]), M("SUBTRACT", uu, .35))), M("MULTIPLY", M("MULTIPLY", O["sk"], O["w"]), u)); h = M("MULTIPLY", O["o"], arch)
    up, dn = M("SUBTRACT", M("ADD", mid, M("MULTIPLY", h, .42)), z), M("SUBTRACT", z, M("SUBTRACT", mid, M("MULTIPLY", h, .58))); ins = M("MULTIPLY", M("GREATER_THAN", M("MINIMUM", up, dn), 0.0), M("LESS_THAN", y, -.02))
    nz = lambda sc, d=3: N.n("TexNoise", {"Vector": at_, "Scale": sc, "Detail": d}).outputs[0]; hgt = M("ADD", M("MULTIPLY", nz(55), 1.0), M("ADD", M("MULTIPLY", nz(230), .45), M("MULTIPLY", M("SMOOTH_MIN", nz(95, 1), .42, .06), 2.2)))
    sk = N.n("BsdfPrincipled", {"Base Color": N.n("Attribute", attribute_name="Col").outputs["Color"], "Roughness": M("MULTIPLY_ADD", nz(40), .25, .42), "Normal": N.n("Bump", {"Height": hgt, "Strength": .32, "Distance": .0045}).outputs[0], "Subsurface Weight": .16, "Subsurface Radius": (1.0, .5, .2), "Subsurface Scale": .008, "Coat Weight": .10, "Coat Roughness": .35})
    ins_ = N.n("MixShader", {0: N.n("NewGeometry").outputs["Backfacing"], 1: sk.outputs[0], 2: N.n("BsdfDiffuse", {"Color": (.035, .008, .008, 1)}).outputs[0]}); return N.done(N.n("MixShader", {0: ins, 1: ins_.outputs[0], 2: N.n("BsdfTransparent").outputs[0]})), v
def round_eye():   # warm white, brown iris, a pupil whose size comes from the object colour
    N = Nodes("potato eye"); p = N.n("VectorMath", {0: N.n("TexCoord").outputs["Object"]}, operation="NORMALIZE").outputs[0]; x, y, z = N.n("SeparateXYZ", {0: p}).outputs; r = N.math("SQRT", N.math("ADD", N.math("MULTIPLY", x, x), N.math("MULTIPLY", z, z))); r = N.math("ADD", r, N.math("MULTIPLY", N.math("GREATER_THAN", y, 0.0), 9.0)); pu = N.n("SeparateColor", {0: N.n("ObjectInfo").outputs["Color"]}).outputs[0]
    st = lambda e, w: N.n("MapRange", {0: r, 1: N.math("SUBTRACT", e, w), 2: N.math("ADD", e, w), 3: 1.0, 4: 0.0}, clamp=True).outputs[0]; mix = lambda f, a, b: N.n("Mix", {0: f, 6: a, 7: b}, data_type="RGBA").outputs[2]; rgb = lambda c, k=1: (*[q * k for q in col(c)], 1)
    ir = mix(N.n("MapRange", {0: z, 1: -.5, 2: .5}).outputs[0], rgb("#A8652A"), rgb("#4a2610")); ir = mix(st(N.math("ADD", pu, .15), .02), rgb("#2a1408"), ir); c = mix(st(N.math("ADD", pu, .19), .014), rgb("#fdf6e6"), ir); c = mix(st(pu, .012), c, rgb("#060303")); return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .2, "Coat Weight": 1.0, "Coat Roughness": .02}))


class PotatoRig(Actor):
    P = dict(loc=(0, 0, 0), turn=0, squash=0, lean=(0, 0, 0), head=(0, 0, 0), gaze=(0, 0), lids=(44, -46), brow=(0, 17, 0, 17), pupil=1.0, mouth=0.0, smile=-.4, wide=1.0, skew=0.0, press=0.0, grin=0.0, tear=(0, 0), perk=0.0, twitch=0.0,
             hands=dict(L=((-.045, -.128, .062), (.5, .8, -.1), "relax", (.8, -.1, -.25)), R=((.045, -.128, .062), (-.5, .8, -.1), "relax", (-.8, -.1, -.25))), feet=dict(L=(-.052, -.120, -.085), R=(.052, -.120, -.085)))
    F = dict(loc=(2.8, .6), turn=(3, .6), squash=(5, .30), lean=(3, .42), head=(3.4, .45), gazeL=(11, .9), gazeR=(11, .9), lidL=(9, .65), lidR=(8.4, .65), brow=(6, .45), pupil=(6, .55), mouth=(9, .8), smile=(6, .6), wide=(8, .7), skew=(6, .6), press=(0, 1), grin=(6.5, .42), tear=(1.1, 1), perk=(4, .3), twitch=(0, 1), handL=(4.2, .45), handR=(4.5, .45), curlL=(6, .6), curlR=(6, .6), footL=(1.7, .25), footR=(1.9, .25))
    STRAIGHT = ("press", "mouth", "gazeL", "gazeR", "lidL", "lidR", "tear", "twitch", "pupil"); blink_at = (); blinks = CraigRig.blinks
    def expand(s, k, v):
        two = lambda x: x if hasattr(x[0], "__len__") else (x, x)
        if k == "face": return sum((s.expand(a, b) for a, b in PFACE[v].items()), [])
        if k in ("gaze", "lids"): v = two(v); n = "gaze" if k == "gaze" else "lid"; return [(n + "L", v[0]), (n + "R", v[1])]
        if k == "hands": return [("hand" + q, np.ravel(V(x[0]).tolist() + sum([unit(y).tolist() for y in x[1:] if not isinstance(y, str)], []))) for q, x in v.items()] + [("curl" + q, V(CURL[y])) for q, x in v.items() for y in x if isinstance(y, str)]
        if k == "feet": return [("foot" + q, V(x)) for q, x in v.items()]
        return [(k, v)]
    def __init__(s, at=(0, 0, 0), seed=0, sprouts=1.0, size=1.0, h=.0022, stand=False):
        super().__init__(seed); s.at, s.size, s.er = V(at), size, .0315; s.root = empty(at, size=size); s.up = empty(parent=s.root); C = Clay(SKIN_)
        wide = lambda p: Prim(p.f, p.lo - .08, p.hi + .08)   # soft joins reach far: tell the clay so, or it leaves a flat spot
        C.add(wide(ell((0, .004, .135), (.112, .092, .135)))).add(wide(ell((.016, .004, .225), (.086, .080, .088))), k=.07).add(wide(ell((-.075, .0, .085), (.045, .060, .050))), k=.05).add(wide(ell((.082, .010, .150), (.035, .050, .045))), k=.05).add(wide(ell((.012, .006, .290), (.038, .040, .054))), k=.045)
        body = Clay(); body.ops = list(C.ops); fy = lambda x, z: body.front(x, z); s.eo = {}
        for q, n, z in ((-1, "L", .203), (1, "R", .206)): x = q * .040; o = V(x + .004, float(fy(x, z)) + s.er * .30, z); s.eo[n] = o; C.add(ell(o + (0, .006, 0), s.er * 1.10), k=.022); C.tint(ell(o + (0, 0, -.012), (s.er * 1.42, .08, s.er * 1.35)), "#A9743C", .022, .75)
        C.bump(lambda P: (.0048 * wob(P, .060, 3) + .0014 * wob(P, .018, 4)) * np.clip(np.min([np.linalg.norm((P - o) * (1, .5, 1), axis=1) for o in s.eo.values()], 0) / .05 - .5, .15, 1))
        for x, z, r in ((-.082, .160, .008), (.070, .055, .009), (-.052, .042, .007), (.022, .272, .008), (.092, .112, .007)):   # his other eyes: small dents with a dark rim
            y = float(C.front(x, z)); C.cut(ell((x, y - r * .25, z), (r * 1.25, r * .75, r * .7)), "#7A4B1E", .006)
        C.tint(free(lambda P: dots(P, .026, 5, .04, .15) - .0004, *anything), "#8A5A28", .003, .75); C.tint(half((0, 0, .035), (0, .2, -1)), "#8B5F30", .05, .55); C.tint(half((0, 0, .262), (0, 0, 1)), "#A9A552", .05, .55 * min(sprouts, 1)); [C.tint(ell((q * .078, -.07, .150), (.026, .05, .018)), "#D9703C", .024, .45) for q in (-1, 1)]
        m, s.hole = potato_skin(); s.body = C.mesh(m, h, s.up, "potato"); s.gx, s.gz = np.linspace(-.105, .105, 43), np.linspace(.03, .27, 49); X, Z = np.meshgrid(s.gx, s.gz, indexing="ij"); s.gy = np.array([C.front(X[:, i], Z[:, i]) for i in range(len(s.gz))]).T; s.gy = np.where(s.gy > .02, .02, s.gy)
        # throat, tongue, teeth
        t = np.linspace(.02, PI / 2, 12); y0 = float(s.y(0, MZ)); s.bag = lathe([(max(math.cos(a), 1e-3), math.sin(a)) for a in t], mat("#5a1216", .55, sss=.1), (0, y0 + .020, MZ - .004), (-PI / 2, 0, 0), s.up, 40); s.bag.modifiers.clear(); s.bag.scale = (.074, .040, .046); me = s.bag.data; [setattr(v, 'co', (v.co.x, v.co.y, v.co.z + (float(s.y(v.co.x * .074, MZ - v.co.y * .040)) - y0 - .004) / .046)) for v in me.vertices]; s.tongue = ball(1, mat("#C4524E", .35, coat=.5, sss=.2, radius=.006), parent=s.up, n=24); s.teeth = [s.row(1), s.row(-1)]
        lm = mat(None, .42, sss=.15, radius=.006, coat=.15); s.lips = Strands(s.liplines(0, 1, 0, 0, 0, 0), lm, ["#9C6229", "#A96C30"], s.up, 12, "lips")
        E = round_eye(); lidm = mat("#B9803F", .5, sss=.12, radius=.006, feel="skin"); s.eye = {n: ball(s.er, E, o, parent=s.up, n=48) for n, o in s.eo.items()}; s.gl = {n: [ball(s.er * k, glowing("#ffffff", 2.6), parent=s.up, n=14) for k in (.19, .09)] for n in s.eo}; s.lids = {n: (lid(s.er, lidm, s.up, 1.11), lid(s.er, lidm, s.up, 1.10)) for n in s.eo}; s.brows = Strands(s.browlines((0, 17, 0, 17)), mat(None, .7, feel="hair"), [BROW] * 2, s.up, 10, "brows")
        limb = mat(None, .55, sss=.12, radius=.006, feel="skin"); c1, c2 = "#B9813F", "#C99250"; s.sh = {q: V(i * .100, float(s.y(i * .092, .128)) + .030, .128) for q, i in (("L", -1), ("R", 1))}; s.hip = {q: V(i * .046, -.052, .026) for q, i in (("L", -1), ("R", 1))}; s.legl = (.112, .112) if stand else (.082, .092)
        if stand: s.P = {**s.P, "feet": dict(L=(-.048, -.028, -.10), R=(.048, -.028, -.10))}
        s.stand = stand; k = {**{a: b for x, v in s.P.items() for a, b in s.expand(x, v)}}; s.arms = Strands(s.armlines(k), limb, [c1, c1] + [c2] * 10, s.up, 10, "arms"); s.palm = {q: ball((HL * .26, HL * .33, HL * .15), limb_, parent=s.up, n=24) for q in "LR" for limb_ in (mat(c2, .55, sss=.12, radius=.006, feel="skin"),)}; s.legs = Strands(s.leglines(k), limb, [c1, c1], s.up, 10, "legs"); s.foot = {q: Clay(c1).add(ell((0, -.012, 0), (.021, .034, .014))).add(ell((0, .006, .004), (.015, .018, .015)), k=.012).mesh(limb, .0018, s.up, "foot") for q in "LR"}
        s.drops = {n: ball(1, mat("#cfeeff", .04, coat=1, emit=.45), parent=s.up, n=20) for n in s.eo}
        # sprouts: thin pale shoots out of his dents, every point on its own spring
        s.sp = []; L_ = ((-.062, .010, .250, -.62, .10, .8, .165, .030), (-.020, .020, .292, -.30, .05, 1, .150, -.026), (.022, .000, .306, .06, -.10, 1, .215, .034), (.060, .012, .288, .42, .10, .9, .170, -.030), (.092, .010, .222, .95, .05, .55, .130, .030), (-.100, .012, .170, -1, .05, .40, .105, -.024))
        for x, y, z, dx, dy, dz, l, cu in L_ if sprouts else ():
            l *= sprouts; d = unit((dx, dy, dz)); sd = unit(np.cross(d, (0, 1, 0))); k = np.linspace(0, 1, 13); s.sp.append(V(x, y, z - .012) + d * (k * l)[:, None] + sd * (cu * sprouts * np.sin(k * 4.6 + x * 30))[:, None] * k[:, None] ** .7 + V(0, 0, 1) * (-.10 * l * k ** 3)[:, None])
        if s.sp: s.sprouts = Strands([(p, np.linspace(.0072, .0034, 13) * (.6 + .4 * sprouts)) for p in s.sp], mat(None, .38, sss=.25, radius=.006, coat=.2), [["#D9C08A", "#D8DBA0", "#A9C860"]] * len(s.sp), s.up, 10, "sprouts"); lf = Clay("#7DB043"); lf.add(ell((0, 0, .013), (.0085, .0030, .014))).cut(ell((0, -.005, .013), (.0012, .0032, .012)), "#5c8f2e", .002); f0 = lf.mesh(mat(None, .4, coat=.3, sss=.15, radius=.005), .0012, s.up, "leaf"); s.leaf = []
        for i, p in enumerate(s.sp):
            for j, (n, tw, a, k) in enumerate(((12, 0, .15, 1.15), (12, 2.4, .9, .95), (12, 4.4, 1.0, .9), (8, 1.0 + i, 1.1, .75))[:4 if sprouts > .5 else 2]): o = f0 if not s.leaf else f0.copy(); (s.leaf and bpy.context.scene.collection.objects.link(o)); s.leaf.append((o, i, n, tw, a, k * (.6 + .5 * sprouts)))
    def y(s, x, z):   # the front of his face, from a table
        a = np.clip((np.asarray(x, float) - s.gx[0]) / (s.gx[1] - s.gx[0]), 0, len(s.gx) - 1.001); b = np.clip((np.asarray(z, float) - s.gz[0]) / (s.gz[1] - s.gz[0]), 0, len(s.gz) - 1.001); i, j = a.astype(int), b.astype(int); a, b = a - i, b - j; g = s.gy; return (g[i, j] * (1 - a) + g[i + 1, j] * a) * (1 - b) + (g[i, j + 1] * (1 - a) + g[i + 1, j + 1] * a) * b
    @staticmethod
    def shape(op, wi, cu, sk, gr): g = np.clip(gr, -.1, 1.07); return dict(w=lerp(.034 * wi, .072, g), o=max(lerp(.0016 + op * OP, .050, g), .0012), cu=lerp(cu, .50, g), sk=sk * (1 - g), p=lerp(2.4, 3.4, np.clip(g, 0, 1)))
    def edge(s, u, q, m): a = np.maximum(1 - np.abs(u) ** m["p"], 0); return MZ + m["cu"] * m["w"] * (u * u - .35) + m["sk"] * m["w"] * u + (.42 if q > 0 else -.58) * m["o"] * a
    def liplines(s, op, wi, cu, sk, pr, gr):
        m = s.shape(op, wi, cu, sk, gr); u = np.sin(np.linspace(-1, 1, 25) * PI / 2); L = []; pout = max(1 - wi, 0) * (1 - np.clip(gr, 0, 1))
        for q, r0 in ((1, .0036), (-1, .0048)): r = r0 * (1 + .7 * pout) * (1 - .35 * pr) * (.45 + .55 * np.maximum(1 - np.abs(u) ** 4, 0)); x = u * m["w"]; z = s.edge(u, q, m) + q * r * .55; L.append((np.stack([x, s.y(x, z) + r * (.25 + .5 * pr) - .010 * pout * (1 - u * u), z], 1), r))
        return L
    def browlines(s, b):
        L = []
        for i, (q, n) in enumerate(((-1, "L"), (1, "R"))): dz, an = b[i * 2:i * 2 + 2]; k = np.linspace(-1, 1, 9); x = s.eo[n][0] + k * .026 * math.cos(math.radians(an)); z = s.eo[n][2] + s.er * 1.36 + dz - q * k * .026 * math.sin(math.radians(an)) - .005 * k * k; L.append((np.stack([x, s.y(x, z) - .006, z], 1), .0066 * (1 - .45 * np.maximum(q * k, 0) ** 2)))
        return L
    def armlines(s, k):
        L, T = [], []; s.H = {}
        for i, q in ((-1, "L"), (1, "R")):
            h = V(k["hand" + q]); a = s.sh[q]; e, w = elbow(a, h[:3], .080, .080, (i, .15, -.55)); d = unit(h[6:9]); n = unit(h[3:6] - d * (h[3:6] @ d)); s.H[q] = (w, d, n, i); L.append((bez([a - V(i * .02, 0, 0), a, lerp((a + w) / 2, e, .86), w, w + d * HL * .12], 15), np.linspace(.0105, .0078, 15)))
            for P, r, _ in digits(w, d, n, i, HL, V(k["curl" + q]), 1.4): T.append((np.array(P), np.array(r) * 1.12))
        return L + T
    def leglines(s, k):
        L = []; s.K = {}
        for i, q in ((-1, "L"), (1, "R")): kn, f = elbow(s.hip[q], V(k["foot" + q]), *s.legl, (i * .15, -1, .75)); s.K[q] = f; h = s.hip[q]; L.append((bez([h + V(0, .02, 0), h, kn, f], 14), np.linspace(.0125, .0088, 14)))
        return L
    def row(s, q):   # sixteen teeth on the bow of the grin, wide ones in the middle, with gum above or below
        W = np.array([1.42, 1.14, 1.16, 1.00, .92, .84, .70, .58]); H = np.array([1.08, .98, 1.04, .94, .90, .84, .76, .66]); W = np.concatenate([W[::-1], W]); H = np.concatenate([H[::-1], H]); X = np.linspace(-.0735, .0735, 200); m = s.shape(0, 1, 0, 0, 1); zc = lambda x: MZ + m["cu"] * m["w"] * ((x / m["w"]) ** 2 - .35) - .001; Y = s.y(X, zc(X)) + .009 + .010 * (X / .072) ** 4; A = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]); W = W / W.sum() * A[-1]; e = np.concatenate([[0], np.cumsum(W)]); T = Clay("#FFFBF0"); G = []; hh = .0245 if q > 0 else .0215
        for i in range(16): a = (e[i] + e[i + 1]) / 2; x, y = np.interp(a, A, X), np.interp(a, A, Y); an = math.atan2(np.interp(a + .001, A, Y) - np.interp(a - .001, A, Y), np.interp(a + .001, A, X) - np.interp(a - .001, A, X)); h = hh * H[i]; T.add(rbox((x, y, zc(x) + q * h / 2), (W[i] * .497, .0048, h / 2), .0034, (0, 0, an), -.05 * q), k=.0003); G.append((x, y, zc(x) + q * h * .98))
        T.add(path(V(G) + (0, 0 if q > 0 else .013, q * .003), .0062 if q > 0 else .0090, .002), "#D5686A", k=.0035, kc=.0012); e_ = empty(parent=s.up); T.mesh(mat(None, .12, coat=1, sss=.12, radius=.003), .0011, e_, "teeth"); return e_
    def body_at(s, t):
        A, S = s.alive, s.seed * 23 + 3; sq = s.g("squash", t) + A * .011 * math.sin(2 * PI * (.45 * t + S * .1)); R = Matrix.LocRotScale(Vector(s.at + s.g("loc", t)), Euler((0, 0, math.radians(s.g("turn", t)))), Vector((s.size,) * 3)); l = [math.radians(a + b + A * drift(t, S + i, (1.0, 1.2, .9)[i], .4)) for i, (a, b) in enumerate(zip(s.g("lean", t), s.g("head", t)))]
        return R, Matrix.LocRotScale(None, Euler(l), Vector((1 - sq * .55, 1 - sq * .55, 1 + sq))), sq
    def simulate(s):
        if not s.sp: return
        n = len(s.B["loc"]); t = np.arange(n) / HZ - .6; W = np.array([np.array((lambda q: q[0] @ q[1])(s.body_at(x))) for x in t]); s.sim = []
        for i, p in enumerate(s.sp):
            m = len(p); k = np.linspace(0, 1, m); pk = np.array([at(s.B["perk"], x)[0] for x in t]); D = np.diff(p, axis=0); ld = np.linalg.norm(D, axis=1)[:, None]; D = (D / ld)[None] + pk[:, None, None] * V(0, 0, 1.1) * np.clip(np.arange(1, m) / 5, 0, 1)[None, :, None]; D = D / np.linalg.norm(D, axis=2, keepdims=True) * ld[None]; L = p[0] + np.concatenate([np.zeros((n, 1, 3)), np.cumsum(D, 1)], 1); L[:, :, 0] += .010 * s.alive * (k ** 1.6)[None] * np.array([drift(x, s.seed * 23 + 50 + i, 1, .5) for x in t])[:, None]; G = np.einsum("tij,tnj->tni", W[:, :3, :3], L) + W[:, None, :3, 3]
            ln = np.linalg.norm(np.diff(p, axis=0), axis=1) * s.size; h = m // 2; Lg = ln.sum(); o = [G[0][h].copy(), G[0][-1].copy()]; u = [np.zeros(3), np.zeros(3)]; out = np.empty_like(G); k2 = k[:, None]
            for a in range(n):   # two springs, one in the middle and a slower one at the tip; everything between them is one smooth bend, so nothing can fold
                E = []
                for j, (c, f, z, top) in enumerate(((h, 6.2 + .5 * (i % 3), .26, .16), (-1, 3.0 + .3 * (i % 3), .20, .55))):
                    w = 2 * PI * f
                    for _ in range(2): u[j] = u[j] + (w * w * (G[a, c] - o[j]) - 2 * z * w * u[j]) / HZ / 2; o[j] = o[j] + u[j] / HZ / 2
                    e = o[j] - G[a, c]; E.append(e * min(1, top * Lg / (np.linalg.norm(e) + 1e-9)))
                X = G[a] + (8 * E[0] - E[1]) * k2 ** 2 + (2 * E[1] - 8 * E[0]) * k2 ** 3; D = np.diff(X, axis=0); out[a] = X[0] + np.vstack([[0, 0, 0], np.cumsum(D / (np.linalg.norm(D, axis=1)[:, None] + 1e-9) * ln[:, None], 0)])
            I = np.linalg.inv(W); s.sim.append(np.einsum("tij,tnj->tni", I[:, :3, :3], out) + I[:, None, :3, 3])
    def apply(s, t):
        R, U, sq = s.body_at(t); s.root.matrix_basis, s.up.matrix_basis = R, U; A, S = s.alive, s.seed * 23 + 3; g = s.g; gr = float(g("grin", t)); op = max(g("mouth", t), 0) * (1 - np.clip(gr, 0, 1)); cu = g("smile", t) + A * drift(t, S + 20, .04); wi, sk, pr = g("wide", t), g("skew", t), g("press", t); m = s.shape(op, wi, cu, sk, gr)
        for k, n in s.hole.items(): n.outputs[0].default_value = float(m[k])
        s.lips.set(s.liplines(op, wi, cu, sk, pr, gr)); s.tongue.hide_render = bool(op < .12); s.tongue.location = (0, float(s.y(0, MZ)) + .026, MZ - m["o"] * .60); s.tongue.scale = (.022 * wi, .018, .003 + op * .010)
        for e, q_ in zip(s.teeth, (1, -1)): z_ = float(np.clip(1 - gr, 0, 1)); e.location = (0, .024 * z_, .012 * z_ if q_ < 0 else 0); [setattr(o, "hide_render", bool(gr < .06)) for o in e.children]
        k = {a: at(b, t) for a, b in s.B.items()}; j = A * np.array([drift(t, S + 30 + i, .003 if i < 3 else .04, .55) for i in range(9)]); k["handL"] = k["handL"] + j; k["handR"] = k["handR"] + j[::-1][[6, 7, 8, 3, 4, 5, 0, 1, 2]] * ([1] * 9)
        s.arms.set(s.armlines(k)); [place(s.palm[q], frame(x=np.cross(n, d) * i, y=d), w + d * HL * .30) for q, (w, d, n, i) in s.H.items()]
        for q in "LR": s.palm[q].matrix_basis = s.palm[q].matrix_basis @ Matrix.Diagonal((HL * .27, HL * .34, HL * .16, 1)); k["foot" + q] = k["foot" + q] + ((0, 0, 0) if s.stand else A * V(drift(t, S + 41, .004), .014 * math.sin(2 * PI * .8 * t + (q == "L") * 2.6), 0))
        s.legs.set(s.leglines(k)); [place(s.foot[q], rot((.55 if not s.stand else 0, 0, (-.18 if q == "L" else .18) * -1)), s.K[q] + V(0, -.004, -.008)) for q in "LR"]
        b = V(g("brow", t)) + A * V(drift(t, S + 44, .0012, .5), 0, drift(t, S + 45, .0012, .5), 0); bl = s.blinks(t); b = b + V(-.004, 0, -.004, 0) * bl; s.brows.set(s.browlines(b)); td = g("tear", t); pu = g("pupil", t)
        for i, n in enumerate("LR"):
            ul, ll = g("lid" + n, t); gx, gy = g("gaze" + n, t) + A * V(1.4 * round(drift(t, S + 60, 1, .8)), round(drift(t, S + 61, 1, .7))); tw = g("twitch", t) * (i == 1) * (.5 + .5 * math.sin(2 * PI * 13 * t)); ul, ll = lerp(ul + gy * .45, -6, max(bl, tw * .5)), lerp(ll, -10, max(bl, tw * .3)); a, c = lid_turn(ul, ll); o = s.eo[n]; place(s.lids[n][0], a, o); place(s.lids[n][1], c, o); E = s.eye[n]; E.rotation_euler = (math.radians(-gy), 0, math.radians(gx)); E.color = (min(.40 * pu, .62), 0, 0, 1)
            for x, (d, h_) in zip(s.gl[n], (((-.40, -.82, min(.44, math.sin(math.radians(max(ul - 14, 2))))), ul < 18), ((.40, -.84, -.34), bl > .3))): x.location = o + unit(d) * s.er * .985; x.hide_render = bool(h_)
            v = float(td[i]); D = s.drops[n]; D.hide_render = bool(v < .02 or v > .97); q = -1 if n == "L" else 1; x, z = o[0] + q * (.012 + .012 * v), o[2] - s.er * .86 - v * .105; D.location = (x, float(s.y(x, z)) - .004, z); e = min(v * 14, 1); D.scale = (.0085 * e, .0065 * e, (.0115 + .003 * math.sin(v * 3)) * e)
        if s.sp:
            P = [at(q, t) for q in s.sim]; s.sprouts.set([(p, np.linspace(.0072, .0034, 13)) for p in P])
            for o, i, n, tw, a, z in s.leaf: p = P[i]; d = unit(p[n] - p[n - 2]); e = unit(np.cross(d, (0, 1, .2))); f = np.cross(d, e); sd = math.cos(tw) * e + math.sin(tw) * f; q = unit(d * math.cos(a) + sd * math.sin(a)); M = frame(x=unit(np.cross((0, -1, 0), q)), z=q); place(o, M * z, p[n])
        for f in s.after: f(s, t)


if __name__ == "__main__":   # python src/series_potato.py --out DIR [--only worn,grin]: his faces on one sheet
    from series_craigtest import *
    p = argparse.ArgumentParser(); p.add_argument("--out", required=True); p.add_argument("--only", default=""); p.add_argument("--size", type=float, default=.4); p.add_argument("--samples", type=int, default=8); p.add_argument("--sprouts", type=float, default=1); a = p.parse_args(); D = Path(a.out); D.mkdir(parents=True, exist_ok=True); reset(); ambient("#5a4a78", .5); t = time.time()
    area((-.8, -1.1, .9), (0, 0, .2), 22, .4, "#ffe3bd"); area((.7, .6, .7), (0, 0, .25), 14, .3, "#ff7ac8"); area((.6, -1, .2), (0, 0, .2), 5, .6, "#cfd8ff"); box((3, .8, .5), mat("#7c2157", .3, coat=.5), (0, .345, -.25)); box((5, .1, 4), mat("#2c1a4a", .8), (0, 1.4, 0)); P = PotatoRig(seed=3, sprouts=a.sprouts); print(f"BUILD {time.time() - t:.0f}s", flush=True)
    up = dict(L=((-.165, -.070, .175), (0, -.4, 1), "open", (-.5, -.2, .8)), R=((.165, -.070, .175), (0, -.4, 1), "open", (.5, -.2, .8))); Q = dict(worn=dict(face="worn", tear=(.35, 0)), plead=dict(face="plead", mouth=.7, hands=up), done=dict(face="done"), think=dict(face="think", gaze=(-14, 12)), oh=dict(face="bright", mouth=.8, wide=.6), grin=dict(face="bright", grin=1, squash=.05, perk=.7, hands=up)); only = a.only.split(",") if a.only else list(Q)
    rows([snap(P, Q[k], k, D, ((-.04, -1.05, .27), (0, 0, .185), 62), a) for k in only], D / "potato.jpg", 3)
