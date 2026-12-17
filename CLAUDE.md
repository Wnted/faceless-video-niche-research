# Faceless video system â€” instructions for Claude

Latest handoff: Wnted/second-brain: Claude Handoffs/2026-12-17-1530-faceless-video-tiktok-sandbox.md (read it first).

- Everything heavy runs in GitHub Actions (no Claude tokens). Keep Claude usage low; prefer Python + workflows.
- Never ask Jacob to paste secrets in chat; give step-by-step instructions with direct links.
- Commit with git, push to main. State lives in state/; per-channel files are name_<channel>.json (quiz uses plain names).
- Prompts for scheduled runs start with [automation] (the automation-cap mod skips or wraps them up at 85% of the 5-hour window or the week).
- When this chat gets big (chat-handoff mod warns at 120k tokens), run /handoff.

## Saving tokens (Jacob: 85% of weekly usage for earning money; more once profitable)
- Goal = most money. Rank work by expected revenue: top niches (facts, motivation) > long-form RPM > polish.
- Anything recurring is a Python script + GitHub Actions workflow, never a chat. Cloud tasks only for writing/judgment, on Sonnet, gated (they skip when the queue is full).
- Don't read whole files to learn state: run `python src/check_scripts.py --channel <ch>` / read the handoff. Use grep/sed ranges, not full reads.
- Verify renders with the push-triggered smoke tests (`smoke-test.yml`, `longform-quiz.yml` on push), not by re-reading code.
- One chat at a time on this repo (two chats on 2026-12-17 built overlapping long-form features). Always `git pull --rebase` before pushing.
- Quota: main Google project = quiz (4/day, 3 on Mon) + long-forms + research; 2nd project (_FACTS secrets) = facts 3/day + motivation 3/day. 1 upload = 1600 of 10k units/day.
- Anything only Jacob's laptop/browser can do (sign-ups, keys, account settings): write `local-tasks/NNN-name.md` and push; the laptop runner (Wnted/second-brain, `Claude Mods/local-runner`) opens a local Claude for it every 15 min. Never hand Jacob manual steps; check local-tasks/done/ yourself.
