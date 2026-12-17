"""Weekly 16:9 long-form facts video for the Facts channel (~10 min, chapters, thumbnail).

Re-cuts 8+ already-posted facts scripts (scripts/facts/done) as widescreen chapters with fresh landscape footage.
No new writing needed. State: state/longform_facts.json (script ids used). Exits quietly if too few new scripts.
Writes out/longfacts-<stamp>.mp4/.jpg/.json for upload_youtube.py.  --test: 2 scripts, no state change.
"""
import argparse, datetime as dt, json, random, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import facts, render as R
from make_video import tts_factory

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state/longform_facts.json"
MAX_SEC = 14 * 60  # unverified channels cap uploads at 15 min
HOOKS = ["Facts That Sound Fake But Are True", "Mind-Blowing Facts You Didn't Know",
         "Facts That Will Change How You See the World", "Insane Facts to Fall Asleep To"]
VOICES = ["am_michael", "bf_emma", "am_adam"]


def thumbnail(path, n, hook, rng):
    im = R.gradient((15, 15, 35), (70, 20, 90), rng).resize((1280, 720)).convert("RGB"); d = ImageDraw.Draw(im)
    d.text((640, 250), str(n), font=R.font("Black", 260), fill=(255, 230, 0), anchor="mm", stroke_width=14, stroke_fill=(0, 0, 0))
    f, lines = R.wrap(d, hook.upper(), "Black", 84, 1180, 2)
    R.center_text(d, lines, f, 640, 430, (255, 255, 255), stroke=8, stroke_fill=(0, 0, 0)); im.save(path, quality=92)


def ts(sec):
    sec = int(sec); return f"{sec // 60}:{sec % 60:02d}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--min", type=int, default=8); ap.add_argument("--max", type=int, default=12)
    a = ap.parse_args()
    used = json.loads(STATE.read_text()) if STATE.exists() else {"used": [], "made": []}
    src = sorted((ROOT / "scripts/facts/done").glob("*.json"))
    if a.test: src = (src or []) + sorted((ROOT / "scripts/facts/queue").glob("*.json"))
    scripts = [json.loads(p.read_text()) for p in src]
    scripts = [s for s in scripts if a.test or s["id"] not in used["used"]]
    want_min, want_max = (2, 2) if a.test else (a.min, a.max)
    if len(scripts) < want_min:
        print(f"only {len(scripts)} new facts scripts (need {want_min}) - skipping this week"); return
    seed = random.randrange(10**9); rng = random.Random(seed)
    scripts = scripts[:want_max]
    voice, hook = rng.choice(VOICES), rng.choice(HOOKS)
    tts = tts_factory(1.0)
    out = ROOT / a.out; out.mkdir(exist_ok=True); tmp = Path(tempfile.mkdtemp())
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    parts, chapters, t, picked = [], [], 0.0, []
    for i, sc in enumerate(scripts):
        last = i == len(scripts) - 1
        sc = {**sc, "hook": sc["title"] + "." if i else f"{sc['title']}. Let's start.",
              "cta": "Subscribe for a new long fact video every week." if last else "Next up.",
              "hook_text": sc["title"].upper()}
        p = tmp / f"p{i}.mp4"
        d = facts.build(sc, voice, i, p, tts, seed + i, badge="FACT", size=(1920, 1080))
        if t + d > MAX_SEC and len(parts) >= want_min: break
        chapters.append((t, sc["title"])); parts.append(p); picked.append(sc); t += d
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    mp4, jpg = out / f"longfacts-{stamp}.mp4", out / f"longfacts-{stamp}.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(mp4)], check=True)
    n = sum(len(s["lines"]) for s in picked)
    thumbnail(jpg, n, hook, np.random.default_rng(seed))
    ep = len(used["made"]) + 1
    title = f"{n} {hook} | Compilation #{ep}"[:100]
    desc = (f"{n} facts in {len(picked)} chapters. Which one surprised you most? Tell us in the comments.\n\n"
            + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters)
            + "\n\nNew long fact videos every Wednesday and Saturday, plus daily Shorts. Subscribe so you don't miss it.\n\n"
            "#facts #funfacts #didyouknow #mindblowing #learn")
    arms = {"hook": hook, "voice": voice, "format": "longform_facts"}
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title, "description": desc, "category": "Facts",
            "seed": seed, "arms": arms, "duration": round(t, 1),
            "tags": ["facts", "fun facts", "did you know", "mind blowing facts", "interesting facts", "facts compilation",
                     "random facts"] + sorted({s.get("topic", "facts") + " facts" for s in picked}),
            "tiktok_caption": f"{hook} #facts #didyouknow"}
    (out / f"longfacts-{stamp}.json").write_text(json.dumps(meta, indent=2))
    if not a.test:
        used["used"] += [s["id"] for s in picked]
        used["made"].append({"ep": ep, "title": title, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
        STATE.write_text(json.dumps(used, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}))


if __name__ == "__main__":
    main()
