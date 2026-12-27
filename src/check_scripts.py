"""Validate fact scripts in scripts/facts/queue (used by the weekly Claude writer).

python src/check_scripts.py          -> checks every queued script, prints queue size, exits 1 on errors
python src/check_scripts.py --channel motivation -> same for scripts/motivation/queue
python src/check_scripts.py --titles -> also prints all used titles (queue + done) to avoid repeats

Facts writer rules (Shorts are 25-45 s, retention decides reach):
- 3-5 lines, 60-110 words in total (hook + lines). No cta needed for facts (it is not spoken in Shorts).
  Exception: pattern "what_if" = 3-7 lines, 60-150 words (30-60 s).
  Exception: pattern "map_story" (EN facts, topic "maps and places") = 4-7 lines, 93-185 words (30-65 s; up to 75 s as a test). Every line
  and the hook show a drawn map (clips "map:<key>", the scene is written out in the script's own "maps"; src/map_scenes.py). Physical
  and historical oddities only: no disputed borders, no current conflicts. Keep rule: docs/backlog.md (no new map stories before its verdict).
  A script with drawings ("maps" or "cards") waits in the queue until a second viewer has scored them 7 or more (src/visual_gate.py).
  Exception: pattern "fix_chain" (EN facts / facts_psych) = 4-8 lines, aim 150-220 words (45-90 s, like the 4.8-6.8M winners; 85 is the hard minimum).
- Hook = the single most shocking concrete claim, under 1.5 s of speech (about 4-7 words), e.g. "An octopus has three hearts."
  Never "X facts that sound fake. Here's why." Then the strongest remaining facts, best first.
- Every line has "visual" (and optionally "visual2"): concrete stock clip search terms that show exactly what the line says
  (e.g. "shark teeth", not "ocean"). Long lines are cut into 2 clips, so visual2 should show a different matching shot.
- TOPIC MIX for channel facts (sprint 2026-12-22, Jacob asked for a mix on 2026-12-20): facts.next_script posts about
  50% space ("space, Earth and extreme nature"), 35% body and what-if ("the human body"), 15% other. Map scripts
  (topic "maps and places") take 30% from the others while any are queued. Never space only, and no everyday-object
  default. facts_es and other languages keep the old mixed angles for now.
- SECOND CHECK (channel facts): write NEW scripts into scripts/facts/to_check, never straight into queue. A different
  session than the writer opens every source, fixes or drops what is not on the page, sets
  "fact_check": {"date": "2026-12-22", "pass": 2, "by": "who checked it", "changed": ["what was corrected"]}
  and moves the file to scripts/facts/queue. In queue every line needs a source with checked = "opened"; a script with
  pass below 2 is an error there and facts.next_script never posts it. to_check files count as queued for ids and repeats.
- SOURCES AND INSIGHT (channel facts, files in queue and to_check; missing = error):
  "claim": the main claim in one plain sentence. It is also the line about the video in the description.
  "sources": [{"name": "NASA, Saturn facts", "url": "https://...", "lines": [0, 1, 2], "checked": "opened"}]
     lines = the lines this page supports, 0 = hook, 1 = first line. Every line needs a source, except lines that are
     only our own calculation or a closing remark (insight "line" and "also"). checked = "opened" when the page or
     abstract was read, "search excerpt" when only a search result was seen. Reputable pages only (space agency,
     university, government, journal, museum, record keeper, established press). No Wikipedia, Reddit, YouTube, AI pages.
     The video description lists opened sources only.
  "insight": {"line": 4, "math": "3.8 cm x 57 years = 217 cm = 7.1 feet", "also": [5]}: one comparison, calculation or
     mechanism of our own that stock footage could not supply, spoken in that line, with the arithmetic written out.
     New scripts (to_check) also need "calc": the same arithmetic for the computer, which does it again (src/own_sum.py):
     "calc": [{"sum": "3.8 * 57", "gives": 217, "unit": "cm"}, {"sum": "217 / 30.48", "gives": 7.1, "unit": "feet"}]
     Only numbers, + - * / ** and brackets. Every starting number must stand on a source page exactly as you use it (a
     plain conversion like 60, 365.25 or 30.48 needs no page); a later sum may use the result of an earlier one. The number
     that is spoken must be one of the results.
  "proof" (new scripts, to_check): for every line the 1 to 4 sentences of the source page that prove it, copied word for word (0 = hook):
     "proof": {"0": ["This radiation bounces around the radiative zone, taking about 170,000 years to get from the core ..."], "1": [...]}
     At least 5 words each, and together they hold every number of the line. Only our own lines (insight "line" and "also") may go without.
     Copy them from   python src/proof_check.py page URL WORD WORD   (prints the sentences of that page that hold these words) and look
     them all up with   python src/proof_check.py scripts/facts/to_check/NUMBER.json   until it says "proof ok".
  "fact_check"."refused": the program that does the second check (src/second_check.py) writes here, in "why", which line it
     could not prove. Repair exactly those lines (a sentence closer to the page, a better page, or another fact), keep "pass": 1.
     It reads the script again by itself as soon as something in it has changed.
  Legends: a line that repeats a legend sets "legend": true and must say so in words (legend, myth, story, people say).
- NO REPEATS: the main claim may not be one the channel already posted, nor one already in the queue
  (tools/build_claims_index.py; grep data/claims_index.json before writing).
- DATE GATE: optional "post_from" and "post_until" (UTC, "2027-02-14" or "2027-02-14T06:00"; a bare post_until date
  counts to the end of that day). A due script goes first, an expired one is never posted.
- ORDER: optional "order" number places a script in the queue as if its id were that number (157.5 = right after 157).
  Dated scripts and hit follow-ups still go first, and the topic mix still applies.
- EXACT VISUALS: name the exact thing on screen ("saturn rings close up", not "space").
- HIT STREAK: if state/hits.json lists a recent hit (last 14 days) for this channel, the next 5 new scripts must follow
  that hit's format and kind of idea with a new twist; name the hit in a `follows` field (the hit's script_id or
  title). Run `python src/check_scripts.py --channel facts` to see the current hits. The producer posts `follows`
  scripts first. After a flop the streak does not apply; keep the normal mix of ideas.
- SOUND-OFF FIRST FRAME: set "hook_visual" = a concrete clip search that literally shows the hook's strange claim
  (e.g. hook "Bubble wrap was first meant to be wallpaper." -> "bubble wrap"), so frame 1 reads with the sound off.
  Without it the first line's visual is used. Hook = the craziest moment first; explain it later.
- EXACT CLIPS (warning only): "hook_clips" and each line's "clips" name the exact pictures, picked by eye from a candidate
  sheet (tools/clip_candidates.py, src/clip_source.py); one spec per cut. Nothing fits: "needs_visual": "why" on that line.
- LABELS: give a short "label" (<= 3 words or a number, e.g. "35 MPH", "SAND = SUPPORT", "1853") to 2+ lines that carry
  a number or a name; it shows as an on-screen chip while that line is spoken (A/B arm "labels"). Max 18 characters.
- QUESTION (fix_chain / story scripts): add "question": {"text": "Which fix was smarter?", "a": "<= 18 chars",
  "b": "<= 18 chars"}, two real options from the script. A/B arm "ending" may close the Short with it spoken + two pills.
- Prefer topics from state/trends.json (weekly trend feed, key = channel) when they fit the channel; never force a bad fit.
"""
import datetime as dt, json, re, sys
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
PATTERN_LIMITS = {"fix_chain": ((3, 8), (85, 220)), "what_if": ((3, 7), (60, 150)), "map_story": ((4, 7), (93, 185))}
# Daily winners loop (src/winners.py -> docs/winners.md) writes per-channel patterns; writers follow them.
_WP = ROOT / "data" / "winning_patterns.json"
PATTERNS = (json.loads(_WP.read_text(encoding="utf-8")).get(CH, {}) if _WP.exists() else {})


