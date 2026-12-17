# Handoff: faceless video system (2026-12-17, 13:11 UTC)

## Goal
Earn as much money as possible with faceless videos (YouTube Shorts + long-form, TikTok, Instagram later). $0 budget, fully automated. Jacob said: "do whatever you want to earn the most money (research and such)", so Claude has free rein on strategy.

## Current state
- Repo `Wnted/faceless-video-niche-research` (private, main). GitHub Actions renders and uploads; Claude tokens only for weekly research and script writing.
- **Big Brain Quiz** (YouTube @doubleduckyxp3201): `produce.yml` 2/day (15:07, 22:37 UTC). 8-question trivia + "find the odd flag" (6 rounds). Upload WORKS. Each video is also saved as a GitHub release `quiz-<stamp>` (last 40 kept). Only 3 videos are on YouTube so far.
- **Long-form (NEW)**: `longform.yml` Sundays 16:23 UTC; `src/longform.py` downloads 8-12 unused quiz releases (REST asset API, not `gh release download`), makes a 16:9 video (blurred bg, "QUIZ n OF N" label, intro/outro cards, chapters, thumbnail), under 15 min (unverified-channel limit), uploads to the quiz channel (CHANNEL=quiz_long → state/videos_quiz_long.json). State: state/longform.json. Tested locally on 2 videos and it worked. First real run 2026-12-20; skips if fewer than 8 new videos. `upload_youtube.py` now sets meta["thumbnail"] if present (fails quietly until the channel is phone-verified).
- **Native long-form quiz (NEW, 2nd session)**: `longform-quiz.yml` Saturdays 14:00 UTC; `src/longform_quiz.py` renders a native 1920x1080 50-question quiz (GK + 4 random category rounds, 10 each, easy→hard, 5 s timer), ~10.5 min (>8 min = mid-rolls, <15 min = unverified limit), chapters + thumbnail, uploads to the quiz channel (CHANNEL=quiz_long, category 24). Push to the script/workflow = 6-question smoke test kept as artifact (run #1 passed 2026-12-17, 99.9 s). `questions.pick` takes a difficulty plan.
- **Motivation/Stoic (NEW 13:40 UTC)**: `produce-motivation.yml` 3/day, same engine as facts (`facts.build(badge=None, dark grade)`), 21 scripts in `scripts/motivation/queue`. **Gated**: facts + motivation only run when PEXELS_API_KEY and the channel login exist (gate job). Login without Python: `youtube-auth.yml` + `src/yt_auth.py` (token encrypted in state/yt_<ch>.enc; uses _FACTS client = 2nd Google project). `smoke-test.yml` renders both on push (passed). Jacob checklist: vault `Faceless Video Business/Money Setup (one sitting).md`.
- **Facts**: `produce-facts.yml` 3/day, `src/facts.py`, queue `scripts/facts/queue/` (6). NOT live: needs PEXELS_API_KEY, own YouTube channel, YT_REFRESH_TOKEN_FACTS (ideally 2nd Google Cloud project: YT_CLIENT_ID_FACTS/SECRET_FACTS). `src/check_scripts.py` validates queue scripts (prints size, next id, titles).
- **Scheduled tasks**: script writer for facts AND motivation (one session, gated by queue size) `trig_01Vo6Wko91F3T9xyYsouCfJ9` (Sun 18:00 Copenhagen, Sonnet, skips if queue ≥30; created by http_api, so agents can't edit it: Jacob edits at claude.ai/code/routines). Weekly research review `trig_01M4he2kuaU2pMa4au1pb48D` (Mon 11:12 UTC; research.yml moved to Mon 09:23 UTC for quota; also fixes failed Actions runs).
- **Learning loop** `learn.yml` daily; **research** `research.yml` Mondays.
- **TikTok**: `src/tiktok.py` official API, inbox mode. Waiting on TikTok developer app.
- **Claude mods** usage-budget, chat-handoff, automation-cap: installed by the Default env setup script. VERIFIED 2026-12-17 13:48 UTC in a fresh chat (all 3 in installed_plugins.json, setup script succeeded).
- **Obsidian vault** `Wnted/second-brain`: synced and working (Jacob's backups pushed 13:41/13:59 CET).

## Research (2026-12-17, small-channel 7-day medians)
Fun facts 1.95M · motivational quotes 1.08M · animal facts 876k · money comparison 859k · country comparison 349k · trivia ~147k · flag quiz ~144k.

## Money
Shorts $0.03–0.07/1k; TikTok Creator Rewards $0.4–1/1k (>60 s, 10k followers); long-form $2–10+/1k, the biggest lever. YPP: 1k subs + 4k long-form watch hours, or 10M Shorts views in 90 days.

## Key decisions / preferences
Jacob is non-technical: one step at a time, direct links, exact button names, plain words. Never ask for secrets in chat (GitHub secrets only). Results first but low tokens: Python + Actions, git, loops not chats. Pivot only if ≥2x better 2 weeks running. No unofficial TikTok bots.

## Open problems / risks
- Google client secret was visible in a screenshot; rotate later.
- YouTube quota: quiz + facts + long-form + research could exceed 10k units/day without a 2nd project (upload = 1600).
- Long-form first run untested in Actions (ffmpeg drawtext font path, gh token). Check 2026-12-20.
- Scheduled tasks may lack repo access; check first runs.

## Next steps (Claude)
1. After 2026-12-20: check the longform and produce runs (`gh api repos/Wnted/faceless-video-niche-research/actions/runs`) and the fact writer's first run.
   Also check the first native long-form quiz run (Sat 2026-12-19, longform-quiz.yml) and its views vs the Sunday compilation; drop the weaker one after ~4 weeks.
2. Native long-form: trivia DONE (longform_quiz.py); next 16:9 facts compilations once Facts is live.
3. Motivation/Stoic channel (2nd highest niche), affiliate/TikTok Shop.

## Jacob still has to
PEXELS_API_KEY secret (asked; steps: pexels.com/api → key → github.com/Wnted/faceless-video-niche-research/settings/secrets/actions/new) · Facts YouTube channel + YT_REFRESH_TOKEN_FACTS · phone-verify YouTube channel (unlocks thumbnails + >15 min) · rename YouTube channel to Big Brain Quiz · rename TikTok @viral.twitch.clip82, delete old videos, region US · TikTok developer app + keys + run tiktok-auth · rotate Google client secret.

## Resume
"Continue the faceless video project: read CLAUDE.md and the latest note in docs/handoff/ in Wnted/faceless-video-niche-research."
