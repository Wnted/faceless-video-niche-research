"""Demand for long-form topics before a script is written: what people type, and what small channels got with it.

  python tools/longform_demand.py            (GitHub Actions, env YT_API_KEY: longform-demand.yml)
Reads research/longform-demand/plan.json, writes research/longform-demand/results.json. Only what is not in the results yet is
asked, so a second run costs nothing for the finished parts.
  suggest   {topic: [seed, ...]}    YouTube autocomplete, no key, no quota
  wiki      {topic: article}        Wikipedia readers in the last full 90 days, no key, no quota
  searches  [{name, q, dur, days, order}]   100 units each + 2 for the video and channel numbers
  channels  [channel id, ...]       last 50 uploads with their numbers, 2-3 units each: far more titles per unit than a search
Units are counted before each call, over all runs of the same results file. No call is made that would pass plan["max_units"].
Every row keeps views, subscribers, age and length, so the reading (docs/longform-demand-*.md) can be done again.
"""
import datetime as dt, json, os, sys, time
from pathlib import Path
from urllib.parse import quote
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import winners as W

DIR = ROOT / "research" / "longform-demand"
SUGGEST = "https://suggestqueries.google.com/complete/search"
PAGEVIEWS = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{}/daily/{}/{}"
UA = {"User-Agent": "faceless-trend-feed/1.0 (github actions; weekly)"}


class Budget(Exception):
    """The next call would pass the unit limit."""


class Units:
    def __init__(self, res, limit): self.res, self.limit = res, limit

    def spend(self, n):
        if self.res.get("units", 0) + n > self.limit: raise Budget(f"{self.res.get('units', 0)} + {n} > {self.limit}")
        self.res["units"] = self.res.get("units", 0) + n


def suggest(seed):
    r = requests.get(SUGGEST, params={"client": "firefox", "ds": "yt", "hl": "en", "gl": "us", "q": seed}, headers=UA, timeout=20)
    r.raise_for_status(); return json.loads(r.content.decode("utf-8", "replace"))[1]


def wiki(article, today):
    a, b = (today - dt.timedelta(days=91)).strftime("%Y%m%d"), (today - dt.timedelta(days=2)).strftime("%Y%m%d")
    r = requests.get(PAGEVIEWS.format(quote(article, safe=""), a, b), headers=UA, timeout=20)
    r.raise_for_status(); return sum(i["views"] for i in r.json()["items"])


def details(ids, key, units, chans, now):
    rows = []
    for i in range(0, len(ids), 50):
        units.spend(1)
        vs = W.get("videos", part="statistics,contentDetails,snippet", id=",".join(ids[i:i + 50]), key=key).get("items", [])
        need = sorted({v["snippet"]["channelId"] for v in vs} - set(chans))
        if need:
            units.spend(1)
            for c in W.get("channels", part="statistics,snippet", id=",".join(need[:50]), key=key).get("items", []):
                s = c["statistics"]
                chans[c["id"]] = {"name": c["snippet"].get("title", ""), "subs": None if s.get("hiddenSubscriberCount") else int(s.get("subscriberCount", 0) or 0),
                                  "videos": int(s.get("videoCount", 0) or 0), "views": int(s.get("viewCount", 0) or 0), "born": c["snippet"]["publishedAt"][:10]}
        for v in vs:
            sn = v["snippet"]; pub = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
            rows.append({"id": v["id"], "title": sn["title"], "ch": sn["channelId"], "views": int(v["statistics"].get("viewCount", 0) or 0),
                         "age": (now - pub).days, "s": W.iso_dur(v["contentDetails"].get("duration")), "en": W.is_english(sn)})
    return rows


def run(plan, res, key, now, save):
    units = Units(res, plan.get("max_units", 1500)); chans = res.setdefault("channel_info", {})
    for topic, seeds in plan.get("suggest", {}).items():
        got = res.setdefault("suggest", {}).setdefault(topic, {})
        for s in seeds:
            if s in got: continue
            try: got[s] = suggest(s); time.sleep(0.4)
            except Exception as e: print("suggest", s, str(e)[:120])
    for topic, article in plan.get("wiki", {}).items():
        if topic in res.setdefault("wiki", {}): continue
        try: res["wiki"][topic] = {"article": article, "views_90d": wiki(article, now.date())}; time.sleep(2)
        except Exception as e: print("wiki", article, str(e)[:120])
    save()
    try:
        for q in plan.get("searches", []):
            if q["name"] in res.setdefault("searches", {}): continue
            units.spend(100)
            p = dict(part="id", q=q["q"], type="video", order=q.get("order", "relevance"), maxResults=50, regionCode="US", relevanceLanguage="en", key=key,
                     publishedAfter=(now - dt.timedelta(days=q.get("days", 365))).strftime("%Y-%m-%dT%H:%M:%SZ"))
            if q.get("dur"): p["videoDuration"] = q["dur"]
            try: ids = [i["id"]["videoId"] for i in W.get("search", **p).get("items", []) if i.get("id", {}).get("videoId")]
            except Budget: raise
            except Exception as e: print("search", q["name"], str(e)[:200]); save(); continue  # units stay counted
            res["searches"][q["name"]] = {**q, "at": now.isoformat(timespec="minutes"), "rows": details(ids, key, units, chans, now)}; save()
        for c in plan.get("channels", []):
            if c in res.setdefault("uploads", {}): continue
            try:
                units.spend(1)
                items = W.get("playlistItems", part="contentDetails", playlistId="UU" + c[2:], maxResults=50, key=key).get("items", [])
                res["uploads"][c] = details([i["contentDetails"]["videoId"] for i in items], key, units, chans, now)
            except Budget: raise
            except Exception as e: print("channel", c, str(e)[:120]); res["uploads"][c] = []
        save()
    except Budget as e:
        print("::warning::stopped at the unit limit:", e); save()
    print(f"units used in this results file: {res.get('units', 0)} of {units.limit}")


def main():
    f = DIR / "results.json"; res = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    save = lambda: f.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")).replace('{"id"', '\n{"id"') + "\n", encoding="utf-8")
    run(json.loads((DIR / "plan.json").read_text(encoding="utf-8")), res, os.environ["YT_API_KEY"], dt.datetime.now(dt.timezone.utc), save)


if __name__ == "__main__":
    main()
