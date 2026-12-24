"""Makes the thumbnail subjects in assets/thumb_subjects (one object each, transparent WebP) with Blender. No downloads.

    blender -b --factory-startup -P tools/make_thumb_subjects.py -- <out dir> [name,name] [--px 900] [--samples 160]
    python tools/make_thumb_subjects.py pack <out dir> [name,name]    crop to the object, save as WebP in assets/thumb_subjects

Models, all built here from basic shapes: lighthouse, clock (three o'clock), colosseum, loaf, tree (four seasons), voyager, zipper,
anglerfish, sun, eye, hourglass, microwave, plate, snake, cold_hand, tap, helmet, prism, movie_camera, voyager_away, adrift. The Moon and the cut-open Earth are the models of src/blender_scenes.py. "pack" also makes moon_gone (the
Moon breaking up into squares) and eclipse (computed: a black disc in the light of the corona) plus black_hole and saturn (frames of our own shots in assets/space) and copies quiz/ emoji if <out dir>/quiz has them (lungs, octopus: <out dir>/emoji).
Sources of every file: assets/thumb_subjects/SOURCES.md. Blender 4.0 (Ubuntu 24.04), Cycles on the CPU: 1 to 3 minutes each.
"""
import math, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "thumb_subjects"


def dissolve(im, cell=22):
    """The right side of the picture breaks into squares that drift away."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(4); out = Image.new("RGBA", (int(im.width * 1.32), im.height))
    for y in range(0, im.height, cell):
        for x in range(0, im.width, cell):
            f = (x / im.width - .42 + rng.normal(0, .05)) / .58; t = im.crop((x, y, x + cell, y + cell))
            if f <= 0: out.paste(t, (x, y), t); continue
            if rng.random() < f * .62: continue
            k = max(5, int(cell * (1 - .55 * f))); t = t.resize((k, k))
            out.paste(t, (int(x + f ** 1.7 * im.width * rng.uniform(.08, .36)), int(y + f * rng.normal(0, 26))), t)
    return out


def shot(name, sec, disc, fade=0):
    """Frame of our own 3D shot in assets/space on a clear background: its light becomes the alpha, `disc` (centre x, y, radius x, y as
    shares of the frame) stays solid: the planet with its night side, the dark middle of the black hole."""
    import subprocess, tempfile
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    f = Path(tempfile.mkdtemp()) / "b.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(sec), "-i", str(ROOT / f"assets/space/{name}.mp4"), "-frames:v", "1", str(f)], check=True)
    im = Image.open(f).convert("RGB"); a = np.asarray(im).astype(np.float32); al = np.clip((a.max(-1) - 16) / (150 if fade else 40), 0, 1)
    solid = Image.new("L", im.size); w, h = im.size; x, y, rx, ry = disc[0] * w, disc[1] * h, disc[2] * w, disc[3] * h
    ImageDraw.Draw(solid).ellipse((x - rx, y - ry, x + rx, y + ry), fill=255)
    al = np.maximum(al, np.asarray(solid.filter(ImageFilter.GaussianBlur(3))) / 255.0); rgb = np.clip(a / np.maximum(al, .05)[..., None], 0, 255)
    if fade: q = np.arange(w); al = al * np.clip(np.minimum(q, w - 1 - q) / fade, 0, 1)  # the disc runs out of the frame
    return Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8), "RGBA")


def cut(im, l, t, r, b): return im.crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))


def fade_out(im, start=.5):
    """Fades along an ellipse, so a glow that runs out of the frame ends in a rounded tip and not in an upright edge."""
    import numpy as np
    from PIL import Image
    a = np.asarray(im).copy(); y, x = np.mgrid[0:im.height, 0:im.width]; q = np.hypot((x / (im.width - 1) - .5) * 2, (y / (im.height - 1) - .5) * 1.6)
    t = np.clip((1 - q) / (1 - start), 0, 1); a[..., 3] = a[..., 3] * t ** 2.2
    return Image.fromarray(a, "RGBA")


def eclipse(px=1000):
    """The Sun hidden by the Moon: a black disc, the pale streamers of the corona around it, a thin pink rim and one last bright point."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(5); y, x = (np.mgrid[0:px, 0:px] - px / 2) / (px / 2); r = np.hypot(x, y); t = np.arctan2(y, x); R0 = .53
    ray = sum(rng.uniform(.4, 1) / k ** .6 * np.sin(k * t + rng.uniform(0, 6.3) + 1.2 * np.sin(2 * t + k)) for k in (2, 3, 5, 9, 14, 23, 37, 61)) / 4
    h = np.maximum(r - R0, 0); long_ = 1 + .55 * np.cos(2 * t) + .75 * ray  # longer at the Sun's equator
    c = .95 * np.exp(-h / .035) + .62 * np.exp(-h / (.11 * np.maximum(long_, .25))) * (1 + .5 * ray); c *= np.clip((1 - r) / .4, 0, 1) ** 1.5
    rgb = np.array((.93, .96, 1.0))[None, None] * c[..., None] + np.array((1, .25, .35))[None, None] * (.8 * np.exp(-(h / .008) ** 2) * (.6 + ray).clip(0, 1))[..., None]
    b = np.hypot(x - R0 * .74, y + R0 * .69); gem = (1.5 * np.exp(-(b / .045) ** 2) + .4 * np.exp(-b / .05))[..., None]
    a = np.where(r < R0, 1, np.clip((rgb + gem).max(-1), 0, 1)); rgb = np.clip(np.where((r < R0)[..., None], gem, (rgb + gem) / np.maximum(a, .02)[..., None]), 0, 1)
    return Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), "RGBA")


def pack(src, only=None):
    from PIL import Image
    (OUT / "quiz").mkdir(parents=True, exist_ok=True)
    for p in sorted(Path(src).glob("quiz/*.png")): Image.open(p).convert("RGBA").save(OUT / "quiz" / f"{p.stem}.webp", quality=92, method=6)
    ims = {p.stem: Image.open(p).convert("RGBA") for p in sorted(Path(src).glob("*.png"))}
    if "moon" in ims: ims["moon_gone"] = dissolve(ims["moon"].crop(ims["moon"].getchannel("A").getbbox()))
    for n in ("lungs", "octopus"):  # emoji art as a big subject: 256 px drawn three times as large, with a hard edge again
        if (Path(src) / "emoji" / f"{n}.png").exists():
            im = Image.open(Path(src) / "emoji" / f"{n}.png").convert("RGBA"); im = im.resize((768, 768), Image.BICUBIC)
            im.putalpha(im.getchannel("A").point(lambda v: max(0, min(255, int((v - 128) * 3 + 128))))); ims[n] = im
    ims["eclipse"] = eclipse()
    if not only or {"black_hole", "saturn"} & set(only): space_shots(ims)
    for name, im in ims.items():
        if only and name not in only: continue
        box = im.getchannel("A").point(lambda v: 255 if v > (2 if name in ("black_hole", "eclipse") else 12) else 0).getbbox()  # the glow has to reach zero, 12 left a visible edge
        im.crop(box).save(OUT / f"{name}.webp", quality=90, method=6)
        print(name, im.crop(box).size)


def space_shots(ims):
    from PIL import ImageEnhance
    ims["black_hole"] = shot("black_hole", 3, (.5, .525, .104, .185), 170); ims["saturn"] = shot("saturn", 1, (.4865, .481, .136, .253))
    ims["black_hole"] = fade_out(cut(ims["black_hole"], .23, .165, .77, .885)); ims["saturn"] = ImageEnhance.Color(cut(ims["saturn"], .12, .10, .87, .99)).enhance(1.6)


if __name__ == "__main__" and "--" not in sys.argv:
    if len(sys.argv) not in (3, 4) or sys.argv[1] != "pack": raise SystemExit(__doc__)
    pack(sys.argv[2], sys.argv[3].split(",") if sys.argv[3:] else None); raise SystemExit

import bpy, bmesh
from mathutils import Vector

R = random.Random(7)


def mat(name, col, rough=0.5, metal=0.0, emit=0.0, noise=0.0, scale=8.0, col2=None, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    if col2 or bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
        tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        if col2:
            r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*col, 1); r.color_ramp.elements[1].color = (*col2, 1)
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.35, 0.65
            nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.05
            nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def put(o, m, smooth=True, bevel=0.0):
    o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
        o.data.use_auto_smooth = True; o.data.auto_smooth_angle = math.radians(40)
    return o


