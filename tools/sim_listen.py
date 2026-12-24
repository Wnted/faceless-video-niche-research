"""Listens to finished simulated what-if Shorts: free offline speech-to-text models write down what they hear in the mp4 (voice, sounds and ticks
together), and every word that differs from the script is listed with its time. Nobody listens here, and the record says so.

python tools/sim_listen.py out/sim-001.mp4 [...] --out out [--models small.en,medium.en]      writes out/<id>-heard.json
python src/sim_core.py --heard sim-001 out/sim-001-heard.json                                 stores it in the script
Needs ffmpeg and faster-whisper (pip). Compares with tools/voice_listen.py: "same sound" = another spelling of (nearly) the same sounds, like
"meters" and "metres"; "misheard" = really different words.
"""
import argparse, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import voice_listen as VL


def spoken(script): return [script["hook"]] + [x["text"] for x in script["lines"]]


def result(name, said, heard):
    """One model's part of the report from the spoken sentences and [(word, second)]."""
    rows, n = VL.differences(said, heard); bad = [r for r in rows if r[0] == "misheard"]
    return {"name": name, "words": n, "misheard_words": sum(max(1, len(r[1].split())) for r in bad), "same_sound": len(rows) - len(bad),
            "misheard": [{"second": r[4], "script": r[1], "heard": r[2]} for r in bad], "text": " ".join(w for w, _ in heard)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--out", default="out"); ap.add_argument("--models", default="small.en,medium.en"); a = ap.parse_args()
    from faster_whisper import WhisperModel
    import sim_core as C
    rep = {f: {"file": Path(f).name, "sha256": hashlib.sha256(Path(f).read_bytes()).hexdigest(), "models": []} for f in a.files}
    for name in a.models.split(","):
        model = WhisperModel(name, device="cpu", compute_type="int8")
        for f in a.files:
            s = json.loads((C.QUEUE / f"{Path(f).stem}.json").read_text(encoding="utf-8")); m = result(f"faster-whisper {name}", spoken(s), VL.listen(f, model)); rep[f]["models"].append(m)
            print(f"{Path(f).stem} {name}: {m['words']} words, {len(m['misheard'])} places misheard, {m['same_sound']} same sound | " + "; ".join(f"{x['second']} s {x['script']!r} heard as {x['heard']!r}" for x in m["misheard"]) + f"\n    {m['text']}", flush=True)
    for f, x in rep.items(): (Path(a.out) / f"{Path(f).stem}-heard.json").write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
