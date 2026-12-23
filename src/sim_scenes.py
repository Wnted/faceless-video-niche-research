"""The 3D scenes of the simulated what-if Shorts (src/sim_shorts.py), rendered by Blender without a window.

  blender -b --factory-startup -P src/sim_scenes.py -- --plan plan.json --out frames/ [--frames 0:840:1] [--scale 0.6667]
plan.json (written by sim_shorts.plan): scene, fps, total, beats [[start, end] per spoken line, 0 = the question], counter, values.
Everything is modelled here from simple shapes; the only picture is assets/sim/earth.png (coasts from Natural Earth, public domain).
A scene is a function that builds its objects once and returns apply(t): nothing is keyframed, every frame is set from the time and the same
counter the viewer reads, so picture and number cannot drift apart. Works on Blender 4.0 (Ubuntu 24.04) and 5.x (Ubuntu 26.04)."""
import json, math, os, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim_core as C

ROOT = Path(__file__).resolve().parent.parent
import bpy, bmesh
from mathutils import Vector, Matrix, Euler, noise

P = {}  # the plan
COL = {"skin": (.86, .55, .36), "orange": (1.0, .30, .04), "teal": (.03, .55, .60), "navy": (.05, .09, .22), "white": (.92, .92, .9), "black": (.02, .02, .025),
       "pink": (.95, .42, .48), "red": (.85, .05, .05), "yellow": (1.0, .66, .04), "green": (.20, .52, .10), "blue": (.03, .22, .75), "purple": (.36, .12, .70),
       "wood": (.42, .22, .10), "grey": (.38, .38, .42), "sand": (.80, .62, .36)}
SHIRTS = ["orange", "teal", "yellow", "purple", "red", "blue", "white", "green"]


# ---------------------------------------------------------------- time
def beat(i, t):
    a, b = P["beats"][min(i, len(P["beats"]) - 1)]
    return min(1.0, max(0.0, (t - a) / (b - a))) if i < len(P["beats"]) else 0.0


