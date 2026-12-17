# Handoff: faceless video system (2026-12-17, 14:42 UTC)

## Goal (Jacob)
Earn AS MUCH money as possible (not just the Claude Max subscription) with faceless videos, with Claude doing as much as possible at the lowest token cost. Use ~85% of weekly usage every week. Be better than competing channels. Rules: CLAUDE.md.

## Current state (all heavy work in GitHub Actions, repo Wnted/faceless-video-niche-research, main)
- **Big Brain Quiz** (YouTube, renamed from @doubleduckyxp3201; main Google project): `produce.yml` now **4 Shorts/day** (3 on Mon for research quota). Upload works (5 videos). Long-form: `longform-quiz.yml` Sat 14:00 UTC (50-question native 16:9), `longform.yml` Sun 16:23 UTC (Shorts compilation). First runs 19/20 Dec; compare after ~4 weeks.
- **Facts** (`produce-facts.yml` 3/day, minus Wed+Sat 13:47) and **Motivation/Stoic** (`produce-motivation.yml` 3/day): gated, NOT live. Need a stock key (PEXELS_API_KEY or PIXABAY_API_KEY) + channel login (state/yt_<ch>.enc via `youtube-auth`). Queues: facts 16 (007-016 added today), motivation 21.
- **Long-form Facts (NEW)**: `longform-facts.yml` Wed+Sat 13:47 UTC, `src/longform_facts.py` re-cuts 8-12 posted facts scripts (scripts/facts/done) as 16:9 chapters (~10 min) with landscape footage, thumbnail, chapters. Uploads to the facts channel (CHANNEL=facts_long, YT_TOKEN_CHANNEL=facts). Smoke test (2 chapters) passed 14:28.
- **Stock footage**: Pexels paused new API keys → `src/facts.py` now tries Pexels then **Pixabay** (PIXABAY_API_KEY). `facts.build(size=...)` supports 16:9. Vertical smoke test passed after the change.
- **Affiliate (NEW)**: `upload_youtube.py` puts repo variable AFFILIATE_<QUIZ|FACTS|MOTIVATION> (via env AFFILIATE_LINE) on top of every description. Variables not set yet.
- **Branding**: assets/branding/{quiz,facts,motivation}_{profile,banner}.png (tools/make_branding.py).
- **TikTok**: renamed @bigbrainquiz82 "Big Brain Quiz", old videos deleted. Posting waits on the developer app.
- **Google**: 2nd project disco-light-517911-d4 has YouTube API + Desktop OAuth client; secrets YT_CLIENT_ID_FACTS/SECRET_FACTS set. YT_CLIENT_SECRET (main) rotated, old one disabled.
- **Scheduled cloud tasks**: weekly script writer `trig_01Vo6Wko91F3T9xyYsouCfJ9` (Sun 18:00 CET), research review `trig_01M4he2kuaU2pMa4au1pb48D` (Mon 11:12 UTC).

## Local tasks (Jacob's Windows laptop does browser work)
Runner (now in Wnted/second-brain, `Claude Mods/local-runner`, every 15 min) opens a local `claude --chrome` for each `local-tasks/NNN-*.md`; finished ones go to local-tasks/done/ with a result line. Rules: local-tasks/README.md.
- 001 branding: moved to done/ but no result line yet (check handles: quiz @?, TikTok @bigbrainquiz82).
- 002 Pixabay key + YouTube account verification (SMS failed; try voice call / other number / ID) + create "Mind Blown Facts" and "Stoic Mindset" + youtube-auth for facts and motivation.
- 003 TikTok developer app (Jacob logs in) + keys + tiktok-auth.
- 004 Amazon Associates sign-up + AFFILIATE_* repo variables.

## Key decisions / preferences
- Jacob is non-technical: never hand him manual steps; route laptop/browser work to local-tasks and check results yourself (GitHub), don't ask him to report back. Secrets only via `gh secret set` stdin.
- Scripts over reasoning wherever cheaper (cloud and local). Cloud tasks: Sonnet, gated.
- Long-form twice/week, not daily (reused-content risk, quota, too little material).
- Quota: main project = quiz 4/day + quiz long-forms + research; 2nd = facts 3 + motivation 3 (+ facts long-form replaces a Short on Wed/Sat).
- One chat at a time on this repo; `git pull --rebase` before push.

## Open problems / risks
- YouTube verification by SMS failed; blocks new channels, thumbnails, >15 min.
- Amazon Associates closes accounts without 3 sales in 180 days.
- New API project may force uploads to private (audit form: https://support.google.com/youtube/contact/yt_api_form). Check first facts/motivation uploads are public.
- longform-facts run 50077986489 (Pixabay code) was still running at handoff; check it.

## Next steps (Claude)
1. Watch local-tasks/done/ for 002-004; after 002: run `produce-facts` and `produce-motivation` once (workflow_dispatch), confirm public uploads + real footage.
2. Put final @handles into descriptions/branding once 001's result is in.
3. After 2026-12-20: check longform-quiz, longform, writer and research runs; quiz views; learning loop.
4. Benchmark top channels per niche in the weekly research review (hooks, thumbnails, times); drop weak formats after 2 weeks.
5. Later: original long-form scripts if long-form pays; Instagram Reels; more niches/channels (each with own niche and original content).

## Jacob still has to
Only answer the local sessions (phone/verification codes, logins, Amazon tax info). Nothing manual otherwise.

## Resume
"Continue the faceless video project: read CLAUDE.md and the latest note in docs/handoff/ in Wnted/faceless-video-niche-research."
