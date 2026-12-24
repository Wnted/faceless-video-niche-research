"""Sound effects and the quiet plucked bed of the absurd 3D stories. All of it is synthesised here with numpy: no samples, no recordings.
Our own work, released CC0 1.0 (listed in assets/audio/LICENSES.md). load(name) -> mono float32 at 48 kHz, peak 0.89; the effects of
src/sfx.py (whoosh, pop1..4, impact, stamp, tick, riser, correct) can be used by name too.
  python src/absurd_sfx.py out/   writes every effect as a wav, to listen to"""
import math, sys
from pathlib import Path
import numpy as np
import sfx
from sfx import SR, adsr, band, modal, norm, sweep_sine

rng = lambda k: np.random.default_rng(k)
def t_(d): return np.arange(int(SR * d)) / SR
def noise(d, k=1): return rng(k).normal(0, 1, int(SR * d)).astype(np.float32)
def at(parts, d):
    out = np.zeros(int(SR * d), np.float32)
    for s, x in parts: i = int(s * SR); e = min(len(out), i + len(x)); out[i:e] += x[:e - i]
    return out
def glide(f, d, harm=((1, 1.0),)):
    """f = pitch per sample (function of 0..1)."""
    x = np.linspace(0, 1, int(SR * d)); ph = 2 * np.pi * np.cumsum(np.vectorize(f)(x)) / SR; return sum(a * np.sin(h * ph) for h, a in harm).astype(np.float32)


def boing(): d = .7; t = t_(d); return glide(lambda x: 150 + 130 * x + 55 * math.sin(2 * math.pi * 11 * x) * (1 - x), d, ((1, 1), (2, .5), (3, .25))) * np.exp(-t * 5)
def rise(): d = .9; return glide(lambda x: 280 + 720 * x ** 1.4 + 12 * math.sin(40 * x), d, ((1, 1), (2, .15))) * np.clip(np.minimum(t_(d) / .06, (d - t_(d)) / .15), 0, 1)
def fall(): d = .9; return glide(lambda x: 1250 - 900 * x + 14 * math.sin(50 * x), d, ((1, 1), (2, .15))) * np.clip(np.minimum(t_(d) / .05, (d - t_(d)) / .10), 0, 1)
def thud(): d = .5; t = t_(d); return sweep_sine(130, 42, d, 14) * np.exp(-t * 9) + .5 * band(noise(d, 2), 60, 900) * np.exp(-t * 26)
def switch(): return at([(0, modal((2100, 3400, 5200), (.012, .009, .006), (1, .7, .4), .08)), (.055, .8 * modal((1300, 2500, 4100), (.018, .010, .006), (1, .6, .4), .08))], .16)
def register(): b = lambda f, k: modal((f, f * 2.76, f * 5.4), (.5, .25, .12), (1, .45, .2), .8, rng(k)); return at([(0, .5 * band(noise(.08, 3), 800, 5000) * np.exp(-t_(.08) * 40)), (.10, b(2093, 1)), (.20, b(2637, 2))], 1.0)
def bell(): return modal((1568, 1568 * 2.0, 1568 * 3.01, 1568 * 4.2), (.75, .45, .22, .12), (1, .5, .3, .15), 1.3)
def _voice(f, d, f1, f2, k=1, breath=.05):
    """A buzz with two formants: the base of all animals here."""
    x = glide(f, d, tuple((h, 1 / h) for h in range(1, 16))); return band(x, f1 * .75, f1 * 1.3) + .7 * band(x, f2 * .8, f2 * 1.25) + breath * band(noise(d, k), 900, 5000)
def cluck():
    one = lambda p, d, k: _voice(lambda x: p * (1 + .35 * math.sin(math.pi * min(1, x * 1.6))), d, 900, 2100, k) * adsr(int(SR * d), .006, d * .6, 0, .02)
    return at([(0, one(330, .09, 1)), (.16, one(320, .08, 2)), (.30, one(345, .08, 3)), (.44, 1.5 * one(420, .26, 4))], .75)
def squawk(): d = .5; return _voice(lambda x: 520 + 420 * math.sin(math.pi * x) + 30 * math.sin(90 * x), d, 1300, 2700, 5, .12) * np.clip(np.minimum(t_(d) / .02, (d - t_(d)) / .12), 0, 1)
def rooster():
    s = lambda f0, f1, d, k: _voice(lambda x: f0 + (f1 - f0) * math.sin(math.pi * .5 * min(1, x * 2)), d, 1100, 2400, k) * np.clip(np.minimum(t_(d) / .02, (d - t_(d)) / .06), 0, 1)
    return at([(0, s(480, 620, .16, 1)), (.20, s(600, 760, .14, 2)), (.38, s(640, 900, .20, 3)), (.60, s(900, 640, .62, 4))], 1.25)
