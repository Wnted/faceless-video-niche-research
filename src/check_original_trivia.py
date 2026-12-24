"""Build and check the original quiz bank: data/original_trivia.json and data/flag_hints.json.

PUBLISH GATE: data/original_trivia.json holds only the sets that pass the full rule (blind solve + source check with
opened pages). A set that fails stays in research/original_quiz_bank/sets and `merge` leaves it out, so nothing that
reads the bank can publish it. To accept a set on search summaries alone, the owner's decision goes in WAIVED below.

STATUS 2026-12-23: the first six sets (SETS_1) shipped, 300 of 300, every question of space, history and inventions with an
opened source. The second six (SETS_2: bible food music screen sports everyday) shipped the same day, 300 of 300: 600 in all.
Three more Bible sets joined SETS_2 on 2026-12-24 (bibleeasy biblepeople biblehard), 750 in all.
A set that is not finished is held back, it never blocks the others. `check` and the tests must always pass on main.

Work files, one per set so people can work in parallel (R = research/original_quiz_bank):
  R/sets/<set>.json    writer    list of items (schema below), sorted easy to hard: 18 x 1, 20 x 2, 12 x 3 (or PLANS)
  R/solve/<set>.json   blind solver log, only written by `solve-record`
  R/check/<set>.json   adversarial checker log, only written by `check-record`
<set>: space geography body history animals inventions | bible food music screen sports everyday | bibleeasy biblepeople biblehard
The easy and the hard Bible set have their own mix of levels (PLANS). Their source pages are the books of the World English Bible, a public
domain translation, as plain text; the checker also reads the verse in the King James Version, so no answer hangs on one translation.

The second six have stricter rules (SETS_2) and three more files per set:
  R/evidence/<set>.json   writer   {id: {"answer": {"url", "quote"}, "why": {"url", "quote"}}}: the passage you read, copied word for
                          word (5-60 words; " ... " joins two passages of the same page), url = the item's source or source2.
                          Optional "manual": "why the script cannot read this page" (a PDF, for example)
  R/why_short/<set>.json  writer   {id: "short spoken line"}: exactly 20 ids = all 12 hard questions + 8 others, at most 10 words
  R/quotes/<set>.json     only written by `quotes`: were the quotes really on the page?
Stricter: every question needs a checker who opened the source (not only half), and no question may ask what one of our other
banks or packs asks (existing_rows).

Item: id "<set>-01".."<set>-50" | theme (exact name in THEMES) | q | options [4] | answer (one of options) |
  difficulty 1-3 | why (ONE spoken sentence, 8-18 words, a surprising reason that adds something new) |
  source (URL of the exact page) | checked "YYYY-MM-DD" | hard_to_guess true/false |
  common_wrong (the option people wrongly pick; required if hard_to_guess) |
  source2 (optional: second page, when one page backs the answer and another the why line) |
  image_key (optional: "flag:jp", "emoji:X", or a src/clip_source.py spec such as "nasa:<id>"; never hints the answer)
Every spoken word (q, answer, why, short line) must be known to the English voices: src/voice_check.py. An unchecked word is an error in
set, merge, check and final; the message says how to look it up.
Never add other keys. Option order in the set files does not matter: `merge` balances the answer positions.

Commands (python src/check_original_trivia.py ...):
  page <url> [word ...]        open a page as plain text; with words: only the passages around them (to copy quotes from)
  quotes <set>                 open every evidence page and look for the quotes (cached in .cache/quiz_pages)
  existing [word ...]          what our other banks already ask about these words (read it before writing)
  near <set>                   questions of our other banks that come close, to read by eye
  fit <set>                    play the set as 12 episodes: enough questions per game, length, text inside its boxes
  set <set>                    check one set file (writers: until 0 errors)
  blind <set>                  print the questions without key, why or source (all the solver may see)
  solve-record <set> <file>    file: {id: {"pick": option text, "confidence": 1-3, "ambiguous": option text or null, "note"}}
  check-record <set> <file>    file: {id: {"verdict": "ok" | "disputed", "level": "opened" | "search_excerpt" | "none",
                               "url", "evidence": what the page says, "note"}}
  status                       what each set still needs
  merge                        every set that passes the full rule -> data/original_trivia.json (and the second six's short lines
                               -> data/quiz_why_short.json), lists the ones held back. Exits 1 and writes nothing when a published
                               set would drop out; also exits 1 when a new set is held back with an unchecked word
  check                        the first six set files together + the shipped bank: schema, sizes, balance, duplicates, overlap
  final [--allow-excerpts]     check + every gate of all twelve sets + flag hints = the acceptance test
  flags                        check data/flag_hints.json; flags --todo prints a skeleton of the flags that need a line
  sample [set] [seed]          30 random why lines for a person-style read
A log entry stores a hash of the question, so any edit makes it stale and that question must be solved / checked again.
"opened" means the page itself was opened and read. A search result summary is "search_excerpt", never "opened".
"""
import datetime as dt, functools, hashlib, html, json, random, re, sys, unicodedata
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
WORK = ROOT / "research" / "original_quiz_bank"
BANK = ROOT / "data" / "original_trivia.json"
HINTS = ROOT / "data" / "flag_hints.json"
SHORT = ROOT / "data" / "quiz_why_short.json"
CACHE = ROOT / ".cache" / "quiz_pages"
SETS_1 = {"space": "Space", "geography": "World Geography", "body": "The Human Body",
          "history": "History's Strange Moments", "animals": "Animals", "inventions": "Everyday Inventions"}
