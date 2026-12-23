"""Procedural 3D space clips rendered by Blender (headless), for facts Shorts about space / Earth.

Run inside Blender:
  blender -b --factory-startup -P src/blender_scenes.py -- --scene planet_spin --planet saturn --seconds 5 --out clip.mp4 --seed 3
Writes a 1080x1920 30 fps H.264 clip (no audio). Everything is procedural (no downloads, no third-party assets).

Speed (4 CPUs, no GPU): Eevee on Mesa llvmpipe (needs libEGL: apt libegl1 libegl-mesa0), rendered at --scale of
1080x1920 and --fps frames per second, then ffmpeg upscales (lanczos) and frame-blends to 30 fps. Measured on 4 CPUs,
5 s clip: Blender 4.0 (Ubuntu 24.04, legacy Eevee, 12 fps, 4 TAA samples) 29-52 s; Blender 5.0 (Ubuntu 26.04 = GitHub
ubuntu-latest, EEVEE Next, scene shadows off, 8 fps, 2 samples) ~53 s for the heaviest scene (Earth). --engine cycles works but is far too slow without a
denoiser (~25 s per frame), so it's for manual use only. The wrapper src/blender3d.py picks the defaults.
"""
import math, os, random, shutil, subprocess, sys, tempfile, time

SCENES = ["planet_spin", "starfield_fly", "black_hole", "sun_surface", "earth_core_cutaway", "moon_orbit", "comet", "nebula"]
PLANETS = ["earth", "mars", "saturn", "jupiter", "moon", "blue", "venus", "neptune"]


