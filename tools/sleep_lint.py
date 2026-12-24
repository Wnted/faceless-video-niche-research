"""Checks the written sleep episodes (2 hours: scripts/sleep/010+, one hour: 001 to 009) before anyone renders them.

    python tools/sleep_lint.py 010                 # one episode: script + source table + repetition
    python tools/sleep_lint.py --draft 010         # while writing: length and chapter count only warn, table gaps are counted
    python tools/sleep_lint.py --missing 010       # list every number, date and superlative without a row
    python tools/sleep_lint.py --stub 010          # same, printed as ready-to-fill TSV rows (append to the table, then fill)
    python tools/sleep_lint.py --final             # every 010+ episode and every checked 001-009, plus the second checker's log
    python tools/sleep_lint.py --final --allow-excerpts   # accept rows read only as search excerpts (said loudly)
Exit 0 = pass, 1 = errors, 2 = bad arguments.

HELD    scripts/sleep/held/ is where a finished script waits for its opened sources and its pictures. longform_sleep.py only looks at scripts/sleep/*.md,
        so nothing in held/ can be uploaded. Move the .md up one folder only when every sourced row says "opened"
        and in the same commit that adds its pins: a 010+ script in scripts/sleep with an excerpt row or too few pins fails here and in tests/test_sleep_lint.py.
SCRIPT  scripts/sleep/held/<nnn-slug>.md, later scripts/sleep/<nnn-slug>.md
    # Episode Title
    title: Concrete promise | {length} Space Documentary for Sleep     keep {length} as is, the renderer fills in "2 Hour"
    alt_title: a second, different promise in the same shape
    thumb_text: 2 to 4 words
    order: 10          (2 to 19, lowest first, a tie goes by file name)
    not_before: 2026-12-29     (optional: no automatic upload before this UTC day, and nothing behind it jumps ahead)
    intro: the spoken opening, 2 to 4 sentences, unique to this episode
    intro_visual: one specific search term
    tags: at least five, comma separated
    sources:
    - NASA Science, Io facts: https://...        (one line each, 12 or more, 2600 characters in all)
    ## Chapter title        (spoken aloud)
    visuals: Io volcano Voyager image, Pele plume Io, ...    (6 to 10 per chapter, each names a real thing, no commas
                                                          inside; a chapter may have several visuals: lines, each for
                                                          the paragraphs below it; terms are also stock-search words)
    plain paragraphs, blank line between them. No markdown, no digits (the voice reads 1977 as "nineteen hundred
    seventy-seven"): write numbers as they are said, "nineteen seventy-seven", "four point six billion".

SOURCE TABLE  scripts/sleep/sources/<nnn-slug>.tsv, tab separated, first line = COLS
    claim_id      010-c03-07 = episode, chapter (00 = intro or header), running number
    chapter       chapter number, 0 = intro / header
    quote         the exact words from the script (one sentence or part of it) that hold the claim
    kind          number | date | superlative | fact | quote | narrative
                  narrative = not a claim ("take one slow breath"); url stays empty, evidence says why
    source_title  page or paper title
    url           the exact page
    evidence      what the source says, in its own figures and units
    access        opened (page itself read) | excerpt (only a search excerpt was read) | unverified
CAPTIONS  scripts/sleep/sources/<nnn-slug>.captions.json, NASA's own record of every pinned NASA picture (images-api.nasa.gov):
    {"PIA00001": {"title", "caption", "creator", "photographer"}}. lint_rights reads who made each picture from it.
CHECK LOG  scripts/sleep/sources/<nnn-slug>.checks.tsv, written only by the second checker, one line per check, newest last
    claim_id, checker, result (confirmed | fixed | removed | unresolved), quote (as it stands now), before (old wording
    if fixed), note (what the source said). If a quote changes later, its check no longer counts.
ONE HOUR  Episodes 001 to 009 are the older one-hour format, and 014 (history) uses it too. They get the ONE_HOUR numbers below, may cite Wikipedia pages, and
    their visuals may be plain names ("open sea swell"), but then every single one needs a pinned clip. All else is the same.
    --final checks them as soon as they have a second-check log.
"""
import argparse, csv, json, random, re, sys, zlib
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
COLS = ["claim_id", "chapter", "quote", "kind", "source_title", "url", "evidence", "access"]
CHECK_COLS = ["claim_id", "checker", "result", "quote", "before", "note"]
FIELDS = ["title", "alt_title", "thumb_text", "order", "intro", "intro_visual", "tags", "sources"]
OPTIONAL = ["not_before"]
KINDS = {"number", "date", "superlative", "fact", "quote", "narrative"}
WORDS, MINUTES, MIN_CHAPTERS, MIN_SOURCES, MIN_CHECKS = (16000, 20000), (110, 135), 12, 12, 80
# Kokoro at speed 0.85. af_heart: the full dry render of 010 (run 51197568130, 113.5 min). The other two: only 14 lines of
# episode 002, and that sample was 10% too slow for af_heart, so expect up to 10% less. longform_sleep.py picks the voice from the file name.
WPM = {"bf_emma": 178, "am_michael": 144, "af_heart": 177}   # GAP and SPLIT mirror src/longform_sleep.py
GAP, SPLIT = 1.4, 110
SHARED = 8    # words in a row that no two episodes, and no two places in one episode, may share
SHARED_OLD = 10  # same against the facts and explained scripts
MAX_SENT, NARRATIVE_MAX = 40, 0.20
PINNED_MIN = 0.85  # share of an episode's visuals with a reviewed clip before it may leave held/ (same bar as clip-pinning-pass)
HOSTS = ("nasa.gov", "esa.int", "usgs.gov", "noaa.gov", "stsci.edu", "hubblesite.org", "webbtelescope.org", "eso.org",
         "noirlab.edu", "nrao.edu", "iau.org", "caltech.edu", "jhuapl.edu", "swri.org", "si.edu", "jaxa.jp", "isas.jaxa.jp",
         "esahubble.org", "esawebb.org", "cosmos.esa.int", "doi.org", "nature.com", "science.org", "arxiv.org",
         "iop.org", "aanda.org", "wiley.com", "sciencedirect.com", "springer.com", "annualreviews.org", "pnas.org",
         "oup.com", "aps.org", "harvard.edu", "nih.gov", "royalsociety.org", "rmg.co.uk", "planetary.org", "nobelprize.org")

