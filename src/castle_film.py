"""Castle film: picture functions in, finished video out. 1,965 frames at 30 a second, rendered at 720x1280, delivered at 1080x1920.

A picture (in your own file src/castle_shots_*.py):
    from castle_base import *; from castle_film import shot, cues
    @shot(4, 4.45, 5.91, 5.65, push=.02)          # number, from, to, last moment that moves (film seconds, as in docs/castle-shots.md)
    def giant():
        yard("open"); f = Farmer(); K.camera(...) # build everything once
        def frame(t): f.pose(...); wave_flags(t)  # t = film seconds; put things where they are at t, no memory of the frame before
        return frame
    cues(4, (4.50, "riser", -6), (5.20, "crack", 0))   # film seconds, sound, dB against the voice

    taskset -c 0,1 python3 src/castle_film.py render castle_shots_open --shots 1,2     goes on where it stopped; --fresh starts again
    taskset -c 0,1 python3 src/castle_film.py still castle_shots_open --shots 1 --at 0,.84 --out DIR     single frames, --scale .3 --samples 12 for a quick look
    python3 src/castle_film.py join castle_shots_open --shots 1,2 --out film.mp4       captions, voice, effects, -15 LUFS
    python3 src/castle_film.py check castle_shots_open --shots 1                       does anything flicker?
    python3 src/castle_film.py words                                                  every caption of the film against voice, cuts and safe area
"""
import argparse, hashlib, importlib, json, math, os, subprocess, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src"))
FPS, W, H, SR = 30, 720, 1280, 48000
FRAMES = Path(os.environ.get("CASTLE_FRAMES", ROOT / "out/castle/frames")); SHOTS, CUES, SOUND = {}, {}, {}


def shot(n, a, b, end, push=.0, at=(.5, .38), boxes=None, alive=()):
    """Marks a picture function. push: how far the held frame is pushed in afterwards (at most .03), at: towards which point (share of width, height).
    boxes: only if the camera stands still: ((left, top, right, bottom), ...) in shares of the picture, everything that moves WITH its shadow and light. Only these are rendered for each frame,
    the rest comes from the first frame: two to four times as fast and nothing outside can flicker. `check` tells whether a box is too small.
    alive: boxes that go on moving in the hold (a flag in the wind), cheap: only they are rendered then."""
    assert boxes or not alive; assert a < end <= b + 1e-6 and 0 <= push <= .03
    def g(f): SHOTS[n] = dict(n=n, make=f, f0=round(a * FPS), f1=round(b * FPS), last=min(round(end * FPS), round(b * FPS) - 1), push=push, at=at, boxes=boxes, alive=alive); return f
    return g


def cues(n, *c): CUES[n] = list(c)
def sound(f): SOUND[f.__name__] = f; return f   # @sound def gravel(): return mono numpy array at 48000


# ---------------------------------------------------------------- frames
def _hash(s): return hashlib.sha1(b"".join((ROOT / "src" / p).read_bytes() for p in ("castle_base.py", Path(sys.modules[s["make"].__module__].__file__).name))).hexdigest()[:10]
def path(n, f): return FRAMES / f"{n:02d}" / f"{f:05d}.png"


def _piece(im, piece, box):   # paste a rendered box over the first frame, with a soft edge of 10 pixels
    from PIL import Image
    l, t, r, b = _px(box); assert piece.size == (r - l, b - t), (piece.size, box); w, h = piece.size; ramp = lambda n, a, z: np.minimum(np.clip((np.arange(n) + .5) / 10, 0, 1) if a else 1, np.clip((n - np.arange(n) - .5) / 10, 0, 1) if z else 1) * np.ones(n)
    m = np.outer(ramp(h, t > 0, b < H), ramp(w, l > 0, r < W)); im.paste(piece, (l, t), Image.fromarray((m * 255).astype("uint8")))


def _px(box): l, t, r, b = box; return round(l * W), round(t * H), round(r * W), round(b * H)


