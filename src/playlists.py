"""Add each uploaded video to a playlist for its channel + topic/format (more session watch time).

Never raises: every problem is logged and the upload carries on.
Needs the `youtube` (or `youtube.force-ssl`) scope. Tokens from before 2026-12-17 only have
youtube.upload + youtube.readonly, so this is a logged no-op until youtube-auth is re-run (docs/playlists.md).
Quota: playlists.list 1 unit (only before a create), playlists.insert 50 (max one per run), playlistItems.insert 50.
Cache: state/playlists_<account>.json = {"playlists": {title: id}}.
"""
import json, os, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
WRITE_SCOPES = {"https://www.googleapis.com/auth/youtube", "https://www.googleapis.com/auth/youtube.force-ssl"}
RETRY_S = (10, 30)  # waits between playlistItems.insert retries after a 409
_created = False  # max one playlists.insert per process/run

FACTS = [(("space", "earth", "nature", "science", "geograph"), "Space & Nature Facts"),
         (("body", "brain"), "Human Body Facts"),
         (("history", "forbidden"), "History Facts"),
         (("animal", "ocean"), "Animal & Ocean Facts"),
         (("object", "techn", "food"), "Everyday Things Facts")]
FACTS_ES = [(("espacio", "naturaleza", "ciencia", "geograf"), "Datos curiosos del espacio y la naturaleza"),
            (("cuerpo",), "Datos curiosos del cuerpo humano"),
            (("historia", "lugares"), "Datos curiosos de historia"),
            (("animal", "océano", "oceano"), "Datos curiosos de animales y el océano"),
            (("objeto", "comida", "tecno"), "Datos curiosos de cosas cotidianas")]
MOTIVATION = [(("stoic",), "Stoic Wisdom"), (("mindset",), "Mindset Motivation"), (("disciplin",), "Discipline Motivation")]
DESC = {"facts": "Short, surprising facts. New ones every day. Subscribe for more.",
        "facts_es": "Datos curiosos cortos y sorprendentes. Nuevos cada día. Suscríbete para más.",
        "motivation": "Short daily motivation and timeless wisdom. Subscribe for more.",
        "quiz": "Quick quizzes to test your knowledge. How many can you get right? Subscribe for more."}


def _match(table, topic, default):
    t = (topic or "").lower()
    return next((title for keys, title in table if any(k in t for k in keys)), default)


QUIZ_CANON = ("Flag Quiz", "Emoji Quiz", "Worksheet Quiz", "Trivia Quiz", "Trivia Quiz Compilations")
FLAG_PACKS = {"flags_by_sight", "real_or_fake_flags", "flags_world"}  # worksheet packs that are picture flag quizzes
PACKS_FILE = Path(__file__).resolve().parent.parent / "data" / "worksheet_packs.json"  # code data, not state: not under ROOT
_pack_ids = None


def _cap(s):
    return s[:1].upper() + s[1:]


def _pack_id(name):
    """Worksheet pack id for a pack name (arms.category holds the name). '' if unknown."""
    global _pack_ids
    if _pack_ids is None:
        try:
            _pack_ids = {p["name"]: p["id"] for p in json.loads(PACKS_FILE.read_text())["packs"]}
        except Exception as e:  # not cached: the next call tries again
            print("playlist: worksheet packs unreadable:", str(e)[:100])
            return ""
    return _pack_ids.get(name, "")


def quiz_short_playlist(meta):
    """Fixed playlist per quiz Shorts format. Never from meta['category'] (for worksheets that is the pack name,
    which made one public playlist per pack)."""
    arms = meta.get("arms") or {}
    fmt = (arms.get("format") or "").lower()
    if fmt in ("flags", "fakeflag"):
        return "Flag Quiz"
    if fmt == "emoji" or fmt.startswith("emoji_"):
        return "Emoji Quiz"
    if fmt == "worksheet":
        pid = arms.get("pack") or _pack_id(arms.get("category") or meta.get("category") or "")
        if pid in FLAG_PACKS:
            return "Flag Quiz"
        if pid.startswith("emoji_"):
            return "Emoji Quiz"
        return "Worksheet Quiz"
    return "Trivia Quiz"  # trivia, listfill and every other slide format


