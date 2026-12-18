"""Daily winners research -> state/winners/<date>.json (keeps the last 30 days).

1. YouTube Data API (env YT_API_KEY): top Shorts (and a few long-form searches) of the last 7 days for each of our
   niches + neighbour niches. Per video: views, views/hour, views/subscriber, duration, title, channel size,
   channel upload rhythm (videos/day over channel life). Budget: ~26 search.list calls (100 units) + ~1 unit
   per videos/channels call  => ~2,700 units/day (< 3,000).
2. yt-dlp: auto-captions of the top 20 outlier Shorts (views/sub highest, small channels first) -> hook (first ~3 s),
   word count, ending. Fail soft (GitHub runners are sometimes bot-checked).
3. TikTok Creative Center trending hashtags (public page via playwright), fail soft.

python src/winners.py            -> collect + print the top outliers
python src/winners.py --summary  -> print the summary of today's file without calling any API
"""
import datetime as dt, json, os, re, statistics as st, subprocess, sys, tempfile
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "state" / "winners"
YT = "https://www.googleapis.com/youtube/v3/"
KEEP_DAYS, CAPTIONS = 30, 20
# (niche, query, regionCode, relevanceLanguage). Our channels first, then neighbours.
SHORTS = [
    ("facts", "facts you didn't know", "US", "en"),
    ("everyday objects", "why do everyday objects have", "US", "en"),
    ("psychology facts", "psychology facts", "US", "en"),
    ("motivation", "motivation speech", "US", "en"),
    ("stoic quotes", "stoicism marcus aurelius", "US", "en"),
    ("quiz", "trivia quiz", "US", "en"),
    ("facts_es", "datos curiosos", "MX", "es"),
    ("facts_pt", "curiosidades", "BR", "pt"),
    ("facts_fr", "le saviez-vous", "FR", "fr"),
    ("facts_ja", "雑学", "JP", "ja"),
    ("motivation_es", "motivación frases", "MX", "es"),
    ("motivation_pt", "motivação", "BR", "pt"),
    ("facts_de", "wusstest du", "DE", "de"),
    # neighbours
    ("space", "space facts", "US", "en"),
    ("history", "history facts", "US", "en"),
    ("animals", "animal facts", "US", "en"),
    ("money", "money facts finance", "US", "en"),
    ("tech", "tech facts", "US", "en"),
    ("ai", "ai explained", "US", "en"),
    ("body", "human body facts", "US", "en"),
    ("what if", "what if", "US", "en"),
    ("geography", "geography facts", "US", "en"),
]
LONG = [
    ("facts long", "facts documentary", "US", "en"),
    ("explained long", "explained", "US", "en"),
    ("psychology long", "psychology explained", "US", "en"),
    ("stoic long", "stoicism", "US", "en"),
]


def iso_dur(s):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    d, h, mi, se = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + se


def get(path, **params):
    r = requests.get(YT + path, params=params, timeout=30)
    j = r.json()
    if "error" in j:
        raise RuntimeError(j["error"].get("message", "api error")[:200])
    return j


