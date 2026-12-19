#!/usr/bin/env bash
# Push the commit made by a "Save state" step. Retries with jitter; FAILS LOUDLY if it never lands
# (the old inline loop ended in `sleep` and exited 0, so a lost state push re-used the same script/question next run).
# A rebase conflict in state/*.json (two workflows saving at once) is merged by scripts/merge_state.py instead of
# retried: retrying an add/add conflict never succeeds (2026-12-19 lost a facts long-form upload that way).
here="$(cd "$(dirname "$0")" && pwd)"
for i in 1 2 3 4 5 6 7 8; do
  if git pull -q --rebase; then
    git push -q && exit 0
  else
    while true; do
      files=$(git diff --name-only --diff-filter=U)
      [ -z "$files" ] && break
      bad=$(echo "$files" | grep -v '^state/.*\.json$')
      if [ -n "$bad" ] || ! python3 "$here/merge_state.py" $files; then
        echo "can't auto-merge: $files"; git rebase --abort 2>/dev/null; break
      fi
      GIT_EDITOR=true git rebase --continue >/dev/null || true
    done
    if ! git rev-parse -q --verify REBASE_HEAD >/dev/null && git push -q; then exit 0; fi
    git rebase --abort 2>/dev/null
  fi
  sleep $((3 + RANDOM % 8 + i * 2))
done
echo "::error::state push failed after 8 attempts - state NOT saved"
exit 1
