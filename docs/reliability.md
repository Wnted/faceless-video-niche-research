# Reliability review (2026-12-18, branch reliability-review)

## Findings from the last 60-300 runs
- Almost all runs succeed. Real failures: tiktok-post (`unaudited_client_can_only_post_to_private_accounts`, TikTok app not audited), tiktok-auth (`invalid_client`, wrong client key/secret), one smoke-test run that never started (workflow-file error), one produce-facts run cancelled mid-render.
- 8 runs were **cancelled by the shared `concurrency: state` group** (longform-facts x3, longform-facts-es, funnel-refresh, trends, tiktok-post, produce). GitHub keeps only ONE pending run per group and cancels the rest, so with ~20 workflows on one lock a scheduled upload could be silently dropped.
- **Silent push failure**: `for i in 1 2 3; do pull --rebase && push && break; sleep 5; done` ends with `sleep` (exit 0). If all 3 tries failed, state (made.json, videos, script moved to done) was not saved, the step was green, and the next run re-made and re-uploaded the same script. No rebase abort either.
- Quota: one upload = ~1600 units, 10k/day per Google project. Quiz 4/day uses project main; facts+motivation share _FACTS; es+motivation_es use _ES. Per-project load is below 6 uploads/day today, so no exhaustion seen. A failed upload step skips Save state, so the script stays queued (good, no duplicate).
- Queues: all channels > 7 days (lowest: facts_hi 10 days, facts_fr/pt/motivation_es 15). Quiz uses the question bank, not a queue.

## Fixes
1. `scripts/push_state.sh`: 8 retries with jitter, aborts a failed rebase, exits 1 if state never lands. All Save state steps use it.
2. Concurrency groups are now per workflow (`state-<name>`); quiz produce/longform/longform-quiz share `state-quiz` because they write the same quiz state files. Different channels no longer cancel each other; the pull --rebase retry handles the shared git history.
3. Daily report gets a **Health** section (`src/health.py`): failed + cancelled-scheduled runs in the last 24 h and queue days left per channel (flags < 7 days).

## Not changed / open
- TikTok app audit and tiktok-auth credentials need manual fixing (not code).
- If two different workflows ever edit the same state file, the rebase will conflict; the push now fails loudly instead of silently.
