"""'Find the wrong flag' puzzle video: grid of one flag, one tile is subtly different.
6 rounds, bigger grids + subtler changes each round."""
import json, random, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import render as R

ROOT = Path(__file__).resolve().parent.parent
FL = ROOT / "assets" / "flags"
NAMES = json.loads((FL / "names.json").read_text())
RECENT = ROOT / "state" / "recent_flags.json"
LOOKALIKE = [("td", "ro"), ("id", "mc"), ("no", "is"), ("nl", "lu"), ("au", "nz"), ("ie", "ci"),
             ("sn", "ml"), ("co", "ec"), ("si", "sk"), ("it", "mx"), ("gn", "ml"), ("qa", "bh"),
             ("ru", "rs"), ("ve", "ec"), ("id", "pl"), ("ro", "md")]
GRIDS = [(4, 6), (5, 7), (5, 8), (6, 8), (6, 9), (7, 10)]
SAY = {"lookalike": "That one is actually {other}!", "mirror": "It's mirrored!", "vflip": "It's upside down!",
       "swap": "The colors are swapped!", "shade": "One color is slightly off!", "missing": "A detail is missing!"}
TW, TH = 150, 100  # base tile
CD = 6.0  # seconds to search


def load(code, size):
    return Image.open(FL / f"{code}.png").convert("RGB").resize(size, Image.LANCZOS)


def _diff(a, b):
    return float(np.abs(np.asarray(a, np.int16) - np.asarray(b, np.int16)).mean() / 255)


