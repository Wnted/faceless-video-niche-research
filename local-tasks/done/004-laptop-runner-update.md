# Switch the laptop runner to its own vault clone (laptop only)
**Only on the laptop. If this computer is DESKTOP-AJL6KTC (Jacob's PC), skip this task: leave this file where it is and go straight to 005.**
Why: on 2026-12-17 the desktop moved the vault out of the OneDrive Remotely Save folder and renamed that folder's `.git`. OneDrive synced that to this laptop, so the runner's vault path broke (it still does these video tasks, but not "Computer tasks" in the vault).

1. In PowerShell:
   `$v="$HOME\.claude-runner\second-brain"; if (-not (Test-Path "$v\.git")) { git clone https://github.com/Wnted/second-brain $v }; git -C $v pull; powershell -ExecutionPolicy Bypass -File "$v\Claude Mods\local-runner\install.ps1"`
1b. Also run `powershell -ExecutionPolicy Bypass -File "$v\Claude Mods\local-runner\install-updater.ps1"` (daily mod updates; it updates the mods right away too).
2. Check: `(Get-ScheduledTask "Claude local runner").Actions.Arguments` points into `.claude-runner\second-brain`. Remove any other runner job.
3. Obsidian on this laptop: if its vault is the OneDrive `Apps\remotely-save\Second Brain` folder (no working git now), set it up like the desktop did: clone Wnted/second-brain to `Documents\Second Brain` (if a folder is already there without git, back it up first), open that folder as the vault, enable Obsidian Git with the same settings (pull on startup, auto pull 10 min, auto commit-and-sync 10 min). Turn Remotely Save OFF on this laptop: the desktop alone syncs the phone; git keeps the laptop current.
4. Add a one-line result to "Done" in "Computer tasks.md" (in the runner clone), push both repos. Tell Jacob only if he must restart Obsidian.

Result (2026-12-19, LAPTOP-JABVV7ER): 1-2 already done 2026-12-18 (runner starts from ~/.claude-runner/second-brain). 1b done: "Claude mods updater" registered (Ready), chat-handoff 0.3.1 -> 0.4.0; install-updater.ps1 fixed (per-user AtLogOn, was Access denied without admin). 3 superseded: laptop vault is the git clone and keeps Remotely Save on by the 2026-12-18 decision.
