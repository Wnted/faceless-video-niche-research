"""Blender side of the bank story: materials, figures, props, sets, light. Runs inside bpy 5 (Cycles, CPU). Everything is modelled here or comes from assets/bank_story."""
import math, random
import bpy, numpy as np
from mathutils import Vector, Matrix
import bank_people as P

PI = math.pi; TEX = P.TEX; FONTS = P.A.parent / "fonts"
_m, _img = {}, {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _m.clear(); _img.clear(); _fonts.clear(); s = bpy.context.scene; s.render.engine = "CYCLES"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; return s

def coll(): return bpy.context.scene.collection
def link(o, parent=None):
    coll().objects.link(o)
    if parent: o.parent = parent
    return o
def img(p, data=False):
    k = (str(p), data)
    if k not in _img:
        _img[k] = bpy.data.images.load(str(p), check_existing=False)
        if data: _img[k].colorspace_settings.name = "Non-Color"
    return _img[k]

class N:   # small helper for node trees
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.t.nodes.clear(); s.m = m
    def __call__(s, kind, **k):
        n = s.t.nodes.new(kind)
        for a, v in k.items():
            if a.startswith("_"): setattr(n, a[1:], v)
            else:
                key = a.replace("__", " ")
                sock = n.inputs[int(key[1:])] if key[0] == "i" and key[1:].isdigit() else n.inputs[key]
                if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
                else: sock.default_value = v
        return n
    def out(s, sh): o = s.t.nodes.new("ShaderNodeOutputMaterial"); s.t.links.new(sh, o.inputs[0]); return s.m

def rgba(c): return (*c, 1) if len(c) == 3 else c
def hexc(h): h = h.lstrip("#"); f = lambda x: x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4; return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
def col(c): return hexc(c) if isinstance(c, str) else c

def mat(c, rough=.5, metal=0, coat=0, bump=0, scale=60, emit=0, var=0, sheen=0, trans=0):
    k = ("m", col(c), rough, metal, coat, bump, scale, emit, var, sheen, trans)
    if k in _m: return _m[k]
    c = col(c); n = N(bpy.data.materials.new("m")); kw = dict(Roughness=rough, Metallic=metal, Coat__Weight=coat, Sheen__Weight=sheen, Transmission__Weight=trans)
    base = rgba(c)
    if bump or var:
        co = n("ShaderNodeTexCoord").outputs["Object"]; no = n("ShaderNodeTexNoise", Vector=co, Scale=scale, Detail=6.0, Roughness=.6)
        if bump: kw["Normal"] = n("ShaderNodeBump", Height=no.outputs[0], Strength=bump, Distance=.01).outputs[0]
        if var: n2 = n("ShaderNodeTexNoise", Vector=co, Scale=scale * .12, Detail=5.0); r = n("ShaderNodeValToRGB", Fac=n2.outputs[0]); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7; r.color_ramp.elements[0].color = rgba([x * (1 - var) for x in c]); r.color_ramp.elements[1].color = rgba([min(1, x * (1 + var)) for x in c]); base = r.outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base__Color=base, **kw)
    if emit: b.inputs["Emission Color"].default_value = rgba(c); b.inputs["Emission Strength"].default_value = emit
    _m[k] = n.out(b.outputs[0]); return _m[k]

def emis(c, s=1.0):
    k = ("e", col(c), s)
    if k not in _m: n = N(bpy.data.materials.new("e")); _m[k] = n.out(n("ShaderNodeEmission", Color=rgba(col(c)), Strength=s).outputs[0])
    return _m[k]

def wood(c="#4a2c18", rough=.4, scale=1.0):
    k = ("w", col(c), rough, scale)
    if k in _m: return _m[k]
    c = col(c); n = N(bpy.data.materials.new("wood")); co = n("ShaderNodeTexCoord").outputs["Object"]; mp = n("ShaderNodeMapping", Vector=co); mp.inputs["Scale"].default_value = (1.5 * scale, 14 * scale, 14 * scale)
    a = n("ShaderNodeTexNoise", Vector=mp.outputs[0], Scale=3.0, Detail=8.0, Roughness=.65, Distortion=.6); r = n("ShaderNodeValToRGB", Fac=a.outputs[0]); e = r.color_ramp.elements; e[0].position, e[1].position = .32, .72; e[0].color = rgba([x * .45 for x in c]); e[1].color = rgba([x * 1.35 for x in c])
    b = n("ShaderNodeBsdfPrincipled", Base__Color=r.outputs[0], Roughness=rough, Normal=n("ShaderNodeBump", Height=a.outputs[0], Strength=.15, Distance=.004).outputs[0], Coat__Weight=.15); _m[k] = n.out(b.outputs[0]); return _m[k]

