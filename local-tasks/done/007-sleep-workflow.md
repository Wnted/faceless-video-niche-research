# Add the monthly "facts to fall asleep to" workflow (needs a push with `workflows` permission)
FIRST: `git mv local-tasks/007-sleep-workflow.md local-tasks/running-007-sleep-workflow.md`, commit, push.
Repo: Wnted/faceless-video-niche-research. No Jacob steps needed. Code is on main: src/longform_sleep.py (skips with exit 0 until done + parked facts scripts fill 60 min).
1. Copy `.github/workflows/longform-facts.yml` to `.github/workflows/longform-sleep.yml` and change only:
   - `name: longform-sleep`, comment line: monthly 60-90 min sleep compilation on the Facts channel.
   - `on.schedule`: `[{cron: "23 15 2 * *"}]` (2nd of each month, 15:23 UTC); keep workflow_dispatch inputs privacy/test/upload, drop min_sec and the push trigger.
   - render job `timeout-minutes: 330`.
   - render step: `python src/longform_sleep.py --out out ${{ env.TEST == 'true' && '--test' || '' }}` (no --dry/--min-sec flags).
   - state commit step: commit `state/longform_sleep.json` instead of the longform_facts state file.
   - concurrency group `state-longform-sleep`; keep the same gate, secrets, upload step (same Facts channel tokens).
2. Commit, `git pull --rebase`, push. Then `gh workflow run longform-sleep.yml -f test=true` and check it goes green.
3. `git mv` this file to local-tasks/done/, commit, push.
Result 2026-12-19 (laptop chat): longform-sleep.yml added (2nd of month 15:23 UTC, timeout 330); test run dispatched.
