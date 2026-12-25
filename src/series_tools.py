"""Shared by all teams: figures that are built only once, a camera you aim by the picture, glowing tank water, voice + effects + music, and a look at the result.
    c = cast("craig", lambda: CraigRig(seed=1))                the same figure for every shot of this run; put it somewhere else with c.at = V(x, y, z)
    cam=camera_path([(0, dict(p=(0, 0, .4), w=.5)), (.8, dict(w=.4))], T)       p = what matters, w = metres across the picture there, u v = where it sits in the picture (0 to 1 from the left and the top), az el = from which side and height, roll, lens
    python src/series_tools.py sound --voice voice.flac --pictures 6,7,8,9 --fx "0.3:whip:-12,1.1:thud:-8" --out OUT.wav [--music M.mp3 --under 17 --stop 2.7-4.6]
    python src/series_tools.py sheet FILM OUT.jpg              four pictures a second     python src/series_tools.py move FILM         how much changes from picture to picture
    python src/series_tools.py serve NAME --out DIR            keeps the figures in memory; write DIR/job.json {"shots": {"x7": [0, 10]}, "size": .25, "samples": 4} and get DIR/look.jpg in seconds"""
import math, os, sys
from pathlib import Path


# ---------------------------------------------------------------- sound, sheets, numbers: no Blender needed
def mix(voice, pictures, out, fx_=(), music=None, under=17, stops=(), start=0.0):
    """fx_ = [(second in this film, name in absurd_sfx or here, dB under the voice's peak)]"""
    import subprocess, tempfile
    import numpy as np, absurd_sfx as fx
    from series_voice import Voice
    SR = fx.SR; db = lambda x: 10 ** (x / 20)
    pcm = lambda f, a=0, d=None: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), *(["-t", str(d)] if d else []), "-i", str(f), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
    w = tempfile.mktemp(suffix=".wav"); Voice().cut(voice, pictures, w); v = pcm(w); os.unlink(w); n = len(v); t = np.arange(n) / SR; e = np.zeros(n); loud = np.sqrt(np.mean(v[np.abs(v) > .01] ** 2))
    for x, name, k in fx_:
        s = np.asarray(EXTRA[name](fx) if name in EXTRA else getattr(fx, name)(), float); s = s / np.abs(s).max() * db(k) * .8; i = int(x * SR); s = s[:n - i]; e[i:i + len(s)] += s
    m = np.zeros(n)
    if music:
        q = pcm(music, start, n / SR + .1)[:n]; m[:len(q)] = q; m *= loud * db(-under) / (np.sqrt(np.mean(m ** 2)) + 1e-9)
        for a, b in stops: m *= 1 - np.clip(np.minimum((t - a) / .05 + 1, (b - t) / .02), 0, 1)
    o = v + e + m; o = np.tanh(o * .98) if np.abs(o).max() > .97 else o; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", str(out)], input=o.astype(np.float32).tobytes(), check=True); print(f"SOUND {out} {n / SR:.2f}s, peak {np.abs(o).max():.2f}"); return out
def _blup(fx, a=300, b=900, d=.09): import numpy as np; t = fx.t_(d); return fx.glide(lambda x: a + (b - a) * x ** 1.5, d) * np.clip(np.minimum(t / .006, (d - t) / .03), 0, 1)
EXTRA = dict(blup=lambda fx: _blup(fx), low_blup=lambda fx: _blup(fx, 170, 420, .16), tap=lambda fx: fx.modal((620, 1480, 2650, 4100), (.05, .03, .02, .012), (1, .5, .35, .2), .25), pat=lambda fx: fx.at([(0, .8 * fx.thud()[:int(.16 * fx.SR)]), (0, .3 * fx.band(fx.noise(.05, 7), 300, 2500))], .2))
EXTRA["squish"] = lambda fx: (lambda t: fx.band(fx.noise(.34, 31), 250, 2600) * __import__("numpy").exp(-((t - .10) / .07) ** 2) + .7 * fx.glide(lambda x: 240 + 420 * x, .34) * __import__("numpy").exp(-((t - .13) / .08) ** 2))(fx.t_(.34))
def sheet(film, out, rate=4, cols=7, w=270):
    import subprocess
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", film], capture_output=True, text=True).stdout); n = max(int(d * rate + .5), 1); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-vf", f"fps={rate},scale={w}:-1,tile={cols}x{-(-n // cols)}", "-frames:v", "1", "-q:v", "3", out], check=True); return out
def movement(film, a=0, d=None):   # mean change of brightness from picture to picture at 30 a second, 108 wide, 0 to 255
    import subprocess, numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), *(["-t", str(d)] if d else []), "-i", film, "-vf", "fps=30,scale=108:192,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout; q = np.frombuffer(r, np.uint8).reshape(-1, 192, 108).astype(float); return np.abs(np.diff(q, axis=0)).mean((1, 2))