def texmat(name, diffuse, normal=None, rough=.6, alpha=False, tint=(1, 1, 1), sat=1.0, val=1.0, bump=0, scale=400, sss=0, spec=.5, coat=0, aniso=0, gray=None, sheen=0, hue=None):
    k = ("t", name, diffuse, tint, sat, val, gray, hue)
    if k in _m: return _m[k]
    n = N(bpy.data.materials.new(name)); t = n("ShaderNodeTexImage", _image=img(TEX / diffuse), _interpolation="Cubic"); c = n("ShaderNodeHueSaturation", Color=t.outputs[0], Saturation=sat, Value=val).outputs[0]
    if gray is not None:   # colour the hair: take the light and dark of the texture and one colour
        bw = n("ShaderNodeRGBToBW", Color=t.outputs[0]).outputs[0]; r = n("ShaderNodeValToRGB", Fac=bw); e = r.color_ramp.elements; e[0].color = rgba([x * .15 for x in col(gray)]); e[1].color = rgba([min(1, x * 2.2) for x in col(gray)]); e[1].position = .55; c = r.outputs[0]
    mx = n("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY"); mx.inputs["Factor"].default_value = 1; n.t.links.new(c, mx.inputs[6]); mx.inputs[7].default_value = rgba(col(tint)); c = mx.outputs[2]
    kw = {}
    if normal or bump:
        nn = None
        if normal: nn = n("ShaderNodeNormalMap", Color=n("ShaderNodeTexImage", _image=img(TEX / normal, True)).outputs[0], Strength=1.0).outputs[0]
        if bump: no = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["UV"], Scale=scale, Detail=4.0); bb = n("ShaderNodeBump", Height=no.outputs[0], Strength=bump, Distance=.002); nn and n.t.links.new(nn, bb.inputs["Normal"]); nn = bb.outputs[0]
        kw["Normal"] = nn
    b = n("ShaderNodeBsdfPrincipled", Base__Color=c, Roughness=rough, Specular__IOR__Level=spec, Coat__Weight=coat, Sheen__Weight=sheen, **kw)
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.8, .42, .30); b.inputs["Subsurface Scale"].default_value = .0045
    if aniso: b.inputs["Anisotropic"].default_value = aniso
    sh = b.outputs[0]
    if alpha: a = n("ShaderNodeMath", _operation="GREATER_THAN" if alpha == "cut" else "MULTIPLY"); n.t.links.new(t.outputs[1], a.inputs[0]); a.inputs[1].default_value = .35 if alpha == "cut" else 1; n.t.links.new(a.outputs[0], b.inputs["Alpha"])
    _m[k] = n.out(sh); return _m[k]