def _make(s, frame, f, out, base, samples, noise, threads):
    """One finished frame. base: file with the first frame of the picture before the finish, only used with boxes; the boxes of the first frame are rendered like all others, or it looks sharper than the second."""
    import castle_base as B
    from PIL import Image
    frame(f / FPS); q = out.with_name("tmp_" + out.name)
    if not s["boxes"]: B.render(q, W, H, samples=samples, threads=threads, noise_limit=noise)
    else:
        if not base.exists(): B.render(q, W, H, samples=samples * 2, threads=threads, noise_limit=noise * .7, finish=False); q.replace(base)   # always made by the first frame, see render()
        hold = f > s["last"] and s["alive"]; im = Image.open(base.with_name("last.png") if hold else base).convert("RGB")
        for k in s["alive"] if hold else s["boxes"]:
            l, t, r, b = _px(k)   # the quarter pixel keeps Blender from rounding a border down to the pixel before
            c = out.with_name("piece_" + out.name); B.render(c, W, H, samples=samples, threads=threads, noise_limit=noise, crop=((l + .25) / W, (t - .25) / H, (r + .25) / W, (b - .25) / H), finish=False); _piece(im, Image.open(c).convert("RGB"), k); c.unlink()
        if f == s["last"] and base.parent == out.parent: im.save(base.with_name("last.png"))
        im.save(q); B.K.grade(q, .22, 1.0, .08)
    q.replace(out)   # a frame that was cut off half way never counts as done


def _end(s): return s["f1"] if s["alive"] else s["last"] + 1   # first frame that is not rendered but held


def render(numbers, threads=2, samples=None, noise=None, fresh=False):
    import castle_base as B
    for n in numbers:
        s = SHOTS[n]; sm, nl = _quality(s, samples, noise); d = FRAMES / f"{n:02d}"; d.mkdir(parents=True, exist_ok=True); note = d / "code.txt"; h = _hash(s); base = d / "base.png"
        if fresh: [p.unlink() for p in d.glob("*.png")]
        if s["boxes"] and not base.exists(): path(n, s["f0"]).unlink(missing_ok=True)
        todo = [f for f in range(s["f0"], _end(s)) if not path(n, f).exists()]; there = _end(s) - s["f0"] - len(todo)
        if there and note.exists() and note.read_text() != h: print(f"WARNING picture {n}: {there} frames on disk were made with older code; use --fresh if the look has changed", flush=True)
        note.write_text(h)
        if not todo: print(f"picture {n}: all there"); continue
        t = time.time(); B.reset(); frame = s["make"](); print(f"picture {n}: built in {time.time() - t:.0f}s, {len(todo)} frames to go", flush=True); t = time.time()
        for k, f in enumerate(todo): _make(s, frame, f, path(n, f), base, sm, nl, threads); print(f"picture {n} frame {f} ({k + 1}/{len(todo)}), {(time.time() - t) / (k + 1):.1f}s a frame", flush=True)


def _quality(s, samples, noise): return samples or (11 if s["boxes"] else 10), noise or (.07 if s["boxes"] else .08)


def still(n, times, out, scale=1.0, samples=None, noise=None, threads=2, crop=None):
    import castle_base as B
    out = Path(out); out.mkdir(parents=True, exist_ok=True); B.reset(); frame = SHOTS[n]["make"](); sm, nl = _quality(SHOTS[n], samples, noise)
    for t in times: frame(t); B.render(out / f"p{n:02d}_{t:05.2f}.png", W, H, samples=sm, scale=scale, threads=threads, noise_limit=nl, crop=crop)


def picture(s, f):
    """The finished frame f of the film at 1080x1920, without words: enlarged, held and pushed in as the plan says."""
    from PIL import Image, ImageFilter
    g = min(f, s["last"]); im = Image.open(path(s["n"], f if s["alive"] else g)).convert("RGB"); hold = s["f1"] - 1 - s["last"]; x = (f - g) / hold if hold > 0 else 0; z = 1 + s["push"] * x * x * (3 - 2 * x) if hold > 0 else 1
    w, h = im.width / z, im.height / z; l, t = (im.width - w) * s["at"][0], (im.height - h) * s["at"][1]
    return im.resize((1080, 1920), Image.LANCZOS, box=(l, t, l + w, t + h)).filter(ImageFilter.UnsharpMask(1.6, 55, 2))


