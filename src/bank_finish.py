"""Frames + voice + music + own sounds + captions -> bank-story.mp4 (1080x1920, 30 fps, -14 LUFS), -quiet (the music almost gone) and -phone (720 wide, under 15 MB).
  python src/bank_finish.py --work work --frames frames --out out        work holds voice.wav, words.json and plan.json
Captions stay inside x 150..930 and y 1180..1400, clear of the buttons and the texts of TikTok and Shorts."""
import argparse, json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src")); FPS, CY, MAXW, SR = 30, 1290, 760, 48000

# ---------------------------------------------------------------- captions
def F_(s): return ImageFont.truetype(str(ROOT / "assets/fonts/Inter-Black.otf"), s)
def cap_times(words, cuts=()):
    caps = json.loads((ROOT / "scripts/bank/captions.json").read_text()); out = []
    for l, c in zip(words["lines"], caps, strict=True):
        for i, (w, s) in enumerate(c): out.append([l["words"][w][1], l["words"][c[i + 1][0]][1] if i + 1 < len(c) else l["b"] + .28, s])
    for x in out: x[0] = next((c for c in cuts if 0 <= x[0] - c < .07), x[0])   # a caption that begins with a shot begins on its first frame, so the old one never hangs over the cut
    for x, y in zip(out, out[1:]): x[1] = min(x[1], y[0])
    return out
def parse(s):   # a star at the end colours a word; at the end of a short caption it colours all of it
    ws = s.split(); hot = [w.endswith("*") for w in ws]; ws = [w[:-1] if h else w for w, h in zip(ws, hot)]
    return ws, ([True] * len(ws) if hot[-1] and len(ws) <= 3 else hot)
