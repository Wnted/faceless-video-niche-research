"""Health section for state/report.md: missed uploads, YouTube logins, thumbnails that were refused, failed runs on main (24 h),
script queues in days. Never raises: a broken health check must not stop the daily report."""
import datetime as dt, json, os, re, sys
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github/workflows"
sys.path.insert(0, str(Path(__file__).resolve().parent))
LIVE = ("quiz", "facts")
THUMB_DAYS = 14


def _json(path, default):
    try: return json.loads((ROOT / path).read_text(encoding="utf-8"))
    except Exception: return default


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


def missed_lines(now=None):
    """Cron times of the live channels that never got their upload (catchup.py's own matching)."""
    import catchup as C
    now = now or dt.datetime.now(dt.timezone.utc); L = []
    for ch, (wf, vf) in C.LIVE.items():
        pub = [C._ts(v["published"]) for v in _json(f"state/{vf}", []) if v.get("published")]
        L += [f"- MISSED {ch} Short of {t:%a %d %b %H:%M} UTC" for t in C.open_slots(C.crons_of(wf), pub, now)
              if C.MAX_LATE_H <= (now - t).total_seconds() / 3600 <= 60]
    for wf, (vf, kind) in C.LONG.items():
        pub = [C._ts(v["published"]) for v in _json(f"state/{vf}", []) if v.get("published") and C._counts(v, kind)]
        L += [f"- MISSED {wf[:-4]} of {t:%a %d %b %H:%M} UTC (no upload within a day; also when no script was ready)"
              for t in C.slots(C.crons_of(wf), now - dt.timedelta(days=8), now - dt.timedelta(hours=C.LONG_WINDOW_H))
              if not any(t - dt.timedelta(hours=1) < p <= t + dt.timedelta(hours=30) for p in pub)]
    return L or ["No missed uploads: every Short of the last 60 h and every long-form of the last 8 days went up."]


def token_lines(now=None):
    """Can each live channel still log in to YouTube? A login that Google limits to 7 days (project in "Testing") is flagged before it dies."""
    import yt_auth
    L = []
    for ch in LIVE:
        e = ch.upper(); cid, sec = os.environ.get(f"{e}_CLIENT_ID"), os.environ.get(f"{e}_CLIENT_SECRET")
        if not (cid and sec): continue
        try: tok = yt_auth.load(ch, sec) or os.environ.get(f"{e}_REFRESH_TOKEN")
        except Exception: tok = os.environ.get(f"{e}_REFRESH_TOKEN")
        r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data=dict(
            client_id=cid, client_secret=sec, refresh_token=tok, grant_type="refresh_token")).json()
        left = r.get("refresh_token_expires_in")
        if "access_token" not in r:
            L.append(f"- **YouTube login of {ch} is DEAD ({r.get('error')}): no uploads until youtube-auth.yml is run again for it**")
        elif left:
            L.append(f"- **YouTube login of {ch} ends in {left / 86400:.1f} days: run youtube-auth.yml before then**")
        else: L.append(f"- YouTube login of {ch}: works, Google reports no end date")
    return L


def thumb_lines(now=None):
    """Long-forms of the last days whose custom thumbnail YouTube refused (upload_youtube.py stores the answer)."""
    now = now or dt.datetime.now(dt.timezone.utc); L = []
    for ch in LIVE:
        for v in _json(f"state/videos_{ch}_long.json", []):
            if v.get("thumb_error") and not v.get("thumb_set") and (now - dt.datetime.fromisoformat(v["published"])).days < THUMB_DAYS:
                L.append(f"- **No custom thumbnail on https://youtu.be/{v['id']}** ({ch}): {v['thumb_error'][:120]}")
    return L


def ready(sc, today):
    """A queued script that can go out now or later: not past its post_until and not waiting for its second fact check."""
    fc = sc.get("fact_check")
    return not (fc is not None and int((fc or {}).get("pass") or 0) < 2) and str(sc.get("post_until") or "9999")[:10] >= today


def queue_lines(now=None):
    today = f"{now or dt.datetime.now(dt.timezone.utc):%Y-%m-%d}"
    load = lambda d: [_json(p.relative_to(ROOT), {}) for p in sorted((ROOT / d).glob("*.json"))]
    rate, rows = uploads_per_day(), []
    for ch in rate:
        if (ROOT / "state" / f"yt_{ch}.enc").exists():
            rows.append((ch, len([s for s in load(f"scripts/{ch}/queue") if ready(s, today) and (ch != "facts" or s.get("fact_check"))]), rate[ch]))
    used = set(_json("state/longform_explained.json", {}).get("used", []))
    rows.append(("facts explained", len([s for s in load("scripts/longform_explained/queue") if ready(s, today) and s.get("id") not in used]), 2 / 7))
    made = {m.get("episode") for m in _json("state/longform_sleep.json", {}).get("made", [])}
    rows.append(("facts sleep (with approved clips)", len([p for p in (ROOT / "scripts/sleep").glob("*.md")
                 if p.stem not in made and (ROOT / "scripts/sleep/clips" / f"{p.stem}.json").exists()]), 2 / 7))
    L = [f"| {n} | {k} | {per:.2g} | {k / per:.0f}{' **LOW, refill**' if k / per < 7 else ''} |" for n, k, per in rows if per]
    return ["| Channel | Scripts ready | Uploads/day | Days left |", "|---|---:|---:|---:|"] + L


def failed_runs():
    tok, repo = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not tok or not repo: return ["_Run list unavailable (no token)._"]
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    def get(**q):  # main only, one call per result: the newest 100 runs of all branches covered about 5 h on a busy day
        r = requests.get(f"https://api.github.com/repos/{repo}/actions/runs", timeout=30, headers={"Authorization": f"Bearer {tok}"},
                         params={"per_page": 100, "branch": "main", "created": f">={since}", **q})
        r.raise_for_status(); return r.json()
    bad = [x for s in ("failure", "timed_out", "startup_failure") for x in get(status=s).get("workflow_runs", [])]
    canc = [x for x in get(status="cancelled").get("workflow_runs", []) if x["event"] == "schedule"]
    L = [f"{get(per_page=1).get('total_count', 0)} runs on main in the last 24 h, **{len(bad)} failed**, {len(canc)} scheduled runs cancelled."]
    L += [f"- FAILED {x['name']} ({x['event']}) {x['created_at']} {x['html_url']}" for x in bad[:15]]
    L += [f"- cancelled {x['name']} {x['created_at']} {x['html_url']}" for x in canc[:10]]
    return L


def section():
    out = ["", "## Health", ""]
    for fn in (missed_lines, token_lines, thumb_lines, failed_runs, queue_lines):
        try:
            got = fn(); out += got + [""] if got else []
        except Exception as e: out += [f"_{fn.__name__} failed: {str(e)[:150]}_", ""]
    return out
