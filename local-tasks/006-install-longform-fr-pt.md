# Install the FR + PT long-form workflow (no Jacob action needed)
The cloud bot token has no `workflows` permission, so it can't push files in .github/workflows/. Your git login can.
1. `git pull`, then `git mv local-tasks/006-install-longform-fr-pt.md local-tasks/running-006-install-longform-fr-pt.md`, commit, push.
2. `cp docs/pending-workflows/longform-facts-fr-pt.yml .github/workflows/longform-facts-fr-pt.yml`, commit "longform-facts-fr-pt: install", `git pull --rebase`, push to main.
3. Test: `gh workflow run longform-facts-fr-pt.yml -R Wnted/faceless-video-niche-research -f upload=false -f min_sec=120`; `gh run watch <id> --exit-status`. Both matrix jobs must render (they skip upload; dry).
4. `git mv` this file to local-tasks/done/006-install-longform-fr-pt.md with one result line at the top, commit, push.