def parse(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, choices=SCENES)
    ap.add_argument("--planet", default="earth", choices=PLANETS)
    ap.add_argument("--shot", default="wide", choices=["wide", "close"], help="planet_spin: whole planet or a close pass over the limb")
    ap.add_argument("--seconds", type=float, default=5.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--scale", type=float, default=0.5, help="render size as a share of 1080x1920")
    ap.add_argument("--landscape", action="store_true", help="1920x1080 (long-form). The camera sensor fits the wider side, so the\n"
                    "narrow side keeps the portrait framing of the subject and the shot just gets wider")
    ap.add_argument("--fps", type=int, default=0, help="rendered frames per second (ffmpeg blends up to 30); 0 = 12 on Eevee "
                                                         "legacy (Blender 4.0/4.1), 8 on EEVEE Next (4.2+/5.x, ~2x slower per frame)")
    ap.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    ap.add_argument("--samples", type=int, default=0, help="0 = engine default")
    ap.add_argument("--loop", action="store_true", help="long library shot (src/blender_library.py): the camera goes out and comes back, spins are\n"
                    "whole turns, so the last frame runs into the first one")
    ap.add_argument("--cam", default="", help="other camera path for the scene: x,y,z;x,y,z;target x,y,z;lens mm")
    ap.add_argument("--speed", type=float, default=1.0, help="share of the normal motion per second (spin, flight); with --loop spins round to whole turns")
    ap.add_argument("--piece", default="", help="i/n: render only this part of the frames, encoded as they are (join in blender_library.py finishes them)")
    ap.add_argument("--frame", type=float, default=None, help="render only this point (0-1) of the clip to --out as PNG")
    return ap.parse_args(argv)


# ---------------------------------------------------------------- node helpers
def nodes(mat_or_world):
    mat_or_world.use_nodes = True
    nt = mat_or_world.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return nt


def N(nt, kind, *links, **kw):
    """Add node `kind`; kw: input socket values by name (or index via _0, _1) and node attributes (attr__x)."""
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith("attr__"):
            setattr(n, k[6:], v); continue
        sock = n.inputs[int(k[1:])] if k[0] == "_" and k[1:].isdigit() else n.inputs[k.replace("_", " ")]
        if hasattr(v, "bl_idname") or hasattr(v, "node"):  # a socket: link it
            nt.links.new(v, sock)
        else:
            if isinstance(v, tuple) and len(v) == 3 and len(getattr(sock, "default_value", ())) == 4: v = v + (1.0,)
            sock.default_value = v
    return n


def L(nt, a, b): nt.links.new(a, b)


def ramp(nt, fac, stops, interp="LINEAR"):
    """Color ramp node on `fac` with stops [(pos, (r,g,b,a) or (r,g,b))]."""
    r = nt.nodes.new("ShaderNodeValToRGB"); L(nt, fac, r.inputs[0])
    cr = r.color_ramp; cr.interpolation = interp
    while len(cr.elements) > 1: cr.elements.remove(cr.elements[-1])
    for i, (p, c) in enumerate(stops):
        c = tuple(c) + (1.0,) * (4 - len(c))
        e = cr.elements[0] if i == 0 else cr.elements.new(p)
        e.position = p; e.color = c
    return r


def math_(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L(nt, v, n.inputs[i])
    return n.outputs[0]


def mix_col(nt, fac, a, b, blend="MIX"):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
    for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, tuple): sock.default_value = tuple(v) + (1.0,) * (4 - len(v))
        else: L(nt, v, sock)
    return n.outputs[2]


def out_mat(nt, shader):
    o = nt.nodes.new("ShaderNodeOutputMaterial"); L(nt, shader, o.inputs["Surface"]); return o


def mat(name, blend=None, cull=False):
    """blend="BLEND": sorted transparency without a depth prepass (additive glows never hide what's behind them);
    cull=True for closed shells (atmosphere, clouds, glow spheres) so the far side isn't added twice."""
    import bpy
    m = bpy.data.materials.new(name)
    if blend:
        sset(m, blend_method=blend, surface_render_method="BLENDED", shadow_method="NONE", use_transparent_shadow=True,
             show_transparent_back=True, use_transparency_overlap=True, use_backface_culling=cull)
    return m


def emit_add(nt, color, strength):
    """Additive glow: Transparent + Emission (no occlusion of what's behind)."""
    e = N(nt, "ShaderNodeEmission", Color=color, Strength=strength)
    t = N(nt, "ShaderNodeBsdfTransparent")
    return N(nt, "ShaderNodeAddShader", _0=t.outputs[0], _1=e.outputs[0]).outputs[0]


def coord(nt, which="Object", offset=(0, 0, 0), scale=1.0):
    tc = N(nt, "ShaderNodeTexCoord")
    if offset == (0, 0, 0) and scale == 1.0: return tc.outputs[which]
    mp = N(nt, "ShaderNodeMapping", Vector=tc.outputs[which], Location=offset, Scale=(scale,) * 3)
    return mp.outputs[0]


def light_fac(nt, sun_dir):
    """0..1: how much the surface faces the sun (for night-side lights / lit atmosphere)."""
    g = N(nt, "ShaderNodeNewGeometry")
    dp = N(nt, "ShaderNodeVectorMath", attr__operation="DOT_PRODUCT", _0=g.outputs["Normal"], _1=sun_dir)
    return dp.outputs["Value"]


# ---------------------------------------------------------------- scene helpers
def sset(obj, **kw):
    """setattr that skips settings this Blender version doesn't have (4.0 legacy Eevee vs 4.2+/5.x EEVEE Next)."""
    for k, v in kw.items():
        try: setattr(obj, k, v)
        except Exception: pass


def legacy_eevee():
    import bpy
    return hasattr(bpy.types.SceneEEVEE, "bl_rna") and "use_bloom" in bpy.types.SceneEEVEE.bl_rna.properties


def view(sc, transform, look):
    for t, lk in ((transform, look), ("AgX", "AgX - Punchy"), ("AgX", "Punchy"), ("Filmic", "High Contrast"), ("Standard", "None")):
        try:
            sc.view_settings.view_transform = t
            try: sc.view_settings.look = lk
            except Exception: pass
            return
        except Exception:
            continue


def bloom(sc, intensity=0.12, threshold=0.9, radius=6.5):
    """Glow around bright pixels: legacy Eevee bloom (Blender 4.0/4.1), else a compositor Glare node (4.2+ / 5.x)."""
    import bpy
    if legacy_eevee() and sc.render.engine == "BLENDER_EEVEE":
        sset(sc.eevee, use_bloom=True, bloom_threshold=threshold, bloom_intensity=intensity, bloom_radius=radius, bloom_knee=0.6)
        return
    try:
        if hasattr(sc, "compositing_node_group"):  # Blender 5: the compositor is a node group with a Group Output
            ng = sc.compositing_node_group or bpy.data.node_groups.new("comp", "CompositorNodeTree")
            sc.compositing_node_group = ng
            for n in list(ng.nodes): ng.nodes.remove(n)
            if not any(getattr(it, "in_out", "") == "OUTPUT" for it in ng.interface.items_tree):
                ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            out = ng.nodes.new("NodeGroupOutput")
        else:
            sc.use_nodes = True; ng = sc.node_tree
            for n in list(ng.nodes): ng.nodes.remove(n)
            out = ng.nodes.new("CompositorNodeComposite")
        rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare")
        sset(gl, glare_type="BLOOM"); sset(gl, quality="MEDIUM")
        if getattr(gl, "glare_type", "BLOOM") != "BLOOM": sset(gl, glare_type="FOG_GLOW")
        for name, v in (("Type", "Bloom"), ("Quality", "Medium")):  # Blender 5: menu sockets
            if name in gl.inputs:
                try: gl.inputs[name].default_value = v
                except Exception: pass
        sset(gl, threshold=threshold, size=8, mix=0.0)
        for name, v in (("Threshold", threshold), ("Strength", min(1.0, intensity * 4)), ("Size", 0.75), ("Smoothness", 0.6), ("Saturation", 1.0)):
            if name in gl.inputs:
                try: gl.inputs[name].default_value = v
                except Exception: pass
        ng.links.new(rl.outputs[0], gl.inputs[0]); ng.links.new(gl.outputs[0], out.inputs[0])
    except Exception as e:
        print("BLENDER_SCENES bloom skipped:", e)


def motion_blur(sc, shutter):
    if legacy_eevee() and sc.render.engine == "BLENDER_EEVEE":
        sset(sc.eevee, use_motion_blur=True, motion_blur_shutter=shutter, motion_blur_steps=1)
    else:
        sset(sc.render, use_motion_blur=True, motion_blur_shutter=shutter); sset(sc.eevee, motion_blur_steps=1)


def reset(a):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    W, H = (1920, 1080) if getattr(a, "landscape", False) else (1080, 1920)
    sc.render.resolution_x = int(round(W * a.scale / 2) * 2); sc.render.resolution_y = int(round(H * a.scale / 2) * 2)
    sc.render.resolution_percentage = 100
    sc.render.fps = a.fps; sc.frame_start = 1; sc.frame_end = max(2, int(round(a.seconds * a.fps)) + 1)
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    view(sc, "AgX", "AgX - Punchy")
    if a.engine == "eevee":
        engines = [it.identifier for it in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        e = sc.eevee
        e.taa_render_samples = a.samples or (4 if legacy_eevee() else 2)
        sset(e, use_gtao=False, use_ssr=False, use_soft_shadows=False, shadow_cube_size="512", shadow_cascade_size="1024",
             volumetric_tile_size="8", volumetric_samples=32, use_volumetric_shadows=False,
             use_raytracing=False, use_fast_gi=False)
        if a.loop: sset(e, shadow_cascade_size="4096", use_soft_shadows=True)   # library shots are seen at full 1080p for a long time: no stair steps in shadows
        if not legacy_eevee():  # EEVEE Next on llvmpipe: the shadow pipeline doubles the frame time; planets light fine without
            sset(e, use_shadows=False)
    else:
        sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
        sc.cycles.samples = a.samples or 24
        sc.cycles.use_denoising = bool(getattr(bpy.app.build_options, "openimagedenoise", False))  # Ubuntu's build has none
        sc.cycles.max_bounces = 3; sc.cycles.volume_bounces = 0; sc.cycles.transparent_max_bounces = 16
        sc.render.use_persistent_data = True
        if sc.cycles.use_denoising:
            try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
            except Exception: sc.cycles.use_denoising = False
    bloom(sc)
    return sc


def world_stars(seed, density=1.0, nebula=0.0, tint=(0.25, 0.1, 0.5), tint2=(0.05, 0.25, 0.45)):
    """Black sky with procedural pin-point stars (two layers) and an optional faint coloured nebula haze."""
    import bpy
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; nt = nodes(w)
    tc = N(nt, "ShaderNodeTexCoord")
    d = N(nt, "ShaderNodeMapping", Vector=tc.outputs["Generated"], Location=(seed * 1.37, seed * 0.71, 0))
    total = None
    for scale, size, gain in ((260 * density, 0.035, 2.2), (90 * density, 0.03, 6.0)):
        v = N(nt, "ShaderNodeTexVoronoi", Vector=d.outputs[0], Scale=scale)
        core = math_(nt, "POWER", math_(nt, "MAXIMUM", math_(nt, "SUBTRACT", 1.0, math_(nt, "DIVIDE", v.outputs["Distance"], size)), 0.0), 3.0)
        # only some cells hold a visible star; brightness varies per cell
        sel = math_(nt, "GREATER_THAN", N(nt, "ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs[0], 0.55)
        bright = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", core, sel), gain)
        bright = math_(nt, "MULTIPLY", bright, N(nt, "ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs[1])
        total = bright if total is None else math_(nt, "ADD", total, bright)
    star_col = N(nt, "ShaderNodeMix", attr__data_type="RGBA")
    L(nt, total, star_col.inputs[0]); star_col.inputs[6].default_value = (0, 0, 0, 1); star_col.inputs[7].default_value = (0.85, 0.9, 1.0, 1)
    sky = star_col.outputs[2]
    if nebula > 0:
        n1 = N(nt, "ShaderNodeTexNoise", Vector=d.outputs[0], Scale=2.2, Detail=8.0, Roughness=0.62)
        n2 = N(nt, "ShaderNodeTexNoise", Vector=d.outputs[0], Scale=1.1, Detail=4.0)
        hz = ramp(nt, n1.outputs[0], [(0.45, (0, 0, 0)), (0.75, (1, 1, 1))]).outputs[0]
        c = mix_col(nt, N(nt, "ShaderNodeSeparateColor", Color=n2.outputs[1]).outputs[0], tint, tint2)
        haze = mix_col(nt, 1.0, hz, c, "MULTIPLY")
        haze = mix_col(nt, nebula, (0, 0, 0), haze)
        sky = mix_col(nt, 1.0, sky, haze, "ADD")
    bg = N(nt, "ShaderNodeBackground", Color=sky, Strength=1.0)
    o = nt.nodes.new("ShaderNodeOutputWorld"); L(nt, bg.outputs[0], o.inputs[0])
    return w


def sphere(name, r, loc=(0, 0, 0), seg=96):
    import bpy
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth()
    return o


def sun_light(direction, strength=5.0, angle=0.6, color=(1, 0.97, 0.92)):
    import bpy
    from mathutils import Vector
    ld = bpy.data.lights.new("sun", "SUN"); ld.energy = strength; ld.angle = math.radians(angle); ld.color = color
    o = bpy.data.objects.new("sun", ld); bpy.context.collection.objects.link(o)
    o.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
    return o


def camera(loc, target=(0, 0, 0), lens=50):
    import bpy
    cd = bpy.data.cameras.new("cam"); cd.lens = lens; cd.clip_end = 2000; cd.clip_start = 0.05
    c = bpy.data.objects.new("cam", cd); bpy.context.collection.objects.link(c); bpy.context.scene.camera = c
    c.location = loc
    tgt = bpy.data.objects.new("target", None); bpy.context.collection.objects.link(tgt); tgt.location = target
    tr = c.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    return c, tgt


LOOP = False   # --loop


def there_and_back(frames_values):
    """--loop: v0 -> v1 -> v0, so a move ends where it began."""
    if not LOOP or len(frames_values) != 2: return frames_values
    (f0, v0), (f1, v1) = frames_values
    return [(f0, v0), ((f0 + f1) / 2, v1), (f1, v0)]


def spin(a, per5s):
    """Angle turned over the whole clip; `per5s` = radians in 5 s at normal speed. --loop: whole turns, at least one."""
    ang = per5s * a.seconds / 5 * a.speed
    return math.copysign(2 * math.pi * max(1, round(abs(ang) / (2 * math.pi))), ang) if a.loop else ang


def key(obj, path, frames_values, linear=False, turn=False):
    """turn = a spin that --loop has already made whole turns. Other keyframes return to their start with --loop (eased).
    Keyframes; linear or the default auto-clamped bezier (eases in and out). Interpolation is set through the
    preference for new keys, which works with 4.0 actions and 5.x slotted actions alike."""
    import bpy
    if not turn: frames_values = there_and_back(frames_values); linear = linear and len(frames_values) == 2 and not LOOP
    ed = bpy.context.preferences.edit; old = ed.keyframe_new_interpolation_type
    ed.keyframe_new_interpolation_type = "LINEAR" if linear else "BEZIER"
    try:
        for f, v in frames_values:
            setattr(obj, path, v)
            obj.keyframe_insert(path, frame=f)
    finally:
        ed.keyframe_new_interpolation_type = old


def key_node(sock, frames_values, data):
    """Keyframe a node input default_value (linear)."""
    import bpy
    ed = bpy.context.preferences.edit; old = ed.keyframe_new_interpolation_type
    ed.keyframe_new_interpolation_type = "BEZIER" if LOOP else "LINEAR"
    try:
        for f, v in there_and_back(frames_values):
            sock.default_value = v; sock.keyframe_insert("default_value", frame=f)
    finally:
        ed.keyframe_new_interpolation_type = old


# ---------------------------------------------------------------- planet materials
SUN_DIR = (-1.0, -0.4, 0.3)  # light comes from the left, a bit from the front and above


def planet_material(kind, seed, sun_dir=SUN_DIR):
    m = mat(f"planet_{kind}"); nt = nodes(m)
    off = (seed * 3.1 % 17, seed * 1.7 % 13, seed * 0.9 % 11)
    p = coord(nt, "Object", off)
    bsdf = N(nt, "ShaderNodeBsdfPrincipled", Roughness=0.85)
    bsdf.inputs["Specular IOR Level"].default_value = 0.3 if "Specular IOR Level" in bsdf.inputs else 0
    unit = N(nt, "ShaderNodeVectorMath", attr__operation="NORMALIZE", _0=coord(nt, "Object")).outputs[0]
    zsep = N(nt, "ShaderNodeSeparateXYZ", Vector=unit).outputs[2]  # latitude (-1..1) whatever the radius
    if kind == "earth":
        land_n = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=1.6, Detail=14.0, Roughness=0.62, Lacunarity=2.1)
        land = ramp(nt, land_n.outputs[0], [(0.5, (0, 0, 0)), (0.525, (1, 1, 1))]).outputs[0]
        hue_n = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=3.5, Detail=8.0)
        land_c = ramp(nt, hue_n.outputs[0], [(0.35, (0.03, 0.09, 0.02)), (0.5, (0.09, 0.13, 0.03)), (0.62, (0.32, 0.22, 0.1)), (0.75, (0.55, 0.42, 0.24))]).outputs[0]
        ocean_c = ramp(nt, land_n.outputs[0], [(0.25, (0.002, 0.012, 0.06)), (0.5, (0.01, 0.07, 0.2))]).outputs[0]
        col = mix_col(nt, land, ocean_c, land_c)
        lat = math_(nt, "ADD", math_(nt, "ABSOLUTE", zsep), math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", hue_n.outputs[0], 0.5), 0.12))
        ice = ramp(nt, lat, [(0.965, (0, 0, 0)), (0.975, (1, 1, 1))]).outputs[0]  # ragged polar caps
        col = mix_col(nt, ice, col, (0.8, 0.86, 0.92))
        L(nt, col, bsdf.inputs["Base Color"])
        L(nt, mix_col(nt, land, (0.5, 0.5, 0.5), (0.9, 0.9, 0.9)), bsdf.inputs["Roughness"])
        # city lights on the night side
        lit = light_fac(nt, sun_dir)
        night = ramp(nt, lit, [(0.0, (1, 1, 1)), (0.12, (0, 0, 0))]).outputs[0]
        city_n = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=140.0, Detail=2.0)
        city = ramp(nt, city_n.outputs[0], [(0.66, (0, 0, 0)), (0.76, (1.0, 0.55, 0.18))]).outputs[0]
        clump = ramp(nt, N(nt, "ShaderNodeTexNoise", Vector=p, Scale=9.0, Detail=3.0).outputs[0], [(0.5, (0, 0, 0)), (0.62, (1, 1, 1))]).outputs[0]
        city = mix_col(nt, 1.0, city, clump, "MULTIPLY")
        city = mix_col(nt, 1.0, mix_col(nt, 1.0, city, land, "MULTIPLY"), night, "MULTIPLY")
        L(nt, city, bsdf.inputs["Emission Color"] if "Emission Color" in bsdf.inputs else bsdf.inputs["Emission"])
        bsdf.inputs["Emission Strength"].default_value = 1.5
    elif kind in ("mars", "moon", "venus"):
        n1 = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=2.5, Detail=12.0, Roughness=0.6)
        if kind == "mars":
            stops = [(0.3, (0.12, 0.035, 0.012)), (0.5, (0.42, 0.13, 0.04)), (0.62, (0.6, 0.27, 0.1)), (0.75, (0.75, 0.45, 0.25))]
        elif kind == "venus":
            n1 = N(nt, "ShaderNodeTexWave", Vector=p, Scale=1.2, Distortion=9.0, Detail=6.0, attr__bands_direction="Z")
            stops = [(0.2, (0.55, 0.4, 0.2)), (0.5, (0.85, 0.7, 0.42)), (0.8, (0.95, 0.88, 0.65))]
        else:
            stops = [(0.35, (0.09, 0.09, 0.09)), (0.5, (0.3, 0.3, 0.29)), (0.65, (0.55, 0.55, 0.53))]
        col = ramp(nt, n1.outputs[0], stops).outputs[0]
        if kind == "mars":
            ice = ramp(nt, math_(nt, "ABSOLUTE", zsep), [(0.9, (0, 0, 0)), (0.93, (1, 1, 1))]).outputs[0]
            col = mix_col(nt, ice, col, (0.9, 0.85, 0.8))
        if kind != "venus":  # craters: voronoi bowls as bump
            v = N(nt, "ShaderNodeTexVoronoi", Vector=p, Scale=9.0 if kind == "moon" else 6.0, attr__feature="SMOOTH_F1")
            v2 = N(nt, "ShaderNodeTexVoronoi", Vector=p, Scale=28.0, attr__feature="SMOOTH_F1")
            h = math_(nt, "ADD", v.outputs["Distance"], math_(nt, "MULTIPLY", v2.outputs["Distance"], 0.4))
            b = N(nt, "ShaderNodeBump", Strength=0.55 if kind == "moon" else 0.3, Distance=0.04, Height=h)
            L(nt, b.outputs[0], bsdf.inputs["Normal"])
            rim = ramp(nt, v.outputs["Distance"], [(0.25, (0.7, 0.7, 0.7)), (0.4, (1, 1, 1))]).outputs[0]
            col = mix_col(nt, 1.0, col, rim, "MULTIPLY")
        L(nt, col, bsdf.inputs["Base Color"])
    else:  # gas giants + the blue "glass rain" planet + neptune: banded clouds
        w = N(nt, "ShaderNodeTexWave", Vector=p, Scale=2.6 if kind != "saturn" else 2.2, Distortion=3.0 if kind == "jupiter" else 1.2,
              Detail=6.0, Detail_Scale=1.2 if kind == "jupiter" else 0.6, attr__bands_direction="Z")
        band = w.outputs[1]
        if LOOP and kind == "saturn":   # uneven soft bands (noise by height only) instead of even stripes
            w = N(nt, "ShaderNodeTexNoise", Vector=N(nt, "ShaderNodeCombineXYZ", Z=zsep).outputs[0], Scale=4.0, Detail=4.0, Roughness=0.6)
            band = N(nt, "ShaderNodeMapRange", Value=w.outputs[0], From_Min=0.25, From_Max=0.75, To_Min=0.1, To_Max=0.75).outputs[0]
        n2 = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=6.0, Detail=10.0)
        f = math_(nt, "ADD", math_(nt, "MULTIPLY", band, 0.8), math_(nt, "MULTIPLY", n2.outputs[0], 0.2))
        pal = {"jupiter": [(0.15, (0.35, 0.18, 0.08)), (0.35, (0.75, 0.55, 0.35)), (0.5, (0.92, 0.85, 0.72)), (0.62, (0.62, 0.32, 0.14)), (0.8, (0.88, 0.78, 0.6))],
               "saturn": [(0.15, (0.5, 0.36, 0.16)), (0.4, (0.82, 0.66, 0.38)), (0.6, (0.95, 0.84, 0.58)), (0.85, (0.72, 0.55, 0.28))],
               "blue": [(0.15, (0.005, 0.03, 0.2)), (0.45, (0.02, 0.12, 0.5)), (0.65, (0.08, 0.28, 0.75)), (0.85, (0.02, 0.06, 0.35))],
               "neptune": [(0.2, (0.02, 0.08, 0.35)), (0.5, (0.08, 0.25, 0.7)), (0.8, (0.2, 0.45, 0.85))]}[kind]
        L(nt, ramp(nt, f, pal).outputs[0], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.6 if kind == "blue" else 0.9
    out_mat(nt, bsdf.outputs[0])
    return m


def atmosphere(r, color, sun_dir=SUN_DIR, strength=4.0, power=3.0):
    """Shell sphere: fresnel rim glow, brighter on the lit side (additive)."""
    o = sphere("atmo", r, seg=96)
    m = mat("atmo", "BLEND", cull=True); nt = nodes(m)
    lw = N(nt, "ShaderNodeLayerWeight", Blend=0.5)
    rim = math_(nt, "POWER", lw.outputs["Facing"], power)
    lit = math_(nt, "ADD", math_(nt, "MULTIPLY", math_(nt, "MAXIMUM", light_fac(nt, sun_dir), 0.0), 0.9), 0.08)
    s = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", rim, lit), strength)
    e = N(nt, "ShaderNodeEmission", Color=color, Strength=1.0); L(nt, s, e.inputs["Strength"])
    t = N(nt, "ShaderNodeBsdfTransparent")
    out_mat(nt, N(nt, "ShaderNodeAddShader", _0=t.outputs[0], _1=e.outputs[0]).outputs[0])
    o.data.materials.append(m); sset(o, visible_shadow=False)
    return o


def clouds(r, seed):
    o = sphere("clouds", r, seg=96)
    m = mat("clouds", "BLEND", cull=True); nt = nodes(m)
    p = coord(nt, "Object", (seed * 0.37, 5.0, seed * 0.11))
    n = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=3.2, Detail=12.0, Roughness=0.6, Distortion=0.6)
    a = ramp(nt, n.outputs[0], [(0.52, (0, 0, 0)), (0.68, (1, 1, 1))]).outputs[0]
    b = N(nt, "ShaderNodeBsdfDiffuse", Color=(0.95, 0.95, 0.97))
    t = N(nt, "ShaderNodeBsdfTransparent")
    mx = N(nt, "ShaderNodeMixShader", _1=t.outputs[0], _2=b.outputs[0]); L(nt, a, mx.inputs[0])
    out_mat(nt, mx.outputs[0]); o.data.materials.append(m); sset(o, visible_shadow=False)
    return o


def rings(planet_r, seed):
    import bpy
    bpy.ops.mesh.primitive_circle_add(vertices=192, radius=planet_r * 2.35, fill_type="NGON")
    o = bpy.context.object; o.name = "rings"
    m = mat("rings", "BLEND"); nt = nodes(m)
    r = N(nt, "ShaderNodeVectorMath", attr__operation="LENGTH", _0=coord(nt, "Object")).outputs["Value"]
    u = math_(nt, "DIVIDE", math_(nt, "SUBTRACT", r, planet_r * 1.25), planet_r * 1.1)  # 0 inner edge .. 1 outer edge
    band = N(nt, "ShaderNodeTexNoise", attr__noise_dimensions="1D", Scale=1.0, Detail=6.0, Roughness=0.7)
    L(nt, math_(nt, "MULTIPLY", u, 18.0), band.inputs["W"])
    dens = ramp(nt, u, [(0.0, (0, 0, 0)), (0.03, (0.6, 0.6, 0.6)), (0.4, (1, 1, 1)), (0.56, (1, 1, 1)), (0.58, (0.05, 0.05, 0.05)),
                        (0.62, (0.05, 0.05, 0.05)), (0.64, (0.85, 0.85, 0.85)), (0.96, (0.6, 0.6, 0.6)), (1.0, (0, 0, 0))]).outputs[0]
    alpha = mix_col(nt, 1.0, dens, ramp(nt, band.outputs[0], [(0.3, (0.35, 0.35, 0.35)), (0.7, (1, 1, 1))]).outputs[0], "MULTIPLY")
    col = ramp(nt, band.outputs[0], [(0.3, (0.5, 0.4, 0.26)), (0.7, (0.9, 0.8, 0.6))]).outputs[0]
    b = N(nt, "ShaderNodeAddShader", _0=N(nt, "ShaderNodeBsdfDiffuse", Color=col).outputs[0],
          _1=N(nt, "ShaderNodeEmission", Color=col, Strength=0.35).outputs[0])  # rings read bright even lit edge-on
    t = N(nt, "ShaderNodeBsdfTransparent")
    a = N(nt, "ShaderNodeSeparateColor", Color=alpha).outputs[0]
    mx = N(nt, "ShaderNodeMixShader", _1=t.outputs[0], _2=b.outputs[0]); L(nt, math_(nt, "MULTIPLY", a, 0.92), mx.inputs[0])
    out_mat(nt, mx.outputs[0]); o.data.materials.append(m)
    sset(m, shadow_method="NONE" if LOOP else "HASHED", use_transparent_shadow=True)   # long shot: hashed is grain on the planet, a solid shadow makes it look dented
    return o


def make_planet(kind, r, seed, loc=(0, 0, 0), sun_dir=SUN_DIR):
    import bpy
    root = bpy.data.objects.new(f"{kind}_root", None); bpy.context.collection.objects.link(root); root.location = loc
    p = sphere(kind, r, seg=128); p.data.materials.append(planet_material(kind, seed, sun_dir)); p.parent = root
    parts = [p]
    if kind == "earth":
        c = clouds(r * 1.012, seed); c.parent = root; parts.append(c)
        a = atmosphere(r * 1.03, (0.25, 0.55, 1.0), sun_dir, 6.0, 5.0); a.parent = root
    elif kind in ("blue", "neptune"):
        a = atmosphere(r * 1.04, (0.2, 0.45, 1.0), sun_dir, 4.0, 3.0); a.parent = root
    elif kind == "mars":
        a = atmosphere(r * 1.02, (1.0, 0.5, 0.3), sun_dir, 1.2, 4.0); a.parent = root
    elif kind == "venus":
        a = atmosphere(r * 1.03, (1.0, 0.85, 0.55), sun_dir, 2.5, 3.0); a.parent = root
    elif kind == "jupiter" or kind == "saturn" and not LOOP:   # up close the haze shell is a second outline
        a = atmosphere(r * 1.02, (1.0, 0.85, 0.65), sun_dir, 1.2, 4.0); a.parent = root
    if kind == "saturn":
        rg = rings(r, seed); rg.parent = root
    return root, parts


# ---------------------------------------------------------------- scenes
def scene_planet_spin(a, rng):
    import bpy
    world_stars(a.seed, nebula=0.05)
    kind = a.planet; f1 = bpy.context.scene.frame_end
    sun_light(SUN_DIR, 6.0)
    root, parts = make_planet(kind, 1.0, a.seed)
    tilt = {"saturn": 0.47, "jupiter": 0.05, "earth": 0.41, "neptune": 0.5}.get(kind, rng.uniform(0.05, 0.3))
    root.rotation_euler = (tilt, rng.uniform(-0.2, 0.2), 0)
    ang = spin(a, rng.choice((-1, 1)) * (0.45 if kind != "moon" else 0.25))
    for p in parts:
        p.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        key(p, "rotation_euler", [(1, (0, 0, p.rotation_euler[2])), (f1, (0, 0, p.rotation_euler[2] + ang * (1.15 if p.name == "clouds" and not a.loop else 1)))], linear=True, turn=True)
    dist = 11.0 if kind == "saturn" else 5.6
    side = rng.choice((-1, 1))
    if a.shot == "close":  # low pass over the lit limb: planet fills the lower frame, curved horizon, space above
        s0, s1 = ((-1.5, -2.6, 0.75), (-1.15, -2.35, 0.95)) if kind != "saturn" else ((-2.6, -4.6, 1.1), (-2.1, -4.2, 1.35))
        cam, tgt = camera(s0, (-0.55, 0, 0.75) if kind != "saturn" else (-0.6, 0, 0.5), lens=35)
        key(cam, "location", [(1, s0), (f1, s1)])
        return
    cam, tgt = camera((side * 0.6, -dist, 0.35))
    key(cam, "location", [(1, (side * 0.6, -dist, 0.35)), (f1, (-side * 0.2, -dist * 0.86, 0.2))])
    tgt.location = (0, 0, -0.05)


def scene_starfield_fly(a, rng):
    import bpy, bmesh
    world_stars(a.seed, density=1.2, nebula=0.35, tint=(0.35, 0.05, 0.45), tint2=(0.02, 0.2, 0.5))
    f1 = bpy.context.scene.frame_end
    me = bpy.data.meshes.new("stars"); bm = bmesh.new()
    n, length = 2600, 160.0
    travel = 22.0 * a.seconds / 5 * 2.2 * a.speed
    if a.loop: n = int(n * travel / (length + 5))   # the same stars again every `travel` units: the end looks like the start
    cols = []
    for i in range(n):
        x, z = rng.uniform(-14, 14), rng.uniform(-24, 24)
        if abs(x) < 0.6 and abs(z) < 0.6: x += 1.2
        y = rng.uniform(-5, length) if not a.loop else rng.uniform(-5, travel - 5)
        r = rng.uniform(0.012, 0.04) * (3 if rng.random() < 0.03 else 1)
        while a.loop and max(abs(x) / 0.75, abs(z) / 0.4219) < 160 * r:   # that is the distance at which it leaves the frame: never more than 16 px wide
            x, z = rng.uniform(-14, 14), rng.uniform(-24, 24)
        copies = [y + j * travel for j in range(int(math.ceil((length + travel) / travel)) + 1)] if a.loop else [y]
        nv = 0
        for cy in copies:
            res = bmesh.ops.create_icosphere(bm, subdivisions=3 if a.loop and r > 0.05 else 1, radius=r); nv += len(res["verts"])
            for v in res["verts"]: v.co.x += x; v.co.y += cy; v.co.z += z
        t = rng.random()
        c = (1.0, 0.75, 0.5) if t < 0.15 else (0.6, 0.75, 1.0) if t < 0.45 else (1.0, 1.0, 1.0)
        cols.append((c, rng.uniform(0.6, 1.0) ** 2 * (5 if r > 0.05 else 1), nv))
    bm.to_mesh(me); bm.free()
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); k = 0
    for c, b, nv in cols:
        for _ in range(nv): attr.data[k].color = (c[0] * b, c[1] * b, c[2] * b, 1); k += 1
    o = bpy.data.objects.new("stars", me); bpy.context.collection.objects.link(o)
    m = mat("star"); nt = nodes(m)
    ca = N(nt, "ShaderNodeVertexColor", attr__layer_name="Col")
    power = 40.0
    if a.loop:  # the glow of a star vanishes when the star leaves the frame, which looks like a light going out: fade every star near the edge
        v = N(nt, "ShaderNodeSeparateXYZ", Vector=N(nt, "ShaderNodeCameraData").outputs["View Vector"]).outputs
        side = lambda o, half: math_(nt, "DIVIDE", math_(nt, "ABSOLUTE", math_(nt, "DIVIDE", o, v[2])), half)   # 1.0 = edge of a 16:9 frame at 24 mm
        edge = math_(nt, "MAXIMUM", side(v[0], 0.75), side(v[1], 0.4219))
        power = N(nt, "ShaderNodeMapRange", attr__interpolation_type="SMOOTHSTEP", Value=edge, From_Min=0.7, From_Max=0.97, To_Min=power, To_Max=0.0).outputs[0]
    out_mat(nt, N(nt, "ShaderNodeEmission", Color=ca.outputs[0], Strength=power).outputs[0]); me.materials.append(m)
    cam, tgt = camera((0, -4, 0), (0, 50, 0), lens=24)
    cam.constraints.clear(); cam.rotation_euler = (math.radians(90), 0, 0)
    if a.loop: cam.data.clip_end = length   # so the far edge of the field is the same at every moment
    key(cam, "location", [(1, (0, -4, 0)), (f1, (0, -4 + travel, 0))], linear=True, turn=True)
    cam.rotation_euler = (math.radians(90), math.radians(rng.uniform(-8, 8)), 0)  # fixed roll: rolling blurred stars into crosses
    sc = bpy.context.scene
    motion_blur(sc, 0.9)


def scene_black_hole(a, rng):
    import bpy
    world_stars(a.seed, density=1.1, nebula=0.12, tint=(0.4, 0.15, 0.05), tint2=(0.1, 0.05, 0.3))
    f1 = bpy.context.scene.frame_end
    sc = bpy.context.scene
    bloom(sc, 0.025 if a.loop else 0.05, 1.2, 5.0)
    hole = sphere("horizon", 1.05 if a.loop else 1.0, seg=128 if a.loop else 64)   # --loop: black right up to the ring, or the cut end of the disk shows in between
    hm = mat("black"); hnt = nodes(hm); out_mat(hnt, N(hnt, "ShaderNodeEmission", Color=(0, 0, 0, 1), Strength=0).outputs[0]); hole.data.materials.append(hm)

    def disk_mat(name, inner, outer, gain, seed_off):
        m = mat(name, "BLEND"); nt = nodes(m)
        oc = coord(nt, "Object")
        r = N(nt, "ShaderNodeVectorMath", attr__operation="LENGTH", _0=oc).outputs["Value"]
        u = math_(nt, "DIVIDE", math_(nt, "SUBTRACT", r, inner), outer - inner)
        # streaks that follow the orbit: noise on (r, cos angle, sin angle) has no seam
        sx = N(nt, "ShaderNodeSeparateXYZ", Vector=oc).outputs
        rr = math_(nt, "MAXIMUM", r, 0.001)
        pc = N(nt, "ShaderNodeCombineXYZ", X=math_(nt, "MULTIPLY", r, 7.0), Y=math_(nt, "MULTIPLY", math_(nt, "DIVIDE", sx[0], rr), 1.3),
               Z=math_(nt, "ADD", math_(nt, "MULTIPLY", math_(nt, "DIVIDE", sx[1], rr), 1.3), seed_off))
        w = N(nt, "ShaderNodeTexNoise", Vector=pc.outputs[0], Scale=1.6, Detail=12.0, Roughness=0.68)
        streak = ramp(nt, w.outputs[0], [(0.3, (0.12, 0.12, 0.12)), (0.62, (1, 1, 1)), (0.8, (1.6, 1.6, 1.6))]).outputs[0]
        fall = ramp(nt, u, [(0.0, (0, 0, 0)), (0.015, (1, 1, 1)), (0.12, (0.6, 0.6, 0.6)), (0.4, (0.12, 0.12, 0.12)), (0.8, (0.02, 0.02, 0.02)), (1.0, (0, 0, 0))]).outputs[0]
        temp = ramp(nt, u, [(0.0, (1.0, 0.95, 0.85)), (0.12, (1.0, 0.62, 0.22)), (0.45, (0.85, 0.22, 0.04)), (1.0, (0.3, 0.03, 0.01))]).outputs[0]
        col = mix_col(nt, 1.0, mix_col(nt, 1.0, temp, streak, "MULTIPLY"), fall, "MULTIPLY")
        e = N(nt, "ShaderNodeEmission", Color=col, Strength=gain)
        out_mat(nt, N(nt, "ShaderNodeAddShader", _0=N(nt, "ShaderNodeBsdfTransparent").outputs[0], _1=e.outputs[0]).outputs[0])
        return m

    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=6.0, fill_type="NGON")
    disk = bpy.context.object; disk.data.materials.append(disk_mat("disk", 1.5, 6.0, 5.0, a.seed % 7))
    key(disk, "rotation_euler", [(1, (0, 0, 0)), (f1, (0, 0, spin(a, -1.1)))], linear=True, turn=True)
    # camera a few degrees above the disk plane
    elev = math.radians(rng.uniform(5, 8)); dist = 15.0
    cam, tgt = camera((0, -dist * math.cos(elev), dist * math.sin(elev)), (0, 0, 0.35), lens=50)
    key(cam, "location", [(1, cam.location[:]), (f1, (0.6, -dist * 0.82 * math.cos(elev), dist * 0.82 * math.sin(elev) + 0.15))])
    # lensed image of the far side of the disk: a ring facing the camera behind the hole (the arc over top + bottom)
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=2.4, fill_type="NGON")
    halo = bpy.context.object; halo.data.materials.append(disk_mat("halo", 1.1, 2.4, 3.0, a.seed % 5 + 3))
    halo.location = (0, 0.3, 0); halo.rotation_euler = (math.radians(90) - elev, 0, 0)
    key(halo, "rotation_euler", [(1, (math.radians(90) - elev, 0, 0)), (f1, (math.radians(90) - elev, -0.0, 0.0))])
    # photon ring
    bpy.ops.mesh.primitive_torus_add(major_radius=1.06, minor_radius=0.018, major_segments=128, minor_segments=8)
    ring = bpy.context.object; ring.rotation_euler = (math.radians(90) - elev, 0, 0); ring.location = (0, 0.05, 0)
    rm = mat("photon", "BLEND"); rnt = nodes(rm); glow = 12.0
    if a.loop:  # the front of the disk lies over the lower part of the ring: fade the ring out there
        z = N(rnt, "ShaderNodeSeparateXYZ", Vector=N(rnt, "ShaderNodeNewGeometry").outputs["Position"]).outputs[2]
        glow = math_(rnt, "MULTIPLY", N(rnt, "ShaderNodeMapRange", attr__interpolation_type="SMOOTHSTEP", Value=z, From_Min=-0.35, From_Max=0.1).outputs[0], glow)
    out_mat(rnt, emit_add(rnt, (1.0, 0.85, 0.6, 1), glow)); ring.data.materials.append(rm)


