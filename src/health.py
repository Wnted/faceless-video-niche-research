"""Health section for state/report.md: failed workflow runs (last 24 h) + script queue days left per channel.
Never raises: a broken health check must not stop the daily report."""
import datetime as dt, os, re
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github/workflows"


def uploads_per_day():
    """channel -> scheduled runs/day, read from produce-*.yml (CHANNEL env + cron entries; day-of-week lists scaled)."""
    res = {}
    for f in sorted(WF.glob("produce-*.yml")):
        t = f.read_text(encoding="utf-8")
        m = re.search(r"^\s*CHANNEL:\s*(\S+)", t, re.M); s = re.search(r"schedule:\s*\[(.*?)\]\s*(?:#|\n)", t)
        if not m or not s: continue
        n = 0.0
        for c in re.findall(r'cron:\s*"([^"]+)"', s.group(1)):
            dow = c.split()[4]
            n += 1 if dow == "*" else len([x for x in dow.split(",") if x]) / 7
        res[m.group(1)] = n
    return res


def queue_lines():
    rate, L = uploads_per_day(), []
    for ch, per in rate.items():
        q = ROOT / "scripts" / ch / "queue"
        n = len(list(q.glob("*.json"))) if q.exists() else 0
        days = n / per if per else float("inf")
        flag = " **LOW, refill**" if days < 7 else ""
        L.append(f"| {ch} | {n} | {per:g} | {days:.0f}{flag} |")
    return ["| Channel | Scripts queued | Uploads/day | Days left |", "|---|---:|---:|---:|"] + L


def failed_runs():
    tok, repo = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not tok or not repo: return ["_Run list unavailable (no token)._"]
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = requests.get(f"https://api.github.com/repos/{repo}/actions/runs", timeout=30,
                     headers={"Authorization": f"Bearer {tok}"}, params={"per_page": 100, "created": f">={since}"})
    r.raise_for_status()
    runs = r.json().get("workflow_runs", [])
    bad = [x for x in runs if x["conclusion"] in ("failure", "timed_out")]
    canc = [x for x in runs if x["conclusion"] == "cancelled" and x["event"] == "schedule"]
    L = [f"{len(runs)} runs in the last 24 h, **{len(bad)} failed**, {len(canc)} scheduled runs cancelled (a skipped upload)."]
    L += [f"- FAILED {x['name']} ({x['event']}) {x['created_at']} {x['html_url']}" for x in bad[:15]]
    L += [f"- cancelled {x['name']} {x['created_at']} {x['html_url']}" for x in canc[:10]]
    return L


def section():
    out = ["", "## Health", ""]
    for fn in (failed_runs, queue_lines):
        try: out += fn() + [""]
        except Exception as e: out += [f"_{fn.__name__} failed: {str(e)[:150]}_", ""]
    return out