def cyl(m, r, h, at=(0, 0, 0), rot=(0, 0, 0), r2=None, v=64, bevel=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r if r2 is None else r2, depth=h, location=at, rotation=rot)
    return put(bpy.context.object, m, bevel=bevel)


def rod(m, a, b, r, r2=None, v=16):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(m, r, d.length, (a + b) / 2, r2=r2, v=v); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return o


def ball(m, r, at=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), seg=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=at, rotation=rot)
    o = bpy.context.object; o.scale = scale; return put(o, m)


def box(m, size, at=(0, 0, 0), rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=rot)
    o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return put(o, m, bevel=bevel)


def ring(m, r, t, at=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, major_segments=96, minor_segments=20, location=at, rotation=rot)
    return put(bpy.context.object, m)


def lathe(m, prof, v=96):
    """Solid of revolution from (radius, z) points."""
    me = bpy.data.meshes.new("l"); bm = bmesh.new(); rows = []
    for r, z in prof: rows.append([bm.verts.new((r * math.cos(2 * math.pi * i / v), r * math.sin(2 * math.pi * i / v), z)) for i in range(v)])
    for a, b in zip(rows, rows[1:]):
        for i in range(v): bm.faces.new((a[i], a[(i + 1) % v], b[(i + 1) % v], b[i]))
    bm.normal_update(); bm.to_mesh(me); o = bpy.data.objects.new("l", me); bpy.context.collection.objects.link(o); return put(o, m)


def light(at, power, size=3.0, col=(1, 1, 1), to=(0, 0, 0)):
    bpy.ops.object.light_add(type="AREA", location=at); o = bpy.context.object
    o.data.energy, o.data.size, o.data.color = power, size, col
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def camera(at, to, lens=60):
    bpy.ops.object.camera_add(location=at); o = bpy.context.object; o.data.lens = lens
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.camera = o


def three_lights(k=1.0, warm=(1, 0.93, 0.82), cool=(0.45, 0.65, 1.0)):
    light((-5, -7, 6), 900 * k, 3, warm); light((6, 3, 4), 900 * k, 2, cool); light((-6, 5, 2), 500 * k, 2, cool); light((4, -8, 0), 160 * k, 5)


# ---------------------------------------------------------------- the objects

def lighthouse():
    white, red = mat("w", (0.86, 0.84, 0.8), 0.6, bump=0.15, scale=20), mat("r", (0.72, 0.03, 0.03), 0.45)
    dark, lamp = mat("d", (0.03, 0.03, 0.04), 0.4, 0.6), mat("l", (1.0, 0.72, 0.25), emit=14)
    rock = mat("k", (0.10, 0.09, 0.085), 0.9, col2=(0.22, 0.2, 0.18), bump=1.0, scale=4)
    H, n = 4.6, 5
    rad = lambda z: 0.95 - 0.38 * z / H
    for i in range(n): cyl(red if i % 2 == 0 else white, rad(H * i / n), H / n, (0, 0, H * (i + .5) / n), r2=rad(H * (i + 1) / n))
    cyl(dark, 0.86, 0.12, (0, 0, H + .06), bevel=0.02); ring(dark, 0.82, 0.025, (0, 0, H + .42)); ring(dark, 0.82, 0.018, (0, 0, H + .27))
    for i in range(16): t = 2 * math.pi * i / 16; rod(dark, (.82 * math.cos(t), .82 * math.sin(t), H + .1), (.82 * math.cos(t), .82 * math.sin(t), H + .42), .018)
    cyl(lamp, 0.40, 0.72, (0, 0, H + .5))
    for i in range(8): t = 2 * math.pi * i / 8 + .2; rod(dark, (.45 * math.cos(t), .45 * math.sin(t), H + .1), (.45 * math.cos(t), .45 * math.sin(t), H + .9), .03)
    cyl(red, 0.62, 0.5, (0, 0, H + 1.13), r2=0.06); ball(dark, 0.09, (0, 0, H + 1.42))
    for z in (1.4, 3.1): box(dark, (0.22, 0.12, 0.36), (0, -rad(z) + .02, z))
    box(dark, (0.4, 0.14, 0.7), (0.0, -0.93, 0.35))
    for i in range(16):
        t = 2 * math.pi * i / 16; r = R.uniform(.7, 1.5)
        o = ball(rock, R.uniform(.45, .8), (r * math.cos(t), r * math.sin(t), -.35), (1, 1, R.uniform(.5, .8)), seg=24)
        d = o.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("t", "VORONOI"); tx.noise_scale = .6; d.texture = tx; d.strength = .35
    three_lights(1.3); camera((0, -15, 2.6), (0, 0, 2.55), 62)


def clock():
    red, white = mat("r", (0.80, 0.03, 0.03), 0.25, 0.1), mat("w", (0.95, 0.93, 0.86), 0.5)
    chrome, black = mat("c", (0.95, 0.62, 0.16), 0.42, .7), mat("b", (0.01, 0.01, 0.012), 0.4)
    F = (math.pi / 2, 0, 0)
    cyl(red, 2.0, 1.1, (0, 0, 0), F, bevel=.12); ring(chrome, 1.92, .13, (0, -.56, 0), F); cyl(white, 1.82, .05, (0, -.57, 0), F, v=96)
    for i in range(60):
        t = 2 * math.pi * i / 60; big = i % 5 == 0
        o = box(black, (.10 if big else .03, .03, .30 if big else .12), (1.62 * math.sin(t), -.61, 1.62 * math.cos(t)), (0, t, 0), 0)
    box(black, (.17, .05, 1.35), (0, -.66, .55), bevel=.01); box(black, (1.0, .05, .22), (.38, -.70, 0), bevel=.01); cyl(red, .16, .12, (0, -.72, 0), F)
    for s in (-1, 1):
        a = s * .62
        o = ball(chrome, .82, (s * 1.22, 0, 2.02), (1, 1, .72), (0, a, 0)); ball(chrome, .13, (s * 1.62, 0, 2.6)); rod(chrome, (s * 1.0, 0, 1.6), (s * 1.6, 0, 2.55), .06)
        rod(chrome, (s * 1.1, 0, -1.5), (s * 1.6, 0, -2.4), .16, .1); ball(chrome, .14, (s * 1.6, 0, -2.42))
    rod(chrome, (0, 0, 1.9), (0, 0, 2.6), .06); box(chrome, (.3, .22, .42), (0, 0, 2.62))
    three_lights(.9); camera((-2.2, -13, 1.0), (0, 0, .2), 72)


def colosseum():
    st = mat("s", (0.50, 0.36, 0.22), 0.9, col2=(0.74, 0.58, 0.40), bump=.6, scale=5); shade = mat("d", (0.30, 0.17, 0.09), 1)
    A, B, n = 3.4, 2.8, 48
    glow = mat("g", (1.0, 0.45, 0.10), emit=1.3)
    def bay(m, i, z, h, k=1.0, solid=False, dep=.42):
        """One bay of the wall: a round arch between two half piers (solid: a wall with a small window), bent along the ellipse."""
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        def at(u, w, q): t = t0 + (t1 - t0) * u; g = k * (1 - w); return (A * g * math.cos(t), B * g * math.sin(t), q)
        e = dep / 3.1; bm = bmesh.new()
        def slab(u0, u1, z00, z01, z1, w0=0.0, w1=e):  # bottom may slope from z00 to z01: a piece of the arch
            v = [bm.verts.new(at(u, w, q)) for w in (w0, w1) for u, q in ((u0, z00), (u1, z01), (u1, z1), (u0, z1))]
            for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([v[j] for j in f])
        if solid:
            slab(0, .36, z, z, z + h); slab(.64, 1, z, z, z + h); slab(.36, .64, z, z, z + h * .4); slab(.36, .64, z + h * .75, z + h * .75, z + h)
        else:
            u0, u1, sp = .19, .81, z + h * .46; slab(0, u0, z, z, z + h); slab(u1, 1, z, z, z + h); r = h * .34
            for j in range(10):
                f0, f1 = math.pi * (1 - j / 10), math.pi * (1 - (j + 1) / 10); c = lambda f: (.5 + .31 * math.cos(f), sp + r * math.sin(f))
                (a0, z00), (a1, z01) = c(f0), c(f1); slab(a0, a1, z00, z01, z + h)
        slab(-.05, .05, z, z, z + h, -.022, 0); slab(0, 1, z + h * .93, z + h * .93, z + h, -.03, 0)  # half column and cornice
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("b"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("b", me); bpy.context.collection.objects.link(o); put(o, m, False)
    for i in range(n):
        f = (i + .5) / n  # the high outer wall still stands on one side only
        full = .46 < f < .775
        for lv in range(3 if full else 2): bay(st, i, lv * .74, .74, 1.0 if full or lv < 2 else .9)
        if full: bay(st, i, 2.22, .72, solid=True)
        elif f < .80 and f > .775: bay(st, i, 1.48, .5, solid=True)
        for lv in range(2): bay(shade, i, lv * .74, .74, .80)
        if i % 5: bay(st, i, 1.48, .42 if i % 3 else .3, .80, solid=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=1.2, location=(0, 0, .7)); o = bpy.context.object; o.scale = (A * .62, B * .62, 1); put(o, glow)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1, depth=.2, location=(0, 0, -.1)); o = bpy.context.object; o.scale = (A * 1.09, B * 1.09, 1); put(o, st)
    three_lights(1.0, (1, .85, .62)); camera((1.5, -13, 5.0), (0, 0, 1.15), 62)


