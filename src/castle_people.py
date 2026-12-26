"""Everybody in the castle film except the farmer: council woman, judge, wife, son, newt, bat, moth, and what they hold.
Same units and same calls as castle_base.Farmer: pose(at=, yaw=, lean=, head=, look_at=, hand_l=, ...) and face(look=, lid=, brow=, mouth=).
    import castle_people as P; B = P.B; B.reset(); w = P.Council(); w.pose(at=(0, -2), yaw=10); w.face(lid=.4)
    taskset -c 2 python3 src/castle_people.py --make sheet|22|25|39|41 --out DIR [--scale 1] [--samples 32] [--threads 1]"""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
try: import castle_base as B
except ImportError: import castle_b_kit as B
import bpy
from mathutils import Matrix, Vector
from castle_b_kit import K, PI, V, Clay, Nodes, both, box, cap, col, ell, empty, free, grow, lathe, link, mesh, rbox, tubes, unit, lerp, bez   # the drawing tools never change, only the kit on top of them
Z3 = np.array([0, 0, 1.0]); BIG = ([-1.2] * 3, [1.2] * 3); TALL = ([-1, -1, -.2], [1, 1, 2.6])
turn, frame_ = B.turn, B.frame_
clip = np.clip


# ================================================================ surfaces
@B.memo
def cloth(c=None, dirt=.2, weave=150.0, rough=.82, sheen=.2, hem=0.0, dust="#8a7a60"):
    """Woven cloth with uneven wear. c=None takes the painted colours. hem: below this height the cloth is dusty."""
    N = Nodes("cloth"); v = B.attr(N, "rest"); b = B.attr(N, "Col", "Color") if c is None else B.rgb(c); a = B.noise(N, v, 6, 5); f = B.noise(N, v, weave, 2); k = B.tint(N, b, a, 1 - dirt, 1 + dirt); k = B.tint(N, k, f, .86, 1.14)
    k = B.mix(N, B.ramp(N, B.noise(N, v, 4.2, 6, dis=.6), [(.54, 0.0), (.78, dirt)]), k, B.rgb(dust))
    if hem: z = N.n("SeparateXYZ", {0: v}).outputs[2]; k = B.mix(N, N.n("MapRange", {0: N.math("MULTIPLY_ADD", a, .20, N.math("SUBTRACT", z, hem + .10)), 1: -.04, 2: .06, 3: .42, 4: 0.0}, clamp=True).outputs[0], k, B.rgb(dust))
    w = N.n("TexWave", {"Vector": v, "Scale": weave * .55, "Distortion": .3}, bands_direction="DIAGONAL").outputs[1]
    return N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": rough, "Specular IOR Level": .25, "Sheen Weight": sheen, "Normal": B.bump(N, N.math("ADD", N.math("MULTIPLY", w, .35), f), .30, .003)}))


@B.memo
def tape():   # silver tape that throws the light back, scuffed
    N = Nodes("tape"); v = B.attr(N, "rest"); a = B.noise(N, v, 22, 5); return N.done(N.n("BsdfPrincipled", {"Base Color": B.tint(N, B.rgb("#c4c9cd"), a, .78, 1.1), "Roughness": .34, "Metallic": .35, "Emission Color": B.rgb("#dfe6ea"), "Emission Strength": .10, "Normal": B.bump(N, B.noise(N, v, 320, 1), .12, .002)}))


@B.memo
def horsehair():
    N = Nodes("horsehair"); v = B.attr(N, "rest"); f = B.noise(N, v, 1, 3, (90, 340, 340)); a = B.noise(N, v, 12, 4); return N.done(N.n("BsdfPrincipled", {"Base Color": B.tint(N, B.tint(N, B.attr(N, "Col", "Color"), f, .80, 1.14), a, .90, 1.06), "Roughness": .72, "Specular IOR Level": .3, "Sheen Weight": .2, "Normal": B.bump(N, f, .5, .004)}))


@B.memo
def fur(c=None):
    N = Nodes("fur"); v = B.attr(N, "rest"); f = B.noise(N, v, 240, 4); b = B.attr(N, "Col", "Color") if c is None else B.rgb(c); return N.done(N.n("BsdfPrincipled", {"Base Color": B.tint(N, b, f, .55, 1.45), "Roughness": .8, "Sheen Weight": .5, "Normal": B.bump(N, f, .8, .005)}))


@B.memo
def wet_skin():   # newt: fine warts, damp but not plastic
    N = Nodes("newt"); v = B.attr(N, "rest"); w = N.n("TexVoronoi", {"Vector": v, "Scale": 95.0}).outputs[0]; g = B.ramp(N, w, [(.0, 1.0), (.42, 0.0)]); a = B.noise(N, v, 30, 4); c = B.tint(N, B.attr(N, "Col", "Color"), a, .80, 1.22)
    return N.done(N.n("BsdfPrincipled", {"Base Color": B.tint(N, c, g, .92, 1.18), "Roughness": N.math("MULTIPLY_ADD", a, .22, .26), "Specular IOR Level": .5, "Coat Weight": .25, "Coat Roughness": .22, "Normal": B.bump(N, g, .35, .0022)}))


@B.memo
def crumb():   # soft white bread, uneven little holes; even waves looked like a waffle on the giant
    N = Nodes("crumb"); v = B.attr(N, "rest"); a, b = B.noise(N, v, 130, 4, dis=.4), B.noise(N, v, 420, 2); h = B.ramp(N, a, [(.38, 0.0), (.52, 1.0)]); return N.done(N.n("BsdfPrincipled", {"Base Color": B.tint(N, B.tint(N, B.attr(N, "Col", "Color"), h, .86, 1.03), b, .95, 1.05), "Roughness": .9, "Specular IOR Level": .15, "Normal": B.bump(N, h, .35, .0016)}))


@B.memo
def felt(c): return cloth(c, .10, 260.0, .9, .3)


# ================================================================ parts for every person
def half_shell(m, parent, r=1.0, t=.05, n=40):   # half a ball with a soft edge, open side down: an eyelid
    a = np.linspace(PI / 2, 0, 12); p = [(max(1e-4, r * math.cos(k)), r * math.sin(k)) for k in a] + [(r - t * .15, -t * .45), (r - t * .6, -t * .5), (r - t, -t * .1)]
    return lathe(p[::-1], m, parent=parent, n=n)


def paint(o, c):   # one plain colour for a shape whose material asks for painted colours
    d = o.data; a = d.color_attributes.get("Col") or d.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile((*col(c), 1), (len(d.vertices), 1)).astype(np.float32).ravel()); return o


GRIPS, hand = B.GRIPS, B.hand   # one kind of hand for everybody, see castle_base.py


def flat_cap(g, h, k=1.0, z=0.0, tw=None):   # his flat cap; the boy wears a small one
    tw = tw or B.tweed_mat(); e = empty((0, 0, z), (0, 0, 0), g); e.scale = (k,) * 3; C = Clay("#38452c"); C.add(ell((0, .035, .545), (.322, .295, .115), (-.10, 0, 0))); C.add(ell((0, -.115, .565), (.262, .185, .080), (.10, 0, 0)), k=.07); C.cut(free(lambda P: P[:, 2] - (.505 - .10 * P[:, 1]), *BIG), k=.02)
    C.bump(lambda P: .004 * np.cos(np.arctan2(P[:, 0], P[:, 1]) * 8) * clip((P[:, 2] - .55) / .1, 0, 1)); C.mesh(tw, h, e, "cap"); D = Clay("#38452c")
    def peak(P): x, y, z = P.T; yy = y + .195; zz = z - (.536 - .20 * clip(-yy, -.05, 1) - .60 * x * x); q = np.sqrt((x / .232) ** 2 + (np.minimum(yy, 0) / .175) ** 2) - 1; return np.maximum(np.maximum(q * .15, yy - .10), np.abs(zz) - .012) - .004
    D.add(free(peak, [-.27, -.42, .38], [.27, -.05, .57])); D.mesh(tw, h * .8, e, "peak"); K.ball((.022, .022, .014), tw, (0, .03, .668), parent=e, n=20); return e


def lettering(s, size, m, surface, at, sgn=1, parent=None, font="Inter-Black.otf"):
    """Print on cloth: letters that lie on a shape. surface(P) = distance to it, at = (x, z) of the middle, sgn=1 on the back, -1 on the front."""
    o = K.text(s, size, m, font=font); bpy.context.view_layer.update(); d = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = d.to_mesh(); v = np.array([q.co for q in me.vertices]); f = [list(p.vertices) for p in me.polygons]; bpy.data.objects.remove(o)
    P = np.c_[at[0] - sgn * v[:, 0], np.full(len(v), sgn * .5), at[1] + v[:, 1]]
    for _ in range(60): P[:, 1] -= sgn * clip(surface(P), -.05, .1) * .8
    P[:, 1] += sgn * .0045; return mesh("print", P, f, m, None, parent, smooth=False)


def bell(prof, m, parent=None, n=72, fold=.055, droop=.30, lump=0.0):
    """Mouth of a wide soft sleeve from (radius, height) points, hand side up, radius 1 = the sleeve: loose folds, the lower side (-x) hangs longer and wider. lump: padding of a fur trim."""
    a = np.arange(n) * 2 * PI / n; r0, z0 = np.array(prof, float).T; low = np.maximum(0, -np.cos(a)) ** 1.3; v = []; sw = .6 * np.cos(3 * a + .7) + .4 * np.cos(5 * a + 2.1)
    for i, (r, z) in enumerate(zip(r0, z0)):
        g = clip((r - .34) / .5, 0, 1) * clip((z + .55) / .5, 0, 1); R = r * (1 + fold * sw * g + .13 * low * g) + lump * (np.sin(a * 13 + i * 1.7) * np.cos(i * 2.1 + a * 5) + .5 * np.sin(a * 23 + i * 2.9)); v.append(np.stack([R * np.cos(a) - .05 * g * low, R * np.sin(a), z + droop * low * g + .03 * g * np.sin(4 * a + 1)], 1))
    k, j = len(prof), np.arange(n); f = [np.stack([i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j], 1) for i in range(k - 1)]; f += [np.stack([(k - 1) * n + j, (k - 1) * n + (j + 1) % n, (j + 1) % n, j], 1)] if lump else []; return mesh("bell", np.concatenate(v), np.concatenate(f).astype(np.int32), m, None, parent)


