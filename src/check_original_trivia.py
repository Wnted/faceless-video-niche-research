"""Build and check the original quiz bank: data/original_trivia.json and data/flag_hints.json.

PUBLISH GATE: data/original_trivia.json holds only the sets that pass the full rule (blind solve + source check with
opened pages). A set that fails stays in research/original_quiz_bank/sets and `merge` leaves it out, so nothing that
reads the bank can publish it. To accept a set on search summaries alone, the owner's decision goes in WAIVED below.

STATUS 2026-12-23: shipped as a partial delivery, 150 of 300 (geography, body, animals). Space, history and inventions are
held back until their sources are opened, so `final` fails on purpose; `check` and the tests must pass.

Work files, one per set so people can work in parallel (R = research/original_quiz_bank):
  R/sets/<set>.json    writer    list of items (schema below), sorted easy to hard: 18 x 1, 20 x 2, 12 x 3
  R/solve/<set>.json   blind solver log, only written by `solve-record`
  R/check/<set>.json   adversarial checker log, only written by `check-record`
<set>: space geography body history animals inventions

Item: id "<set>-01".."<set>-50" | theme (exact name in THEMES) | q | options [4] | answer (one of options) |
  difficulty 1-3 | why (ONE spoken sentence, 8-18 words, a surprising reason that adds something new) |
  source (URL of the exact page) | checked "YYYY-MM-DD" | hard_to_guess true/false |
  common_wrong (the option people wrongly pick; required if hard_to_guess) |
  source2 (optional: second page, when one page backs the answer and another the why line) |
  image_key (optional: "flag:jp", "emoji:X", or a src/clip_source.py spec such as "nasa:<id>"; never hints the answer)
Never add other keys. Option order in the set files does not matter: `merge` balances the answer positions.

Commands (python src/check_original_trivia.py ...):
  set <set>                    check one set file (writers: until 0 errors)
  blind <set>                  print the questions without key, why or source (all the solver may see)
  solve-record <set> <file>    file: {id: {"pick": option text, "confidence": 1-3, "ambiguous": option text or null, "note"}}
  check-record <set> <file>    file: {id: {"verdict": "ok" | "disputed", "level": "opened" | "search_excerpt" | "none",
                               "url", "evidence": what the page says, "note"}}
  status                       what each set still needs
  merge                        every set that passes the full rule -> data/original_trivia.json, lists the ones held back
  check                        all six set files together + the shipped bank: schema, sizes, balance, duplicates, overlap
  final [--allow-excerpts]     check + solve and check logs of all six sets + flag hints = the acceptance test
  flags                        check data/flag_hints.json; flags --todo prints a skeleton of the flags that need a line
  sample [seed]                30 random why lines for a person-style read
A log entry stores a hash of the question, so any edit makes it stale and that question must be solved / checked again.
"opened" means the page itself was opened and read. A search result summary is "search_excerpt", never "opened".
"""
import datetime as dt, functools, hashlib, json, random, re, sys, unicodedata
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
WORK = ROOT / "research" / "original_quiz_bank"
BANK = ROOT / "data" / "original_trivia.json"
HINTS = ROOT / "data" / "flag_hints.json"
THEMES = {"space": "Space", "geography": "World Geography", "body": "The Human Body",
          "history": "History's Strange Moments", "animals": "Animals", "inventions": "Everyday Inventions"}
