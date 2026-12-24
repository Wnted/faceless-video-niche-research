"""Real times of the words: speech-to-text on voice.wav, matched to the script. Words it hears differently are filled in between their neighbours."""
import difflib, json, re, sys
from pathlib import Path
w = Path(sys.argv[1]); from faster_whisper import WhisperModel
d = json.loads((w / "words.json").read_text()); n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
import wave, numpy as np
r = wave.open(str(w / "voice.wav")); pcm = np.frombuffer(r.readframes(r.getnframes()), "<i2").astype(np.float32) / 32768; x = np.arange(0, len(pcm) - 1, r.getframerate() / 16000); pcm = np.interp(x, np.arange(len(pcm)), pcm).astype(np.float32)
seg, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(pcm, word_timestamps=True, condition_on_previous_text=False); H = [(n(x.word), x.start, x.end) for s in seg for x in s.words]; ws = [q for l in d["lines"] for q in l["words"]]
m = difflib.SequenceMatcher(None, [n(q[0]) for q in ws], [h[0] for h in H], autojunk=False); hit = {}
for b in m.get_matching_blocks():
    for i in range(b.size): hit[b.a + i] = H[b.b + i][1:]
i0 = 0
for l in d["lines"]:
    k = len(l["words"]); a, b = l["a"], l["b"]; st = [a] + [None] * (k - 1)
    for j in range(1, k):
        if i0 + j in hit and a < hit[i0 + j][0] < b: st[j] = hit[i0 + j][0]
    known = [(0, a)] + [(j, s) for j, s in enumerate(st) if j and s is not None] + [(k, b)]; old = [q[1] for q in l["words"]] + [b]; ok = [known[0]]
    for q in known[1:]:
        if q[1] > ok[-1][1] + .03: ok.append(q)
    for (j0, t0), (j1, t1) in zip(ok, ok[1:]):
        for j in range(j0, j1): l["words"][j][1] = round(t0 + (old[j] - old[j0]) / max(1e-6, old[j1] - old[j0]) * (t1 - t0), 3)
    for j in range(k): l["words"][j][2] = l["words"][j + 1][1] if j + 1 < k else b
    i0 += k
diff = [f"{' '.join(q[0] for q in ws[a:b]) or '-'} -> {' '.join(h[0] for h in H[c:e]) or '-'}" for op, a, b, c, e in m.get_opcodes() if op != "equal"]
d["aligned"] = len(hit); (w / "words.json").write_text(json.dumps(d, indent=0)); (w / "heard.txt").write_text(f"{len(hit)} of {len(ws)} words matched\n" + "\n".join(diff)); print((w / "heard.txt").read_text())
