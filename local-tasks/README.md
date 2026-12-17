# Local task inbox
Cloud chats drop task files here (`NNN-name.md`). The runner on Jacob's laptop (tools/local-runner.*, every 15 min) pulls the repo and,
if a task is waiting and no runner session is open, opens a terminal with `claude --chrome` on the oldest task.
The local session does the task, then `git mv` it to local-tasks/done/, adds a result line at the bottom, commits and pushes.
Rules for every task: never print keys/secrets/codes in chat (pipe to `gh secret set` via stdin), ask Jacob before deleting or paying for anything, tell him in one line only what he must do himself.
Save tokens: where a step is mechanical (gh commands, git, file edits, checks), run or write a short script instead of reasoning through it step by step; use the browser only for what truly needs it. Only script it when that is actually cheaper.
