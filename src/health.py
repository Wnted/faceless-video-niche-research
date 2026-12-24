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
LONG_FROM = dt.datetime(2026, 12, 23, tzinfo=dt.timezone.utc)  # the long-form cron days are newer than some dates before this (last change 12-22 22:23)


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
              for t in C.slots(C.crons_of(wf), max(now - dt.timedelta(days=8), LONG_FROM), now - dt.timedelta(hours=C.LONG_WINDOW_H))
              if not any(t - dt.timedelta(hours=1) < p <= t + dt.timedelta(hours=30) for p in pub)]
    return L or ["No missed uploads: every Short of the last 60 h and every long-form of the last 8 days went up."]


def token_lines(now=None):
    """Can each live channel still log in to YouTube? A login that Google limits to 7 days (project in "Testing") is flagged before it dies."""
    L = []
    for ch in LIVE:
        r = _login(ch)
        if r is None: continue
        left = r.get("refresh_token_expires_in")
        if "access_token" not in r:
            L.append(f"- **YouTube login of {ch} is DEAD ({r.get('error')}): no uploads until youtube-auth.yml is run again for it**")
        elif left:
            L.append(f"- **YouTube login of {ch} ends in {left / 86400:.1f} days: run youtube-auth.yml before then**")
        else: L.append(f"- YouTube login of {ch}: works, Google reports no end date")
    return L


def thumb_lines(now=None):
    """Long-forms of the last days whose custom thumbnail YouTube refused (upload_youtube.py stores the answer) or may never have been set (a lost quiz)."""
    now = now or dt.datetime.now(dt.timezone.utc); L = []
    for ch in LIVE:
        for v in _json(f"state/videos_{ch}_long.json", []):
            if v.get("thumb_error") and not v.get("thumb_set") and (now - dt.datetime.fromisoformat(v["published"])).days < THUMB_DAYS:
                L.append(f"- **No custom thumbnail on https://youtu.be/{v['id']}** ({ch}): {v['thumb_error'][:120]}")
            elif v.get("thumb_check") and not v.get("thumb_set") and (now - dt.datetime.fromisoformat(v["published"])).days < THUMB_DAYS:
                L.append(f"- **Look at the thumbnail of https://youtu.be/{v['id']}** ({ch}): the run that uploaded it died, perhaps before the custom thumbnail was set")
    return L


def render_lines(now=None):
    """Queued Shorts scripts that cannot be rendered (render_failures.py). Editing the file puts a script back in line."""
    import render_failures as RF
    return [f"- **Script {ch}/{k} could not be rendered** ({v['n']}x, last {v['at'][:16]}): {v['error'][:120]}. "
            + ("Skipped until it is edited" if v["n"] >= 2 else f"Skipped for {RF.FAIL_REST_H} h (less when its posting window ends sooner), then one more try")
            for ch in LIVE[1:] for k, v in RF.failed_renders(ROOT, ch).items()]


CHAPTER = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2}) \S", re.M)
OURS = re.compile(r"(?:youtu\.be/|youtube\.com/(?:watch\?v=|shorts/))([\w-]{11})")


def chapter_fault(desc, seconds):
    """'' when YouTube can show the chapters of this description (from 0:00, three or more, rising, each 10 s or longer), else why not."""
    ts = [int(h or 0) * 3600 + int(m) * 60 + int(s) for h, m, s in CHAPTER.findall(desc)]
    if not ts: return "no chapters"
    if ts[0]: return "the first chapter is not at 0:00"
    if len(ts) < 3: return f"only {len(ts)} chapters"
    if min(b - a for a, b in zip(ts, ts[1:] + [seconds])) < 10: return "a chapter is under 10 s, out of order or after the end"
    return ""


