"""Measures src/second_check.py with an open model on lines whose answer we know (tests/data/fact_judge_lines.json).
run KEY PART PARTS OUT.json [LIMIT]  asks the model (all 118 false lines and 120 true ones, split over PARTS machines)
report OUT.json...                   what slips through and what is refused; scripts are split in a half to tune on and a half to report on
pages                                opens every source page once, so the machines share .cache/pages"""
import collections, glob, hashlib, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src"))
import fact_pages as P, second_check as C

EXTRA = {"gptoss": {"chat_template_kwargs": {"reasoning_effort": "low"}, "max_tokens": 2500}, "gptoss-mid": {"chat_template_kwargs": {"reasoning_effort": "medium"}, "max_tokens": 5000}}


def h(x): return int(hashlib.sha1(x.encode()).hexdigest(), 16)
def half(i): return "tune" if h(i) % 2 else "report"


def scripts():
    S = {}
    for f in sorted(glob.glob(str(ROOT / "scripts/facts/*/*.json"))):
        s = json.loads(Path(f).read_text(encoding="utf-8")); S.setdefault(s["id"], s)
    return S


def lines():
    S = scripts(); R = [r for r in json.loads((ROOT / "tests/data/fact_judge_lines.json").read_text(encoding="utf-8")) if r["id"] in S]
    true = sorted((r for r in R if r["ok"]), key=lambda r: h(f"{r['id']}/{r['line']}"))[:120]
    return S, sorted([r for r in R if not r["ok"]] + true, key=lambda r: h(f"{r['id']}{r['line']}{r['text']}"))


def run(key, part, parts, out, limit=0):
    S, R = lines(); done = []; R = R[int(part)::int(parts)][:int(limit) or None]
    for r in R:
        s = S[r["id"]]; o = dict(r)
        try:
            line, before, found, calc = C.prepare(s, r["line"], r["text"])
            q = C.question(line, s["title"], before, found, calc); n = len(C.parts(line))
            got, raw, sec = C.ask(q, n, think=key.endswith("-think"), extra=EXTRA.get(key))
            o.update(found=found, calc=calc, got=got, raw=raw if got is None else "", sec=sec, why=C.decide(line, got, found, calc))
        except P.PageError as e: o.update(closed=str(e))
        done.append(o); print(r["kind"], "|", r["text"][:70], "|", o.get("sec"), "|", o.get("why", o.get("closed")), flush=True)
        Path(out).write_text(json.dumps(done), encoding="utf-8")


def report(files):
    R = [r for f in files for r in json.loads(Path(f).read_text(encoding="utf-8"))]
    S = scripts()
    for name in ("tune", "report"):
        c = collections.defaultdict(lambda: [0, 0, 0])
        for r in R:
            if half(r["id"]) != name: continue
            why = r.get("closed") and ["closed"] or C.decide(r["text"], r["got"], r["found"], r["calc"])
            c[r["kind"]][2 if r.get("closed") else bool(why)] += 1
        f = [sum(v[i] for k, v in c.items() if k != "true") for i in (0, 1)]; t = c["true"]
        print(f"== {name}: false lines that slip through {f[0]} of {sum(f)} | true lines refused {t[1]} of {t[0] + t[1]}")
        print("   " + "  ".join(f"{k} {v[0]}/{v[0] + v[1]}" for k, v in sorted(c.items()) if k != "true") + f"  (slipped/all; page closed: {sum(v[2] for v in c.values())})")
    sec = sorted(r["sec"] for r in R if "sec" in r); print(f"{len(R)} lines, seconds a line: middle {sec[len(sec) // 2]}, slowest {sec[-1]}, no usable answer: {sum('got' in r and r['got'] is None for r in R)}")


def pages():
    S, R = lines(); urls = sorted({x["url"] for r in R for x in S[r["id"]]["sources"]})
    def one(u):
        try: P.text(u)
        except P.PageError as e: return f"{u}: {e}"
    with ThreadPoolExecutor(12) as ex: bad = [b for b in ex.map(one, urls) if b]
    print(len(urls), "pages, not opened:", len(bad), *bad, sep="\n  ")


if __name__ == "__main__":
    {"run": lambda a: run(*a), "report": report, "pages": lambda a: pages()}[sys.argv[1]](sys.argv[2:])
