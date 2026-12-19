"""Synthesised sound effects + music beds for the quiz Shorts (numpy only, no samples, no licences to track).

python src/sfx.py   -> (re)writes assets/audio/*.wav (the SFX are committed; music beds are rendered at runtime)
Everything here is our own synthesis, released CC0 (see assets/audio/LICENSES.md).
Design: every sound is layered (transient + body + air), enveloped and band-shaped in the FFT domain,
so nothing is a bare sine. All files are mono 48 kHz, peak-normalised to -1 dBFS; render.py sets the mix levels.
"""
import math, wave
from pathlib import Path
import numpy as np

SR = 48000
ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "assets" / "audio"


# ---------------- helpers ----------------
def _t(dur): return np.arange(int(SR * dur)) / SR


def band(x, lo=None, hi=None, slope=0.15):
    """Zero-phase band-shape in the FFT domain with soft (raised-cosine, `slope` octaves) edges."""
    n = len(x); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); g = np.ones_like(f)
    lf = np.log2(np.maximum(f, 1.0))
    if lo:
        a = np.clip((lf - math.log2(lo)) / slope + 0.5, 0, 1); g *= 0.5 - 0.5 * np.cos(math.pi * a)
    if hi:
        a = np.clip((math.log2(hi) - lf) / slope + 0.5, 0, 1); g *= 0.5 - 0.5 * np.cos(math.pi * a)
    return np.fft.irfft(X * g, n).astype(np.float32)


def adsr(n, a=0.005, d=0.1, s=0.0, r=0.05, hold=0.0):
    t = np.arange(n) / SR; e = np.zeros(n, np.float32)
    e = np.where(t < a, t / max(a, 1e-6), 1.0)
    dec = np.clip((t - a) / max(d, 1e-6), 0, None)
    e = np.where(t >= a, s + (1 - s) * np.exp(-dec * 4), e)
    rel_start = a + d + hold
    e = np.where(t > rel_start, e * np.exp(-(t - rel_start) / max(r, 1e-6) * 3), e)
    return e.astype(np.float32)


def sweep_sine(f0, f1, dur, curve=6.0, phase_harm=((1, 1.0),)):
    """Sine (plus harmonics) whose pitch glides exponentially f0 -> f1."""
    t = _t(dur); k = 1 - np.exp(-t * curve)
    f = f0 + (f1 - f0) * k
    ph = 2 * math.pi * np.cumsum(f) / SR
    return sum(a * np.sin(h * ph) for h, a in phase_harm).astype(np.float32)


def modal(freqs, decays, amps, dur, rng=None):
    """Struck object: sum of exponentially decaying partials with a slight random phase."""
    t = _t(dur); rng = rng or np.random.default_rng(0)
    return sum(a * np.exp(-t / d) * np.sin(2 * math.pi * f * t + rng.uniform(0, 6.28))
               for f, d, a in zip(freqs, decays, amps)).astype(np.float32)


def norm(x, peak_db=-1.0):
    x = np.asarray(x, np.float32); m = np.abs(x).max() or 1
    return x / m * 10 ** (peak_db / 20)


def fade(x, fin=0.002, fout=0.01):
    x = x.copy(); a, b = int(SR * fin), int(SR * fout)
    if a: x[:a] *= np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b)
    return x


def noise(dur, seed=0): return np.random.default_rng(seed).standard_normal(int(SR * dur)).astype(np.float32)


def stft_sweep(x, centers, width_oct=0.8):
    """Time-varying band-pass: centers = array of centre freqs, one per output frame (hop 256)."""
    hop, win = 256, 1024; w = np.hanning(win).astype(np.float32)
    n = len(x); out = np.zeros(n + win, np.float32); norm_ = np.zeros(n + win, np.float32)
    f = np.fft.rfftfreq(win, 1 / SR); lf = np.log2(np.maximum(f, 1))
    xp = np.concatenate([x, np.zeros(win, np.float32)])
    for k, s in enumerate(range(0, n, hop)):
        c = centers[min(k, len(centers) - 1)]
        g = np.exp(-0.5 * ((lf - math.log2(c)) / width_oct) ** 2)
        seg = np.fft.irfft(np.fft.rfft(xp[s:s + win] * w) * g, win) * w
        out[s:s + win] += seg; norm_[s:s + win] += w * w
    return (out / np.maximum(norm_, 1e-3))[:n]


