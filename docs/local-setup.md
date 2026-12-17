# Local setup task (run in a LOCAL Claude session on Jacob's computer, with Claude in Chrome)

Jacob is non-technical. Act directly, keep tokens low, tell him in one short line only when he must act himself (CAPTCHA, phone code, Google 2-step, consent "Allow"). Never print any key, secret or auth code in chat or logs; pass secrets to `gh secret set NAME --repo Wnted/faceless-video-niche-research` via stdin only. Ask Jacob before creating/changing anything in Google Cloud. Stop and report if a step fails.

1. **Pexels key**: sign in/up at https://www.pexels.com (Google sign-in if offered) → https://www.pexels.com/api/new/ (project "Faceless videos", description "Background footage for my own YouTube videos", URL https://youtube.com, accept terms) → Generate → save as secret `PEXELS_API_KEY`. Check with `gh secret list --repo Wnted/faceless-video-niche-research`.
2. **2nd Google Cloud project** (upload quota). Existing: avian-outrider-517911-h6, quiz-shorts-517911 ("quiz-shorts"), disco-light-517911-d4 ("My Project 4368"); reuse disco-light if the quiz channel doesn't use it. Enable "YouTube Data API v3", OAuth consent screen (External, Jacob as test user), OAuth client type **Desktop app** → secrets `YT_CLIENT_ID_FACTS`, `YT_CLIENT_SECRET_FACTS`.
3. **Two YouTube channels** on Jacob's account (https://www.youtube.com/channel_switcher → Create a channel): "Mind Blown Facts", "The Old Stoa" (handle @TheOldStoa; "Stoic Mindset" is taken by a big channel). Phone verify at https://www.youtube.com/verify (Jacob enters the code).
4. **Connect each channel**: run workflow `youtube-auth` for `facts`, then `motivation` (`gh workflow run youtube-auth.yml -f channel=<ch>` or the Actions tab; first run with empty code) → open the link in the run summary → sign in, choose the right channel → copy the http://localhost/?code=... address → run again with that code. Both must succeed.

Finish: `git pull --rebase`, add one line "Local setup done: <what>" to the newest docs/handoff note, commit, push to main. (A cloud chat watches main and takes over from there.) Then tell Jacob in 3 lines what's done and what's left.

## Part 2: Jacob's other to-dos (do after Part 1; same rules)
5. **Verify the quiz channel** (@doubleduckyxp3201): https://www.youtube.com/verify, Jacob types the phone code. Unlocks custom thumbnails and videos over 15 min.
6. **Rename the quiz channel** to "Big Brain Quiz": https://studio.youtube.com → Customization → Basic info → Name → Publish.
7. **TikTok tidy-up** (TikTok web, https://www.tiktok.com/profile): rename @viral.twitch.clip82 to a quiz name (e.g. bigbrainquiz + digits if taken) and display name "Big Brain Quiz". List the old videos and ask Jacob once before deleting them all. Region can't be set in the app; skip it if no setting exists.
8. **TikTok developer app**: https://developers.tiktok.com → Manage apps → Connect an app. Products: Login Kit + Content Posting API; scopes user.info.basic, video.upload, video.publish; redirect URI `https://gist.github.com/Wnted/80e7657e9bca6df7481223b8cf6d6b29`; fill the app details (name "Big Brain Quiz uploader", category Entertainment, description "Uploads my own quiz videos to my own account"), submit for review. Save Client key/secret via stdin as `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`. If TikTok allows sandbox authorization before review, run workflow `tiktok-auth` with the URL you land on after authorizing; otherwise note "TikTok app in review".
9. **Rotate the Google client secret** of the MAIN project (the quiz channel's OAuth client, secret `YT_CLIENT_SECRET`): Google Cloud → APIs & Services → Credentials → that OAuth client → Add secret → save the new one via stdin as `YT_CLIENT_SECRET` → run workflow `produce` once (`gh workflow run produce.yml`) and wait for success → only then disable/delete the OLD secret. If the run fails, do not delete the old secret; report.

Finish Part 2 the same way: add a line "Local to-dos done: <what>, left: <what>" to the newest handoff note, commit, push.

## Part 3: install the auto-runner (do this even if Part 1/2 had problems)
So Jacob never has to start local sessions again. Ask Jacob once: "Install a small job that opens a Claude window when there's a task for your computer? (checks GitHub every 15 min)".
- Clone the repo to `~/faceless-video-niche-research` (home folder) if it isn't there; `gh auth status` must be logged in.
- **Windows**: `schtasks /Create /SC MINUTE /MO 15 /TN "Claude local runner" /TR "powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File %USERPROFILE%\faceless-video-niche-research\tools\local-runner.ps1" /F`
- **Mac**: a LaunchAgent `~/Library/LaunchAgents/com.wnted.claude-local-runner.plist` running `/bin/bash ~/faceless-video-niche-research/tools/local-runner.sh` with StartInterval 900, then `launchctl load` it.
- Check `claude --chrome --help` works (Claude in Chrome); if the flag doesn't exist, the runner falls back to plain `claude`.
- Test: the runner must exit quietly now (local-tasks/ has no waiting task).
Add "Local runner installed (<OS>)" to the handoff line.
