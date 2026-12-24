"""Frames + voice + own sounds + captions -> bank-story.mp4, 1080x1920, 30 fps, -14 LUFS.
  python src/bank_finish.py --work work --frames frames --out out        work holds voice.wav, words.json and plan.json
Captions stay inside x 150..930 and y 1180..1400, clear of the buttons and the texts of TikTok and Shorts."""
import argparse, json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src")); FPS, CY, MAXW, SR = 30, 1290, 760, 48000

# ---------------------------------------------------------------- captions
def F_(s): return ImageFont.truetype(str(ROOT / "assets/fonts/Inter-Black.otf"), s)
def cap_times(words):
    caps = json.loads((ROOT / "scripts/bank/captions.json").read_text()); out = []
    for l, c in zip(words["lines"], caps, strict=True):
        for i, (w, s) in enumerate(c): out.append([l["words"][w][1], l["words"][c[i + 1][0]][1] if i + 1 < len(c) else l["b"] + .28, s])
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

def music(total, stops):
    """A dry heist groove in D minor at 105 beats: upright bass, brushed hat, rim, a dark electric piano. stops = [(a, b, level)]."""
    import absurd_sfx as X
    n = int((total + 1) * SR); out = np.zeros(n, np.float32); beat = 60 / 105; rng = np.random.default_rng(2); T = lambda d: np.arange(int(SR * d)) / SR; pi2 = 2 * np.pi
    def put(x, t, v):
        i = int(t * SR); e = min(n, i + len(x))
        if e > i: out[i:e] += (x[:e - i] * v).astype(np.float32)
    def bass(f, d=.5): t = T(d); return (np.sin(pi2 * f * t) + .5 * np.sin(2 * pi2 * f * t) * np.exp(-t * 9) + .22 * np.sin(3 * pi2 * f * t) * np.exp(-t * 14)) * np.exp(-t * 4.2) * np.clip(t / .006, 0, 1)
    def keys(fs, d=1.6): t = T(d); return sum(np.sin(pi2 * f * t + 1.1 * np.exp(-t * 6) * np.sin(pi2 * f * 2 * t)) for f in fs) * np.exp(-t * 2.4) * np.clip(t / .01, 0, 1) / len(fs)
    def hat(d=.07): t = T(d); return X.band(rng.normal(0, 1, len(t)).astype(np.float32), 6000, 14000) * np.exp(-t * 60)
    def rim(d=.12): t = T(d); return (np.sin(pi2 * 820 * t) + .6 * np.sin(pi2 * 1730 * t)) * np.exp(-t * 60)
    def kick(d=.3): t = T(d); return np.sin(pi2 * (46 * t + 5 * (1 - np.exp(-t * 35)))) * np.exp(-t * 13)
    H = lambda m: 440 * 2 ** ((m - 69) / 12); walk = [(38, 38, 41, 45), (38, 36, 34, 33), (43, 43, 46, 41), (45, 44, 45, 37)]; ch = [(57, 62, 65), (58, 62, 65), (55, 58, 62, 65), (55, 61, 64)]; b = 0
    while b * beat < total:
        bar, k = divmod(b, 4); t = b * beat; put(bass(H(walk[bar % 4][k])), t, .55); put(hat(), t, .10); put(hat(), t + beat * .66, .16)
        if k == 3 and bar % 2: put(bass(H(walk[bar % 4][k] + 1), .2), t + beat * .66, .35)
        if k in (1, 3): put(rim(), t, .10)
        if k in (0, 2): put(kick(), t, .5 if k == 0 else .3)
        if k == 0: put(keys([H(m) for m in ch[bar % 4]]), t + beat * .66, .20)
        b += 1
    tt = np.arange(n) / SR; g = np.ones(n, np.float32)
    for a, e, lv in stops: g = np.minimum(g, np.where((tt >= a) & (tt < e), lv, 1))
    k = int(.03 * SR); return out * np.convolve(g, np.ones(k) / k, "same")

