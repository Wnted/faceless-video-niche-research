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
# engaged views decide once 8 videos have them; the row keeps its views and gains "engaged"
v = mk([1000] * 10)
for n, x in enumerate(v[:9]): x["engaged"] = 100 if n < 7 else 400 if n == 7 else 40
r = hits.analyse(v)
assert r["judged_on"] == "engaged" and r["baseline"] == 1000 and r["baseline_engaged"] == 100
assert [(h["id"], h["x"], h["views"], h["engaged"]) for h in r["hits"]] == [("v07", 4.0, 1000, 400)] and [f["id"] for f in r["flops"]] == ["v08"]  # v09: not measured, not judged
for x in v[:2]: del x["engaged"]
r = hits.analyse(v); assert r["judged_on"] == "views" and not r["hits"]            # 7 with engaged data: views, as before
# facts on 2026-12-23: the space list, the microwave and Earth's speed are the three hits
import json
r = hits.analyse(json.loads((Path(__file__).resolve().parent / "fixtures" / "engaged_1223.json").read_text())["facts"])
assert [h["id"] for h in r["hits"]] == ["lSIYnTpoFvk", "a2tj1Spg3x8", "ZUzYZ5g9kM0"], r["hits"]
print("test_hits engaged OK")
# YouTube Analytics runs 1-2 days behind: engaged views counted on half of today's views are not judged (no false flop)
v = mk([1000] * 9 + [2000])
for x in v: x.update(engaged=400, eng_share=0.4)
v[9]["engaged"] = 160                                                             # 400 of its 2000 views counted so far
r = hits.analyse(v); assert r["baseline_engaged"] == 400 and not r["flops"] and not r["hits"], r["flops"]
v[9]["engaged"] = 800; r = hits.analyse(v); assert not r["flops"]                 # all counted: 2x, neither
print("test_hits lag OK")
