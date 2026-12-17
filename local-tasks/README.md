# Local task inbox
Cloud chats drop task files here (`NNN-name.md`). The laptop runner (lives in Wnted/second-brain, `Claude Mods/local-runner`, every 15 min) pulls this repo and,
if a task is waiting and no runner chat is open, opens a local Claude chat (Chrome on, auto permission mode) on the oldest task.
The local session does the task, then `git mv` it to local-tasks/done/, adds a result line at the bottom, commits and pushes.
Rules for every task: never print keys/secrets/codes in chat (pipe to `gh secret set` via stdin), ask Jacob before deleting or paying for anything, tell him in one line only what he must do himself.
Save tokens: where a step is mechanical (gh commands, git, file edits, checks), run or write a short script instead of reasoning through it step by step; use the browser only for what truly needs it. Only script it when that is actually cheaper.

A task named waiting-NNN-*.md is parked (the runner only picks NNN-*.md); its first lines say what it waits for.
