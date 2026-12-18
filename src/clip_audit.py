"""Clip relevance audit: for every visual/visual2 term in the facts queues, print Pixabay hit count and top 3 hit tags.
Run in Actions (clip-audit.yml) with PIXABAY_API_KEY. Output: TSV lines 'hits<TAB>term<TAB>tags1 | tags2 | tags3'."""
import glob, json, os, sys, time
import requests

def terms(globs):
    seen = {}
    for g in globs:
        for f in sorted(glob.glob(g)):
            s = json.load(open(f, encoding="utf-8"))
            if s.get("hook_visual"): seen.setdefault(s["hook_visual"], s.get("topic", ""))  # first frame
            for l in s["lines"]:
                for k in ("visual", "visual2"):
                    if l.get(k): seen.setdefault(l[k], s.get("topic", ""))
    return seen

def main():
    key = os.environ["PIXABAY_API_KEY"]
    globs = sys.argv[1:] or ["scripts/facts/queue/*.json", "scripts/facts_es/queue/*.json"]
    for term in terms(globs):
        for attempt in range(3):
            r = requests.get("https://pixabay.com/api/videos/", timeout=20,
                             params={"key": key, "q": term[:100], "per_page": 3, "safesearch": "true"})
            if r.status_code != 429: break
            time.sleep(30)
        j = r.json() if r.ok else {}
        tags = " | ".join(h.get("tags", "") for h in j.get("hits", [])[:3])
        print(f"{j.get('totalHits', -1)}\t{term}\t{tags}", flush=True)
        time.sleep(0.7)  # Pixabay allows 100 requests per minute

if __name__ == "__main__":
    main()
