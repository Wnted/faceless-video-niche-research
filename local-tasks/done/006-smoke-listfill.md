# Add listfill to the smoke test (needs a push with `workflows` permission; cloud runs can't edit workflows)
FIRST: `git mv local-tasks/006-smoke-listfill.md local-tasks/running-006-smoke-listfill.md`, commit, push.
Repo: Wnted/faceless-video-niche-research. No Jacob steps needed.
1. In `.github/workflows/smoke-test.yml`, job `quiz-formats`, change the matrix line to
   `strategy: {fail-fast: false, matrix: {format: [flags, emoji, thisorthat, genius, fakeflag, listfill]}}`
2. In the `render` job, after the "make_video.py" step and before upload-artifact, add a second facts render with the other caption arm:
   ```
         - if: matrix.channel == 'facts'
           env: {PEXELS_API_KEY: "${{ secrets.PEXELS_API_KEY }}", PIXABAY_API_KEY: "${{ secrets.PIXABAY_API_KEY }}"}
           run: python src/make_video.py --channel facts --out out --cap-size small
   ```
3. Commit, `git pull --rebase`, push to main. The push triggers smoke-test.yml; check `gh run list -w smoke-test.yml -L 1` turns green.
4. `git mv` this file to local-tasks/done/, commit, push.
Result 2026-12-19 (laptop chat): listfill in quiz-formats matrix, facts --cap-size small render added.
