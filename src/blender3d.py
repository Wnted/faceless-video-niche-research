"""3D space clips from Blender for facts Shorts (wrapper around src/blender_scenes.py, which runs inside Blender).

match(visual_text) -> scene spec dict or None   (keyword match on a line's stock-clip search)
render(spec, seconds, out, seed) -> Path or None (cached; any failure -> None, so the stock clip is used)

Blender is optional: if `blender` is not on PATH, render() returns None. Only when env CI is set it tries
`sudo apt-get install -y blender libegl1 libegl-mesa0` once per process (Ubuntu's blender 4.0 package; Eevee needs EGL).
"""
import hashlib, json, os, re, shutil, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(__file__).resolve().parent / "blender_scenes.py"
CACHE = Path(os.environ.get("BLENDER3D_CACHE", ROOT / ".cache" / "blender3d"))
TIMEOUT = 240  # s per clip; a hung render must never stall a video
INSTALL_TIMEOUT = 240  # s for the one CI apt install (measured ~30 s on ubuntu-26.04 runners)
SCALE, FPS = 0.5, 0  # render 540x960; fps 0 = the scene script picks 12 (Blender 4.0) or 8 (Blender 5, slower EEVEE Next)
SLOW = {}  # per-scene (scale, fps) overrides if a scene gets slower than the budget
_install_tried = False
STATS = {"renders": 0, "cached": 0, "failed": 0, "seconds": 0.0}

# (pattern, spec): first hit wins, so specific phrases come before broad ones. Matched on the lower-cased visual text.
RULES = [
    # Cut 2026-12-20 by review: nebula (4/10, tiling artifacts; real galaxy stock is better) and planet_spin earth
    # (5/10, made-up continents; real Earth-from-space stock is plentiful). Earth only appears in core_cutaway/moon_orbit.
    (r"black ?holes?|event horizon|singularity|spaghettif|accretion", {"scene": "black_hole"}),
    (r"earth'?s? (inner |outer )?core|inner core|outer core|\bmantle\b|cent(er|re) of (the )?earth|core of (the )?earth|inside (the )?earth|earth layers|cutaway",
     {"scene": "earth_core_cutaway"}),
    (r"\bsaturn|planet rings|ringed planet", {"scene": "planet_spin", "planet": "saturn"}),
    (r"\bjupiter|great red spot|gas giant", {"scene": "planet_spin", "planet": "jupiter"}),
    (r"\bmars\b|martian|red planet", {"scene": "planet_spin", "planet": "mars"}),
    (r"\bvenus\b", {"scene": "planet_spin", "planet": "venus"}),
    (r"\bneptune|\buranus|diamond rain|ice giant", {"scene": "planet_spin", "planet": "neptune"}),
    (r"glass rain|exoplanet|hd ?189733|alien planet|blue planet", {"scene": "planet_spin", "planet": "blue"}),
    (r"\bmoon\b.*\b(orbit|away|drift|earth|tide)|\b(orbit|tides?)\b.*\bmoon\b|earth and (the )?moon", {"scene": "moon_orbit"}),
    (r"\bmoon\b|lunar", {"scene": "planet_spin", "planet": "moon"}),
    (r"\bsun\b|\bsuns\b|solar|sunspot|\bcorona\b|our star|\bthe star\b", {"scene": "sun_surface"}),
    (r"\bcomets?\b|halley|asteroid|meteor", {"scene": "comet"}),
    (r"\bstars\b|starfield|star field|light ?years?|speed of light|light travel|warp|space travel|hyperspace|outer space|\bspace\b",
     {"scene": "starfield_fly"}),
    (r"\bplanets?\b|solar system|orbit", {"scene": "planet_spin", "planet": "saturn"}),
]


# broad scenes (sun, stars/space, earth, planet) are skipped when the search is clearly about something on the ground
BROAD = {"sun_surface", "starfield_fly"}
GROUND = re.compile(r"\b(desert|beach|sky|sunset|sunrise|ocean|sea|field|city|person|people|man|woman|kids?|child|street|forest|mountains?|"
                    r"volcano|lava|storm|lightning|clouds?|snow|ice|map|people|house|car|telescope|astronaut|rocket|launch|nasa)\b")


def match(visual_text, spoken=""):
    """Scene spec for a stock-clip search text, or None (no space keyword). `spoken` (the line) only refines a match:
    a Moon shot becomes the Earth-Moon orbit scene when the line is about the orbit / the Moon drifting away."""
    t = str(visual_text or "").lower()
    if not t.strip(): return None
    ground = bool(GROUND.search(t))
    if re.search(r"nebula|galaxy|galaxies|milky way|cosmos|big bang|\bearth\b|\bglobe\b", t) and not re.search(
            r"black ?hole|core|mantle|cutaway|layers|inside (the )?earth|\bmoon\b|saturn|jupiter|mars|venus|neptune|\bsun\b|comet", t):
        return None  # real stock beats our nebula / Earth (cut 2026-12-20)
    for pat, spec in RULES:
        if re.search(pat, t):
            broad = spec["scene"] in BROAD or (spec.get("planet") == "earth" and spec["scene"] == "planet_spin")
            if broad and ground: return None
            if spec.get("planet") == "moon" and re.search(r"\b(orbit|orbits|away|drift|farther|further|distance|centimet|inches)\b", str(spoken).lower()):
                return {"scene": "moon_orbit"}
            return dict(spec)
    return None


