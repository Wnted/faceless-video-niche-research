"""Second fact check of new Facts scripts WITHOUT Claude. An open model on GitHub's own machine reads, plain code checks the model.

For every spoken line: the best passages of the script's source pages (word overlap, no AI) go to the model with ONE short question. It must
copy the sentence that proves each part of the line and say what differs. Code then checks that the quote really stands in a passage and
that the line's numbers are there (or in our own sum). Nothing is approved on the model's word alone.
Measured by tools/fact_judge_llm.py on lines with known answers. The model runs in a llama.cpp server (LLM_URL, default 127.0.0.1:8080)."""
import difflib, json, math, os, re, time
from collections import Counter

import requests

import fact_numbers as N, fact_pages as P

URL = os.environ.get("LLM_URL", "http://127.0.0.1:8080")
WORDS, STEP, TOP, MAX_PAGE = 110, 55, 5, 400_000
STOP = set("the a an and or but of to in on at by for from with as is are was were be been it its it's that this these those there their they them he she his her you your we our us i not no so than then if when while what which who how why into about over up out can could would will may might just more most very one also only like have has had do does did all some any each every other such".split())
VERDICTS = ("proved", "differs", "not on the page", "no fact")
SYSTEM = """You are a strict fact checker. You get ONE spoken line of a short video, split into numbered parts, and passages from its source pages.
Judge every part ONLY by the passages. Your own knowledge does not count, and the lines before it are no proof.
For every part:
- quote: copy, word for word, the one sentence (or piece of it) from the passages that comes closest to what the part says. Empty if there is none.
- compare: in at most 30 words, compare the part with the quote: who or what, number, unit, date, place, which way (more or less, before or after), cause, and how general (all, some, only, always, one study). Name every difference.
- verdict:
  "proved" = the passages say the same thing. Other words, rounding (660 for 658), changed units and simpler language are fine.
  "differs" = the passages say something else: another number, name, date, cause or direction, or the part claims more than they do.
  "not on the page" = no passage says it.
  "no fact" = the part states nothing that could be true or false: a question, an instruction, a joke, a feeling.
A part with one wrong or unproved detail is not proved. When in doubt, it is not proved."""


def tokens(t):
    t = t.lower().replace("\u2019", "'")
    return [re.sub(r"(ies|es|s|ing|ed)$", "", w) if len(w) > 4 and w.isalpha() else w for w in re.findall(r"[a-z]+(?:'[a-z]+)?|\d+(?:[.,]\d+)*", t) if w not in STOP]


def windows(text):
    """A page as overlapping pieces of about WORDS words that begin and end at a sentence where possible."""
    parts = []
    for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"(\d])|\n+", text[:MAX_PAGE]):
        w = s.split()
        parts += [w[i:i + WORDS] for i in range(0, len(w), WORDS)] if w else []
    out, i = [], 0
    while i < len(parts):
        n, j = 0, i
        while j < len(parts) and (n == 0 or n + len(parts[j]) <= WORDS): n += len(parts[j]); j += 1
        out.append(" ".join(" ".join(p) for p in parts[i:j]))
        if j >= len(parts): break
        k, n = i, 0
        while k < j and n < STEP: n += len(parts[k]); k += 1
        i = max(k, i + 1) if k < j else j
    return out


def passages(line, before, pages, top=TOP):
    """pages = [(name, text, listed for this line)]. The best pieces, by BM25 on the line (and a little on the lines before it)."""
    pool = [(name, w, listed) for name, text, listed in pages for w in windows(text)]
    if not pool: return []
    bags = [Counter(tokens(w)) for _, w, _ in pool]
    df = Counter(k for b in bags for k in b); avg = sum(sum(b.values()) for b in bags) / len(bags) or 1
    q = Counter(tokens(line)); extra = [k for k in set(tokens(before)) if k not in q]
    want = [n for n in N.find(line) if not N.small(n)]
    def score(b, w, listed):
        ln = .3 * (1 - .4) + .9 * (sum(b.values()) / avg)
        f = lambda k: math.log(1 + (len(bags) - df[k] + .5) / (df[k] + .5)) * b[k] * 2.2 / (b[k] + ln) if b[k] else 0
        s = sum(f(k) for k in q) + .25 * sum(f(k) for k in extra)
        have = N.find(w) if want and s else []
        s += 3 * sum(any(N.match(n, h) for h in have) for n in want)
        return s * (1.15 if listed else 1)
    ranked = sorted(((score(b, w, l), n, w) for b, (n, w, l) in zip(bags, pool)), key=lambda x: -x[0])
    out = []
    for s, n, w in ranked:
        if s <= 0 or len(out) == top: break
        a = set(w.split())
        if any(len(a & set(o.split())) > .7 * min(len(a), len(set(o.split()))) for _, o in out): continue
        out.append((n, w))
    return out