# ---------------------------------------------------------------- words on the picture
# One string per spoken line, | between captions, ~ before the yellow word. Every word must be there: it is compared with words.json.
# Two or three words that belong together; the whole group comes with its first word. A word stands alone only where it would not fit with its neighbour (see `words`).
CAPS = ["WHY WOULD YOU|BUILD A ~CASTLE,|AND THEN|HIDE IT|IN A ~HAYSTACK?", "BECAUSE IF|THE ~COUNCIL|SEES IT,|THEY CAN|MAKE YOU|~TEAR IT DOWN.",
        "ENGLAND,|EARLY 2000S.|THIS FARMER|WANTS A ~HOUSE,|BUT HE HASN'T|GOT ~PERMISSION.", "SO HE|BUILDS A|FOUR-BEDROOM|~CASTLE,|WITH A ~CANNON,|AND STACKS|STRAW BALES|UNTIL ~NOBODY|CAN SEE IT.",
        "HE THINKS|THERE'S A ~RULE:|~FOUR ~YEARS|WITHOUT ANYONE|OBJECTING,|AND IT|CAN ~STAY.", "HIS FAMILY|MOVES IN.|LOVELY ~VIEW.", "ABOUT ~FOUR YEARS,|NOT A WORD,|SO DOWN COME|THE ~BALES.",
        "AND THAT'S HOW|THE ~COUNCIL|LEARNS IT|HAS A ~CASTLE.", "THEY WANT|IT ~GONE.|HE SAYS|~TOO ~LATE,|IT'S BEEN|~FOUR ~YEARS.", "BUT A|~JUDGE SAYS|TAKING DOWN|THE ~STRAW|WAS PART|OF THE ~BUILD.|SO IT'S ONLY|JUST ~FINISHED,|AND THE|FOUR YEARS|HAVE ONLY|JUST ~STARTED.",
        "SO ALL|THAT ~HIDING|IS WORTH|EXACTLY ~F*CK ~ALL,|AND HE STILL|~WON'T ~BUDGE.", "YEARS LATER|A COURT|GIVES HIM|UNTIL ~JUNE.|~JUNE GOES BY.", "THEN HE|TELLS A JUDGE|HE CAN'T|KNOCK IT DOWN,|BECAUSE OF|PROTECTED ~BATS|AND ~NEWTS.",
        "SO THE|CASTLE IS|NOW HIDING|BEHIND A ~NEWT.", "THE JUDGE|DOESN'T BUY IT.|~THREE ~MONTHS|IN ~PRISON,|UNLESS IT'S|GONE BY|NEXT ~JUNE.", "~THREE ~DAYS BEFORE|THE DEADLINE|IT'S MOSTLY ~DOWN,|BUT THE COUNCIL|ASKS FOR|ANOTHER ~MONTH.|THERE'S STILL|A ~PATIO.",
        "SO NOW ~NOBODY|CAN SEE|HIS ~CASTLE.", "WHICH, TO|BE FAIR, WAS|THE ~PLAN."]
SAID = {"f*ck": "fuck"}
SILENT = [(5.91, 7.56)]   # picture 5 shows ENGLAND, EARLY 2000s at the top instead
# Extra text of the plan: from, to, words, middle (share of the height), size, colour, box behind it
EXTRA = [(5.91, 7.56, "ENGLAND", .10, 104, "#ffffff", None), (6.36, 7.56, "EARLY 2000s", .155, 84, "#ffd23c", None),
         (51.62, 54.59, "SUSPENDED SENTENCE", .11, 84, "#ffd23c", "#0c0a10"), (58.26, 59.31, "1 MORE MONTH?", .11, 104, "#ffd23c", None)]
CAP_Y, CAP_SIZE, CAP_MAX = 1372, 118, 800


def _first(t): return math.ceil(t * FPS - 1e-6)   # the first frame that does not come before the word


