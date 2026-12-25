"""Turns shots into film: python src/series_film.py ep1 --out DIR [--shots s1,s3] [--piece 0/16] [--size .6667] [--samples 16] [--step 1] [--blur 0]
A shot is a function that builds its place and figures and gives dict(T=seconds, act=[things with apply(t)], cam=function of t -> (place, point, lens, tilt), focus, fstop, words).
frames: raw pictures, one per moment, named by shot and number. finish: enlarge, colour, captions, film."""
import argparse, importlib, json, subprocess, sys
from series_rig import *

FPS = 30
QUICK = dict(bounces=(4, 2, 2, 4), clear=14)
def setup(size, samples, blur=0.0, quick=True, engine="CYCLES"):
    s = bpy.context.scene; r = s.render; r.engine = engine; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100; r.resolution_x, r.resolution_y = int(round(1080 * size / 2) * 2), int(round(1920 * size / 2) * 2); r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"; r.image_settings.compression = 40; r.fps = FPS; s.view_settings.view_transform = "AgX"
    for k in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try: s.view_settings.look = k; break
        except TypeError: pass
    for m in bpy.data.materials if quick else ():   # light that goes a little way into shell, claws and cloth costs a quarter of the time and cannot be seen at this size; skin keeps it
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type == "BSDF_PRINCIPLED" and not n.inputs["Subsurface Weight"].is_linked and n.inputs["Subsurface Weight"].default_value <= .2: n.inputs["Subsurface Weight"].default_value = 0
    r.use_persistent_data = True; r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur or .5
    if engine != "CYCLES": s.eevee.taa_render_samples = samples; return
    c = s.cycles; c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = samples, True, .03 if quick else .02, 4, False, False; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = QUICK["bounces"] if quick else (6, 3, 3, 6); c.transparent_max_bounces = QUICK["clear"] if quick else 40; c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"


class Cam:   # follows the shot's camera function, with a hand that is never quite still
    def __init__(s, f, focus=None, fstop=None, hand=1.0): s.f, s.focus, s.hand = f, focus, hand; l, a, z, r = f(0); s.o = camera(l, a, z, r, focus(0) if callable(focus) else focus, fstop)
    def apply(s, t):
        l, a, z, r = s.f(t); d = math.dist(l, a); h = s.hand * d; a = V(a) + V(drift(t, 901, .0040 * h, .5), 0, drift(t, 902, .0040 * h, .45)); l = V(l) + V(drift(t, 903, .0050 * h, .35), 0, drift(t, 904, .0035 * h, .4)); s.o.location = l; look(s.o, a); s.o.rotation_euler.rotate_axis("Z", math.radians(r + drift(t, 905, .18 * s.hand, .3))); s.o.data.lens = z
        if s.focus is not None and s.o.data.dof.use_dof: s.o.data.dof.focus_distance = max(-(s.o.matrix_basis.inverted() @ Vector(s.focus(t) if callable(s.focus) else s.focus)).z, .05)


