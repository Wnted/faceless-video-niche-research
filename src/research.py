"""Weekly live niche research -> research/data-YYYY-MM-DD.json

1. YouTube Data API (official): for each candidate niche, the top Shorts of the
   last 7 days -> median views, views/sub of small channels (= how winnable it is).
2. TikTok Creative Center (public page, no login, headless browser): trending
   hashtags with post/view counts. Best effort: skipped if blocked.
Needs env YT_API_KEY (a plain API key from the same Google Cloud project).
"""
import datetime as dt, json, os, statistics as st
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
NICHES = {  # niche -> search query (only niches we could produce with code + free tools)
    "trivia quiz": "trivia quiz", "geography quiz": "geography quiz flags", "guess the emoji": "guess the emoji",
    "riddles": "riddles brain teaser", "math puzzle": "math puzzle", "would you rather": "would you rather",
    "fun facts": "fun facts", "space facts": "space facts", "history facts": "history facts",
    "animal facts": "animal facts", "psychology facts": "psychology facts", "money facts": "personal finance tips",
    "stock/data charts": "data visualization comparison", "country comparison": "country comparison",
    "satisfying animation": "satisfying animation", "marble race": "marble race", "ball simulation": "bouncing ball simulation",
    "motivational quotes": "motivational quotes", "stoic quotes": "stoicism quotes", "reddit stories": "reddit stories",
    "scary stories": "scary stories", "true crime": "true crime story", "ai history": "history explained",
    "life hacks text": "life hacks", "word puzzle": "word puzzle", "spot the difference": "spot the difference",
    "optical illusion": "optical illusion", "iq test": "iq test", "personality test": "personality test",
    "language learning": "learn english words",
    "hearing test": "hearing test how old are your ears", "eye test": "eye test color vision", "find the odd emoji": "find the odd emoji",
    "chess puzzle": "chess puzzle mate in 2", "maze": "maze solving animation", "sorting visualized": "sorting algorithm visualization",
    "size comparison": "size comparison universe", "speed comparison": "speed comparison", "animal comparison": "animal size comparison",
    "population comparison": "population comparison countries", "money comparison": "how rich is", "timeline history": "history timeline every year",
    "what if": "what if scenario explained", "true or false": "true or false quiz", "this or that": "this or that choose one",
    "pick a gift": "choose your gift", "guess the country shape": "guess the country by shape", "guess the capital": "guess the capital city",
    "hard words": "how to pronounce hard words", "spanish words": "learn spanish words", "math trick": "math trick mental math",
    "shower thoughts": "shower thoughts", "dark psychology": "dark psychology facts", "ai facts": "ai facts",
    "money tips": "money saving tips", "ocean facts": "ocean facts deep sea", "body facts": "human body facts", "food facts": "food facts",
}
YT = "https://www.googleapis.com/youtube/v3/"


def iso_dur(s):
    import re
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s)
    h, mi, se = (int(x or 0) for x in m.groups()); return h * 3600 + mi * 60 + se


def youtube(key):
    after = (dt.datetime.utcnow() - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {}
    for niche, q in NICHES.items():
        try:
            s = requests.get(YT + "search", params=dict(part="id", q=q + " #shorts", type="video", videoDuration="short",
                             order="viewCount", publishedAfter=after, maxResults=25, regionCode="US",
                             relevanceLanguage="en", key=key), timeout=30).json()
            ids = [i["id"]["videoId"] for i in s.get("items", [])]
            if not ids: out[niche] = {"error": s.get("error", {}).get("message", "no results")}; continue
            v = requests.get(YT + "videos", params=dict(part="statistics,contentDetails,snippet", id=",".join(ids), key=key), timeout=30).json()["items"]
            v = [x for x in v if iso_dur(x["contentDetails"]["duration"]) <= 180]
            chans = list({x["snippet"]["channelId"] for x in v})
            c = requests.get(YT + "channels", params=dict(part="statistics", id=",".join(chans[:50]), key=key), timeout=30).json()["items"]
            subs = {x["id"]: int(x["statistics"].get("subscriberCount", 0)) for x in c}
            views = [int(x["statistics"].get("viewCount", 0)) for x in v]
            small = [int(x["statistics"].get("viewCount", 0)) for x in v if subs.get(x["snippet"]["channelId"], 0) < 50_000]
            out[niche] = {"n": len(v), "median_views_7d": int(st.median(views)) if views else 0,
                          "top_views_7d": max(views, default=0), "small_channel_hits": len(small),
                          "small_channel_median": int(st.median(small)) if small else 0,
                          "examples": [{"title": x["snippet"]["title"], "views": int(x["statistics"].get("viewCount", 0)),
                                        "subs": subs.get(x["snippet"]["channelId"], 0)} for x in v[:5]]}
        except Exception as e:
            out[niche] = {"error": str(e)[:200]}
    return out


def tiktok():
    """Read TikTok Creative Center's public trending-hashtag list (no login)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"error": "playwright not installed"}
    got = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page()
            def grab(r):
                if "popular_trend/hashtag/list" in r.url:
                    try: got.extend(r.json().get("data", {}).get("list", []))
                    except Exception: pass
            pg.on("response", grab)
            pg.goto("https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en?period=7&region=US",
                    wait_until="networkidle", timeout=60000)
            pg.wait_for_timeout(4000); b.close()
    except Exception as e:
        return {"error": str(e)[:200]}
    if not got:
        return {"error": "no data (blocked or page changed)"}
    return {"hashtags": [{"tag": h.get("hashtag_name"), "posts": h.get("publish_cnt"), "views": h.get("video_views"),
                          "industry": (h.get("industry_info") or {}).get("value")} for h in got[:50]]}


def main():
    data = {"date": dt.date.today().isoformat(),
            "youtube": youtube(os.environ["YT_API_KEY"]) if os.environ.get("YT_API_KEY") else {"error": "no YT_API_KEY"},
            "tiktok": tiktok()}
    d = ROOT / "research"; d.mkdir(exist_ok=True)
    (d / f"data-{data['date']}.json").write_text(json.dumps(data, indent=1))
    ranked = sorted(((k, v) for k, v in data["youtube"].items() if "median_views_7d" in v),
                    key=lambda kv: kv[1]["small_channel_median"] * (1 + kv[1]["small_channel_hits"]), reverse=True)
    for k, v in ranked[:10]:
        print(f"{k:22} median7d={v['median_views_7d']:>9,} small_hits={v['small_channel_hits']:>2} small_median={v['small_channel_median']:>9,}")


if __name__ == "__main__":
    main()
