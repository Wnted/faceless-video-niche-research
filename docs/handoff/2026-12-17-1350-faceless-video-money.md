# Handoff: faceless video system (2026-12-17, 13:50 UTC)

## Goal (Jacob)
Earn the most money with faceless videos. Claude may use up to 85% of Jacob's weekly usage, more once it is profitable (first target: pay for Claude Max). Save tokens: recurring work = Python + GitHub Actions; cloud tasks only for writing/judgment, Sonnet, gated. Rules in CLAUDE.md.

## Bottleneck right now
**Jacob's ~25 min setup** turns on the two best niches (Facts ~1.95M, Motivation ~1.08M small-channel weekly views vs quiz ~147k). Checklist with links: vault Wnted/second-brain → `Faceless Video Business/Money Setup (one sitting).md`:
1. `PEXELS_API_KEY` secret. 2. 2nd Google project → Desktop OAuth client → secrets `YT_CLIENT_ID_FACTS` / `YT_CLIENT_SECRET_FACTS`. 3. Two YouTube channels (e.g. Mind Blown Facts, Stoic Mindset) + phone-verify. 4. Run `youtube-auth` workflow per channel (facts, motivation): 1st run empty code → link in run summary → sign in → copy the http://localhost/?code=... address → 2nd run with it.
Claude may click through Google Cloud / YouTube for him only with his explicit OK per action, and must never type keys, secrets or the auth code (Jacob pastes those). Jacob interrupted the last browser attempt (Claude was reading the credentials pages of his 3 existing projects: avian-outrider-517911-h6 and quiz-shorts-517911 both "quiz-shorts", disco-light-517911-d4 "My Project 4368"); ask before touching the browser again. One of the existing projects might be reusable as the 2nd project.

## Channels and loops (all in Actions)
- **Quiz** (@doubleduckyxp3201, main Google project, secret YT_REFRESH_TOKEN): `produce.yml` 2/day trivia + odd-flag Shorts. Upload works. Only ~3 videos so far.
- **Long-form, quiz channel** (CHANNEL=quiz_long → state/videos_quiz_long.json):
  - `longform-quiz.yml` Sat 14:00 UTC: `src/longform_quiz.py` native 1920x1080 50-question quiz (GK + 4 random rounds, 5 s timer), ~10.5 min (>8 = mid-rolls, <15 = unverified limit), chapters + thumbnail. Push to it = 6-question smoke test (passed). First real run 2026-12-19.
  - `longform.yml` Sun 16:23 UTC (other chat): `src/longform.py` stitches 8-12 unused quiz Shorts from releases into 16:9. First run 2026-12-20. Compare both after ~4 weeks; drop the weaker.
- **Facts** `produce-facts.yml` 3/day; **Motivation/Stoic** `produce-motivation.yml` 3/day. Same engine (`facts.build`; motivation = badge=None, dark grade, voice speed 0.95). Queues: scripts/facts/queue (16), scripts/motivation/queue (21, paraphrased real Stoic sources only). **Gated**: a gate job skips unless PEXELS_API_KEY and the channel login exist (state/yt_<ch>.enc via `src/yt_auth.py`, or YT_REFRESH_TOKEN_FACTS). Upload uses the _FACTS client (2nd project).
- `smoke-test.yml`: renders one facts + one motivation video on push to the engines/scripts (passed, plain backgrounds without Pexels).
- `learn.yml` daily (Thompson sampling per channel), `research.yml` **Mon 09:23 UTC** (moved for quota).
- **TikTok**: `src/tiktok.py` inbox mode; waiting on TikTok developer app.

## Scheduled cloud tasks (Claude, RemoteTrigger)
- `trig_01Vo6Wko91F3T9xyYsouCfJ9` "Weekly script writer (facts + motivation)": Sun 18:00 Europe/Copenhagen, Sonnet, repo as source, no connectors; per channel skips if queue ≥30, uses `python src/check_scripts.py --channel <ch> [--titles]`. First run 2026-12-20.
- `trig_01M4he2kuaU2pMa4au1pb48D` weekly research review: **Mon 11:12 UTC**; also fixes failed Actions runs. Has no repo source (uses add_repo); check its first run.

