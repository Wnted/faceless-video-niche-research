"""Validate fact scripts in scripts/facts/queue (used by the weekly Claude writer).

python src/check_scripts.py          -> checks every queued script, prints queue size, exits 1 on errors
python src/check_scripts.py --channel motivation -> same for scripts/motivation/queue
python src/check_scripts.py --titles -> also prints all used titles (queue + done) to avoid repeats

Facts writer rules (Shorts are 25-45 s, retention decides reach):
- 3-5 lines, 60-110 words in total (hook + lines). No cta needed for facts (it is not spoken in Shorts).
- Hook = the single most shocking concrete claim, under 1.5 s of speech (about 4-7 words), e.g. "An octopus has three hearts."
  Never "X facts that sound fake. Here's why." Then the strongest remaining facts, best first.
- Every line has "visual" (and optionally "visual2"): concrete stock clip search terms that show exactly what the line says
  (e.g. "shark teeth", not "ocean"). Long lines are cut into 2 clips, so visual2 should show a different matching shot.
- Topic angles to rotate in: human body, everyday objects explained, forbidden/banned places, "could you survive...",
  plus animals, space, ocean, history, food, geography.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CH = sys.argv[sys.argv.index("--channel") + 1] if "--channel" in sys.argv else "facts"
QUEUE, DONE = ROOT / "scripts" / CH / "queue", ROOT / "scripts" / CH / "done"
# (lines, words); facts_ja counts characters (no spaces in Japanese; ~6-7 chars per second at speed 1.0)
LIMITS = {"facts": ((3, 5), (60, 110)), "facts_es": ((3, 5), (55, 115)), "facts_ja": ((3, 5), (110, 290)),
          "motivation": ((5, 9), (60, 150))}[CH]
HOOK_MAX = 16 if CH == "facts_ja" else 40  # on-screen hook_text characters
# Motivation scripts must vary in structure (YouTube demonetizes samey template videos):
# quote = one public-domain quote explained, list = "Marcus Aurelius on X" with 3 points, story = the author's life + lesson.
# Quotes must use public-domain wording only (Long/Casaubon Marcus, Gummere Seneca letters, Stewart Seneca essays,
# Long/Carter/Higginson Epictetus). Never Hays, Robin Campbell, Holiday or other modern translations.
FORMATS = ("quote", "list", "story")


def words(s):
    if CH == "facts_ja":
        return sum(1 for c in s.get("hook", "") + "".join(l["text"] for l in s.get("lines", [])) if not c.isspace() and c not in "、。！？「」")
    return len((s.get("hook", "") + " " + " ".join(l["text"] for l in s.get("lines", [])) + (" " + s.get("cta", "") if not CH.startswith("facts") else "")).split())


def check(path):
    errs = []
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"bad JSON: {e}"]
    for k in ("id", "topic", "title", "hook", "hook_text", "lines") + (() if CH.startswith("facts") else ("cta",)):
        if not s.get(k):
            errs.append(f"missing {k}")
    if s.get("id") and s["id"] != path.stem:
        errs.append(f"id {s['id']!r} != file name {path.stem!r}")
    lines = s.get("lines", [])
    if not LIMITS[0][0] <= len(lines) <= LIMITS[0][1]:
        errs.append(f"{len(lines)} lines (want {LIMITS[0][0]}-{LIMITS[0][1]})")
    for i, l in enumerate(lines, 1):
        if not l.get("text") or not l.get("visual"):
            errs.append(f"line {i} needs text and visual")
    if CH == "motivation" and s.get("format") not in FORMATS:
        errs.append(f"format must be one of {FORMATS}")
    if len(s.get("hook_text", "")) > HOOK_MAX:
        errs.append(f"hook_text over {HOOK_MAX} chars")
    n = words(s)
    if not LIMITS[1][0] <= n <= LIMITS[1][1]:
        errs.append(f"{n} words (want {LIMITS[1][0]}-{LIMITS[1][1]})")
    return errs


def main():
    files = sorted(QUEUE.glob("*.json"))
    bad = 0
    titles = {}
    for f in files + sorted(DONE.glob("*.json")):
        try:
            t = json.loads(f.read_text()).get("title", "").strip().lower()
        except Exception:
            continue
        if t in titles:
            print(f"{f.name}: duplicate title of {titles[t]}"); bad += 1
        titles[t] = f.name
    for f in files:
        e = check(f)
        if e:
            bad += 1; print(f"{f.name}: " + "; ".join(e))
    if CH == "motivation":
        fm = []
        for f in files:
            try:
                fm.append(json.loads(f.read_text(encoding="utf-8")).get("format"))
            except Exception:
                fm.append(None)
        run = 1
        for i in range(1, len(fm)):
            run = run + 1 if fm[i] == fm[i - 1] else 1
            if run > 3:
                bad += 1; print(f"{files[i].name}: 4+ {fm[i]!r} scripts in a row, mix formats")
        if len(files) >= 6 and len(set(fm) & set(FORMATS)) < 3:
            bad += 1; print("queue needs all 3 formats (quote, list, story)")
    ids = [int(f.stem) for f in files + sorted(DONE.glob("*.json")) if f.stem.isdigit()]
    print(f"queue: {len(files)} scripts, next free id: {max(ids, default=0) + 1:03d}, errors: {bad}")
    if "--titles" in sys.argv:
        print("used titles:", "; ".join(sorted(titles)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