def loaf():
    crust = mat("c", (0.30, 0.11, 0.025), 0.62, col2=(0.62, 0.30, 0.09), bump=.5, scale=3.5); crumb = mat("i", (0.93, 0.78, 0.52), 0.85, bump=.5, scale=14)
    o = ball(crust, 2, (0, 0, 0), (1.18, 1.0, .62), seg=128)
    d = o.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("t", "CLOUDS"); tx.noise_scale = 1.1; d.texture = tx; d.strength = .28
    def cut(x0, y0, x1, y1, w):
        for k in range(26):
            f = k / 25; x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f; z = 1.24 * math.sqrt(max(0, 1 - (x / 2.36) ** 2 - (y / 2) ** 2)) + .0
            s = w * math.sin(math.pi * min(1, max(0.03, f))) ** .5
            ball(crumb, 1, (x, y, z - .05 + .0), (s, s, .13), seg=20)
    cut(-1.5, -.95, 1.5, .95, .26); cut(-1.35, 1.0, 1.35, -1.0, .26)
    fl = mat("f", (0.95, 0.92, 0.85), 1)
    for _ in range(260):
        t, r = R.uniform(0, 6.28), 2 * math.sqrt(R.random()) * .92; x, y = r * 1.18 * math.cos(t), r * math.sin(t)
        ball(fl, R.uniform(.012, .035), (x, y, 1.24 * math.sqrt(max(0, 1 - (r / 2) ** 2)) + .02), (1, 1, .4), seg=8)
    three_lights(1.0, (1, .86, .66), (1, .75, .5)); camera((0, -10, 7.2), (0, 0, .1), 72)


def tree():
    bark = mat("b", (0.10, 0.06, 0.04), 0.9, col2=(0.2, 0.13, 0.09), bump=.8, scale=6)
    cols = [mat("snow", (0.92, 0.95, 1.0), .7), mat("spring", (0.95, 0.42, 0.60), .6), mat("summer", (0.10, 0.42, 0.05), .6), mat("autumn", (0.95, 0.27, 0.02), .6)]
    tips = []
    def grow(p, d, ln, r, depth):
        q = p + d * ln; rod(bark, p, q, r, r * .72, 12)
        if depth == 0: tips.append(q); return
        for _ in range(3 if depth > 2 else 2 + (depth == 1)):
            v = Vector((R.uniform(-1.25, 1.25), R.uniform(-.75, .75), R.uniform(-.25, .7))); grow(q, (d * .62 + v * .95).normalized(), ln * R.uniform(.72, .9), r * .64, depth - 1)
        if depth < 3: tips.append(q)
    rod(bark, (0, 0, -2.6), (0, 0, -2.2), .62, .36); grow(Vector((0, 0, -2.3)), Vector((0, 0, 1)), 1.25, .40, 5)
    leaf = []
    for m in cols:  # one small leaf mesh per season
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.08, location=(0, 0, -50)); o = bpy.context.object; o.scale = (1, .75, .35); put(o, m); leaf.append(o.data)
    xs = sorted(t.x for t in tips); cut = [xs[int(len(xs) * f)] for f in (.25, .5, .75)]
    for t in tips:
        k = sum(t.x > c for c in cut)
        for _ in range(22 if k == 0 else 64):
            o = bpy.data.objects.new("leaf", leaf[k]); s = .20 if k == 0 else .36
            o.location = t + Vector((R.gauss(0, s), R.gauss(0, s), R.gauss(.06 if k == 0 else 0, s * (.3 if k == 0 else .85)))); o.rotation_euler = [R.uniform(0, 6.3) for _ in range(3)]
            bpy.context.collection.objects.link(o)
    grass = mat("g", (0.05, 0.13, 0.03), .9, bump=.6); ball(grass, 1.7, (0, 0, -2.75), (1, .8, .13))
    three_lights(1.5); camera((0, -15, .4), (0, 0, .1), 62)


def voyager():
    white, gold = mat("w", (0.88, 0.88, 0.86), .45), mat("g", (0.85, 0.52, 0.12), .3, .9, bump=.5, scale=12); grey = mat("m", (0.5, 0.5, 0.53), .35, .8); dark = mat("d", (0.03, 0.03, 0.035), .5)
    N = 24; dish = lathe(white, [(1.9 * i / N, .62 * (i / N) ** 2) for i in range(N + 1)] + [(1.9 * i / N, .62 * (i / N) ** 2 - .05) for i in range(N, -1, -1)])
    ring(grey, 1.9, .035, (0, 0, .6))
    for r_ in (.75, 1.35): ring(grey, r_, .022, (0, 0, .62 * (r_ / 1.9) ** 2 + .01))
    for i in range(3): t = 2 * math.pi * i / 3 + .5; rod(dark, (1.25 * math.cos(t), 1.25 * math.sin(t), .27), (.16 * math.cos(t), .16 * math.sin(t), 1.35), .035)
    cyl(white, .30, .22, (0, 0, 1.4), r2=.2); cyl(grey, .2, .5, (0, 0, .25), r2=.12)
    cyl(dark, .95, .5, (0, 0, -.42), v=10, bevel=.02)
    for i in range(10): t = 2 * math.pi * (i + .5) / 10; box(gold if i % 3 == 0 else white, (.5, .04, .4), (.93 * math.cos(t), .93 * math.sin(t), -.42), (0, 0, t + math.pi / 2), .01)
    cyl(gold, .30, .04, (.955 * math.cos(-1.1), .955 * math.sin(-1.1), -.42), (math.pi / 2, 0, -1.1 + math.pi / 2))
    def truss(a, b, w=.10):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.cross(Vector((0, 0, 1))).normalized() * w; v = d.cross(u).normalized() * w
        c = [u, -u * .5 + v * .87, -u * .5 - v * .87]; n = int((b - a).length / .28)
        for q in c: rod(grey, a + q, b + q, .018, v=8)
        for k in range(n): p0, p1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n; rod(grey, p0 + c[k % 3], p1 + c[(k + 1) % 3], .012, v=6)
    truss((.8, 0, -.45), (3.6, 0, -.75)); box(white, (.6, .5, .5), (3.55, 0, -.8)); cyl(dark, .16, .5, (3.75, -.35, -.8), (math.pi / 2, 0, 0)); box(gold, (.4, .4, .3), (2.3, 0, -.75))
    truss((-.8, 0, -.45), (-2.2, 0, -.6))
    for i in range(3): cyl(dark, .24, .62, (-2.3 - i * .68, 0, -.62), (0, math.pi / 2, 0), bevel=.03); ring(grey, .25, .03, (-2.0 - i * .68, 0, -.62), (0, math.pi / 2, 0))
    rod(grey, (-.6, .6, -.5), (-2.3, 2.4, .85), .03); rod(grey, (-.4, -.8, -.6), (-1.15, -1.75, -1.5), .03)
    root = bpy.data.objects.new("root", None); bpy.context.collection.objects.link(root)
    for o in list(bpy.context.collection.objects):
        if o is not root and o.type == "MESH": o.parent = root
    root.rotation_euler = (math.radians(58), math.radians(-24), math.radians(12))
    three_lights(1.2); camera((0, -15, 1.4), (.1, 0, .1), 56)


