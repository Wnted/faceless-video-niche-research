# Windows runner. Installed as a Task Scheduler job every 15 min. Opens a local Claude session for the oldest waiting task.
$Repo = "$HOME\faceless-video-niche-research"; $Lock = "$HOME\.claude-local-runner.lock"
if (-not (Test-Path $Repo)) { exit 0 }
Set-Location $Repo
git pull -q --rebase 2>$null
$Task = Get-ChildItem "local-tasks\[0-9]*.md" -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -First 1
if (-not $Task) { exit 0 }
if (Test-Path $Lock) { if ((Get-Item $Lock).LastWriteTime -lt (Get-Date).AddHours(-4)) { Remove-Item $Lock } else { exit 0 } }
New-Item $Lock -ItemType File -Force | Out-Null
$Rel = "local-tasks/$($Task.Name)"
$Prompt = "Do the task in $Rel (repo $Repo, rules in local-tasks/README.md). When done: git mv it to local-tasks/done/, add a one-line result at its bottom, commit, push."
$Cmd = "Set-Location '$Repo'; claude --chrome `"$Prompt`"; if (`$LASTEXITCODE -ne 0) { claude `"$Prompt`" }; Remove-Item '$Lock' -ErrorAction SilentlyContinue"
Start-Process powershell -ArgumentList '-NoExit','-Command',$Cmd