def meow(): d = .7; return _voice(lambda x: 420 + 330 * math.sin(math.pi * x ** .7), d, 950, 1900, 6, .03) * np.clip(np.minimum(t_(d) / .07, (d - t_(d)) / .2), 0, 1)
def bark(): o = lambda k: _voice(lambda x: 330 - 170 * x, .14, 620, 1350, k, .25) * adsr(int(SR * .14), .004, .10, 0, .02); return at([(0, o(1)), (.26, o(2))], .42)
def quack(): o = lambda k: _voice(lambda x: 270 - 70 * x, .15, 1050, 2300, k, .10) * adsr(int(SR * .15), .006, .11, 0, .02); return at([(0, o(1)), (.19, .8 * o(2))], .38)
def drill(): d = 1.1; t = t_(d); return (glide(lambda x: 1500 + 500 * min(1, x * 6) + 60 * math.sin(70 * x), d, ((1, .5), (2, .35), (3, .25))) * (.8 + .2 * np.sin(2 * np.pi * 45 * t)) + .25 * band(noise(d, 12), 2500, 7000)) * np.clip(np.minimum(t / .08, (d - t) / .15), 0, 1)
def horn(): o = lambda: glide(lambda x: 392, .16, ((1, 1), (2, .6), (3, .5), (4, .3), (5, .2))) * np.clip(np.minimum(t_(.16) / .01, (.16 - t_(.16)) / .03), 0, 1); return at([(0, o()), (.22, o())], .42)
def moo(): d = 1.1; return _voice(lambda x: 118 + 34 * math.sin(math.pi * x ** .8), d, 330, 780, 7, .02) * np.clip(np.minimum(t_(d) / .12, (d - t_(d)) / .3), 0, 1)
def splash(): d = .8; t = t_(d); x = band(noise(d, 4), 300, 6000) * np.exp(-t * 6); return x + at([(.08 + .07 * k, .5 * glide(lambda y, k=k: 420 + 90 * k + 700 * y, .06) * adsr(int(SR * .06), .004, .05, 0, .01)) for k in range(7)], d)
def slurp(): d = .55; return band(noise(d, 5), 700, 4200) * (.5 + .5 * np.sin(2 * np.pi * 27 * t_(d))) * np.clip(np.minimum(t_(d) / .2, (d - t_(d)) / .05), 0, 1)
def bubbles(): return at([(.03 + .11 * k + .02 * (k % 3), glide(lambda y, k=k: 300 + 60 * (k * 5 % 4) + 500 * y, .07) * adsr(int(SR * .07), .005, .06, 0, .01)) for k in range(9)], 1.1)
def creak(): d = .7; t = t_(d); return band(np.sign(np.sin(2 * np.pi * np.cumsum(38 + 26 * np.sin(t * 5)) / SR)) * (.4 + .6 * rng(6).random(len(t))), 500, 2600) * np.clip(np.minimum(t / .05, (d - t) / .2), 0, 1)
def powerdown(): d = 1.0; return glide(lambda x: 330 * (1 - x) ** 1.6 + 35, d, ((1, 1), (2, .5), (3, .33), (4, .2))) * np.clip((d - t_(d)) / .3, 0, 1)
def typing(): r = rng(8); return at([(.02 + .085 * k + r.uniform(0, .03), r.uniform(.6, 1) * modal((1500 + r.uniform(-200, 300), 3100, 4700), (.010, .007, .005), (1, .6, .4), .05)) for k in range(11)], 1.1)
def snore(): d = 1.1; t = t_(d); return band(noise(d, 9), 90, 700) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 31 * t))) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
def coins(): r = rng(10); return at([(.09 * k + r.uniform(0, .02), .8 * modal((3100 + 260 * k, 5200 + 300 * k, 7900), (.16, .10, .05), (1, .6, .3), .4)) for k in range(5)], .9)
def steps(): return at([(.17 * k, .7 * thud()[:int(.12 * SR)] * adsr(int(.12 * SR), .003, .09, 0, .02)) for k in range(7)], 1.3)
def shiver(): r = rng(11); return at([(.055 * k, modal((1900, 2700, 4300), (.012, .009, .006), (1, .6, .3), .04)) for k in range(13)], .8)
def whip(): d = .20; x = np.linspace(0, 1, int(SR * d)); return band(noise(d, 14), 500, 9000) * np.sin(np.pi * x ** 1.8) ** 2 + .4 * band(noise(d, 15), 150, 900) * np.sin(np.pi * x) ** 2
def slam(): d = .9; t = t_(d); return 1.2 * sweep_sine(115, 32, d, 9) * np.exp(-t * 5) + .9 * band(noise(d, 16), 80, 2600) * np.exp(-t * 20) + .25 * band(noise(d, 17), 1500, 7000) * np.exp(-t * 45)
def splat(): d = .5; t = t_(d); return band(noise(d, 18), 200, 3200) * np.exp(-t * 16) + .8 * glide(lambda x: 420 - 330 * x ** .5, d) * np.exp(-t * 11) + .3 * band(noise(d, 19), 900, 3000) * (np.sin(2 * np.pi * 21 * t) > .3) * np.exp(-t * 7)
def zip_up(): d = .26; return glide(lambda x: 320 + 1500 * x ** 1.6, d, ((1, 1), (2, .3))) * np.clip(np.minimum(t_(d) / .01, (d - t_(d)) / .05), 0, 1)
def squeak(): d = .22; return glide(lambda x: 900 + 650 * math.sin(math.pi * x), d, ((1, 1), (2, .5), (3, .25))) * np.clip(np.minimum(t_(d) / .01, (d - t_(d)) / .06), 0, 1)
def tapestop(): d = .38; return glide(lambda x: 520 * (1 - x) ** 1.7 + 25, d, ((1, 1), (2, .6), (3, .5), (4, .3), (5, .25))) * np.clip((d - t_(d)) / .05, 0, 1)
def quack_horn():
    """Two sad notes for a joke that ends badly."""
    n = lambda f, d: band(glide(lambda x: f * (1 - .06 * x) + 5 * math.sin(34 * x * d), d, tuple((h, 1 / h) for h in range(1, 12))), 180, 1500) * np.clip(np.minimum(t_(d) / .03, (d - t_(d)) / .12), 0, 1)
    return at([(0, n(233, .30)), (.36, n(174, .85))], 1.3)