def zipper():
    brass, cloth = mat("b", (0.90, 0.62, 0.22), .28, 1.0), mat("c", (0.05, 0.13, 0.42), .95, bump=.9, scale=60)
    steel = mat("s", (0.82, 0.82, 0.86), .18, 1.0); half = lambda z: 0 if z < 0 else .34 * z ** 1.28  # closed below the slider, open above
    N = 34; z0, z1 = -3.0, 3.0
    for s in (-1, 1):
        bm = bmesh.new(); rows = []
        for i in range(61):
            z = z0 - .2 + (z1 - z0 + .4) * i / 60; x = half(z) + .12; rows.append([bm.verts.new((s * a, y, z)) for a, y in ((x, -.05), (x + 1.15, -.05), (x + 1.15, .05), (x, .05))])
        for a, b in zip(rows, rows[1:]):
            for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("t"); bm.to_mesh(me); o = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(o); put(o, cloth, False)
        for i in range(N):
            z = z0 + (z1 - z0) * (i + (.5 if s > 0 else 0)) / N; sl = math.atan((half(z + .05) - half(z - .05)) / .1) if z > .1 else 0
            box(brass, (.42, .26, .105), (s * (half(z) + .10), -.02, z), (0, s * sl, 0), .025)
    box(steel, (.86, .5, .9), (0, -.05, .10), bevel=.13); box(steel, (.22, .3, .55), (0, -.36, .18), bevel=.07)
    box(steel, (.46, .1, 1.55), (0, -.55, -.78), (math.radians(5), 0, 0), .05); ring(steel, .2, .07, (0, -.50, .02), (math.pi / 2, 0, 0))
    three_lights(1.0); camera((-3, -13, 1.2), (0, 0, 0), 66)


