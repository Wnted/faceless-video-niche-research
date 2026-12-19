"""Daily channel report: YouTube stats for every video we uploaded -> state/report.md.

Per channel env (set by .github/workflows/report.yml):
  <CH>_CLIENT_ID, <CH>_CLIENT_SECRET, optional <CH>_REFRESH_TOKEN   (CH = QUIZ, FACTS, MOTIVATION, FACTS_ES, FACTS_FR, QUIZ_ES, FACTS_JA, FACTS_PSYCH, QUIZ_PT)
  The refresh token falls back to state/yt_<channel>.enc (yt_auth.py). If OAuth is missing or fails,
  YT_API_KEY is used instead (public stats). A channel with neither, or no videos, is skipped.
Cost: videos.list part=statistics,snippet, 50 ids per call = 1 quota unit per call.
Writes state/report.md and state/report_history.json ({date: {channel: {video_id: views}}}; long-form watch minutes
under "_watch_<ch>_long": {video_id: minutes}, which learn.py uses as the long-form reward).
"""
import datetime as dt, json, os, sys
from pathlib import Path
import requests

sys.path.insert(0, str(Path(__file__).parent))
import yt_auth, watchtime

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
CHANNELS = ["quiz", "facts", "motivation", "facts_es", "facts_fr", "facts_de", "motivation_es", "quiz_es", "facts_ja", "motivation_pt", "facts_psych", "quiz_pt", "quiz_long", "facts_long"]
HIST = STATE / "report_history.json"
API = "https://www.googleapis.com/youtube/v3/videos"
KEEP_DAYS = 90


def vids_path(ch):
    return STATE / ("videos.json" if ch == "quiz" else f"videos_{ch}.json")


def access_token(ch):
    """OAuth access token for the channel, or None. Long-form (<ch>_long) uses its channel's token."""
    ch = ch[:-5] if ch.endswith("_long") else ch
    e = ch.upper()
    cid, sec = os.environ.get(f"{e}_CLIENT_ID"), os.environ.get(f"{e}_CLIENT_SECRET")
    if not (cid and sec): return None
    rt = None
    try: rt = yt_auth.load(ch, sec)  # newer .enc first: it may have more scopes (yt-analytics.readonly)
    except Exception as ex: print(f"[{ch}] token file unreadable with this secret: {type(ex).__name__}")
    rt = rt or os.environ.get(f"{e}_REFRESH_TOKEN")
    if not rt: return None
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data=dict(
        client_id=cid, client_secret=sec, refresh_token=rt, grant_type="refresh_token")).json()
    if "access_token" not in r: print(f"[{ch}] token refresh failed: {r.get('error')}"); return None
    return r["access_token"]


