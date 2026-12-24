# Reliability audit (2026-12-23)

Scope: what could cost uploads, views or a strike from 23 December to 6 January on the two live channels (quiz, facts). No schedule and no upload count was changed.

## Fixed, each proven first
| # | Fault | Proof | Fix |
|---|---|---|---|
| 1 | Late quiz crons (up to 11.4 h seen) and catchup did not know about each other: a slot got two Shorts, or none when a run skipped itself and ended green | Simulation, 60 calendars, 1,800 quiz slots: 66 lost, 52 double | Every upload covers one cron time. Cron and catchup runs both check that before they render (`catchup.py short`). Now 0 lost, 0 double |
| 2 | Dry runs and candidate sheets started from main, and a single crash, counted as "this long-form ran" | Real runs 51341136575, 51340769080, 51328956853. Simulation with 10% dropped and 5% failed runs: 36 of 780 long-form slots lost | catchup reads which steps ran. One crash of a cron or catchup run is tried again, two stop it. Crashes of runs that a person started do not count: a crashed dry run looks the same. Now 0 lost |
| 3 | A state push failed when the script had been parked or deleted on main during the render, or a tracked file was changed: the video is up, the record is lost, the next run uploads it again | Local git remote, `tests/test_push_state.py`: 3 of 5 cases ended in "state NOT saved" | `push_state.sh` keeps done/ and uses autostash |
| 4 | The same script could go up twice after any lost state (happened 2026-12-19, run 50502770629) | Test with a fake YouTube | Scripts, sleep episodes and holiday quizzes look for the same title in the last 10 days and record that video with its real publish time. The slot of the second run stays open and catchup fills it with the next script. Release, TikTok and Reel steps stay off |
| 5 | Descriptions above 5,000 bytes are refused after the render, and the picker takes the same script again: explained 019 (6,751) and 020 (5,098) | Length count, tests | Wikipedia pages are named without their addresses, then the source list is cut if it is still too long. In 019 every planet keeps its NASA source. Chapters and links stay. Titles and tags kept in limits |
| 6 | A run that waited behind another one worked with the script queue of its trigger commit | checkout uses the event's commit | The five upload workflows check out the branch as it is now |
| 7 | A refused thumbnail was only a warning in a log | 403s on ZEbYhM6pZ-0 and _s57BpzHYS0 | Tried again (not on 403), answer stored on the record, shown in the daily report |
| 8 | The daily report read only the newest 100 runs of all branches (476 runs in 24 h on 23 December) and did not show missed uploads | Run count | Health: missed uploads, YouTube logins, refused thumbnails, failed runs on main, scripts that can really go out |
| 9 | `python ... \| tee` hid crashes in catchup, learn, report, research and trends | Exit code 0 from a crashing script | `set -o pipefail` |
| 10 | `learn.py` emptied a channel's weights when YouTube answered with an error, and picks fell back to chance | Test: weights file became `{}` | It leaves weights and records alone and prints an error |
| 11 | A Christmas or New Year quiz could stay the "watch next" link in January | Test | Linked only in its own season, unless it is the only long-form |

Simulator: `python tools/schedule_sim.py --from 2026-12-23 --to 2027-01-07 --runs 60 --drop 0.1 --fail 0.05`. It runs the real `catchup.py` against a fake GitHub. Delays are the ones seen on main from 18 to 23 December, so longer delays over the holidays are not covered. The drop and failure rates are assumptions. Runs that GitHub cancels because two wait in one group are part of the model ("after" columns): 2 in 60 calendars with drops, 0 without. Runs cancelled for other reasons are not.

| 60 calendars, lost / double | before | after |
|---|---|---|
| quiz Shorts (1,800 slots), all crons fire | 66 / 52 | 0 / 0 |
| quiz Shorts, 10% dropped and 5% failed | 73 / 35 | 4 / 0 |
| facts Shorts (1,800), all crons fire | 0 / 2 | 0 / 0 |
| facts Shorts, 10% dropped and 5% failed | 21 / 7 | 4 / 0 |
| long-forms (780), 10% dropped and 5% failed | 36 / 0 | 0 / 0 |