def _version():
    try: return hashlib.sha1(SCRIPT.read_bytes()).hexdigest()[:10]
    except Exception: return "0"


def cache_key(spec, seconds, seed, landscape=False):
    return hashlib.sha1(json.dumps([spec, round(float(seconds), 2), int(seed), _version(), SCALE, FPS] + (["land"] if landscape else []),
                                   sort_keys=True).encode()).hexdigest()[:16]


def blender_bin():
    """Path to blender, installing it on CI runners (once) if missing; None if unavailable."""
    global _install_tried
    b = shutil.which("blender")
    if b or not os.environ.get("CI") or _install_tried: return b
    _install_tried = True
    try:
        print("blender3d: installing blender (apt)")
        subprocess.run("sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq blender libegl1 libegl-mesa0",
                       shell=True, timeout=INSTALL_TIMEOUT, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print("blender3d: install failed:", str(e)[:120])
    return shutil.which("blender")


def _ok(path, seconds, landscape=False):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "json", str(path)],
                           capture_output=True, text=True, timeout=30)
        j = json.loads(r.stdout or "{}")
        st = (j.get("streams") or [{}])[0]
        return float(j.get("format", {}).get("duration", 0)) >= seconds - 0.15 and (st.get("width"), st.get("height")) == ((1920, 1080) if landscape else (1080, 1920))
    except Exception:
        return False


def _run(b, spec, seconds, out, seed, engine, timeout=TIMEOUT, landscape=False):
    scale, fps = SLOW.get(spec["scene"], (SCALE, FPS))
    cmd = [b, "-b", "--factory-startup", "-noaudio", "-P", str(SCRIPT), "--", "--scene", spec["scene"], "--seconds", f"{seconds:.2f}",
           "--out", str(out), "--seed", str(int(seed)), "--scale", str(scale), "--engine", engine]
    if fps: cmd += ["--fps", str(fps)]
    if landscape: cmd += ["--landscape"]
    if spec.get("planet"): cmd += ["--planet", spec["planet"]]
    if spec.get("shot"): cmd += ["--shot", spec["shot"]]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "")[-3000:] + (r.stderr or "")[-1000:]


def render(spec, seconds, out, seed=0, timeout=None, landscape=False):
    """Render (or fetch from cache) a 1080x1920 (landscape: 1920x1080) 30 fps clip of `spec` lasting >= seconds. Returns out (Path) or None.
    timeout = hard wall-clock cap in s for this call incl. a CI install (default TIMEOUT); too little left -> None."""
    t_start = time.time()
    try:
        if not spec or not spec.get("scene"): return None
        seconds = max(1.0, min(12.0, float(seconds)))
        out = Path(out)
        CACHE.mkdir(parents=True, exist_ok=True)
        cached = CACHE / f"{spec['scene']}-{spec.get('planet', 'x')}{'-' + spec['shot'] if spec.get('shot') else ''}{'-land' if landscape else ''}-{cache_key(spec, seconds, seed, landscape)}.mp4"
        if cached.exists() and _ok(cached, seconds, landscape):
            shutil.copyfile(cached, out); STATS["cached"] += 1; return out
        b = blender_bin()
        if not b: return None
        left = min(TIMEOUT, float(timeout) if timeout is not None else TIMEOUT) - (time.time() - t_start)
        if left < 20:
            print(f"blender3d: {spec} skipped, only {left:.0f}s of the Blender budget left"); return None
        t0 = time.time()
        tmp = Path(tempfile.mkdtemp(prefix="b3d")) / "clip.mp4"
        # Eevee only: Cycles on CPU without a denoiser (Ubuntu's build has none) takes ~25 s per frame, far over budget
        code, log = _run(b, spec, seconds, tmp, seed, "eevee", timeout=left, landscape=landscape)
        took = time.time() - t0; STATS["seconds"] += took
        if code != 0 or not _ok(tmp, seconds, landscape):
            STATS["failed"] += 1
            print(f"blender3d: {spec} failed ({code}) after {took:.0f}s:", " | ".join(l for l in log.splitlines() if "rror" in l or "BLENDER_SCENES" in l)[-300:])
            return None
        shutil.copyfile(tmp, cached); shutil.copyfile(tmp, out); shutil.rmtree(tmp.parent, ignore_errors=True)
        STATS["renders"] += 1
        print(f"blender3d: {spec} {seconds:.1f}s clip rendered in {took:.0f}s")
        return out
    except Exception as e:  # fail soft (incl. TimeoutExpired): the stock clip is used
        STATS["failed"] += 1
        print("blender3d: render error:", str(e)[:160])
        return None


if __name__ == "__main__":  # python src/blender3d.py "saturn rings" 4 out.mp4
    import sys
    s = match(sys.argv[1]); print(s)
    if s and len(sys.argv) > 3: print(render(s, float(sys.argv[2]), sys.argv[3]))
