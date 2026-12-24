"""The fast kind of absurd story: a script with "bpm". Every line has a fixed length in beats, so the picture is cut to the music and does not
depend on the voice; another voice needs no new frames as long as it fits its lines. Used by src/absurd_shorts.py, format in docs/absurd-shorts.md.
  line: who, text, beats, shots [[name, start as a share of the line, "whip" | "flash" | "lines" ...]], sfx [[seconds since the start of the line, name, volume]],
        hot = the word that is shown big and yellow, wait = seconds before the voice starts, spill = seconds the voice may run into the next line,
        up = dB for a line that music and effects cover, cap = height of its caption (a list gives one for every shot, null = the usual place)
        shot effects: whip, flash, lines, pull (starts close and moves back), push (moves in, with a knock at the end)
  script: music [[beat, level 0 to 4]], voice = folder under scripts/absurd/voice/<id>/ with NN.ogg and takes.json"""
import json, math, random, re, subprocess, tempfile
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import render as R
import absurd_core as C

FPS, FAST = 30, 1.38
CAP_Y, CX, HALF = 1280, 495, 435   # captions stay left of TikTok's buttons and above its text (SAFE in src/tiktok_quiz.py), also at their biggest
GROW, PEAK = (.03, .10), 1.105     # how much a caption grows while it stands (normal, hot); the biggest it ever gets, with the pop
COLOR = {"N": (255, 255, 255), "G": (226, 170, 255), "C": (150, 236, 224), "P": (160, 240, 130), "K": (255, 140, 130), "W": (255, 176, 206)}


def folder(s): return C.ROOT / "scripts/absurd/voice" / s["id"] / s["voice"]


def plan(s, spoken=None):
    """spoken = [None or {"seconds", "words"}] per line. Shots and lines come from the beats alone."""
    b = 60 / s["bpm"]; t, lines, shots, words = 0.0, [], [], []
    for i, l in enumerate(s["lines"]):
        q = (spoken or [None] * 999)[i]; e = t + l["beats"] * b; v = t + l.get("wait", .02) if l["text"] else t; d = 0 if not l["text"] else q["seconds"] if q else min(e - v, len(l["text"]) / 17 + .1); lines.append([round(v, 4), round(v + d, 4), round(e, 4)])
        words.append([[w[0], round(v + w[1], 3), round(v + w[2], 3)] for w in q["words"]] if q else [])
        cuts = [t + x[1] * (e - t) for x in l["shots"]] + [e]; shots += [{"shot": x[0], "a": round(a, 4), "b": round(c, 4), "fx": x[2:]} for x, a, c in zip(l["shots"], cuts, cuts[1:])]; t = e
    return {"scene": "absurd", "fps": FPS, "total": round(t, 4), "beats": [[a, c] for a, _b, c in lines], "lines": lines, "shots": shots, "words": words, "pic": picture_key(s)}


def picture_key(s): return C.digest([s["bpm"], [[l["beats"], [x[:2] for x in l["shots"]]] for l in s["lines"]]], code=True)


def voices(s, sr):
    """The recorded lines, made faster where they do not fit. Raises when a line would need more than FAST."""
    import soundfile as sf
    d = folder(s); log = {q["line"]: q for q in json.loads((d / "takes.json").read_text(encoding="utf-8"))["lines"]}; parts, info, b = [], [], 60 / s["bpm"]
    for i, l in enumerate(s["lines"]):
        if not l["text"]: parts.append(None); info.append(None); continue
        if log[i]["text"] != l["text"]: raise ValueError(f"line {i}: the voice says {log[i]['text']!r}, the script {l['text']!r}")
        room = l["beats"] * b - l.get("wait", .02) + l.get("spill", .06); x, r = sf.read(d / f"{i:02d}.ogg", dtype="float32"); k = max(1.0, len(x) / r / room)
        if k > FAST: raise ValueError(f"line {i} is {len(x) / r:.2f} s, {room:.2f} s of room: write it shorter or give it more beats")
        with tempfile.TemporaryDirectory() as t:
            sf.write(f"{t}/a.wav", x, r); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{t}/a.wav", "-af", (f"atempo={k:.4f}," if k > 1.005 else "") + f"aresample={sr}", f"{t}/b.wav"], check=True); y = sf.read(f"{t}/b.wav", dtype="float32")[0]
        parts.append(y); info.append({"seconds": len(y) / sr, "faster": round(k, 2), "words": [[w[0], w[1] / k, w[2] / k] for w in log[i]["words"]]})
    return parts, info


