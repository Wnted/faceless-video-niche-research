"""Puts the rough cut together: the four finished shots, the stills of series_rough.py, captions, voice, a few effects, music that stops before the punch lines.
  python src/series_roughcut.py --words words.json --voice voice.wav --shots DIR --stills DIR --music Goodnightmare.mp3 --out rough.mp4 [--frames 0,100]"""
import os, argparse, json, math, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from series_kit import caption_layer, grade
import absurd_sfx as fx

FPS, SR = 30, fx.SR
STILL = {18, 61, 62}                                     # the camera does not move
PUSH = {19: .10, 56: .10, 30: .0, 9: .02, 52: .02}      # how much it moves in; everything else .05, every second picture outwards
HIGH = {}                                                 # caption height in a picture where the usual one covers something
HOT = "lobster job. Dennis. hourly. pot. tub. potato department nineteen stove. lobster? chickens managers. heads. six motivated. finance. banks moon. parking. rush. stadium: food. Sundays. dental's people. gone, towed. pot, Yvonne. hiring. tie, name dinner, freezer, picks".split()
STOPS = [(8.24, 10.15), (23.43, 27.32), (39.40, 40.83), (67.9, 71.08), (73.75, 75.39), (80.62, 89.48), (95.35, 97.06)]   # no music: Dennis, thank you, no heads, dental, people, the pot to hiring, the right name
SFX = [(1.42, "tap", -9), (1.86, "tap", -9), (4.09, "zip_up", -13), (7.52, "squeak", -13), (15.62, "splash", -11), (16.2, "bubbles", -15), (28.20, "switch", -8), (31.93, "whip", -13), (32.74, "creak", -12), (36.52, "switch", -9), (43.74, "slam", -7), (49.76, "stamp", -7), (50.86, "slam", -8), (51.72, "zip_up", -13), (56.76, "crowd", -15),
       (69.90, "bell", -14), (75.42, "fall", -15), (77.0, "creak", -13), (89.50, "zip_up", -11), (94.70, "thud", -8), (95.44, "tap", -8), (97.10, "tap", -10), (97.90, "zip_up", -11)]


def sound(name):
    if name == "tap": return fx.modal((620, 1480, 2650, 4100), (.05, .03, .02, .012), (1, .5, .35, .2), .25)
    if name == "stamp": return fx.at([(0, fx.thud()), (.0, .5 * fx.switch())], .5)
    if name == "crowd": d = 2.9; t = fx.t_(d); return fx.band(fx.noise(d, 21), 350, 2600) * np.clip(np.minimum(t / .25, (d - t) / 1.2), 0, 1) * (.75 + .25 * np.sin(2 * np.pi * 1.7 * t))
    return getattr(fx, name)()
def db(x): return 10 ** (x / 20)
def pcm(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
def mix(a, T):
    n = int(T * SR); v = np.zeros(n); q = pcm(a.voice)[:n]; v[:len(q)] = q; loud = np.sqrt(np.mean(v[np.abs(v) > .01] ** 2)); m = pcm(a.music)[int(a.start * SR):][:n]; m = np.pad(m, (0, n - len(m))); m *= loud * db(-a.under) / np.sqrt(np.mean(m ** 2)); g = np.ones(n); t = np.arange(n) / SR
    for x, y in STOPS: g *= 1 - np.clip(np.minimum((t - x) / .05 + 1, (y - t) / .02), 0, 1)
    m *= g * np.clip((T - t) / .15, 0, 1); e = np.zeros(n)
    for x, name, k in SFX: s = np.asarray(sound(name), float); s = s / np.abs(s).max() * db(k) * .8; i = int(x * SR); s = s[:n - i]; e[i:i + len(s)] += s
    o = v + m + e; o = np.tanh(o * .98) if np.abs(o).max() > .97 else o; w = Path(a.out).with_suffix(".wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", str(w)], input=o.astype(np.float32).tobytes(), check=True)
    f = lambda z: 20 * math.log10(np.sqrt(np.mean(z ** 2)) + 1e-9); print(f"voice {20 * math.log10(loud):.1f} dB, music where it plays {f(m[g > .9]):.1f} dB, peak {np.abs(o).max():.2f}, {len(SFX)} effects = {len(SFX) / T * 10:.1f} per 10 s", flush=True); return w


