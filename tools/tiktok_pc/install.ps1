# Installs the TikTok auto-poster on this PC and schedules it every 2 hours.
# Run from the repo:  powershell -ExecutionPolicy Bypass -File tools\tiktok_pc\install.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $here ".venv"
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements }
if (-not (Test-Path $venv)) { py -3 -m venv $venv }
$py = Join-Path $venv "Scripts\python.exe"
& $py -m pip install -q --upgrade pip
& $py -m pip install -q "tiktokautouploader==6.1"
& (Join-Path $venv "Scripts\phantomwright_driver.exe") install chromium
$pyw = Join-Path $venv "Scripts\pythonw.exe"
$act = New-ScheduledTaskAction -Execute $pyw -Argument "`"$here\poster.py`"" -WorkingDirectory $here
$trg = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours 2)
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "BigBrainQuiz TikTok poster" -Action $act -Trigger $trg -Settings $set -Force | Out-Null
Write-Host "Installed. Login next: $py `"$here\poster.py`" --login"