# ---------------------------------------------------------------- captions: one to three words, the hot word alone, big and yellow
def groups(l):
    hot = {re.sub(r"\W", "", w).lower() for w in l.get("hot", "").split()}; out, cur = [], []
    for w in l["text"].split():
        h = re.sub(r"\W", "", w).lower() in hot
        if cur and (h or len(cur) == 3 or sum(map(len, cur)) + len(w) > 13): out.append((cur, False)); cur = []
        if h: out.append(([w], True)); continue
        cur.append(w)
        if w[-1] in ".,!?": out.append((cur, False)); cur = []
    return out + ([(cur, False)] if cur else [])


def height(l, pl, t):
    c = l.get("cap"); shot = next((p["shot"] for p in reversed(pl["shots"]) if p["a"] <= t + .02), None); names = [x[0] for x in l["shots"]]
    return (c[names.index(shot)] if isinstance(c, list) and shot in names else c if isinstance(c, int) else None) or CAP_Y


def captions(s, pl):
    """[(start, end, text, hot, who, y)]: by the heard words when their number fits, else by word length."""
    res = []
    for l, (a, b, e), ws in zip(s["lines"], pl["lines"], pl["words"]):
        if not l["text"]: continue
        g = groups(l); n = sum(len(c) for c, _ in g); exact = len(ws) == n; k, x, tot = 0, a, sum(sum(len(w) + 1.5 for w in c) for c, _ in g); st = []
        for c, _h in g: st.append(max(a, ws[k][1] - .03) if exact else x); k += len(c); x += (b - a) * sum(len(w) + 1.5 for w in c) / tot
        end = min(e, max(b, st[-1] + .25) + .30) if l.get("cut") else max(e, b)
        for j, (c, h) in enumerate(g): res.append([st[j], st[j + 1] if j + 1 < len(st) else end, " ".join(c).rstrip(".,"), h, l.get("who", "N"), height(l, pl, st[j])])
    for p, q in zip(res, res[1:]): p[1] = min(p[1], q[0])
    return [tuple(x) for x in res if x[1] - x[0] > .02]