def scene_sun_surface(a, rng):
    import bpy
    world_stars(a.seed, density=0.8)
    f1 = bpy.context.scene.frame_end
    sc = bpy.context.scene
    bloom(sc, 0.06, 1.5)
    view(sc, "Filmic", "Medium High Contrast")  # AgX turns the orange to salmon
    R = 4.0
    s = sphere("sun", R, seg=128)
    m = mat("sun"); nt = nodes(m)
    tc = N(nt, "ShaderNodeTexCoord")
    # boiling surface: 3D noise/voronoi whose mapping drifts over the clip (4D noise was ~3x slower on llvmpipe)
    m1 = N(nt, "ShaderNodeMapping", Vector=tc.outputs["Object"])
    key_node(m1.inputs["Location"], [(1, (a.seed * 0.37, 0, 0)), (f1, (a.seed * 0.37 + 0.12 * a.seconds / 5, 0.05, 0.08 * a.seconds / 5))], m.node_tree)
    n4 = N(nt, "ShaderNodeTexNoise", Vector=m1.outputs[0], Scale=3.0, Detail=5.0, Roughness=0.65)
    m2 = N(nt, "ShaderNodeMapping", Vector=tc.outputs["Object"])
    key_node(m2.inputs["Location"], [(1, (0, a.seed * 0.11, 0)), (f1, (0.03 * a.seconds / 5, a.seed * 0.11, 0.02))], m.node_tree)
    gran = N(nt, "ShaderNodeTexVoronoi", Vector=m2.outputs[0], Scale=22.0)
    f = math_(nt, "ADD", math_(nt, "MULTIPLY", n4.outputs[0], 0.7), math_(nt, "MULTIPLY", gran.outputs["Distance"], 0.6))
    col = ramp(nt, f, [(0.35, (0.2, 0.01, 0.0)), (0.55, (0.95, 0.12, 0.0)), (0.72, (1.0, 0.36, 0.01)), (0.9, (1.0, 0.7, 0.2))]).outputs[0]
    spots = N(nt, "ShaderNodeTexVoronoi", Vector=coord(nt, "Object", (a.seed * 0.7, 0, 0)), Scale=1.4)
    spot = ramp(nt, spots.outputs["Distance"], [(0.05, (0.03, 0.03, 0.03)), (0.09, (0.35, 0.35, 0.35)), (0.12, (1, 1, 1))]).outputs[0]  # sunspots
    col = mix_col(nt, 1.0, col, spot, "MULTIPLY")
    lw = N(nt, "ShaderNodeLayerWeight", Blend=0.35)
    limb = ramp(nt, lw.outputs["Facing"], [(0.0, (1, 1, 1)), (0.85, (0.45, 0.45, 0.45)), (1.0, (0.25, 0.25, 0.25))]).outputs[0]  # limb darkening
    e = N(nt, "ShaderNodeEmission", Color=mix_col(nt, 1.0, col, limb, "MULTIPLY"), Strength=0.6)
    out_mat(nt, e.outputs[0]); s.data.materials.append(m)
    key(s, "rotation_euler", [(1, (0, 0, 0)), (f1, (0, 0.05, 0.12))], linear=True)
    # corona glow shell
    c = sphere("corona", R * 1.18, seg=96)
    cm = mat("corona", "BLEND", cull=True); cnt = nodes(cm)
    lw2 = N(cnt, "ShaderNodeLayerWeight", Blend=0.5)
    g = math_(cnt, "POWER", lw2.outputs["Facing"], 2.2)
    g = math_(cnt, "MULTIPLY", math_(cnt, "SUBTRACT", 1.0, g), 1.0)
    g = math_(cnt, "POWER", g, 2.5)
    ce = N(cnt, "ShaderNodeEmission", Color=(1.0, 0.35, 0.05, 1)); L(cnt, math_(cnt, "MULTIPLY", g, 0.5), ce.inputs["Strength"])
    out_mat(cnt, N(cnt, "ShaderNodeAddShader", _0=N(cnt, "ShaderNodeBsdfTransparent").outputs[0], _1=ce.outputs[0]).outputs[0])
    c.data.materials.append(cm)
    # prominences: glowing loops standing on the limb (top-right of frame)
    pm = mat("prom", "BLEND"); pnt = nodes(pm)
    pn = N(pnt, "ShaderNodeTexNoise", Vector=coord(pnt, "Object"), Scale=16.0, Detail=10.0, Roughness=0.72, Distortion=1.5)
    pa = ramp(pnt, pn.outputs[0], [(0.5, (0.0, 0.0, 0.0)), (0.6, (0.9, 0.1, 0.01)), (0.72, (1.0, 0.3, 0.03))]).outputs[0]
    pe = N(pnt, "ShaderNodeEmission", Color=pa, Strength=5.0)
    out_mat(pnt, N(pnt, "ShaderNodeAddShader", _0=N(pnt, "ShaderNodeBsdfTransparent").outputs[0], _1=pe.outputs[0]).outputs[0])
    from mathutils import Vector, Euler
    import bmesh
    from mathutils import Matrix
    cam_loc = Vector((5.0, -10.9, 4.45))  # mid-clip camera position
    vc = (-cam_loc).normalized()  # camera -> sun centre
    D = cam_loc.length
    for i in range(4):
        ang = math.radians(rng.uniform(20, 80))
        d = Vector((math.cos(ang), 0, math.sin(ang)))
        up = (d - vc * d.dot(vc)).normalized()  # outward on the screen
        sil = (up * math.sqrt(1 - (R / D) ** 2) - vc * (R / D)) * R  # silhouette point (perspective)
        bpy.ops.mesh.primitive_torus_add(major_radius=rng.uniform(0.3, 0.7), minor_radius=rng.uniform(0.06, 0.1), major_segments=64, minor_segments=12)
        t = bpy.context.object; t.data.materials.append(pm)
        bm = bmesh.new(); bm.from_mesh(t.data)  # keep the upper half: an arch standing on the limb
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.02], context="VERTS"); bm.to_mesh(t.data); bm.free()
        z = -vc; x = up.cross(z).normalized(); y = z.cross(x)
        t.matrix_world = Matrix.Translation(sil * 0.995) @ Matrix((x, y, z)).transposed().to_4x4()
        s0 = rng.uniform(0.8, 1.0)
        key(t, "scale", [(1, (s0, s0 * 0.9, s0)), (f1, (s0 * 1.1, s0 * 1.25, s0))])
    # camera: big sun filling the lower-left, limb with loops crossing the frame
    cam, tgt = camera((5.2, -11.5, 4.6), (1.6, 0, 2.1), lens=50)
    key(cam, "location", [(1, (5.2, -11.5, 4.6)), (f1, (4.6, -10.2, 4.3))])