# The one-hour episodes (001 to 009): the numbers they were written to. Their pictures are named for what they show, so nothing may go to stock search.
ONE_HOUR = {"words": (8000, 11000), "minutes": (50, 85), "sources": 12, "visuals": (4, 40), "chapter_words": 200, "pinned": 1.0}
TWO_HOUR = {"words": WORDS, "minutes": MINUTES, "sources": MIN_SOURCES, "visuals": (6, 10), "chapter_words": 300, "pinned": PINNED_MIN}
ONE_HOUR_HOSTS = ("en.wikipedia.org", "images.metmuseum.org")
ONE_HOUR_ALSO = ("014",)  # numbered after the two-hour ones, but history: one hour long and shown with historical art

UNITS = "zero two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen " \
        "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion trillion " \
        "hundreds thousands millions billions trillions dozen dozens half twice double triple quarter quarters thirds"
ORD = "third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth " \
      "seventeenth eighteenth nineteenth twentieth thirtieth hundredth thousandth millionth billionth"
MEASURE = "percent degrees? kilomet\\w+ met(?:er|re)s? miles? feet foot inch(?:es)? tons? tonnes? kilograms? grams? pounds? " \
          "seconds? minutes? hours? days? weeks? months? years? decades? centur\\w+ astronomical light|point times? in out"
NUM = re.compile(r"\b(?:%s|%s)\b|\bone (?=(?:%s)\b)" % ("|".join(UNITS.split()), "|".join(ORD.split()),
                 "|".join(MEASURE.replace("|", " ").split())), re.I)
DATE = re.compile(r"\b(?:January|February|April|June|July|August|September|October|November|December|"
                  r"(?:[Ii]n|of|[Oo]n|[Bb]y|until|[Ss]ince|[Ll]ate|[Ee]arly|mid) (?:March|May))\b")
EST = set("biggest smallest largest highest lowest hottest coldest warmest coolest brightest darkest dimmest faintest fastest "
          "slowest oldest youngest longest shortest tallest deepest closest nearest farthest furthest heaviest lightest densest "
          "thickest thinnest strongest weakest widest richest earliest latest greatest outermost innermost roundest smoothest "
          "driest wettest busiest calmest quietest steepest flattest hardest softest simplest purest newest windiest "
          "stormiest commonest rarest tiniest broadest narrowest lightest finest".split())
SUP = re.compile(r"\b(?:%s)\b|\bmost (?!of\b|likely\b)(?:\w+ous|\w*[^s\W])\b|\bleast (?!of\b|one\b|a\b|two\b)\w+|\bthe only\b|\bfirst (?:ever|to|time|person|people|human|"
                 r"spacecraft|probe|mission|known|discovered|seen|images?|pictures?|photographs?|close|flyby|orbiter|lander)\b|"
                 r"\bnever before\b|\bno other\b|\bany other\b" % "|".join(sorted(EST)), re.I)