def fetch(ids, token, key):
    """{id: {title, views, likes, comments}}. Tries OAuth first, then the API key."""
    out = {}
    for i in range(0, len(ids), 50):
        q = {"part": "statistics,snippet", "id": ",".join(ids[i:i + 50]), "maxResults": 50}
        r = None
        if token:
            r = requests.get(API, params=q, headers={"Authorization": f"Bearer {token}"}, timeout=30).json()
            if "error" in r:
                print("oauth videos.list failed, using API key:", r["error"].get("message", "")[:120]); r = None
            else: out["_via"] = "oauth"
        if r is None and key:
            r = requests.get(API, params={**q, "key": key}, timeout=30).json()
            if "error" in r: print("api key videos.list failed:", r["error"].get("message", "")[:120]); r = None
            else: out.setdefault("_via", "api key")
        if r is None: return None
        for it in r.get("items", []):
            s = it.get("statistics", {})
            out[it["id"]] = {"title": it["snippet"]["title"], "views": int(s.get("viewCount", 0)),
                             "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0))}
    return out


def views_7d(ch, now_views, hist, today):
    """Views gained since the snapshot closest to 7 days ago (or the oldest one). Returns (gain, since_date)."""
    old = sorted(d for d in hist if d < today and ch in hist[d])
    if not old: return None, None
    target = (dt.date.fromisoformat(today) - dt.timedelta(days=7)).isoformat()
    base = max([d for d in old if d <= target], default=old[0])
    prev = hist[base][ch]
    return sum(v - prev.get(i, 0) for i, v in now_views.items()), base


def script_pattern(ch, sid):
    """Writer pattern of a facts script (fix_chain / hidden_story / why_question ...), '-' if unknown. Fails soft."""
    if not sid: return "-"
    for sub in ("done", "queue", "parked"):
        try:
            return json.loads((ROOT / "scripts" / ch / sub / f"{sid}.json").read_text()).get("pattern") or "-"
        except Exception:
            continue
    return "-"


def arm_label(arms):
    return ", ".join(f"{k}={v}" for k, v in arms.items() if k != "voice")


def diversity_line(vids):
    """Inauthentic-content guard: distinct title patterns / hook layouts / looks among the last 30 uploads."""
    fps = [v["fp"] for v in vids[-30:] if v.get("fp")]
    if not fps: return "- Variety (last 30): no fingerprints recorded yet"
    d = lambda f: len({x.get(f) for x in fps if x.get(f) is not None})
    return (f"- Variety (last {len(fps)} with fingerprint): {d('title_pattern')} title patterns, "
            f"{d('hook_layout')} hook layouts, {d('caption_look')} looks, {d('voice')} voices")


def channel_section(ch, vids, stats, hist, today, watch=None):
    watch = watch or {}
    rows = [{**v, **stats[v["id"]], **watch.get(v["id"], {})} for v in vids if v["id"] in stats]
    missing = len(vids) - len(rows)
    total = sum(r["views"] for r in rows)
    gain, since = views_7d(ch, {r["id"]: r["views"] for r in rows}, hist, today)
    L = [f"## {ch}", "",
         f"- Videos: {len(rows)}" + (f" ({missing} not found: deleted or private)" if missing else ""),
         f"- Total views: {total:,} · likes {sum(r['likes'] for r in rows):,} · comments {sum(r['comments'] for r in rows):,}",
         f"- Avg views per video: {total / len(rows):,.0f}" if rows else "- Avg views per video: 0",
         f"- Views last 7 days: {gain:,} (since snapshot {since})" if gain is not None else "- Views last 7 days: n/a (first snapshot today)",
         diversity_line(vids)]
    if watch:
        mins = sum(r.get("minutes", 0) for r in rows)
        L.append(f"- Watch time: {mins / 60:,.1f} h across these videos (YouTube Analytics, ~2 days behind)")
    L.append("")
    if not rows: return L
    rows.sort(key=lambda r: r["views"], reverse=True)
    def table(title, rs):
        out = [f"**{title}**", "", "| Views | Likes | Title | Arms |", "|---:|---:|---|---|"]
        for r in rs:
            out.append(f"| {r['views']:,} | {r['likes']} | [{r['title'].replace('|', '/')[:70]}](https://youtube.com/shorts/{r['id']}) | {arm_label(r.get('arms', {}))} |")
        return out + [""]
    L += table("Best 5", rows[:5])
    if len(rows) > 5: L += table("Worst 5", rows[::-1][:5])
    # per-arm averages (only videos older than 48 h, young ones would drag averages down)
    now = dt.datetime.now(dt.timezone.utc)
    ripe = [r for r in rows if (now - dt.datetime.fromisoformat(r["published"])).total_seconds() > 48 * 3600]
    acc = {}
    for r in ripe:
        for dim, opt in r.get("arms", {}).items():
            acc.setdefault(dim, {}).setdefault(str(opt), []).append((r["views"], r.get("minutes")))
        if r.get("script") and not ch.startswith("quiz"):  # writer pattern (fix_chain 45-90 s vs 35 s hidden_story ...)
            acc.setdefault("pattern", {}).setdefault(script_pattern(ch, r["script"]), []).append((r["views"], r.get("minutes")))
    L.append(f"**Per arm (avg views, videos older than 48 h: {len(ripe)})**")
    L.append("")
    if not acc: return L + ["_No video older than 48 h yet._", ""]
    L += ["| Dimension | Option | Videos | Avg views | Avg watch min |", "|---|---|---:|---:|---:|"]
    for dim in sorted(acc):
        for opt, vs in sorted(acc[dim].items(), key=lambda kv: -sum(v for v, _ in kv[1]) / len(kv[1])):
            m = [x for _, x in vs if x is not None]
            L.append(f"| {dim} | {opt.replace('|', '/')[:50]} | {len(vs)} | {sum(v for v, _ in vs) / len(vs):,.0f} | "
                     f"{f'{sum(m) / len(m):,.0f}' if m else '-'} |")
    L.append("")
    if ch == "quiz_long":
        try: L += watchtime.format_verdict(rows)
        except Exception as e: print("format verdict skipped:", str(e)[:150])
    return L


def hits_section():
    """Hits, flops, baseline per channel from state/hits.json (written by learn.py via hits.py)."""
    p = STATE / "hits.json"
    h = json.loads(p.read_text()) if p.exists() else {}
    if not h: return []
    L = ["## Hit streak", "", "Hit = a Short with at least 3x its channel's median views (last 20 ripe). After a hit, the next 5 Shorts follow its format.", ""]
    for ch, d in h.items():
        L.append(f"- **{ch}**: baseline {d.get('baseline', 0):,.0f} views, {d.get('ripe', 0)} ripe, {len(d.get('hits', []))} hits, {len(d.get('flops', []))} flops" + (" (needs 8 ripe Shorts before judging)" if not d.get("judged") else ""))
        for x in d.get("hits", [])[-5:]: L.append(f"  - HIT {x['x']}x ({x['views']:,}): {x.get('title', x['id'])}")
        for x in d.get("flops", [])[-3:]: L.append(f"  - flop {x['x']}x ({x['views']:,}): {x.get('title', x['id'])}")
        if d.get("idea_switch"): L.append(f"  - IDEA SWITCH: {d['ripe']} ripe Shorts and zero hits. Change the idea, not the posting time.")
    return L + [""]


def main():
    key = os.environ.get("YT_API_KEY")
    hist = json.loads(HIST.read_text()) if HIST.exists() else {}
    today = dt.date.today().isoformat()
    out = [f"# Channel report {today}", "",
           "Views from the YouTube Data API for every video in state/videos*.json. Written daily by report.yml.", ""]
    summary = ["| Channel | Videos | Total views | Views 7 d |", "|---|---:|---:|---:|"]
    sections, snap, ypp = [], {}, []
    for ch in CHANNELS:
        vids = json.loads(vids_path(ch).read_text()) if vids_path(ch).exists() else []
        if not vids: print(f"[{ch}] no videos recorded - skipped"); continue
        token = access_token(ch)
        if not token and not key: print(f"[{ch}] not connected (no token, no YT_API_KEY) - skipped"); continue
        stats = fetch([v["id"] for v in vids], token, key)
        if stats is None: print(f"[{ch}] stats unavailable - skipped"); continue
        via = stats.pop("_via", "?")
        snap[ch] = {i: s["views"] for i, s in stats.items()}
        watch = {}
        if ch.endswith("_long") and token:  # watch time is the long-form goal; fails soft to {} without the scope
            watch = watchtime.per_video([v["id"] for v in vids], token)
            if watch: snap["_watch_" + ch] = {i: round(w["minutes"], 1) for i, w in watch.items()}  # learn.py reward
        if ch in ("quiz", "facts") and token:
            hrs = watchtime.longform_hours(token)
            if hrs is not None: ypp.append(f"- **{ch}**: {hrs:,.1f} of {watchtime.YPP_HOURS:,} long-form watch hours (last 365 days, {hrs / watchtime.YPP_HOURS:.1%})")
        sec = channel_section(ch, vids, stats, hist, today, watch)
        sections += sec
        gain, _ = views_7d(ch, snap[ch], hist, today)
        summary.append(f"| {ch} | {len(stats)} | {sum(snap[ch].values()):,} | {'n/a' if gain is None else f'{gain:,}'} |")
        print(f"[{ch}] {len(stats)} videos, {sum(snap[ch].values())} views (via {via})")
    ypp = ["## YPP watch hours", ""] + ypp + [""] if ypp else []
    out += summary + [""] + ypp + hits_section() + sections if snap else ["_No connected channel with videos yet._"]
    try:
        import health; out += health.section()
    except Exception as e: print("health section skipped:", str(e)[:150])
    hist[today] = snap
    cutoff = (dt.date.today() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    hist = {d: v for d, v in sorted(hist.items()) if d >= cutoff}
    (STATE / "report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    HIST.write_text(json.dumps(hist, indent=1))
    print("\n".join(out))


if __name__ == "__main__":
    main()