# ------------------------------------------------------------ meshes
def mesh(name, v, f, m=None, uv=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = [list(dict.fromkeys(x)) for x in np.asarray(f).tolist()] if isinstance(f, np.ndarray) else f
    me.from_pydata(v.tolist(), [], f)
    if uv is not None:
        l = me.uv_layers.new(); flat = []
        for q, u in zip(f, uv): flat += u[:len(q)].tolist() if hasattr(u, "tolist") else u
        l.data.foreach_set("uv", np.asarray(flat, np.float32).ravel())
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if m: me.materials.append(m)
    me.update(); return link(bpy.data.objects.new(name, me), parent)

def bevel(o, w=.004, seg=2): b = o.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method = w, seg, "ANGLE"; return o
def box(sx, sy, sz, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bev=.004):
    x, y, z = sx / 2, sy / 2, sz / 2; o = mesh("box", [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, smooth=False, parent=parent); o.location, o.rotation_euler = loc, rot
    return bevel(o, min(bev, x * .6, y * .6, z * .6)) if bev else o
def cyl(r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, n=40, r2=None, bev=.002, smooth=True):
    r2 = r if r2 is None else r2; v = [(r * math.cos(PI * 2 * i / n), r * math.sin(PI * 2 * i / n), -h / 2) for i in range(n)] + [(r2 * math.cos(PI * 2 * i / n), r2 * math.sin(PI * 2 * i / n), h / 2) for i in range(n)]; f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    o = mesh("cyl", v, f, m, parent=parent); o.location, o.rotation_euler = loc, rot; o.data.polygons[-1].use_smooth = o.data.polygons[-2].use_smooth = False
    return bevel(o, bev) if bev else o
def lathe(prof, m, loc=(0, 0, 0), parent=None, n=48):
    v = [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for r, z in prof for i in range(n)]; f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]; o = mesh("lathe", v, f, m, parent=parent); o.location = loc; return o
def tube(pts, r, m, parent=None, res=3):
    c = bpy.data.curves.new("t", "CURVE"); c.dimensions = "3D"; c.bevel_depth, c.bevel_resolution = r, res; s = c.splines.new("POLY"); s.points.add(len(pts) - 1); [setattr(p, "co", (*q, 1)) for p, q in zip(s.points, pts)]; c.materials.append(m); return link(bpy.data.objects.new("t", c), parent)
def empty(loc=(0, 0, 0), rot=(0, 0, 0), parent=None): o = link(bpy.data.objects.new("e", None), parent); o.location, o.rotation_euler = loc, rot; return o
_fonts = {}
def font(n):
    if n not in _fonts: _fonts[n] = bpy.data.fonts.load(str(FONTS / n))
    return _fonts[n]
def text(s, size, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, f="Inter-Bold.otf", ext=0, align="CENTER", space=1.0, width=0):
    c = bpy.data.curves.new("txt", "FONT"); c.body, c.size, c.extrude, c.align_x, c.align_y, c.space_line = s, size, ext, align, "CENTER", space; c.font = font(f); c.materials.append(m)
    if width: c.text_boxes[0].width = width
    o = link(bpy.data.objects.new("txt", c), parent); o.location, o.rotation_euler = loc, rot; return o
def sheet(w, h, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, curl=0.0, n=14, uv=True):
    """A sheet of paper in the plane x, y, with a soft curl."""
    v = [((i / n - .5) * w, (j / n - .5) * h, curl * ((i / n - .5) ** 2 * 1.2 + (j / n) ** 3 * .6 + .15 * math.sin(i * .9) * (j / n)) * w) for j in range(n + 1) for i in range(n + 1)]; f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    o = mesh("sheet", v, f, m, uv=[[(a % (n + 1) / n, a // (n + 1) / n) for a in q] for q in f], parent=parent); o.location, o.rotation_euler = loc, rot; s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .0004; return o


# ------------------------------------------------------------ people
HAIR = {"man": "#2a1a10", "clerk": "#5b4334", "lawyer": "#6d6660", "junior": "#7a4a22", "judge": "#a9a6a2"}
LOOK = {"man": {"male_casualsuit06": dict(tint="#5f6a58"), "male_casualsuit05": dict(sat=.7, val=1.15)}, "clerk": {"female_elegantsuit01": dict(sat=.7, val=1.0)}, "lawyer": {"male_elegantsuit01": dict(tint="#a9b4d0", val=1.6)}, "junior": {"male_elegantsuit01": dict(tint="#c8c4bc", val=2.2)}, "judge": {"male_elegantsuit01": dict(val=.6)}}

class Figure:
    """A person in the scene. pose(...) writes the points of this frame."""
    def __init__(s, name, dress="", loc=(0, 0, 0), turn=0, hidden=()):
        s.p = P.Person(name, dress); s.root = empty(loc, (0, 0, math.radians(turn))); s.obs = {}; tex = P.META["tex"]; V = s.p.verts()
        skin = texmat("skin", f"skin_{name}.png", rough=.46, sss=1, bump=.12, scale=900, sat=1.05, val=.92 if name != "judge" else .95, spec=.4)
        s.obs["body"] = mesh("body", V["body"], s.p.f, skin, s.p.uv, parent=s.root)
        for part in s.p.parts:
            if part in hidden: continue
            t = tex.get(part, {}); d = t.get("diffuse"); lk = LOOK.get(name, {}).get(part, {})
            if part == "HighPolyEyes": m = texmat("eye", f"eye_{name}.png", rough=.08, spec=.6, coat=1, val=.95, alpha=True)
            elif part.startswith(("short", "bob", "pony")): m = texmat("hair", d, rough=.62, alpha=True, gray=HAIR[name], spec=.28, aniso=.5)
            elif part.startswith("eyebrow"): m = texmat("brow", d, rough=.7, alpha=True, gray=tuple(x * .5 for x in col(HAIR[name])))
            elif part.startswith("eyel"): m = texmat("lash", d, rough=.7, alpha=True)
            elif part.startswith(("Teeth", "tongue")): m = texmat(part, d, rough=.2, val=.85, coat=.3)
            elif part.startswith("shoes"): m = texmat(part, d, t.get("normal"), rough=.35, **lk)
            else: m = texmat(part, d, t.get("normal"), rough=.85, bump=.25, scale=700, sheen=.15, alpha="cut", spec=.25, **lk)
            q = lambda k: P.D[f"p.{part}.{k}"]; s.obs[part] = mesh(part, V[part], q("f"), m, q("uv"), parent=s.root)
        for k in ["body"] + [x for x in s.obs if x.startswith(("male", "female", "short", "bob", "pony", "shoes"))]: u = s.obs[k].modifiers.new("sub", "SUBSURF"); u.levels = u.render_levels = 1
    def pose(s, pose=None, arms=None, face=None, gaze=(0, 0)):
        for k, v in s.p.verts(pose, arms, face, gaze).items():
            if k in s.obs: me = s.obs[k].data; me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.update()
    def L(s, w): return tuple(s._m().inverted() @ Vector(w))   # a point of the room, seen from the figure
    def Ld(s, d): return tuple(s._m().to_3x3().inverted() @ Vector(d))
    def _m(s): return Matrix.Translation(s.root.location) @ s.root.rotation_euler.to_matrix().to_4x4()
    def bone(s, n): bpy.context.view_layer.update(); p, r = s.p.bone(n); return s.root.matrix_world @ Matrix.Translation(Vector(p)) @ Matrix(r.tolist()).to_4x4()


# ------------------------------------------------------------ light and camera
def area(loc, at, power, size=1.0, c=(1, 1, 1), size_y=None, spread=None):
    l = bpy.data.lights.new("a", "AREA"); l.energy, l.size, l.color = power, size, col(c)
    if size_y: l.shape, l.size_y = "RECTANGLE", size_y
    if spread: l.spread = math.radians(spread)
    o = link(bpy.data.objects.new("a", l)); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def spot(loc, at, power, angle=45, c=(1, 1, 1), blend=.6, r=.05):
    l = bpy.data.lights.new("s", "SPOT"); l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = power, col(c), math.radians(angle), blend, r; o = link(bpy.data.objects.new("s", l)); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def point(loc, power, c=(1, 1, 1), r=.05): l = bpy.data.lights.new("p", "POINT"); l.energy, l.color, l.shadow_soft_size = power, col(c), r; o = link(bpy.data.objects.new("p", l)); o.location = loc; return o
def world(c, s=1.0): b = bpy.context.scene.world.node_tree.nodes; b = next(n for n in b if n.type == "BACKGROUND"); b.inputs[0].default_value = rgba(col(c)); b.inputs[1].default_value = s
def camera(lens=40): c = bpy.data.cameras.new("c"); c.lens, c.sensor_fit, c.sensor_height, c.sensor_width = lens, "VERTICAL", 36, 24; o = link(bpy.data.objects.new("c", c)); bpy.context.scene.camera = o; return o
def aim(cam, loc, at, roll=0, focus=None, fstop=None, lens=None):
    cam.location = loc; q = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y"); cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q @ Matrix.Rotation(math.radians(roll), 3, "Z").to_quaternion()
    if lens: cam.data.lens = lens
    if fstop: cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (Vector(focus if focus is not None else at) - Vector(loc)).length
    else: cam.data.dof.use_dof = False
