"""Voice of the bank story: Kokoro am_michael at his own pitch. SPEED is the reading speed of the model; nothing is played faster (the listener found the raised pitch too high).
  python src/bank_voice.py work/   -> voice.wav (48 kHz, mono, equalised and compressed, -15 LUFS) and words.json
  STORY=scripts/castle/castle.json python src/bank_voice.py work/   another story in the same voice
  python src/bank_voice.py work/ --keep   the same, but only the lines whose text changed since the story's words.json (beside its script) are new; every other line is copied sample for sample from the story's voice.flac (no two machines read alike) and moves a whole number of frames
The words are spoken from Kokoro's own pronunciation tool (misaki), and their times are read from the model itself: the length it gives every sound, 25 ms steps. No speech-to-text guess.
Needs models/kokoro.onnx and models/voices.bin (github.com/thewh1teagle/kokoro-onnx, model-files-v1.0) and ffmpeg."""
import json, os, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; GAP, SR0, SR, MAXQ = .12, 24000, 48000, .22; DUR = "/encoder/Clip_output_0"; STORY = ROOT / os.environ.get("STORY", "scripts/bank/bank-story.json"); WORDS = STORY.parent / "words.json"; VOICE = ROOT / "assets" / {"bank": "bank_story"}.get(STORY.parent.name, STORY.parent.name) / "voice.flac"   # MAXQ: no silence inside a line is longer

def load(models):
    import espeakng_loader, onnx, onnxruntime as ort, kokoro_onnx
    from phonemizer.backend.espeak.wrapper import EspeakWrapper; EspeakWrapper.set_library(espeakng_loader.get_library_path()); EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
    from misaki import en, espeak
    m = onnx.load(str(models / "kokoro.onnx")); m.graph.output.append(onnx.helper.make_tensor_value_info(DUR, onnx.TensorProto.FLOAT, None))
    vocab = json.loads((Path(kokoro_onnx.__file__).parent / "config.json").read_text())["vocab"]; o = ort.SessionOptions(); o.log_severity_level = 3
    return en.G2P(trf=False, british=False, fallback=espeak.EspeakFallback(british=False)), ort.InferenceSession(m.SerializeToString(), o), np.load(models / "voices.bin"), vocab

def say(K, text, voice, speed, sounds=None):
    """-> sound at 24 kHz and [(word, first second)]. sounds: other sounds for a word, {word: phonemes}."""
    g2p, ses, voices, vocab = K; _, toks = g2p(text); words, ids, new = [], [], True
    for k in toks:
        if new: words.append([k.text, len(ids)])
        else: words[-1][0] += k.text
        p = (sounds or {}).get(k.text, k.phonemes) or ""; bad = [c for c in p if c not in vocab]; assert not bad, (k.text, p, bad)
        ids += [vocab[c] for c in p + (" " if k.whitespace else "")]; new = bool(k.whitespace)
    assert [w[0] for w in words] == text.split(), (words, text)
    audio, dur = ses.run(None, {"tokens": np.array([[0, *ids, 0]], np.int64), "style": voices[voice][len(ids)].reshape(1, 256).astype(np.float32), "speed": np.array([speed], np.float32)})
    audio = audio.ravel(); d = dur.ravel(); assert len(d) == len(ids) + 2, (len(d), len(ids)); t = np.concatenate([[0], np.cumsum(d)]); t = t / t[-1] * len(audio) / SR0
    return audio, [(w, float(t[i + 1])) for w, i in words]

def tidy(x, ws):
    """Silence off both ends, long silences inside shortened to MAXQ; the word times follow."""
    top = np.abs(x).max(); loud = np.flatnonzero(np.abs(x) > top * 10 ** (-50 / 20)); a, b = max(0, loud[0] - int(.03 * SR0)), min(len(x), loud[-1] + int(.04 * SR0)); f = SR0 // 100; n = -(-len(x) // f); keep = np.zeros(len(x), bool); c = 0
    for i in range(n):
        s = x[i * f:i * f + f]; c = c + 1 if np.sqrt((s ** 2).mean()) < top * 10 ** (-42 / 20) else 0; keep[i * f:i * f + f] = c * .01 <= MAXQ
    keep[:a] = keep[b:] = False; m = np.concatenate([[0], np.cumsum(keep)]) / SR0; y = x[keep].copy(); k = int(.006 * SR0); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k)
    return y, [(w, float(m[min(len(x), int(t * SR0))])) for w, t in ws]