NAMES = ("boing", "rise", "fall", "thud", "switch", "register", "bell", "cluck", "squawk", "rooster", "meow", "bark", "moo", "quack", "drill", "horn", "splash", "slurp", "bubbles", "creak", "powerdown", "typing", "snore", "coins", "steps", "shiver", "whip", "slam", "splat", "zip_up", "squeak", "tapestop", "quack_horn")
_c = {}
def load(name):
    if name not in _c: _c[name] = norm(globals()[name]()) if name in NAMES else sfx.load(name)
    return _c[name]


def bed(seconds, seed=0, bpm=100):
    """A dry plucked tune with a lot of air, for under a voice that takes nonsense seriously."""
    r = rng(seed); beat = 60 / bpm; root = 98 * 2 ** (int(r.integers(0, 5)) / 12); out = np.zeros(int(SR * (seconds + 2)), np.float32); prog = [0, 0, 5, 7, 0, 3, 7, 0]
    def pluck(f, d=.45): return modal((f, 2 * f, 3 * f, 4.02 * f), (d * .55, d * .3, d * .16, d * .08), (1, .55, .28, .12), d, r) * np.minimum(1, t_(d) / .004)
    k = 0
    while k * beat < seconds:
        p = prog[(k // 4) % len(prog)]; step = k % 4
        for off, semi, vol in {0: ((0, 0, 1.0),), 1: ((0, 12, .45), (.5, 15, .35)), 2: ((0, 7, .8),), 3: ((0, 12, .45), (.5, 19 if (k // 4) % 2 else 10, .35))}[step]:
            x = vol * pluck(root * 2 ** ((p + semi) / 12)); i = int((k + off) * beat * SR); out[i:i + len(x)] += x[:max(0, len(out) - i)]
        k += 1
    return norm(out[:int(SR * seconds)], -3)


if __name__ == "__main__":
    import wave
    o = Path(sys.argv[1] if sys.argv[1:] else "out"); o.mkdir(parents=True, exist_ok=True)
    for n in NAMES + ("bed",):
        x = bed(12) if n == "bed" else load(n); w = wave.open(str(o / f"{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32000).astype("<i2").tobytes()); w.close(); print(n, f"{len(x) / SR:.2f} s, peak {np.abs(x).max():.2f}")