_c = {}
def cap_img(s):
    if s in _c: return _c[s]
    ws, hot = parse(s); size = 104; one = lambda f, q: f.getlength(" ".join(ws[i] for i in q)); lines = [list(range(len(ws)))]; f = F_(size)
    if one(f, lines[0]) > MAXW and len(ws) > 1: k = min(range(1, len(ws)), key=lambda k: max(one(f, range(k)), one(f, range(k, len(ws))))); lines = [list(range(k)), list(range(k, len(ws)))]
    while max(one(f, q) for q in lines) > MAXW: size -= 3; f = F_(size)
    lh = int(size * 1.02); im = Image.new("RGBA", (1080, lh * len(lines) + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for p in (0, 1):
        for r, q in enumerate(lines):
            x = 540 - one(f, q) / 2; y = 30 + lh * r + lh / 2
            for i in q:
                if p == 0: d.text((x, y + 5), ws[i], font=f, fill=(0, 0, 0, 200), anchor="lm", stroke_width=11, stroke_fill=(0, 0, 0, 200))
                else: d.text((x, y), ws[i], font=f, fill=(255, 201, 51) if hot[i] else (250, 248, 242), anchor="lm", stroke_width=7, stroke_fill=(10, 9, 12))
                x += f.getlength(ws[i] + " ")
    _c[s] = im; return im
def draw(im, caps, t):
    for a, b, s in caps:
        if a <= t < b:
            c = cap_img(s); q = min(1, (t - a) / .09); k = .82 + .18 * q
            if k < .996: c = c.resize((int(1080 * k), int(c.height * k)), Image.BILINEAR)
            im.paste(c, (540 - c.width // 2, CY - c.height // 2), c); break
    return im

# ---------------------------------------------------------------- sound, all of it made here
def sfx():
    import absurd_sfx as X
    rng = np.random.default_rng(5); T = lambda d: np.arange(int(SR * d)) / SR; nz = lambda d: rng.normal(0, 1, int(SR * d)).astype(np.float32); band, norm, sin, exp, pi2 = X.band, X.norm, np.sin, np.exp, 2 * np.pi; env = lambda t, d, a, b: np.clip(np.minimum(t / a, (d - t) / b), 0, 1)
    def paper(d=.28): t = T(d); return norm(band(nz(d), 1800, 9000) * sum(exp(-np.abs(t - a) * w) * v for a, w, v in ((.03, 60, 1), (.09, 45, .6), (.16, 40, .8), (.22, 70, .3))))
    def hard(d=.5, f=95): t = T(d); return norm(sin(pi2 * (f * t + 5 * (1 - exp(-t * 30)))) * exp(-t * 13) + .7 * band(nz(d), 250, 4200) * exp(-t * 55) + .25 * band(nz(d), 80, 500) * exp(-t * 14))
    def knock(d=.6): t = T(d); return norm(sum(a * sin(pi2 * f * t) * exp(-t * k) for f, a, k in ((310, 1, 22), (520, .6, 30), (905, .5, 45), (1480, .3, 70))) + .5 * band(nz(d), 700, 5000) * exp(-t * 90))
    def grind(d=.9): t = T(d); return norm((np.sign(sin(pi2 * 92 * t)) * .4 + band(nz(d), 300, 5200)) * (.75 + .25 * sin(pi2 * 46 * t)) * env(t, d, .05, .12))
    def hum(d=1.1): t = T(d); return norm((sin(pi2 * 180 * t * (1 + .1 * t)) + .5 * sin(pi2 * 362 * t * (1 + .1 * t)) + .25 * band(nz(d), 900, 3000)) * env(t, d, .08, .2))
    def snip(d=.22): t = T(d); return norm(band(nz(d), 3000, 11000) * (exp(-np.abs(t - .03) * 70) * .6 + exp(-np.abs(t - .11) * 130)) + .3 * sin(pi2 * 4300 * t) * exp(-np.abs(t - .11) * 60))
    def steel(d=.8): t = T(d); u = np.clip(t - .3, 0, 9); return norm(band(nz(d), 250, 2600) * np.clip(t / .2, 0, 1) * (t < .30) * .5 + (t >= .30) * (exp(-u * 12) * (sin(pi2 * 140 * t) + .6 * sin(pi2 * 377 * t) + .4 * sin(pi2 * 611 * t)) + .8 * band(nz(d), 200, 4000) * exp(-u * 45)))
    def wind(d=2.2): t = T(d); return norm(band(nz(d), 250, 900) * (.6 + .4 * sin(pi2 * .7 * t)) * env(t, d, .1, .5))
    def boom(d=1.6): t = T(d); return norm(sin(pi2 * (48 * t + 5 * (1 - exp(-t * 9)))) * exp(-t * 2.6) + .9 * (sin(pi2 * 112 * t) + .7 * sin(pi2 * 168 * t)) * exp(-t * 5) + .15 * band(nz(d), 60, 400) * exp(-t * 6))   # the 112 and 168 Hz are what a phone can play
    def tap(d=.16): t = T(d); return norm(sum(a * sin(pi2 * f * t) * exp(-t * k) for f, a, k in ((640, 1, 70), (1130, .6, 95), (1890, .35, 130))) + .5 * band(nz(d), 500, 3500) * exp(-t * 170) + .5 * sin(pi2 * 170 * t) * exp(-t * 60))   # a plastic card on wood
    def thud(d=.30): t = T(d); return norm(sin(pi2 * (105 * t + 2 * (1 - exp(-t * 40)))) * exp(-t * 24) + .6 * band(nz(d), 200, 2200) * exp(-t * 45) + .2 * band(nz(d), 1500, 5000) * exp(-t * 60))   # a bundle of notes
    def coin(f, d=.30): t = T(d); return norm(sum(a * sin(pi2 * f * r * t + r) * exp(-t * k) for r, a, k in ((1, 1, 26), (1.47, .7, 34), (2.09, .5, 45), (2.56, .3, 60))) + .8 * band(nz(d), 300, 2600) * exp(-t * 130))
    def low(x, hz): return X.band(x, 20, hz)
    def eq(x, hz, db):   # a bell of one octave
        F = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(F * 10 ** (db / 20 * exp(-(np.log2(np.maximum(q, 1) / hz) / .6) ** 2)), len(x)).astype(np.float32)
    def pitch(x, st): r = 2 ** (st / 12); return np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x).astype(np.float32)
    def swish(d=.24): t = T(d) / d; return norm(band(nz(d), 500, 6500) * sin(np.pi * t ** 1.6) ** 2)
    def tube_(d=2.0): t = T(d); return norm(sum(sin(pi2 * 120 * k * t) / k for k in (1, 2, 3, 5, 8)) * env(t, d, .05, .2) * (1 - .7 * (sin(pi2 * 3.1 * t) > .93)))
    def buzz(d=.35): t = T(d); return norm(sin(pi2 * 165 * t) * (sin(pi2 * 28 * t) > -.2) * env(t, d, .02, .04))
    out = {"slam": hard(), "stamp": hard(.4, 120), "knock": knock(), "grind": eq(grind(), 3000, -4), "hum": norm(X.band(hum(), 250, 6000)), "snip": norm(snip() + .5 * np.pad(sin(pi2 * 1150 * T(.1)) * exp(-T(.1) * 45), (int(.10 * SR), int(.22 * SR) - int(.10 * SR) - len(T(.1))))), "steel": steel(), "wind": wind(), "boom": boom(), "swish": low(swish(), 4000), "tube": tube_(), "buzz": buzz(), "tap": tap(), "thud": thud(), "typing": X.load("typing"), "creak": X.load("creak"), "switch": eq(X.load("switch"), 3400, -4)}
    for i, st in enumerate((0, -2, 1.5, -1)): out[f"paper{i}"] = low(pitch(paper(), st), 7000)   # never twice the same sheet
    for i, f in enumerate((1710, 1490, 1930, 1580)): out[f"coin{i}"] = coin(f)
    ir = nz(.45) * exp(-T(.45) * 13); ir = X.band(ir, 180, 5200); ir[:int(.008 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())   # one small room for all of them
    def room(x): n = len(x) + len(ir); w = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n); return (np.pad(x, (0, len(ir))) * .92 + .26 * w).astype(np.float32)
    return {k: room(v) for k, v in out.items()}

# shot -> [(place 0..1 or ("w", word of the shot, later), sound, level in dB: the loudest 50 ms against the middle level of the voice)]. Few and clear: 2 to 4 in ten seconds, each on a joke or a turn
CUE = {"rewrite": [(.50, "stamp", 1)], "signed": [(.36, "stamp", 3)], "letter": [(.38, "paper1", 0)], "scanlight": [(.02, "hum", -4)], "terms": [(("w", i), "switch", 1) for i in (2, 5, 9)], "fine": [(.38, "slam", 2)], "cash9": [(x, "thud", 3 if i == 0 else -9) for i, x in enumerate((0, .16, .30, .43, .55, .66))], "cut": [(.62, "snip", 2)], "double": [(.18, "thud", 1)],
       "unread": [(.75, "stamp", 3)], "card_lands": [(.42, "tap", 2)], "kill": [(.1, "grind", -1)], "slide": [(.14, "paper3", 0)], "judge_": [(("w", 4, .05), "knock", 3)], "pays": [(("w", 7, .16 + .12 * i), f"coin{i}", (0, -5, -5)[i]) for i in range(3)],
       "page": [(.18, "paper2", -2)], "clause": [(.2, "boom", 1)], "bill": [(("w", 8), "stamp", 3)], "tweet": [(0, "buzz", -1)], "bars": [(0, "steel", 1)], "evidence": [(0, "switch", -2)], "secret": [(.47, "steel", 0)], "debit": [(0, "tap", 2)]}
rms = lambda x: np.sqrt(np.convolve(x.astype(np.float64) ** 2, np.ones(int(.05 * SR)) / int(.05 * SR), "same")[::240])
MUSIC, PART2 = "assets/bank_story/music.mp3", 32.0   # "Patron Saint of Heists", Bryan Teoh, CC0; second where the fuller part begins

def kdb(x):   # loudness (K-weighted) of every 0.1 s
    import pyloudnorm as L
    y = x.mean(1) if x.ndim > 1 else x
    for f in L.Meter(SR)._filters.values(): y = f.apply_filter(y)
    h = SR // 10; n = len(y) // h; return 10 * np.log10(np.maximum((y[:n * h].reshape(n, h) ** 2).mean(1), 1e-12))

def cues(words):
    """(from second, dB under the voice or None = full stop), tied to the words."""
    L = words["lines"]; a = lambda s: next(l["a"] for l in L if l["text"].startswith(s)); word = next(w[1] for l in L for w in l["words"] if w[0] == "fucking")
    return [(0, -19), (a("Russia"), -16), (word - .04, None), (a("They send"), -15), (a("But in court"), -13), (a("So he only"), -16), (a("He turns") - .20, None), (a("Cancelling him"), -13), (a("Then, days"), -19), (a("But the bank did"), -17), (a("A debit") - .10, None), (a("And this time"), -14), (L[-1]["b"] + .05, None)]

def bed(n, words, vl, lower=0.0):
    """The recorded track under the voice (vl = its level). After a stop it comes back on a strong beat."""
    from scipy.signal import butter, sosfilt, stft
    t = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / MUSIC), "-f", "f32le", "-ar", str(SR), "-ac", "2", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64); t = t[np.flatnonzero(np.abs(t).max(1) > .02 * np.abs(t).max())[0]:]
    _, at, Z = stft(t.mean(1), SR, nperseg=2048, noverlap=2048 - 480); on = np.maximum(0, np.diff(np.log1p(200 * np.abs(Z)), axis=1)).sum(0); on -= np.convolve(on, np.ones(41) / 41, "same")   # where notes begin
    beat = lambda s: (lambda w: float(at[1:][w[np.argmax(on[w])]]) - .02)(np.flatnonzero(np.abs(at[1:] - s) < .75))
    t = sosfilt(butter(2, 70, "hp", fs=SR, output="sos"), t, axis=0); t = t - .4 * sosfilt(butter(2, 150, "lp", fs=SR, output="sos"), t, axis=0)   # thinner bass: phones do not play it
    C = cues(words); out = np.zeros((n, 2)); f = int(.03 * SR); src = 0.0; rep = []
    for i, (x, d) in enumerate(C):
        e = C[i + 1][0] if i + 1 < len(C) else n / SR
        if d is not None:
            if i and C[i - 1][1] is None: src = beat(PART2 if d == -15 else src)
            k0, k1 = int(x * SR), min(n, int(e * SR)); j = int(src * SR); g = 10 ** ((vl + d - lower - np.median(kdb(t[j:j + k1 - k0]))) / 20); w = np.ones(k1 - k0 + f); w[:f] = np.linspace(0, 1, f) if i and C[i - 1][1] is not None else np.linspace(0, 1, f) ** .2; w[-f:] = np.linspace(1, 0, f); z = (t[j:j + len(w)] * (g * w)[:, None])[:n - k0]; out[k0:k0 + len(z)] += z; rep.append((round(x, 2), d, round(src, 2)))
        src += e - x
    print("music", rep); return out

def variants(k, name):
    """Playing speeds for k plays of one sound: 0.93 to 1.07, no two alike, neighbours at least .04 apart; always the same for the same name."""
    if k < 2: return [1.0] * k
    g = np.random.default_rng([11, *name.encode()]); v = np.round(np.linspace(.93, 1.07, k), 3)
    for _ in range(100000):
        v = g.permutation(v)
        if np.abs(np.diff(v)).min() >= .04: return [float(x) for x in v]
    raise SystemExit(f"{name}: no order for {k} plays")

def effects(n, pl, drawn, mid):
    from scipy.signal import resample_poly
    X = sfx(); fx = np.zeros(n + 3 * SR); at = {p["shot"]: p for p in pl}; log = []
    for name, cs in CUE.items():
        p = at[name]; a, d, qs = p["f0"] / FPS, (p["f1"] - p["f0"]) / FPS, drawn[name]["q"]   # the words as the frames were drawn for: the sound belongs to the picture
        for x, s, db in cs: q = x if not isinstance(x, tuple) else (qs[x[1]] if x[1] < len(qs) else .7) + (x[2] if len(x) > 2 else 0); log.append((int((a + q * d) * SR), s, db))
    log.sort(); speed = {s: iter(variants(sum(l[1] == s for l in log), s)) for s in {l[1] for l in log}}; out = []   # a sound that comes back never sounds exactly the same
    for i, s, db in log: v = next(speed[s]); x = X[s] if v == 1 else resample_poly(X[s], 1000, round(1000 * v)); g = x * (mid * 10 ** ((db - 2.5) / 20) / rms(x).max()); fx[i:i + len(g)] += g; out.append((round(i / SR, 2), s, db, v))
    return fx[:n], out

def loud(x, target=-14.0):
    """One gain for the whole video and a limiter that looks at four times the rate; nothing rides up and down."""
    import pyloudnorm as L
    m = L.Meter(SR); g = target - m.integrated_loudness(x); y = x
    for _ in range(4): y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"volume={g:.3f}dB,aresample=192000,alimiter=limit=0.80:attack=4:release=60:level=0:latency=1,aresample=48000", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)[:len(x)]; g += target - m.integrated_loudness(y)
    return y

