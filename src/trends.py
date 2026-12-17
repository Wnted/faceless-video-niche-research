"""Weekly trend feed -> state/trends.json {channel: [topics...], updated, sources}.

Free sources: Wikipedia most-viewed articles (last 7 days, classified by their short description),
Google Trends daily RSS (US), and at most 5 YouTube search.list calls (100 units each) if YT_API_KEY is set.
The cloud writer prefers these topics when they fit (see src/check_scripts.py).

python src/trends.py          -> writes state/trends.json
python src/trends.py --dry    -> prints JSON only
"""
import datetime as dt, html, json, os, re, sys, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "state" / "trends.json"
UA = {"User-Agent": "faceless-trend-feed/1.0 (github actions; weekly)"}
WIKI = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{}"
SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/{}"

# short-description keywords -> fact category
CATS = {
    "space": r"planet|moon|star\b|comet|asteroid|galaxy|nebula|spacecraft|space (probe|mission|telescope|station)|eclipse|meteor|astronaut|exoplanet|black hole|supernova|nasa|rocket",
    "animals": r"species|genus|mammal|bird|fish|reptile|amphibian|insect|spider|shark|whale|dinosaur|animal|breed|primate|snake|octopus|predator",
    "science": r"chemical|element|disease|virus|bacteri|physic|scientist|mathematic|phenomenon|volcano|earthquake|hurricane|storm|cyclone|drug|medic|brain|organ\b|theory|invention|engineer|technology|climate",
    "history": r"\bbattle|\bwar\b|empire|dynasty|king of|queen of|emperor|pharaoh|ancient|medieval|revolution|archaeolog|civilization|shipwreck|disaster|pope|explorer",
    "geography": r"country|island|mountain|river|lake|city in|capital|desert|ocean|sea\b|national park|waterfall",
    "stoic": r"philosoph|stoic|roman (emperor|statesman)|seneca|epictetus",
}
# celebrities, media, sport and companies trend constantly but are not fact/quiz topics
NOT_TOPIC = (r"singer|actor|actress|rapper|musician|songwriter|footballer|player|athlete|wrestler|boxer|film|movie|series|"
             r"album|song|band\b|television|tv |video game|politician|businessman|businesswoman|entrepreneur|company|"
             r"corporation|journalist|presenter|comedian|model\b|influencer|youtuber|season|tournament|league|election|"
             r"character|novel|comic|record producer|director|executive|born \d")
FACTS_CATS = ("space", "animals", "science", "history")
QUIZ_CATS = ("geography", "history", "science", "space", "animals")
SKIP = re.compile(r"^(Main_Page|Special:|Wikipedia:|File:|Portal:|Talk:|Deaths_in|List_of|Help:)|^\d{4}_in_")
YT_QUERIES = {  # 5 x 100 units = 500 of the 10k daily quota, once a week
    "facts": ["science facts", "animal facts", "space facts", "history facts"],
    "motivation": ["stoicism"],
}
YT_STOP = re.compile(r"#\w+|\bshorts?\b|\bfacts?\b|did you know|you didn'?t know|\|.*$|[^\w\s'?-]", re.I)


def get(url, **kw):
    r = requests.get(url, headers=UA, timeout=30, **kw)
    r.raise_for_status()
    return r


def wiki_top(days=7):
    views = Counter()
    for d in range(1, days + 1):
        day = (dt.date.today() - dt.timedelta(days=d)).strftime("%Y/%m/%d")
        try:
            for a in get(WIKI.format(day)).json()["items"][0]["articles"]:
                if not SKIP.search(a["article"]):
                    views[a["article"]] += a["views"]
        except Exception as e:
            print(f"wiki {day}: {e}", file=sys.stderr)
    return views


def describe(title):
    try:
        j = get(SUMMARY.format(quote(title.replace(" ", "_"), safe=""))).json()
        return j.get("title", title), j.get("description", "").lower()
    except Exception:
        return title, ""


def classify(desc):
    if not desc or re.search(NOT_TOPIC, desc):
        return []
    return [c for c, rx in CATS.items() if re.search(rx, desc)]


def google_trends():
    try:
        root = ET.fromstring(get("https://trends.google.com/trending/rss?geo=US").content)
        return [i.findtext("title") for i in root.iter("item") if i.findtext("title")]
    except Exception as e:
        print(f"google trends: {e}", file=sys.stderr); return []


def youtube(key):
    after = (dt.datetime.utcnow() - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {}
    for ch, qs in YT_QUERIES.items():
        for q in qs:
            try:
                s = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=30, params=dict(
                    part="snippet", q=q + " #shorts", type="video", videoDuration="short", order="viewCount",
                    publishedAfter=after, maxResults=15, regionCode="US", relevanceLanguage="en", key=key)).json()
                for it in s.get("items", []):
                    raw = html.unescape(it["snippet"]["title"])
                    if sum(not c.isascii() for c in raw) > 2:  # relevanceLanguage=en still returns Hindi etc.
                        continue
                    t = re.sub(r"\s+", " ", YT_STOP.sub(" ", raw)).strip()
                    if len(t.split()) >= 2:
                        out.setdefault(ch, []).append(f"{t} (YouTube: {q})")
            except Exception as e:
                print(f"youtube {q}: {e}", file=sys.stderr)
    return out


def main():
    dry = "--dry" in sys.argv
    res = {"facts": [], "quiz": [], "motivation": []}
    views = wiki_top()
    wiki_hits = 0
    for title, v in views.most_common(800):
        name, text = describe(title)
        cats = classify(text)
        if not cats:
            continue
        wiki_hits += 1
        label = f"{name} ({', '.join(cats)}, {v // 1000}k Wikipedia views/7d)"
        if any(c in FACTS_CATS for c in cats): res["facts"].append(label)
        if any(c in QUIZ_CATS for c in cats): res["quiz"].append(label)
        if "stoic" in cats: res["motivation"].append(label)
    gt = google_trends()
    gt_hits = 0
    for term in gt[:25]:
        name, text = describe(term)
        cats = classify(text)
        if any(c in FACTS_CATS for c in cats):
            res["facts"].append(f"{term} (Google Trends US, {', '.join(cats)})"); gt_hits += 1
    yt = youtube(os.environ["YT_API_KEY"]) if os.environ.get("YT_API_KEY") else {}
    for ch, items in yt.items():
        res[ch] += items[:12]
    out = {k: list(dict.fromkeys(v))[:30] for k, v in res.items()}
    out["updated"] = dt.date.today().isoformat()
    out["sources"] = {"wikipedia_articles_checked": min(800, len(views)), "wikipedia_hits": wiki_hits,
                      "google_trends_terms": len(gt), "google_trends_hits": gt_hits,
                      "youtube_titles": sum(len(v) for v in yt.values())}
    text = json.dumps(out, indent=1, ensure_ascii=False)
    print(text)
    if not dry:
        OUT.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
