"""One-off: put already-uploaded videos into their playlists (videos from before playlists worked, or that hit the
12-20 409 bug). Skips videos already in their playlist (playlistItems.list, 1 unit) so re-runs never add duplicates.
Usage: python src/playlist_backfill.py quiz|facts [--dry]   (env as upload_youtube.py; YT_TOKEN_CHANNEL picks the token)
Quota: ~51 units per video added, 1 per skipped. Never raises per video."""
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


def run(account, yt=None, creds=None, dry=False):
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
    account, dry = sys.argv[1], "--dry" in sys.argv
    yt = creds = None
    if not dry:
        import os
        os.environ.setdefault("YT_TOKEN_CHANNEL", account)
        from googleapiclient.discovery import build
        import upload_youtube
        creds = upload_youtube.credentials()
        yt = build("youtube", "v3", credentials=creds)
    res = run(account, yt, creds, dry)
    print(f"{len(res)} videos processed, {sum(1 for _, p in res if p)} in a playlist")
