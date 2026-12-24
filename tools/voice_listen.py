"""Listens to finished museum mystery videos: free offline speech-to-text models write down what they hear, and every word that differs from the
script is listed with its time. The sound is taken from the mp4 (voice, music and effects together), so this checks what a viewer gets.

python tools/voice_listen.py out/mystery-short-*.mp4 out/mystery-long.mp4 --out heard.tsv [--models small.en,medium.en] [--cases 1]
--cases 1: only the intro and the first case of the long-form (0 = all). Needs ffmpeg, faster-whisper (pip) and the json next to each mp4.
.github/workflows/voice-listen.yml runs it on the files of a mystery dry run.

Result per row: "same sound" = another spelling that the voices read (nearly) the same way, like "gray" for "grey" or "2" for "two";
"misheard" = really different words. A model guesses from the sentence, so a word it writes correctly can still sound odd, and a rare name it
never writes correctly can still be right. Nobody listens here.
"""
import argparse, difflib, json, re, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
SAME = .5  # sound distance up to which two spellings count as the same sound (a weak vowel costs .15, a wrong stressed one .6 or more)


def tokens(text):
    """[(word as written, word to compare)]: "Good-bye, Mr. Fox's" -> good bye mr fox's."""
    t = re.sub(r"(?<=\d),(?=\d{3})", "", str(text).replace("\u2019", "'").replace("-", " ").replace("\u2014", " "))
    return [(w, k) for w in t.split() if (k := re.sub(r"[^\w':]|^'+|'+$", "", w.lower()).strip(":"))]


def script(mp4, cases=0):
    """(spoken sentences in order, second where the last wanted case ends or None), exactly as src/mystery_video.py hands them to the voice."""
    import mystery_video as MV
    said, allc = [], {c["id"]: c for c in MV.G.load()["cases"]}
    kind = "long" if "long" in Path(mp4).name else "short"
    if kind == "short": ids = [Path(mp4).stem.rsplit("-", 1)[1]]
    else: ids = MV.LONG_IDS
    todo = MV.pick(kind, ids, allc)
    def voice(text, _): said.append(text); return np.full(MV.SR, .1, np.float32)
    segs, _, _, _ = MV.plan(todo, MV.Look(kind), voice)
    if kind == "short" or not cases or cases >= len(todo): return said, None
    n = sum(s["kind"] == "intro" or s.get("idx", 99) < cases for s in segs)  # one spoken sentence per segment, the "think" one included
    return said[:n], json.loads(Path(mp4).with_suffix(".json").read_text(encoding="utf-8"))["chapters"][cases][0]


def differences(said, heard):
    """[(result, script words, heard words, sentence, second)] from the sentences and [(word, second)]."""
    import say_map, voice_words as V
    sound = lambda t: V.phones(V.phonemes(say_map.say(re.sub(r"\b(1[1-9]|20)\d\d\b", lambda m: say_map.year(m[0]), t)), V.GB), True) if t else ()
    a = [(w, k, s) for s in said for w, k in tokens(s)]; b = [(w, k, t) for x, t in heard for w, k in tokens(x)]
    rows = []
    for op, i, j, m, n in difflib.SequenceMatcher(None, [x[1] for x in a], [x[1] for x in b], autojunk=False).get_opcodes():
        if op == "equal": continue
        want, got = " ".join(x[0] for x in a[i:j]), " ".join(x[0] for x in b[m:n])
        p, q = ([(s, t and "\u02c8") for s, t in sound(x)] for x in (want, got))  # which word is stressed depends on the words around it
        glued = "".join(x[1] for x in a[i:j]) == "".join(x[1] for x in b[m:n])  # "glass house" for "Glasshouse"
        same = glued or p and q and V.distance(p, q) <= SAME
        at = b[min(m, len(b) - 1)][2] if b else 0
        rows.append(("same sound" if same else "misheard", want, got, a[min(i, len(a) - 1)][2], round(at, 1)))
    return rows, len(a)


def listen(mp4, model, end=None):
    """[(word, second)] heard in the file, up to `end` seconds."""
    cmd = ["ffmpeg", "-loglevel", "error", "-i", str(mp4), *(["-t", str(end)] if end else []), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    segs, _ = model.transcribe(x, language="en", word_timestamps=True, condition_on_previous_text=False, beam_size=5)
    return [(w.word.strip(), w.start) for s in segs for w in s.words]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--out", required=True)
    ap.add_argument("--models", default="small.en,medium.en"); ap.add_argument("--cases", type=int, default=1); a = ap.parse_args()
    from faster_whisper import WhisperModel
    out = [["file", "model", "second", "result", "script", "heard", "sentence"]]
    for name in a.models.split(","):
        model = WhisperModel(name, device="cpu", compute_type="int8")
        for f in a.files:
            said, end = script(f, a.cases); heard = listen(f, model, end); rows, n = differences(said, heard)
            bad = [r for r in rows if r[0] == "misheard"]
            print(f"\n== {Path(f).name}, {name}: {n} words in the script, {len(heard)} heard, {len(bad)} places misheard, {len(rows) - len(bad)} written differently but the same sound")
            print("heard: " + " ".join(w for w, _ in heard), flush=True)
            for r, want, got, s, t in rows:
                out.append([Path(f).name, name, str(t), r, want, got, s]); print("\t".join(out[-1]), flush=True)
    Path(a.out).write_text("\n".join("\t".join(r) for r in out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
