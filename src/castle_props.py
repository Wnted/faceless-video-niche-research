"""Castle in a haystack: props and sets without people. Metres, x right, y away from us, z up; every prop faces -y (towards the camera).
    import castle_props as P; t = P.YearTower((.35, -1.8)); t.set(pos=2.5, steps=2, stays=0)   # may be called for every frame
Seven silent test pictures and a sheet of all props:
    taskset -c 3 python3 src/castle_props.py --pic 13 --out DIR [--scale .5] [--samples 32]      --pic: 13 14 15 18 24 28 29 or the name of a prop view (see VIEWS)
"""
import argparse, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
try: import castle_base as B
except ImportError: import castle_b_kit as B
K = B.K; bpy = K.bpy; PI = math.pi; V = B.V; Nodes = K.Nodes; box, cyl, ball, tubes, lathe, empty, text, mesh = K.box, K.cyl, K.ball, K.tubes, K.lathe, K.empty, K.text, K.mesh
noise, ramp, mix, tint, bump, attr, rgb, memo, col = B.noise, B.ramp, B.mix, B.tint, B.bump, B.attr, B.rgb, B.memo, K.col


# ================================================================ surfaces
def rest(N):   # texture position, shifted for every object so that no two planks are alike
    return N.n("VectorMath", {0: attr(N, "rest"), 1: N.n("VectorMath", {0: N.n("ObjectInfo").outputs["Random"], 1: (7.3, 3.1, 5.7)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
def grainy(along, a, b): return tuple(a if i == along else b for i in range(3))


@memo
def paint_mat(c="#8f2b22", wood="#8d6d49", wear=.5, along=2, fade=.35, dirt=.6, rough=.55, chalk="#c9a48e"):
    """Old gloss paint on wood: sun-bleached patches, flakes that show grey wood, mud splashed up from the ground. wear 0 to 1."""
    N = Nodes("paint"); v = rest(N); big = noise(N, v, 2.3, 5, rough=.6); g = noise(N, v, 1, 6, grainy(along, 4, 60), 1.0)
    k = tint(N, rgb(c), noise(N, v, 11, 5), .80, 1.18); k = mix(N, N.math("MULTIPLY", ramp(N, big, [(.42, 0.0), (.72, 1.0)]), fade), k, rgb(chalk))
    f = N.math("ADD", N.math("MULTIPLY", noise(N, v, 1, 8, grainy(along, 5, 13), .5, .68), .72), N.math("MULTIPLY", g, .28)); e = .70 - .19 * wear
    flake = ramp(N, f, [(e, 0.0), (e + .012, 1.0)]); edge = ramp(N, f, [(e - .022, 0.0), (e - .004, .8)])
    wd = mix(N, g, rgb(wood, .42), rgb(wood, 1.12)); k = mix(N, edge, k, rgb("#d3c3a2")); k = mix(N, flake, k, wd)
    z = N.n("SeparateXYZ", {0: N.n("NewGeometry").outputs["Position"]}).outputs[2]; m = N.n("MapRange", {0: N.math("ADD", z, N.math("MULTIPLY", noise(N, v, 9, 5), -.55)), 1: -.10, 2: .22, 3: dirt, 4: 0.0}, clamp=True).outputs[0]; k = mix(N, m, k, rgb("#6a5236"))
    h = N.math("ADD", N.math("MULTIPLY", flake, -1.0), N.math("MULTIPLY", g, .35)); return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": N.math("MULTIPLY_ADD", N.math("MAXIMUM", flake, m), .3, rough), "Specular IOR Level": .4, "Normal": bump(N, h, .75, .004)}))


@memo
def wood_mat(dark="#a27a48", light="#dcb983", s=1.0, along=0, rough=.42, coat=.25, knots=.5):
    """Clean planed wood, pale oak by default."""
    N = Nodes("wood"); v = rest(N); g = noise(N, v, s, 5, grainy(along, 1.6, 34), .9); p = noise(N, v, s, 4, grainy(along, 9, 230)); w = noise(N, v, s, 3, grainy(along, .7, 5), 1.5)
    c = mix(N, ramp(N, g, [(.30, 0.0), (.70, 1.0)]), rgb(dark), rgb(light)); c = tint(N, c, w, .72, 1.25); c = tint(N, c, p, .78, 1.20)
    if knots: c = mix(N, N.math("MULTIPLY", ramp(N, noise(N, v, s, 2, grainy(along, 1.5, 7)), [(.68, 0.0), (.78, 1.0)]), knots), c, rgb(dark, .45))
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": N.math("MULTIPLY_ADD", p, .25, rough - .1), "Coat Weight": coat, "Coat Roughness": .25, "Specular IOR Level": .4, "Normal": bump(N, p, .25, .002)}))


@memo
def floor_mat(a="#c9a06a", b="#a97f4c", board=(1.5, .16), gloss=.32):   # oak boards that run along y
    N = Nodes("floor"); v = attr(N, "rest"); x, y, z = N.n("SeparateXYZ", {0: v}).outputs; u = N.n("CombineXYZ", {0: y, 1: x}).outputs[0]
    t = N.n("TexBrick", {"Vector": u, "Color1": rgb(a), "Color2": rgb(b), "Mortar": rgb("#3b2613"), "Scale": 1.0, "Mortar Size": .0025, "Mortar Smooth": .3, "Bias": -.1, "Brick Width": board[0], "Row Height": board[1]}, offset=.37)
    g = noise(N, v, 1, 6, (38, 2.2, 1), .8); c = tint(N, t.outputs[0], g, .62, 1.30); c = tint(N, c, noise(N, v, 1, 3, (170, 6, 1)), .85, 1.15); w = noise(N, v, 1.1, 5)
    return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": N.math("MULTIPLY_ADD", w, .35, gloss - .08), "Specular IOR Level": .5, "Normal": bump(N, N.math("ADD", N.math("MULTIPLY", t.outputs[1], -1.0), N.math("MULTIPLY", g, .15)), .5, .003)}))


@memo
def wall_mat(c="#fdeccb"):   # painted plaster indoors
    N = Nodes("wall"); v = attr(N, "rest"); k = tint(N, rgb(c), noise(N, v, 1.3, 5), .90, 1.07); return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .85, "Specular IOR Level": .25, "Normal": bump(N, noise(N, v, 34, 5), .18, .004)}))


@memo
def metal_mat(c="#c9973c", rough=.28, tarnish=.5, dark="#4a3517", metal=1.0):   # brass by default, tarnished in the hollows
    N = Nodes("metal"); v = rest(N); a = noise(N, v, 13, 6); m = N.math("MULTIPLY", ramp(N, a, [(.45, 0.0), (.70, 1.0)]), tarnish)
    return N.done(N.n("BsdfPrincipled", {"Base Color": mix(N, m, rgb(c), rgb(dark)), "Metallic": metal, "Roughness": N.math("MULTIPLY_ADD", m, .45, rough), "Normal": bump(N, noise(N, v, 90, 4), .10, .003)}))


@memo
def paper_mat(c="#f3ecd9", dirt=.35):
    N = Nodes("paper"); v = attr(N, "rest"); k = mix(N, N.math("MULTIPLY", ramp(N, noise(N, v, 5, 6), [(.45, 0.0), (.75, 1.0)]), dirt), rgb(c), rgb("#b79a68")); d = N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .8, "Specular IOR Level": .2, "Normal": bump(N, noise(N, v, 7, 4), .5, .012)})
    return N.done(N.n("MixShader", {0: .12, 1: d.outputs[0], 2: N.n("BsdfTranslucent", {"Color": k}).outputs[0]}))


@memo
def cloth_mat(c="#7a2a22", weave=90, sheen=.3, wear=.3, worn=0.0):   # worn: 0 to 1, how much is rubbed pale
    N = Nodes("cloth"); v = attr(N, "rest"); w = N.math("ADD", N.n("TexWave", {"Vector": v, "Scale": weave, "Distortion": .8, "Detail": 1.0}, bands_direction="X").outputs[1], N.n("TexWave", {"Vector": v, "Scale": weave, "Distortion": .8, "Detail": 1.0}, bands_direction="Z").outputs[1])
    k = tint(N, rgb(c), noise(N, v, 4, 5), 1 - wear, 1 + wear); k = tint(N, k, w, .85, 1.12)
    if worn: k = mix(N, N.math("MULTIPLY", ramp(N, N.math("ADD", N.math("MULTIPLY", noise(N, v, 4.2, 7, rough=.65), .8), N.math("MULTIPLY", noise(N, v, 60, 3), .2)), [(.30, 0.0), (.85, 1.0)]), worn), k, rgb("#b08a70"))
    return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .9, "Specular IOR Level": .2, "Sheen Weight": sheen * .35, "Sheen Tint": rgb(c), "Normal": bump(N, N.math("ADD", w, noise(N, v, 160, 3)), .35, .003)}))


class Lamp:
    """A surface that can be switched on: .set(0 to 1) for every frame. off: its colour when dark, on: the light, power: how strong, spot: (x, z, radius) of the bulb behind the glass."""
    def __init__(s, off="#26352d", on="#2fe05a", power=3.0, spot=None, rough=.25, coat=.5, edge=.45, name="lamp", metal=0.0):
        N = Nodes(name); v = attr(N, "rest"); s.v = N.n("Value"); s.v.outputs[0].default_value = 0.0; k = s.v.outputs[0]; st = N.math("MULTIPLY", k, power)
        if spot: x, y, z = N.n("SeparateXYZ", {0: v}).outputs; d = N.math("SQRT", N.math("ADD", N.math("POWER", N.math("SUBTRACT", x, spot[0]), 2.0), N.math("POWER", N.math("SUBTRACT", z, spot[1]), 2.0))); st = N.math("MULTIPLY", st, N.n("MapRange", {0: d, 1: 0.0, 2: spot[2], 3: 1.0, 4: edge}, clamp=True, interpolation_type="SMOOTHSTEP").outputs[0])
        c = tint(N, rgb(off), noise(N, v, 14, 4), .75, 1.25); c = mix(N, N.math("MULTIPLY", ramp(N, noise(N, v, 6, 6), [(.5, 0.0), (.8, 1.0)]), .25), c, rgb("#8c7c5c")); c = mix(N, N.math("MULTIPLY", k, .8), c, rgb("#020402"))   # dust on the glass; when it is lit the sun may not bleach it
        s.m = N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": rough, "Coat Weight": coat, "Coat Roughness": .12, "Metallic": metal, "Emission Color": rgb(on), "Emission Strength": st})); s.set(0)
    def set(s, v): s.v.outputs[0].default_value = float(v); return s


# ================================================================ the year tower
LEVEL = lambda k: .45 + .3625 * k   # height of START (0) and of the years 1 to 4
BELL = (-.51, -.17, 1.835)   # where the bell of the short tower hangs; its middle is 0.085 lower


def little_castle(w=.27, parent=None, m=None):
    """The rider on the tower: a cast toy castle with two round towers, a dark gable and a flag. Origin: middle of its foot."""
    g = empty(parent=parent); s = w / .27; e = empty(parent=g, size=s); st = m or cast_stone(); dk = paint_mat("#4a2f20", wear=.2, dirt=0); roof = paint_mat("#7d3325", wear=.25, dirt=0)
    for sg in (-1, 1):
        lathe([(1e-4, 0), (.049, 0), (.046, .012), (.043, .016), (.041, .165), (.050, .176), (.050, .192), (.030, .192), (.030, .186), (1e-4, .186)], st, (sg * .090, 0, 0), parent=e, n=32)
        for i in range(7): a = i * 2 * PI / 7 + .22; box((.017, .013, .026), st, (sg * .090 + .043 * math.cos(a), .043 * math.sin(a), .204), (0, 0, a + PI / 2), e, .003)
        box((.011, .006, .040), dk, (sg * .090, -.0415, .118), parent=e, bev=.002); box((.026, .006, .010), dk, (sg * .090, -.0412, .120), parent=e, bev=.002)
    box((.120, .062, .120), st, (0, .004, .060), parent=e, bev=.003)
    mesh("gable", [(-.066, -.028, .118), (.066, -.028, .118), (0, -.028, .196), (-.066, .036, .118), (.066, .036, .118), (0, .036, .196)], [(0, 1, 2), (4, 3, 5), (0, 3, 4, 1)], st, None, e, False)
    for sg in (-1, 1): l = math.hypot(.072, .085); box((l + .008, .080, .009), roof, (sg * .034, .004, .160), (0, sg * math.atan2(.085, .072), 0), e, .002)
    box((.044, .010, .064), dk, (0, -.030, .032), parent=e, bev=.004); cyl(.022, .010, dk, (0, -.025, .062), (PI / 2, 0, 0), e, n=24)
    cyl(.0028, .110, metal_mat("#c9973c"), (.090, 0, .186), parent=e, n=8); x = np.linspace(0, .068, 9); f = [(.090 - u, .006 * math.sin(u * 90), z) for z in (.250, .294) for u in x]; mesh("flag", f, [(i, i + 1, i + 10, i + 9) for i in range(8)], cloth_mat("#b01c1c", 400), None, e); return g


def castle_rider(w=.30, parent=None):
    """The rider of the short tower: the big castle in small, so that everybody sees it is the same one. Two round towers of grey blocks, brick with a lit window, plaster gable with dark beams and a tiled roof, black cannon on the left tower, red flag on the right. Origin: middle of its foot."""
    g = empty(parent=parent); e = empty(parent=g, size=w / .30); st = cast_stone("#cfc6ae", "#a2977f", "#4b4337"); bk = cast_stone("#a8432c", "#8a3222", "#c7b496", (.016, .0075), .0009); dk = K.mat("#3a2415", .7); pl = K.mat("#eadfc4", .85); rf = K.mat("#8a4a30", .7); iron = K.mat("#0f1012", .32, .7); hole = K.mat("#15110d", .9)
    for sg, h in ((-1, .190), (1, .182)):
        x = sg * .098; lathe([(1e-4, 0), (.054, 0), (.052, .010), (.047, .014), (.046, h - .030), (.055, h - .018), (.055, h), (.036, h), (.036, h - .010), (1e-4, h - .010)], st, (x, 0, 0), parent=e, n=40)
        for i in range(7): a = i * 2 * PI / 7 + .22; box((.021, .015, .030), st, (x + .046 * math.cos(a), .046 * math.sin(a), h + .013), (0, 0, a + PI / 2), e, .003)
        box((.0085, .006, .046), hole, (x, -.0440, .100), parent=e, bev=.001); box((.028, .006, .0085), hole, (x, -.0436, .104), parent=e, bev=.001)
    box((.120, .062, .092), bk, (0, .004, .046), parent=e, bev=.002); glow = K.glowing("#ffb43c", 2.6); box((.062, .006, .050), dk, (0, -.029, .052), parent=e, bev=.002)
    for x in (-.0145, .0145): box((.024, .004, .040), glow, (x, -.0315, .052), parent=e, bev=.001)
    mesh("gable", [(-.066, -.034, .092), (.066, -.034, .092), (.066, -.034, .112), (0, -.034, .178), (-.066, -.034, .112), (-.066, .036, .092), (.066, .036, .092), (.066, .036, .112), (0, .036, .178), (-.066, .036, .112)], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (0, 4, 9, 5)], pl, None, e, False)
    beam = lambda a, b, k=.0085: box((math.hypot(b[0] - a[0], b[1] - a[1]) + k * .6, .007, k), dk, ((a[0] + b[0]) / 2, -.0365, (a[1] + b[1]) / 2), (0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0), e, .0012)
    for q in (((-.066, .095), (.066, .095)), ((-.050, .122), (.050, .122)), ((-.036, .096), (-.036, .140)), ((0, .096), (0, .170)), ((.036, .096), (.036, .140))): beam(*q)
    for sg in (-1, 1): l = math.hypot(.078, .078); box((l + .008, .092, .011), rf, (sg * .037, .000, .1475), (0, sg * math.atan2(.066, .066), 0), e, .002)
    box((.018, .018, .046), bk, (.024, .020, .176), parent=e, bev=.002)
    c = empty((-.098, -.004, .226), (.10, 0, .50), e); lathe([(1e-4, -.045), (.016, -.043), (.0185, -.030), (.0165, 0), (.0135, .050), (.0175, .058), (.0170, .066), (.0100, .066), (1e-4, .060)], iron, (0, 0, .012), (PI / 2, 0, 0), c, 24); red = K.mat("#8e241d", .6); box((.026, .060, .012), red, (0, .008, -.006), parent=c, bev=.002); [cyl(.0155, .007, iron, (q * .0165 - .0035, 0, -.004), (0, PI / 2, 0), c, n=20) for q in (-1, 1)]
    cyl(.0032, .125, K.mat("#e8e2d2", .4), (.098, .004, .172), parent=e, n=10); x = np.linspace(0, .080, 9); f = [(.098 + u, .004 + .007 * math.sin(u * 80), z) for z in (.240, .292) for u in x]; mesh("flag", f, [(i, i + 1, i + 10, i + 9) for i in range(8)], cloth_mat("#d3201a", 400), None, e); return g


@memo
def cast_stone(a="#efe3c4", b="#d6c49c", gap="#75664a", size=(.034, .0165), joint=.0016):   # painted stone blocks for small models
    N = Nodes("cast"); v = attr(N, "rest"); x, y, z = N.n("SeparateXYZ", {0: v}).outputs; t = N.n("TexBrick", {"Vector": N.n("CombineXYZ", {0: x, 1: z}).outputs[0], "Color1": rgb(a), "Color2": rgb(b), "Mortar": rgb(gap), "Scale": 1.0, "Mortar Size": joint, "Mortar Smooth": .2, "Brick Width": size[0], "Row Height": size[1]}, offset=.5)
    n = noise(N, v, 70, 5); c = tint(N, t.outputs[0], n, .72, 1.22); return N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .6, "Specular IOR Level": .4, "Normal": bump(N, N.math("SUBTRACT", N.math("MULTIPLY", n, .4), t.outputs[1]), .7, .002)}))