PLAN = {1: 18, 2: 20, 3: 12}
SET_SIZE = sum(PLAN.values())
MAX_Q_CHARS, MAX_Q_WORDS, MAX_OPT = 70, 12, 30  # same limits as questions.py: the long-form renderer needs them
WHY_WORDS = (8, 18)
REQUIRED = {"id", "theme", "q", "options", "answer", "difficulty", "why", "source", "checked", "hard_to_guess"}
OPTIONAL = {"image_key", "common_wrong", "source2"}
WAIVED = {}  # {"space": "who accepted search summaries instead of opened sources, and when"}: only on the owner's word
PICTURES = {"flag", "emoji", "px", "pb", "nasa", "blender", "card", "map"}
BAD = re.compile(r"\b(all of (these|the above)|none of (these|the above)|both|following|pictured|this (image|picture)|not|except)\b|_{3,}", re.I)
STAT = re.compile(r"\b(approximately|roughly|estimated|on average|annually|per year|how long (was|is|did))\b", re.I)
STALE = re.compile(r"\b(current(ly)?|latest|newest|so far|as of|population|populous|world record|record holder|incumbent|right now)\b|\bmost moons\b|\bhow many moons\b", re.I)
YEAR = re.compile(r"\b(1\d{3}|20\d\d)\b")
BANNED_SOURCES = ("opentdb.com", "opentriviaqa", "triviaplaza", "sporcle", "jetpunk", "quizlet", "funtrivia", "kahoot", "buzzfeed")
STOP = set("""a an the of in on at to for from by with and or is are was were be been do does did has have had what which who
whom whose when where why how many much that this these those it its as than then called name named first one you your their
his her s can could would will about into""".split())

@functools.lru_cache(None)
def norm(t):
    return re.sub(r"\W", "", str(t).lower())


def words(t):
    return re.findall(r"[^\W_]+(?:['’.,-][^\W_]+)*", str(t))


def stem(w):
    w = w.lower()
    for s in ("ings", "ing", "ies", "est", "ed", "es", "s", "e"):
        if w.endswith(s) and len(w) - len(s) >= 3: return w[: -len(s)]
    return w


@functools.lru_cache(None)
def tokens(t):
    return frozenset(stem(w) for w in re.findall(r"[^\W_]+", str(t).lower()) if w not in STOP)


def same_question(q1, a1, q2, a2):
    """True when two questions ask for the same fact (same words, or same answer and mostly the same words)."""
    if norm(q1) == norm(q2): return True
    t1, t2 = tokens(q1), tokens(q2)
    if not t1 or not t2: return False
    common = len(t1 & t2)
    if common / len(t1 | t2) >= 0.7: return norm(a1) == norm(a2) or common / len(t1 | t2) >= 0.85
    return norm(a1) == norm(a2) and common / min(len(t1), len(t2)) >= 0.6


def blind_hash(it):
    return hashlib.sha1("|".join([norm(it["q"])] + sorted(norm(o) for o in it["options"])).encode()).hexdigest()[:12]


def full_hash(it):
    parts = [it["q"], sorted(it["options"]), it["answer"], it["why"], it["source"]] + ([it["source2"]] if "source2" in it else [])
    return hashlib.sha1(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:12]


def same_url(a, b):
    f = lambda u: re.sub(r"^https?://(www\.)?", "", unquote(str(u))).rstrip("/")
    return f(a) == f(b)


def flag_names():
    return json.loads((ROOT / "assets" / "flags" / "names.json").read_text(encoding="utf-8"))


def url_error(u):
    p = urlparse(str(u))
    if p.scheme not in ("http", "https") or "." not in p.netloc or " " in str(u): return "source is not a URL"
    if any(b in str(u).lower() for b in BANNED_SOURCES): return "source is a quiz site"
    if "search?" in str(u) or p.netloc.endswith("google.com") and p.path.startswith("/search"): return "source is a search page"
    if p.path in ("", "/") and not p.query: return "source is a home page, give the exact page"
    return None


def date_error(s, today=None):
    try: d = dt.date.fromisoformat(str(s))
    except ValueError: return "checked is not YYYY-MM-DD"
    today = today or dt.datetime.now(dt.timezone.utc).date()
    if d > today + dt.timedelta(days=1): return "checked is in the future"  # 1 day: time zones
    return None


def sentence_errors(t, lo, hi, what):
    out, n = [], len(words(t))
    if not lo <= n <= hi: out.append(f"{what} has {n} words, needs {lo}-{hi}")
    if not re.search(r"[.!?]$", t.strip()): out.append(f"{what} must end with a full stop")
    if re.search(r"[!?;]\s|[a-z0-9)]{2,}\.\s+[A-Z]", t.strip()): out.append(f"{what} must be one sentence")
    if re.search(r"[()\[\]/*]|https?:", t): out.append(f"{what} must be speakable (no brackets, slashes or links)")
    return out