# ================================================================ a person
class Person:
    """Toy person. pose() and face() take the same words as the farmer's. Extra words:
    size (once, when made: 1 = normal, 3.2 = the giant of picture 4), sit=height of the seat (at is then where the bottom is), grip_l / grip_r = "open" | "hang" | "flat" | "grip" | "hold" | "point" | "pinch" | "fold",
    face(low=lower lid 0 to 1, slant=lids that hang outwards). Mouths: flat smile sad oh open grimace proud smug. Every mouth is built once and then only shown or hidden."""
    REST = dict(at=(0, 0), yaw=0, lean=0, side=0, low=0, z=0, head=(0, 0, 0), look_at=None, hand_l=None, hand_r=None, foot_l=None, foot_r=None, elbow_l=None, elbow_r=None, sit=None, grip_l="hang", grip_r="hang")
    FACE = dict(look=(0, 0), wide=1.0, lid=0.0, low=0.0, slant=0.0, brow=(0, 0), mouth="flat", drops=0, pupil=1.0)
    J = dict(gap=.045, hip=.67, seat=.56, neck=(0, -.05, 1.425), shoulder=(.225, 0, 1.155), thigh=(.14, -.01, .93), hang=(.47, -.03, .77), top=(0, .015, .255), arm=.60, foot=.17, toes=14, hand=1.32, legs=[.150, .196, .160, .124, .104], arms=[.135, .108, .090], knee=(.42, .40), head=1.06)
    E = dict(x=.095, z=.31, r=(.062, .036, .066), out=.55, yaw=.08, pupil=.024, brow=(.055, .012, .115), lids="#d98e70")   # brow: half length, thickness, height above the eye
    M = dict(z=.105, w=.060, r=.008, c="#7a2c28")
    SKIN = B.SKIN; HAIR = "#4a3024"; LEGS = True

    def __init__(s, size=1.0, h=.0065):
        s.p, s.f, s.size, s.h = dict(s.REST), {**s.FACE, **getattr(s, "MOOD", {})}, size, h / B.QUAL["fine"]; s.J = {**Person.J, **s.J}; s.E = {**Person.E, **s.E}; s.M = {**Person.M, **s.M}
        s.root = empty(); s.root.scale = (size,) * 3; s.torso, s.head = empty(parent=s.root), empty(parent=s.root); s.skin = B.skin_mat(); s.sleeve = s.trouser = None; s.rings = {"l": [], "r": []}
        s._torso(s.h); s._head(s.h); s._eyes(s.h); s.hands, s._grips, s.boots, s.arms, s.legs, s.balls, s.wrists = {}, {}, {}, {}, {}, {}, {}
        for q, sg in (("l", 1), ("r", -1)):
            s.hands[q] = empty(parent=s.root); s.arms[q] = B.Tube(s.sleeve, s.root); s.wrists[q] = B.wrist_tube(s.skin, s.SKIN, s.root); s.balls[q] = K.ball(s.J["arms"][0] * .995, s.sleeve, parent=s.root, n=36); s._cuffs(q)
            if s.LEGS: s.boots[q] = s._shoe(s.h); s.boots[q].parent = s.root; s.legs[q] = B.Tube(s.trouser, s.root, seg=32); s.trouser is s.skin and paint(s.legs[q].o, s.SKIN)
        s._mouths, s.sweat = {}, []; s.face(); s.pose()

    def _cuffs(s, q): pass
    def _shoe(s, h): raise NotImplementedError
    def grip(s, q, kind):   # the right hand shape, built the first time it is asked for
        if (q, kind) not in s._grips: s._grips[q, kind] = hand(1 if q == "l" else -1, kind, s.SKIN, s.skin, s.h * .68, s.hands[q], nails=getattr(s, "NAILS", None))
        for (a, b), o in s._grips.items():
            if a == q: o.hide_render = o.hide_viewport = b != kind

    def hold(s, q, prop, at=(0, .095, -.055), e=(0, 0, 0), size=1.0):
        """Puts a thing in the hand q ("l" or "r"); it then follows every pose. at and e are measured in the hand: fingers +y, palm looks to -z."""
        prop.parent = s.hands[q]; k = size / s.J["hand"]; prop.matrix_parent_inverse = Matrix.Identity(4); prop.matrix_basis = Matrix.Translation(Vector(at)) @ Matrix(turn(math.degrees(e[2]), math.degrees(e[0]), math.degrees(e[1])).tolist()).to_4x4() @ Matrix.Scale(k, 4); return prop

    def poke(s, q, tip, palm, finger):   # -> hand_l / hand_r for pose() so that the end of the straight finger (grip "poke") touches the point tip
        sg = 1 if q == "l" else -1; return tuple(V(tip) - frame_(palm=V(palm), finger=V(finger)) @ (V(sg * .054, .2405, .003) - V(0, .088, -.038)) * s.J["hand"] * s.size), palm, finger

    def tip(s, q):   # where thumb and fingers meet with grip "pinch", in the world: hang the thing there
        bpy.context.view_layer.update(); return V(s.hands[q].matrix_world @ Vector(((.046 if q == "l" else -.046), .172, -.092)))

    def carry(s, q, prop, loc, e=(0, 0, 0), size=1.0):
        """Like hold(), but the thing is first put where you want it in the world (loc, e) and then tied to the hand as it is posed now."""
        bpy.context.view_layer.update(); m = Matrix.Translation(Vector(loc)) @ Matrix(turn(math.degrees(e[2]), math.degrees(e[0]), math.degrees(e[1])).tolist()).to_4x4() @ Matrix.Scale(size, 4); prop.parent = s.hands[q]; prop.matrix_parent_inverse = s.hands[q].matrix_world.inverted(); prop.matrix_basis = m; bpy.context.view_layer.update(); return prop

    # ---- eyes: white, dot, a real lid that slides down
    def _eyes(s, h):
        E, g = s.E, s.head; s.eyes, s.pupils, s.glints, s.lids, s.lows, s.brows = [], [], [], [], [], []; wh = K.mat("#f4efe6", .22, coat=.5, emit=.05); bl = K.mat("#060505", .16, coat=.4, spec=.3); gl = B.glow_mat("#ffffff", 1.4); rx, ry, rz = E["r"]; hair = B.vinyl(getattr(s, "BROW", s.HAIR), .55, .05)
        for sg in (-1, 1):
            y = s.H.front(sg * E["x"], E["z"]) + ry * (1 - 2 * E["out"]); e = empty((sg * E["x"], y, E["z"]), (0, 0, sg * E["yaw"]), g); s.eyes.append(e); K.ball((rx, ry, rz), wh, parent=e, n=48); s.pupils.append(K.ball(1, bl, parent=e, n=32)); s.glints.append(K.ball(rx * .11, gl, parent=e, n=12))
            for store, up in ((s.lids, 1), (s.lows, -1)): c = empty(parent=e); c.scale = (rx * 1.07, ry * 1.12, rz * 1.06 * up); store.append(paint(half_shell(s.skin, c), E["lids"]))
            b = empty(parent=g); L, t, up = E["brow"]; tb = Clay(getattr(s, "BROW", s.HAIR)); tb.add(K.path([(-L, .010, -t * .8), (-L * .3, -.003, t * .3), (L * .4, -.003, t * .3), (L, .010, -t * .9)], [t * .6, t, t, t * .5], .008)); tb.bump(lambda P: t * .10 * np.sin(P[:, 0] * 260 + P[:, 2] * 120)); tb.mesh(hair, h * .6, b, "brow"); s.brows.append(b)
        s.brow_y = s.H.front(E["x"], E["z"] + E["brow"][2]) - E["brow"][1] * .55

    def face(s, **kw):
        f = s.f; bad = set(kw) - set(f); assert not bad, bad; f.update(kw); E = s.E; rx, ry, rz = E["r"]; lx, lz = f["look"]; pr = E["pupil"] * f["pupil"]; edge = lerp(1.0, -.55, f["lid"]); ledge = lerp(1.0, .1, f["low"])
        for i, sg in enumerate((-1, 1)):
            e = s.eyes[i]; e.scale = (f["wide"],) * 3; x, z = lx * rx * .5, lz * rz * .5; y = -ry * math.sqrt(max(0, 1 - (x / rx) ** 2 - (z / rz) ** 2)); nr = unit(V(x / rx ** 2, y / ry ** 2, z / rz ** 2)); s.pupils[i].location = (x, y + .0025, z); s.pupils[i].scale = (pr, .0055, pr * 1.06); s.pupils[i].rotation_euler = (math.asin(clip(-nr[2], -1, 1)) * -1, 0, math.atan2(nr[0], -nr[1]))
            s.glints[i].location = (x + pr * .34, y - .004, z + pr * .36); s.glints[i].hide_render = z + pr * .55 > edge * rz; s.lids[i].rotation_euler = (-math.asin(clip(edge, -1, 1)), sg * f["slant"], 0); s.lids[i].hide_render = f["lid"] <= 0; s.lows[i].rotation_euler = (-math.asin(clip(ledge, -1, 1)), 0, 0); s.lows[i].hide_render = f["low"] <= 0
            b = s.brows[i]; h, w = f["brow"]; b.location = (sg * E["x"] * 1.04, s.brow_y, E["z"] + E["brow"][2] + .026 * h); b.rotation_euler = (0, sg * w * .42, sg * .16)
        k = f["mouth"]
        if k not in s._mouths: s._mouths[k] = s._make_mouth(k)
        for a, obs in s._mouths.items():
            for o in obs: o.hide_render = o.hide_viewport = a != k
        for o in s.sweat: bpy.data.objects.remove(o)
        s.sweat = []; N = K.mat("#bfe9ff", .06, trans=.25, ior=1.33, coat=1.0, emit=.10)
        for x, z, r in [(.80, 1.20, .018), (-.82, 1.32, .020), (-.88, .75, .015)][:f["drops"]]: x *= s.H.ops[0][1].hi[0] * .8; z *= E["z"]; s.sweat.append(lathe([(.0005, r * 2.6), (r * .28, r * 1.7), (r * .75, r * .7), (r, 0), (r * .8, -r * .62), (r * .4, -r * .93), (.0005, -r)], N, (x, s.H.front(x, z) - r * .5, z), parent=s.head, n=20))
        return s

    def _make_mouth(s, kind):
        H, z, w, r, c = s.H, s.M["z"], s.M["w"], s.M["r"], s.M["c"]; m = B.vinyl(None, .42, .15); bd = ([-.3, -.45, -.1], [.3, -.02, .3]); shell = lambda g: free(lambda P: H.field(P) - g, *bd)
        kind = {"clench": "grimace", "smirk": "smug"}.get(kind, kind)
        if kind in ("oh", "open"):
            a, b = ((.030, .036) if kind == "oh" else (.044, .060)); out = []
            for g, q, cc in ((.0040, 1.13, c), (.0065, .95, "#2a0909")): A = Clay(cc); A.add(both(shell(g), free(lambda P, q=q: (np.sqrt((P[:, 0] / a) ** 2 + ((P[:, 2] - z) / b) ** 2) - q) * a, *bd)), cc); out.append(A.mesh(m, .003, s.head, "mouth"))
            if kind == "open": T = Clay("#efe9da"); T.add(both(shell(.0095), free(lambda P: np.maximum((np.sqrt((P[:, 0] / a) ** 2 + ((P[:, 2] - z) / b) ** 2) - .86) * a, z + b * .52 - P[:, 2]), *bd)), "#efe9da"); out.append(T.mesh(B.vinyl(None, .25, .5), .0025, s.head, "teeth"))
            return out
        if kind == "grimace":
            W, h = w * 1.25, .026; q = lambda P, g: np.maximum(np.abs(P[:, 0]) - W - g, np.abs(P[:, 2] - z + 1.4 * P[:, 0] ** 2) - h - g); A = Clay(c); A.add(both(shell(.004), free(lambda P: q(P, .008), *bd)), c); T = Clay("#efe9da"); T.add(both(shell(.009), free(lambda P: q(P, 0), *bd)), "#efe9da", k=.006); T.tint(free(lambda P: np.minimum(np.abs(P[:, 2] - (z - 1.4 * P[:, 0] ** 2)) - .002, np.abs((P[:, 0] / .03 + .5) % 1 - .5) * .03 - .0014), *bd), "#6b2a24", .002, .9); return [A.mesh(m, .0032, s.head, "lips"), T.mesh(B.vinyl(None, .25, .5), .0028, s.head, "teeth")]
        k = {"flat": -.5, "smile": 3.6, "sad": -5.0, "proud": 5.5, "smug": 3.0}[kind]; W = w * (1.2 if kind == "proud" else 1); xs = np.linspace(-W, W, 17); zz = z + k * (xs ** 2 - W ** 2 * .5) + (.13 * xs if kind == "smug" else 0); y = np.asarray(H.front(xs, zz)); end = r * .55; out = [tubes([(np.stack([xs, y + r * .25, zz], 1), np.r_[end, np.linspace(r * .8, r, 7), r, np.linspace(r, r * .8, 7), end], c)], m, 12, s.head)]
        if kind in ("proud", "smug"):   # little creases that push the cheeks up
            for sg in ((-1, 1) if kind == "proud" else (1,)): zc = zz[-1] if sg > 0 else zz[0]; q = np.array([(sg * (W + .004), zc + .016), (sg * (W + .010), zc + .002), (sg * (W + .004), zc - .012)]); out.append(tubes([(np.stack([q[:, 0], np.asarray(H.front(q[:, 0], q[:, 1])) + .001, q[:, 1]], 1), np.array([.001, .0028, .001]), c)], m, 10, s.head))
        return out

    # ---- put everything in place. World places are turned into the person's own measure, so a giant works with the same numbers
    def _put(s, o, R, p, k=1.0): m = Matrix((np.asarray(R) * k).tolist()).to_4x4(); m.translation = Vector([float(q) for q in p]); o.matrix_basis = m
    def pose(s, **kw):
        p, J, k = s.p, s.J, s.size; bad = set(kw) - set(p); assert not bad, bad; p.update(kw); gz = lambda x, y: float(B.ground_z(x * k, y * k)) / k; Y = turn(p["yaw"]); at = V(p["at"][0] / k, p["at"][1] / k, 0); at[2] = gz(*at[:2]) + p["z"] / k
        low = p["low"] if p["sit"] is None else J["seat"] - p["sit"] / k; hip = V(0, 0, J["hip"]); R = Y @ turn(0, p["lean"], p["side"]); T = lambda q: at + Y @ (hip - [0, 0, low]) + R @ (V(q) - hip); s._put(s.torso, R, T((0, 0, 0))); n = T(J["neck"]) + [0, 0, .030 * min(1, abs(p["lean"]) / 25)]
        if p["look_at"] is not None: d = unit(V(p["look_at"]) / k - n - [0, 0, .28 * J["head"]]); HR = turn(math.degrees(math.atan2(d[0], -d[1])) + p["head"][0], -math.degrees(math.asin(d[2])) + p["head"][1], p["head"][2])
        else: HR = turn(p["yaw"] + p["head"][0], p["head"][1], p["head"][2])
        s._put(s.head, HR, n, J["head"])
        for q, sg in (("l", 1), ("r", -1)):
            mir = V(sg, 1, 1)
            if s.LEGS:
                a = T(V(J["thigh"]) * mir); tl, sl = J["knee"]; fwd = Y @ V(sg * .10, -1, 0)
                if p["foot_" + q]: f = tuple(p["foot_" + q]) + (0,) * (5 - len(p["foot_" + q])); f = (f[0] / k, f[1] / k, f[2], f[3] / k, f[4]); g0 = gz(f[0], f[1])
                elif p["sit"] is not None: kn = a + unit(fwd) * tl; b = kn + Y @ V(0, -.03, 0); drop = max(at[2], kn[2] - sl - J["top"][2]); f = (b[0], b[1], p["yaw"] + sg * J["toes"], drop - gz(b[0], b[1]), -8 if drop > at[2] + .01 else 0); g0 = gz(b[0], b[1])
                else: b = at + Y @ V(sg * J["foot"], 0, 0); f = (b[0], b[1], p["yaw"] + sg * J["toes"], p["z"] / k, 0); g0 = gz(b[0], b[1])
                BR = turn(f[2]) @ turn(0, f[4]); toe = BR @ V(0, -.16, 0); b0 = V(f[0], f[1], g0 + f[3]) - (V(0, 0, toe[2]) if f[4] > 0 else 0); s._put(s.boots[q], BR, b0); c = b0 + BR @ V(J["top"])
                if p["sit"] is not None: kn = (a * [1, 1, 0] + c * [1, 1, 0]) / 2 + unit(fwd) * tl * .60 + [0, 0, max(a[2], c[2] + sl * .6) + .015]; s.legs[q].set([a, a * .45 + kn * .55, kn, kn * .5 + c * .5 + unit(fwd) * .02, c], J["legs"], Z3)
                else: mid = (a + c) / 2 + Y @ V(sg * .02, -.05, 0); s.legs[q].set([a, a * .6 + c * .4 + (mid - (a + c) / 2), c], J["legs"], Y @ V(0, -1, 0))
            sh = T(V(J["shoulder"]) * mir); hd = p["hand_" + q]; hk = J["hand"]
            if hd is None: wrist = T(V(J["hang"]) * mir); HRt = frame_(palm=Y @ V(-sg, 0, 0), finger=Y @ V(0, -.15, -1)); hint = Y @ V(sg * .3, .3, 0)
            else: HRt = frame_(palm=V(hd[1]), finger=V(hd[2])); wrist = V(hd[0]) / k - HRt @ V(0, .088, -.038) * hk; hint = Y @ V(sg * .4, .1, -1)
            if p["elbow_" + q] is not None: hint = V(p["elbow_" + q])
            s.grip(q, p["grip_" + q] if hd is not None or p["grip_" + q] != "hang" else "hang"); s._put(s.hands[q], HRt, wrist, hk); L = J["arm"]; dist = np.linalg.norm(wrist - sh); d = unit(wrist - sh); hint = unit(hint - d * (hint @ d)); el = (sh + wrist) / 2 + hint * math.sqrt(max(0, (L / 2) ** 2 - (dist / 2) ** 2)) * .92
            P, Tn = B.bend_arm(s.arms[q], s.wrists[q], sh, el, wrist, HRt, hk, J["arms"], Y @ V(0, .3, 1), J["gap"])
            s._put(s.balls[q], R, sh, J["arms"][0] * .995)
            for o, u, off in s.rings[q]: i = int(round(u * (len(P) - 1))); rr = np.interp(u, np.linspace(0, 1, len(J["arms"])), J["arms"]); s._put(o, K.frame(y=np.cross(Tn[i], [.3, .1, .9]), z=Tn[i]), P[i] - Tn[i] * off, rr)
        bpy.context.view_layer.update(); return s

    def ears(s, H, x, z, r=.05, y=.02):
        for sg in (-1, 1): H.add(ell((sg * x, y, z), (r * .72, r * 1.05, r * 1.4), (0, 0, -sg * .25)), k=.02); H.cut(ell((sg * (x + r * .62), y - r * .5, z), (r * .40, r * .55, r * .85)), "#cf8468", k=.015)