def playlist_for(channel, meta):
    """-> (base channel, playlist title, playlist description)."""
    fmt = (meta.get("arms") or {}).get("format", "")
    topic = meta.get("category") or ""
    base = channel.replace("_long", "")
    if base == "quiz":
        if channel.endswith("_long") or fmt.startswith("longform"):
            title = "Trivia Quiz Compilations"
        else:
            title = quiz_short_playlist(meta)
    elif base == "facts_es":
        title = _match(FACTS_ES, topic, "Datos curiosos")
    elif base == "facts":
        title = "Facts Compilations" if channel.endswith("_long") or fmt.startswith("longform") else _match(FACTS, topic, "Fun Facts")
    elif base == "motivation":
        title = _match(MOTIVATION, topic, "Daily Motivation")
    else:
        title = _cap(f"{topic or base.title()} Videos")
    return base, title, DESC.get(base, "Subscribe for more.")


def has_write_scope(creds):
    try:
        r = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": creds.token}, timeout=10).json()
        return bool(WRITE_SCOPES & set(r.get("scope", "").split()))
    except Exception as e:
        print("playlist: scope check failed:", str(e)[:150])
        return False


def _cache(account):
    p = ROOT / "state" / f"playlists_{account}.json"
    try:
        return p, json.loads(p.read_text()) if p.exists() else {"playlists": {}}
    except Exception:
        return p, {"playlists": {}}


def _in_playlist(yt, pid, video_id):
    """True if video_id is in playlist pid (playlistItems.list with videoId, 1 unit). False on any error."""
    try:
        return bool(yt.playlistItems().list(part="id", playlistId=pid, videoId=video_id, maxResults=1).execute().get("items"))
    except Exception as e:
        print("playlist: membership check failed:", str(e)[:150])
        return False


def add(yt, creds, video_id, channel, meta, skip_if_member=False):
    """Put video_id in its playlist. Returns the playlist id or None. Never raises."""
    global _created
    try:
        _, title, desc = playlist_for(channel, meta)
        account = os.environ.get("YT_TOKEN_CHANNEL") or channel.replace("_long", "")
        if not has_write_scope(creds):
            print(f"playlist: skipped '{title}', token lacks the youtube scope (re-run youtube-auth for {account}, see docs/playlists.md)")
            return None
        path, st = _cache(account)
        pid = st["playlists"].get(title)
        if not pid:
            for it in yt.playlists().list(part="snippet", mine=True, maxResults=50).execute().get("items", []):  # 1 unit; avoids duplicates if state was lost
                if it["snippet"]["title"] == title:
                    pid = it["id"]
            if not pid:
                if _created:
                    print(f"playlist: '{title}' waits for the next run (max one create per run)")
                    return None
                pid = yt.playlists().insert(part="snippet,status", body={
                    "snippet": {"title": title, "description": desc, "defaultLanguage": os.environ.get("YT_LANG", "en")},
                    "status": {"privacyStatus": "public"}}).execute()["id"]
                _created = True
                print(f"playlist: created '{title}' {pid}")
            st["playlists"][title] = pid
            path.write_text(json.dumps(st, indent=1, ensure_ascii=False))
        if skip_if_member and _in_playlist(yt, pid, video_id):  # backfill: never add a duplicate
            print(f"playlist: {video_id} already in '{title}'")
            return pid
        body = {"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}
        for attempt in range(3):
            try:
                yt.playlistItems().insert(part="snippet", body=body).execute()
                break
            except Exception as e:
                if "playlistNotFound" in str(e) or "404" in str(e)[:40]:  # deleted by hand: forget it, recreate next run
                    st["playlists"].pop(title, None)
                    path.write_text(json.dumps(st, indent=1, ensure_ascii=False))
                    raise
                # 409 "Requested entity already exists" right after an upload/create (seen 12-20 on a brand-new
                # video, so not a real duplicate): YouTube is not consistent yet. Check membership, then retry.
                if "409" not in str(e)[:40] or attempt == 2:
                    raise
                if _in_playlist(yt, pid, video_id):
                    print(f"playlist: {video_id} already in '{title}' (after 409)")
                    return pid
                print(f"playlist: 409 on insert, retry {attempt + 1} in {RETRY_S[attempt]} s")
                time.sleep(RETRY_S[attempt])
        print(f"playlist: added {video_id} to '{title}'")
        return pid
    except Exception as e:
        print("playlist: skipped,", str(e)[:200])
        return None
