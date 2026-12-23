import json, sys, time, threading, os
from pathlib import Path
sys.path.insert(0, "src"); import sim_shorts as S, sim_core as C
print("cpus", os.cpu_count())
for sid in ("sim-001", "sim-003", "sim-005", "sim-004"):
    s = json.loads((C.QUEUE / f"{sid}.json").read_text()); b = S.rough_beats(s); pl = S.plan(s, b)
    for scale, procs in ((2/3, 1), (2/3, 2), (2/3, 4), (.5, 4)):
        d = Path("out") / f"{sid}-{scale:.2f}-{procs}"; d.mkdir(parents=True); (d / "plan.json").write_text(json.dumps(pl)); t0 = time.time(); ts = []
        for k in range(procs):
            e = d / str(k); e.mkdir()
            ts.append(threading.Thread(target=S.blender, args=(d / "plan.json", e / "f", f"{k * 24 // procs}::24", scale)))
        [t.start() for t in ts]; [t.join() for t in ts]
        n = len(list(d.glob("*/f/0*.jpg"))); print(f"PROBE {sid} scale {scale:.2f} procs {procs}: {n} frames {time.time() - t0:.0f} s = {(time.time() - t0) / max(1, n):.2f} s/frame of {pl['total'] * 30:.0f}", flush=True)
