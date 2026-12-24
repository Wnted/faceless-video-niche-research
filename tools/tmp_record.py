# TEMP, never merge: run the scroller and keep the raw answers, so rules can be tried again without quota
import sys, gzip, json; sys.path.insert(0, "src")
import winners, scroller
real, raw = winners.get, []
def get(path, **p):
    j = real(path, **p); raw.append([path, {k: v for k, v in p.items() if k != "key"}, j]); return j
winners.get = get
r = scroller.main(sys.argv[1:])
gzip.open("state/scroller/raw.json.gz", "wt").write(json.dumps(raw)) if raw and scroller.OUT.exists() else None
sys.exit(r)
