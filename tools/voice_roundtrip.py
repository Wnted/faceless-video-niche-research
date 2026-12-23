"""Speech-to-text round trip: the voice says a line with and without src/say_map.py, a free offline Whisper model writes down what it hears.

python tools/voice_roundtrip.py --stt DIR --out out.tsv [--words io,charon] [--shard 0/4] [--voices am_michael,bf_emma]
DIR = sherpa-onnx-whisper-small.en from https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models (pip install sherpa-onnx).
Needs models/kokoro.onnx and models/voices.bin. Each word is heard inside the shortest real script line that has it.

Read the result with care. It is a machine check, no person listened. Whisper knows common words and guesses the rest from the sentence, so
"heard" before AND after proves little, "heard" only after is good evidence, and a rare name it never writes correctly proves nothing either way.
"""
import argparse, difflib, json, re, sys, unicodedata
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import say_map, voice_check as VC

fold = lambda s: re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFD", s.lower().replace("-", " ")).encode("ascii", "ignore").decode())


def lines():
    """{word: shortest real line with it (4+ words where there is one)}; words no script uses yet get a plain sentence."""
    best = {}
    for ch in VC.CHANNELS:
        for _, t in VC.spoken(ch):
            for s in re.split(r"(?<=[.!?])\s+", t):
                for w in set(VC.words(s)) & set(say_map.WORDS):
                    n = len(s.split()); k = (n < 4, n)
                    if w not in best or k < best[w][0]: best[w] = (k, s)
    return {w: best[w][1] if w in best and not best[w][0][0] else f"The word on the card is {w.capitalize()}." for w in say_map.WORDS}


def likeness(word, heard):
    """(1.0, the word) when it is in the transcript, else the closest run of 1-3 heard words with its likeness (0 to 1)."""
    w, h = fold(word).replace(" ", ""), fold(heard).split()
    runs = [" ".join(h[i:i + n]) for n in (1, 2, 3) for i in range(len(h) - n + 1)]
    return max(((difflib.SequenceMatcher(None, w, r.replace(" ", "")).ratio(), r) for r in runs), default=(0, ""))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--stt", required=True); ap.add_argument("--out", required=True); ap.add_argument("--words", default="")
    ap.add_argument("--shard", default="0/1"); ap.add_argument("--voices", default="am_michael"); a = ap.parse_args()
    import sherpa_onnx, make_video
    d = Path(a.stt); f = lambda k: str(next(d.glob(f"*{k}")))
    ear = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f("encoder.int8.onnx"), decoder=f("decoder.int8.onnx"), tokens=f("tokens.txt"), num_threads=4)
    tts = make_video.tts_factory(); fixed = say_map.say

    def hear(text, voice, fix):
        say_map.say = fixed if fix else (lambda t: str(t))  # tts looks the function up on every call
        x = np.concatenate([np.zeros(4800, np.float32), tts(text, voice), np.zeros(9600, np.float32)])
        s = ear.create_stream(); s.accept_waveform(24000, x); ear.decode_stream(s); return s.result.text.strip()
    todo = [w for w in a.words.split(",") if w] or sorted(say_map.WORDS); i, n = map(int, a.shard.split("/")); L = lines(); rows = []
    for w in todo[i::n]:
        for v in a.voices.split(","):
            b, c = hear(L[w], v, False), hear(L[w], v, True); (x, p), (y, q) = likeness(w, b), likeness(w, c)
            rows.append([w, v, f"{x:.2f}", f"{y:.2f}", "heard only after" if x < 1 <= y else "heard both" if x == y == 1 else "heard only BEFORE" if x == 1 else "closer after" if y > x + .05
                         else "further after" if y < x - .05 else "no change", p, q, L[w], b, c]); print("\t".join(rows[-1]), flush=True)
    Path(a.out).write_text("\n".join("\t".join(r) for r in [["word", "voice", "before", "after", "result", "word_before", "word_after", "line", "heard_before", "heard_after"], *rows]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
