"""Catch-up for live channels: GitHub drops scheduled runs (e.g. produce-facts 13:47 on 2026-12-18), which means a missed post.
Hourly: if a live channel has fewer uploads today (UTC) than its crons should have fired by now (minus 30 min grace),
and its produce workflow is not running and the last upload is 2+ h old, dispatch it once. Never above the daily cap.
Env: GH_TOKEN, GITHUB_REPOSITORY. Stdlib only."""
import datetime as dt, json, os, re, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dashboard import cron_next  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LIVE = {"quiz": ("produce.yml", "videos.json"), "facts": ("produce-facts.yml", "videos_facts.json")}
NOW = dt.datetime.now(dt.timezone.utc)
REPO = os.environ.get("GITHUB_REPOSITORY", "Wnted/faceless-video-niche-research")
H = {"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"}


def api(path, data=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}", headers=H, method="POST" if data else "GET",
                                 data=json.dumps(data).encode() if data else None)
    r = urllib.request.urlopen(req, timeout=30).read()
    return json.loads(r) if r else {}


def due_today(crons, until):
    start = NOW.replace(hour=0, minute=0, second=0, microsecond=0) - dt.timedelta(minutes=1)
    n = 0
    for c in crons:
        t = cron_next(c, start)
        while t and t <= until:
            n += 1; t = cron_next(c, t)
    return n


def main():
    for ch, (wf, vf) in LIVE.items():
        text = (ROOT / ".github" / "workflows" / wf).read_text(encoding="utf-8")
        crons = re.findall(r'cron:\s*"([^"]+)"', text)
        if wf == "produce-facts.yml":  # slot A/B: only one of 01:07 / 16:07 runs per day (01 on even days, 16 on odd)
            crons = [c for c in crons if c != ("7 16 * * *" if NOW.day % 2 == 0 else "7 1 * * *")]
        due = due_today(crons, NOW - dt.timedelta(minutes=30))
        try: vids = json.loads((ROOT / "state" / vf).read_text(encoding="utf-8"))
        except Exception: vids = []
        pub = [dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00")) for v in vids if v.get("published")]
        today = sum(1 for p in pub if p.date() == NOW.date())
        last_h = min(((NOW - p).total_seconds() / 3600 for p in pub), default=99)
        msg = f"[{ch}] due by now {due}, uploaded today {today}, last upload {last_h:.1f} h ago"
        if today >= due or last_h < 2:
            print(msg, "-> ok"); continue
        try:
            runs = api(f"actions/workflows/{wf}/runs?per_page=5").get("workflow_runs", [])
            if any(r.get("status") in ("queued", "in_progress", "waiting", "pending") for r in runs):
                print(msg, "-> a run is already going"); continue
            recent = [r for r in runs if r.get("event") == "workflow_dispatch" and
                      (NOW - dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))).total_seconds() < 7200]
            if recent:
                print(msg, "-> catch-up already tried in the last 2 h (check that run)"); continue
            api(f"actions/workflows/{wf}/dispatches", {"ref": "main"})
            print(msg, "-> BEHIND, dispatched", wf)
        except Exception as e:
            print(msg, "-> dispatch failed:", e)


def pacer():
    """GitHub also drops the pacer's hourly cron (none fired 14:20-15:20 UTC on 2026-12-18): start it if no run for 70 min."""
    try:
        runs = api("actions/workflows/claude-pacer.yml/runs?per_page=3").get("workflow_runs", [])
        if any(r.get("status") in ("queued", "in_progress", "waiting", "pending") for r in runs):
            print("[pacer] running -> ok"); return
        last = max((dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) for r in runs), default=None)
        if last and (NOW - last).total_seconds() < 70 * 60:
            print(f"[pacer] last run {(NOW - last).total_seconds() / 60:.0f} min ago -> ok"); return
        api("actions/workflows/claude-pacer.yml/dispatches", {"ref": "main", "inputs": {"paced": "true"}})
        print("[pacer] no run for 70+ min -> dispatched")
    except Exception as e:
        print("[pacer] dispatch failed:", e)


if __name__ == "__main__":
    main()
    pacer()