def parts(line):
    """The sentences of a line; very short ones stay with the one before them."""
    out = []
    for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"\d])", line.strip()):
        if out and len(s.split()) < 4: out[-1] += " " + s
        else: out.append(s)
    return out


def question(line, title, before, found, calc=""):
    t = [f"VIDEO TITLE: {title}"]
    if before: t.append("THE LINES BEFORE (only so you know what 'it' means, no proof): " + before)
    t += [f"PASSAGE {i} (from: {n})\n{w}" for i, (n, w) in enumerate(found, 1)]
    if calc: t.append("OUR OWN SUM, already checked by a program. It counts as proof for the result, not for the facts it starts from:\n" + calc)
    t.append("THE LINE, IN PARTS:\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(parts(line), 1)))
    t.append('Answer only with JSON: {"parts": [{"part": 1, "quote": "...", "compare": "...", "verdict": "..."}]}, one entry for every part.')
    return "\n\n".join(t)


def schema(n):
    s = {"type": "object", "properties": {"part": {"type": "integer"}, "quote": {"type": "string", "maxLength": 500}, "compare": {"type": "string", "maxLength": 400}, "verdict": {"type": "string", "enum": list(VERDICTS)}},
         "required": ["part", "quote", "compare", "verdict"], "additionalProperties": False}
    return {"type": "object", "properties": {"parts": {"type": "array", "items": s, "minItems": n, "maxItems": n}}, "required": ["parts"], "additionalProperties": False}


def ask(text, n, think=False, tokens_max=0, extra=None):
    """-> (list of parts or None, raw answer, seconds). One question, one answer, temperature 0."""
    body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}], "temperature": 0, "seed": 1, "cache_prompt": True,
            "max_tokens": tokens_max or (4000 if think else 260 * n + 100), "chat_template_kwargs": {"enable_thinking": bool(think)}}
    if not think: body["response_format"] = {"type": "json_schema", "json_schema": {"name": "check", "strict": True, "schema": schema(n)}}
    body.update(extra or {}); t0 = time.time()
    r = requests.post(URL + "/v1/chat/completions", json=body, timeout=1800); r.raise_for_status()
    raw = r.json()["choices"][0]["message"].get("content") or ""
    return read(raw, n), raw, round(time.time() - t0, 1)


def read(raw, n):
    m = re.search(r"\{.*\}", re.sub(r"<think>.*?</think>", "", raw, flags=re.S), re.S)
    try: got = json.loads(m[0])["parts"]
    except Exception: return None
    ok = isinstance(got, list) and len(got) == n and all(isinstance(p, dict) and str(p.get("verdict")) in VERDICTS for p in got)
    return [{k: str(p.get(k, "")) for k in ("quote", "compare", "verdict")} for p in got] if ok else None


def _plain(t): return re.findall(r"[^\W_]+", t.lower())


def quoted(quote, found):
    """Does the quote really stand in one of the passages (a few words may differ)? Pieces joined with ... each count."""
    for piece in [p for p in re.split(r"\.\.\.|\u2026", quote) if len(_plain(p)) >= 3] or [quote]:
        q = _plain(piece)
        if len(q) < 3: return False
        best = 0
        for _, w in found:
            p = _plain(w)
            if " ".join(q) in " ".join(p): best = 1; break
            best = max(best, sum(b.size for b in difflib.SequenceMatcher(None, q, p, autojunk=False).get_matching_blocks() if b.size >= 3) / len(q))
        if best < .85: return False
    return True