def line_at(t): return max((i for i, b in enumerate(P["beats"]) if b[0] <= t + 1e-6), default=0)
def smooth(x, a=0.0, b=1.0):
    x = min(1.0, max(0.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def vlerp(a, b, x): return tuple(lerp(p, q, x) for p, q in zip(a, b))
def count(t):
    r = C.count_at(P["counter"], P["beats"], t); return r[1] if r else 0.0


def track(keys, t):
    """Camera path: keys [(time, (location, target, lens))], eased between neighbours. A key at the same time as the one before = a cut."""
    prev = keys[0]
    for k in keys:
        if k[0] > t:
            x = smooth((t - prev[0]) / max(1e-6, k[0] - prev[0]))
            return tuple(vlerp(p, q, x) if isinstance(p, tuple) else lerp(p, q, x) for p, q in zip(prev[1], k[1]))
        prev = k
    return prev[1]


# ---------------------------------------------------------------- kit
def sset(o, **kw):
    for k, v in kw.items():
        try: setattr(o, k, v)
        except Exception: pass


_mats = {}
def mat(color, rough=.55, emit=0.0, alpha=1.0, spec=.4, name=None):
    key = (color, rough, emit, alpha, spec, name)
    if key in _mats: return _mats[key]
    c = COL[color] if isinstance(color, str) else color
    m = bpy.data.materials.new(name or str(color)); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        sset(m, blend_method="BLEND", surface_render_method="BLENDED", shadow_method="NONE", use_transparent_shadow=True, show_transparent_back=False, use_transparency_overlap=False)
    _mats[key] = m; return m


def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob


def empty(parent=None, loc=(0, 0, 0)):
    e = link(bpy.data.objects.new("e", None), parent); e.location = loc; return e


def mesh_ob(bm, material, parent=None, loc=(0, 0, 0), smooth_=True, name="m"):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth_
    if material: me.materials.append(material)
    o = link(bpy.data.objects.new(name, me), parent); o.location = loc; return o


def capsule(r, h, material, parent=None, loc=(0, 0, 0), seg=20, taper=1.0, scale=(1, 1, 1)):
    """Rounded cylinder along z, total straight part h."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2 // 2 * 2), radius=r)
    for v in bm.verts:
        up = v.co.z > 1e-5
        if up: v.co.x *= taper; v.co.y *= taper
        v.co.z += h / 2 if up else (-h / 2)
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return mesh_ob(bm, material, parent, loc)


def ball(r, material, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return mesh_ob(bm, material, parent, loc)


def cyl(r, h, material, parent=None, loc=(0, 0, 0), seg=32, r2=None, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_boundary or abs(e.calc_face_angle(0)) > .8], offset=bevel, segments=3, affect="EDGES")
    o = mesh_ob(bm, material, parent, loc, smooth_=seg > 8); autosmooth(o); return o


def box(size, material, parent=None, loc=(0, 0, 0), bevel=.0, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, affect="EDGES")
    return mesh_ob(bm, material, parent, loc, smooth_=False)


def autosmooth(o):
    me = o.data
    if hasattr(me, "use_auto_smooth"): me.use_auto_smooth = True; me.auto_smooth_angle = .7
    else:  # 4.1+: sharp edges are marked instead
        bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges: e.smooth = e.calc_face_angle(0) < .7
        bm.to_mesh(me); bm.free()


def tube(a, b, r, material, parent=None):
    """Thin stick from a to b (a string)."""
    o = cyl(1, 1, material, parent, seg=6); set_tube(o, a, b, r); return o


def set_tube(o, a, b, r):
    a, b = Vector(a), Vector(b); d = b - a
    o.location = (a + b) / 2; o.scale = (r, r, max(1e-4, d.length)); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")


def join(objs, name="joined"):
    """One mesh out of several objects (keeps materials): cheap copies for crowds."""
    bm = bmesh.new(); mats = []
    bpy.context.view_layer.update()
    for o in objs:
        tmp = o.data.copy(); tmp.transform(o.matrix_world); idx = []
        for m in o.data.materials:
            if m not in mats: mats.append(m)
            idx.append(mats.index(m))
        n0 = len(bm.faces); bm.from_mesh(tmp); bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]: f.material_index = idx[f.material_index] if idx else 0
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for o in objs: bpy.data.objects.remove(o)
    return me


class Copies:
    """Many copies of one mesh, moved every frame: set(points) or set(matrices). One vertex or one small triangle per copy carries the instance."""
    def __init__(self, me, turned=False):
        self.turned = turned; self.src = link(bpy.data.objects.new("src", me)); self.me = bpy.data.meshes.new("pts")
        self.ob = link(bpy.data.objects.new("inst", self.me)); self.src.parent = self.ob
        self.ob.instance_type = "FACES" if turned else "VERTS"; self.ob.use_instance_faces_scale = turned; self.ob.instance_faces_scale = 1
        sset(self.ob, show_instancer_for_render=False)

    def set(self, items):
        self.me.clear_geometry(); self.ob.hide_render = self.src.hide_render = not len(items)
        if not self.turned: self.me.from_pydata([tuple(p) for p in items], [], []); return
        vs, fs = [], []  # a quad of area s*s whose x edge and normal give the turn
        for m in items:
            k = len(vs)
            for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)): vs.append(tuple(m @ Vector((x, y, 0))))
            fs.append((k, k + 1, k + 2, k + 3))
        self.me.from_pydata(vs, [], fs); self.me.update()


def person(shirt="orange", trousers="navy", hair=(.10, .05, .03), beard=False, seg=20):
    """The little figure of the format, 1 m tall, feet at z = 0, looking along -y. Returns a dict of parts to pose."""
    root = empty(); skin, sh, tr = mat("skin", .6), mat(shirt, .7), mat(trousers, .7); d = {"root": root, "objs": []}
    body = empty(root, (0, 0, .30)); d["body"] = body
    keep = lambda o: (d["objs"].append(o), o)[1]
    keep(capsule(.135, .16, sh, body, (0, 0, .14), seg, taper=.86, scale=(1, .82, 1)))
    head = empty(body, (0, 0, .47)); d["head"] = head
    keep(ball(.185, skin, head, scale=(1, .95, .95), seg=seg + 4))
    keep(ball(.196, mat(hair, .8), head, (0, .028, .03), scale=(1, .95, .92), seg=seg + 4))
    keep(ball(.16, skin, head, (0, -.052, -.015), scale=(1.02, .9, .95), seg=seg))
    for s in (-1, 1):
        keep(ball(.022, mat("black", .2), head, (s * .062, -.188, .015), scale=(1, .5, 1.35), seg=10))
        keep(ball(.028, skin, head, (s * .185, 0, -.01), seg=10))
        arm = empty(body, (s * .135, 0, .235)); d["arm" + "LR"[s > 0]] = arm; arm.rotation_euler = (0, -s * .22, 0)
        keep(capsule(.044, .15, sh, arm, (s * .012, 0, -.085), 12)); keep(ball(.045, skin, arm, (s * .012, 0, -.195), seg=12))
        leg = empty(root, (s * .066, 0, .28)); d["leg" + "LR"[s > 0]] = leg
        keep(capsule(.06, .13, tr, leg, (0, 0, -.11), 12)); keep(ball(.068, mat("white", .5), leg, (0, -.025, -.235), scale=(.9, 1.35, .65), seg=12))
    if beard:
        g = mat((.85, .85, .86), .9)
        d["beard"] = [ball(.13, g, head, (0, -.10, -.15), scale=(.95, .62, 1.15), seg=16), ball(.07, g, head, (0, -.13, -.30), scale=(.9, .7, 1.4), seg=12), ball(.198, g, head, (0, .03, .032), scale=(1, .95, .92), seg=24)]
    return d


def crowd_mesh(shirt, arms_up=False):
    p = person(shirt, seg=10)
    if arms_up:
        for k, s in (("armL", -1), ("armR", 1)): p[k].rotation_euler = (0, s * -2.6, 0)
    return join(p["objs"], "person_" + shirt)


def cow():
    """Holstein, about 2.5 m long, 1.4 m at the hip, head towards -x. Feet at z = 0."""
    root = empty(); d = {"root": root}; w = bpy.data.materials.new("cowhide"); w.use_nodes = True; nt = w.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .75
    tc = nt.nodes.new("ShaderNodeTexCoord"); ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.55; ns.inputs["Detail"].default_value = 1.0
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (3.35, 1.2, .4); r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .49; r.color_ramp.elements[1].position = .505
    r.color_ramp.elements[0].color = (.025, .022, .025, 1); r.color_ramp.elements[1].color = (.93, .91, .87, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], ns.inputs["Vector"]); nt.links.new(ns.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    pink, dark, white = mat("pink", .6), mat("black", .5), mat("white", .7)
    body = empty(root, (0, 0, 1.02)); d["body"] = body
    o = capsule(.44, .95, w, body, seg=32, scale=(1, .86, 1)); o.rotation_euler = (0, math.pi / 2, 0)
    ball(.40, w, body, (.55, 0, .06), scale=(1, .9, 1)); ball(.17, pink, body, (.42, 0, -.42), scale=(1.1, .9, .7))
    for x in (.36, .48):
        for s in (-1, 1): capsule(.024, .05, pink, body, (x, s * .07, -.55), 10)
    neck = empty(body, (-.72, 0, .16)); d["neck"] = neck
    n = capsule(.25, .34, w, neck, (-.14, 0, .10), 24, taper=.8); n.rotation_euler = (0, -.95, 0)
    head = empty(neck, (-.42, 0, .30)); d["head"] = head
    ball(.235, w, head, (0, 0, 0), scale=(1.05, .95, 1)); ball(.19, white, head, (-.20, 0, -.09), scale=(1.15, .86, .85)); ball(.165, pink, head, (-.35, 0, -.13), scale=(.8, 1.12, .82))
    for s in (-1, 1):
        ball(.022, dark, head, (-.475, s * .065, -.10), scale=(.6, 1, 1.2), seg=10)
        ball(.062, mat("white", .2), head, (-.15, s * .155, .09), seg=14); ball(.040, mat("black", .1), head, (-.182, s * .180, .095), seg=12)
        e = ball(.13, mat((.03, .03, .03), .8), head, (.05, s * .30, .08), scale=(.5, 1.15, .7), seg=14); e.rotation_euler = (s * .3, 0, 0)
        h = cyl(.045, .19, mat((.85, .78, .62), .4), head, (.04, s * .12, .28), seg=14, r2=.012); h.rotation_euler = (-s * .35, 0, 0)
    d["legs"] = []
    for x, s in ((-.5, -1), (-.5, 1), (.55, -1), (.55, 1)):
        leg = empty(root, (x, s * .24, .86)); capsule(.105, .50, w, leg, (0, 0, -.34), 16, taper=1.25); cyl(.105, .13, dark, leg, (0, 0, -.795), seg=18, r2=.092); d["legs"].append(leg)
    tail = empty(body, (.93, 0, .22)); capsule(.028, .62, w, tail, (.05, 0, -.33), 10); ball(.075, dark, tail, (.05, 0, -.72), scale=(1, 1, 1.5), seg=12); d["tail"] = tail
    cyl(.462, .11, mat("red", .6), body, (-.12, 0, 0), seg=40).rotation_euler = (0, math.pi / 2, 0)  # the harness the strings are tied to
    return d


def sky(top, bottom, stars=False, strength=1.0, horizon=.5):
    """World: vertical gradient in window space (so it always fills the frame well), or a dark sky with stars. Light comes from an even ambient."""
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); mix = nt.nodes.new("ShaderNodeMixShader"); lp = nt.nodes.new("ShaderNodeLightPath")
    amb = nt.nodes.new("ShaderNodeBackground"); amb.inputs[0].default_value = (*[(a + b) / 2 for a, b in zip(top, bottom)], 1); amb.inputs[1].default_value = strength
    see = nt.nodes.new("ShaderNodeBackground"); tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (*bottom, 1); r.color_ramp.elements[1].color = (*top, 1); r.color_ramp.elements[0].position = max(0, horizon - .5); r.color_ramp.elements[1].position = min(1, horizon + .5)
    nt.links.new(tc.outputs["Window"], sp.inputs[0]); nt.links.new(sp.outputs[1], r.inputs[0])
    if stars:
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 210; ge = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(ge.outputs["Generated"], vo.inputs["Vector"])
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = .11; nt.links.new(vo.outputs["Distance"], lt.inputs[0])
        cs = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], cs.inputs[0]); pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 7; nt.links.new(cs.outputs[0], pw.inputs[0])
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; nt.links.new(lt.outputs[0], mu.inputs[0]); nt.links.new(pw.outputs[0], mu.inputs[1])
        ad = nt.nodes.new("ShaderNodeMixRGB"); ad.blend_type = "ADD"; ad.inputs[0].default_value = 1; nt.links.new(r.outputs[0], ad.inputs[1]); nt.links.new(mu.outputs[0], ad.inputs[2]); nt.links.new(ad.outputs[0], see.inputs[0])
    else: nt.links.new(r.outputs[0], see.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(amb.outputs[0], mix.inputs[1]); nt.links.new(see.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])


def sun(rot, energy=3.5, angle=.08, color=(1, .95, .86), reach=60):
    l = bpy.data.lights.new("sun", "SUN"); l.energy = energy; l.angle = angle; l.color = color
    sset(l, shadow_cascade_max_distance=reach, shadow_cascade_count=4, use_contact_shadow=False, shadow_buffer_bias=.05, shadow_soft_size=.1)
    o = link(bpy.data.objects.new("sun", l)); o.rotation_euler = rot; return o


def cloud(loc, s=1.0, seed=0, material=None):
    rng = random.Random(seed); e = empty(None, loc); m = material or mat((1, 1, 1), .9)
    for i in range(6): ball(rng.uniform(.5, .9) * s, m, e, ((i - 2.5) * .62 * s, rng.uniform(-.3, .3) * s, rng.uniform(-.1, .28) * s), scale=(1, .8, .72), seg=16)
    return e


def earth(r, parent=None, loc=(0, 0, 0), seg=96, tilt=(0, 0, 0)):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv"); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    for f in bm.faces:
        us = [(math.atan2(l.vert.co.y, l.vert.co.x) / math.tau + .5) % 1 if abs(abs(l.vert.co.z) - r) > 1e-4 * r else None for l in f.loops]
        known = [u for u in us if u is not None]; wrap = max(known) - min(known) > .5
        us = [None if u is None else (u + 1 if wrap and u < .5 else u) for u in us]; mean = sum(u for u in us if u is not None) / len(known)
        for l, u in zip(f.loops, us): l[uv].uv = (mean if u is None else u, .5 + math.asin(max(-1, min(1, l.vert.co.z / r))) / math.pi)
    m = bpy.data.materials.new("earth"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .6
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(ROOT / "assets/sim/earth.png")); im.extension = "REPEAT"; nt.links.new(im.outputs[0], b.inputs["Base Color"])
    o = mesh_ob(bm, m, parent, loc); o.rotation_euler = tilt; return o


def moon(r, parent=None, loc=(0, 0, 0), craters=170, seg=160, seed=4):
    """Grey ball with real dents: every crater pushes the surface in and raises a rim."""
    rng = random.Random(seed); cr = []
    for i in range(craters):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized(); cr.append((v, .035 + .20 * rng.random() ** 5 + .02 * rng.random()))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1); tone = bm.verts.layers.float_color.new("tone")
    for v in bm.verts:
        n = v.co.normalized(); h = noise.noise(n * 2.4) * .012; c = .50 + .16 * noise.noise(n * 1.7 + Vector((5, 1, 2))) + .05 * noise.noise(n * 9)
        for p, s in cr:
            d = (n - p).length / s
            if d < 1.35: h += s * (.16 * (d * d - 1) if d < 1 else .05 * (1 - abs(d - 1.05) / .3)); c += -.07 if d < .85 else .09 if d < 1.2 else 0
        v.co = n * r * (1 + h); c = max(.12, min(.9, c)); v[tone] = (c, c * .98, c * .95, 1)
    m = bpy.data.materials.new("moon"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .95
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "tone"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    return mesh_ob(bm, m, parent, loc)


# ---------------------------------------------------------------- scene 1: balloons and a cow (true scale)
def scene_cow():
    V = P["values"]; total = int(V["balloons"]); rad = V["wide"] / 2
    sky((.16, .46, .90), (.74, .90, 1.0), strength=.75, horizon=.42); sun((.75, -.35, .5), 4.0, reach=70)
    ground = cyl(120, 1, mat((.17, .42, .075), .95), None, (0, 0, -.5), seg=96)
    rng = random.Random(3); tufts = [capsule(.02, .11, mat((.12, .36, .05), .9), None, (i * .055 - .08, 0, .05), 6, taper=.2) for i in range(4)]
    for i, o in enumerate(tufts): o.rotation_euler = (rng.uniform(-.3, .3), (i - 1.5) * .28, 0)
    tf = Copies(join(tufts)); pts = []
    while len(pts) < 900:
        x, y = rng.uniform(-22, 22), rng.uniform(-14, 40)
        if abs(x) > 1.7 or abs(y) > 1.0: pts.append((x, y, 0))
    tf.set(pts)
    fl = Copies(join([ball(.055, mat("white", .7), None, (0, 0, .14), scale=(1, 1, .45), seg=10), ball(.028, mat("yellow", .7), None, (0, 0, .165), seg=8)])); fl.set([(p[0] + .4, p[1] + .3, 0) for p in pts[::7]])
    for i in range(13):
        box((.16, .16, 1.25), mat("wood", .8), None, (-15 + 2.5 * i, 7, .6), .02)
        if i < 12:
            for z in (.55, .95): box((2.5, .07, .15), mat("wood", .8), None, (-13.75 + 2.5 * i, 7, z), .02)
    hills = [ball(1, mat(c, .95), None, loc, scale=s, seg=48) for c, loc, s in (((.16, .40, .09), (-22, 62, -3), (34, 20, 12)), ((.12, .33, .08), (26, 78, -4), (40, 22, 17)), ((.20, .46, .11), (4, 90, -3), (50, 20, 11)))]
    barn = empty(None, (-9.5, 24, 0)); box((6, 5, 3.4), mat("red", .8), barn, (0, 0, 1.7), .04); box((1.7, .1, 2.3), mat("white", .8), barn, (0, -2.52, 1.15), .02)
    for s in (-1, 1):
        ro = box((4.1, 5.6, .22), mat((.16, .14, .16), .8), barn, (s * 1.62, 0, 4.15), .03); ro.rotation_euler = (0, s * .52, 0)
    clouds = [cloud((x, y, z), s, i) for i, (x, y, z, s) in enumerate(((-13, 42, 21, 3.2), (15, 50, 30, 4), (-6, 60, 44, 4.5), (13, 40, 58, 3.4), (-14, 48, 72, 4), (9, 44, 92, 4), (-9, 40, 112, 4)))]
    one, two = cow(), cow(); two["root"].location = (0, 0, 0)
    # the cloud of balloons: ball number i sits further out than number i - 1, so the first n always fill a ball
    pack = .60; g = random.Random(8); dirs = []
    for i in range(total):
        z = g.uniform(-1, 1); a = g.uniform(0, math.tau); q = math.sqrt(1 - z * z); dirs.append((q * math.cos(a), q * math.sin(a), z, rad * ((i + 1) / pack) ** (1 / 3)))
    R = lambda n: rad * (max(1.0, n) / pack) ** (1 / 3)
    cols = [mat(c, .22, spec=.6) for c in ("red", "yellow", "blue", "orange", "purple", "teal", "pink")]; groups = []
    for m in cols:
        groups.append(Copies(join([ball(rad * .97, m, None, scale=(.94, .94, 1.06), seg=14), cyl(.022, .03, m, None, (0, 0, -rad * 1.06), seg=6, r2=.008)])))
    first = groups[0].src.data
    solo = empty(); solo_b = link(bpy.data.objects.new("solo", first.copy()), solo)
    strings = [tube((0, 0, 0), (0, 0, 1), .01, mat((.95, .95, .95), .8)) for _ in range(14)]
    pat = [ball(.17, mat((.10, .055, .02), .9), None, scale=(1, 1, .42), seg=16), ball(.11, mat((.10, .055, .02), .9), None, scale=(1, 1, .5), seg=14)]
    T = P["beats"]

    def height(t):  # metres the cow is off the grass
        x3, x4 = beat(3, t), beat(4, t)
        h = .55 * smooth(x3, .72, 1.0) + .25 * x4
        return h + 95 * max(0, x4 - .47) ** 2.2

    def apply(t):
        i = line_at(t); n = 1 if i <= 1 else max(1, min(total, int(count(t)))) if i in (2, 3) else total
        gone = i >= 5; h = height(t); wob = math.sin(t * 2.2)
        one["root"].location = (0, 0, h if not gone else 400); one["root"].rotation_euler = (0, .05 * math.sin(t * 1.3) * min(1, h * 2), .10 * math.sin(t * .8) * min(1, h))
        for k, leg in enumerate(one["legs"]): leg.rotation_euler = (0, .42 * math.sin(t * 7 + k * 1.7) * min(1, h * 2.2), 0)
        for c in (one, two):
            c["head"].rotation_euler = (0, .10 * math.sin(t * 1.7) + (.30 if 1 <= i <= 3 and c is one else 0) * smooth(beat(1, t)), .20 * math.sin(t * .9)); c["tail"].rotation_euler = (.5 * math.sin(t * 3.1), 0, 0)
        two["root"].location = (0, 0, 0) if gone else (0, 500, 0)
        if gone: two["head"].rotation_euler = (0, .10 * math.sin(t * 1.7) + .35 * (1 - smooth(beat(5, t), .5, 1)), .20 * math.sin(t * .9))
        r = R(n); base = 1.55 if n < 3 else 2.2; ctr = Vector((-.12 + .06 * wob, 0, h + 1.02 + base + r + (0 if n < 3 else .6)))
        solo.location = (ctr.x, 0, ctr.z) if n < 3 else (0, 0, -90)
        if i == 0 or gone: solo.location = (-.12 + .06 * wob, 0, 1.02 + 1.62)
        lo = 0 if n < 3000 else int(n * .62)
        if n >= 3 and not gone:
            buck = [[] for _ in groups]
            for k in range(lo, n):
                x, y, z, q = dirs[k]
                if z < .80 or q > r - .8: buck[k % 7].append((ctr.x + x * q, ctr.y + y * q, ctr.z + z * q))
            for G, b in zip(groups, buck): G.set(b)
        else:
            for G in groups: G.set([])
        few = n < 3 or gone
        for k, s in enumerate(strings):
            a = k / len(strings) * math.tau; hook = (-.12 + .30 * math.cos(a), .30 * math.sin(a), (h if not gone else 0) + 1.02 + .40)
            if few: set_tube(s, (-.12, 0, 1.45), (solo.location.x, 0, solo.location.z - rad), .006 if k == 0 else 1e-5)
            else: q = .72 * r; set_tube(s, hook, (ctr.x + q * math.cos(a), q * math.sin(a), ctr.z - math.sqrt(max(0, r * r - q * q)) * .96), .012)
        x4 = beat(4, t); f = max(0, x4 - .10) * (T[4][1] - T[4][0]) if i == 4 else (9 if gone else -1)
        for k, p in enumerate(pat):
            z = max(.06 + .09 * k, h0(t) + .95 - 4.9 * max(0, f - .12 * k) ** 2) if f >= 0 else -5; p.location = (1.06 - .03 * k, 0, z if not gone else -5)
        return cam(t)

    def h0(t): return .55 + .25 * beat(4, t)
    def cam(t):
        a = T; close = ((-3.5, -4.7, 1.75), (-.42, 0, 1.72), 50.)
        far = ((-6, -25, 3.4), (0, 0, 7.1), 42.)
        k = [(0, close), (a[0][1], close), (a[1][0] + .5, ((-1.7, -2.7, 2.5), (-.10, 0, 2.45), 50.)), (a[1][1], ((-1.2, -2.6, 2.4), (-.10, 0, 2.42), 50.)), (a[2][0] + .1, ((-2.6, -5.6, 1.5), (0, 0, 2.4), 45.)),
             (a[2][1], far), (a[3][0] + .5 * (a[3][1] - a[3][0]), ((-3, -26, 2.2), (0, 0, 7.0), 42.)), (a[3][1], ((-2.5, -9.5, .7), (0, 0, 2.6), 42.)), (a[4][0] + .28 * (a[4][1] - a[4][0]), ((3.4, -5.2, .75), (.45, 0, 1.25), 42.)), (a[4][0] + .5 * (a[4][1] - a[4][0]), ((4, -9, .8), (0, 0, 3.0), 38.))]
        c = track(k, t); h = height(t)
        if beat(4, t) > .47 and line_at(t) == 4:
            x = smooth(beat(4, t), .5, 1); up = h - .8; c = (vlerp(c[0], (5, -30, h * .55 + 2), x), vlerp(c[1], (0, 0, h + 4.5), x), lerp(c[2], 40, x))
        if line_at(t) >= 5:
            x = smooth(beat(5, t), 0, .92); c = (vlerp((-4.6, -6.4, 1.2), close[0], x), vlerp((-.3, 0, 2.3), close[1], x), 50.)
        return c
    return apply


SCENES = {"cow": scene_cow}


# ---------------------------------------------------------------- render
def setup(a):
    sc = bpy.context.scene; W, H = int(1080 * a.scale) // 2 * 2, int(1920 * a.scale) // 2 * 2
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 95
    sset(sc.view_settings, view_transform="Standard"); sset(sc.view_settings, look="Medium High Contrast")
    ev = sc.eevee; sset(ev, taa_render_samples=a.samples, use_gtao=True, gtao_distance=.6, gtao_factor=1.2, use_soft_shadows=True, shadow_cascade_size="2048", use_shadow_high_bitdepth=True)
    sset(ev, use_shadows=not a.no_shadow, shadow_ray_count=1, shadow_step_count=3, shadow_resolution_scale=.5, use_raytracing=False, use_fast_gi=False)
    sset(sc.render, use_persistent_data=True, use_simplify=False)
    c = bpy.data.cameras.new("cam"); c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.clip_end = 3000; c.clip_start = .05
    o = link(bpy.data.objects.new("cam", c)); sc.camera = o; return o


def main(argv):
    import argparse, time
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--out", required=True); ap.add_argument("--frames", default="::1", help="python slice of the frame numbers, or a list 0,40,80")
    ap.add_argument("--scale", type=float, default=2 / 3); ap.add_argument("--samples", type=int, default=6); ap.add_argument("--no-shadow", action="store_true"); a = ap.parse_args(argv)
    P.update(json.loads(Path(a.plan).read_text(encoding="utf-8")))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = setup(a); apply = SCENES[P["scene"]](); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    N = int(round(P["total"] * P["fps"])); todo = [int(x) for x in a.frames.split(",")] if ":" not in a.frames else list(range(N))[slice(*[int(x) if x else None for x in a.frames.split(":")])]
    t0 = time.time()
    for k, f in enumerate(todo):
        p = out / f"{f:05d}.jpg"
        if p.exists() and p.stat().st_size > 1000: continue
        loc, target, lens = apply(f / P["fps"])
        cam.location = loc; cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
        tmp = out / f"tmp{f:05d}.jpg"; bpy.context.scene.render.filepath = str(tmp); bpy.ops.render.render(write_still=True); os.replace(tmp, p)
        if k % 60 == 0: print(f"SIM frame {f} ({k + 1}/{len(todo)}) {(time.time() - t0) / (k + 1):.2f} s each", flush=True)
    print(f"SIM done {len(todo)} frames in {time.time() - t0:.0f} s, Blender {bpy.app.version_string}", flush=True)


if __name__ == "__main__":
    try: main(sys.argv[sys.argv.index("--") + 1:])
    except Exception:
        import traceback; traceback.print_exc(); sys.stdout.flush(); os._exit(1)
