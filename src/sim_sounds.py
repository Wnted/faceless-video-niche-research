"""Cartoon sounds of the simulated what-if Shorts, made from numbers with the tools of src/sfx.py: no recordings, no samples, nothing to license.
Our own synthesis, CC0 (assets/audio/LICENSES.md). load(name) gives 48 kHz mono, also for the sounds of sfx.py.

python src/sim_sounds.py out/        writes every sound as a wav, to listen to"""
import math, sys
import numpy as np
import sfx
from sfx import SR, _t, band, noise, norm, fade, sweep_sine, modal, stft_sweep


def curve(points, d):
    """A line through (part of the length, value) for every sample."""
    return np.interp(np.linspace(0, 1, int(SR * d)), [p for p, _ in points], [v for _, v in points])


def throat(pitch, formants, d, breath=.03, rough=0.0, seed=1):
    """A voice: a buzz with the pitch curve, shaped by resonances (centre, width, level)."""
    f = curve(pitch, d) * (1 + .012 * np.sin(math.tau * 5.5 * _t(d))) * (1 + rough * band(noise(d, seed), None, 60) * 8); ph = np.cumsum(f) / SR; n = len(ph)
    x = sum(np.sin(math.tau * h * ph) / h ** .8 for h in range(1, 28)) + breath * noise(d, seed + 1) * 6
    X = np.fft.rfft(x); q = np.fft.rfftfreq(n, 1 / SR); g = sum(a / (1 + ((q - c) / w) ** 2) for c, w, a in formants); return np.fft.irfft(X * g, n).astype(np.float32)


def moo(d=.95, high=1.0):
    x = throat([(0, 105 * high), (.15, 150 * high), (.6, 165 * high), (1, 95 * high)], [(300, 110, 1), (640, 130, .7), (2100, 300, .10)], d, .02, .02)
    open_ = throat([(0, 105 * high), (.15, 150 * high), (.6, 165 * high), (1, 95 * high)], [(560, 140, 1), (950, 150, .8), (2500, 300, .15)], d, .02, .02); m = curve([(0, 0), (.25, 1), (.75, 1), (1, .2)], d); return fade(norm((x * (1 - m) + open_ * m) * curve([(0, 0), (.12, 1), (.8, .9), (1, 0)], d)), .01, .05)


def moo_panic(): return moo(.7, 1.75)
def bark():
    one = throat([(0, 480), (.25, 640), (1, 260)], [(850, 260, 1), (1700, 350, .6), (3000, 600, .25)], .15, .10, .10) * curve([(0, 0), (.08, 1), (.5, .7), (1, 0)], .15); return fade(norm(np.concatenate([one, np.zeros(int(.09 * SR)), one * .9])), .002, .02)


def yelp(): return fade(norm(throat([(0, 700), (.3, 1250), (1, 520)], [(1200, 400, 1), (2600, 600, .5)], .34, .05) * curve([(0, 0), (.1, 1), (.6, .8), (1, 0)], .34)), .002, .03)


def cry():
    """A gull."""
    a = lambda f, d: throat([(0, f), (.25, f * 1.5), (1, f * .9)], [(1700, 500, 1), (3300, 700, .7)], d, .06, .05) * curve([(0, 0), (.1, 1), (.7, .8), (1, 0)], d); return fade(norm(np.concatenate([a(800, .26), a(860, .20), a(820, .16) * .8])), .003, .03)


def crowd(d=1.1, up=True):
    """Many voices at once: "whoa"."""
    x = 0; r = np.random.default_rng(3)
    for k in range(22): f = r.uniform(120, 420); x = x + throat([(0, f), (.4, f * (1.35 if up else .8)), (1, f * .8)], [(500, 160, 1), (900, 200, .8), (2600, 500, .2)], d, .05, .02, k) * curve([(0, 0), (r.uniform(.05, .25), 1), (.7, .7), (1, 0)], d)
    return fade(norm(x), .01, .1)