def decide(line, got, found, calc=""):
    """-> [] when the line passes, else the reasons. This is where code checks the model."""
    if got is None: return ["the model gave no usable answer"]
    why = []
    for p, g in zip(parts(line), got):
        v = g["verdict"]
        if v == "no fact":
            if [n for n in N.find(p) if not N.small(n)]: why.append(f"'{p}': called no fact, but it has a number")
            continue
        if v != "proved": why.append(f"'{p}': {v}. {g['compare']}"); continue
        if not quoted(g["quote"], found) and not (calc and N.find(p)): why.append(f"'{p}': the quoted proof is not on the page"); continue
        # "the northern half of the world": a half without a unit is a word here, the model has to judge it
        gone = N.missing(re.sub(r"\bhalf\b(?! (?:an?|the) )", "", p, flags=re.I), " ".join(w for _, w in found), calc)
        if gone: why.append(f"'{p}': not in the passages: {', '.join(gone)}")
    return why


def line_texts(s): return [s["hook"]] + [l["text"] for l in s["lines"]]


def prepare(s, i, text=None):
    """Everything the model needs for line i (0 = hook) of script s; text = another wording to test. Raises PageError if no page of this line opens."""
    all_lines = line_texts(s); line = text or all_lines[i]
    pages, bad = [], []
    for x in s["sources"]:
        try: pages.append((x["name"], P.text(x["url"]), i in x["lines"]))
        except P.PageError as e: bad.append(f"{x['url']}: {e}")
    needs = any(i in x["lines"] for x in s["sources"])   # our own sum or closing remark has no page of its own: then all pages count
    if not any(l or not needs for _, _, l in pages): raise P.PageError("no source of this line opens: " + "; ".join(bad))
    before = " ".join(all_lines[max(0, i - 2):i])
    calc = s["insight"]["math"] if i == s["insight"].get("line") else ""
    return line, before, passages(line, before + " " + s["title"], pages), calc


# --- a whole script: scripts/facts/to_check -> queue ---------------------------------------------------------------------------------------
GOOD = re.compile(r"(^|\.)(gov|edu|mil|int|ac\.uk|gov\.uk|nhs\.uk|gov\.au|edu\.au|csiro\.au|gc\.ca|ac\.nz|govt\.nz|europa\.eu|cern|"
                  r"arxiv\.org|nature\.com|science\.org|pnas\.org|plos\.org|royalsocietypublishing\.org|frontiersin\.org|wiley\.com|springer\.com|sciencedirect\.com|oup\.com|cambridge\.org|bmj\.com|jamanetwork\.com|cell\.com|aps\.org|iop\.org|agu\.org|mdpi\.com|acs\.org|"
                  r"britannica\.com|nhm\.ac\.uk|amnh\.org|sciencemuseum\.org\.uk|exploratorium\.edu|fieldmuseum\.org|metmuseum\.org|britishmuseum\.org|rmg\.co\.uk|"
                  r"mayoclinic\.org|clevelandclinic\.org|dukehealth\.org|hopkinsmedicine\.org|nationalgeographic\.com|smithsonianmag\.com|scientificamerican\.com|history\.com|phys\.org|guinnessworldrecords\.com|"
                  r"seti\.org|planetary\.org|eso\.org|eumetsat\.int|metoffice\.gov\.uk|bbc\.co\.uk|bbc\.com|reuters\.com|apnews\.com)$")
BY = "program: open model on GitHub's machine reads every line, code checks quotes, numbers and sums (src/second_check.py)"


def key(s):
    """Changes when anything that is said, shown as text or claimed changes. A refused script is read again only after a repair."""
    import hashlib
    k = {x: s.get(x) for x in ("title", "hook", "hook_text", "claim", "sources", "insight", "question", "proof")}
    k["lines"] = [[l["text"], l.get("label", "")] for l in s["lines"]]
    return hashlib.sha1(json.dumps(k, sort_keys=True).encode()).hexdigest()[:12]


def shown(s):
    """Numbers in the title and on the screen must be the numbers that are said."""
    said = " ".join(line_texts(s)); bad = []
    for what, t in [("title", s.get("title", "")), ("hook_text", s.get("hook_text", ""))] + [(f"label of line {i}", l.get("label", "")) for i, l in enumerate(s["lines"], 1)]:
        t = re.sub(r"(\d)M\b", r"\1 million", re.sub(r"\b(\d+)/(\d+)\b", lambda m: f"{int(m[1]) / max(int(m[2]), 1):.3f}", t))   # 300M, 1/7
        for n in N.missing(t, said, ""): bad.append(f"{what} shows {n}, but no line says it")
    return bad


