# Finish everything that needs the laptop (one session, replaces 002, 003, 004)
Jacob (2026-12-17 17:00): stop the many local chats; ONE local session finishes all browser work. Close/ignore any other local chat still working on TikTok.
FIRST: `git mv local-tasks/005-finish-everything.md local-tasks/running-005-finish-everything.md`, commit, push (so the runner doesn't start a second copy).
Repo: Wnted/faceless-video-niche-research (clone/pull it). Rules: local-tasks/README.md (secrets only via `gh secret set ... ` stdin, never in chat; ask Jacob before paying/deleting; tell him one line at a time only what he must do himself: codes, logins, camera).
Work in this order (most money first). If a step is blocked on Jacob, ask him, and if he doesn't answer, skip and go on.

## A. Facts + Stoic channels (biggest win: 6 more Shorts/day, all code is ready)
PROGRESS 2026-12-17 ~17:30 (desktop chat): A1 done (PIXABAY_API_KEY set, tested 200). A2: phone already verified, but creating channels needs "advanced features": Jacob sent the 6 s video selfie, Google says up to 24 h. Then continue A3 (Chrome on DESKTOP-AJL6KTC, account has Big Brain Quiz).
1. Pixabay key: log in at https://pixabay.com (Google sign-in ok) -> https://pixabay.com/api/docs/ shows "Your API key". `gh secret set PIXABAY_API_KEY -R Wnted/faceless-video-niche-research` (stdin).
2. YouTube verification: https://www.youtube.com/verify. SMS to Jacob's number failed twice: try "Call me with an automated voice message" first, then another number Jacob has; last resort YouTube Studio -> Settings -> Channel -> Feature eligibility -> verify with video selfie/ID (Jacob does the camera part).
3. Create channels at https://www.youtube.com/channel_switcher -> Create a channel: "Mind Blown Facts", "The Old Stoa" (handle @TheOldStoa). Upload branding: assets/branding/facts_{profile,banner}.png and motivation_{profile,banner}.png; descriptions: facts = "Mind-blowing facts every day: science, history, animals and the world. Short, true and surprising.", stoic = "Daily Stoic wisdom from Marcus Aurelius, Seneca and Epictetus. Build discipline, calm and a strong mind."
4. Connect: `gh workflow run youtube-auth.yml -R Wnted/faceless-video-niche-research -f channel=facts` -> open the link in the run summary -> sign in, pick "Mind Blown Facts" -> copy the http://localhost/?code=... address -> rerun with `-f code='<address>'` (don't echo it). Then the same with channel=motivation and "The Old Stoa". Both runs must succeed.
5. Test: `gh workflow run produce-facts.yml -R Wnted/faceless-video-niche-research` and `produce-motivation.yml`; when done, check in YouTube Studio that the videos are PUBLIC and show real footage. If the API made them private, fill https://support.google.com/youtube/contact/yt_api_form (API audit for project disco-light-517911-d4) and note it.

## B. TikTok review (so posts go public automatically)
Sandbox app "Quiz test" auth works (tiktok-auth succeeded 16:14); unaudited apps can only post privately. Production app "Big Brain Quiz uploader" (id 7720264778334111762) is a DRAFT.
1. Record a short screen demo (Windows: Win+Alt+R / Xbox Game Bar, or Clipchamp) of: the tiktok-auth link -> TikTok consent screen -> approved, then a `tiktok-post` run and the video in TikTok. Save as MP4.
2. In https://developers.tiktok.com/apps -> production app: icon assets/branding/tiktok_app_icon_1024.png, ToS https://gist.github.com/Wnted/fa3b2d56eee9def7288ad38cf9a4fb38 , Privacy https://gist.github.com/Wnted/d9330975b35760e74c827f65aa40dcf1 , review explanation: "Personal tool that uploads my own daily quiz videos from my GitHub Actions pipeline to my own TikTok account (@bigbrainquiz82) via Login Kit + Content Posting API (Direct Post).", attach the demo -> Submit for review.
3. Do NOT put the production key/secret back yet (sandbox keeps working until approval). Note "review submitted" in the result line.

## C. Amazon affiliate links
PROGRESS 2026-12-17 ~17:45: C DONE. Associates account approved-pending (US, tracking ID bigbrainqui04-20, website = Big Brain Quiz channel; add facts + stoic channel URLs in Associates Central once they exist). AFFILIATE_QUIZ/FACTS/MOTIVATION set (tagged search links; Stoic books via ISBN dp links). amazon.com is blocked for Claude in Chrome, Amazon CAPTCHA fails while the extension controls a tab (Jacob had to click Finish himself). Must get 3 sales by ~2027-06-15.
1. Sign up at https://affiliate-program.amazon.com with Jacob's Amazon login (Jacob answers tax/payment himself; websites = the three YouTube channel URLs). Ask Jacob before submitting.
2. SiteStripe short links: QUIZ = Trivial Pursuit + a trivia question book; FACTS = a best-selling fun-facts book; MOTIVATION = "Meditations" (Gregory Hays) + Seneca "Letters from a Stoic".
3. `gh variable set AFFILIATE_QUIZ|AFFILIATE_FACTS|AFFILIATE_MOTIVATION -R Wnted/faceless-video-niche-research --body '<emoji line per product with link>\n(As an Amazon Associate I earn from qualifying purchases.)'`

## D. Handles
Write the final @handles of all YouTube channels and TikTok into the result line (001 never recorded them).

## E. Last: let cloud chats reach this laptop
Tell Jacob (one line): close Claude, then start it normally (NOT "Run as administrator"), so cloud chats can use the laptop directly and no more local chats are needed.

## Done
`git mv` running-005 to local-tasks/done/005-finish-everything.md, add at the bottom: `Result: A <ok/blocked why> | B <submitted?> | C <approved/pending, vars set> | D <handles>`. Commit, push.
