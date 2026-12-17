# Handoff: faceless video system (2026-12-17)

## Goal
Earn as much money as possible with faceless short videos (YouTube Shorts + TikTok), $0 budget, fully automated. Jacob does as little as possible.

## Current state (working)
- Repo `Wnted/faceless-video-niche-research` (private). GitHub Actions does all rendering/uploading; Claude tokens are only used for weekly research review + writing scripts.
- **Channel 1 "Big Brain Quiz"** (YouTube @doubleduckyxp3201, rename pending by Jacob): `produce.yml` 2/day (15:07, 22:37 UTC). Formats: 8-question trivia (Open Trivia DB) and "find the odd flag" puzzles (`src/flags.py`, 79 flags in assets/flags). Auto-upload to YouTube **works, public allowed** (secrets YT_CLIENT_ID/SECRET/REFRESH_TOKEN, YT_API_KEY set).
- **Channel 2 Facts**: `produce-facts.yml` 3/day, engine `src/facts.py` (Kokoro voice, Pexels clips, word captions), scripts queue `scripts/facts/queue/*.json` (6 written, ~190 words each, 10–12 facts, ~65 s). NOT live yet: needs PEXELS_API_KEY secret + its own YouTube channel + YT_REFRESH_TOKEN_FACTS (and ideally a 2nd Google Cloud project: YT_CLIENT_ID_FACTS/SECRET_FACTS, because quota is ~6 uploads/day/project at 1600 units each).
- **Learning loop** `learn.yml` daily: YouTube stats → Thompson-sampling weights per channel (`state/weights*.json`), matches manual uploads by "(Ep N)" in titles.
- **Research loop** `research.yml` Mondays: 58 niches via YouTube API (TikTok Creative Center scrape gets blocked). Weekly Claude review trigger `trig_01M4he2kuaU2pMa4au1pb48D` (Mon 08:12 UTC) writes research/report-*.md and applies pivot rule (switch only if ≥2x better 2 weeks in a row).
- **TikTok**: `src/tiktok.py` official Content Posting API, inbox mode (video lands in TikTok inbox, Jacob taps Post). Needs a TikTok developer app (sandbox) + secrets TIKTOK_CLIENT_KEY/SECRET + run workflow `tiktok-auth` with the redirect URL. Jacob chose free 1-tap over Upload-Post ($16–24/mo). Direct public post only after TikTok audit (unlikely for personal tools). TikTok account for quiz: @viral.twitch.clip82 (Jacob renaming to Big Brain Quiz + deleting old videos).
- Claude mods in `claude-plugins/` (marketplace at `.claude-plugin/marketplace.json`): `usage-budget` (usage bars, 4%/day weekly reserve, pauses prompts containing `[automation]`), `chat-handoff` (/handoff + button at 120k tokens; `/handoff-vault owner/repo` sets Obsidian repo). Both tested loaded in the old session (bugs fixed: JSX `h` shadowing; button can't submit a /command). Installed automatically in every new cloud chat by the Default environment's setup script (also published at github.com/Wnted/claude-mods, private). Not yet verified in a fresh chat.

## Research findings (2026-12-17, small-channel 7-day medians)
Motivational quotes 1.08M · fun facts 1.95M · animal facts 876k · money/country comparison 350–860k · trivia ~147k · geography/flag quiz ~144k. Satisfying-animation winners are AI art (not makeable at $0).

## Money plan
Shorts RPM ~$0.03–0.07; TikTok Creator Rewards ~$0.4–1 per 1k (videos >60 s, 10k followers, US region); long-form 8+ min $2–10+. **Next build: weekly auto-compiled 10–12 min 16:9 long videos** ("100 Trivia Questions", "50 Facts") per channel.

## Next steps (in order)
1. Jacob: PEXELS_API_KEY secret (pexels.com/api) — was asked, not confirmed.
2. Jacob: create YouTube channel for Facts (brand channel), get refresh token via OAuth Playground (same steps as channel 1), secret YT_REFRESH_TOKEN_FACTS. Prefer 2nd Google Cloud project for quota.
3. Claude: weekly script-writer scheduled task (writes ~24 fact scripts/week into scripts/facts/queue, accurate facts only, 180–210 words, topics weighted by state/weights_facts.json). Prompt must start with `[automation]`.
4. Claude: long-form compilation workflow (biggest revenue lever).
5. Jacob: TikTok developer app → tiktok-auth.
6. Obsidian: vault repo is `Wnted/second-brain` (private, chat-handoff default). Claude pushed project notes there (folders `Claude Handoffs/`, `Faceless Video Business/`, `Claude Mods/`). Jacob is setting up Obsidian Git on his Windows PC (Git Credential Manager sign-in step); he must **Pull first** (or set Sync method = Rebase) so his vault merges with those notes. Windows PCs can't be attached to cloud chats.
7. Later: Motivation/Stoic channel (reuse facts engine, deep voice), affiliate/TikTok Shop.

## Jacob's preferences
Results first, but minimal tokens; Python scripts for anything automatable; use git; loops not chats; step-by-step instructions with direct links (he is not technical); never paste secrets in chat; English.

## Resume in a new chat
"Continue the faceless video project: read CLAUDE.md and the latest note in docs/handoff/ in Wnted/faceless-video-niche-research."
