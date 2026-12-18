#!/usr/bin/env bash
# Push the commit made by a "Save state" step. Retries with jitter; FAILS LOUDLY if it never lands
# (the old inline loop ended in `sleep` and exited 0, so a lost state push re-used the same script/question next run).
for i in 1 2 3 4 5 6 7 8; do
  if git pull -q --rebase && git push -q; then exit 0; fi
  git rebase --abort 2>/dev/null
  sleep $((3 + RANDOM % 8 + i * 2))
done
echo "::error::state push failed after 8 attempts - state NOT saved"
exit 1
