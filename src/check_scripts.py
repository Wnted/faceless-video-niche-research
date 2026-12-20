"""Validate fact scripts in scripts/facts/queue (used by the weekly Claude writer).

python src/check_scripts.py          -> checks every queued script, prints queue size, exits 1 on errors
python src/check_scripts.py --channel motivation -> same for scripts/motivation/queue
python src/check_scripts.py --titles -> also prints all used titles (queue + done) to avoid repeats

Facts writer rules (Shorts are 25-45 s, retention decides reach):
- 3-5 lines, 60-110 words in total (hook + lines). No cta needed for facts (it is not spoken in Shorts).
  Exception: pattern "what_if" = 3-7 lines, 60-150 words (30-60 s).
  Exception: pattern "fix_chain" (EN facts / facts_psych) = 4-8 lines, aim 150-220 words (45-90 s, like the 4.8-6.8M winners; 85 is the hard minimum).
- Hook = the single most shocking concrete claim, under 1.5 s of speech (about 4-7 words), e.g. "An octopus has three hearts."
  Never "X facts that sound fake. Here's why." Then the strongest remaining facts, best first.
- Every line has "visual" (and optionally "visual2"): concrete stock clip search terms that show exactly what the line says
  (e.g. "shark teeth", not "ocean"). Long lines are cut into 2 clips, so visual2 should show a different matching shot.
- ONE FORMAT ONLY for channel facts (Jacob's decision 2026-12-18, from a 3,098-Shorts study: 77% of views come from
  a format viewers get in one second, repeated with a new idea each time): "the hidden story behind something you use
  every day". Every script is about one everyday object, food, habit or piece of tech (zipper, QR code, bubble wrap,
  ketchup, Wi-Fi, the snooze button...) and reveals what it secretly is, why it was made, or what it hides.
  Title pattern varies, idea stays the same. topic = "everyday objects and technology". Test runs 30 Shorts, judged
  by the hit rule (>= 3x the channel's median views). Old mixed-topic scripts wait in scripts/facts/parked.
  UPDATE (Jacob 2026-12-20): mix topics. The only facts Short over 1k views was a space listicle (1,926 vs ~300 avg
  for everyday objects), so facts.next_script now alternates topics 1:1 and space scripts are back in the queue.
  Writers: keep about half of new scripts on topic = "space, Earth and extreme nature", half everyday objects.
  facts_es and other languages keep the old mixed angles for now.
- HIT STREAK: if state/hits.json lists a recent hit (last 14 days) for this channel, the next 5 new scripts must follow
  that hit's format and kind of idea with a new twist; name the hit in a `follows` field (the hit's script_id or
  title). Run `python src/check_scripts.py --channel facts` to see the current hits. The producer posts `follows`
  scripts first. After a flop the streak does not apply; keep the normal mix of ideas.
- SOUND-OFF FIRST FRAME: set "hook_visual" = a concrete clip search that literally shows the hook's strange claim
  (e.g. hook "Bubble wrap was first meant to be wallpaper." -> "bubble wrap"), so frame 1 reads with the sound off.
  Without it the first line's visual is used. Hook = the craziest moment first; explain it later.
- LABELS: give a short "label" (<= 3 words or a number, e.g. "35 MPH", "SAND = SUPPORT", "1853") to 2+ lines that carry
  a number or a name; it shows as an on-screen chip while that line is spoken (A/B arm "labels"). Max 18 characters.
- QUESTION (fix_chain / story scripts): add "question": {"text": "Which fix was smarter?", "a": "<= 18 chars",
  "b": "<= 18 chars"}, two real options from the script. A/B arm "ending" may close the Short with it spoken + two pills.
- Prefer topics from state/trends.json (weekly trend feed, key = channel) when they fit the channel; never force a bad fit.
"""
import json, sys
from pathlib import Path

if "--kind" in sys.argv and sys.argv[sys.argv.index("--kind") + 1] == "explained":  # one-topic long-form scripts
    import check_explained; check_explained.main()

ROOT = Path(__file__).resolve().parent.parent
CH = sys.argv[sys.argv.index("--channel") + 1] if "--channel" in sys.argv else "facts"
QUEUE, DONE = ROOT / "scripts" / CH / "queue", ROOT / "scripts" / CH / "done"
# (lines, words); facts_ja counts characters (no spaces in Japanese; ~6-7 chars per second at speed 1.0)
if CH.startswith("quiz"):  # quiz has no script queue: its question banks are checked by check_quiz.py
    import runpy; sys.argv = [sys.argv[0]]; runpy.run_path(str(Path(__file__).with_name("check_quiz.py")), run_name="__main__"); sys.exit(0)