class YearTower:
    """Old fairground strength tester: START, 1 to 4 YEARS, plate with tick and STAYS, bell. loc: (x, y) of its foot, yaw: degrees it is turned (0 = faces -y).
    set(pos=0 to 4 where the little castle hangs, steps=how many years are lit (2.5 = half of the third) or four numbers 0 to 1, start=0 to 1 red, stays=0 to 1, bell=degrees it swings,
        tilt=degrees the little castle leans, shake=sideways in metres, flash=0 to 1 light on the bell). hold: move or turn .root to lift, drop or tip the whole tower.
    short=True: the tower of the short version (docs/castle-short.md, "The one device"): bare numbers 1 2 3, 4 YEARS on a plate as loud as STAYS, a red cross lamp beside START, the bell low on a bracket at the left edge.
        Then also set(cross=0 to 1, label=True/False: her paper label WHEN IT'S FINISHED under START); .label is that label."""
    W = .80
    def __init__(s, loc=(0, 0), yaw=0, parent=None, z=None, legs=True, mud=True, short=False, bell=None):   # bell: (x, y, z of its hook, how many times larger), only with short
        s.short, s.cross, s.label = short, None, None; z = (0 if z is None else z); s.root = empty((loc[0], loc[1], z), (0, 0, math.radians(yaw)), parent); g = s.root; w = s.W
        red, cream, dark = paint_mat("#8c2a20", wear=.52), paint_mat("#dcc89c", "#7d6140", .55, chalk="#efe6cc", fade=.3), paint_mat("#1f2b29", "#6d5a40", .35, fade=.18, chalk="#5d6a66"); post = B.timber_mat("#3d2a1a", "#8b6843", 1.0, 2); screw = metal_mat("#8b8478", .45, .8, "#4d2f1a"); rail = metal_mat("#b98d42", .3, .55)
        for sg in (-1, 1): box((.095, .085, 2.62), post, (sg * (w / 2 - .06), .075, 1.24), parent=g, bev=.008)
        if legs:
            for sg in (-1, 1): a, b = V(sg * (w / 2 - .06), .10, 1.75), V(sg * (w / 2 - .02), .80, -.04); d = b - a; o = box((.06, .06, float(np.linalg.norm(d))), post, (a + b) / 2, parent=g, bev=.006); o.rotation_euler = B.Vector(d).to_track_quat("Z", "Y").to_euler()
            box((w - .1, .04, .07), post, (0, .47, .84), parent=g, bev=.006)
        n = 5; pw = w / n
        for i in range(n): box((pw - .005, .034, 2.06 + .012 * math.sin(i * 5.1)), red, (-w / 2 + pw * (i + .5), .012 + .002 * math.sin(i * 3), 1.17), parent=g, bev=.005)
        for zz in (.17, 2.17): box((w + .02, .03, .085), red, (0, -.012, zz), parent=g, bev=.006)
        for sg in (-1, 1): box((.040, .035, 2.02), cream, (sg * (w / 2 - .018), -.016, 1.17), parent=g, bev=.006)
        # the track with its rail and a notch for every year
        s.tx = -.205; tw = .285; box((.112, .012, 1.97), dark, (s.tx, -.012, 1.17), parent=g, bev=.003)
        for sg in (-1, 1): cyl(.0085, 1.97, rail, (s.tx + sg * .030, -.030, .185), parent=g, n=12)
        for k in range(5): box((tw - .01, .012, .016), cream, (s.tx, -.014, LEVEL(k) - .155), parent=g, bev=.003)
        if short: s._short(g, red, cream, screw)
        s.step, s.ink, s.px = [], [], .155; pw, ph = .405, .322
        for k in range(5):
            if short and k == 4: s._four(g, cream, screw); continue
            zc = LEVEL(k); L = Lamp("#3a1512" if k == 0 else "#22332b", "#ff1a08" if k == 0 else "#06b428", 1.75 if k == 0 else 1.45, (0, .02, .24), rough=.4, coat=.15, edge=.14); T = Lamp("#cdbf9c", "#fffbe8", 3.0, rough=.6, coat=.1); s.step.append(L); s.ink.append(T)
            box((pw, .022, ph), cream, (s.px, -.014, zc), parent=g, bev=.008); box((pw - .034, .018, ph - .034), L.m, (s.px, -.024, zc), parent=g, bev=.007); sh = K.mat("#0d120f", .7)
            for words, size, dz in ((("START", .148, .050) if short else ("START", .128, 0),) if k == 0 else ((str(k), .310, 0),) if short else ((str(k), .235, .052), ("YEAR" if k == 1 else "YEARS", .108, -.095))):
                text(words, size, T.m, (s.px, -.0375, zc + dz), parent=g, ext=.002); text(words, size, sh, (s.px + .006, -.0345, zc + dz - .006), parent=g)
            for x in (-1, 1):
                for q in (-1, 1): cyl(.0055, .004, screw, (s.px + x * (pw / 2 - .009), -.024, zc + q * (ph / 2 - .009)), (PI / 2, 0, 0), g, n=10)
        # the plate: what you win
        zp = 2.405; hw = 1.0; box((hw, .070, .345), red, (0, -.010, zp), parent=g, bev=.030); s.plate = Lamp("#55594f", "#06b428", 1.35, None, rough=.4, coat=.15); box((hw - .085, .03, .262), s.plate.m, (0, -.036, zp), parent=g, bev=.014)
        s.word = Lamp("#a59d86", "#ffffff", 3.6, rough=.6, coat=.1); text("STAYS", .232, s.word.m, (.128, -.0545, zp), parent=g, ext=.002); text("STAYS", .232, K.mat("#15190f", .7), (.136, -.0525, zp - .008), parent=g)
        cyl(.182, .055, cream, (-.360, -.020, zp), (PI / 2, 0, 0), g, n=56); s.disc = Lamp("#4a5148", "#06b428", 1.6, rough=.4, coat=.15); cyl(.156, .012, s.disc.m, (-.360, -.071, zp), (PI / 2, 0, 0), g, n=56); s.tick = Lamp("#a59d86", "#ffffff", 4.2, rough=.6, coat=.1)
        P = [(-.095, .005), (-.060, .043), (-.027, .008), (.072, .104), (.107, .066), (-.027, -.070)]; mesh("tick", [(-.360 + x, y, zp - .012 + q) for y in (-.092, -.080) for x, q in P], [(5, 4, 3, 2), (5, 2, 1, 0), *[(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)]], s.tick.m, None, g, False)
        s.bulb = Lamp("#b9a88a", "#ffc44a", 7.0, rough=.12, coat=1.0); q = []
        for x in np.linspace(-.13, hw / 2 - .022, 9): q += [(x, zp + .152), (x, zp - .152)]
        for zz in (-.076, 0, .076): q.append((hw / 2 - .022, zp + zz))
        for x, zz in q: ball(.0145, s.bulb.m, (x, -.053, zz), parent=g, n=14)
        # the bell on its bracket
        iron = B.iron_mat("#2b2c2e", .5, .45); big = bell[3] if bell else 1; BELL_ = bell[:3] if bell else BELL; s.bell = empty(BELL_ if short else (0, -.06, 2.822), parent=g, size=big)
        if not short: tubes([([(0, .02, 2.50), (0, .02, 2.80), (0, -.02, 2.835), (0, -.06, 2.83)], .014, "#222222")], iron, 10, g)
        else:   # an iron plate on the edge of the board, an arm that comes forward and to the left, and a curl that carries it
            bx, by, bz = BELL_; box((.050, .012, .200), iron, (-w / 2 + .032, -.038, bz + .055), parent=g, bev=.004); [cyl(.009, .008, screw, (-w / 2 + .032, -.044, bz + .055 + q), (PI / 2, 0, 0), g, n=10) for q in (-.075, .075)]
            tubes([([(-w / 2 + .032, -.045, bz + .125), (-w / 2 - .02, by * .72, bz + .130), (bx, by, bz + .105), (bx, by, bz + .008)], .012 * big ** .5, "#222222"), ([(-w / 2 + .032, -.045, bz - .010), (-w / 2 + .010, by * .55, bz + .030), (bx + .055, by * .86, bz + .112)], .008, "#222222")], iron, 10, g)
        lathe([(1e-4, 0), (.030, -.002), (.066, -.022), (.086, -.060), (.094, -.105), (.118, -.150), (.121, -.160), (.112, -.160), (.086, -.112), (.074, -.060), (1e-4, -.02)], metal_mat("#d3a13f", .22, .35), parent=s.bell, n=48); ball(.026, iron, (0, 0, -.150), parent=s.bell, n=20); ball(.018, metal_mat("#d3a13f", .22, .35), (0, 0, .006), parent=s.bell, n=16)
        for x in (-.47, .47): cyl(.010, .006, screw, (x, -.046, zp + .150 if x > 9 else zp - .150), (PI / 2, 0, 0), g, n=10)
        s.rider = castle_rider(.300, g) if short else little_castle(.278, g); box((.10, .05, .05), iron, (0, .034, .06), parent=s.rider, bev=.006)
        if mud: s._mud(g, w)
        s.set()

    def _mud(s, g, w):   # earth thrown up where the posts went into the lawn
        c = K.Clay("#5a4128"); r = np.random.RandomState(4)
        for sg in (-1, 1): c.add(K.ell((sg * (w / 2 - .06), .06, -.02), (.17, .15, .065)), k=.03); [c.add(K.ell((sg * (w / 2 - .06) + r.normal() * .13, .04 + r.normal() * .10, .0), r.uniform(.012, .034, 3)), k=.006) for _ in range(16)]
        c.bump(lambda P: .016 * K.wob(P, .022, 2) + .006 * K.wob(P, .008, 5)); N = Nodes("earth"); v = attr(N, "rest"); n = noise(N, v, 60, 5); c.mesh(N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, rgb("#4a3521"), n, .5, 1.6), "Roughness": .95, "Specular IOR Level": .15, "Normal": bump(N, n, 1.0, .01)})), .007, g, "mud")

    def _short(s, g, red, cream, screw):   # lamp with the cross everybody has just seen on the giant's sign, beside START
        x, z = -.52, LEVEL(0); box((.34, .032, .070), cream, (x + .22, .030, z), parent=g, bev=.006); wh = B.vinyl("#f6f1e6", .35, .4); s.cross = Lamp("#4a1613", "#ff1408", 1.6, (0, 0, .22), rough=.25, coat=.6, edge=.35, name="cross lamp"); s.arms = Lamp("#b9ad96", "#fffdf6", 3.2, rough=.5, coat=.2)
        lathe([(1e-4, 0), (.172, 0), (.180, .010), (.180, .050), (.172, .060), (.160, .060), (.157, .046), (1e-4, .046)], wh, (x, -.002, z), (PI / 2, 0, 0), g, 64); cyl(.157, .008, s.cross.m, (x, -.045, z), (PI / 2, 0, 0), g, n=64)
        for q in (-1, 1): box((.236, .014, .052), s.arms.m, (x, -.058 - .0015 * q, z), (0, q * PI / 4, 0), g, .006)
        for a in range(4): cyl(.0065, .006, screw, (x + .170 * math.cos(a * PI / 2), -.060, z + .170 * math.sin(a * PI / 2)), (PI / 2, 0, 0), g, n=10)
        s.label = Label(g).flat((.215, -.0415, .285), 1.6); s.label.show(False)

    def _four(s, g, cream, screw):   # the fourth step: too much to say for a step of the size of the others
        x0, x1, z0, z1 = -.050, .500, 1.720, 2.210; x, z, pw, ph = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0; L = Lamp("#22332b", "#06b428", 1.45, (0, .02, .36), rough=.4, coat=.15, edge=.20); T = Lamp("#cdbf9c", "#fffbe8", 3.0, rough=.6, coat=.1); s.step.append(L); s.ink.append(T); sh = K.mat("#0d120f", .7)
        box((pw, .030, ph), cream, (x, -.020, z), parent=g, bev=.010); box((pw - .036, .020, ph - .036), L.m, (x, -.033, z), parent=g, bev=.008)
        for words, size, dz in (("4", .310, .100), ("YEARS", .190, -.105)): text(words, size, T.m, (x, -.0475, z + dz), parent=g, ext=.002); text(words, size, sh, (x + .006, -.0445, z + dz - .006), parent=g)
        for a in (-1, 1):
            for q in (-1, 1): cyl(.0055, .004, screw, (x + a * (pw / 2 - .009), -.035, z + q * (ph / 2 - .009)), (PI / 2, 0, 0), g, n=10)

    def set(s, pos=0.0, steps=0, start=None, stays=0.0, bell=0.0, tilt=0.0, shake=0.0, cross=0.0, label=False):
        if s.short: s.cross.set(cross); s.arms.set(cross); s.label.show(label)
        st = [min(1, max(0, steps - i)) for i in range(4)] if not hasattr(steps, "__len__") else steps
        for i, v in enumerate([0.0 if start is None else start, *st]): s.step[i].set(v); s.ink[i].set(v)
        for l in (s.plate, s.word, s.disc, s.tick, s.bulb): l.set(stays)
        s.bell.rotation_euler = (0, math.radians(bell), 0); s.rider.location = (s.tx + shake, -.075, LEVEL(pos) - .149); s.rider.rotation_euler = (0, math.radians(tilt), 0); return s


# ================================================================ the short version: labels, plates, binoculars
@memo
def label_mat():   # white label paper: smooth front, a trace of light through it
    N = Nodes("label"); v = attr(N, "rest"); k = tint(N, rgb("#f7f5ee"), noise(N, v, 9, 4), .93, 1.03); d = N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .42, "Specular IOR Level": .4, "Normal": bump(N, noise(N, v, 14, 3), .12, .004)})
    return N.done(N.n("MixShader", {0: .10, 1: d.outputs[0], 2: N.n("BsdfTranslucent", {"Color": k}).outputs[0]}))


def _print(words, width, x=0.0, z=0.0, cut=.012):   # a word, width metres wide, as a flat net of small faces: (points in the plane, faces), so that it can lie on a bent sheet
    import bmesh
    o = text(words, .1, K.mat("#15130f", .6)); bpy.context.view_layer.update(); o.data.size = .1 * width / o.dimensions.x; bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); b = bmesh.new(); b.from_mesh(me); q = [k.co.x for k in b.verts]; lo, hi = min(q), max(q)
    for c in np.arange(lo + cut, hi, cut): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(float(c), 0, 0), plane_no=(1, 0, 0))
    b.verts.ensure_lookup_table(); P = np.array([(k.co.x + x, k.co.y + z) for k in b.verts]); F = [[k.index for k in f.verts] for f in b.faces]; b.free(); cu = o.data; bpy.data.objects.remove(o); bpy.data.curves.remove(cu); return P, F


class Label:
    """Her white label, 0.56 x 0.27 m, printed in black: WHEN IT'S / FINISHED. A sheet of paper that can lie flat, bend along any line and be torn off.
    along(points, up): the middle line of the paper runs through these places, the print looks to cross(line, up). flat(loc, turn): on a board that faces -y, one corner a little up. length: how much of the paper is there (more than 0.56 = the blank strip that hangs on the roll)."""
    L, H = .56, .27
    def __init__(s, parent=None, length=None, words=True, torn=False):
        s.root = empty(parent=parent); s.len = length or s.L; s.nu, s.nv = max(24, int(s.len / .012)), 13; r = np.random.RandomState(7); i, j = np.meshgrid(np.arange(s.nu - 1), np.arange(s.nv - 1), indexing="ij"); k = (i * s.nv + j).ravel(); f = np.stack([k, k + s.nv, k + s.nv + 1, k + 1], 1)
        u, v = np.meshgrid(np.linspace(-.5, .5, s.nu), np.linspace(-.5, .5, s.nv), indexing="ij"); s.u, s.v = u.ravel() * s.len, v.ravel() * s.H
        for side in ((-1,) if torn else ()): e = np.clip((side * s.u - s.len / 2 + .035) / .035, 0, 1); s.u = s.u + side * e * (.006 * r.normal(size=s.nv)[np.tile(np.arange(s.nv), s.nu)] - .004)   # the torn end is ragged
        s.o = mesh("label", np.c_[s.u, s.u * 0, s.v], f.astype(np.int32), label_mat(), None, s.root); s.ink = None
        if words:
            a = s.len / 2 - s.L / 2; q = [_print("WHEN IT'S", .520, a, .055), _print("FINISHED", .510, a, -.056)]; s.pq = np.concatenate([k[0] for k in q]); n = len(q[0][0]); s.ink = mesh("label print", np.c_[s.pq[:, 0], s.pq[:, 0] * 0, s.pq[:, 1]], q[0][1] + [[k + n for k in f_] for f_ in q[1][1]], K.mat("#15130f", .6), None, s.root, False)
        s.along([(-s.len / 2, 0, 0), (0, 0, 0), (s.len / 2, 0, 0)])
    def along(s, pts, up=(0, 0, 1), lift=None):
        P = np.asarray(pts, float); P = B.bez(P, 80) if len(P) > 2 else np.linspace(P[0], P[1], 80); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; up = np.asarray(up, float); up = np.broadcast_to(up, P.shape) if up.ndim == 1 else np.stack([np.interp(np.linspace(0, 1, 80), np.linspace(0, 1, len(up)), up[:, i]) for i in range(3)], 1); U = up - T * (up * T).sum(1)[:, None]; U /= np.linalg.norm(U, axis=1)[:, None]; N = np.cross(T, U)
        def at(u, v, off):   # off the end the paper goes on straight
            q = u + l[-1] / 2; g = lambda A: np.stack([np.interp(q, l, A[:, i]) for i in range(3)], 1); t = g(T); return g(P) + t * (np.minimum(q, 0) + np.maximum(q - l[-1], 0))[:, None] + g(U) * v[:, None] + g(N) * (off + (lift(u, v) if lift else 0))[:, None]
        for o, u, v, off in ((s.o, s.u, s.v, 0.0), *(((s.ink, s.pq[:, 0], s.pq[:, 1], .0014),) if s.ink else ())): o.data.vertices.foreach_set("co", at(u, v, np.full(len(u), off)).astype(np.float32).ravel()); o.data.update()
        return s
    def flat(s, loc, turn=0.0):
        a = math.radians(turn); d = V(math.cos(a), 0, math.sin(a)) * s.len / 2; lift = lambda u, v: .0006 + .030 * np.clip((u / s.len + v / s.H - .74) / .26, 0, 1) ** 1.6 + .0012 * np.sin(u * 23 + v * 9); return s.along([V(loc) - d, V(loc), V(loc) + d], (-math.sin(a), 0, math.cos(a)), lift)
    def show(s, on=True): [setattr(o, "hide_render", not on) or setattr(o, "hide_viewport", not on) for o in (s.o, s.ink) if o]; return s


class LabelRoll:
    """Fat roll of white label tape, standing: its axis is up (z), 0.27 m high, 0.24 m thick, grey paper core. Origin: its middle. Move or turn .root (or tie it to a hand).
    pull(end, sag): the strip runs from the roll to the world point end, the print on its far side (away from cross(line, up)); torn=True cuts it off: only a short tongue is left on the roll. The strip that is torn off is a Label of its own."""
    R = .120
    def __init__(s, parent=None):
        s.root = empty(parent=parent); H, R = Label.H, s.R; N = Nodes("roll"); v = attr(N, "rest"); x, y, z = N.n("SeparateXYZ", {0: v}).outputs; d = N.math("SQRT", N.math("ADD", N.math("POWER", x, 2.0), N.math("POWER", y, 2.0))); w = N.math("ADD", N.math("MULTIPLY", N.math("SINE", N.math("ADD", N.math("MULTIPLY", d, 1500.0), N.math("MULTIPLY", noise(N, v, 14, 3), 5.0))), .5), .5); up = N.math("ABSOLUTE", N.n("SeparateXYZ", {0: N.n("NewGeometry").outputs["Normal"]}).outputs[2])
        k = mix(N, N.math("MULTIPLY", w, N.math("MULTIPLY", N.n("MapRange", {0: N.math("ABSOLUTE", z), 1: H / 2 - .012, 2: H / 2 - .009}, clamp=True).outputs[0], .55)), rgb("#f4f1e8"), rgb("#8d8878")); m = N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .55, "Specular IOR Level": .3, "Normal": bump(N, w, .25, .002)}))
        lathe([(.046, -H / 2 + .003), (R - .004, -H / 2), (R, -H / 2 + .004), (R, H / 2 - .004), (R - .004, H / 2), (.046, H / 2 - .003)], m, parent=s.root, n=72); lathe([(.038, -H / 2 - .002), (.047, -H / 2 - .002), (.047, H / 2 + .002), (.038, H / 2 + .002), (.038, -H / 2 - .002)], K.mat("#9a7a52", .85), parent=s.root, n=48)
        s.strip = Label(None, 1.05, words=False); s.tongue = Label(s.root, .10, words=False, torn=True); s.tongue.along([(.030, -R - .040, 0), (.012, -R - .012, 0), (-.050, -R + .012, 0)]); s.pull(None)
    def pull(s, end=None, sag=.0, up=(0, 0, 1)):
        s.strip.show(end is not None); s.tongue.show(end is None)
        if end is None: return s
        bpy.context.view_layer.update(); M = s.root.matrix_world; e = V(end); c = V(M.translation); d = B.unit((e - c) * [1, 1, 0]); a = c + V(d[1], -d[0], 0) * (s.R + .002); u = np.linspace(0, 1, 5)[:, None]; P = a + (e - a) * u; P[:, 2] -= sag * 4 * (u * (1 - u))[:, 0]; n = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()); s.strip.u *= n / s.strip.len; s.strip.len = n; s.strip.along(P, up); return s


def finished_plate(loc=(0, 0, 0), e=(0, 0, 0), parent=None, w=.42):
    """White enamel plate JUST / FINISHED, 0.42 x 0.21 m, black print, a black line round it, four brass screws. Origin: its middle, faces -y."""
    g = empty(loc, e, parent, w / .42); wh, ink = metal_mat("#f3f0e6", .22, .12, "#8d8a7c", 0.0), K.mat("#14120f", .35, coat=.4); box((.42, .010, .21), wh, parent=g, bev=.004)
    for a, b, x, z in ((.400, .0035, 0, .0945), (.400, .0035, 0, -.0945), (.0035, .1925, -.1985, 0), (.0035, .1925, .1985, 0)): box((a, .002, b), ink, (x, -.0055, z), parent=g, bev=0)
    for t, s_, z in (("JUST", .216, .042), ("FINISHED", .374, -.042)): o = text(t, .1, ink, (0, -.0062, z), parent=g, ext=.0006); bpy.context.view_layer.update(); o.data.size = .1 * s_ / o.dimensions.x * g.scale.x
    for x in (-1, 1): [cyl(.0062, .0045, metal_mat("#c9973c"), (x * .182, -.005, q * .078), (PI / 2, 0, 0), g, n=16) for q in (-1, 1)]
    return g


