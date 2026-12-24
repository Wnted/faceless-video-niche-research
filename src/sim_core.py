"""Simulated what-if Shorts: the numbers, the running counter and the rules. Standard library only, because Blender imports it too.

A script (scripts/facts_sim/queue/sim-NNN.json) asks one absurd question; every spoken number comes from its "calc" block:
  inputs: [{"name", "value", "unit", "source": index in "sources" or "assumption", "quote": words on the page / why we assume it}]
  steps:  [{"name", "expr", "unit"}]          plain arithmetic over earlier names (+ - * / ** and sqrt, pi)
  says:   [{"line": 0 = hook, 1.. = spoken line, or "title" | "hook_text" | "claim" | "note", "phrase", "value": name, "is": spoken number, "tol": allowed relative gap}]
Numbers written as words count too; words that count nothing ("Three, two, one") go in "not_numbers".
check(script) recalculates all of it, so a wrong number in the text or on the counter is an error and never renders.
A line's "num" runs the on-screen counter: {"label", "to": name or number, "from", "sig", "fmt": int | tiny, "at": [a, b], "ease": lin | in | out | exp}.
"sig" rounds the number the counter ends on, the way the voice says it. "wait": true keeps the counter away until it starts to run.
A line's "tags" are short labels under the counter: [{"text", "at": [a, b]}], a and b = parts of the line. A number in one must be spoken in that line."""
import ast, datetime, difflib, hashlib, json, math, operator, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "scripts" / "facts_sim" / "queue"
SWITCH = ROOT / "data" / "sim_shorts.json"
READY = ROOT / "scripts" / "facts_sim" / "ready"  # finished videos, looked at by a person; the posting job never renders
SCENES = ("cow", "stairs", "jump", "ocean", "box", "pizza", "mice", "spoon", "noodle", "popcorn", "cloud", "ants")
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}


