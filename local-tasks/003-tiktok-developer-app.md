# TikTok developer app (unlocks automatic TikTok posting for all channels)
Last time this stopped because Jacob had to log in. Tell him in one line: "Log in to TikTok for Developers in the Chrome window, then tell me".
1. https://developers.tiktok.com → Log in (with the @bigbrainquiz82 TikTok account) → Manage apps → Connect an app (individual developer).
2. App: name "Big Brain Quiz uploader", category Entertainment, description "Uploads my own quiz and fact videos to my own TikTok account.", icon assets/branding/quiz_profile.png. Terms/privacy URLs if required: https://github.com/Wnted/faceless-video-niche-research (or ask Jacob for a page).
3. Products: Login Kit + Content Posting API (enable "Direct Post" if offered). Scopes: user.info.basic, video.upload, video.publish. Redirect URI: `https://gist.github.com/Wnted/80e7657e9bca6df7481223b8cf6d6b29`.
4. Save Client key / Client secret via stdin: `gh secret set TIKTOK_CLIENT_KEY -R Wnted/faceless-video-niche-research`, same for TIKTOK_CLIENT_SECRET.
5. Submit for review. If sandbox lets the owner authorize now: open the auth URL printed by `gh workflow run tiktok-auth.yml` docs / `python src/tiktok.py url` (needs the key in env), approve, then `gh workflow run tiktok-auth.yml -R Wnted/faceless-video-niche-research -f code='<landing URL>'` (don't echo it).
Result line: app status (in review / live), whether tiktok-auth succeeded.