def words(s):
    if CH == "facts_ja":
        return sum(1 for c in s.get("hook", "") + "".join(l["text"] for l in s.get("lines", [])) if not c.isspace() and c not in "、。！？「」")
    return len((s.get("hook", "") + " " + " ".join(l["text"] for l in s.get("lines", [])) + (" " + s.get("cta", "") if not CH.startswith("facts") else "")).split())


BAD_SOURCES = re.compile(r"(^|\.)(wikipedia\.(org|com)|wikiwand\.com|reddit\.com|quora\.com|youtube\.com|youtu\.be|tiktok\.com|facebook\.com|instagram\.com|x\.com|"
                         r"twitter\.com|pinterest\.com|fandom\.com|medium\.com|buzzfeed\.com|brightside\.me|chatgpt\.com|grokipedia\.com)$")
LEGEND = re.compile(r"\b(legends?|myths?|stor(y|ies)|folklore|people say|they say|supposedly)\b", re.I)


def _nums(x):
    return x if isinstance(x, list) else []


def check_facts_sources(s):
    """Claim, sources, insight, legends and dates of a queued EN facts script (see the docstring)."""
    errs, n = [], len(s.get("lines", []))
    if len(str(s.get("claim") or "").split()) < 4: errs.append("missing claim (the main claim in one sentence)")
    ins = s.get("insight") if isinstance(s.get("insight"), dict) else {}
    ok = lambda i: isinstance(i, int) and not isinstance(i, bool)
    if not ins: errs.append("missing insight")
    else:
        if not (ok(ins.get("line")) and 1 <= ins["line"] <= n): errs.append(f"insight line must be 1-{n}")
        if not re.search(r"\d.*=.*\d", str(ins.get("math", ""))): errs.append("insight math must write out the arithmetic (numbers and =)")
        if len(_nums(ins.get("also"))) > 2: errs.append("insight also: at most 2 more lines may go without a source")
    src = s.get("sources") if isinstance(s.get("sources"), list) else []
    if not src: errs.append("missing sources")
    covered = set()
    for i, x in enumerate(src, 1):
        x = x if isinstance(x, dict) else {}
        m = re.match(r"https://([a-z0-9.-]+\.[a-z]{2,})(:\d+)?/\S*$", str(x.get("url", "")), re.I)
        if not m: errs.append(f"source {i} needs a full https url")
        elif BAD_SOURCES.search(m[1].lower()): errs.append(f"source {i} is not a reputable page ({m[1]})")
        if not str(x.get("name", "")).strip(): errs.append(f"source {i} needs a name")
        if x.get("checked") not in ("opened", "search excerpt"): errs.append(f'source {i} checked must be "opened" or "search excerpt"')
        L = _nums(x.get("lines"))
        if not L or not all(ok(l) and 0 <= l <= n for l in L): errs.append(f"source {i} lines must list line numbers 0-{n}")
        else: covered |= set(L)
    bare = set(range(n + 1)) - covered - {ins.get("line")} - {l for l in _nums(ins.get("also")) if ok(l)}
    if src and bare: errs.append(f"no source for line(s) {sorted(bare)} (0 = hook)")
    for i, l in enumerate(s.get("lines", []), 1):
        if l.get("legend") and not LEGEND.search(l.get("text", "")): errs.append(f"line {i} is a legend: say so in the text")
    if re.search("[\u2013\u2014]", json.dumps([s.get(k) for k in ("title", "hook", "hook_text", "claim", "lines", "sources")], ensure_ascii=False)):
        errs.append("no em or en dashes")
    when = []
    for k in ("post_from", "post_until"):
        try: when.append(dt.datetime.fromisoformat(str(s[k]).strip().replace("Z", "+00:00")).replace(tzinfo=None) if s.get(k) else None)
        except ValueError: errs.append(f"{k} is not a UTC date like 2027-02-14 or 2027-02-14T06:00"); when.append(None)
    if all(when) and when[0] > when[1]: errs.append("post_from is after post_until")
    return errs


