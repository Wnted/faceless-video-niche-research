"""The finished voice: when every picture starts, when every word is said and which sounds are in it. No Blender needed.
    v = Voice(); v.pic(42) -> (start, length); v.words(42) -> its words; v.captions([42, 43]) -> caption list for a film of those pictures; v.cut(voice, [42, 43], "out.wav") -> their sound
Numbers of the pictures as in the script; 10a and 10b are 10 and 69. src/series_craig_words.json is written by scripts/series/voice/narrator/build.py on branch sprint/series-voice."""
import json, subprocess
from pathlib import Path
import numpy as np

# how the mouth stands for each sound: how far open, how wide, how hard the lips are pressed, how long. Sounds are written the way the voice engine (misaki) writes them
S = lambda c, *v: {k: v for k in c}
SOUND = {**S("ɑ", (.90, .98, 0, 1.7)), **S("æ", (.82, 1.10, 0, 1.7)), **S("ʌ", (.55, .95, 0, 1.3)), **S("ə", (.34, .95, 0, .8)), **S("ᵊ", (.20, .95, 0, .4)), **S("ɛ", (.58, 1.12, 0, 1.4)), **S("ɪᵻ", (.34, 1.14, 0, 1.0)), **S("i", (.28, 1.30, 0, 1.4)), **S("u", (.28, .46, 0, 1.4)), **S("ʊ", (.34, .60, 0, 1.0)), **S("ɔ", (.74, .66, 0, 1.6)), **S("ɜ", (.38, .66, 0, 1.4)),
         "A": ((.55, 1.18, 0, 1.0), (.30, 1.28, 0, .8)), "I": ((.88, 1.02, 0, 1.2), (.32, 1.22, 0, .7)), "O": ((.66, .64, 0, 1.0), (.30, .46, 0, .8)), "W": ((.86, 1.00, 0, 1.1), (.30, .48, 0, .8)), "Y": ((.70, .62, 0, 1.1), (.30, 1.24, 0, .7)),
         **S("mbp", (0, .94, 1, .9)), **S("fv", (.07, 1.02, .55, .9)), **S("w", (.16, .44, 0, .8)), **S("ɹ", (.24, .62, 0, .8)), **S("ʃʒʤʧ", (.22, .60, 0, 1.0)), **S("sz", (.15, 1.16, 0, 1.0)), **S("tdnlθðɾT", (.22, 1.04, 0, .8)), **S("kɡgŋ", (.30, 1.0, 0, .8)), **S("j", (.22, 1.20, 0, .5)), **S("hʔ", (.36, 1.0, 0, .4))}
def visemes(words, t, lead=.035):
    """For the moments t (seconds in the film): how much he is speaking (0 to 1), opening, width and pressed lips. The mouth is a little ahead of the sound, like a real one."""
    K = [(-99, 0, 1, 0)]; E = np.zeros(len(t))
    for w in words:
        L, loud = [], 1.0
        for c in w["ph"]:
            if c in "ˈˌ": loud = 1.12 if c == "ˈ" else 1.0; continue
            v = SOUND.get(c)
            if v is None: continue
            for q in v if isinstance(v[0], tuple) else (v,): L.append((q[0] * loud, *q[1:]))
            if c in "ɑæʌəɛɪiuʊɔɜAIOWY": loud = .88
        if not L: continue
        d = np.array([q[3] for q in L]); c = np.concatenate([[0], np.cumsum(d)]) / d.sum(); T = w["a"] + (w["b"] - w["a"]) * (c[:-1] + c[1:]) / 2; K += [(x, *q[:3]) for x, q in zip(T, L)]; E = np.maximum(E, np.clip(np.minimum(t + lead - w["a"] + .09, w["b"] + .10 - t) / .08, 0, 1))
    K = sorted(K, key=lambda k: k[0]) + [(9e3, 0, 1, 0)]; x = np.array([k[0] for k in K]); i = np.clip(np.searchsorted(x, t + lead, "right") - 1, 0, len(x) - 2); f = np.clip((t + lead - x[i]) / (x[i + 1] - x[i]), 0, 1); f = f * f * (3 - 2 * f); V = np.array([k[1:] for k in K]); return (E * E * (3 - 2 * E), *(V[i] + (V[i + 1] - V[i]) * f[:, None]).T)


class Voice:
    def __init__(s, path=None): s.d = json.loads(Path(path or Path(__file__).with_name("series_craig_words.json")).read_text(encoding="utf8")); s.p = {q["n"]: q for q in s.d["pictures"]}; s.order = [q["n"] for q in s.d["pictures"]]
    def pic(s, n): return s.p[n]["a"], s.p[n]["len"]
    def words(s, *ns, who=None): return [w for n in ns for w in s.d["words"] if s.p[n]["a"] - .005 <= w["a"] < s.p[n]["a"] + s.p[n]["len"] - .005 and (not who or w["who"] == who)]
    def said(s, n, first=None, last=None):   # the words of a picture from the first to the last given one, for a line that somebody in the picture says
        W = s.words(n); k = [w["w"].strip(".,:;!?\"").lower() for w in W]; return W[k.index(first.lower()) if first else 0:(len(k) - k[::-1].index(last.lower())) if last else None]
    def captions(s, ns, hot=(), y=1375, most=16):   # up to three short words at a time; swear words big and red, words in hot yellow
        out, t0 = [], 0
        for n in ns:
            a, l = s.pic(n); g = []
            for w in s.words(n) + [None]:
                if g and (w is None or len(" ".join(x["w"] for x in g + [w])) > most or len(g) == 3 or g[-1]["w"][-1] in ".,:;!?\""):
                    key = lambda x: x["w"].strip(".,:;!?\""); out.append((round(t0 + g[0]["a"] - a, 3), " ".join(x["w"].strip(".,:;\"") for x in g), next((key(x) for x in g if key(x).lower() in hot), None), next((key(x) for x in g if x.get("swear")), None), y)); g = []
                if w: g.append(w)
            t0 += l
        return out + [(round(t0, 3), "")]
    def cut(s, sound, ns, out):   # the sound of pictures that follow each other
        a = s.pic(ns[0])[0]; b, l = s.pic(ns[-1]); subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b + l - a:.3f}", "-i", str(sound), "-ac", "1", "-c:a", "pcm_s16le", out], check=True); return out