def building_label(loc=(0, 0, 0), e=(0, 0, 0), parent=None, w=.46, string=.10):
    """Big buff luggage label BUILDING / WORK, 0.46 x 0.26 m, with a red-ringed hole and a string. Origin: the middle of the paper, faces -y; the string goes up behind it to (0, 0.02, 0.13 + string)."""
    g = empty(loc, e, parent, w / .46); a, b, c = .23, .13, .042; q = [(-a, -b), (a, -b), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c)]; n = 15; m = paper_mat("#e2c48e", .30); ink = K.mat("#2a1d14", .7)
    x, z = np.meshgrid(np.linspace(-a, a, 25), np.linspace(-b, b, n), indexing="ij"); z = np.minimum(z, b - np.maximum(0, np.abs(x) - (a - c))); y = .006 * (x / a) ** 2 - .010 * np.clip(x / a - .55, 0, 1) * np.clip(-z / b - .3, 0, 1) * 4; i, j = np.meshgrid(np.arange(24), np.arange(n - 1), indexing="ij"); k = (i * n + j).ravel(); mesh("big label", np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + n, k + n + 1, k + 1], 1).astype(np.int32), m, None, g)
    bend = lambda X, Z: .006 * (X / a) ** 2 - .010 * np.clip(X / a - .55, 0, 1) * np.clip(-Z / b - .3, 0, 1) * 4
    for t, s_, zz in (("BUILDING", .405, .030), ("WORK", .300, -.066)): P, F = _print(t, s_, 0, zz); mesh("label print", np.c_[P[:, 0], bend(P[:, 0], P[:, 1]) - .0016, P[:, 1]], F, ink, None, g, False)
    lathe([(.0075, -.002), (.0165, -.002), (.0165, .002), (.0075, .002), (.0075, -.002)], K.mat("#a8281f", .6), (0, 0, .106), (PI / 2, 0, 0), g, 28); cyl(.0075, .003, K.mat("#2a1d14", .9), (0, -.0005, .106), (PI / 2, 0, 0), g, n=20)
    tubes([([(-.004, -.004, .106), (-.010, -.006, .128), (-.012, .010, .13 + string * .5), (0, .020, .13 + string)], .0028, "#e9e2cf"), ([(.004, .004, .106), (.010, .008, .128), (.014, .014, .13 + string * .5), (0, .020, .13 + string)], .0028, "#e9e2cf")], K.mat("#e9e2cf", .8), 8, g); return g


@memo
def lens_mat():   # coated front lens: dark, with a violet and a green reflection of the sky
    N = Nodes("coated lens"); f = N.n("LayerWeight", {"Blend": .35}).outputs["Facing"]; k = ramp(N, f, [(0.0, "#1c1030"), (.35, "#3c2a86"), (.75, "#2f8f86"), (1.0, "#d7e6f2")]); return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .04, "Metallic": .55, "Coat Weight": 1.0, "Coat Roughness": .02, "Specular IOR Level": .8}))


def binoculars(loc=(0, 0, 0), e=(0, 0, 0), parent=None, size=1.0, strap=True):
    """Big field glasses, black armour with brass rings and coated lenses; they look to -y. Origin: middle between the two rubber eyecups (y = 0); 0.25 m long, 0.27 m wide."""
    g = empty(loc, e, parent, size); N = Nodes("armour"); v = attr(N, "rest"); n = noise(N, v, 190, 3); blk = N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, rgb("#23262a"), noise(N, v, 14, 4), .7, 1.4), "Roughness": .55, "Specular IOR Level": .5, "Normal": bump(N, n, .45, .0015)})); smooth_, brass = B.vinyl("#17191c", .28, .5), metal_mat("#c9973c", .25, .35)
    for sg in (-1, 1):
        x, X = sg * .046, sg * .076; R = (PI / 2, 0, 0)   # eye tube, prism house, wide front tube (the lathe axis runs to -y)
        lathe([(.014, -.004), (.0245, -.004), (.0270, .002), (.0255, .020), (.0205, .024), (.0205, .062), (1e-4, .062)], smooth_, (x, 0, 0), R, g, 40); cyl(.014, .003, lens_mat(), (x, -.004, 0), R, g, n=32); lathe([(.0208, 0), (.0222, .001), (.0222, .006), (.0208, .007)], brass, (x, -.040, 0), R, g, 40)
        C = K.Clay("#23262a"); C.add(K.rbox(((x + X) / 2, -.088, -.002), (.047, .034, .036), .020)); C.add(K.cap((X, -.10, -.002), (X, -.150, -.002), .036, .041), k=.014); C.mesh(blk, .0028, g, "prism house")
        lathe([(1e-4, .13), (.041, .13), (.044, .150), (.0525, .200), (.0560, .206), (.0560, .246), (.0530, .250), (.0490, .250), (.0475, .236), (1e-4, .236)], blk, (X, 0, -.002), R, g, 56); lathe([(.0528, 0), (.0545, .001), (.0545, .007), (.0528, .008)], brass, (X, -.196, -.002), R, g, 56); K.ball((.0476, .010, .0476), lens_mat(), (X, -.236, -.002), parent=g, n=40)
        ball(.007, brass, (sg * .116, -.092, .012), parent=g, n=14)
    cyl(.013, .115, smooth_, (0, -.048, .004), (PI / 2, 0, 0), g, n=28); lathe([(.013, 0), (.021, .001), (.022, .004), (.022, .026), (.021, .029), (.013, .030)], blk, (0, -.058, .004), (PI / 2, 0, 0), g, 24); [box((.060, .012, .020), smooth_, (0, y, .002), parent=g, bev=.004) for y in (-.108, -.150)]
    if strap: x = np.linspace(-.116, .116, 30); q = x / .116; tubes([(np.stack([x, -.092 + .012 * np.sin(q * 5), .012 - .165 * (1 - q ** 2) ** .8], 1), .0052, "#1b1b1d")], B.vinyl("#2a2018", .6, .1), 8, g)
    return g


# ================================================================ the courtroom

def panelling(x0, x1, z1, y=0.0, parent=None, m=None, n=None, d=.05, face=-1):
    """Oak wainscot along x with raised frames. face: -1 looks towards -y."""
    m = m or wood_mat("#a8713a", "#e4b67c", 1.0, 2); r = wood_mat("#a8713a", "#e4b67c", 1.0, 0); l = x1 - x0; n = n or max(1, round(l / .62)); w = l / n; g = empty((0, y, 0), parent=parent); f = face
    box((l, .02, z1), m, ((x0 + x1) / 2, 0, z1 / 2), parent=g, bev=.002)
    for z, h in ((.09, .18), (z1 - .07, .14)): box((l, d, h), r, ((x0 + x1) / 2, f * d / 2, z), parent=g, bev=.006)
    for i in range(n + 1): box((.085, d * .9, z1 - .30), m, (x0 + i * w + (.0425 if i == 0 else -.0425 if i == n else 0), f * d / 2, z1 / 2 + .02), parent=g, bev=.006)
    for i in range(n): box((w - .20, d * .55, z1 - .48), m, (x0 + (i + .5) * w, f * d * .22, z1 / 2 + .02), parent=g, bev=.014)
    box((l + .02, d + .05, .035), r, ((x0 + x1) / 2, f * (d + .05) / 2, z1 + .012), parent=g, bev=.012); return g


def tall_window(w=1.3, z0=1.35, z1=4.75, parent=None, loc=(0, 0, 0), e=(0, 0, 0), wall=.30, cols=2, rows=5):
    """White sash window with a deep sill, open to the sky behind it. Faces -y, the hole itself belongs to the wall."""
    g = empty(loc, e, parent); m = paint_mat("#eee8da", "#b89f78", .12, chalk="#ffffff", dirt=0, rough=.4); h = z1 - z0; b = .094; c = (z0 + z1) / 2; f = .09
    for sg in (-1, 1): box((f, .10, h), m, (sg * (w - f) / 2, wall * .55, c), parent=g, bev=.008); box((.13, .035, h + .26), m, (sg * (w / 2 + .05), -.016, c + .02), parent=g, bev=.010); box((.02, wall, h), m, (sg * (w / 2 - .002), wall / 2, c), parent=g, bev=.002)
    for z in (z0 + f / 2, z1 - f / 2, z0 + h * .5): box((w - 2 * f + .02, b, f), m, (0, wall * .55, z), parent=g, bev=.008)
    for i in range(1, cols): box((.034, .05, h), m, (w * (i / cols - .5), wall * .55, c), parent=g, bev=.006)
    for i in range(1, rows): box((w - f, .046, .034), m, (0, wall * .55, z0 + h * i / rows), parent=g, bev=.006)
    box((w + .34, .20, .055), m, (0, -.06, z0 - .03), parent=g, bev=.012); box((w + .40, .10, .12), m, (0, -.04, z1 + .14), parent=g, bev=.02); return g


def wall_with_holes(l, h, holes, m, parent=None, loc=(0, 0, 0), e=(0, 0, 0), thick=.30):
    """Wall along x from 0 to l with rectangular holes ((x0, x1, z0, z1), ...) next to each other."""
    g = empty(loc, e, parent); x = 0.0
    def part(a, b, c, d): (b - a > .001 and d - c > .001) and box((b - a, thick, d - c), m, ((a + b) / 2, thick / 2, (c + d) / 2), parent=g, bev=0)
    for a, b, c, d in sorted(holes): part(x, a, 0, h); part(a, b, 0, c); part(a, b, d, h); x = b
    part(x, l, 0, h); return g


def judge_bench(parent=None, x=(-1.55, 1.55), top=2.2, d=.40):
    """Pale oak bench, far too high. Front at y = 0, its edge at 2.2."""
    g = empty(parent=parent); m, a = wood_mat("#a8713a", "#e4b67c", 1.0, 2), wood_mat("#9a642f", "#d9a868", 1.0, 0); l = x[1] - x[0]; c = sum(x) / 2; p = panelling(x[0], x[1], top - .20, 0, g, n=5); box((l, d, top - .10), m, (c, d / 2 + .012, (top - .10) / 2), parent=g, bev=.004)
    for z, o, h in ((top - .03, .16, .06), (top - .10, .10, .07), (top - .17, .06, .06)): box((l + o * 1.4, d + o * 1.4, h), a, (c, d / 2, z), parent=g, bev=.016)
    for sg in (0, 1): box((.16, .13, top - .20), m, (x[sg] + (.06 if not sg else -.06), -.04, (top - .20) / 2), parent=g, bev=.012)
    box((l + .5, 1.0, .16), a, (c, .0, .08), parent=g, bev=.012); return g


def gavel(loc=(0, 0, 0), e=(0, 0, 0), parent=None, block=True):   # head along x, handle towards -y; origin: under the middle of the block
    g = empty(loc, e, parent); m = wood_mat("#4a2412", "#8a4a24", 1.0, 0, .3, .6); b = metal_mat(); h = empty((0, 0, .085 if block else .045), parent=g); r = [(1e-4, -.085), (.040, -.085), (.046, -.078), (.046, -.052), (.036, -.044), (.036, .044), (.046, .052), (.046, .078), (.040, .085), (1e-4, .085)]
    lathe(r, m, e=(0, PI / 2, 0), parent=h, n=36); lathe([(.0375, -.012), (.0385, -.010), (.0385, .010), (.0375, .012)], b, e=(0, PI / 2, 0), parent=h, n=36); lathe([(1e-4, 0), (.013, 0), (.011, .10), (.015, .20), (.018, .27), (.012, .292), (1e-4, .294)], m, (0, -.03, 0), (PI / 2, 0, 0), h, 24)
    if block: lathe([(1e-4, 0), (.085, 0), (.088, .008), (.080, .030), (.074, .036), (1e-4, .036)], m, parent=g, n=48)
    return g, h   # turn h to let it strike


def evidence_table(loc=(0, -1.6), size=(1.5, .84), top=.85, parent=None, baize=True):   # baize: worn green cloth let into the top, so that straw and stone stand out
    g = empty((*loc, 0), parent=parent); a, m = wood_mat("#a56c34", "#e0b074", 1.0, 0), wood_mat("#a56c34", "#e0b074", 1.0, 2); w, d = size; n = 5
    for i in range(n): box((w, d / n - .003, .045), a, (0, -d / 2 + d / n * (i + .5), top - .0225), parent=g, bev=.004)
    if baize: box((w - .13, d - .13, .003), cloth_mat("#1d3a2c", 220, .6, .18, .12), (0, 0, top + .0005), parent=g, bev=.001); [box(q, metal_mat(), c, parent=g, bev=.001) for q, c in (((w - .12, .006, .004), (0, d / 2 - .063, top)), ((w - .12, .006, .004), (0, -d / 2 + .063, top)), ((.006, d - .12, .004), (w / 2 - .063, 0, top)), ((.006, d - .12, .004), (-w / 2 + .063, 0, top)))]
    for y in (-1, 1): box((w - .18, .03, .11), a, (0, y * (d / 2 - .07), top - .10), parent=g, bev=.004)
    for x in (-1, 1):
        box((.03, d - .16, .11), a, (x * (w / 2 - .08), 0, top - .10), parent=g, bev=.004)
        for y in (-1, 1): lathe([(1e-4, 0), (.026, 0), (.032, .03), (.026, .07), (.034, .18), (.040, .42), (.030, .56), (.044, .60), (.030, .635), (.030, .64), (.045, .66), (.045, .82), (1e-4, .82)], m, (x * (w / 2 - .085), y * (d / 2 - .075), 0), parent=g, n=28)
    return g


def witness_chair(loc=(-1.1, -1.0), yaw=0, parent=None, seat=1.0):
    """Raised stand with a rail on three sides and a plain oak chair on it, seat at 1.0 m."""
    g = empty((*loc, 0), (0, 0, math.radians(yaw)), parent); a, m = wood_mat("#a8713a", "#e4b67c", 1.0, 0), wood_mat("#a8713a", "#e4b67c", 1.0, 2); f = seat - .46
    box((.92, .86, f), a, (0, 0, f / 2), parent=g, bev=.010); panelling(-.46, .46, f - .02, -.432, g, n=2, d=.03); [panelling(-.43, .43, f - .02, 0, empty((sg * .462, 0, 0), (0, 0, sg * PI / 2), g), n=2, d=.03) for sg in (-1, 1)]; box((.99, .93, .04), a, (0, 0, f), parent=g, bev=.012)
    for x in (-.2, .2):
        for y in (-.18, .18): box((.045, .045, .46 if y < 0 else 1.02), m, (x, y + .04, f + (.23 if y < 0 else .51)), parent=g, bev=.008)
    box((.47, .45, .045), a, (0, .03, seat - .02), parent=g, bev=.014); [box((.40, .025, .085), a, (0, .225, f + z), parent=g, bev=.010) for z in (.70, .85, .98)]
    [box((.40, .03, .05), a, (0, y, f + .22), parent=g, bev=.006) for y in (-.14, .22)]; brass = metal_mat()
    for x in (-1, 1): tubes([([(x * .43, .38, f + .02), (x * .43, .38, f + .60), (x * .43, -.10, f + .60), (x * .43, -.10, f + .02)], .016, "#ffffff")], brass, 12, g)
    return g


def pew(loc, w=2.4, yaw=0, parent=None):   # public bench
    g = empty((*loc, 0), (0, 0, math.radians(yaw)), parent); a, m = wood_mat("#9c6731", "#d6a669", 1.0, 0), wood_mat("#9c6731", "#d6a669", 1.0, 2); box((w, .38, .045), a, (0, 0, .44), parent=g, bev=.012); [box((w, .03, .15), a, (0, .20 + k * .02, .60 + k * .18), (-.12, 0, 0), g, .010) for k in range(3)]
    [box((.06, .46, .92), m, (x * w / 2, .03, .46), parent=g, bev=.014) for x in (-1, 1)]; return g


def wall_clock(loc, r=.26, parent=None, hour=(10, 10)):
    g = empty(loc, parent=parent); cyl(r, .07, wood_mat("#6d4522", "#a87440", 1.0, 0), e=(PI / 2, 0, 0), parent=g, n=64); cyl(r * .86, .004, paper_mat("#f4eede", .1), (0, -.070, 0), (PI / 2, 0, 0), g, n=64); k = K.mat("#1a1712", .5); lathe([(r * .86, 0), (r * .92, .018), (r * .97, .016), (r, 0)], metal_mat(), (0, -.068, 0), (PI / 2, 0, 0), g, 64)
    for i in range(12): a = i * PI / 6; box((.010 if i % 3 else .018, .003, r * (.10 if i % 3 else .17)), k, (math.sin(a) * r * .74, -.0755, math.cos(a) * r * .74), (0, a, 0), g, 0)
    for a, l, w in ((hour[0] * PI / 6 + hour[1] * PI / 360, .46, .018), (hour[1] * PI / 30, .68, .012)): box((w, .003, r * l), k, (math.sin(a) * r * l * .42, -.079, math.cos(a) * r * l * .42), (0, a, 0), g, .001)
    return g


def court(bench=True, table=True, chair=True, back=True, pews=True, front=True, side=True, view="bench", beam=(-.2, -2.0), power=8.0, fill=1.0):
    """The bright courtroom: cream walls, pale oak, tall windows on the left (x = -3.5) and behind the judge. Bench y 0 to .4, table at (0, -1.6), witness chair at (-1.1, -1.0), doors at y = -6.4.
    view: "bench" = the camera looks at the bench, "back" = it stands behind the bench and looks at the doors (then also bench=False). The sun always falls in from the left wall and a little from behind the camera;
    beam: (x, y) on the floor where the middle window throws its light. Sets its own sun and sky."""
    sy = (-.42 if view == "bench" else .42); sun = (-.80, sy, .56); B.sky(sun=sun, warm="#ffdfae", power=power, fill=fill, turn=-.2); g = empty(); wall = wall_mat(); x0, x1, y0, y1, H = -3.5, 3.5, -6.4, 2.6, 6.4; trim = paint_mat("#f4ecdc", "#b89f78", .08, chalk="#ffffff", dirt=0, rough=.4)
    mesh("floor", [(x0 - .3, y0 - .3, 0), (x1 + .3, y0 - .3, 0), (x1 + .3, y1 + .3, 0), (x0 - .3, y1 + .3, 0)], [(0, 1, 2, 3)], floor_mat(), None, g); box((7.6, 9.6, .1), trim, (0, (y0 + y1) / 2, H + .05), parent=g, bev=0)
    if front:
        ws = [(1.32, 2.52), (4.48, 5.68)]; wall_with_holes(7, H, [(a, b, 1.5, 5.3) for a, b in ws], wall, g, (x0, y1, 0)); [tall_window(b - a, 1.5, 5.3, g, (x0 + (a + b) / 2, y1, 0)) for a, b in ws]; panelling(x0, x1, 1.25, y1, g); wall_clock((0, y1, 3.75), .30, g); box((7, .14, .20), trim, (0, y1 - .05, H - .10), parent=g, bev=.05)
    if side:   # windows 2.35 m apart, moved along the wall until one of them lights the place that matters
        L = y1 - y0; c = beam[1] + sy / .80 * (beam[0] - x0); c -= 2.35 * math.floor((c - .95 - y0) / 2.35); ws = [(q - .82, q + .82) for q in np.arange(c, y1 - .9, 2.35)]; wall_with_holes(L, H, [(y1 - b, y1 - a, 1.0, 5.3) for a, b in ws][::-1], wall, g, (x0, y1, 0), (0, 0, -PI / 2)).scale = (1, -1, 1)
        [tall_window(b - a, 1.0, 5.3, g, (x0, (a + b) / 2, 0), (0, 0, PI / 2)) for a, b in ws]; q = empty((x0, 0, 0), (0, 0, PI / 2), g); panelling(y0, y1, .92, 0, q); box((L, .14, .20), trim, ((y0 + y1) / 2, -.05, H - .10), parent=q, bev=.05)
    q = empty((x1, 0, 0), (0, 0, -PI / 2), g); box((9.0, .3, H), wall, (1.9, .15, H / 2), parent=q, bev=0); panelling(-y1, -y0, 1.25, 0, q); box((9, .14, .20), trim, (1.9, -.05, H - .10), parent=q, bev=.05)
    if back:
        q = empty((0, y0, 0), (0, 0, PI), g); ws = [(1.05, 2.20), (4.80, 5.95)]; wall_with_holes(7, H, [(a, b, 1.5, 5.3) for a, b in ws], wall, q, (-3.5, 0, 0)); [tall_window(b - a, 1.5, 5.3, q, (-3.5 + (a + b) / 2, 0, 0)) for a, b in ws]; box((7, .14, .20), trim, (0, -.05, H - .10), parent=q, bev=.05); [panelling(a, b, 1.25, 0, q) for a, b in ((x0, -.98), (.98, x1))]; frame_, leaf = wood_mat("#9a642f", "#d9a868", 1.0, 2), wood_mat("#a8713a", "#e4b67c", 1.0, 2); box((2.16, .10, .20), wood_mat("#9a642f", "#d9a868", 1.0, 0), (0, -.04, 2.64), parent=q, bev=.02)
        for sg in (-1, 1):
            box((.14, .094, 2.56), frame_, (sg * .98, -.04, 1.28), parent=q, bev=.012); d = empty((sg * .455, -.02, 0), parent=q); box((.89, .05, 2.52), leaf, (0, 0, 1.26), parent=d, bev=.006)
            for z, h in ((.55, .72), (1.62, 1.10)): box((.62, .03, h), leaf, (0, -.028, z), parent=d, bev=.016)
            tubes([([(-sg * .36, -.03, 1.0), (-sg * .36, -.09, 1.02), (-sg * .36, -.09, 1.34), (-sg * .36, -.03, 1.36)], .014, "#ffffff")], metal_mat(), 10, d)
        if pews: [pew((x, y), 2.1, 180, g) for y in (-4.55, -5.45) for x in (-1.75, 1.75)]
    if bench: judge_bench(g)
    if table: evidence_table(parent=g)
    if chair: witness_chair(parent=g)
    s = -1 if view == "bench" else 1; K.area((-2.6, -2.0 + s * 2.6, 3.6), (0, -2.0, 1.1), 170, 2.4, "#fff0d8", 3.0); K.area((.5, -2.2, 5.6), (.3, -2.0 - s * 1.5, 0), 300, 5.0, "#fff0d8", 6)   # what windows, ceiling and floor throw back
    return g


