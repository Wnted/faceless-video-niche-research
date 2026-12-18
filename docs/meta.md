# Instagram + Facebook Reels (auto-post)

Status 2026-12-17: code ready (`src/meta_reels.py`, `.github/workflows/meta-post.yml`, a step in all 4 produce workflows).
It does nothing until the secrets below exist. Then every new Short also goes out as a Reel on Instagram and the channel's Facebook Page.

## Does Meta pay in Denmark? (researched 2026-12-17)

- **Instagram: no direct pay for Reels.** The Reels Play bonus is closed (stopped in the US/India March 2023, South Korea March 2024), and no 2026 bonus covers Denmark ([Instagram Help](https://help.instagram.com/ipad-app/183392733628561), [Meta 2023](https://about.fb.com/news/2023/11/giving-creators-more-ways-to-earn-money-on-facebook-and-instagram/)). Instagram is worth it for reach and a bio link: the Amazon storefront or affiliate link, plus traffic to the YouTube channels.
- **Facebook: Content Monetization can pay for Reels.** In Oct 2024 Meta merged in-stream ads, Ads on Reels and the Performance bonus into one program ([Meta](https://about.fb.com/news/2024/10/monetize-content-facebook/), [Facebook Creators](https://creators.facebook.com/introducing-facebook-content-monetization/)). It is **invite-only**. You can ask to join from the Page's Monetization tab in the Professional dashboard. I could not confirm Denmark on Meta's own country list. A Danish agency lists Denmark as "likely, check your Monetization tab" ([Make Influence](https://www.makeinfluence.com/en/academy/facebooks-creator-fast-track-and-content-monetization-a-new-channel-for-brand-and-influencer-marketing)). Creator Fast Track, the guaranteed USD 1,000/month offer, is US/Canada only (same source).
- **Risk:** since July 2025, and harder since March 2026, Facebook demotes and demonetizes *unoriginal* content: reposts of other people's videos or near-duplicates with small edits ([Meta Creators](https://creators.facebook.com/blog/combating-unoriginal-content), [Meta March 2026](https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook/), [TechCrunch](https://techcrunch.com/2025/07/14/following-youtube-meta-announces-crackdown-on-unoriginal-facebook-content)). Our videos are our own renders, uploaded as clean files with no TikTok watermark, so this should be fine. Stock clips + AI voice is still a judgment call, so watch the Page's "Support home" for monetization warnings.
- **Verdict:** free extra distribution for zero work once set up. Facebook money is only a maybe, behind an invite. Start with **facts**, the top niche. Add the others once facts shows views.

## How it posts (official APIs, no public URL needed)

- Instagram: [Content Publishing API](https://developers.facebook.com/documentation/instagram-platform/content-publishing) with a [resumable upload](https://developers.facebook.com/documentation/instagram-platform/content-publishing/resumable-uploads). Create a `REELS` container, send the bytes to `rupload.facebook.com`, wait for `FINISHED`, then `media_publish`. Limit: 100 posts per 24 h.
- Facebook Page: the [Reels Publishing API](https://developers.facebook.com/documentation/video-api/guides/reels-publishing): `video_reels` start, send the bytes to rupload, then finish with `PUBLISHED`. Limit: 30 per 24 h per Page. Spec: 3 to 90 s, 9:16, AAC 48 kHz. Our renders have 24 kHz audio, so the script re-encodes the audio first (video is copied).
- The repo is **private**, so GitHub release URLs are not public (tested: 404 without login). That is why the script uploads the file bytes and does not use `video_url`.
- Each tag is posted once. Done posts are recorded in `state/meta_posted.json`, so re-runs never double-post.
- Kill switch: set the repo variable `META_OFF=true`. The AI label (`is_ai_generated`) is on by default, the same as TikTok `is_aigc`. Set `META_AI_LABEL=false` to turn it off.
- Manual or backfill post: Actions, then **meta-post**, then pick the channel and leave the tag blank for the newest release. `check_only` tests the setup without posting.

## Secrets (one set per channel: QUIZ, FACTS, FACTS_ES, MOTIVATION)

| Secret | What |
|---|---|
| `META_PAGE_TOKEN_<CH>` | Page access token that never expires (from step 6). Used for both IG and FB. |
| `FB_PAGE_ID_<CH>` | Facebook Page id. If it is missing, Facebook is skipped. |
| `IG_USER_ID_<CH>` | Instagram professional account id linked to that Page. If it is missing, Instagram is skipped. |

**Token refresh:** a Page token made from a *long-lived* user token has **no expiry** ("Expires: Never" in the [Access Token Debugger](https://developers.facebook.com/tools/debug/accesstoken/)). It only dies if you change your Facebook password, remove the app, lose admin on the Page, or Meta forces a security check. Then redo steps 5 and 6. A failed post never breaks the produce run (`continue-on-error`).

## Jacob steps (start with facts, about 20 min)

1. Create a Facebook Page for the channel: https://www.facebook.com/pages/create (name it like the YouTube channel, category "Education" or "Entertainment website").
2. Create an Instagram account with the same name in the Instagram app. Then go to Settings > "Account type and tools" > "Switch to professional account" > Creator.
3. Link Instagram to the Page: https://business.facebook.com/latest/settings/instagram_account > Add > log in to the new Instagram account.
4. Create a Meta developer account (log in with your Facebook, verify your phone): https://developers.facebook.com/async/registration. Then create an app: https://developers.facebook.com/apps/creation/ > use cases **"Manage everything on your Page"** and **"Manage messaging & content on Instagram"** (Instagram API with Facebook Login). The app can stay in Development mode. Your own Pages and accounts work without App Review because you are the app admin.
5. Open the Graph API Explorer: https://developers.facebook.com/tools/explorer/ > choose your app > "User Token" > add the permissions `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `business_management` > **Generate Access Token** > tick the Page and the Instagram account. Copy the token (valid 1 hour).
6. In PowerShell in the repo folder (App ID and App Secret are on https://developers.facebook.com/apps/ > your app > App settings > Basic):
   `$env:META_APP_ID="<app id>"; $env:META_APP_SECRET="<app secret>"; python src/meta_reels.py token` > paste the token and press Enter. It lists your Page and IG ids. Then run `python src/meta_reels.py token facts <PAGE_ID>` and paste again. That stores the 3 secrets with `gh secret set` and prints nothing secret.
7. Test: https://github.com/Wnted/faceless-video-niche-research/actions/workflows/meta-post.yml > Run workflow > channel `facts`, `check_only` ticked. Green = done. After that, every new facts video posts itself.
8. Later, for money: the Page's Professional dashboard > **Monetization** > ask to join Content Monetization. If Meta invites you, add your payout details there (only you can do this).