# shot -> [(place 0..1 or ("w", word of the shot, later), sound, level in dB: the loudest 50 ms against the middle level of the voice)]
CUE = {"rewrite": [(.10, "paper0", -4), (.45, "stamp", 1), (.45, "boom", 1)], "signed": [(.36, "stamp", 3)], "block": [(0, "wind", -13)], "letter": [(.38, "paper1", -3)], "advert": [(.03, "paper2", -4)], "tiny": [(.0, "swish", -7)], "bin_": [(.54, "paper3", -2)], "scanner_": [(.10, "creak", -9), (.35, "hum", -8)], "scanlight": [(0, "hum", -9)], "terms": [(0, "typing", -8), (("w", 2), "switch", -2), (("w", 5), "switch", -2), (("w", 9), "switch", -1)], "creative": [(.42, "tap", -9)], "fine": [(0, "wind", -13), (.38, "slam", 1)],
       "cash9": [(.10 + .11 * i, "thud", -5 + .6 * i) for i in range(6)], "cut": [(.62, "snip", 0)], "double": [(.18, "thud", 2), (.32, "thud", 0)], "signs": [(.05, "paper0", -6)], "mails": [(0, "wind", -11), (.55, "paper1", -5)], "office_": [(0, "tube", -16), (.12, "stamp", -4), (.55, "stamp", -4)], "unread": [(0, "tube", -16), (.3, "stamp", -5), (.75, "stamp", -5)], "card_lands": [(.05, "paper2", -7), (.42, "tap", 0)], "overdue": [(.12, "paper3", -5), (.32, "paper0", -4), (.55, "paper1", -4), (.78, "paper2", -4)], "kill": [(.1, "grind", -3)], "court_": [],
       "slide": [(.14, "paper3", -3)], "realize": [(.05, "paper1", -7)], "judge_": [(("w", 3, .05), "knock", 2)], "pays": [(.08, "paper2", -7), (.25, "paper0", -7), (.42, "paper3", -7)] + [(("w", 8, .16 + .10 * i), f"coin{i}", -7) for i in range(4)], "door": [(0, "creak", -7)], "page": [(.25, "paper2", -3)], "clause": [(.2, "boom", 1)], "bill": [(("w", 0), "tap", -4), (("w", 3), "tap", -4), (("w", 8), "stamp", 1)], "wall": [(.10 + .16 * i, "thud", -4 + i) for i in range(5)], "tweet": [(0, "buzz", -5), (("w", 8), "switch", -5)],
       "bars": [(0, "steel", -3)], "evidence": [(0, "switch", -4)], "dropped": [(.18, "paper0", -4), (.36, "paper3", -4)], "secret": [(.36, "steel", -2)], "newcard": [(.2, "swish", -8)], "debit": [(0, "tap", 1)], "theend": [(0, "tube", -17)], "readers": [(0, "tube", -17), (.05, "paper1", -6)]}
rms = lambda x: np.sqrt(np.convolve(x.astype(np.float64) ** 2, np.ones(int(.05 * SR)) / int(.05 * SR), "same")[::240])

def mix(work, pl, words):
    w = wave.open(str(work / "voice.wav")); v = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768; n = int(pl[-1]["f1"] / FPS * SR); v = np.pad(v, (0, max(0, n - len(v) + SR))); X = sfx(); fx = np.zeros(n + 3 * SR, np.float32); at = {p["shot"]: p for p in pl}
    vr = rms(v[:n]); mid = float(np.median(vr[vr > vr.max() * .06])); print("voice, middle level", round(20 * math.log10(mid), 1), "dB")
    for name, cs in CUE.items():
        p = at[name]; a, d = p["f0"] / FPS, (p["f1"] - p["f0"]) / FPS
        for x, s, db in cs:
            q = x if not isinstance(x, tuple) else (p["q"][x[1]] if x[1] < len(p["q"]) else .4) + (x[2] if len(x) > 2 else 0); i = int((a + q * d) * SR); g = X[s] * (mid * .95 * 10 ** (db / 20) / rms(X[s]).max()); fx[i:i + len(g)] += g.astype(np.float32)
    T = lambda s, e="f0": at[s][e] / FPS; stops = [(T("cut", "f1") - .50, T("double"), 0), (T("door") + .45, T("clause"), 0), (T("evidence", "f1") - .2, T("dropped"), .15), (T("newcard", "f1") - .55, T("theend"), 0), (T("unread") + .3 * (T("unread", "f1") - T("unread")), T("unread", "f1"), .35), (T("readers", "f1") - 1.1, 999, 0)]
    m = music(n / SR, stops)[:n]; env = np.convolve(np.abs(v[:n:480]), np.ones(20) / 20, "same"); duck = 1 - .5 * np.clip(np.interp(np.arange(n) / 480, np.arange(len(env)), env) / .06, 0, 1); mr = rms(m); g = mid * 10 ** (-7.0 / 20) / float(np.median(mr[mr > mr.max() * .05])); y = np.tanh((v[:n] * .95 + fx[:n] + m * g * duck) * .9) / .95; return y / max(1, np.abs(y).max())   # the music lies 7 dB under the voice, 13 while he speaks