# ================================================================ council woman
class Council(Person):
    """Thin, tall, bored. Oversized yellow council jacket over a navy suit, bun with a pencil in it, round glasses, badge on a ribbon. Council(front=True): COUNCIL also on her chest, on a white patch below the open collar; the badge then hangs beside it on her jacket."""
    def __init__(s, *a, front=False, **k): s.front = front; super().__init__(*a, **k)
    J = dict(hip=.90, seat=.80, neck=(0, -.015, 1.545), shoulder=(.215, .005, 1.415), thigh=(.088, .0, .92), hang=(.345, -.03, .86), top=(0, .02, .085), arm=.66, foot=.10, toes=12, hand=1.02, legs=[.100, .105, .088, .074, .072], arms=[.108, .092, .078], knee=(.44, .42), head=1.0)
    E = dict(x=.090, z=.315, r=(.054, .034, .056), out=.50, yaw=.06, pupil=.021, brow=(.052, .0100, .114), lids="#c98a72"); M = dict(z=.112, w=.050, r=.0072, c="#94403f"); SKIN, HAIR, NAILS = "#e3a58b", "#54342a", "#f0b6a0"
    MOOD = dict(lid=.42, brow=(-.2, 0)); YELLOW, NAVY = "#cdd01c", "#26304a"

    def _torso(s, h):
        s.sleeve, s.trouser = cloth(s.YELLOW, .20, 130.0, .62, .1, dust="#6f672c"), cloth(s.NAVY, .10, 220.0, .85, .15); g = s.torso; S = Clay(s.YELLOW); S.add(rbox((0, .005, 1.13), (.225, .150, .335), .13, taper=.26)); S.add(cap((-.150, .005, 1.405), (.150, .005, 1.405), .098), k=.07); S.add(cap((0, .005, 1.42), (0, -.004, 1.51), .115, .088), k=.03)
        bd = ([-.42, -.35, .7], [.42, .35, 1.62]); gap = lambda P: np.maximum(P[:, 1] + .02, np.abs(P[:, 0]) - .030 - .085 * clip((P[:, 2] - 1.20) / .28, 0, 1)); keep = lambda P: np.maximum(-gap(P), P[:, 2] - 1.515 + .10 * clip(-P[:, 1] * 6, 0, 1)); s.jacket = S
        A = Clay(s.YELLOW); A.add(both(free(S.field, *bd), free(keep, *bd)), s.YELLOW, k=.012); A.cut(ell((0, .0, .785), (.225, .15, .035)), "#8f931a", k=.02); A.mesh(cloth(None, .20, 130.0, .62, .1, hem=.80, dust="#6f672c"), h, g, "jacket")
        band = lambda P: np.minimum(np.minimum(np.abs(P[:, 2] - .925), np.abs(P[:, 2] - 1.085)) - .026, np.maximum(np.abs(np.abs(P[:, 0]) - .152) - .024, 1.085 - P[:, 2])); R = Clay("#c4c9cd"); R.add(both(free(lambda P: S.field(P) - .0045, *bd), both(free(band, *bd), free(lambda P: keep(P) + .004, *bd))), k=.003); R.mesh(tape(), h * .85, g, "tape")
        Q = Clay(s.YELLOW); po = [rbox((sg * .140, -.3, 1.010), (.052, .3, .036), .008) for sg in (-1, 1)]; fl = [rbox((sg * .140, -.3, 1.040), (.056, .3, .013), .006) for sg in (-1, 1)]
        for a, t in ((po, .006), (fl, .012)): [Q.add(both(free(lambda P, t=t: S.field(P) - t, *bd), q), k=.002) for q in a]
        Q.tint(free(lambda P: np.min([np.abs(q.f(P) + .007) for q in po + fl], 0) - .0016, *bd), "#8a8c18", .0015, .9); Q.mesh(cloth(None, .20, 130.0, .62, .1, dust="#6f672c"), h * .8, g, "pockets")
        for sg in (-1, 1): z = np.linspace(.815, 1.20, 12); x = np.full(12, sg * .029); tubes([(np.stack([x, np.asarray(S.front(x, z)) + .003, z], 1), .0042, "#6b6f72")], K.mat("#777c80", .35, 1.0), 6, g)   # zip
        shirt = lambda P: np.maximum(np.abs(P[:, 0]) - .012 - .075 * clip((P[:, 2] - 1.24) / .24, 0, 1), 1.24 - P[:, 2]); I = Clay(s.NAVY); I.add(free(lambda P: S.field(P) + .020, *bd)); I.tint(free(shirt, *bd), "#e9e6de", .004, 1); I.add(ell((0, .005, .88), (.150, .110, .115)), k=.03); I.mesh(cloth(None, .12, 220.0), h, g, "suit")
        for sg in (-1, 1): z = np.array([1.24, 1.33, 1.43, 1.50]); x = sg * (.018 + .075 * clip((z - 1.24) / .24, 0, 1)); y = np.asarray(S.front(x, z)) + .014; tubes([(np.stack([x + sg * .010, y, z], 1), np.array([.004, .013, .016, .010]), "#1f2840")], cloth(None, .1, 220.0), 10, g)   # lapels
        Nk = Clay(s.SKIN); Nk.add(cap((0, .0, 1.44), (0, -.012, 1.60), .070, .072)); Nk.mesh(s.skin, h, g, "neck"); C = Clay("#e9e6de"); C.add(K.ring((0, .004, 1.508), .080, .012, (.10, 0, 0), (1.05, 1.0)))
        for sg in (-1, 1): C.add(rbox((sg * .050, S.front(sg * .05, 1.475) - .006, 1.482), (.036, .006, .034), .005, (-.62, sg * .55, sg * .35)), k=.006)
        C.mesh(cloth(None, .06, 220.0), h * .8, g, "collar")
        if s.front: s._patch(S, bd, h, g)
        z = np.linspace(1.49, 1.205, 9); f = np.linspace(1, 0, 9); L = [] if s.front else [(np.stack([sg * (.006 + .085 * f), np.asarray(S.front(sg * (.006 + .085 * f), z)) + .010 - .012 * (1 - f), z], 1), np.full(9, .0062), "#a32a2a") for sg in (-1, 1)]; tubes(L, felt("#a32a2a"), 8, g) if L else None
        y = S.front(*((.150, 1.262) if s.front else (0, 1.14))) + .002; e = empty((.150, y - .010, 1.262) if s.front else (0, y - .004, 1.145), (-.16, .05, .30) if s.front else (-.05, .05, 0), g); box((.086, .007, .118), K.mat("#f2f0ea", .3, coat=.4), (0, 0, 0), parent=e, bev=.004); box((.086, .003, .026), K.mat("#2b4f86", .4), (0, -.0045, .040), parent=e, bev=.001); box((.034, .003, .040), K.mat("#b9c4cf", .4), (-.018, -.0045, -.002), parent=e, bev=.001); K.ball((.009, .003, .012), K.mat("#54342a", .6), (-.018, -.006, .002), parent=e, n=12)
        for i in range(3): box((.026, .003, .005), K.mat("#6a6a6a", .5), (.022, -.0045, .012 - i * .014), parent=e, bev=.001)
        box((.060, .003, .005), K.mat("#6a6a6a", .5), (0, -.0045, -.036), parent=e, bev=.001); lettering("COUNCIL", .078, cloth("#23262b", .1, 220.0, .6), S.field, (0, 1.27), 1, g)

    def _patch(s, S, bd, h, g):   # sewn across the closed part of the jacket, between the silver tape and the point of the collar
        q = rbox((0, -.3, 1.153), (.170, .3, .037), .010); A = Clay("#f1efe8"); A.add(both(free(lambda P: S.field(P) - .0130, *bd), q), k=.003); A.tint(free(lambda P: np.abs(q.f(P) + .007) - .0014, *bd), "#6a6f73", .0012, .9); A.mesh(cloth(None, .06, 240.0, .6, 0), h * .7, g, "patch"); lettering("COUNCIL", .0670, cloth("#15181c", .05, 240.0, .6), lambda P: S.field(P) - .0130, (0, 1.153), -1, g)

    def _cuffs(s, q): m = tape(); p = lambda w: [(1.0, -w), (1.055, -w * .9), (1.06, 0), (1.055, w * .9), (1.0, w)]; s.rings[q] = [(lathe(p(.30), m, parent=s.root, n=32), .60, 0), (lathe([(.80, -.22), (1.03, -.2), (1.09, 0), (1.05, .16), (.96, .23), (.80, .21), (.66, .12), (.52, .02), (.30, -.02)], s.sleeve, parent=s.root, n=32), 1.0, .012)]   # the hem turns in and closes round the wrist: seen from the front it was a hollow pipe
    def _shoe(s, h):
        c = Clay("#1a1819"); c.add(ell((0, -.055, .040), (.052, .125, .048))); c.add(cap((0, .035, .04), (0, .025, .075), .047, .050), k=.03); c.cut(free(lambda P: P[:, 2] - .010, *BIG), k=.004); c.cut(ell((0, .0, .110), (.036, .075, .040)), "#2a2627", k=.008); o = c.mesh(B.vinyl(None, .32, .4), h * .8, None, "shoe"); K.box((.075, .055, .020), K.mat("#121112", .5), (0, .045, .010), parent=o, bev=.006); return o

    def _head(s, h):
        g = s.head; H = Clay(s.SKIN); H.add(rbox((0, 0, .290), (.188, .190, .285), .150, taper=-.06)); H.add(ell((0, -.115, .075), (.085, .070, .060)), k=.07); H.add(ell((0, -.145, .055), (.042, .040, .034)), k=.03); s.ears(H, .188, .285, .042)
        H.near = 0
        for sg in (-1, 1): H.tint(free(lambda P, sg=sg: np.linalg.norm((P - [sg * .125, -.18, .205]) / [1, 2, .8], axis=1) - .020, *BIG), "#d56a5c", .10, .45); H.tint(free(lambda P, sg=sg: np.linalg.norm((P - [sg * .090, -.19, .262]) / [1.5, 2, .6], axis=1) - .020, *BIG), "#a9685e", .04, .55)
        s.H = H; H.mesh(B.skin_mat(), h, g, "head"); y = H.front(0, .33); N = Clay(s.SKIN); N.add(K.path([(0, y + .012, .345), (0, y - .022, .268), (0, y - .052, .205)], [.015, .020, .027], .02)); 
        for sg in (-1, 1): N.add(ell((sg * .020, y - .012, .200), (.018, .026, .016)), k=.015)
        N.tint(ell((0, y - .08, .200), (.03, .035, .03)), "#d2705e", .05, .55); N.mesh(s.skin, h * .7, g, "nose"); hair = B.vinyl(None, .5, .08)
        lo = lambda P: np.interp(P[:, 1], [-.20, -.13, -.06, -.01, .05, .20], [.500, .492, .45, .37, .22, .17]) - .02 * np.abs(np.sin(P[:, 0] * 9)); W = Clay(s.HAIR); W.add(both(free(lambda P: H.ops[0][1].f(P) - .017, *BIG), free(lambda P: lo(P) - P[:, 2], *BIG)))
        W.bump(lambda P: .0028 * np.sin(np.arctan2(P[:, 0], .62 - P[:, 2]) * 60 + 5 * P[:, 1])); W.cut(ell((-.190, .010, .285), (.09, .062, .075)), k=.01); W.cut(ell((.190, .010, .285), (.09, .062, .075)), k=.01); W.mesh(hair, h * .8, g, "hair")
        D = Clay(s.HAIR); D.add(ell((0, .055, .655), (.118, .112, .092))); D.add(K.ring((0, .05, .585), .062, .026), k=.01); D.bump(lambda P: .0055 * np.sin(np.arctan2(P[:, 1] - .055, P[:, 0]) * 7 + (P[:, 2] - .65) * 42)); D.mesh(hair, h * .8, g, "bun"); D = K.ring((0, .05, .580), .072, .010); q = Clay("#a32a2a"); q.add(D); q.mesh(felt("#a32a2a"), h * .8, g, "hair band")
        a, b = V(-.205, .000, .700), V(.185, .095, .622); K.tubes([([a, b], .0105, "#d9a02a"), ([b, b + (b - a) * .055], .0112, "#b9bcc0"), ([b + (b - a) * .055, b + (b - a) * .10], .0115, "#c96f6a"), ([a, a - (b - a) * .055], np.array([.0105, .002]), "#d8b98a"), ([a - (b - a) * .040, a - (b - a) * .057], np.array([.0042, .0008]), "#222222")], B.vinyl(None, .4, .3), 8, g)
        F = Clay("#2a1d18"); yy = H.front(.09, .315) - .034; ez = s.E["z"]
        for sg in (-1, 1): F.add(K.ring((sg * .092, yy, ez), .0725, .0066, (PI / 2, 0, sg * .10))); F.add(K.path([(sg * .163, yy + .014, ez + .012), (sg * .186, -.06, ez + .012), (sg * .190, .01, ez + .005)], [.0055, .0055, .005]), k=.004)
        F.add(K.path([(-.022, yy - .002, ez + .014), (0, yy - .008, ez + .022), (.022, yy - .002, ez + .014)], [.0055] * 3), k=.004); F.mesh(B.vinyl(None, .22, .6), h * .5, g, "glasses")
        for sg in (-1, 1): K.ball(.0115, K.mat("#e8e2d4", .15, coat=.6), (sg * .196, .0, .222), parent=g, n=14)


