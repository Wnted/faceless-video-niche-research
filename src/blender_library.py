"""Slow landscape 3D shots of our own: the provider for "blender:<name>" specs (interface: src/clip_source.py).

They were rendered once from the scenes in src/blender_scenes.py (1920x1080, 60 s, the end runs into the start) by
.github/workflows/space-library.yml and are kept in assets/space/<name>.mp4 (7 to 13 MB each), not on a GitHub release: the produce
workflows delete all but the newest 40 releases. fetch() hands out a stretch of a shot. A Short gets the same landscape file, which the
caller crops to the centre strip. A name that is not in SHOTS or has no file is None, so the caller goes on to stock search.

Rendered on 2026-12-23 and dropped in review (12 frames each, needed 7/10): sun_surface 5.5 (orange-peel texture, loops like
doughnuts), comet 6 (the head is a flat ball, a hard wedge shows where the tail starts). Use a real picture for those.

  python src/blender_library.py render saturn 0/6 out/saturn-0.mp4    one piece of a shot (needs blender and ffmpeg)
  python src/blender_library.py join saturn out                       all pieces in out/ -> out/saturn.mp4, 12-frame sheet, loop check
"""
import random, subprocess, sys
from pathlib import Path

import clip_source

ROOT = Path(__file__).resolve().parent.parent
FILES = ROOT / "assets" / "space"
SECONDS, FPS, PIECES = 60, 15, 6
KEY = 5   # seconds between key frames: a fresh key frame is a faint pulse in the grain of a slow dark shot, so as few as a cut allows
# args = options for src/blender_scenes.py
SHOTS = {
    "saturn": {"shows": "Saturn with its rings seen from above, the camera slowly circling closer and back again",
               "args": ["--scene", "planet_spin", "--planet", "saturn", "--speed", "0.5", "--cam=-4.5,-8,1.6;3.5,-7,2.4;0,0,0;50"]},
    "black_hole": {"shows": "A black hole with a glowing orange disk of gas turning around it", "args": ["--scene", "black_hole", "--speed", "0.5"]},
    "stars": {"shows": "A slow flight through a field of stars, a faint blue haze behind", "args": ["--scene", "starfield_fly", "--speed", "0.08"]},
    "meteors": {"shows": "A meteor shower over a tree line with the Milky Way behind (drawn, not a photo)", "drawn_by": "tools/make_meteors.py"},  # not a Blender scene: no "args"
}


def fetch(name, seconds, tmp, landscape):
    """A stretch of the shot (another one per script), or the whole shot when `seconds` needs it: that one loops cleanly."""
    src = FILES / f"{name}.mp4"
    if name not in SHOTS or not src.exists(): print(f"blender:{name} is not in the library, refused"); return None
    out = Path(tmp) / f"blender-{name}-{round(seconds * 100)}.mp4"; need = seconds + KEY + 1   # a copy starts at a key frame, up to KEY s earlier
    room = SECONDS - need
    at = random.Random(f"{(clip_source.CONTEXT.get('script') or {}).get('id')}|{name}").uniform(0, room) if room > 0 else 0
    cut = ["-ss", f"{at:.2f}", "-t", f"{need:.2f}"] if room > 0 else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cut, "-i", str(src), "-an", "-c", "copy", "-movflags", "+faststart", str(out)], check=True, timeout=120)
    clip_source.note(f"blender:{name}", creator="own 3D render", title=SHOTS[name]["shows"], source="our own 3D drawings")   # in the description, so nobody takes it for a photo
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
                    f"framerate=fps=30:interp_start=0:interp_end=255:scene=100,trim=duration={SECONDS},format=yuv420p",
                    "-an", "-c:v", "libx264", "-preset", "slower", "-crf", "23", "-aq-mode", "3", "-g", str(KEY * 30), "-keyint_min", str(KEY * 30), "-sc_threshold", "0", "-movflags", "+faststart", str(out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-vf", f"fps=12/{SECONDS},scale=960:-2,tile=3x4:padding=4", "-frames:v", "1", "-q:v", "3", str(d / f"{name}-12.jpg")], check=True)
    # the loop: last frame, first frame, and four times their difference
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.05", "-i", str(out), "-i", str(out), "-filter_complex",
                    "[0:v]format=gbrp,split[a][a2];[1:v]trim=end_frame=1,format=gbrp,split[b][b2];[a2][b2]blend=all_mode=difference,lutrgb=r=val*4:g=val*4:b=val*4[d];[a][b][d]hstack=3,scale=2880:-2", "-frames:v", "1", str(d / f"{name}-loop.jpg")], check=True)
    print(name, out.stat().st_size)
    lst.unlink(); raw.unlink()


if __name__ == "__main__":
    if sys.argv[1] == "render": render(sys.argv[2], sys.argv[3], Path(sys.argv[4]).resolve())
    else: join(sys.argv[2], sys.argv[3])