def anglerfish():
    skin = mat("s", (0.10, 0.045, 0.03), .5, col2=(0.30, 0.15, 0.09), bump=1.0, scale=5); mouth = mat("m", (0.10, 0.0, 0.0), .8); tooth = mat("t", (0.92, 0.9, 0.78), .3)
    lure, eye, pup = mat("l", (0.35, 1.0, 0.85), emit=30), mat("e", (0.75, 0.9, 0.95), .1, emit=.6), mat("p", (0, 0, 0), .1)
    o = ball(skin, 1.9, (.4, 0, 0), (1.12, .82, 1.0), seg=128)
    d = o.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("t", "CLOUDS"); tx.noise_scale = .5; d.texture = tx; d.strength = .22
    ball(mouth, 1.25, (-1.05, -.25, -.45), (.95, .95, .74), (0, math.radians(18), 0))
    for up in (0, 1):  # two rows of long teeth around the open mouth
        c, rx, rz = Vector((-1.05, -.25, -.45)), 1.24, .98
        for i in range(17):
            t = math.pi * (i + .5) / 17; ang = math.pi * .98 + (t - math.pi / 2) * 1.05
            base = c + Vector((math.cos(ang) * 1.22, math.sin(ang) * -1.0 * -1, 0)) + Vector((0, 0, (.62 if up else -.62) + .18 * (-1 if up else 1) * abs(math.cos(t))))
            ln = R.uniform(.45, .85); rod(tooth, base, base + Vector((-.10, 0, -ln if up else ln)), .085, .004, 10)
    lip = lambda z: ring(skin, 1.2, .17, (-1.05, -.2, z), (0, math.radians(4 if z > 0 else -4), 0))
    lip(.22); lip(-1.12)
    ball(eye, .25, (-.55, -1.32, .95)); ball(pup, .13, (-.68, -1.50, .98))
    P = [(-.1, -.2, 1.8), (-.5, -.35, 2.6), (-1.3, -.5, 3.0), (-2.1, -.6, 2.7), (-2.45, -.65, 2.1)]
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .065; sp = cu.splines.new("NURBS"); sp.points.add(len(P) - 1); sp.use_endpoint_u = True; sp.order_u = 4
    for q, p in zip(sp.points, P): q.co = (*p, 1)
    co = bpy.data.objects.new("c", cu); bpy.context.collection.objects.link(co); cu.materials.append(skin)
    ball(lure, .27, (-2.45, -.65, 1.95)); bpy.ops.object.light_add(type="POINT", location=(-2.5, -1.3, 1.6)); bpy.context.object.data.energy = 260; bpy.context.object.data.color = (.4, 1, .9)
    def fin(pts, n=7):
        for i in range(n):
            f = i / (n - 1); a = Vector(pts[0]).lerp(Vector(pts[1]), f); b = Vector(pts[2]).lerp(Vector(pts[3]), f); rod(skin, a, b, .10, .03, 8)
        me = bpy.data.meshes.new("f"); me.from_pydata([pts[0], pts[1], pts[3], pts[2]], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("f", me); bpy.context.collection.objects.link(o); put(o, skin, False)
    ball(skin, .8, (2.4, 0, 0), (1.3, .55, .75)); fin([(3.1, 0, .35), (3.1, 0, -.35), (4.3, 0, 1.25), (4.3, 0, -1.25)]); fin([(.6, 0, 1.8), (2.0, 0, 1.0), (1.6, 0, 2.6), (2.9, 0, 1.5)]); fin([(.9, -1.45, .1), (.9, -1.4, -.6), (1.9, -2.0, .35), (1.8, -1.9, -.9)], 5)
    three_lights(1.0, (.8, .95, 1), (.35, .6, 1)); camera((-3.2, -15, .8), (.45, 0, .5), 62)


def scenes():
    sys.path.insert(0, str(ROOT / "src")); import blender_scenes as B
    return B


def planet(kind, r=1.0, at=(0, 0, 0), seed=3, sun=(-.75, -.75, .45), turn=(.3, 0, 0)):
    root, parts = scenes().make_planet(kind, r, seed, at, sun); root.rotation_euler = turn; return parts


def moon(): planet("moon"); scenes().sun_light((-.75, -.75, .45), 7.5); camera((0, -8, 0), (0, 0, 0), 110)


def moons():
    """Three of the great moons, each its own colour: grey rock, yellow sulphur, cracked white ice."""
    planet("moon", 1.0, (-.35, 0, .28)); scenes().sun_light((-.75, -.75, .45), 7.0)
    io = mat("io", (0.80, 0.30, 0.03), .8, col2=(0.90, 0.62, 0.14), bump=.4, scale=3); ball(io, .62, (.95, -1.0, -.42))
    ice = mat("ice", (0.80, 0.80, 0.78), .5); nt = ice.node_tree; N = nt.nodes.new; L = nt.links.new
    tc, no, ad, vo, rp = (N("ShaderNode" + k) for k in ("TexCoord", "TexNoise", "VectorMath", "TexVoronoi", "ValToRGB")); vo.feature = "DISTANCE_TO_EDGE"
    no.inputs["Scale"].default_value = 3; vo.inputs["Scale"].default_value = 3.2; L(tc.outputs["Object"], no.inputs["Vector"])
    L(tc.outputs["Object"], ad.inputs[0]); L(no.outputs["Color"], ad.inputs[1]); L(ad.outputs[0], vo.inputs["Vector"]); L(vo.outputs["Distance"], rp.inputs["Fac"])
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.36, .12, .05, 1), (.86, .87, .88, 1); rp.color_ramp.elements[1].position = .07
    L(rp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"]); ball(ice, .48, (-.95, -1.3, -.74))
    camera((0, -10, 0), (.12, 0, 0), 97)


def earth_core():
    B = scenes(); B.scene_earth_core_cutaway(B.parse(["--scene", "earth_core_cutaway", "--out", "x"]), random.Random(1)); camera((2.2, -10, 3.0), (0, 0, 0), 108)


def sun():
    m = bpy.data.materials.new("sun"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    tc, no, rp, lw, mx, em, out = (N("ShaderNode" + k) for k in ("TexCoord", "TexNoise", "ValToRGB", "LayerWeight", "MixRGB", "Emission", "OutputMaterial"))
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 8, 14, .5; L(tc.outputs["Object"], no.inputs["Vector"])
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .40, .60; rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.62, .05, .0, 1), (1, .50, .06, 1)
    L(no.outputs["Fac"], rp.inputs["Fac"]); lw.inputs["Blend"].default_value = .35; L(lw.outputs["Facing"], mx.inputs["Fac"]); L(rp.outputs["Color"], mx.inputs["Color1"]); mx.inputs["Color2"].default_value = (.9, .13, .0, 1)
    L(mx.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.7; L(em.outputs["Emission"], out.inputs["Surface"]); ball(m, 1.0, seg=128)
    camera((0, -8, 0), (0, 0, 0), 110)


def eye():
    """A wide open, bloodshot eyeball that looks at the viewer."""
    white, iris, pup = mat("w", (0.93, 0.88, 0.84), .18), mat("i", (0.03, 0.20, 0.55), .3, col2=(0.25, 0.62, 0.85), scale=14), mat("p", (0, 0, 0), .05)
    rim, red, lens = mat("r", (0.01, 0.04, 0.12), .3), mat("v", (0.62, 0.01, 0.01), .3), mat("g", (1, 1, 1), .02)
    ball(white, 2, seg=128); F = (math.pi / 2, 0, 0); cap = lambda m, r, d: ball(m, 1, (0, -math.sqrt(4 - r * r), 0), (r, d, r), seg=96)
    cap(rim, .94, .20); cap(iris, .86, .25); cap(pup, .40, .31)
    for i in range(48):  # fibres of the iris
        t = 2 * math.pi * i / 48; r1 = R.uniform(.66, .84); q = lambda r: (r * math.cos(t), -math.sqrt(4 - .74) - .25 * math.sqrt(max(0, 1 - (r / .86) ** 2)) - .008, r * math.sin(t)); rod(iris if i % 3 else rim, q(.42), q(r1), .012, .006, 6)
    ball(mat("s", (1, 1, 1), .1, emit=5), .13, (-.24, -2.12, .32), (1, .3, 1.2))
    def vein(a, r, w, n):  # wanders from the edge of the ball towards the iris and splits
        pts = []
        while r > R.uniform(1.0, 1.25) and len(pts) < n: pts.append((a, r)); r -= .06; a += R.uniform(-.05, .05)
        at = lambda a, r: Vector((r * math.cos(a), -math.sqrt(max(0, 4 - r * r)), r * math.sin(a))) * 1.002
        for k, (b, c) in enumerate(zip(pts, pts[1:])): rod(red, at(*b), at(*c), w * (1 - .7 * k / n), w * (1 - .7 * (k + 1) / n), 6); ball(red, w * (1 - .7 * k / n), at(*b), seg=8)
        if w > .015 and len(pts) > 4:
            for k, side in ((2, .05), (4, -.05)): vein(pts[k][0] + side, pts[k][1], w * .6, n - k)
    for i in range(22): vein(2 * math.pi * i / 22 + R.uniform(-.1, .1), 1.9, R.uniform(.018, .034), 15)
    three_lights(.8, (1, .95, .9)); camera((0, -13, 0), (0, 0, 0), 92)


def hourglass():
    wood, sand = mat("w", (0.36, 0.12, 0.03), .35, col2=(0.55, 0.22, 0.06), bump=.2, scale=3), mat("s", (0.98, 0.62, 0.14), .9, emit=.25, bump=.4, scale=40)
    glass = bpy.data.materials.new("g"); glass.use_nodes = True; nt = glass.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    tr, gl, lw, mx, out = (N("ShaderNode" + k) for k in ("BsdfTransparent", "BsdfGlossy", "LayerWeight", "MixShader", "OutputMaterial"))
    tr.inputs[0].default_value = (.80, .90, 1, 1); gl.inputs["Roughness"].default_value = .05; lw.inputs["Blend"].default_value = .45
    L(lw.outputs["Facing"], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])
    rad = lambda z: .10 + 1.28 * math.sin(min(1, abs(z) / 1.75) * math.pi / 2) ** 1.25 * (1 if abs(z) < 1.75 else math.sqrt(max(0, 1 - ((abs(z) - 1.75) / .5) ** 2)) * .35 + .65)
    zs = [-2.2 + 4.4 * i / 80 for i in range(81)]; lathe(glass, [(rad(z), z) for z in zs])
    top = [z for z in zs if 0 <= z <= .95]; lathe(sand, [(rad(z) * .95, z) for z in top] + [(rad(.95) * .5, .86), (.01, .70)])
    low = [z for z in zs if z <= -1.25]; lathe(sand, [(.01, -2.2)] + [(rad(z) * .95, z) for z in low] + [(.55, -.95), (.01, -.62)]); rod(sand, (0, 0, .1), (0, 0, -.8), .035)
    for s in (-1, 1): cyl(wood, 1.75, .26, (0, 0, s * 2.35), bevel=.07); cyl(wood, 1.5, .16, (0, 0, s * 2.18), bevel=.05)
    for i in range(3):
        t = 2 * math.pi * i / 3 + .5; x, y = 1.52 * math.cos(t), 1.52 * math.sin(t); rod(wood, (x, y, -2.3), (x, y, 2.3), .085)
        for z in (-1.1, 0, 1.1): ball(wood, .15, (x, y, z), (1, 1, 1.3), seg=24)
    three_lights(1.2); camera((0, -14, 1.6), (0, 0, 0), 74)


def microwave():
    shell, dark, win = mat("s", (0.86, 0.86, 0.84), .35), mat("d", (0.02, 0.02, 0.025), .3), mat("i", (1.0, 0.55, 0.16), .7, emit=1.6)
    steel, panel, led = mat("m", (0.75, 0.75, 0.78), .2, .95), mat("p", (0.10, 0.10, 0.12), .4), mat("l", (0.1, 1.0, 0.45), emit=8)
    box(shell, (5.2, 2.8, .14), (0, 0, 1.5), bevel=.05); box(shell, (5.2, 2.8, .14), (0, 0, -1.5), bevel=.05); box(shell, (.14, 2.8, 3.0), (-2.55, 0, 0)); box(shell, (1.4, 2.8, 3.0), (1.9, 0, 0)); box(win, (3.8, .1, 3.0), (-.6, 1.3, 0))
    for x, z, w, h in ((-.6, 1.25, 3.9, .5), (-.6, -1.25, 3.9, .5), (-2.35, 0, .4, 2.04), (1.1, 0, .5, 2.04)): box(shell, (w, .22, h), (x, -1.48, z), bevel=.04)
    for i in range(1, 22): box(dark, (.018, .03, 2.0), (-2.15 + 3.0 * i / 22, -1.42, 0), bevel=0)  # the mesh in the window
    for i in range(1, 15): box(dark, (3.0, .03, .018), (-.65, -1.42, -1.0 + 2.0 * i / 15), bevel=0)
    rod(steel, (.98, -1.78, -1.05), (.98, -1.78, 1.05), .075)
    for z in (-.9, .9): rod(steel, (.98, -1.78, z), (.98, -1.5, z), .06)
    box(panel, (1.02, .1, 2.6), (1.96, -1.46, 0), bevel=.04); box(dark, (.84, .06, .42), (1.96, -1.52, .95), bevel=.02)
    def digit(ch, x, z, k=.13):  # seven segment display
        seg = {"a": (0, k, 1), "b": (k / 2, k / 2, 0), "c": (k / 2, -k / 2, 0), "d": (0, -k, 1), "e": (-k / 2, -k / 2, 0), "f": (-k / 2, k / 2, 0), "g": (0, 0, 1)}
        for c in {"0": "abcdef", "1": "bc", "3": "abgcd"}[ch]: dx, dz, flat = seg[c]; box(led, (k if flat else .025, .02, .025 if flat else k), (x + dx, -1.56, z + dz), bevel=0)
    for ch, x in (("1", 1.68), ("3", 2.04), ("0", 2.24)): digit(ch, x, .95)
    for z in (.89, 1.01): box(led, (.03, .02, .03), (1.86, -1.56, z), bevel=0)
    for r in range(4):
        for c in range(3): box(steel, (.22, .06, .2), (1.67 + .29 * c, -1.52, .42 - .33 * r), bevel=.02)
    box(steel, (.8, .06, .24), (1.96, -1.52, -1.0), bevel=.03)
    cyl(mat("t", (0.75, 0.88, 0.95), .1), 1.15, .06, (-.65, -.1, -1.15)); mug = mat("c", (0.75, 0.05, 0.05), .3); cyl(mug, .42, .85, (-.65, -.3, -.68), bevel=.05); ring(mug, .26, .07, (-.18, -.3, -.68), (math.pi / 2, 0, 0))
    for x in (-2.1, 2.1): cyl(dark, .16, .2, (x, -1.0, -1.65))
    bpy.ops.object.light_add(type="POINT", location=(-.65, -.2, 1.1)); bpy.context.object.data.energy = 220; bpy.context.object.data.color = (1, .7, .35)
    three_lights(1.0); camera((-3.2, -15, 3.0), (0, 0, -.05), 66)


def plate():
    """An empty plate with a fork and a knife, seen from above. The plate is a clock: hour marks and two hands (ten past ten)."""
    china, steel, blue = mat("c", (0.90, 0.90, 0.88), .22), mat("s", (0.80, 0.80, 0.84), .22, 1.0), mat("b", (0.04, 0.16, 0.45), .3)
    lathe(china, [(0, .02), (1.25, .02), (1.42, .10), (1.95, .30), (2.02, .30), (2.02, .24), (1.45, 0), (.01, -.05)]); ring(blue, 1.88, .035, (0, 0, .29)); ring(blue, 1.36, .02, (0, 0, .075))
    ink, red = mat("i", (.02, .025, .05), .4), mat("r", (.75, .02, .02), .35)  # the clock
    for k in range(12):
        a = math.radians(30 * k); r0 = 1.42 if k % 3 else 1.26; rod(ink, (r0 * math.sin(a), r0 * math.cos(a), .33), (1.74 * math.sin(a), 1.74 * math.cos(a), .33), .035 if k % 3 else .07)
    for deg, ln, th in ((305, .92, .10), (60, 1.36, .07)):
        a = math.radians(deg); rod(ink, (-.22 * math.sin(a), -.22 * math.cos(a), .42), (ln * math.sin(a), ln * math.cos(a), .42), th, th * .6)
    ball(red, 1, (0, 0, .46), (.17, .17, .10), seg=48)
    x = -2.72  # fork: four tines, a neck and a handle
    for k in range(4): rod(steel, (x - .27 + .18 * k, .70, .16), (x - .27 + .18 * k, 1.75, .16), .055, .035, 12)
    ball(steel, 1, (x, .60, .16), (.33, .40, .12), seg=48); rod(steel, (x, .45, .16), (x, -.35, .16), .07, .075); ball(steel, 1, (x, -1.15, .16), (.15, .95, .07), seg=48)
    x = 2.72; bm = bmesh.new(); me = bpy.data.meshes.new("k")  # knife: a flat blade with a round tip
    side = [(-.17, -.1), (-.19, 1.2), (-.10, 1.62), (.05, 1.78), (.16, 1.70), (.17, -.1)]
    lo, hi = ([bm.verts.new((x + a, b, z)) for a, b in side] for z in (.12, .18)); bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(len(side)): j = (i + 1) % len(side); bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); o = bpy.data.objects.new("k", me); bpy.context.collection.objects.link(o); put(o, steel, False, .02); ball(steel, 1, (x, -1.05, .16), (.17, 1.05, .09), seg=48)
    light((-4, 3, 8), 900, 4, (1, .95, .86)); light((5, -4, 6), 500, 3, (.6, .75, 1)); camera((0, -4.6, 14), (0, 0, 0), 84)


