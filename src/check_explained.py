"""Validate explained long-form scripts in scripts/longform_explained/queue (also: check_scripts.py --kind explained).

Rules: 1,500-2,000 words (hook + all lines), >= 5 chapters, every line has text and visual (visual2 recommended),
hook 25-60 words, title/topic/id present, id == file name, no duplicate titles, no dashes in spoken text.
"style": "scene" (second-person body/brain videos, scene.py, voice 0.8, ~2.6 words/s): 1,250-1,650 words = 8-10 min (8+ min allows mid-roll ads), >= 4 chapters,
title = a state the viewer is in ("What Your Brain Does When You Can't Sleep"), hook puts the viewer in that scene
("It's 2 am and you're wide awake."), no intro; write to "you"; one calm sentence at a time.
"alt_title" (recommended): a second title with a different angle (curiosity question vs payoff), used once by funnel.py
if the video has fewer views than the channel's long-form median after 6 days.
Facts must come from reputable sources: list them in "sources" (>= 2).
"thumb_subject" (required): the one large object on the thumbnail, a thing everybody can name at the size of a phone. A picture in
assets/thumb_subjects or assets/thumb_subjects/quiz, named without .webp ("microwave", "volcano"), or a pinned clip ("px:123"). Another
one in every script of the queue. "thumb_text" (required): 1-3 true words, the consequence or payoff (not the title), e.g.
"BORN FROM RADAR"; huge, the last long word in yellow. src/thumbs.py draws both.
It may share at most ONE content word with the title: the title asks, the thumbnail adds something new.
New scripts (id 019 and up): no "Explained", "Compilation" or "#" in title or alt_title, and one "insight": a line with our own
calculation or conclusion that is not in the sources, as {"chapter": 5, "line": 12, "math": "63 / 6.36 = 9.9 times too thin"}
(1-based; the first line of chapter 1 is 1/1; "math" shows the working with numbers and "=").
"maps" / "cards" (optional): own drawings, used by a line as "clips": ["card:<key>", "card:<key>@2"]. Pin "hook_clips" on the first line of a
chapter for its spoken heading, else the heading uses up the first clip of that line.
"order" (number, optional): lower is made first (default 1000). "post_from" / "post_until" (UTC date or time, optional): the video is
only made inside that window. "length_test": true (only for a planned length test): 3,000-4,300 words, about 18-25 min.
A chapter has at most 310 words, the hook counted in the first one: the renderer holds one chapter in memory (about 15 GB for 270 words on a 16 GB runner).
"fact_check": {"date": "2026-12-23", "pass": 1, "note": ...}: written, but not checked by a second session. The picker never makes it.
A second session opens every page in "evidence", corrects the lines and sets {"pass": 2, "by": "who checked it", "changed": [...]}.
"evidence" (optional, for the fact checker; never spoken): [{"at": "2/3", "url": ..., "access": "opened" | "search excerpt"} or {"at": ..., "calc": ...}].
"""
import datetime as dt, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

NEW_FROM = 19  # rules for new scripts start at this id; 001 "The Hidden History of the Zipper, Explained" is already live
BANNED = re.compile(r"\b(explained|compilation)\b|#", re.I)
STOP = set("""a an the and or but if of in on at to for from by with through into over under up down out off as is are was were be been do does did
don't can't won't isn't it's you're you your yours it its he she they we our us me my this that these those there here what when where which who whom whose why
how not no never ever so than then just only very would could should will can may might about after before while get gets got have has had""".split())
ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "scripts" / "longform_explained" / "queue"
SUBJECTS = ROOT / "assets" / "thumb_subjects"


MAX_CHAPTER = 310  # words


def words(s):
    return len((s.get("hook", "") + " " + " ".join(l.get("text", "") + " " for c in s.get("chapters", []) for l in c.get("lines", []))).split())


def content_words(text):
    """Content words of a title or thumb_text, with plural s and -ing/-ed/-s endings cut so 'Speeds' matches 'Speed'."""
    out = set()
    for w in re.findall(r"[a-z0-9']+", str(text).lower().replace("\u2019", "'")):
        if w in STOP or w.removesuffix("'s") in STOP: continue
        w = w.removesuffix("'s"); out.add(re.sub(r"(ing|ed|es|s|e)$", "", w) if len(w) > 4 else w)
    return out