# ================================================================ the evidence: his castle as a toy
def toy_castle(loc=(0, 0, 0), yaw=0, w=.70, parent=None, base=True, tag=True, **kw):
    """The real castle scaled down to w metres on a wooden board with a patch of lawn. Origin: under the middle of the board. kw: for castle_near(), such as wings=(0, 0)."""
    g = empty(loc, (0, 0, math.radians(yaw)), parent); k = w / 3.9; m = wood_mat("#5a3418", "#9a6436", 1.0, 0); o = (B.castle_near(gun=False, straw=False, power=2.2, **kw) if hasattr(B, "castle_near") else B.castle(power=1.6, x=(-1.22, 1.12), r=.52, h=(2.5, 2.42), stack=(.30, 1.0, 2.1))); o.parent = g; o.scale = (k,) * 3; o.location = (.01, .03, .052)
    if base:
        box((w + .10, .52, .036), m, (0, .10, .018), parent=g, bev=.008); box((w + .05, .47, .012), K.mat("#4f6a26", .95), (0, .10, .041), parent=g, bev=.004); r = np.random.RandomState(2); n = 2600; x, y = r.uniform(-w / 2 - .02, w / 2 + .02, n), r.uniform(-.13, .33, n); ok = ~((np.abs(x) < w * .45) & (y > -.0) & (y < .28)); x, y = x[ok], y[ok]; n = len(x)
        B.strands(np.c_[x, y, x * 0 + .052], np.c_[r.normal(size=(n, 2)) * .5, x * 0 + 1], np.tile((1.0, 0, 0), (n, 1)), r.uniform(.010, .020, n), r.uniform(.0007, .0012, n), B.pal(B.GRASS)[r.randint(0, len(B.GRASS), n)], B.leaf_mat(), 0, tip=.3, name="turf", parent=g)
    if tag: evidence_tag((w / 2 - .02, -.165, .03), "A", g)
    return g


def evidence_tag(loc, letter="A", parent=None, e=(-.35, 0, .12)):   # buff label on a string
    g = empty(loc, e, parent); p = [(-.032, 0, -.078), (.032, 0, -.078), (.032, 0, -.018), (.018, 0, 0), (-.018, 0, 0), (-.032, 0, -.018)]; mesh("tag", p, [(0, 1, 2, 3, 4, 5)], paper_mat("#e2c48e"), None, g, False); text(letter, .055, K.mat("#2a1d14", .7), (0, -.0015, -.046), parent=g); tubes([([(0, -.001, -.008), (.004, .010, .012), (0, .03, .022)], .0012, "#e9e2cf")], K.mat("#e9e2cf", .8), 5, g); return g


@memo
def _toy_bale(seed=0, L=.215, W=.112, H=.098):
    r = np.random.RandomState(seed + 50); n = 1500; f = r.randint(0, 6, n); q = r.uniform(-.5, .5, (n, 3)); ax = f // 2; q[np.arange(n), ax] = np.where(f % 2, .5, -.5) * r.uniform(.90, 1.02, n); S = V(L, W, H); P = q * S; D = r.normal(size=(n, 3)) * [1.4, .75, .6]; D[np.arange(n), ax] *= .28; no = np.zeros((n, 3)); no[np.arange(n), ax] = np.sign(q[np.arange(n), ax])
    a = B.strands(P, D, -no, r.uniform(.030, .075, n), r.uniform(.0011, .0019, n), B.straw_colours(r, n), B.straw_mat(), r.uniform(0, .003, n), rings=4, name="toy straw"); c = box(S * .93, B.core_mat(), bev=.008); s = K.mat("#c8401f", .7); T = []
    for x in (-.24, .24): y, z = W / 2 + .001, H / 2 + .001; T.append(([(x * L, -y, -z), (x * L, -y, z), (x * L, y, z), (x * L, y, -z), (x * L, -y, -z)], .0016, "#c8401f"))
    b = tubes(T, s, 6); bpy.context.view_layer.update(); return B.hide(B.join([a, c, b], "toy bale"))
def toy_bale(loc=(0, 0, 0), e=(0, 0, 0), kind=0, parent=None, size=1.0):   # 21 x 11 x 10 cm, real straw, orange twine. Origin: its middle
    o = K.link(bpy.data.objects.new("toy bale", _toy_bale(kind % 3).data), parent); o.location, o.rotation_euler, o.scale = loc, e, (size,) * 3; return o


def helmet(loc=(0, 0, 0), e=(0, 0, 0), parent=None, size=1.0, c="#e8a90c"):
    """Builder's helmet, scuffed. Origin: middle of its rim, front to -y. On the farmer: parent=f.head, loc=(0, .0, .60)."""
    g = empty(loc, e, parent, size); C = K.Clay(c); dome = K.ell((0, .02, .0), (.335, .365, .235)); C.add(dome); C.add(K.both(K.free(lambda P: np.maximum(np.abs(P[:, 2] - .012 + .35 * np.clip(-.30 - P[:, 1], 0, 1)) - .010, (np.sqrt((P[:, 0] / .365) ** 2 + ((P[:, 1] + .03) / (.44)) ** 2) - 1) * .36), [-.38, -.48, -.06], [.38, .42, .06])), k=.015)
    for x in (-.075, 0, .075): C.add(K.both(K.grow(dome, .020 if x == 0 else .014), K.rbox((x, 0, .2), (.026 if x == 0 else .016, .40, .30), .008)), k=.012)
    C.cut(K.ell((0, .02, -.03), (.315, .345, .235)), k=.004); C.cut(K.free(lambda P: P[:, 2] + .012, [-1] * 3, [1] * 3), k=.004); N = Nodes("helmet"); v = attr(N, "rest"); k = tint(N, rgb(c), noise(N, v, 5, 4), .85, 1.1); s = ramp(N, noise(N, v, 1, 7, (26, 26, 60), .8, .7), [(.62, 0.0), (.66, .8)]); k = mix(N, s, k, rgb("#6b5a38")); k = mix(N, N.math("MULTIPLY", ramp(N, noise(N, v, 7, 6), [(.5, 0.0), (.75, 1.0)]), .35), k, rgb("#8a7446"))
    C.mesh(N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": N.math("MULTIPLY_ADD", s, .4, .30), "Coat Weight": .4, "Coat Roughness": .2, "Normal": bump(N, s, -.2, .002)})), .0065, g, "helmet"); return g


def evidence_box(loc=(0, 0, 0), yaw=0, parent=None, bales=5, size=(.62, .44, .27)):   # open cardboard box with the other toy bales in it
    g = empty(loc, (0, 0, math.radians(yaw)), parent); w, d, h = size; N = Nodes("card"); v = attr(N, "rest"); k = tint(N, rgb("#b08552"), noise(N, v, 6, 5), .82, 1.15); m = N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .85, "Specular IOR Level": .2, "Normal": bump(N, noise(N, v, 1, 2, (160, 160, 3)), .25, .002)})); t = .008
    for x, y, a, b, q in ((0, -d / 2, w, t, (.9, 0)), (0, d / 2, w, t, (-.7, 0)), (-w / 2, 0, t, d, (0, -.8)), (w / 2, 0, t, d, (0, 1.0))):
        box((a, b, h), m, (x, y, h / 2), parent=g, bev=.002); f = empty((x, y, h), (q[0], q[1], 0), g); l = .15; box((a - .01, l, t * .7) if b == t else (l, b - .01, t * .7), m, (0, math.copysign(l / 2, y), 0) if b == t else (math.copysign(l / 2, x), 0, 0), parent=f, bev=.002)
    box((w, d, .01), m, (0, 0, .006), parent=g, bev=.001); r = np.random.RandomState(5); at = ((-.15, .10, .06), (-.15, -.10, .06), (.14, .09, .06), (.14, -.10, .06), (-.08, .0, .19), (.15, .02, .20), (-.02, .06, .30)); [toy_bale(q, tuple(r.normal(size=3) * [.12, .12, .25]), i, g, 1.25) for i, q in enumerate(at[:bales])]; return g
def straw_bits(spots, z=.004, seed=3, thick=1.0, long=(.05, .16)):   # single stalks lying flat on a floor or a table. spots: (x, y, spread x, spread y, how many)
    r = np.random.RandomState(seed); q = np.concatenate([np.c_[x + r.normal(size=n) * a, y + r.normal(size=n) * b, np.full(n, z)] for x, y, a, b, n in spots]); n = len(q); return B.strands(q, np.c_[r.normal(size=(n, 2)), np.zeros(n)], np.tile((0, 0, 1.0), (n, 1)), r.uniform(*long, n), r.uniform(.0020, .0034, n) * thick, B.straw_colours(r, n), B.straw_mat(), 0, name="bits")


# ================================================================ things in the yard
def notice(lines=("DEMOLISH",), w=.60, h=.72, loc=(0, 0, 0), e=(0, 0, 0), parent=None, c="#b3231b"):
    """Red paper notice, the word half a metre wide, with small grey lines under it, one nail in every top corner."""
    g = empty(loc, e, parent); n = 14; x, z = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-h / 2, h / 2, n)); u, q = x / w + .5, z / h + .5; y = -.004 - .050 * np.clip(u - .62, 0, 1) ** 1.6 * np.clip(.55 - q, 0, 1) * 6; i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"); k = (i * n + j).ravel(); mesh("notice", np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + 1, k + n + 1, k + n], 1).astype(np.int32), paper_mat(c, .22), None, g)
    ink = K.mat("#f6ead2", .75); s = text(lines[0], .1, ink, (0, -.006, h * .27), parent=g); bpy.context.view_layer.update(); s.data.size = .1 * (w * .86) / max(.01, s.dimensions.x); [text(l, w * .085, ink, (0, -.006, h * (.06 - .13 * i)), parent=g, font="Inter-Bold.otf") for i, l in enumerate(lines[1:])]
    box((w * .86, .001, .012), ink, (0, -.0055, h * .40), parent=g, bev=0); [box((w * l, .001, .014), ink, (-w * .43 + w * l / 2, -.0065, h * (-.02 - .075 * i) - h * .13 * max(0, len(lines) - 1)), parent=g, bev=0) for i, l in enumerate((.86, .80, .84, .50))]; [ball(.011, metal_mat("#8b8478", .4), (sg * (w / 2 - .03), -.008, h / 2 - .03), parent=g, n=12) for sg in (-1, 1)]; return g


class OakDoor:
    """The castle's front door: weathered oak planks, iron straps, studs, ring handle, heavy frame. 1.05 x 2.1 m, foot at z = 0. .open(degrees) swings it inwards. .leaf: hang things on it (its front is y = -.05)."""
    def __init__(s, loc=(0, 0, 0), yaw=0, parent=None, w=1.05, h=2.10, frame=True, doormat=False, size=1.0):
        s.root = g = empty(loc, (0, 0, math.radians(yaw)), parent, size); m = B.timber_mat("#3a2413", "#8a5a30", 1.0, 2); t = B.timber_mat("#2a1a10", "#5f3d22", 1.0, 2); th = B.timber_mat("#2a1a10", "#5f3d22", 1.0, 0); iron = B.iron_mat("#1b1c1e", .45, .5); s.hinge = empty((-w / 2, 0, 0), parent=g); s.leaf = L = empty((w / 2, 0, 0), parent=s.hinge); n = 6; pw = w / n
        box((w - .02, .02, h - .03), K.mat("#0e0805", .95), (0, .028, h / 2), parent=L, bev=0)
        for i in range(n): box((pw - .006, .070, h - .02), m, (-w / 2 + pw * (i + .5), -.005 + .004 * math.sin(i * 4.1), h / 2 + .01), parent=L, bev=.010)
        for z in (.34, h - .36):
            tubes([([(-w / 2 + .01, -.048, z), (w / 2 - .26, -.048, z)], [.030, .017], "#222222"), ([(w / 2 - .27, -.048, z), (w / 2 - .19, -.048, z + .07), (w / 2 - .14, -.048, z + .045)], [.013, .012, .006], "#222222"), ([(w / 2 - .27, -.048, z), (w / 2 - .19, -.048, z - .07), (w / 2 - .14, -.048, z - .045)], [.013, .012, .006], "#222222")], iron, 8, L); [ball((.018, .012, .018), iron, (x, -.070 + .012 * (x + w / 2), z), parent=L, n=12) for x in np.linspace(-w / 2 + .08, w / 2 - .32, 5)]
        for z in (.62, .95, 1.28, 1.52): [ball((.016, .012, .016), iron, (-w / 2 + pw * (i + .5), -.042, z), parent=L, n=10) for i in range(n)]
        cyl(.055, .014, iron, (w / 2 - .14, -.038, 1.08), (PI / 2, 0, 0), L, n=28); tubes([([(w / 2 - .14 + .062 * math.sin(a), -.064, 1.02 + .062 * math.cos(a)) for a in np.linspace(0, 2 * PI, 25)], .010, "#222222")], iron, 8, L); box((.03, .004, .05), K.mat("#050505", .9), (w / 2 - .14, -.043, .90), parent=L, bev=.001)
        if frame:
            [box((.06, .03, h), t, (sg * (w / 2 - .005), .055, h / 2), parent=g, bev=.004) for sg in (-1, 1)]; [box((.15, .20, h + .06), t, (sg * (w / 2 + .085), .02, h / 2), parent=g, bev=.014) for sg in (-1, 1)]; box((w + .50, .24, .18), th, (0, .0, h + .10), parent=g, bev=.018); B.stone_piece((w + .42, .42, .09), (0, -.10, .010), g)
            [cyl(.016, .02, th, (sg * (w / 2 + .085), -.09, h - .10), (PI / 2, 0, 0), g, n=10) for sg in (-1, 1)]
        if doormat: r = np.random.RandomState(1); k = 5200; q = np.c_[r.uniform(-.38, .38, k), r.uniform(-.68, -.30, k), np.full(k, .045)]; B.strands(q, np.c_[r.normal(size=(k, 2)) * .35, np.ones(k)], np.tile((1.0, 0, 0), (k, 1)), r.uniform(.03, .045, k), r.uniform(.0022, .0034, k), B.pal(["#8a6236", "#a67a45", "#6f4c28"])[r.randint(0, 3, k)], B.straw_mat(.1), .004, name="doormat", parent=g); box((.80, .42, .03), K.mat("#5a3d20", .95), (0, -.49, .022), parent=g, bev=.01)
        s.open(0)
    def open(s, deg=0): s.hinge.rotation_euler = (0, 0, math.radians(deg)); return s


class LetterBox:
    """Painted steel box on an oak post, PERMISSION on its front, empty. .lid(0 shut to 1 open). Middle of the box at z = 1.32."""
    def __init__(s, loc=(0, 0, 0), yaw=0, parent=None, words="PERMISSION", c="#7f2119", inside=False):   # inside: one can look down to its bare bottom
        s.root = g = empty(loc, (0, 0, math.radians(yaw)), parent); m = paint_mat(c, "#7c4a2c", .42, 0, fade=.30, dirt=0, rough=.38); w, d, h = .62, .34, .34; z = 1.32; post = B.timber_mat("#4a3420", "#94714a", 1.0, 2); box((.11, .11, 1.36), post, (0, .02, .48), parent=g, bev=.010); box((.40, .11, .06), B.timber_mat("#4a3420", "#94714a", 1.0, 0), (0, .02, z - h / 2 - .03), parent=g, bev=.008)
        for x, y, a, b in ((0, -d / 2, w, .012), (0, d / 2, w, .012), (-w / 2, 0, .012, d), (w / 2, 0, .012, d)): box((a, b, h), m, (x, y, z), parent=g, bev=.004)
        box((w, d, .012), m, (0, 0, z - h / 2), parent=g, bev=.003); s._inside(g, w, d, h, z) if inside else setattr(box((w - .03, d - .03, h - .02), K.mat("#0c0806", .95), (0, 0, z - .012), parent=g, bev=0), "scale", (1, 1, .02)); s.hinge = empty((0, d / 2, z + h / 2), parent=g); n = 18; a = np.linspace(0, PI, n); prof = [(-d / 2 - (d / 2 + .018) * math.cos(q), .105 * math.sin(q)) for q in a]
        v = [(x, y, zz) for x in (-w / 2 - .02, w / 2 + .02) for y, zz in prof]; f = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]; mesh("lid", v, f, m, None, s.hinge, False); box((.10, .02, .03), metal_mat("#b98d42", .35), (0, -d - .022, .012), parent=s.hinge, bev=.006)
        ink = K.mat("#f1e6cb", .6); o = text(words, .1, ink, (0, -d / 2 - .0075, z + .055), parent=g); bpy.context.view_layer.update(); o.data.size = .1 * (w * .88) / max(.01, o.dimensions.x); box((.34, .006, .035), K.mat("#0d0a08", .8), (0, -d / 2 - .005, z - .085), parent=g, bev=.002); box((.38, .010, .012), metal_mat("#b98d42", .35), (0, -d / 2 - .009, z - .058), parent=g, bev=.003); s.lid(0)
    def _inside(s, g, w, d, h, z):   # dark walls, a pale worn bottom with dust in the corners: nothing in it
        dk, fl = K.mat("#1b1512", .85), metal_mat("#c9c2b2", .55, .45, "#6a5f50", 0.0); [box(q, dk, p, parent=g, bev=0) for q, p in (((w - .014, .003, h - .03), (0, -d / 2 + .009, z - .010)), ((w - .014, .003, h - .03), (0, d / 2 - .009, z - .010)), ((.003, d - .014, h - .03), (-w / 2 + .009, 0, z - .010)), ((.003, d - .014, h - .03), (w / 2 - .009, 0, z - .010)))]; box((w - .02, d - .02, .004), fl, (0, 0, z - h / 2 + .165), parent=g, bev=0)   # the bottom lies high, or a camera could not see it over the rim
    def lid(s, k=0.0): s.hinge.rotation_euler = (-math.radians(100) * k, 0, 0); return s


def calendar(month="JUNE", year=2015, ring=None, cross=(), note=None, w=.62, loc=(0, 0, 0), e=(0, 0, 0), parent=None, wire=True, part=1.0):
    """One calendar page with the true weekdays of that year. ring: day with a red ring, cross: days crossed out (part: how much of the last cross is drawn), note: big red words at the bottom. Origin: middle of the page."""
    import calendar as cal
    g = empty(loc, e, parent); h = w * (1.22 if not note else 1.36); red, ink, grey = K.mat("#b3231b", .6), K.mat("#1d1a17", .7), K.mat("#8d8577", .7); pen = K.mat("#c4170f", .45, coat=.3); n = 12; x, z = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-h / 2, h / 2, n)); y = -.06 * w * np.clip((x / w - .22) * 2, 0, 1) ** 1.5 * np.clip((-.36 - z / h) * 6, 0, 1)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"); k = (i * n + j).ravel(); mesh("page", np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + 1, k + n + 1, k + n], 1).astype(np.int32), paper_mat(), None, g); box((w, .002, w * .27), paper_mat("#b3231b", .2), (0, -.002, h / 2 - w * .135), parent=g, bev=0); o = text(month, .1, K.mat("#fbf3e0", .7), (0, -.0045, h / 2 - w * .142), parent=g); bpy.context.view_layer.update(); o.data.size = min(w * .27, .1 * w * .80 / max(.01, o.dimensions.x))
    m = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"].index(month) + 1; first, days = cal.monthrange(year, m); cw = w * .125; top = h / 2 - w * .36; at = lambda d: ((((first + d - 1) % 7) - 3) * cw, top - .085 * w - ((first + d - 1) // 7) * w * .118)
    [text(q, w * .055, grey, ((i - 3) * cw, -.002, top), parent=g, font="Inter-Bold.otf") for i, q in enumerate("MTWTFSS")]; [text(str(d), w * .098, red if (first + d - 1) % 7 == 6 else ink, (at(d)[0], -.002, at(d)[1]), parent=g, font="Inter-Black.otf") for d in range(1, days + 1)]; P = []
    if ring: cx, cz = at(ring); P.append(([(cx + w * (.074 + .004 * math.sin(2.3 * a)) * math.cos(a), -.005, cz + w * (.060 + .010 * a / 7) * math.sin(a)) for a in np.linspace(.6, 7.4, 40)], w * .0095, "#c4170f"))
    for i, d in enumerate(cross):
        cx, cz = at(d); r_ = w * .046; f = part if i == len(cross) - 1 else 1.0
        for q, (sx, lo) in enumerate(((1, 0), (-1, .5))):
            t = min(1, max(0, (f - lo) * 2))
            if t > .02: P.append(([(cx - sx * r_, -.005, cz + r_), (cx - sx * r_ + sx * 2 * r_ * t, -.005, cz + r_ - 2 * r_ * t)], w * .0085, "#c4170f"))
    if P: tubes(P, pen, 8, g)
    if note: o = text(note, .1, pen, (0, -.003, -h / 2 + w * .095), parent=g); bpy.context.view_layer.update(); o.data.size = .1 * w * .82 / max(.01, o.dimensions.x)
    if wire: tubes([([(x, .004 + .010 * math.sin(a), h / 2 - .004 + .014 * math.cos(a)) for a in np.linspace(0, 2 * PI, 11)], .0018, "#999999") for x in np.linspace(-w * .44, w * .44, 22)], metal_mat("#a8a49a", .3, .2), 5, g)
    return g