def snake():
    """A coiled snake with its head up and its tongue out."""
    skin = mat("s", (0.10, 0.30, 0.03), .35, col2=(0.55, 0.62, 0.06), bump=.5, scale=4.5); belly = mat("b", (0.80, 0.76, 0.40), .4); eye_, pup, tongue = mat("e", (1.0, 0.65, 0.02), .1, emit=1.2), mat("p", (0, 0, 0), .1), mat("t", (0.85, 0.02, 0.05), .3)
    pts = []  # (x, y, z, radius): tail, two and a half coils, then up in an S to the head
    for i in range(121):
        f = i / 120; t = -.6 + f * 2 * math.pi * 2.75; r = 2.25 - .95 * f; pts.append((r * math.cos(t), r * .85 * math.sin(t), -1.75 + 1.45 * f, .06 + .42 * min(1, f * 2.4)))
    x0, y0, z0, _ = pts[-1]; end = Vector((-.62, -1.2, 2.15)); a, b = Vector((x0, y0, z0)), Vector((x0 + .2, y0 + .6, z0 + 1.0)); c = Vector((.75, -.1, 2.25))
    for i in range(1, 41):
        f = i / 40; p = a * (1 - f) ** 3 + b * 3 * f * (1 - f) ** 2 + c * 3 * f * f * (1 - f) + end * f ** 3; pts.append((*p, .48 - .14 * f))
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1; cu.bevel_resolution = 8; cu.use_fill_caps = True; sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for q, (x, y, z, r) in zip(sp.points, pts): q.co = (x, y, z, 1); q.radius = r
    o = bpy.data.objects.new("c", cu); bpy.context.collection.objects.link(o); cu.materials.append(skin); sp.use_smooth = True
    h = end + Vector((-.22, -.38, -.02)); root = bpy.data.objects.new("h", None); bpy.context.collection.objects.link(root); have = set(bpy.data.objects)
    ball(skin, 1, (0, -.10, .05), (.50, .74, .34)); ball(belly, 1, (0, -.12, -.10), (.44, .68, .24)); ball(skin, 1, (0, -.62, .02), (.33, .36, .23))
    for s in (-1, 1): ball(eye_, .135, (s * .34, -.42, .22)); ball(pup, 1, (s * .385, -.52, .235), (.035, .05, .11)); ball(pup, .03, (s * .12, -.95, .08))
    rod(tongue, (0, -.85, -.10), (0, -1.35, -.16), .035)
    for s in (-1, 1): rod(tongue, (0, -1.34, -.16), (s * .16, -1.66, -.10), .03, .008)
    for o in set(bpy.data.objects) - have: o.parent = root
    root.location = h; root.rotation_euler = (math.radians(8), 0, math.radians(-38)); root.scale = (1.15,) * 3
    three_lights(1.2); camera((-1.0, -14, 3.2), (-.1, 0, .25), 72)