def image_errors(it):
    """(errors, warnings) for image_key: known kind, exists, and does not hint at any option."""
    key = str(it["image_key"]); kind, _, val = key.partition(":")
    if kind not in PICTURES or not val: return [f"image_key {key!r} must be one of {sorted(PICTURES)} + ':value'"], []
    opts = [norm(o) for o in it["options"]]
    if kind == "flag":
        names = flag_names()
        if val not in names: return [f"flag {val!r} is not in assets/flags"], []
        if any(norm(names[val]) in o or o in norm(names[val]) for o in opts): return [f"flag of {names[val]} hints at an option"], []
    elif kind == "emoji":
        e = []
        if len(val.replace("\ufe0f", "")) != 1: return ["emoji must be one single emoji"], []
        nm = tokens(unicodedata.name(val[0], "").lower())
        for o in it["options"]:
            if nm & tokens(o): e.append(f"emoji {val} hints at option {o!r}")
        try:
            import quiz_formats as QF
            if QF.emoji_font() is not None and not QF.emoji_ok(val.replace("\ufe0f", "")): e.append(f"emoji {val!r} has no colour glyph")
        except ImportError: pass
        return e, []
    elif kind == "nasa":
        p = ROOT / "data" / "nasa_assets.json"
        if not p.exists() or val not in p.read_text(encoding="utf-8"): return [], [f"image {key} is not in data/nasa_assets.json yet"]
    return [], []


def item_errors(it, slug=None):
    """(errors, warnings) for one item."""
    if not isinstance(it, dict): return ["item is not an object"], []
    e, w = [], []
    miss, extra = REQUIRED - set(it), set(it) - REQUIRED - OPTIONAL
    if extra: e.append(f"unknown keys {sorted(extra)}")
    if miss: return e + [f"missing keys {sorted(miss)}"], w
    for k in ("id", "theme", "q", "answer", "why", "source", "checked"):
        if not isinstance(it[k], str) or not it[k].strip() or it[k] != it[k].strip(): return e + [f"{k} must be non-empty text without outer spaces"], w
    m = re.fullmatch(r"([a-z]+)-(\d\d)", it["id"])
    if not m or m[1] not in THEMES or not 1 <= int(m[2]) <= SET_SIZE: e.append(f"bad id {it['id']!r}")
    elif it["theme"] != THEMES[m[1]] or slug not in (None, m[1]): e.append(f"theme {it['theme']!r} does not match the id / set")
    q, a, opts, why = it["q"], it["answer"], it["options"], it["why"]
    if not isinstance(opts, list) or len(opts) != 4 or not all(isinstance(o, str) and o.strip() == o and o for o in opts):
        return e + ["options must be 4 texts"], w
    if len({norm(o) or o for o in opts}) != 4: e.append("options are not unique")
    if opts.count(a) != 1: e.append(f"answer {a!r} is not exactly one of the options")
    if len(q) > MAX_Q_CHARS or len(q.split()) > MAX_Q_WORDS: e.append(f"question is {len(q)} chars / {len(q.split())} words, max {MAX_Q_CHARS} / {MAX_Q_WORDS}")
    if not q.endswith("?"): e.append("question must end with ?")
    for o in opts:
        if len(o) > MAX_OPT: e.append(f"option over {MAX_OPT} chars: {o!r}")
    if BAD.search(q + " | " + " | ".join(opts)): e.append(f"banned or trick wording: {BAD.search(q + ' | ' + ' | '.join(opts))[0]!r}")
    if STAT.search(q): e.append(f"vague statistic wording: {STAT.search(q)[0]!r}")
    if STALE.search(q) and not YEAR.search(q): e.append(f"answer can go stale ({STALE.search(q)[0]!r}): put the year in the question or change it")
    if type(it["difficulty"]) is not int or it["difficulty"] not in PLAN: e.append("difficulty must be 1, 2 or 3")
    ta, tq = tokens(a), tokens(q)
    if re.search(rf"(?<!\w){re.escape(a.lower())}(?!\w)", q.lower()) or ta and ta <= tq: e.append("the answer is in the question")
    elif {t for t in ta & tq if len(t) > 3 and sum(t in tokens(o) for o in opts) == 1}: w.append("only the answer shares a word with the question")
    ln = sorted(len(o) for o in opts if o != a)
    if ln and len(a) > ln[-1] * 1.6 and len(a) > ln[-1] + 5: w.append("the answer is much longer than the other options")
    if sum(bool(re.search(r"\d", o)) for o in opts) in (1, 3) and bool(re.search(r"\d", a)) != (sum(bool(re.search(r"\d", o)) for o in opts) == 3):
        w.append("the answer is the odd one out (digits)")
    e += sentence_errors(why, *WHY_WORDS, "why")
    new = tokens(why) - tq - ta
    if len(new) < 4: e.append("why only repeats the question and answer")
    if STALE.search(why) and not YEAR.search(why): w.append(f"why can go stale ({STALE.search(why)[0]!r})")
    if re.search("[\u2013\u2014]", " ".join([q, why] + opts)): e.append("no en or em dashes")
    for x in (url_error(it["source"]), url_error(it["source2"]) if "source2" in it else None, date_error(it["checked"])):
        if x: e.append(x)
    if "source2" in it and same_url(it["source"], it["source2"]): e.append("source2 is the same page as source")
    if type(it["hard_to_guess"]) is not bool: e.append("hard_to_guess must be true or false")
    elif it["hard_to_guess"] and "common_wrong" not in it: e.append("hard_to_guess needs common_wrong")
    if "common_wrong" in it and (it["common_wrong"] not in opts or it["common_wrong"] == a): e.append("common_wrong must be a wrong option")
    if "image_key" in it:
        ie, iw = image_errors(it); e += ie; w += iw
    return e, w


