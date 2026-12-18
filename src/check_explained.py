"""Validate explained long-form scripts in scripts/longform_explained/queue (also: check_scripts.py --kind explained).

Rules: 1,500-2,000 words (hook + all lines), >= 5 chapters, every line has text and visual (visual2 recommended),
hook 25-60 words, title/topic/id present, id == file name, no duplicate titles, no dashes in spoken text.
<<<<<<< HEAD
"style": "scene" (second-person body/brain videos, scene.py, voice 0.8, ~2.6 words/s): 1,250-1,650 words = 8-10 min (8+ min allows mid-roll ads), >= 4 chapters,
title = a state the viewer is in ("What Your Brain Does When You Can't Sleep"), hook puts the viewer in that scene
("It's 2 am and you're wide awake."), no intro; write to "you"; one calm sentence at a time.
=======
"alt_title" (recommended): a second title with a different angle (curiosity question vs payoff), used once by funnel.py
if the video has fewer views than the channel's long-form median after 6 days.
>>>>>>> pacer/longform-retitle
Facts must come from reputable sources: list them in "sources" (>= 2).
"thumb_text": 2-4 words, the consequence or payoff (not the title), e.g. "47 FACTORIES ONE LETTER"; the words_portrait
thumbnail shows them huge with the last long word in red or yellow. Short words fit best (max 2 lines at 55 % width).
"""
import json, sys
from pathlib import Path

QUEUE = Path(__file__).resolve().parent.parent / "scripts" / "longform_explained" / "queue"


def words(s):
    return len((s.get("hook", "") + " " + " ".join(l.get("text", "") + " " for c in s.get("chapters", []) for l in c.get("lines", []))).split())


def check(path):
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"bad JSON: {e}"]
    errs = [f"missing {k}" for k in ("id", "topic", "title", "hook", "chapters") if not s.get(k)]
    if s.get("id") and s["id"] != path.stem: errs.append(f"id {s['id']!r} != file name {path.stem!r}")
    chs = s.get("chapters", [])
    scene = s.get("style") == "scene"
    lo, hi, min_ch = (1250, 1650, 4) if scene else (1500, 2000, 5)
    if s.get("style") not in (None, "explained", "scene"): errs.append("style must be explained or scene")
    if len(chs) < min_ch: errs.append(f"{len(chs)} chapters (want >= {min_ch})")
    if s.get("thumb_text") and not 1 <= len(str(s["thumb_text"]).split()) <= 5: errs.append("thumb_text must be 1-5 words (2-4 best)")
    for i, c in enumerate(chs, 1):
        if not c.get("heading"): errs.append(f"chapter {i} needs heading")
        if not c.get("lines"): errs.append(f"chapter {i} has no lines")
        for j, l in enumerate(c.get("lines", []), 1):
            if not l.get("text") or not l.get("visual"): errs.append(f"chapter {i} line {j} needs text and visual")
            if any(x in l.get("text", "") for x in ("—", "–", " - ")): errs.append(f"chapter {i} line {j} has a dash")
    if not 25 <= len(s.get("hook", "").split()) <= 60: errs.append("hook should be 25-60 words (about 15 s)")
    if len(s.get("sources", [])) < 2: errs.append("list >= 2 sources")
    n = words(s)
    if not lo <= n <= hi: errs.append(f"{n} words (want {lo}-{hi})")
    return errs


def main():
    files = sorted(QUEUE.glob("*.json")); bad, titles = 0, {}
    for f in files:
        e = check(f)
        try:
            t = json.loads(f.read_text(encoding="utf-8")).get("title", "").lower()
            if t in titles: e.append(f"duplicate title of {titles[t]}")
            titles[t] = f.name
        except Exception: pass
        if e: bad += 1
        print(f"{f.name}: " + ("; ".join(e) if e else f"ok, {words(json.loads(f.read_text(encoding='utf-8')))} words"))
    print(f"explained queue: {len(files)} scripts, errors: {bad}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
