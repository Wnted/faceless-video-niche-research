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
from mathutils import Vector, Matrix, Euler, Quaternion, noise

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


HAIR = [(.10, .05, .03), (.02, .02, .025), (.45, .22, .06), (.62, .42, .14), (.05, .03, .03), (.30, .08, .03), (.02, .02, .025), (.16, .08, .04)]
SKINS = [(.86, .55, .36), (.36, .18, .10), (.90, .62, .44), (.62, .36, .20), (.80, .50, .32), (.24, .12, .07), (.90, .64, .48), (.52, .29, .16)]


def person(shirt="orange", trousers="navy", hair=(.10, .05, .03), beard=False, seg=20, skin="skin"):
    """The little figure of the format, 1 m tall, feet at z = 0, looking along -y. Returns a dict of parts to pose."""
    root = empty(); skin, sh, tr = mat(skin, .6), mat(shirt, .7), mat(trousers, .7); d = {"root": root, "objs": []}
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
    k = SHIRTS.index(shirt); p = person(shirt, seg=10, hair=HAIR[k], skin=SKINS[k])
    if arms_up:
        for q, s in (("armL", -1), ("armR", 1)): p[q].rotation_euler = (0, s * -2.6, 0)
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
        leg = empty(root, (x, s * .24, .86)); capsule(.105, .56, w, leg, (0, 0, -.36), 16, taper=1.25); cyl(.112, .14, dark, leg, (0, 0, -.79), seg=18, r2=.092); d["legs"].append(leg)
    tail = empty(body, (.93, 0, .22)); capsule(.028, .62, w, tail, (.05, 0, -.33), 10); ball(.075, dark, tail, (.05, 0, -.72), scale=(1, 1, 1.5), seg=12); d["tail"] = tail
    cyl(.462, .11, mat("red", .6), body, (-.12, 0, 0), seg=40).rotation_euler = (0, math.pi / 2, 0)  # the harness the strings are tied to
    return d


class Sky:
    """World: vertical gradient in window space, optional stars. set() changes it from shot to shot. Light comes from an even ambient."""
    def __init__(self, top, bottom, stars=0.0, strength=1.0, horizon=.5):
        w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); new = nt.nodes.new; ln = nt.links.new
        out, mix, lp, tc, sp = (new("ShaderNode" + k) for k in ("OutputWorld", "MixShader", "LightPath", "TexCoord", "SeparateXYZ"))
        self.amb, self.see, self.r = new("ShaderNodeBackground"), new("ShaderNodeBackground"), new("ShaderNodeValToRGB")
        ln(tc.outputs["Window"], sp.inputs[0]); ln(sp.outputs[1], self.r.inputs[0])
        vo = new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 120; ln(tc.outputs["Generated"], vo.inputs["Vector"])
        lt = new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = .09; ln(vo.outputs["Distance"], lt.inputs[0])
        cs = new("ShaderNodeSeparateColor"); ln(vo.outputs["Color"], cs.inputs[0]); pw = new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 5; ln(cs.outputs[0], pw.inputs[0])
        mu = new("ShaderNodeMath"); mu.operation = "MULTIPLY"; ln(lt.outputs[0], mu.inputs[0]); ln(pw.outputs[0], mu.inputs[1])
        self.st = new("ShaderNodeMath"); self.st.operation = "MULTIPLY"; ln(mu.outputs[0], self.st.inputs[0])
        ad = new("ShaderNodeMixRGB"); ad.blend_type = "ADD"; ad.inputs[0].default_value = 1; ln(self.r.outputs[0], ad.inputs[1]); ln(self.st.outputs[0], ad.inputs[2]); ln(ad.outputs[0], self.see.inputs[0])
        ln(lp.outputs["Is Camera Ray"], mix.inputs[0]); ln(self.amb.outputs[0], mix.inputs[1]); ln(self.see.outputs[0], mix.inputs[2]); ln(mix.outputs[0], out.inputs[0])
        self.set(top, bottom, stars, strength, horizon)

    def set(self, top, bottom, stars=0.0, strength=1.0, horizon=.5, amb=None):
        c = amb or [(a + b) / 2 for a, b in zip(top, bottom)]; self.amb.inputs[0].default_value = (*c, 1); self.amb.inputs[1].default_value = strength; e = self.r.color_ramp.elements
        e[0].color = (*bottom, 1); e[1].color = (*top, 1); e[0].position = max(0, horizon - .5); e[1].position = min(1, horizon + .5); self.st.inputs[1].default_value = stars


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


