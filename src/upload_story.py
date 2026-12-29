"""One finished 3D story to the YouTube channel Worse Than Planned (workflow story-upload.yml, no AI).
    python src/upload_story.py scripts/stories/castle.json film.mp4 --privacy private
Stops before anything is sent when: the sign-in belongs to another channel, the same title is already there (the film may have been
uploaded by hand), the file is no upright film of at most 180 s with sound, or it should be public without "public_ok" in the JSON
(the owner sees every film first)."""
import argparse, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
HANDLE = "@worsethanplanned"


def right_channel(yt):
    items = yt.channels().list(part="snippet,contentDetails", mine=True).execute().get("items", [])
    got = [i["snippet"].get("customUrl", "").lower() for i in items]
    if got != [HANDLE]: raise SystemExit(f"NOT uploaded: this sign-in belongs to {got or 'no channel'}, not to {HANDLE}. Run youtube-auth for 'stories' again and choose Worse Than Planned.")
    return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]


def already_there(yt, uploads, title):
    """Every title on the channel, public or not. An error stops the upload: better none than two."""
    page = None
    while True:
        r = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=50, pageToken=page).execute()
        for i in r.get("items", []):
            if i["snippet"]["title"].strip().lower() == title.strip().lower(): return i["snippet"]["resourceId"]["videoId"]
        page = r.get("nextPageToken")
        if not page: return None


def probe(path):
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", str(path)], check=True, capture_output=True).stdout)
    v = [s for s in r["streams"] if s["codec_type"] == "video"]; return v[0]["width"], v[0]["height"], float(r["format"]["duration"]), any(s["codec_type"] == "audio" for s in r["streams"])


def check(meta, privacy, size):
    w, h, secs, sound = size
    if not (h > w and 5 < secs <= 180 and sound): raise SystemExit(f"NOT uploaded: no upright film of 5 to 180 s with sound: {size}")
    if not 0 < len(meta["title"]) <= 100 or set("<>") & set(meta["title"] + meta["description"]): raise SystemExit("NOT uploaded: the title is empty or too long, or there is a < or > in the text")
    if privacy == "public" and not meta.get("public_ok"): raise SystemExit("NOT uploaded: the owner has not said yes to this film (public_ok is missing)")


def main(meta_path, film, privacy, yt=None):
    meta = json.loads(Path(meta_path).read_text(encoding="utf-8")); check(meta, privacy, probe(film))
    import upload_youtube as U
    from googleapiclient.http import MediaFileUpload
    if yt is None:
        from googleapiclient.discovery import build
        yt = build("youtube", "v3", credentials=U.credentials(), cache_discovery=False)
    twin = already_there(yt, right_channel(yt), meta["title"])
    if twin: print(f"::warning::NOT uploaded: already on the channel: https://youtube.com/shorts/{twin}"); return twin
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "categoryId": "23", "tags": U.fit_tags(meta["tags"]), "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    vid = U.upload(yt, body, MediaFileUpload(str(film), mimetype="video/mp4", resumable=True))["id"]
    msg = f"uploaded ({privacy}): https://youtube.com/shorts/{vid}"; print(msg)
    if os.environ.get("GITHUB_STEP_SUMMARY"): Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(msg)
    return vid


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("meta"); a.add_argument("film"); a.add_argument("--privacy", choices=("private", "unlisted", "public"), default="private"); a = a.parse_args(); main(a.meta, a.film, a.privacy)
