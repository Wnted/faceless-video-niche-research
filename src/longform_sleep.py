"""60-90 min "facts to fall asleep to" 16:9 compilation (lf_len arm option "sleep"; longform_facts.py is "std").

Every posted or parked facts script (scripts/facts/done + parked, oldest first), one chapter each: a title card with the
script's title, then the lines read slowly (voice speed 0.9), no word captions, no whoosh, calm dark grade.
Skips (exit 0) until the scripts fill MIN_SEC. Meant to run once a month (watch hours: one 70-min view = 7 views of a 10-min video).
Writes out/sleep-<stamp>.mp4/.jpg/.json for upload_youtube.py; state/longform_sleep.json keeps the made list.
--test: 2 chapters, no state.  --min-sec / --max-sec override the length window.
Sleep episodes first: scripts/sleep/*.md (one calm 60-75 min topic each, format in load_episode) are used once each,
oldest file first; the done + parked Shorts mix is the fallback when every episode has been used.
"""
import argparse, datetime as dt, json, random, re, subprocess, sys, tempfile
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


SLEEP_DIR = ROOT / "scripts" / "sleep"
GAP = 1.4  # seconds of quiet after each line in a sleep episode
EP_MIN = 2400  # a written episode under 40 min is skipped (falls back to the mix)
PART = 6  # lines per ffmpeg render: facts.build opens every clip at once, so a 30-line chapter in one call runs out of memory


def load_episode(path):
    """'# Title', then '## Chapter' blocks: a 'visuals: a, b, c' line (Pexels search terms) and plain paragraphs.
    Each paragraph is split into lines of 1-2 sentences; visuals cycle through the chapter's list."""
    ep = {"id": path.stem, "title": "", "chapters": []}
    cur = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        ln = raw.strip()
        if ln.startswith("## "):
            cur = {"title": ln[3:].strip(), "visuals": [], "paras": []}; ep["chapters"].append(cur)
        elif ln.startswith("# "):
            ep["title"] = ln[2:].strip()
        elif cur is not None and ln.lower().startswith("visuals:"):
            cur["visuals"] = [v.strip() for v in ln.split(":", 1)[1].split(",") if v.strip()]
        elif cur is not None and ln:
            cur["paras"].append(ln)
    chapters = []
    for c in ep["chapters"]:
        sents = [x for p in c["paras"] for x in re.split(r"(?<=[.!?])\s+", p) if x]
        lines, buf = [], ""
        for x in sents:  # pair short sentences so each clip lasts 6-15 s
            buf = (buf + " " + x).strip()
            if len(buf) > 110:
                lines.append(buf); buf = ""
        if buf:
            lines.append(buf)
        vis = c["visuals"] or ["calm night sky"]
        lines = [{"text": t, "visual": vis[i % len(vis)]} for i, t in enumerate(lines)]
        if len(lines) < 2:
            continue
        chapters.append({"topic": "calm", "title": c["title"], "hook": c["title"].rstrip(".?!") + ".",
                         "hook_text": c["title"].upper(), "hook_visual": vis[0], "lines": lines})
    ep["chapters"] = chapters
    return ep


def next_episode():
    used = {m.get("episode") for m in (json.loads(STATE.read_text()).get("made", []) if STATE.exists() else [])}
    for p in sorted(SLEEP_DIR.glob("*.md")):
        if p.stem not in used:
            ep = load_episode(p)
            if ep["chapters"]:
                return ep
    return None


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


def est(sc, tts, voice, gap=0.25):
    return sum(len(tts(x, voice)) / R.SR + gap for x in [sc["hook"]] + [l.get("say") or l["text"] for l in sc["lines"]])


def as_chapter(sc):
    return {k: v for k, v in sc.items() if k != "_ready"} if sc.get("_ready") else chapter(sc)