def frames(ep, a):
    D = Path(a.out) / "raw"; D.mkdir(parents=True, exist_ok=True); k, n = map(int, a.piece.split("/")); mod = importlib.import_module("series_" + ep); todo = [(x, i) for x in (a.shots.split(",") if a.shots else mod.SHOTS) for i in range(0, round(mod.LENGTH[x] * FPS), a.step)]
    m = len(todo); todo = todo[m * k // n:m * (k + 1) // n]; todo = [(x, i) for x, i in todo if (not a.only or i in a.only) and not (D / f"{x}-{i:04d}.png").exists()]   # neighbours stay together, so a machine builds few places
    for x in dict.fromkeys(x for x, _ in todo):
        reset(); MATS.clear(); t0 = time.time(); S = {**mod.SHOTS, **getattr(mod, 'TESTS', {})}[x](mod.LENGTH[x]); cam = Cam(S["cam"], S.get("focus"), S.get("fstop"), S.get("hand", 1)); setup(a.size, a.samples, a.blur, not a.slow, a.engine); s = bpy.context.scene
        for o in S["act"]:
            if hasattr(o, "B") is False and hasattr(o, "act"): raise SystemExit("a figure without act()")
        last = [None]
        def go(sc, _=None):   # Blender asks up to three times for the same moment
            t = sc.frame_current_final / FPS
            if t != last[0]: last[0] = t; [o.apply(t) for o in S["act"]]; cam.apply(t)
        bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(go); print(f"BUILD {x} {time.time() - t0:.0f}s", flush=True); L = []
        for y, i in todo:
            if y != x: continue
            t = time.time(); s.frame_set(i); s.render.filepath = str(D / f"{x}-{i:04d}.png"); bpy.ops.render.render(write_still=True); L.append(time.time() - t); print(f"FRAME {x} {i} {L[-1]:.1f}s", flush=True)
        q = L[1:] or L; print(f"SHOT {x} {len(L)} pictures, first {L[0]:.1f}s, after that {np.mean(q):.1f}s each", flush=True); bpy.app.handlers.frame_change_pre.clear()


def words_at(W, t):   # W = [(from, words, hot, swear, height)]
    q = [w for w in W if w[0] <= t]; return (q[-1], t - q[-1][0]) if q and q[-1][1] else (None, 0)
def finish(ep, a):
    from PIL import Image, ImageFilter
    from concurrent.futures import ProcessPoolExecutor
    mod = importlib.import_module("series_" + ep); D = Path(a.out); (D / "done").mkdir(exist_ok=True); L = []; k = 0; t0 = 0
    for x in a.shots.split(",") if a.shots else mod.SHOTS:
        for i in range(round(mod.LENGTH[x] * FPS)): L.append((str(D / "raw" / f"{x}-{i - i % a.step:04d}.png"), str(D / "done" / f"{k:05d}.png"), t0 + i / FPS, None if a.bare else mod.WORDS)); k += 1
        t0 += mod.LENGTH[x]
    miss = [q[0] for q in L if not Path(q[0]).exists()]
    if miss: raise SystemExit(f"{len(miss)} pictures are missing, first {miss[0]}")
    with ProcessPoolExecutor() as ex: list(ex.map(one, L, chunksize=4))
    out = a.film or str(D / "film.mp4"); au = ["-i", a.sound, "-c:a", "aac", "-b:a", "192k", "-shortest"] if a.sound else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(D / "done/%05d.png"), *au, "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True); print(f"FILM {out} {len(L)} pictures {len(L) / FPS:.2f}s", flush=True)
def one(q):
    from PIL import Image, ImageFilter
    src, dst, t, W = q; im = Image.open(src).convert("RGB")
    if im.size != (1080, 1920): im = im.resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 55, 2))
    im.save(dst); grade(dst, .30, 1.14)
    if W:
        w, age = words_at(W, t)
        if w: pop = 1 + .16 * math.exp(-age * 26) * math.cos(age * 30); caption(dst, w[1], size=104 * pop, hot=w[2] if len(w) > 2 else None, swear=w[3] if len(w) > 3 else None, y=w[4] if len(w) > 4 else 1375)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("ep"); p.add_argument("--out", required=True); p.add_argument("--shots", default=""); p.add_argument("--piece", default="0/1"); p.add_argument("--size", type=float, default=.6667); p.add_argument("--samples", type=int, default=16); p.add_argument("--step", type=int, default=1); p.add_argument("--blur", type=float, default=0); p.add_argument("--slow", action="store_true")
    p.add_argument("--engine", default="CYCLES"); p.add_argument("--only", type=lambda s: [int(q) for q in s.split(",")], default=None); p.add_argument("--finish", action="store_true"); p.add_argument("--bare", action="store_true"); p.add_argument("--film", default=""); p.add_argument("--sound", default=""); a = p.parse_args(); (finish if a.finish else frames)(a.ep, a)