@lru_cache(None)
def word_image(text, hot, who):
    size = 168 if hot else 112; st = 15 if hot else 12; f = R.font("Black", size); room = 2 * HALF / PEAK - 2 * (st + 3) - 6   # the grown word with its outline
    while f.getlength(text) > room: size -= 2; f = R.font("Black", size)
    im = Image.new("RGBA", (1080, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.text((540, 138), text, font=f, fill=(0, 0, 0, 120), anchor="mm", stroke_width=st + 3, stroke_fill=(0, 0, 0, 120)); d.text((540, 128), text, font=f, fill=(255, 222, 30) if hot else COLOR.get(who, COLOR["N"]), anchor="mm", stroke_width=st, stroke_fill=(16, 12, 20)); return im


def caption(im, caps, t):
    for a, b, text, hot, who, y in caps:
        if a <= t < b:
            x = min(1, (t - a) / (.16 if hot else .11)); k = 1 + 2.2 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2; k = max(.25, k) * (1 + GROW[hot] * min(1, (t - a) / .5)); c = word_image(text, hot, who).resize((int(1080 * k), int(260 * k)), Image.BILINEAR)
            if hot: c = c.rotate(3.5 * math.exp(-5 * (t - a)) * math.sin(38 * (t - a)), Image.BILINEAR)
            im.paste(c, (CX - c.width // 2, y - c.height // 2), c); break
    return im


# ---------------------------------------------------------------- the picture after Blender: smear on a whip, flash on a hit, speed lines
@lru_cache(4)
def rays(seed):
    r = random.Random(seed); im = Image.new("RGBA", (540, 960), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(46): a = math.tau * (i + r.random()) / 46; w = r.uniform(.008, .022); q = r.uniform(430, 540); d.polygon([(270 + q * math.cos(a), 440 + q * 1.25 * math.sin(a)), (270 + 1300 * math.cos(a - w), 440 + 1300 * math.sin(a - w)), (270 + 1300 * math.cos(a + w), 440 + 1300 * math.sin(a + w))], fill=(255, 255, 255, 150))
    return im.resize((1080, 1920), Image.BILINEAR)


def effects(im, pl, k):
    t = k / FPS + 1e-6; i = max(j for j, p in enumerate(pl["shots"]) if p["a"] <= t); p = pl["shots"][i]; n = k - math.ceil(p["a"] * FPS - 1e-6); left = math.ceil(p["b"] * FPS - 1e-6) - 1 - k; nxt = pl["shots"][i + 1]["fx"] if i + 1 < len(pl["shots"]) else []
    m = (34, 18, 9, 4)[n] if "whip" in p["fx"] and n < 4 else (20, 8)[left] if "whip" in nxt and left < 2 else 0
    z = (t - p["a"]) / (p["b"] - p["a"]); g = 1 + .7 * (1 - z) ** 3 if "pull" in p["fx"] else 1 + .10 * z + .16 * math.exp(-7 * (z - .7)) * (z >= .7) if "push" in p["fx"] else 1
    if g > 1.002: x0, y0 = (1000 if "push" in p["fx"] else 540) * (1 - 1 / g), 850 * (1 - 1 / g); im = im.resize((1080, 1920), Image.BICUBIC, box=(x0, y0, x0 + 1080 / g, y0 + 1920 / g))   # push: around a point on the right, so nothing leaves the picture there
    if m: im = im.resize((1080 // m, 1920), Image.BOX).resize((1080, 1920), Image.BICUBIC)
    if "lines" in p["fx"]: r = rays(k // 2 % 4); im.paste(r, (0, 0), r)
    if "flash" in p["fx"] and n < 3: im = Image.blend(im, Image.new("RGB", im.size, (255, 255, 255)), (.75, .4, .15)[n])
    return im


# ---------------------------------------------------------------- music
def drive(s, total):
    """A cartoon chase: bass and chords in turn, drums, a running tune. Level 0 is silence, each level adds a layer and level 4 lifts the key."""
    import absurd_sfx as X
    sr = X.SR; b = 60 / s["bpm"]; rng = np.random.default_rng(s.get("seed", 0)); out = np.zeros(int(sr * (total + 2)), np.float32); lv = lambda k: next((v for q, v in reversed(s["music"]) if q <= k + 1e-6), 0); root = 110.0
    def add(t, x, v): i = int(t * sr); n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * v
    tone = lambda f, d, harm: sum(a * np.sin(2 * np.pi * f * h * X.t_(d)) for h, a in harm).astype(np.float32)
    env = lambda d, k, a=.004: np.minimum(1, X.t_(d) / a) * np.exp(-X.t_(d) * k) * np.minimum(1, (d - X.t_(d)) / .01)
    kick = X.sweep_sine(150, 46, .22, 22) * env(.22, 14, .001); clap = X.band(X.noise(.16, 3), 900, 5200) * env(.16, 26, .001); hat = X.band(X.noise(.05, 4), 6000, 15000) * env(.05, 70, .001)
    bass = lambda f: np.tanh(2.0 * tone(f, .26, ((1, 1), (2, .45), (3, .25)))) * env(.26, 7); stab = lambda f: sum(X.band(tone(f * r, .13, tuple((h, 1 / h) for h in range(1, 9))), 300, 3200) for r in (1, 1.2, 1.5)) * env(.13, 14); lead = lambda f, d=.17: (tone(f, d, ((1, 1), (3, .28), (4, .22), (6.3, .08)))) * env(d, 15, .002)
    prog = (0, 0, 5, 7); tune = ((0, 7, 12, 7, 15, 12, 7, 3), (0, 3, 7, 12, 14, 12, 7, 3), (5, 8, 12, 17, 15, 12, 8, 5), (7, 11, 14, 19, 17, 14, 11, 7))
    for k in range(int(total / b) + 1):
        L = lv(k)
        if not L: continue
        bar = k // 4; p = prog[bar % 4]; f = root * 2 ** ((p + (2 if L >= 4 else 0) + (1 if L >= 3 else 0)) / 12); t = k * b; st = k % 4
        add(t, bass(f / 2 if st % 2 == 0 else f / 2 * 1.5), .55 if L > 1 else .40); add(t + b / 2, stab(f * 2), .10 + .03 * L)
        if L >= 2: add(t, kick, .85); add(t + b / 2, hat, .30)
        if L >= 3: add(t, hat, .16); add(t + b * .75, hat, .20); add(t + b / 2, kick * .6, .5) if st == 3 else None
        if L >= 2 and st % 2: add(t, clap, .42)
        up = 4 if L >= 4 else 2
        for j in range(up if L >= 2 else 1): n = tune[bar % 4][(k * up + j) % 8]; add(t + j * b / up, lead(root * 4 * 2 ** ((n + (2 if L >= 4 else 0) + (1 if L >= 3 else 0)) / 12)), .16 + .03 * L)
    x = X.norm(out[:int(sr * total)], -3); g = np.interp(np.arange(len(x)) / sr / b, *zip(*[(q + d, (0, .55, .72, .86, 1.0)[int(v)]) for i, (q, v) in enumerate(s["music"]) if v for d in (0, max(.01, (s["music"][i + 1][0] if i + 1 < len(s["music"]) else 999) - q - .01))])).astype(np.float32)   # louder with every level, dead stops without a fade
    for (q, v) in s["music"]:
        if v == 0: i = int(q * b * sr); j = next((int(z * b * sr) for z, w in s["music"] if z > q and w), len(x)); g[i:j] = 0; n = min(300, i); g[i - n:i] = np.linspace(1, 0, n)
    return x * g


def mix(s, pl, parts, wav, sr):
    import facts as F, absurd_sfx as X
    n = int(pl["total"] * sr); out = np.zeros(n + 3 * sr, np.float32); voice = np.zeros_like(out)
    def put(o, x, t, v): i = int(max(0, t) * sr); e = min(len(o), i + len(x)); o[i:e] += x[:e - i] * v
    for (a, _b, _e), p, l in zip(pl["lines"], parts, s["lines"]):
        if p is not None: put(voice, p, a, 10 ** (l.get("up", 0) / 20))
    env = np.convolve(np.abs(voice[::480]), np.ones(12) / 12, "same"); duck = 1 - .58 * np.clip(np.interp(np.arange(len(out)) / 480, np.arange(len(env)), env) / .06, 0, 1); m = drive(s, pl["total"]); out[:len(m)] += m * .24 * duck[:len(m)]; t = 0.0; fx = np.zeros_like(out)
    for l in s["lines"]:
        for at, name, vol in l.get("sfx") or []:
            x = X.load(name); stop = min((q * 60 / s["bpm"] for q, v in s["music"] if v == 0 and q * 60 / s["bpm"] > t + at + 1e-6), default=1e9)   # a dead stop cuts the tails of the effects too
            n_ = int((stop - t - at) * sr)
            if n_ < len(x): x = x[:n_].copy(); f = min(400, n_); x[n_ - f:] *= np.linspace(1, 0, f)
            put(fx, x, t + at, vol)
        t += l["beats"] * 60 / s["bpm"]
    out += fx * (1 - .45 * (1 - duck) / .58) + voice * 1.55; R.write_wav(wav, np.tanh(out[:n] * .9) / .95, sr); return F.master(wav)


if __name__ == "__main__":   # python src/absurd_beat.py same old/plan.json new/plan.json frames: may the frames of the old run be used again?
    import sys
    a, b = (json.loads(Path(p).read_text()) for p in sys.argv[2:4])
    if not a.get("pic") or a["pic"] != b.get("pic"): sys.exit("the pictures changed since that run: render the frames again")
    small = [f.name for f in sorted(Path(sys.argv[4]).glob("*.jpg")) if Image.open(f).size != (1080, 1920)]
    if small: sys.exit(f"{len(small)} frames of that run are a draft size, first {small[0]}: render them in full")
    print("same pictures, the old frames fit")