def master(x, out, target=-15.0):
    """The chain of the narrator report: high-pass 70 Hz, a little less at 300 Hz, more at 3.2 and 8 kHz, light compression, two shelves that bring everything above 2 kHz back to where the football narrator has it, a peak limiter; the gain is one number, nothing rides."""
    import pyloudnorm as L
    lu = lambda y: L.Meter(SR).integrated_loudness(y); ff = lambda y, r, af: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(r), "-ac", "1", "-i", "-", "-af", af, "-ar", str(SR), "-f", "f32le", "-"], input=y.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32)
    y = ff(x, SR0, "aresample=48000"); n = len(y); y = ff(y * 10 ** ((-18 - lu(y)) / 20), SR, "highpass=f=70,equalizer=f=300:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1:g=2.5,treble=g=2:f=8000,acompressor=threshold=-22dB:ratio=2.2:attack=8:release=120:knee=4,highshelf=f=1900:t=q:w=0.6:g=-2.4,highshelf=f=7000:t=q:w=0.7:g=-0.8"); g = target - lu(y)
    for _ in range(3): z = ff(y * 10 ** (g / 20), SR, "aresample=192000,alimiter=limit=0.84:attack=4:release=60:level=0:latency=1,aresample=48000"); g += target - lu(z)
    z = z[:n]; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", str(out)], input=z.tobytes(), check=True); return lu(z), float(20 * np.log10(np.abs(z).max()))

def splice(old_words, lines, new):
    """The changed lines from new, all others sample for sample from voice.flac. Cuts lie .03 s before a line, in the silence."""
    old = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(VOICE), "-f", "s16le", "-"], capture_output=True, check=True).stdout, np.int16); y = new.copy(); L = old_words["lines"]; at = lambda q: max(0, round((q - .03) * SR)); i = 0
    while i < len(lines):   # runs of kept lines go over in one piece
        j = i
        while j < len(lines) and lines[j]["text"] == L[j]["text"]: j += 1
        if j > i:
            a, b, k = at(L[i]["a"]), at(L[j]["a"]) if j < len(L) else len(old), at(lines[i]["a"]); y[k:k + b - a] = old[a:b][:len(y) - k]
        i = j + 1
    return y

def main(out, keep=False):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); s = json.loads(STORY.read_text()); K = load(ROOT / "models"); t, mix, lines = 0.0, [], []; old = json.loads(WORDS.read_text()) if keep else None; assert not old or len(old["lines"]) == len(s["lines"])
    for i, (text, hold) in enumerate(s["lines"]):
        o = s.get("say", {}).get(str(i), {}); y, ws = np.zeros(0, np.float32), []   # "say": {line: sounds of a word; parts = said one by one with a pause between, so that every answer stays with its question}
        for n, part in enumerate(o.get("parts", [text])):
            if n: y = np.concatenate([y, np.zeros(int(o["pause"] * SR0), np.float32)])
            z, w_ = tidy(*say(K, part, s["voice"], s["speed"], o.get("sounds"))); ws += [(w, q + len(y) / SR0) for w, q in w_]; y = np.concatenate([y, z])
        assert [w for w, _ in ws] == text.split(); d = len(y) / SR0; at = [0.0] + [q for _, q in ws[1:]] + [d]
        lines.append({"text": text, "a": round(t, 3), "b": round(t + d, 3), "words": [[w, round(t + at[j], 3), round(t + at[j + 1], 3)] for j, (w, _) in enumerate(ws)]}); g = np.zeros(int((GAP + hold) * SR0), np.float32)
        if old and text != old["lines"][i]["text"]: n = (d + len(g) / SR0 - (old["lines"] + [{"a": old["total"]}])[i + 1]["a"] + old["lines"][i]["a"]) * 30; g = np.zeros(len(g) + round((round(n) - n) / 30 * SR0), np.float32)   # the pause gives or takes up to half a frame
        if old and text == old["lines"][i]["text"]:   # a copied line brings its own word times and pause: another machine reads it a little longer or shorter, and here that reading only feeds the loudness
            l = old["lines"][i]; p = (old["lines"] + [{"a": old["total"]}])[i + 1]["a"] - l["a"]; m = t - l["a"]; lines[-1] = {"text": text, "a": round(t, 3), "b": round(l["b"] + m, 3), "words": [[w, round(a + m, 3), round(b + m, 3)] for w, a, b in l["words"]]}
            y = np.concatenate([y, g, np.zeros(SR0, np.float32)])[:round(p * SR0)]; g = y[:0]; d = len(y) / SR0
        mix += [y, g]; t += d + len(g) / SR0
    print("voice LUFS %.1f, peak %.1f dB" % master(np.concatenate(mix), out / "voice.wav"))
    if old:
        with wave.open(str(out / "voice.wav")) as f: y = np.frombuffer(f.readframes(f.getnframes()), np.int16)
        with wave.open(str(out / "voice.wav"), "wb") as f: f.setparams((1, 2, SR, 0, "NONE", "")); f.writeframes(splice(old, lines, y).tobytes())
    nw = sum(len(l["words"]) for l in lines); (out / "words.json").write_text(json.dumps({"total": round(t, 3), "lines": lines, "words": nw, "wpm": round(nw / t * 60, 1), "wpm_speech": round(nw / sum(l["b"] - l["a"] for l in lines) * 60, 1)}, indent=0)); print(nw, "words", round(t, 2), "s", round(nw / t * 60, 1), "wpm")

if __name__ == "__main__": main(sys.argv[1], "--keep" in sys.argv)
