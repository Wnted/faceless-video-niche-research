import json, subprocess, sys
from pathlib import Path
sys.path[:0] = ["src", "tools"]
import numpy as np, pub_quiz as P, voice_listen as V
from PIL import Image, ImageDraw
mp4 = sys.argv[1]; m = json.loads(Path(mp4).with_suffix(".json").read_text()); segs = m["segments"]; rounds = P.planned(1, set(), set()); said = []
P.timeline(rounds, "x", lambda t, v: said.append(t) or np.zeros(9000, np.float32))
print(m["title"], m["duration"], m["rounds"])
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vn", "-af", "ebur128,silencedetect=n=-45dB:d=2.5", "-f", "null", "-"], capture_output=True, text=True).stderr
print(r[r.rfind("Summary"):]); print("\n".join(l for l in r.splitlines() if "silence_" in l))
def shot(t):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", "-vf", "scale=480:270", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (480, 270), p); ImageDraw.Draw(im).text((4, 256), f"{t:.1f}", fill=(255, 0, 255)); return im
def sheet(name, ts, cols=5):
    im = Image.new("RGB", (480 * cols, 270 * -(-len(ts) // cols)))
    for i, t in enumerate(ts): im.paste(shot(t), (i % cols * 480, i // cols * 270))
    im.save(name, quality=82)
sheet("sheet-first35s.jpg", list(range(35)))
tr = [s[0] for s in segs if s[2] in ("score", "bridge", "outro")]; sheet("sheet-transitions.jpg", [t + d for t in tr for d in (-.3, .1, .4, 1.5, 5)])
q = [s for s in segs if s[2] in ("count", "end", "open")]; ts = [s[0] + min(s[1] - .1, 1.6) for s in q]
for k in range(0, len(ts), 45): sheet(f"sheet-questions-{k // 45 + 1}.jpg", ts[k:k + 45])
from faster_whisper import WhisperModel
heard = V.listen(mp4, WhisperModel("small.en", device="cpu", compute_type="int8")); rows, n = V.differences(said, heard)
print(f"{n} words in the script, {len(heard)} heard, {sum(x[0] == 'misheard' for x in rows)} places misheard, {len(rows)} differences")
for x in rows: print("\t".join(map(str, x)))
print("HEARD:", " ".join(w for w, _ in heard))
