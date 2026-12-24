"""Upload a rendered video to YouTube and record it for the learning loop.
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, optional YT_PRIVACY (public|unlisted|private)."""
import datetime as dt, json, os, re, sys, time
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
sys.path.insert(0, str(Path(__file__).parent))
import yt_auth, funnel, playlists, long_uploads

ROOT = Path(__file__).resolve().parent.parent
# longform-explained.yml sets only YT_TOKEN_CHANNEL=facts: record it as facts_long, never in quiz's state/videos.json
CH = os.environ.get("CHANNEL") or (os.environ["YT_TOKEN_CHANNEL"] + "_long" if os.environ.get("YT_TOKEN_CHANNEL") else "quiz")
VIDS = ROOT / "state" / ("videos.json" if CH == "quiz" else f"videos_{CH}.json")
CHAPTER = re.compile(r"^\d{1,2}:\d{2}(:\d{2})? ", re.M)


def slot_bucket(t):
    """UTC upload-hour bucket for the 'slot' arm (same as learn.slot_bucket, kept here so uploads never import learn)."""
    lo = (t.astimezone(dt.timezone.utc).hour // 6) * 6
    return f"{lo:02d}-{lo + 5:02d}"


def credentials():
    """Newer .enc token first (it may have the youtube scope playlists need, like funnel.client()),
    YT_REFRESH_TOKEN secret as fallback when the .enc is missing or its refresh fails."""
    sec = os.environ["YT_CLIENT_SECRET"]
    mk = lambda tok: Credentials(None, refresh_token=tok, client_id=os.environ["YT_CLIENT_ID"], client_secret=sec,
                                 token_uri="https://oauth2.googleapis.com/token")  # no scopes arg: refresh returns every scope the token was granted
    try:
        enc = yt_auth.load(funnel.channel(), sec)  # token channel: quiz_long -> quiz, so long-form gets yt_quiz.enc too
    except Exception as e:
        print("::warning::.enc token not readable, using YT_REFRESH_TOKEN:", str(e)[:200]); enc = None
    if enc:
        creds = mk(enc)
        try:
            creds.refresh(Request())
            return creds
        except Exception as e:
            if not os.environ.get("YT_REFRESH_TOKEN"):
                raise
            print("::warning::.enc token refresh failed, using YT_REFRESH_TOKEN:", str(e)[:200].replace("\n", " "))
    return mk(os.environ.get("YT_REFRESH_TOKEN"))


DESC_BYTES, TAG_CHARS = 5000, 500  # YouTube answers 400 above these, and the same script would then fail again on every run
SAME_TITLE_H = 240  # a script made again after a lost state has the same title; the next long-form cron is up to 4 days later


def once_only(meta):
    """True for videos made from one script or for one holiday. Normal quizzes have new questions each time: their titles may repeat."""
    a = meta.get("arms") or {}
    return bool(meta.get("script") or a.get("script") or a.get("episode") or a.get("special") or a.get("format") == "longform_sleep")


def in_other_list(vid):
    """The Short and the long-form on one topic can share a title: a video in another state list is not a lost upload of this one."""
    lists = [json.loads(f.read_text()) for f in VIDS.parent.glob("videos*.json") if f != VIDS]
    return any(isinstance(v, dict) and v.get("id") == vid for l in lists if isinstance(l, list) for v in l)


def group_wikipedia(block):
    """"Sources: Wikipedia, Venus, https://...; NASA, ..." -> "Sources: NASA, ...; Wikipedia: Venus, ..." The article name is enough to find it."""
    if not block.startswith("Sources: "): return block
    keep, wiki = [], []
    for s in block[9:].split("; "):
        m = re.fullmatch(r"Wikipedia, (.+), https://en\.wikipedia\.org/\S+", s)
        (wiki if m else keep).append(m[1] if m else s)
    return "Sources: " + "; ".join(keep + (["Wikipedia: " + ", ".join(wiki)] if wiki else []))


def fit_desc(desc, limit=DESC_BYTES):
    """Description YouTube accepts: no < or >, at most `limit` bytes. Too long: the Wikipedia sources are named without
    their addresses; still too long: the longest block without chapters (the source list) is cut at its last whole entry. Chapters, links on top and hashtags stay."""
    desc = desc.replace("<", "").replace(">", "")
    size = lambda x: len(x.encode())
    if size(desc) > limit: desc = "\n\n".join(group_wikipedia(b) for b in desc.split("\n\n"))
    while size(desc) > limit:
        blocks = desc.split("\n\n")
        i = max((k for k in range(len(blocks)) if not CHAPTER.search(blocks[k])), key=lambda k: size(blocks[k]), default=None)
        room = size(blocks[i]) - (size(desc) - limit) - 20 if i is not None else 0
        if room < 40: return desc.encode()[:limit].decode("utf-8", "ignore")
        cut = blocks[i].encode()[:room].decode("utf-8", "ignore")
        at = max(cut.rfind("\n"), cut.rfind("; "), cut.rfind(". ") + 1, cut.rfind(", ") if "; Wikipedia: " in cut else -1)
        blocks[i] = (cut[:at] if at > room // 3 else cut.rsplit(" ", 1)[0]).rstrip(" ;,") + " (shortened)"
        desc = "\n\n".join(blocks)
    return desc


def fit_tags(tags):
    """Tags up to YouTube's 500 characters (a tag with a space or comma counts two more for its quotes)."""
    out, n = [], 0
    for t in dict.fromkeys(str(t).replace("<", "").replace(">", "").strip() for t in tags):
        n += len(t) + (2 if " " in t or "," in t else 0) + (1 if out else 0)
        if t and n <= TAG_CHARS: out.append(t)
        else: n -= len(t) + (2 if " " in t or "," in t else 0) + (1 if out else 0)
    return out


def set_thumbnail(yt, vid, path, tries=3):
    """None when the custom thumbnail is on the video, else the error text (kept on the record, shown by health.py)."""
    for i in range(tries):
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(path))).execute(); return None
        except Exception as e:
            err = str(e)[:200].replace("\n", " ")
            if "403" in err or isinstance(e, FileNotFoundError): break  # channel not verified / no picture: trying again changes nothing
            if i + 1 < tries: time.sleep(10 * (i + 1))
    return err