def moon(r, parent=None, loc=(0, 0, 0), craters=170, seg=160, seed=4, deep=1.0, dark=1.0, flat=1.0):
    """Grey ball with real dents: every crater pushes the surface in and raises a rim."""
    rng = random.Random(seed); cr = []
    for i in range(craters):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized(); cr.append((v, .035 + .20 * rng.random() ** 5 + .02 * rng.random()))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1); tone = bm.verts.layers.float_color.new("tone")
    for v in bm.verts:
        n = v.co.normalized(); h = noise.noise(n * 2.4) * .012; c = .50 + .16 * noise.noise(n * 1.7 + Vector((5, 1, 2))) + .05 * noise.noise(n * 9)
        for p, s in cr:
            d = (n - p).length / s
            if d < 1.35: h += min(s, flat) * (.16 * (d * d - 1) if d < 1 else .05 * (1 - abs(d - 1.05) / .3)); c += -.07 * (1 - smooth(d, .70, 1.0)) + .08 * smooth(d, .75, 1.0) * (1 - smooth(d, 1.05, 1.35))
        v.co = n * r * (1 + h * deep); c = max(.10, min(.9, c)) * dark; v[tone] = (c, c * .98, c * .95, 1)
    m = bpy.data.materials.new("moon"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .95
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "tone"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    return mesh_ob(bm, m, parent, loc)


# ---------------------------------------------------------------- scene 1: balloons and a cow (true scale)
def scene_cow():
    V = P["values"]; total = int(V["balloons"]); rad = V["wide"] / 2
    Sky((.16, .46, .90), (.74, .90, 1.0), strength=.75, horizon=.42); sun((.75, -.35, .5), 4.0, reach=70)
    ground = cyl(120, 1, mat((.17, .42, .075), .95), None, (0, 0, -.5), seg=96)
    rng = random.Random(3); tufts = [capsule(.02, .11, mat((.12, .36, .05), .9), None, (i * .055 - .08, 0, .05), 6, taper=.2) for i in range(4)]
    for i, o in enumerate(tufts): o.rotation_euler = (rng.uniform(-.3, .3), (i - 1.5) * .28, 0)
    tf = Copies(join(tufts)); pts = []
    while len(pts) < 900:
        x, y = rng.uniform(-22, 22), rng.uniform(-14, 40)
        if abs(x) > 1.7 or abs(y) > 1.0: pts.append((x, y, 0))
    tf.set(pts)
    fl = Copies(join([ball(.055, mat("white", .7), None, (0, 0, .14), scale=(1, 1, .45), seg=10), ball(.028, mat("yellow", .7), None, (0, 0, .165), seg=8), capsule(.010, .13, mat((.12, .36, .05), .9), None, (0, 0, .07), 6)])); fl.set([(p[0] + .4, p[1] + .3, 0) for p in pts[::7]])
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
    strings = [tube((0, 0, 0), (0, 0, 1), .01, mat((.95, .95, .95), .8)) for _ in range(14)]; leash = tube((0, 0, 0), (0, 0, 1), .01, mat((.95, .95, .95), .8)); TWO = 1.3
    pat = [ball(.17, mat((.10, .055, .02), .9), None, scale=(1, 1, .42), seg=16), ball(.11, mat((.10, .055, .02), .9), None, scale=(1, 1, .5), seg=14)]
    T = P["beats"]

    HIGH = 5.4
    def height(t):  # metres the cow is off the grass
        x3, x4 = beat(3, t), beat(4, t)
        h = .16 * smooth(x3, .72, 1.0) + .04 * x4  # she only just hovers until the cow pat is gone
        return h + 95 * max(0, x4 - .47) ** 2.2

    def apply(t):
        i = line_at(t); n = 1 if i == 1 else max(1, min(total, int(count(t)))) if i in (2, 3) else total
        gone = i in (0, 5); h = height(t) if not gone else HIGH + .15 * math.sin((t if i == 0 else t - P["total"]) * 1.6); wob = math.sin((t if i == 0 else t - P["total"]) * 2.2)  # question and last line: she flies over the next cow
        one["root"].location = (0, 0, h); one["root"].rotation_euler = (0, .05 * math.sin(t * 1.3) * min(1, h * 2), .10 * math.sin(t * .8) * min(1, h))
        for k, leg in enumerate(one["legs"]): leg.rotation_euler = (0, .42 * math.sin(t * 7 + k * 1.7) * min(1, h * 2.2), 0)
        for c in (one, two):
            c["head"].rotation_euler = (0, .10 * math.sin(t * 1.7) + (.30 if 1 <= i <= 3 and c is one else 0) * smooth(beat(1, t)), .20 * math.sin(t * .9)); c["tail"].rotation_euler = (.5 * math.sin(t * 3.1), 0, 0)
        two["root"].location = (TWO, 0, 0) if gone else (0, 500, 0)
        if gone: two["head"].rotation_euler = (0, .10 * math.sin(t * 1.7) + .45, .20 * math.sin(t * .9))
        r = R(n); base = 1.55 if n < 3 else 2.2; ctr = Vector((-.12 + .06 * wob, 0, h + 1.02 + base + r + (0 if n < 3 else .6)))
        solo.location = (ctr.x, 0, ctr.z) if n < 3 else (0, 0, -90)
        if i == 1: solo.location = (-.12 + .06 * wob, 0, lerp(2.06, ctr.z, smooth(beat(1, t), 0, .22)))  # the string runs out
        if gone: solo.location = (TWO - .12 + .06 * wob, 0, 2.06)
        set_tube(leash, (TWO - .12, 0, 1.45), (TWO - .12 + .06 * wob, 0, 2.06 - rad), .006 if gone else 1e-5)
        lo = 0 if n < 9000 else int(n * .45)
        if n >= 3:
            buck = [[] for _ in groups]
            for k in range(lo, n):
                x, y, z, q = dirs[k]
                if z < .80 or q > r - .8: buck[k % 7].append((ctr.x + x * q, ctr.y + y * q, ctr.z + z * q))
            for G, b in zip(groups, buck): G.set(b)
        else:
            for G in groups: G.set([])
        few = n < 3
        for k, s in enumerate(strings):
            a = k / len(strings) * math.tau; hook = (-.12 + .30 * math.cos(a), .30 * math.sin(a), h + 1.02 + .40)
            if few: set_tube(s, (-.12, 0, 1.45), (solo.location.x, 0, solo.location.z - rad), .006 if k == 0 else 1e-5)
            else: q = .72 * r; set_tube(s, hook, (ctr.x + q * math.cos(a), q * math.sin(a), ctr.z - math.sqrt(max(0, r * r - q * q)) * .96), .012)
        x4 = beat(4, t); f = max(0, x4 - .10) * (T[4][1] - T[4][0]) if i == 4 else -1
        for k, p in enumerate(pat):
            z = max(.06 + .09 * k, h0(t) + .95 - 4.9 * max(0, f - .12 * k) ** 2) if f >= 0 else -5; p.location = (1.06 - .03 * k, 0, z)
        return cam(t)

    def h0(t): return .16 + .04 * beat(4, t)
    def cam(t):
        a = T; close = ((-3.7, -5.2, 1.7), (-.42, 0, 1.42), 50.)
        far = ((-6, -28, 3.0), (0, 0, 4.0), 42.); fly = lambda q: ((-3.4 + 1.0 * q, -23.0 + 1.6 * q, 5.0), (0, 0, HIGH + 1.6), 50.)
        if line_at(t) == 0: return fly(min(1, t / a[0][1]))
        k = [(0, close), (a[1][0], ((-2.9, -4.3, 1.9), (-.36, 0, 1.75), 50.)), (a[1][0] + .5, ((-1.7, -2.7, 2.5), (-.10, 0, 2.45), 50.)), (a[1][1], ((-1.2, -2.6, 2.4), (-.10, 0, 2.42), 50.)), (a[2][0] + .1, ((-2.6, -5.6, 1.5), (0, 0, 2.4), 45.)),
             (a[2][1], far), (a[3][0] + .5 * (a[3][1] - a[3][0]), ((-3, -28, 2.0), (0, 0, 4.0), 42.)), (a[3][1], ((-2.5, -10.5, .8), (0, 0, 1.3), 42.)), (a[4][0] + .28 * (a[4][1] - a[4][0]), ((3.4, -5.2, .75), (.45, 0, 1.25), 42.)), (a[4][0] + .5 * (a[4][1] - a[4][0]), ((4, -9, .8), (0, 0, 3.0), 38.))]
        c = track(k, t); h = height(t)
        if beat(4, t) > .47 and line_at(t) == 4:
            x = smooth(beat(4, t), .5, 1); up = h - .8; c = (vlerp(c[0], (5, -30, h * .55 + 2), x), vlerp(c[1], (0, 0, h + 4.5), x), lerp(c[2], 40, x))
        if line_at(t) >= 5:
            x = smooth(beat(5, t), .28, .95); e = fly(0); c = (vlerp((-3.4, -6.4, 1.2), e[0], x), vlerp((TWO - .5, 0, 1.75), e[1], x), 50.)
        return c
    return apply


def sec(i, t): return max(0.0, t - P["beats"][i][0]) if i < len(P["beats"]) else 0.0
def hide(e): e.location = (0, 0, -9000)


def walk(d, phase, amp=.55):
    """Leg and arm swing of a person; phase runs 1 per step."""
    s = math.sin(phase * math.pi); d["legL"].rotation_euler = (-amp * s, 0, 0); d["legR"].rotation_euler = (amp * s, 0, 0); d["armL"].rotation_euler = (amp * s, .22, 0); d["armR"].rotation_euler = (-amp * s, -.22, 0)


def grass(n, spread, seed=3, avoid=1.0, z=0.0):
    rng = random.Random(seed); t = [capsule(.02, .11, mat((.12, .36, .05), .9), None, (i * .055 - .08, 0, .05), 6, taper=.2) for i in range(4)]
    for i, o in enumerate(t): o.rotation_euler = (rng.uniform(-.3, .3), (i - 1.5) * .28, 0)
    c = Copies(join(t)); pts = []
    while len(pts) < n:
        x, y = rng.uniform(-spread, spread), rng.uniform(-spread, spread * 1.6)
        if abs(x) > avoid or abs(y) > avoid: pts.append((x, y, z))
    c.set(pts); return c


# ---------------------------------------------------------------- scene 2: stairs to the Moon
def scene_stairs():
    V = P["values"]; T = P["beats"]; W = Sky((.02, .03, .12), (.10, .16, .42), 1.0); sun((.85, -.5, .3), 3.6, reach=60)
    RISE, RUN = .17, .30; stone, edge = mat((.78, .74, .68), .8), mat("yellow", .5, emit=.35)
    step = join([box((1.5, RUN * 1.02, .17), stone, None, (0, 0, -.085), .015), box((1.52, .05, .035), edge, None, (0, -RUN / 2 + .02, -.010))])
    at = lambda k, o=(0, 0, 0): (o[0], o[1] + k * RUN, o[2] + (k + 1) * RISE)
    stairs = Copies(step)
    # set A: the meadow at night, stairs going up and away to a big Moon
    ground = ball(60, mat((.10, .28, .06), .95), None, (0, 0, -60), seg=128); grass(700, 16, avoid=1.2)
    M0 = moon(10.5, None, (3.2, 74, 41.5)); M0.rotation_euler = (.4, .3, 1.0)
    trees = []
    rng = random.Random(5)
    for i in range(16):
        x = rng.choice((-1, 1)) * rng.uniform(5, 16); y = rng.uniform(5, 26); z = -(x * x + y * y) / 120; h = rng.uniform(.8, 1.3); e = empty(None, (x, y, z)); cyl(.14 * h, 1.1 * h, mat("wood", .9), e, (0, 0, .5 * h), seg=10)
        for k in range(3): cyl((1.0 - .24 * k) * h, 1.15 * h, mat((.05, .22, .09), .9), e, (0, 0, (1.4 + .65 * k) * h), seg=18, r2=.05)
    hero = person("orange"); old = person("orange", beard=True); second = person("teal")
    # set B: high above Earth (x = 1000)
    B = Vector((1000, 0, 0)); EB = earth(150, None, B + Vector((0, 60, -190)), 128, tilt=(-.55, .1, 1.9)); rng = random.Random(9)
    puffs = [cloud(B + Vector((rng.uniform(-34, 34), rng.uniform(-8, 90), -33 - rng.uniform(0, 3))), rng.uniform(1.6, 3.2), k) for k in range(34)]
    # set C: the whole trip (x = 2000)
    CC = Vector((2000, 0, 0)); EC = earth(3.0, None, CC + Vector((0, 0, -5.2)), tilt=(.35, 0, 2.4)); MC = moon(.82, None, CC + Vector((0, 0, 6.6)), seg=96)
    line = Copies(join([box((.34, .16, .035), mat((.95, .9, .8), .6, emit=.25), None)])); dot = ball(.17, mat("orange", .4, emit=1.5), seg=20); ring = ball(.30, mat("orange", .4, emit=.6, alpha=.35), seg=20)
    # set D: the top (x = 3000), the Moon above, 14 steps short
    D = Vector((3000, 0, 0)); miss = int(round(V["missing"])); MD = moon(16, None, D + Vector((0, 7 * RUN + (miss + 1) * RUN + 6.5, (7 + miss + 1) * RISE + 14.8)), craters=420, seg=220, seed=7)
    ghost = join([box((1.5, RUN * 1.0, .15), mat("red", .4, emit=1.4, alpha=.50), None, (0, 0, -.085), .015)]); gh = Copies(ghost); ED = earth(20, None, D + Vector((-6, -40, -75)), tilt=(.2, .3, 1.2))

    def ground_shot(t, who, x):  # x 0..1: how far into the opening push
        W.set((.012, .02, .09), (.10, .17, .42), .9, 1.25, .42, amb=(.20, .26, .48)); hide(old["root"]); stairs.set([at(k) for k in range(210)]); gh.set([])
        k = max(0.0, x); st = int(k); f = smooth(k - st, .25, .95); who["root"].location = (0, -.62 + (st + f) * RUN + (.30 if st + f > 0 else 0) * min(1, k), 0 if k <= 0 else RISE * (st + f + min(1, k)) - RISE * .0 + .05 * math.sin(f * math.pi)); who["root"].rotation_euler = (0, 0, math.pi)
        walk(who, k if k > 0 else 0, .5 if k > 0 else 0)
        y, z = who["root"].location[1], who["root"].location[2]
        return ((1.05 - .10 * t, y - 5.6 + .06 * t, z + .62), (.42, y + 1.2, z + 2.92), 35.)

    def apply(t):
        i = line_at(t); dot.location = ring.location = (0, 0, -9000); line.set([]); hide(second["root"]); hero["head"].rotation_euler = (-.35, 0, 0)
        if i <= 1:
            x = max(0.0, t - (T[0][1] - 1.4)); c = ground_shot(t, hero, x); hero["head"].rotation_euler = (-.42 * smooth(t, .1, .9), 0, .22 * math.sin(t * 2.4) * (x <= 0)); hero["armR"].rotation_euler = hero["armR"].rotation_euler if x > 0 else (-2.5 * smooth(t, .35, .8) * (1 - smooth(t, 1.9, 2.4)), 0, 0)
            return c
        if i == 2:
            W.set((.004, .008, .05), (.05, .20, .62), .5, .9, .30, amb=(.18, .24, .42)); k = sec(2, t) * 5; hide(old["root"]); hide(hero["root"]); gh.set([]); stairs.set([tuple(B + Vector(at(j))) for j in range(-90, 60)])
            f = k % 1; n = int(k); hero["root"].location = B + Vector((0, (k % 40) * RUN, ((k % 40) + 1) * RISE + .04 * abs(math.sin(k * math.pi)))); hero["root"].rotation_euler = (0, 0, math.pi); walk(hero, k, .7); p = hero["root"].location
            q = beat(2, t); return (tuple(p + Vector((-3.0 - q, 2.6 + 1.2 * q, 3.0 + 1.3 * q))), tuple(p + Vector((.5, -.3, -.35))), 32.)
        if i == 3:
            W.set((.002, .003, .012), (.006, .010, .04), 1.0, .5, .5, amb=(.10, .12, .22)); hide(hero["root"]); hide(old["root"]); gh.set([]); stairs.set([]); line.set([tuple(CC + Vector((0, 0, -2.1 + .062 * k))) for k in range(128)])
            x = min(1, count(t) / V["steps"]); dot.location = ring.location = CC + Vector((0, -.18, lerp(-2.1, 5.75, x))); ring.scale = [1 + .3 * math.sin(t * 9)] * 3; EC.rotation_euler = (.35, 0, 2.4 + t * .25); q = beat(3, t)
            return (tuple(CC + Vector((lerp(-3, 1.5, q), -lerp(31, 29.5, q), 2.2))), tuple(CC + Vector((0, 0, 2.0))), 42.)
        if i == 4 or (i == 5 and beat(5, t) < .42):
            W.set((.002, .003, .012), (.006, .010, .04), 1.0, 1.0, .5, amb=(.40, .42, .56)); hide(hero["root"]); stairs.set([tuple(D + Vector(at(k))) for k in range(-120, 8)]); q = sec(4, t); up = min(7.0, q * 2.2); st = int(up); f = smooth(up - st, .1, .9); u = min(7, st + f)
            old["root"].location = D + Vector((0, u * RUN, (u + 1) * RISE)); old["root"].rotation_euler = (0, 0, math.pi if i == 4 else math.pi - 2.6 * smooth(beat(5, t), 0, .25)); walk(old, up, .5 if up < 7 else 0)
            old["head"].rotation_euler = (-.4 * smooth(beat(4, t), .5, .62), 0, 0); n = int(round(count(t))) if i == 4 else miss; gh.set([tuple(D + Vector(at(8 + k))) for k in range(n)])
            if i == 5: old["head"].rotation_euler = (.35, 0, 0)
            p = D + Vector((0, 7 * RUN, 8 * RISE)); b4 = beat(4, t)
            if i == 4: return track([(0, (tuple(p + Vector((3.2, -4.2, .8))), tuple(p + Vector((0, -.6, .35))), 36.)), (T[4][0] + .55 * (T[4][1] - T[4][0]), (tuple(p + Vector((3.4, -3.4, .9))), tuple(p + Vector((0, .1, .7))), 36.)), (T[4][1], (tuple(p + Vector((6.8, -3.2, 1.4))), tuple(p + Vector((0, 1.7, 1.55))), 34.))], t) if b4 > .45 else (tuple(p + Vector((3.3, -4.0, .8))), tuple(D + Vector((0, u * RUN, (u + 1) * RISE + .5))), 36.)
            return (tuple(p + Vector((1.3, 3.0, 2.2))), tuple(p + Vector((-.2, -1.0, -.1))), 30.)
        hero["head"].rotation_euler = (-.35 * smooth(beat(5, t), .7, 1), 0, 0); c = ground_shot(0, hero, 0); x = smooth(beat(5, t), .42, 1); back = (1 - x) * 1.3
        hero["root"].location = (0, -.62 - back, 0); walk(hero, back * 3, .5 * min(1, back * 3)); return (vlerp((2.3, -6.6, 1.0), c[0], x), vlerp((.1, .3, 1.6), c[1], x), c[2])
    return apply


# ---------------------------------------------------------------- scene 3: everybody jumps
def scene_jump():
    V = P["values"]; T = P["beats"]; W = Sky((.10, .06, .30), (.95, .42, .40), .0, .9); sun((.75, -.45, .4), 4.0, reach=70)
    RP = 9.0; J = Vector((500, 0, 0)); planet = empty(None, J); E = earth(RP, planet, seg=128, tilt=(1.15, .0, 1.75)); rng = random.Random(4); S = .62
    puffs = [cloud((0, 0, 0), .55, k) for k in range(9)]
    for k, c in enumerate(puffs): a = k * .7 + .4; c.parent = planet; q = RP + 1.4 + .5 * (k % 3); c.location = (q * math.sin(a) * (1 if k % 2 else -1), -q * .25 + k * .45, q * math.cos(a) - .9 * (k % 2)); c.scale = [.9] * 3
    ppl = []; n = 620; half = .62
    for k in range(n * 2):
        z = 1 - (1 - math.cos(half)) * (k + .5) / n; a = k * 2.39996 + rng.uniform(-.1, .1); q = math.sqrt(1 - z * z); v = Vector((q * math.cos(a), q * math.sin(a), z))
        if len(ppl) < n: ppl.append((v, rng.uniform(-.5, .5), rng.uniform(.88, 1.10), rng.uniform(-1, 1), k))
    late = min(range(n), key=lambda k: (ppl[k][0] - Vector((.10, -.36, .92)).normalized()).length)
    shown = Copies(join([ball(.001, mat("red"))])); down = [Copies(crowd_mesh(c), turned=True) for c in SHIRTS]; up = [Copies(crowd_mesh(c, True), turned=True) for c in SHIRTS]
    # the true-scale shot at the world's centre: 1 unit = 1e-10 m. A molecule 3.65 units wide and, beside it, the distance Earth moves
    mv = V["moved"] / 1e-10; mol = ball(V["molecule"] / 1e-10 / 2, mat((.10, .45, .95), .25), None, (0, 0, 0), seg=96); rad = V["molecule"] / 1e-10 / 2
    bar = [box((mv * .25, mv * .25, mv), mat("red", .4, emit=1.2), None, (0, -rad - mv * 1.2, 0)), box((mv * 1.1, mv * .25, mv * .12), mat("white", .4, emit=.9), None, (0, -rad - mv * 1.2, mv * .56)), box((mv * 1.1, mv * .25, mv * .12), mat("white", .4, emit=.9), None, (0, -rad - mv * 1.2, -mv * .56))]
    zoom = [mesh_ob(torus(1, .012), mat("white", .4, emit=.8), None, (0, -rad - mv * 1.2, 0)) for _ in range(4)]
    for k, o in enumerate(zoom): o.scale = [mv * 4.5 * 9 ** (k + 1) / 3] * 3; o.rotation_euler = (math.pi / 2, 0, 0)
    others = [ball(rad, mat(c, .25), None, loc, seg=48) for c, loc in (((.95, .25, .15), (4.6, 7, 4.2)), ((.10, .45, .95), (-5.2, 9, 5.5)), ((.95, .25, .15), (-4.6, 6, -4.8)), ((.10, .45, .95), (4.8, 10, -5.6)))]

    def place(height, squat, arms, look=None, solo=0.0, t=None):  # t: everybody hops about impatiently
        A, B = [[] for _ in down], [[] for _ in up]
        for k, (v, tw, sc, r, _) in enumerate(ppl):
            hh = height * (1 + .10 * r) if k != late else solo + height * 1.0; hop = 0 if t is None or k % 3 else abs(math.sin(t * 6.5 + k)); hh += .22 * hop * min(1, 1.2 * (t or 0)); z = v; y = Vector((math.sin(tw), math.cos(tw), 0)); x = y.cross(z).normalized(); y = z.cross(x); s = S * sc
            if look is not None and k != late: d = (ppl[late][0] - v); y2 = -(d - z * d.dot(z)); y2 = y2.normalized() if y2.length > 1e-4 else y; y = (y * (1 - look) + y2 * look).normalized(); x = y.cross(z)
            sq = 1 - .28 * squat if k != late or solo <= 0 else 1; o = v * (RP + hh); M = Matrix(((x.x * s, y.x * s, z.x * s * sq, o.x), (x.y * s, y.y * s, z.y * s * sq, o.y), (x.z * s, y.z * s, z.z * s * sq, o.z), (0, 0, 0, 1)))
            M = Matrix.Translation(planet.location) @ M; (B if (hop and k % 6 == 0) or (arms and k != late) or (k == late and (solo > .02 or height > .05)) else A)[k % 8].append(M)
        for c, a in zip(down + up, A + B): c.set(a)

    def apply(t):
        i = line_at(t); macro = i == 3
        for o in [mol] + bar + others + zoom: o.hide_render = not macro
        planet.location = J
        if macro:
            W.set((.03, .05, .16), (.10, .22, .50), .0, 1.0); place(0, 0, False); planet.location = J + Vector((0, 0, -4000)); q = smooth(beat(3, t), .10, .92); d = math.exp(lerp(math.log(17), math.log(mv * 9), q)); cam_ = bpy.context.scene.camera.data; cam_.clip_start = d * .01
            ty = -rad - mv * 1.2; return ((d * .22, ty - d, d * .10), (0, ty, d * .03), 40.)
        bpy.context.scene.camera.data.clip_start = .05; W.set((.10, .09, .42), (1.0, .50, .42), .0, .85, .5, amb=(.62, .52, .66)); H = 2.6
        near = (tuple(J + Vector((1.6 - .25 * min(t, T[0][1]) * (i == 0), -10.6 + .30 * min(t, T[0][1]) * (i == 0), RP + 2.3))), tuple(J + Vector((0, -1.2, RP - .25))), 40.); wide = (tuple(J + Vector((3, -33, RP + 5))), tuple(J + Vector((0, 0, 4.2))), 40.)
        up0 = lambda q: 1.25 * max(0.0, 1 - (q / .55) ** 2)  # q = seconds from the top of the jump
        if i == 0: place(up0(t), 0, t < .5, t=max(0, t - .7) if t > .7 else None); return near
        if i == 1:
            b = beat(1, t); place(0, smooth(b, .70, .95), False, t=t if b < .55 else None); near = (tuple(J + Vector((1.6 - .25 * T[0][1], -10.6 + .30 * T[0][1], RP + 2.3))), near[1], 40.); return track([(T[1][0], near), (T[1][1], (tuple(J + Vector((2.4, -17, RP + 3.4))), tuple(J + Vector((0, 0, RP - 1.4))), 40.))], t)
        if i == 2:
            b = beat(2, t); h = H * (1 - (1 - min(1, b / .75)) ** 2) if b < .75 else H * (1 - .10 * ((b - .75) / .25) ** 2); place(h, max(0, 1 - b * 14), True); planet.location = J + Vector((0, 0, -.9 * smooth(b, 0, .6)))
            place(h, max(0, 1 - b * 14), True); return track([(0, (tuple(J + Vector((2.4, -17, RP + 3.4))), tuple(J + Vector((0, 0, RP - 1.4))), 40.)), (T[2][0] + .3, (tuple(J + Vector((2.4, -17, RP + 3.4))), tuple(J + Vector((0, 0, RP - 1.4))), 40.)), (T[2][1], wide)], t)
        if i == 4:
            b = beat(4, t); f = min(1, b / .16); h = H * .9 * (1 - f * f); hit = sec(4, t) - .16 * (T[4][1] - T[4][0]); planet.location = J + Vector((0, 0, -.9 * (1 - smooth(b, .16, .32)) - (.22 * math.exp(-6 * hit) * math.cos(22 * hit) if hit > 0 else 0)))
            place(h, math.exp(-7 * hit) if hit > 0 else 0, hit < 0); jig = 0 if hit < 0 else .35 * math.exp(-5 * hit) * math.sin(60 * hit)
            return tuple(tuple(x + jig * .3 for x in p) if isinstance(p, tuple) else p for p in track([(0, wide), (T[4][0] + .4, wide), (T[4][1], (tuple(J + Vector((2.0, -14, RP + 3.0))), tuple(J + Vector((0, -.6, RP - .9))), 40.))], t))
        b = beat(5, t); left = P["total"] - t; f = (b - .30) / .24; solo = 1.5 * max(0, 1 - (2 * f - 1) ** 2) if 0 < f < 1 else 0; place(up0(left), smooth(1.0 - left, 0, .35) * (left > .55), left < .5, smooth(b, .26, .38) * (1 - smooth(b, .56, .66)), solo if left > .55 else 0)
        lp = ppl[late][0] * RP + J; mid = (tuple(lp + Vector((.9, -6.4, 1.7))), tuple(lp + Vector((0, 0, .55))), 40.)
        return track([(0, (tuple(J + Vector((2.0, -14, RP + 3.0))), tuple(J + Vector((0, -.6, RP - .9))), 40.)), (T[5][0], (tuple(J + Vector((2.0, -14, RP + 3.0))), tuple(J + Vector((0, -.6, RP - .9))), 40.)), (T[5][0] + .3 * (T[5][1] - T[5][0]), mid), (T[5][0] + .56 * (T[5][1] - T[5][0]), mid), (T[5][1], near)], t)
    return apply


# ---------------------------------------------------------------- scene 4: the ocean and one bucket
def scene_ocean():
    V = P["values"]; T = P["beats"]; W = Sky((.98, .62, .38), (1.0, .84, .62), 0, .95); lamp = sun((.80, -.45, .4), 3.8, reach=45); SZ, DEEP = 9.0, 3.2
    glass = mat((.02, .24, .55), .12, alpha=.80, spec=.8); sand, rock = mat((.86, .66, .36), .95), mat((.62, .50, .36), .95); rng = random.Random(2); rng2 = random.Random(9); BED = -2.0
    box((SZ + .5, SZ + .5, .7), mat((.55, .36, .20), .95), None, (0, 0, -DEEP - .65), .10); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=60, size=SZ / 2)
    for v in bm.verts: v.co.z = -DEEP + .12 + .42 * (noise.noise(v.co * .45) + .5) + (.5 if abs(v.co.x) > 3.4 and v.co.y > 1 else 0) * .6
    mesh_ob(bm, sand)
    for k in range(16): o = ball(rng.uniform(.10, .26), rock, None, (rng.uniform(-4, 4), rng.uniform(-3.9, 4), -DEEP + .35), scale=(1.2, 1, .8), seg=10)
    for k in range(20):  # coral and weed
        x, y = rng.uniform(-4.1, 4.1), rng.uniform(-4.2, 4); c = rng.choice(["pink", "orange", "purple", "green", "green"]); e = empty(None, (x, y, -DEEP + .3))
        for j in range(4): capsule(.05, rng.uniform(.3, .7), mat(c, .7), e, ((j - 1.5) * .11, 0, .3), 8).rotation_euler = (0, (j - 1.5) * .3, 0)
    # what is left when one person has finished after trillions of years: a dry floor to the horizon
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=120, y_segments=120, size=60)
    for v in bm.verts: v.co.z = .30 * noise.noise(v.co * .35) + .9 * smooth(v.co.y, 5, 45) * noise.noise(v.co * .09)
    floor = [mesh_ob(bm, sand, None, (0, 45, BED)), cyl(2500, .002, sand, None, (0, 0, BED - .3), seg=256)]
    for k in range(40): floor.append(ball(rng2.uniform(.12, .55), rock, None, (rng2.uniform(-9, 9), rng2.uniform(-2, 24), BED + .05), scale=(1.2, 1, .7), seg=12))
    for k in range(26):
        x, y = rng2.uniform(-7, 7), rng2.uniform(-1.5, 16); c = rng2.choice(["pink", "orange", "purple", "green"])
        for j in range(4): o = capsule(.05, rng2.uniform(.3, .7), mat(c, .7), None, (x + (j - 1.5) * .11, y, BED + .3), 8); o.rotation_euler = (0, (j - 1.5) * .3, 0); floor.append(o)
    # the open sea of the question and the first lines: water to the horizon
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=150, y_segments=150, size=60); open_ = mesh_ob(bm, mat((.02, .33, .62), .16, spec=.7), None, (0, 45, 0)); owave = [v.co.copy() for v in open_.data.vertices]
    far = cyl(2500, .002, mat((.02, .33, .62), .16, spec=.7), None, (0, 0, -.13), seg=256)
    fish = []
    for k in range(12):
        e = empty(); c = rng.choice(["orange", "yellow", "red", "teal"]); ball(.17, mat(c, .4), e, scale=(1.5, .55, 1), seg=14); f = cyl(.13, .20, mat(c, .4), e, (.32, 0, 0), seg=4, r2=.02); f.rotation_euler = (0, -math.pi / 2, 0); f.scale = (1, .3, 1)
        for s in (-1, 1): ball(.026, mat("black", .1), e, (-.17, s * .075, .04), seg=8)
        fish.append((e, rng.uniform(-3.4, 3.4), rng.uniform(-3.8, 3.4), rng.uniform(-2.2, -.7), rng.uniform(.25, .7) * rng.choice((-1, 1)), rng.uniform(0, 6)))
    whale = empty(); wb = mat((.10, .20, .38), .45); ball(.85, wb, whale, scale=(1.75, .95, .85), seg=36); ball(.80, mat((.80, .85, .90), .5), whale, (-.12, 0, -.13), scale=(1.60, .90, .80), seg=32); tl = capsule(.24, .9, wb, whale, (1.65, 0, .22), 18, taper=.6); tl.rotation_euler = (0, 1.25, 0)
    for s in (-1, 1): ball(.42, wb, whale, (2.28, s * .34, .42), scale=(.62, 1, .20), seg=16).rotation_euler = (0, 0, s * .5); ball(.35, wb, whale, (-.35, s * .85, -.35), scale=(.6, 1, .20), seg=16); ball(.055, mat("black", .1), whale, (-1.12, s * .60, .12), seg=12)
    # the water: a block whose top moves, with small waves
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=40, y_segments=40, size=SZ / 2); top = mesh_ob(bm, mat((.03, .38, .68), .10, alpha=.90, spec=.8)); flat = [v.co.copy() for v in top.data.vertices]
    sides = box((SZ - .02, SZ - .02, 1), glass)
    pier = empty(None, (0, 0, 0)); plank = mat((.50, .28, .13), .85)
    for k in range(9): box((1.5, .30, .10), plank, pier, (0, -SZ / 2 - 1.2 + .33 * k, .52), .015)
    for x in (-.6, .6):
        for y in (-SZ / 2 + .15, -SZ / 2 + 1.35): cyl(.08, DEEP + .5, plank, pier, (x, y, -DEEP / 2 + .25), seg=12)
    hero = person("orange"); beards = person("orange", beard=True)
    def bucket(parent): b = cyl(.12, .22, mat("red", .4), parent, seg=20, r2=.16); cyl(.140, .02, mat((.05, .45, .80), .1), b, (0, 0, .10), seg=20); return b
    b1, b2 = bucket(None), bucket(None); drop = Copies(join([ball(.055, mat((.06, .50, .85), .1), seg=10)]))
    ring = []
    for row in range(5):
        for k in range(26):
            for side in range(4): u = -SZ / 2 - .3 + (k + .5) / 26 * (SZ + .6) + rng.uniform(-.06, .06); w = SZ / 2 + .75 + row * .58 + rng.uniform(-.1, .1); x, y = ((u, -w), (w, u), (u, w), (-w, u))[side]; (abs(x) > 1.0 or side != 0) and ring.append((x, y, (0, math.pi / 2, math.pi, -math.pi / 2)[side], rng.random()))
    meshes = [crowd_mesh(c) for c in SHIRTS]; crowd = [Copies(m, turned=True) for m in meshes]; pails = Copies(join([cyl(.12, .22, mat("red", .4), None, seg=12, r2=.16)]), turned=True)

    def pose(d, b, t, x):  # x 0..1: one scoop: bend and dip, lift, throw over the shoulder
        dip = smooth(x, 0, .3) * (1 - smooth(x, .3, .55)); thr = smooth(x, .5, .72) * (1 - smooth(x, .82, 1)); d["root"].location = (0, -SZ / 2 + 1.05, .57); d["root"].rotation_euler = (0, 0, math.pi + 2.2 * thr)
        d["body"].rotation_euler = (.75 * dip, 0, 0); a = -1.15 - .25 * dip - .9 * thr
        for k, s in (("armL", .22), ("armR", -.22)): d[k].rotation_euler = (a, s * -.9, 0)
        bpy.context.view_layer.update(); M = d["armL"].matrix_world @ Vector((.10, 0, -.24)); b.location = M + Vector((0, 0, -.05)); b.rotation_euler = (.0, 1.5 * thr, 0); return thr

    def apply(t):
        i = line_at(t); lvl = 0.0; night = 0.0;  h, b = (hero, b1); hide(beards["root"]); b2.location = (0, 0, -9000); T5 = beat(5, t)
        if i == 4: lvl = smooth(beat(4, t), .36, .78)  # empty before the voice says how long it took
        if i == 5: lvl = 1 - smooth(T5, .30, .66)
        sea = i <= 3 or T5 >= SWAP  # open sea; the basin with everybody around it is another shot
        open_.hide_render = far.hide_render = beach.hide_render = not sea
        for o in basin: o.hide_render = sea
        for e, *_ in fish: hide(e) if sea else None
        gone = smooth(beat(3, t), .16, .60) if i == 3 else 0.0; dawn = smooth(beat(3, t), .48, .62) if i == 3 else 0.0  # the last drop is out when the voice has said "trillion years"
        for o in floor: o.hide_render = i != 3
        open_.location.z = 1.5 * BED * gone; far.location.z = -.13 + 1.5 * BED * gone
        if gone > .98: open_.hide_render = far.hide_render = True
        z = -(DEEP + .12) * lvl; amp = .035 * (1 - .6 * lvl); top.hide_render = sides.hide_render = lvl > .995 or sea  # really empty at the end of the line
        if sea:
            for v, p in zip(open_.data.vertices, owave): v.co.z = .06 * (math.sin(p.x * 1.6 + t * 2.4) + math.sin(p.y * 1.3 - t * 1.9 + p.x * .4)) - .05
            open_.data.update()
        for v, p in zip(top.data.vertices, flat): v.co.z = z + amp * (math.sin(p.x * 2.1 + t * 2.4) + math.sin(p.y * 1.7 - t * 1.9))
        top.data.update(); H = max(.02, z + DEEP - .05); sides.scale = (1, 1, H); sides.location = (0, 0, z - H / 2 - .10)  # under the deepest wave, or it shows as dark patches
        scoop = 0
        if i == 0 or (i == 5 and sea): scoop = ((t if i == 0 else t - P["total"]) + .85) % 1.25 / 1.25 if not i == 0 or t < T[0][1] - .3 else 0  # the water is in the air on the first frame
        if i == 1: scoop = (beat(1, t) * 3) % 1 if beat(1, t) < 1 else 0
        elif i == 2 or i == 3 and gone < .97: scoop = (t * (2.2 if i == 2 else 3.0)) % 1
        if i == 3: h, b = beards, b2; hide(hero["root"]); b1.location = (0, 0, -9000)
        thr = pose(h, b, t, scoop); drops = []
        if sea and .60 < scoop < 1:
            f = (scoop - .60) * (.75 if i <= 1 or i == 5 else .4) * 2.0
            for k in range(14): r = random.Random(k + int(t) * 50); drops.append((b.location.x + (1.2 + r.uniform(0, 1.2)) * f * (1.4), b.location.y - (.8 + r.uniform(-.6, .8)) * f * 1.5, b.location.z + (1.7 + r.uniform(-.4, .6)) * f - 4.9 * f * f))
        spin = 0
        if i == 2: spin = beat(2, t) * 5
        if i == 3: spin = 5 + 9 * beat(3, t); night = smooth(beat(3, t), .08, .30)
        day = .5 + .5 * math.cos(spin * math.tau) if i in (2, 3) else 1; day = lerp(lerp(day, 0, night), 1, dawn); A = ((.03, .04, .16), (.16, .12, .34)); B = ((.12, .46, .90), (.98, .78, .56)); W.set(vlerp(A[0], B[0], day), vlerp(A[1], B[1], day), 1 - day, .95, .45, amb=vlerp((.22, .25, .45), (.62, .64, .70), day)); lamp.data.energy = lerp(.9, 3.8, day); lamp.rotation_euler = (.80, -.45 + .5 * math.sin(spin * math.tau) * (1 - dawn), .4)
        for k, (e, x, y, zz, sp, ph) in enumerate(fish if not sea else []):
            xx = ((x + sp * t + 3.6) % 7.2) - 3.6; bed = -DEEP + .62; zf = min(zz, z - .35); flop = zf < bed; e.location = (xx if not flop else x, y, max(bed, zf) + (.18 * abs(math.sin(t * 9 + ph)) if flop else .06 * math.sin(t * 2 + ph))); e.rotation_euler = (1.3 if flop else 0, 0, 0 if sp < 0 else math.pi)
        wx = 1.4 - .5 * math.sin(t * .35); whale.location = (wx, .4, max(-DEEP + .95, min(-1.35, z - .75))); whale.rotation_euler = (.25 * lvl * math.sin(t * 6), .05 * math.sin(t), .25)
        if sea: whale.location = (.35, 3.9, -.10 + .10 * math.sin(t * 1.5)); whale.rotation_euler = (0, .04 * math.sin(t * 1.5), .55)  # it comes up to look
        if gone: whale.location.z = max(BED + .85, whale.location.z + 1.5 * BED * gone); whale.rotation_euler = (.10 * math.sin(t * 5) * gone, whale.rotation_euler[1], .55)
        G = [[] for _ in crowd]; pl = []; arrive = -1 if i < 4 else smooth(beat(4, t), .06, .36) if i == 4 else (1 if T5 < SWAP else -1); pour = smooth(T5, .22, .35) if i == 5 else 0
        if arrive >= 0:
            for k, (x, y, r, u) in enumerate(ring):
                q = min(1, max(0, arrive * 1.6 - u * .6)); q = q * (1 + .25 * math.sin(q * math.pi))
                if q <= .01: continue
                bob = .12 * abs(math.sin(t * 7 + u * 9)) if i == 4 and beat(4, t) > .42 else .02; face = r + math.pi; m = Matrix.Translation((x, y, .25 + bob)) @ Matrix.Rotation(face, 4, "Z") @ Matrix.Diagonal((q, q, q, 1)); G[k % 8].append(m)
                dx, dy = math.sin(face) * .30, -math.cos(face) * .30; pl.append(Matrix.Translation((x + dx * q, y + dy * q, .25 + .37 * q + bob)) @ Matrix.Diagonal((q, q, q, 1)))
                if (i == 4 and beat(4, t) > .42 and (t * 2 + u) % 1 < .30) or (0 < pour < 1 or (i == 5 and .22 < T5 < SWAP)) and k % 2 == 0:
                    f = ((t * 2 + u) % 1) * (.9 if i == 4 else .9); s = -1 if i == 4 else 1; drops.append((x + dx * (1 + 3.4 * f * s), y + dy * (1 + 3.4 * f * s), .70 + 2.0 * f - 4.9 * f * f))
        for c, g_ in zip(crowd, G): c.set(g_)
        pails.set(pl); drop.set(drops)
        base = ((3.4, -9.4, 2.7), (.25, -2.5, 1.0), 40.); wide = ((10.5, -25, 14.0), (0, -.3, -.2), 40.)
        k = [(0, base), (T[1][1], base), (T[2][0] + 1.0, ((5.5, -13, 4.0), (0, .5, .3), 40.)), (T[2][1], ((6.5, -14.5, 4.4), (0, .5, .3), 40.)), (T[3][0], ((2.3, -8.0, 1.9), (.15, -3.4, 1.25), 40.)), (T[3][0] + .5 * (T[3][1] - T[3][0]), ((2.0, -7.8, 1.8), (.1, -3.4, 1.3), 40.)), (T[3][1], ((5, -14.5, 5.0), (0, 0, .6), 40.)), (T[4][0], ((9, -20, 10.0), (0, 0, -.6), 40.)),
             (T[4][0] + .3 * (T[4][1] - T[4][0]), wide), (T[4][1], ((8.0, -23.5, 16.0), (0, -.3, -.4), 40.)), (T[5][0] + SWAP * (T[5][1] - T[5][0]), ((7.0, -22, 15.0), (0, -.3, -.2), 40.)), (T[5][0] + SWAP * (T[5][1] - T[5][0]), ((3.0, -8.6, 2.3), (.2, -2.7, 1.2), 40.)), (T[5][1], base)]
        return track(k, t)
    rim = mat((.74, .50, .22), .95); earthy = mat((.40, .24, .12), .95); SWAP = .72
    beach = box((60, 3.9, DEEP + 1.0), rim, None, (0, -(SZ / 2 + 2.2), -DEEP / 2 - .27), .12); had = set(bpy.data.objects)  # the beach he stands on by the open sea
    for s in (-1, 1): box((SZ + 8.4, 3.9, DEEP + 1.0), rim, None, (0, s * (SZ / 2 + 2.2), -DEEP / 2 - .27), .12); box((3.9, SZ + .6, DEEP + 1.0), rim, None, (s * (SZ / 2 + 2.2), 0, -DEEP / 2 - .27), .12)
    for s in (-1, 1): box((.12, SZ + .5, DEEP - .1), earthy, None, (s * (SZ / 2 + .22), 0, -DEEP / 2 - .12)); box((SZ + .5, .12, DEEP - .1), earthy, None, (0, s * (SZ / 2 + .22), -DEEP / 2 - .12))
    basin = [o for o in bpy.data.objects if o not in had]
    return apply


