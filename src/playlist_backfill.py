"""One-off: put already-uploaded videos into their playlists (videos from before playlists worked, or that hit the
12-20 409 bug). Skips videos already in their playlist (playlistItems.list, 1 unit) so re-runs never add duplicates.
Usage: python src/playlist_backfill.py quiz|facts [--dry | --plan]   (env as upload_youtube.py; YT_TOKEN_CHANNEL picks the token)
Quota: ~51 units per video added, 1 per skipped. Never raises per video.
quiz (2026-12-21): first remap() fixes the old per-category quiz playlists: renames 'emoji Quiz' to 'Emoji Quiz', moves
every uploaded quiz video into playlists.playlist_for's playlist, removes it from other playlists the bot made
(state/playlists_quiz.json), deletes bot playlists left empty (never the canonical ones). Idempotent: a 2nd run writes 0."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import playlists

ROOT = Path(__file__).resolve().parent.parent
FILES = {"quiz": [("quiz", "videos.json"), ("quiz_long", "videos_quiz_long.json")],
         "facts": [("facts", "videos_facts.json"), ("facts_long", "videos_facts_long.json")]}
SKIP = {"9BgcRsURKWA"}  # rejected upload (20.5 min on an unverified channel), not on YouTube


def meta_of(rec):
    arms = rec.get("arms") or {}
    return {"arms": arms, "category": rec.get("category") or arms.get("topic") or ""}


def _records(account):
    for ch, f in FILES[account]:
        p = ROOT / "state" / f
        for r in json.loads(p.read_text()) if p.exists() else []:
            vid = r.get("id")
            if vid and vid not in SKIP and r.get("dud") != "gone":
                yield ch, vid, r


def _items(yt, pid):
    """{video_id: [playlistItem id]} for playlist pid (1 unit per 50 items). None if it can't be read."""
    out, tok = {}, None
    try:
        while True:
            r = yt.playlistItems().list(part="snippet", playlistId=pid, maxResults=50, **({"pageToken": tok} if tok else {})).execute()
            for it in r.get("items", []):
                out.setdefault(it["snippet"]["resourceId"]["videoId"], []).append(it["id"])
            tok = r.get("nextPageToken")
            if not tok:
                return out
    except Exception as e:
        print(f"remap: can't list {pid}, leaving it alone:", str(e)[:150])
        return None


def rename(yt, st, old, new, dry=False):
    """Rename bot playlist `old` to `new` (playlists.update, full snippet, privacy kept). Returns writes done/planned."""
    pls = st["playlists"]
    if old not in pls or new in pls:
        return []
    pid = pls[old]
    items = yt.playlists().list(part="snippet,status", id=pid).execute().get("items", [])
    if not items:
        print(f"remap: '{old}' {pid} is gone, forgetting it")
        pls.pop(old)
        return []
    sn, stat = items[0]["snippet"], items[0].get("status") or {}
    writes = []
    if sn.get("title") != new:
        snippet = {"title": new, "description": sn.get("description") or playlists.DESC["quiz"]}
        for k in ("defaultLanguage", "tags"):  # update drops any snippet field it is not sent
            if sn.get(k):
                snippet[k] = sn[k]
        body = {"id": pid, "snippet": snippet, "status": {"privacyStatus": stat.get("privacyStatus", "public")}}
        writes.append(("rename", old, new))
        print(f"remap: rename '{old}' -> '{new}' {pid}")
        if not dry:
            yt.playlists().update(part="snippet,status", body=body).execute()
    pls[new] = pls.pop(old)
    return writes


def remap(account, yt, creds, dry=False):
    """Quiz only: see the module doc. Returns the list of writes (done, or planned when dry). Read calls run even dry."""
    if account != "quiz":
        return []
    if not playlists.has_write_scope(creds):
        print("remap: token lacks the youtube scope, skipped")
        return []
    path, st = playlists._cache(account)
    writes = rename(yt, st, "emoji Quiz", "Emoji Quiz", dry)
    if not dry:
        path.write_text(json.dumps(st, indent=1, ensure_ascii=False))
    owned = dict(st["playlists"])  # title -> id, all created by the bot
    members = {t: _items(yt, pid) for t, pid in owned.items()}
    for ch, vid, r in _records(account):
        target = playlists.playlist_for(ch, meta_of(r))[1]
        if vid in (members.get(target) or {}):
            ok = True
        else:
            writes.append(("add", vid, target))
            if dry:
                print(f"remap: would add {vid} -> '{target}'")
                ok = True
            else:
                playlists._created = False  # several new playlists may be needed; the per-run cap is for uploads
                ok = bool(playlists.add(yt, creds, vid, ch, meta_of(r), skip_if_member=True))
                if ok and target not in owned:  # just created: count the video in it
                    path, st = playlists._cache(account)
                    if target in st["playlists"]:
                        owned[target] = st["playlists"][target]
                        members[target] = {}
                if ok and members.get(target) is not None:
                    members[target][vid] = ["new"]
        if not ok:
            continue
        for t, m in members.items():  # only playlists the bot made; never one we couldn't read
            if t == target or not m or vid not in m:
                continue
            for item in m.pop(vid):
                writes.append(("remove", vid, t))
                print(f"remap: remove {vid} from '{t}'")
                if not dry:
                    try:
                        yt.playlistItems().delete(id=item).execute()
                    except Exception as e:
                        print("remap: remove failed:", str(e)[:150])
    path, st = playlists._cache(account)
    for t, m in members.items():
        if m is None or m or t in playlists.QUIZ_CANON or t not in owned:
            continue
        writes.append(("delete", t))
        print(f"remap: delete empty playlist '{t}' {owned[t]}")
        if not dry:
            try:
                yt.playlists().delete(id=owned[t]).execute()
                st["playlists"].pop(t, None)
            except Exception as e:
                print("remap: delete failed:", str(e)[:150])
    if not dry:
        path.write_text(json.dumps(st, indent=1, ensure_ascii=False))
    print(f"remap: {len(writes)} {'planned' if dry else ''} writes")
    return writes


def run(account, yt=None, creds=None, dry=False):
    if yt is not None and account == "quiz":  # remap does the adds too (and the moves/renames)
        remap(account, yt, creds, dry)
        return [(vid, playlists.playlist_for(ch, meta_of(r))[1]) for ch, vid, r in _records(account)]
    done = []
    for ch, f in FILES[account]:
        p = ROOT / "state" / f
        recs = json.loads(p.read_text()) if p.exists() else []
        for r in recs:
            vid = r.get("id")
            if not vid or vid in SKIP or r.get("dud") == "gone":
                continue
            _, title, _ = playlists.playlist_for(ch, meta_of(r))
            if dry:
                print(f"would add {vid} ({ch}) -> '{title}'"); done.append((vid, title)); continue
            playlists._created = False  # backfill may need several new playlists; the per-run cap is for uploads
            pid = playlists.add(yt, creds, vid, ch, meta_of(r), skip_if_member=True)
            done.append((vid, pid))
    return done


if __name__ == "__main__":
    # --plan (quiz): log in and read the playlists, print every rename/add/remove/delete remap would do, write nothing
    account, dry, plan = sys.argv[1], "--dry" in sys.argv, "--plan" in sys.argv
    yt = creds = None
    if not dry:
        import os
        os.environ.setdefault("YT_TOKEN_CHANNEL", account)
        from googleapiclient.discovery import build
        import upload_youtube
        creds = upload_youtube.credentials()
        yt = build("youtube", "v3", credentials=creds)
    res = run(account, yt, creds, dry or plan)
    print(f"{len(res)} videos processed, {sum(1 for _, p in res if p)} in a playlist")
