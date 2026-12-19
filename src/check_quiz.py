"""Validate the hand-written quiz banks (src/quiz_bank.py) and flag data. No dependencies, runs in CI.

python src/check_quiz.py   -> prints counts, exits 1 on errors
Checks: no duplicate questions, answer is among options, options unique (emoji: 4 distinct answers per category),
flag names map to a PNG, lookalike flag codes exist.
"""
import ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import quiz_bank as B

errs = []
def bad(m): errs.append(m)

norm = lambda t: re.sub(r"\W", "", t.lower())

seen = {}
for cat, em, ans in B.EMOJI:
    if not em or not ans: bad(f"emoji empty entry {cat!r} {ans!r}")
    if em in seen: bad(f"emoji duplicate clue {em} ({seen[em]} / {ans})")
    seen[em] = ans
cats = {}
for cat, em, ans in B.EMOJI:
    cats.setdefault(cat, []).append(norm(ans))
for cat, a in cats.items():
    if len(a) != len(set(a)): bad(f"emoji {cat}: duplicate answer")
    if len(set(a)) < 4: bad(f"emoji {cat}: needs 4 unique answers for options, has {len(set(a))}")

keys, pairs = set(), set()
for q, a, b, right, why in B.THIS_OR_THAT:
    if right not in ("a", "b"): bad(f"this-or-that {q!r} {a}/{b}: correct must be 'a' or 'b'")
    if norm(a) == norm(b): bad(f"this-or-that {q!r}: options identical ({a})")
    if not why.strip(): bad(f"this-or-that {a}/{b}: missing explanation")
    k = norm(q + a + b)
    if k in keys: bad(f"this-or-that duplicate: {q} {a} / {b}")
    keys.add(k)
    p = frozenset((norm(a), norm(b)))
    if p in pairs: bad(f"this-or-that same pair twice: {a} / {b}")
    pairs.add(p)

for thing, (tq, ts, items) in B.LISTFILL.items():
    ps = [norm(x[0]) for x in items]
    if len(ps) != len(set(ps)): bad(f"listfill {thing}: duplicate prompt")
    for p_, a_, d_ in items:
        if d_ not in ("easy", "medium", "hard"): bad(f"listfill {thing}: bad difficulty {d_!r}")
        if not a_ or len(a_) > 18: bad(f"listfill {thing}: answer {a_!r} empty or over 18 chars")
    for d_, k_ in (("easy", 4), ("medium", 3), ("hard", 3)):
        if sum(1 for x in items if x[2] == d_) < k_ * 2: bad(f"listfill {thing}: needs {k_ * 2}+ {d_} items")

names = json.loads((ROOT / "assets" / "flags" / "names.json").read_text(encoding="utf-8"))
if len(set(names.values())) != len(names): bad("flags: duplicate country name in names.json")
for c in names:
    if not (ROOT / "assets" / "flags" / f"{c}.png").exists(): bad(f"flags: no PNG for {c}")
src = (ROOT / "src" / "flags.py").read_text(encoding="utf-8")
look = ast.literal_eval(re.search(r"LOOKALIKE = (\[.*?\])\n", src, re.S).group(1))
for a, b in look:
    if a not in names or b not in names: bad(f"flags: lookalike pair {a},{b} missing from names.json")

# worksheet packs (src/worksheet.py): 10+ questions, short enough for one row, unique, titles <= 60 chars
wp = ROOT / "data" / "worksheet_packs.json"
packs = json.loads(wp.read_text(encoding="utf-8"))["packs"] if wp.exists() else []
if not packs: bad("worksheet: no packs in data/worksheet_packs.json")
try:
    from PIL import Image, ImageDraw
    import render as _R
    _d = ImageDraw.Draw(Image.new("L", (1, 1))); _f = _R.font("Bold", 36)
except Exception: _d = None
ids = set()
for p in packs:
    pid = p.get("id"); qs = p.get("questions", [])
    if pid in ids: bad(f"worksheet: duplicate pack id {pid}")
    ids.add(pid)
    if not p.get("name") or not p.get("titles"): bad(f"worksheet {pid}: needs name + titles")
    for t in p.get("titles", []):
        if len(t) > 60: bad(f"worksheet {pid}: title too long {t!r}")
    if len(qs) < 10: bad(f"worksheet {pid}: {len(qs)} questions, needs 10+")
    seen_q = set()
    for q in qs:
        if not q.get("q") or not q.get("a"): bad(f"worksheet {pid}: empty question/answer {q}"); continue
        if norm(q["q"]) in seen_q: bad(f"worksheet {pid}: duplicate {q['q']!r}")
        seen_q.add(norm(q["q"]))
        if len(q["q"]) > 40: bad(f"worksheet {pid}: question too long {q['q']!r}")
        if len(q["a"]) > 16: bad(f"worksheet {pid}: answer too long {q['a']!r}")
        if q.get("difficulty") not in ("easy", "medium", "hard"): bad(f"worksheet {pid}: bad difficulty {q}")
        if "wrong" in q and (not str(q["wrong"]).strip() or norm(q["wrong"]) == norm(q["a"]) or len(q["wrong"]) > 16):
            bad(f"worksheet {pid}: bad fake-out wrong answer {q}")
        if _d is not None and _d.textlength(q["q"], font=_f) > 760: bad(f"worksheet {pid}: question too wide {q['q']!r}")
print(f"worksheet: {len(packs)} packs, {sum(len(p.get('questions', [])) for p in packs)} questions")

print(f"emoji: {len(B.EMOJI)}, this-or-that: {len(B.THIS_OR_THAT)}, listfill: {sum(len(v[2]) for v in B.LISTFILL.values())}, flags: {len(names)}, lookalikes: {len(look)}, errors: {len(errs)}")
for e in errs: print(" -", e)
sys.exit(1 if errs else 0)