def alter(code, kind, rng):
    img = load(code, (TW * 2, TH * 2))
    if kind == "lookalike":
        other = next(b if a == code else a for a, b in LOOKALIKE if code in (a, b))
        return load(other, img.size), NAMES.get(other, other.upper())
    if kind == "mirror":
        return img.transpose(Image.FLIP_LEFT_RIGHT), None
    if kind == "vflip":
        return img.transpose(Image.FLIP_TOP_BOTTOM), None
    q = img.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:24]; counts = sorted(q.getcolors(), reverse=True)  # (count, index)
    idx = [i for c, i in counts if c > 0.01 * img.width * img.height]
    p = np.array(pal, np.int16).reshape(-1, 3)
    if kind == "swap" and len(idx) >= 2:
        a, b = rng.sample(idx[:3], 2); p[[a, b]] = p[[b, a]]
    elif kind == "shade":
        i = rng.choice(idx[:3]); shift = rng.choice([-1, 1]) * rng.randint(45, 70)
        p[i] = np.clip(p[i] + np.array([shift, -shift // 2, shift // 3]), 0, 255)
    elif kind == "missing" and len(idx) >= 3:
        small = idx[-1]; arr = np.array(q)
        if (arr == small).mean() > 0.25: return None, None
        arr[arr == small] = idx[0]; q = Image.fromarray(arr, "P"); q.putpalette(pal)
    else:
        return None, None
    q.putpalette([int(x) for x in p.flatten()] + q.getpalette()[24:])
    return q.convert("RGB"), None


def make_rounds(rng, n=6):
    recent = json.loads(RECENT.read_text()) if RECENT.exists() else []
    pool = [c for c in NAMES if c not in recent[-40:]] or list(NAMES)
    rounds = []
    tries = 0
    while len(rounds) < n * 3 and tries < 300:
        tries += 1
        code = rng.choice(pool)
        kinds = ["mirror", "vflip", "swap", "shade", "missing"] + (["lookalike"] * 3 if any(code in p for p in LOOKALIKE) else [])
        kind = rng.choice(kinds)
        odd, other = alter(code, kind, rng)
        if odd is None or any(r["code"] == code for r in rounds): continue
        d = _diff(load(code, odd.size), odd)
        if d < 0.025: continue  # invisible change
        rounds.append({"code": code, "name": NAMES[code], "kind": kind, "odd": odd, "other": other, "diff": d})
    rng.shuffle(rounds)
    rounds = sorted(rounds[:n], key=lambda r: -r["diff"])  # obvious -> subtle
    RECENT.parent.mkdir(exist_ok=True)
    RECENT.write_text(json.dumps((recent + [r["code"] for r in rounds])[-60:]))
    return rounds


class FlagScene(R.Scene):
    def round(self, i, n, r, cols, rows, odd_pos, reveal=False):
        th = self.t; im = self.bg.copy(); d = ImageDraw.Draw(im)
        d.rounded_rectangle((80, 230, 470, 320), 45, fill=(255, 255, 255))
        d.text((275, 275), f"ROUND {i}/{n}", font=R.font("Black", 50), fill=th[4], anchor="mm")
        d.rounded_rectangle((500, 230, 1000, 320), 45, fill=th[3])
        d.text((750, 275), "FIND THE ODD ONE", font=R.font("Black", 42), fill=th[4], anchor="mm")
        d.text((R.W // 2, 400), r["name"].upper(), font=R.font("Black", 70), fill=(255, 255, 255), anchor="mm",
               stroke_width=5, stroke_fill=(0, 0, 0))
        gap = 12; tw = min((940 - gap * (cols - 1)) // cols, int((960 - gap * (rows - 1)) / rows * 1.5)); tht = int(tw / 1.5)
        gw, gh = cols * tw + (cols - 1) * gap, rows * tht + (rows - 1) * gap
        x0, y0 = (R.W - gw) // 2, 520 + (960 - gh) // 2
        base, odd = load(r["code"], (tw, tht)), r["odd"].resize((tw, tht), Image.LANCZOS)
        if reveal:
            dim = Image.new("RGB", (tw, tht), (0, 0, 0))
            base = Image.blend(base, dim, 0.65)
        for k in range(cols * rows):
            x, y = x0 + (k % cols) * (tw + gap), y0 + (k // cols) * (tht + gap)
            im.paste(odd if k == odd_pos else base, (x, y))
            if k == odd_pos and reveal:
                pad = 14
                d.rounded_rectangle((x - pad, y - pad, x + tw + pad, y + tht + pad), 18, outline=th[3], width=10)
        self.timer_y = 455
        return im

    def timer(self, base, frac, secs_left):
        im = base.copy(); d = ImageDraw.Draw(im); y = self.timer_y
        d.rounded_rectangle((140, y, 940, y + 26), 13, fill=(60, 60, 80))
        if frac > 0:
            col = self.t[3] if frac > 0.34 else (239, 68, 68)
            d.rounded_rectangle((140, y, 140 + max(26, int(800 * frac)), y + 26), 13, fill=col)
        d.text((R.W // 2, 1540), f"{secs_left}", font=R.font("Black", 90), fill=(255, 255, 255), anchor="mm",
               stroke_width=5, stroke_fill=(0, 0, 0))
        return im


def build(hook, voice, out_path, tts, seed, theme=0):
    rng = random.Random(seed); nrng = np.random.default_rng(seed)
    rounds = make_rounds(rng)
    sc = FlagScene(R.THEMES[theme % len(R.THEMES)], nrng); n = len(rounds); sc.n = n; sc.unit = "ROUNDS"
    segs, clips = [], []

    def say(text, at):
        a = tts(text, voice); clips.append((at, a)); return len(a) / R.SR

    d = say(f"{hook} {n} rounds, each one harder.", 0.15)
    segs.append((0, d + 0.3, "intro", None)); t = d + 0.3
    for i, r in enumerate(rounds, 1):
        cols, rows = GRIDS[min(i - 1, len(GRIDS) - 1)]
        r["grid"], r["pos"] = (cols, rows), rng.randrange(cols * rows)
        clips.append((t, R.whoosh()))
        ql = say(f"Find the odd {r['name']} flag.", t + 0.2)
        segs.append((t, ql + 0.3, "q", i)); t += ql + 0.3
        for s in range(int(CD)):
            clips.append((t + s, R.tone([1500], 0.06, 60, 0.3)))
        segs.append((t, CD, "count", i)); t += CD
        clips.append((t, R.tone([880, 1320, 1760], 0.7, 6, 0.3)))
        al = say(SAY[r["kind"]].format(other=r["other"]), t + 0.25)
        rd = max(1.8, al + 0.6); segs.append((t, rd, "reveal", i)); t += rd
    od = say("How many did you find? Comment your score!", t + 0.2)
    segs.append((t, od + 0.8, "outro", None)); t += od + 0.8
    total = t

    audio = R.pad(total + 1, nrng)
    for at, a in clips:
        s = int(at * R.SR); e = min(len(audio), s + len(a)); audio[s:e] += a[: e - s]
    wav = Path(out_path).with_suffix(".wav"); R.write_wav(wav, audio[: int(total * R.SR)] * 0.9)

    cache = {}
    def base(kind, i):
        k = (kind, i)
        if k not in cache:
            if len(cache) > 4: cache.clear()
            if kind == "intro": cache[k] = sc.intro(hook, "Flags")
            elif kind == "outro": cache[k] = sc.outro("flag puzzle")
            else:
                r = rounds[i - 1]
                cache[k] = sc.round(i, n, r, *r["grid"], r["pos"], kind == "reveal")
        return cache[k]

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{R.W}x{R.H}",
           "-r", str(R.FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); si = 0
    for fi in range(int(total * R.FPS)):
        ft = fi / R.FPS
        while si + 1 < len(segs) and ft >= segs[si + 1][0]: si += 1
        st, du, kind, i = segs[si]
        if kind == "count":
            el = ft - st; img = sc.timer(base("q", i), max(0, 1 - el / CD), int(CD - el) or 1)
        else:
            img = base(kind, i or 0)
        p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait(); wav.unlink()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    return total, rounds
