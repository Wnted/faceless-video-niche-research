"""Daily winners research -> state/winners/<date>.json (keeps the last 30 days).

0. Weekly cohort (cohort()): for five queries, ordinary videos 7-14 days old from channels under 10k subs, by upload date
   and not by views. That is what a normal upload gets; everything in 1 is a list of winners. Quota stays the same: on
   cohort day five searches for parked languages are skipped.
1. YouTube Data API (env YT_API_KEY): top Shorts (and a few long-form searches) of the last 7 days for each of our
   niches + neighbour niches. Per video: views, views/hour, views/subscriber, duration, title, channel size,
   channel upload rhythm (videos/day over channel life). Budget: 23 lists + 2 strategy searches (100 units each)
   + 2 units per list => 2,546 units/day. Three lists (stoic quotes, ai, facts_de) were taken out on 2026-12-24: all three
   for paused channels or none of ours, medians 3,920, 1,606 and 50,518 that day. Their 306 units pay for src/scroller.py: never raise one alone.
2. yt-dlp: auto-captions of the top 20 outlier Shorts (views/sub highest, small channels first) -> hook (first ~3 s),
   word count, ending. Fail soft (GitHub runners are sometimes bot-checked).
3. TikTok Creative Center trending hashtags (public page via playwright), fail soft.

python src/winners.py            -> collect + print the top outliers
python src/winners.py --cohort-only -> only the cohort (~510 units), printed and merged into today's file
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
    ("quiz", "trivia quiz", "US", "en"),
    ("facts_es", "datos curiosos", "MX", "es"),
    ("facts_pt", "curiosidades", "BR", "pt"),
    ("facts_fr", "le saviez-vous", "FR", "fr"),
    ("facts_ja", "雑学", "JP", "ja"),
    ("motivation_es", "motivación frases", "MX", "es"),
    ("motivation_pt", "motivação", "BR", "pt"),
    # neighbours
    ("space", "space facts", "US", "en"),
    ("history", "history facts", "US", "en"),
    ("animals", "animal facts", "US", "en"),
    ("money", "money facts finance", "US", "en"),
    ("tech", "tech facts", "US", "en"),
    ("body", "human body facts", "US", "en"),
    ("what if", "what if", "US", "en"),
    ("geography", "geography facts", "US", "en"),
]
LONG = [
    ("facts long", "facts documentary", "US", "en"),
    ("sleep space long", "space documentary for sleep", "US", "en"),
    ("psychology long", "psychology explained", "US", "en"),
    ("quiz long", "trivia quiz long", "US", "en"),
]
TOP25 = "median of the 25 most viewed"  # NOT a normal result: the search is sorted by views
# titles that only look on-topic: game maps, battle simulations, find-it puzzles, quiz books, button games
_GAMES = r"\b(gta|minecraft|roblox|fortnite|pubg|bgmi|free ?fire|call of duty|cod|warzone|valorant|brawl stars|clash|among us|gaming|gameplay|gamer|esports)\b"
_SIMS = r"\bround \d+|\bfights? (for|over|against)\b|\bbattle|\bmarbles?\b|\bsimulat(ion|or)\b"
_FIND = r"\bfind (all|the|this|it|\d)|\bodd (one|emoji)|\bspot the\b|\bfind\b.*\bamong\b|emoj[iy] ?find"
# cohort: (name, query, videoDuration, seconds min/max, on-topic words in title/description/tags, off-topic words in title, views bar)
COHORT_SUBS, COHORT_EVERY_D = 10_000, 7
COHORT = [
    ("sleep/space long-form", "space documentary for sleep", "long", (1200, 10**6), r"sleep|space|universe|planet|galax|cosmos|astronom|solar system|black hole", _GAMES, 500),
    ("map Shorts", "geography map #shorts", "short", (1, 180), r"\bmaps?\b|geograph|\bcountr(y|ies)\b|\bborders?\b|\bcapitals?\b(?! one)|\bcontinents?\b", "|".join((_GAMES, _SIMS, _FIND)), 1000),
    ("space Shorts", "space facts #shorts", "short", (1, 180), r"space|planet|universe|galax|\bstars?\b|\bmoon\b|\bsun\b|nasa|astronom|black hole|cosmos", _GAMES, 1000),
    ("emoji/flag quiz Shorts", "emoji quiz | flag quiz #shorts", "short", (1, 180), r"(emoji|flag).*(quiz|guess|riddle|challenge)|(quiz|guess|riddle|challenge).*(emoji|flag)", _FIND, 1000),
    ("quiz long-form", "trivia quiz questions and answers", "medium", (240, 1200), r"quiz|trivia", r"quiz book|choose one|would you rather|\byes\b\W*or\W*\bno\b", 500),
]
COHORT_SKIPS = {"facts_es", "facts_pt", "facts_fr", "motivation_es", "motivation_pt"}  # parked channels: 5 searches swapped for 5


def iso_dur(s):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    d, h, mi, se = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + se


def thumb_url(sn):
    t = sn.get("thumbnails") or {}
    for k in ("maxres", "standard", "high", "medium", "default"):
        if t.get(k, {}).get("url"): return t[k]["url"]
    return ""


def chapters(desc):
    return [l.strip()[:80] for l in desc.splitlines() if re.match(r"\s*\(?\d{1,2}:\d{2}", l)][:20]


def get(path, **params):
    r = requests.get(YT + path, params=params, timeout=30)
    j = r.json()
    if "error" in j:
        raise RuntimeError(j["error"].get("message", "api error")[:200])
    return j


_INDIC = re.compile(r"[\u0900-\u0DFF]")  # Devanagari .. Sinhala (Hindi, Bengali, Telugu, Tamil, ...)
_HINGLISH = re.compile(r"(?i)\b(hindi|hindishorts|kya|hai|nahi|kaise|kyun|aap|jaante|dekhiye|haathi|samundar|neet|upsc|india|indian|rbi|khan sir|divyakirti|bollywood|duniya|sabse|wale|jaanwar|bhai|kaise|pehle|nikalne|nhi|nahin|sirf|hota|hoti|ladki|ladka|chakkar|insaano|zindagi|bhajan|jayakishori\w*)\b")


def guess_lang(title, desc, lang):
    """Audio language from the API is often missing; Hindi/Indian videos tagged 'en' polluted the outliers (2026-12-19)."""
    t = (title or "") + " " + (desc or "")
    if _INDIC.search(t) or len(_HINGLISH.findall(t)) >= 1:
        return "hi"
    return lang


def collect(key, specs, short, now, units):
    after = (now - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out, chan_cache = {}, {}
    for niche, q, region, lang in specs:
        if units[0] > 2600:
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
                             "lang": guess_lang(v["snippet"]["title"], v["snippet"].get("description"),
                                                v["snippet"].get("defaultAudioLanguage") or lang),
                             "desc": (v["snippet"].get("description") or "")[:300],
                             "chapters": chapters(v["snippet"].get("description") or ""),
                             "thumb": thumb_url(v["snippet"])})
            rows.sort(key=lambda r: -r["views"])
            views = [r["views"] for r in rows]
            small = [r for r in rows if r["subs"] < 100_000]
            out[niche] = {"query": q, "region": region, "n": len(rows),
                          TOP25: int(st.median(views)) if views else 0,
                          "small_channel_n": len(small),
                          "small_channel_median_of_top25": int(st.median([r["views"] for r in small])) if small else 0,
                          "median_duration_s": int(st.median([r["duration_s"] for r in rows])) if rows else 0,
                          "videos": rows}
        except Exception as e:
            out[niche] = {"error": str(e)[:200]}
    return out


_FOREIGN = re.compile(r"(?i)\b(el|los|las|una|para|con|del|está|qué|como|você|não|uma|para|dos|quel|les|des|est|avec|und|der|das|ist|nicht|che|della|sono|yang|dan|ini|untuk|adalah|nedir|için|anong|ang|mga)\b")


def is_english(sn):
    """Declared language first (audio, then title); otherwise the title must be Latin script without Hindi/foreign words."""
    title, declared = sn.get("title", ""), sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or ""
    letters = [c for c in title if c.isalpha()]
    if letters and sum(ord(c) > 0x24F for c in letters) / len(letters) > 0.1: return False
    if guess_lang(title, sn.get("description"), "en") == "hi" or re.search(r"(?i)hindi|telugu|tamil|malayalam|kannada|bangla|urdu|español|deutsch", title): return False
    if declared and declared != "zxx": return declared.lower().startswith("en")
    return len(_FOREIGN.findall(title)) < 2


def cohort_stats(rows, bar):
    v = sorted(r["views"] for r in rows)
    if not v: return {"n": 0}
    q = st.quantiles(v, n=4, method="inclusive") if len(v) > 1 else [v[0]] * 3
    spk = [r["subs_per_1k_lifetime_views"] for r in rows if r["subs_per_1k_lifetime_views"] is not None]
    per_channel = {r["channel_id"]: r["channel_videos"] for r in rows}
    return {"n": len(v), "median": round(q[1]), "p75": round(q[2]), "bar": bar, "share_above_bar": round(sum(x > bar for x in v) / len(v), 3),
            "channels": len(per_channel), "median_channel_videos": round(st.median(per_channel.values())),
            "median_subs_per_1k_lifetime_views": round(st.median(spk), 1) if spk else None}


def cohort(key, now, units):
    """{name: {query, found, dropped, n, median, p75, share_above_bar, ..., videos}}. ~102 units per query, fails soft per query.
    Limits: one search page (max 50, newest first, so mostly 7-8 days old) and YouTube's search picks what is in it."""
    iso = lambda d: (now - dt.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {}
    for name, q, vd, (lo, hi), topic, off, bar in COHORT:
        try:
            units[0] += 100
            s = get("search", part="id", q=q, type="video", videoDuration=vd, order="date", publishedAfter=iso(14), publishedBefore=iso(7),
                    maxResults=50, regionCode="US", relevanceLanguage="en", key=key)
            ids = [i["id"]["videoId"] for i in s.get("items", []) if i.get("id", {}).get("videoId")]
            drop, rows = {"length": 0, "language": 0, "off_topic": 0, "channel_size": 0}, []
            off_titles = []
            if ids:
                units[0] += 1
                vs = get("videos", part="statistics,contentDetails,snippet", id=",".join(ids), key=key)["items"]
                units[0] += 1
                chans = {c["id"]: c["statistics"] for c in get("channels", part="statistics", id=",".join(sorted({v["snippet"]["channelId"] for v in vs})),
                                                               maxResults=50, key=key).get("items", [])}
                for v in vs:
                    sn, c = v["snippet"], chans.get(v["snippet"]["channelId"], {})
                    dur, subs, life = iso_dur(v["contentDetails"].get("duration")), int(c.get("subscriberCount") or 0), int(c.get("viewCount") or 0)
                    text = " ".join([sn.get("title", ""), (sn.get("description") or "")[:300], " ".join(sn.get("tags") or [])])
                    why = "length" if not lo <= dur <= hi else "language" if not is_english(sn) else "off_topic" if not re.search(topic, text, re.I | re.S) or re.search(off, sn.get("title", ""), re.I) \
                        else "channel_size" if not c or c.get("hiddenSubscriberCount") or subs >= COHORT_SUBS or "viewCount" not in v["statistics"] else ""
                    if why:
                        drop[why] += 1
                        if why == "off_topic": off_titles.append(sn.get("title", ""))
                        continue
                    rows.append({"id": v["id"], "title": sn["title"], "views": int(v["statistics"]["viewCount"]), "duration_s": dur, "published": sn["publishedAt"],
                                 "channel": sn.get("channelTitle", ""), "channel_id": sn["channelId"], "subs": subs, "channel_videos": int(c.get("videoCount") or 0),
                                 "subs_per_1k_lifetime_views": round(subs * 1000 / life, 1) if life else None})
            out[name] = {"query": q, "found": len(ids), "dropped": drop, "off_topic_titles": off_titles, **cohort_stats(rows, bar), "videos": sorted(rows, key=lambda r: -r["views"])}
        except Exception as e:
            out[name] = {"query": q, "error": str(e)[:200]}
    return out


def cohort_due(today):
    """True when no saved day of the last week holds a cohort with results."""
    for f in OUT.glob("*.json"):
        try:
            if 0 <= (dt.date.fromisoformat(today) - dt.date.fromisoformat(f.stem)).days < COHORT_EVERY_D \
                    and any("n" in x for x in (json.loads(f.read_text(encoding="utf-8")).get("cohort") or {}).values()): return False
        except ValueError: pass
    return True


def print_cohort(c):
    if not c: return
    print(f"cohort: ordinary uploads, 7-14 days old, English, channels under {COHORT_SUBS:,} subs (a normal result; the lists above are winners). Newest first, so mostly one or two upload days.\n"
          "  Topic fit is a word list, so numbers are rough: look at the titles before quoting one.")
    for k, v in c.items():
        if "error" in v: print(f"  {k:24} ERROR {v['error']}"); continue
        if not v["n"]: print(f"  {k:24} n=0 of {v['found']} found, dropped {v['dropped']}"); continue
        print(f"  {k:24} n={v['n']:<3} median {v['median']:>6,}  p75 {v['p75']:>7,}  above {v['bar']:,}: {v['share_above_bar']:.0%}  "
              f"subs per 1k lifetime views {v['median_subs_per_1k_lifetime_views']}  videos per channel {v['median_channel_videos']}  "
              f"({v['found']} found, dropped {v['dropped']})")
        for r in v["videos"]:  # all of them: the top ones move the numbers, and the log is the only place to check topic fit
            print(f"      {r['views']:>7,} views  {r['subs']:>5,} subs  {r['duration_s']:>5}s  {r['published'][:10]}  {r['title'][:80]}")
        for t in v.get("off_topic_titles", []): print(f"      off topic, not counted: {t[:80]}")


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
    rows = [dict(r, niche=k) for k, v in shorts.items() for r in v.get("videos", [])
            if r["views"] >= 20_000 and not (r.get("lang") or "").startswith("hi")]  # never Hindi
    rows.sort(key=lambda r: -(min(r["views_per_sub"], 500) * (r["views"] ** 0.5)))
    seen, pick = set(), []
    for r in rows:
        if r["channel"] in seen: continue
        seen.add(r["channel"]); pick.append(r)
        if len(pick) >= n: break
    return pick


# ---------------------------------------------------------------- watch (frames, transcript, cuts) ----
RPM = {"en": 1.0, "de": 0.8, "ja": 0.8, "fr": 0.6, "es": 0.3, "pt": 0.3, "hi": 0.05}
WATCH = ROOT / "watch"
_whisper = []


def money_score(v, long=False):
    rpm = RPM.get((v.get("lang") or "en")[:2], 0.5)
    return round(v.get("views", 0) * rpm * (10 if long else 1) * min(v.get("views_per_sub", 0), 50) / 50)


def run(cmd, timeout=120):
    return subprocess.run(cmd, timeout=timeout, capture_output=True, text=True)


def transcribe(path):
    if not _whisper:
        from faster_whisper import WhisperModel
        _whisper.append(WhisperModel("tiny", device="cpu", compute_type="int8"))
    segs, _ = _whisper[0].transcribe(str(path), vad_filter=True)
    return " ".join(s.text.strip() for s in segs).strip()


def frame_diff(a, b):
    from PIL import Image, ImageChops
    x, y = Image.open(a).convert("L").resize((64, 64)), Image.open(b).convert("L").resize((64, 64))
    d = ImageChops.difference(x, y)
    return round(sum(d.getdata()) / (64 * 64 * 255), 3)


def analyse(vid, d, src, long=False, audio_only=False):
    """frames + transcript + cuts for one downloaded file. Each part fails soft."""
    r = {}
    try:
        dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)]).stdout.strip() or 0)
    except Exception:
        dur = 0
    r["duration"] = round(dur, 1)
    if not audio_only:
        try:
            run(["ffmpeg", "-y", "-v", "error", "-t", "3", "-i", str(src), "-vf", "fps=4,scale=360:-2", "-start_number", "1", str(d / "f%02d.jpg")])
            run(["ffmpeg", "-y", "-v", "error", "-ss", "3", "-i", str(src), "-vf", "fps=1/2,scale=360:-2", "-start_number", "13", str(d / "f%02d.jpg")])
            frames = sorted(d.glob("f*.jpg"))
            if len(frames) >= 2 and not long:
                r["loop_end"] = frame_diff(frames[0], frames[-1])  # 0 = identical, small = seamless loop
        except Exception as e:
            r["frames_error"] = str(e)[:80]
        try:
            o = run(["ffmpeg", "-i", str(src), "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"], 180).stderr
            cuts = o.count("pts_time:")
            r["cuts"] = cuts
            r["cuts_per_10s"] = round(cuts / max(dur, 1) * 10, 1)
        except Exception:
            pass
    try:
        r["transcript"] = transcribe(src)[:3000]
    except Exception as e:
        r["transcript_error"] = str(e)[:80]
    return r