# ---------------- sound effects ----------------
def impact():
    """Opening hit: pitch-dropping sub boom + punchy body + noise crack + airy tail."""
    d = 1.4; n = int(SR * d)
    sub = sweep_sine(120, 38, d, 7, ((1, 1.0), (2, 0.18))) * np.exp(-_t(d) / 0.45)
    body = band(noise(d, 1), 150, 1800) * np.exp(-_t(d) / 0.06) * 0.9
    crack = band(noise(d, 2), 2500, 12000) * np.exp(-_t(d) / 0.025) * 0.8
    air = band(noise(d, 3), 4000, 16000) * np.exp(-_t(d) / 0.35) * 0.12
    x = sub * 1.0 + body + crack + air
    x = np.tanh(x * 1.6)  # glue + loudness
    return fade(norm(x), 0.0005, 0.2)


def whoosh():
    """Swish: noise through a band-pass that sweeps up then down, with a swelling envelope."""
    d = 0.42; n = int(SR * d); frames = n // 256 + 2
    p = np.linspace(0, 1, frames)
    centers = 400 * (9 ** np.sin(np.pi * p) ** 1.5)  # 400 Hz -> 3.6 kHz -> 400 Hz
    x = stft_sweep(noise(d, 4), centers, 0.7)
    env = np.sin(np.pi * np.clip(np.linspace(0, 1, n) ** 0.8, 0, 1)) ** 2
    x = x * env + band(noise(d, 5), 6000, 14000) * env * 0.08
    return fade(norm(x), 0.003, 0.03)


def pop(semi=0):
    """Bubbly UI pop: fast upward glide with a 2nd/3rd harmonic, a click transient and a short airy tail."""
    d = 0.16; base = 520 * 2 ** (semi / 12)
    tone_ = sweep_sine(base * 0.55, base, d, 70, ((1, 1.0), (2, 0.35), (3, 0.12))) * adsr(int(SR * d), 0.002, 0.05, 0, 0.03)
    click = band(noise(d, 6 + semi), 2000, 9000) * np.exp(-_t(d) / 0.004) * 0.6
    air = band(noise(d, 7 + semi), 5000, 14000) * np.exp(-_t(d) / 0.03) * 0.05
    return fade(norm(tone_ + click + air), 0.0005, 0.02)


def tick(hi=False):
    """Wood-block tick: noise strike exciting inharmonic modes + a high click."""
    d = 0.09; f0 = 2100 if hi else 1500
    m = modal([f0, f0 * 1.58, f0 * 2.43, f0 * 3.71], [0.018, 0.012, 0.007, 0.004], [1, 0.55, 0.3, 0.15], d)
    strike = band(noise(d, 8 + hi), 1500, 10000) * np.exp(-_t(d) / 0.0025)
    body = band(noise(d, 10), 300, 900) * np.exp(-_t(d) / 0.01) * 0.3
    return fade(norm(m + strike * 0.7 + body), 0.0003, 0.01)


def bell(f, d=1.4, seed=0, bright=1.0):
    ratios, decs, amps = [1, 2.0, 2.76, 4.07, 5.4, 6.8], [0.9, 0.5, 0.35, 0.2, 0.12, 0.08], [1, 0.45, 0.35, 0.2 * bright, 0.12 * bright, 0.06 * bright]
    x = modal([f * r for r in ratios], [d * k for k in decs], amps, d, np.random.default_rng(seed))
    x += band(noise(d, seed + 20), 3000, 12000) * np.exp(-_t(d) / 0.006) * 0.25  # mallet hit
    return x


