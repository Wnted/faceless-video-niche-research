# Faceless video system — instructions for Claude

Latest handoff: docs/handoff/2026-12-17-1311-faceless-video-longform.md (read it first).

- Everything heavy runs in GitHub Actions (no Claude tokens). Keep Claude usage low; prefer Python + workflows.
- Never ask Jacob to paste secrets in chat; give step-by-step instructions with direct links.
- Commit with git, push to main. State lives in state/; per-channel files are name_<channel>.json (quiz uses plain names).
- Prompts for scheduled runs start with [automation] (the usage-budget mod pauses them when the weekly reserve is reached).
- When this chat gets big (chat-handoff mod warns at 120k tokens), run /handoff.
