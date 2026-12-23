"""Slow landscape 3D shots of our own: the provider for "blender:<name>" specs (interface: src/clip_source.py).

They were rendered once from the scenes in src/blender_scenes.py (1920x1080, 60 s, the end runs into the start) by
.github/workflows/space-library.yml and are stored as assets of the GitHub release TAG. fetch() downloads a shot once, checks its
sha256 and hands out a stretch of it. A Short gets the same landscape file, which the caller crops to the centre strip.
Only shots in SHOTS with a sha256 are served; anything else is None, so the caller goes on to stock search.

  python src/blender_library.py render saturn 0/6 out/saturn-0.mp4    one piece of a shot (needs blender and ffmpeg)
  python src/blender_library.py join saturn out                       all pieces in out/ -> out/saturn.mp4, 12-frame sheet, sha256
"""
import hashlib, os, random, subprocess, sys, time
from pathlib import Path
import requests

import clip_source

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("BLENDER_LIBRARY_CACHE", ROOT / ".cache" / "blender_library"))
TAG = "blender-library-v1"
URL = f"https://github.com/Wnted/faceless-video-niche-research/releases/download/{TAG}/"
SECONDS, FPS, PIECES = 60, 15, 6
# args = options for src/blender_scenes.py; sha256 = the stored file (missing = not reviewed yet, not served)
SHOTS = {
    "saturn": {"shows": "Saturn with its rings, the camera slowly passing in front of the rings",
               "args": ["--scene", "planet_spin", "--planet", "saturn", "--speed", "0.5", "--cam=-4.5,-8,1.6;3.5,-7,2.4;0,0,0;50"]},
    "black_hole": {"shows": "A black hole with a glowing orange disk of gas turning around it", "args": ["--scene", "black_hole", "--speed", "0.5"]},
    "comet": {"shows": "A comet with a pale dust tail and a straight blue gas tail", "args": ["--scene", "comet", "--cam=-3.2,-15,1;-1.6,-12.5,1.2;-2.6,0,1.0;35"]},
    "sun": {"shows": "The surface and edge of the Sun, slowly churning", "args": ["--scene", "sun_surface"]},
    "stars": {"shows": "A slow flight through a field of stars, a faint blue haze behind", "args": ["--scene", "starfield_fly", "--speed", "0.08"]},
}


def _ok(p, want): return p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == want


def download(name):
    """The whole shot from the cache or the release, or None. A file with another checksum is never used."""
    want = SHOTS[name]["sha256"]; p = CACHE / f"{TAG}-{name}.mp4"
    if _ok(p, want): return p
    CACHE.mkdir(parents=True, exist_ok=True); part = p.with_name(f"{p.name}.{os.getpid()}.part")
    for i in range(3):
        try:
            r = requests.get(URL + name + ".mp4", timeout=120)
            if r.ok:
                part.write_bytes(r.content)
                if _ok(part, want): part.replace(p); return p
                part.unlink(missing_ok=True); print(f"blender:{name}: wrong checksum"); return None
            print(f"blender:{name}: HTTP {r.status_code}")
            if r.status_code == 404: return None
        except requests.RequestException as e: print(f"blender:{name}:", str(e)[:120])
        if i < 2: time.sleep(3 * (i + 1))
    return None


def fetch(name, seconds, tmp, landscape):
    """A stretch of the shot (another one per script), or the whole shot when `seconds` needs it: that one loops cleanly."""
    if not (SHOTS.get(name) or {}).get("sha256"): print(f"blender:{name} is not in the library, refused"); return None
    src = download(name)
    if not src: return None
    out = Path(tmp) / f"blender-{name}-{round(seconds * 100)}.mp4"; need = seconds + 3   # a copy starts at the key frame before `at`
    room = SECONDS - need
    at = random.Random(f"{(clip_source.CONTEXT.get('script') or {}).get('id')}|{name}").uniform(0, room) if room > 0 else 0
    cut = ["-ss", f"{at:.2f}", "-t", f"{need:.2f}"] if room > 0 else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cut, "-i", str(src), "-an", "-c", "copy", "-movflags", "+faststart", str(out)], check=True, timeout=120)
    clip_source.note(f"blender:{name}", creator="own 3D render", url=URL + name + ".mp4", title=SHOTS[name]["shows"])
    return out


# ---------- making the shots (GitHub Actions) ----------

def render(name, piece, out):
    subprocess.run(["blender", "-b", "--factory-startup", "-P", str(ROOT / "src" / "blender_scenes.py"), "--", *SHOTS[name]["args"], "--landscape", "--scale", "1", "--samples", "8", "--loop", "--seed", "3",
                    "--seconds", str(SECONDS), "--fps", str(FPS), "--piece", piece, "--out", str(out)], check=True)


def join(name, d):
    """Pieces -> 30 fps shot. The first frame is added at the end, so the blended frames also cross the loop point."""
    d = Path(d); ps = sorted(d.glob(f"{name}-[0-9]*.mp4"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
    assert len(ps) == PIECES, f"{name}: {len(ps)} of {PIECES} pieces"
    lst = d / "l.txt"; lst.write_text("".join(f"file '{p.resolve()}'\n" for p in ps)); raw, out = d / f"{name}-raw.mkv", d / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "1", "-i", str(raw), "-vf",
                    f"framerate=fps=30:interp_start=0:interp_end=255:scene=100,noise=alls=3:allf=t,trim=duration={SECONDS},format=yuv420p",
                    "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-g", "30", "-movflags", "+faststart", str(out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-vf", f"fps=12/{SECONDS},scale=960:-2,tile=3x4:padding=4", "-frames:v", "1", "-q:v", "3", str(d / f"{name}-12.jpg")], check=True)
    # the loop: last frame, first frame, and four times their difference
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.05", "-i", str(out), "-i", str(out), "-filter_complex",
                    "[0:v]split[a][a2];[1:v]trim=end_frame=1,split[b][b2];[a2][b2]blend=all_mode=difference,lutyuv=y=val*4[d];[a][b][d]hstack=3,scale=2880:-2", "-frames:v", "1", str(d / f"{name}-loop.jpg")], check=True)
    print(name, out.stat().st_size, "sha256", hashlib.sha256(out.read_bytes()).hexdigest())
    lst.unlink(); raw.unlink()


if __name__ == "__main__":
    if sys.argv[1] == "render": render(sys.argv[2], sys.argv[3], Path(sys.argv[4]).resolve())
    else: join(sys.argv[2], sys.argv[3])
