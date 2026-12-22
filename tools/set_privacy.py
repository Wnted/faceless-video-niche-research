"""Change the privacy of the channel's own videos and drop hidden ones from the bot's playlists.
Usage: python tools/set_privacy.py <quiz|facts> <public|unlisted|private> <id> [<id> ...] [--dry]
Env as src/upload_youtube.py. Reversible: run again with 'public' (then playlist-backfill to re-add)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def set_privacy(yt, ids, privacy, playlists=(), dry=False):
    items = {i["id"]: i["status"] for i in yt.videos().list(part="status", id=",".join(ids), maxResults=50).execute().get("items", [])}
    for vid in ids:
        if vid not in items:
            raise SystemExit(f"{vid}: not found on YouTube")
        old = items[vid]["privacyStatus"]
        print(f"{vid}: {old} -> {privacy}")
        if old != privacy and not dry:
            keep = ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia")
            st = {k: items[vid][k] for k in keep if k in items[vid]}   # update replaces the whole part
            yt.videos().update(part="status", body={"id": vid, "status": {**st, "privacyStatus": privacy}}).execute()
    if privacy != "public":
        for name, pid in playlists:
            tok = None
            hits = []
            while True:
                r = yt.playlistItems().list(part="snippet", playlistId=pid, maxResults=50, **({"pageToken": tok} if tok else {})).execute()
                hits += [(i["id"], i["snippet"]["resourceId"]["videoId"]) for i in r.get("items", [])]
                tok = r.get("nextPageToken")
                if not tok:
                    break
            for item, vid in hits:
                if vid in ids:
                    print(f"{vid}: out of playlist {name}")
                    if not dry:
                        yt.playlistItems().delete(id=item).execute()
    if not dry:
        now = {i["id"]: i["status"]["privacyStatus"] for i in yt.videos().list(part="status", id=",".join(ids)).execute().get("items", [])}
        print("now:", now)
        if any(now.get(v) != privacy for v in ids):
            raise SystemExit("not all videos changed")


if __name__ == "__main__":
    from googleapiclient.discovery import build
    import upload_youtube
    a = [x for x in sys.argv[1:] if x != "--dry"]
    if len(a) < 3 or a[0] not in ("quiz", "facts") or a[1] not in ("public", "unlisted", "private"):
        raise SystemExit(__doc__)
    pls = []
    for ch in (a[0], a[0] + "_long"):
        p = ROOT / "state" / f"playlists_{ch}.json"
        if p.exists():
            pls += list(json.loads(p.read_text()).get("playlists", {}).items())
    set_privacy(build("youtube", "v3", credentials=upload_youtube.credentials()), a[2:], a[1], pls, "--dry" in sys.argv)
