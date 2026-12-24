"""Voice of the bank story: Kokoro am_fenrir at his own pitch: SPEED is the reading speed of the model, nothing is played faster (the listener found the raised pitch too high), and the time of every word.
  python src/bank_voice.py work/   -> voice.wav (48 kHz, mono) and words.json"""
import json, re, sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; SPEED, UP, GAP, SR = 1.25, 1.0, .12, 48000

def main(out):
    from kokoro_onnx import Kokoro
    out = Path(out); out.mkdir(parents=True, exist_ok=True); s = json.loads((ROOT / "scripts/bank/bank-story.json").read_text()); k = Kokoro(str(ROOT / "models/kokoro.onnx"), str(ROOT / "models/voices.bin")); t, mix, lines = 0.0, [], []
    for text, hold in s["lines"]:
        x, sr = k.create(text.replace("HIS", "his").replace("THEIR", "their").replace("HE ", "he ").replace("BANK", "bank"), voice=s["voice"], speed=SPEED, lang="en-us", clause_pause=.06, sentence_pause=.16); x = np.asarray(x, np.float32); loud = np.flatnonzero(np.abs(x) > .01); x = x[max(0, loud[0] - 500):loud[-1] + 900]
        n = int(len(x) / (sr * UP) * SR); y = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32); d = n / SR; ws = text.split(); w = [len(re.sub(r"[^a-zA-Z0-9']", "", q)) + 1.6 + (3.2 if q[-1] in ".?," else 0) for q in ws]
        w[-1] -= 3.2; c = np.concatenate([[0], np.cumsum(w)]) / sum(w) * d; lines.append({"text": text, "a": round(t, 3), "b": round(t + d, 3), "words": [[q, round(t + c[i], 3), round(t + c[i + 1], 3)] for i, q in enumerate(ws)]}); g = np.zeros(int((GAP + hold) * SR), np.float32); mix += [y, g]; t += d + len(g) / SR
    m = np.concatenate(mix); m = m / np.abs(m).max() * .9; f = wave.open(str(out / "voice.wav"), "wb"); f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((m * 32767).astype("<i2").tobytes()); f.close()
    nw = sum(len(l["words"]) for l in lines); (out / "words.json").write_text(json.dumps({"total": round(t, 3), "lines": lines, "words": nw, "wpm": round(nw / t * 60, 1), "wpm_speech": round(nw / sum(l["b"] - l["a"] for l in lines) * 60, 1)}, indent=0)); print(nw, "words", round(t, 2), "s", round(nw / t * 60, 1), "wpm")

if __name__ == "__main__": main(sys.argv[1])