def parts_of(ch):
    """Split a chapter into render parts of <= PART lines: the first keeps the chapter title card, the rest are plain
    continuations (their first line is spoken as the 'hook' seg, with no card). Yields (script, hook_card)."""
    groups = [ch["lines"][i:i + PART] for i in range(0, len(ch["lines"]), PART)]
    if len(groups) > 1 and len(groups[-1]) < 2:
        groups[-2] += groups.pop()
    yield dict(ch, lines=groups[0]), True
    for g in groups[1:]:
        yield {"topic": ch.get("topic"), "hook": g[0]["text"], "hook_visual": g[0]["visual"], "hook_text": "",
               "lines": g[1:]}, False


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--min-sec", type=float, default=MIN_SEC); ap.add_argument("--max-sec", type=float, default=MAX_SEC)
    a = ap.parse_args()
    try:
        import long_uploads
        if not a.test and not long_uploads.allowed("facts"):  # a 60+ min upload would be rejected: skip before a 1-hour render
            print("sleep: facts channel cannot upload > 15 min yet (state/long_uploads.json:", long_uploads.status("facts"), ") - skipping"); return
    except Exception as e: print("long upload status skipped:", str(e)[:200])
    from make_video import tts_factory
    seed = random.randrange(10**9); rng = random.Random(seed); voice = rng.choice(VOICES)
    ep = next_episode()
    tts = cached(tts_factory(0.85 if ep else 0.9))  # episodes: a touch slower, with a long breath after each line
    lo, hi = (0, 1e9) if a.test else (a.min_sec, a.max_sec)
    picked, t = [], 8.0
    if ep:  # a written sleep episode, in order, whole (its length was planned when it was written)
        chs = ep["chapters"][:2] if a.test else ep["chapters"]
        picked = [dict(c, _ready=True) for c in chs]
        t += sum(est(c, tts, voice, GAP) for c in picked)
        print(f"sleep episode {ep['id']}: {len(picked)} chapters, ~{t / 60:.0f} min")
        lo = 0  # an episode's length was planned when it was written; EP_MIN is its only floor
        if not a.test and t < EP_MIN:  # too short to be worth a sleep upload: never stall the monthly run on it
            print(f"sleep episode {ep['id']} is only {t / 60:.0f} min (< {EP_MIN / 60:.0f}), using the Shorts mix instead")
            ep, picked, t, lo = None, [], 8.0, a.min_sec
            tts = cached(tts_factory(0.9))
    if not ep:
        scripts = pool(); rng.shuffle(scripts)  # different order every month
        for sc in scripts:
            d = est(chapter(sc), tts, voice)
            if t + d > hi: continue
            picked.append(sc); t += d
            if (a.test and len(picked) >= 2) or t >= hi - 60: break
    if t < lo:
        print(f"sleep compilation: only {t / 60:.0f} min from {len(pool())} done + parked facts scripts, need {lo / 60:.0f} - skipping"); return
    out = ROOT / a.out; out.mkdir(exist_ok=True); tmp = Path(tempfile.mkdtemp())
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    kw = dict(badge=None, grade=GRADE, size=(1920, 1080), cta=False, captions=False, whoosh=False, gap=GAP if ep else 0.25, fast=True)  # fast: 1x zoompan, 10 s cuts, veryfast (backlog: renders took 1.5x realtime)
    hook = (f"Get comfortable and relax. Tonight: {ep['title'].lower()}, in {len(picked)} calm chapters. "
            "Close your eyes whenever you like.") if ep else INTRO.format(k=len(picked))
    intro = {"topic": "calm", "hook": hook, "hook_text": "FACTS TO FALL ASLEEP TO",
             "hook_visual": "night sky stars", "lines": [{"text": "Let's begin.", "visual": "calm ocean waves night"}]}
    parts, chapters, t = [tmp / "intro.mp4"], [(0.0, "Intro")], 0.0
    t += facts.build(intro, voice, 0, parts[0], tts, seed, **kw)
    clean = getattr(facts, "LAST_FRAME", None)
    for i, sc in enumerate(picked):
        start, done = t, []
        for j, (part, card) in enumerate(parts_of(as_chapter(sc))):
            p = tmp / f"p{i}_{j}.mp4"
            try:
                t += facts.build(part, voice, i, p, tts, seed + 1000 * i + j + 1, hook_card=card, **kw); done.append(p)
            except Exception as e:  # one bad part never kills a 2-hour render
                print("part skipped:", sc.get("id") or sc["title"], j, str(e)[:150])
        if done:
            chapters.append((start, sc["title"])); parts += done
        print(f"chapter {i + 1}/{len(picked)} done, {t / 60:.1f} min so far", flush=True)
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    mp4, jpg = out / f"sleep-{stamp}.mp4", out / f"sleep-{stamp}.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(mp4)], check=True)
    mins = round(t / 60)
    thumbs.safe_make(jpg, "Facts to fall asleep to", "words_portrait", mp4, None, seed, tmp,
                     thumb_text=f"{mins} MINUTES OF CALM", frame=clean)
    if ep:
        title = f"{ep['title']} | Calm Facts to Fall Asleep To ({mins} min, no music)"[:100]
        about = f"one calm, true story: {ep['title'].lower()}, told slowly in {len(picked)} chapters"
    else:
        title = f"{len(picked)} Fascinating Facts to Fall Asleep To ({mins} min, no music)"[:100]
        about = f"{len(picked)} calm, true stories about everyday things, read slowly"
    desc = (f"Relax and drift off to {about}. No music, no loud sounds.\n\n"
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
        st["made"].append({"title": title, "minutes": mins, "episode": ep["id"] if ep else None,
                           "created": dt.datetime.now(dt.timezone.utc).isoformat()})
        STATE.write_text(json.dumps(st, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "chapters": len(chapters), "title": title}))


if __name__ == "__main__":
    main()