# ---------------------------------------------------------------- scene 5: everybody in one box (box and houses in true proportion)
def packed(scale):
    """A wall of tightly packed coloured little people, seen from far away: cells with the shirt colours."""
    m = bpy.data.materials.new("packed"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .5; tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"]); cs = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], cs.inputs[0]); r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; e = r.color_ramp.elements; cols = SHIRTS + ["skin", "pink"]
    e[0].position, e[0].color = 0, (*COL[cols[0]], 1); e[1].position, e[1].color = 1 / len(cols), (*COL[cols[1]], 1)
    for k in range(2, len(cols)): x = e.new(k / len(cols)); x.color = (*COL[cols[k]], 1)
    nt.links.new(cs.outputs[0], r.inputs[0]); dk = nt.nodes.new("ShaderNodeMixRGB"); dk.blend_type = "MULTIPLY"; dk.inputs[0].default_value = 1; d2 = nt.nodes.new("ShaderNodeValToRGB"); d2.color_ramp.elements[0].color = (1, 1, 1, 1); d2.color_ramp.elements[0].position = .25; d2.color_ramp.elements[1].color = (.22, .20, .25, 1); d2.color_ramp.elements[1].position = .75
    nt.links.new(vo.outputs["Distance"], d2.inputs[0]); nt.links.new(r.outputs[0], dk.inputs[1]); nt.links.new(d2.outputs[0], dk.inputs[2]); nt.links.new(dk.outputs[0], b.inputs["Base Color"]); return m


def frame_box(s, w, parent=None):
    m = mat("white", .4); e = empty(parent)
    for a in (-1, 1):
        for b in (-1, 1): box((s + w, w, w), m, e, (0, a * s / 2, s / 2 + b * s / 2)); box((w, s + w, w), m, e, (a * s / 2, 0, s / 2 + b * s / 2)); box((w, w, s + w), m, e, (a * s / 2, b * s / 2, s / 2))
    return e


def parasol(parent, loc, r=1.45, high=.85, ribs=8):
    """A round sunshade: striped cloth that hangs down between the ribs, open from below."""
    bm = bmesh.new(); N, M = ribs * 8, 10; rows = []
    for j in range(M + 1):
        a = j / M * 1.35; rows.append([bm.verts.new((r * math.sin(a) / math.sin(1.35) * (1 - .035 * math.sin(k / 8 * math.pi) ** 2 * j / M) * math.cos(k / N * math.tau), r * math.sin(a) / math.sin(1.35) * (1 - .035 * math.sin(k / 8 * math.pi) ** 2 * j / M) * math.sin(k / N * math.tau),
                                                     high * (math.cos(a) - math.cos(1.35)) / (1 - math.cos(1.35)) + (.07 * math.sin(k / 8 * math.pi) ** 2 if j == M else 0))) for k in range(N)])
    for j in range(M):
        for k in range(N): f = bm.faces.new((rows[j][k], rows[j + 1][k], rows[j + 1][(k + 1) % N], rows[j][(k + 1) % N])); f.material_index = (k // 8) % 2
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4); o = mesh_ob(bm, mat("red", .7), parent, loc); o.data.materials.append(mat("white", .7)); ball(.06, mat("white"), o, (0, 0, high + .02), seg=12); return o


def scene_box():
    V = P["values"]; T = P["beats"]; W = Sky((.10, .42, .88), (.70, .90, 1.0), 0, .8); sun((.75, -.45, .35), 3.8, reach=70); rng = random.Random(6)
    # set A: an empty glass box and one person
    A0 = 5.0; ground = cyl(160, 1, mat((.17, .42, .075), .95), None, (0, 0, -.5), seg=96); grass(600, 18, avoid=2.9); frame_box(A0, .13); pane = box((A0, A0, A0), mat((.70, .90, 1.0), .05, alpha=.07, spec=.8), None, (0, 0, A0 / 2 + .02)); hero = person("orange")
    for k in range(9): a = k * .33 - 1.35; cloud((44 * math.sin(a), 60 * math.cos(a), 12 + 7 * (k % 3) + rng.uniform(0, 5)), 2.6, k)
    meshes = [crowd_mesh(c) for c in SHIRTS]; crowd = [Copies(m, turned=True) for m in meshes]; spots = []; n = 7
    for z in range(9):
        for x in range(n):
            for y in range(n): q = (A0 - .75) / (n - 1); spots.append((-A0 / 2 + .375 + x * q + rng.uniform(-.09, .09), -A0 / 2 + .375 + y * q + rng.uniform(-.09, .09), .12 + z * .47, Euler((rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), rng.uniform(0, 6.3))).to_matrix().to_4x4(), rng.random()))
    # set B: the true-size box among houses and towers (1 unit = 10 m), at x = 2000
    B = Vector((2000, 0, 0)); cyl(3000, 1, mat((.20, .42, .12), .95), None, B + Vector((0, 0, -.5)), seg=96); cube = box((1, 1, 1), None, None, B + Vector((0, 0, .5))); cube.data.materials.append(packed(26)); cm = cube.data.materials[0]; vor = next(x for x in cm.node_tree.nodes if x.type == "TEX_VORONOI")
    walls = [mat(c, .8) for c in ((.70, .62, .50), (.60, .34, .22), (.42, .50, .60), (.25, .34, .46), (.75, .52, .26))]; roof = mat((.50, .16, .10), .85); win = mat((.12, .22, .36), .25)
    for k in range(70):
        x, y = rng.uniform(-9, 9), rng.uniform(-6, 12)
        if abs(x) < 3.4 and -4.2 < y < 3.0 or abs(x) < 1.3 and y < 0: continue
        w = rng.uniform(.8, 1.3); box((w, .9, .6), rng.choice(walls), None, B + Vector((x, y, .3))); r = cyl(.82, .5, roof, None, B + Vector((x, y, .85)), seg=4, r2=.0); r.rotation_euler = (0, 0, math.pi / 4); r.scale = (w * .95, .95, 1)
    for k in range(60):  # trees 8 to 14 m
        x, y = rng.uniform(-9, 9), rng.uniform(-6, 12)
        if abs(x) < 2.9 and -3.4 < y < 3: continue
        e = B + Vector((x, y, 0)); s = rng.uniform(.8, 1.4); cyl(.06, .4, mat("wood"), None, e + Vector((0, 0, .2)), seg=8); ball(.36 * s, mat((.12, .36, .08), .95), None, e + Vector((0, 0, .72 * s)), seg=12)
    for k in range(150):  # a city of 60 to 330 m towers around the place where the big box will stand
        a = rng.uniform(0, math.tau); q = rng.uniform(58, 150); x, y = q * math.cos(a), q * math.sin(a)
        if y < -20 and abs(x) < 42: continue
        h = rng.uniform(6, 14) + (rng.random() ** 4) * 20; w = rng.uniform(2.5, 5); box((w, w * rng.uniform(.7, 1.2), h), rng.choice(walls[2:4] + [win]), None, B + Vector((x, y, h / 2)), 0)
    # set C: a beach, the sea and the box falling in (x = 6000, 1 unit = 1 m near the camera; the box is only drawn far away)
    D = Vector((6000, 0, 0)); sea = cyl(2500, .002, mat((.02, .34, .58), .15, spec=.7), None, D + Vector((0, 0, 0)), seg=256); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=80, y_segments=40, size=1)
    for v in bm.verts: x, y = v.co.x * 40, v.co.y * 12 - 8; v.co = Vector((x, y, -.062 * (y - 1.0 + .5 * math.sin(x * .35)) + .05 * noise.noise(Vector((x, y, 0)) * .8)))
    mesh_ob(bm, mat((.80, .58, .28), .95), None, D); sitter = person("teal"); sitter["root"].location = D + Vector((-.9, -4.6, .36)); sitter["root"].rotation_euler = (0, 0, math.pi - .5)
    um = empty(None, D + Vector((-2.9, -1.7, .14))); cyl(.045, 2.6, mat("white"), um, (0, 0, 1.3), seg=12); dome = parasol(um, (0, 0, 2.25)); tw = box((.9, 1.7, .04), mat("yellow", .9), None, D + Vector((-.9, -4.55, .34)), .01)
    big = box((78.2, 78.2, 78.2), None, None, D); big.data.materials.append(packed(.55)); rings = [(ob := mesh_ob(torus(1, .035), mat("white", .4, emit=.3), None, D)) for _ in range(3)]; spray = Copies(join([ball(4.2, mat("white", .8), seg=10)])); f1 = Vector((26, 420, 0))
    hero["head"].rotation_euler = (0, 0, 0)

    def fill(m, t):
        G = [[] for _ in crowd]
        for k in range(max(0, min(len(spots), int(m) + 40))):
            x, y, z, R_, u = spots[k]; q = (m - k) / 40.0
            if q <= -1: continue
            zz = z if q >= 0 else z + (A0 + 3.0) * min(1, -q)
            if q < 0 and zz > A0 + 2.6: continue
            G[k % 8].append(Matrix.Translation((x, y, zz + .28)) @ R_ @ Matrix.Diagonal((.92, .92, .92, 1)) @ Matrix.Translation((0, 0, -.5)))
        for c, g_ in zip(crowd, G): c.set(g_)

    def apply(t):
        i = line_at(t); b = beat(i, t); hero["root"].location = (-1.55, -A0 / 2 - 1.5, 0); hero["root"].rotation_euler = (0, 0, .15); hero["head"].rotation_euler = (0, 0, .25 * math.sin(t * 1.2)); hero["armL"].rotation_euler = (0, .22, 0); hero["armR"].rotation_euler = (0, -.22, 0)
        W.set((.10, .42, .88), (.70, .90, 1.0), 0, .8, .45); base = ((-4.6, -13.6, 2.6), (.1, 0, 2.05), 44.)
        for r_ in rings: r_.hide_render = i != 4
        sset(bpy.context.scene.eevee, use_gtao=not (i == 4 or i == 5 and b < .50))  # so far from the origin it drew rows of dark dashes on the sand
        if i == 0:
            q = 1 - smooth(t, 1.6, 2.4); hero["armR"].rotation_euler = (0, -.22 - 2.0 * q - .3 * math.sin(t * 12) * q, 0); fill(len(spots) + 20, t); return ((-4.6 + .25 * t, -13.6 + .22 * t, 2.6), (.1, 0, 2.05), 44.)
        if i == 1:
            n = count(t); fill(n - 28 * max(0, 1 - n / 60), t); hero["head"].rotation_euler = (-.3 * smooth(b, 0, .15), 0, .9 * smooth(b, 0, .15)); base = ((-4.6 + .25 * T[0][1], -13.6 + .22 * T[0][1], 2.6), base[1], 44.); return track([(T[1][0], base), (T[1][1], ((3.8, -12.6, 5.2), (0, 0, 2.3), 44.))], t)
        if i in (2, 3):
            fill(-60, t); s = V["side_million"] / 10 if i == 2 else count(t) / 10; cube.scale = (s, s, s); cube.location = B + Vector((0, 0 if i == 2 else s / 2 - 2, s / 2)); vor.inputs["Scale"].default_value = min(60, max(14, s * 4.0))
            if i == 2: return (tuple(B + Vector((lerp(-8, -5, b), -16, lerp(3.4, 4.6, b)))), tuple(B + Vector((0, 0, 1.4))), 40.)
            q = smooth(b, 0, .50); d = 17 + (s - V["side_million"] / 10) * 3.35; return (tuple(B + Vector((-.30 * d + 20 * smooth(b, .5, 1), -.93 * d, .26 * d))), tuple(B + Vector((0, s / 2 - 2, s * .46))), 40.)
        if i == 4 or b < .50:
            fill(-60, t); f = sec(4, t); hitT = .30 * (T[4][1] - T[4][0]); z = 40 + 240 * (1 - (f / hitT) ** 2) if f < hitT else max(-60, 40 - 95 * smooth((f - hitT) / 2.6)); big.location = D + f1 + Vector((0, 0, z)); big.rotation_euler = (.10 * min(1, f), .06 * min(1, f), .5)
            h = f - hitT; sp = []
            for k, r_ in enumerate(rings): q = max(.01, h - .5 * k); r_.location = D + f1 + Vector((0, 0, .3)); r_.scale = (46 + 38 * q, 46 + 38 * q, 60 / (1 + q)) if h > .5 * k else (.001, .001, .001)
            if 0 < h < 3.2:
                for k in range(90): r = random.Random(k); a = r.uniform(0, math.tau); v = r.uniform(18, 52); q = 50 + r.uniform(6, 22) * h; sp.append(tuple(D + f1 + Vector((q * math.cos(a), q * math.sin(a), v * h - 14 * h * h))))
            spray.set([p for p in sp if p[2] > 0]); sitter["head"].rotation_euler = (0, 0, .15 * math.sin(t * 2)); 
            c = (tuple(D + Vector((.2, -12.5, 1.9))), tuple(D + Vector((-.35, 0, 2.9))), 34.)
            if i == 5: q = smooth(b, 0, .35); c = (vlerp(c[0], tuple(D + Vector((.4, -7.4, 1.25))), q), vlerp(c[1], tuple(D + Vector((-.9, -3.4, .95))), q), 36.); sitter["armL"].rotation_euler = (0, .22 + .9 * q, 0); sitter["armR"].rotation_euler = (0, -.22 - .9 * q, 0)
            return c
        spray.set([]); fill(len(spots) + 20, t); x = smooth(b, .5, 1); hero["armR"].rotation_euler = (0, -2.22 - .3 * math.sin((t - P["total"]) * 12), 0); return (vlerp((-3.0, -8.0, 1.5), base[0], x), vlerp((-1.3, -3.6, 1.0), base[1], x), 44.)
    return apply