def collect(key, specs, short, now, units):
    after = (now - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out, chan_cache = {}, {}
    for niche, q, region, lang in specs:
        if units[0] > 2900:
            out[niche] = {"error": "quota budget reached"}; continue
        try:
            units[0] += 100
            s = get("search", part="id", q=q + (" #shorts" if short else ""), type="video",
                    videoDuration="short" if short else "long", order="viewCount", publishedAfter=after,
                    maxResults=25, regionCode=region, relevanceLanguage=lang, key=key)
            ids = [i["id"]["videoId"] for i in s.get("items", []) if i.get("id", {}).get("videoId")]
            if not ids:
                out[niche] = {"error": "no results"}; continue
            units[0] += 1
            vs = get("videos", part="statistics,contentDetails,snippet", id=",".join(ids), key=key)["items"]
            need = [c for c in {v["snippet"]["channelId"] for v in vs} if c not in chan_cache]
            if need:
                units[0] += 1
                for c in get("channels", part="statistics,snippet", id=",".join(need[:50]), key=key)["items"]:
                    stt, sn = c["statistics"], c["snippet"]
                    born = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
                    age = max(1, (now - born).days)
                    chan_cache[c["id"]] = {"subs": int(stt.get("subscriberCount", 0) or 0),
                                           "videos": int(stt.get("videoCount", 0) or 0), "age_days": age,
                                           "per_day": round(int(stt.get("videoCount", 0) or 0) / age, 2),
                                           "name": sn.get("title", "")}
            rows = []
            for v in vs:
                dur = iso_dur(v["contentDetails"].get("duration"))
                if short and dur > 180: continue
                if not short and dur < 240: continue
                pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
                hrs = max(1.0, (now - pub).total_seconds() / 3600)
                views = int(v["statistics"].get("viewCount", 0) or 0)
                ch = chan_cache.get(v["snippet"]["channelId"], {})
                subs = ch.get("subs", 0)
                rows.append({"id": v["id"], "title": v["snippet"]["title"], "views": views,
                             "likes": int(v["statistics"].get("likeCount", 0) or 0),
                             "comments": int(v["statistics"].get("commentCount", 0) or 0),
                             "views_per_hour": round(views / hrs), "views_per_sub": round(views / max(subs, 100), 1),
                             "duration_s": dur, "published": v["snippet"]["publishedAt"],
                             "channel": ch.get("name", ""), "subs": subs, "channel_videos": ch.get("videos"),
                             "channel_age_days": ch.get("age_days"), "uploads_per_day": ch.get("per_day"),
                             "lang": v["snippet"].get("defaultAudioLanguage") or lang,
                             "desc": (v["snippet"].get("description") or "")[:300]})
            rows.sort(key=lambda r: -r["views"])
            views = [r["views"] for r in rows]
            small = [r for r in rows if r["subs"] < 100_000]
            out[niche] = {"query": q, "region": region, "n": len(rows),
                          "median_views": int(st.median(views)) if views else 0,
                          "small_channel_n": len(small),
                          "small_channel_median": int(st.median([r["views"] for r in small])) if small else 0,
                          "median_duration_s": int(st.median([r["duration_s"] for r in rows])) if rows else 0,
                          "videos": rows}
        except Exception as e:
            out[niche] = {"error": str(e)[:200]}
    return out


def vtt_text(path):
    seen, words = set(), []
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        if "-->" in line or not line.strip() or line.startswith(("WEBVTT", "Kind:", "Language:")): continue
        t = re.sub(r"<[^>]+>", "", line).strip()
        if t and t not in seen:
            seen.add(t); words.append(t)
    return " ".join(words)


def captions(videos):
    got = []
    with tempfile.TemporaryDirectory() as d:
        for v in videos:
            try:
                lang = (v.get("lang") or "en")[:2]
                subprocess.run(["yt-dlp", "--skip-download", "--write-auto-subs", "--write-subs", "--sub-langs", f"{lang}.*,{lang}",
                                "--sub-format", "vtt", "-o", f"{d}/{v['id']}.%(ext)s", "--quiet", "--no-warnings",
                                f"https://www.youtube.com/shorts/{v['id']}"], timeout=60, capture_output=True)
                f = next(Path(d).glob(f"{v['id']}*.vtt"), None)
                if not f:  # GitHub runner IPs are usually bot-checked by YouTube; the description is the fallback signal
                    got.append({"id": v["id"], "title": v["title"], "error": "no captions", "desc": v.get("desc", "")}); continue
                text = vtt_text(f); w = text.split()
                got.append({"id": v["id"], "title": v["title"], "views": v["views"], "subs": v["subs"],
                            "duration_s": v["duration_s"], "words": len(w),
                            "wps": round(len(w) / max(1, v["duration_s"]), 2),
                            "hook": " ".join(w[:9]), "ending": " ".join(w[-15:]), "text": text[:1500]})
            except Exception as e:
                got.append({"id": v["id"], "error": str(e)[:120]})
    return got


def tiktok():
    try:  # the winners workflow does not install the browser; do it here (fail soft)
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], timeout=300, capture_output=True)
    except Exception:
        pass
    try:
        sys.path.insert(0, str(ROOT / "src")); import research
        return research.tiktok()
    except Exception as e:
        return {"error": str(e)[:200]}


def outliers(shorts, n=CAPTIONS):
    """Small/new channels with views far above their subscriber count (= the format works, not fame)."""
    rows = [dict(r, niche=k) for k, v in shorts.items() for r in v.get("videos", []) if r["views"] >= 20_000]
    rows.sort(key=lambda r: -(min(r["views_per_sub"], 500) * (r["views"] ** 0.5)))
    seen, pick = set(), []
    for r in rows:
        if r["channel"] in seen: continue
        seen.add(r["channel"]); pick.append(r)
        if len(pick) >= n: break
    return pick


def prune():
    cut = dt.date.today() - dt.timedelta(days=KEEP_DAYS)
    for f in OUT.glob("*.json"):
        try:
            if dt.date.fromisoformat(f.stem) < cut: f.unlink()
        except ValueError:
            pass


def summary(data):
    print(f"winners {data['date']}  quota ~{data.get('quota_units')}")
    for k, v in data.get("shorts", {}).items():
        if "error" in v: print(f"  {k:18} ERROR {v['error']}"); continue
        print(f"  {k:18} median {v['median_views']:>10,}  small-ch median {v['small_channel_median']:>9,}  dur {v['median_duration_s']}s")
    print("top outliers:")
    for r in data.get("outliers", []):
        print(f"  {r['views']:>10,} v  {r['subs']:>9,} subs  x{r['views_per_sub']:<7} {r['duration_s']:>3}s  [{r['niche']}] {r['title'][:80]}")
    ok = [c for c in data.get("captions", []) if "hook" in c]
    print(f"captions: {len(ok)}/{len(data.get('captions', []))}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    if "--summary" in sys.argv:
        summary(json.loads((OUT / f"{today}.json").read_text())); return
    key = os.environ.get("YT_API_KEY")
    now = dt.datetime.now(dt.timezone.utc)
    units = [0]
    data = {"date": today, "collected": now.isoformat()}
    if key:
        data["shorts"] = collect(key, SHORTS, True, now, units)
        data["long"] = collect(key, LONG, False, now, units)
    else:
        data["shorts"] = data["long"] = {"error": "no YT_API_KEY"}
    data["quota_units"] = units[0]
    data["outliers"] = outliers(data["shorts"]) if key else []
    data["captions"] = captions(data["outliers"]) if "--no-captions" not in sys.argv else []
    data["tiktok"] = tiktok() if "--no-tiktok" not in sys.argv else {"skipped": True}
    (OUT / f"{today}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    prune()
    summary(data)


if __name__ == "__main__":
    main()
