"""Watch time from the YouTube Analytics API (the YPP goal: 8,000 long-form watch hours in 12 months).

Needs the yt-analytics.readonly scope (yt_auth.SCOPES since 2026-12-19; older tokens lack it) and the
"YouTube Analytics API" enabled in the token's Google Cloud project. Every call fails soft: returns {} / None.
Analytics data lags ~2-3 days. Cost: Analytics API has its own quota, not the 10k Data API units.
"""
import datetime as dt
import requests

API = "https://youtubeanalytics.googleapis.com/v2/reports"
YPP_HOURS = 8000
VERDICT_N, VERDICT_AGE_D = 4, 7  # compilation vs native: judge once 4 of each are 7+ days old


def _get(token, **params):
    r = requests.get(API, params={"ids": "channel==MINE", **params},
                     headers={"Authorization": f"Bearer {token}"}, timeout=30).json()
    if "error" in r:
        raise RuntimeError(r["error"].get("message", "")[:150])
    return r


def per_video(ids, token, start="2026-01-01"):
    """{video_id: {"minutes": estimatedMinutesWatched, "avg_s": averageViewDuration, "avg_pct": averageViewPercentage,
    "subs": subscribersGained}} (subs: YPP needs 1,000; shows which format turns viewers into subscribers)."""
    if not (ids and token): return {}
    out, end = {}, dt.date.today().isoformat()
    try:
        for i in range(0, len(ids), 200):
            r = _get(token, startDate=start, endDate=end, dimensions="video", filters="video==" + ",".join(ids[i:i + 200]),
                     metrics="estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained", maxResults=200)
            for row in r.get("rows", []):
                vid, mins, avg_s, pct = row[:4]
                out[vid] = {"minutes": float(mins), "avg_s": float(avg_s), "avg_pct": float(pct)}
                if len(row) > 4: out[vid]["subs"] = int(row[4] or 0)
    except Exception as e:
        print("watch time per video unavailable (needs yt-analytics.readonly, re-run youtube-auth):", str(e)[:150])
        return {}
    return out


def engaged(ids, token, start="2026-01-01"):
    """{video_id: {"engaged": engagedViews, "views": views, "share": engaged/views}}. Since 2025 a Shorts view counts every
    start or replay; engagedViews keeps the older count without quick swipes, so 1 - share is roughly the swipe-away.
    Its own call: when it is refused, per_video and the old columns are untouched."""
    if not (ids and token): return {}
    out, end = {}, dt.date.today().isoformat()
    try:
        for i in range(0, len(ids), 200):
            r = _get(token, startDate=start, endDate=end, dimensions="video", filters="video==" + ",".join(ids[i:i + 200]),
                     metrics="engagedViews,views", maxResults=200)
            for vid, eng, views in (row[:3] for row in r.get("rows", [])):
                if views: out[vid] = {"engaged": int(eng or 0), "views": int(views), "share": round(int(eng or 0) / int(views), 3)}
    except Exception as e:
        print("engagedViews unavailable:", str(e)[:200])
        return {}
    print(f"engagedViews: {len(out)} of {len(ids)} videos")
    return out


def longform_hours(token, days=365):
    """Long-form (non-Shorts) watch hours in the last `days` days (365 = the YPP counter). None if unavailable."""
    if not token: return None
    end = dt.date.today(); start = end - dt.timedelta(days=days)
    try:
        r = _get(token, startDate=start.isoformat(), endDate=end.isoformat(),
                 dimensions="creatorContentType", metrics="estimatedMinutesWatched")
        mins = sum(float(m) for t, m in r.get("rows", []) if str(t).upper() not in ("SHORTS", "STORY"))
        return round(mins / 60, 1)
    except Exception as e:
        print("long-form watch hours unavailable:", str(e)[:150])
        return None


def subscribers(token=None, key=None, video_id=None):
    """Channel subscriberCount via channels.list (OAuth mine=true, else API key via a video's channelId). None if unknown."""
    data = "https://www.googleapis.com/youtube/v3/"
    try:
        if token:
            r = requests.get(data + "channels", params={"part": "statistics", "mine": "true"},
                             headers={"Authorization": f"Bearer {token}"}, timeout=30).json()
            for it in r.get("items", []):
                s = it.get("statistics", {})
                if not s.get("hiddenSubscriberCount"): return int(s.get("subscriberCount", 0))
        if key and video_id:
            r = requests.get(data + "videos", params={"part": "snippet", "id": video_id, "key": key}, timeout=30).json()
            cid = next((it["snippet"]["channelId"] for it in r.get("items", [])), None)
            if cid:
                r = requests.get(data + "channels", params={"part": "statistics", "id": cid, "key": key}, timeout=30).json()
                for it in r.get("items", []):
                    s = it.get("statistics", {})
                    if not s.get("hiddenSubscriberCount"): return int(s.get("subscriberCount", 0))
    except Exception as e:
        print("subscriber count unavailable:", type(e).__name__)  # never echo the URL (it holds the key)
    return None


