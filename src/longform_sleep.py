"""60-90 min "facts to fall asleep to" 16:9 compilation (lf_len arm option "sleep"; longform_facts.py is "std").

Every posted or parked facts script (scripts/facts/done + parked, oldest first), one chapter each: a title card with the
script's title, then the lines read slowly (voice speed 0.9), no word captions, no whoosh, calm dark grade.
Skips (exit 0) until the scripts fill MIN_SEC. Meant to run once a month (watch hours: one 70-min view = 7 views of a 10-min video).
Writes out/sleep-<stamp>.mp4/.jpg/.json for upload_youtube.py; state/longform_sleep.json keeps the made list.
--test: 2 chapters, no state.  --min-sec / --max-sec override the length window.
"""
import argparse, datetime as dt, json, random, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import facts, thumbs, render as R
from longform_facts import cached, ts

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "longform_sleep.json"
MIN_SEC, MAX_SEC = 3600, 5400
VOICES = ["bf_emma", "am_michael", "af_heart"]
GRADE = "eq=brightness=-0.14:saturation=0.8:contrast=1.02"
INTRO = "Get comfortable and relax. Here are {k} calm stories about the world around you. Close your eyes whenever you like."


def pool():
    load = lambda d: [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "scripts/facts" / d).glob("*.json"))]
    seen, out = set(), []
    for s in load("done") + load("parked"):
        if s.get("id") not in seen and s.get("lines"): seen.add(s.get("id")); out.append(s)
    return out


def chapter(sc):
    """Title card = the script's title (spoken as the chapter heading); the hook becomes the first line."""
    lines = [{"text": sc["hook"], "visual": facts.hook_visual(sc)}] + sc["lines"]
    return {"topic": sc.get("topic"), "title": sc["title"], "hook": sc["title"].rstrip(".?!") + ".",
            "hook_text": sc["title"].upper(), "hook_visual": facts.hook_visual(sc), "lines": lines}


def est(sc, tts, voice):
    return sum(len(tts(x, voice)) / R.SR + 0.25 for x in [sc["hook"]] + [l.get("say") or l["text"] for l in sc["lines"]])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--min-sec", type=float, default=MIN_SEC); ap.add_argument("--max-sec", type=float, default=MAX_SEC)
    a = ap.parse_args()
    from make_video import tts_factory
    seed = random.randrange(10**9); rng = random.Random(seed); voice = rng.choice(VOICES)
    tts = cached(tts_factory(0.9))
    scripts = pool(); rng.shuffle(scripts)  # different order every month
    lo, hi = (0, 1e9) if a.test else (a.min_sec, a.max_sec)
    picked, t = [], 8.0
    for sc in scripts:
        d = est(chapter(sc), tts, voice)
        if t + d > hi: continue
        picked.append(sc); t += d
        if (a.test and len(picked) >= 2) or t >= hi - 60: break
    if t < lo:
        print(f"sleep compilation: only {t / 60:.0f} min from {len(scripts)} done + parked facts scripts, need {lo / 60:.0f} - skipping"); return
    out = ROOT / a.out; out.mkdir(exist_ok=True); tmp = Path(tempfile.mkdtemp())
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    kw = dict(badge=None, grade=GRADE, size=(1920, 1080), cta=False, captions=False, whoosh=False)
    intro = {"topic": "calm", "hook": INTRO.format(k=len(picked)), "hook_text": "FACTS TO FALL ASLEEP TO",
             "hook_visual": "night sky stars", "lines": [{"text": "Let's begin.", "visual": "calm ocean waves night"}]}
    parts, chapters, t = [tmp / "intro.mp4"], [(0.0, "Intro")], 0.0
    t += facts.build(intro, voice, 0, parts[0], tts, seed, **kw)
    clean = getattr(facts, "LAST_FRAME", None)
    for i, sc in enumerate(picked):
        p = tmp / f"p{i}.mp4"
        try:
            d = facts.build(chapter(sc), voice, i, p, tts, seed + i + 1, **kw)
        except Exception as e:  # one bad chapter never kills a 2-hour render
            print("chapter skipped:", sc.get("id"), str(e)[:150]); continue
        chapters.append((t, sc["title"])); parts.append(p); t += d
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    mp4, jpg = out / f"sleep-{stamp}.mp4", out / f"sleep-{stamp}.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(mp4)], check=True)
    mins = round(t / 60)
    thumbs.safe_make(jpg, "Facts to fall asleep to", "words_portrait", mp4, None, seed, tmp,
                     thumb_text=f"{mins} MINUTES OF CALM", frame=clean)
    title = f"{len(picked)} Fascinating Facts to Fall Asleep To ({mins} min, no music)"[:100]
    desc = (f"Relax and drift off to {len(picked)} calm, true stories about everyday things, read slowly. No music, no loud sounds.\n\n"
            "Chapters:\n" + "\n".join(f"{ts(s)} {h}" for s, h in chapters)
            + "\n\nNew facts every day on this channel.\n\n" + (facts.credit() + "\n\n" if facts.credit() else "")
            + "#sleep #facts #relax #asmr #bedtime")
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title, "description": desc, "category": "Education",
            "seed": seed, "arms": {"voice": voice, "format": "longform_sleep", "lf_len": "sleep", "thumb_style": "words_portrait"},
            "duration": round(t, 1), "chapters": [[round(s, 1), h] for s, h in chapters],
            "tags": ["facts to fall asleep to", "sleep", "facts", "relaxing", "bedtime stories", "calm", "did you know"],
            "tiktok_caption": "Facts to fall asleep to #sleep #facts"}
    (out / f"sleep-{stamp}.json").write_text(json.dumps(meta, indent=2))
    if not a.test:
        st = json.loads(STATE.read_text()) if STATE.exists() else {"made": []}
        st["made"].append({"title": title, "minutes": mins, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
        STATE.write_text(json.dumps(st, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "chapters": len(chapters), "title": title}))


if __name__ == "__main__":
    main()