def scene_earth_core_cutaway(a, rng):
    import bpy
    world_stars(a.seed, nebula=0.04)
    f1 = bpy.context.scene.frame_end
    sun_light((-0.6, -1.0, 0.7), 4.0)
    root = bpy.data.objects.new("root", None); bpy.context.collection.objects.link(root)
    e = sphere("earth", 1.5, seg=128); e.parent = root
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0, 0, 0))
    cut = bpy.context.object; cut.name = "cutter"; cut.scale = (1.6, 1.6, 1.6); cut.parent = root
    cut.hide_render = True; cut.display_type = "WIRE"
    cut.location = (1.605, -1.605, 1.605)  # cut planes just off the sphere's own edges
    bm = e.modifiers.new("cut", "BOOLEAN"); bm.operation = "DIFFERENCE"; bm.object = cut; bm.solver = "EXACT"
    # cut once: worked out again for every frame, a single frame could come out with dark spikes across the core
    bpy.context.view_layer.update(); bpy.context.view_layer.objects.active = e; bpy.ops.object.modifier_apply(modifier="cut")
    # one material, coloured by distance from the centre: surface earth on the outside, layers on the cut faces
    m = planet_material("earth", a.seed, (-0.6, -1.0, 0.7)); nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    outn = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    r = N(nt, "ShaderNodeVectorMath", attr__operation="LENGTH", _0=N(nt, "ShaderNodeTexCoord").outputs["Object"]).outputs["Value"]
    u = math_(nt, "DIVIDE", r, 1.5)
    noise = N(nt, "ShaderNodeTexNoise", Vector=coord(nt, "Object"), Scale=4.0, Detail=8.0)
    uu = math_(nt, "ADD", u, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", noise.outputs[0], 0.5), 0.03))
    layers = ramp(nt, uu, [(0.0, (1.0, 0.95, 0.7)), (0.18, (1.0, 0.8, 0.35)), (0.2, (1.0, 0.45, 0.05)), (0.52, (0.9, 0.25, 0.02)),
                           (0.55, (0.7, 0.12, 0.02)), (0.9, (0.35, 0.05, 0.01)), (0.93, (0.25, 0.15, 0.08)), (0.985, (0.3, 0.2, 0.12))], "CONSTANT")
    layers_s = ramp(nt, uu, [(0.0, (1.0, 0.95, 0.7)), (0.2, (1.0, 0.45, 0.05)), (0.55, (0.7, 0.12, 0.02)), (0.9, (0.35, 0.05, 0.01)),
                             (0.95, (0.25, 0.15, 0.08))])
    lay = mix_col(nt, 0.55, layers.outputs[0], layers_s.outputs[0])
    glow = ramp(nt, uu, [(0.0, (9.0, 9.0, 9.0)), (0.2, (5.0, 5.0, 5.0)), (0.55, (1.6, 1.6, 1.6)), (0.9, (0.4, 0.4, 0.4)), (0.93, (0, 0, 0))]).outputs[0]
    inside = math_(nt, "LESS_THAN", r, 1.49)
    em = N(nt, "ShaderNodeEmission", Color=mix_col(nt, 1.0, lay, glow, "MULTIPLY"), Strength=1.0)
    mx = N(nt, "ShaderNodeMixShader", _1=bsdf.outputs[0], _2=em.outputs[0]); L(nt, inside, mx.inputs[0])
    L(nt, mx.outputs[0], outn.inputs["Surface"])
    e.data.materials.append(m)
    root.rotation_euler = (0.25, 0, -0.35)
    key(root, "rotation_euler", [(1, (0.25, 0, -0.35)), (f1, (0.25, 0, -0.35 - 0.4 * a.seconds / 5))])
    cam, tgt = camera((1.8, -8.8, 3.4), (0.1, 0, 0.0), lens=50)
    key(cam, "location", [(1, (1.8, -8.8, 3.4)), (f1, (1.2, -7.4, 2.7))])


def scene_moon_orbit(a, rng):
    import bpy
    world_stars(a.seed, nebula=0.04)
    f1 = bpy.context.scene.frame_end
    sd = (-1.0, -0.4, 0.2)
    sun_light(sd, 4.5)
    er, _ = make_planet("earth", 1.0, a.seed, (0, 0, -1.2), sd)
    er.rotation_euler = (0.41, 0, 0)
    for p in er.children:
        if p.type == "MESH" and p.name in ("earth", "clouds"):
            key(p, "rotation_euler", [(1, (0, 0, 0)), (f1, (0, 0, 0.35 * a.seconds / 5))], linear=True)
    mroot, _ = make_planet("moon", 0.33, a.seed + 1, (0, 0, 0), sd)
    piv = bpy.data.objects.new("pivot", None); bpy.context.collection.objects.link(piv); piv.location = (0, 0, -1.2)
    piv.rotation_euler = (math.radians(-12), 0, 0)
    mroot.parent = piv
    a0 = rng.uniform(1.9, 2.3)
    # the Moon drifts outward while orbiting (the "Moon moves away" fact): radius grows over the clip
    for f, ang, rad in ((1, a0, 2.6), (f1, a0 + 0.55 * a.seconds / 5, 3.1)):
        mroot.location = (rad * math.cos(ang), rad * math.sin(ang), 0); mroot.keyframe_insert("location", frame=f)
    # orbit trail: thin glowing ring that widens with the moon
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.0025, major_segments=192, minor_segments=6)
    tr = bpy.context.object; tr.parent = piv
    tm = mat("trail", "BLEND"); tnt = nodes(tm); out_mat(tnt, emit_add(tnt, (0.55, 0.75, 1.0, 1), 0.35)); tr.data.materials.append(tm)
    key(tr, "scale", [(1, (2.6, 2.6, 1)), (f1, (3.1, 3.1, 1))], linear=True)
    cam, tgt = camera((0.6, -6.9, 2.9), (0, 0, -0.7), lens=35)  # looking down on the orbit: an open ellipse around Earth
    key(cam, "location", [(1, (0.6, -6.9, 2.9)), (f1, (-0.4, -6.3, 2.6))])