def wav(p, x): f = wave.open(str(p), "wb"); f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()); f.close()
def sheet(ims, p, cols=10):
    w, h = ims[0][0].size; sh = Image.new("RGB", (cols * w, -(-len(ims) // cols) * (h + 26)), (16, 16, 18)); d = ImageDraw.Draw(sh)
    for i, (im, s) in enumerate(ims): x, y = i % cols * w, i // cols * (h + 26); sh.paste(im, (x, y)); d.text((x + 6, y + h + 3), s, font=F_(16), fill=(230, 230, 230))
    sh.save(p, quality=88)
def main():
    a = argparse.ArgumentParser(); a.add_argument("--work", default="work"); a.add_argument("--frames", default="frames"); a.add_argument("--out", default="out"); a = a.parse_args(); work, out = Path(a.work), Path(a.out); out.mkdir(parents=True, exist_ok=True); words = json.loads((work / "words.json").read_text()); pl = json.loads((work / "plan.json").read_text()); N = pl[-1]["f1"]; caps = cap_times(words)
    dr = json.loads((work / "drawn.json").read_text()) if (work / "drawn.json").exists() else pl; O = {p["shot"]: p for p in dr}; src = [O[p["shot"]]["f0"] + round((k - p["f0"]) / max(1, p["f1"] - p["f0"] - 1) * (O[p["shot"]]["f1"] - O[p["shot"]]["f0"] - 1)) for p in pl for k in range(p["f0"], p["f1"])]   # drawn.json = the plan of the frames: another voice can be laid over them, each shot is stretched to its new length
    miss = [k for k in src if not (Path(a.frames) / f"{k:05d}.jpg").exists()]
    if miss: raise SystemExit(f"{len(miss)} frames are missing, first {miss[0]}")
    wav(work / "mix.wav", mix(work, pl, words)); r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(work / "mix.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; j = json.loads(r[r.rindex("{"):]); ln = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", str(work / "mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-af", ln, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out / "bank-story.mp4")], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:1920, 0:1080]; vig = (1 - .30 * np.clip((((xx - 540) / 760) ** 2 + ((yy - 860) / 1250) ** 2) - .25, 0, 1))[..., None].astype(np.float32); g = np.random.default_rng(1); grain = [g.normal(0, 2.6, (1920, 1080, 1)).astype(np.float32) for _ in range(6)]; tiles = []
    for k in range(N):
        im = Image.open(Path(a.frames) / f"{src[k]:05d}.jpg").convert("RGB"); im = im if im.size == (1080, 1920) else im.resize((1080, 1920), Image.LANCZOS); x = np.asarray(im, np.float32) * vig + grain[k % 6]; im = draw(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)), caps, k / FPS); ff.stdin.write(im.tobytes())
        if k % FPS == 0: tiles.append((im.resize((270, 480), Image.LANCZOS), f"{k // FPS} s"))
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg failed")
    sheet(tiles, out / "sheet-1fps.jpg"); (out / "info.json").write_text(json.dumps({"seconds": N / FPS, "shots": len(pl), "words": words["words"], "wpm": words["wpm"], "wpm_speech": words["wpm_speech"], "frames": N}, indent=1))
if __name__ == "__main__": main()
