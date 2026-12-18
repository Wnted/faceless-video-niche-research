import sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import hits

def mk(views, i=0):
    return [{"id": f"v{i}{n}", "title": f"t{n}", "script": f"{n:03d}", "views": v,
             "published": (dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=n)).isoformat()} for n, v in enumerate(views)]

r = hits.analyse(mk([100] * 7)); assert not r["judged"] and not r["hits"]          # under 8 ripe
r = hits.analyse(mk([100] * 9 + [300, 299, 40]))
assert r["judged"] and r["baseline"] == 100
assert [h["views"] for h in r["hits"]] == [300] and r["hits"][0]["x"] == 3.0       # exactly 3x counts, 2.99x not
assert [f["views"] for f in r["flops"]] == [40] and not r["idea_switch"]
r = hits.analyse(mk([100 + n % 5 for n in range(25)])); assert r["idea_switch"] and r["ripe"] == 25   # 25 and no hit
r = hits.analyse(mk([100 + n % 5 for n in range(24)])); assert not r["idea_switch"]
r = hits.analyse(mk([100] * 24 + [900])); assert len(r["hits"]) == 1 and not r["idea_switch"]
# only the last 20 form the baseline: old big numbers drop out
r = hits.analyse(mk([5000] * 10 + [100] * 20)); assert r["baseline"] == 100
print("test_hits OK")