def torus(R_, r):
    bm = bmesh.new(); N, M = 64, 10; vs = [[bm.verts.new(((R_ + r * math.cos(b)) * math.cos(a), (R_ + r * math.cos(b)) * math.sin(a), r * math.sin(b))) for b in (k * math.tau / M for k in range(M))] for a in (j * math.tau / N for j in range(N))]
    for j in range(N):
        for k in range(M): bm.faces.new((vs[j][k], vs[(j + 1) % N][k], vs[(j + 1) % N][(k + 1) % M], vs[j][(k + 1) % M]))
    return bm


# ---------------------------------------------------------------- scene 6: the Moon in pizza
def pizza_mesh():
    rng = random.Random(1); o = [cyl(.48, .05, mat((.80, .46, .16), .8), None, (0, 0, .025), seg=28)]; t = mesh_ob(torus(.45, .055), mat((.72, .36, .10), .8), None, (0, 0, .055)); o.append(t); o.append(cyl(.43, .03, mat((1.0, .66, .13), .45), None, (0, 0, .062), seg=28)); o.append(cyl(.445, .02, mat((.75, .08, .03), .6), None, (0, 0, .058), seg=28))
    for k in range(8): a = k * 2.4; q = .30 * math.sqrt((k + .4) / 8) * 1.15; o.append(cyl(.078, .025, mat((.72, .05, .03), .5), None, (q * math.cos(a), q * math.sin(a), .082), seg=14))
    for k in range(6): a = k * 1.9 + .8; q = .12 + .045 * k; o.append(ball(.03, mat("green", .7), None, (q * math.cos(a), q * math.sin(a), .085), scale=(1.4, .7, .5), seg=8))
    return join(o, "pizza")