def correct():
    """Reveal 'ding': two-note bell arpeggio (major sixth up) + shimmer + soft low thump."""
    d = 1.6; n = int(SR * d); x = np.zeros(n, np.float32)
    for k, (f, at, g) in enumerate(((1318.5, 0.0, 0.9), (1975.5, 0.075, 1.0), (2637.0, 0.15, 0.45))):
        b = bell(f, d - at, 30 + k); s = int(at * SR); x[s:s + len(b)] += g * b[: n - s]
    shimmer = band(noise(d, 40), 6000, 15000) * np.exp(-_t(d) / 0.4) * adsr(n, 0.05, 0.3, 0.4, 0.3) * 0.05
    thump = sweep_sine(160, 60, d, 20) * np.exp(-_t(d) / 0.08) * 0.5
    return fade(norm(x + shimmer + thump), 0.0005, 0.3)


def stamp():
    """Check-mark stamp: short punchy thud + paper slap."""
    d = 0.25
    th = sweep_sine(200, 70, d, 25, ((1, 1), (2, 0.2))) * np.exp(-_t(d) / 0.05)
    slap = band(noise(d, 50), 800, 6000) * np.exp(-_t(d) / 0.012) * 0.7
    return fade(norm(np.tanh(1.5 * (th + slap))), 0.0003, 0.05)


def heartbeat():
    """Lub-dub: two soft kick-like thumps through a low-pass, for the genius countdown."""
    d = 0.7; n = int(SR * d); x = np.zeros(n, np.float32)
    for at, g in ((0.0, 1.0), (0.2, 0.7)):
        k = sweep_sine(85, 42, 0.35, 18, ((1, 1), (2, 0.15))) * np.exp(-_t(0.35) / 0.09) * g
        k += band(noise(0.35, int(at * 10) + 60), 60, 400) * np.exp(-_t(0.35) / 0.03) * 0.3 * g
        s = int(at * SR); x[s:s + len(k)] += k[: n - s]
    return fade(norm(band(x, None, 900)), 0.001, 0.05)


def riser(d=0.6):
    """Short upward noise riser (reveal anticipation)."""
    n = int(SR * d); frames = n // 256 + 2
    centers = 300 * (25 ** np.linspace(0, 1, frames) ** 2)
    x = stft_sweep(noise(d, 70), centers, 0.6) * np.linspace(0, 1, n) ** 2
    return fade(norm(x), 0.01, 0.01)


SFX = {"impact": impact, "whoosh": whoosh, "pop1": lambda: pop(0), "pop2": lambda: pop(3), "pop3": lambda: pop(5),
       "pop4": lambda: pop(7), "tick": tick, "tick_hi": lambda: tick(True), "correct": correct, "stamp": stamp,
       "heartbeat": heartbeat, "riser": riser}


# ---------------- music beds (rendered at runtime, deterministic) ----------------
NOTE = lambda midi: 440.0 * 2 ** ((midi - 69) / 12)
TRACKS = {  # name: bpm, key root (midi), progression (semitones from root, minor-ish), brightness
    "focus": dict(bpm=118, root=57, prog=[[0, 3, 7], [-4, 0, 3], [-9, -5, -2], [-2, 2, 5]], bright=0.8),   # Am F C G
    "bounce": dict(bpm=124, root=60, prog=[[0, 4, 7], [-3, 0, 4], [5, 9, 12], [7, 11, 14]], bright=1.0),  # C Am F G
    "drift": dict(bpm=112, root=62, prog=[[0, 3, 7], [-2, 2, 5], [-4, 0, 3], [-5, -2, 2]], bright=0.7),  # Dm C Bb A-ish
}