def _rows(items, slug=None):
    e, w, good = [], [], []
    for i, it in enumerate(items):
        ie, iw = item_errors(it, slug)
        tag = it.get("id", f"item {i + 1}") if isinstance(it, dict) else f"item {i + 1}"
        e += [f"{tag}: {m}" for m in ie]; w += [f"{tag}: {m}" for m in iw]
        if (isinstance(it, dict) and REQUIRED <= set(it) and isinstance(it["options"], list) and len(it["options"]) == 4
                and all(isinstance(x, str) for x in [*it["options"], *(it[k] for k in ("id", "q", "answer", "why", "source"))])):
            good.append(it)
    return e, w, good


def dup_errors(items):
    e = []
    ids = [it["id"] for it in items]
    e += [f"duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for i, a in enumerate(items):
        for b in items[:i]:
            if same_question(a["q"], a["answer"], b["q"], b["answer"]): e.append(f"{a['id']}: same question as {b['id']}")
    return e


def worksheet_overlap(items, packs=None):
    """[(id, pack id, pack question)] for items that ask the same fact as a worksheet pack question."""
    if packs is None: packs = json.loads((ROOT / "data" / "worksheet_packs.json").read_text(encoding="utf-8"))["packs"]
    rows = [(p["id"], x["q"], x["a"]) for p in packs for x in p["questions"] if not x.get("img")]
    out = []
    for it in items:
        hit = next(((pid, q) for pid, q, a in rows if same_question(it["q"], it["answer"], q, a)), None)
        if hit: out.append((it["id"], *hit))
    return out


def used_database_errors(items):
    """Exact wording match with any public-database question our videos already used (hashes in state/used_questions.json).
    Paraphrases cannot be detected here: writers must write from the source page, never from a quiz site."""
    p = ROOT / "state" / "used_questions.json"
    used = set(json.loads(p.read_text())) if p.exists() else set()
    return [f"{it['id']}: exact text of an already used public-database question" for it in items
            if hashlib.sha1(norm(it["q"]).encode()).hexdigest()[:12] in used]


def set_errors(slug, items):
    """(errors, warnings) for one set (list of items in file order)."""
    if slug not in THEMES: return [f"unknown set {slug!r}, use {list(THEMES)}"], []
    if not isinstance(items, list): return ["the set file must be a list of items"], []
    e, w, good = _rows(items, slug)
    if len(items) != SET_SIZE: e.append(f"{len(items)} questions, needs {SET_SIZE}")
    d = [it["difficulty"] for it in good]
    for k, n in PLAN.items():
        if d.count(k) != n: e.append(f"difficulty {k}: {d.count(k)} questions, needs {n}")
    if [x for x in d if x in PLAN] != sorted(x for x in d if x in PLAN): e.append("questions are not sorted easy to hard")
    if len(good) == len(items) and [it["id"] for it in items] != [f"{slug}-{i:02d}" for i in range(1, len(items) + 1)]:
        e.append(f"ids must run {slug}-01, {slug}-02 ... in file order")
    e += dup_errors(good) + used_database_errors(good)
    ov = worksheet_overlap(good); cap = int(0.05 * SET_SIZE)
    (e if len(ov) > cap else w).extend(f"{i}: overlaps worksheet pack {p}: {q!r} (max {cap} per set)" for i, p, q in ov)
    for a in sorted({it["answer"] for it in good}):
        n = sum(it["answer"] == a for it in good)
        if n > 2: w.append(f"answer {a!r} is used {n} times")
    lg = sum(len(it["answer"]) > max([len(o) for o in it["options"] if o != it["answer"]] or [0]) for it in good)
    if good and lg / len(good) > 0.4: w.append(f"the answer is the longest option in {lg} of {len(good)} questions (a giveaway)")
    return e, w


def arrange(items):
    """Same items with the answer position balanced inside each set and never 3 times in a row. Deterministic."""
    out = []
    for slug in dict.fromkeys(it["id"].split("-")[0] for it in items):
        s = [it for it in items if it["id"].split("-")[0] == slug]
        rng = random.Random(f"original-trivia-{slug}")
        pos = [i % 4 for i in range(len(s))]
        for _ in range(10000):
            rng.shuffle(pos)
            if all(len(set(pos[i:i + 3])) > 1 for i in range(len(pos) - 2)): break
        for it, p in zip(s, pos):
            wrong = sorted(o for o in it["options"] if o != it["answer"])
            random.Random(it["id"]).shuffle(wrong)
            out.append({**it, "options": wrong[:p] + [it["answer"]] + wrong[p:]})
    return out


def bank_errors(items, sets=None):
    """(errors, warnings) for a merged list that should hold exactly these sets (default: all six)."""
    e, w = [], []
    if not isinstance(items, list): return ["the bank must be a list"], []
    want = {s: THEMES[s] for s in (THEMES if sets is None else sets)}
    if len(items) != SET_SIZE * len(want): e.append(f"{len(items)} questions in total, needs {SET_SIZE * len(want)}")
    for slug, theme in want.items():
        se, sw = set_errors(slug, [it for it in items if isinstance(it, dict) and it.get("theme") == theme])
        e += [m if m.startswith(slug + "-") else f"{slug}: {m}" for m in se]; w += [m if m.startswith(slug + "-") else f"{slug}: {m}" for m in sw]
    if any(not isinstance(it, dict) or it.get("theme") not in want.values() for it in items): e.append("items with an unknown or held-back theme")
    good = _rows(items)[2]
    e += [m for m in dup_errors(good) if m not in e]
    ov = worksheet_overlap(good)
    if good and len(ov) > 0.05 * len(good): e.append(f"overlap with worksheet packs: {len(ov)} of {len(good)}, max 5%")
    pos = [it["options"].index(it["answer"]) for it in good if it["answer"] in it["options"]]
    for p in range(4):
        share = pos.count(p) / len(pos) if pos else 0
        if not 0.2 <= share <= 0.3: e.append(f"the answer is at position {p + 1} in {share:.0%} of questions, needs 20-30%")
    return e, w


# ---- logs ----
def load(p, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def solve_errors(items, log):
    e = []
    for it in items:
        r = (log or {}).get(it["id"])
        if not r: e.append(f"{it['id']}: not blind-solved")
        elif r["hash"] != blind_hash(it): e.append(f"{it['id']}: changed after the blind solve, solve again")
        elif norm(r["pick"]) != norm(it["answer"]): e.append(f"{it['id']}: solver picked {r['pick']!r}, key says {it['answer']!r}: fix or drop")
        elif r.get("ambiguous"): e.append(f"{it['id']}: solver says {r['ambiguous']!r} could also be right: fix or drop")
    return e


def check_log_errors(items, log, allow_excerpts=False):
    """Every question needs an adversarial verdict; all hard ones and half of the others need the source opened."""
    e, ok = [], {"opened"} | ({"search_excerpt"} if allow_excerpts else set())
    easy = [it for it in items if it["difficulty"] != 3]; n = 0
    for it in items:
        r = (log or {}).get(it["id"])
        if not r: e.append(f"{it['id']}: not checked"); continue
        if r["hash"] != full_hash(it): e.append(f"{it['id']}: changed after the check, check again"); continue
        if r["level"] != "none" and not any(same_url(r["url"], it[k]) for k in ("source", "source2") if k in it):
            e.append(f"{it['id']}: the checker read {r['url']}, which is not the question's source or source2")
        if r["verdict"] != "ok": e.append(f"{it['id']}: open dispute: {r.get('note')}")
        if r["level"] in ok: n += it["difficulty"] != 3
        elif it["difficulty"] == 3: e.append(f"{it['id']}: hard question, source not opened (level {r['level']})")
    if easy and n < len(easy) / 2: e.append(f"source opened for only {n} of {len(easy)} easy and medium questions, needs half")
    return e


def record(kind, slug, items, new, old=None, today=None):
    """Merge new solver / checker rows into a log. Returns (log, errors). Replaced rows are kept under 'history'."""
    log, by, e = dict(old or {}), {it["id"]: it for it in items}, []
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    for i, r in new.items():
        it = by.get(i)
        if not it: e.append(f"{i}: no such question in set {slug}"); continue
        if kind == "solve":
            if norm(r.get("pick")) not in {norm(o) for o in it["options"]}: e.append(f"{i}: pick {r.get('pick')!r} is not an option"); continue
            row = {"pick": r["pick"], "agrees": norm(r["pick"]) == norm(it["answer"]), "confidence": r.get("confidence"),
                   "ambiguous": r.get("ambiguous") or None, "note": r.get("note", ""), "hash": blind_hash(it)}
        else:
            if r.get("verdict") not in ("ok", "disputed"): e.append(f"{i}: verdict must be ok or disputed"); continue
            if r.get("level") not in ("opened", "search_excerpt", "none"): e.append(f"{i}: level must be opened, search_excerpt or none"); continue
            if r["level"] != "none" and (url_error(r.get("url", "")) or len(words(r.get("evidence", ""))) < 5):
                e.append(f"{i}: needs url and evidence (what the page says, 5+ words)"); continue
            row = {k: r.get(k, "") for k in ("verdict", "level", "url", "evidence", "note")} | {"hash": full_hash(it)}
        row = {**row, "date": today, "q": it["q"]}
        prev = log.get(i)
        if prev: row["history"] = prev.get("history", []) + [{k: v for k, v in prev.items() if k != "history"}]
        log[i] = row
    return {k: log[k] for k in sorted(log)}, e


def set_blockers(slug, items):
    """Why this set may not be published yet ([] = ready). This is the gate used by `merge` and the tests."""
    return (set_errors(slug, items)[0] + solve_errors(items, load(WORK / "solve" / f"{slug}.json"))
            + check_log_errors(items, load(WORK / "check" / f"{slug}.json"), allow_excerpts=slug in WAIVED))


def shipped_errors(bank):
    """The shipped bank must be exactly the ready sets, unchanged."""
    if not isinstance(bank, list): return ["the bank must be a list"]
    sets = {s: load(WORK / "sets" / f"{s}.json", []) for s in THEMES}
    ready = [s for s in THEMES if not set_blockers(s, sets[s])]
    have = {it.get("id", "").split("-")[0] for it in bank if isinstance(it, dict)}
    e = [f"{s}: in the bank but its set does not pass the full rule" for s in THEMES if s in have and s not in ready]
    e += [f"{s}: passes the full rule but is not in the bank, run merge" for s in ready if s not in have]
    if not e and bank != arrange([it for s in ready for it in sets[s]]): e.append("the bank differs from the set files, run merge")
    return e + [m for m in bank_errors(bank, [s for s in THEMES if s in have])[0] if m not in e]


# ---- flag hints ----
def pack_flags(packs=None):
    if packs is None: packs = json.loads((ROOT / "data" / "worksheet_packs.json").read_text(encoding="utf-8"))["packs"]
    return sorted({x["img"]["flag"] for p in packs for x in p["questions"] if "flag" in (x.get("img") or {})})


def lookalikes():
    """{code: set of similar flags} from flags.LOOKALIKE (read as text: no heavy imports)."""
    import ast
    src = (ROOT / "src" / "flags.py").read_text(encoding="utf-8"); out = {}
    for a, b in ast.literal_eval(re.search(r"LOOKALIKE = (\[.*?\])\n", src, re.S)[1]):
        out.setdefault(a, set()).add(b); out.setdefault(b, set()).add(a)
    return out


def flag_errors(data):
    """data: {"_note": .., "flags": {code: {name, hint, lookalikes: [codes], source, checked}}}"""
    rows = data.get("flags") if isinstance(data, dict) else None
    if not isinstance(rows, dict): return ["flag_hints.json needs a 'flags' object"]
    e, names, look, need = [], flag_names(), lookalikes(), pack_flags()
    e += [f"flag {c}: no line" for c in need if c not in rows]
    seen = {}
    for c, r in rows.items():
        t = f"flag {c}"
        if c not in names: e.append(f"{t}: not in assets/flags"); continue
        if set(r) != {"name", "hint", "lookalikes", "source", "checked"}: e.append(f"{t}: keys must be name, hint, lookalikes, source, checked"); continue
        if r["name"] != names[c]: e.append(f"{t}: name must be {names[c]!r}")
        e += [f"{t}: {m}" for m in sentence_errors(r["hint"], 6, 18, "hint")]
        if re.search("[\u2013\u2014]", r["hint"]): e.append(f"{t}: no en or em dashes")
        if norm(r["hint"]) in seen: e.append(f"{t}: same line as {seen[norm(r['hint'])]}")
        seen[norm(r["hint"])] = c
        if not set(r["lookalikes"]) <= set(names) - {c}: e.append(f"{t}: unknown lookalike code")
        miss = look.get(c, set()) - set(r["lookalikes"])
        if miss: e.append(f"{t}: lookalikes must include {sorted(miss)}")
        for x in (url_error(r["source"]), date_error(r["checked"])):
            if x: e.append(f"{t}: {x}")
    return e


# ---- command line ----
def get_set(slug):
    if slug not in THEMES: sys.exit(f"unknown set {slug!r}, use one of {' '.join(THEMES)}")
    items = load(WORK / "sets" / f"{slug}.json")
    if items is None: sys.exit(f"missing {WORK / 'sets' / (slug + '.json')}")
    return items


def show(name, e, w=()):
    for m in w: print("  warning:", m)
    for m in e: print("  ERROR:", m)
    print(f"{name}: {len(e)} errors, {len(w)} warnings")
    return 1 if e else 0


def main(argv):
    cmd, args = (argv[0] if argv else "check"), argv[1:]
    if cmd == "set": return show(args[0], *set_errors(args[0], get_set(args[0])))
    if cmd == "blind":
        for it in get_set(args[0]):
            o = sorted(it["options"]); random.Random("blind" + it["id"]).shuffle(o)
            print(json.dumps({"id": it["id"], "q": it["q"], "options": o}, ensure_ascii=False))
        return 0
    if cmd in ("solve-record", "check-record"):
        kind, slug = cmd.split("-")[0], args[0]; items = get_set(slug); p = WORK / kind / f"{slug}.json"
        log, e = record(kind, slug, items, json.loads(Path(args[1]).read_text(encoding="utf-8")), load(p, {}))
        save(p, log)
        todo = solve_errors(items, log) if kind == "solve" else check_log_errors(items, log)
        return show(f"{cmd} {slug} (rows refused)", e) | show(f"{slug} still open", todo)
    if cmd == "status":
        for s in THEMES:
            items = load(WORK / "sets" / f"{s}.json")
            if items is None: print(f"{s}: no set file"); continue
            lg = load(WORK / "check" / f"{s}.json", {})
            print(f"{s}: {len(items)} questions, set errors {len(set_errors(s, items)[0])}, solve open {len(solve_errors(items, load(WORK / 'solve' / f'{s}.json')))}, "
                  f"check open {len(check_log_errors(items, lg))} (levels: " + ", ".join(f"{k} {sum(r['level'] == k for r in lg.values())}" for k in ("opened", "search_excerpt", "none")) + ")")
        print(f"flag hints: {len(flag_errors(load(HINTS, {})))} errors")
        return 0
    if cmd == "merge":
        sets = {s: get_set(s) for s in THEMES}
        if show("all six sets", *bank_errors(arrange([it for s in THEMES for it in sets[s]]))): return 1
        held = {s: b for s in THEMES if (b := set_blockers(s, sets[s]))}
        for s, b in held.items(): print(f"HELD BACK {s}: {len(b)} open, first: {b[0]}")
        ready = [s for s in THEMES if s not in held]
        items = arrange([it for s in ready for it in sets[s]])
        if show("merge", *bank_errors(items, ready)): return 1
        save(BANK, items); print(f"wrote {BANK.relative_to(ROOT)}: {len(items)} questions, sets: {' '.join(ready) or 'none'}"); return 0
    if cmd == "flags":
        if "--todo" in args:
            names, look = flag_names(), lookalikes(); have = load(HINTS, {}).get("flags", {})
            print(json.dumps({c: {"name": names[c], "hint": "", "lookalikes": sorted(look.get(c, ())), "source": "", "checked": ""}
                              for c in pack_flags() if c not in have}, ensure_ascii=False, indent=1)); return 0
        return show("flag hints", flag_errors(load(HINTS, {})))
    if cmd == "sample":
        items = load(BANK) or [it for s in THEMES for it in load(WORK / "sets" / f"{s}.json", [])]
        for it in random.Random(args[0] if args else None).sample(items, min(30, len(items))): print(f"{it['id']} | {it['q']} | {it['answer']} | {it['why']}")
        return 0
    if cmd in ("check", "final"):
        if not BANK.exists(): print(f"missing {BANK}"); return 1
        sets = {s: get_set(s) for s in THEMES}
        rc = show("all six sets", *bank_errors(arrange([it for s in THEMES for it in sets[s]])))
        rc |= show("shipped bank", shipped_errors(load(BANK)))
        if cmd == "check": return rc
        ex = "--allow-excerpts" in args
        for s in THEMES:
            rc |= show(f"{s} blind solve", solve_errors(sets[s], load(WORK / "solve" / f"{s}.json")))
            rc |= show(f"{s} source check", check_log_errors(sets[s], load(WORK / "check" / f"{s}.json"), ex))
        rc |= show("flag hints", flag_errors(load(HINTS, {})))
        if ex: print("NOTE: --allow-excerpts counts search summaries as sources. The plan asks for OPENED sources, so say so in the report.")
        return rc
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