def subject_ok(spec):
    """Is there a picture? The same places as thumbs.find_subject (not imported: no Pillow in the writer workflow)."""
    specs = [spec] if isinstance(spec, str) else spec if isinstance(spec, list) else []
    return any(re.fullmatch(r"(px|pb):\d+", str(x)) or (re.fullmatch(r"[a-z0-9_/]+", str(x)) and any((d / f"{x}.webp").is_file() for d in (SUBJECTS, SUBJECTS / "quiz"))) for x in specs)


def pictures(spec):
    """What a thumb_subject shows, one entry per name: "brain", "quiz/brain" and ["brain"] are the same picture."""
    out = set()
    for x in [spec] if isinstance(spec, str) else spec if isinstance(spec, list) else []:
        files = [d / f"{x}.webp" for d in (SUBJECTS, SUBJECTS / "quiz")]
        out.add(next((f.relative_to(SUBJECTS).as_posix().removesuffix(".webp") for f in files if f.is_file()), str(x)))
    return out


def utc(v):
    """Same reading as facts._utc (not imported: the writer workflow runs this checker without numpy and Pillow)."""
    d = dt.datetime.fromisoformat(str(v).strip().replace("Z", "+00:00"))
    return d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d.astimezone(dt.timezone.utc)


def check_dates(s):
    try:
        a, b = (utc(s[k]) if s.get(k) else None for k in ("post_from", "post_until"))
    except ValueError:
        return ["post_from / post_until: use YYYY-MM-DD or YYYY-MM-DDTHH:MM (UTC)"]
    return ["post_from is after post_until"] if a and b and a > b else []


def check_insight(s):
    x = s.get("insight")
    if not isinstance(x, dict): return ["needs an insight {chapter, line, math}: one own calculation or conclusion"]
    try:
        line = s["chapters"][x["chapter"] - 1]["lines"][x["line"] - 1] if x["chapter"] > 0 and x["line"] > 0 else None
    except (KeyError, IndexError, TypeError): line = None
    errs = [] if line else ["insight chapter/line does not exist"]
    if not (re.search(r"\d", str(x.get("math", ""))) and "=" in str(x.get("math", ""))): errs.append('insight needs "math" with numbers and "="')
    return errs


def check_fact_check(s):
    if "fact_check" not in s: return []
    fc = s["fact_check"]; p = fc.get("pass") if isinstance(fc, dict) else None
    if isinstance(p, bool) or not isinstance(p, int) or p < 1: return ["fact_check needs pass: 1 (first session) or 2 (checked by a second session)"]
    return ['fact_check pass 2 needs "by": who opened the sources'] if p >= 2 and not str(fc.get("by") or "").strip() else []


def check_drawn(s):
    """A clip "map:<key>" or "card:<key>" must stand in the script's own "maps" / "cards" (or, as "card:<id>/<key>", in that facts Short) and
    must be drawable, else the renderer searches a random clip instead."""
    errs, shown = [], set()
    for i, c in enumerate(s.get("chapters", []), 1):
        for j, l in enumerate(c.get("lines", []), 1):
            for spec in [str(x) for k in ("hook_clips", "clips") for x in ([l[k]] if isinstance(l.get(k), str) else l.get(k) or [])]:
                if not spec.strip().startswith(("map:", "card:")): continue
                m = re.fullmatch(r"(map|card):(?:([^@/]+)/)?([^@/]+)(@[23])?", spec)
                if not m: errs.append(f"chapter {i} line {j}: {spec} is not map:<key> or card:<key> with nothing, @2 or @3 behind it"); continue
                kind, f = m[1] + "s", next(iter(sorted((ROOT / "scripts" / "facts").glob(f"*/{m[2]}.json"))), None) if m[2] else None
                src = s if not m[2] else json.loads(f.read_text(encoding="utf-8")) if f else {}
                if not m[2]: shown.add((kind, m[3]))
                if m[3] not in (src.get(kind) or {}): errs.append(f'chapter {i} line {j} asks for {spec}, which is not in "{kind}"' + (f" of {m[2]}" if m[2] else ""))
    errs += [f'{k} "{n}" is not shown on any line' for k in ("maps", "cards") for n in s.get(k) or {} if (k, n) not in shown]
    if s.get("maps") or s.get("cards"):
        try:
            import fact_cards, map_scenes   # not in the writer workflow, which has no numpy and Pillow
        except ImportError: return errs
        errs += [f"{k[:-1]} {n}: {e}" for k, mod in (("maps", map_scenes), ("cards", fact_cards)) for n, d in (s.get(k) or {}).items() for e in mod.problems(d)]
    return errs