def gasp(): return fade(norm(stft_sweep(noise(.42, 11), np.geomspace(700, 3200, 90), .55) * curve([(0, 0), (.5, 1), (.85, .8), (1, 0)], .42)), .005, .03)
def cowbell(d=.9): return fade(norm(modal([562, 845, 1290, 1980, 2710, 4100], [.30, .26, .16, .10, .07, .04], [1, .9, .45, .3, .25, .15], d) + band(noise(d, 5), 2000, 9000) * np.exp(-_t(d) / .008) * .3), .0005, .1)
def cowbell_away(): return fade(norm(np.concatenate([cowbell(.24), cowbell(.24) * .7, cowbell(.7) * .5])), .0005, .1)
def boing(d=.55): t = _t(d); return fade(norm(np.sin(math.tau * np.cumsum(190 + 120 * t / d + 60 * np.sin(math.tau * 15 * t) * np.exp(-t / .22)) / SR) * np.exp(-t / .17) + .3 * np.sin(math.tau * 2 * np.cumsum(190 + 120 * t / d + 60 * np.sin(math.tau * 15 * t)) / SR) * np.exp(-t / .10)), .002, .05)
def snap(): return fade(norm(band(noise(.12, 8), 900, 11000) * np.exp(-_t(.12) / .010) + sweep_sine(900, 200, .12, 40) * np.exp(-_t(.12) / .02) * .7), .0003, .02)
def crack(): r = np.concatenate([snap() * a for a in (.7, 1.0, .6)]); return fade(norm(r + .8 * band(noise(len(r) / SR, 12), 150, 900)[:len(r)] * np.exp(-_t(len(r) / SR)[:len(r)] / .09)), .0003, .03)
def splat(d=.40): return fade(norm(band(noise(d, 21), 180, 2400) * (np.exp(-_t(d) / .05) + .5 * (np.abs(np.sin(math.tau * 17 * _t(d))) ** 4) * np.exp(-_t(d) / .12)) + sweep_sine(260, 70, d, 16) * np.exp(-_t(d) / .05) * 1.2), .001, .05)
def plop(d=.22): return fade(norm(sweep_sine(150, 520, d, 14) * np.exp(-_t(d) / .06) + band(noise(d, 22), 300, 1500) * np.exp(-_t(d) / .02) * .3), .002, .03)
def slide_up(d=.55): f = np.geomspace(320, 1500, int(SR * d)); return fade(norm(np.sin(math.tau * np.cumsum(f) / SR) + .06 * noise(d, 31)) * curve([(0, 0), (.08, .9), (.85, .8), (1, 0)], d).astype(np.float32), .005, .04)
def slide_down(d=.6): return fade(slide_up(d)[::-1].copy(), .01, .04)
def rocket(d=1.0): return fade(norm(stft_sweep(noise(d, 41), np.geomspace(260, 3800, int(d * SR / 256) + 2), .8) * curve([(0, 0), (.35, .9), (.7, 1), (1, 0)], d) + .25 * slide_up(d)), .01, .08)
def pops(): r = np.random.default_rng(6); x = np.zeros(int(.75 * SR), np.float32); s = snap(); [x.__iadd__(np.pad(s * r.uniform(.4, 1), (k, len(x) - k - len(s)))) for k in (r.uniform(0, .60, 11) * SR).astype(int)]; return fade(norm(x), .001, .03)
def squeak(d=.32): return fade(norm(throat([(0, 900), (.4, 1500), (.7, 1100), (1, 1700)], [(1900, 500, 1), (3600, 700, .6)], d, .03, .12) * curve([(0, 0), (.1, 1), (.9, .8), (1, 0)], d)), .003, .03)
def propeller(d=1.1): t = _t(d); f = np.geomspace(150, 95, len(t)); ph = np.cumsum(f) / SR; return fade(norm(sum(np.sin(math.tau * h * ph) / h for h in range(1, 12)) * (.7 + .3 * np.sin(math.tau * ph / 2)) * np.exp(-((t - d * .45) / (d * .26)) ** 2) + .15 * band(noise(d, 51), 200, 3000) * np.exp(-((t - d * .45) / (d * .26)) ** 2)), .02, .08)
def gust(d=.8): return fade(norm(stft_sweep(noise(d, 61), 500 + 700 * np.sin(np.linspace(0, math.pi, int(d * SR / 256) + 2)), .7) * curve([(0, 0), (.4, 1), (1, 0)], d)), .02, .1)
def boom(d=1.3): return fade(norm(np.tanh(2.2 * (sweep_sine(95, 28, d, 5, ((1, 1), (2, .3))) * np.exp(-_t(d) / .42) + band(noise(d, 71), 60, 1600) * np.exp(-_t(d) / .16) * .8))), .0005, .2)
def scratch(d=.34): return fade(norm(stft_sweep(noise(d, 81), np.concatenate([np.geomspace(700, 4200, 34), np.geomspace(4200, 500, 40)]), .35) * curve([(0, .3), (.45, 1), (.55, .3), (.7, 1), (1, 0)], d)), .002, .03)
def step(): return fade(norm(band(noise(.10, 91), 120, 1500) * np.exp(-_t(.10) / .015) + sweep_sine(170, 80, .10, 30) * np.exp(-_t(.10) / .025)), .0005, .02)
def steps(): x = np.zeros(int(.95 * SR), np.float32); s = step(); [x.__iadd__(np.pad(s * a, (int(k * SR), len(x) - int(k * SR) - len(s)))) for k, a in ((0, 1), (.21, .8), (.42, 1), (.63, .8), (.84, 1))]; return fade(norm(x), .001, .02)
def spring(): d = .7; t = _t(d); return fade(norm(np.sin(math.tau * np.cumsum(260 + 180 * np.sin(math.tau * 21 * t)) / SR) * np.exp(-t / .22)), .002, .06)
def ding(): return fade(norm(sfx.bell(1320, .9)), .0005, .1)
def fanfare(): n = lambda f, d: sfx._saw_note(f, d, 2600, .5, 6) * curve([(0, 0), (.06, 1), (.7, .7), (1, 0)], d); return fade(norm(np.concatenate([n(523, .10), n(659, .10), n(784, .10), n(1047, .42)])), .003, .06)
def sad(): n = lambda f, d: throat([(0, f), (.7, f), (1, f * .94)], [(600, 200, 1), (1300, 260, .7)], d, .01) * curve([(0, 0), (.1, 1), (.8, .8), (1, 0)], d); return fade(norm(np.concatenate([n(311, .20), n(294, .20), n(262, .42)])), .003, .06)
def splash(d=.7): return fade(norm(band(noise(d, 95), 400, 7000) * curve([(0, 0), (.04, 1), (.3, .45), (1, 0)], d) + sweep_sine(300, 90, d, 9) * np.exp(-_t(d) / .06) * .6), .001, .1)


SOUNDS = {k: v for k, v in list(globals().items()) if callable(v) and getattr(v, "__module__", "") == __name__ and k not in ("curve", "throat")}
_done = {}
def load(name):
    if name in _done: return _done[name]
    if name in SOUNDS: x = SOUNDS[name]()
    elif name in sfx.SFX: x = sfx.load(name)
    else: raise KeyError(f"no sound called {name}")
    _done[name] = np.asarray(x, np.float32); return _done[name]


if __name__ == "__main__":
    import pathlib
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for k in SOUNDS: sfx.write(out / f"{k}.wav", load(k)); print(k, round(len(load(k)) / SR, 2), "s")