def _saw_note(f, d, cutoff, amp=1.0, detune=0.0):
    """Band-limited 'filtered' saw: harmonics up to `cutoff` with a soft roll-off (no aliasing, no filter pass)."""
    t = _t(d); x = np.zeros_like(t, dtype=np.float32)
    for dt_ in ((0.0,) if not detune else (-detune, detune)):
        ff = f * 2 ** (dt_ / 1200)
        for h in range(1, int(min(cutoff, SR / 2.2) // ff) + 1):
            x += (np.sin(2 * math.pi * ff * h * t + h) / h * (1 / (1 + (ff * h / cutoff) ** 2))).astype(np.float32)
    return x * amp


def music(name, dur, seed=0):
    """Soft rhythmic bed: kick on 1/3, clap on 2/4, off-beat hats, plucky bass, warm pad, quiet arp. Loops cleanly."""
    tr = TRACKS[name]; beat = 60 / tr["bpm"]; bar = 4 * beat
    loop_len = int(round(SR * bar * 4)); x = np.zeros(loop_len, np.float32)
    def put(sig, at):
        s = int(at * SR) % loop_len; e = min(loop_len, s + len(sig)); x[s:e] += sig[: e - s]
        if s + len(sig) > loop_len: x[: s + len(sig) - loop_len] += sig[loop_len - s:]
    kick = sweep_sine(110, 45, 0.3, 30, ((1, 1), (2, 0.1))) * np.exp(-_t(0.3) / 0.11)
    kick += band(noise(0.3, 90), 1000, 5000) * np.exp(-_t(0.3) / 0.003) * 0.3
    clap = sum(band(noise(0.25, 91 + k), 900, 6000) * np.exp(-np.clip(_t(0.25) - k * 0.009, 0, None) / 0.05)
               * (_t(0.25) >= k * 0.009) for k in range(3)) * 0.45
    hat = band(noise(0.06, 95), 7000, 15000) * np.exp(-_t(0.06) / 0.012) * 0.35
    for b in range(16):
        at = b * beat
        if b % 2 == 0: put(kick * 0.9, at)
        if b % 2 == 1: put(clap * 0.8, at)
        put(hat * (0.6 + 0.2 * (b % 2)), at + beat / 2)
        put(hat * 0.25, at + beat / 4 * 3)
    for c, chord in enumerate(tr["prog"]):
        at = c * bar; r = tr["root"]
        pad = sum(_saw_note(NOTE(r + n_), bar, 1400 * tr["bright"], 0.12, 8) for n_ in chord)
        pad *= adsr(len(pad), 0.35, 0.8, 0.7, 0.3, bar - 1.4)
        put(pad, at)
        for e in range(8):  # bass eighth notes
            bn = _saw_note(NOTE(r - 12 + chord[0]), beat / 2 * 0.9, 600, 0.45) * adsr(int(SR * beat / 2 * 0.9), 0.004, 0.12, 0.3, 0.04)
            put(bn * (1.0 if e % 2 == 0 else 0.7), at + e * beat / 2)
        for s16 in range(16):  # quiet arp, chord tones up an octave
            if s16 % 4 == 3: continue
            nt = chord[s16 % len(chord)] + 12
            pl = _saw_note(NOTE(r + nt), beat / 4, 3000 * tr["bright"], 0.07) * adsr(int(SR * beat / 4), 0.002, 0.06, 0, 0.02)
            put(pl, at + s16 * beat / 4)
    x = band(x, 35, 14000)
    x = np.tanh(x / (np.abs(x).max() or 1) * 1.3)
    reps = int(math.ceil(dur * SR / loop_len)) + 1
    out = np.tile(x, reps)[: int(dur * SR)]
    return norm(out, -1.0)


def write(path, x, sr=SR):
    x = np.clip(np.asarray(x, np.float32), -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype(np.int16).tobytes())


_cache = {}
def load(name):
    """One SFX as float32 48 kHz mono; synthesised (and cached to assets/audio) when the wav is missing."""
    if name not in _cache:
        p = AUDIO / f"{name}.wav"
        if p.exists():
            with wave.open(str(p)) as w:
                _cache[name] = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
        else:
            _cache[name] = SFX[name]()
    return _cache[name]


if __name__ == "__main__":
    AUDIO.mkdir(parents=True, exist_ok=True)
    for k, f in SFX.items():
        write(AUDIO / f"{k}.wav", f()); print("wrote", k)