SETS_2 = {"bible": "The Bible", "food": "Food and Drink", "music": "Music", "screen": "Movies and TV",
          "sports": "Sports", "everyday": "Inventions and Everyday Things",
          # 2026-12-24: three more Bible episodes, every line checked against the World English Bible and the King James Version
          "bibleeasy": "The Bible: Easy Mix", "biblepeople": "The Bible: Characters", "biblehard": "The Bible: Hard"}
THEMES = {**SETS_1, **SETS_2}
SHORT_N, SHORT_WORDS = 20, 10   # spoken why lines per set (all hard questions + 8 others), words in each at most
PLAN = {1: 18, 2: 20, 3: 12}
PLANS = {"bibleeasy": {1: 34, 2: 16, 3: 0}, "biblehard": {1: 0, 2: 25, 3: 25}}  # the others: PLAN. Must be the sums of the theme's curve in quiz_theme.py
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
# second six: may be out of date within a year (only a warning: the writer decides, and names the year when it can change)
SOON = re.compile(r"\b(records?|reigning|defending|(highest|top)[- ]grossing|best[- ]selling|most[- ]\w+|all[- ]time|ever|still|today|nowadays|"
                  r"these days|to this day|no other|no one else)\b", re.I)
QUOTED = re.compile(r"[\"\u201c]([^\"\u201d]+)[\"\u201d]")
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
    if it["id"].split("-")[0] in SETS_2:
        for k, t in (("question", q), ("why", why)):
            if SOON.search(t) and not YEAR.search(t): w.append(f"{k} may be out of date soon ({SOON.search(t)[0]!r}): sure for years, or name the year")
        if any(len(m.split()) > 8 for t in (q, why) for m in QUOTED.findall(t)): e.append("a quotation over 8 words (no lyrics, no long quotes)")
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


def _bank_paths():
    d = ROOT / "data"
    return sorted(d.glob("*_trivia.json")) + [d / "worksheet_packs.json", ROOT / "products" / "quiz_book_tests.json"]


@functools.lru_cache(None)
def _existing(root):
    out = []
    for p in _bank_paths():
        if not p.exists(): continue
        x = json.loads(p.read_text(encoding="utf-8")); n = p.stem
        if n == "original_trivia": out += [(it["id"], it["q"], it["answer"]) for it in x if it["id"].split("-")[0] in SETS_1]
        elif n == "worksheet_packs": out += [(f"pack {k['id']}", q["q"], q["a"]) for k in x["packs"] for q in k["questions"] if not q.get("img")]
        elif n == "quiz_book_tests": out += [(f"book {t['name']}", q[0], q[1]) for t in x["tests"] for q in t["questions"]]
        else: out += [(f"{n.split('_')[0]} special", q["q"], q["answer"]) for r in x for q in r["questions"]]
    for d in ("products", "src"):
        if str(ROOT / d) not in sys.path: sys.path.append(str(ROOT / d))
    import kids_bank, quiz_bank
    out += [(f"kids {name}", x[0], x[1]) for name, qs in kids_bank.KIDS_ROUNDS for x in qs]
    out += [("this or that", f"{q} {a} or {b}", a if k == "a" else b) for q, a, b, k, *_ in quiz_bank.THIS_OR_THAT]
    return list(dict.fromkeys((a, str(b), str(c)) for a, b, c in out))