def check_calc(s, need):
    """The arithmetic of the insight, done again. need = a new script must have it; older ones only when they have it."""
    import fact_numbers as N, own_sum
    ins = s.get("insight") if isinstance(s.get("insight"), dict) else {}
    if "calc" not in ins and not need: return []
    errs, _ = own_sum.check(ins.get("calc")); i = ins.get("line"); L = s.get("lines", [])
    if errs or not isinstance(i, int) or not 1 <= i <= len(L): return errs
    said = [n for n in N.find(L[i - 1].get("text", "")) if not N.small(n)]
    gives = [N.Num(float(c["gives"]), "", False, "") for c in ins["calc"]]
    if said and not any(N.match(n if n.unit in ("%", "percent") else n._replace(unit=""), g) for n in said for g in gives): errs.append(f"insight calc: no result is a number that line {i} says")
    return errs


def check_proof(s):
    """New scripts only: a copied sentence for every line. Whether it stands on the page is looked up by src/proof_check.py (that opens pages)."""
    import proof_check
    return proof_check.format_faults(s)


def check_second(s):
    """Queue only: a second session opened a source for every line (docstring, SECOND CHECK)."""
    errs, n = [], len(s.get("lines", []))
    fc = s.get("fact_check") if isinstance(s.get("fact_check"), dict) else {}
    p = fc.get("pass")
    if not (isinstance(p, int) and not isinstance(p, bool) and p >= 2 and str(fc.get("by") or "").strip()):
        errs.append("no second fact check: new scripts go in scripts/facts/to_check; another session opens the sources, sets fact_check pass 2 and by, and moves the file to queue")
    ins = s.get("insight") if isinstance(s.get("insight"), dict) else {}
    opened = {l for x in s.get("sources") or [] if isinstance(x, dict) and x.get("checked") == "opened" for l in _nums(x.get("lines"))}
    bare = [i for i in range(n + 1) if i not in opened and i != ins.get("line") and i not in _nums(ins.get("also"))]
    if bare: errs.append(f"no opened source for line(s) {bare} (0 = hook)")
    return errs