def scene_pizza():
    V = P["values"]; T = P["beats"]; W = Sky((.004, .004, .02), (.03, .02, .10), 1.0, .6); sun((.80, -.55, .35), 4.0, reach=60); RM = 7.0; M = moon(RM, None, (0, 0, -RM), craters=260, seg=400, seed=12, deep=.16, dark=.72, flat=.05); M.rotation_euler = (.2, .1, .4)
    me = pizza_mesh(); piz = Copies(me, turned=True); N = 1050; size = RM * math.sqrt(4 * math.pi / N) * 1.07; pts = []
    for k in range(N): z = 1 - 2 * (k + .5) / N; a = k * 2.399963; q = math.sqrt(1 - z * z); pts.append(Vector((q * math.cos(a), q * math.sin(a), z)))
    hero = person("orange"); hero["root"].rotation_euler = (0, 0, .15); mates = [person(c) for c in ("teal", "purple", "yellow", "red")]; E = earth(5.0, None, (23, 67, -1.5), tilt=(.3, 0, 3.6)); ec = cyl(.001, .001, mat("red"))
    G = Vector((800, 0, 0)); ground = cyl(150, 1, mat((.14, .36, .09), .95), None, G + Vector((0, 0, -.5)), seg=96); stack = Copies(join([o for o in [cyl(.42, .10, mat((.80, .50, .20), .8), None, (0, 0, .05), seg=22, bevel=.02), cyl(.39, .02, mat((1.0, .62, .10), .5), None, (0, 0, .105), seg=22), cyl(.40, .02, mat((.75, .08, .03), .5), None, (0, 0, .095), seg=22)]]))
    for k in range(9): cloud(G + Vector(((-1) ** k * (6 + 4 * (k % 4)), 24 + 5 * (k % 3), 7 + 6.5 * k)), 1.8, k)
    for k in range(7): ball(1, mat((.17 + .02 * (k % 3), .42, .10), .95), None, G + Vector((-60 + 20 * k, 85 + 8 * (k % 2), -4)), scale=(18, 14, 9 + 3 * (k % 3)), seg=32)
    holds = link(bpy.data.objects.new("held", me)); holds.scale = (.42,) * 3; mg = moon(8, None, G + Vector((9, 120, 62)), craters=90, seg=80); towers = [(-1.35, .55), (1.45, .35), (-2.75, 2.2), (2.95, 2.3), (.25, 3.6)]

    def lay(n, gone=0.0):
        out = []
        for k in range(min(N, int(n) + 14)):
            age = (n - k) / 14 + 1; s = min(1, age); s *= 1 + .35 * math.sin(math.pi * s)
            if gone: s *= 1 - smooth(gone * 1.35 - .35 * (1 - k / N) , 0, .35)
            if s <= .01 or k == 0 and False: continue
            v = pts[k]; h = 1.000 + .10 * (1 - min(1, age)); x = Vector((0, 0, 1)).cross(v); x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0)); y = v.cross(x); w = size * s; o = v * RM * h + Vector((0, 0, -RM))
            out.append(Matrix(((x.x * w, y.x * w, v.x * w, o.x), (x.y * w, y.y * w, v.y * w, o.y), (x.z * w, y.z * w, v.z * w, o.z), (0, 0, 0, 1))))
        piz.set(out)

    def apply(t):
        i = line_at(t); b = beat(i, t); E.location.x = 23 + 24 * (smooth(beat(1, t), 0, .7) - smooth(beat(5, t), .3, .9)); E.rotation_euler = (.3, 0, 3.6 + .05 * t); hero["root"].scale = (.82,) * 3; idle = .12 * math.sin(t * 2)
        first = lambda t: ((-1.4 + .16 * t, -6.6 + .25 * t, 1.25 - .03 * t), (0, 0, .22), 40.); W.set((.004, .004, .02), (.03, .02, .11), 1.0, .6, .5, amb=(.22, .22, .34))
        if i != 4: stack.set([]); hero["root"].location = (0, 0, .02 if i in (0, 5) and (i == 0 or b > .85) else .10); hero["head"].rotation_euler = (0, 0, idle); hero["armL"].rotation_euler = (-1.0, .1, 0); hero["armR"].rotation_euler = (-1.0, -.1, 0)
        for m in mates: m["root"].location = (0, 0, -9000)
        holds.location = (0, -.27, .47 if i in (0, 5) else .51) if i != 4 else (0, 0, -9000); holds.rotation_euler = (.35 + .12 * math.sin(t * 5), 0, t * .8)
        if i == 0: lay(N + 20); hero["root"].location = (0, 0, .02 + .16 * abs(math.sin(t * 4.2)) * (.3 < t < 1.8)); holds.location.z += hero["root"].location[2]; return first(t)
        base = first(T[0][1])
        if i == 1: lay(lerp(-1, 40, smooth(b, .02, 1))); return track([(T[1][0], base), (T[1][1], ((-2.2, -11, 4.0), (0, 0, -.9), 40.))], t)
        if i == 2: lay(lerp(40, 62, b)); return track([(0, ((-2.2, -11, 4.0), (0, 0, -.9), 40.)), (T[2][0], ((-2.2, -11, 4.0), (0, 0, -.9), 40.)), (T[2][1], ((-4, -29, 4), (0, 0, -6.2), 40.))], t)
        wide = ((4, -33, 2), (0, 0, -6.6), 40.)
        if i == 3: lay(lerp(62, N, smooth(b, 0, .80))); return track([(0, ((-4, -29, 4), (0, 0, -6.2), 40.)), (T[3][0], ((-4, -29, 4), (0, 0, -6.2), 40.)), (T[3][1], wide)], t)
        if i == 4:
            W.set((.10, .36, .85), (.72, .90, 1.0), 0, .85, .40); lay(-20); q = smooth(b, .03, .55); H = 60 * q ** 2 * 1.0 + 3 * smooth(b, 0, .1); st = []
            for k, (x, y) in enumerate([(0, 0)] + towers):
                m = hero if k == 0 else mates[(k - 1) % 4]; px = (x - .95, y - .55, 0) if k == 0 else (x + (.80 if x < 0 else -.80) * (-1 if k > 2 else 1), y - .3, 0)
                if k <= 4: m["root"].location = G + Vector(px); m["root"].rotation_euler = (0, 0, .15 + .4 * (px[0] < x) - .2); m["head"].rotation_euler = (-.55 * smooth(b, .05, .3), 0, 0); m["armL"].rotation_euler = (0, .22, 0); m["armR"].rotation_euler = (0, -.22, 0)
                nn = int(H / .118) if k == 0 else int(H * .92 / .118)
                st += [tuple(G + Vector((x + .035 * math.sin(j * 1.7 + k), y + .035 * math.cos(j * 2.3), j * .118))) for j in range(nn)]
            stack.set(st); lo = (tuple(G + Vector((-2.0, -7.6, 1.5))), tuple(G + Vector((-.1, 0, 1.55))), 34.); hi = (tuple(G + Vector((-3.6, -11.0, 1.0))), tuple(G + Vector((0, 4, 6.4))), 24.); return track([(0, lo), (T[4][0] + .12 * (T[4][1] - T[4][0]), lo), (T[4][0] + .55 * (T[4][1] - T[4][0]), hi), (T[4][1], (tuple(G + Vector((-3.9, -12.0, 1.0))), tuple(G + Vector((0, 4, 7.0))), 24.))], t)
        lay(N + 20, smooth(b, .05, .62)) if b < .66 else lay((N + 20) * smooth(b, .74, .99) ** 2 * (b > .74) - 20 * (b <= .74)); return track([(0, wide), (T[5][0], wide), (T[5][0] + .35 * (T[5][1] - T[5][0]), wide), (T[5][1], first(0))], t)
    return apply


sys.modules["sim_scenes"] = sys.modules[__name__]  # Blender runs this file as __main__; the second six use the same kit and the same plan
import sim_scenes2 as S2
SCENES = {"cow": scene_cow, "stairs": scene_stairs, "jump": scene_jump, "ocean": scene_ocean, "box": scene_box, "pizza": scene_pizza,
          "mice": S2.scene_mice, "spoon": S2.scene_spoon, "noodle": S2.scene_noodle, "popcorn": S2.scene_popcorn, "cloud": S2.scene_cloud, "ants": S2.scene_ants}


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