## Quota (10k units/day/project, upload = 1600)
Main project: quiz 2/day + Sat/Sun long-form + Mon research (~5800). 2nd project: facts 3 + motivation 3. If Jacob skips the 2nd project, the _FACTS fallback uses the main project and Sundays/Mondays overflow.

## Other
- **Claude mods** usage-budget, chat-handoff, automation-cap: installed by the Default env setup script. VERIFIED 2026-12-17 13:48 UTC in a fresh chat (all 3 in installed_plugins.json, setup script succeeded).
- Obsidian vault Wnted/second-brain syncs (Obsidian Git). Jacob's To-Do there is current.
- **Two chats worked on this repo at once on 2026-12-17** (overlapping long-form). Run one chat at a time; always `git pull --rebase` before pushing.
- Risks: Google client secret seen in a screenshot (rotate later). New API projects may force uploads to private → audit form https://support.google.com/youtube/contact/yt_api_form. Facts queue (6) runs out ~2 days after go-live if setup happens before Sunday's writer run.

## Money facts
Shorts $0.03–0.07/1k; long-form $2–10+/1k; TikTok Creator Rewards $0.4–1/1k (>60 s, 10k followers). YPP: 1k subs + 4k long-form watch hours, or 10M Shorts views/90 days.

## Next steps (Claude)
1. Help Jacob through the setup (step by step; he pastes secrets himself). After it: check the first facts/motivation runs and that uploads are public.
2. DONE 2026-12-17: facts queue now 16 (007-016 added, ~5 days).
3. Weekly 16:9 long-form Facts compilation (biggest niche × long-form RPM) once Pexels is live.
4. After 2026-12-20: check longform-quiz, longform, writer and review runs; quiz channel health (public? views?).
5. Later: TikTok (after dev app), affiliate/TikTok Shop.

## Jacob still has to
Money Setup checklist (above) · phone-verify quiz channel (youtube.com/verify) · rename YouTube to Big Brain Quiz · rename TikTok @viral.twitch.clip82, delete old videos, region US · TikTok developer app + keys + tiktok-auth · rotate Google client secret.

## Resume
"Continue the faceless video project: read CLAUDE.md and the latest note in docs/handoff/ in Wnted/faceless-video-niche-research."

Local setup done (partial, 2026-12-17): Google project disco-light (My Project 4368) has YouTube API + consent screen + Desktop client, secrets YT_CLIENT_ID_FACTS/YT_CLIENT_SECRET_FACTS set; Pexels BLOCKED (Pexels paused new API keys); channels "Mind Blown Facts"/"Stoic Mindset" + youtube-auth NOT done (YouTube needs account verification first, SMS to Jacob's number failed).
Local to-dos done: quiz channel renamed Big Brain Quiz; TikTok renamed @bigbrainquiz82 / "Big Brain Quiz", all 15 old videos deleted; YT_CLIENT_SECRET rotated (produce run 50077108721 uploaded OK, old secret e4us disabled, not deleted). Left: phone-verify quiz channel, TikTok developer app (Jacob must log in), TikTok region (no setting).
Local runner installed (Windows; also installed Claude Code CLI via winget).
TikTok dev app "Big Brain Quiz uploader" created (individual, draft, NOT submitted): Login Kit + Content Posting API (Direct Post on), scopes user.info.basic/video.upload/video.publish, redirect + web URL = the gist URL, category Entertainment. TIKTOK_CLIENT_KEY set; TIKTOK_CLIENT_SECRET set. Review still needs: 1024px app icon, Terms of Service URL, Privacy Policy URL, review explanation text, demo video (sandbox required first). tiktok-auth not run.
TikTok auth: production key gives "unauthorized_client" until approved. Sandbox "Quiz test" created, but TikTok won't save even the sandbox without app icon + Terms of Service URL + Privacy Policy URL, so tiktok-auth can't run yet. Next: make icon (tools/make_branding.py?) and host ToS/Privacy pages, then sandbox target user = @bigbrainquiz82, sandbox key/secret, tiktok-auth. YouTube verify: Jacob's number is rejected (2-accounts/year limit likely); he'll use another number or the selfie video later.