@memo
def rope_mat():
    N = Nodes("rope"); v = attr(N, "rest"); return N.done(N.n("BsdfPrincipled", {"Base Color": tint(N, rgb("#b58d55"), noise(N, v, 90, 4), .55, 1.35), "Roughness": .9, "Specular IOR Level": .15, "Normal": bump(N, noise(N, v, 260, 2), .6, .004)}))
def rope(a, b, r=.022, parent=None, turns=9):
    """Three-strand rope from a to b."""
    a, b = V(a), V(b); d = b - a; l = np.linalg.norm(d); F = K.frame(z=d / l, x=(1, 0, 0)); n = int(l * turns * 8) + 8; t = np.linspace(0, 1, n); return tubes([(a + np.outer(t, d) + (F[:, 0] * np.cos(t * l * turns * 2 * PI + q)[:, None] + F[:, 1] * np.sin(t * l * turns * 2 * PI + q)[:, None]) * r * .55, r * .60, "#b58d55") for q in (0, 2.094, 4.189)], rope_mat(), 7, parent)


class Cage:
    """Empty prison cage on a rope. The root is the point where the rope hangs from (loc); the floor of the cage is `drop` metres below it. swing(degrees x, degrees y), lower(drop)."""
    def __init__(s, loc=(0, -3, 7.0), drop=4.4, w=1.05, h=1.55, parent=None):
        s.h = h; s.root = empty(loc, parent=parent); iron = B.iron_mat("#26282b", .55, .5); s.body = g = empty((0, 0, 0), parent=s.root); q = w / 2; P = []; n = 7
        for i in range(n): x = -q + w * i / (n - 1); P += [([(x, y, .03), (x, y, h)], .0145, "#222222") for y in (-q, q)] + ([([(y, x, .03), (y, x, h)], .0145, "#222222") for y in (-q, q)] if 0 < i < n - 1 else [])
        tubes(P, iron, 10, g)
        for z in (.03, h * .52, h):
            for y in (-q, q): box((w + .05, .022, .055), iron, (0, y, z), parent=g, bev=.004); box((.022, w + .05, .055), iron, (y, 0, z), parent=g, bev=.004)
        m = B.timber_mat("#4a3420", "#94714a", 1.0, 0); [box((w - .02, w / 5 - .008, .035), m, (0, -q + w / 5 * (i + .5), .015), parent=g, bev=.004) for i in range(5)]; [box((.024, w, .03), iron, (x, 0, -.018), parent=g, bev=.004) for x in (-q * .6, q * .6)]
        tubes([([(sx * q, sy * q, h), (sx * q * .5, sy * q * .5, h + .22), (0, 0, h + .36)], .017, "#222222") for sx in (-1, 1) for sy in (-1, 1)], iron, 10, g); tubes([([(.055 * math.cos(a), 0, h + .40 + .055 * math.sin(a)) for a in np.linspace(0, 2 * PI, 21)], .014, "#222222")], iron, 8, g)
        box((.12, .035, .15), iron, (q * .33, -q - .02, h * .52), parent=g, bev=.008); cyl(.016, .004, K.mat("#050505", .9), (q * .33, -q - .037, h * .53), (PI / 2, 0, 0), g, n=14); s.line = rope((0, 0, 0), (0, 0, 1), parent=s.root, turns=9); ball((.050, .050, .065), rope_mat(), (0, 0, h + .50), parent=g, n=20); s.lower(drop)
    def lower(s, drop): s.body.location = (0, 0, -drop); l = drop - s.h - .44; s.line.location = (0, 0, -l); s.line.scale = (1, 1, l); return s
    def swing(s, x=0.0, y=0.0): s.root.rotation_euler = (math.radians(x), math.radians(y), 0); return s


def field_fence(x0=-4.0, x1=4.0, y=0.0, h=1.05, parent=None, seed=0, ground=True):
    """Old post and rail fence, grey split oak, a tuft of straw caught on it."""
    g = empty(parent=parent); r = np.random.RandomState(seed); n = max(1, round((x1 - x0) / 1.9)); m, mr = B.timber_mat("#54483a", "#a8977c", 1.0, 2), B.timber_mat("#54483a", "#a8977c", 1.0, 0); xs = np.linspace(x0, x1, n + 1); gz = lambda x: float(B.ground_z(x, y)) if ground else 0
    for x in xs: box((.12, .10, h + .32), m, (x, y + .03, gz(x) + h / 2 - .08), (r.normal() * .02, r.normal() * .025, r.normal() * .08), g, .016)
    for a, b in zip(xs[:-1], xs[1:]):
        for z in (.30, .62, .94):
            za, zb = gz(a) + z * h + r.normal() * .012, gz(b) + z * h + r.normal() * .012; box((b - a + .10, .045, .115), mr, ((a + b) / 2, y - .035 + r.normal() * .006, (za + zb) / 2), (r.normal() * .04, -math.atan2(zb - za, b - a), 0), g, .018)
    return g


def garden_chair(loc=(0, 0, 0), yaw=0, parent=None):   # slatted folding chair, paint coming off, seat at .44
    g = empty(loc, (0, 0, math.radians(yaw)), parent); m = paint_mat("#e8e2d2", "#8b6b47", .45, 0, chalk="#ffffff", dirt=.3); f = B.iron_mat("#3a4038", .5, .5); [box((.46, .055, .018), m, (0, -.19 + i * .075, .445), (.03, 0, 0), g, .005) for i in range(6)]; [box((.46, .018, .060), m, (0, .235 + i * .030, .56 + i * .095), (-.30, 0, 0), g, .005) for i in range(4)]
    for x in (-.20, .20): tubes([([(x, .20, .0), (x, -.20, .43)], .011, "#333333"), ([(x, -.22, 0), (x, .18, .43), (x, .34, .92)], .011, "#333333")], f, 8, g)
    return g


def patio(loc=(0, 0, 0), size=(2.7, 2.1), chair=True, rest=True, parent=None, seed=3):
    """All that is left: a neat stone patio, one garden chair (or nothing: chair=False) and one piece of castle wall as high as a chair (rest)."""
    g = empty(loc, parent=parent); r = np.random.RandomState(seed); w, d = size; y = -d / 2; cs = ["#cfc3a8", "#b9ab8e", "#d8cdb4", "#a99e86", "#c2b190"]; rows = 5
    box((w - .02, d - .02, .05), K.mat("#6f6552", .95), (0, 0, .015), parent=g, bev=.004)
    for k in range(rows):
        x = -w / 2; hh = d / rows
        while x < w / 2 - .02:
            l = min(r.uniform(.38, .74), w / 2 - x); l = w / 2 - x if w / 2 - x - l < .24 else l; B.stone_piece((l - .016, hh - .016, .07), (x + l / 2, y + hh / 2, .035 + r.normal() * .003), g, (r.normal() * .006, r.normal() * .006, 0), cs[r.randint(5)], .012); x += l
        y += hh
    if rest:   # stump of the round tower, broken off at the height of a seat
        q = empty((-w / 2 + .52, d / 2 - .48, .06), (0, 0, .3), g)
        for k, (z0, z1) in enumerate(((0, .20), (.205, .42), (.425, .66))):
            for i in range(7):
                a = 2 * PI * (i + .5 * (k % 2)) / 7
                if (k == 2 and i not in (1, 2, 3)) or (k == 1 and i in (5, 6)): continue
                o = B.round_block(.26, .43, a + .02, a + 2 * PI / 7 - .02, z0, z1 - (.05 * r.rand() if k == 2 else 0), col(cs[r.randint(5)])); o.parent = q
        cyl(.30, .14, K.mat("#6f6552", .95), parent=q, n=24); [B.stone_piece(r.uniform(.05, .13, 3), (-w / 2 + .52 + r.normal() * .5, d / 2 - .9 + r.normal() * .14, .09), g, tuple(r.uniform(-.5, .5, 3)), cs[r.randint(5)], .012) for _ in range(6)]
    if chair: garden_chair((.42, .05, .07), 14, g)
    return g


# ================================================================ rooms
def bed(c="#a5382c", loc=(0, 0, 0), yaw=0, parent=None, w=.88, l=1.42, lump=False):
    """Small wooden bed with a wool blanket and one pillow (head end at +y). lump: somebody lies under the blanket."""
    g = empty(loc, (0, 0, math.radians(yaw)), parent); m, a = wood_mat("#6b4322", "#b27d48", 1.0, 2), wood_mat("#6b4322", "#b27d48", 1.0, 0)
    for y, h in ((l / 2, .72), (-l / 2, .46)): [box((.065, .065, h), m, (sg * w / 2, y, h / 2), parent=g, bev=.010) for sg in (-1, 1)]; box((w, .035, h - .28), a, (0, y, .24 + (h - .28) / 2), parent=g, bev=.010); [ball(.045, m, (sg * w / 2, y, h + .02), parent=g, n=16) for sg in (-1, 1)]
    [box((.035, l, .14), wood_mat("#6b4322", "#b27d48", 1.0, 1), (sg * w / 2, 0, .27), parent=g, bev=.008) for sg in (-1, 1)]; C = K.Clay("#efe9da"); C.add(K.rbox((0, 0, .36), (w / 2 - .02, l / 2 - .03, .085), .05)); C.mesh(cloth_mat("#efe9da", 160, .1, .08), .012, g, "mattress")
    Q = K.Clay(c); Q.add(K.rbox((0, -.14, .385), (w / 2 + .012, l / 2 - .12, .10), .06)); lump and [Q.add(K.ell(*q), k=.12) for q in (((0, -.02, .46), (.25, .34, .17)), ((-.10, -.42, .45), (.09, .24, .09)), ((.10, -.42, .45), (.09, .24, .09)))]; Q.cut(K.rbox((0, 0, .27), (w / 2 - .01, l, .07), .01)); Q.bump(lambda P: .010 * K.wob(P, .11, 3) + .004 * K.wob(P, .04, 5)); Q.mesh(cloth_mat(c, 70, .5, .25), .011, g, "blanket"); F = K.Clay("#efe9da"); F.add(K.rbox((0, l / 2 - .33, .435), (w / 2 + .010, .085, .055), .045)); F.bump(lambda P: .006 * K.wob(P, .07, 4)); F.mesh(cloth_mat("#efe9da", 160, .1, .08), .010, g, "sheet")
    W = K.Clay("#f4efe2"); W.add(K.ell((0, l / 2 - .16, .50), (w * .36, .15, .085))); W.bump(lambda P: .008 * K.wob(P, .06, 1)); W.mesh(cloth_mat("#f4efe2", 160, .1, .08), .010, g, "pillow"); return g


def tiled_roof(w=3.1, d=2.9, rise=.75, parent=None, seed=4):
    """Loose gable roof, ridge along x, like the lid of a box. Origin: middle of its lower edge plane."""
    g = empty(parent=parent); r = np.random.RandomState(seed); L = math.hypot(d / 2, rise); a = math.atan2(rise, d / 2); cc = B.pal(["#8a4a30", "#a35a38", "#74402c", "#93603f", "#6b4534"]); VV, FF, CC = [], [], []; n = 0; tw = .155; rows = int(L / .115)
    for s in (-1, 1):
        up = V(0, -s * math.cos(a), math.sin(a)); no = V(0, s * math.sin(a), math.cos(a)); o = V(0, s * d / 2, 0)
        for i in range(rows + 1):
            for x in np.arange(-w / 2 + (i % 2) * tw / 2, w / 2 - .05, tw): p = o + V(x, 0, 0) + up * i * .115; k = r.normal() * .004; q = [p + no * (.034 + k), p + V(tw - .006, 0, 0) + no * (.034 + r.normal() * .003), p + V(tw - .006, 0, 0) + up * .15 + no * .012, p + up * .15 + no * .012]; VV += q + [z - no * .02 for z in q]; FF += [[n + e for e in f] for f in ((0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (7, 4, 0, 3))]; CC += [cc[r.randint(5)] * r.uniform(.75, 1.2)] * 8; n += 8
        b = box((w, L, .05), B.timber_mat("#4a3420", "#94714a", 1.0, 0), o + up * L / 2 - no * .02, parent=g, bev=.004); b.rotation_euler = (-s * a, 0, 0)
    mesh("tiles", np.array(VV), np.array(FF, np.int32), B.roof_mat(), np.array(CC), g, False); [lathe([(.06, 0), (.066, .02), (.06, .26)], B.roof_mat(), (x, 0, rise + .035), (0, PI / 2, 0), g, 14) for x in np.arange(-w / 2, w / 2 - .1, .26)]
    [mesh("gable", [(x, -d / 2 + .05, 0), (x, d / 2 - .05, 0), (x, 0, rise - .03)], [(0, 1, 2)], B.plaster_mat(), None, g, False) for x in (-w / 2 + .08, w / 2 - .08)]; return g


class OpenHouse:
    """Picture 9: the castle from above without its roof, four rooms with one bed each. Middle at loc, 2.7 x 2.7 m inside. roof(0 = on, 1 = lifted off to the left). lump: number of the bed somebody lies in (0 = near left)."""
    COLOURS = ("#93382c", "#3a5876", "#a8822f", "#53704a")
    def __init__(s, loc=(0, .75, 0), parent=None, lump=0, h=.95):
        s.root = g = empty(loc, parent=parent); w = 1.36; t = .20; wall = wall_mat("#efdfc0"); mesh("boards", [(-w, -w, .05), (w, -w, .05), (w, w, .05), (-w, w, .05)], [(0, 1, 2, 3)], floor_mat("#b98a52", "#96693a"), None, g)
        for e in range(4):
            q = empty((0, 0, 0), (0, 0, e * PI / 2), g); box((2 * w, .03, h), wall, (0, -w + .015, h / 2), parent=q, bev=0)
            zs = np.linspace(0, h, 6); r = np.random.RandomState(e)
            for k in range(5):
                x = -w - t
                while x < w + t - .02: l = min(r.uniform(.30, .52), w + t - x); l = w + t - x if w + t - x - l < .18 else l; B.stone_piece((l - .010, t, zs[1] - .010), (x + l / 2, -w - t / 2, zs[k] + zs[1] / 2), q, c=B.STONE[r.randint(6)], bev=.012); x += l
            [B.stone_piece((.26, t + .02, .20), (x, -w - t / 2, h + .10), q, c=B.STONE[r.randint(6)]) for x in np.linspace(-1.02, 1.02, 5)]
            R = empty((-w - t / 2, -w - t / 2, 0), parent=q)
            for k in range(6): B.stone_piece((.52, .52, .195), (0, 0, .10 + k * .20), R, (0, 0, .0), B.STONE[(k + e) % 6], .03)
            [B.stone_piece((.16, .16, .18), (sx * .18, sy * .18, 1.29), R, c=B.STONE[(k + e) % 6]) for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]
        plaster = wall_mat("#f3e6cc"); box((2 * w, .10, h - .06), plaster, (0, 0, (h - .06) / 2), parent=g, bev=.006); [box((.10, w - .06, h - .062), plaster, (0, sg * (w / 2 + .02), (h - .062) / 2), parent=g, bev=.006) for sg in (-1, 1)]; s.beds = []
        for i, (x, y) in enumerate(((-.70, -.66), (.70, -.66), (-.70, .72), (.70, .72))): s.beds.append(bed(s.COLOURS[i], (x, y, .05), 0, g, .80, 1.18, lump == i))
        s.lid = empty((0, 0, h + .22), parent=g); tiled_roof(2 * w + .1, 2 * w + .1, .80, s.lid); s.roof(1)
    def roof(s, k=1.0): s.lid.location = (-3.4 * k, .0, 1.17 + 2.2 * k); s.lid.rotation_euler = (0, -.55 * k, 0); return s


def sofa(loc=(0, -2.2, 0), yaw=0, w=2.7, parent=None, c="#692019"):
    """Deep red velvet sofa, a little worn, seat at .46. yaw 0: its front looks to -y; in the living room it faces the window (yaw 180)."""
    g = empty(loc, (0, 0, math.radians(yaw)), parent); m = cloth_mat(c, 60, .55, .16, .30); h = .014; q = w / 2; A = K.Clay(c); A.add(K.rbox((0, .05, .22), (q - .04, .40, .13), .05)); A.add(K.rbox((0, .36, .58), (q - .06, .13, .42), .10), k=.02); [A.add(K.rbox((sg * (q - .13), -.01, .40), (.13, .46, .29), .11), k=.015) for sg in (-1, 1)]; A.bump(lambda P: .006 * K.wob(P, .16, 2)); A.mesh(m, h, g, "sofa"); n = 3; cw = (w - .54) / n
    for i in range(n):
        x = -q + .27 + cw * (i + .5); C = K.Clay(c); C.add(K.rbox((x, -.10, .40), (cw / 2 - .004, .36, .095), .055)); C.bump(lambda P: .014 * np.exp(-(((P[:, 0] - x) / .16) ** 2 + ((P[:, 1] + .12) / .16) ** 2)) * np.where(P[:, 2] > .4, -1, 0) + .004 * K.wob(P, .09, i)); C.mesh(m, .012, g, "cushion"); D = K.Clay(c); D.add(K.rbox((x, .215, .70), (cw / 2 - .004, .10, .25), .08, (-.10, 0, 0))); D.bump(lambda P: .006 * K.wob(P, .10, i + 5)); D.mesh(m, .012, g, "back cushion")
    [lathe([(1e-4, 0), (.022, 0), (.034, .09), (1e-4, .09)], wood_mat("#4a2a14", "#8a5a30", 1.0, 2), (sx * (q - .14), sy * .30 + .03, 0), parent=g, n=16) for sx in (-1, 1) for sy in (-1, 1)]; return g


class StrawWindow:
    """Picture 17: a big window packed solid with straw up to the glass, red curtains in front. curtains(0 shut to 1 open). The wall is the plane y = 0, the room lies at negative y."""
    def __init__(s, w=2.2, h=1.35, z=1.62, parent=None, c="#6f231c"):
        s.root = g = empty(parent=parent); s.w = w; tall = paint_mat("#eee6d4", "#b89f78", .15, chalk="#ffffff", dirt=0, rough=.4); z0, z1 = z - h / 2, z + h / 2; r = np.random.RandomState(6); n = 26000; q = np.c_[r.uniform(-w / 2, w / 2, n), .062 + r.uniform(0, 1, n) ** 1.6 * .09, r.uniform(z0, z1, n)]; D = r.normal(size=(n, 3)) * [1.5, .035, .42]
        B.strands(q, D, np.tile((0, 1.0, 0), (n, 1)), r.uniform(.14, .36, n), r.uniform(.0028, .0050, n), B.straw_colours(r, n) * (1.10 - .62 * np.exp(-((((q[:, 2] - z0) / (h / 3) + .12) % 1 - .5) / .055) ** 2) - .5 * (q[:, 1] - .062) / .09)[:, None], B.straw_mat(), r.uniform(0, .015, n), rings=4, name="packed", parent=g); mesh("dark", [(-w / 2, .22, z0), (w / 2, .22, z0), (w / 2, .22, z1), (-w / 2, .22, z1)], [(0, 1, 2, 3)], K.mat("#b98a3a", .9), None, g)
        for sg in (-1, 1): box((.09, .13, h + .18), tall, (sg * (w / 2 + .03), -.005, z), parent=g, bev=.010); box((w + .24, .126, .09), tall, (0, -.005, z + sg * (h / 2 + .04)), parent=g, bev=.010)
        for x in (-w / 6, w / 6): box((.045, .07, h), tall, (x, .0, z), parent=g, bev=.008)
        box((w, .066, .040), tall, (0, .0, z + h * .16), parent=g, bev=.008); box((w + .30, .13, .05), tall, (0, -.03, z0 - .10), parent=g, bev=.014); G = Nodes("glass"); mesh("glass", [(-w / 2, .045, z0), (w / 2, .045, z0), (w / 2, .045, z1), (-w / 2, .045, z1)], [(0, 1, 2, 3)], G.done(G.n("MixShader", {0: G.math("MULTIPLY", G.n("Fresnel", {"IOR": 1.45}).outputs[0], .9), 1: G.n("BsdfTransparent").outputs[0], 2: G.n("BsdfGlossy", {"Roughness": .03}).outputs[0]})), None, g)
        brass = metal_mat(); zr = z1 + .20; cyl(.018, w + 1.0, brass, (-(w + 1.0) / 2, -.17, zr), (0, PI / 2, 0), g, n=16); [ball(.040, brass, (sg * (w + 1.0) / 2, -.17, zr), parent=g, n=16) for sg in (-1, 1)]; s.nx, s.nz = 90, 12; s.m = cloth_mat(c, 80, .45, .2, .1); s.top, s.low = zr - .02, z0 - .28; k = np.arange((s.nz - 1) * s.nx).reshape(s.nz - 1, s.nx)[:, :-1].ravel(); f = np.stack([k, k + 1, k + s.nx + 1, k + s.nx], 1).astype(np.int32)
        s.sheet = [mesh("curtain", np.random.rand(s.nx * s.nz, 3), f, s.m, None, g) for _ in (-1, 1)]; s.curtains(1)
    def curtains(s, k=1.0):
        for o, sg in zip(s.sheet, (-1, 1)):
            u, t = np.meshgrid(np.linspace(0, 1, s.nx), np.linspace(0, 1, s.nz)); W = B.lerp(s.w / 2 + .40, .42, k); a = B.lerp(.028, .062, k); x = sg * (s.w / 2 + .38 - u * W); y = -.17 + a * np.sin(u * 2 * PI * 9 + .8 * np.sin(u * 7)) * (.75 + .25 * t); v = np.stack([x, y, s.top + (s.low - s.top) * t], -1).reshape(-1, 3); o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.attributes["rest"].data.foreach_set("vector", np.stack([u * 1.6, u * 0, -t * 1.8], -1).reshape(-1, 3).astype(np.float32).ravel()); o.data.update()
        return s


def living_room(view="window", curtains=1.0, sofa_=True):
    """ROOM: window wall at y = 0, sofa at y = -2.2 facing it, plain cream wall behind it at y = -3.6. view: "window" = from behind the sofa (17), "sofa" = from the window side (16). Returns the StrawWindow (or None)."""
    s = 1 if view == "sofa" else -1; B.sky(sun=(-.72, .55 * s, .62), warm="#ffdfae", power=5.5, fill=1.0); wall = wall_mat("#f6e6c6"); g = empty(); mesh("floor", [(-3.3, -7, 0), (3.3, -7, 0), (3.3, 3, 0), (-3.3, 3, 0)], [(0, 1, 2, 3)], floor_mat("#b98a52", "#96693a"), None, g); skirt = paint_mat("#f4ecdc", "#b89f78", .08, chalk="#ffffff", dirt=0, rough=.4); w = None
    if view == "window": w = StrawWindow(parent=g); wall_with_holes(6.6, 4.6, [(3.3 - 1.1, 3.3 + 1.1, 1.62 - .675, 1.62 + .675)], wall, g, (-3.3, 0, 0)); box((6.6, .03, .16), skirt, (0, -.015, .08), parent=g, bev=.006); w.curtains(curtains)
    else: box((6.6, .2, 4.6), wall, (0, -3.7, 2.3), parent=g, bev=0); box((6.6, .03, .16), skirt, (0, -3.585, .08), parent=g, bev=.006)
    if sofa_: sofa((0, -2.2, 0), 180, parent=g)
    K.area((-2.6, -2.2 + 2.4 * s, 3.0), (0, -1.2, 1.0), 70, 2.0, "#fff0d8", 2.6); return w


def armchair(loc=(0, 0, 0), yaw=0, parent=None, c="#692019"):   # picture 5: wing chair, seat at .46
    g = empty(loc, (0, 0, math.radians(yaw)), parent); m = cloth_mat(c, 60, .5, .16, .30); A = K.Clay(c); A.add(K.rbox((0, .04, .24), (.46, .42, .13), .05)); A.add(K.rbox((0, .36, .72), (.42, .13, .56), .12, (-.08, 0, 0)), k=.03); [A.add(K.rbox((sg * .44, -.02, .44), (.11, .44, .26), .10), k=.02) for sg in (-1, 1)]; [A.add(K.rbox((sg * .42, .24, .92), (.055, .17, .27), .05, (0, 0, sg * -.12)), k=.05) for sg in (-1, 1)]; A.bump(lambda P: .006 * K.wob(P, .15, 2)); A.mesh(m, .012, g, "chair")
    C = K.Clay(c); C.add(K.rbox((0, -.10, .41), (.325, .36, .085), .055)); C.bump(lambda P: .005 * K.wob(P, .09, 1)); C.mesh(m, .011, g, "cushion"); [lathe([(1e-4, 0), (.020, 0), (.034, .11), (1e-4, .11)], wood_mat("#4a2a14", "#8a5a30", 1.0, 2), (sx * .38, sy * .34 + .02, 0), parent=g, n=16) for sx in (-1, 1) for sy in (-1, 1)]; return g


class FloorLamp:   # picture 5: standing lamp with a cloth shade and a cord. on(0 to 1)
    def __init__(s, loc=(0, 0, 0), parent=None, h=1.75):
        s.root = g = empty(loc, parent=parent); brass = metal_mat(); lathe([(1e-4, 0), (.16, 0), (.165, .012), (.13, .030), (.03, .045), (.016, .08), (.014, h - .26), (1e-4, h - .26)], brass, parent=g, n=40); s.shade = Lamp("#e3d2a8", "#ffc766", 3.2, (0, .02, .22), rough=.85, coat=0, edge=.35); n = 48; a = np.linspace(0, 2 * PI, n + 1); v = [(R * math.cos(q), R * math.sin(q), z) for R, z in ((.23, -.16), (.145, .15)) for q in a]; o = mesh("shade", v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], s.shade.m, None, g); o.location = (0, 0, h - .17); [tubes([([(R * math.cos(q), R * math.sin(q), z) for q in a], .006, "#ffffff")], cloth_mat("#8a6a34", 200), 8, o) for R, z in ((.23, -.16), (.145, .15))]; s.cord = tubes([([(.10, -.06, h - .30), (.10, -.06, h - .62)], .0035, "#222222")], brass, 6, g); ball(.013, brass, (.10, -.06, h - .63), parent=g, n=12); s.on(0)
    def on(s, k=1.0): s.shade.set(k); return s