def dl(url, dest, long=False, audio=False):
    """plain yt-dlp, no cookies/proxies/client tricks. Returns file path or error string."""
    base = str(dest / "video.%(ext)s")
    cmd = ["yt-dlp", "--quiet", "--no-warnings", "--no-playlist", "-o", base,
           "-f", "bestaudio" if audio else "bv*[height<=480]+ba/b[height<=480]/worst"]
    if long: cmd += ["--download-sections", "*0-300" if audio else "*0-60", "--force-keyframes-at-cuts"]
    cmd.append(url)
    p = run(cmd, 240)
    f = next((x for x in dest.glob("video.*") if x.suffix not in (".part", ".ytdl")), None)
    return (f, "") if f else (None, (p.stderr or "no file").strip().splitlines()[-1][:160] if (p.stderr or "").strip() else "no file")


def save_thumb(url, d):
    if not url: return False
    try:
        b = requests.get(url, timeout=20)
        if b.status_code != 200 or len(b.content) < 500: return False
        (d / "thumb.jpg").write_bytes(b.content); return True
    except Exception:
        return False


def pick_long(long, n=5):
    rows = [dict(r, niche=k) for k, v in long.items() for r in v.get("videos", [])]
    rows.sort(key=lambda r: -money_score(r, True)); seen, pick = set(), []
    for r in rows:
        if r["channel"] in seen: continue
        seen.add(r["channel"]); pick.append(r)
        if len(pick) >= n: break
    return pick


