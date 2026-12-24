"""Daily channel report: YouTube stats for every video we uploaded -> state/report.md.

Per channel env (set by .github/workflows/report.yml):
  <CH>_CLIENT_ID, <CH>_CLIENT_SECRET, optional <CH>_REFRESH_TOKEN   (CH = QUIZ, FACTS, MOTIVATION, FACTS_ES, FACTS_FR, QUIZ_ES, FACTS_JA, FACTS_PSYCH, QUIZ_PT)
  The refresh token falls back to state/yt_<channel>.enc (yt_auth.py). If OAuth is missing or fails,
  YT_API_KEY is used instead (public stats). A channel with neither, or no videos, is skipped.
Cost: videos.list part=statistics,snippet,status,contentDetails, 50 ids per call = 1 quota unit per call.
Writes state/report.md and state/report_history.json ({date: {channel: {video_id: views}}}; long-form watch minutes
under "_watch_<ch>_long": {video_id: minutes}, which learn.py uses as the long-form reward; retention per video under
"_ret_<ch>": {video_id: {"avg_s", "avg_pct"}}, which learn.py copies onto state/videos*.json records, not into the reward;
engaged share per video under "_eng_<ch>" (watchtime.engaged); impressions live in state/reach_<ch>.json (reach.py);
long-form traffic sources under "_src_<ch>_long" (watchtime.sources), which learn.py copies onto the records as "src").
"""
import datetime as dt, json, os, re, sys
from pathlib import Path
import requests

sys.path.insert(0, str(Path(__file__).parent))
import yt_auth, watchtime, reach

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
CHANNELS = ["quiz", "facts", "motivation", "facts_es", "facts_fr", "facts_de", "motivation_es", "quiz_es", "facts_ja", "motivation_pt", "facts_psych", "quiz_pt", "quiz_long", "facts_long"]
HIST = STATE / "report_history.json"
API = "https://www.googleapis.com/youtube/v3/videos"
KEEP_DAYS = 90
ARM_MIN_N = 8  # per-arm averages of fewer videos are noise: hidden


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
    """{id: {title, views, likes, comments, upload, reason}}. Tries OAuth first, then the API key."""
    out = {}
    for i in range(0, len(ids), 50):
        q = {"part": "statistics,snippet,status,contentDetails", "id": ",".join(ids[i:i + 50]), "maxResults": 50}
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
            s, st = it.get("statistics", {}), it.get("status", {})
            out[it["id"]] = {"title": it["snippet"]["title"], "views": int(s.get("viewCount", 0)),
                             "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0)),
                             "upload": st.get("uploadStatus"), "reason": st.get("rejectionReason") or st.get("failureReason")}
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


def retention_snap(watch):
    """{id: {"avg_s", "avg_pct"}} from watchtime.per_video rows (report_history "_ret_<ch>"); rows without them are skipped."""
    out = {}
    for i, w in (watch or {}).items():
        try: out[i] = {"avg_s": round(float(w["avg_s"]), 1), "avg_pct": round(float(w["avg_pct"]), 1)}
        except (KeyError, TypeError, ValueError): pass
    return out


def video_url(ch, v):
    """Long-form (records from *_long files, or format longform*) -> watch?v=; Shorts keep /shorts/."""
    fmt = str(((v or {}).get("arms") or {}).get("format") or "")
    if str(ch or "").endswith("_long") or fmt.startswith("longform"): return f"https://youtube.com/watch?v={v['id']}"
    return f"https://youtube.com/shorts/{v['id']}"


SRC_NAMES = {"YT_SEARCH": "YouTube search", "RELATED_VIDEO": "Suggested videos", "SHORTS": "Shorts feed", "EXT_URL": "External (site/Pinterest)",
             "YT_CHANNEL": "Channel pages", "SUBSCRIBER": "Subscribers/home", "BROWSE": "Browse features", "YT_OTHER_PAGE": "Other YouTube",
             "NO_LINK_OTHER": "Direct/unknown", "PLAYLIST": "Playlists", "END_SCREEN": "End screens", "NOTIFICATION": "Notifications",
             "SHORTS_CONTENT_LINKS": "Links in Shorts"}


def all_titles():
    """{video_id: title} from every state/videos*.json (Shorts + long-form)."""
    t = {}
    for p in sorted(STATE.glob("videos*.json")):
        for v in load_json(p, []):
            if isinstance(v, dict) and v.get("id") and v.get("title"): t[v["id"]] = v["title"]
    return t


def traffic_section(ch, src, titles=None):
    """'Long-form traffic (28 d)' from watchtime.sources (report_history "_src_<ch>"). [] when there is no data."""
    chan = (src or {}).get("channel") or {}
    if not chan: return []
    titles = titles or {}
    tot_v = sum(x.get("views", 0) for x in chan.values())
    L = ["**Long-form traffic (28 d)**" + ("" if src.get("channel_level") else " (summed over the last 10 long-forms)"), "",
         "| Source | Views | Watch min | Share |", "|---|---:|---:|---:|"]
    for t, x in sorted(chan.items(), key=lambda kv: -kv[1].get("views", 0)):
        L.append(f"| {SRC_NAMES.get(t, t)} | {x.get('views', 0):,} | {x.get('minutes', 0):,.0f} | {x.get('views', 0) / max(1, tot_v):.0%} |")
    L.append("")
    agg = lambda types: sorted(((d, n) for k in types for d, n in _sum_detail(src, k).items()), key=lambda kv: -kv[1])
    terms = agg(["YT_SEARCH"])
    L += ["**Top YouTube search terms**", ""] + ([f"- {d.replace('|', '/')[:80]}: {n:,} views" for d, n in terms[:10]] or ["- none yet"]) + [""]
    refs = agg(["RELATED_VIDEO", *watchtime.SHORTS_TYPES])
    L += ["**Videos that sent viewers**", ""]
    L += [f"- [{str(titles.get(d) or d).replace('|', '/')[:70]}](https://youtube.com/watch?v={d}): {n:,} views" for d, n in refs[:10]] or ["- none yet"]
    L += ["", f"Shorts -> long-form: {sum(chan.get(t, {}).get('views', 0) for t in watchtime.SHORTS_TYPES):,} views; external (site/Pinterest): {chan.get('EXT_URL', {}).get('views', 0):,} views", ""]
    return L


