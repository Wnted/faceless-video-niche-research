#!/usr/bin/env python3
"""Index of every claim the facts channel has posted, queued or parked, so the same fact is never sold twice.

python tools/build_claims_index.py   -> writes data/claims_index.json
src/check_scripts.py calls build() live and blocks a queued facts script whose main claim was already posted,
or that repeats another queued script. The JSON file is for people and writers to grep.

Entries: {"kind", "ref", "id", "posted", "main", "lines"}
  kind   short (scripts/facts/done, queue, to_check, parked) | explained (scripts/longform_explained) | sleep (scripts/sleep)
  posted done scripts, and explained / sleep episodes listed in their state file
"""
import json, math, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "claims_index.json"
STOP = set("""a about above after again all almost also always an and any are around as at away back be because been before being but by can
could did do does down each even ever every for from get gets go goes had has have he her here his how if in inside into is it its just keep kept
like made make makes many may more most much my never no not now of off on once one only or other our out over own really she should
so some still such than that the their them then there these they this those though through to too turn turns under until up us use used very
was way we were what when where which while who why will with would you your story secret hidden explained people thing things actually called probably eat might mean stay good bad spoil""".split())
# a repeat = 3+ shared words that make up 60% of one claim's word weight, or 2 shared words that make up 80%;
# two scripts that are both still in the queue need 75%
POSTED, QUEUED, TWO_WORDS = 0.6, 0.75, 0.8
# short rewordings ("Doctors used to prescribe ketchup as medicine"): 2 shared words are enough when both are rare
# (in at most RARE scripts) and make up RARE_SHARE of one claim's word weight
RARE, RARE_SHARE = 3, 0.45


def tokens(text):
    out = set()
    for w in re.findall(r"[a-z]+|\d+(?:[.,]\d+)*", str(text).lower().replace("\u2019", "'").replace("'s", "")):
        if w in STOP or (w.isalpha() and len(w) < 3): continue
        if w.isalpha() and len(w) > 4:   # light stemming: rings/ring, spinning/spin, sunrises/sunrise
            for suf in ("ing", "ed", "es", "s", "ly"):
                if w.endswith(suf) and len(w) - len(suf) >= 3 and not w.endswith("ss"):
                    w = w[:-len(suf)]; break
            if len(w) > 3 and w[-1] == w[-2]: w = w[:-1]
            w = w.rstrip("e")
        elif w.isalpha() and w.endswith("s") and not w.endswith("ss"): w = w[:-1]
        out.add(w)
    return out


def _load(p):
    try: return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception: return {}


def main_claim(s):
    """The claims a script is sold on: its claim sentence and its hook (alone and with the title)."""
    return [t for t in (s.get("claim"), s.get("hook"), f"{s.get('title', '')}. {s.get('hook', '')}") if t]


def build(root=ROOT):
    root, out = Path(root), []
    for d in ("done", "queue", "to_check", "parked"):
        for p in sorted((root / "scripts" / "facts" / d).glob("*.json")):
            s = _load(p)
            if s.get("lines"):
                out.append({"kind": "short", "ref": f"scripts/facts/{d}/{p.name}", "id": s.get("id", p.stem), "posted": d == "done",
                            "main": main_claim(s), "lines": [l.get("text", "") for l in s["lines"]]})
    ex = _load(root / "state" / "longform_explained.json")
    live = {m.get("id") for m in ex.get("made", [])}
    for p in sorted((root / "scripts" / "longform_explained").glob("*/*.json")):
        s = _load(p)
        if s: out.append({"kind": "explained", "ref": str(p.relative_to(root)), "id": s.get("id", p.stem), "posted": s.get("id") in live or p.parent.name == "done",
                          "main": main_claim(s), "lines": [c.get("heading", "") for c in s.get("chapters", [])]})
    slept = {str(m.get("episode")) for m in _load(root / "state" / "longform_sleep.json").get("made", [])}
    for p in sorted((root / "scripts" / "sleep").glob("*.md")):
        heads = re.findall(r"^#+\s+(.+)$", p.read_text(encoding="utf-8"), re.M)
        if heads: out.append({"kind": "sleep", "ref": str(p.relative_to(root)), "id": p.stem, "posted": bool({p.stem, p.stem.split("-")[0]} & slept),
                              "main": heads[:1], "lines": heads[1:]})
    return out


def _weights(entries):
    df = Counter(t for e in entries for t in set().union(*(tokens(x) for x in e["main"] + e["lines"]), set()))
    n = max(len(entries), 1)
    w = lambda t: math.log(1 + n / (1 + df.get(t, 0)))
    w.df = df
    return w


def same_claim(new, old, w):
    a, b = tokens(new), tokens(old)
    shared = a & b
    if len(shared) < 2: return 0.0
    share = lambda x: sum(map(w, shared)) / (sum(map(w, x)) or 1)
    # the new claim sits inside the old text, or the old one-sentence fact sits inside the new claim
    best = max(share(a), share(b) if len(b) >= (4 if len(shared) > 2 else 2) else 0)
    if len(shared) > 2 or best >= TWO_WORDS: return best
    rare = len(a) > 2 and all(w.df.get(t, 0) <= RARE for t in shared) and max(share(a), share(b)) >= RARE_SHARE
    return POSTED if rare else 0.0


def find_repeat(script, entries, ref=None):
    """(reason, entry) when the script's main claim was already posted or is already queued, else None."""
    w, sid = _weights(entries), str(script.get("id"))
    for posted in (True, False):
        for e in entries:
            if e["posted"] != posted or e["ref"] == ref or (e["kind"] == "short" and str(e["id"]) == sid): continue
            if not posted and not re.search("/facts/(queue|to_check)/", e["ref"]): continue   # parked, unposted long-form and sleep only inform
            old = e["main"] + (e["lines"] if posted and e["kind"] == "short" else [])
            for new in main_claim(script):
                for o in old:
                    if same_claim(new, o, w) >= (POSTED if posted else QUEUED): return (f"{'already posted in' if posted else 'same main claim as queued'} {e['ref']}: {o[:90]!r}", e)
    return None


def main():
    e = build()
    OUT.write_text("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in e) + "\n]\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(e)} scripts, {sum(x['posted'] for x in e)} posted, {sum(len(x['main']) + len(x['lines']) for x in e)} claims")


if __name__ == "__main__":
    main()
