"""Frames out of the encoded video: every reveal, and three frames around every segment change that is not inside a question."""
import glob, json, subprocess
from pathlib import Path
from PIL import Image
v = glob.glob("out/*.mp4")[0]; m = json.load(open(glob.glob("out/*.json")[0])); S = m["segments"]; Path("sheets").mkdir(); Path("f").mkdir()
def grab(t, n): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0, t):.3f}", "-i", v, "-frames:v", "1", "-vf", "scale=480:-2", n], check=True); return Image.open(n).convert("RGB")
def sheet(ts, name, cols):
    im = Image.new("RGB", (cols * 484, -(-len(ts) // cols) * 274))
    for k, t in enumerate(ts): im.paste(grab(t, f"f/{k}.png"), (k % cols * 484, k // cols * 274))
    im.save(f"sheets/{name}.jpg", quality=85)
ends = [s[0] + s[1] - 0.1 for s in S if s[2] == "end"]; counts = [s[0] + s[1] * .6 for s in S if s[2] == "count"]
for name, ts in (("reveals", ends), ("counts", counts)):
    for p in range(0, len(ts), 28): sheet(ts[p:p + 28], f"{name}{p // 28}", 4)
big = [k for k, s in enumerate(S) if s[2] in ("score", "bridge", "outro") or S[k - 1][2] in ("bridge", "rules")]
sheet([S[k][0] + d for k in big for d in (-0.08, 0.05, 0.25, 0.9)], "rounds", 4)
fin = [k for k, s in enumerate(S) if s[2] in ("open", "count", "end", "ask")]
pick = [next(k for k in fin if S[k][2] == "ask" and S[k][3] == i) for i in (5, 17, 29, 41, 50)]; ts = []
for k in pick:
    j = k
    while j < len(S) and S[j][3] == S[k][3] and S[j][2] in ("ask", "open", "count", "end"): ts += [S[j][0] + d for d in (-0.08, 0.05, 0.2, 0.5)]; j += 1
sheet(ts, "inside", 4)
print(m["title"], m["duration"], len(S)); print(m["description"])
