"""Live stats dashboard -> <out>/index.html (served at <pages-url>/stats/). Stdlib only.
Per channel: uploads, views, views/video, subs, best videos, last upload, next scheduled upload, failures (24 h), est. revenue.
Env: YT_API_KEY (YouTube Data API, stats), GH_TOKEN + GITHUB_REPOSITORY (failed runs). Everything fails soft.
Usage: python src/dashboard.py --out _site/stats
"""
import datetime as dt, html, json, os, re, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE, WF = ROOT / "state", ROOT / ".github" / "workflows"
NOW = dt.datetime.now(dt.timezone.utc)
# channel key -> (label, state file, produce workflows, RPM $/1k views for Shorts once monetized)
RPM_SHORTS = {"en": 0.06, "de": 0.05, "ja": 0.04, "fr": 0.03, "es": 0.015, "pt": 0.015}
RPM_LONG = {"en": 4.0, "de": 3.5, "ja": 2.5, "fr": 2.5, "es": 1.0, "pt": 1.0}


def lang(ch):
    for k in ("_es", "_pt", "_fr", "_de", "_ja"):
        if k in ch: return k[1:]
    return "en"


def get_json(url, headers=None):
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=30).read())
    except Exception as e:
        print("fetch failed:", url.split("?")[0], e); return {}


def channels():
    out = {}
    for p in sorted(STATE.glob("videos*.json")):
        ch = "quiz" if p.stem == "videos" else p.stem[len("videos_"):]
        try: vids = json.loads(p.read_text(encoding="utf-8"))
        except Exception: vids = []
        out[ch] = vids if isinstance(vids, list) else []
    return out


def yt_stats(ids, key):
    stats, chan = {}, {}
    for i in range(0, len(ids), 50):
        r = get_json("https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode(
            {"part": "statistics,snippet,contentDetails", "id": ",".join(ids[i:i + 50]), "key": key}))
        for it in r.get("items", []):
            s = it.get("statistics", {}); sn = it.get("snippet", {})
            m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", it.get("contentDetails", {}).get("duration", ""))
            secs = sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0
            stats[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                               "comments": int(s.get("commentCount", 0)), "title": sn.get("title", ""),
                               "channel": sn.get("channelId", ""), "secs": secs}
            chan[sn.get("channelId", "")] = sn.get("channelTitle", "")
    subs = {}
    ids_c = [c for c in chan if c]
    if ids_c:
        r = get_json("https://www.googleapis.com/youtube/v3/channels?" + urllib.parse.urlencode(
            {"part": "statistics", "id": ",".join(ids_c), "key": key}))
        for it in r.get("items", []):
            s = it.get("statistics", {})
            subs[it["id"]] = {"subs": None if s.get("hiddenSubscriberCount") else int(s.get("subscriberCount", 0)),
                              "views": int(s.get("viewCount", 0)), "videos": int(s.get("videoCount", 0)), "title": chan.get(it["id"], "")}
    return stats, subs


def cron_next(expr, after):
    """Next fire time of a 5-field cron (numbers, lists, *, ranges) in UTC."""
    f = expr.split()
    def ok(field, v, lo, hi):
        if field == "*": return True
        for part in field.split(","):
            if "-" in part:
                a, b = map(int, part.split("-"))
                if a <= v <= b: return True
            elif part.isdigit() and int(part) == v: return True
        return False
    t = after.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    for _ in range(8 * 24 * 60):
        if ok(f[0], t.minute, 0, 59) and ok(f[1], t.hour, 0, 23) and ok(f[2], t.day, 1, 31) and ok(f[3], t.month, 1, 12) \
                and ok(f[4], (t.weekday() + 1) % 7, 0, 6):
            return t
        t += dt.timedelta(minutes=1)
    return None


def schedules():
    """workflow file -> (next run, runs/day) for produce/longform workflows."""
    out = {}
    for p in WF.glob("*.yml"):
        if not p.stem.startswith(("produce", "longform")): continue
        crons = re.findall(r'cron:\s*"([^"]+)"', p.read_text(encoding="utf-8")) + re.findall(r"cron:\s*'([^']+)'", p.read_text(encoding="utf-8"))
        nxt = [n for n in (cron_next(c, NOW) for c in crons) if n]
        out[p.name] = (min(nxt) if nxt else None, len(crons))
    return out


def wf_for(ch):
    if ch == "quiz": return ["produce.yml", "longform-quiz.yml", "longform.yml"]
    base = ch.replace("_", "-")
    return [f"produce-{base}.yml", f"longform-{base}.yml"] + (["longform-explained.yml"] if ch == "facts" else [])


