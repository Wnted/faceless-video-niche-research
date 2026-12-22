# Sets up the TikTok poster on the PC: own clone, venv, login window, first post, then a task every 2 hours.
# The owner starts it in PowerShell on the PC. Safe to run again.
$Root = "$HOME\.bbq-tiktok"; $Repo = "$Root\repo"; $Venv = "$Root\venv"; $Data = "$Root\data"
New-Item $Data -ItemType Directory -Force | Out-Null
Start-Transcript "$Data\setup.log" -Append | Out-Null
$Host.UI.RawUI.WindowTitle = "Big Brain Quiz: TikTok setup"
$Vault = "$HOME\.claude-runner\second-brain"; $Rel = "Claude Mods/local-runner/status/TIKTOK.md"
function Report($m) {
  $line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm') setup: $m"; Write-Host $line
  Add-Content "$Data\log.txt" $line -Encoding UTF8
  if (Test-Path "$Vault\.git") {
    Get-Content "$Data\log.txt" -Tail 25 -Encoding UTF8 | Set-Content "$Vault\$Rel" -Encoding UTF8
    git -C $Vault add -- $Rel 2>$null; git -C $Vault commit -q -m "tiktok poster status" -- $Rel 2>$null
    git -C $Vault pull -q --rebase --autostash 2>$null; git -C $Vault push -q 2>$null
  }
}
function Fail($m) { Report "FAILED: $m"; Stop-Transcript | Out-Null; exit 1 }
Report "started"
# A Chrome left running on the poster's own profile blocks it. Only that profile: the normal Chrome is not touched.
Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -like '*.bbq-tiktok*chrome-profile*' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
if (Test-Path "$Repo\.git") { git -C $Repo pull -q --ff-only } else { git clone -q --depth 1 https://github.com/Wnted/faceless-video-niche-research $Repo }
if (-not (Test-Path "$Repo\tools\tiktok_pc\poster.py")) { Fail "could not get the poster from GitHub" }
$Py = "$Venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
  if (Get-Command py -ErrorAction SilentlyContinue) { py -3 -m venv $Venv }
  if (-not (Test-Path $Py)) {   # no launcher: use the Python an existing tool on this PC was made with
    foreach ($p in "$HOME\Documents\MarkItDown\.venv\Scripts\python.exe", "$HOME\Documents\sellbird\.venv\Scripts\python.exe") {
      if ((Test-Path $p) -and -not (Test-Path $Py)) { & $p -m venv $Venv }
    }
  }
}
if (-not (Test-Path $Py)) { Fail "no Python found" }
& $Py -m pip install -q --disable-pip-version-check "playwright>=1.49,<2"
if ($LASTEXITCODE -ne 0) { Fail "pip install playwright" }
$Post = "$Repo\tools\tiktok_pc\poster.py"
& $Py $Post --dry
if ($LASTEXITCODE -ne 0) { Fail "dry run" }
Report "installed"
Write-Host "`n  LOG IN TO TIKTOK (@bigbrainquiz82) in the Chrome window that opens now, then CLOSE that window.`n" -ForegroundColor Yellow
& $Py $Post --login
if ($LASTEXITCODE -ne 0) { Fail "login not done" }
# The task pulls the newest poster first, so fixes from the cloud arrive by themselves.
Set-Content "$Root\run.ps1" "git -C '$Repo' pull -q --ff-only`n& '$Py' '$Post'" -Encoding UTF8
Unregister-ScheduledTask -TaskName "BigBrainQuiz TikTok poster" -Confirm:$false -ErrorAction SilentlyContinue
$act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$Root\run.ps1`""
$trg = New-ScheduledTaskTrigger -Once -At (Get-Date).AddHours(2) -RepetitionInterval (New-TimeSpan -Hours 2)
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 45) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "BigBrainQuiz TikTok poster" -Action $act -Trigger $trg -Settings $set -Force -ErrorAction SilentlyContinue | Out-Null
if (-not (Get-ScheduledTask "BigBrainQuiz TikTok poster" -ErrorAction SilentlyContinue)) { Fail "could not register the task" }
Report "login saved, task runs every 2 hours, posting the first video now"
& $Py $Post
$code = $LASTEXITCODE
Report "finished, first post exit code $code"
Stop-Transcript | Out-Null
if ($code -eq 0) { Write-Host "`n  Done. You can close this window.`n" -ForegroundColor Green }
