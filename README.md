# Faceless trivia quiz channel (TikTok + YouTube Shorts)

Fully automated, $0. GitHub Actions renders ~70 s vertical quiz videos (8 questions, easy → hard,
timer, reveal, neural voice), uploads to YouTube, and publishes each video as a GitHub Release for TikTok.

## Loops
| Loop | When | What | Self-check / stop |
|---|---|---|---|
| `produce` | 2×/day | new quiz → YouTube upload → Release (TikTok file + caption) | never reuses a question (`state/used_questions.json`); kill switch: repo variable `PAUSED=true` |
| `learn` | daily | reads real views/likes/comments of videos ≥48 h old → Thompson-sampling weights for category, hook, voice, theme | 15% exploration, untested options tried first |
| `research` | Mondays | live YouTube API stats (top Shorts, last 7 days, 30 niches, small-channel wins) + TikTok Creative Center trending hashtags | writes `research/data-*.json` |
| `winners` | daily, Claude at most once a week | plain Python saves the most viewed videos per niche and `state/winners_digest.md`; Claude writes a dated entry in `docs/winners.md` and applies the pivot rule (switch only if clearly better 2 weeks running) | run turns red without that entry; `state/report.md` warns when data is 3+ days or the write-up 10+ days old |

## One-time setup (you)
1. **Google Cloud** (console.cloud.google.com): new project → enable *YouTube Data API v3*.
   - Credentials → *API key* → repo secret `YT_API_KEY`.
   - OAuth consent screen (External, add yourself as test user, then **Publish app**) → Credentials → *OAuth client ID* (Desktop) → download `client_secret.json`.
   - On your computer: `pip install google-auth-oauthlib && python scripts/get_youtube_token.py client_secret.json`
     → repo secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
   - **Important:** uploads from an unverified API project are locked to *private* until the project passes
     YouTube's free API compliance audit. Apply: https://support.google.com/youtube/contact/yt_api_form
     Until approved, upload Shorts manually from the Releases page (same mp4 + title).
2. **TikTok:** Creator Rewards is not available to this account (docs/money-research.md), so TikTok is reach, not income. Never
   claim another country for the account. Each day open the repo's **Releases** on your phone, download the mp4, post with `tiktok_caption.txt`. (TikTok's API only allows
   public auto-posting for audited apps.)
3. Actions → enable workflows → run `produce` once manually to test.

Question data: Open Trivia Database / OpenTriviaQA, CC BY-SA 4.0 (credited in every description).
