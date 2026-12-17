# Handoff: faceless video system (2026-12-17, afternoon)

## Goal
Earn as much money as possible with faceless short videos (YouTube Shorts + TikTok, Instagram later). $0 budget, fully automated; Jacob does as little as possible.

## Current state
- Repo `Wnted/faceless-video-niche-research` (private, branch main). GitHub Actions renders + uploads; Claude tokens only for weekly research review and script writing.
- **Big Brain Quiz** (YouTube @doubleduckyxp3201): `produce.yml` 2/day (15:07, 22:37 UTC). 8-question trivia (Open Trivia DB) + "find the odd flag" (`src/flags.py`). YouTube auto-upload WORKS, public allowed.
- **Facts**: `produce-facts.yml` 3/day, `src/facts.py` (Kokoro TTS, Pexels clips, word captions), queue `scripts/facts/queue/*.json` (6 scripts). NOT live: needs PEXELS_API_KEY, own YouTube channel, YT_REFRESH_TOKEN_FACTS (ideally 2nd Google Cloud project: YT_CLIENT_ID_FACTS/SECRET_FACTS; quota ~6 uploads/day/project).
- **Learning loop** `learn.yml` daily (Thompson sampling, `state/weights*.json`). **Research loop** `research.yml` Mondays (58 niches, YouTube API) + scheduled task `trig_01M4he2kuaU2pMa4au1pb48D` (Mon 08:12 UTC, fresh session, prompt starts `[automation]`) writes research/report-*.md, pivot only if ≥2x better 2 weeks running. It stores no connectors; may fail to open the repo (check first Monday).
- **TikTok**: `src/tiktok.py` official API, inbox mode (Jacob taps Post). Waiting on TikTok developer app.
- **Claude mods** usage-budget (4%/day weekly reserve, pauses `[automation]` prompts) + chat-handoff (auto handoff at 120k tokens → this note). Installed in every NEW cloud chat by the Default environment setup script (embedded tarball; repo Wnted/claude-mods is private, making it public was blocked by proxy). Not yet verified in a fresh chat. Source also in `claude-plugins/` here.
- **Obsidian vault** repo `Wnted/second-brain` (private). Claude pushed notes: `Claude Handoffs/`, `Faceless Video Business/` (Overview, Niche Research 2026-12-17, Money Plan, Jacob To-Do), `Claude Mods/`. Jacob is mid-setup of Obsidian Git on Windows (did GitHub sign-in; next: Git: Pull in Obsidian, then Commit-and-sync; if "unrelated histories" → Sync method = Rebase). Windows PCs can't be attached to cloud chats.

## Research (2026-12-17, small-channel 7-day medians)
Fun facts 1.95M · motivational quotes 1.08M · animal facts 876k · money comparison 859k · country comparison 349k · trivia ~147k · flag quiz ~144k.

## Money
Shorts $0.03–0.07/1k; TikTok Creator Rewards $0.4–1/1k (>60 s, 10k followers, US); long-form $2–10+/1k → biggest lever.

## Key decisions / preferences
Jacob is non-technical: numbered steps, direct links, plain words. Results first but low tokens; Python + workflows for anything automatable; git; loops not chats. Never ask for secrets in chat (GitHub secrets only); no unofficial TikTok bots. Pivot only if clearly better. Free 1-tap TikTok over paid.

## Open problems / risks
- Google client secret was visible in a screenshot → rotate later (Jacob said "not now").
- YouTube quota: quiz+facts+research can exceed 10k units on Mondays without a 2nd project.
- Weekly trigger may lack repo access.

## Next steps (Claude)
1. ~~Confirm vault synced~~ DONE (Jacob backups 13:41/13:59 in Wnted/second-brain).
2. ~~Weekly fact-script writer~~ DONE: cloud task `trig_01Vo6Wko91F3T9xyYsouCfJ9`, Sun 18:00 Europe/Copenhagen, Sonnet, repo attached as source, no connectors; skips if queue >= 30. Check its first run (2026-12-20) with RemoteTrigger list_runs.
3. ~~Long-form compilation~~ DONE: `longform.yml` Sundays 16:23 UTC, `src/longform.py` stitches 8-12 new quiz Shorts (from GitHub releases) into a 16:9 video (<15 min, unverified-channel limit), chapters + thumbnail (thumbnail only sticks once channel is phone-verified), uploads to quiz channel, state/longform.json. First run 2026-12-20; check it. `src/check_scripts.py` validates fact scripts.
4. Later: Motivation/Stoic channel, affiliate/TikTok Shop.

## Jacob still has to
rename YouTube channel to Big Brain Quiz · rename TikTok @viral.twitch.clip82, delete old videos, region US · PEXELS_API_KEY secret · Facts YouTube channel + YT_REFRESH_TOKEN_FACTS · TikTok developer app + TIKTOK_CLIENT_KEY/SECRET + run tiktok-auth · rotate Google client secret.

## Resume
"Continue the faceless video project: read CLAUDE.md and the latest note in docs/handoff/ in Wnted/faceless-video-niche-research."
