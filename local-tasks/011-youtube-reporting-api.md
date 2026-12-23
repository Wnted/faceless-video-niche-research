# Turn on the YouTube Reporting API in both Google projects (impressions + click rate)
FIRST: `git mv local-tasks/011-youtube-reporting-api.md local-tasks/running-011-youtube-reporting-api.md`, commit, push.
Why: src/reach.py wants to know whether our long-forms are not shown or not clicked. Google answers "YouTube Reporting API has not been used in
project ... before or it is disabled" (report run 51187573627, 2026-12-22). Free, no new sign-in scope asked for so far. Data probably only
starts once the report jobs exist, so earlier is better.
1. In Chrome (Jacob's Google account that owns the projects), open each page and click Enable. If it already says Manage, it is on.
   - quiz: https://console.developers.google.com/apis/api/youtubereporting.googleapis.com/overview?project=599671959821
   - facts: https://console.developers.google.com/apis/api/youtubereporting.googleapis.com/overview?project=354998244978
   Change nothing else there. If Google asks for payment or billing, stop and write that down here.
2. Wait 5 minutes, then `gh workflow run report.yml` and wait for it to finish.
3. Check the log for `reach via Reporting API` for quiz and facts. Good = "ok, N jobs, ..." and state/reach_jobs.json exists on main.
   "no reach report type offered" or "refused, scope" = do not try to fix it, copy the line here.
4. `git mv` this file to local-tasks/done/, add one result line (both log lines), commit, push.