def mallet(loc=(0, 0, 0), e=(0, 0, 0), parent=None, size=1.0):   # big wooden mallet, handle along -y from the middle of the head, 1.1 m long
    g = empty(loc, e, parent, size); m, a = B.timber_mat("#5a3a1c", "#b98a52", 1.0, 0), B.timber_mat("#7a5a34", "#cda268", 1.0, 2); lathe([(1e-4, -.19), (.078, -.19), (.090, -.178), (.096, -.08), (.096, .08), (.090, .178), (.078, .19), (1e-4, .19)], m, e=(0, PI / 2, 0), parent=g, n=40); [lathe([(.093, -.013), (.098, -.011), (.098, .011), (.093, .013)], B.iron_mat("#2b2c2e", .5, .45), (x, 0, 0), (0, PI / 2, 0), g, 40) for x in (-.13, .13)]; cyl(.022, 1.15, a, (0, .13, 0), (PI / 2, 0, 0), g, r2=.026, n=20); return g


def watering_can(loc=(0, 0, 0), e=(0, 0, 0), parent=None, size=1.0):   # galvanised, spout to +x, handle to -x
    g = empty(loc, e, parent, size); m = metal_mat("#a7aaa6", .42, .7, "#5c605c", .85); lathe([(1e-4, 0), (.125, 0), (.130, .008), (.126, .016), (.120, .20), (.126, .208), (.122, .222), (.060, .252), (.056, .245), (.112, .214), (.112, .02), (1e-4, .02)], m, parent=g, n=48); tubes([([(.115, 0, .05), (.24, 0, .16), (.37, 0, .285)], [.030, .021, .017], "#ffffff"), ([(-.115, 0, .06), (-.215, 0, .10), (-.225, 0, .20), (-.13, 0, .30), (.0, 0, .33), (.075, 0, .235)], .011, "#ffffff")], m, 12, g); o = lathe([(1e-4, .03), (.052, .03), (.052, .022), (.016, 0), (1e-4, 0)], m, (.365, 0, .280), (0, .85, 0), g, 24); return g


# ================================================================ pictures of every prop
def lawn(cam, aim, holes=(), flowers=26, hedge=True, angle=24):
    B.sky(**getattr(B, "SUN", dict(turn=-.35, sun=(-.88, -.34, .62), warm="#ffe0b0", power=6.4, fill=1.0))); B.ground(); B.grass(cam[:2], aim=math.atan2(aim[1] - cam[1], aim[0] - cam[0]), angle=angle, holes=holes, flowers=flowers); hedge and B.countryside()
def v_tower(): cam, aim = (-.35, -5.6, 1.35), (-.05, 0, 1.38); lawn(cam, aim); YearTower((-.62, 0)).set(1.5, 1, 1, 0); YearTower((.58, 0)).set(4, 4, 0, 1, 12); B.camera(cam, aim, 47)
def v_short():   # both states of the short tower side by side
    cam, aim = (-.35, -5.6, 1.35), (-.05, 0, 1.38); lawn(cam, aim); YearTower((-.62, 0), short=True).set(0, 0, cross=1); YearTower((.66, 0), short=True).set(4, 4, 0, 1, 0); B.camera(cam, aim, 45)
def v_shortstart(): cam, aim = (0, -2.6, .75), (-.02, 0, .62); lawn(cam, aim); YearTower((0, 0), short=True).set(0, 0, 1, 0, cross=1, label=True); B.camera(cam, aim, 50)
def v_shortprops():
    cam, aim = (0, -3.0, 1.35), (0, 0, 1.0); lawn(cam, aim); finished_plate((-.27, 0, 1.52)); building_label((.27, 0, 1.52), (0, 0, 0)); r = LabelRoll(); r.root.location = (-.30, -.05, 1.12); r.pull((.42, -.32, 1.12), .02); Label(torn=True).along([(-.50, 0, .72), (-.22, .05, .66), (.02, 0, .74)]); binoculars((.20, .1, .74), (.15, 0, .35), size=1.3); B.camera(cam, aim, 60)
def v_yard():   # everything new for pictures 5 to 12 side by side
    cam, aim = (0, -5.2, 1.25), (0, 0, 1.25); lawn(cam, aim); b = law_book(); b.location = (-.95, 0, 2.05); b.rotation_euler = (.0, 0, .30); demolish_notice().location = (-.05, 0, 2.05); council_order().location = (.72, 0, 2.05); roof_tile((1.10, -.3, 1.45), (1.0, .2, .4)); x = LetterBox((-.80, 0, 0), words="OBJECTIONS"); Cobweb(x).set(1); YearTower((.55, 0), short=True).set(1, 1); B.camera(cam, aim, 48)
def v_door(): cam, aim = (.25, -5.6, 1.2), (0, 0, 1.15); lawn(cam, aim); d = OakDoor(doormat=True); notice(("DEMOLISH",), loc=(0, -.05, 1.42), e=(0, .035, 0), parent=d.leaf); B.camera(cam, aim, 46)
def v_letterbox(): cam, aim = (.75, -3, 1.72), (-.05, 0, 1.22); lawn(cam, aim); LetterBox().lid(.85); B.camera(cam, aim, 48)
def v_calendar(): cam, aim = (-.3, -3.4, 1.3), (0, 0, 1.25); lawn(cam, aim); [calendar(*q[:2], ring=q[2], cross=q[3], note=q[4], loc=(x, 0, z), w=.56) for q, x, z in ((("JUNE", 2015, 24, (), None), -.33, 1.75), (("JULY", 2015, None, (), None), .33, 1.75), (("JUNE", 2016, 6, (1, 2, 3), "3 DAYS LEFT"), 0, .92))]; B.camera(cam, aim, 50)
def v_cage(): cam, aim = (.55, -9.6, .75), (.05, -3, 2.1); lawn(cam, aim); Cage((0, -3, 7.2), 4.6).swing(0, 2.5); B.camera(cam, aim, 40)
def v_beds(): cam, aim = (.2, -2.9, 6.6), (.05, .75, .6); lawn((.2, -6.5), aim, ((-1.6, 1.6, -.9, 2.4),), 40, False, 40); OpenHouse().roof(1); B.camera(cam, aim, 34)
def v_sofa(): living_room("sofa"); B.camera((.1, 2.2, 1.45), (0, -2.2, .9), 34)
def v_window(): living_room("window", .8); B.camera((.05, -5.8, 2.1), (0, 0, 1.35), 44)
def v_fence(): cam, aim = (1.2, -4.2, 1.5), (0, .3, .65); lawn(cam, aim); field_fence(-4, 4, 0); watering_can((-.55, -.9, .03), (0, 0, -.6)); mallet((.55, -.30, .10), (-1.80, 0, .15)); B.camera(cam, aim, 42)
def v_patio(): cam, aim = (1, -4.7, 3.7), (0, -.15, .1); lawn(cam, aim, ((-1.4, 1.4, -1.4, .8),), 40, False, 40); patio((0, -.3, 0)); B.camera(cam, aim, 44)
def v_chair(): cam, aim = (.2, -7, 2.0), (.1, 0, .8); lawn(cam, aim); armchair((-.15, 0, 0), -8); FloorLamp((.72, .1, 0)).on(1); B.camera(cam, aim, 62)
def v_evidence(): court(pews=False, back=False, chair=False); toy_castle((-.14, -1.58, .85), 8); [toy_bale(l, e, i) for i, (l, e) in enumerate((((.47, -1.72, .90), (0, 0, .3)), ((.50, -1.55, .90), (0, 0, .1)), ((.49, -1.64, 1.0), (0, 0, .25)), ((-.10, -1.80, .955), (-.35, 0, .1))))]; helmet((-.60, -1.72, .90), (0, 0, .5), size=.42); gavel((.20, -1.86, .85), (0, 0, .7)); B.camera((-.75, -4.0, 1.75), (.02, -1.6, 1.0), 50)
def v_court(): court(); B.camera((1.7, -5.6, 1.7), (-.45, -.3, 1.5), 34)
def v_courtback(): court(view="back", bench=False, table=False, chair=False, front=False); B.camera((.05, 1.7, 1.45), (.05, -2.5, 1.12), 34)


# ================================================================ the short version: book, thought cloud, cobweb, papers of the council, one tile
def law_book(parent=None, w=.56, h=.68, d=.15):
    """Ridiculously thick red law book, cover to -y, spine at -x. PLANNING / LAW in cream, both 0.50 m wide, on red cloth with a gold line; brass corners, cream pages, a ribbon. Origin: its middle."""
    g = empty(parent=parent); red = cloth_mat("#a3161a", 220, .2, .16, .22); cream = K.mat("#fff3d2", .5, emit=.05); gold = metal_mat("#d9a93c", .28, .25); N = Nodes("pages"); v = attr(N, "rest"); k = N.n("SeparateXYZ", {0: v}).outputs[1]; l = noise(N, N.n("CombineXYZ", {0: 0.0, 1: k, 2: 0.0}).outputs[0], 420, 3); pg = N.done(N.n("BsdfPrincipled", {"Base Color": mix(N, l, rgb("#b99f6d"), rgb("#fff4d6")), "Roughness": .85, "Normal": bump(N, l, .6, .003)}))
    box((w - .030, d - .034, h - .036), pg, (.004, 0, 0), parent=g, bev=.004)
    for q in (-1, 1): box((w, .018, h), red, (.004, q * (d / 2 - .009), 0), parent=g, bev=.007)
    n = 18; a = np.linspace(-PI / 2, PI / 2, n); arc = np.r_[np.stack([-w / 2 + .012 - .030 * np.cos(a), d / 2 * np.sin(a)], 1), np.stack([-w / 2 + .016 - .014 * np.cos(a[::-1]), (d / 2 - .014) * np.sin(a[::-1])], 1)]; m = len(arc); mesh("spine", [(x, y, z) for z in (-h / 2, h / 2) for x, y in arc], [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [(i, m - 1 - i, m - 2 - i, i + 1) for i in range(n - 1)] + [(m + i + 1, 2 * m - 2 - i, 2 * m - 1 - i, m + i) for i in range(n - 1)], red, None, g)
    for z in (-.27, -.13, .13, .27): tubes([(np.stack([-w / 2 + .012 - .033 * np.cos(a), (d / 2 + .002) * np.sin(a), a * 0 + z], 1), .0075, "#a3161a")], gold, 8, g)
    y = -d / 2 - .0008
    for a_, b_, x, z in ((w - .050, .006, 0, h / 2 - .030), (w - .050, .006, 0, -h / 2 + .030), (.006, h - .056, -w / 2 + .028, 0), (.006, h - .056, w / 2 - .022, 0)): box((a_, .003, b_), gold, (x + .003, y, z), parent=g, bev=.001)
    for t, z, ww in (("PLANNING", .165, .455), ("LAW", .0, .455)): o = text(t, .1, cream, (.004, y - .001, z), parent=g, ext=.0025); bpy.context.view_layer.update(); o.data.size = .1 * ww / o.dimensions.x
    lathe([(1e-4, -.004), (.050, -.004), (.052, 0), (.050, .004), (1e-4, .004)], gold, (.004, y, -.205), (PI / 2, 0, 0), g, 40); sc = K.mat("#8d1417", .5); box((.006, .004, .058), sc, (.004, y - .005, -.205), parent=g, bev=.001); box((.056, .004, .006), sc, (.004, y - .005, -.187), parent=g, bev=.001); [lathe([(1e-4, 0), (.013, .002), (.010, .009), (1e-4, .010)], sc, (.004 + q * .024, y - .005, -.214), parent=g, n=16) for q in (-1, 1)]; [box((.0016, .003, .022), sc, (.004 + q * .024, y - .005, -.198), parent=g, bev=0) for q in (-1, 1)]
    for sx in (1,):
        for sz in (-1, 1): mesh("corner", [(w / 2 + .006, yy, sz * (h / 2 + .002)) if i == 0 else (w / 2 - .070, yy, sz * (h / 2 + .002)) if i == 1 else (w / 2 + .006, yy, sz * (h / 2 - .074)) for yy in (y - .003, y + .012) for i in range(3)], [(0, 1, 2) if sz > 0 else (0, 2, 1), (0, 3, 4, 1), (0, 2, 5, 3), (1, 4, 5, 2)], gold, None, g, False)
    tubes([([(-.10, -.010, -h / 2 + .02), (-.10, -.014, -h / 2 - .045), (-.085, -.030, -h / 2 - .095)], .008, "#e8c14a")], cloth_mat("#e2b43a", 200), 8, g); return g


@memo
def cloud_mat():   # thick white thought: soft, blueish in its hollows, a little light of its own
    N = Nodes("thought"); v = attr(N, "rest"); n = noise(N, v, 9, 4); k = mix(N, n, rgb("#e6eefb"), rgb("#ffffff")); return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .95, "Specular IOR Level": .1, "Subsurface Weight": .25, "Subsurface Radius": (.05, .06, .08), "Emission Color": rgb("#eef4ff"), "Emission Strength": .16, "Normal": bump(N, noise(N, v, 16, 4), .22, .02)}))


