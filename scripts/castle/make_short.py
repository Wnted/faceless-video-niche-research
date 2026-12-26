"""The short version of the castle voice: python3 scripts/castle/make_short.py
Two recordings by the same machine voice: assets/castle/voice.flac + words.json (the long story) and assets/castle/lines_short.flac + words_lines_short.json (five lines spoken for the short one:
STORY=scripts/castle/lines_short.json python src/bank_voice.py work/ ; all short lines are read there, so that the loudness fits, but only the new ones are taken). Writes assets/castle/short_c.flac and words_short_c.json.
"c" follows "b" (29.6 s, cut from the long story only): the rule is real, the clock starts at the finish, and he has to knock it down are now spoken. Pictures: docs/castle-short.md.
Same form as words.json; "from" in each line says which line it is, "new 6" = line 6 of the new recording. Then it measures every join and stops if one is bad.
TRUTH: never add a splice that makes the farmer obey the first deadline. "Years later" is spoken before he knocks it down."""
import json, subprocess
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; SR = 48000; FADE = .008; QUIET = 10 ** (-60 / 20)
# (line counted from 1: a number = words.json, "new n" = words_lines_short.json; number of its words that are used or None for all; pause after it in seconds). The .17 after line 2 is the original: the finished pictures 1-4 end at 5.91.
CUT = [(1, None, .24), (2, None, .17), ("new 3", None, .20), (7, None, .25), (9, None, .24), ("new 6", None, .22), ("new 7", None, .20), ("new 8", None, .23), (11, 9, .30), ("new 10", None, .34), (17, None, .52), (18, None, None)]
db = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)

def load(p):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)

def edges(v, lines, k, n):
    """Where line k is cut. Whole line: in the digital silence on both sides, so not one sample of speech is lost. Part of a line: the quietest 10 ms before the next word."""
    w = lines[k]["words"]; a, b = w[0][1], w[-1][2]; lo = lines[k - 1]["words"][-1][2] if k else 0.; hi = lines[k + 1]["words"][0][1] if k + 1 < len(lines) else len(v) / SR
    mid = lambda x, y: (x + y) / 2
    s0 = int(mid(lo, a) * SR) if k else 0; s1 = int(mid(b, hi) * SR)
    loud = np.nonzero(np.abs(v[s0:s1]) > 1e-5)[0]; s0, e = s0 + max(0, loud[0] - int(FADE * SR)) if k else 0, s0 + loud[-1] + int(FADE * SR)
    if n is None: return s0, e, b
    t = w[n - 1][2]; h = int(.005 * SR); c = np.arange(int((t - .30) * SR), int((t + .05) * SR), 48); e = int(c[np.argmin([db(v[i - h:i + h]) for i in c])])
    return s0, e, e / SR

def build(src, cut, name):
    out, lines, t, rep = np.zeros(int(60 * SR)), [], 0., []
    for k, n, pause in cut:
        v, W = src[isinstance(k, str)]; no = int(str(k).split()[-1]); L = W["lines"][no - 1]; s, e, end = edges(v, W["lines"], no - 1, n); seg = v[s:e].copy(); f = int(FADE * SR); ramp = np.linspace(0, 1, f)
        if no > 1: seg[:f] *= ramp
        seg[-f:] *= ramp[::-1]
        words = L["words"][:n]; first = words[0][1]; d = t - first; at = round((s / SR + d) * SR); assert at >= 0 and np.abs(out[at:at + len(seg)]).max() == 0, (name, k, "overlap")
        out[at:at + len(seg)] = seg
        ws = [[w, round(a + d, 3), round(min(b, end) + d, 3)] for w, a, b in words]
        lines.append({"text": " ".join(w for w, *_ in ws), "a": ws[0][1], "b": ws[-1][2], "words": ws, "from": k})
        # last 10 ms before the end fade: how loud is what we cut off there; steps = biggest jump between two samples at the cut, before the fade
        rep.append((k, at / SR, (at + len(seg)) / SR, db(v[max(0, s):s + f]) if no > 1 else -99, db(v[e - f:e]), db(v[s:e]), max(abs(v[s]) if no > 1 else 0, abs(v[e]) if e < len(v) else 0)))
        t = ws[-1][2] + (pause if pause is not None else W["total"] - W["lines"][-1]["b"])
    out = out[:round(t * SR)]; nw = sum(len(l["words"]) for l in lines); talk = sum(l["b"] - l["a"] for l in lines)
    js = {"total": round(len(out) / SR, 3), "lines": lines, "words": nw, "wpm": round(nw / t * 60, 1), "wpm_speech": round(nw / talk * 60, 1)}
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "flac", "-sample_fmt", "s16", str(ROOT / f"assets/castle/{name}.flac")], input=out.tobytes(), check=True)
    (ROOT / f"scripts/castle/words_{name}.json").write_text(json.dumps(js, indent=0, ensure_ascii=False) + "\n")
    return rep, js

def check(name, rep, js):
    """Measured on the written file, not on what was in memory."""
    x = load(ROOT / f"assets/castle/{name}.flac"); print(f"\n{name}: {len(x) / SR:.3f} s, {js['words']} words, peak {np.abs(x).max():.3f}"); assert abs(len(x) / SR - js["total"]) < .002
    lv = [r[5] for r in rep]
    for i, r in enumerate(rep):
        s, e = int(r[1] * SR), int(r[2] * SR); nxt = int(rep[i + 1][1] * SR) if i + 1 < len(rep) else len(x); gap = x[e + 2:nxt - 2]
        step = max(np.abs(np.diff(x[max(0, p - 480):p + 480])).max() for p in (s, e)) if i else 0
        print(f"  line {r[0]!s:>6} {r[1]:6.3f}-{r[2]:6.3f}  level {r[5]:6.1f} dB ({'' if i == 0 else f'{r[5] - lv[i - 1]:+.1f} to the one before'})  cut-off sound: start {r[3]:6.1f} end {r[4]:6.1f} dB  sample at cut {r[6]:.4f}  biggest step at cut {step:.4f}  silence after {len(gap) / SR:.3f} s")
        assert r[3] < -50 and r[4] < -50, "a word is clipped"; assert r[6] < .01, "click at the cut"; assert not i or abs(r[5] - lv[i - 1]) < 2, "level jump"; assert not len(gap) or np.abs(gap).max() < 1e-4, "noise in the pause"

if __name__ == "__main__":
    src = [(load(ROOT / f"assets/castle/{a}.flac"), json.loads((ROOT / f"scripts/castle/{b}.json").read_text())) for a, b in (("voice", "words"), ("lines_short", "words_lines_short"))]
    check("short_c", *build(src, CUT, "short_c"))
