# Pixabay key + YouTube verification + the 2 new channels
Context: Pexels paused new API keys, so stock footage now comes from Pixabay (code already supports it). SMS verification to Jacob's number failed last time.

1. **Pixabay key**: sign up/log in at https://pixabay.com (Google sign-in is fine) → https://pixabay.com/api/docs/ shows "Your API key" when logged in. Save via stdin: `gh secret set PIXABAY_API_KEY --repo Wnted/faceless-video-niche-research`.
2. **YouTube account verification** (needed before new channels / youtube-auth): https://www.youtube.com/verify. Ask Jacob which number to use, then try in this order: "Call me with an automated voice message" (voice call often works when SMS fails) → SMS again → another phone number Jacob has. If all fail: YouTube Studio → Settings → Channel → Feature eligibility → "Intermediate/Advanced features" → verify with video selfie or ID (Jacob does the camera part).
3. **Create channels** (https://www.youtube.com/channel_switcher → Create a channel): "Mind Blown Facts", "Stoic Mindset".
4. **Connect them**: workflow `youtube-auth` for `facts`, then `motivation` (`gh workflow run youtube-auth.yml -R Wnted/faceless-video-niche-research -f channel=facts`; first run empty code → link in run summary → sign in, choose the right channel → copy the http://localhost/?code=... address → `gh workflow run ... -f channel=facts -f code='<address>'` without echoing it in chat). Both must succeed.
5. If local-tasks/done/001-branding.md skipped these channels, apply its branding to them now.

Result line: which steps worked; final channel @handles.