def chunks(W, P):   # one to three words at a time, never across a cut or a full stop
    o, q = [], []; cuts = [p["a"] for p in P]
    for i, w in enumerate(W):
        q.append(w); n = W[i + 1] if i + 1 < len(W) else None; L = " ".join(x["w"] for x in q)
        if n is None or len(q) == 3 or len(L) + len(n["w"]) > 16 or w["w"][-1] in ".,:?\"" or n["line"] != w["line"] or any(w["a"] + .02 < c <= n["a"] + .02 for c in cuts): o.append((q[0]["a"], q)); q = []
    r = []
    for i, (t, q) in enumerate(o):
        end = min(o[i + 1][0] if i + 1 < len(o) else 1e9, q[-1]["b"] + .55); bare = lambda w: w.strip("\".,:?"); hot = next((bare(x["w"]) for x in q if x["w"].strip('"') in HOT and not x.get("swear")), None); sw = next((bare(x["w"]) for x in q if x.get("swear")), None); r.append((t, end, " ".join(bare(x["w"]) for x in q), hot, sw))
    return r
def source(a, P, J, f):   # which picture belongs to this moment: (files with weights, number, place in the picture 0..1, age of the still)
    t = (f + .5) / FPS; i = max(k for k, p in enumerate(P) if p["a"] <= t); p = P[i]; u = (t - p["a"]) / p["len"]; n = p["n"]
    if n <= 4:
        N = (24, 42, 33, 60)[n - 1]; x = (t - p["a"]) * FPS - .5; x = x * N / (p["len"] * FPS) if n < 4 else x; x = min(max(x, 0), N - 1); j = int(x); k = x - j if n == 1 else round(x - j); S = lambda j: str(Path(a.shots) / f"s{n}-{min(j, N - 1):04d}.png"); return [(S(j), 1 - k), (S(j + 1), k)], n, u, 9
    T = J[str(n)]; k = max(j for j, x in enumerate(T) if x <= u); return [(str(Path(a.stills) / f"p{n:02d}-{k}.png"), 1)], n, u, (u - T[k]) * p["len"] if k else 9
@lru_cache(4)
def big(files, tmp):
    im = None
    for f, w in files:
        if w > .02: q = np.asarray(Image.open(f).convert("RGB").resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 55, 2)), float) * w; im = q if im is None else im + q
    p = f"{tmp}/g-{os.getpid()}-{abs(hash(files))}.png"; Image.fromarray(np.clip(im, 0, 255).astype("uint8")).save(p, compress_level=1); grade(p, .30, 1.14); o = Image.open(p).convert("RGB"); o.load(); Path(p).unlink(); return o
@lru_cache(8)
def words(w, y, s, hot, sw): return caption_layer(w, y=y, fs=s, hot=hot, swear=sw)
def one(q):
    f, files, n, u, age, cap, dst, tmp = q; im = big(files, tmp)
    if n > 4:
        k = 0 if n in STILL else PUSH.get(n, .05); z = 1.012 + (k * u if n % 2 or n in PUSH else k * (1 - u)) + .022 * math.exp(-age * 14); dx = 12 * math.sin(n) * (u - .5) * (k > 0); w, h = 1080 / z, 1920 / z; x, y = (1080 - w) / 2 + dx, (1920 - h) * .42; im = im.transform((1080, 1920), Image.AFFINE, (1 / z, 0, x, 0, 1 / z, y), Image.BICUBIC)
    if cap:
        t, text, hot, sw = cap; pop = round(1 + .16 * math.exp(-t * 26) * math.cos(t * 30), 2); fit = min(1, 17 / max(len(text) + (4 if sw else 0), 1)); sh, L = words(text, HIGH.get(n, {3: 1490, 4: 1440}.get(n, 1375)), round(104 * pop * fit, 1), hot, sw); im = im.convert("RGBA"); im.alpha_composite(sh); im.alpha_composite(L); im = im.convert("RGB")
    im.save(dst, quality=95)
if __name__ == "__main__":
    p = argparse.ArgumentParser(); [p.add_argument("--" + k, required=True) for k in ("words", "voice", "shots", "stills", "music", "out")]; p.add_argument("--under", type=float, default=17); p.add_argument("--start", type=float, default=0); p.add_argument("--frames", default=""); a = p.parse_args()
    d = json.load(open(a.words)); P = d["pictures"]; J = json.loads((Path(a.stills) / "times.json").read_text()); T = P[-1]["a"] + P[-1]["len"]; N = round(T * FPS); C = chunks(d["words"], P); tmp = Path(a.out).with_suffix(".tmp"); tmp.mkdir(exist_ok=True); L = []
    for f in ([int(k) for k in a.frames.split(",")] if a.frames else range(N)):
        files, n, u, age = source(a, P, J, f); t = (f + .5) / FPS; c = next(((t - x, w, h, s) for x, y, w, h, s in C if x <= t < y), None); L.append((f, tuple(files), n, u, age, c, str(tmp / f"{f:05d}.jpg"), str(tmp)))
    with ProcessPoolExecutor(4) as ex: list(ex.map(one, L, chunksize=12))
    if not a.frames:
        w = mix(a, N / FPS); subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(tmp / "%05d.jpg"), "-i", str(w), "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out], check=True); print(f"FILM {a.out} {N} pictures {N / FPS:.2f}s", flush=True)
