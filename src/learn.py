"""Learning loop: real YouTube views -> Thompson-sampling weights for each creative choice.

state/videos.json  : [{id, published, arms:{category,hook,voice,theme,thumb_style}}]  (written by upload_youtube.py)
state/weights.json : {dimension: {option: [n, mean_log_views, var]}}       (written here, read by choose())
"""
import datetime as dt, json, math, os, random, re
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ["quiz", "facts", "motivation", "facts_es", "facts_pt", "facts_fr", "facts_de", "facts_hi", "motivation_es", "quiz_es", "facts_ja", "motivation_pt", "facts_psych", "quiz_pt"]
# long-form lives in state/videos_<ch>_long.json: score it too, so its arms (thumb_style, lq_len, lf_len, format) learn
LONG = ["quiz_long", "facts_long"]


def sp(name, channel="quiz"):
    """state file for a channel; the quiz channel keeps the original names."""
    return ROOT / "state" / (f"{name}.json" if channel == "quiz" else f"{name}_{channel}.json")


VIDS, WEIGHTS = sp("videos"), sp("weights")
MIN_AGE_H, EXPLORE = 48, 0.15  # judge a video after 48 h; 15% pure exploration
# quiz channel "format" arm: untested formats get 2 tries each first, then Thompson sampling + EXPLORE
QUIZ_FORMATS = ["trivia", "flags", "emoji", "thisorthat", "genius", "fakeflag", "listfill"]


def choose(options: dict, rng=random, channel="quiz") -> dict:
    """Pick one option per dimension. Untested options are tried first, then Thompson sampling."""
    W = sp("weights", channel)
    w = json.loads(W.read_text()) if W.exists() else {}
    pick = {}
    for dim, opts in options.items():
        stats = w.get(dim, {})
        untested = [o for o in opts if stats.get(o, [0])[0] < 2]
        if untested or rng.random() < EXPLORE:
            pick[dim] = rng.choice(untested or opts); continue
        prior = sum(s[1] for s in stats.values()) / len(stats)
        def draw(o):
            n, mean, var = stats[o]
            return rng.gauss((mean * n + prior) / (n + 1), math.sqrt((var or 1.0) / (n + 1)))
        pick[dim] = max(opts, key=draw)
    return pick


def sync_channel(key, vids, channel="quiz"):
    """Find manually uploaded videos on the channel and link them to what we made via '(Ep N)' in the title,
    or via the exact title (quiz titles no longer carry '(Ep N)')."""
    cfg = ROOT / "state/config.json"; made_p = sp("made", channel)
    if not made_p.exists(): return vids
    handle = json.loads(cfg.read_text()).get("youtube_handle") if channel == "quiz" and cfg.exists() else None
    made = {m["ep"]: m for m in json.loads(made_p.read_text())}
    by_title = {m["title"].strip(): ep for ep, m in made.items()}
    api = "https://www.googleapis.com/youtube/v3/"
    # channel id from one of our own uploads (survives handle renames), else from the handle
    q = {"part": "contentDetails", "key": key}
    own = [v["id"] for v in vids][:1]
    if own:
        sn = requests.get(api + "videos", params={"part": "snippet", "id": own[0], "key": key}, timeout=30).json().get("items", [])
        if sn: q["id"] = sn[0]["snippet"]["channelId"]
    if "id" not in q:
        if not handle: return vids
        q["forHandle"] = handle
    ch = requests.get(api + "channels", params=q, timeout=30).json()
    if not ch.get("items"): print("channel not found:", handle); return vids
    plist = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    known, token = {v["id"] for v in vids}, None
    for _ in range(10):  # up to 500 latest uploads
        r = requests.get(api + "playlistItems", params={"part": "snippet", "playlistId": plist, "maxResults": 50,
                         "pageToken": token, "key": key}, timeout=30).json()
        for it in r.get("items", []):
            sn = it["snippet"]; vid = sn["resourceId"]["videoId"]
            m = re.search(r"\(Ep (\d+)\)", sn["title"])
            ep = int(m.group(1)) if m else by_title.get(sn["title"].strip())
            if vid in known or ep not in made: continue
            vids.append({"id": vid, "published": sn["publishedAt"].replace("Z", "+00:00"),
                         "arms": made[ep]["arms"], "ep": ep}); known.add(vid)
        token = r.get("nextPageToken")
        if not token: break
    return vids


