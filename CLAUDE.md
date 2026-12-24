# Faceless video system â€” instructions for Claude

Latest handoff: Wnted/second-brain: Claude Handoffs/2026-12-20-1418-laptop-money-push.md (read it first; it links the 14:15 one).

- Everything heavy runs in GitHub Actions (no Claude tokens). Keep Claude usage low; prefer Python + workflows.
- Never ask Jacob to paste secrets in chat; give step-by-step instructions with direct links.
- Commit with git, push to main. State lives in state/; per-channel files are name_<channel>.json (quiz uses plain names).
- Prompts for scheduled runs start with [automation] (the automation-cap mod skips or wraps them up at 85% of the 5-hour window or the week).
- When this chat gets big (chat-handoff mod warns at 120k tokens), run /handoff.

## Saving tokens (Jacob 24 December: aim for 95% of the weekly usage, at most 95% of each session)
- Goal = most money. Rank work by expected revenue: top niches (facts, motivation) > long-form RPM > polish.
- Anything recurring is a Python script + GitHub Actions workflow, never a chat. Cloud tasks only for writing/judgment, on Sonnet, gated (they skip when the queue is full).
- Don't read whole files to learn state: run `python src/check_scripts.py --channel <ch>` / read the handoff. Use grep/sed ranges, not full reads.
- Verify renders with the push-triggered smoke tests (`smoke-test.yml`, `longform-quiz.yml` on push), not by re-reading code.
- Several chats run at once (laptop, PC, cloud pacer). Never work on anything without a claim: `python tools/claim.py next` (unclaimed backlog items), `take <slug>` (exit 1 = someone else has it, pick another), `beat <slug>` at least every 30 min and before every merge/push (exit 2 = you lost it, stop), `done <slug>` when finished. Work outside the backlog gets a claim too (any slug, `--note` says what). Claims go stale after 2 h without a beat. Always `git pull --rebase` before pushing.
- Quota: main Google project = quiz 2/day (crons 11:07 + 22:37 UTC, land ~15 and ~02) + long-forms + research; 2nd project (_FACTS secrets) = facts 2/day (crons 01:07 + 16:07 UTC, land ~06-07 and ~20) + motivation (its crons fire, but the make job is skipped: paused, seen 2026-12-23). GitHub fires crons 3-6 h late; catchup.py re-dispatches a dropped one after 5 h. 1 upload = 1600 of 10k units/day.
- Anything only Jacob's laptop/browser can do (sign-ups, keys, account settings): write `local-tasks/NNN-name.md` and push; the laptop runner (Wnted/second-brain, `Claude Mods/local-runner`) opens a local Claude for it every 15 min. Never hand Jacob manual steps; check local-tasks/done/ yourself.