def _sum_detail(src, t):
    acc = {}
    for per in ((src or {}).get("detail") or {}).values():
        for d, n in per.get(t, []): acc[d] = acc.get(d, 0) + int(n or 0)
    return acc


def _avg(xs, fmt):
    xs = [x for x in xs if x is not None]
    return fmt.format(sum(xs) / len(xs)) if xs else "-"


def longform_section(rows, data, now=None):
    """Views, impressions, click rate, minutes, % watched and age per long-form + one sentence at day 7 / day 28.
    rows: records merged with stats and watch time. data: state/reach_<ch>.json ({} = impressions unknown, no verdicts)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    st = (data or {}).get("status") or {}
    L = ["**Long-form reach**", "",
         "| Views | Impressions | Click rate | Avg min | % watched | Age (d) | Title |", "|---:|---:|---:|---:|---:|---:|---|"]
    notes = []
    for r in sorted(rows, key=lambda r: str(r["published"]), reverse=True):
        t = reach.totals(data, r["id"], r["published"])
        age = (now - dt.datetime.fromisoformat(r["published"].replace("Z", "+00:00"))).days
        title = f"[{r['title'].replace('|', '/')[:70]}](https://youtube.com/watch?v={r['id']})"
        L.append(f"| {r['views']:,} | {'-' if not t else format(t['impressions'], ',') + ('' if t['complete'] else '+')} | {reach.pct(t['ctr']) if t and t['impressions'] else '-'} | "
                 f"{_avg([r['avg_s'] / 60 if r.get('avg_s') is not None else None], '{:.1f}')} | {_avg([r.get('avg_pct')], '{:.0f}%')} | {age} | {title} |")
        notes += [f"- {title}, {s}" for s in reach.sentences(r, data, now)]
    L += ["", f"Impressions source: {(data or {}).get('source') or 'none yet'}. A + means some days are missing; impressions run a few days behind views, so a day 7 verdict shows up around day 10.", ""]
    L += [f"- {k.capitalize()} API: {v}" for k, v in st.items()] + ([""] if st else [])
    if notes:
        L += notes + ["", f"\"Not shown\" = under {reach.MIN_IMPRESSIONS} impressions, \"shown but not clicked\" = under {reach.MIN_CTR:.0%} clicked. "
                      "These thresholds are our own guesses, not YouTube numbers.", ""]
    else: L += ["No long-form is 7 days old yet, so no verdicts.", ""]
    return L


def channel_section(ch, vids, stats, hist, today, watch=None, eng=None, reach_data=None):
    watch, eng, is_long = watch or {}, eng or {}, ch.endswith("_long")
    rows = [{**v, **stats[v["id"]], **watch.get(v["id"], {}),
             **({"eng": eng[v["id"]]["share"]} if v["id"] in eng else {})} for v in vids if v["id"] in stats]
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
        if any("subs" in r for r in rows):
            sv = [r for r in rows if "subs" in r]; sub = sum(r["subs"] for r in sv)
            L.append(f"- Subscribers gained from these videos: {sub:,} ({sub * 1000 / max(1, sum(r['views'] for r in sv)):.1f} per 1k views)")
    if eng: L.append(f"- Engaged share: {sum(x['engaged'] for x in eng.values()) / max(1, sum(x['views'] for x in eng.values())):.0%} of views "
                     f"({len(eng)} videos). The rest is roughly people who swiped away.")
    L.append("")
    if not rows: return L
    if is_long: L += longform_section(rows, reach_data)
    rows.sort(key=lambda r: r["views"], reverse=True)
    def table(title, rs):
        eh, es = ("", "") if is_long else (" Engaged |", "---:|")  # swipe-away is a Shorts question
        out = [f"**{title}**", "", f"| Views | Likes | Avg % viewed | Avg s |{eh} Title | Arms |", f"|---:|---:|---:|---:|{es}---|---|"]
        for r in rs:
            out.append(f"| {r['views']:,} | {r['likes']} | {_avg([r.get('avg_pct')], '{:.0f}%')} | {_avg([r.get('avg_s')], '{:.0f}')} | {'' if is_long else _avg([r.get('eng')], '{:.0%}') + ' | '}[{r['title'].replace('|', '/')[:70]}]({video_url(ch, r)}) | {arm_label(r.get('arms', {}))} |")
        return out + [""]
    L += table("Best 5", rows[:5])
    if len(rows) > 5: L += table("Worst 5", rows[::-1][:5])
    # per-arm averages (only videos older than 48 h, young ones would drag averages down)
    now = dt.datetime.now(dt.timezone.utc)
    ripe = [r for r in rows if (now - dt.datetime.fromisoformat(r["published"])).total_seconds() > 48 * 3600]
    acc = {}
    for r in ripe:
        for dim, opt in r.get("arms", {}).items():
            acc.setdefault(dim, {}).setdefault(str(opt), []).append((r["views"], r.get("minutes"), r.get("subs"), r.get("avg_pct"), r.get("avg_s"), r.get("eng")))
        if r.get("script") and not ch.startswith("quiz"):  # writer pattern (fix_chain 45-90 s vs 35 s hidden_story ...)
            acc.setdefault("pattern", {}).setdefault(script_pattern(ch, r["script"]), []).append((r["views"], r.get("minutes"), r.get("subs"), r.get("avg_pct"), r.get("avg_s"), r.get("eng")))
    L.append(f"**Per arm (avg views, videos older than 48 h: {len(ripe)})**")
    L.append("")
    if not acc: return L + ["_No video older than 48 h yet._", ""]
    hidden = sum(len(vs) < ARM_MIN_N for o in acc.values() for vs in o.values())
    acc = {d: keep for d, o in acc.items() if (keep := {k: vs for k, vs in o.items() if len(vs) >= ARM_MIN_N})}
    note = f"{hidden} rows with fewer than {ARM_MIN_N} videos hidden (too few to compare)."
    if acc:
        L += [f"| Dimension | Option | Videos | Avg views | Avg watch min | Subs per 1k views | Avg % viewed | Avg s |{'' if is_long else ' Engaged |'}",
              f"|---|---|---:|---:|---:|---:|---:|---:|{'' if is_long else '---:|'}"]
    for dim in sorted(acc):
        for opt, vs in sorted(acc[dim].items(), key=lambda kv: -sum(v[0] for v in kv[1]) / len(kv[1])):
            m = [x[1] for x in vs if x[1] is not None]
            sv = [(x[0], x[2]) for x in vs if x[2] is not None]
            spk = f"{sum(s for _, s in sv) * 1000 / max(1, sum(v for v, _ in sv)):.1f}" if sv else "-"
            L.append(f"| {dim} | {opt.replace('|', '/')[:50]} | {len(vs)} | {sum(v[0] for v in vs) / len(vs):,.0f} | "
                     f"{f'{sum(m) / len(m):,.0f}' if m else '-'} | {spk} | {_avg([x[3] for x in vs], '{:.0f}%')} | {_avg([x[4] for x in vs], '{:.0f}')} |{'' if is_long else ' ' + _avg([x[5] for x in vs], '{:.0%}') + ' |'}")
    L += ([""] if acc else []) + [note, ""]
    if ch == "quiz_long":
        try: L += watchtime.format_verdict(rows)
        except Exception as e: print("format verdict skipped:", str(e)[:150])
    return L


def hits_section():
    """Hits, flops, baseline per channel from state/hits.json (written by learn.py via hits.py)."""
    p = STATE / "hits.json"
    h = json.loads(p.read_text()) if p.exists() else {}
    if not h: return []
    n = lambda x: f"{x['views']:,}" + (f", {x['engaged']:,} engaged" if x.get("engaged") is not None else "")
    L = ["## Hit streak", "", "Hit = a Short with at least 3x its channel's median engaged views (last 20 ripe; plain views while under 8 Shorts have engaged data). x = times that median. After a hit, the next 5 Shorts follow its format.", ""]
    for ch, d in h.items():
        L.append(f"- **{ch}**: baseline {d.get('baseline', 0):,.0f} views" + (f" / {d['baseline_engaged']:,.0f} engaged" if "baseline_engaged" in d else "") + f", {d.get('ripe', 0)} ripe, {len(d.get('hits', []))} hits, {len(d.get('flops', []))} flops" + (" (needs 8 ripe Shorts before judging)" if not d.get("judged") else ""))
        for x in d.get("hits", [])[-5:]: L.append(f"  - HIT {x['x']}x ({n(x)}): {x.get('title', x['id'])}")
        for x in d.get("flops", [])[-3:]: L.append(f"  - flop {x['x']}x ({n(x)}): {x.get('title', x['id'])}")
        if d.get("idea_switch"): L.append(f"  - IDEA SWITCH: {d['ripe']} ripe Shorts and zero hits. Change the idea, not the posting time.")
    return L + [""]


# ---------------------------------------------------------------- YPP pace, long-form cadence, queue runway, duds
LAUNCH = dt.date(2027, 7, 11)          # launch day: AdSense can switch on from here
YPP_SUBS, OFF_TRACK_RATIO = 1000, 0.7
LIVE = ("quiz", "facts")
PLAN_WEEK = {"quiz": 2, "facts": 4}    # long-form uploads per week (quiz: native Wed+Sat; facts: explained Sun+Thu, sleep Tue+Fri).
# The recut-Shorts compilations (longform.yml, longform-facts.yml) are manual only since 2026-12-22, so they are not in the plan.
LONG_WF = {"longform-quiz.yml": "quiz", "longform.yml": "quiz", "longform-facts.yml": "facts",
           "longform-explained.yml": "facts", "longform-sleep.yml": "facts"}
FORMAT_WF = {"longform": "longform.yml", "longform_native": "longform-quiz.yml", "longform_explained": "longform-explained.yml",
             "longform_scene": "longform-explained.yml", "longform_sleep": "longform-sleep.yml"}
WF_DIR = ROOT / ".github" / "workflows"
SHORTS_PER_DAY = {"facts": 2}          # facts Shorts draw one script each from scripts/facts/queue
DUD_VIEWS, DUD_AGE_H, RUNWAY_LOW_D = 20, 12, 14


def load_json(p, default):
    try: return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception: return default


def pub_dt(v):
    try:
        t = dt.datetime.fromisoformat(str(v.get("published", "")).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except Exception: return None


def projected_date(remaining, per_day, today):
    """Date the remaining amount is reached at per_day, or None when the rate is zero/unknown."""
    if remaining <= 0: return today
    if not per_day or per_day <= 0: return None
    return today + dt.timedelta(days=int(-(-remaining // per_day)))


def subs_rate(hist, ch, today, subs_now):
    """Subscribers gained per day since the '_ypp_<ch>' snapshot closest to 28 days ago. (rate, days) or (None, 0)."""
    if subs_now is None: return None, 0
    t = dt.date.fromisoformat(today) if isinstance(today, str) else today
    old = sorted(d for d in hist if d < t.isoformat() and (hist[d].get("_ypp_" + ch) or {}).get("subs") is not None)
    if not old: return None, 0
    target = (t - dt.timedelta(days=28)).isoformat()
    base = max([d for d in old if d <= target], default=old[0])
    days = (t - dt.date.fromisoformat(base)).days
    return ((subs_now - hist[base]["_ypp_" + ch]["subs"]) / days, days) if days > 0 else (None, 0)


def ypp_pace(h365, h28, subs, today, long_vids=(), now=None):
    """Pure pace math. Returns dict: req_per_day, rate, projected (date|None), waiting, off_track, status."""
    now = now or dt.datetime.now(dt.timezone.utc)
    days_left = max(1, (LAUNCH - today).days)
    req = (watchtime.YPP_HOURS - (h365 or 0)) / days_left
    rate = None if h28 is None else h28 / 28
    aged = any((now - t).days >= 28 for t in (pub_dt(v) for v in long_vids) if t)
    waiting = not (h365 or 0) and not (h28 or 0) and not aged
    proj = projected_date(watchtime.YPP_HOURS - (h365 or 0), rate, today) if h365 is not None else None
    if h365 is None: status = "pace: no Analytics data yet"
    elif waiting: status = "pace: waiting for data"
    elif rate is None: status = "pace: no 28-day data yet"
    elif rate < OFF_TRACK_RATIO * req: status = "OFF TRACK"
    else: status = "on track"
    if h365 is None or waiting: ptxt = "no data yet"
    elif proj is None or proj > LAUNCH: ptxt = "not reached by launch" + (f" ({proj})" if proj else "")
    else: ptxt = proj.isoformat()
    return {"req_per_day": round(req, 2), "rate": rate, "projected": proj, "projected_txt": ptxt, "waiting": waiting,
            "off_track": status == "OFF TRACK", "status": status, "days_left": days_left}


def arm_watch_lines(long_vids, minutes):
    """Long-form watch hours by arm (format, lq_len, lf_len, compilation vs native) from per-video watch minutes."""
    rows = [(v.get("arms") or {}, minutes[v["id"]]) for v in long_vids if v.get("id") in minutes]
    if not rows: return ["- Watch hours by long-form arm: no per-video watch minutes yet"]
    L = ["- Watch hours by long-form arm:"]
    for dim in ("kind", "format", "lq_len", "lf_len", "lf_topic"):
        g = {}
        for arms, m in rows:
            opt = ("compilation" if arms.get("format") == "longform" else "native") if dim == "kind" else arms.get(dim)
            if opt is None: continue
            g.setdefault(str(opt), []).append(m)
        if g:
            L.append(f"  - {dim}: " + ", ".join(f"{o} {sum(ms) / 60:,.1f} h ({len(ms)} videos)"
                                                 for o, ms in sorted(g.items(), key=lambda kv: -sum(kv[1]))))
    return L


def latest_watch(hist, ch, today_watch=None):
    if today_watch: return {i: w["minutes"] for i, w in today_watch.items()}
    for d in sorted(hist, reverse=True):
        if hist[d].get("_watch_" + ch): return hist[d]["_watch_" + ch]
    return {}


def ypp_block(ch, data, hist, today, long_vids, minutes, now=None):
    """Markdown lines + header summary + history record for one live channel."""
    t = dt.date.fromisoformat(today)
    h365, h28, subs = data.get("h365"), data.get("h28"), data.get("subs")
    p = ypp_pace(h365, h28, subs, t, long_vids, now)
    sr, sdays = subs_rate(hist, ch, t, subs)
    subs_req = (YPP_SUBS - subs) / p["days_left"] if subs is not None else None
    if subs is None: stxt = "unknown (no API key / token)"
    else:
        sp = projected_date(YPP_SUBS - subs, sr, t)
        stxt = (f"{subs:,} of {YPP_SUBS:,}, needs {max(subs_req, 0):.1f}/day; "
                + (f"pace {sr:+.1f}/day over {sdays} d, projected " + (sp.isoformat() if sp and sp <= LAUNCH else "not reached by launch")
                   if sr is not None else "pace needs a second daily snapshot"))
    fmt = lambda x: "n/a" if x is None else f"{x:,.1f}"
    L = [f"**YPP pace** (1,000 subs + 8,000 long-form watch hours in 12 months; launch {LAUNCH}, {p['days_left']} days left)", "",
         f"- Subscribers: {stxt}",
         f"- Long-form watch hours: last 365 d {fmt(h365)} of {watchtime.YPP_HOURS:,} · last 28 d {fmt(h28)}"
         + (f" ({p['rate']:.2f} h/day)" if p["rate"] is not None else ""),
         f"- Required: {p['req_per_day']:.2f} h/day from today to reach 8,000 h by launch",
         f"- Projected YPP date at the 28-day rate: {p['projected_txt']}",
         f"- Status: {p['status']}" + (f" ({p['rate']:.2f} h/day, needs {p['req_per_day']:.2f} h/day)" if p["off_track"] else "")]
    L += arm_watch_lines(long_vids, minutes) + [""]
    if p["off_track"]: head = f"OFF TRACK: {ch} at {p['rate']:.2f} h/day, needs {p['req_per_day']:.2f} h/day"
    else: head = f"{ch}: {fmt(h365)} of 8,000 h, {'?' if subs is None else f'{subs:,}'} of 1,000 subs, {p['status'] if p['status'] != 'on track' else 'on track, projected ' + p['projected_txt']}"
    rec = {"subs": subs, "h365": h365, "h28": h28, "req_per_day": p["req_per_day"]}
    return L, head, rec


def workflow_crons(path):
    try: txt = Path(path).read_text(encoding="utf-8")
    except Exception: return []
    txt = "\n".join(l for l in txt.splitlines() if not l.lstrip().startswith("#"))
    return re.findall(r'cron:\s*"([^"]+)"', txt) + re.findall(r"cron:\s*'([^']+)'", txt)


def cron_fires(expr, start, end):
    import dashboard
    n, t = 0, start
    while n < 10000:
        t = dashboard.cron_next(expr, t)
        if t is None or t > end: break
        n += 1
    return n


def long_wf(v, ch):
    """Long-form workflow that made this upload (arms.format), or None."""
    fmt = (v.get("arms") or {}).get("format") or ""
    if fmt in FORMAT_WF: return FORMAT_WF[fmt]
    if ch == "facts" and fmt.startswith("longform_"): return "longform-facts.yml"
    return None


def gh_api(path):
    """GET https://api.github.com/repos/<repo>/<path> as JSON. Raises without a token. Stdlib only."""
    import urllib.request
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not tok: raise RuntimeError("no GH_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY", "Wnted/faceless-video-niche-research")
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/{path}",
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())


