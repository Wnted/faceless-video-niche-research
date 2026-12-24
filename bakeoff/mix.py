"""Puts every reading under the existing frames of abs-001: python bakeoff/mix.py takes frames plan.json out"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, "src")
import numpy as np, soundfile as sf
from PIL import Image
import absurd_shorts as A, absurd_voice as V, render as R
takes, frames, old, out = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text()), Path(sys.argv[4]); out.mkdir(exist_ok=True)
src = json.loads(Path("scripts/absurd/queue/abs-001.json").read_text())["lines"]; rows = []
def clip(name, lines, parts):
    ls, spans, t = [], [], 0.0
    for l, x in zip(lines, parts):
        k, f0, f1 = l["pic"]; a, b, e = old["lines"][k]; hold = {1: .5}.get(k, .04) if f1 == 1 else 0; d = len(x) / R.SR; full = e - a; sp = (b - a) / full
        fx = [[(at * sp - f0) / (f1 - f0), n, v * .55] for at, n, v in src[k]["sfx"] if f0 <= at * sp < f1]; ls.append({"text": l["text"], "hold": hold, "shots": [["x", 0]], "sfx": fx, **({"cap": src[k]["cap"]} if src[k].get("cap") else {})}); spans.append((a + f0 * full, a + f1 * full))
    s = {"lines": ls, "seed": 1}; pl = A.plan(s, [len(x) / R.SR for x in parts]); tmp = out / name; tmp.mkdir(exist_ok=True); af = A.audio(s, pl, parts, tmp / "a.wav"); caps = A.captions(s, pl); N = int(pl["total"] * 30)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "540x960", "-r", "30", "-i", "-", "-i", str(tmp / "a.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p", *af, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out / f"{name}.mp4")], stdin=subprocess.PIPE)
    for k in range(N):
        t = k / 30; i = max(j for j, q in enumerate(pl["lines"]) if q[0] <= t + 1e-6); a, _b, e = pl["lines"][i]; p, q = spans[i]; m = min(int((p + (t - a) / (e - a) * (q - p)) * 30), int(old["total"] * 30) - 1)
        im = Image.open(frames / f"{m:05d}.jpg").convert("RGB").resize((1080, 1920)); ff.stdin.write(A.overlay(im, caps, t, A.cap_y(s, pl, t)).resize((540, 960), Image.LANCZOS).tobytes())
    ff.stdin.close(); ff.wait(); return pl["total"]
up = lambda x: V.resample(x, 24000, R.SR)
for d in sorted(p for p in takes.iterdir() if (p / "takes.json").exists()):
    r = json.loads(Path(f"bakeoff/{d.name}.json").read_text()); j = json.loads((d / "takes.json").read_text()); parts = [sf.read(d / f"{i:02d}.wav", dtype="float32")[0] for i in range(len(r["lines"]))]
    solo = len(parts) == 8; fix = Path("takes-fix") / d.name
    for f in sorted(fix.glob("[0-9][0-9].wav")):   # retakes of lines with a wrong word
        i = int(f.stem); g = next(q for q in json.loads((fix / "takes.json").read_text())["lines"] if q["line"] == i); q = next(q for q in j["lines"] if q["line"] == i)
        if i and g["match"] > q["match"]: parts[i] = sf.read(f, dtype="float32")[0]; q["match"] = g["match"]; print(d.name, "line", i, "new take", g["heard"])
    L = lambda: sum(len(x) for _, x in use) / 24000 + .2 * len(use) + .5
    use = [(l, x) for i, (l, x) in enumerate(zip(r["lines"], parts)) if solo or i != 6]
    while solo and L() / 1.15 > 16.2: use.pop()
    k = min(1.15, max(1, L() / (15.2 if solo else 17.5))); print(d.name, "faster", round(k, 2)); r["lines"] = [l for l, _ in use]; parts = [V.tempo(x, k) for _, x in use]
    total = clip(d.name, r["lines"], [up(x) for x in parts])
    rows.append((d.name, total, V.measure(np.concatenate(parts)), min(q["match"] for q in j["lines"]), [q["line"] for q in j["lines"] if q["match"] < 1]))
from make_video import tts_factory
tts = tts_factory(1.0); parts = [tts(src[i]["text"], "bf_emma") for i in range(7)]; now = V.measure(np.concatenate([V.level(V.resample(x, R.SR, 24000)) for x in parts])); rows.insert(0, ("0-now", old["lines"][6][2], now, 1, []))
ear = V.Ear()
with open(out / "measures.txt", "w") as f:
    for n, t, m, low, bad in rows:
        h = ""
        if n != "0-now": h = " ".join(w[0] for w in ear.words(np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(out / f"{n}.mp4"), "-ac", "1", "-ar", "24000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)))
        f.write(f"{n} {t:.1f}s {m} lowest match {low} lines with other words {bad}\n   finished clip heard: {h}\n")
print((out / "measures.txt").read_text())