def watch_minutes(channel):
    """Latest long-form watch minutes per video from report.py (state/report_history.json "_watch_<ch>"), or {}."""
    try:
        h = json.loads((ROOT / "state" / "report_history.json").read_text())
        for d in sorted(h, reverse=True):
            if h[d].get("_watch_" + channel): return h[d]["_watch_" + channel]
    except Exception as e: print(f"[{channel}] watch minutes unavailable: {str(e)[:100]}")
    return {}


def update(channel="quiz"):
    key = os.environ["YT_API_KEY"]; VIDS, WEIGHTS = sp("videos", channel), sp("weights", channel)
    vids = json.loads(VIDS.read_text()) if VIDS.exists() else []
    vids = sync_channel(key, vids, channel)
    print(f"[{channel}] tracked videos:", len(vids))
    if not vids: return
    now = dt.datetime.now(dt.timezone.utc)
    ripe = [v for v in vids if (now - dt.datetime.fromisoformat(v["published"])).total_seconds() > MIN_AGE_H * 3600]
    views, raw = {}, {}
    for i in range(0, len(ripe), 50):
        ids = ",".join(v["id"] for v in ripe[i:i + 50])
        r = requests.get("https://www.googleapis.com/youtube/v3/videos",
                         params={"part": "statistics", "id": ids, "key": key}, timeout=30).json()
        for it in r.get("items", []):
            s = it["statistics"]
            raw[it["id"]] = int(s.get("viewCount", 0))  # kept for the hit rule (>= 3x channel median) and audits
            # reward: log views, bonus for engagement (likes+comments drive the Shorts feed)
            views[it["id"]] = math.log1p(int(s.get("viewCount", 0))) + 2 * (int(s.get("likeCount", 0)) + 3 * int(s.get("commentCount", 0))) / max(1, int(s.get("viewCount", 1)))
    # long-form: reward = log watch minutes (the YPP goal) once report.py has them; videos without minutes yet are skipped
    watch = watch_minutes(channel) if channel.endswith("_long") else {}
    if watch: print(f"[{channel}] reward = log watch minutes ({len(watch)} videos)")
    acc = {}
    for v in ripe:
        if v["id"] not in views: continue
        v["views"] = raw.get(v["id"], 0)
        if watch:
            if v["id"] not in watch: continue
            v["watch_min"] = watch[v["id"]]; v["reward"] = round(math.log1p(watch[v["id"]]), 3)
        else: v["reward"] = round(views[v["id"]], 3)
        for dim, opt in v["arms"].items():
            acc.setdefault(dim, {}).setdefault(opt, []).append(v["reward"])
    w = {d: {o: [len(r), sum(r) / len(r), (sum((x - sum(r) / len(r)) ** 2 for x in r) / (len(r) - 1)) if len(r) > 1 else 1.0]
             for o, r in opts.items()} for d, opts in acc.items()}
    WEIGHTS.write_text(json.dumps(w, indent=1)); VIDS.write_text(json.dumps(vids, indent=1))
    try:
        import hits; hits.update(channel, vids, now)
    except Exception as e: print(f"[{channel}] hits update failed: {e}")
    for d, opts in w.items():
        best = max(opts.items(), key=lambda kv: kv[1][1])
        print(f"{d:9} best={best[0]!r} (n={best[1][0]}, score={best[1][1]:.2f})")


if __name__ == "__main__":
    for ch in CHANNELS:
        update(ch)
    for ch in LONG:
        try: update(ch)  # fail soft: never block the Shorts weights
        except Exception as e: print(f"[{ch}] long-form update failed: {e}")
