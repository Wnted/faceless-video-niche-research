"""Numbers in spoken lines and on source pages, with units, so a script (no AI) can see that a number is not on the page.

find(text)  -> [Num(value, unit, about, raw)]      match(a, b) -> True when b supports a (same value, or the same after a unit change)
missing(line, page, extra) -> the raw numbers of the line that neither the page nor extra (our own checked sum) has."""
import bisect, functools, re
from collections import namedtuple

Num = namedtuple("Num", "value unit about raw")
ONES = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(20)))
TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
ORD = dict(first=1, second=2, third=3, fourth=4, fifth=5, sixth=6, seventh=7, eighth=8, ninth=9, tenth=10, eleventh=11, twelfth=12, thirteenth=13, twentieth=20, thirtieth=30)
MULT = {"hundred": 1e2, "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12, "quadrillion": 1e15}
FRAC = {"half": .5, "third": 1 / 3, "quarter": .25, "fifth": .2, "sixth": 1 / 6, "seventh": 1 / 7, "eighth": .125, "ninth": 1 / 9, "tenth": .1, "hundredth": .01, "thousandth": .001, "millionth": 1e-6}
TIMES = {"twice": 2, "double": 2, "doubled": 2, "doubles": 2, "triple": 3, "dozen": 12, "halved": .5}
# unit -> (kind, size in the base unit). Temperature is done apart.
U = {}
def _u(kind, **k):
    for size, names in k.values():
        for n in names.split("|"): U[n] = (kind, size)
_u("length", a=(1, "meter|meters|metre|metres|m"), b=(1e3, "kilometer|kilometers|kilometre|kilometres|km"), c=(.01, "centimeter|centimeters|centimetre|centimetres|cm"), d=(1e-3, "millimeter|millimeters|millimetre|millimetres|mm"),
   e=(1e-6, "micrometer|micrometers|micrometre|micrometres|micron|microns|µm|μm|um"), f=(1e-9, "nanometer|nanometers|nm"), g=(.3048, "foot|feet|ft"), h=(.0254, "inch|inches"), i=(1609.34, "mile|miles|mi"), j=(.9144, "yard|yards"), k=(9.461e15, "light-year|light-years|lightyears|ly"), l=(1.496e11, "au"), m=(1852, "nautical"))
_u("mass", a=(1, "gram|grams|g"), b=(1e3, "kilogram|kilograms|kg"), c=(1e-3, "milligram|milligrams|mg"), d=(1e6, "tonne|tonnes|ton|tons"), e=(453.6, "pound|pounds|lb|lbs"), f=(28.35, "ounce|ounces|oz"), g=(1e-6, "microgram|micrograms|µg|μg"))
_u("time", a=(1, "second|seconds|s|sec"), b=(60, "minute|minutes|min|mins"), c=(3600, "hour|hours|h|hr|hrs"), d=(86400, "day|days"), e=(604800, "week|weeks"), f=(2629800, "month|months"), g=(31557600, "year|years|yr|yrs"), h=(1e-3, "millisecond|milliseconds|ms"), i=(3155760000, "century|centuries"), j=(315576000, "decade|decades"))
_u("speed", a=(1, "m/s"), b=(.27778, "km/h|kph|kmh"), c=(.44704, "mph|mi/h"), d=(1e3, "km/s"))
_u("volume", a=(1, "liter|liters|litre|litres|l"), b=(1e-3, "milliliter|milliliters|ml"), c=(3.785, "gallon|gallons"), d=(1e3, "m3"))
_u("percent", a=(1, "percent|%|per cent"))
_u("degree", a=(1, "degrees|degree|°"))
_UN = "|".join(sorted(map(re.escape, U), key=len, reverse=True))
_WORD = "|".join(sorted([*ONES, *TENS, *MULT, *FRAC, *TIMES, *ORD, "a", "an", "and"], key=len, reverse=True))
ABOUT = re.compile(r"\b(about|around|roughly|nearly|almost|over|more than|up to|under|less than|close to|some|approximately|at least|just|fewer than|maybe|~)\W*(a\s)?$", re.I)
DIG = re.compile(r"(?<![\w.])([\u2212-]?)(\d{1,3}(?:[, ]\d{3})+(?!\d)|\d+)(\.\d+)?(?:\s*[x×]\s*10\s*\^?\s*([\u2212-]?\d{1,2})(?!\d))?", re.I)


def _tail(t, i):
    """What stands right behind a number: a scale word, then a unit."""
    t = t[:i + 60]
    m = re.match(r"\s*[-–]?\s*(hundred|thousand|million|billion|trillion|quadrillion|bn|mn)s?\b", t[i:], re.I); k = 1
    if m: k = MULT.get(m[1].lower(), 1e9 if m[1].lower() == "bn" else 1e6); i += m.end()
    m = re.match(r"\s*(?:of\s+an?\s+)?(?:[-–]\s*)?(degrees?|°)\s*(celsius|fahrenheit|kelvin|c\b|f\b|k\b)", t[i:], re.I) or re.match(r"\s*(°|º|o)?\s*([CF])\b(?!\w)", t[i:])
    if m: return k, "deg" + m[2][0].upper(), i + m.end()
    m = re.match(r"\s*(kelvins?|K)\b", t[i:])
    if m: return k, "degK", i + m.end()
    m = re.match(r"\s*(kilomet(?:er|re)s?|km|miles?|met(?:er|re)s?|m)\s*(?:per|an?|/)\s*(hour|h|second|sec|s)\b", t[i:], re.I)
    if m:
        a = m[1].lower(); b = m[2].lower()[0]
        return k, ("mph" if b == "h" else "mi/s") if a.startswith("mile") else (("km/h" if b == "h" else "km/s") if a.startswith("k") else "m/s"), i + m.end()
    m = re.match(rf"[\s-]*(?:of\s+an?\s+|cubic\s+|square\s+|earth\s+|light\s+)?({_UN})(?![a-z])", t[i:], re.I)
    if m: return k, m[1].lower(), i + m.end()
    return k, "", i


def _words(ws):
    """'two hundred and fifty thousand' -> 250000; None when it is not a number."""
    total = cur = 0; seen = False
    for w in ws:
        if w in ONES: cur += ONES[w]; seen = True
        elif w in TENS: cur += TENS[w]; seen = True
        elif w == "hundred": cur = (cur or 1) * 100; seen = True
        elif w in MULT: total += (cur or 1) * MULT[w]; cur = 0; seen = True
        elif w not in ("and", "a", "an"): return None
    return total + cur if seen else None


@functools.lru_cache(400)
def find(text):
    t = text.replace("\u2011", "-").replace("\u2013", "-"); out, used = [], []
    def add(v, i, j, raw, unit=None):
        k, u, e = _tail(t, j) if unit is None else (1, unit, j)
        used.append((i, e)); out.append(Num(v * k, u, bool(ABOUT.search(t[max(0, i - 40):i])), t[i:e].strip() or raw))
    for m in DIG.finditer(t):
        v = float(re.sub(r"[, ]", "", m[2]) + (m[3] or ""))
        if m[4]: v *= 10 ** int(m[4].replace("\u2212", "-"))
        if m[1] and (m.start() == 0 or not t[m.start() - 1].isalnum()) and not re.search(r"\d\s*$", t[max(0, m.start() - 40):m.start()]): v = -v
        f = re.match(r"\s*/\s*(\d+)\b", t[m.end():m.end() + 60])
        if f and int(f[1]) and v < int(f[1]): used.append((m.start(), m.end() + f.end())); out.append(Num(v / int(f[1]), "", False, t[m.start():m.end() + f.end()]))
        if re.search(r"\b(minus|negative)\s$", t[max(0, m.start() - 40):m.start()], re.I): v = -v
        if any(a <= m.start() < b for a, b in used[-4:-1] if b > m.end()): continue
        add(v, m.start(), m.end(), m[0])
        h = re.match(r"\s+and\s+a\s+(half|quarter|third)\b", t[m.end():m.end() + 60], re.I)
        if h: k, u, e = _tail(t, m.end() + h.end()); out.append(Num(v + FRAC[h[1].lower()], u, bool(ABOUT.search(t[max(0, m.start() - 40):m.start()])), t[m.start():e]))
    used.sort(); starts = [a for a, _ in used]
    for m in re.finditer(rf"\b(?:{_WORD})(?:[\s-]+(?:{_WORD}))*\b", t, re.I):
        if any(m.start() < b and a < m.end() for a, b in used[bisect.bisect_left(starts, m.start() - 60):bisect.bisect_left(starts, m.end())]): continue
        ws = re.split(r"[\s-]+", m[0].lower())
        if ws in (["a", "second"], ["second"], ["a", "third"], ["and", "a", "second"]) and re.search(r"\w\s*$", t[max(0, m.start() - 40):m.start()]) and ws[-1] == "second": continue   # "an inch a second", "every second"
        while ws and ws[-1] in ("and", "a", "an"): ws.pop()
        while ws and ws[0] in ("and",): ws.pop(0)
        if not ws or all(w in ("a", "an", "and") for w in ws): continue
        about, raw = bool(ABOUT.search(t[max(0, m.start() - 40):m.start()])), " ".join(ws)
        h = re.search(r"^(.*?)\s*and an? (half|quarter|third)$", " ".join(ws))
        if h and _words(h[1].split() or ["one"]) is not None:
            _, u, _ = _tail(t, m.end()); base = _words(h[1].split() or ["one"])
            if h[1] in ("a", "an", ""): base = 1
            if not u: w = re.search(rf"\b({_UN})\s*$", t[max(0, m.start() - 40):m.start()], re.I); u = w[1].lower() if w else ""
            out.append(Num(base + FRAC[h[2]], u, about, raw)); continue
        w = re.search(rf"\b(?:an?|one)\s+({_UN})\s*$", t[max(0, m.start() - 40):m.start()], re.I)
        if w and re.search(r"\b(half|quarter|third)$", raw) and ws[0] == "a": out.append(Num(1 + FRAC[ws[-1]], w[1].lower(), about, t[w.start():m.end()])); continue   # "an inch and a half"
        if len(ws) > 1 and ws[-2] in MULT | TENS | {"ten": 10, "hundred": 100} and ws[-1].rstrip("s") in ("thousandth", "millionth", "hundredth"):   # "one ten thousandth", "one five hundredth"
            d = _words(ws[1:-1] if ws[0] in ("one", "a") else ws[:-1])
            if d: out.append(Num(FRAC[ws[-1].rstrip("s")] / d, "", about, raw)); continue
        if len(ws) == 3 and ws[0] in ("one", "a") and ws[-1].rstrip("s") in ("hundredth", "thousandth", "millionth") and ws[1] in ONES: out.append(Num(FRAC[ws[-1].rstrip("s")] / ONES[ws[1]], "", about, raw)); continue
        if ws[-1].rstrip("s") in FRAC and ws[-1] not in ("second",):
            n = _words(ws[:-1]) if ws[:-1] else 1
            if ws[:-1] in (["a"], ["an"], []): n = 1
            if len(ws) == 1 and ws[0] != "half" and ws[0] != "quarter": out.append(Num(ORD.get(ws[0], 1), "", about, raw)); continue
            if n is not None: _, u, _ = _tail(t, m.end()); out.append(Num(n * FRAC[ws[-1].rstrip("s")], u, about, raw)); continue
        if ws[-1] in TIMES: out.append(Num(float(TIMES[ws[-1]]) * (_words(ws[:-1]) or 1), "", about, raw)); continue
        if ws[-1] in ORD: b = _words(ws[:-1]) if ws[:-1] else 0; out.append(Num(float((b or 0) + ORD[ws[-1]]), "", about, raw)); continue
        v = _words(ws)
        if v is not None: k, u, e = _tail(t, m.end()); out.append(Num(v * k, u, about, t[m.start():e].strip()))
    return out


def _close(a, b, tol): return a == b or abs(a - b) <= tol * max(abs(a), abs(b))


def match(a, b):
    """Does page number b support spoken number a? A spoken number may be rounded; more so after 'about', 'over', 'almost'."""
    exact = a.value == int(a.value) and 1200 <= a.value <= 2100 and not a.unit and not a.about   # a year
    tol = 0 if exact else .10 if a.about else .035
    if a.unit.startswith("deg") and b.unit.startswith("deg") and len(a.unit) == 4 and len(b.unit) == 4:
        c = {"C": lambda v: v, "F": lambda v: (v - 32) / 1.8, "K": lambda v: v - 273.15}
        x, y = c[a.unit[3]](a.value), c[b.unit[3]](b.value); return abs(x - y) <= max(tol * abs(x), 3)
    ka, kb = U.get(a.unit), U.get(b.unit)
    if ka and kb:
        if ka[0] == kb[0]: return _close(a.value * ka[1], b.value * kb[1], max(tol, .05) if a.unit != b.unit else tol)
        if "degree" not in (ka[0], kb[0]): return False
    if bool(ka) != bool(kb) and (ka or kb)[0] == "percent": return _close(a.value / (100 if ka else 1), b.value / (100 if kb else 1), tol) or _close(a.value, b.value, tol)
    return _close(a.value, b.value, tol)


def small(n): return not n.unit and n.value in (0, 1, 2) and not re.search(r"\d|twice|double|half", n.raw)


def missing(line, page, extra=""):
    have = find(page) + find(extra)
    return [("minus " if n.value < 0 and not n.raw.startswith(("-", "\u2212")) else "") + n.raw for n in find(line) if not small(n) and not any(match(n, h) for h in have)]
