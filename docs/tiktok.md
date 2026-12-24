# TikTok (Content Posting API)

Status 2026-12-17: branch `tiktok-fix`. Sandbox uploads used to stay `PROCESSING_UPLOAD`. The fix below is a best guess and is being tested.

## What we saw
- 3 sandbox uploads (2 inbox, 1 direct SELF_ONLY), all `FILE_UPLOAD`, one chunk. The PUT returned 201.
- Status fetch then said `PROCESSING_UPLOAD` with `uploaded_bytes` equal to the full file size. So TikTok got every byte and the job stalled inside TikTok's transcoder, not in our upload.
- IDs: `v_inbox_file~v2.7720307448132667415`, `v_pub_file~v2-1.7720310300976678934`, `v_inbox_file~v2.7720311817889171478`.

## Our request vs the docs
Checked against the media transfer guide and the "send video file" reference. All correct already:
- `video_size == chunk_size`, `total_chunk_count = 1` (files under 64 MB may go whole, under 5 MB must).
- PUT headers `Content-Type: video/mp4`, `Content-Range: bytes 0-(size-1)/size`, Content-Length set by requests.
- Container fine: ftyp, moov before mdat (faststart).

## Root cause hypotheses (most likely first)
1. **Odd media specs.** Our renders are mono AAC at 24 kHz (kokoro TTS rate, `render.py` SR=24000) and H.264 at only ~230 kb/s with no colour tags. Everything is inside TikTok's published limits (MP4/H.264, 23 to 60 fps, 360 to 4096 px, max 10 min), but real phone uploads are never like this, and a stalled transcoder with all bytes received points at the file. The earlier `reencode` test only changed audio to 48 kHz and kept mono and the low-bitrate video.
2. **Sandbox processing.** TikTok does not document sandbox behaviour for uploads. Sandbox apps may simply not finish processing for some accounts. If (1) does not fix it, this is the main suspect and only a production (audited) app will tell.
3. **Account state.** Sandbox target user must be added in the portal and the account should be private for unaudited direct posts. Wrong setup normally gives an init error, not a stall, so this is less likely.
4. Postiz issue #1338 had posts stuck in queue for weeks in 2026 that "fixed itself", so a TikTok-side outage is also possible.

## What the code does now (src/tiktok.py)
- `safe_copy()`: re-encodes before upload to H.264 High 4.1, 30 fps, ~4 Mb/s, yuv420p, bt709 tags, stereo AAC 44.1 kHz 128k, faststart. Turn off with `TIKTOK_REENCODE=0`. Skipped when ffmpeg is missing.
- Chunked upload for files over 64 MB (10 MB chunks, remainder merged into the last chunk).
- After the upload it polls status every 20 s for `TIKTOK_WAIT` seconds (default 180) and prints `fail_reason`. Never fails the job.
- `TIKTOK_NO_REFRESH=1` (set automatically by tiktok-post.yml on non-main branches) reuses the stored access token so branch tests don't rotate main's refresh token.

## Next steps if it still hangs
1. Try `PULL_FROM_URL` (needs a verified domain or URL prefix in the portal, for example GitHub Pages). Jacob or a later chat must do the portal part.
2. Submit the app for audit (below). Production apps are the normal path anyway, since unaudited direct posts are private only.

## Production app review package

**App name:** Big Brain Quiz Publisher (or the name already in the portal)

**App description (paste):**
Big Brain Quiz Publisher is a small internal tool that uploads short quiz and fun fact videos made by our own channel to our own TikTok account. Videos are created automatically from our own scripts, text to speech voice and licensed stock footage (Pixabay). The tool uploads each finished video to the creator's TikTok inbox as a draft, where the creator reviews it, edits caption and settings in the TikTok app and posts it. No other users' content is accessed and no data is shared with third parties.

**Use case:** Creator tool for a single owned account (one creator, one or two channels). Content is AI-assisted, so `is_aigc` is set to true on direct posts.

**Products:** Login Kit, Content Posting API (Upload to inbox first, Direct Post later).

**Scopes and why:**
- `user.info.basic`: show which account is connected (display name and avatar) before posting.
- `video.upload`: send finished videos to the creator's inbox as drafts.
- `video.publish`: optional, only if we request Direct Post. Needs the UX rules: creator info query, privacy picker with no default, interaction toggles, "commercial content" disclosure, preview, explicit consent before posting.

**Redirect URI:** the gist URL in `src/tiktok.py` (`REDIRECT`). TikTok may want a real web page with privacy policy and terms links. A GitHub Pages site on this repo works: `index.html`, `privacy.html`, `terms.html`.

**Privacy policy and terms:** must be public URLs. Content: we store only OAuth tokens (encrypted in the repository), no personal data, tokens can be revoked in TikTok settings, contact email.

**Demo video shot list (screen recording, 1 to 3 min, must show the sandbox app working end to end):**
1. Open the website or GitHub page that explains the tool. Show the privacy policy and terms links.
2. Run `python src/tiktok.py auth-url`, open the link, log in to the sandbox TikTok account, show the consent screen with the scopes listed, approve.
3. Show the redirect with the code, run `python src/tiktok.py auth CODE`, show "saved tokens".
4. Open GitHub Actions, run `tiktok-post` (mode inbox). Show the log: upload 201 and the status reaching `SEND_TO_USER_INBOX` (needs the stall fixed first).
5. On the phone, open TikTok, show the inbox notification, open the draft, edit caption, post as private.
6. For Direct Post only: also show the in-app UX (creator name and avatar, privacy dropdown, toggles, consent text). We have no UI for this yet, so request Upload (inbox) only at first.

**Recommendation:** apply for inbox upload only (`user.info.basic`, `video.upload`). It needs no posting UI and keeps Jacob's final tap in the TikTok app.

## Where things may stand in a TikTok video
The app cuts 48 px off each side and lays its own things over the picture. The numbers are in one place, `src/phone_zones.py` (measured on a real phone, 24 December 2026).
Free: y 230 to 1570, x 54 to 1026 above the icon column (down to y 810) and x 196 to 884 beside it, so that everything stands on x 540.

- `make_video.py --channel quiz --pace tiktok --format ...` uses it: emoji, flags, fakeflag (`tiktok_quiz.py`), trivia, listfill, worksheet (`tiktok_scenes.py`). Without `--pace` the video is the YouTube Short, unchanged.
- `src/phone_check.py video.mp4 --sheet sheet.jpg` looks at a finished video and draws TikTok's things over it. It says no when text or a picture stands in a covered zone, when a block is more than 15 px off the middle, or when a band higher than 250 px of the free area is empty. The tiktok pace runs it itself: a bad video becomes `<name>.refused.mp4` and the run fails.
- 3D and filmed videos: `phone_zones.WIDE` and `NARROW` for placing texts and the main subject, `phone_check.check_boxes({"main subject": (x0, y0, x1, y1), "title": ...})` before rendering, `phone_check.draw(frame)` to look at it. The check on pixels is only for quizzes: in a filmed picture everything has edges.
