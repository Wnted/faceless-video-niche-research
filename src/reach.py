"""Thumbnail impressions + click rate per long-form, so the report can tell "nobody was shown it" from "nobody clicked".

Two sources, tried in this order (both need the yt-analytics.readonly scope and have their own quota, not the 10k units):
1. YouTube Analytics API: metrics videoThumbnailImpressions + videoThumbnailImpressionsClickRate, one row per video and day.
   On 2026-12-22 Google refused these for both channels ("The query is not supported", 21 query shapes tried); the one
   probe per run stays, in case that changes.
2. YouTube Reporting API: a daily CSV per report job (channel_reach_basic_a1, channel_reach_combined_a1). A job only
   starts producing reports after it exists, so jobs are created on the first refused (or empty) Analytics answer.
Everything fails soft; the exact refusal is printed and stored in state/reach_<channel>.json "status".

State: state/reach_jobs.json    {channel: {report_type: {"id", "created"}}}
       state/reach_<channel>.json {"source", "updated", "status": {"analytics", "reporting"}, "covered": [dates],
          "days": {video_id: {date: [impressions, impressions x click rate as sent]}}, "sources": {video_id: {date: {source_type: [same]}}},
          "done": {report_id: date}}
"""
import csv, datetime as dt, io, json, math, re
from pathlib import Path
import requests

STATE = Path(__file__).resolve().parent.parent / "state"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"
REPORTING = "https://youtubereporting.googleapis.com/v1/"
JOB_TYPES = ("channel_reach_basic_a1", "channel_reach_combined_a1")
CHECKPOINTS = (7, 28)
MIN_IMPRESSIONS, MIN_CTR = 200, 0.02  # OUR OWN GUESSES, not YouTube numbers (the report says so too)
LAG_DAYS = 3            # Analytics is ~2-3 days behind: newer days do not count as covered
MAX_DOWNLOADS, KEEP_DONE_D = 120, 120


class ApiError(RuntimeError):
    """Google API refusal. kind: scope | api_not_enabled | not_supported | not_eligible | auth | other. link: console page to enable the API."""
    def __init__(self, status, err, service=""):
        err = err if isinstance(err, dict) else {"message": str(err)}
        msg = str(err.get("message", ""))
        info = [d for d in err.get("details", []) if isinstance(d, dict)]
        reasons = {str(d.get("reason", "")) for d in info} | {str(e.get("reason", "")) for e in err.get("errors", []) if isinstance(e, dict)}
        self.status, self.link = status, ""
        if reasons & {"SERVICE_DISABLED", "accessNotConfigured"} or "has not been used in project" in msg:
            self.kind = "api_not_enabled"
            m = re.search(r"https://console\.\S+", msg)
            self.link = next((d["metadata"]["activationUrl"] for d in info if (d.get("metadata") or {}).get("activationUrl")), "") \
                or (m.group(0).rstrip(".,") if m else f"https://console.cloud.google.com/apis/library/{service}")
        elif reasons & {"ACCESS_TOKEN_SCOPE_INSUFFICIENT", "insufficientPermissions"} or "insufficient authentication scopes" in msg.lower():
            self.kind = "scope"
        elif status == 401: self.kind = "auth"
        elif status == 400: self.kind = "not_supported"
        elif status in (403, 404): self.kind = "not_eligible"
        else: self.kind = "other"
        super().__init__(f"API not enabled (HTTP {status}), enable it here: {self.link}" if self.link else f"{self.kind} (HTTP {status}): {msg[:300]}")


def _call(method, url, token, **kw):
    r = requests.request(method, url, headers={"Authorization": f"Bearer {token}"}, timeout=60, **kw)
    try: j = r.json()
    except ValueError: raise ApiError(r.status_code, r.text[:200], url.split("/")[2])
    if r.status_code >= 400 or "error" in j: raise ApiError(r.status_code, j.get("error", {}), url.split("/")[2])
    return j


