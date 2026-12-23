#!/usr/bin/env python3
"""Runs the real scheduling code (src/catchup.py) against a fake GitHub for days on end, no network.

Every cron of the live channels fires late (delays seen on main 2026-12-18 to 23, table DELAY_H) or is dropped with probability
--drop. catchup itself also fires only every 0.2 to 7.7 h, as seen. Each run holds its concurrency group (one more may wait, GitHub cancels
the older waiting one), applies its own gate, "uploads" and saves state. Out: per channel the posts, the lost slots, the slots with two posts and pairs under 5 h.
Usage: python tools/schedule_sim.py [--from 2026-12-23] [--to 2027-01-07] [--runs 50] [--drop 0.1] [--fail 0.05]
"""
import argparse, bisect, contextlib, datetime as dt, heapq, importlib.util, io, itertools, json, random, re, shutil, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
H = lambda h: dt.timedelta(hours=h)
DELAY_H = {"7 11 * * *": (7.9, 8.1, 11.4, 9.6), "37 22 * * *": (3.0, 2.8, 2.9, 4.9, 4.3),
           "7 1 * * *": (5.0, 5.0, 6.0, 6.4, 6.0), "7 16 * * *": (3.5, 3.8, 6.8, 5.2)}
LONG_DELAY_H = (4.1, 4.2, 3.0, 5.2, 6.8, 7.4, 9.6)   # two real long-form runs (4.1, 4.2), the rest from other afternoon crons
CATCHUP_GAP_H = (3.6, 1.0, 2.5, 3.3, 2.6, 4.5, 1.6, 2.9, 1.3, 3.1, 0.7, 2.9, 0.2, 5.3, 2.0, 4.8, 1.3, 3.8, 1.7, 2.3, 1.3, 2.5, 4.1,
                 2.9, 6.9, 3.0, 4.0, 2.4, 5.4, 2.2, 6.9, 0.8, 4.7, 0.6, 4.4, 0.3, 7.7, 1.2)
SHORTS = {"produce.yml": "videos.json", "produce-facts.yml": "videos_facts.json"}
MINUTES = {"produce.yml": 3, "produce-facts.yml": 4, "longform-quiz.yml": 12, "longform-explained.yml": 25, "longform-sleep.yml": 120}
FORMAT = {"longform-explained.yml": "longform_explained", "longform-sleep.yml": "longform_sleep", "longform-quiz.yml": "longform_native"}


_TIMES = {}
LAST = {"cancelled": 0}   # runs GitHub would have cancelled in the last simulate()


def fast_next(real, start, end):
    """dashboard.cron_next steps minute by minute: work out every time of a cron once, then look it up."""
    def nxt(cron, after):
        key = (cron, start, end)
        if key not in _TIMES:
            ts, t = [], real(cron, start - H(24 * 8))
            while t and t <= end + H(24 * 9): ts.append(t); t = real(cron, t)
            _TIMES[key] = ts
        ts = _TIMES[key]; i = bisect.bisect_right(ts, after)
        return ts[i] if i < len(ts) else None
    return nxt


