"""Is every word heard? Speech-to-text on a sound file against the script -> heard.txt with the differences. The times of the words come from bank_voice.py.
  python src/bank_align.py words.json sound.wav heard.txt"""
import difflib, json, re, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
words, sound, out = sys.argv[1:4]; n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower()); d = json.load(open(words))
pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", sound, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
seg, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(pcm, word_timestamps=True, condition_on_previous_text=False); seg = list(seg); H = [x.word for s in seg for x in s.words]; ws = [q[0] for l in d["lines"] for q in l["words"]]
m = difflib.SequenceMatcher(None, [n(q) for q in ws], [n(h) for h in H], autojunk=False); hit = sum(b.size for b in m.get_matching_blocks())
diff = [f"{' '.join(ws[a:b]) or '-'} -> {' '.join(h.strip() for h in H[c:e]) or '-'}" for op, a, b, c, e in m.get_opcodes() if op != "equal"]
t = f"{hit} of {len(ws)} words matched\n" + "\n".join(diff) + "\n\n" + "\n".join(s.text.strip() for s in seg); open(out, "w").write(t); print(t)