def check_drawn(s):
    """Maps and cards a script draws itself: every "map:" / "card:" spec must be defined (in it, or in the script it names), a line lists
    as many pieces as facts.build will cut it into (else the movement stops half way), and a map_story shows a map all through."""
    errs, ls, story = [], s.get("lines") or [], s.get("pattern") == "map_story"
    rows = [s.get("hook_clips")] + [l.get("clips") for l in ls]
    for i, v in enumerate(rows):
        v = [v] if isinstance(v, str) else v or []; drawn = [str(c) for c in v if re.match("(map|card):", str(c))]
        for c in drawn:
            m = re.fullmatch(r"(map|card):(?:([^@/]+)/)?([^@/]+)(@[23])?", c)
            if not m: errs.append(f"line {i}: {c} is not map:<key> or card:<key> with nothing, @2 or @3 behind it"); continue
            f = next(iter(sorted((ROOT / "scripts" / "facts").glob(f"*/{m[2]}.json"))), None) if m[2] else None
            src = s if not m[2] else json.loads(f.read_text(encoding="utf-8")) if f else {}
            if m[3] not in (src.get(m[1] + "s") or {}): errs.append(f"line {i} asks for {c}, which is not in \"{m[1]}s\"" + (f" of {m[2]}" if m[2] else ""))
        if i and drawn:   # pieces of the hook: one, it is short
            k, n = drawn[0].split("@")[0], len(str(ls[i - 1].get("text", "")).split()); want = [k, k + "@2", k + "@3"]
            if drawn[0] != k or drawn != want[:len(drawn)] or [str(c) for c in v[:len(drawn)]] != drawn: errs.append(f"line {i}: a drawing comes first and in order: {', '.join(want)}")
            elif story and not (len(drawn) == 1 if n <= 9 else n >= 13 and len(drawn) == 3): errs.append(f"line {i} has {n} words and {len(drawn)} map clip(s): up to 9 words = 1 clip, 13 or more = all three, nothing in between")
            elif not story and (n < 13 or len(drawn) < 2): errs.append(f"line {i}: a card or map needs a line of 13 words or more and at least {k} and {k}@2")
            if story and len(drawn) < len(v): errs.append(f"line {i} of a map_story mixes a map with other clips")
            if drawn[0].startswith("card:") and ls[i - 1].get("label"): errs.append(f"line {i}: a card shows its own number, leave out the label")
        if s.get("pattern") == "map_story" and not (v and str(v[0]).startswith("map:")): errs.append(f"line {i} of a map_story needs a map clip (0 = hook)")
    if s.get("maps"):
        import map_scenes
        errs += [f"map {k}: {e}" for k, m in s["maps"].items() for e in map_scenes.problems(m)]
    if s.get("cards"):
        import fact_cards
        errs += [f"card {k}: {e}" for k, c in s["cards"].items() for e in fact_cards.problems(c)]
    return errs


