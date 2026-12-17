"""Validate fact scripts in scripts/facts/queue (used by the weekly Claude writer).

python src/check_scripts.py          -> checks every queued script, prints queue size, exits 1 on errors
python src/check_scripts.py --titles -> also prints all used titles (queue + done) to avoid repeats
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE, DONE = ROOT / "scripts/facts/queue", ROOT / "scripts/facts/done"


def words(s):
    return len((s.get("hook", "") + " " + " ".join(l["text"] for l in s.get("lines", [])) + " " + s.get("cta", "")).split())


def check(path):
    errs = []
    try:
        s = json.loads(path.read_text())
    except Exception as e:
        return [f"bad JSON: {e}"]
    for k in ("id", "topic", "title", "hook", "hook_text", "lines", "cta"):
        if not s.get(k):
            errs.append(f"missing {k}")
    if s.get("id") and s["id"] != path.stem:
        errs.append(f"id {s['id']!r} != file name {path.stem!r}")
    lines = s.get("lines", [])
    if not 7 <= len(lines) <= 12:
        errs.append(f"{len(lines)} lines (want 7-12)")
    for i, l in enumerate(lines, 1):
        if not l.get("text") or not l.get("visual"):
            errs.append(f"line {i} needs text and visual")
    if len(s.get("hook_text", "")) > 40:
        errs.append("hook_text over 40 chars")
    n = words(s)
    if not 150 <= n <= 230:
        errs.append(f"{n} words (want 170-210)")
    return errs


def main():
    files = sorted(QUEUE.glob("*.json"))
    bad = 0
    titles = {}
    for f in files + sorted(DONE.glob("*.json")):
        try:
            t = json.loads(f.read_text()).get("title", "").strip().lower()
        except Exception:
            continue
        if t in titles:
            print(f"{f.name}: duplicate title of {titles[t]}"); bad += 1
        titles[t] = f.name
    for f in files:
        e = check(f)
        if e:
            bad += 1; print(f"{f.name}: " + "; ".join(e))
    ids = [int(f.stem) for f in files + sorted(DONE.glob("*.json")) if f.stem.isdigit()]
    print(f"queue: {len(files)} scripts, next free id: {max(ids, default=0) + 1:03d}, errors: {bad}")
    if "--titles" in sys.argv:
        print("used titles:", "; ".join(sorted(titles)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
