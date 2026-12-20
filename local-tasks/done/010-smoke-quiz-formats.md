# 010: put the quiz-formats smoke job (incl. worksheet) into smoke-test.yml

Why: the cloud bot token has no `workflows` permission, so it cannot push workflow files. The quiz redesign
(branch quiz-redesign, merged to main via pacer/worksheet-quiz on 2026-12-19) added a `quiz-formats` job
(one render per quiz format + tools/quiz_qa.py QA gate) and the new `worksheet` format needs a cell in it.

Steps (no Jacob needed, all git):
1. `git pull`, then `cp local-tasks/010-smoke-test.yml .github/workflows/smoke-test.yml`
   (= origin/quiz-redesign's smoke-test.yml + `worksheet` in the quiz-formats matrix + src/worksheet.py and
   data/worksheet_packs.json in the push paths). `git diff` should show only those changes against main.
2. `git rm local-tasks/010-smoke-test.yml`, commit "smoke-test: quiz-formats job + worksheet", push to main.
3. The push triggers smoke-test.yml. `gh run list -w smoke-test.yml -L 1`, `gh run watch <id> --exit-status`.
   If a quiz-formats cell is red, note the failing format + last log lines in the result line below (do not fix code).
4. `git mv` this file to local-tasks/done/, add a result line, push.

Result 2026-12-20 (cloud, branch fix/workflows): copied into .github/workflows/smoke-test.yml (diff vs main = only the planned changes, actionlint clean). Not pushed/run from this branch yet: smoke run still to watch after merge.
