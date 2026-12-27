"""How good is the second fact check without Claude? Runs it on lines whose answer we know (tests/data/fact_judge_lines.json):
true = 593 lines of finished scripts, "real mistake" = faults a second session once found, the rest = lines falsified on purpose (12 per kind).
Now: only the plain number check (src/fact_numbers.py) against every source page of the script. `python tools/fact_judge_eval.py`
27 December 2026: refuses 9 of 12 wrong dates, 4 of 12 wrong numbers, 5 of 22 real mistakes, next to nothing of the other kinds, and 22 of 572 true lines."""
import collections, glob, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src"))
import fact_numbers as N, fact_pages as P

rows = json.loads((ROOT / "tests/data/fact_judge_lines.json").read_text(encoding="utf-8"))
S = {}
for f in glob.glob(str(ROOT / "scripts/facts/*/*.json")):
    s = json.loads(Path(f).read_text(encoding="utf-8")); S.setdefault(s["id"], s)
count, pages, wrong = collections.defaultdict(lambda: [0, 0, 0]), {}, []
for r in rows:
    s, have, closed = S.get(r["id"]), set(), False
    if not s: count[r["kind"]][2] += 1; continue
    for x in s["sources"]:
        u = x["url"]
        if u not in pages:
            try: pages[u] = set(N.find(P.text(u)[:400000]))
            except P.PageError as e: pages[u] = None; print("not opened:", u, e, file=sys.stderr)
        if pages[u] is None: closed |= r["line"] in x["lines"]
        else: have |= pages[u]
    if closed: count[r["kind"]][2] += 1; continue
    have |= set(N.find(s["insight"]["math"]))
    m = [n.raw for n in N.find(r["text"]) if not N.small(n) and not any(N.match(n, h) for h in have)]
    count[r["kind"]][bool(m)] += 1
    if m and r["ok"]: wrong.append((r["id"], r["line"], m))
print(f"{'kind':14}{'passed':>8}{'refused':>9}{'page closed':>13}")
for k, v in count.items(): print(f"{k:14}{v[0]:8}{v[1]:9}{v[2]:13}")
print("true lines refused:", wrong)
