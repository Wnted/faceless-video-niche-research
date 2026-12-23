"""Works out how the English voices say a word and finds a respelling that makes them say it right. Phonemes only: nobody listens here.

python tools/voice_words.py say Io "Hans Bethe"        -> phonemes of both voices, before and after src/say_map.py
python tools/voice_words.py respell io "ˈaɪoʊ"         -> spellings that give that sound in both voices, best first (distance 0 = exact)
python tools/voice_words.py build DIR                  -> rebuild data/voice_known_words.txt.gz from the dictionaries in DIR:
      cmudict.dict (pip download cmudict: cmudict/data/) and us_gold/us_silver/gb_gold/gb_silver.json (pip download misaki: misaki/data/)
Needs kokoro-onnx (it brings espeak-ng); no voice model. Phonemes come from the same tokenizer that feeds Kokoro in src/make_video.py.
The target sound is IPA with the stress mark in front of the stressed syllable, as Wikipedia writes it: American, with every r written.
"""
import gzip, json, random, re, sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import say_map

US, GB = "en-us", "en-gb"  # voices a* and b*
VOWELS = "aeiouɑɔəɛɪʊʌæɜɚᵻɐɒ"
GLIDES = {"eɪ", "aɪ", "oʊ", "aʊ", "ɔɪ"}
PHONE = re.compile(r"[ˈˌ]|eɪ|aɪ|oʊ|aʊ|ɔɪ|.")
ARPABET = dict(AA="ɑ", AE="æ", AH="ʌ", AO="ɔ", AW="aʊ", AY="aɪ", EH="ɛ", ER="ɜɹ", EY="eɪ", IH="ɪ", IY="i", OW="oʊ", OY="ɔɪ", UH="ʊ", UW="u", B="b", CH="ʧ",
               D="d", DH="ð", F="f", G="ɡ", HH="h", JH="ʤ", K="k", L="l", M="m", N="n", NG="ŋ", P="p", R="ɹ", S="s", SH="ʃ", T="t", TH="θ", V="v", W="w",
               Y="j", Z="z", ZH="ʒ")
MISAKI = {"A": "eɪ", "I": "aɪ", "O": "oʊ", "Q": "oʊ", "W": "aʊ", "Y": "ɔɪ", "T": "t"}


@lru_cache(None)
def _tok():
    from kokoro_onnx.tokenizer import Tokenizer
    return Tokenizer()


@lru_cache(200_000)
def phonemes(text, lang=US): return _tok().phonemize(text, lang)


def _clean(p):
    for a, b in (("tʃ", "ʧ"), ("dʒ", "ʤ"), ("g", "ɡ"), ("ː", ""), ("\u0303", ""), ("ʲ", ""), ("ʔ", "t"), ("r", "ɹ"), ("əʊ", "oʊ"), ("ɜɹ", "ɜ"), ("ɜ", "ɜɹ"),
                 ("ɚ", "əɹ"), ("ɹɹ", "ɹ"), ("ᵊ", "ə"), ("ɾ", "t"), ("ɬ", "l"), ("ɐ", "ə"), ("ᵻ", "ɪ"), ("eə", "ɛ"), ("ɛə", "ɛ"), ("ʊə", "ʊ"), (".", "")):
        p = p.replace(a, b)
    return p


def phones(p, gb=False):
    """IPA -> ((sound, stress or "" for vowels, None for consonants), ...), so American and British dictionaries can be compared."""
    p = _clean(p).replace("ɒ", "ɑ")
    if gb: p = re.sub(r"a(?![ɪʊ])", "æ", re.sub(r"ɹ(?![ˈˌ]?[aeiouɑɔəɛɪʊʌæɜ])", "", p))
    else: p = re.sub(r"a(?![ɪʊ])", "ɑ", p)
    out, st = [], ""
    for t in PHONE.findall(p):
        if t in "ˈˌ": st = t
        elif t in GLIDES or t in VOWELS: out.append((t, st)); st = ""
        elif t.isalpha(): out.append((t, None))
    if sum(s is not None for _, s in out) == 1: out = [(t, None if s is None else "ˈ") for t, s in out]
    return tuple(out)


NEAR_V = [set(x.split()) for x in ("ɑ ɔ", "ə ʌ ɪ", "ɪ i", "u ʊ", "ə æ", "ɛ æ", "ə ɛ", "ə ɑ", "ɜ ə", "ɜ ʌ", "ə ʊ", "e eɪ", "o oʊ", "o ɔ")]
NEAR_C = {frozenset(x): c for x, c in (("td", .4), ("ŋn", .4), ("ʧʃ", .4), ("sz", .6), ("θð", .6), ("ʒʃ", .6), ("ʒʤ", .6))}


