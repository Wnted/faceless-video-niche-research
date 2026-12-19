# Turn on watch-time tracking for quiz + facts (YouTube Analytics API + re-connect)
FIRST: `git mv local-tasks/008-analytics-reauth.md local-tasks/running-008-analytics-reauth.md`, commit, push.
Repo: Wnted/faceless-video-niche-research. Why: report.py (src/watchtime.py) now shows long-form watch time, the YPP 8,000-hour counter
and the compilation-vs-native verdict, but tokens lack the `yt-analytics.readonly` scope. yt_auth.SCOPES asks for it since 2026-12-19.
1. Enable "YouTube Analytics API" in BOTH Google Cloud projects (in Chrome, Jacob's Google account):
   - main project (the one behind secret YT_CLIENT_ID, quiz): https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com -> pick the project -> Enable.
   - 2nd project (behind YT_CLIENT_ID_FACTS, facts + motivation): same link, switch project, Enable.
   If the OAuth consent screen is in "Testing", nothing else is needed; if it lists scopes, add `.../auth/yt-analytics.readonly`.
2. Re-connect quiz: `gh workflow run youtube-auth.yml -f channel=quiz`, open the sign-in link from the run summary
   (`gh run view <id> --log | grep -o 'https://accounts.google.com[^ ]*'`), choose the Big Brain Quiz channel, Allow (tick every box),
   copy the http://localhost/?code=... address, then `gh workflow run youtube-auth.yml -f channel=quiz -f code='<address>'` (never echo the code).
3. Same for `channel=facts` (Facts channel).
4. Check: `gh workflow run report.yml`, then the run log must NOT say "watch time per video unavailable" / "long-form watch hours unavailable"
   for quiz/facts and state/report.md has a "## YPP watch hours" section.
5. `git mv` this file to local-tasks/done/, add a result line, commit, push.

Result 2026-12-19 (laptop): Analytics API on in all 4 projects; quiz Web client got http://localhost redirect (was Playground only); quiz + facts reconnected (runs 50482276278, 50482087984); report 50482361521 shows "## YPP watch hours", no "unavailable".