def format_verdict(rows, now=None):
    """Compilation (format=longform, recut Shorts) vs native (format=longform_native) on quiz_long.
    rows: dicts with published, arms, views and optional minutes. Returns markdown lines."""
    now = now or dt.datetime.now(dt.timezone.utc)
    old = [r for r in rows if (now - dt.datetime.fromisoformat(r["published"])).days >= VERDICT_AGE_D]
    g = {k: [r for r in old if r.get("arms", {}).get("format") == k] for k in ("longform", "longform_native")}
    def stat(rs):
        if not rs: return "0 videos"
        v = sum(r.get("views", 0) for r in rs) / len(rs)
        m = [r["minutes"] for r in rs if r.get("minutes") is not None]
        return f"{len(rs)} videos, avg {v:,.0f} views" + (f", avg {sum(m) / len(m):,.0f} watch min" if m else "")
    L = ["**Compilation vs native (7+ days old)**", "",
         f"- compilation (longform.yml, recut Shorts): {stat(g['longform'])}",
         f"- native (longform-quiz.yml): {stat(g['longform_native'])}"]
    a, b = g["longform"], g["longform_native"]
    if len(a) < VERDICT_N or len(b) < VERDICT_N:
        return L + [f"- Verdict: waiting ({VERDICT_N} of each needed)", ""]
    use_min = all(r.get("minutes") is not None for r in a + b)  # watch time when known for all, else views
    unit, key = ("watch min", "minutes") if use_min else ("views", "views")
    sa, sb = (sum(r.get(key) or 0 for r in rs) / len(rs) for rs in (a, b))
    win = "NATIVE" if sb >= sa else "COMPILATION"
    act = " -> pause longform.yml (recut Shorts risk the reused-content demonetization)" if win == "NATIVE" else " -> keep both"
    return L + [f"- Verdict ({unit}): {win} wins{act}", ""]


# ---------------------------------------------------------------- where long-form views come from (report.py "_src_<ch>_long")
SRC_DETAIL = ("YT_SEARCH", "RELATED_VIDEO", "YT_CHANNEL", "EXT_URL", "SHORTS", "SHORTS_CONTENT_LINKS")  # types worth a detail query
SHORTS_TYPES = ("SHORTS", "SHORTS_CONTENT_LINKS")  # Shorts feed + links from a Short (related video) -> long-form
SRC_MAX_VIDEOS, SRC_DAYS = 10, 28


def sources(ids, token, start=None):
    """Traffic sources for up to 10 long-form videos (last 28 d unless `start`). Returns {} without a token or on any
    error of the per-video query (403 = token lacks yt-analytics.readonly). Shape:
      {"start", "end", "channel": {type: {"views", "minutes"}}, "channel_level": bool (False = summed per-video rows),
       "videos": {id: {type: {"views", "minutes"}}}, "detail": {id: {type: [[detail, views], ...]}}}
    Detail = search term (YT_SEARCH), video id (RELATED_VIDEO / SHORTS / SHORTS_CONTENT_LINKS / YT_CHANNEL) or site (EXT_URL)."""
    ids = [i for i in (ids or []) if i][-SRC_MAX_VIDEOS:]
    if not (ids and token): return {}
    end = dt.date.today(); start = start or (end - dt.timedelta(days=SRC_DAYS)).isoformat()
    span = {"startDate": start, "endDate": end.isoformat()}
    out = {"start": start, "end": end.isoformat(), "channel": {}, "channel_level": False, "videos": {}, "detail": {}}
    try:
        for vid in ids:
            r = _get(token, **span, dimensions="insightTrafficSourceType", filters=f"video=={vid}",
                     metrics="views,estimatedMinutesWatched")
            mix = {str(t): {"views": int(v or 0), "minutes": round(float(m or 0), 1)} for t, v, m in (row[:3] for row in r.get("rows", []))}
            if mix: out["videos"][vid] = mix
    except Exception as e:
        print("long-form traffic sources unavailable (needs yt-analytics.readonly, re-run youtube-auth):", str(e)[:150])
        return {}
    for vid, mix in out["videos"].items():  # second query: what's behind the top source types
        for t in sorted((t for t in SRC_DETAIL if mix.get(t, {}).get("views", 0) > 0), key=lambda t: -mix[t]["views"]):
            try:
                r = _get(token, **span, dimensions="insightTrafficSourceDetail", filters=f"video=={vid};insightTrafficSourceType=={t}",
                         metrics="views", sort="-views", maxResults=10)
                rows = [[str(d), int(v or 0)] for d, v in (row[:2] for row in r.get("rows", []))]
                if rows: out["detail"].setdefault(vid, {})[t] = rows
            except Exception as e: print(f"traffic detail {t} for {vid} skipped:", str(e)[:120])
    try:  # channel-level mix of all long-form (not only the 10 above); rejected -> sum the per-video rows
        # creatorContentType values are SHORTS / VIDEO_ON_DEMAND / LIVE_STREAM / STORY (no LONG_FORM; see test_watchtime)
        r = _get(token, **span, dimensions="insightTrafficSourceType", filters="creatorContentType==VIDEO_ON_DEMAND",
                 metrics="views,estimatedMinutesWatched")
        ch = {str(t): {"views": int(v or 0), "minutes": round(float(m or 0), 1)} for t, v, m in (row[:3] for row in r.get("rows", []))}
        if ch: out["channel"], out["channel_level"] = ch, True
    except Exception as e: print("channel-level long-form traffic rejected, summing per-video rows:", str(e)[:120])
    if not out["channel_level"]:
        for mix in out["videos"].values():
            for t, x in mix.items():
                a = out["channel"].setdefault(t, {"views": 0, "minutes": 0.0})
                a["views"] += x["views"]; a["minutes"] = round(a["minutes"] + x["minutes"], 1)
    return out
