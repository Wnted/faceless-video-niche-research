# TikTok developer app: sandbox, auth, review
Status 2026-12-17: app "Big Brain Quiz uploader" (individual, id 7720264778334111762) EXISTS, production DRAFT, not submitted. Login Kit + Content Posting API (Direct Post on), scopes user.info.basic/video.upload/video.publish, category Entertainment, Web URL + redirect = https://gist.github.com/Wnted/80e7657e9bca6df7481223b8cf6d6b29. TIKTOK_CLIENT_KEY + TIKTOK_CLIENT_SECRET (production) are set. Do NOT create a new app.
Production key gives unauthorized_client until approved, so tiktok-auth needs the sandbox first.
Public pages (live 2026-12-17): ToS https://gist.github.com/Wnted/fa3b2d56eee9def7288ad38cf9a4fb38 , Privacy https://gist.github.com/Wnted/d9330975b35760e74c827f65aa40dcf1 (sources: docs/legal/).

1. Sandbox "Quiz test" (unsaved): icon assets/branding/tiktok_app_icon_1024.png, ToS URL + Privacy URL (above), same products/scopes/redirect as production. Add target user @bigbrainquiz82. Save.
2. Put the sandbox key/secret in TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET via stdin (production values go back after approval; Jacob pastes secrets, Claude clicks copy).
3. `gh workflow run tiktok-auth.yml -R Wnted/faceless-video-niche-research` → auth URL → approve → rerun with `-f code='<landing URL>'` (never echo it).
4. Record a short screen demo of the sandbox flow (auth + one post), fill production icon/ToS/Privacy/review explanation, submit for review.
Result line: sandbox auth ok?, review submitted?

Update 2026-12-17 15:30: sandbox saved, target user added, TIKTOK_CLIENT_KEY = sandbox key; TIKTOK_CLIENT_SECRET is WRONG (invalid_client). Next steps: vault Claude Handoffs/2026-12-17-1530-faceless-video-tiktok-sandbox.md.
