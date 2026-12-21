# Topic playlists

After each YouTube upload `src/playlists.py` adds the video to a playlist for its channel and topic (created if missing). Binge viewing raises session watch time.

- Never breaks an upload: every error is caught and only printed (`playlist: ...`).
- Needs the `youtube` or `youtube.force-ssl` scope. `src/yt_auth.py` now requests force-ssl, but tokens made before 2026-12-17 only have `youtube.upload`. For those the step logs "skipped, token lacks the youtube scope" and does nothing.
- **Re-run the `youtube-auth` workflow once per channel** (and consent again) to turn playlists on for it. Until then uploads work as before.
- Cache: `state/playlists_<account>.json` (title to playlist id), committed with the rest of `state/`.
- Quota: playlistItems.insert 50 units per video; playlists.insert 50 units, at most once per run; playlists.list 1 unit, only when a title is not cached.
- Quiz Shorts (2026-12-21): one fixed playlist per format, never per category or worksheet pack: Flag Quiz (flags, flag picture packs), Emoji Quiz (emoji, emoji packs), Worksheet Quiz (other worksheet packs), Trivia Quiz (trivia, listfill, everything else). Long-forms: Trivia Quiz Compilations.
- `playlist-backfill` (account quiz) first runs `remap`: renames 'emoji Quiz' to 'Emoji Quiz', moves uploaded quiz videos into their playlist, removes them from other bot playlists (only those in the cache), deletes bot playlists left empty (never the canonical five). A second run writes nothing. Dispatch with `dry: plan` first: it reads YouTube and prints every write without making one.