class ThoughtCloud:
    """Fat white thought cloud, about 1.6 x 1.3 m, faces -y, with a moving picture in it and two small puffs that lead down to a head.
    files: the pictures of the little film inside. set(film=0 to 1 which of them, push=(x, z) dent and lean when something hits it, burst=seconds since it burst or None, puffs=((x, y, z), (x, y, z)) in the world)."""
    RX, RZ = .78, .68
    def __init__(s, loc, files, parent=None, yaw=0.0, seed=5):
        s.loc = V(loc); s.root = empty(loc, (0, 0, yaw), parent); r = np.random.RandomState(seed); C = B.Clay("#ffffff"); m = cloud_mat(); s.balls = []; C.add(B.ell((0, .10, 0), (s.RX * .86, .20, s.RZ * .86)))
        n = 13
        for i in range(n):   # fat puffs all round the picture, the big ones at the bottom
            a = 2 * PI * (i + r.uniform(-.16, .16)) / n + .10; q = r.uniform(.150, .225) * (1.08 if math.sin(a) < -.3 else 1.0); p = V(math.cos(a) * (s.RX - .13), .02 + r.uniform(-.03, .03), math.sin(a) * (s.RZ - .115)); s.balls.append((p, q)); C.add(B.ell(tuple(p), (q * 1.10, q * .92, q)), k=.035)
        s.body = C.mesh(m, .014, s.root, "thought cloud"); s.wob = [q for q in r.uniform(0, 6, 3)]
        im = [bpy.data.images.load(str(f), check_existing=True) for f in files]; s.im = im
        for q in im: q.colorspace_settings.name = "Filmic sRGB"
        w, h = im[0].size; N = Nodes("film"); uv = attr(N, "uvw"); x, z, _ = N.n("SeparateXYZ", {0: uv}).outputs; s.tex = N.n("TexImage", {"Vector": uv}, image=im[0], extension="EXTEND"); d = N.math("SQRT", N.math("ADD", N.math("POWER", N.math("MULTIPLY", N.math("SUBTRACT", x, .5), 2.0), 2.0), N.math("POWER", N.math("MULTIPLY", N.math("SUBTRACT", z, .5), 2.0), 2.0))); d = N.math("ADD", d, N.math("MULTIPLY", N.math("SUBTRACT", noise(N, attr(N, "rest"), 5, 4), .5), .22))
        f = N.n("MapRange", {0: d, 1: .86, 2: 1.0}, clamp=True, interpolation_type="SMOOTHSTEP").outputs[0]; s.fade = N.n("Value"); s.fade.outputs[0].default_value = 0; f = N.math("MAXIMUM", f, s.fade.outputs[0]); c = mix(N, f, s.tex.outputs[0], rgb("#ffffff", 1.2)); card = N.done(N.n("Emission", {"Color": c, "Strength": .56}))
        cw, ch = s.RX * 1.70, s.RZ * 1.66; nn = 40; a, b = np.meshgrid(np.linspace(0, 1, nn), np.linspace(0, 1, nn), indexing="ij"); a, b = a.ravel(), b.ravel(); X, Z = (a - .5) * 2, (b - .5) * 2; k = np.maximum(np.abs(X), np.abs(Z)) / np.maximum(np.hypot(X, Z), 1e-6); X, Z = X * k, Z * k   # a square bent to a disc
        i, j = np.meshgrid(np.arange(nn - 1), np.arange(nn - 1), indexing="ij"); q = (i * nn + j).ravel(); s.card = mesh("film", np.stack([X * cw / 2, -.125 + .05 * (X ** 2 + Z ** 2), Z * ch / 2], 1), np.stack([q, q + nn, q + nn + 1, q + 1], 1).astype(np.int32), card, None, s.root); asp = (cw / ch) / (w / h); u = X * .5 * min(1, asp); t = Z * .5 * min(1, 1 / asp); at = s.card.data.attributes.new("uvw", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", np.stack([u * 1.06 + .565, t * 1.06 + .50, u * 0], 1).astype(np.float32).ravel()); s.card.visible_shadow = False
        s.card.data.update(); s.puffs = [ball((q * 1.12, q, q), m, n=28) for q in (.125, .075)]
        s.bits = []   # what flies off when it bursts
        for i in range(40):
            p, q = s.balls[i % n] if i < 2 * n else (V(r.uniform(-.55, .55), r.uniform(-.1, .1), r.uniform(-.45, .45)), .16); z = q * r.uniform(.30, .80); D = B.Clay("#ffffff")
            if i < 6: [D.add(B.ell(tuple(r.normal(size=3) * .5), tuple(r.uniform(.45, .8, 3))), k=.2) for _ in range(5)]; o = D.mesh(m, .07, None, "wisp"); s._w = getattr(s, "_w", []) + [o.data]
            else: o = K.link(bpy.data.objects.new("wisp", s._w[i % 6]))
            s.bits.append((o, p + r.normal(size=3) * .05, z, r.normal(size=3), r.uniform(0, 6, 3), r.uniform(.55, 1.0)))
        s.set()
    def set(s, film=0.0, push=(0, 0), burst=None, puffs=None, t=0.0, white=0.0, wind=(-1.7, -.35, .55)):
        on = burst is None; s.tex.image = s.im[int(round(min(1, max(0, film)) * (len(s.im) - 1)))]; s.fade.outputs[0].default_value = white; w = s.wob
        for o in (s.body, s.card, *s.puffs): o.hide_render = not on
        s.root.location = tuple(s.loc + [push[0], 0, push[1] + .012 * math.sin(t * 5)]); s.root.scale = (1 - .55 * abs(push[0]) + .006 * math.sin(t * 7 + w[0]), 1 + .4 * abs(push[0]), 1 + .35 * abs(push[0]) + .008 * math.sin(t * 6 + w[1])); s.root.rotation_euler = (0, -.8 * push[0], 0)
        if puffs is not None:
            for o, p in zip(s.puffs, puffs): o.location = tuple(p)
        for o, p, z, v, e, life in s.bits:
            x = 0 if on else burst; o.hide_render = on or x > .33 * life; tau = .16; go = tau * (1 - math.exp(-x / tau)); o.location = tuple(s.loc + [push[0], 0, push[1]] + p + (unit3(p) * 2.6 + V(wind) * 1.5 + v * [1.0, .8, .9]) * go); o.rotation_euler = tuple(e + v * x * 3); k = z * (1 + .35 * go / tau) * max(0, 1 - x / (.33 * life)) ** .55; o.scale = (k * 1.25, k * .9, k * .8)
        return s


def unit3(p): return p / (np.linalg.norm(p) + 1e-6)


class Cobweb:
    """Old cobwebs on the letter box: one over its slot, one from the box to its post on either side, with a fat little spider on a thread. box: the LetterBox. set(0 to 1) how far they have grown, sway=degrees."""
    def __init__(s, box_, seed=3):
        r = np.random.RandomState(seed); g = s.root = empty(parent=box_.root); s.parts = []; m = K.mat("#fbfbf6", .55, emit=.22); z = 1.32
        def web(c, ends, rings, bow, y0):   # c: its middle, ends: where the threads are tied, sagging rings between them
            c = V(c); E = [V(e) for e in ends]; q = [(.0, [([c + (e - c) * u for u in np.linspace(0, 1, 6)], .0021, "#fff")]) for e in E]; n = len(E); full = all(np.linalg.norm(E[0] - E[-1]) < 9 for _ in (0,))
            for j in range(rings):
                k = (j + 1.0) / (rings + .35); P = []
                for i in range(n if bow else n - 1): a, b = c + (E[i] - c) * k * r.uniform(.95, 1.04), c + (E[(i + 1) % n] - c) * k * r.uniform(.95, 1.04); mid = (a + b) / 2; mid = mid + (c - mid) * .16; P.append(([a, mid, b], .0016, "#fff"))
                q.append((k, P))
            for k, P in q: s.parts.append((.15 + .80 * k + r.uniform(0, .05), tubes([(K.bez(p, 9) if len(p) == 3 else p, w, cc) for p, w, cc in P], m, 5, g, "web")))
        yf = -.17 - .020
        web((.02, yf - .004, z - .088), [(x, yf, zz) for x, zz in ((-.235, z - .035), (-.12, z - .018), (.03, z - .020), (.17, z - .022), (.255, z - .040), (.26, z - .115), (.15, z - .160), (.02, z - .166), (-.12, z - .160), (-.25, z - .125))], 6, True, yf)
        for sg in (-1, 1): web((sg * .060, -.02, z - .215), [(sg * .055, -.02, z - .62), (sg * .13, -.04, z - .46), (sg * .21, -.08, z - .32), (sg * .28, -.12, z - .20), (sg * .30, -.10, z - .176)], 7, False, 0)
        s.spider = empty((-.20, yf - .015, z - .17), parent=g); bl = K.mat("#1d1512", .35, coat=.5); ball((.026, .024, .030), bl, (0, 0, -.004), parent=s.spider, n=20); ball(.015, bl, (0, -.004, -.034), parent=s.spider, n=16); [ball(.0052, K.mat("#ffffff", .2), (q * .007, -.017, -.037), parent=s.spider, n=10) for q in (-1, 1)]; tubes([([(q * .012, -.004, -.018 + i * .006), (q * (.045 + .006 * (i % 2)), -.012, -.004 + (i - 1.5) * .024), (q * (.058 + .004 * i), -.004, -.030 + (i - 1.5) * .034)], .0030, "#1d1512") for q in (-1, 1) for i in range(4)], bl, 6, s.spider)
        s.thread = tubes([([(0, 0, 0), (0, 0, .5), (0, 0, 1)], .0018, "#fff")], m, 5, g); s.z0, s.yf = z - .17, yf; s.set(0)
    def set(s, k=1.0, sway=0.0):
        for a, o in s.parts: o.hide_render = k < a
        d = .30 * min(1, max(0, (k - .55) / .40)); s.spider.hide_render = s.thread.hide_render = k < .56
        for o in s.spider.children: o.hide_render = k < .56
        x = math.sin(math.radians(sway)) * d; s.spider.location = (-.20 + x, s.yf - .012, s.z0 - d); s.thread.location = (-.20 + x, s.yf - .012, s.z0 - d); s.thread.scale = (1, 1, max(.01, d + .01)); return s


# ================================================================ four years on one head (picture 8 of the short version)
@memo
def snow_mat():
    N = Nodes("snow"); v = attr(N, "rest"); return N.done(N.n("BsdfPrincipled", {"Base Color": rgb("#f3f7ff"), "Roughness": .55, "Subsurface Weight": .25, "Subsurface Radius": (.5, .7, 1), "Subsurface Scale": .03, "Normal": bump(N, noise(N, v, 60, 4), .35, .006)}))


class YearsOnHim:
    """What four years leave on the farmer f, all of it real things on his head: 1 snow (cap, moustache, shoulders, flakes in the air), 2 sunburn, 3 a bird's nest with a robin in it, 4 a cobweb from the tip of his nose to the points in web_to. set(year, k): k = 0 to 1 how far this year has popped up, t: seconds."""
    def __init__(s, f, web_to=(), air=((0, -2.9, 1.6), (.9, .7, .9)), seed=4):
        s.f = f; g = f.head; r = np.random.RandomState(seed); Cl = K.Clay; free, both, ell = B.free, B.both, B.ell; m = snow_mat(); hh = .0085; big = ([-1.0] * 3, [1.0, 1.0, 1.6]); wav = lambda P: .020 * np.sin(P[:, 0] * 21 + 1) + .014 * np.sin(P[:, 0] * 47 + P[:, 1] * 9)
        s.snow = empty(parent=g); C = Cl("#ffffff"); C.add(ell((0, .025, .610), (.335, .305, .150))); C.add(ell((-.05, -.03, .730), (.21, .20, .115)), k=.08); C.add(ell((0, -.215, .590), (.262, .205, .085)), k=.06); C.cut(free(lambda P: P[:, 2] - (.560 - .12 * np.clip(-P[:, 1] - .16, 0, 1) - .45 * P[:, 0] ** 2 + wav(P) * .55), *big), k=.012); C.bump(lambda P: .010 * K.wob(P, .06, 2) + .004 * K.wob(P, .02, 5)); C.mesh(m, hh, s.snow, "snow")
        M = Cl("#ffffff"); [M.add(K.path([(sg * .004, -.292, .196), (sg * .065, -.297, .198), (sg * .118, -.279, .172), (sg * .158, -.250, .160)], [.022, .034, .027, .012], .01), k=.015) for sg in (-1, 1)]; M.add(ell((.004, -.322, .272), (.038, .034, .020)), k=.004); [M.add(ell((sg * .108, -.268, .440), (.074, .026, .016)), k=.004) for sg in (-1, 1)]; M.bump(lambda P: .005 * K.wob(P, .025, 3)); M.mesh(m, hh * .7, s.snow, "snow on his moustache"); ice = K.mat("#dcefff", .08, trans=.45, ior=1.2, coat=1.0, emit=.18)
        for x, l in ((-.135, .060), (-.100, .105), (-.062, .070), (.058, .085), (.098, .120), (.134, .055)): lathe([(1e-4, -l), (.004, -l * .8), (.009, -l * .35), (.013, 0), (1e-4, .006)], ice, (x, -.292 + abs(x) * .22, .158 - .1 * abs(x)), parent=s.snow, n=14)
        for x, l in ((-.215, .10), (-.150, .06), (-.095, .13), (.035, .05), (.120, .12), (.170, .07), (.225, .09)): lathe([(1e-4, -l), (.005, -l * .8), (.011, -l * .35), (.016, 0), (1e-4, .012)], ice, (x, -.190 - .175 * math.sqrt(max(0, 1 - (x / .245) ** 2)), .515 - .75 * x * x), parent=s.snow, n=14)
        s.sh = empty(parent=f.torso); T = Cl("#ffffff"); T.add(both(free(lambda P: f.body.field(P) - .034, [-.45, -.4, .9], [.45, .4, 1.3]), free(lambda P: 1.095 + .10 * np.clip(.24 - np.abs(P[:, 0]), 0, 1) + wav(P) * .8 - P[:, 2], [-.45, -.4, .9], [.45, .4, 1.3])), k=.02); T.bump(lambda P: .006 * K.wob(P, .05, 3)); T.mesh(m, hh, s.sh, "snow on his shoulders")
        # flakes: one net of small balls, falls as a whole
        b = K.ball(1, m, n=10); v0 = np.empty(len(b.data.vertices) * 3, np.float32); b.data.vertices.foreach_get("co", v0); v0 = v0.reshape(-1, 3); f0 = [tuple(p.vertices) for p in b.data.polygons]; bpy.data.objects.remove(b); n = 170; at, sp = map(V, air); P = at + r.uniform(-1, 1, (n, 3)) * sp; R = r.uniform(.006, .017, n)
        s.flakes = mesh("flakes", (P[:, None] + v0[None] * R[:, None, None]).reshape(-1, 3), [tuple(i + k * len(v0) for i in q) for k in range(n) for q in f0], m); s.flakes.visible_shadow = False
        # sunburn: a red that is mixed into the skin of head and hands
        s.burn = []
        for M_ in {o.data.materials[0].name: o.data.materials[0] for o in [*g.children, *f.hands.values()] if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("skin")}.values():
            t = M_.node_tree; q = next(k for k in t.nodes if k.type == "BSDF_PRINCIPLED").inputs["Base Color"]; src = q.links[0].from_socket; x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; t.links.new(src, x.inputs[6]); x.inputs[7].default_value = (1.05, .17, .13, 1); x.inputs[0].default_value = 0; t.links.new(x.outputs[2], q); s.burn.append(x.inputs[0])
        # the nest: a wreath of twigs and straw, sunk into the cap, with a robin
        s.nest = e = empty((.03, -.030, .690), (.06, -.05, 0), g); n = 520; a = r.uniform(0, 2 * PI, n); lay = r.uniform(0, 1, n); rad = .150 + .075 * lay + r.normal(size=n) * .016; q = np.c_[np.cos(a) * rad, np.sin(a) * rad, -.030 + .115 * lay + r.normal(size=n) * .012]; d = np.c_[-np.sin(a), np.cos(a), r.normal(size=n) * .22] + r.normal(size=(n, 3)) * .20
        B.strands(q, d, -np.c_[np.cos(a), np.sin(a), a * 0], r.uniform(.12, .26, n), r.uniform(.0030, .0062, n), B.pal(["#6b4a28", "#8a6236", "#c39a4d", "#4f3620", "#a67a45", "#d8b565"])[r.randint(0, 6, n)], B.straw_mat(.12), r.uniform(.015, .045, n), rings=5, parent=e, name="nest"); D = Cl("#5b4024"); D.add(ell((0, 0, .000), (.175, .175, .050))); D.mesh(K.mat("#4a3420", .9), .010, e, "nest floor")
        s.bird = w = empty((.02, -.165, .085), (.62, 0, 0), parent=e); w.scale = (1.40,) * 3; Q = Cl("#7b5a3a"); Q.add(ell((0, .010, .050), (.066, .080, .068))); Q.add(ell((0, -.028, .118), (.052, .050, .047)), k=.030); Q.add(K.path([(0, .07, .06), (0, .16, .10)], [.026, .014], .01), k=.02); Q.tint(ell((0, -.070, .080), (.052, .050, .066)), "#e2481b", .012, 1); Q.tint(ell((0, -.075, .012), (.05, .06, .030)), "#efe6d4", .014, 1); [Q.add(ell((sg * .064, .022, .056), (.016, .060, .038), (.25, 0, 0)), "#5f4229", k=.006) for sg in (-1, 1)]; Q.bump(lambda P: .0016 * np.sin(P[:, 2] * 260 + 2 * np.sin(P[:, 0] * 90))); Q.mesh(B.vinyl(None, .6, .05), .0042, w, "robin")
        lathe([(1e-4, .036), (.006, .018), (.0115, 0), (1e-4, -.004)], K.mat("#3a2c1c", .35), (0, -.0765, .098), (PI / 2 + .30, 0, 0), w, 14); [ball(.0125, K.mat("#050505", .08, coat=1.0), (sg * .029, -.0675, .117), parent=w, n=18) for sg in (-1, 1)]; [ball(.0032, K.mat("#ffffff", .2, emit=1.0), (sg * .029 + .003, -.0790, .1205), parent=w, n=8) for sg in (-1, 1)]
        # the cobweb, in space, its middle on the tip of his nose: laid out once, he does not move
        s.web = []; wm = K.mat("#fdfdf8", .5, emit=.42); s.ends = [V(q) for q in web_to]; s.spider = None
        if s.ends:
            bpy.context.view_layer.update(); H = np.array(g.matrix_world); c = H[:3, :3] @ V(.030, -.340, .228) + H[:3, 3]; E = s.ends; s.web.append((0.0, tubes([([c + (e - c) * u - [0, 0, .010 * math.sin(PI * u)] for u in np.linspace(0, 1, 8)], .0026, "#fff") for e in E], wm, 6, None, "web")))
            for j in range(8):
                k = (j + 1.0) / 8.6; L = []
                for i in range(len(E) - 1): a_, b_ = c + (E[i] - c) * k * r.uniform(.97, 1.03), c + (E[i + 1] - c) * k * r.uniform(.97, 1.03); mid = (a_ + b_) / 2; mid = mid + (c - mid) * .16 / max(.6, k * 1.6); L.append((K.bez([a_, mid, b_], 9), .0020, "#fff"))
                s.web.append((k * .9, tubes(L, wm, 5, None, "web")))
            s.mid = c * .55 + E[-1] * .45; s.spider = p = empty(tuple(s.mid)); bl = K.mat("#1d1512", .35, coat=.5); ball((.030, .028, .036), bl, (0, 0, -.004), parent=p, n=20); ball(.018, bl, (0, -.005, -.040), parent=p, n=16); [ball(.0085, K.mat("#ffffff", .2), (q * .009, -.019, -.044), parent=p, n=12) for q in (-1, 1)]; [ball(.0036, K.mat("#000000", .2), (q * .009, -.0270, -.044), parent=p, n=8) for q in (-1, 1)]
            tubes([([(q * .014, -.004, -.018 + i * .006), (q * (.055 + .006 * (i % 2)), -.012, -.004 + (i - 1.5) * .028), (q * (.070 + .004 * i), -.004, -.034 + (i - 1.5) * .040)], .0036, "#1d1512") for q in (-1, 1) for i in range(4)], bl, 6, p); s.thread = tubes([([(0, 0, 0), (0, 0, .5), (0, 0, 1)], .0022, "#fff")], wm, 5, p)
        s.set(0, 1, 0)
    @staticmethod
    def _show(o, on):
        for q in (o, *o.children_recursive): q.hide_render = not on
    def set(s, year, k=1.0, t=0.0):
        s._show(s.snow, year == 1); s._show(s.sh, year == 1); s.flakes.hide_render = year != 1; s.snow.scale = (1, 1, k); s.flakes.location = (.10 * math.sin(t * 5), 0, -1.1 * (t % 1)); s.sh.scale = (1, 1, 1)
        for q in s.burn: q.default_value = {0: 0, 1: 0, 2: .86 * min(1, k), 3: .16, 4: .05}[year]
        s._show(s.nest, year >= 3); s.nest.scale = (1, 1, k) if year == 3 else (1, 1, 1); s.bird.rotation_euler = (0, 0, .5 * math.sin(int(t * 7.5) * 2.1))
        for a, o in s.web: o.hide_render = year < 4 or a > k
        if s.spider: s._show(s.spider, year >= 4); d = .16 * max(0, k - .2); s.spider.location = tuple(s.mid - [0, 0, d]); s.thread.scale = (1, 1, d + .01)
        return s


def snow_on(tw, lb):   # snow on the plate of the tower and on the lid of the letter box. Returns show(True or False)
    m = snow_mat(); out = []
    for root, half, y, dep, z in ((tw.root, .50, -.010, .055, 2.578), (lb.root, .33, 0, .185, 1.585)):
        C = K.Clay("#ffffff"); C.add(B.rbox((0, y, z), (half, dep, .045), .040)); [C.add(B.ell((x, y - dep * .8, z - .02), (.05, .025, .04 + .03 * (i % 3))), k=.02) for i, x in enumerate(np.linspace(-half + .06, half - .06, 9))]; C.bump(lambda P: .012 * K.wob(P, .07, 2)); out.append(C.mesh(m, .010, root, "snow"))
    return lambda on: [setattr(o, "hide_render", not on) for o in out]


class Mood:
    """Turns the light of the whole picture: .set(colour of the sky, how much of it 0 to 1, colour of the skylight, how much, power of the sun, its colour, direction towards it)."""
    def __init__(s):
        t = bpy.context.scene.world.node_tree; s.m = []; s.sun = bpy.data.objects["sun"]; s.p0, s.c0, s.e0 = s.sun.data.energy, tuple(s.sun.data.color), s.sun.rotation_euler.copy()
        for q in [k for k in t.nodes if k.type == "BACKGROUND"]: i = q.inputs["Color"]; src = i.links[0].from_socket; x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; t.links.new(src, x.inputs[6]); x.inputs[0].default_value = 0; t.links.new(x.outputs[2], i); s.m.append(x)
    def set(s, sky="#ffffff", a=0.0, fill="#ffffff", b=0.0, power=None, c=None, to=None, k=1.0):   # k: how bright that sky is. The first background is the one that gives light
        for x, q, u, g in ((s.m[0], fill, b, 1), (s.m[1], sky, a, k)): x.inputs[7].default_value = rgb(q, g); x.inputs[0].default_value = u
        d = s.sun.data; d.energy = s.p0 if power is None else power; d.color = s.c0 if c is None else rgb(c)[:3]; s.sun.rotation_euler = s.e0 if to is None else B.Vector(to).to_track_quat("Z", "Y").to_euler(); return s


def cross_mark(r=.17, parent=None, loc=(0, 0, 0), back=None):
    """The red round mark with the white cross, printed on paper: the same as on the giant's sign and the tower. Faces -y."""
    g = empty(loc, parent=parent); red, wh = K.mat("#d31510", .55), K.mat("#fffaf0", .6); disc = lambda q, m, y: mesh("disc", [(math.cos(a) * q, y, math.sin(a) * q) for a in np.linspace(0, 2 * PI, 65)[:-1]], [tuple(range(64))], m, None, g, False)
    if back: disc(r * 1.13, K.mat(back, .6), -.0008)
    disc(r, red, -.0016); w, l = r * .17, r * .72
    for q in (-1, 1): c, s_ = math.cos(q * PI / 4), math.sin(q * PI / 4); y = -.0024 - .0004 * q; mesh("bar", [(x * c - z * s_, y, x * s_ + z * c) for x, z in ((-l, -w), (l, -w), (l, w), (-l, w))], [(0, 1, 2, 3)], wh, None, g, False)
    return g


def _wide(t, w, m, loc, g, font="Inter-Black.otf"): o = text(t, .1, m, loc, parent=g, font=font); bpy.context.view_layer.update(); o.data.size = .1 * w / o.dimensions.x; return o


def demolish_notice(parent=None, w=.75, h=.72):
    """The council's red notice: COUNCIL small on a white strip, the round red mark with the white cross, DEMOLISH 0.64 m wide. Origin: its middle, faces -y; one lower corner lifts off."""
    g = empty(parent=parent); n = 40; x, z = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-h / 2, h / 2, n)); u, q = x / w + .5, z / h + .5; y = -.045 * np.clip(u - .80, 0, 1) / .20 * np.clip(.09 - q, 0, 1) / .09 - .003 * np.sin(u * 9) * (1 - q); i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"); k = (i * n + j).ravel(); mesh("notice", np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + 1, k + n + 1, k + n], 1).astype(np.int32), paper_mat("#c4150f", .10), None, g)
    wh, ink = K.mat("#fffaf0", .6), K.mat("#15120f", .6); strip = lambda a, b, zz, m, yy: mesh("strip", [(-a / 2, yy, zz - b / 2), (a / 2, yy, zz - b / 2), (a / 2, yy, zz + b / 2), (-a / 2, yy, zz + b / 2)], [(0, 1, 2, 3)], m, None, g, False)
    strip(w - .05, .130, h / 2 - .090, wh, -.0045); _wide("COUNCIL", .62, ink, (0, -.0058, h / 2 - .090), g); cross_mark(.145, g, (0, -.0045, .030), "#fffaf0"); _wide("DEMOLISH", .665, wh, (0, -.0070, -.235), g); [strip(a, b, zz, wh, -.0045) for a, b, zz in ((w - .05, .007, h / 2 - .012), (w - .30, .007, -h / 2 + .030))]; return g