# ================================================================ judge
class Judge(Person):
    """Long white wig in rolls, long nose, red robe to the floor. Awake, but only just."""
    J = dict(hip=.85, seat=.70, neck=(0, -.03, 1.40), shoulder=(.235, .01, 1.24), thigh=(.1, 0, .8), hang=(.44, -.06, .80), arm=.62, hand=1.22, gap=.090, arms=[.135, .132, .136, .150], head=1.06, foot=.12)
    E = dict(x=.090, z=.325, r=(.052, .034, .052), out=.48, yaw=.08, pupil=.020, brow=(.062, .017, .088), lids="#cf8f7c"); M = dict(z=.085, w=.052, r=.0085, c="#8a3c38"); SKIN, HAIR, BROW, LEGS = "#e8a794", "#e4dcc8", "#d9d2c2", False
    MOOD = dict(lid=.48, brow=(-.6, -.35), slant=.16); RED = "#97161c"

    def _torso(s, h):
        s.sleeve = s.trouser = cloth(s.RED, .12, 200.0, .80, .15, dust="#5d1016"); g = s.torso; S = Clay(s.RED); S.add(cap((0, .0, .16), (0, .0, 1.05), .340, .270)); S.add(cap((-.140, .0, 1.215), (.140, .0, 1.215), .135), k=.12)
        S.bump(lambda P: .010 * np.cos(np.arctan2(P[:, 0], -P[:, 1]) * 11) * clip((1.05 - P[:, 2]) / .7, 0, 1)); D = Clay(s.RED); bd = ([-.55, -.55, .03], [.55, .55, 1.6]); D.add(free(S.field, *bd)); D.cut(free(lambda P: P[:, 2] - .05, [-1, -1, -.3], [1, 1, 1.7]), k=.01); s.robe = S
        D.mesh(cloth(None, .12, 200.0, .80, .15, dust="#5d1016"), h * 1.25, g, "robe"); fr = Clay("#ece6d8"); fr.add(both(free(lambda P: S.field(P) - .016, *bd), free(lambda P: np.maximum(np.maximum(np.abs(np.abs(P[:, 0]) - .075 - .05 * clip((P[:, 2] - 1.05) / .3, 0, 1)) - .034, P[:, 1]), .10 - P[:, 2]), *bd)), k=.012); fr.mesh(fur(None), h, g, "facing")
        bk = Clay("#1a1718"); bk.add(both(free(lambda P: S.field(P) - .012, *bd), free(lambda P: np.maximum(np.abs(P[:, 2] - .93 + .10 * P[:, 0]) - .042, -.0 - 1 - P[:, 1]), *bd)), k=.01); bk.mesh(cloth(None, .1, 260.0, .45), h, g, "sash"); Nk = Clay(s.SKIN); Nk.add(cap((0, -.01, 1.28), (0, -.03, 1.46), .092, .095)); Nk.mesh(s.skin, h, g, "neck")
        C = Clay("#f1eee6"); C.add(K.ring((0, -.015, 1.372), .108, .022, (.12, 0, 0), (1.05, .98)))
        for sg in (-1, 1): C.add(rbox((sg * .030, S.front(sg * .03, 1.24) - .018, 1.255), (.024, .008, .095), .007, (-.18, sg * .13, 0), taper=.25), k=.004)
        C.mesh(cloth(None, .05, 240.0), h * .8, g, "bands"); 
        for sg in (-1, 1): q = Clay("#141213"); q.add(ell((sg * .12, -.355, .045), (.062, .11, .05))); q.mesh(B.vinyl(None, .25, .5), h, g, "shoe")

    def _cuffs(s, q):   # wide and soft: a hanging bell with folds, a padded trim of fur, inside it the sleeve closes round a white shirt cuff
        s.rings[q] = [(bell([(.99, -.55), (1.03, -.30), (1.08, -.08), (1.08, .02), (.98, .05), (.88, .0), (.72, -.16), (.50, -.30), (.34, -.34)], s.sleeve, s.root), 1.0, .03), (bell([(1.02, -.13), (1.12, -.11), (1.17, -.03), (1.17, .07), (1.12, .14), (1.03, .16), (.95, .12), (.92, .02), (.95, -.08)], fur("#ece6d8"), s.root, lump=.022), 1.0, .03),
                      (lathe([(.34, -.40), (.435, -.36), (.440, -.10), (.445, .18), (.43, .215), (.40, .22), (.37, .19), (.33, .05)], cloth("#f1eee6", .04, 240.0), parent=s.root, n=32), 1.0, .0)]

    # ---- the short version: over the bench he works with one hand while his face stays where the picture needs it
    def over_bench(s, face, lean=52, yaw=0, side=0, look_at=None, head=(0, 0, 0), work="r", hand=None, grip="pinch", elbow=None, rest=None, rest_elbow=None, top=2.2, edge=-.08):
        """face: where the middle of his head has to be (world). The body is put behind it: bent forward from the hips by lean degrees, belly behind the bench. work: the hand that does something ("l" or "r"), hand=(point, palm, fingers) as in pose().
        The other hand lies on the rim of the bench right below its own shoulder (top, edge = height and front edge of the bench), or where rest=(point, palm, fingers) says, or hangs (rest=False). Measure the arms afterwards with reach()."""
        assert s.size == 1; o = "l" if work == "r" else "r"; J = s.J; s.pose(at=(face[0], face[1] + .5), z=1.2, yaw=yaw, lean=lean, side=side, look_at=look_at, head=head, hand_l=None, hand_r=None, elbow_l=None, elbow_r=None)
        for _ in range(3):   # the head turns towards look_at from where it is, so ask again after every shift
            d = V(face) - V(s.head.matrix_world @ Vector((0, 0, .285))); a = V(*s.p["at"], 0) + d; g = float(B.ground_z(*s.p["at"])) - float(B.ground_z(a[0], a[1])); s.pose(at=(a[0], a[1]), z=s.p["z"] + d[2] + g)
        sh = s.shoulder(o); sg = 1 if o == "l" else -1
        if rest is None: rest = ((sh[0] + sg * .06, edge + .075, top + .045), (0, 0, -1), (-sg * .30, -1, -.06))
        return s.pose(**{"hand_" + work: hand, "grip_" + work: grip, "elbow_" + work: elbow, "hand_" + o: rest or None, "grip_" + o: "flat" if rest else "hang", "elbow_" + o: rest_elbow or (sg, .5, .1)})

    def pinch(s, q, tip, palm, finger):   # -> hand=(...) so that thumb and fingertips of the grip "pinch" meet at the point tip
        return tuple(V(tip) - frame_(palm=V(palm), finger=V(finger)) @ (V(.046 if q == "l" else -.046, .172, -.092) - V(0, .088, -.038)) * s.J["hand"]), palm, finger

    def shoulder(s, q): return V(s.torso.matrix_world @ Vector(tuple(V(s.J["shoulder"]) * [1 if q == "l" else -1, 1, 1])))
    def reach(s, q): return float(np.linalg.norm(V(s.hands[q].matrix_world.translation) - s.shoulder(q)))   # shoulder to wrist in metres, at most 0.60

    def _head(s, h):
        g = s.head; H = Clay(s.SKIN); H.add(rbox((0, 0, .285), (.205, .200, .285), .150, taper=.04))
        for sg in (-1, 1): H.add(ell((sg * .125, -.140, .095), (.070, .070, .072)), k=.06); H.add(ell((sg * .092, -.176, .268), (.048, .030, .020)), k=.02)
        H.add(ell((0, -.14, .035), (.055, .050, .035)), k=.04); H.near = 0
        for sg in (-1, 1): H.tint(free(lambda P, sg=sg: np.linalg.norm((P - [sg * .130, -.19, .185]) / [1, 2, .9], axis=1) - .030, *BIG), "#c9483f", .11, .55); H.tint(ell((sg * .092, -.21, .262), (.045, .06, .016)), "#a8605c", .03, .6)
        s.H = H; H.mesh(s.skin, h, g, "head"); y = H.front(0, .32); N = Clay(s.SKIN); N.add(K.path([(0, y + .008, .355), (0, y - .040, .275), (0, y - .078, .170)], [.020, .029, .040], .02))
        for sg in (-1, 1): N.add(ell((sg * .030, y - .035, .168), (.024, .032, .022)), k=.015)
        N.tint(ell((0, y - .12, .165), (.045, .05, .04)), "#cc5148", .06, .7); N.mesh(s.skin, h * .7, g, "nose")
        W = Clay(s.HAIR); lo = lambda P: np.interp(P[:, 1], [-.22, -.12, -.07, 0, .2], [.485, .470, .40, .02, -.02]); W.add(both(free(lambda P: H.ops[0][1].f(P) - .040, *BIG), free(lambda P: lo(P) - P[:, 2], *BIG)), k=.02); W.cut(cap((0, -.40, .640), (0, .10, .640), .016), "#a59a84", k=.03)
        W.bump(lambda P: .0045 * np.sin(np.abs(P[:, 0]) * 95 + 14 * np.maximum(0, .56 - P[:, 2]) * 6 + 1.5 * np.sin(P[:, 1] * 30))); W.mesh(horsehair(), h, g, "wig"); R = Clay(s.HAIR)   # rolls down both sides, their ends look at us
        for sg in (-1, 1):
            for i in range(8): z = .470 - i * .083; x = .228 + .030 * math.sin(min(i, 5) / 5 * PI * .75) + .010 * (i % 2); r = .046 + .002 * min(i, 4); c0 = V(sg * x, -.150 + .018 * (i == 0), z); R.add(cap(c0, c0 + V(0, .23, .0), r, r), k=.006); R.tint(free(lambda P, c=c0, r=r, sg=sg: np.maximum((np.abs(((np.hypot(P[:, 0] - c[0], P[:, 2] - c[2]) / r * 1.9 - sg * np.arctan2(P[:, 2] - c[2], P[:, 0] - c[0]) / (2 * PI)) % 1) - .5) - .16) * r * .5, np.maximum(P[:, 1] - c[1] - .012, np.hypot(P[:, 0] - c[0], P[:, 2] - c[2]) - r * .98)), *BIG), "#8f836a", .006, .85)
            for i in range(7): z = .43 - i * .083; R.add(cap((sg * (.225 + .02 * (i % 2)), .12, z), (sg * .16, .235, z), .05), k=.008)
        for i in range(7): z = .40 - i * .083; R.add(cap((-.10, .245, z), (.10, .245, z), .050), k=.008)
        R.mesh(horsehair(), h, g, "rolls")