def _sub(a, b):
    (x, s), (y, t) = a, b
    if (s is None) != (t is None): return 3
    if s is None: return 0 if x == y else NEAR_C.get(frozenset((x, y)), 2)
    strong = "ˈ" in (s, t)
    c = 0 if x == y else (.6 if strong else .15) if any({x, y} <= g for g in NEAR_V) else (1.6 if strong else .9)
    return c + (0 if s == t else .5 if {s, t} == set("ˈˌ") else 1.1 if strong else .12)


def distance(a, b):
    """Weighted edit distance of two phones() tuples: 0 = same, about 0.5 = a small vowel difference, 1.2 = a wrong consonant or stress."""
    gap = lambda x: .4 if x[0] == "j" else 1.2
    p = [0]
    for y in b: p.append(p[-1] + gap(y))
    for x in a:
        q = [p[0] + gap(x)]
        for j, y in enumerate(b): q.append(min(p[j] + _sub(x, y), p[j + 1] + gap(x), q[-1] + gap(y)))
        p = q
    return p[-1]


def off(spelling, target):
    """How far both voices are from the target sound when they read this spelling. A rolled r or x is a sound Kokoro says oddly."""
    a, b = phonemes(spelling, US), phonemes(spelling, GB)
    return distance(phones(a), phones(target)) + distance(phones(b, True), phones(target, True)) + 3 * bool(re.search("[rx]", a + b))


LETTERS = {k: v.split() for k, v in {
    "p": "p pp", "b": "b bb", "t": "t tt", "d": "d dd", "k": "k c ck", "ɡ": "g gg gh", "f": "f ff ph", "v": "v", "θ": "th", "ð": "th dh", "s": "s ss ce",
    "z": "z zz s", "ʃ": "sh", "ʒ": "zh s si ge", "h": "h", "m": "m mm", "n": "n nn", "ŋ": "ng n", "l": "l ll le", "ɹ": "r rr", "j": "y", "w": "w",
    "ʧ": "ch tch", "ʤ": "j dge", "ɑ": "ah o a aa", "ɔ": "aw au o or", "æ": "a", "ɛ": "e eh ea", "ɪ": "i ih", "i": "ee ea y i ie e ey", "u": "oo u ew ue ooh",
    "ʊ": "oo u", "ʌ": "u uh", "ə": "a uh e i u o er ah eh ou", "eɪ": "ay a ai ei eigh aye", "aɪ": "eye y igh i ie ai", "oʊ": "oh o oa ow oe", "aʊ": "ow ou",
    "ɔɪ": "oy oi", "ɜ": "er ur ir ear"}.items()}


def respell(target, tries=(), rounds=4500, seeds=3):
    """[(distance, spelling), ...]: letters for each sound are swapped at random and the best keep going. tries = your own guesses."""
    want = phones(target); opt = [LETTERS.get(t, [t]) for t, _ in want]; best = {}
    build = lambda a, h: "".join(("-" if h[i] and i else "") + opt[i][a[i]] for i in range(len(opt)))
    cost = lambda s: off(s, target) + .12 * s.count("-") + .02 * len(s)
    for t in tries: best[t] = cost(t)
    for seed in range(seeds):
        r, pool = random.Random(seed), []
        for k in range(6):
            a, h = [0 if k == 0 else r.randrange(len(o)) for o in opt], [0] * len(opt)
            pool.append((cost(build(a, h)), a, h))
        for _ in range(rounds):
            _, a, h = min(r.sample(pool, 3), key=lambda x: x[0]); a, h = list(a), list(h)
            for _ in range(r.choice((1, 1, 2, 3))):
                i = r.randrange(len(opt))
                if r.random() < .7: a[i] = r.randrange(len(opt[i]))
                else: h[i] ^= 1
            s = build(a, h)
            if s not in best: best[s] = cost(s); pool = sorted([*pool, (best[s], a, h)], key=lambda x: x[0])[:25]
        if min(best.values()) < .25: break
    return sorted((round(c, 2), s) for s, c in best.items())