def check_script(s, think=False, extra=None):
    """-> list of reasons (empty = passed)."""
    from urllib.parse import urlparse
    import own_sum
    why = [f"not on our list of good sources: {x['url']}" for x in s["sources"] if not GOOD.search((urlparse(x["url"]).hostname or "").lower())] + shown(s)
    text = []
    for x in s["sources"]:
        try: text.append(P.text(x["url"]))
        except P.PageError as e: why.append(f"page does not open: {x['url']} ({e})")
    bad, calc = own_sum.check(s["insight"].get("calc"), "\n".join(text)); why += bad
    if why: return why   # the cheap checks first; no reading before they are right
    for i in range(len(s["lines"]) + 1):
        try: line, before, found, _ = prepare(s, i)
        except P.PageError as e: why.append(f"line {i}: {e}"); continue
        c = calc if i == s["insight"].get("line") else ""
        if not found: why.append(f"line {i}: nothing on the pages is about this"); continue
        got, _, sec = ask(question(line, s["title"], before, found, c), len(parts(line)), think=think, extra=extra)
        r = decide(line, got, found, c); why += [f"line {i}: {x}" for x in r]
        print(f"  line {i} {'ok' if not r else 'REFUSED'} ({sec} s)", flush=True)
    return why


FOLDER = P.CACHE.parent.parent / "scripts" / "facts"


def waiting():
    """Scripts nobody checked yet, or that were repaired after a refusal. Other people's folders are left alone."""
    out = []
    for f in sorted((FOLDER / "to_check").glob("*.json")):
        try: s = json.loads(f.read_text(encoding="utf-8"))
        except ValueError: print(f"{f.name}: broken file"); continue
        fc = s.get("fact_check") or {}
        if fc.get("pass") == 1 and (fc.get("refused") or {}).get("key") != key(s): out.append((f, s))
    return out


def settle(f, s, why, day, move=True):
    """Writes the answer into the file; a passed script goes to queue."""
    fc = s["fact_check"]
    if why: fc["refused"] = {"date": day, "key": key(s), "why": why}
    else:
        fc.pop("refused", None); fc.update({"date": day, "pass": 2, "by": BY}); fc.setdefault("changed", [])
        for x in s["sources"]: x["checked"] = "opened"
    f.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if not why and move:
        to = FOLDER / "queue" / f.name
        if to.exists(): raise SystemExit(f"{to} exists already")
        f.rename(to)


def rules(f):
    """The queue's own rules (src/check_scripts.py) for this one file, in a fresh process. -> the faults."""
    import subprocess, sys
    r = subprocess.run([sys.executable, str(FOLDER.parent.parent / "src" / "check_scripts.py"), "--channel", "facts"], capture_output=True, text=True, encoding="utf-8")
    if "errors:" not in r.stdout: raise SystemExit("check_scripts.py did not finish: " + r.stderr[-500:])
    return [l.split(": ", 1)[1] for l in r.stdout.splitlines() if l.startswith(f.name + ": ")]


def finish(f, s, why, day):
    """settle, then the queue's rules on the moved file. Breaks it one: only this file goes back, the others are saved."""
    before = json.loads(json.dumps(s)); settle(f, s, why, day)
    if why: return why
    moved = FOLDER / "queue" / f.name; bad = rules(moved)
    if bad: moved.unlink(); settle(f, before, ["breaks a rule of the queue: " + x for x in bad], day)
    return ["breaks a rule of the queue: " + x for x in bad]


def main(argv):
    """pending: how many wait (for the workflow)   run [MAX]: check them   try FILE...: check and print, change nothing"""
    import datetime
    if argv[:1] == ["pending"]: print(len(waiting())); return 0
    if argv[:1] == ["try"]:
        for p in argv[1:]:
            why = check_script(json.loads(open(p, encoding="utf-8").read())); print(p, "PASSED" if not why else "REFUSED", *why, sep="\n  ")
        return 0
    if argv[:1] != ["run"]: print(main.__doc__); return 2
    day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    for f, s in waiting()[:int((argv + ["6"])[1])]:
        print(f"{f.name}: {s['title']}", flush=True); why = finish(f, s, check_script(s), day)
        print("  PASSED, moved to queue" if not why else "  REFUSED\n    " + "\n    ".join(why), flush=True)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