class Sleeve:
    """The judge's sleeve and hand without the judge, for the pictures where only his arm comes in (26, 28, 34).
    pose(shoulder=(x, y, z) out of the picture, hand=(point the palm touches, palm direction, finger direction), grip="pinch")"""
    def __init__(s, h=.005): s.root = empty(); s.sleeve = cloth(Judge.RED, .12, 200.0, .80, .15, dust="#5d1016"); s.arm = B.Tube(s.sleeve, s.root); s.bare = B.wrist_tube(B.skin_mat(), Judge.SKIN, s.root); s.rings = {"l": [], "r": []}; Judge._cuffs(s, "r"); s.hands = {"r": empty(parent=s.root)}; s._grips = {}; s.h, s.skin, s.SKIN = h, B.skin_mat(), Judge.SKIN; s.J = dict(hand=1.22); s.p = dict(shoulder=(0, 0, 1), hand=((.3, 0, .5), (0, 0, -1), (0, -1, 0)), grip="pinch", elbow=(0, 0, 1))
    grip, hold, carry, tip, _put = Person.grip, Person.hold, Person.carry, Person.tip, Person._put
    def pose(s, **kw):
        p = s.p; bad = set(kw) - set(p); assert not bad, bad; p.update(kw); a, b, c = p["hand"]; R = frame_(palm=V(b), finger=V(c)); w = V(a) - R @ V(0, .088, -.038) * 1.22; sh = V(p["shoulder"]); s.grip("r", p["grip"]); s._put(s.hands["r"], R, w, 1.22); rr = [.15, .15, .15, .155]; P, T = B.bend_arm(s.arm, s.bare, sh, (sh + w) / 2 + V(p["elbow"]) * .06, w, R, 1.22, rr, (0, .3, 1), .090); [s._put(o, K.frame(y=np.cross(T[-1], [.3, .1, .9]), z=T[-1]), P[-1] - T[-1] * off, rr[-1]) for o, u, off in s.rings["r"]]; bpy.context.view_layer.update(); return s


# ================================================================ his family
class Family(Person):
    def _shoe(s, h):   # his green boots, a size smaller
        c = Clay(B.BOOT); c.add(cap((0, .02, .06), (0, .015, .22), .072, .086)); c.add(ell((0, -.065, .055), (.074, .130, .062)), k=.05); c.add(ell((0, .025, .05), (.070, .078, .055)), k=.04); c.cut(free(lambda P: P[:, 2] - .012, *BIG), k=.004); c.tint(K.ring((0, .015, .215), .086, .013), "#17402a", .003); c.tint(free(lambda P: P[:, 2] - .030, *BIG), "#141614", .002); c.cut(cap((0, .015, .2), (0, .015, .4), .070, .078), "#0d1f15", k=.008); return c.mesh(B.vinyl(None, .34, .35), h, None, "boot")


class Wife(Family):
    """Round, permed, proud of the view. Teal dress with small flowers, cream cardigan, boots like his."""
    J = dict(hip=.72, seat=.52, neck=(0, -.03, 1.205), shoulder=(.215, .0, 1.04), thigh=(.105, -.01, .66), hang=(.37, -.05, .66), top=(0, .015, .19), arm=.52, foot=.12, hand=1.12, legs=[.085, .080, .070, .062, .060], arms=[.118, .098, .082], knee=(.34, .26), head=1.0)
    E = dict(x=.090, z=.285, r=(.052, .034, .056), out=.50, pupil=.021, brow=(.046, .009, .100), lids="#d58f73"); M = dict(z=.100, w=.058, r=.0085, c="#a03a3e"); HAIR, NAILS = "#b88d52", "#f0b6a0"; MOOD = dict(mouth="proud", lid=.30, brow=(.3, 0))

    def _torso(s, h):
        s.sleeve, s.trouser = cloth("#d8cbb0", .12, 90.0, .9, .3), s.skin; g = s.torso; S = Clay("#2c5d63"); S.add(ell((0, -.015, .80), (.265, .235, .230))); S.add(rbox((0, 0, 1.00), (.215, .155, .16), .13), k=.12); S.add(cap((0, -.01, .72), (0, -.01, .50), .235, .300), k=.10); S.cut(free(lambda P: P[:, 2] - .50, [-1, -1, 0], [1, 1, 1.5]), k=.012); r = np.random.RandomState(4); a = r.uniform(0, 2 * PI, 150); z = r.uniform(.5, 1.15, 150); bd = ([-.4, -.4, .4], [.4, .4, 1.3])
        c3 = np.stack([np.sin(a) * .27, -np.cos(a) * .25, z], 1)
        def dots(P): d = np.full(len(P), 1.0); u = np.arctan2(P[:, 0], -P[:, 1]); [np.minimum(d, np.hypot(((u - k + PI) % (2 * PI) - PI) * .26, P[:, 2] - q) - .011, out=d) for k, q in zip(((a + PI) % (2 * PI)) - PI, z)]; return d
        S.tint(free(dots, *bd), "#e8d9b0", .003, .95); S.mesh(cloth(None, .12, 200.0), h, g, "dress"); keep = lambda P: np.maximum(np.maximum(-np.maximum(P[:, 1] + .02, np.abs(P[:, 0]) - .075 - .05 * clip((P[:, 2] - .9) / .2, 0, 1)), .70 - P[:, 2]), P[:, 2] - 1.15); D = Clay("#d8cbb0"); D.add(both(free(lambda P: S.field(P) - .018, *bd), free(keep, *bd)), k=.014); D.bump(lambda P: .0016 * np.sin(np.arctan2(P[:, 0], -P[:, 1]) * 90)); D.mesh(cloth(None, .12, 90.0, .9, .3), h, g, "cardigan")
        Nk = Clay(s.SKIN); Nk.add(cap((0, -.01, 1.10), (0, -.03, 1.26), .088, .088)); Nk.mesh(s.skin, h, g, "neck"); t = np.linspace(0, 2 * PI, 27)[:-1]
        for k in t: K.ball(.0115, K.mat("#f0e9da", .2, coat=.5), (.105 * math.sin(k), -.018 - .100 * math.cos(k), 1.150 - .020 * math.cos(k)), parent=g, n=12)

    def _cuffs(s, q): s.rings[q] = [(lathe([(.84, -.2), (1.02, -.2), (1.08, 0), (1.02, .2), (.82, .22)], s.sleeve, parent=s.root, n=28), 1.0, .012)]
    def _head(s, h, curls=True):
        g = s.head; H = Clay(s.SKIN); H.add(rbox((0, 0, .255), (.222, .205, .250), .165, taper=.10)); H.add(ell((0, -.150, .055), (.06, .05, .04)), k=.04); H.near = 0
        for sg in (-1, 1): H.add(ell((sg * .135, -.140, .150), (.075, .068, .065)), k=.07); H.tint(free(lambda P, sg=sg: np.linalg.norm((P - [sg * .150, -.20, .165]) / [1, 2, .8], axis=1) - .030, *BIG), B.BLUSH, .10, .60)
        s.H = H; H.mesh(s.skin, h, g, "head"); y = H.front(0, .21); N = Clay("#e59a80"); N.add(ell((0, y - .018, .205), (.040, .042, .036))); N.mesh(s.skin, h * .8, g, "nose"); W = Clay(s.HAIR); r = np.random.RandomState(3); lo = lambda y_: np.interp(y_, [-.22, -.12, -.03, .06, .2], [.47, .44, .24, .13, .10])
        n = 420; q = unit3(r.normal(size=(n, 3))) * [.225, .210, .262] + [0, .012, .272]; q = q[q[:, 2] > lo(q[:, 1])]; keep = []
        for k in q:
            if all(np.linalg.norm(k - m) > .062 for m in keep): keep.append(k)
        W.add(both(free(lambda P: H.ops[0][1].f(P) - .022, *BIG), free(lambda P: lo(P[:, 1]) - P[:, 2], *BIG)))
        for k in keep: W.add(ell(k, (.050, .050, .048)), k=.008)
        W.bump(lambda P: .003 * np.sin(P[:, 0] * 150 + 4 * np.sin(P[:, 2] * 60)) * np.sin(P[:, 2] * 140)); W.mesh(B.vinyl(None, .6, .05), h, g, "perm")


def unit3(q): return q / np.linalg.norm(q, axis=1)[:, None]


class Farmer(B.Farmer):
    """The farmer of the kit, but he can sit: pose(sit=height of the seat, at=where his bottom is). Everything else as before."""
    REST = {**B.Farmer.REST, "sit": None}
    def pose(s, **kw):
        s.p.setdefault("sit", None); seat = kw.get("sit", s.p["sit"]); at, yaw = kw.get("at", s.p["at"]), kw.get("yaw", s.p["yaw"])
        if seat is not None:
            Y = turn(yaw); kw.setdefault("low", s.leg + .43 - seat)
            for q, sg in (("l", 1), ("r", -1)): kw.setdefault("foot_" + q, (*(V(*at, 0) + Y @ V(sg * .21, -.60, 0))[:2], yaw + sg * 12))
        super().pose(**kw)
        if seat is None: return s
        for q, sg in (("l", 1), ("r", -1)): M = s.torso.matrix_world; a = V(M @ Vector((sg * .15, -.06, .70))); c = V(s.boots[q].matrix_world @ Vector((0, .015, .255))); kn = c * [1, 1, 0] + turn(yaw) @ V(0, .03, 0) + [0, 0, max(a[2] - .02, c[2] + .12)]; s.legs[q].set([a, a * .45 + kn * .55 + [0, 0, .01], kn, kn * .4 + c * .6 - [0, 0, .01], c], [.165, .160, .135, .118, .104], (0, 0, 1))
        bpy.context.view_layer.update(); return s


class Boy(Family):
    """His father in small: the same cap, the same nose. Striped jumper, brown trousers, green boots."""
    J = dict(hip=.42, seat=.34, neck=(0, -.02, .745), shoulder=(.140, .0, .640), thigh=(.075, -.005, .42), hang=(.235, -.04, .385), top=(0, .015, .165), arm=.34, foot=.085, hand=.80, legs=[.092, .094, .076, .066, .064], arms=[.078, .066, .055], knee=(.23, .16), head=.92)
    E = dict(x=.090, z=.250, r=(.052, .034, .056), out=.50, pupil=.023, brow=(.036, .010, .095), lids="#d98e70"); M = dict(z=.082, w=.052, r=.008, c="#8a332f"); HAIR = "#7a4526"; MOOD = dict(mouth="proud", lid=.27, brow=(.2, 0))

    def _torso(s, h):
        s.sleeve = cloth("#c9b48a", .12, 110.0, .9, .3); s.trouser = cloth("#5b5340", .2, 180.0); g = s.torso; S = Clay("#c9b48a"); S.add(ell((0, -.012, .50), (.170, .150, .150))); S.add(rbox((0, 0, .60), (.142, .105, .11), .09), k=.08); bd = ([-.3, -.3, .2], [.3, .3, .9]); S.tint(free(lambda P: np.abs((P[:, 2] / .072) % 1 - .5) * .072 - .017, *bd), "#2b3b55", .003, 1); S.mesh(cloth(None, .12, 110.0, .9, .3), h, g, "jumper")
        D = Clay("#5b5340"); D.add(both(free(lambda P: S.field(P) - .012, *bd), free(lambda P: P[:, 2] - .455, *bd)))
        D.mesh(cloth(None, .2, 180.0), h, g, "trousers"); C = Clay("#2b3b55"); C.add(K.ring((0, -.010, .700), .078, .022, (.10, 0, 0))); C.mesh(cloth(None, .12, 110.0, .9, .3), h, g, "collar"); Nk = Clay(s.SKIN); Nk.add(cap((0, -.01, .66), (0, -.02, .79), .056, .058)); Nk.mesh(s.skin, h, g, "neck")

    def _head(s, h):
        g = s.head; H = Clay(s.SKIN); H.add(rbox((0, 0, .235), (.215, .200, .232), .160, taper=.08)); s.ears(H, .222, .215, .058); H.near = 0; r = np.random.RandomState(2); F = [(sg * r.uniform(.06, .15), r.uniform(.150, .205)) for sg in (-1, 1) for _ in range(7)]
        for sg in (-1, 1): H.add(ell((sg * .125, -.135, .130), (.070, .064, .060)), k=.07); H.tint(free(lambda P, sg=sg: np.linalg.norm((P - [sg * .145, -.20, .145]) / [1, 2, .8], axis=1) - .030, *BIG), B.BLUSH, .09, .65)
        H.tint(free(lambda P: np.maximum(np.min([np.hypot(P[:, 0] - x, P[:, 2] - z) for x, z in F], 0) - .0045, P[:, 1]), *BIG), "#b8674a", .002, .8); s.H = H; H.mesh(s.skin, h, g, "head"); y = H.front(0, .18); N = Clay("#e88d70"); N.add(ell((0, y - .018, .178), (.040, .040, .036))); N.mesh(s.skin, h * .8, g, "nose")
        W = Clay(s.HAIR); lo = lambda P: np.interp(P[:, 1], [-.20, -.08, -.02, .05, .2], [.43, .36, .24, .15, .11]); W.add(both(free(lambda P: H.ops[0][1].f(P) - .018, *BIG), free(lambda P: lo(P) - P[:, 2], *BIG)))
        for sg in (-1, 1): W.cut(ell((sg * .235, .01, .215), (.10, .070, .090)), k=.01)
        for x, a in ((-.12, .3), (-.05, -.2), (.03, .25), (.10, -.3)): yy = H.front(x, .37); W.add(K.path([(x, yy + .01, .43), (x + a * .06, yy - .016, .385), (x + a * .12, yy - .010, .345)], [.030, .022, .006], .01), k=.012)
        W.bump(lambda P: .003 * np.sin(np.arctan2(P[:, 0], P[:, 1] - .02) * 50)); W.mesh(B.vinyl(None, .6, .05), h, g, "hair"); flat_cap(g, h, .80, .012)