## Open, by expected cost
1. **Sleep episodes: up to 3 of 4 slots empty.** On main only 002 has approved clips (25 December). 29 December, 1 January and 5 January need sleep-001-006-clips and sleep-010-launch. The report marks the queue LOW.
2. **Fixed 2026-12-23 (render-safety-followups): a facts Short whose render always fails was picked every time.** The run now takes the next script (three at most, 11 minutes each and 27 together) and notes the failure in `state/render_failed_facts.json`. The script rests for 48 h, and after a second failure until its file is edited. A dated script whose window ends within those 48 h gets its second try in the next run. The daily report lists it under Health. When every script of a run fails, the run is red and no script is blamed. Not covered: a runner that dies during a render leaves no note, so catchup tries the same script again.
3. **Dead videos in playlists and live chapters: not checked yet.** YouTube cannot be reached from the build container. The daily report now asks YouTube itself (Health, "Links checked on YouTube"): dead videos in our playlists, dead video links in our descriptions, long-forms whose chapters break YouTube's rules. This has only run against a fake YouTube. Read the first report after the merge.
4. **Live thumbnails were not looked at**, PrT51RfKpaQ included. Known is only that YouTube accepted the call.
5. **A thumbnail refusal on 403 is not repaired by itself.** It is now visible; the backfill workflow sets it.
6. **Fixed 2026-12-23 (render-safety-followups): a normal quiz long-form had no twin check.** Before the upload, the run looks for a quiz with chapters that is on the channel, under 36 h old and in none of our lists. It records that one with its real title and time and uploads nothing. It cannot see whether the custom thumbnail was set, so the daily report asks to look at it. The retry of a themed episode draws the same questions, so the right ones count as used. Worksheet, picture and mixed episodes still draw new ones: the questions of the lost video can come back later. Only tested against a fake YouTube.
7. **One missing answer from YouTube marks a long-form as dead** for the funnel (`funnel.check`). Not seen on a live video.
8. **YouTube login.** Both work on 23 December and Google reports no end date (run 51379961974). The report checks every day.
9. **Quota, probably no risk.** Search results of Google's quota page (the page could not be opened from here, and older copies still say 1,600 units per upload) say that uploads and searches each have their own limit of 100 calls a day, next to 10,000 units for the rest. That fits Monday 21 December, when the old prices would have added up to more than 10,000 and both uploads went through. The number to watch is then searches on Mondays: about 87 of 100 (research 59, winners 28). Do not add searches to the main project on a Monday.
10. **Fixed 2026-12-23 (render-safety-followups): a hung package mirror could take 30 minutes or a slot** (seen: apt steps of 551 and 587 s, cancelled by hand). `scripts/apt_install.sh` stops a try after 2, 4 and 5 minutes and leaves the Azure mirror after the first. New workflows: use it, never plain `apt-get` (a test checks this).

## Checked, no fault found
- Seasons: no Christmas or New Year episode is made again after 1 January. Super Bowl opens on 6 January, Valentine's on 10 January.
- Queues: facts 65 scripts (32 days), explained 16 (56 days). 29 picks simulated to 6 January: no repeats, sky dates go out before the event.
- Titles, descriptions and tags of all other queued scripts are inside YouTube's limits.
- Funnel: the dead video 9BgcRsURKWA is marked and not linked.
- Chapters of what is queued: quiz chapters are built and tested to be 10 s or longer from 0:00. Every explained script has at least three chapters and the shortest has 68 words. Sleep episodes open with 31 words or more before their first chapter.

# Earlier review (2026-12-18, branch reliability-review)

## Findings from the last 60-300 runs
- Almost all runs succeed. Real failures: tiktok-post (`unaudited_client_can_only_post_to_private_accounts`, TikTok app not audited), tiktok-auth (`invalid_client`, wrong client key/secret), one smoke-test run that never started (workflow-file error), one produce-facts run cancelled mid-render.
- 8 runs were **cancelled by the shared `concurrency: state` group** (longform-facts x3, longform-facts-es, funnel-refresh, trends, tiktok-post, produce). GitHub keeps only ONE pending run per group and cancels the rest, so with ~20 workflows on one lock a scheduled upload could be silently dropped.
- **Silent push failure**: `for i in 1 2 3; do pull --rebase && push && break; sleep 5; done` ends with `sleep` (exit 0). If all 3 tries failed, state (made.json, videos, script moved to done) was not saved, the step was green, and the next run re-made and re-uploaded the same script. No rebase abort either.
- Quota: one upload = ~1600 units, 10k/day per Google project. Quiz 2/day uses project main; facts+motivation share _FACTS; es+motivation_es use _ES. Per-project load is below 6 uploads/day today, so no exhaustion seen. A failed upload step skips Save state, so the script stays queued (good, no duplicate).
- Queues: all channels > 7 days (lowest: facts_hi 10 days, facts_fr/pt/motivation_es 15). Quiz uses the question bank, not a queue.

## Fixes
1. `scripts/push_state.sh`: 8 retries with jitter, aborts a failed rebase, exits 1 if state never lands. All Save state steps use it.
2. Concurrency groups are now per workflow (`state-<name>`); quiz produce/longform/longform-quiz share `state-quiz` because they write the same quiz state files. Different channels no longer cancel each other; the pull --rebase retry handles the shared git history.
3. Daily report gets a **Health** section (`src/health.py`): failed + cancelled-scheduled runs in the last 24 h and queue days left per channel (flags < 7 days).

## Not changed / open
- TikTok app audit and tiktok-auth credentials need manual fixing (not code).
- If two different workflows ever edit the same state file, the rebase will conflict; the push now fails loudly instead of silently.