def latest_uploads(yt, minutes):
    """[(id, publish time, snippet)] of the channel's uploads playlist, newest first, added in the last `minutes` (2 units)."""
    up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items = [it["snippet"] for it in yt.playlistItems().list(part="snippet", playlistId=up, maxResults=50).execute().get("items", [])]
    cut = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)
    rows = [(sn["resourceId"]["videoId"], dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00")), sn) for sn in items]
    return [r for r in rows if r[1] >= cut]


LOST_QUIZ_H = 36  # catchup retries a long-form slot within 24 h, and that run can wait and render for hours


def lost_quiz(yt):
    """(id, publish time, snippet) of a quiz long-form that is on the channel but in none of our lists, or None (3 units).
    The run that uploaded it died before Save state. Titles cannot tell: the retry draws other questions and another title."""
    try:
        known = {v.get("id") for f in VIDS.parent.glob("videos*.json") for v in json.loads(f.read_text()) if isinstance(v, dict)}
        rows = [r for r in latest_uploads(yt, LOST_QUIZ_H * 60) if r[0] not in known
                and re.search(r"quiz|trivia|question", r[2].get("title", ""), re.I) and CHAPTER.search(r[2].get("description", ""))]  # a Short has no chapters
        if not rows: return None
        st = {x["id"]: x.get("status") or {} for x in yt.videos().list(part="status", id=",".join(r[0] for r in rows)).execute().get("items", [])}
        return next((r for r in rows if r[0] in st and st[r[0]].get("uploadStatus") not in ("rejected", "failed", "deleted")), None)
    except Exception as e:
        print("lost quiz lookup failed:", str(e)[:200]); return None


def adopt_lost_quiz(meta, sn):
    """meta of the video that is really on the channel: its own title and chapters. This run's arms and thumbnail belong to a video nobody will see."""
    made = VIDS.parent / "made_quiz_native.json"
    try:  # the episode list was written by this run's render
        m = json.loads(made.read_text(encoding="utf-8"))
        if CH == "quiz_long" and m and m[-1].get("title") == meta["title"]:
            m[-1].update(title=sn["title"], arms={"format": "longform_native"}); made.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    except Exception as e: print("episode list not corrected:", str(e)[:200])
    return {**{k: v for k, v in meta.items() if k not in ("thumbnail", "alt_title", "fp", "script")},
            "title": sn["title"], "description": sn.get("description", ""), "arms": {"format": "longform_native"}, "thumb_check": True}


def recent_upload(yt, title, minutes=30):
    """(id, publish time) of a video on the channel's uploads playlist with this exact title, added in the last `minutes`, or None.
    Used when the upload itself errored: the video may still exist, and an untracked ghost video is worse than a lost one.
    And before a script or long-form goes up, in case the run before uploaded it and then lost its state."""
    try:
        for vid, at, sn in latest_uploads(yt, minutes):
            if sn.get("title") == title: return vid, at
    except Exception as e:
        print("recent upload lookup failed:", str(e)[:200])
    return None


def upload(yt, body, media, tries=3):
    """Resumable upload: next_chunk retries 5x itself, plus up to `tries` resumes of the same request (never a 2nd insert)."""
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    err = None
    for i in range(tries):
        try:
            resp = None
            while resp is None:
                _, resp = req.next_chunk(num_retries=5)
            return resp
        except Exception as e:
            err = e
            print(f"::warning::upload attempt {i + 1}/{tries} failed:", str(e)[:200].replace("\n", " "))
            if i + 1 < tries:
                time.sleep(10 * (i + 1))
    hit = recent_upload(yt, body["snippet"]["title"])
    if hit:
        print("::warning::upload errored but the video is on the channel, recording it:", hit[0])
        return {"id": hit[0]}
    raise err


def nothing_new():
    """Tells the workflow that this run put no new video up, so its release and Reel steps must not post the file again."""
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write("new=false\n")


def main(meta_path):
    meta = json.loads(Path(meta_path).read_text())
    creds = credentials()
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    aff = os.environ.get("AFFILIATE_LINE", "").replace("\\n", "\n").strip()  # repo variable AFFILIATE_<CH>, set by a local task
    if "amazon." in aff and "Amazon Associate" not in aff:  # FTC/Amazon rule: affiliate links need the disclosure
        aff += "\nAs an Amazon Associate I earn from qualifying purchases."
    if aff and aff not in meta["description"]:
        meta["description"] = aff + "\n\n" + meta["description"]
    try:  # Shorts: first line points to the newest long-form (funnel.py)
        meta["description"] = funnel.short_desc(meta, yt)
    except Exception as e:
        print("funnel line skipped:", str(e)[:200])
    try:  # long-form: "Watch next" = the channel's most-viewed earlier long-form (funnel.py)
        meta["description"] = funnel.watch_next(meta, VIDS, yt)
    except Exception as e:
        print("watch-next line skipped:", str(e)[:200])
    meta["title"] = meta["title"].replace("<", "").replace(">", "")[:100]; meta["description"] = fit_desc(meta["description"])
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "categoryId": meta.get("yt_category") or os.environ.get("YT_CATEGORY", "27"),
                        "tags": fit_tags(meta.get("tags") or ["quiz", "trivia", "flags", "geography", meta["category"].lower(), "brain teaser", "shorts"]),
                        "defaultLanguage": os.environ.get("YT_LANG", "en"), "defaultAudioLanguage": os.environ.get("YT_LANG", "en")},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "public"), "selfDeclaredMadeForKids": False, **({"containsSyntheticMedia": True} if meta.get("ai_label") else {})}}
    try:  # long-upload guard: > 15 min on a channel without long uploads = a rejected video + 1600 units for nothing
        secs = long_uploads.duration(Path(meta_path).with_name(meta["file"]))
        if secs and secs > long_uploads.LIMIT_SEC:
            st = long_uploads.check(yt, CH)
            print(f"long upload ({secs / 60:.1f} min): longUploadsStatus = {st}")
            if st in long_uploads.BLOCKED:
                print(f"::warning::{CH}: {secs / 60:.1f} min video NOT uploaded: channel longUploadsStatus={st} (needs youtube.com/verify). "
                      "state/long_uploads.json now keeps the long arms under 15 min until it is allowed.")
                return
        elif long_uploads.status(CH) != "allowed":  # blocked, unknown or stale: re-check (1 unit) so specials keep their full length
            print("longUploadsStatus re-check:", long_uploads.check(yt, CH))
    except Exception as e:
        print("long upload check skipped:", str(e)[:200])
    media = MediaFileUpload(str(Path(meta_path).with_name(meta["file"])), mimetype="video/mp4", resumable=True)
    vids = json.loads(VIDS.read_text()) if VIDS.exists() else []
    twin, twin_at = (recent_upload(yt, meta["title"], SAME_TITLE_H * 60) if once_only(meta) else None) or (None, None)  # 2 units
    if twin and in_other_list(twin): twin = None
    if not twin and not once_only(meta) and (meta.get("arms") or {}).get("format") == "longform_native":
        lost = lost_quiz(yt)
        if lost: twin, twin_at = lost[:2]; print("lost quiz found:", lost[2]["title"]); meta = adopt_lost_quiz(meta, lost[2])
    if twin: nothing_new()
    if twin and any(v.get("id") == twin for v in vids):
        print(f"::error::NOT uploaded: {twin} on this channel has the same title and is under {SAME_TITLE_H} h old"); return  # the state is still saved: the script leaves the queue, catchup fills the slot with the next one
    if twin: print(f"::warning::{twin} is already on the channel (a run lost its state after the upload): recording it, no second upload")
    resp = {"id": twin} if twin else upload(yt, body, media)
    thumb_err = None
    if meta.get("thumbnail"):  # custom thumbnails need a phone-verified channel
        thumb_err = set_thumbnail(yt, resp["id"], Path(meta_path).with_name(meta["thumbnail"]))
        if thumb_err: print("::warning::thumbnail not set (thumb_style arm dropped for this video):", thumb_err)
    now = twin_at if twin else dt.datetime.now(dt.timezone.utc)  # a lost upload keeps its real time: it covers its own slot, not this run's
    arms = dict(meta["arms"])  # the stored record gets the real publish slot; meta (and guard's fingerprint) do not
    try: arms["slot"] = slot_bucket(now)
    except Exception as e: print("slot arm skipped:", str(e)[:100])
    if thumb_err:
        arms.pop("thumb_style", None)  # the style never showed: the bandit must not learn from it
    vids.append({"id": resp["id"], "published": now.isoformat(), "arms": arms, "fp": meta.get("fp"), **({"thumb_error": thumb_err} if thumb_err else {}), **({"thumb_check": True} if meta.get("thumb_check") else {}),
                 **({"script": meta["script"]} if meta.get("script") else {}), "title": meta["title"],
                 **({"alt_title": meta["alt_title"][:100]} if meta.get("alt_title") else {})})  # funnel.retitle swaps to it if the video flops
    VIDS.write_text(json.dumps(vids, indent=1))
    funnel.after_upload(resp["id"], meta, yt)  # long-form: remember id + top comment with chapters/Amazon links
    playlists.add(yt, creds, resp["id"], CH, meta)  # topic playlist; never raises, no-op without the youtube scope
    print("uploaded https://youtube.com/" + ("watch?v=" if meta.get("thumbnail") else "shorts/") + resp["id"])


if __name__ == "__main__":
    main(sys.argv[1])