def calc(expr, names):
    """Value of a plain arithmetic expression. Nothing but numbers, known names, + - * / **, sqrt() and pi."""
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool): return n.value
        if isinstance(n, ast.Name): return math.pi if n.id == "pi" else names[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "sqrt" and len(n.args) == 1: return math.sqrt(ev(n.args[0]))
        raise ValueError(f"not plain arithmetic: {expr!r}")
    return ev(ast.parse(str(expr), mode="eval"))


def values(script):
    """{name: number} of all inputs and steps."""
    out = {}
    for x in script["calc"]["inputs"]: out[x["name"]] = calc(x["value"], {})
    for x in script["calc"]["steps"]:
        if x["name"] in out: raise ValueError(f"{x['name']} is calculated twice")
        out[x["name"]] = calc(x["expr"], out)
    return out


def sig(x, n):
    """x rounded to n significant digits."""
    return x if not x or not n else round(x, n - 1 - math.floor(math.log10(abs(x))))


def fmt(v, kind="int"):
    if kind == "tiny":  # 0.000000000000025: every zero counts
        if v <= 0: return "0"
        d = 1 - math.floor(math.log10(v)); return f"{v:.{max(0, d)}f}"
    return f"{int(round(v)):,}"


def ease(x, kind):
    x = min(1.0, max(0.0, x))
    if kind == "in": return x ** 3
    if kind == "out": return 1 - (1 - x) ** 3
    if kind == "exp": return (math.exp(9 * x) - 1) / (math.exp(9) - 1)
    return x


def counter(script):
    """Counter plan per line (0 = hook): {"label", "from", "to", "sig", "fmt", "at", "ease"} or None while nothing is counted."""
    vals, out, prev = values(script), [], None
    for ln in [{"num": script.get("hook_num")}] + script["lines"]:
        n = ln.get("num")
        if n is None: out.append({**prev, "from": prev["to"], "hold": True} if prev else None); continue
        if n.get("hide"): prev = None; out.append(None); continue
        get = lambda v: vals[v] if isinstance(v, str) else v
        p = {"label": n["label"], "to": sig(get(n["to"]), n.get("sig")), "sig": n.get("sig"), "fmt": n.get("fmt", "int"), "at": n.get("at", [0.05, 0.85]), "ease": n.get("ease", "in"), **({"wait": True} if n.get("wait") else {})}
        p["from"] = get(n["from"]) if "from" in n else (prev["to"] if prev and prev["label"] == p["label"] else 0)
        out.append(p); prev = p
    return out


def count_at(plan, beats, t):
    """(label, value, text) on the counter at t seconds, or None. beats = [[start, end], ...] per line, 0 = hook."""
    i = max((k for k, b in enumerate(beats) if b[0] <= t + 1e-6), default=0); p = plan[i]
    if not p: return None
    a, b = p["at"]; x = (t - beats[i][0]) / max(1e-6, beats[i][1] - beats[i][0])
    if p.get("wait") and not p.get("hold") and x < a: return None
    x = 1.0 if p.get("hold") else ease((x - a) / max(1e-6, b - a), p["ease"])
    v = p["from"] + (p["to"] - p["from"]) * x
    if x >= 1: v = p["to"]
    elif p["fmt"] == "tiny" and v < p["to"] * 1e-3: v = 0
    text = fmt(v, p["fmt"])
    return p["label"], v, text.rstrip("0") if x >= 1 and p["fmt"] == "tiny" and "." in text else text  # ends on 0.001, the way it is said


# ---------------------------------------------------------------- shots and pace (docs/sim-shorts.md, "Pace")
MAX_SHOT, MIN_SHOTS, SOUND_EVERY, LENGTH, WPM, PAUSE = 3.0, 11, 3.0, (22.0, 28.0), (165, 190), .20


def lines_of(script):
    """The hook and the lines as one list of {"text", "say", "shots", ...}, 0 = hook."""
    return [{"text": script["hook"], "say": script.get("hook_say"), "shots": script.get("hook_shots") or [], "sfx": []}] + script["lines"]


def word_times(text, say=None, stops=()):
    """[[start, end]] of every written word as parts of the spoken line. Measured in letters of what is really said ("Twenty-six hundred", not
    "2,600"), with room for the breath after a full stop. stops = [[start, end]] of the silences found in the voice, as parts of the line: the
    breath that lies nearest to one is moved onto it."""
    said, T = (say or text).split(), text.split(); plain = lambda w: re.sub(r"[^a-z0-9]", "", w.lower()); w = lambda x: (4 if re.fullmatch(r"[B-HJ-Z]\W*", x) else len(x)) + 1
    rest = lambda x: 3 if x[-1] in ".?!:" else 1 if x[-1] == "," else 0; at, t = [], 0
    for x in said: at.append([t, t + w(x)]); t += w(x) + rest(x)
    total = t - rest(said[-1]); at = [[a / total, b / total] for a, b in at]; old, new, left = [0.0], [0.0], [list(q) for q in stops]
    for k, x in enumerate(said[:-1]):
        if not rest(x) or not left: continue
        q = min(left, key=lambda q: abs((q[0] + q[1]) / 2 - (at[k][1] + at[k + 1][0]) / 2))
        if abs(q[0] - at[k][1]) < .16 and q[0] > new[-1]: old += [at[k][1], at[k + 1][0]]; new += q; left = [z for z in left if z[0] > q[0]]
    old.append(1.0); new.append(1.0)
    def move(x): i = max(j for j in range(len(old) - 1) if old[j] <= x + 1e-9); return new[i] + (x - old[i]) / max(1e-9, old[i + 1] - old[i]) * (new[i + 1] - new[i])
    at = [[move(a), move(b)] for a, b in at]; out = [None] * len(T)
    for op, a, b, c, d in difflib.SequenceMatcher(None, [plain(x) for x in T], [plain(x) for x in said], False).get_opcodes():
        if op == "equal": out[a:b] = at[c:d]; continue
        s = at[c][0] if c < len(at) else 1.0; e = at[d - 1][1] if d > c else s; n = sum(w(x) for x in T[a:b]); z = 0
        for k in range(a, b): out[k] = [s + (e - s) * z / n, s + (e - s) * (z + w(T[k])) / n]; z += w(T[k])
    return out


def word_at(text, at, say=None, times=None):
    """Where in a line something happens, 0..1. at = a number, or words of the line: they start there, as they are spoken."""
    if not isinstance(at, str): return float(at)
    k = text.lower().find(at.lower())
    if k < 0: raise ValueError(f"{at!r} is not in the line {text!r}")
    return (times or word_times(text, say))[len((text[:k] + "x").split()) - 1][0]


def shots_of(script, beats, words=None):
    """[{"view", "line", "start", "end", "sfx": [[second, name, volume]]}] of the whole video from the "shots" of every line.
    A shot: {"view": the picture in the scene, "at": 0..1 or words of the line, "sfx": [[seconds after the cut, name, volume]]}.
    words: per line the seconds of its words (sim_shorts.words_of), when the voice exists."""
    out = []
    for i, l in enumerate(lines_of(script)):
        a, b = beats[i]; tm = words and [[(x - a) / (b - a), (y - a) / (b - a)] for x, y in words[i]]
        for x in l.get("shots") or []: s = a + word_at(l["text"], x.get("at", 0), l.get("say"), tm) * (b - a); out.append({**{k: v for k, v in x.items() if k not in ("at", "sfx")}, "line": i, "start": round(s, 4), "sfx": [[round(s + e[0], 3), e[1], e[2] if len(e) > 2 else .3] for e in x.get("sfx") or []]})
    for x, y in zip(out, out[1:] + [{"start": beats[-1][1]}]): x["end"] = y["start"]
    return out


def spoken_words(script): return sum(len(re.findall(r"[A-Za-z0-9][\w',.]*", (l.get("say") or l["text"]).replace("-", " "))) for l in lines_of(script))


def pace(shots, sounds, total, words=None, cuts=None):
    """Why a video is too slow, as a list. shots from shots_of, sounds = seconds at which an effect was really mixed in, cuts = seconds of the
    cuts found in the finished pictures (sim_shorts.find_cuts); without them the plan is judged alone."""
    e = []
    if not shots: return ["no shot list: a simulated Short needs \"shots\" on its lines"]
    if shots[0]["start"] > 0: e.append("the first shot must start at 0")
    for x in shots:
        d = x["end"] - x["start"]
        if d > MAX_SHOT: e.append(f"shot {x['view']} at {x['start']:.1f} s lasts {d:.1f} s, over {MAX_SHOT:.0f}")
        if d < .45: e.append(f"shot {x['view']} at {x['start']:.1f} s lasts {d:.2f} s, too short to read")
    e += [f"{y['view']} follows itself at {y['start']:.1f} s: no cut" for x, y in zip(shots, shots[1:]) if x["view"] == y["view"]]
    if len(shots) < MIN_SHOTS: e.append(f"{len(shots)} shots, {MIN_SHOTS} needed")
    if not LENGTH[0] <= total <= LENGTH[1]: e.append(f"{total:.1f} s long, want {LENGTH[0]:.0f} to {LENGTH[1]:.0f}")
    if sounds is not None:
        if len(sounds) < total / SOUND_EVERY: e.append(f"{len(sounds)} sounds in {total:.0f} s, under one per {SOUND_EVERY:.0f} s")
        t = [0.0, *sorted(sounds), total]; e += [f"no sound from {a:.1f} to {b:.1f} s" for a, b in zip(t, t[1:]) if b - a > SOUND_EVERY]
    if words and not WPM[0] <= words / total * 60 <= WPM[1]: e.append(f"{words / total * 60:.0f} words a minute, want {WPM[0]} to {WPM[1]}")
    if cuts is not None:
        t = [0.0, *cuts, total]; e += [f"the pictures show no cut from {a:.1f} to {b:.1f} s" for a, b in zip(t, t[1:]) if b - a > MAX_SHOT]
        if len(cuts) + 1 < MIN_SHOTS: e.append(f"only {len(cuts)} cuts can be seen, {MIN_SHOTS - 1} needed")
    return e


# ---------------------------------------------------------------- rules
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_BIG = {"hundred": 100, "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12, "hundredth": .01, "thousandth": .001, "millionth": 1e-6, "billionth": 1e-9, "trillionth": 1e-12}
_SMALL = {w: k for k, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_SMALL |= {w: 10 * k for k, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)} | {"half": .5, "third": 1 / 3, "quarter": .25, "tenth": .1, "dozen": 12, "double": 2, "twice": 2, "triple": 3}
_WORD = re.compile(r"\b(" + "|".join(w for w in [*_SMALL, *_BIG] if w not in ("zero", "one")) + r")s?\b", re.I)  # "one" alone is mostly not a count


def number_in(phrase):
    """The number a phrase states: "8 billion", "4.2 trillion years", "ninety million", "one thousandth". None without one."""
    total, cur = 0.0, None
    for w in re.findall(r"\d[\d,]*(?:\.\d+)?|[a-z]+", phrase.lower()):
        if w[0].isdigit(): v = float(w.replace(",", "")); cur = (cur or 0) + v; continue
        w = w[:-1] if w.endswith("s") and w[:-1] in _BIG else w
        if w in _SMALL: cur = (cur or 0) + _SMALL[w]
        elif w == "hundred": cur = (1 if cur is None else cur) * 100
        elif w in _BIG: total += (1 if cur is None else cur) * _BIG[w]; cur = None
    return None if cur is None and not total else total + (cur or 0)


_STATED = re.compile(r"(?<![\d.])(\d[\d,]*(?:\.\d+)?|\.\d+)(?:\s*[x\u00d7]\s*10\s*\^?\s*([-\u2212]?\d+)|\s+(thousand|million|billion|trillion)\b)?", re.I)
_UNITS = {  # unit of the input: {words in the quote: how much one of them is in that unit}
    "m": {r"(?<!cubic )(?:km|kilomet(?:er|re)s?)\b": 1000, r"cm\b(?!3)": .01, r"mm\b": .001, r"(?:m|met(?:er|re)s?)\b": 1},
    "kg": {r"kg\b": 1, r"mg\b": 1e-6, r"g\b": .001, r"(?:t|tonnes?)\b": 1000},
    "s": {r"days?\b": 86400, r"(?:s|seconds?)\b": 1},
    "cubic metres": {r"(?:cubic kilomet(?:er|re)s?|km3)\b": 1e9, r"(?:cm3|ml)\b": 1e-6, r"(?:cubic met(?:er|re)s?|m3)\b": 1},
    "cubic km": {r"(?:cubic kilomet(?:er|re)s?|km3)\b": 1},
    "kg per cubic metre": {r"g/(?:ml|cm3)\b": 1000, r"kg m-3": 1, r"kg/m3\b": 1}}


def in_quote(value, quote, unit=""):
    """True when the quote states the value: one of its numbers ("12,756", "8 billion", "6.674 x 10-11"), converted from a unit that stands in the
    quote to the unit of the input, is the value. A slip of 10, 100 or 1000 is an error. A unit without a table is compared as it stands."""
    want = calc(value, {}); per = re.sub(r" (?:a|per) (?:day|year)$", "", unit)
    found = [f for w, f in _UNITS.get(per, {}).items() if re.search(r"(?<![A-Za-z])" + w, quote)] or ([] if per in _UNITS else [1])
    big = lambda m: 10.0 ** int(m[2].replace("\u2212", "-")) if m[2] else _BIG[m[3].lower()] if m[3] else 1
    return any(abs(float(m[1].replace(",", "")) * big(m) * f - want) <= 1e-9 * abs(want) for m in _STATED.finditer(quote) for f in found)


def check(s, final=True):
    """List of errors. final: also asks for the second fact check that a queued script needs before it may post."""
    e, n = [], len(s.get("lines") or [])
    for k in ("id", "topic", "title", "hook", "hook_text", "claim", "scene", "voice", "note", "lines", "calc", "sources", "surprise"):
        if not s.get(k): e.append(f"missing {k}")
    if e: return e
    if s["scene"] not in SCENES: e.append(f"unknown scene {s['scene']}")
    if not s["hook"].rstrip().endswith("?"): e.append("the hook must be the question")
    if len(s["hook"].split()) > 12: e.append("hook over 12 words: the question must land in the first seconds")
    fast = bool(s.get("hook_shots"))  # a script with a shot list; the older ones have to be rebuilt before they may post
    if not (7 <= n <= 14 if fast else 4 <= n <= 6): e.append(f"{n} lines (want {'7-14' if fast else '4-6'})")
    text = [s["hook"]] + [l["text"] for l in s["lines"]]; w = sum(len(t.split()) for t in text)
    if not 52 <= w <= 95: e.append(f"{w} words (want 52-95, 20 to 35 s)")
    if re.search("[\u2013\u2014]", json.dumps([s[k] for k in ("title", "hook", "hook_text", "claim", "note", "lines", "sources")], ensure_ascii=False)): e.append("no em or en dashes")
    if not (isinstance(s["surprise"], int) and 2 <= s["surprise"] <= n): e.append("surprise = the line number of the twist, not the first line")
    try: vals = values(s)
    except Exception as x: return e + [f"calc does not compute: {x}"]
    for x in s["calc"]["inputs"]:
        src = x.get("source")
        if not str(x.get("quote") or "").strip(): e.append(f"input {x['name']}: no quote or reason")
        if src == "assumption": continue
        if not isinstance(src, int) or not 0 <= src < len(s["sources"]): e.append(f"input {x['name']}: source must be an index or 'assumption'"); continue
        if s["sources"][src].get("checked") != "opened": e.append(f"input {x['name']}: its source was not opened")
        try: said_so = in_quote(x["value"], str(x.get("quote")), str(x.get("unit") or ""))
        except Exception: said_so = False
        if not said_so: e.append(f"input {x['name']}: the quote does not state {x['value']} {x.get('unit', '')}")
    used = {x.get("source") for x in s["calc"]["inputs"]}
    e += [f"source {k} ({x.get('name')}) backs no number" for k, x in enumerate(s["sources"]) if k not in used]
    for x in s["sources"]:
        if not re.match(r"https://\S+$", str(x.get("url"))) or not x.get("name"): e.append("source needs a name and an https url")
    covered, parts = {}, dict(enumerate(text)) | {k: s[k] for k in ("title", "hook_text", "claim", "note")}
    for y in s["calc"].get("says") or []:
        i = y["line"]; v = vals.get(y["value"])
        if v is None: e.append(f"says: unknown value {y['value']}"); continue
        if y["phrase"] not in parts.get(i, ""): e.append(f"line {i} does not say {y['phrase']!r}"); continue
        if abs(y["is"] - v) > y.get("tol", 0.02) * abs(v): e.append(f"line {i} says {y['is']}, the calculation gives {v:.6g}")
        covered.setdefault(i, []).append(y["phrase"]); said = number_in(y["phrase"])  # the phrase must state the number we compared
        if said is not None and abs(said - y["is"]) > 1e-6 * abs(y["is"]): e.append(f"line {i}: {y['phrase']!r} is not {y['is']}")
    for i, t in parts.items():  # every number a viewer reads or hears needs its calculation, the claim in the description too
        for m in [*_NUM.finditer(t), *_WORD.finditer(t)]:
            if not any(t.find(p) <= m.start() < t.find(p) + len(p) for p in covered.get(i, []) + (s["calc"].get("not_numbers") or [])  if p in t): e.append(f"line {i}: {m[0]} has no calculation (says)")
    for i, l in enumerate(s["lines"], 1):  # labels on the picture
        for g in l.get("tags") or []:
            if not str(g.get("text") or "").strip() or not 0 <= g["at"][0] < g["at"][1] <= 1: e.append(f"line {i}: a tag needs a text and a time inside the line")
            elif len(g["text"]) > 40: e.append(f"line {i}: tag over 40 characters")
            for m in [*_NUM.finditer(g["text"]), *_WORD.finditer(g["text"])]:
                if number_in(m[0]) not in [y["is"] for y in s["calc"].get("says") or [] if y["line"] == i]: e.append(f"line {i}: {m[0]} on a tag is not spoken there")
    if fast:
        for i, l in enumerate(lines_of(s)):
            if not l.get("shots"): e.append(f"line {i} has no shot")
            for x in l.get("shots") or []:
                try: word_at(l["text"], x.get("at", 0))
                except ValueError as y: e.append(f"line {i}: {y}")
        if not isinstance(s.get("note_line"), int) or not 1 <= s["note_line"] <= n: e.append("note_line = the one line that shows the assumption")
    elif final: e.append("no shot list: too slow for the pace rule, rebuild it first (docs/sim-shorts.md)")
    try: counter(s)
    except Exception as x: e.append(f"counter: {x!r}")
    if not any(c for c in ([s.get("hook_num")] + [l.get("num") for l in s["lines"]])): e.append("no running number")
    fc = s.get("fact_check") or {}
    if final and not (isinstance(fc.get("pass"), int) and fc["pass"] >= 2 and str(fc.get("by") or "").strip()): e.append("no second fact check (fact_check pass 2, by someone who did not write it)")
    elif final and fc.get("key") != facts_key(s): e.append("the text, a source or the calculation changed after the second fact check")
    return e


def approved(s):
    """Somebody who did not write it did the second fact check, and nothing holds it back ("hold": the reason). Whether it still counts is up to check()."""
    p = (s.get("fact_check") or {}).get("pass"); return isinstance(p, int) and p >= 2 and not s.get("hold")


def facts_key(s):
    """Changes with every fact a viewer can read or hear, sources and calculation included, so an edit after the second check needs a new check."""
    return hashlib.sha1(json.dumps([s.get(k) for k in ("title", "hook", "hook_text", "claim", "note", "true_scale", "sources", "calc")] + [[l["text"] for l in s["lines"]]] + ([tags] if any(tags := [l.get("tags") for l in s["lines"]]) else []), sort_keys=True).encode()).hexdigest()[:16]


def render_key(s):
    """Changes with everything a viewer sees or hears of the script, so an edited script needs a new render."""
    seen = [s.get(k) for k in ("scene", "voice", "card_y", "title", "hook", "hook_say", "hook_text", "hook_num", "note", "lines", *(k for k in ("hook_shots", "note_line", "note_y", "bed", "speed") if k in s))] + [values(s)]
    return hashlib.sha1(json.dumps(seen, sort_keys=True).encode()).hexdigest()[:16]


def ready_error(s, folder=None):
    """Why the finished video of a script may not be posted, or None. render = {"file", "sha256", "key", "seconds", "looked": who saw the frames and when, "pace": what finish() measured,
    "heard": {"how": "speech-to-text" or "person", "by", "date", "sha256": the file that was heard, "misheard": [...]}}."""
    r = s.get("render") or {}; f = Path(folder or READY) / str(r.get("file") or "none")
    if not r.get("file") or not f.is_file(): return "no finished video"
    if r.get("key") != render_key(s): return "the script changed after the render"
    if hashlib.sha256(f.read_bytes()).hexdigest() != r.get("sha256"): return "the video file is not the one that was looked at"
    if s.get("hook_shots") and not (r.get("pace") or {}).get("cuts_seen"): return "the pace was not measured in the finished video (an animatic?)"
    if not str(r.get("looked") or "").strip(): return "nobody looked at the video"
    h = r.get("heard")
    if not isinstance(h, dict) or h.get("how") not in ("speech-to-text", "person") or not str(h.get("by") or "").split(", no person")[0].strip(" ,"): return "no listening check of the video"
    if h.get("sha256") != r["sha256"]: return "the listening check is of another video file"
    return None


# ---------------------------------------------------------------- the test in the facts rotation (OFF until the lead sets "on": true)
def switch():
    try: d = json.loads(SWITCH.read_text(encoding="utf-8"))
    except Exception: return {"on": False}
    return d if isinstance(d, dict) else {"on": False}


def heard_record(report, sha, day):
    """What the listening check leaves in the script. report = one file of tools/sim_listen.py (speech-to-text), or the name of a person who listened.
    Raises when the report is of another file, or when a model missed so many words that it says nothing about the sound."""
    if not isinstance(report, dict): return {"how": "person", "by": str(report), "date": day, "sha256": sha}
    if report.get("sha256") != sha: raise ValueError("the report is of another video file")
    if not report.get("models"): raise ValueError("no speech-to-text model listened")
    for m in report["models"]:
        if not m["words"] or not str(m.get("name") or "").strip(): raise ValueError("a model without a name or without words")
        if m["words"] - m["misheard_words"] < .9 * m["words"]: raise ValueError(f"{m['name']} did not understand a tenth of the words")
    return {"how": "speech-to-text", "by": " and ".join(m["name"] for m in report["models"]) + ", no person listened", "date": day, "sha256": sha,
            "misheard": [{"model": m["name"], **x} for m in report["models"] for x in m["misheard"]]}


FIRST = 6  # the size of the test. More than that only while the written rule says CONTINUE
def past_views():
    try: return json.loads((ROOT / "state" / "videos_facts.json").read_text(encoding="utf-8"))
    except Exception: return []


def pick(made, cfg=None, queue=None, folder=None, videos=None):
    """_pick, or None on any fault in it: a broken file of this test must never cost the slot its normal Short."""
    try: return _pick(made, cfg, queue, folder, videos)
    except Exception as x: print("no simulated Short, picking one failed:", repr(x)[:300]); return None


def _pick(made, cfg, queue, folder, videos):
    """(path, script) when the next facts Short should be a simulation, else None. made = state/made_facts.json records.
    Only with the switch on, never while fewer than "gap" other Shorts were made since the last one, never past "max", and only a script with
    a second fact check that passes check() and a finished video that was looked at. The rule of docs/sim-shorts.md holds by itself: STOP ends the
    test, and after the first six nothing is posted until it says CONTINUE. A script without a second fact check is not approved yet and is passed over.
    A fault in the next approved one gives this slot its normal Short, and the test waits until the fault is mended. videos = state/videos_facts.json."""
    cfg = cfg or switch()
    if cfg.get("on") is not True: return None
    fmts = [str((m.get("arms") or {}).get("format") or "") for m in made if isinstance(m, dict)]
    if fmts.count("sim") >= int(cfg.get("max", 6)): return None
    if "sim" in fmts:
        word, why = verdict(past_views() if videos is None else videos)
        if word == "STOP" or fmts.count("sim") >= FIRST and word != "CONTINUE": print(f"no simulated Short, the rule says {word}: {why}"); return None
    since = next((i for i, f in enumerate(reversed(fmts)) if f == "sim"), None)
    if since is not None and since < int(cfg.get("gap", 4)): return None
    for p in sorted(Path(queue or QUEUE).glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        if not approved(s): continue
        bad = check(s) or [x for x in [ready_error(s, folder)] if x]
        if not bad: return p, s
        print(f"no simulated Short, {p.name} has a fault: {bad[0]}"); return None
    return None


def verdict(videos):
    """(word, reason) of the written rule in docs/sim-shorts.md. videos = state/videos_facts.json. Compares the simulated Shorts with the other
    facts Shorts published from the first simulated one on: median views_24h, median engaged share."""
    from statistics import median
    rows = sorted((v for v in videos if isinstance(v, dict) and v.get("published")), key=lambda v: v["published"])
    is_sim = lambda v: (v.get("arms") or {}).get("format") == "sim"
    sims = [v for v in rows if is_sim(v)]
    if not sims: return "WAIT", "no simulated Short is out"
    ripe = lambda vs: [v for v in vs if v.get("views_24h") is not None]
    a, b = ripe(sims), ripe([v for v in rows if not is_sim(v) and v["published"] >= sims[0]["published"]])
    if len(b) < 6: return "WAIT", f"{len(b)} other facts Shorts have their 24 h views, 6 needed"
    mb, line = median(v["views_24h"] for v in b), ""
    if not a: return "WAIT", "no simulated Short has its 24 h views"
    ma = median(v["views_24h"] for v in a); line = f"{len(a)} simulated: median {ma:.0f} views in 24 h, {len(b)} others: {mb:.0f}"
    if len(a) >= 3 and all(v["views_24h"] < mb / 2 for v in a): return "STOP", line + ", and every one is under half"
    if len(a) < 6: return "WAIT", line + ", 6 needed"
    ea, eb = ([v["eng_share"] for v in x if v.get("eng_share") is not None] for x in (a, b))
    if len(ea) < 6 or len(eb) < 6: return "WAIT", line + ", engaged share not complete"
    line += f"; engaged share {median(ea):.0%} against {median(eb):.0%}"
    return ("CONTINUE" if ma >= 1.25 * mb and median(ea) >= median(eb) else "STOP"), line


if __name__ == "__main__":  # python src/sim_core.py : checks every script and prints its calculation; --verdict: the continue / stop rule
    import sys
    if "--verdict" in sys.argv: print(*verdict(json.loads((ROOT / "state/videos_facts.json").read_text(encoding="utf-8"))), sep=": "); sys.exit()
    if sys.argv[1:2] in (["--checked"], ["--heard"]):  # --checked sim-001 "name": second fact check done; --heard sim-001 heard.json (tools/sim_listen.py) or "name of the person who listened"
        p = QUEUE / f"{sys.argv[2]}.json"; s = json.loads(p.read_text(encoding="utf-8")); who, day = sys.argv[3].strip(), datetime.date.today().isoformat(); er = check(s, final=False)
        if er or not who: sys.exit("; ".join(er) or "a name is needed")
        if sys.argv[1] == "--checked": s["fact_check"] = {"date": day, "pass": 2, "by": who, "key": facts_key(s)}
        else: s["render"]["heard"] = heard_record(json.loads(Path(who).read_text(encoding="utf-8")) if who.endswith(".json") else who, s["render"]["sha256"], day)
        p.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"); print(p.name, "saved"); sys.exit()
    bad = 0
    for p in sorted(QUEUE.glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8")); er = check(s, final="--final" in sys.argv); bad += bool(er); v = values(s)
        print(f"{p.name} {'ERROR ' + '; '.join(er) if er else 'ok'}  {s['title']}  (video: {ready_error(s) or 'ready'})")
        for x in s["calc"]["steps"]: print(f"    {x['name']} = {x['expr']} = {v[x['name']]:.6g} {x.get('unit', '')}")
    sys.exit(bool(bad))