def last_real_run(runs):
    """'<conclusion> <date>' of the newest main-branch run that is not a push smoke run, or 'no runs'."""
    real = [r for r in runs if r.get("event") != "push" and r.get("head_branch", "main") == "main"]
    if not real: return "no runs"
    r = max(real, key=lambda r: str(r.get("created_at", "")))
    return f"{r.get('conclusion') or r.get('status') or '?'} {str(r.get('created_at', ''))[:10]}"


def gh_last_run(wf):
    """Newest real (non-push, main) run of a workflow, or '-' (no token / error)."""
    if not (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")): return "-"
    try: return last_real_run(gh_api(f"actions/workflows/{wf}/runs?branch=main&per_page=20").get("workflow_runs", []))
    except Exception as e: return f"- ({type(e).__name__})"


def gh_wf_created(wf):
    """When the workflow file was first registered on GitHub (created_at), or None (no token / error)."""
    try: return pub_dt({"published": gh_api(f"actions/workflows/{wf}").get("created_at")})
    except Exception: return None


def cadence_section(now=None, wf_dir=None, long_files=None, last_run=gh_last_run, created=gh_wf_created):
    """Scheduled vs uploaded per long-form workflow. A workflow younger than 7 days only counts crons since created_at
    (fail soft: no clamp when the API is unavailable); future-dated records never count."""
    now = now or dt.datetime.now(dt.timezone.utc)
    wf_dir = Path(wf_dir or WF_DIR)
    long_files = long_files or {c: vids_path(c + "_long") for c in LIVE}
    start = now - dt.timedelta(days=7)
    alls = {c: load_json(p, []) for c, p in long_files.items()}
    recent = {c: [v for v in vs if (t := pub_dt(v)) and start < t <= now] for c, vs in alls.items()}
    L = ["## Long-form cadence (last 7 days)", "", "| Workflow | Channel | Scheduled 7 d | Uploads 7 d | Last run | Last upload |",
         "|---|---|---:|---:|---|---|"]
    sched, attributed = {}, {c: 0 for c in recent}
    for wf, ch in LONG_WF.items():
        try: born = created(wf)
        except Exception: born = None
        ws = max(start, born) if born else start
        n_s = sum(cron_fires(c, ws, now) for c in workflow_crons(wf_dir / wf))
        n_u = sum(1 for v in recent.get(ch, []) if long_wf(v, ch) == wf)
        attributed[ch] = attributed.get(ch, 0) + n_u
        sched[ch] = sched.get(ch, 0) + n_s
        last_up = max((t for v in alls.get(ch, []) if long_wf(v, ch) == wf and (t := pub_dt(v)) and t <= now), default=None)
        L.append(f"| {wf} | {ch} | {n_s} | {n_u} | {last_run(wf)} | {f'{last_up:%Y-%m-%d}' if last_up else '-'} |")
    for ch, vs in recent.items():
        if len(vs) > attributed.get(ch, 0):
            L.append(f"| (unattributed) | {ch} | - | {len(vs) - attributed[ch]} | - | - |")
    L.append("")
    for ch in LIVE:
        up = len(recent.get(ch, []))
        flag = " SHORT" if up < PLAN_WEEK[ch] else ""
        L.append(f"- Plan {ch}: {PLAN_WEEK[ch]}/week · scheduled {sched.get(ch, 0)} · uploaded {up}{flag}")
    return L + [""]


def runway(scripts_dir=None, wf_dir=None):
    """[(label, count, days or None)] and the markdown line. Facts queue drains at SHORTS_PER_DAY, explained at its cron rate."""
    sd = Path(scripts_dir or ROOT / "scripts")
    cnt = lambda p: len(list(p.glob("*.json"))) if p.is_dir() else 0
    fq, fp, eq = cnt(sd / "facts" / "queue"), cnt(sd / "facts" / "parked"), cnt(sd / "longform_explained" / "queue")
    per_week = len(workflow_crons(Path(wf_dir or WF_DIR) / "longform-explained.yml")) or 2  # one fire per cron per week (weekday crons)
    items = [("facts queue", fq, fq / SHORTS_PER_DAY["facts"], f"{SHORTS_PER_DAY['facts']} Shorts/day"),
             ("explained queue", eq, eq / per_week * 7, f"{per_week}/week")]
    parts, low = [], []
    for name, n, days, rate in items:
        tag = " LOW" if days < RUNWAY_LOW_D else ""
        if tag: low.append(f"LOW: {name} {n} scripts = {days:.0f} days")
        parts.append(f"{name} {n} ({days:.0f} days at {rate}){tag}")
    parts.insert(1, f"facts parked {fp}")
    return ["- Queue runway: " + ", ".join(parts), ""], low


def find_duds(vids, views, now, max_views=DUD_VIEWS, min_age_h=DUD_AGE_H):
    """Shorts at least min_age_h old with fewer than max_views views (views_24h when stored, else current views)."""
    out = []
    for v in vids:
        t = pub_dt(v)
        if not t or (now - t).total_seconds() < min_age_h * 3600: continue
        n = v.get("views_24h") if v.get("views_24h") is not None else views.get(v.get("id"))
        if n is None: continue
        if n < max_views: out.append({**v, "_views": n, "_age_h": (now - t).total_seconds() / 3600})
    return out


def dud_rate(vids, views, now, lo_d, hi_d):
    """(duds, eligible) among Shorts published between hi_d and lo_d days ago (and old enough to judge)."""
    win = [v for v in vids if (t := pub_dt(v)) and lo_d * 86400 <= (now - t).total_seconds() < hi_d * 86400]
    elig = [v for v in win if (now - pub_dt(v)).total_seconds() >= DUD_AGE_H * 3600
            and (v.get("views_24h") is not None or v.get("id") in views)]
    return len(find_duds(elig, views, now)), len(elig)


def latest_views(hist, ch, today_stats=None):
    if today_stats: return dict(today_stats)
    for d in sorted(hist, reverse=True):
        if isinstance(hist[d].get(ch), dict) and hist[d][ch]: return hist[d][ch]
    return {}


def duds_section(chans, now=None):
    """chans: {ch: (vids, views)}."""
    now = now or dt.datetime.now(dt.timezone.utc)
    L = [f"## Duds (Shorts at least {DUD_AGE_H} h old with fewer than {DUD_VIEWS} views)", "",
         "A dud is a distribution failure (not shown to anyone), not a format verdict: check upload time, title, first frame, audio.", ""]
    pct = lambda a, b: f"{a}/{b} ({a / b:.0%})" if b else "0/0"
    for ch, (vids, views) in chans.items():
        d = sorted(find_duds(vids, views, now), key=lambda x: -(pub_dt(x).timestamp()))
        tw, lw = dud_rate(vids, views, now, 0, 7), dud_rate(vids, views, now, 7, 14)
        L.append(f"**{ch}**: {len(d)} dud{'' if len(d) == 1 else 's'} · dud rate this week {pct(*tw)} vs last week {pct(*lw)}")
        L.append("")
        if not d: continue
        L += ["| Id | Views | Age | Title | title_pattern | hook_layout | voice | format | length |", "|---|---:|---:|---|---|---|---|---|---|"]
        for v in d[:25]:
            fp, arms = v.get("fp") or {}, v.get("arms") or {}
            g = lambda k: str(fp.get(k) or arms.get(k) or "-").replace("|", "/")[:40]
            age = f"{v['_age_h']:.0f} h" if v["_age_h"] < 48 else f"{v['_age_h'] / 24:.0f} d"
            L.append(f"| [{v['id']}]({video_url(ch, v)}) | {v['_views']} | {age} | {str(v.get('title', '')).replace('|', '/')[:60]} | "
                     f"{g('title_pattern')} | {g('hook_layout')} | {g('voice')} | {g('format')} | {g('length')} |")
        L.append("")
    return L


def mark_dead_long(items):
    """'not returned' long-form -> "dead": true in state/videos_<ch>_long.json (funnel/learn/retitle skip it). Never raises."""
    for ch in {c for c, _, _, _ in items if c.endswith("_long")}:
        try:
            gone = {i for c, i, _, st in items if c == ch and st is None}
            p = vids_path(ch); vids = load_json(p, [])
            hit = [v for v in vids if v.get("id") in gone and not v.get("dead")]
            for v in hit: v["dead"] = True
            if hit:
                p.write_text(json.dumps(vids, indent=1)); print(f"[{ch}] marked dead:", ", ".join(v["id"] for v in hit))
        except Exception as e: print(f"[{ch}] dead marking skipped:", str(e)[:120])


def upload_problems_section(items):
    """items: [(ch, id, title, stats or None)] for every long-form upload and every dud. Lists the ones YouTube has not
    processed (uploadStatus + rejectionReason/failureReason) or did not return at all."""
    L = ["## Upload problems", ""]
    bad = []
    for ch, i, title, st in items:
        if st is None: bad.append(f"| {ch} | [{i}](https://youtube.com/watch?v={i}) | not returned (deleted or private) | - | {str(title or '').replace('|', '/')[:60]} |")
        elif st.get("upload") and st["upload"] != "processed":
            bad.append(f"| {ch} | [{i}](https://youtube.com/watch?v={i}) | {st['upload']} | {st.get('reason') or '-'} | {str(st.get('title') or title or '').replace('|', '/')[:60]} |")
    if not bad: return L + [f"- All {len(items)} long-form uploads and duds are processed.", ""]
    return L + ["| Channel | Id | uploadStatus | Reason | Title |", "|---|---|---|---|---|"] + bad + [""]


# ---------------------------------------------------------------- long-form auto-thumbnails (custom thumbs need a verified channel)
THUMB_DIR = STATE / "autothumbs"
THUMB_KINDS = {"hq": "hqdefault", "1": "1", "2": "2", "3": "3"}  # hqdefault = what YouTube shows; 1/2/3 = its candidate frames


def _get_thumb(url):
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    return r.content


def autothumbs_section(ch, vids, out_dir=None, get=_get_thumb):
    """Downloads i.ytimg.com/vi/<id>/{hqdefault,1,2,3}.jpg once per id to state/autothumbs/<id>-<kind>.jpg (skip if
    present) and returns report lines that show them. Fails soft per file: a failed download is just left out."""
    out_dir = Path(out_dir or THUMB_DIR)
    L = [f"**Auto-thumbnails YouTube shows ({ch})**", "",
         "hqdefault is the live thumbnail, 1/2/3 are YouTube's auto frames. Local copies in state/autothumbs/.", ""]
    rows = 0
    for v in reversed(vids):  # newest first
        i = v.get("id")
        if not i: continue
        cells = []
        for k, name in THUMB_KINDS.items():
            url = f"https://i.ytimg.com/vi/{i}/{name}.jpg"
            f = out_dir / f"{i}-{k}.jpg"
            if not f.exists():
                try:
                    data = get(url)
                    if data:
                        out_dir.mkdir(parents=True, exist_ok=True)
                        f.write_bytes(data)
                except Exception as e: print(f"[{ch}] autothumb {i}-{k} skipped: {type(e).__name__}")
            cells.append(f"![{k}]({url})")
        title = str(v.get("title") or "").replace("|", "/")[:50]
        if not rows: L += ["| Video | hqdefault | 1 | 2 | 3 |", "|---|---|---|---|---|"]
        L.append(f"| [{title or i}](https://youtube.com/watch?v={i}) | " + " | ".join(cells) + " |")
        rows += 1
    return L + [""] if rows else []


def main():
    key = os.environ.get("YT_API_KEY")
    hist = json.loads(HIST.read_text()) if HIST.exists() else {}
    today = dt.date.today().isoformat()
    now = dt.datetime.now(dt.timezone.utc)
    out = [f"# Channel report {today}", "", f"Generated {now:%Y-%m-%d %H:%M} UTC", "",
           "Views from the YouTube Data API for every video in state/videos*.json. Written daily by report.yml.", ""]
    summary = ["| Channel | Videos | Total views | Views 7 d |", "|---|---:|---:|---:|"]
    sections, snap, ypp_data, watch_by, stats_by, vids_by, titles_by, full_by, reach_by = {}, {}, {}, {}, {}, {}, {}, {}, {}
    for ch in CHANNELS:
        vids = json.loads(vids_path(ch).read_text()) if vids_path(ch).exists() else []
        vids_by[ch] = vids
        if not vids: print(f"[{ch}] no videos recorded - skipped"); continue
        token = access_token(ch)
        if ch in LIVE:  # YPP numbers: subs via channels.list, long-form watch hours via Analytics (fail soft)
            try:
                ypp_data[ch] = {"h365": watchtime.longform_hours(token), "h28": watchtime.longform_hours(token, 28),
                                "subs": watchtime.subscribers(token, key, vids[-1].get("id"))}
            except Exception as e: print(f"[{ch}] YPP numbers unavailable: {type(e).__name__}")
        if not token and not key: print(f"[{ch}] not connected (no token, no YT_API_KEY) - skipped"); continue
        stats = fetch([v["id"] for v in vids], token, key)
        if stats is None: print(f"[{ch}] stats unavailable - skipped"); continue
        via = stats.pop("_via", "?")
        full_by[ch] = stats
        snap[ch] = {i: s["views"] for i, s in stats.items()}
        stats_by[ch] = snap[ch]
        titles_by[ch] = {i: x.get("title") for i, x in stats.items()}
        watch = {}
        if token:  # watch time (long-form goal) + subs gained per video (Shorts too); fails soft to {} without the scope
            watch = watchtime.per_video([v["id"] for v in vids], token)
            if watch: snap["_watch_" + ch] = {i: round(w["minutes"], 1) for i, w in watch.items()}  # learn.py reward
            ret = retention_snap(watch)
            if ret: snap["_ret_" + ch] = ret  # learn.py copies onto video records (not the reward)
        watch_by[ch] = watch
        eng = {}
        if token and not ch.endswith("_long"):  # own call, fails soft to {}
            eng = watchtime.engaged([v["id"] for v in vids], token)
            if eng: snap["_eng_" + ch] = eng
        base = ch[:-5] if ch.endswith("_long") else ""
        if base in LIVE:  # impressions + click rate (reach.py), never raises
            reach_by[ch] = reach.update(base, token, vids, [v["id"] for v in vids_by.get(base, [])], state=STATE)
        sections[ch] = channel_section(ch, vids, stats, hist, today, watch, eng, reach_by.get(ch))
        if ch.endswith("_long") and token:  # where long-form views come from (fails soft to no section)
            try:
                live = sorted((v for v in vids if v.get("id") and not v.get("dead")), key=lambda v: str(v.get("published") or ""))
                src = watchtime.sources([v["id"] for v in live], token)  # oldest -> newest: sources() keeps the newest 10
                if src:
                    snap["_src_" + ch] = src  # learn.py copies the type mix onto the records as "src"
                    sections[ch] += traffic_section(ch, src, {**all_titles(), **{i: t for c in titles_by.values() for i, t in c.items() if t}})
            except Exception as e: print(f"[{ch}] traffic sources skipped: {type(e).__name__}: {str(e)[:120]}")
        if ch.endswith("_long"):
            try: sections[ch] += autothumbs_section(ch, vids)
            except Exception as e: print(f"[{ch}] autothumbs skipped: {type(e).__name__}: {str(e)[:120]}")
        gain, _ = views_7d(ch, snap[ch], hist, today)
        summary.append(f"| {ch} | {len(stats)} | {sum(snap[ch].values()):,} | {'n/a' if gain is None else f'{gain:,}'} |")
        print(f"[{ch}] {len(stats)} videos, {sum(snap[ch].values())} views (via {via})")
    # YPP pace per live channel: header line + block at the top of the channel's section
    heads, orphan = [], []
    for ch in LIVE:
        try:
            lv = vids_by.get(ch + "_long") or load_json(vids_path(ch + "_long"), [])
            blk, head, rec = ypp_block(ch, ypp_data.get(ch, {}), hist, today, lv,
                                       latest_watch(hist, ch + "_long", watch_by.get(ch + "_long")), now)
            heads.append(head)
            snap["_ypp_" + ch] = rec
            if ch in sections: sections[ch] = sections[ch][:2] + blk + sections[ch][2:]
            else: orphan += [f"### {ch}", ""] + blk
        except Exception as e: print(f"[{ch}] YPP pace skipped: {type(e).__name__}: {str(e)[:120]}")
    extra, low = [], []
    try: extra += cadence_section(now)
    except Exception as e: print("cadence section skipped:", type(e).__name__, str(e)[:120])
    try:
        rl, low = runway()
        extra += ["## Queue runway", ""] + rl
    except Exception as e: print("runway skipped:", type(e).__name__, str(e)[:120])
    try:
        tv = lambda ch: [{**v, "title": v.get("title") or titles_by.get(ch, {}).get(v.get("id")) or ""} for v in vids_by.get(ch, [])]
        extra += duds_section({ch: (tv(ch), latest_views(hist, ch, stats_by.get(ch))) for ch in LIVE})
    except Exception as e: print("duds section skipped:", type(e).__name__, str(e)[:120])
    try:  # long-form uploads + duds that YouTube rejected / never processed (only channels whose stats came back)
        items = [(ch, v["id"], v.get("title"), full_by[ch].get(v["id"])) for ch in CHANNELS if ch.endswith("_long") and ch in full_by
                 for v in vids_by.get(ch, []) if v.get("id")]
        items += [(ch, d["id"], d.get("title"), full_by[ch].get(d["id"])) for ch in LIVE if ch in full_by
                  for d in find_duds(vids_by.get(ch, []), stats_by.get(ch, {}), now)]
        extra += upload_problems_section(items)
        mark_dead_long(items)
    except Exception as e: print("upload problems skipped:", type(e).__name__, str(e)[:120])
    try:  # first-seconds tests, one at a time (learn.OPENING_TESTS)
        import learn
        extra += ["## First-seconds tests", "", "Engaged share = views that were not swiped away. One test at a time, docs/retention-2026-12-23.md.", ""]
        for dim, t in learn.OPENING_TESTS.items():
            fresh, watched, mins = (snap.get(k + t["channel"]) or {} for k in ("_eng_", "_ret_", "_watch_"))
            view_s = {i: 60 * mins[i] / e["views"] for i, e in fresh.items() if i in mins and e.get("views")}  # seconds per view, swipes included
            extra += learn.opening_lines(dim, [{**v, **({"eng_share": fresh[v["id"]]["share"]} if v.get("id") in fresh else {}), **watched.get(v.get("id"), {}),
                                                **({"view_s": view_s[v["id"]]} if v.get("id") in view_s else {})}
                                               for v in vids_by.get(t["channel"], [])])
        extra += [""]
    except Exception as e: print("first-seconds section skipped:", type(e).__name__, str(e)[:120])
    head = ["**YPP:** " + " · ".join(h for h in heads if not h.startswith("OFF TRACK"))] if heads else ["**YPP:** pace: waiting for data"]
    head += [f"**{h}**" for h in heads if h.startswith("OFF TRACK")] + [f"**{x}**" for x in low]
    try:  # research must be read, not only collected (2026-12-20 to 22: three green runs, nothing written up)
        import winners_digest; head = winners_digest.freshness(now.date()) + head
    except Exception as e: head.insert(0, f"**WARNING, research freshness check failed: {type(e).__name__}**")
    try:
        import scroller; head = scroller.freshness(now.date()) + head
    except Exception as e: head.insert(0, f"**WARNING, scroller freshness check failed: {type(e).__name__}**")
    out += [f"- {h}" for h in head] + [""]
    orphan = ["## YPP pace", ""] + orphan if orphan else []
    stats_any = any(not k.startswith("_") for k in snap)
    body = [l for ch in CHANNELS for l in sections.get(ch, [])]
    out += (summary + [""] + orphan + extra + hits_section() + body) if stats_any else (["_No connected channel with videos yet._", ""] + orphan + extra)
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