def mix(work, pl, words, drawn):
    """-> {"full": sound with the music, "quiet": the same with the music almost gone} and the measured levels."""
    import pyloudnorm as L
    w = wave.open(str(work / "voice.wav")); v = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768; n = int(pl[-1]["f1"] / FPS * SR); v = np.pad(v, (0, max(0, n - len(v))))[:n]; vr = rms(v); mid = float(np.median(vr[vr > vr.max() * .06])); dv = kdb(v); act = dv > np.percentile(dv, 90) - 15; vl = 10 * np.log10((10 ** (dv[act] / 10)).mean())
    fx, log = effects(n, pl, drawn, mid); st = lambda x: np.stack([x, x], 1); lu = lambda x: L.Meter(SR).integrated_loudness(x); out, rep = {}, {"effects": log, "effects_per_10s": round(sum(d > -5 for _, _, d, _ in log) / (n / SR) * 10, 1)}
    for k, lower in (("full", 0), ("quiet", 14)):
        b = bed(n, words, vl, lower); o = b + st(fx); do = kdb(o); m = len(act); out[k] = loud(st(v) + o); rep[k] = {"voice_over_rest_dB": round(lu(st(v)) - lu(o), 1), "voice_over_music_dB": round(lu(st(v)) - lu(b), 1), "while_talking_dB": round(vl - 10 * np.log10((10 ** (do[:m][act] / 10)).mean()), 1)}
    print(json.dumps(rep)); return out, rep