def cuts():   # where one picture ends and the next begins, from the plan
    import re
    return sorted({float(a) for a in re.findall(r"^### \d+\. ([\d.]+) to [\d.]+", (ROOT / "docs/castle-shots.md").read_text(), re.M)})


def _edge(t, cut): return round(t * FPS) if any(abs(t - x) < 1e-6 for x in cut) else _first(t)   # a cut is where shot() puts it (nearest frame), or the old words flash for one frame on the new picture


def captions(words=None):
    """-> [(first frame, end frame, [(word, yellow, first frame of the word), ...]), ...]. The whole group is on the picture from the first frame of its first word, never before."""
    words = words or json.loads((ROOT / "scripts/castle/words.json").read_text()); out = []; assert len(CAPS) == len(words["lines"]); cut = cuts()
    for l, c in zip(words["lines"], CAPS):
        i = 0
        for g in c.split("|"):
            ws = g.split(); q = []; assert len(ws) <= 3, g
            for w in ws:
                hot = w.startswith("~"); w = w.lstrip("~"); said, a, b = l["words"][i]; k = w.lower(); bare = k.rstrip(",.:?"); assert SAID.get(bare, bare) == said.lower().rstrip(",.:?"), (w, said); q.append((w.rstrip(",.:"), hot, _first(a))); i += 1
            end = min([b + .30] + [x for x in cut if x > a + .02 and x >= b - .02]); out.append([q[0][2], _edge(end, cut), q])   # what is said is over: it does not stay on the next picture
        assert i == len(l["words"]), l["text"]
    for a, b in zip(out, out[1:]): a[1] = min(a[1], b[0])
    return [c for c in out if not any(_first(a) <= c[0] < _first(b) for a, b in SILENT)]


def words_check():
    """Every caption of the whole film against the spoken words, the cuts and the safe area. Prints what is alone, small or short and stops at a real fault."""
    W_ = json.loads((ROOT / "scripts/castle/words.json").read_text()); caps = captions(); cut = [round(x * FPS) for x in cuts()]; start = {_first(a) for l in W_["lines"] for _, a, _ in l["words"]}; ends = sorted(_first(l["words"][-1][2]) for l in W_["lines"]); small = 999; alone = []
    for a, b, q in caps:
        t = " ".join(w for w, _, _ in q); s = CAP_SIZE
        while font(s).getlength(t) + 2 * int(s * .11) > CAP_MAX: s -= 2
        small = min(small, s); assert a in start and a == q[0][2] and b > a, ("before its first word", t); assert s >= 84, ("too small to read", t, s); alone += [t] if len(q) == 1 else []; box = layer([(w, "#ffffff") for w, _, _ in q]).getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox(); assert box[0] >= 540 - CAP_MAX / 2 - 1 and box[2] <= 540 + CAP_MAX / 2 + 1, ("too wide", t, box)
        for c in cut:
            if a < c < b: assert c <= q[-1][2], ("hangs over a cut", t, a, b, c); print(f"  goes over a cut inside its own sentence: {t} at {c / FPS:.2f}")
        for l in W_["lines"]:
            f = _first(l["words"][0][1]); assert not (a < f < b), ("runs into the next line", t)
        if b - a < 7: print(f"  short: {t} {(b - a) / FPS:.2f} s")
    print(f"{len(caps)} captions, {sum(len(q) for _, _, q in caps)} words; smallest letters {small} of {CAP_SIZE}; widest allowed {CAP_MAX} of 1080; alone: {alone}")


def font(size):
    from PIL import ImageFont
    p = ROOT / "assets/fonts/Baloo2-Variable.ttf"
    if not p.exists():   # taken out of the working tree, still in the history of the repo (free licence, OFL)
        p = FRAMES.parent / "Baloo2-Variable.ttf"; p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists(): p.write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", "95983247:assets/fonts/Baloo2-Variable.ttf"], check=True, capture_output=True).stdout)
    f = ImageFont.truetype(str(p), size); f.set_variation_by_axes([800]); return f


