"""Study the best-performing quiz Shorts (real videos, not blog advice) -> research/quiz-study/.

  python tools/quiz_study.py pick   (GitHub Actions, env YT_API_KEY): 8 quiz searches, last 30 days, Shorts <= 3 min,
        ranked by views and views per subscriber, max 2 per channel -> targets.json + thumbnails (~900 quota units).
  python tools/quiz_study.py grab   (Jacob's PC: GitHub runners get "confirm you're not a bot" from yt-dlp):
        downloads each target at 480p, writes <id>.jpg contact sheet (tools/contact_sheet.py) and adds measured
        numbers to study.json: duration, first audio, LUFS, cuts per 10 s, spoken words (faster-whisper if installed).
Then one reader compares the sheets + numbers with our renders and updates docs/quiz-design.md.
"""
import datetime as dt, json, os, subprocess, sys, tempfile
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "quiz-study"
YT = "https://www.googleapis.com/youtube/v3/"
QUERIES = ["quiz", "trivia quiz", "guess the flag", "emoji quiz", "general knowledge quiz", "only 1% can answer",
           "geography quiz", "odd one out quiz"]
N = 24


def get(path, **p):
    j = requests.get(YT + path, params=dict(p, key=os.environ["YT_API_KEY"]), timeout=30).json()
    if "error" in j: raise RuntimeError(j["error"].get("message", "")[:200])
    return j


def secs(s):
    import re
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def pick():
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = {}
    for q in QUERIES:
        for it in get("search", part="snippet", q=q + " #shorts", type="video", videoDuration="short", order="viewCount",
                      publishedAfter=after, regionCode="US", relevanceLanguage="en", maxResults=50)["items"]:
            ids.setdefault(it["id"]["videoId"], q)
    vids, keys = [], list(ids)
    for i in range(0, len(keys), 50):
        vids += get("videos", part="snippet,statistics,contentDetails", id=",".join(keys[i:i + 50]))["items"]
    chans = {}
    cids = list({v["snippet"]["channelId"] for v in vids})
    for i in range(0, len(cids), 50):
        for c in get("channels", part="statistics", id=",".join(cids[i:i + 50]))["items"]:
            chans[c["id"]] = int(c["statistics"].get("subscriberCount") or 0)
    rows = []
    for v in vids:
        d = secs(v["contentDetails"]["duration"]); s = v["snippet"]; st = v["statistics"]
        if not d or d > 180 or (s.get("defaultAudioLanguage") or "en")[:2] != "en": continue
        views, subs = int(st.get("viewCount", 0)), chans.get(s["channelId"], 0)
        rows.append({"id": v["id"], "query": ids[v["id"]], "title": s["title"], "channel": s["channelTitle"], "subs": subs,
                     "views": views, "likes": int(st.get("likeCount", 0)), "comments": int(st.get("commentCount", 0)),
                     "per_sub": round(views / max(subs, 1000), 1), "duration": d, "published": s["publishedAt"][:10]})
    # half by raw views (what big channels prove), half by views per subscriber (what wins without an audience)
    by_views = sorted(rows, key=lambda r: -r["views"]); by_ratio = sorted(rows, key=lambda r: -r["per_sub"])
    out, per_chan = [], {}
    for r in [x for pair in zip(by_views, by_ratio) for x in pair]:
        if any(o["id"] == r["id"] for o in out) or per_chan.get(r["channel"], 0) >= 2: continue
        per_chan[r["channel"]] = per_chan.get(r["channel"], 0) + 1; out.append(r)
        if len(out) >= N: break
    OUT.mkdir(parents=True, exist_ok=True)
    for r in out:
        b = requests.get(f"https://i.ytimg.com/vi/{r['id']}/hqdefault.jpg", timeout=20)
        if b.status_code == 200: (OUT / f"{r['id']}-thumb.jpg").write_bytes(b.content)
    (OUT / "targets.json").write_text(json.dumps({"picked": dt.date.today().isoformat(), "videos": out}, indent=1))
    print(f"{len(out)} targets of {len(rows)} quiz Shorts")


def grab():
    sys.path.insert(0, str(ROOT / "tools")); import contact_sheet as cs
    t = json.loads((OUT / "targets.json").read_text()); done = 0
    for r in t["videos"]:
        if r.get("sheet"): continue
        tmp = Path(tempfile.mkdtemp())
        p = subprocess.run(["yt-dlp", "-q", "--no-warnings", "-f", "bv*[height<=480]+ba/b[height<=480]/worst",
                            "-o", str(tmp / "v.%(ext)s"), f"https://www.youtube.com/shorts/{r['id']}"], capture_output=True, text=True, timeout=300)
        f = next((x for x in tmp.glob("v.*") if x.suffix not in (".part", ".ytdl")), None)
        if not f: r["error"] = (p.stderr or "no file").strip()[-160:]; continue
        r.update(cs.sheet(f, OUT / f"{r['id']}.jpg", [0, 0.5, 1, 2, 3, 5, 8, 12, 16, 20, 25, 30, 40, 50, 60, 75], 240))
        o = subprocess.run(["ffmpeg", "-i", str(f), "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        r["cuts_per_10s"] = round(o.count("pts_time:") / max(r["duration"], 1) * 10, 1)
        try:
            from faster_whisper import WhisperModel
            segs, _ = WhisperModel("tiny", device="cpu", compute_type="int8").transcribe(str(f), vad_filter=True)
            txt = " ".join(s.text.strip() for s in segs).strip()
            r["transcript"] = txt[:1500]; r["words_per_s"] = round(len(txt.split()) / max(r["duration"], 1), 2)
        except Exception as e:
            r["transcript_error"] = str(e)[:80]
        r["sheet"] = f"{r['id']}.jpg"; done += 1
        (OUT / "targets.json").write_text(json.dumps(t, indent=1))
    print(f"{done} new sheets; {sum(1 for r in t['videos'] if r.get('sheet'))}/{len(t['videos'])} total")


if __name__ == "__main__":
    {"pick": pick, "grab": grab}[sys.argv[1]]()