# ================================================================ newt
class Newt:
    """Great crested newt, 0.47 m tall with its comb, sits or stands like a person and means it. Bow tie always on.
    pose(at=(x, y), z=height of what it sits or stands on, yaw=, lean=, head=(turn, nod, tilt), arms="folded" | "spread" | "tie" | "hang" | "up", or hand_l / hand_r = (x, y, z) in the newt's own measure, sit=True)
    face(look=, lid=, mouth="flat" | "ahem"), tail: side the tail lies on (1 = its left)"""
    REST = dict(at=(0, 0), z=0.0, yaw=0, lean=0, head=(0, 0, 0), arms="folded", hand_l=None, hand_r=None, sit=True); FACE = dict(look=(0, 0), lid=.42, mouth="flat")
    BACK, SIDE, BELLY = "#2c3029", "#4a4f3c", "#e8741a"
    ARMS = {"folded": ((.010, -.093, .158), (-.010, -.098, .150)), "spread": ((.190, -.022, .262), (-.190, -.022, .262)), "tie": ((.012, -.092, .150), (-.030, -.088, .236)), "hang": ((.088, -.035, .110), (-.088, -.035, .110)), "up": ((.13, -.03, .36), (-.13, -.03, .36))}

    def __init__(s, size=1.15, tail=1, tie="#a01f24", h=.0026):
        h = h / B.QUAL["fine"]; s.p, s.f, s.size = dict(s.REST), dict(s.FACE), size; s.root = empty(); s.body, s.head = empty(parent=s.root), empty(parent=s.root); m = wet_skin(); r = np.random.RandomState(6)
        C = Clay(s.BACK); C.add(ell((0, .000, .118), (.078, .072, .092))); C.add(cap((0, -.004, .17), (0, -.004, .262), .058, .040), k=.05); s.torso = C; self_belly = lambda P: -(-P[:, 1] - .012 - .55 * np.abs(P[:, 0]) - .012 * np.sin(P[:, 2] * 70 + 2)); C.tint(free(self_belly, *BIG), s.BELLY, .008, 1); spots = [(r.uniform(-.055, .055), r.uniform(.045, .235), r.uniform(.006, .013)) for _ in range(26)]
        C.tint(free(lambda P: np.maximum(np.min([np.hypot((P[:, 0] - x) * 1.2, P[:, 2] - z) - q for x, z, q in spots], 0) + .003 * np.sin(P[:, 0] * 300) * np.sin(P[:, 2] * 270), P[:, 1]), *BIG), "#1f1d18", .003, .95); dots = unit3(r.normal(size=(420, 3))) * [.079, .073, .10] + [0, 0, .13]; dots = dots[(dots[:, 1] > -np.abs(dots[:, 0]) * .55 - .005)]
        near = lambda P, D, q: np.min([np.linalg.norm(P - d, axis=1) for d in D], 0) - q
        C.tint(free(lambda P: near(P, dots[:120], .0035), *BIG), "#b9bba4", .002, .85); s._tail(m, tail, h, C); C.mesh(m, h, s.body, "newt"); s._crest(m, tail)
        # head: flat, broad, mouth from ear to ear
        H = Clay(s.BACK); H.add(ell((0, .000, .043), (.060, .060, .042))); H.add(ell((0, -.052, .033), (.056, .062, .030)), k=.03); H.add(cap((0, .0, -.02), (0, .0, .02), .040, .046), k=.03); H.near = 0
        for sg in (-1, 1): H.add(ell((sg * .044, -.040, .060), (.020, .024, .019)), k=.014)
        H.tint(free(lambda P: np.maximum(P[:, 2] - .026 + .010 * np.sin(np.abs(P[:, 0]) * 60), P[:, 1] + .0), *BIG), s.BELLY, .006, .95); jd = [(r.uniform(-.06, .06), r.uniform(-.02, .020), r.uniform(.003, .006)) for _ in range(20)]; H.tint(free(lambda P: np.maximum(np.min([np.hypot(P[:, 0] - x, P[:, 2] - z) - q for x, z, q in jd], 0), P[:, 1]), *BIG), "#1f1d18", .002, .9)
        hd = unit3(r.normal(size=(200, 3))) * [.068, .075, .046] + [0, -.02, .045]; hd = hd[hd[:, 2] > .035]; H.tint(free(lambda P: near(P, hd[:46], .0028), *BIG), "#b9bba4", .0018, .85)
        for sg in (-1, 1): H.cut(ell((sg * .015, H.front(sg * .015, .044), .044), (.0035, .006, .003)), "#0c0c0a", k=.002)
        s.H = Clay(s.BACK); s.H.ops = list(H.ops)
        for y, z, L in ((-.026, .076, .030), (-.004, .080, .043), (.020, .074, .046), (.042, .060, .038)): u = unit(V(0, .55 + y * 9, 1)); a = V(0, y, z); H.add(K.path([a, a + u * L * .5, a + u * L], [.0100, .0070, .0012], .003), k=.006); H.tint(ell(a + u * L, (.012, .012, .024)), "#7c7440", .012, .9)   # comb
        H.mesh(m, h * .85, s.head, "newt head"); s.eyes, s.pupils, s.lids = [], [], []; gold = eye_gold(); bl = K.mat("#050505", .10, coat=.6); lm = wet_skin()
        for sg in (-1, 1): e = empty((sg * .0475, -.0525, .0635), (0, 0, sg * .50), s.head); K.ball((.0165, .0125, .0165), gold, parent=e, n=40); s.eyes.append(e); s.pupils.append(K.ball(1, bl, parent=e, n=24)); e.scale = (1.14,) * 3; c = empty(parent=e); c.scale = (.0180, .0142, .0180); s.lids.append(paint(half_shell(lm, c, t=.08), "#3b4035")); K.ball(.0020, B.glow_mat("#ffffff", 1.6), (sg * -.0032 + .003, -.0128, .0035), parent=e, n=10)
        s._mouths = {}; T = Clay(tie); t = h * .8
        for sg in (-1, 1): T.add(rbox((sg * .030, -.004, 0), (.024, .010, .021), .007, (0, 0, sg * .15)), k=.004); T.cut(cap((sg * .060, -.02, 0), (sg * .044, .02, 0), .004), k=.012)
        T.bump(lambda P: .0012 * np.sin(np.arctan2(P[:, 2], np.abs(P[:, 0])) * 22)); T.add(rbox((0, -.008, 0), (.009, .010, .011), .005), "#7a1519", k=.002); s.tie = empty((0, -.050, .247), (-.10, 0, 0), s.body); T.mesh(cloth(None, .08, 400.0, .55, .3), t, s.tie, "bow tie")
        s.arms, s.legs, s.hands, s.feet, s.balls = {}, {}, {}, {}, {}
        for q, sg in (("l", 1), ("r", -1)): s.arms[q] = B.Tube(m, s.root, n=20, seg=16); s.balls[q] = paint(K.ball(.0188, m, parent=s.root, n=20), s.BACK); s.balls[q + "h"] = paint(K.ball(.0295, m, parent=s.root, n=20), s.BACK); s.legs[q] = B.Tube(m, s.root, n=20, seg=18); s.hands[q] = s._paw(sg, 4, h, m); s.feet[q] = s._paw(sg, 5, h, m, 1.35); [paint(o.o, s.BACK) for o in (s.arms[q], s.legs[q])]
        s.face(); s.pose()

    def _paw(s, sg, n, h, m, k=1.0):   # thin fingers with yellow tips, fingers along +y, palm to -z
        c = Clay(s.BACK); c.add(ell((0, .008 * k, 0), (.0135 * k, .015 * k, .0085 * k)))
        for i in range(n): a = lerp(-.75, .75, i / (n - 1)); L = (.030 if i in (0, n - 1) else .036) * k; d = V(math.sin(a), math.cos(a), 0); p1 = V(0, .010 * k, 0) + d * L; c.add(K.path([(0, .008 * k, 0), V(0, .010 * k, .002) + d * L * .6, p1], [.0062 * k, .0052 * k, .0058 * k], .003), k=.004); c.tint(ell(p1, (.010 * k,) * 3), "#d9a531", .004, .9)
        return c.mesh(m, h * .7, s.root, "paw")

    def _tail(s, m, side, h, C):
        s.tp = np.array([(0, .045, .060), (side * .045, .100, .035), (side * .135, .095, .026), (side * .190, .055, .040), (side * .212, .015, .100), (side * .188, .000, .170)]); T = K.path(bez(s.tp, 14), np.interp(np.linspace(0, 1, 14), [0, .3, 1], [.040, .026, .006]), .004); C.add(T, k=.03)

    def _crest(s, m, side):   # jagged comb along the back, then a smooth fin round the tail
        def fin(P, up, ht, c0, c1, name, th=.0032, parent=None, sway=0.0):   # sway: the tips lean left and right in turn, so the comb also shows from the front
            n = len(P); up = unit3(up); P = np.asarray(P, float); Tn = unit3(np.gradient(P, axis=0)); sd = np.cross(Tn, up); v, c = [], []
            for j, t in enumerate((-.25, .35, .75, 1.0)):
                for q in (-1, 1): v.append(P + up * (ht * max(t, 0) + min(t, 0) * .02)[:, None] + sd * (q * th * (1 - .75 * max(t, 0)) + (np.zeros(n) + sway) * max(t, 0) ** 2)[:, None]); c.append(np.tile(V(col(c0)) * (1 - max(t, 0)) + V(col(c1)) * max(t, 0), (n, 1)))
            v, c = np.concatenate(v), np.concatenate(c); f = []; I = np.arange(n - 1)
            for j in range(3): a, b = 2 * j * n, 2 * (j + 1) * n; f += [np.stack([a + I, a + I + 1, b + I + 1, b + I], 1), np.stack([a + n + I + 1, a + n + I, b + n + I, b + n + I + 1], 1)]
            a = 6 * n; f.append(np.stack([a + I, a + I + 1, a + n + I + 1, a + n + I], 1)); return mesh(name, v, np.concatenate(f).astype(np.int32), m, c, parent or s.body)
        saw = lambda u, n: np.interp((u * n) % 1, [0, .5, 1], [.55, 1.0, .55]); u0 = np.linspace(0, 1, 200); z = np.linspace(.262, .085, 200); yy = np.full(200, .4)
        for _ in range(70): yy = yy - clip(s.torso.field(np.stack([0 * z, yy, z], 1)), -.05, .2) * .8
        fin(np.stack([0 * z, yy - .003, z], 1), np.stack([0 * z, 0 * z + 1, .35 + 0 * z], 1), .060 * saw(u0, 8) * np.interp(u0, [0, .10, .5, .88, 1], [.6, .9, 1.1, .8, .25]), s.BACK, "#66613c", "crest", sway=.014 * np.sin(u0 * 8 * PI))
        T = bez(s.tp, 30); n = len(T); u = np.linspace(0, 1, n); ht = .034 * np.interp(u, [0, .15, .45, .9, 1], [.1, .55, 1, .7, .15]) * (1 + .10 * np.sin(u * 60)); fin(T, np.tile(Z3, (n, 1)), ht + .010, s.BACK, "#59604a", "tail fin"); T2 = T - [0, 0, .004]; band = T + np.array([0, 0, .002]); rr = np.interp(u, [0, .3, 1], [.040, .026, .006]); tn = unit3(np.gradient(T, axis=0)); sd = np.cross(tn, Z3)
        for q in (-1, 1): i = slice(int(n * .28), int(n * .92)); tubes([(band[i] + sd[i] * (q * rr[i] * .93)[:, None], rr[i] * .30, "#9fb4bd")], m, 8, s.body)   # the silver stripe

    def _make_mouth(s, kind):
        H = s.H; m = B.vinyl(None, .4, .2)
        if kind == "ahem": bd = ([-.1, -.2, -.05], [.1, 0, .1]); A = Clay("#2a0c0a"); A.add(both(free(lambda P: H.field(P) - .0025, *bd), free(lambda P: (np.sqrt((P[:, 0] / .019) ** 2 + ((P[:, 2] - .024) / .011) ** 2) - 1) * .011, *bd))); return [A.mesh(m, .0016, s.head, "mouth")]
        xs = np.linspace(-.050, .050, 21); z = .0255 - .0125 * (np.abs(xs) / .050) ** 2.6; y = np.asarray(H.front(xs, z)); return [tubes([(np.stack([xs, y + .0006, z], 1), np.r_[.0012, np.full(19, .0024), .0012], "#14110d")], m, 8, s.head)]

    def face(s, **kw):
        f = s.f; bad = set(kw) - set(f); assert not bad, bad; f.update(kw); lx, lz = f["look"]
        for i, sg in enumerate((-1, 1)): a = sg * -.42 + lx * .55; b = lz * .5; d = V(math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)); s.pupils[i].location = d * [.0165, .0125, .0165] * .985; s.pupils[i].scale = (.0078, .0020, .0082); s.pupils[i].rotation_euler = (b * -1, 0, a); s.lids[i].rotation_euler = (-math.asin(clip(lerp(1.0, -.55, f["lid"]), -1, 1)), 0, 0)
        if f["mouth"] not in s._mouths: s._mouths[f["mouth"]] = s._make_mouth(f["mouth"])
        for k, obs in s._mouths.items():
            for o in obs: o.hide_render = o.hide_viewport = k != f["mouth"]
        return s

    def pose(s, **kw):
        p = s.p; bad = set(kw) - set(p); assert not bad, bad; p.update(kw); s.root.scale = (s.size,) * 3; s.root.location = (*p["at"], p["z"]); s.root.rotation_euler = (0, 0, math.radians(p["yaw"])); up = 0.0 if p["sit"] else .052; R = turn(0, p["lean"], 0); base = V(0, 0, up); T = lambda q: base + R @ V(q); put = Person._put; put(s, s.body, R, base); put(s, s.head, turn(*p["head"]), T((0, -.004, .292))); A = s.ARMS[p["arms"]]
        for i, (q, sg) in enumerate((("l", 1), ("r", -1))):
            h = V(p["hand_" + q] or T(A[i])); sh = T((sg * .050, -.012, .226)); d = h - sh; L = .150; dist = np.linalg.norm(d); hint = V(sg * .6, .35, -.8); hint = unit(hint - unit(d) * (hint @ unit(d))); el = (sh + h) / 2 + hint * math.sqrt(max(0, (L / 2) ** 2 - (dist / 2) ** 2)); s.arms[q].set([sh, el, h], [.019, .0145, .0105], (0, .3, 1)); put(s, s.balls[q], np.eye(3), sh, .0188)
            if p["arms"] == "folded" and not p["hand_" + q]: F = frame_(palm=(0, 1, .1), finger=(-sg, -.10, .22))
            elif p["arms"] in ("spread", "up") and not p["hand_" + q]: F = frame_(palm=(0, -1, 0), finger=(sg * .55, 0, 1))
            elif p["arms"] == "tie" and q == "r": F = frame_(palm=(0, 1, .2), finger=(.8, 0, .5))
            else: F = frame_(palm=(-sg * .4, 1, 0) if h[1] < -.05 else (-sg, 0, 0), finger=unit(h - el) * [1, .4, 1] + [0, -.15, 0])
            put(s, s.hands[q], F, h); a = T((sg * .048, -.008, .060)); f = V(sg * .068, -.125, .016) if p["sit"] else V(sg * .060, -.030, .010); kn = V(sg * .098, -.075, .070) if p["sit"] else V(sg * .088, -.050, .058); s.legs[q].set([a, kn, f], [.030, .022, .0125], (0, 0, 1)); put(s, s.balls[q + "h"], np.eye(3), a, .0295); put(s, s.feet[q], frame_(palm=(0, .25, -1) if not p["sit"] else (0, -.75, -.65), finger=(sg * .45, -1, 0) if not p["sit"] else (sg * .35, -.6, .8)), f)
        bpy.context.view_layer.update(); return s


