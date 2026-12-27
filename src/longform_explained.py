"""One-topic 16:9 explained video ("the hidden story behind something you use every day"), 9-12 min, chapters.

Reads scripts/longform_explained/queue/<id>.json (see check_scripts.py --kind explained). Each chapter is rendered with
facts.build (Kokoro voice, landscape stock clips, a cut every 3-5 s, chapter title card) and the parts are concatenated.
State: state/longform_explained.json (ids already uploaded). Writes out/explained-<id>-<stamp>.mp4/.jpg/.json for upload_youtube.py.
--test: first 2 chapters only, no state change.  --dry: whole video, no state change (may re-use used scripts).  --id 001: pick one.
"style": "scene" scripts (second-person "What your brain does when ..." videos, 7-9 min) render with scene.py: one blurred
still per ~30 s, sentence box with a yellow karaoke word, voice speed 0.8; a chapter that fails falls back to facts.build.
The picker (pick) skips used ids, takes the lowest "order" first (no order = 1000, then id) and alternates styles: the next
script of the other style than the last upload, else the first one left. Optional "post_from" / "post_until" (UTC, same rule as
the facts Shorts): never made outside that window, and inside it a dated script goes first, whatever its order or style.
Second fact check: a script whose "fact_check" says pass 1 waits (needs_check) until another session has opened the sources and
set pass 2 and "by". A script without a "fact_check" field is not held back.
Thumbnail: thumbs.py style "subject": the script's "thumb_subject" (a picture in assets/thumb_subjects) or else a frame of its
"thumb_clips" (specs as in clip_source.py, first that works), with "thumb_text" (0-3 words). A --dry or --test run stops at the start
when a script has neither; a live run uses the old words_portrait style over the first still of the video and logs a warning.
"""
import argparse, datetime as dt, json, random, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import facts, thumbs, visual_gate, render as R
from make_video import tts_factory

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "scripts" / "longform_explained" / "queue"
STATE = ROOT / "state" / "longform_explained.json"
VOICES = ["am_michael", "bf_emma", "am_adam"]
GRADE = "eq=brightness=-0.05:saturation=1.1"
TAGS = ["explained", "history", "hidden history", "how it works", "everyday objects", "documentary", "did you know",
        "invention history", "education"]


def labels(sc):
    """(tags, hashtags). Scene scripts are about the reader's own body or mind: only their own tags plus neutral ones."""
    own = sc.get("tags", [])
    if sc.get("style") != "scene": return TAGS + own, "#explained #history #didyouknow #education"
    topic = str(sc.get("topic", "")).lower()
    kind = ["psychology"] if "brain" in topic or "mind" in topic else ["human body"] if "body" in topic else []
    hashes = [re.sub(r"\W", "", t.lower()) for t in own]
    return list(dict.fromkeys(own + ["explained", *kind, "science", "education"])), " ".join("#" + h for h in dict.fromkeys(hashes[:3] or ["explained"]))


def ts(sec):
    sec = int(sec); return f"{sec // 60}:{sec % 60:02d}"