def existing_rows():
    """[(where, question, answer)] of every English text question we already have: the first six sets, the seasonal specials,
    the worksheet packs, the quiz book, the kids' quiz and This or That. Not in it: the Spanish and Portuguese banks (another
    language) and OpenTDB (only hashes of the used ones, see used_database_errors)."""
    return _existing(str(ROOT))


def other_new_sets(slug):
    return [(it["id"], it["q"], it["answer"]) for s in SETS_2 if s != slug for it in _rows(load(WORK / "sets" / f"{s}.json", []))[2]]


def overlap_errors(items, rows=None):
    """Second six: nothing may ask what another bank of ours asks."""
    rows = existing_rows() if rows is None else rows
    return [f"{it['id']}: same question as {w}: {q!r}" for it in items for w, q, a in rows if same_question(it["q"], it["answer"], q, a)]


def near(items, rows):
    """[(id, where, question, answer)] that share the answer and a word, or most words. Read by eye: is it the same fact?"""
    out = []
    for it in items:
        t, a = tokens(it["q"]), norm(it["answer"])
        for w, q, b in rows:
            u, nb = tokens(q), norm(b); c = len(t & u)
            same = a == nb or min(len(a), len(nb)) > 3 and (a in nb or nb in a)
            if same and c or c >= 2 and c / max(1, min(len(t), len(u))) >= 0.6: out.append((it["id"], w, q, b))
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
    for k, n in PLANS.get(slug, PLAN).items():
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
    """(errors, warnings) for a merged list that should hold exactly these sets (default: all of them)."""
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


# ---- the second six: quotes and short spoken lines ----
def evidence_errors(items, ev):
    """The writer's passages: one for the answer and one for the why line of every question."""
    if not isinstance(ev, dict): return ["evidence must be {id: {answer, why}}"]
    ids = {it["id"] for it in items}; e = [f"{i}: evidence for a question that is not in the set" for i in ev if i not in ids]
    for it in items:
        r, i = ev.get(it["id"]), it["id"]
        if not isinstance(r, dict) or set(r) != {"answer", "why"}: e.append(f"{i}: evidence needs exactly 'answer' and 'why'"); continue
        for k, x in r.items():
            if not isinstance(x, dict) or not {"url", "quote"} <= set(x) <= {"url", "quote", "manual"}: e.append(f"{i} {k}: evidence needs url and quote"); continue
            if not any(same_url(x["url"], it[f]) for f in ("source", "source2") if f in it): e.append(f"{i} {k}: url is not the item's source or source2")
            n = len(words(x["quote"]))
            if not 5 <= n <= 60: e.append(f"{i} {k}: quote has {n} words, needs 5-60")
        if "source2" in it and not any(isinstance(x, dict) and same_url(x.get("url"), it["source2"]) for x in r.values()):
            e.append(f"{i}: source2 backs nothing, drop it")
    return e