if __name__ == "__main__" and sys.argv[1] in ("sound", "sheet", "move"):
    import argparse
    if sys.argv[1] == "sheet": sheet(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "move": import numpy as np; m = movement(sys.argv[2], *map(float, sys.argv[3:5])); print(f"median {np.median(m):.2f}, still pictures {int((m < .3).sum())} of {len(m)}"); print(" ".join(f"{x:.1f}" for x in m))
    else:
        p = argparse.ArgumentParser(); p.add_argument("cmd"); [p.add_argument("--" + k, required=True) for k in ("voice", "pictures", "out")]; p.add_argument("--fx", default=""); p.add_argument("--music"); p.add_argument("--under", type=float, default=17); p.add_argument("--start", type=float, default=0); p.add_argument("--stop", default=""); a = p.parse_args()
        mix(a.voice, [int(k) for k in a.pictures.split(",")], a.out, [(float(x), n, float(k)) for x, n, k in (q.split(":") for q in a.fx.split(",") if q)], a.music, a.under, [tuple(map(float, q.split("-"))) for q in a.stop.split(",") if q], a.start)
    raise SystemExit


# ---------------------------------------------------------------- with Blender
from series_ep1 import *
import series_film
if __name__ == "__main__": sys.modules["series_tools"] = sys.modules["__main__"]   # one memory of figures, also when this file is the program

CAST = {}
def cast(name, make):
    """A figure or thing is built the first time and only brought back after that."""
    if name in CAST:
        try: [setattr(o, "hide_render", h) for o, h in CAST[name][1]]; r = CAST[name][0]; hasattr(r, "after") and r.after.clear(); return r
        except ReferenceError: CAST.pop(name)   # Blender was emptied in between
    have = set(bpy.data.objects); r = make(); CAST[name] = (r, [(o, o.hide_render) for o in bpy.data.objects if o not in have]); return r
def clear():   # everything away but the figures
    keep = {o for _, L in CAST.values() for o, _ in L}; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in keep]
    for o in keep: o.hide_render = True
def view(p, w, u=.5, v=.38, az=0, el=4, lens=55, roll=0):
    """The point p sits at u, v in the picture, and the picture is w metres wide there. az = degrees round him (+ = the camera is to the right), el = from above."""
    p = V(p); d = w * lens / 20.25; a, e = math.radians(az), math.radians(el); n = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); r = V(math.cos(a), math.sin(a), 0); up = np.cross(n, r); q = p - up * (.5 - v) * w * 16 / 9 - r * (u - .5) * w; return tuple(q + n * d), tuple(q), lens, roll
def camera_path(keys, T, freq=1.1, zeta=.9, shake=()):
    """keys = [(second, changes of view)]; a heavy camera follows them. shake = [(second, how much in shares of the picture)] for a blow."""
    s = {**dict(p=(0, 0, .4), w=.5, u=.5, v=.38, az=0, el=4, lens=55, roll=0), **keys[0][1]}; B = {k: bake([(-9, s[k])] + [(t, d[k]) for t, d in keys[1:] if k in d], T, freq, zeta, 0) for k in s}
    def f(t): q = {k: (lambda x: x if len(x) > 1 else float(x[0]))(at(b, t)) for k, b in B.items()}; h = sum(k * math.exp(-(t - a) * 10) * math.sin((t - a) * 62) for a, k in shake if t > a); q["v"] += h; q["u"] += h * .4; return view(**q)
    return f
class Follow:   # a thing that hangs on a moving figure: f(t) is asked after the figures have moved
    def __init__(s, f): s.f = f
    def apply(s, t): s.f(t)


def serve(name, D):
    from PIL import Image
    D = Path(D); D.mkdir(parents=True, exist_ok=True); J = D / "job.json"; reset(); print("READY", flush=True)
    while True:
        if not J.exists(): time.sleep(.3); continue
        try:
            time.sleep(.05); j = json.loads(J.read_text()); J.unlink()
            if j.get("stop"): return
            [sys.modules.pop(k) for k in j.get("fresh", []) + ["series_" + name] if k in sys.modules]; mod = importlib.import_module("series_" + name); F = []
            for x, I in j["shots"].items():
                t0 = time.time(); clear(); MATS.clear(); S = mod.SHOTS[x](mod.LENGTH[x]); cam = series_film.Cam(S["cam"], S.get("focus"), S.get("fstop"), S.get("hand", 1)); series_film.setup(j.get("size", .25), j.get("samples", 4), 0); print(f"BUILD {x} {time.time() - t0:.0f}s", flush=True); s = bpy.context.scene
                for i in I if I != "all" else range(0, round(mod.LENGTH[x] * 30), j.get("step", 4)):
                    t0 = time.time(); [o.apply(i / 30) for o in S["act"]]; cam.apply(i / 30); f = str(D / f"look-{x}-{i:03d}.png"); s.render.filepath = f; bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True); grade(f, .30, 1.14); F.append(f); print(f"LOOK {x} {i} {time.time() - t0:.1f}s", flush=True)
            I = [Image.open(f) for f in F]; w, h = I[0].size; c = min(len(I), j.get("cols", 6)); S_ = Image.new("RGB", (c * w, -(-len(I) // c) * h)); [S_.paste(q, (k % c * w, k // c * h)) for k, q in enumerate(I)]; S_.save(D / "look.jpg", quality=92); print("DONE", flush=True)
        except Exception: import traceback; traceback.print_exc(); print("DONE with an error", flush=True)
if __name__ == "__main__": import importlib, json, time; serve(sys.argv[2], sys.argv[sys.argv.index("--out") + 1])
