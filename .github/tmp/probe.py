"""Which clips lose their still with this ffmpeg? Old command against several kinds of clips, then real Pexels / Pixabay clips."""
import subprocess, sys, random, tempfile
from pathlib import Path
sys.path.insert(0, "src")
import facts, clip_source as CS
W, H = 1920, 1080; out = Path("probe"); out.mkdir(exist_ok=True); tmp = tempfile.mkdtemp()
print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0])
def old(clip, jpg, at="2"):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", at, "-i", str(clip), "-frames:v", "1", "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", str(jpg)], capture_output=True, text=True)
    return r.returncode, Path(jpg).exists(), r.stderr.strip().splitlines()[:1]
def info(p): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=pix_fmt,color_range,color_space,width,height,duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip()
def mk(name, dur, *a):
    p = Path(tmp) / f"{name}.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30", "-t", str(dur), *a, str(p)], check=True); return p
T = {"2s untagged": (2, "-pix_fmt", "yuv420p"), "6s untagged": (6, "-pix_fmt", "yuv420p"), "6s tv": (6, "-pix_fmt", "yuv420p", "-color_range", "tv"), "6s pc": (6, "-pix_fmt", "yuvj420p", "-color_range", "pc"),
     "6s 10 bit": (6, "-pix_fmt", "yuv420p10le", "-color_range", "tv"), "1.5s tv": (1.5, "-pix_fmt", "yuv420p", "-color_range", "tv")}
for k, (d, *a) in T.items():
    c = mk(k.replace(" ", "_"), d, *a)
    for at in ("2", "0"): j = out / f"{k.replace(' ', '_')}-{at}.jpg"; print("synthetic", k, "at", at, "->", old(c, j, at), info(c))
bad = n = 0
for land in (True, False):
    for q in ("ocean waves", "person sleeping", "city at night", "forest", "dark hallway", "brain scan", "winter snow", "empty plate"):
        used = set(); rng = random.Random(3)
        try: c = facts.pexels_clip(q, 6, tmp, used, rng, landscape=land)
        except Exception as e: print("fetch failed", q, str(e)[:100]); continue
        if not c: print("no clip", q); continue
        r = old(c, out / f"real-{n}.jpg"); n += 1; bad += not r[1]; print("real", q, "landscape" if land else "portrait", "->", r, info(c))
print(f"real clips: {n}, without a still: {bad}")