def council_order(parent=None, w=.46, h=.62):
    """Clipboard with the council's order: white paper, COUNCIL, the big red cross, small print. Origin: its middle, faces -y."""
    g = empty(parent=parent); box((w, .012, h), wood_mat("#6d4423", "#a3713f", 1.0, 2), (0, .008, 0), parent=g, bev=.004); a, b = w - .044, h - .072; zc = -.018; n = 12; x, z = np.meshgrid(np.linspace(-a / 2, a / 2, n), np.linspace(-b / 2, b / 2, n)); y = -.002 - .022 * np.clip(x / a - .22, 0, 1) * np.clip(-z / b - .25, 0, 1) * 8; i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"); k = (i * n + j).ravel(); mesh("order", np.stack([x, y, z + zc], -1).reshape(-1, 3), np.stack([k, k + 1, k + n + 1, k + n], 1).astype(np.int32), paper_mat("#fbf8ef", .06), None, g)
    ink = K.mat("#15120f", .6); _wide("COUNCIL", .375, ink, (0, -.0042, .175), g); cross_mark(.158, g, (0, -.003, -.035)); grey = K.mat("#6d6a63", .7); [mesh("line", [(-a / 2 + .03, -.0042, zz), (-a / 2 + .03 + l, -.0042, zz), (-a / 2 + .03 + l, -.0042, zz + .008), (-a / 2 + .03, -.0042, zz + .008)], [(0, 1, 2, 3)], grey, None, g, False) for zz, l in ((-.228, .30), (-.250, .22))]
    st = metal_mat("#c9ccd0", .22, .25, "#5c5f63"); box((.170, .022, .040), st, (0, -.010, h / 2 - .020), parent=g, bev=.006); box((.120, .030, .016), st, (0, -.014, h / 2 - .044), parent=g, bev=.005); box((.070, .014, .040), st, (0, -.004, h / 2 + .012), parent=g, bev=.005); return g


def roof_tile(loc=(0, 0, 0), e=(0, 0, 0), parent=None, size=1.0, c="#a35a38"):   # one loose clay tile, 0.16 x 0.20 m, a little curved, with its nib and a chipped corner
    g = empty(loc, e, parent, size); n = 9; x = np.linspace(-.08, .08, n); up = .012 * np.cos(x / .08 * PI / 2); v = [(a, b * (1 if i < 7 or b < 0 else .72), h + q) for q in (0, .016) for b in (-.10, .10) for i, (a, h) in enumerate(zip(x, up))]; f = []
    for i in range(n - 1): f += [(i, n + i, n + i + 1, i + 1), (2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i), (i, i + 1, 2 * n + i + 1, 2 * n + i), (n + i, 3 * n + i, 3 * n + i + 1, n + i + 1)]
    f += [(0, 2 * n, 3 * n, n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]; mesh("tile", v, f, B.roof_mat(), np.tile(col(c), (4 * n, 1)), g, False); box((.040, .014, .018), B.roof_mat(), (0, .090, -.004), parent=g, bev=.002).data.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.tile((*col(c), 1), (8, 1)).astype(np.float32).ravel()); return g


# ================================================================ the seven silent pictures: the whole rule without a word
def people():
    import castle_people as C
    return C
def grips(f, l=None, r=None):   # give the farmer another hand shape before he is posed (see GRIPS in castle_people.py)
    C = people()
    for q, sg, k in (("l", 1, l), ("r", -1, r)):
        if k: bpy.data.objects.remove(f.hands[q]); f.hands[q] = C.hand(sg, k, B.SKIN, f.skin, .0044)
    return f
def shut_eyes(f, happy=True):   # lids right over the eyes with the line of the lashes; call it after face()
    for i in range(2):
        f.lids[i].hide_render = False; f.lids[i].location, f.lids[i].scale = (0, -.006, 0), (.089, .055, .104); f.pupils[i].hide_render = f.glints[i].hide_render = True; x = np.linspace(-.066, .066, 15); z = (.030 if happy else -.030) * (1 - (x / .066) ** 2) * (1 if happy else 1) - (.045 if happy else .020); y = -.006 - .055 * np.sqrt(np.maximum(0, 1 - (x / .089) ** 2 - (z / .104) ** 2))
        tubes([(np.stack([x, y, z], 1), np.r_[.003, np.full(13, .0055), .003], "#3a1c10")], B.vinyl(None, .5, .1), 8, f.eyes[i], "lashes")
def near_yard(cam, aim, old=(.2, .7), sun=None):
    B.sky(**{**B.SUN, **({"sun": sun} if sun else {})}); B.ground(); B.castle_near(); B.bale_wall((-3.4, -3.4, -3.4, -1.22), (3.2, 3.2, 3.2, 1.2), rows=4, y=B.WALL_Y, L=B.BL, W=.55, H=B.BH, old=old, ends=.12); B.countryside()
    B.loose_straw([(-.4, -1.6, .9, .25, 420), (.5, -2.4, .9, .5, 300)], z=.03); B.grass(cam[:2], aim=math.atan2(aim[1] - cam[1], aim[0] - cam[0]), angle=26, holes=((-6, 6, -.95, 4),), flowers=26)
def near_things(*q):   # something real close to the lens: ("bale", x, y, turn, size) or ("fork", x, y, turn)
    for k, x, y, *a in q: B.bale((x, y, .21 * a[1] + float(B.ground_z(x, y)) + .02), (.03, -.02, a[0]), 2, size=a[1]) if k == "bale" else B.pitchfork((x, y, .055 + float(B.ground_z(x, y))), (0, 0, a[0]))
def weeds(spots, seed=4, n=70, thick=1.0):   # long grass that has grown up round something nobody moved for years. spots: (x, y, radius, height)
    r = np.random.RandomState(seed); P, D, L = [], [], []
    for x, y, a, h in spots: w = r.uniform(0, 2 * PI, n); d = a * np.sqrt(r.uniform(.45, 1.5, n)); l = h * r.uniform(.45, 1.1, n); P.append(np.c_[x + d * np.cos(w), y + d * np.sin(w), l * .46]); D.append(np.c_[r.normal(size=(n, 2)) * .22, np.ones(n)]); L.append(l)
    P, D, L = map(np.concatenate, (P, D, L)); n = len(P); P[:, 2] += B.ground_z(P[:, 0], P[:, 1]); a = r.uniform(0, 6.28, n); return B.strands(P, D, np.c_[np.cos(a), np.sin(a), a * 0], L, r.uniform(.004, .0075, n) * thick, B.pal(["#6f8f35", "#8aa347", "#b5a860", "#c9b878", "#5d7f2c"])[r.randint(0, 5, n)], B.leaf_mat(), L * .22, rings=7, tip=.12, flat=.3, name="weeds")
def v_13():
    cam, aim = (-.12, -6.5, .95), (.0, -1.8, .86); near_yard(cam, aim); near_things(("bale", -.62, -4.35, .45, .60)); YearTower((.43, -1.95)).set(0); f = grips(B.Farmer(), l="flat"); f.pose(at=(-.60, -1.72), yaw=4, lean=2, head=(-4, 0, 5), hand_l=((.03, -1.90, 1.46), (1, .1, 0), (.1, -.35, 1)), hand_r=((-.98, -1.80, .88), (1, .1, -.1), (.6, -.7, -.3)), elbow_r=(-1, .3, 0), foot_l=(-.34, -1.86, 24, .0, 0), foot_r=(-.84, -1.74, -14, 0, 0))
    f.face(look=(.22, .0), wide=.80, pupil=.78, lid=.38, brow=(.55, -.35), mouth="smirk"); B.camera(cam, aim, 36, focus=(0, -2.1, 1.5), fstop=2.8)
def v_14():
    cam, aim = (-1.50, -5.2, 1.75), (-.09, -1.85, 1.46); near_yard(cam, aim); YearTower((.43, -1.95)).set(0); f = grips(B.Farmer(), l="point", r="point"); f.pose(at=(-.58, -1.86), yaw=-6, lean=2, look_at=cam, head=(2, 2, 6), hand_l=((.12, -2.13, 1.90), (0, 1, 0), (1, .05, .06)), elbow_l=(.2, -.6, -1)); m = f.head.matrix_world; q = m @ B.Vector((.0, -.325, .080)); n = -(m.to_3x3() @ B.Vector((0, 1, 0))).normalized(); u = (m.to_3x3() @ B.Vector((0, 0, 1))).normalized(); s = (m.to_3x3() @ B.Vector((1, 0, 0))).normalized()
    f.pose(hand_r=(q + n * .055 - u * .120 + s * .062, -n, u - s * .06), elbow_r=(-.8, -.2, -1)); f.face(look=(-.25, .0), wide=.80, pupil=.78, lid=.22, brow=(.6, .35), mouth="flat"); B.camera(cam, aim, 38, focus=(-.2, -2.3, 1.6), fstop=2.8)
def v_15():
    cam, aim = (-.88, -4.65, 1.85), (.15, -1.9, 1.84); near_yard(cam, aim); YearTower((.43, -1.95)).set(0, 0, 0, 1); f = grips(B.Farmer(), l="flat", r="flat"); f.pose(at=(-.30, -2.02), yaw=72, lean=6, look_at=cam, head=(6, 3, -17), hand_r=((.34, -2.03, 1.22), (0, 1, 0), (1, 0, .25)), hand_l=((.30, -1.80, 1.30), (0, -1, 0), (1, 0, .2)), elbow_r=(-.2, -1, -.6)); f.face(look=(0, 0), wide=.90, lid=1.0, brow=(.35, .30), mouth="smile"); shut_eyes(f); B.camera(cam, aim, 36, focus=(-.05, -2.2, 1.7), fstop=2.8)
def v_18():
    cam, aim = (-1.7, -6.4, .85), (0, -1.8, 1.30); near_yard(cam, aim, (1.0, 1.0), (-.93, -.36, .38)); weeds([(-.80, -1.82, .17, .62), (-.42, -1.86, .17, .52), (.08, -2.02, .13, .70), (.82, -2.0, .15, .80), (.45, -2.10, .24, .42)], n=95); near_things(("bale", -1.45, -4.25, .5, .60)); weeds([(-1.45, -4.45, .30, .34)], 9, 60); YearTower((.43, -1.95), mud=True).set(4, 4); f = grips(B.Farmer(), l="fold", r="fold"); arms_folded(f, (-.60, -1.72), 2); f.face(look=(-.1, 0), wide=.80, pupil=.78, lid=.40, brow=(.1, .1), mouth="smile"); B.camera(cam, aim, 36, focus=(-.1, -2.1, 1.5), fstop=2.8)
def arms_folded(f, at, yaw=0, **kw):
    Y = B.turn(yaw); o = V(*at, 0); w = lambda x, y, z: o + Y @ V(x, y, z); d = lambda *q: Y @ V(*q)
    return f.pose(at=at, yaw=yaw, hand_r=(w(.12, -.35, 1.13), d(-.1, 1, 0), d(1, .42, .05)), hand_l=(w(-.10, -.46, 1.08), d(.1, 1, 0), d(-1, .42, .06)), elbow_r=d(-1, -.4, -.6), elbow_l=d(1, -.4, -.6), **kw)
def v_24():
    C = people(); cam, aim = (.07, -7, 1.35), (.05, -1.7, 1.22); B.yard("open", "wide"); B.grass(cam[:2], angle=26, holes=((-6, 6, -.55, 4),), flowers=30); B.loose_straw([(-.6, -1.5, 1.2, .5, 380), (.9, -2.6, .8, .5, 160)], z=.03); near_things(("bale", -.55, -4.55, .5, .62)); YearTower((.02, -1.95)).set(4, 4, 0, 1, 14)
    w = C.Council(); Y = V(-.88, -1.80, 0); w.pose(at=tuple(Y[:2]), yaw=16, grip_l="fold", grip_r="fold", look_at=(.0, -2.7, 2.3), hand_r=(Y + [.18, -.23, 1.22], (-.1, 1, 0), (1, .1, .25)), hand_l=(Y + [-.14, -.30, 1.17], (.1, 1, 0), (-1, .1, .22)), elbow_r=(-1, -.2, -.7), elbow_l=(1, -.2, -.7)); w.face(look=(.3, .3), mouth="flat")
    f = grips(B.Farmer(), r="point", l="hang"); f.pose(at=(.86, -2.20), yaw=-14, lean=-3, look_at=(-.9, -4.4, 1.9), head=(6, 0, -4), hand_r=((.50, -2.30, 2.06), (-.1, 1, 0), (-.62, .1, .8)), elbow_r=(-.3, -.6, -1), hand_l=((1.24, -2.28, .88), (-1, .1, -.1), (-.6, -.7, -.3)), elbow_l=(1, .3, 0)); f.face(look=(-.6, .1), wide=.80, pupil=.78, lid=.45, brow=(.5, -.35), mouth="smirk"); B.camera(cam, aim, 36, focus=(.1, -2.2, 1.5), fstop=3.2)
def v_28():
    C = people(); court(chair=False, back=False, pews=False); YearTower((-.72, -.72), mud=False).set(4, 4, 0, 0); toy_castle((-.30, -1.52, .85), 10); x, y, z = .50, -1.60, .85; h = .136
    [toy_bale((x + a, y + b, z + h * (k + .5)), (0, 0, c), i, size=1.4) for i, (a, b, k, c) in enumerate(((.03, .19, 0, .1), (.05, .02, 0, -.05), (.05, .11, 1, .15)))]
    straw_bits([(.02, -1.82, .28, .07, 130)], .853, 3, .55, (.03, .08)); straw_bits([(-.1, -2.65, .55, .30, 90), (.55, -2.3, .3, .3, 50)]); evidence_box((-.24, -2.72, 0), 24, bales=7); bx = V(.20, -1.86, .85 + h * .52); toy_bale(bx, (0, 0, .22), 2, size=1.4)
    s = C.Sleeve(); s.pose(shoulder=(.95, .25, 2.85), hand=(bx + [.02, .055, .12], (.25, -1, -.1), (-.1, -.25, -1)), grip="pinch", elbow=(.4, .3, .6)); B.camera((1.40, -4.7, 2.7), (-.10, -1.4, .97), 33.5, focus=(-.3, -1.3, 1.5), fstop=4)
def v_29():
    court(view="back", bench=False, table=False, chair=False, front=False, beam=(.2, -2.3)); YearTower((-.24, -2.5), 180, mud=False).set(-.02, 0, 1, 0, tilt=9); f = grips(B.Farmer(), l="hang", r="hang"); f.pose(at=(.78, -2.42), yaw=186, lean=5, head=(-12, 8, 4)); helmet((0, .01, .555), (-.05, .06, 0), f.head, .98); f.face(look=(.62, -.65), wide=.80, pupil=.78, lid=.28, brow=(.35, .75), mouth="sad"); straw_bits([(.62, -2.0, .45, .35, 110), (-.1, -1.5, .5, .3, 45)]); B.camera((.13, 1.7, 1.45), (.13, -2.5, .92), 34.5, focus=(.2, -2.3, 1.4), fstop=4)
SILENT = ("13", "14", "15", "18", "24", "28", "29")
VIEWS = {k[2:]: f for k, f in list(globals().items()) if k.startswith("v_")}


def main():
    a = argparse.ArgumentParser(); a.add_argument("--pic", required=True); a.add_argument("--out", required=True); a.add_argument("--scale", type=float, default=.5); a.add_argument("--samples", type=int, default=32); a.add_argument("--noise", type=float, default=.05); a.add_argument("--threads", type=int, default=1); a.add_argument("--crop", type=lambda s: [float(k) for k in s.split(",")]); a = a.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for k in a.pic.split(","): t = time.time(); B.reset(); VIEWS[k](); print(f"BUILD {k} {time.time() - t:.1f}s", flush=True); name = f"silent_{SILENT.index(k) + 1}" if k in SILENT else k; B.render(out / f"{name}.png", samples=a.samples, scale=a.scale, noise_limit=a.noise, threads=a.threads, crop=a.crop)


if __name__ == "__main__": main()
