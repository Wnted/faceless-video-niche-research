"""Second fact check, second version: the WRITER brings the proof, code checks the proof, an open model only compares.

A new script has "proof": {"0": ["sentence copied word for word from the source page"], "1": [...]}   (0 = hook, 1 = first line).
Code: every sentence must stand on a source page of that line, letter for letter, and hold the line's numbers. Then the model gets the line and
those sentences and says what differs. Lines without a page (insight "line" and "also") are read against the lines before them and our own sum.
First version (src/second_check.py looks for the passages itself) refused 62 to 68 percent of 120 true lines, 27 December 2026."""
import json, re, time

import fact_numbers as N, second_check as C

MIN_WORDS, AROUND = 5, 45
OK = ("same", "no fact")
SYSTEM = """You compare ONE spoken line of a short video with sentences copied from its source page. The line is split into numbered parts.
For every part first write "compare" (at most 35 words): which who, what, number, unit, date, place, direction (more or less, before or after), cause and scope (all, some, only, first, never) the part states, and whether the source says that. Then the verdict:
- "same": every fact in the part is in the source or follows directly from it. The part is spoken language: simpler words, everyday comparisons, rounding (660 for 658, "about 200" for 207), changed units, left out details and a lively tone are all fine.
- "differs": the source says something else: another number, unit, name, date, place, direction or cause, or the part claims more than the source (all for some, proves for suggests, always for once, the biggest for one of the biggest).
- "extra fact": the part adds a fact that can be checked and that the source does not give.
- "no fact": a question, instruction, joke, feeling or bridge to the next line. Nothing in it can be true or false.
Do not use your own knowledge. Do not call a part different only because it uses other words. Do look hard for one changed number, name or direction: that is the mistake we are after."""
OWN = """This line is our own conclusion. The lines before it and the sum are proved already and count as source. "same" = it follows from them by plain logic or that sum."""


def flat(t): return " ".join(re.findall(r"[^\W_]+", t.lower()))


def locate(quote, pages):
    """-> the quote with some words around it, from the page where it stands letter for letter (spaces and punctuation aside), or None."""
    q = flat(quote).split()
    if len(q) < MIN_WORDS: return None
    for name, text in pages:
        f = " " + flat(text) + " "; i = f.find(" " + " ".join(q) + " ")
        if i < 0: continue
        words = list(re.finditer(r"[^\W_]+", text)); a = f[:i + 1].count(" ") - 1; b = a + len(q)
        return name, text[words[max(0, a - AROUND)].start():words[min(len(words), b + AROUND) - 1].end()]
    return None


def cheap(line, quotes, pages, own=False, calc=""):
    """What code can see. -> (faults, [(page name, sentence with its surroundings)])"""
    why, found = [], []
    for q in quotes:
        at = locate(q, pages)
        if at: found.append(at)
        else: why.append(f"this proof does not stand on its page word for word: '{q[:120]}'")
    if not quotes and not own: why.append("no proof sentence for this line")
    if not why and not own:   # the numbers of our own lines come from the sum or the lines before: asked in ask_line
        gone = N.missing(re.sub(r"\bhalf\b(?! (?:an?|the) )", "", line, flags=re.I), " ".join(quotes), calc)
        if gone: why.append("number not in the proof sentences: " + ", ".join(gone))
    return why, found


def question(line, title, before, quotes, found, own=False, calc=""):
    t = [f"VIDEO TITLE: {title}"]
    if before: t.append(("THE LINES BEFORE (proved already): " if own else "THE LINES BEFORE (only so you know what 'it' means): ") + before)
    if own: t.append(OWN)
    if quotes: t.append("THE SOURCE SENTENCES:\n" + "\n".join("- " + q for q in quotes))
    if found: t.append("WHERE THEY STAND ON THE PAGE:\n" + "\n".join(f"({n}) ... {w} ..." for n, w in found))
    if calc: t.append("OUR SUM, checked by a program: " + calc)
    t.append("THE LINE, IN PARTS:\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(C.parts(line), 1)))
    t.append('Answer only with JSON: {"parts": [{"part": 1, "compare": "...", "verdict": "..."}]}, one entry for every part.')
    return "\n\n".join(t)


VERDICTS = ("same", "differs", "extra fact", "no fact")


def schema(n):
    s = {"type": "object", "properties": {"part": {"type": "integer"}, "compare": {"type": "string", "maxLength": 400}, "verdict": {"type": "string", "enum": list(VERDICTS)}},
         "required": ["part", "compare", "verdict"], "additionalProperties": False}
    return {"type": "object", "properties": {"parts": {"type": "array", "items": s, "minItems": n, "maxItems": n}}, "required": ["parts"], "additionalProperties": False}


def read(raw, n):
    m = re.search(r"\{.*\}", re.sub(r"<think>.*?</think>", "", raw, flags=re.S), re.S)
    try: got = json.loads(m[0])["parts"]
    except Exception: return None
    ok = isinstance(got, list) and len(got) == n and all(isinstance(p, dict) and str(p.get("verdict")) in VERDICTS for p in got)
    return [{k: str(p.get(k, "")) for k in ("compare", "verdict")} for p in got] if ok else None


def ask(text, n, extra=None):
    import requests
    body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}], "temperature": 0, "seed": 1, "cache_prompt": True, "max_tokens": 180 * n + 100,
            "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_schema", "json_schema": {"name": "check", "strict": True, "schema": schema(n)}}}
    body.update(extra or {}); t0 = time.time()
    r = requests.post(C.URL + "/v1/chat/completions", json=body, timeout=1800); r.raise_for_status()
    raw = r.json()["choices"][0]["message"].get("content") or ""
    return read(raw, n), raw, round(time.time() - t0, 1)


def decide(line, got, quotes, before="", own=False, calc=""):
    """-> [] when the line passes, else the reasons."""
    if got is None: return ["the model gave no usable answer"]
    why = []
    for p, g in zip(C.parts(line), got):
        if g["verdict"] not in OK: why.append(f"'{p}': {g['verdict']}. {g['compare']}"); continue
        if own or g["verdict"] == "no fact":
            gone = N.missing(re.sub(r"\bhalf\b(?! (?:an?|the) )", "", p, flags=re.I), " ".join(quotes) + " " + (before if own else ""), calc)
            if gone: why.append(f"'{p}': where does {', '.join(gone)} come from?")
    return why