def load(path):
    spec = importlib.util.spec_from_file_location("catchup_sim", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def simulate(start, end, seed, drop=0.0, fail=0.0, module=None, pause=()):
    """One run of the calendar. pause = workflows whose make job is switched off. Returns {workflow: {posts, slots, lost, double, close}}."""
    first, last = start, end; start, end = start - H(48), end + H(48)  # two days before and after, so the edges are normal days too
    rng = random.Random(seed); tmp = Path(tempfile.mkdtemp())
    try:
        (tmp / "state").mkdir(); shutil.copytree(REPO / ".github" / "workflows", tmp / ".github" / "workflows")
        c = load(module or REPO / "src" / "catchup.py"); c.ROOT = tmp
        c.cron_next = fast_next(c.cron_next, start, end)
        files = {**SHORTS, **{w: f for w, (f, _k) in c.LONG.items()}}
        store = {f: [] for f in files.values()}
        runs, jobs, ev, n, busy = {w: [] for w in files}, {}, [], itertools.count(1), {}
        waiting = {}  # concurrency group -> the one run that waits for it
        group = {w: "quiz" if w in ("produce.yml", "longform-quiz.yml") else w for w in files}
        cancelled = []
        push = lambda t, kind, *a: heapq.heappush(ev, (t, next(n), kind, a))
        iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")

        def new_run(wf, event, cron, t):  # cron = what the workflow's own check gets; None = it runs no check
            r = {"id": next(n), "event": event, "head_branch": "main", "status": "queued", "conclusion": None, "created_at": iso(t), "updated_at": iso(t)}
            runs[wf].insert(0, r); push(t, "start", wf, r, cron)

        def api(path, data=None):
            m = re.match(r"actions/runs/(\d+)/jobs", path)
            if m: return {"jobs": jobs.get(int(m[1]), [])}
            wf = path.split("/")[2]
            if data is not None:
                if wf in files: new_run(wf, "workflow_dispatch", (data.get("inputs") or {}).get("slot") or (data.get("inputs") or {}).get("catchup"), c.NOW + dt.timedelta(minutes=1))
                return {}
            rs = runs.get(wf, [])
            m = re.search(r"created=%3E(\S+?)(&|$)", path)
            return {"workflow_runs": [r for r in rs if not m or r["created_at"] > m[1]][:20]}

        c.api = api
        for wf in files:
            for cron in c.crons_of(wf):
                for t in _slots(c, cron, start, end):
                    if rng.random() >= drop: push(t + H(rng.choice(DELAY_H.get(cron, LONG_DELAY_H)) + rng.uniform(-.3, .3)), "cron", wf, cron)
        t = start
        while t < end:
            t += H(rng.choice(CATCHUP_GAP_H)); push(t, "catchup")

        def write():
            for f, v in store.items(): (tmp / "state" / f).write_text(json.dumps(v))

        def gate(wf, cron, t):
            """'skip' or 'go', like the workflow's own check."""
            if not cron: return "go"
            f = str(tmp / "state" / files[wf])
            if wf in c.LONG: out = c.late_cron(f, wf, c.LONG[wf][1])
            elif hasattr(c, "short_due"): out = c.short_due(f, wf, cron)
            else: out = c.recent(f, 5)
            return "skip" if out == "skip=true" else "go"

        write()
        while ev:
            t, _, kind, a = heapq.heappop(ev); c.NOW = t
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                if kind == "catchup": c.main(); c.longform()
                elif kind == "cron": new_run(a[0], "schedule", a[1], t)
                elif kind == "start":
                    wf, r, cron = a; g = group[wf]
                    if r["status"] == "completed": continue  # cancelled while it waited
                    if busy.get(g, t) > t:
                        old = waiting.get(g)
                        if old and old is not r:
                            old.update(status="completed", conclusion="cancelled", updated_at=iso(t)); cancelled.append(t)
                        waiting[g] = r; push(busy[g] + dt.timedelta(seconds=5), "start", wf, r, cron); continue
                    if waiting.get(g) is r: del waiting[g]
                    go = "off" if wf in pause else gate(wf, cron, t)
                    bad = go == "go" and rng.random() < fail
                    end_t = t + dt.timedelta(minutes=MINUTES[wf] * rng.uniform(.8, 1.3) if go == "go" and not bad else 1)
                    r["status"], busy[g] = "in_progress", end_t
                    push(end_t, "end", wf, r, go, bad)
                elif kind == "end":
                    wf, r, go, bad = a
                    r.update(status="completed", conclusion="failure" if bad else "success", updated_at=iso(t + dt.timedelta(seconds=30)))
                    up = "success" if go == "go" and not bad else "skipped"
                    make = "skipped" if go == "off" or (go == "skip" and wf in c.LONG) else "failure" if bad else "success"
                    jobs[r["id"]] = [{"name": "make", "conclusion": make, "steps": [] if make == "skipped" else [
                        {"name": "Upload to YouTube", "conclusion": up}, {"name": "Save state", "conclusion": up}]}]
                    if up == "success":
                        store[files[wf]].append({"id": str(r["id"]), "published": t.isoformat(), "arms": {"format": FORMAT.get(wf, "x")}}); write()
        res = {}
        for wf, f in files.items():
            kind = c.LONG[wf][1] if wf in c.LONG else None
            pub = sorted(c._ts(v["published"]) for v in store[f] if c._counts(v, kind))
            want = sorted(x for cr in c.crons_of(wf) for x in _slots(c, cr, start, end)); free, extra = list(want), []
            for p in pub:
                hit = next((x for x in free if x <= p <= x + H(24 if wf in c.LONG else 16)), None)
                if hit: free.remove(hit)
                else: extra.append(p)
            inside = lambda ts: [x for x in ts if first <= x < last]
            res[wf] = {"slots": len(inside(want)), "posts": len(inside(pub)), "lost": len(inside(free)), "double": len(inside(extra)),
                       "close": sum(b - a < H(4.95) for a, b in zip(pub, pub[1:]) if first <= a < last), "lost_at": [f"{x:%m-%d %H:%M}" for x in inside(free)]}
        LAST["cancelled"] = len(cancelled)
        return res
    finally: shutil.rmtree(tmp, ignore_errors=True)


def _slots(c, cron, start, end):
    t = c.cron_next(cron, start)
    while t and t <= end:
        yield t; t = c.cron_next(cron, t)


def total(start, end, runs, **kw):
    out = {}
    for i in range(runs):
        res = simulate(start, end, i, **kw); LAST["total"] = LAST.get("total", 0) + LAST["cancelled"]
        for wf, r in res.items():
            o = out.setdefault(wf, dict.fromkeys(("slots", "posts", "lost", "double", "close"), 0))
            for k in o: o[k] += r[k]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); day = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc)
    ap.add_argument("--from", dest="a", type=day, default=day("2026-12-23")); ap.add_argument("--to", dest="b", type=day, default=day("2027-01-07"))
    ap.add_argument("--runs", type=int, default=50); ap.add_argument("--drop", type=float, default=0.1); ap.add_argument("--fail", type=float, default=0.0)
    ap.add_argument("--module", default=None, help="another catchup.py, to compare (e.g. from git show; it needs dashboard.py next to it)")
    a = ap.parse_args()
    print(f"{a.runs} runs, {a.a:%Y-%m-%d} to {a.b:%Y-%m-%d}, {a.drop:.0%} dropped, {a.fail:.0%} failed")
    for wf, r in total(a.a, a.b, a.runs, drop=a.drop, fail=a.fail, module=a.module).items():
        print(f"{wf:24} slots {r['slots']:5} posts {r['posts']:5} lost {r['lost']:4} double {r['double']:4} under 5 h {r['close']:4}")
    print(f"{LAST['total']} waiting runs cancelled by a newer one of their group")
