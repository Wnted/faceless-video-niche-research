# Keeps every approved take: only lines with new words come from the new recording, the rest is the finished voice, sample by sample.
# python splice.py OLD.flac OLD.json NEW.wav NEW.json OUT.flac OUT.json   (both sounds come out of master.py, so level and tone are the same)
import sys, json, numpy as np, soundfile as sf
from itertools import groupby
oa, oj, na, nj, outa, outj = sys.argv[1:7]; a, s = sf.read(oa); b, s2 = sf.read(na); assert s == s2; O, W = json.load(open(oj)), json.load(open(nj)); R = lambda t: round(float(t), 2)
def lines(d): return [(" ".join(w["w"] for w in g), g) for g in (list(x) for _, x in groupby(d["words"], key=lambda w: w["line"]))]
old, new = lines(O), lines(W); where = {}; j = 0
for i, (t, _) in enumerate(new):   # which old line is it
    k = next((k for k in range(j, len(old)) if old[k][0] == t), None)
    if k is not None: where[i] = k; j = k + 1
runs = []   # neighbours from the same source stay in one piece
for i in range(len(new)):
    k = where.get(i); q = runs and runs[-1]
    if q and ((k is None and q[2] is None) or (k is not None and q[2] is not None and where[q[1]] == k - 1)): q[1] = i
    else: runs.append([i, i, k])
edge = lambda L, i, first: (L[i][1][0]["a"], L[i][1][-1]["b"])[not first]; out, words, t = [], [], 0.0; shift = {}
for r, (i0, i1, k) in enumerate(runs):
    L, x, u, v = (old, a, k, where[i1]) if k is not None else (new, b, i0, i1); last = r == len(runs) - 1; gap = 0 if last else edge(new, i1 + 1, True) - edge(new, i1, False)   # the pause after it is the one asked for now
    f = 0.0 if r == 0 else edge(L, u, True) - .02; e = len(x) / s if last else edge(L, v, False) + min(gap, .10) - .02; y = x[int(round(f * s)):int(round(e * s))].copy(); n = 96
    if r: y[:n] *= np.linspace(0, 1, n)
    if not last: y[-n:] *= np.linspace(1, 0, n)
    out.append(y); 
    for i, l in zip(range(i0, i1 + 1), L[u:v + 1]): shift[i] = t - f; words += [{**w, "a": R(q["a"] + t - f), "b": R(q["b"] + t - f)} for w, q in zip(new[i][1], l[1])]
    t += len(y) / s
    if not last: z = max(gap - min(gap, .10), 0); out.append(np.zeros(int(round(z * s)))); t += int(round(z * s)) / s
    print("old" if k is not None else "NEW", f"{f:.2f} to {e:.2f}", new[i0][0][:50], "..." if i1 > i0 else "")
y = np.concatenate(out); T = len(y) / s; pics = []; m = 0
for p in W["pictures"]:   # a picture starts with its first word; one without words starts where the old one did
    c = len([w for w in p["words"].replace('"', "").split() if w.strip(".,:")]); q = dict(p)
    if c: q["a"] = words[m]["a"]; m += c
    else: o = next(x for x in O["pictures"] if x["n"] == p["n"]); q["a"] = R(o["a"] + shift[max(i for i, (_, g) in enumerate(new) if g[0]["a"] < p["a"])])
    pics.append(q)
assert m == len(words); pics[0]["a"] = 0.0
for p, q in zip(pics, pics[1:] + [dict(a=T)]): p["len"] = R(q["a"] - p["a"])
sf.write(outa, y, s, subtype="PCM_24"); json.dump({**W, "audio": outa.split("/")[-1], "seconds": R(T), "words": words, "pictures": pics}, open(outj, "w"), indent=0, ensure_ascii=False)
q = min(pics, key=lambda p: p["len"]); print("seconds", R(T), "words", len(words), "pictures", len(pics), "shortest", q["id"], q["len"], "words a minute", round(len(words) / (words[-1]["b"] - words[0]["a"]) * 60))