@B.memo
def eye_gold():
    N = Nodes("gold eye"); v = B.attr(N, "rest"); return N.done(N.n("BsdfPrincipled", {"Base Color": B.tint(N, B.rgb("#d99a1c"), B.noise(N, v, 330, 3), .6, 1.35), "Roughness": .14, "Coat Weight": .8, "Emission Color": B.rgb("#c98a18"), "Emission Strength": .10}))


# ================================================================ bat and moth
class Bat:
    """Bat asleep: hangs from its feet at the origin, wrapped in its wings, 0.35 m long (size 1.5; far too big, so that a phone shows it). face(eye=0 shut to 1 wide open), one eye only.
    hang(farmer) hangs it from the peak of his cap, so it follows his head."""
    def __init__(s, size=1.5, h=.0026):
        h = h / B.QUAL["fine"]; s.root = empty(); s.root.scale = (size,) * 3; g = s.g = empty(parent=s.root); bv = B.vinyl(None, .5, .1); bone = lambda P, a: np.maximum(0, 1 - np.abs(np.arctan2(P[:, 0], -P[:, 1]) - a) * 7)
        F = Clay("#96683f"); F.add(ell((0, .002, -.085), (.032, .028, .070))); F.mesh(fur(None), h, g, "body")
        for sg in (-1, 1):   # two wings folded round the body like a coat, the thumb claw sticks out at the shoulder
            W = Clay("#573a30"); W.add(ell((sg * .010, .0015 * sg, -.078), (.043, .037, .070), (0, sg * .10, 0))); W.add(cap((sg * .006, 0, -.030), (sg * .004, 0, .0), .018, .005), k=.02); W.add(K.path([(sg * .020, -.012, -.105), (sg * .052, -.010, -.150), (sg * .058, -.010, -.163)], [.018, .011, .007], .008), k=.018); W.cut(ell((0, -.045, -.150), (.021 if sg > 0 else .030, .05, .050), (0, 0, 0)), "#241714", k=.004); W.cut(free(lambda P, sg=sg: sg * P[:, 0] + (.012 if sg > 0 else .003), [-.1] * 3, [.1, .1, .1]), k=.003)
            W.bump(lambda P: .0030 * sum(bone(P, a * sg) for a in (.35, .95, 1.6, 2.4)) * clip((-.010 - P[:, 2]) / .03, 0, 1)); W.mesh(leather(), h, g, "wing"); K.tubes([(np.array([(sg * .058, -.010, -.162), (sg * .064, -.014, -.172), (sg * .062, -.018, -.181)]), np.array([.0042, .0032, .0008]), "#d8c7a4")], bv, 8, g)
        H = Clay("#96683f"); H.add(ell((0, -.004, -.176), (.030, .029, .027))); H.add(ell((0, -.032, -.171), (.0155, .015, .012)), "#4a3226", k=.012); H.add(ell((0, .0, -.152), (.033, .030, .020)), "#bd8d58", k=.012); H.tint(ell((0, -.046, -.174), (.010, .010, .006)), "#1a100e", .003, 1); H.mesh(fur(None), h * .8, g, "bat head")
        for sg in (-1, 1):
            E = Clay("#4a3029"); d = V(sg * .56, 0, -.83); a = V(sg * .019, .0, -.190); E.add(K.path([a, a + d * .030, a + d * .066], [.0175, .0150, .0020], .004)); E.cut(K.path([a + V(0, -.014, 0) + d * .004, a + V(0, -.013, 0) + d * .030, a + V(0, -.006, 0) + d * .056], [.0125, .0105, .0015], .004), "#a8695a", k=.003); E.mesh(B.vinyl(None, .6, .05), h * .7, g, "ear")
            K.tubes([([(sg * .010, 0, .004), (sg * .010, -.004, -.018)], .0038, "#2a1c18"), *[([(sg * .010 + k * .005, -.006, .006), (sg * .010 + k * .005, -.010, .000)], .0022, "#2a1c18") for k in (-1, 0, 1)]], bv, 7, g)
        gl = K.mat("#f2c41c", .12, coat=.8, emit=.35); bl = K.mat("#050505", .1, coat=.6); fm = fur(None); s.lid = []
        for sg in (-1, 1): e = empty((sg * .0150, -.0265, -.184), (0, 0, sg * .45), g); K.ball((.0092, .006, .0092), gl, parent=e, n=24); K.ball((.0038, .0016, .0042), bl, (0, -.0056, 0), parent=e, n=14); c = empty(parent=e); c.scale = (.0104, .0074, -.0104); s.lid.append(paint(half_shell(fm, c, t=.12, n=24), "#96683f")); K.tubes([(np.array([(.0085 * math.sin(a), -.0076 * math.cos(a) - .0002, .003) for a in np.linspace(-1.2, 1.2, 9)]), .0011, "#1a100c")], B.vinyl(None, .5), 6, e) if sg < 0 else None
        s.face()
    def face(s, eye=0.0): s.lid[0].rotation_euler = (-math.asin(-.55), 0, 0); s.lid[1].rotation_euler = (-math.asin(clip(lerp(-.62, 1.0, eye), -1, 1)), 0, 0); return s
    def place(s, loc, yaw=0, swing=0): s.root.parent = None; s.root.location = loc; s.root.rotation_euler = (math.radians(swing), 0, math.radians(yaw)); return s
    def hang(s, who, at=(.0, -.384, .494), yaw=0, swing=0): s.root.parent = who.head; s.root.location = at; s.root.rotation_euler = (math.radians(swing), 0, math.radians(yaw)); bpy.context.view_layer.update(); return s


@B.memo
def leather():
    N = Nodes("leather"); v = B.attr(N, "rest"); a = B.noise(N, v, 60, 5); return N.done(N.n("BsdfPrincipled", {"Base Color": B.tint(N, B.attr(N, "Col", "Color"), a, .6, 1.5), "Roughness": .48, "Subsurface Weight": .05, "Normal": B.bump(N, a, .5, .003)}))


class Moth:
    """House moth with a spotted wing, 0.13 m across so that a phone shows it. pose(loc, e, flap=-60 to 80 degrees)."""
    def __init__(s, size=1.0, c=("#a98d63", "#d9c49a", "#5b4329")):
        s.root = empty(); s.root.scale = (size,) * 3; m = fur(None); C = Clay("#8d7048"); C.add(cap((0, -.012, 0), (0, .030, -.002), .0085, .0045)); C.add(ell((0, -.018, .001), (.0095, .009, .009)), "#cdb78c", k=.004); C.mesh(m, .0011 / B.QUAL["fine"], s.root, "moth"); bl = K.mat("#0a0806", .15, coat=.6); [K.ball(.0035, bl, (sg * .0062, -.024, .0028), parent=s.root, n=12) for sg in (-1, 1)]; s.wings = []
        K.tubes([(bez(np.array([(sg * .003, -.024, .005), (sg * .012, -.040, .012), (sg * .024, -.046, .012)]), 8), np.linspace(.0010, .0005, 8), "#4a3826") for sg in (-1, 1)], m, 6, s.root)
        for sg in (-1, 1):
            w = empty((sg * .006, 0, .003), parent=s.root); s.wings.append((w, sg))
            for out, back in (([(0, -.014), (.030, -.034), (.062, -.036), (.066, -.022), (.052, .004), (.024, .010), (0, .006)], 0), ([(0, -.004), (.026, .002), (.046, .016), (.044, .036), (.026, .044), (.008, .030), (0, .012)], -.0012)):
                P = bez(np.array(out + out[:1], float), 60); ctr = P.mean(0); ring = np.linspace(0, 1, 9); v, k = [], []
                for t in ring:
                    q = ctr + (P - ctr) * t; v.append(np.c_[q[:, 0] * sg, q[:, 1], np.full(len(q), back) + .003 * np.sin(q[:, 0] * 40)]); d = np.hypot(*(q - ctr * [1.15, 1]).T); a = V(col(c[0])) * np.ones((len(q), 1)); a = np.where((d < .0085)[:, None], V(col(c[2])), a); a = np.where((d < .0045)[:, None], V(col("#e9d7a5")), a); a = np.where(((t > .70) & (t < .82)), V(col(c[1])), a); a = np.where(t > .95, V(col(c[2])), a); k.append(a)
                n = len(P); I = np.arange(n - 1); f = np.concatenate([np.stack([j * n + I, j * n + I + 1, (j + 1) * n + I + 1, (j + 1) * n + I], 1) for j in range(8)]); mesh("wing", np.concatenate(v), f.astype(np.int32), m, np.concatenate(k), w)
        s.pose()
    def pose(s, loc=(0, 0, 0), e=(0, 0, 0), flap=25): s.root.location, s.root.rotation_euler = loc, e; [setattr(w, "rotation_euler", (0, -sg * math.radians(flap), 0)) for w, sg in s.wings]; return s


