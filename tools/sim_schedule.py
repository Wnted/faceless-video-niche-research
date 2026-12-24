"""Dry run of the facts schedule with the real rotation code: what would be posted in the next days, and is every simulated Short exactly the approved file?

python tools/sim_schedule.py [--days 14] [--on] [--fault sim-002:missing ...]
Works in a temporary copy of src, scripts, state and data. Nothing is uploaded, no normal Short is rendered (its slot is only noted), this folder stays
as it is. --on sets the switch on in the copy. Faults, put into the copy: missing (no video file), changed (one byte of the video), edited (a word of the
script after the render), unheard (no listening check), unchecked (no second fact check), switch (the switch file is broken; "all:switch").
Ends with an error when a posted file is not the approved one, when fewer than "gap" normal Shorts lie between two simulated ones, or when a slot stays empty.
"""
import argparse, datetime as dt, hashlib, json, random, shutil, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
SLOTS = ((1, 7), (16, 7))  # the cron times of .github/workflows/produce-facts.yml, UTC


class Normal(Exception):
    """The rotation went on to render a normal Short."""


def slots(start, days):
    day = start.date()
    for d in range(days + 1):
        for h, m in SLOTS:
            t = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=dt.timezone.utc) + dt.timedelta(days=d)
            if start < t <= start + dt.timedelta(days=days): yield t


def break_it(box, fault):
    sid, kind = fault.split(":"); p = box / f"scripts/facts_sim/queue/{sid}.json"; mp4 = box / f"scripts/facts_sim/ready/{sid}.mp4"
    if kind == "switch": (box / "data/sim_shorts.json").write_text("{broken"); return
    s = json.loads(p.read_text(encoding="utf-8"))
    if kind == "missing": mp4.unlink()
    elif kind == "changed": b = bytearray(mp4.read_bytes()); b[len(b) // 2] ^= 1; mp4.write_bytes(b)
    elif kind == "edited": s["lines"][-1]["text"] += " Really."
    elif kind == "unheard": s["render"].pop("heard")
    elif kind == "unchecked": s["fact_check"]["pass"] = 1
    else: raise SystemExit(f"unknown fault {kind}")
    p.write_text(json.dumps(s), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--days", type=int, default=14); ap.add_argument("--on", action="store_true"); ap.add_argument("--fault", action="append", default=[]); a = ap.parse_args()
    approved = {}
    for p in sorted((ROOT / "scripts/facts_sim/queue").glob("*.json")): r = json.loads(p.read_text(encoding="utf-8")).get("render") or {}; approved[p.stem] = r.get("sha256")
    with tempfile.TemporaryDirectory() as tmp:
        box = Path(tmp)
        for d in ("src", "state", "data", "scripts"): shutil.copytree(ROOT / d, box / d, ignore=shutil.ignore_patterns("__pycache__", "*.enc"))
        for d in ("assets", "docs", "tools"): (box / d).symlink_to(ROOT / d)
        if a.on: c = box / "data/sim_shorts.json"; c.write_text(json.dumps(json.loads(c.read_text()) | {"on": True}))
        for f in a.fault: break_it(box, f)
        sys.path.insert(0, str(box / "src")); import facts, learn, make_video as M, sim_core, sim_shorts
        assert Path(M.__file__).is_relative_to(box) and sim_core.READY.is_relative_to(box)
        gap = 4
        try: gap = json.loads((box / "data/sim_shorts.json").read_text())["gap"]
        except ValueError: pass
        real = facts.next_script; learn.choose = lambda *x, **k: (_ for _ in ()).throw(Normal()); sim_shorts.sheet = lambda *x, **k: None
        made_p = learn.sp("made", "facts"); assert Path(made_p).is_relative_to(box)
        errors, since, n, sims, broken = [], None, 0, 0, {f.split(":")[0] for f in a.fault}
        for t in slots(dt.datetime.now(dt.timezone.utc), a.days):
            got = {}; facts.next_script = lambda ch="facts", skip=(), t=t, got=got: got.setdefault("x", real(ch, now=t, skip=skip)); n += 1; out = f"out{n}"
            try: M.make_facts(SimpleNamespace(channel="facts", out=out, tries=1), 1, random.Random(n))
            except Normal:
                path, s = got["x"]; made = json.loads(made_p.read_text()); made.append({"ep": len(made) + 1, "title": s["title"], "arms": {}, "script": s.get("id"), "created": t.isoformat()}); made_p.write_text(json.dumps(made)); facts.mark_done(path)
                since = None if since is None else since + 1; print(f"PLAN {t:%Y-%m-%d %H:%M}  normal     {s.get('id')}  {s['title']}"); continue
            meta = json.loads(next((box / out).glob("*.json")).read_text()); sid = meta["script"]; sha = hashlib.sha256((box / out / meta["file"]).read_bytes()).hexdigest(); sims += 1; same = sha == approved.get(sid)
            print(f"PLAN {t:%Y-%m-%d %H:%M}  SIMULATED  {sid}  {meta['title']}  sha256 {sha[:12]} {'= approved file' if same else 'IS NOT THE APPROVED FILE'}" + ("" if since is None else f", {since} normal Shorts since the last one"))
            if not same or sid in broken: errors.append(f"{sid}: must not be posted")
            if since is not None and since < gap: errors.append(f"{sid}: only {since} normal Shorts before it")
            since = 0
        print(f"PLAN {n} slots, {sims} simulated, {n - sims} normal, faults put in: {', '.join(a.fault) or 'none'}. " + ("ERRORS: " + "; ".join(errors) if errors else "Every slot is filled, every simulated Short is the approved file, the gap is kept."))
    if errors: raise SystemExit(1)


if __name__ == "__main__":
    main()