def check(path):
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"bad JSON: {e}"]
    errs = [f"missing {k}" for k in ("id", "topic", "title", "hook", "chapters") if not s.get(k)]
    if s.get("id") and s["id"] != path.stem: errs.append(f"id {s['id']!r} != file name {path.stem!r}")
    chs = s.get("chapters", [])
    scene = s.get("style") == "scene"
    lo, hi, min_ch = (1250, 1650, 4) if scene else (3000, 4300, 9) if s.get("length_test") is True else (1500, 2000, 5)
    if s.get("style") not in (None, "explained", "scene"): errs.append("style must be explained or scene")
    if len(chs) < min_ch: errs.append(f"{len(chs)} chapters (want >= {min_ch})")
    for k, c in enumerate(chs, 1):  # one ffmpeg graph per chapter: 230-280 words measured 14-15.5 GB, a 528-word chapter killed the runner
        w = len(((s.get("hook", "") if k == 1 else "") + " " + " ".join(l.get("text", "") for l in c.get("lines", []))).split())  # the hook is spoken in chapter 1
        if w > MAX_CHAPTER: errs.append(f"chapter {k} has {w} words (max {MAX_CHAPTER}), split it")
    if not isinstance(s.get("thumb_text"), str) or not 1 <= len(s["thumb_text"].split()) <= 3: errs.append("thumb_text must be 1-3 words")
    if not s.get("thumb_subject"): errs.append("missing thumb_subject: a picture in assets/thumb_subjects")
    elif not subject_ok(s["thumb_subject"]): errs.append(f"thumb_subject {s['thumb_subject']!r} is not in assets/thumb_subjects")
    shared = content_words(s.get("thumb_text", "")) & content_words(s.get("title", ""))
    if len(shared) > 1: errs.append(f"thumb_text repeats the title ({', '.join(sorted(shared))}); at most 1 shared content word")
    if str(s.get("id", "")).isdigit() and int(s["id"]) >= NEW_FROM:
        errs += [f"{k} may not contain Explained, Compilation or #" for k in ("title", "alt_title") if BANNED.search(str(s.get(k, "")))]
        errs += check_insight(s)
    if "order" in s and (isinstance(s["order"], bool) or not isinstance(s["order"], (int, float))): errs.append("order must be a number")
    errs += check_dates(s) + check_fact_check(s) + check_drawn(s)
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
    files = sorted(QUEUE.glob("*.json")); bad, titles, wait, subjects = 0, {}, [], {}
    for f in files:
        e = check(f)
        try:
            t = json.loads(f.read_text(encoding="utf-8")).get("title", "").lower()
            if t in titles: e.append(f"duplicate title of {titles[t]}")
            titles[t] = f.name
            for sub in sorted(pictures(json.loads(f.read_text(encoding="utf-8")).get("thumb_subject"))):
                if sub in subjects: e.append(f"thumb_subject {sub!r} is already used by {subjects[sub]}")
                subjects.setdefault(sub, f.name)
            fc = json.loads(f.read_text(encoding="utf-8")).get("fact_check")
            if isinstance(fc, dict) and fc.get("pass") == 1: wait.append(f.stem)
        except Exception: pass
        if e: bad += 1
        print(f"{f.name}: " + ("; ".join(e) if e else f"ok, {words(json.loads(f.read_text(encoding='utf-8')))} words"))
    import voice_check; voice_check.warn("explained")  # words the voice may read wrong: warnings only
    if wait: print("waiting for the second fact check (never made before it): " + ", ".join(wait))
    print(f"explained queue: {len(files)} scripts, errors: {bad}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
