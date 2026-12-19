# Download the top quiz Shorts for the design study (no Jacob needed)
Why: Jacob (19 Dec) wants the quiz videos to be the best in every factor. We study real top quiz Shorts, not blog advice. yt-dlp is bot-blocked on GitHub runners, so the downloads run here (home IP).
FIRST: `git mv local-tasks/009-quiz-study-grab.md local-tasks/running-009-quiz-study-grab.md`, commit, push.
1. `git pull` in faceless-video-niche-research. If research/quiz-study/targets.json is missing: `gh workflow run quiz-study.yml -R Wnted/faceless-video-niche-research`, wait for it to finish, pull again.
2. Run with the Whisper venv (it has yt-dlp + faster-whisper; ffmpeg must be on PATH, else the CapCut ffmpeg from CLAUDE.md tools):
   `"C:/Users/jacob/Documents/Whisper/.venv/Scripts/python.exe" -X utf8 -m pip install -q requests pillow` then
   `"C:/Users/jacob/Documents/Whisper/.venv/Scripts/python.exe" -X utf8 tools/quiz_study.py grab`
   If yt-dlp says the format is unavailable or it's outdated: `... -m pip install -U yt-dlp` and rerun (it skips finished videos).
3. Commit research/quiz-study (jpg sheets + targets.json, no mp4s) and push. Done = most targets have "sheet". Move this file to local-tasks/done/ with one result line.