def thumbnail(path, title, rng):
    im = R.gradient((12, 18, 40), (90, 30, 40), rng).resize((1280, 720)).convert("RGB"); d = ImageDraw.Draw(im)
    f, lines = R.wrap(d, title.upper(), "Black", 120, 1120, 3)
    y = 360 - len(lines) * f.size * 1.18 / 2
    R.center_text(d, lines, f, 640, y, (255, 230, 0), stroke=10, stroke_fill=(0, 0, 0))
    f2 = R.font("Black", 60); d.text((640, 640), "THE HIDDEN STORY", font=f2, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    im.save(path, quality=92)


def chapter_script(sc, i, ch):
    """One facts.build script per chapter. Chapter 1 opens with the video hook; later ones with the spoken heading."""
    own = {"topic": sc.get("topic"), "lines": ch["lines"], **{k: sc[k] for k in ("maps", "cards") if sc.get(k)}}  # clips "map:<key>" and "card:<key>" look here
    if i == 0:
        return {**own, "hook": sc["hook"], "hook_text": sc.get("hook_text") or sc["title"].upper()}
    return {**own, "hook": ch["heading"] + ".", "hook_text": ch["heading"].upper()}


def needs_check(sc):
    """True when the script itself says that its second fact check is still open."""
    return "fact_check" in sc and not facts.second_checked(sc)


def pick(scripts, used, made, now):
    """The script to make now, or None. used = ids already uploaded, made = state records (the last one gives the style to alternate from)."""
    left = [(facts.date_gate(s, now), s) for s in scripts if s["id"] not in used and not needs_check(s)]
    left = sorted((x for x in left if x[0] in ("open", "due")), key=lambda x: (x[1].get("order", 1000), x[1]["id"]))
    due = [s for g, s in left if g == "due"]
    if due: return min(due, key=lambda s: str(s.get("post_until") or "9999"))  # the window that closes first
    left = [x for x in left if not visual_gate.unpicked_long(x[1])] or left  # searched clips often show the wrong thing: only when nothing else is left
    last = made[-1].get("style", "explained") if made else "scene"  # explained goes first
    return next((s for _, s in left if s.get("style", "explained") != last), left[0][1] if left else None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry", action="store_true"); ap.add_argument("--id", default="")
    a = ap.parse_args()
    used = json.loads(STATE.read_text()) if STATE.exists() else {"used": [], "made": []}
    files = sorted(QUEUE.glob("*.json"))
    scripts = [json.loads(p.read_text(encoding="utf-8")) for p in files]
    if a.id: sc = next((s for s in scripts if s["id"] == a.id), None)  # one named script, used or dated or not
    elif a.test: sc = next((s for s in scripts if s.get("style") == "scene"), scripts[0] if scripts else None)  # smoke the new renderer
    else: sc = pick(scripts, [] if a.dry else used["used"], used.get("made", []), dt.datetime.now(dt.timezone.utc))
    if not (a.test or a.dry):
        wait = [s["id"] for s in scripts if s["id"] not in used["used"] and needs_check(s)]
        if wait: print("waiting for the second fact check, not made:", ", ".join(wait))
        if sc and needs_check(sc): sc = None  # also when it was named with --id
    if not sc:
        print("no unused explained scripts - skipping this run"); return
    strict = a.test or a.dry
    if strict: thumbs.check_subject(sc.get("thumb_subject") or sc.get("thumb_clips"), sc.get("thumb_text"))  # now, not after the render
    is_scene = sc.get("style") == "scene"
    chs = sc["chapters"][:2] if a.test else sc["chapters"]
    seed = random.randrange(10**9); rng = random.Random(seed); voice = rng.choice(VOICES)
    tts = tts_factory(0.8 if is_scene else 1.0)
    out = ROOT / a.out; out.mkdir(exist_ok=True); tmp = Path(tempfile.mkdtemp())
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    parts, chapters, t, clean = [], [], 0.0, None
    for i, ch in enumerate(chs):
        p = tmp / f"p{i}.mp4"
        d = None
        if is_scene:
            try:
                import scene
                d = scene.build(chapter_script(sc, i, ch), voice, p, tts, seed + i, heading=ch["heading"] if i else None,
                                part=(i + 1, len(sc["chapters"])))
                if i == 0: clean = scene.LAST_FRAME
            except Exception as e:
                print(f"scene chapter {i} failed, normal render instead:", str(e)[:200])
        if d is None:
            d = facts.build(chapter_script(sc, i, ch), voice, i, p, tts, seed + i, badge=None, grade=GRADE, size=(1920, 1080), cta=False)
            if i == 0: clean = getattr(facts, "LAST_FRAME", None)  # hook clip still without captions, for the thumbnail
        chapters.append((t, ch["heading"])); parts.append(p); t += d
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    base = f"explained-{sc['id']}-{stamp}"
    mp4, jpg = out / f"{base}.mp4", out / f"{base}.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(mp4)], check=True)
    thumb_style = thumbs.try_subject(jpg, sc.get("thumb_subject") or sc.get("thumb_clips"), sc.get("thumb_text"), tmp, strict=strict)
    if not thumb_style:  # live run without a subject: the old style, never lose the upload
        thumb_style = thumbs.safe_make(jpg, sc.get("thumb_text") or sc["title"], thumbs.pick_style(), mp4, None, seed, tmp, thumb_text=sc.get("thumb_text"), frame=clean)
    if not thumb_style: thumbnail(jpg, sc.get("thumb_text") or sc["title"], np.random.default_rng(seed))
    cr = facts.credit(); tags, hashes = labels(sc)
    desc = (sc.get("description", sc["hook"]) + "\n\nChapters:\n" + "\n".join(f"{ts(s)} {h}" for s, h in chapters)
            + "\n\nNew explained videos every week, plus daily Shorts. Subscribe so you don't miss one.\n\n"
            + ("Sources: " + "; ".join(sc["sources"]) + "\n\n" if sc.get("sources") else "") + (cr + "\n\n" if cr else "")
            + hashes)
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": sc["title"][:100], "alt_title": sc.get("alt_title", ""), "description": desc, "category": "Education",
            "seed": seed, "arms": {"voice": voice, "format": "longform_scene" if is_scene else "longform_explained", "script": sc["id"], "pinned": facts.CS.pin_arm(sc), **({"thumb_style": thumb_style} if thumb_style else {})}, "duration": round(t, 1),
            "chapters": [[round(s, 1), h] for s, h in chapters], "tags": tags,
            "tiktok_caption": sc["title"] + " #explained #didyouknow"}
    (out / f"{base}.json").write_text(json.dumps(meta, indent=2))
    if not (a.test or a.dry):
        used["used"].append(sc["id"])
        used["made"].append({"id": sc["id"], "title": sc["title"], "style": sc.get("style", "explained"), "created": dt.datetime.now(dt.timezone.utc).isoformat()})
        STATE.write_text(json.dumps(used, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "chapters": len(chapters), "title": sc["title"]}))


if __name__ == "__main__":
    main()