def wav(p, x): f = wave.open(str(p), "wb"); f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()); f.close()
def measure(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr; r = r[r.rindex("Summary:"):]; g = lambda k: float(r.split(k)[1].split()[0]); return {"LUFS": g("I:"), "true_peak": g("Peak:")}
def sheet(ims, p, cols=10):
    w, h = ims[0][0].size; sh = Image.new("RGB", (cols * w, -(-len(ims) // cols) * (h + 26)), (16, 16, 18)); d = ImageDraw.Draw(sh)
    for i, (im, s) in enumerate(ims): x, y = i % cols * w, i // cols * (h + 26); sh.paste(im, (x, y)); d.text((x + 6, y + h + 3), s, font=F_(16), fill=(230, 230, 230))
    sh.save(p, quality=88)
def main():
    a = argparse.ArgumentParser(); a.add_argument("--work", default="work"); a.add_argument("--frames", default="frames"); a.add_argument("--out", default="out"); a.add_argument("--only", default=""); a.add_argument("--sound", action="store_true", help="only the two sound tracks"); a = a.parse_args(); work, out = Path(a.work), Path(a.out); out.mkdir(parents=True, exist_ok=True); words = json.loads((work / "words.json").read_text()); pl = json.loads((work / "plan.json").read_text()); N = pl[-1]["f1"]; caps = cap_times(words, [p["f0"] / FPS for p in pl])
    # drawn.json = for which plan and in which run the frames of a shot were drawn: another voice can be laid over them, each shot is stretched to its new length. Shots named in --only were drawn just now, for this plan
    new = set(a.only.split(",")) - {""}; dr = {p["shot"]: p for p in json.loads((work / "drawn.json").read_text())} if (work / "drawn.json").exists() else {}; O = {p["shot"]: {**p, "run": "new"} if p["shot"] in new or not dr else dr[p["shot"]] for p in pl}
    snd, rep = mix(work, pl, words, O); [wav(work / f"{k}.wav", x) for k, x in snd.items()]
    if a.sound: print({k: measure(work / f"{k}.wav") for k in snd}); return
    have = {(f.relative_to(a.frames).parts[0], int(f.stem)): f for f in Path(a.frames).rglob("*.jpg")}; src = []
    for p in pl:
        o = O[p["shot"]]; n, m = p["f1"] - p["f0"], o["f1"] - o["f0"]; src += [(str(o["run"]), o["f0"] + round(k / max(1, n - 1) * (m - 1))) for k in range(n)]
    miss = [k for k in src if k not in have]
    if miss: raise SystemExit(f"{len(miss)} frames are missing, first {miss[0]}")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", str(work / "full.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(out / "bank-story.mp4")], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:1920, 0:1080]; vig = (1 - .30 * np.clip((((xx - 540) / 760) ** 2 + ((yy - 860) / 1250) ** 2) - .25, 0, 1))[..., None].astype(np.float32); g = np.random.default_rng(1); grain = [g.normal(0, 2.6, (1920, 1080, 1)).astype(np.float32) for _ in range(6)]; tiles = []
    for k in range(N):
        im = Image.open(have[src[k]]).convert("RGB"); im = im if im.size == (1080, 1920) else im.resize((1080, 1920), Image.LANCZOS); x = np.asarray(im, np.float32) * vig + grain[k % 6]; im = draw(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)), caps, k / FPS); ff.stdin.write(im.tobytes())
        if k % FPS == 0: tiles.append((im.resize((270, 480), Image.LANCZOS), f"{k // FPS} s"))
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg failed")
    run = lambda *c: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, c)], check=True); full, quiet, phone = out / "bank-story.mp4", out / "bank-story-quiet.mp4", out / "bank-story-phone.mp4"
    run("-i", full, "-i", work / "quiet.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", quiet)
    kb = int(13.6e6 * 8 / (N / FPS) / 1000) - 192; two = ["-i", full, "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-b:v", f"{kb}k", "-passlogfile", work / "two"]; run(*two, "-pass", 1, "-an", "-f", "null", "-"); run(*two[:2], "-i", work / "full.wav", "-map", "0:v", "-map", "1:a", *two[2:], "-pass", 2, "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", phone)
    sheet(tiles, out / "sheet-1fps.jpg"); info = {"seconds": N / FPS, "shots": len(pl), "words": words["words"], "wpm": words["wpm"], "frames": N, "new_frames": sorted(new), "sound": rep, "files": {f.name: measure(f) for f in (full, quiet, phone)}}; (out / "info.json").write_text(json.dumps(info, indent=1)); print(json.dumps(info["files"]))
    bad = [k for k, v in info["files"].items() if v["true_peak"] > -1 or abs(v["LUFS"] + 14) > .6] + [k for k in ("full", "quiet") if rep[k]["while_talking_dB"] < 10] + (["full, all of it"] if rep["full"]["voice_over_rest_dB"] < 10 else [])   # in the quiet one the effects are all there is, so only the time he talks counts
    if bad: raise SystemExit(f"sound outside the limits: {bad}")
if __name__ == "__main__": main()
