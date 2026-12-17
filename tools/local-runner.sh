#!/bin/bash
# Mac/Linux runner. Installed as a launchd/cron job every 15 min. Opens a local Claude session for the oldest waiting task.
REPO="$HOME/faceless-video-niche-research"; LOCK="$HOME/.claude-local-runner.lock"
cd "$REPO" || exit 0
git pull -q --rebase 2>/dev/null
TASK=$(ls local-tasks/[0-9]*.md 2>/dev/null | head -1); [ -z "$TASK" ] && exit 0
if [ -e "$LOCK" ]; then [ -n "$(find "$LOCK" -mmin +240)" ] && rm -f "$LOCK" || exit 0; fi
touch "$LOCK"
PROMPT="Do the task in $TASK (repo $REPO, rules in local-tasks/README.md). When done: git mv it to local-tasks/done/, add a one-line result at its bottom, commit, push."
CMD="cd '$REPO' && (claude --chrome \"$PROMPT\" || claude \"$PROMPT\"); rm -f '$LOCK'"
if [ "$(uname)" = Darwin ]; then osascript -e "tell application \"Terminal\" to do script \"$(printf '%s' "$CMD" | sed 's/\\/\\\\/g; s/"/\\"/g')\"" -e 'tell application "Terminal" to activate'
else (x-terminal-emulator -e bash -lc "$CMD" || gnome-terminal -- bash -lc "$CMD") >/dev/null 2>&1 & fi