STRATEGY_Q = ["faceless youtube channel income", "youtube shorts monetization revenue rpm"]


def strategy(key, units, now):
    """1-2 recent creator videos about faceless channels / YouTube revenue (transcript only)."""
    out = []
    if not key or units[0] > 2400: return out
    after = (now - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for q in STRATEGY_Q:
        try:
            units[0] += 100
            s = get("search", part="snippet", q=q, type="video", order="viewCount", publishedAfter=after,
                    maxResults=3, relevanceLanguage="en", key=key)
            for i in s.get("items", [])[:1]:
                sn = i["snippet"]
                out.append({"id": i["id"]["videoId"], "title": sn["title"], "channel": sn["channelTitle"], "thumb": thumb_url(sn),
                            "desc": (sn.get("description") or "")[:300], "views": 0, "lang": "en", "views_per_sub": 0})
        except Exception:
            pass
    return out[:2]


def watch(data, tt=None):
    """Fail soft. Returns {id: result}. Never raises."""
    res = {}
    try:
        today = data["date"]
        base = WATCH / today
        items = []  # (video dict, kind)
        items += [(v, "short") for v in data.get("outliers", [])[:20]]
        items += [(v, "long") for v in pick_long(data.get("long", {}))]
        items += [(v, "strategy") for v in data.get("strategy", [])]
        for t in ((tt or {}).get("videos") or [])[:5]:
            if t.get("url"): items.append((dict(t, id="tt" + str(t.get("id") or abs(hash(t["url"])) % 10**9)), "tiktok"))
        for v, kind in items:
            vid = v["id"]
            try:
                d = base / vid; d.mkdir(parents=True, exist_ok=True)
                long = kind == "long"
                r = {"dir": f"watch/{today}/{vid}", "kind": kind, "title": v.get("title", ""), "downloaded": False,
                     "thumbnail": save_thumb(v.get("thumb", ""), d), "money_score": money_score(v, long),
                     "views": v.get("views"), "channel": v.get("channel")}
                if v.get("chapters"): r["chapters"] = v["chapters"]
                url = v.get("url") or (f"https://www.youtube.com/shorts/{vid}" if kind == "short" else f"https://www.youtube.com/watch?v={vid}")
                f, err = dl(url, d, long=long or kind == "strategy", audio=kind == "strategy")
                if f:
                    r["downloaded"] = True
                    r.update(analyse(vid, d, f, long=long, audio_only=kind == "strategy"))
                    try: f.unlink()  # keep only frames/thumbs
                    except Exception: pass
                else:
                    r["error"] = err
                res[vid] = r
            except Exception as e:
                res[vid] = {"downloaded": False, "error": str(e)[:120]}
    except Exception as e:
        res["_error"] = {"error": str(e)[:200]}
    return res


def watch_summary(w):
    items = {k: v for k, v in w.items() if not k.startswith("_")}
    for kind in ("short", "long", "strategy", "tiktok"):
        xs = [v for v in items.values() if v.get("kind") == kind]
        if xs:
            print(f"watch {kind}: downloads ok {sum(v.get('downloaded', False) for v in xs)}/{len(xs)}, "
                  f"thumbnails ok {sum(bool(v.get('thumbnail')) for v in xs)}/{len(xs)}, "
                  f"transcripts ok {sum(bool(v.get('transcript')) for v in xs)}/{len(xs)}")
    errs = {}
    for v in items.values():
        if v.get("error"): errs[v["error"][:90]] = errs.get(v["error"][:90], 0) + 1
    for e, n in list(errs.items())[:5]: print(f"  blocked/err x{n}: {e}")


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
        print(f"  {k:18} {TOP25} {v[TOP25]:>10,}  small channels among them {v['small_channel_median_of_top25']:>9,}  dur {v['median_duration_s']}s")
    print_cohort(data.get("cohort"))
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
    if "--cohort-only" in sys.argv:
        f = OUT / f"{today}.json"
        data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"date": today}
        data["cohort"] = cohort(key, now, units) if key else {}
        f.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        print_cohort(data["cohort"]); print(f"quota ~{units[0]}"); return
    data = {"date": today, "collected": now.isoformat()}
    if key:
        due = cohort_due(today)
        if due: data["cohort"] = cohort(key, now, units)
        elif (OUT / f"{today}.json").exists():  # measured earlier today (--cohort-only): this run rewrites the file, keep it
            old = json.loads((OUT / f"{today}.json").read_text(encoding="utf-8"))
            if old.get("cohort"): data["cohort"] = old["cohort"]
        data["shorts"] = collect(key, [s for s in SHORTS if not (due and s[0] in COHORT_SKIPS)], True, now, units)
        data["long"] = collect(key, LONG, False, now, units)
    else:
        data["shorts"] = data["long"] = {"error": "no YT_API_KEY"}
    data["quota_units"] = units[0]
    data["outliers"] = outliers(data["shorts"]) if key else []
    data["captions"] = captions(data["outliers"]) if "--no-captions" not in sys.argv else []
    data["tiktok"] = tiktok() if "--no-tiktok" not in sys.argv else {"skipped": True}
    if "--no-watch" not in sys.argv:
        try:
            data["strategy"] = strategy(key, units, now); data["quota_units"] = units[0]
            data["watched"] = watch(data, data["tiktok"] if isinstance(data.get("tiktok"), dict) else None)
            watch_summary(data["watched"])
        except Exception as e:
            data["watched"] = {"_error": {"error": str(e)[:200]}}
    (OUT / f"{today}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    prune()
    summary(data)


if __name__ == "__main__":
    main()