def short_errors(items, short):
    """The spoken why lines: all hard questions and enough others, each short enough to say in 4 seconds."""
    if not isinstance(short, dict): return ["why_short must be {id: line}"]
    by, e = {it["id"]: it for it in items}, []
    e += [f"{i}: short line for a question that is not in the set" for i in short if i not in by]
    e += [f"{i}: hard question without a short line" for i, it in by.items() if it["difficulty"] == 3 and i not in short]
    need = max(SHORT_N, sum(it["difficulty"] == 3 for it in items))
    if len(short) != need: e.append(f"{len(short)} short lines, needs {need} (all hard questions + others)")
    for i, t in short.items():
        if i not in by: continue
        if not isinstance(t, str): e.append(f"{i}: short line must be text"); continue
        e += [f"{i}: {m}" for m in sentence_errors(t, 3, SHORT_WORDS, "short line")]
        if len(t.split()) > SHORT_WORDS or not t.endswith("."): e.append(f"{i}: short line needs at most {SHORT_WORDS} words and a full stop")
        if re.search("[\u2013\u2014]", t): e.append(f"{i}: no en or em dashes")
        full = " ".join((by[i]["why"], by[i]["q"], by[i]["answer"]))
        e += [f"{i}: number {n} of the short line is not in the question or its why line" for n in re.findall(r"\d[\d,]*", t) if n not in full]
        if norm(t) == norm(by[i]["answer"]): e.append(f"{i}: short line only repeats the answer")
    return e


def quote_hash(x):
    return hashlib.sha1(f"{x.get('url')}|{x.get('quote')}|{x.get('manual', '')}".encode()).hexdigest()[:12]


def quote_errors(items, ev, log):
    e = []
    for it in items:
        for k in ("answer", "why"):
            x = ((ev or {}).get(it["id"]) or {}).get(k); r = ((log or {}).get(it["id"]) or {}).get(k)
            if not isinstance(x, dict): continue  # evidence_errors says so
            if not r or r["hash"] != quote_hash(x): e.append(f"{it['id']} {k}: quote not looked up, run quotes")
            elif r["result"] not in ("found", "manual"): e.append(f"{it['id']} {k}: {r['result']}")
    return e


