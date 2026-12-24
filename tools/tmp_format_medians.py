"""One-off: official API only, hard cap in units. Writes out.json (public numbers) for a study of formats."""
import json, os, datetime as dt, requests
K, CAP, used = os.environ["YT_API_KEY"], 480, 0
now = dt.datetime.now(dt.timezone.utc)
ago = lambda d: (now - dt.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
out = {"search": {}, "channels": {}, "videos": {}, "errors": []}

def get(path, cost=1, **p):
    global used
    if used + cost > CAP: out["errors"].append(f"cap reached before {path}"); return {}
    used += cost
    r = requests.get(f"https://www.googleapis.com/youtube/v3/{path}", params={**p, "key": K}, timeout=30)
    if r.status_code != 200:
        out["errors"].append(f"{path} {r.status_code} {(r.json().get('error') or {}).get('message', '')[:120] if 'json' in r.headers.get('content-type', '') else ''}"); return {}
    return r.json()

def videos(ids):
    ids = [i for i in dict.fromkeys(ids) if i not in out["videos"]]
    for a in range(0, len(ids), 50):
        for x in get("videos", part="snippet,statistics,contentDetails,status", id=",".join(ids[a:a + 50])).get("items", []):
            s = x["snippet"]
            out["videos"][x["id"]] = dict(t=s["title"], c=s["channelTitle"], cid=s["channelId"], p=s["publishedAt"], d=s.get("description", "")[:400], tags=s.get("tags", [])[:15],
                lang=s.get("defaultAudioLanguage"), dur=x["contentDetails"]["duration"], rating=x["contentDetails"].get("contentRating"), st=x["statistics"])

def channel(**by):
    for x in get("channels", part="snippet,statistics,contentDetails", **by).get("items", []):
        out["channels"][x["id"]] = dict(n=x["snippet"]["title"], st=x["statistics"], p=x["snippet"]["publishedAt"], up=x["contentDetails"]["relatedPlaylists"]["uploads"])

S = {
 "drunk": dict(q="you're drunk 3d animation", order="viewCount", publishedAfter=ago(120)),
 "swear": dict(q="uncensored dark humor 3d animation story", order="viewCount", publishedAfter=ago(60)),
 "button": dict(q="every time you press the button 3d animation", order="viewCount", publishedAfter=ago(60)),
 "cohort": dict(q="3d animation story why he", order="date", publishedAfter=ago(12), publishedBefore=ago(7)),
}
for k, p in S.items():
    r = get("search", 100, part="snippet", type="video", videoDuration="short", relevanceLanguage="en", maxResults=50, **p)
    out["search"][k] = [i["id"]["videoId"] for i in r.get("items", [])]
    videos(out["search"][k])
seen = ["M-9gGrKkp9w", "63yigY5EG0o", "dJGunKkgofo", "NKMqn4BSqj4"]
videos(seen)
channel(forHandle="@SheerIrony")
cids = {out["videos"][i]["cid"] for i in seen if i in out["videos"]}
first = lambda k, n: list(dict.fromkeys(out["videos"][i]["cid"] for i in out["search"][k] if i in out["videos"]))[:n]
cids |= set(first("drunk", 6) + first("swear", 6) + first("button", 6))
if cids: channel(id=",".join(list(cids)[:50]))
for cid, c in list(out["channels"].items()):
    if int(c["st"].get("videoCount", 0)) < 4: continue
    c["ids"] = [i["contentDetails"]["videoId"] for i in get("playlistItems", part="contentDetails", playlistId=c["up"], maxResults=50).get("items", [])]
    videos(c["ids"])
out["units"] = used
json.dump(out, open("out.json", "w"))
print("units", used, "videos", len(out["videos"]), "channels", len(out["channels"]), "errors", out["errors"])
assert out["videos"], "nothing came back"