def load(ch, state=None):
    try: d = json.loads((Path(state or STATE) / f"reach_{ch}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): d = {}
    return d if isinstance(d, dict) else {}


def _save(name, data, state=None):
    p = Path(state or STATE); p.mkdir(parents=True, exist_ok=True)
    (p / name).write_text(json.dumps(data, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- source 1: Analytics API
def analytics(vids, token, today):
    """{video_id: {date: [impressions, clicks]}} for records with id + published. Raises ApiError when refused."""
    out = {}
    for v in vids:
        r = _call("GET", ANALYTICS, token, params={
            "ids": "channel==MINE", "startDate": v["published"][:10], "endDate": today.isoformat(), "dimensions": "day",
            "filters": f"video=={v['id']}", "metrics": "videoThumbnailImpressions,videoThumbnailImpressionsClickRate"})
        for day, imp, ctr in (row[:3] for row in r.get("rows") or []):
            if imp: out.setdefault(v["id"], {})[str(day)] = [int(imp), weighted(imp, ctr)]
    return out


def weighted(imp, ctr):
    return round(float(imp) * float(ctr or 0), 4)


def ctr_scale(data):
    """100 when the click rates arrive as percentages, else 1. Google's docs do not settle it ("percentage ... calculated as
    clicks divided by impressions") and no real file was seen when this was written, so it is read off the data:
    impressions x rate is the number of clicks for fractions (1, 2, 3 ...) but 100 x the clicks for percentages. So a rate
    above 1, or no video-day below 50, means percentages. Only wrong if every single video-day has 50+ clicks."""
    xs = [x for per in (data or {}).get("days", {}).values() for x in per.values() if x[1] > 0]
    return 100 if xs and (any(x[1] > x[0] * 1.0001 for x in xs) or min(x[1] for x in xs) >= 50) else 1


def pct(x):
    """0.0199 -> '1.9%': rounded down, so 'under 2%' never sits next to a printed 2.0%."""
    return f"{math.floor(x * 1000 + 1e-6) / 10:.1f}%"


# ---------------------------------------------------------------- source 2: Reporting API
def ensure_jobs(ch, token, state=None):
    """Job id per reach report type, creating missing jobs. Existing jobs on the channel are reused."""
    offered = _pages("reportTypes", token, "reportTypes")
    names = {t["id"] for t in offered}
    have = {j["reportTypeId"]: j for j in _pages("jobs", token, "jobs")}
    out = {}
    print(f"[{ch}] reporting API: {len(names)} report types offered, reach ones: {sorted(n for n in names if 'reach' in n) or 'none'}")
    for t in JOB_TYPES:
        try:
            if t not in have and t not in names: continue
            j = have.get(t) or _call("POST", REPORTING + "jobs", token, json={"reportTypeId": t, "name": f"{t} {ch}"})
            out[t] = {"id": j["id"], "created": j.get("createTime", "")}
            print(f"[{ch}] reach job {t}: {j['id']} ({'existing' if t in have else 'created now'})")
        except ApiError as e: print(f"[{ch}] reach job {t} refused: {e}")
    if out:
        p = Path(state or STATE) / "reach_jobs.json"
        jobs = json.loads(p.read_text()) if p.exists() else {}
        jobs[ch] = out; _save("reach_jobs.json", jobs, state)
    return out


def _pages(path, token, field, **params):
    items, page = [], None
    for _ in range(20):
        r = _call("GET", REPORTING + path, token, params={**params, **({"pageToken": page} if page else {})})
        items += r.get(field) or []; page = r.get("nextPageToken")
        if not page: break
    return items


def parse_csv(text):
    """Rows of a reach CSV: {date, video, imp, clicks, src}. A header-only (empty) report gives []."""
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        imp = int(float(r.get("video_thumbnail_impressions") or 0))
        d = (r.get("date") or "").replace("-", "")
        if not (imp and r.get("video_id") and len(d) == 8): continue
        out.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "video": r["video_id"], "imp": imp,
                    "clicks": weighted(imp, r.get("video_thumbnail_impressions_ctr")), "src": str(r.get("traffic_source_type") or "")})
    return out


def download(ch, jobs, token, data, skip=()):
    """Fetch reports not downloaded yet, oldest first (a later report for the same day replaces it). skip: Shorts ids
    left out of the per-source breakdown. Returns (new files, files listed)."""
    new = listed = 0
    done = data.setdefault("done", {})
    for t, job in jobs.items():
        reps = sorted(_pages(f"jobs/{job['id']}/reports", token, "reports"), key=lambda r: r.get("createTime", ""))
        listed += len(reps)
        key, first = "sources" if "combined" in t else "days", True
        for rep in [r for r in reps if r["id"] not in done][:MAX_DOWNLOADS]:
            day = rep.get("startTime", "")[:10]
            r = requests.get(rep["downloadUrl"], headers={"Authorization": f"Bearer {token}"}, timeout=120)
            if r.status_code != 200: raise ApiError(r.status_code, r.text[:200], "youtubereporting.googleapis.com")
            rows = parse_csv(r.text)
            if first: print(f"[{ch}] first new {t} report {day}: {len(rows)} rows; {r.text.splitlines()[:2]}"); first = False
            for per in data.setdefault(key, {}).values(): per.pop(day, None)
            for x in rows:
                if key == "days":
                    a = data["days"].setdefault(x["video"], {}).setdefault(x["date"], [0, 0])
                elif x["video"] in skip: continue
                else: a = data["sources"].setdefault(x["video"], {}).setdefault(x["date"], {}).setdefault(x["src"], [0, 0])
                a[0] += x["imp"]; a[1] = round(a[1] + x["clicks"], 4)
            if key == "days": data["covered"] = sorted({*data.get("covered", []), day})
            done[rep["id"]] = day; new += 1
    return new, listed


# ---------------------------------------------------------------- one call per channel and report run
def update(ch, token, long_vids, short_ids=(), today=None, state=None):
    """Refresh state/reach_<ch>.json and return it. Never raises."""
    today = today or dt.date.today()
    data = load(ch, state)
    if not token:
        print(f"[{ch}] reach: no OAuth token, impressions not measured")
        data["status"] = {"analytics": "no token", "reporting": "no token"}
        return data
    status, live = {}, [v for v in long_vids if v.get("id") and v.get("published") and not v.get("dead")]
    rows = {}
    try:
        rows = analytics(live, token, today)
        status["analytics"] = f"ok, {len(rows)} of {len(live)} long-forms have impressions"
    except Exception as e: status["analytics"] = f"refused, {e}" if isinstance(e, ApiError) else f"failed, {type(e).__name__}"
    print(f"[{ch}] reach via Analytics API: {status['analytics']}")
    if rows:
        start = min(dt.date.fromisoformat(v["published"][:10]) for v in live)
        end = today - dt.timedelta(days=LAG_DAYS)
        data["days"] = {**data.get("days", {}), **rows}
        data["covered"] = sorted({*data.get("covered", []), *((start + dt.timedelta(days=i)).isoformat() for i in range((end - start).days + 1))})
        data["source"] = "YouTube Analytics API"
    else:
        try:
            jobs = ensure_jobs(ch, token, state)
            if not jobs: status["reporting"] = "no reach report type offered to this channel"
            else:
                n, listed = download(ch, jobs, token, data, set(short_ids))
                status["reporting"] = f"ok, {len(jobs)} jobs, {listed} reports ready, {n} new downloaded"
                if data.get("covered"): data["source"] = "YouTube Reporting API"
        except Exception as e:
            status["reporting"] = f"refused, {e}" if isinstance(e, ApiError) else f"failed, {type(e).__name__}: {str(e)[:120]}"
            if getattr(e, "link", ""): print(f"JACOB: click Enable on this page once ({ch} channel): {e.link}")
        print(f"[{ch}] reach via Reporting API: {status['reporting']}")
    cut = (today - dt.timedelta(days=KEEP_DONE_D)).isoformat()
    if data.get("done"): data["done"] = {k: d for k, d in data["done"].items() if d >= cut}
    data["status"], data["updated"] = status, today.isoformat()
    try: _save(f"reach_{ch}.json", data, state)
    except OSError as e: print(f"[{ch}] reach state not saved: {e}")
    return data


# ---------------------------------------------------------------- reading it back
def totals(data, vid, published=None, days=None):
    """{"impressions", "ctr" (0-1), "complete"} for a video, or None without impressions data. days=7: only the first 7 days.
    Reports leave out videos with 0 impressions, so no rows on fully covered days = 0 impressions, as long as the same days
    do have rows for some other video (otherwise the reports themselves are empty and it stays unknown).
    complete = every day of that span is covered (with days=None: every day since publishing up to the newest covered one)."""
    per = (data or {}).get("days", {}).get(vid) or {}
    covered = set((data or {}).get("covered", []))
    pub = dt.date.fromisoformat(str(published)[:10]) if published else None
    end = pub + dt.timedelta(days=days) if pub and days else None
    per = {d: x for d, x in per.items() if not end or d <= end.isoformat()}
    imp = sum(x[0] for x in per.values())
    last = end or (dt.date.fromisoformat(max(covered)) if covered else None)
    complete = bool(pub and last and last >= pub and all((pub + dt.timedelta(days=i)).isoformat() in covered for i in range((last - pub).days + 1)))
    if not imp:
        others = complete and any(pub.isoformat() <= d <= last.isoformat() and x[0] for p in data.get("days", {}).values() for d, x in p.items())
        return {"impressions": 0, "ctr": 0.0, "complete": True} if others else None
    return {"impressions": imp, "ctr": sum(x[1] for x in per.values()) / imp / ctr_scale(data), "complete": complete}


def verdict(imp, ctr):
    if imp < MIN_IMPRESSIONS: return "not shown"
    return "shown but not clicked" if ctr < MIN_CTR else "clicked"


def sentences(v, data, now):
    """One plain sentence per reached checkpoint (day 7, day 28) for a long-form record. No verdict without impressions data."""
    newest = max((data or {}).get("covered") or [""])
    age, out = (now - dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).days, []
    for n in CHECKPOINTS:
        if age < n: continue
        t = totals(data, v["id"], v["published"], n)
        end = (dt.date.fromisoformat(v["published"][:10]) + dt.timedelta(days=n)).isoformat()
        if newest and newest < end: out.append(f"day {n}: impressions only run to {newest} so far, so no verdict yet.")
        elif t is None: out.append(f"day {n}: no impressions data, so no verdict.")
        elif not t["complete"]: out.append(f"day {n}: impressions data is incomplete for these days, so no verdict.")
        else: out.append(f"day {n}: {verdict(t['impressions'], t['ctr'])} ({t['impressions']:,} impressions, {pct(t['ctr'])} clicked).")
    return out


def retitle_ok(v, data, now):
    """Title swap allowed? Under 200 impressions the title was never tested; unknown impressions: only at 28+ days."""
    t = totals(data, v["id"], v["published"])
    if t and (t["complete"] or t["impressions"] >= MIN_IMPRESSIONS): return t["impressions"] >= MIN_IMPRESSIONS
    return (now - dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).days >= 28