def fetch(url):
    """Raw page, cached. Never works around a refusal: a site that says no needs another source."""
    p = CACHE / (hashlib.sha1(url.encode()).hexdigest()[:20] + ".html")
    if p.exists(): return p.read_text(encoding="utf-8")
    import time, urllib.error, urllib.request
    from urllib.parse import quote
    req = urllib.request.Request(quote(url.split("#")[0], safe=":/?&=%+,;@()'!*~$"), headers={"User-Agent": "Mozilla/5.0 (compatible; source-check/1.0)", "Accept": "text/html,*/*"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as f: raw, kind = f.read(), f.headers.get("Content-Type", "")
            break
        except urllib.error.HTTPError as x:
            if x.code not in (429, 503) or i == 2: raise
            time.sleep(4 * (i + 1))
    if "html" not in kind and "text" not in kind and "json" not in kind: raise ValueError(f"not a text page ({kind})")
    t = raw.decode("utf-8", "replace"); CACHE.mkdir(parents=True, exist_ok=True); p.write_text(t, encoding="utf-8")
    time.sleep(0.3); return t


def plain(page, scripts=False):
    """HTML -> text, without Wikipedia's [1] marks."""
    t = re.sub(r"(?is)<(style|noscript)\b.*?</\1>|<!--.*?-->|<sup[^>]*class=\"[^\"]*reference.*?</sup>", " ", page)
    if not scripts: t = re.sub(r"(?is)<script\b.*?</script>", " ", t)
    t = re.sub(r"(?i)</?(b|i|a|em|strong|span|u|sup|sub|small|abbr|cite|bdi|q)\b[^>]*>", "", t)
    t = re.sub(r"(?i)<(/p|/li|/h\d|/tr|br|/div)[^>]*>", "\n", t); t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s*\n\s*", "\n", re.sub(r"[ \t\r\xa0]+", " ", t)).strip()


def find_quote(x):
    """"found", "manual" or what went wrong."""
    try: page = fetch(x["url"])
    except Exception as err: return "manual" if x.get("manual") else f"page not opened: {str(err)[:90]}"
    bits = [norm(b) for b in re.split(r"\s*(?:\.\.\.|\u2026|\[[^\]]*\])\s*", x["quote"]) if norm(b)]
    if any(len(b) < 12 for b in bits) and len(bits) > 1: return "a passage beside the ... is too short to look up"
    for scripts in (False, True):
        t = re.sub(r"\W", "", plain(page, scripts).lower())
        if bits and all(b in t for b in bits): return "found"
    return "manual" if x.get("manual") else "quote is not on the page (copy it word for word)"


def look_up(ev, old=None):
    from concurrent.futures import ThreadPoolExecutor
    todo = [(i, k, x) for i, r in ev.items() if isinstance(r, dict) for k, x in r.items() if isinstance(x, dict) and {"url", "quote"} <= set(x)]
    urls = list(dict.fromkeys(x["url"] for *_, x in todo))
    def warm(u):
        try: fetch(u)
        except Exception: pass  # find_quote reports it
    with ThreadPoolExecutor(3) as ex: list(ex.map(warm, urls))
    out, day = {}, dt.datetime.now(dt.timezone.utc).date().isoformat()
    for i, k, x in todo:
        prev, h = ((old or {}).get(i) or {}).get(k), quote_hash(x)
        out.setdefault(i, {})[k] = prev if prev and prev["hash"] == h and prev["result"] == "found" else {"result": find_quote(x), "hash": h, "date": day}
    return out


def fit_errors(slug, items, seeds=12):
    """Second six: the set as a whole episode of quiz_theme.py, with a made-up voice speed (about Kokoro at 1.1)."""
    import numpy as np, questions as Q, quiz_theme as QT
    short = load(WORK / "why_short" / f"{slug}.json", {}); theme = THEMES[slug]; e = set(); lens = []
    qs = [dict(it, difficulty={1: "easy", 2: "medium", 3: "hard"}[it["difficulty"]], **({"why_short": short[it["id"]]} if it["id"] in short else {})) for it in items]
    voice = lambda t, v: np.zeros(int(QT.SR * (0.35 + len(t.split()) / 2.9)), np.float32)
    pool, lines = Q.theme_pool, QT.fit_lines
    def spy(text, weight, size, max_w, max_h, rows, low=30):
        f, ls = lines(text, weight, size, max_w, max_h, rows, low); d = QT.ImageDraw.Draw(QT.Image.new("RGB", (8, 8)))
        if len(ls) > rows or max(d.textlength(x, font=f) for x in ls) > max_w or len(ls) * f.size > max_h: e.add(f"text does not fit its box: {text!r}")
        return f, ls
    try:
        Q.theme_pool = lambda used=None: {theme: [dict(q) for q in qs]}
        for s in range(seeds):
            try: rounds = QT.pick_rounds(theme, random.Random(s), used=set())
            except RuntimeError as x: e.add(f"not enough questions that work without their options on screen: {x}"); continue
            lens.append(QT.timeline(rounds, theme, "50 questions, 60 points. Can you score 48?", "v", voice, soon="Space Quiz")[3])
        if lens and (max(lens) > QT.LIMIT or min(lens) < 540): e.add(f"episode is {min(lens):.0f}-{max(lens):.0f} s, needs 540-{QT.LIMIT}")
        QT.fit_lines = spy; rng = random.Random(1)
        for m in QT.ROUND_MODES:
            sc = QT.Scene([{"mode": m, "name": QT.MODES[m][0], "qs": [QT.prepare(q, m, rng, k % 2 == 0) for k, q in enumerate(qs)]}], theme, 0, 1, "World Geography Quiz")
            for i in range(1, len(qs) + 1):
                sc.tile(i, 0, "on")
                if m == "pick": sc.card(i); sc.why(i, qs[i - 1]["why"])
                if m == "judge": sc.claim(i, False); sc.claim(i, True)
    finally: Q.theme_pool, QT.fit_lines = pool, lines
    if lens: print(f"{slug}: {seeds} trial episodes of {min(lens):.0f}-{max(lens):.0f} s")
    return sorted(e)


def writer_errors(slug, items):
    """What a writer of the second six must bring to 0 on top of set_errors."""
    ev = load(WORK / "evidence" / f"{slug}.json", {})
    return (evidence_errors(items, ev) + quote_errors(items, ev, load(WORK / "quotes" / f"{slug}.json"))
            + short_errors(items, load(WORK / "why_short" / f"{slug}.json", {})))


def voice_errors(slug, items):
    """Words of this set (short lines included) nobody has checked for the English voices, see voice_check.py."""
    import voice_check
    good = [it for it in items if isinstance(it, dict) and all(isinstance(it.get(k), str) for k in ("id", "q", "answer", "why"))]
    short = load(WORK / "why_short" / f"{slug}.json", {}) if slug in SETS_2 else {}
    return voice_check.question_errors(good, {i: t for i, t in short.items() if isinstance(t, str)})


def set_blockers(slug, items):
    """Why this set may not be published yet ([] = ready). This is the gate used by `merge` and the tests."""
    e = set_errors(slug, items)[0]
    if slug in SETS_2 and e: return e  # not a full set yet: the rest of the gate says nothing useful
    log = load(WORK / "check" / f"{slug}.json")
    e = e + solve_errors(items, load(WORK / "solve" / f"{slug}.json")) + check_log_errors(items, log, allow_excerpts=slug in WAIVED) + voice_errors(slug, items)
    if slug in SETS_2:
        e += writer_errors(slug, items)
        e += [f"{it['id']}: the checker did not open the source" for it in items
              if it["difficulty"] != 3 and it["id"] in (log or {}) and log[it["id"]]["level"] != "opened" and slug not in WAIVED]
    return e


def new_short(ready):
    """{id: {short, why}} for data/quiz_why_short.json: the lines of the second six that are ready, tied to their why line."""
    out = {}
    for s in ready:
        if s not in SETS_2: continue
        why = {it["id"]: it["why"] for it in load(WORK / "sets" / f"{s}.json")}
        out |= {i: {"short": t, "why": hashlib.sha1(why[i].encode()).hexdigest()[:10]} for i, t in sorted(load(WORK / "why_short" / f"{s}.json").items())}
    return out


def merged_short(ready):
    return {k: v for k, v in load(SHORT, {}).items() if k.split("-")[0] not in SETS_2} | new_short(ready)


def shipped_errors(bank):
    """The shipped bank must be exactly the ready sets, unchanged."""
    if not isinstance(bank, list): return ["the bank must be a list"]
    sets = {s: load(WORK / "sets" / f"{s}.json", []) for s in THEMES}
    ready = [s for s in THEMES if not set_blockers(s, sets[s])]
    have = {it.get("id", "").split("-")[0] for it in bank if isinstance(it, dict)}
    e = [f"{s}: in the bank but its set does not pass the full rule" for s in THEMES if s in have and s not in ready]
    e += [f"{s}: passes the full rule but is not in the bank, run merge" for s in ready if s not in have]
    if not e and bank != arrange([it for s in ready for it in sets[s]]): e.append("the bank differs from the set files, run merge")
    if not e and any(s in SETS_2 for s in ready) and load(SHORT, {}) != merged_short(ready): e.append("the short why lines differ from the set files, run merge")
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
    if cmd == "set":
        slug, items = args[0], get_set(args[0]); e, w = set_errors(slug, items)
        if slug in SETS_2 and isinstance(items, list):
            good = _rows(items, slug)[2]; e += overlap_errors(good) + overlap_errors(good, other_new_sets(slug)) + writer_errors(slug, good)
        return show(slug, e + (voice_errors(slug, items) if isinstance(items, list) else []), w)
    if cmd == "page":
        t = plain(fetch(args[0])); ws = [x.lower() for x in args[1:]]
        ls = [l for l in t.split("\n") if len(l) > 30 and (not ws or any(x in l.lower() for x in ws))]
        try: print("\n".join(ls)[:12000] or "no such passage", flush=True)
        except BrokenPipeError: sys.stderr.close()  # piped into head
        return 0
    if cmd == "quotes":
        get_set(args[0]); p = WORK / "quotes" / f"{args[0]}.json"; ev = load(WORK / "evidence" / f"{args[0]}.json", {})
        log = look_up(ev, load(p, {})); save(p, log)
        bad = [f"{i} {k}: {r['result']}" for i, x in log.items() for k, r in x.items() if r["result"] not in ("found", "manual")]
        return show(f"quotes {args[0]} ({sum(len(x) for x in log.values())} looked up)", bad,
                    [f"{i} {k}: not looked up by the script, the checker must read it" for i, x in log.items() for k, r in x.items() if r["result"] == "manual"])
    if cmd == "near":
        items = get_set(args[0]); by = {it["id"]: it for it in items}
        for i, w, q, a in near(items, existing_rows() + other_new_sets(args[0])): print(f"{i} {by[i]['q']!r} = {by[i]['answer']!r} | {w}: {q!r} = {a!r}")
        return 0
    if cmd == "existing":
        for w, q, a in existing_rows():
            if not args or any(x.lower() in f"{w} {q} {a}".lower() for x in args): print(f"{w}: {q} = {a}")
        return 0
    if cmd == "fit": return show(f"fit {args[0]}", fit_errors(args[0], get_set(args[0])))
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
                  f"check open {len(check_log_errors(items, lg))}, gate open {len(set_blockers(s, items))} (levels: " + ", ".join(f"{k} {sum(r['level'] == k for r in lg.values())}" for k in ("opened", "search_excerpt", "none")) + ")")
        print(f"flag hints: {len(flag_errors(load(HINTS, {})))} errors")
        return 0
    if cmd == "merge":
        sets = {s: load(WORK / "sets" / f"{s}.json", []) for s in THEMES}
        shipped = {it["id"].split("-")[0] for it in load(BANK, [])}  # a pack written later must not throw out a published set
        first = lambda s: [] if s in shipped or s in SETS_1 else overlap_errors(sets[s]) + fit_errors(s, sets[s])
        held = {s: b for s in THEMES if (b := set_blockers(s, sets[s]) or first(s))}
        for s, b in held.items(): print(f"HELD BACK {s}: {len(b)} open, first: {b[0]}")
        if lost := sorted(shipped & set(held)):
            print(f"nothing written: this would drop published questions ({' '.join(lost)}); fix the points above first"); return 1
        ready = [s for s in THEMES if s not in held]
        items = arrange([it for s in ready for it in sets[s]])
        if show("merge", *bank_errors(items, ready)): return 1
        if any(s in SETS_2 for s in ready):
            rows = merged_short(ready)
            SHORT.write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in rows.items()) + "\n}\n", encoding="utf-8")
        save(BANK, items); print(f"wrote {BANK.relative_to(ROOT)}: {len(items)} questions, sets: {' '.join(ready) or 'none'}")
        return show("spoken words of the held back sets", [m for s in held for m in voice_errors(s, sets[s])])
    if cmd == "flags":
        if "--todo" in args:
            names, look = flag_names(), lookalikes(); have = load(HINTS, {}).get("flags", {})
            print(json.dumps({c: {"name": names[c], "hint": "", "lookalikes": sorted(look.get(c, ())), "source": "", "checked": ""}
                              for c in pack_flags() if c not in have}, ensure_ascii=False, indent=1)); return 0
        return show("flag hints", flag_errors(load(HINTS, {})))
    if cmd == "sample":
        items = load(WORK / "sets" / f"{args[0]}.json", []) if args and args[0] in THEMES else load(BANK) or []
        for it in random.Random(args[-1] if args else None).sample(items, min(30, len(items))): print(f"{it['id']} | {it['q']} | {it['answer']} | {it['why']}")
        return 0
    if cmd in ("check", "final"):
        if not BANK.exists(): print(f"missing {BANK}"); return 1
        sets = {s: get_set(s) for s in (THEMES if cmd == "final" else SETS_1)}
        rc = show(f"all {len(sets)} sets", *bank_errors(arrange([it for s in sets for it in sets[s]]), list(sets)))
        rc |= show("shipped bank", shipped_errors(load(BANK)))
        if cmd == "check": return rc
        ex = "--allow-excerpts" in args
        for s in THEMES:
            rc |= show(f"{s} blind solve", solve_errors(sets[s], load(WORK / "solve" / f"{s}.json")))
            rc |= show(f"{s} source check", check_log_errors(sets[s], load(WORK / "check" / f"{s}.json"), ex))
            if s in SETS_2: rc |= show(f"{s} full gate", set_blockers(s, sets[s]))
        rc |= show("flag hints", flag_errors(load(HINTS, {})))
        if ex: print("NOTE: --allow-excerpts counts search summaries as sources. The plan asks for OPENED sources, so say so in the report.")
        return rc
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