LIMITS = {"facts": ((3, 5), (60, 110)), "facts_es": ((3, 5), (55, 115)), "facts_pt": ((3, 5), (55, 115)), "facts_fr": ((3, 5), (55, 115)), "facts_de": ((3, 5), (50, 105)), "facts_hi": ((3, 5), (60, 135)), "facts_ja": ((3, 5), (110, 290)), "facts_psych": ((3, 5), (60, 110)), "motivation": ((5, 9), (60, 150)), "motivation_es": ((5, 9), (60, 150)), "motivation_pt": ((5, 9), (60, 150))}[CH]  # (lines, words)
HOOK_MAX = 16 if CH == "facts_ja" else 40  # on-screen hook_text characters
# Motivation scripts must vary in structure (YouTube demonetizes samey template videos):
# quote = one public-domain quote explained, list = "Marcus Aurelius on X" with 3 points, story = the author's life + lesson.
# Quotes must use public-domain wording only (Long/Casaubon Marcus, Gummere Seneca letters, Stewart Seneca essays,
# Long/Carter/Higginson Epictetus). Never Hays, Robin Campbell, Holiday or other modern translations.
FORMATS = ("quote", "list", "story")
# EN fix_chain Shorts run 45-90 s (biggest watched winners), so they get their own (lines, words) range.
# what_if: 2026-12-19 winners ran 30-92 s (deer 6.9M at 92 s, lizard 5.2M at 71 s), so it may run 30-60 s.
PATTERN_LIMITS = {"fix_chain": ((3, 8), (85, 220)), "what_if": ((3, 7), (60, 150))}
# Daily winners loop (src/winners.py -> docs/winners.md) writes per-channel patterns; writers follow them.
_WP = ROOT / "data" / "winning_patterns.json"
PATTERNS = (json.loads(_WP.read_text(encoding="utf-8")).get(CH, {}) if _WP.exists() else {})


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
    lim = PATTERN_LIMITS.get(s.get("pattern"), LIMITS) if CH in ("facts", "facts_psych") else LIMITS
    if not lim[0][0] <= len(lines) <= lim[0][1]:
        errs.append(f"{len(lines)} lines (want {lim[0][0]}-{lim[0][1]})")
    for i, l in enumerate(lines, 1):
        if not l.get("text") or not l.get("visual"):
            errs.append(f"line {i} needs text and visual")
        if "label" in l and not (str(l["label"]).strip() and len(str(l["label"]).split()) <= 3 and len(str(l["label"])) <= 18):
            errs.append(f"line {i} label must be 1-3 words, max 18 chars")
    if "question" in s:
        q = s["question"] if isinstance(s["question"], dict) else {}
        if not all(str(q.get(k, "")).strip() and len(str(q[k])) <= 18 for k in ("a", "b")):
            errs.append("question needs a and b, each 1-18 chars")
        if len(str(q.get("text", ""))) > 60:
            errs.append("question text over 60 chars")
    if CH.startswith("motivation") and s.get("format") not in FORMATS:
        errs.append(f"format must be one of {FORMATS}")
    if "hook_visual" in s and not str(s["hook_visual"]).strip():
        errs.append("hook_visual is empty (drop it or give a clip search showing the hook)")
    if s.get("pattern") and PATTERNS.get("patterns") and s["pattern"] not in PATTERNS["patterns"]:
        errs.append(f"pattern {s['pattern']!r} not in {sorted(PATTERNS['patterns'])}")
    th = (s.get("title", "") + " | " + s.get("hook", "")).lower()
    for a in PATTERNS.get("avoid", []):
        if a.lower() in th:
            errs.append(f"title/hook uses avoided pattern {a!r} (data/winning_patterns.json)")
    if len(s.get("hook_text", "")) > HOOK_MAX:
        errs.append(f"hook_text over {HOOK_MAX} chars")
    n = words(s)
    if not lim[1][0] <= n <= lim[1][1]:
        errs.append(f"{n} words (want {lim[1][0]}-{lim[1][1]})")
    return errs


def print_hits():
    p = ROOT / "state" / "hits.json"
    h = json.loads(p.read_text()).get(CH) if p.exists() else None
    if not h: print("hits: none recorded"); return
    print(f"hits: baseline {h.get('baseline')} views, judged {h.get('ripe')} ripe")
    for x in h.get("hits", []):
        print(f"  HIT {x['x']}x  script {x.get('script_id')}  '{x.get('title')}'  ({x['views']} views, {x.get('published', '')[:10]})")
    if h.get("idea_switch"): print("  IDEA SWITCH: 25+ Shorts and no hit, change the idea")


def print_patterns():
    if not PATTERNS: return
    print(f"winning patterns ({CH}, data/winning_patterns.json; new scripts set \"pattern\"):")
    for k, v in PATTERNS.get("patterns", {}).items(): print(f"  {k}: {v}")
    if PATTERNS.get("length_s"): print(f"  length_s: {PATTERNS['length_s']}")
    if PATTERNS.get("title_templates"): print("  titles: " + " / ".join(PATTERNS["title_templates"]))
    if PATTERNS.get("avoid"): print("  avoid: " + ", ".join(PATTERNS["avoid"]))


def main():
    print_hits()
    print_patterns()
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
    if CH.startswith("motivation"):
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