CRAFT = re.compile(r"\b(?:Voyager|Pioneer|Apollo|Mariner|Venera|Luna|Viking|Explorer|Vega|Surveyor|Sputnik|Ranger|Artemis|Hayabusa|Chang'e)\s+$")
BANNED = ["you will never believe", "you won't believe", "get comfortable and relax", "close your eyes whenever you like",
          "mind blowing", "mind-blowing", "scientists are baffled", "nothing will prepare you", "little did", "buckle up",
          "did you know", "subscribe", "in this video", "delve", "tapestry", "it is important to note"]
ABBR = re.compile(r"\b(?:Dr|Mr|Mrs|St|vs|etc|approx|No)\.|\b(?:[A-Za-z]\.){2,}|\b(?:km|mph|kg|AU)\b")
GENERIC = {"space", "stars", "night sky", "galaxy", "planet", "planets", "universe", "outer space", "moon", "sun", "nebula"}


def one_hour(ep):
    return ep["id"][:3] < "010" or ep["id"][:3] in ONE_HOUR_ALSO


def limits(ep):
    return ONE_HOUR if one_hour(ep) else TWO_HOUR


def norm(s):
    return re.sub(r"\s+", " ", s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')).strip()


def sentences(text):
    return [x for x in re.split(r"(?<=[.!?])\s+", text) if x]


def parse(path):
    """Header fields (before the first '## ') and chapters. Existing episodes without a header give an empty one."""
    ep = {"id": path.stem, "path": path, "h1": "", "head": {}, "stray": [], "chapters": []}
    cur = field = None
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        ln = norm(raw)
        if not ln: continue
        if ln.startswith("## "):
            cur = {"n": len(ep["chapters"]) + 1, "title": ln[3:].strip(), "visuals": None, "clips": False, "paras": []}
            ep["chapters"].append(cur)
        elif cur is None:
            m = re.match(r"([a-z_]+):\s*(.*)$", ln)
            if ln.startswith("# "): ep["h1"] = ln[2:].strip()
            elif m and not ln.startswith("-"): field = m[1]; ep["head"][field] = m[2]
            elif field in ("sources", "intro"): ep["head"][field] = (ep["head"][field] + (" ; " if field == "sources" else " ") + ln).strip(" ;")
            else: ep["stray"].append((n, ln))
        elif ln.lower().startswith("visuals:"):
            cur["visuals"] = (cur["visuals"] or []) + [v.strip() for v in ln.split(":", 1)[1].split(",") if v.strip()]
        elif re.match(r"clips:", ln, re.I): cur["clips"] = bool(ln.split(":", 1)[1].strip())
        else:
            cur["paras"].append(ln)
    return ep


def spoken(ep):
    """[(chapter number, text)] of everything the voice reads: 0 = intro."""
    return [(0, ep["head"].get("intro", ""))] + [(c["n"], "\n".join([c["title"].rstrip(".?!") + "."] + c["paras"])) for c in ep["chapters"]]


def voice_of(ep):
    """Same draw as longform_sleep.main: the file name fixes the voice, so do not rename a finished episode."""
    return random.Random(zlib.crc32(ep["id"].encode()) % 10**9).choice(["bf_emma", "am_michael", "af_heart"])


def minutes(ep):
    words = lines = 0; wpm = WPM[voice_of(ep)]
    for c in ep["chapters"]:
        buf = 0
        words += len(c["title"].split()); lines += 1
        for s in (s for p in c["paras"] for s in sentences(p)):
            words += len(s.split()); buf += len(s) + 1
            if buf - 1 > SPLIT: lines += 1; buf = 0
        lines += bool(buf)
    return words / wpm + lines * GAP / 60


def nwords(ep):
    return sum(len(p.split()) for c in ep["chapters"] for p in c["paras"])


def tokens(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", norm(text).lower())


def grams(ep, n):
    """n-gram -> set of (chapter, position). Runs never cross a chapter border."""
    out = defaultdict(set)
    for ch, text in spoken(ep):
        t = tokens(text)
        for i in range(len(t) - n + 1): out[tuple(t[i:i + n])].add((ch, i))
    return out


def claims_in(text):
    """[(start, end, kind)] of every number, date and superlative in one sentence."""
    out = [(m.start(), m.end(), "date") for m in DATE.finditer(text)]
    out += [(m.start(), m.end(), "number") for m in NUM.finditer(text) if not CRAFT.search(text[:m.start()])]
    return sorted(out + [(m.start(), m.end(), "superlative") for m in SUP.finditer(text)])


def read_tsv(path, cols, err):
    if not path.exists(): err(f"missing {path.name}"); return []
    rd = csv.reader(path.read_text(encoding="utf-8").splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE)
    rows = list(rd)
    if not rows or rows[0] != cols: err(f"{path.name}: first line must be: {' | '.join(cols)} (tab separated)"); return []
    out = []
    for n, r in enumerate(rows[1:], 2):
        if not any(x.strip() for x in r): continue
        if len(r) != len(cols): err(f"{path.name}:{n}: {len(r)} columns, need {len(cols)}"); continue
        out.append(dict(zip(cols, (norm(x) for x in r)), _n=n))
    return out


def uncovered(ep, rows):
    """[(chapter, sentence, kinds, words)] for claim words no quote covers. A quote covers every place it occurs verbatim."""
    quotes = [r["quote"] for r in rows if r["quote"]]
    out = []
    for ch, text in spoken(ep):
        for s in (s for p in text.split("\n") for s in sentences(p)):
            hits = claims_in(s)
            if not hits: continue
            spans = [(m.start(), m.end()) for q in quotes for m in re.finditer(re.escape(q), s)]
            left = [h for h in hits if not any(a <= h[0] and s[h[0]:h[1]].rstrip() and b >= h[0] + len(s[h[0]:h[1]].rstrip()) for a, b in spans)]
            if left: out.append((ch, s, sorted({k for *_, k in left}), [s[a:b].strip() for a, b, _ in left]))
    return out


def good_host(url, extra=()):
    p = urlparse(url); h = (p.hostname or "").lower()
    return p.scheme == "https" and len(p.path + p.query) > 1 and (h in extra or any(h == x or h.endswith("." + x) for x in HOSTS)
                                    or h.endswith((".edu", ".gov", ".ac.uk")))


def unpinned(ep, sleep_dir):
    """Visuals (chapter, term) without a reviewed clip: no pin in clips/<id>.json and no 'clips:' line in the chapter."""
    p = sleep_dir / "clips" / f"{ep['id']}.json"
    pins = {k.lower() for k, v in json.loads(p.read_text(encoding="utf-8")).get("pins", {}).items() if v} if p.exists() else set()
    return [(c["n"], v) for c in ep["chapters"] if not c["clips"] for v in c["visuals"] or [] if v.lower() not in pins]


def lint_pins(ep, sleep_dir, err):
    """The upload gate: a script the picker can see must have its pictures chosen by hand."""
    total = sum(len(c["visuals"] or []) for c in ep["chapters"]); left = unpinned(ep, sleep_dir)
    done, need = 1 - len(left) / max(1, total), limits(ep)["pinned"]
    if ep["path"].parent.name != "held" and done < need:
        err(f"only {done:.0%} of its visuals are pinned (need {need:.0%}), so the picker would upload stock-search pictures: move it to scripts/sleep/held")
    return f"pictures {done:.0%} pinned" + (", held back from upload" if ep["path"].parent.name == "held" else "")


# "Image by the rover's own camera" names no owner: a machine or an unnamed crew, right after the "by"
MACHINE = re.compile(r"^(?:(?:an?|the|NASA'?s?|right-eye,?|[A-Z][\w-]+'?s?|space\w*|\d+)[ ,]+){0,6}(?:\([^)]*\) ?)?(?:\w+[ -]){0,3}(?:camera|imager|spacecraft|orbiter|lander|rover|helicopter|observatory|instrument|MastCam|MVIC|crew ?members?|crew|astronauts)\b")
MADE_BY = re.compile(r"citizen scien\w+ ([^\n]{0,80})|\b(?:created|processed|processing|enhanced|compiled|painted|drawn) by\b:? ([^\n]{0,80})|\bartists?: ?([^\n]{0,60})", re.I)


def owner_in(cap):
    """The first name in NASA's record of a picture (caption, creator, photographer) that may be somebody else's, or None.
    The rules are those of src/nasa_media.py. A web link and what follows it is no credit."""
    sys.path.insert(0, str(ROOT / "src"))
    import nasa_media as N
    text, names = cap.get("caption", ""), [cap.get("creator") or "", cap.get("photographer") or ""]
    for t in [text, *names]:
        m = N.THIRD.search(t)
        if m: return m[0].strip()
    named = [m[1] for m in N.NAMED.finditer(text)] + [next(g for g in m.groups() if g is not None) for m in MADE_BY.finditer(text)]
    for c in named + names:
        c = re.split(r"\|| {2}|https?:|\. (?=[A-Z][a-z]+ )|\.$", c.strip())[0].strip()
        if not c or MACHINE.match(c): continue
        m = N.OTHERS.search(c)
        if m: return m[0]
        who = N.stranger(c.replace("Univ. of", "University of"))
        if who: return who
    return None


def lint_rights(ep, sleep_dir, err):
    """Every NASA picture that is pinned needs NASA's own caption in sources/<id>.captions.json, and a caption that names an outsider
    needs "rights_ok_because" on its clip: who that is and why we may show it. A Creative Commons or copyright notice is never excused."""
    p, q = sleep_dir / "clips" / f"{ep['id']}.json", sleep_dir / "sources" / f"{ep['id']}.captions.json"
    clips = {k[5:]: v for k, v in (json.loads(p.read_text(encoding="utf-8")).get("clips", {}) if p.exists() else {}).items() if k.startswith("nasa:")}
    if not clips or ep["path"].parent.name == "held": return
    caps = json.loads(q.read_text(encoding="utf-8")) if q.exists() else {}
    sys.path.insert(0, str(ROOT / "src"))
    import nasa_media as N
    for i, m in clips.items():
        if i not in caps: err(f"picture {i}: NASA's caption is not in {q.name}"); continue
        third = N.THIRD.search(" ".join(str(x) for x in caps[i].values()))
        who = third[0].strip() if third else owner_in(caps[i])
        if who and (third or len(str(m.get("rights_ok_because", "")).split()) < 4): err(f"picture {i}: NASA's caption names {who[:50]!r}: take another picture" + ("" if third else ", or say in rights_ok_because why we may show it"))


def lint_lines(ep, sleep_dir, err):
    """"lines" in the pin file: each key must be the start of exactly one spoken line, else the wrong picture comes back in silence."""
    p = sleep_dir / "clips" / f"{ep['id']}.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if not d.get("lines"): return
    sys.path.insert(0, str(ROOT / "src"))
    import longform_sleep as L
    said = [l["text"] for c in L.load_episode(ep["path"])["chapters"] for l in c["lines"]]
    for k, ids in d["lines"].items():
        n = sum(t.startswith(k) for t in said)
        if n != 1: err(f"lines: {n} spoken lines start with {k!r}, need exactly 1")
        if not ids or any(i not in d["clips"] for i in ids): err(f"lines: {k!r} has a clip that is not in clips")


def lint_opened(ep, rows, err):
    """The other half of the upload gate. No flag switches it off: outside held/ every sourced claim needs a page that was opened."""
    if ep["path"].parent.name == "held": return
    real = [r for r in rows if r["kind"] != "narrative"]
    n = sum(r["access"] != "opened" for r in real)
    if n or not real: err(f"{n} of {len(real)} sourced claims rest on pages nobody opened: move it to scripts/sleep/held until every source has been read")


def lint_script(ep, err, warn, soft):
    h, lim, old_format = ep["head"], limits(ep), one_hour(ep)
    hosts = ONE_HOUR_HOSTS if old_format else ()
    if not ep["h1"]: err("no '# Title' line")
    for n, ln in ep["stray"]: err(f"line {n}: not a 'key: value' header line: {ln[:60]}")
    for k in FIELDS:
        if not h.get(k): err(f"header field missing: {k}")
    for k in set(h) - set(FIELDS) - set(OPTIONAL) - {"thumb_subject"}: err(f"unknown header field: {k}")
    for k in ("title", "alt_title"):
        x = h.get(k, "")
        if x and "{length}" not in x: err(f"{k}: must contain {{length}}, the renderer fills in the real one")
        if len(x.replace("{length}", "2 Hour")) > 100: err(f"{k} is over 100 characters")
        if re.search(r"\bhours?\b|\bminutes?\b", x, re.I): err(f"{k}: write {{length}}, not a fixed length")
    if h.get("title") and h.get("title") == h.get("alt_title"): err("alt_title repeats title")
    if h.get("thumb_text") and not 2 <= len(h["thumb_text"].split()) <= 4: err("thumb_text needs 2 to 4 words")
    if h.get("order") and not re.fullmatch(r"[2-9]|1\d", h["order"]): err("order must be 2 to 19")
    if "not_before" in h and not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", h["not_before"]): err("not_before must be a date like 2026-12-29")
    if h.get("intro") and not 2 <= len(sentences(h["intro"])) <= 4: err("intro needs 2 to 4 sentences")
    if h.get("tags") and len(h["tags"].split(",")) < 5: err("tags: at least five")
    urls = re.findall(r"https?://[^\s;]+", h.get("sources", ""))
    if len(set(urls)) < lim["sources"]: soft(f"sources: {len(set(urls))} different links, need {lim['sources']}")
    if len(h.get("sources", "")) > 2600: err("sources over 2600 characters (YouTube descriptions hold 5000 in all)")
    for u in urls:
        if not good_host(u, hosts): err(f"sources: not an exact page on a reputable host: {u}")
    n, m = nwords(ep), minutes(ep)
    (w0, w1), (m0, m1), (v0, v1) = lim["words"], lim["minutes"], lim["visuals"]
    if not w0 <= n <= w1: soft(f"{n} words, need {w0} to {w1}")
    if not m0 <= m <= m1: soft(f"about {m:.0f} min, need {m0} to {m1} (estimate for voice {voice_of(ep)})")
    if len(ep["chapters"]) < MIN_CHAPTERS: soft(f"{len(ep['chapters'])} chapters, need {MIN_CHAPTERS}")
    for t, k in Counter(c["title"].lower() for c in ep["chapters"]).items():
        if k > 1: err(f"chapter title used {k} times: {t}")
    for c in ep["chapters"]:
        w, v = f"chapter {c['n']} ({c['title']})", c["visuals"] or []
        if not v0 <= len(v) <= v1: err(f"{w}: {len(v)} visuals, need {v0} to {v1}")
        if len(set(x.lower() for x in v)) < len(v) and not old_format: err(f"{w}: a visual is listed twice")
        for x in v:
            if x.lower() in GENERIC or not old_format and (len(x.split()) < 2 or not re.search(r"[A-Z]", x)):
                err(f"{w}: visual names no specific subject (needs 2+ words and a proper name): {x}")
        if sum(len(p.split()) for p in c["paras"]) < lim["chapter_words"]: soft(f"{w}: under {lim['chapter_words']} words")
    for ch, text in spoken(ep) + [(0, h.get(k, "").split("|")[0].strip()) for k in ("title", "alt_title", "thumb_text")] + [(0, ep["h1"])]:
        at = f"chapter {ch}" if ch else "intro / header"
        for m_ in re.finditer(r"[\u2010-\u2015\u2212]|--|\s-\s|-\s|\s-", text): err(f"{at}: dash in: ...{text[max(0, m_.start() - 30):m_.end() + 30]!r}")
        for m_ in re.finditer(r"\d[\d,.]*", text): err(f"{at}: digits, write them as spoken: {m_[0]}")
        for m_ in re.finditer(r"[*_#`\[\]<>()|\u2026]|https?:|&|%|\u00b0", text): err(f"{at}: symbol the voice cannot read: {m_[0]!r}")
        for m_ in ABBR.finditer(text): err(f"{at}: abbreviation, write it out: {m_[0]}")
        for b in BANNED:
            if b in text.lower(): err(f"{at}: banned phrase: {b}")
        if "!" in text: err(f"{at}: exclamation mark")
        for s in (s for p in text.split("\n") for s in sentences(p)):
            if len(s.split()) > MAX_SENT: err(f"{at}: sentence of {len(s.split())} words, at most {MAX_SENT}: {s[:60]}...")
    alls = [s for c in ep["chapters"] for p in c["paras"] for s in sentences(p)]
    avg = sum(len(s.split()) for s in alls) / max(1, len(alls))
    if avg > 18: err(f"average sentence is {avg:.1f} words, at most 18")
    heads = Counter(" ".join(tokens(c["paras"][0])[:3]) for c in ep["chapters"] if c["paras"])
    for k, x in heads.items():
        if x > 2: err(f"{x} chapters open with the same words: {k}")
    for k, x in Counter(" ".join(tokens(s)[:3]) for s in alls).most_common(5):
        if x > 25: warn(f"{x} sentences start with '{k}'")
    return f"{n} words, about {m:.0f} min with voice {voice_of(ep)}, {len(ep['chapters'])} chapters, average sentence {avg:.1f} words"


def lint_repeats(ep, others, old, err):
    mine = grams(ep, SHARED)
    def runs(keys):  # merge overlapping n-grams into whole passages: (chapter, first token, last token)
        pos = sorted(p for k in keys for p in mine[k]); out = []
        for ch, i in pos:
            if out and out[-1][0] == ch and i <= out[-1][2] + 1: out[-1][2] = i
            else: out.append([ch, i, i])
        return out
    text = {ch: tokens(t) for ch, t in spoken(ep)}
    def report(label, keys, n=SHARED):
        for ch, a, b in runs(keys): err(f"chapter {ch}: {label}: \"{' '.join(text[ch][a:b + n])}\"")
    report("repeats itself", [k for k, v in mine.items() if len(v) > 1])
    for o in others:
        report(f"shared with {o['id']}", mine.keys() & grams(o, SHARED).keys())
    for ch, t in text.items():
        i = 0
        while i <= len(t) - SHARED_OLD:
            if tuple(t[i:i + SHARED_OLD]) in old:
                err(f"chapter {ch}: shared with {old[tuple(t[i:i + SHARED_OLD])]}: \"{' '.join(t[i:i + SHARED_OLD])}\""); i += SHARED_OLD
            else: i += 1


def old_scripts(root):
    """10-word runs of every English facts and explained script -> file name."""
    out = {}
    def walk(x):
        if isinstance(x, str): yield x
        elif isinstance(x, dict):
            for k, v in x.items():
                if k in ("hook", "text", "say", "lines", "chapters", "intro", "outro", "answer"): yield from walk(v)
        elif isinstance(x, list):
            for v in x: yield from walk(v)
    for p in sorted([*root.glob("scripts/facts/*/*.json"), *root.glob("scripts/longform_explained/**/*.json")]):
        try: data = json.loads(p.read_text(encoding="utf-8"))
        except ValueError: continue
        for s in walk(data):
            t = tokens(s)
            for i in range(len(t) - SHARED_OLD + 1): out.setdefault(tuple(t[i:i + SHARED_OLD]), p.name)
    return out


def lint_sources(ep, rows, err, soft, allow_excerpts, final):
    text = dict(spoken(ep)); pre = ep["id"][:3]; hosts = ONE_HOUR_HOSTS if one_hour(ep) else ()
    head = " ".join([ep["h1"]] + [ep["head"].get(k, "") for k in ("title", "alt_title", "thumb_text")])
    for i, n in Counter(r["claim_id"] for r in rows).items():
        if n > 1: err(f"claim_id used {n} times: {i}")
    for r in rows:
        w = f"tsv:{r['_n']} {r['claim_id']}"
        ch = int(r["chapter"]) if r["chapter"].isdigit() else -1
        if not re.fullmatch(rf"{pre}-c\d\d-\d+", r["claim_id"]): err(f"{w}: claim_id must look like {pre}-c03-07")
        elif int(r["claim_id"].split("-")[1][1:]) != ch: err(f"{w}: chapter column says {r['chapter']}")
        if ch not in text: err(f"{w}: no chapter {r['chapter']}")
        elif not r["quote"] or not any(r["quote"] in s for p in text[ch].split("\n") for s in sentences(p)) and not (ch == 0 and r["quote"] in head):
            err(f"{w}: quote is not in one sentence of chapter {ch}: {r['quote'][:70]}")
        if r["kind"] not in KINDS: err(f"{w}: kind must be one of {sorted(KINDS)}")
        if len(r["evidence"].split()) < 3: err(f"{w}: evidence is empty or too short")
        if r["kind"] == "narrative": continue
        if not r["source_title"] or not good_host(r["url"], hosts): err(f"{w}: needs a source title and an exact https page on a reputable host: {r['url'][:80]}")
        if r["evidence"] == r["quote"]: err(f"{w}: evidence repeats the script instead of the source")
        if r["access"] not in ("opened", "excerpt", "unverified"): err(f"{w}: access must be opened, excerpt or unverified")
        elif r["access"] == "unverified": soft(f"{w}: unverified, find a source or drop the claim")
        elif r["access"] == "excerpt" and final and not allow_excerpts: err(f"{w}: only a search excerpt was read, the page was not opened")
    real = [r for r in rows if r["kind"] != "narrative"]
    if rows and (len(rows) - len(real)) / len(rows) > NARRATIVE_MAX: err(f"{len(rows) - len(real)} of {len(rows)} rows are 'narrative', at most {NARRATIVE_MAX:.0%}")
    used = {r["url"].rstrip("/") for r in real}
    for u in re.findall(r"https?://[^\s;]+", ep["head"].get("sources", "")):
        if u.rstrip("/") not in used: soft(f"header source backs no row in the table: {u}")
    quoted = [r["quote"] for r in rows if r["kind"] == "quote"]
    for ch, t in text.items():
        for m in re.finditer(r'"[^"]*"?', t):
            if not any(m[0].strip('"') in q or q in m[0] for q in quoted): err(f"chapter {ch}: quotation marks without a 'quote' row: {m[0][:60]}")
    acc = Counter(r["access"] for r in real)
    return f"{len(real)} sourced claims ({acc['opened']} opened, {acc['excerpt']} excerpt only, {acc['unverified']} unverified), {len(rows) - len(real)} narrative"


def lint_checks(rows, log, err):
    last = {r["claim_id"]: r for r in log}  # newest line wins
    cur = {r["claim_id"]: r for r in rows}
    good = set()
    for i, r in last.items():
        w = f"checks:{r['_n']} {i}"
        if not r["checker"] or not r["note"]: err(f"{w}: checker and note must be filled in")
        if r["result"] == "removed":
            if i in cur: err(f"{w}: logged as removed but still in the table")
            else: good.add(i)
        elif r["result"] not in ("confirmed", "fixed"): err(f"{w}: {r['result'] or 'no result'}")
        elif i not in cur: err(f"{w}: no such claim in the table")
        elif r["quote"] != cur[i]["quote"]: err(f"{w}: the script changed after this check, check it again")
        elif cur[i]["kind"] != "narrative": good.add(i)
    if len(good) < MIN_CHECKS: err(f"second check: {len(good)} claims, need {MIN_CHECKS}")
    by = "; ".join(sorted({last[i]["checker"] for i in good}))  # who checked, in the words of the log: it may be the writer
    return f"{len(good)} claims checked ({sum(last[i]['result'] == 'fixed' for i in good)} fixed, {sum(last[i]['result'] == 'removed' for i in good)} removed) by: {by}"


def main(argv=None, root=ROOT):
    ap = argparse.ArgumentParser(description="Lint the 2-hour sleep episodes.")
    ap.add_argument("ids", nargs="*", help="episode numbers, e.g. 010 (default: every 010+ file)")
    for f in ("draft", "final", "missing", "stub", "allow-excerpts"): ap.add_argument("--" + f, action="store_true")
    a = ap.parse_args(argv)
    home = root / "scripts/sleep"
    files = sorted([*home.glob("[0-9][0-9][0-9]-*.md"), *(home / "held").glob("[0-9][0-9][0-9]-*.md")], key=lambda p: p.name)
    checked = lambda p: (home / "sources" / f"{p.stem}.checks.tsv").exists()
    pick = [p for p in files if (p.stem[:3] in a.ids or p.stem in a.ids if a.ids else p.stem[:3] >= "010" or a.final and checked(p))]
    if not pick or any(not any(i in (p.stem, p.stem[:3]) for p in pick) for i in a.ids):
        print("no such episode in scripts/sleep:", " ".join(a.ids) or "010+"); return 2
    eps = {p: parse(p) for p in files}
    old = {} if a.missing or a.stub else old_scripts(root)
    bad = 0
    for p in pick:
        ep, errs, warns = eps[p], [], []
        err, warn = errs.append, warns.append
        soft = warn if a.draft else err
        rows = read_tsv(root / "scripts/sleep/sources" / f"{p.stem}.tsv", COLS, soft if not (a.stub or a.missing) else (lambda m: None))
        gaps = uncovered(ep, rows)
        if a.stub or a.missing:
            num = Counter()
            for r in rows:
                m = re.fullmatch(r"\d+-c(\d\d)-(\d+)", r["claim_id"])
                if m: num[int(m[1])] = max(num[int(m[1])], int(m[2]))
            for ch, s, kinds, words in gaps:
                if a.stub: num[ch] += 1; print("\t".join([f"{p.stem[:3]}-c{ch:02d}-{num[ch]:02d}", str(ch), s, kinds[0], "", "", "", ""]))
                else: print(f"{p.stem[:3]} chapter {ch}: [{', '.join(words)}] {s}")
            if a.missing: print(f"{p.stem}: {len(gaps)} sentences with an unsourced number, date or superlative")
            bad += bool(gaps) and a.missing
            continue
        info = [lint_script(ep, err, warn, soft), lint_pins(ep, home, err)]
        lint_opened(ep, rows, err); lint_rights(ep, home, err); lint_lines(ep, home, err)
        lint_repeats(ep, [o for q, o in eps.items() if q != p], old, err)
        info.append(lint_sources(ep, rows, err, soft, a.allow_excerpts, a.final))
        if gaps: soft(f"{len(gaps)} sentences hold a number, date or superlative without a row (list them with --missing)")
        if a.final: info.append(lint_checks(rows, read_tsv(root / "scripts/sleep/sources" / f"{p.stem}.checks.tsv", CHECK_COLS, err), err))
        print(f"\n{p.stem}: {'FAIL' if errs else 'ok'}: " + "; ".join(info))
        if a.allow_excerpts and any(r["access"] == "excerpt" for r in rows): print("  NOTE: some claims rest on search excerpts, their pages were never opened")
        for e in errs: print("  ERROR", e)
        for e in warns: print("  warn ", e)
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
