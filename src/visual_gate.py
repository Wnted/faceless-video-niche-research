"""Holds back a Short that shows drawn maps or cards until a second viewer has scored its pictures. Standard library only.

A script with "maps" or "cards" is posted (facts.next_script, longform_facts.py) only when it carries
  "visual_check": {"date": "2026-12-24", "by": "who looked (not the one who drew it)", "score": 8, "of": "<code>"}
score = the lowest score of its scenes and cards at phone size, 0-10; under 7 is not used. "of" is the code of the pictures that were looked
at: any later change to a map or card changes the code, and the script waits again. The spoken text is not part of the code.

unpicked(), unpicked_long(): an undated Short or long explained script without clips picked by eye waits as well (facts.next_script,
longform_explained.pick and stock.py), and is only made when nothing else is left.

  python src/visual_gate.py                                   -> every script with drawings, and why it waits
  python src/visual_gate.py score <script id> <score> "<who>" -> writes the visual_check (only after looking at the rendered frames)
"""
import datetime as dt, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN = 7


def code(sc):
    """Short code of everything a script draws."""
    return hashlib.sha256(json.dumps([sc.get("maps") or {}, sc.get("cards") or {}], sort_keys=True).encode()).hexdigest()[:12]


def hold(sc):
    """Why this script may not be posted yet, in words; "" = nothing stands in the way."""
    if not (sc.get("maps") or sc.get("cards")): return ""
    v = sc.get("visual_check"); v = v if isinstance(v, dict) else {}; n = v.get("score")
    if isinstance(n, bool) or not isinstance(n, (int, float)) or not str(v.get("by", "")).strip(): return "its drawn pictures have no score from a second viewer"
    if n < MIN: return f"its drawn pictures scored {n}, under {MIN}"
    return "" if v.get("of") == code(sc) else "its drawn pictures changed after they were scored"


def unpicked(sc):
    """Why an undated Short waits until its stock clips are picked by eye; "" = go. Search alone gave a hedgehog for "newborn baby close up"
    and a squirrel for "drill pipe" (five test renders, 27 December 2026). A dated script still goes out: its window closes."""
    if sc.get("post_from") or sc.get("post_until") or sc.get("maps") or sc.get("cards"): return ""
    rows = [sc.get("hook_clips") or (sc.get("lines") or [{}])[0].get("hook_clips")] + [l.get("clips") or str(l.get("needs_visual") or "").strip() for l in sc.get("lines", [])]
    n = sum(not r for r in rows)
    return f"{n} of {len(rows)} lines have no clip picked by eye (tools/clip_candidates.py)" if not rows[0] or n > len(rows) / 2 else ""


def unpicked_long(sc):
    """The same for a long explained script (longform_explained.pick, stock.py): "" = the first line and at least half of all lines have a picked clip."""
    rows = [l.get("clips") or str(l.get("needs_visual") or "").strip() for c in sc.get("chapters", []) for l in c.get("lines", [])]
    n = sum(not r for r in rows)
    if not rows or sc.get("post_from") or sc.get("post_until"): return ""
    return f"{n} of {len(rows)} lines have no clip picked by eye (tools/clip_candidates.py --kind explained)" if not rows[0] or n > len(rows) / 2 else ""


def files(): return [f for d in ("queue", "to_check") for f in sorted((ROOT / "scripts" / "facts" / d).glob("*.json"))]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["score"]:
        f = next(f for f in files() if f.stem == a[1]); sc = json.loads(f.read_text(encoding="utf-8")); n = float(a[2]); n = int(n) if n == int(n) else n
        assert 0 <= n <= 10 and a[3].strip()
        sc["visual_check"] = {"date": dt.datetime.now(dt.timezone.utc).date().isoformat(), "by": a[3], "score": n, "of": code(sc)}
        f.write_text(json.dumps(sc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for f in files():
        sc = json.loads(f.read_text(encoding="utf-8"))
        if sc.get("maps") or sc.get("cards"): print(f"{f.parent.name}/{f.stem}: {hold(sc) or 'scored ' + str(sc['visual_check']['score'])}")
