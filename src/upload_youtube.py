"""Upload a rendered video to YouTube and record it for the learning loop.
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, optional YT_PRIVACY (public|unlisted|private)."""
import datetime as dt, json, os, sys, time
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


def recent_upload(yt, title, minutes=30):
    """Id of a video on the channel's uploads playlist with this exact title, added in the last `minutes`, or None.
    Used when the upload itself errored: the video may still exist, and an untracked ghost video is worse than a lost one."""
    try:
        up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        items = yt.playlistItems().list(part="snippet", playlistId=up, maxResults=10).execute().get("items", [])
        cut = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)
        for it in items:
            sn = it["snippet"]
            if sn.get("title") == title and dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00")) >= cut:
                return sn["resourceId"]["videoId"]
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
    vid = recent_upload(yt, body["snippet"]["title"])
    if vid:
        print("::warning::upload errored but the video is on the channel, recording it:", vid)
        return {"id": vid}
    raise err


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
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "categoryId": os.environ.get("YT_CATEGORY", "27"),
                        "tags": meta.get("tags") or ["quiz", "trivia", "flags", "geography", meta["category"].lower(), "brain teaser", "shorts"],
                        "defaultLanguage": os.environ.get("YT_LANG", "en"), "defaultAudioLanguage": os.environ.get("YT_LANG", "en")},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "public"), "selfDeclaredMadeForKids": False}}
    try:  # long-upload guard: > 15 min on a channel without long uploads = a rejected video + 1600 units for nothing
        secs = long_uploads.duration(Path(meta_path).with_name(meta["file"]))
        if secs and secs > long_uploads.LIMIT_SEC:
            st = long_uploads.check(yt, CH)
            print(f"long upload ({secs / 60:.1f} min): longUploadsStatus = {st}")
            if st in long_uploads.BLOCKED:
                print(f"::warning::{CH}: {secs / 60:.1f} min video NOT uploaded: channel longUploadsStatus={st} (needs youtube.com/verify). "
                      "state/long_uploads.json now keeps the long arms under 15 min until it is allowed.")
                return
        elif long_uploads.status(CH) in long_uploads.BLOCKED:  # re-check on every short upload (1 unit) so verification is noticed next day
            print("longUploadsStatus re-check:", long_uploads.check(yt, CH))
    except Exception as e:
        print("long upload check skipped:", str(e)[:200])
    media = MediaFileUpload(str(Path(meta_path).with_name(meta["file"])), mimetype="video/mp4", resumable=True)
    resp = upload(yt, body, media)
    thumb_ok = True
    if meta.get("thumbnail"):  # custom thumbnails need a phone-verified channel; skip quietly if not allowed
        try:
            yt.thumbnails().set(videoId=resp["id"], media_body=MediaFileUpload(str(Path(meta_path).with_name(meta["thumbnail"])))).execute()
        except Exception as e:
            print("::warning::thumbnail not set (thumb_style arm dropped for this video):", str(e)[:200].replace("\n", " "))
            thumb_ok = False
    vids = json.loads(VIDS.read_text()) if VIDS.exists() else []
    now = dt.datetime.now(dt.timezone.utc)
    arms = dict(meta["arms"])  # the stored record gets the real publish slot; meta (and guard's fingerprint) do not
    try: arms["slot"] = slot_bucket(now)
    except Exception as e: print("slot arm skipped:", str(e)[:100])
    if not thumb_ok:
        arms.pop("thumb_style", None)  # the style never showed: the bandit must not learn from it
    vids.append({"id": resp["id"], "published": now.isoformat(), "arms": arms, "fp": meta.get("fp"),
                 **({"script": meta["script"]} if meta.get("script") else {}), "title": meta["title"],
                 **({"alt_title": meta["alt_title"][:100]} if meta.get("alt_title") else {})})  # funnel.retitle swaps to it if the video flops
    VIDS.write_text(json.dumps(vids, indent=1))
    funnel.after_upload(resp["id"], meta, yt)  # long-form: remember id + top comment with chapters/Amazon links
    playlists.add(yt, creds, resp["id"], CH, meta)  # topic playlist; never raises, no-op without the youtube scope
    print("uploaded https://youtube.com/" + ("watch?v=" if meta.get("thumbnail") else "shorts/") + resp["id"])


if __name__ == "__main__":
    main(sys.argv[1])