_layers = {}
def layer(words, y=CAP_Y, size=CAP_SIZE, limit=CAP_MAX, box=None):
    """Clear 1080x1920 picture with words [(text, colour or None = still to come), ...] in one line; a word keeps its place while the others are not there yet."""
    from PIL import Image, ImageDraw, ImageFilter
    key = (tuple(words), y, size, box)
    if key in _layers: return _layers[key]
    f = font(size); text = " ".join(w for w, _ in words)
    while f.getlength(text) + 2 * int(size * .11) > limit: size -= 2; f = font(size)   # with the dark edge
    x = 540 - f.getlength(text) / 2; b = f.getbbox("HAE", anchor="ls"); yy = y - (b[1] + b[3]) / 2; lay = Image.new("RGBA", (1080, 1920)); d = ImageDraw.Draw(lay)
    if box: e = f.getlength(text) / 2; d.rounded_rectangle([540 - e - 34, y - size * .56, 540 + e + 34, y + size * .56], 18, fill=box)
    q = 0 if box else 1
    for k in range(q + 1):   # first all the dark edges, then the letters, so no edge lies on a letter next to it
        xx = x
        for w, c in words:
            if c: d.text((xx, yy), w, font=f, fill="#0c0a10" if k < q else c, anchor="ls", stroke_width=int(size * .11) if k < q else 0, stroke_fill="#0c0a10")
            xx += f.getlength(w + " ")
    if not box:
        sh = Image.new("RGBA", lay.size); sh.paste((0, 0, 0, 130), (0, 8), lay.getchannel("A").point(lambda v: v * 130 // 255)); sh = sh.filter(ImageFilter.GaussianBlur(9)); sh.alpha_composite(lay); lay = sh
    _layers[key] = lay; return lay


_plan = []
def words_on(im, f, caps):
    im = im.convert("RGBA"); _plan or _plan.extend(cuts())
    for a, b, q in caps:
        if a <= f < b: im.alpha_composite(layer([(w, "#ffd23c" if hot else "#ffffff") for w, hot, _ in q])); break
    for a, b, w, y, size, c, box in EXTRA:
        if _edge(a, _plan) <= f < _edge(b, _plan): im.alpha_composite(layer([(w, c)], int(y * 1920), size, 900, box))
    return im.convert("RGB")


# ---------------------------------------------------------------- sound, all of it made here
def _t(d): return np.arange(int(SR * d)) / SR


def _band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.clip((f - lo * .8) / (lo * .4), 0, 1) * np.clip((hi * 1.2 - f) / (hi * .4), 0, 1); return np.fft.irfft(X * g, len(x))


def _grains(d, n, env, lo, hi, seed, size=(.002, .012)):   # hundreds of tiny snaps: dry stalks
    r = np.random.default_rng(seed); y = np.zeros(int(SR * (d + .05))); x = r.random(n * 6) * d; x = x[r.random(len(x)) < np.array([env(q / d) for q in x])][:n]
    for q in x: k = int(SR * r.uniform(*size)); i = int(q * SR); y[i:i + k] += r.normal(size=k) * np.exp(-np.arange(k) / k * 5) * r.uniform(.2, 1) ** 2
    return _band(y, lo, hi)


@sound
def straw_push(): return _grains(.80, 420, lambda x: .15 + .85 * x ** 1.5, 900, 9000, 1) + .5 * _band(np.random.default_rng(2).normal(size=int(SR * .85)), 500, 3500) * np.interp(_t(.85), [0, .25, .74, .85], [0, .10, .30, 0])
@sound
def straw_rustle(): return _grains(.45, 200, lambda x: math.sin(PI_ * x) ** .7, 1200, 9000, 3)
@sound
def bale_thud():   # heavy, soft, dry straw on top
    t = _t(.5); f = 46 + 58 * np.exp(-t * 22); y = np.sin(2 * PI_ * np.cumsum(f) / SR) * np.exp(-t * 11) * np.minimum(t / .003, 1) + .55 * _band(np.random.default_rng(4).normal(size=len(t)), 90, 700) * np.exp(-t * 26); s = _grains(.30, 170, lambda x: (1 - x) ** 2, 900, 8000, 5); y[:len(s)] += .55 * s; return y
@sound
def boot_scuff(): t = _t(.22); return _band(np.random.default_rng(6).normal(size=len(t)), 300, 3200) * np.sin(PI_ * np.clip(t / .22, 0, 1)) ** 1.5 * (.6 + .4 * np.sin(2 * PI_ * 31 * t))
@sound
def whistle():   # two innocent notes through the teeth
    out = []
    for f0, f1, d, k in ((1480, 1500, .20, 1), (1180, 1165, .34, 2)):
        t = _t(d); f = np.interp(t, [0, .04, d], [f0 * .94, f0, f1]) * (1 + .006 * np.sin(2 * PI_ * 6.2 * t)); e = np.minimum(np.minimum(t / .03, 1), np.clip((d - t) / .09, 0, 1)); n = _band(np.random.default_rng(k).normal(size=len(t)), f0 * .85, f0 * 1.2)
        out += [(np.sin(2 * PI_ * np.cumsum(f) / SR) + .06 * np.sin(4 * PI_ * np.cumsum(f) / SR) + .16 * n) * e, np.zeros(int(SR * .05))]
    return np.concatenate(out)
PI_ = math.pi


def load(name):
    """A sound by name: made here or in a picture file with @sound, else from absurd_sfx.py or sfx.py."""
    if name in SOUND: return np.asarray(SOUND[name](), float)
    import absurd_sfx, sfx
    if name in absurd_sfx.NAMES: return np.asarray(absurd_sfx.load(name), float)
    if name in sfx.SFX: return np.asarray(sfx.SFX[name](), float)
    raise KeyError(f"no sound called {name}: {sorted(SOUND)} + {absurd_sfx.NAMES} + {tuple(sfx.SFX)}")


def _ff(x, af): r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", af, "-f", "f32le", "-ar", str(SR), "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout; return np.frombuffer(r, np.float32).reshape(-1, 2)
def lufs(x=None, file=None):
    a = ["-i", str(file)] if file else ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-"]; r = subprocess.run(["ffmpeg", "-hide_banner", *a, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], input=None if file else x.astype(np.float32).tobytes(), capture_output=True, check=True).stderr.decode(); r = r[r.rindex("Summary:"):]; g = lambda k: float(r.split(k)[1].split()[0]); return g("I:"), g("Peak:")


def mix(f0, f1, target=-15.0):
    """Voice plus effects for the frames f0 to f1. An effect at 0 dB is as loud as the middle of the voice."""
    v = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / "assets/castle/voice.flac"), "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); n = round(f1 / FPS * SR); v = np.pad(v, (0, max(0, n - len(v))))[:n]
    rms = lambda x, k=int(SR * .05): np.sqrt(np.array([np.mean(x[i:i + k] ** 2) for i in range(0, max(1, len(x) - k), k // 2)])); r = rms(v); mid = np.median(r[r > r.max() * .06]); fx = np.zeros(n + 5 * SR)
    for s in sorted(SHOTS):
        for t, name, db in CUES.get(s, []):
            if f0 <= t * FPS < f1: x = load(name); i = int(t * SR); x = x * mid * 10 ** (db / 20) / rms(x).max(); fx[i:i + len(x)] += x; print(f"  {t:6.2f} {name} {db:+} dB")
    y = np.stack([v + fx[:n]] * 2, 1)[round(f0 / FPS * SR):]; g = target - lufs(y)[0]
    for _ in range(4): z = _ff(y, f"volume={g:.3f}dB,aresample=192000,alimiter=limit=0.80:attack=4:release=60:level=0:latency=1,aresample={SR}")[:len(y)]; g += target - lufs(z)[0]
    return z


def join(numbers, out, draft=False):
    """Frames, words and sound of the given pictures (side by side in time) as one mp4."""
    numbers = sorted(numbers); ss = [SHOTS[n] for n in numbers]; assert all(a["f1"] == b["f0"] for a, b in zip(ss, ss[1:])), "there is a hole between these pictures"
    miss = [(s["n"], f) for s in ss for f in range(s["f0"], _end(s)) if not path(s["n"], f).exists()]; assert not miss, f"{len(miss)} frames are not rendered yet, first: {miss[0]}"
    import tempfile
    f0, f1 = ss[0]["f0"], ss[-1]["f1"]; caps = captions(); out = Path(out); out.parent.mkdir(parents=True, exist_ok=True); a = tempfile.NamedTemporaryFile(suffix=".f32"); z = mix(f0, f1); a.write(z.astype(np.float32).tobytes()); a.flush()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", a.name, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-t", f"{(f1 - f0) / FPS:.4f}", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    for s in ss:
        for f in range(s["f0"], s["f1"]): p.stdin.write(words_on(picture(s, f), f, caps).tobytes())
    p.stdin.close(); assert p.wait() == 0; l = lufs(file=out); print(f"{out}: {f1 - f0} frames, {(f1 - f0) / FPS:.2f} s, {l[0]} LUFS, peak {l[1]} dBTP"); return out


def check(n, threads=2, samples=None, noise=None):
    """Flicker: renders two moments of the hold as whole frames; there is nothing new to see in them, so what differs is noise (or something that still moves: look at the picture of the differences).
    Boxes: compares the last frame put together from boxes with the whole one; outside the boxes both must be the same."""
    import castle_base as B, tempfile
    from PIL import Image
    s = SHOTS[n]; sm, nl = _quality(s, samples, noise); d = Path(tempfile.mkdtemp()); a, b = s["last"], s["f1"] - 1; B.reset(); frame = s["make"](); load_ = lambda p: np.asarray(Image.open(p).convert("RGB"), float)
    def tell(what, x, y): e = np.abs(x - y).mean(-1); p = d / f"{what.split()[0]}_x12.png"; Image.fromarray(np.clip(e * 12, 0, 255).astype("uint8")).save(p); print(f"picture {n}, {what}: mean difference {e.mean():.3f} of 255, pixels that differ by more than 6: {(e > 6).mean() * 100:.2f} %  {p}", flush=True); return e
    k = 2 if s["boxes"] else 1   # the first frame of a picture with boxes is made this well
    def whole(f): frame(f / FPS); B.render(d / f"{f}.png", W, H, samples=sm * k, threads=threads, noise_limit=nl * (.7 if k > 1 else 1)); return load_(d / f"{f}.png")
    w = whole(a)
    if b > a: tell(f"hold frames {a} and {b}", w, whole(b))
    else: print(f"picture {n} moves until its last frame, there is no hold to compare")
    if s["boxes"]:
        e = tell("boxes against a whole frame", w, load_(path(n, a))); m = np.ones((H, W), bool)
        for x in s["boxes"]: l, t, r, q = _px(x); m[t:q, l:r] = False
        print(f"   outside the boxes: mean {e[m].mean():.3f}, more than 6: {(e[m] > 6).mean() * 100:.2f} %")


def main():
    a = argparse.ArgumentParser(); a.add_argument("job", choices=("render", "still", "join", "check", "words")); a.add_argument("modules", nargs="*"); a.add_argument("--shots"); a.add_argument("--at"); a.add_argument("--out"); a.add_argument("--threads", type=int, default=2); a.add_argument("--samples", type=int); a.add_argument("--noise", type=float); a.add_argument("--scale", type=float, default=1); a.add_argument("--fresh", action="store_true"); a.add_argument("--crop", type=lambda s: [float(k) for k in s.split(",")]); a = a.parse_args()
    for m in a.modules: importlib.import_module(m)
    if a.job == "words": return words_check()
    ns = [int(k) for k in a.shots.split(",")] if a.shots else sorted(SHOTS)
    if a.job == "render": render(ns, a.threads, a.samples, a.noise, a.fresh)
    elif a.job == "still": still(ns[0], [float(k) for k in a.at.split(",")], a.out, a.scale, a.samples, a.noise, a.threads, a.crop)
    elif a.job == "join": join(ns, a.out)
    else: [check(n, a.threads, a.samples, a.noise) for n in ns]


if __name__ == "__main__": import castle_film; castle_film.main()   # through import, so that the picture files and this program share one list