def live_lines(now=None, get=None):
    """Asks YouTube: videos in our playlists or linked from our descriptions that nobody can open, and long-forms without working chapters.
    About 1 unit per 50 videos."""
    L, seen = [], [0, 0, 0]
    for ch in LIVE:
        call = get or _reader(ch)
        if not call: continue
        lists = {t: call("playlistItems", part="snippet", playlistId=i, maxResults=50) for t, i in _json(f"state/playlists_{ch}.json", {}).get("playlists", {}).items()}
        where = {}
        for t, items in lists.items():
            for x in items: where.setdefault(x["snippet"]["resourceId"]["videoId"], f"playlist {t}")
        seen[0] += len(lists)
        mine = [v["id"] for f in (f"state/videos{'' if ch == 'quiz' else '_' + ch}.json", f"state/videos_{ch}_long.json") for v in _json(f, []) if v.get("id")]
        longs = {v["id"] for v in _json(f"state/videos_{ch}_long.json", [])}
        def info(ids): return {x["id"]: x for i in range(0, len(ids), 50) for x in call("videos", part="snippet,status,contentDetails", id=",".join(ids[i:i + 50]))}
        got = info(sorted({*mine, *where})); seen[1] += len(got)
        shown = {k: x for k, x in got.items() if x["status"].get("privacyStatus") == "public"}
        for k, x in shown.items():
            for link in OURS.findall(x["snippet"].get("description", "")): where.setdefault(link, f"the description of https://youtu.be/{k}")
        got.update(info(sorted(set(where) - set(got))))
        for k, w in where.items():
            s = (got.get(k) or {}).get("status")
            if not s or s.get("privacyStatus") != "public" and not s.get("publishAt") or s.get("uploadStatus") in ("rejected", "failed", "deleted"):
                L.append(f"- **Dead video {k}** ({ch}) in {w}: {s.get('privacyStatus') + ', ' + s.get('uploadStatus', '') if s else 'does not exist any more'}")
        for k in longs & set(shown):
            d = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", shown[k]["contentDetails"].get("duration", "")); seen[2] += 1
            why = chapter_fault(shown[k]["snippet"].get("description", ""), sum(int(x or 0) * m for x, m in zip(d.groups(), (3600, 60, 1))) if d else 10 ** 9)
            if why: L.append(f"- Chapters of https://youtu.be/{k} ({ch}) do not work: {why}")
    return L + [f"Links checked on YouTube: {seen[0]} playlists, {seen[1]} videos, chapters of {seen[2]} long-forms, {len(L)} faults."] if seen[1] else []


def _login(ch):
    """Google's answer to a login with the channel's saved token, or None without the keys."""
    import yt_auth
    e = ch.upper(); cid, sec = os.environ.get(f"{e}_CLIENT_ID"), os.environ.get(f"{e}_CLIENT_SECRET")
    if not (cid and sec): return None
    try: tok = yt_auth.load(ch, sec) or os.environ.get(f"{e}_REFRESH_TOKEN")
    except Exception: tok = os.environ.get(f"{e}_REFRESH_TOKEN")
    return requests.post("https://oauth2.googleapis.com/token", timeout=30, data=dict(
        client_id=cid, client_secret=sec, refresh_token=tok, grant_type="refresh_token")).json()


def _reader(ch):
    """call(resource, **params) -> all items (read only), or None when the channel cannot log in (token_lines says so)."""
    tok = (_login(ch) or {}).get("access_token")
    if not tok: return None
    def call(what, **q):
        items, page = [], None
        while True:
            r = requests.get(f"https://www.googleapis.com/youtube/v3/{what}", timeout=30, headers={"Authorization": f"Bearer {tok}"},
                             params={**q, **({"pageToken": page} if page else {})})
            if not r.ok: raise RuntimeError(f"{what} {r.status_code} {r.text[:80]}")
            j = r.json(); items += j.get("items", []); page = j.get("nextPageToken")
            if not page: return items
    return call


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
    for fn in (missed_lines, token_lines, thumb_lines, render_lines, live_lines, failed_runs, queue_lines):
        try:
            got = fn(); out += got + [""] if got else []
        except Exception as e: out += [f"_{fn.__name__} failed: {str(e)[:150]}_", ""]
    return out