def failures():
    tok, repo = os.environ.get("GH_TOKEN"), os.environ.get("GITHUB_REPOSITORY", "Wnted/faceless-video-niche-research")
    if not tok: return None
    since = (NOW - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = get_json(f"https://api.github.com/repos/{repo}/actions/runs?per_page=100&created=%3E{since}",
                 {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    runs = r.get("workflow_runs", [])
    latest = {}
    for x in runs:  # newest first: keep the newest run per workflow
        latest.setdefault(x.get("path", "").split("/")[-1], x)
    return [(k, x.get("html_url", ""), x.get("created_at", "")) for k, x in latest.items() if x.get("conclusion") == "failure"]


def ago(iso):
    try: t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except Exception: return "?"
    h = (NOW - t).total_seconds() / 3600
    return f"{h:.0f} h ago" if h < 48 else f"{h / 24:.0f} d ago"


def until(t):
    if not t: return "none scheduled"
    h = (t - NOW).total_seconds() / 3600
    return f"in {h:.1f} h ({t:%a %H:%M} UTC)"


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "_site" / "stats"
    out.mkdir(parents=True, exist_ok=True)
    chs = channels()
    key = os.environ.get("YT_API_KEY")
    ids = [v["id"] for vs in chs.values() for v in vs if v.get("id")]
    stats, subs = yt_stats(ids, key) if key and ids else ({}, {})
    sched, fails = schedules(), failures()
    E = html.escape
    rows, cards, total_views, total_rev = [], [], 0, 0.0
    for ch, vids in chs.items():
        vs = [dict(v, **stats.get(v["id"], {})) for v in vids if v.get("id")]
        views = sum(v.get("views", 0) for v in vs); total_views += views
        L = lang(ch)
        rev = sum(v.get("views", 0) / 1000 * (RPM_LONG[L] if v.get("secs", 0) > 180 else RPM_SHORTS[L]) for v in vs); total_rev += rev
        last = max((v.get("published", "") for v in vs), default="")
        nxt = [sched[w] for w in wf_for(ch) if w in sched]
        nt = min((n for n, _ in nxt if n), default=None)
        per_day = sum(c for w, (n, c) in sched.items() if w.startswith("produce") and w in wf_for(ch))
        cid = next((v.get("channel") for v in vs if v.get("channel")), "")
        cs = subs.get(cid, {})
        best = sorted(vs, key=lambda v: -v.get("views", 0))[:5]
        long_n = sum(1 for v in vs if v.get("secs", 0) > 180)
        cards.append(f"""<section><h2>{E(cs.get('title') or ch)} <small>{E(ch)}</small></h2>
<div class=g><div><b>{len(vs)}</b>uploads ({long_n} long)</div><div><b>{views:,}</b>views</div><div><b>{(views / len(vs) if vs else 0):,.0f}</b>views/video</div>
<div><b>{'?' if cs.get('subs') is None else f"{cs['subs']:,}"}</b>subs</div><div><b>${rev:,.2f}</b>est. if monetized</div><div><b>{per_day}</b>Shorts/day planned</div></div>
<p>Last upload: {E(ago(last)) if last else 'never'} &middot; Next: {E(until(nt))}</p>
<ol>{''.join(f'<li><a href="https://youtube.com/watch?v={E(v["id"])}">{E((v.get("title") or v["id"])[:70])}</a> {v.get("views", 0):,}</li>' for v in best)}</ol></section>""")
    broken = "unknown (no GitHub token)" if fails is None else ("nothing broken in the last 24 h" if not fails else
             "BROKEN: " + ", ".join(f'<a href="{E(u)}">{E(k)}</a>' for k, u, _ in fails))
    stale = [ch for ch, vids in chs.items() if vids and (NOW - max(dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00")) for v in vids if v.get("published"))).total_seconds() > 36 * 3600]
    if stale: broken += " &middot; NO UPLOAD FOR 36 H: " + ", ".join(map(E, stale))
    if not key: broken += " &middot; no YT_API_KEY: views not live"
    doc = f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta name=robots content=noindex><title>Channel stats</title><style>
body{{font:16px system-ui,sans-serif;margin:0;padding:16px;background:#0f1115;color:#e8e8e8;max-width:760px;margin:auto}}
h1{{font-size:22px}}h2{{font-size:18px;margin:0 0 8px}}small{{color:#888;font-weight:400}}a{{color:#7fb4ff}}
section{{background:#181b22;border-radius:12px;padding:14px;margin:12px 0}}.g{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}}
.g div{{background:#20242d;border-radius:8px;padding:8px;font-size:13px;color:#aaa}}.g b{{display:block;font-size:20px;color:#fff}}
.st{{padding:10px;border-radius:8px;background:{'#1d3b24' if fails == [] and not stale else '#4a1f1f'}}}ol{{padding-left:20px;font-size:14px}}
</style></head><body><h1>Channel stats</h1><p class=st>{broken}</p>
<p>Total views <b>{total_views:,}</b> &middot; est. revenue if monetized <b>${total_rev:,.2f}</b> (not in the Partner Program yet: real revenue is $0 until 1,000 subs + 10M Shorts views/90 d or 4,000 watch hours).</p>
{''.join(cards)}<p><small>Updated {NOW:%Y-%m-%d %H:%M} UTC. Rebuilt after every upload, learn and report run.</small></p></body></html>"""
    (out / "index.html").write_text(doc, encoding="utf-8")
    print(f"dashboard: {len(chs)} channels, {total_views:,} views, fails={fails and len(fails)} -> {out / 'index.html'}")


if __name__ == "__main__":
    main()