def cold_hand():
    """An open hand: the warm red is left in the palm, the fingers are blue and white with frost."""
    mb = bpy.data.metaballs.new("h"); mb.resolution = mb.render_resolution = .05; mb.threshold = .2; o = bpy.data.objects.new("h", mb); bpy.context.collection.objects.link(o)
    def limb(a, b, r0, r1, n=14):
        a, b = Vector(a), Vector(b)
        for i in range(n): f = i / (n - 1); e = mb.elements.new(); e.co = a.lerp(b, f); e.radius = (r0 + (r1 - r0) * f) * 1.42; e.stiffness = 3
    for (x0, x1, z1, r) in ((-.72, -1.02, 2.20, .27), (-.25, -.32, 2.62, .29), (.22, .30, 2.46, .28), (.66, .92, 1.86, .24)): limb((x0, 0, .55), (x1, -.05, z1), r, r * .84)
    limb((.72, -.05, -.75), (1.78, -.25, .62), .36, .25)
    for x, r in ((-.58, .42), (-.18, .45), (.22, .45), (.56, .40)): limb((x * .8, 0, -.95), (x, 0, .52), r, r * .9, 10)
    limb((0, .02, -1.0), (0, .06, -2.3), .56, .54, 10); limb((-.18, .02, -1.0), (-.16, .06, -2.3), .5, .5, 10); limb((.18, .02, -1.0), (.16, .06, -2.3), .5, .5, 10)
    m = mat("skin", (0.8, 0.2, 0.12), .5, bump=.12, scale=9); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    tc, sx, mr, rp = (N("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB")); L(tc.outputs["Object"], sx.inputs[0]); L(sx.outputs["Z"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.6, 2.8; e = rp.color_ramp.elements; e[0].color, e[1].color = (.80, .06, .02, 1), (.70, .88, 1, 1)
    for q, col in ((.38, (.86, .20, .10, 1)), (.56, (.42, .22, .50, 1)), (.72, (.05, .25, .80, 1))): n = e.new(q); n.color = col
    L(mr.outputs[0], rp.inputs[0]); L(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"]); mb.materials.append(m)
    ice = mat("ice", (0.88, 0.95, 1.0), .25)
    for x, z in ((-1.02, 2.20), (-.32, 2.62), (.30, 2.46), (.92, 1.86), (1.78, .62)):  # frost on the finger tips
        for _ in range(26):
            t, q = R.uniform(0, 6.28), R.uniform(.35, 1); r = .25; ball(ice, R.uniform(.018, .05), (x + r * q * math.cos(t), -.10 - r * math.sqrt(max(0, 1 - q * q)), z - .12 + r * q * math.sin(t)), seg=8)
    three_lights(.9, (1, .92, .85)); camera((0, -14, .1), (.15, 0, .05), 78)


def tap():
    """A water tap with one last drop."""
    steel, red = mat("s", (0.80, 0.58, 0.24), .22, 1.0), mat("r", (0.75, 0.03, 0.03), .3); drop = mat("d", (0.10, 0.45, 0.95), .06, emit=.5)
    F = (math.pi / 2, 0, 0); cyl(steel, .95, .22, (2.5, 0, .7), (0, math.pi / 2, 0), bevel=.05); cyl(steel, .46, 2.9, (1.1, 0, .7), (0, math.pi / 2, 0)); cyl(steel, .62, .35, (1.9, 0, .7), (0, math.pi / 2, 0), bevel=.05, v=6)
    P = [(0, .7), (-.7, .7), (-1.35, .5), (-1.62, -.05), (-1.66, -.75)]; cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .44; cu.bevel_resolution = 12; sp = cu.splines.new("NURBS"); sp.points.add(len(P) - 1); sp.use_endpoint_u = True; sp.order_u = 4
    for q, p in zip(sp.points, P): q.co = (p[0], 0, p[1], 1)
    co = bpy.data.objects.new("c", cu); bpy.context.collection.objects.link(co); cu.materials.append(steel); cyl(steel, .54, .28, (-1.66, 0, -.80), bevel=.06); cyl(mat("k", (0, 0, 0), .8), .36, .04, (-1.66, 0, -.945))
    ball(steel, .66, (.35, 0, .72)); cyl(steel, .40, .8, (.35, 0, 1.4), r2=.3); cyl(steel, .46, .2, (.35, 0, 1.35), bevel=.04, v=6); rod(steel, (.35, 0, 1.7), (.35, 0, 2.2), .13)
    ring(red, .80, .15, (.35, 0, 2.25), (math.radians(14), 0, 0)); ball(red, .24, (.35, 0, 2.27))
    for i in range(4): t = math.pi * i / 2 + .5; rod(red, (.35, 0, 2.25), (.35 + .8 * math.cos(t), .8 * math.sin(t), 2.25 + .2 * math.sin(t)), .085)
    prof = [(.01, 1.0)] + [(.36 * math.sin(math.pi * f) * f ** .9 * 1.22 + .008, 1.0 - 1.15 * f) for f in [i / 40 for i in range(1, 40)]] + [(.01, -.15)]
    o = lathe(drop, prof[::-1]); o.location = (-1.66, 0, -2.25); ball(mat("h", (1, 1, 1), .1, emit=4), .06, (-1.79, -.36, -1.98), (.8, .4, 1.5))
    three_lights(1.2); camera((-1.5, -14, 1.6), (.3, 0, .08), 74)


def helmet():
    """A space helmet with a gold visor and a crack in it."""
    white, grey, gold = mat("w", (0.88, 0.88, 0.87), .35), mat("g", (0.32, 0.33, 0.36), .4, .7), mat("v", (1.0, 0.50, 0.06), .09, .85, emit=.16); red, crack = mat("r", (0.75, 0.03, 0.03), .4), mat("c", (0.95, 0.97, 1.0), .6, emit=1.4)
    ball(white, 2.0, (0, 0, .2), (1, 1, 1.02), seg=128); ball(grey, 1, (0, -.58, .22), (1.66, 1.54, 1.40), seg=128); ball(gold, 1, (0, -.70, .22), (1.52, 1.52, 1.26), seg=128)
    for s in (-1, 1): cyl(grey, .56, .36, (s * 1.98, .1, .15), (0, math.pi / 2, 0), bevel=.08); cyl(red, .34, .2, (s * 2.18, .1, .15), (0, math.pi / 2, 0), bevel=.06)
    cyl(grey, 1.45, .30, (0, 0, -1.72), bevel=.06); cyl(white, 1.62, .34, (0, 0, -2.0), bevel=.1); box(red, (.34, .3, 1.5), (0, -.02, 2.05), (0, 0, 0), .1)
    box(white, (.55, .5, .36), (-1.45, -.75, 1.55), (0, math.radians(-28), 0), .07); ball(mat("l", (0.9, 0.95, 1), emit=12), .15, (-1.45, -1.05, 1.55), (1, .4, 1))
    at = lambda x, z: Vector((x, -.70 - 1.525 * math.sqrt(max(0, 1 - (x / 1.525) ** 2 - ((z - .22) / 1.265) ** 2)), z)); c = (.42, .55)
    for i in range(8):  # cracks run from one point
        t = 2 * math.pi * i / 8 + R.uniform(-.2, .2); x, z = c; w = .034
        for _ in range(R.randint(3, 6)):
            t += R.uniform(-.45, .45); x1, z1 = x + .19 * math.cos(t), z + .19 * math.sin(t)
            if (x1 / 1.45) ** 2 + ((z1 - .22) / 1.2) ** 2 > 1: break
            rod(crack, at(x, z), at(x1, z1), w, w * .75, 6); x, z, w = x1, z1, w * .75
    light((-5, -7, 6), 1100, 2.5, (1, .95, .88)); light((6, -2, 3), 700, 2, (.35, .6, 1)); light((-6, 5, 2), 500, 2, (.45, .65, 1)); light((3, -9, -4), 500, 5, (.9, .35, .15)); camera((-3.6, -13, 1.2), (0, 0, .05), 80)


def adrift():
    """An astronaut from the side and a little behind, tumbling, arms and legs out, with a snapped tether: no face, only a gold visor."""
    white, grey, gold = mat("w", (0.88, 0.88, 0.87), .5, bump=.25, scale=5), mat("g", (0.30, 0.31, 0.34), .45, .5), mat("v", (1.0, 0.48, 0.05), .1, .85, emit=.12)
    red, line, end = mat("r", (0.75, 0.03, 0.03), .4), mat("t", (1.0, 0.42, 0.02), .45, emit=.25), mat("e", (1.0, 0.85, 0.35), .4, emit=1.5)
    have = set(bpy.data.objects); root = bpy.data.objects.new("a", None); bpy.context.collection.objects.link(root)
    def limb(pts, r):
        for (a, b), (r0, r1) in zip(zip(pts, pts[1:]), zip(r, r[1:])): rod(white, a, b, r0, r1, 40); ball(white, r1, b)
        ball(white, r[0], pts[0])
    ball(white, 1, (0, 0, 0), (.86, .66, 1.05)); ball(white, 1, (0, 0, -.72), (.76, .62, .55)); box(white, (1.30, .72, 1.75), (0, .82, .18), bevel=.16); box(grey, (1.08, .12, .55), (0, 1.20, .45), bevel=.05); box(grey, (.62, .26, .42), (0, -.66, .10), bevel=.07)
    ball(white, .80, (0, -.04, 1.55)); ball(gold, 1, (0, -.24, 1.56), (.68, .66, .58)); ring(grey, .56, .09, (0, 0, .98))
    for s in (-1, 1):
        limb([(s * .74, 0, .62), (s * 1.42, -.42, .72 + s * .35), (s * 1.92, -1.02, 1.05 + s * .75)], (.34, .30, .24)); ball(grey, 1, (s * 2.03, -1.16, 1.16 + s * .85), (.27, .27, .30))
        limb([(s * .40, 0, -.92), (s * .66, -.62 - s * .25, -1.85), (s * .84, .02 - s * .35, -2.72)], (.44, .36, .31)); ball(grey, 1, (s * .88, -.16 - s * .35, -2.98), (.34, .50, .24))
        a = Vector((s * .74, 0, .62)); b = Vector((s * 1.42, -.42, .72 + s * .35)); m = a.lerp(b, .55); o = cyl(red, .345, .10, m); o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    for o in set(bpy.data.objects) - have - {root}: o.parent = root
    root.rotation_euler = (math.radians(-14), math.radians(34), math.radians(30)); root.location = (.5, 0, 0)
    pts = [(.2, -.75, -.45), (-.7, -1.4, -1.1), (-1.5, -1.2, -.6), (-1.7, -.9, -1.6), (-2.5, -.9, -2.0), (-2.5, -.9, -1.1), (-3.1, -.9, -.9)]  # the tether, loose
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .075; cu.bevel_resolution = 6; cu.use_fill_caps = True; sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 4
    for q, c in zip(sp.points, pts): q.co = (*c, 1)
    o = bpy.data.objects.new("c", cu); bpy.context.collection.objects.link(o); cu.materials.append(line)
    for d in ((-.34, 0, .20), (-.40, 0, -.02), (-.30, 0, -.22)): rod(end, (-3.07, -.9, -.9), (-3.07 + d[0], -.9, -.9 + d[2]), .035, .012, 8)
    light((-5, -7, 6), 1100, 2.5, (1, .95, .88)); light((6, -2, 3), 800, 2, (.35, .6, 1)); light((-6, 5, 2), 600, 2, (.45, .65, 1)); light((3, -9, -4), 260, 5); camera((0, -16, .8), (-.45, 0, .1), 68)


def prism():
    """White light goes into a glass prism and comes out as a rainbow."""
    ang = lambda k: 2 * math.pi * k / 3 + math.pi / 2; T = [(1.7 * math.cos(ang(k)), 1.7 * math.sin(ang(k))) for k in range(3)]
    glass = bpy.data.materials.new("g"); glass.use_nodes = True; nt = glass.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    em, tr, gl, m1, m2, lw, out = (N("ShaderNode" + k) for k in ("Emission", "BsdfTransparent", "BsdfGlossy", "MixShader", "MixShader", "LayerWeight", "OutputMaterial"))
    em.inputs[0].default_value = (.30, .55, .95, 1); em.inputs[1].default_value = .55; tr.inputs[0].default_value = (.75, .88, 1, 1); gl.inputs["Roughness"].default_value = .05; m1.inputs[0].default_value = .55; lw.inputs["Blend"].default_value = .3
    L(em.outputs[0], m1.inputs[1]); L(tr.outputs[0], m1.inputs[2]); L(lw.outputs["Facing"], m2.inputs[0]); L(m1.outputs[0], m2.inputs[1]); L(gl.outputs[0], m2.inputs[2]); L(m2.outputs[0], out.inputs["Surface"])
    def slab(m, poly, y0, y1):
        me = bpy.data.meshes.new("p"); n = len(poly); me.from_pydata([(x, y, z) for y in (y0, y1) for x, z in poly], [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
        o = bpy.data.objects.new("p", me); bpy.context.collection.objects.link(o); me.materials.append(m); return o
    slab(glass, T, -.55, .55); edge = mat("e", (0.75, 0.9, 1.0), .2, emit=2.2)
    for y in (-.55, .55):
        for k in range(3): a, b = T[k], T[(k + 1) % 3]; rod(edge, (a[0], y, a[1]), (b[0], y, b[1]), .035); ball(edge, .036, (a[0], y, a[1]), seg=16)
    for a in T: rod(edge, (a[0], -.55, a[1]), (a[0], .55, a[1]), .035)
    beam = mat("w", (1, 1, 1), emit=5); slab(beam, [(-2.6, -.50), (-.70, .12), (-.70, .26), (-2.6, -.36)], -.06, .06)
    cols = [(1, .02, .02), (1, .28, .0), (1, .80, .0), (.05, .80, .08), (.0, .35, 1), (.10, .05, .85), (.42, .02, .85)]
    for i, c in enumerate(cols):  # red bends least, so it is on top
        a0, a1, b0, b1 = .34 - .055 * i, .34 - .055 * (i + 1), .85 - .33 * i, .85 - .33 * (i + 1); slab(mat(f"c{i}", c, emit=2.0), [(.74, a1), (2.75, b1), (2.75, b0), (.74, a0)], -.05, .05)
        slab(mat(f"d{i}", c, emit=.9), [(-.70, .19), (.74, a1), (.74, a0)], -.02, .02)
    three_lights(.8); camera((-1.2, -14, 1.0), (.05, 0, .05), 86)


def movie_camera():
    """An old film camera with two reels on a tripod."""
    body, dark, steel = mat("b", (0.10, 0.11, 0.13), .4, .3, bump=.15, scale=30), mat("d", (0.02, 0.02, 0.022), .35), mat("s", (0.78, 0.78, 0.80), .2, 1.0); reel, glass, red = mat("r", (0.72, 0.52, 0.20), .25, 1.0), mat("g", (0.05, 0.16, 0.42), .04, .3), mat("l", (1.0, 0.02, 0.02), emit=6)
    F = (math.pi / 2, 0, 0); X = (0, math.pi / 2, 0); box(body, (2.7, 1.25, 1.7), (.35, 0, -.35), bevel=.1); box(steel, (2.72, 1.27, .08), (.35, 0, -.02), bevel=.01)
    for x, z, r in ((-.42, 1.42, 1.02), (1.42, 1.30, .92)):
        cyl(reel, r, .1, (x, -.34, z), F, bevel=.02); cyl(reel, r, .1, (x, .34, z), F, bevel=.02); cyl(dark, r * .84, .58, (x, 0, z), F); ring(steel, r, .05, (x, -.38, z), F); cyl(steel, .2, .2, (x, -.42, z), F, bevel=.03)
        for k in range(5): t = 2 * math.pi * k / 5 + .3; cyl(dark, r * .235, .04, (x + r * .58 * math.cos(t), -.385, z + r * .58 * math.sin(t)), F)
    cyl(steel, .56, .3, (-1.12, 0, -.35), X, bevel=.03); cyl(dark, .50, .8, (-1.55, 0, -.35), X, bevel=.04); cyl(steel, .55, .12, (-1.6, 0, -.35), X); cyl(dark, .78, .5, (-2.12, 0, -.35), X, r2=.52); ball(glass, .5, (-2.12, 0, -.35), (.4, 1, 1))
    box(dark, (.9, .4, .34), (2.0, -.2, .15), bevel=.05); cyl(dark, .26, .2, (2.5, -.2, .15), X); ball(red, .09, (-.75, -.66, -.72)); cyl(steel, .3, .1, (1.1, -.66, -.55), F, bevel=.02); rod(steel, (1.1, -.72, -.55), (1.5, -.82, -.85), .05); ball(dark, .1, (1.5, -.88, -.85))
    cyl(steel, .42, .3, (.35, 0, -1.33), bevel=.04)
    for x, y in ((-1.15, -.5), (1.85, -.5), (.4, 1.4)): rod(dark, (.35, 0, -1.4), (x, y, -3.0), .11, .07); ball(steel, .1, (x, y, -3.0))
    three_lights(1.6); camera((-4.6, -14, 1.2), (0, 0, -.25), 70)


def voyager_away():
    """The same Voyager from behind, flying away from us: the back of the dish and the ten-sided body."""
    voyager(); root = bpy.data.objects["root"]; root.rotation_euler = (math.radians(62), math.radians(28), math.radians(200))
    light((-7, -5, -2), 500, 3, (.45, .40, 1.0)); light((0, -9, 7), 700, 4)


MODELS = dict(eye=eye, adrift=adrift, hourglass=hourglass, microwave=microwave, plate=plate, snake=snake, cold_hand=cold_hand, tap=tap, helmet=helmet, prism=prism, movie_camera=movie_camera,
              voyager_away=voyager_away, moon=moon, moons=moons, earth_core=earth_core, sun=sun, lighthouse=lighthouse, clock=clock, colosseum=colosseum, loaf=loaf, tree=tree, voyager=voyager, zipper=zipper, anglerfish=anglerfish)


def main(argv):
    opt = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d
    out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
    names = argv[1].split(",") if len(argv) > 1 and not argv[1].startswith("--") else list(MODELS)
    for n in names:
        bpy.ops.wm.read_factory_settings(use_empty=True); R.seed(7)
        sc = bpy.context.scene; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .07, .11, 1)
        MODELS[n]()
        if n == "earth_core":  # its scene sets a star sky
            sc.world = w; sc.frame_set(1)
        sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = opt("--samples", 160); sc.cycles.use_denoising = False
        sc.cycles.max_bounces = 5; sc.render.film_transparent = True; sc.view_settings.view_transform = "Filmic"; sc.view_settings.look = "High Contrast"; sc.view_settings.exposure = .3
        sc.render.resolution_x = sc.render.resolution_y = opt("--px", 900); sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
        sc.render.filepath = str((out / f"{n}.png").resolve()); bpy.ops.render.render(write_still=True); print("rendered", n, flush=True)


main(sys.argv[sys.argv.index("--") + 1:])