_INDEX = None
def check_repeat(s, path):
    """Block a main claim the channel already posted or already has in the queue."""
    global _INDEX
    sys.path.insert(0, str(ROOT / "tools"))
    import build_claims_index as bci
    if _INDEX is None: _INDEX = bci.build(ROOT)
    try: ref = str(path.resolve().relative_to(ROOT))
    except ValueError: ref = None
    r = bci.find_repeat(s, _INDEX, ref)
    return [r[0]] if r else []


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
    if "order" in s and (isinstance(s["order"], bool) or not isinstance(s["order"], (int, float))):
        errs.append("order must be a number")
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
    if CH == "facts" and path.parent.name in ("queue", "to_check"):   # parked and done scripts predate these rules
        errs += check_facts_sources(s) + check_repeat(s, path) + check_drawn(s) + check_calc(s, path.parent.name == "to_check") + (check_proof(s) if path.parent.name == "to_check" else [])
        if path.parent.name == "queue": errs += check_second(s)
    return errs


def print_hits():
    p = ROOT / "state" / "hits.json"
    h = json.loads(p.read_text()).get(CH) if p.exists() else None
    if not h: print("hits: none recorded"); return
    print(f"hits: baseline {h.get('baseline')} views, judged {h.get('ripe')} ripe")
    for x in h.get("hits", []):
        print(f"  HIT {x['x']}x  script {x.get('script_id')}  '{x.get('title')}'  ({x['views']} views, {x.get('published', '')[:10]})")
    if h.get("idea_switch"): print("  IDEA SWITCH: 25+ Shorts and no hit, change the idea")


def unpinned(s):
    """Lines (0 = hook) with neither exact clips nor a "needs_visual" reason (src/clip_source.py). A warning, never an error."""
    has = lambda v: any(re.match(r"(px|pb|nasa|blender|card|map):\S", str(x)) for x in ([v] if isinstance(v, str) else v or []))
    ls = s.get("lines") or [{}]
    rows = [has(s.get("hook_clips") or ls[0].get("hook_clips"))] + [has(l.get("clips")) or bool(str(l.get("needs_visual") or "").strip()) for l in ls]
    return [i for i, ok in enumerate(rows) if not ok]


def print_unpinned(files):
    todo = {}
    for f in files:
        try: todo[f.stem] = unpinned(json.loads(f.read_text(encoding="utf-8")))
        except Exception: continue
    whole = [k for k, v in todo.items() if v]
    if whole: print(f"unpinned (warning only): {len(whole)} of {len(todo)} scripts have lines without exact clips or a needs_visual reason: "
                    + " ".join(f"{k}({len(todo[k])})" for k in whole[:60]) + (" ..." if len(whole) > 60 else ""))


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
    waiting = sorted((QUEUE.parent / "to_check").glob("*.json")) if CH == "facts" else []
    for f in files + waiting + sorted(DONE.glob("*.json")):
        try:
            t = json.loads(f.read_text()).get("title", "").strip().lower()
        except Exception:
            continue
        if t in titles:
            print(f"{f.name}: duplicate title of {titles[t]}"); bad += 1
        titles[t] = f.name
    for f in files + waiting:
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
    if CH == "facts":
        print_unpinned(files); import visual_gate
        held = {f.stem: w for f in files if (w := visual_gate.hold(d := json.loads(f.read_text(encoding="utf-8"))) or visual_gate.unpicked(d))}
        bare = [k for k, w in held.items() if "picked by eye" in w]
        if bare: print(f"{len(bare)} wait for clips picked by eye (not an error, tools/clip_candidates.py): {', '.join(bare)}")
        if len(held) > len(bare): print("held back from posting (not an error, src/visual_gate.py): " + "; ".join(f"{k}: {w}" for k, w in held.items() if k not in bare))
    parked = list((QUEUE.parent / "parked").glob("*.json")) if CH == "facts" else []  # their ids are taken too
    ids = [int(f.stem) for f in files + waiting + sorted(DONE.glob("*.json")) + parked if f.stem.isdigit()]
    print(f"queue: {len(files)} scripts, " + (f"to_check: {len(waiting)}, " if CH == "facts" else "") + f"next free id: {max(ids, default=0) + 1:03d}, errors: {bad}")
    import voice_check; voice_check.warn(CH)  # words the English voice may read wrong: warnings only
    if "--titles" in sys.argv:
        print("used titles:", "; ".join(sorted(titles)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