def scene_comet(a, rng):
    import bpy
    world_stars(a.seed, density=1.1, nebula=0.15, tint=(0.05, 0.15, 0.4), tint2=(0.2, 0.05, 0.3))
    f1 = bpy.context.scene.frame_end
    sd = (1.0, -0.3, 0.25)  # sunlight from the right: tails stream to the left
    sun_light(sd, 5.0)
    root = bpy.data.objects.new("comet", None); bpy.context.collection.objects.link(root)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=0.16)
    nuc = bpy.context.object; nuc.parent = root
    tex = bpy.data.textures.new("rock", "CLOUDS"); tex.noise_scale = 0.1
    d = nuc.modifiers.new("d", "DISPLACE"); d.texture = tex; d.strength = 0.06
    nuc.scale = (1.3, 0.9, 0.85); bpy.ops.object.shade_smooth()
    nm = mat("nucleus"); nnt = nodes(nm); out_mat(nnt, N(nnt, "ShaderNodeBsdfPrincipled", Base_Color=(0.08, 0.07, 0.065, 1), Roughness=1.0).outputs[0])
    nuc.data.materials.append(nm)

    def tail(name, length, width, col, strength, bend, streaks, tilt):
        """Soft billboard tail in the XZ plane (faces the camera): head at the origin, streaming towards -X."""
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=8, size=1.0)
        t = bpy.context.object; t.name = name
        t.data.transform(__import__("mathutils").Matrix.Rotation(math.radians(90), 4, "X"))
        t.data.transform(__import__("mathutils").Matrix.Diagonal((length, 1, (width + abs(bend)) * 2.2, 1)))
        t.data.transform(__import__("mathutils").Matrix.Translation((-length / 2, 0, bend / 2)))
        m = mat(name, "BLEND"); nt = nodes(m)
        oc = N(nt, "ShaderNodeSeparateXYZ", Vector=coord(nt, "Object")).outputs
        u = math_(nt, "DIVIDE", oc[0], -length, clamp=True)  # 0 head .. 1 end
        half = math_(nt, "ADD", math_(nt, "MULTIPLY", math_(nt, "POWER", u, 0.6), width), 0.05)  # tail widens
        v = math_(nt, "DIVIDE", math_(nt, "SUBTRACT", oc[2], math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", u, u), bend)), half)  # curved tail
        across = math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", v, v), -3.0))
        fade = ramp(nt, u, [(0.0, (1, 1, 1)), (0.1, (0.75, 0.75, 0.75)), (0.5, (0.25, 0.25, 0.25)), (1.0, (0, 0, 0))]).outputs[0]
        mp = N(nt, "ShaderNodeMapping", Vector=coord(nt, "Object", (a.seed * 0.3, 0, 0)), Scale=(0.15, 1.0, streaks))
        st = N(nt, "ShaderNodeTexNoise", Vector=mp.outputs[0], Scale=4.0, Detail=6.0, Roughness=0.6)
        streak = math_(nt, "ADD", math_(nt, "MULTIPLY", ramp(nt, st.outputs[0], [(0.35, (0, 0, 0)), (0.7, (1, 1, 1))]).outputs[0], 0.8), 0.35)
        val = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", across, N(nt, "ShaderNodeSeparateColor", Color=fade).outputs[0]), streak)
        e = N(nt, "ShaderNodeEmission", Color=col); L(nt, math_(nt, "MULTIPLY", val, strength), e.inputs["Strength"])
        out_mat(nt, N(nt, "ShaderNodeAddShader", _0=N(nt, "ShaderNodeBsdfTransparent").outputs[0], _1=e.outputs[0]).outputs[0])
        t.data.materials.append(m); t.parent = root; t.rotation_euler = (0, tilt, 0)
        return t

    tail("dust", 9.0, 1.2, (1.0, 0.82, 0.55, 1), 2.2, -1.6, 2.0, 0.08)
    tail("ion", 13.0, 0.35, (0.3, 0.6, 1.0, 1), 3.5, 0, 9.0, -0.04)
    coma = sphere("coma", 0.45, seg=48); coma.parent = root
    cm = mat("coma", "BLEND", cull=True); cnt = nodes(cm)
    lw = N(cnt, "ShaderNodeLayerWeight", Blend=0.5)
    g = math_(cnt, "POWER", math_(cnt, "SUBTRACT", 1.0, lw.outputs["Facing"]), 9.0)
    ce = N(cnt, "ShaderNodeEmission", Color=(0.7, 0.88, 1.0, 1)); L(cnt, math_(cnt, "MULTIPLY", g, 5.0), ce.inputs["Strength"])
    out_mat(cnt, N(cnt, "ShaderNodeAddShader", _0=N(cnt, "ShaderNodeBsdfTransparent").outputs[0], _1=ce.outputs[0]).outputs[0])
    coma.data.materials.append(cm)
    key(nuc, "rotation_euler", [(1, (0, 0, 0)), (f1, (0.3, 0.8, 0.2))], linear=True)
    key(root, "location", [(1, (1.0, 0, 3.4)), (f1, (0.3, 0, 2.9))], linear=True)
    root.rotation_euler = (0, math.radians(-36), 0)  # tail runs down-left across the vertical frame
    cam, tgt = camera((-2.0, -15.0, -0.4), (-2.2, 0, -0.6), lens=35)
    key(cam, "location", [(1, (-2.0, -15.0, -0.4)), (f1, (-1.5, -13.6, -0.3))])


def scene_nebula(a, rng):
    import bpy
    world_stars(a.seed, density=1.2, nebula=0.25, tint=(0.4, 0.05, 0.3), tint2=(0.05, 0.2, 0.45))
    f1 = bpy.context.scene.frame_end
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    v = bpy.context.object; v.name = "nebula"; v.scale = (16, 10, 22)
    m = mat("neb"); nt = nodes(m)
    p = coord(nt, "Object", (a.seed * 0.53, a.seed * 0.29, 0))
    n1 = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=4.5, Detail=12.0, Roughness=0.66, Distortion=0.8)
    n2 = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=2.2, Detail=4.0, Distortion=0.5)
    n3 = N(nt, "ShaderNodeTexNoise", Vector=p, Scale=6.0, Detail=8.0, Roughness=0.6)
    oc = N(nt, "ShaderNodeVectorMath", attr__operation="LENGTH", _0=coord(nt, "Object")).outputs["Value"]
    edge = ramp(nt, oc, [(0.2, (1, 1, 1)), (0.48, (0, 0, 0))]).outputs[0]  # fade at the box edges
    dens = ramp(nt, n1.outputs[0], [(0.5, (0, 0, 0)), (0.7, (1, 1, 1))]).outputs[0]
    dens = mix_col(nt, 1.0, dens, edge, "MULTIPLY")
    pal = [(0.0, (1.0, 0.12, 0.35)), (0.35, (0.55, 0.12, 0.9)), (0.65, (0.08, 0.45, 1.0)), (1.0, (0.1, 0.9, 0.75))]
    if a.seed % 2: pal = [(0.0, (1.0, 0.45, 0.08)), (0.4, (0.95, 0.1, 0.25)), (0.7, (0.35, 0.1, 0.8)), (1.0, (0.05, 0.35, 0.9))]
    col = ramp(nt, n2.outputs[0], pal).outputs[0]
    dv = N(nt, "ShaderNodeSeparateColor", Color=dens).outputs[0]
    pv = N(nt, "ShaderNodeVolumePrincipled", Color=col)
    lanes = N(nt, "ShaderNodeSeparateColor", Color=ramp(nt, n3.outputs[0], [(0.5, (0, 0, 0)), (0.62, (1, 1, 1))]).outputs[0]).outputs[0]
    L(nt, math_(nt, "ADD", math_(nt, "MULTIPLY", dv, 0.25), math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", lanes, dv), 2.5)), pv.inputs["Density"])
    pv.inputs["Color"].default_value = (0.05, 0.03, 0.04, 1)
    for l in list(pv.inputs["Color"].links): nt.links.remove(l)
    L(nt, col, pv.inputs["Emission Color"])
    glow = math_(nt, "MULTIPLY", math_(nt, "POWER", dv, 1.3), math_(nt, "SUBTRACT", 1.0, math_(nt, "MULTIPLY", lanes, 0.85)))
    L(nt, math_(nt, "MULTIPLY", glow, 0.9), pv.inputs["Emission Strength"])
    o = nt.nodes.new("ShaderNodeOutputMaterial"); L(nt, pv.outputs[0], o.inputs["Volume"])
    v.data.materials.append(m)
    # bright young stars inside
    for i in range(6):
        s = sphere(f"star{i}", rng.uniform(0.03, 0.06), (rng.uniform(-4, 4), rng.uniform(-3, 3), rng.uniform(-6, 6)), seg=16)
        sm = mat(f"s{i}"); snt = nodes(sm); out_mat(snt, N(snt, "ShaderNodeEmission", Color=(0.85, 0.92, 1.0, 1), Strength=70.0).outputs[0])
        s.data.materials.append(sm)
    sc = bpy.context.scene
    sset(sc.eevee, volumetric_start=0.1, volumetric_end=40); bloom(sc, 0.15)
    cam, tgt = camera((0, -16, 0), (0, 0, 0), lens=32)
    key(cam, "location", [(1, (-0.8, -16, -0.6)), (f1, (0.8, -12.5, 0.6))])
    key(tgt, "location", [(1, (0, 0, 0)), (f1, (0.3, 0, 0.4))])


# ---------------------------------------------------------------- render + encode
def encode(frames_dir, fps, seconds, out, landscape=False):
    """PNG frames at `fps` -> 1080x1920 (1920x1080 landscape) 30 fps H.264: lanczos upscale, frame blending, light sharpen + grain against banding."""
    vf = (("scale=1920:1080" if landscape else "scale=1080:1920") + ":flags=lanczos,unsharp=5:5:0.5,noise=alls=3:allf=t,"
          + (f"framerate=fps=30:interp_start=0:interp_end=255:scene=100" if fps < 30 else "fps=30")
          + f",trim=duration={seconds:.3f},format=yuv420p")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(frames_dir, "f%04d.png"),
           "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


def other_camera(sc, spec):
    """--cam: replace the scene's camera with a slow move from one point to another, always looking at the target."""
    p0, p1, tgt, lens = spec.split(";"); v = lambda t: tuple(float(x) for x in t.split(","))
    cam, _ = camera(v(p0), v(tgt), float(lens))
    key(cam, "location", [(1, v(p0)), (sc.frame_end, v(p1))])


def main(argv):
    import bpy
    global LOOP
    a = parse(argv); a.out = os.path.abspath(a.out); LOOP = a.loop
    if not a.fps: a.fps = 12 if a.engine == "cycles" or legacy_eevee() else 8
    rng = random.Random(f"{a.scene}|{a.planet}|{a.seed}")
    t0 = time.time()
    reset(a)
    globals()[f"scene_{a.scene}"](a, rng)
    sc = bpy.context.scene
    if a.cam: other_camera(sc, a.cam)
    if a.piece:
        i, n = map(int, a.piece.split("/")); total = sc.frame_end - 1   # the last frame repeats the first one
        sc.frame_start, sc.frame_end = 1 + total * i // n, total * (i + 1) // n
    try: sc.render.threads_mode = "AUTO"
    except Exception: pass
    t1 = time.time()
    if a.frame is not None:
        sc.frame_set(int(round(sc.frame_start + a.frame * (sc.frame_end - sc.frame_start))))
        sc.render.filepath = a.out; bpy.ops.render.render(write_still=True)
        print(f"BLENDER_SCENES frame {a.scene} build {t1 - t0:.1f}s render {time.time() - t1:.1f}s"); return
    tmp = tempfile.mkdtemp(prefix="bscene")
    try:
        sc.render.filepath = os.path.join(tmp, "f")
        sc.render.use_file_extension = True
        bpy.ops.render.render(animation=True)
        # blender names frames f0001.png ...
        t2 = time.time()
        if a.piece:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-start_number", str(sc.frame_start), "-i", os.path.join(tmp, "f%04d.png"),
                            "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv444p", a.out], check=True)
        else: encode(tmp, a.fps, a.seconds, a.out, a.landscape)
        print(f"BLENDER_SCENES ok {a.scene} frames {sc.frame_end} build {t1 - t0:.1f}s render {t2 - t1:.1f}s encode {time.time() - t2:.1f}s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    try:
        main(argv)
    except SystemExit:
        raise
    except Exception as e:
        import traceback; traceback.print_exc()
        print("BLENDER_SCENES failed:", e)
        sys.exit(3)