def _skeleton(p, gb):
    p = _clean(p).replace("x", "k").replace("ʍ", "w")
    if gb: p = re.sub(r"ɹ(?![ˈˌ]?[aeiouɑɔəɛɪʊʌæɜɒ])", "", p)
    p = re.sub(r"[iɪ](?=[ˈˌ]?[əuʊæoɑ])", "j", p); p = re.sub(r"(?<=[ntdslʧʤʃʒɹ])j", "", p); p = re.sub(r"(?<=[ʧʃʤʒ])[uʊ](?=ə)", "", p).replace("ŋk", "nk").replace("ŋɡ", "nɡ")
    cons, vow, main, st = "", [], None, ""
    for t in PHONE.findall(p):
        if t in "ˈˌ": st = t
        elif t in GLIDES or t in VOWELS:
            if st == "ˈ" and main is None: main = len(vow)
            st = ""; vow.append(t); cons += "."
        elif t.isalpha() and not cons.endswith(t): cons += t
    return cons, (0 if len(vow) == 1 else main), vow


VCLASS = {"ɔ": "ɑ", "ɒ": "ɑ", "o": "ɑ", "ʌ": "ə", "ɜ": "ə", "a": "æ", "e": "ɛ", "ᵻ": "ɪ"}


def agrees(ours, ref, gb=False):
    """True when espeak and a dictionary give the same word: same consonants (d = t), syllables, stress and stressed vowel. Weak vowels may differ."""
    (ca, sa, va), (cb, sb, vb) = _skeleton(ours, gb), _skeleton(ref, gb)
    if ca != cb:
        f = lambda c: re.sub(r"\.(?=[lnm])", "", c).replace("d", "t")
        if f(ca) != f(cb): return False
        if len(va) != len(vb): return True
    if len(va) != len(vb) or sa != sb: return False
    if sa is not None:
        x, y = VCLASS.get(va[sa], va[sa]), VCLASS.get(vb[sb], vb[sb])
        if x != y and not ("ɹ" in ca and {x, y} <= {"æ", "ɛ", "ɪ", "i", "ʊ", "ɑ", "oʊ", "u"} and {x, y} != {"æ", "ɑ"}) and not (gb and {x, y} == {"æ", "ɑ"}): return False
    return all((a == d) == (b == d) for i, (a, b) in enumerate(zip(va, vb)) if i != sa for d in ("aɪ", "aʊ", "ɔɪ", "eɪ"))


def dictionaries(folder):
    """{word: [IPA, ...]} from CMUdict and the misaki dictionaries (American and British together: either way of saying a word is fine)."""
    out, folder = {}, Path(folder)
    for l in folder.joinpath("cmudict.dict").read_text(encoding="utf-8").splitlines():
        w, *ps = l.split("#")[0].split(); p = ""
        for x in ps:
            b, st = x.rstrip("012"), x[-1]
            p += {"1": "ˈ", "2": "ˌ"}.get(st, "") + (("əɹ" if b == "ER" else "ə") if st == "0" and b in ("AH", "ER") else ARPABET[b])
        out.setdefault(re.sub(r"\(\d\)", "", w), []).append(p)
    for f in ("us_gold", "gb_gold", "us_silver", "gb_silver"):
        for w, p in json.loads(folder.joinpath(f + ".json").read_text(encoding="utf-8")).items():
            for q in p.values() if isinstance(p, dict) else [p]:
                if q: out.setdefault(w.lower(), []).append("".join(MISAKI.get(c, c) for c in q))
    return out


def build(folder):
    ref = dictionaries(folder); good = []
    for w, ps in ref.items():
        if len(w) > 1 and w.replace("'", "").isalpha() and any(agrees(phonemes(w, US), p) for p in ps) and any(agrees(phonemes(w, GB), p, True) for p in ps): good.append(w)
    return sorted(good), len(ref)


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:] or ["help"]
    if cmd == "say":
        for t in rest:
            s = say_map.say(t); print(f"{t}\n  before: {phonemes(t, US)} | {phonemes(t, GB)}\n  after : {phonemes(s, US)} | {phonemes(s, GB)}   ({s})")
    elif cmd == "respell":
        for c, s in respell(rest[1], (rest[0], *rest[2:]))[:8]: print(f"{c:5}  {s:24} {phonemes(s, US)} | {phonemes(s, GB)}")
    elif cmd == "build":
        good, n = build(rest[0]); f = ROOT / "data/voice_known_words.txt.gz"
        f.write_bytes(gzip.compress("\n".join(good).encode("utf-8"), 9, mtime=0)); print(f"{len(good)} of {n} dictionary words -> {f} ({f.stat().st_size // 1000} kB)")
    else: print(__doc__)