# ================================================================ things to hold
def sandwich(parent=None, bite=True):
    """Half a white sandwich, cut corner to corner, 0.24 m long, long edge down, facing -y. Returns (sandwich, tomato slice that can slide out: move .location)."""
    g = empty(parent=parent); L, H = .125, .110; tri = lambda P, k=0.0: np.maximum(-P[:, 2] - k, (np.abs(P[:, 0]) * H + P[:, 2] * L - L * H) / math.hypot(L, H) - k); bites = [ell((-.026 - .017 * i, 0, .092 - .0165 * i), (.0185, .2, .021)) for i in range(3)] if bite else []; bd = ([-.2, -.1, -.05], [.2, .1, .16])
    for sg in (-1, 1):
        C = Clay("#ead9b4"); C.add(free(lambda P: np.maximum(tri(P) + .010, np.abs(P[:, 1] - sg * .030) - .006) - .010, *bd)); C.tint(free(lambda P: -np.maximum(tri(P, -.006), -9), *bd), "#a9682e", .005, 1); [C.cut(b, "#f2e6c8", k=.003) for b in bites]; C.mesh(crumb(), .003, g, "bread")
    r = np.random.RandomState(5); F = Clay("#6f9a35"); F.add(free(lambda P: np.maximum(tri(P, .012 + .008 * np.sin(P[:, 0] * 95) * np.cos(P[:, 2] * 80)), np.abs(P[:, 1] - .011 - .004 * np.sin(P[:, 0] * 80 + P[:, 2] * 60)) - .0032), *bd)); [F.cut(b, k=.002) for b in bites]; F.mesh(B.vinyl(None, .4, .2), .0028, g, "lettuce")
    M = Clay("#d98f86"); M.add(free(lambda P: np.maximum(tri(P, .004), np.abs(P[:, 1] + .001) - .004) - .002, *bd)); [M.cut(b, k=.002) for b in bites]; M.mesh(B.vinyl(None, .45, .15), .0028, g, "ham"); Q = Clay("#e9b83a"); Q.add(free(lambda P: np.maximum(tri(P, .006), np.abs(P[:, 1] - .003) - .0022) - .0012, *bd)); [Q.cut(b, k=.002) for b in bites]; Q.mesh(B.vinyl(None, .4, .1), .0025, g, "cheese")
    t = empty((.030, -.0135, .012), parent=g)
    for x in (-.055, .078): tomato(empty((x, -.0135, .016), (0, x * 9, 0), g))
    return g, tomato(t)


def tomato(t):
    T = Clay("#c22a1a"); T.add(free(lambda P: np.maximum(np.hypot(P[:, 0], P[:, 2]) - .036, np.abs(P[:, 1]) - .003) - .002, [-.05] * 3, [.05] * 3)); T.tint(free(lambda P: np.maximum(np.abs(np.hypot(P[:, 0], P[:, 2]) - .019) - .009, .30 - np.abs(np.sin(np.arctan2(P[:, 2], P[:, 0]) * 2.5)) * .02 - .285), [-.05] * 3, [.05] * 3), "#e8792f", .003, .8); T.mesh(B.vinyl(None, .2, .6), .0022, t, "tomato"); return t


def notice(w=.30, h=.40, parent=None, lines=("ENFORCEMENT", "NOTICE"), curl=.03):
    """Council paper, the print looks to -y. No council name, no coat of arms."""
    g = empty(parent=parent); n = 14; u, v = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, n), indexing="ij"); bend = lambda x, z: curl * ((x / w) ** 2 * 2 - (np.maximum(0, -z / h - .2)) ** 2 * 3); P = np.stack([u * w, bend(u * w, v * h), v * h], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"); k = (i * n + j).ravel(); mesh("paper", P, np.stack([k, k + n, k + n + 1, k + 1], 1).astype(np.int32), cloth("#f1ece0", .05, 300.0, .75, 0), None, g)
    def bar(x0, x1, z0, z1, m): a = np.linspace(x0, x1, 16); q = np.concatenate([np.stack([a, bend(a, z) - .0012, 0 * a + z], 1) for z in (z0, z1)]); I = np.arange(15); mesh("ink", q, np.stack([I, I + 1, I + 17, I + 16], 1).astype(np.int32), m, None, g)
    red, ink = cloth("#a81e1e", .1, 300.0, .6, 0), K.mat("#2a2826", .6); bar(-w * .5, w * .5, h * .5, h * .19, red); f = lambda P_: P_[:, 1] * -1 + bend(P_[:, 0], P_[:, 2]); white = K.mat("#f7f3ea", .6)
    for s_, z, sz in ((lines[0], h * .415, w * .115), (lines[1], h * .275, w * .245)): lettering(s_, sz, white, f, (0, z), -1, g)
    r = np.random.RandomState(1)
    for i in range(7): z = h * (.10 - i * .062); bar(-w * .40, w * (.40 if i % 3 != 2 else r.uniform(-.05, .2)), z, z - h * .020, ink)
    e = empty((w * .24, -.004, -h * .385), (0, .25, 0), g); o = K.ring((0, 0, 0), .034, .0022, (PI / 2, 0, 0)); c = Clay("#a81e1e"); c.add(o); c.add(K.ring((0, 0, 0), .026, .0014, (PI / 2, 0, 0))); c.mesh(red, .0014, e, "stamp"); K.text("COUNCIL", .0125, red, (0, -.002, 0), parent=e); return g


# ================================================================ simple surroundings for the test pictures
def outside(turn_=-.35, hedge=True, flowers=30, cam=(0, -5), aim=(0, 0), holes=(), angle=26):
    B.sky(turn=turn_, sun=(-.88, -.34, .62), warm="#ffe0b0", power=6.4, fill=1.0); B.ground(); B.grass(cam, aim=math.atan2(aim[1] - cam[1], aim[0] - cam[0]), angle=angle, holes=holes, flowers=flowers); hedge and B.countryside()


def gate(w=2.6, y=0.0, h=1.18, x=0.0):   # white five-bar gate, paint worn off along the edges
    m = B.timber_mat("#b9b5a8", "#f4f1e8", 1.0, 0); m2 = B.timber_mat("#b9b5a8", "#f4f1e8", 1.0, 2); g = empty((x, y, float(B.ground_z(x, y))))
    for i, z in enumerate((.18, .42, .66, .90, h)): box((w, .035, .10 if i < 4 else .12), m, (0, 0, z), parent=g, bev=.008)
    for q in (-1, 1): box((.11, .05, h + .02), m2, (q * w / 2, .0, h / 2 + .10), parent=g, bev=.010); box((.17, .17, 1.62), m2, (q * (w / 2 + .18), 0, .80), parent=g, bev=.02)
    a = math.atan2(h - .18, w); box((math.hypot(w, h - .18) * .97, .03, .085), m, (0, .035, (h + .18) / 2), (0, -a, 0), g, .008); return g


# ================================================================ the pictures
def make_sheet():
    outside(cam=(.3, -7.4), aim=(.3, 0), flowers=30, angle=44, holes=((-6, 6, .4, 1.4),)); B.bale_wall(-4.5, 4.5, rows=2, y=.7, old=(.3, .8)); f = B.Farmer(); f.pose(at=(-1.32, -2.0), yaw=8); f.face(look=(.1, 0), mouth="flat", lid=.2, brow=(0, 0)); c = Council(); c.pose(at=(-.42, -1.95), yaw=4); sw, _ = sandwich(); hand_with_sandwich(c, sw, (-.60, -2.32, 1.34), "r")
    j = Judge(); j.pose(at=(.58, -1.9), yaw=-6); w = Wife(); w.pose(at=(1.52, -1.95), yaw=-10); b = Boy(); b.pose(at=(2.10, -2.15), yaw=-14); B.bale((-.72, -3.0, .19), (0, 0, .15), 1, size=(.8, .9, .9)); B.bale((.98, -3.0, .19), (0, 0, -.1), 2, size=(.8, .9, .9)); n = Newt(); n.pose(at=(-.72, -3.0), z=.41, yaw=6); n2 = Newt(); n2.pose(at=(.98, -3.0), z=.41, yaw=-6, arms="spread", sit=False); box((.09, .09, 1.92), B.timber_mat(), (2.72, -1.6, .96), bev=.01); box((.75, .08, .08), B.timber_mat(), (2.42, -1.6, 1.88), bev=.01); Bat().face(eye=.7).place((2.28, -1.6, 1.84), yaw=-15); Moth(1.9).pose((.12, -1.9, 2.22), (1.0, 0, .35), 10); B.camera((.36, -10.6, 1.40), (.36, -2, 1.13), 100); return dict(w=1920, h=1200)


def hand_with_sandwich(who, sw, at, q="r", e=(0, 0, 0), big=1.35):   # the sandwich stands in the palm with its face to where she looks; at = where the palm is
    sg = 1 if q == "l" else -1; k = who.size; who.pose(**{"hand_" + q: (at, (-sg * .35, -.35, .85), (-sg * .8, -.45, -.10)), "grip_" + q: "hold"}); return who.carry(q, sw, V(at) + [0, 0, .030 * k], (e[0], e[1], e[2] + math.radians(who.p["yaw"])), k * big)


def hand_with_notice(who, paper, at, q="r", e=(-.12, 0, 0), size=1.0):
    """She holds the paper up by its side edge. at = middle of the paper; it faces where she looks."""
    sg = 1 if q == "l" else -1; k = who.size * size; Y = turn(who.p["yaw"]); edge = V(at) + Y @ V(sg * .135 * k, .012 * k, -.07 * k); who.pose(**{"hand_" + q: (edge, Y @ V(0, -1, 0), Y @ V(-sg * .75, 0, .65)), "grip_" + q: "pinch"}); return who.carry(q, paper, at, (e[0], e[1], e[2] + math.radians(who.p["yaw"])), k)


def make_22():
    cam, aim = (.10, -2.6, 1.90), (0, .5, 1.68); outside(cam=cam[:2], aim=aim[:2], flowers=0); gate(); c = Council(); c.pose(at=(0, .55), yaw=2, head=(0, -5, 3), hand_l=((.30, -.02, 1.22), (0, .1, -1), (-.2, -1, 0)), grip_l="hold"); c.face(look=(.08, .80), lid=.0, wide=1.06, brow=(1.5, .25), mouth="open", pupil=.9); sw, t = sandwich(); hand_with_sandwich(c, sw, (-.13, .10, 1.515), "r", (-.15, -.10, .10)); t.location = (.010, -.060, -.125); t.rotation_euler = (.35, .5, 0); B.camera(cam, aim, 42, focus=c.head.matrix_world.translation, fstop=4.0); return {}


def make_25():
    cam, aim = (.25, -3.9, 1.25), (.05, .3, 2.5); import castle_props as R; R.court(table=False, chair=False, back=False, pews=False, beam=(-1.6, -1.2)); j = Judge(); j.pose(at=(0, .62), z=1.13, lean=34, look_at=(.25, -3.9, .9), head=(9, 3, 0), hand_l=((.42, .02, 2.19), (0, 0, -1), (-.35, -1, 0)), hand_r=((-.42, .02, 2.19), (0, 0, -1), (.35, -1, 0)), grip_l="flat", grip_r="flat"); j.face(lid=.50, brow=(-.9, -.6), look=(0, -.35)); B.camera(cam, aim, 50); return {}


def make_39():
    import castle_props as R; R.court(table=False, back=False, pews=False, beam=(-1.1, -1.2)); n = Newt(); n.pose(at=(-1.1, -1.06), z=1.004, yaw=4); B.camera((-.90, -3.2, 1.40), (-1.08, -1, 1.16), 54); return {}


def make_41():
    cam, at = (-.36, -2.1, 1.36), (.02, .1, .95); outside(cam=cam[:2], flowers=16); gate(3.2, 2.6); B.bale((0, .0, .30), (0, 0, .04), 1, size=(1.25, 1.25, 1.25)); n = Newt(); n.pose(at=(0, -.02), z=.585, yaw=180, arms="hang", sit=False, head=(0, -16, 0)); c = Council()
    c.pose(at=(.02, .98), yaw=0, lean=66, low=.27, head=(0, 6, 0), hand_l=((.40, .20, .59), (0, 0, -1), (-.2, -1, 0)), hand_r=((-.40, .20, .59), (0, 0, -1), (.2, -1, 0)), grip_l="flat", grip_r="flat"); c.face(lid=.26, brow=(1.2, 0), mouth="flat", look=(0, -.45)); B.camera(cam, at, 44, focus=(0, .1, 1.0), fstop=4.0); return {}


if __name__ == "__main__":
    import argparse, time
    a = argparse.ArgumentParser(); a.add_argument("--make", required=True); a.add_argument("--out", required=True); a.add_argument("--name"); a.add_argument("--scale", type=float, default=1); a.add_argument("--samples", type=int, default=32); a.add_argument("--noise", type=float, default=.05); a.add_argument("--draft", action="store_true"); a.add_argument("--threads", type=int, default=1); a.add_argument("--crop", type=lambda s: [float(k) for k in s.split(",")]); a = a.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.draft: B.QUAL.update(straw=.35, grass=.35, fine=.6)
    B.reset(); t = time.time(); kw = {**dict(w=540, h=960), **globals()["make_" + a.make]()}; print(f"built {time.time() - t:.0f}s", flush=True); B.render(out / f"{a.name or a.make}.png", samples=a.samples, scale=a.scale, noise_limit=a.noise, threads=a.threads, crop=a.crop, **kw)
