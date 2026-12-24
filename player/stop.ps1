# Quits the player and closes its two windows on the extra monitors.
param([int]$Port = 8790)
$url = "http://127.0.0.1:$Port"
. "$PSScriptRoot\windows.ps1"
$s = $null; try { $s = Invoke-RestMethod "$url/status" -TimeoutSec 1 } catch {}
if ($s -and $s.playing -gt 0) { Write-Host '  A track is still playing.' -ForegroundColor Yellow; if ((Read-Host '  Quit anyway? (y/n)') -ne 'y') { exit } }
if ($s) { Invoke-RestMethod "$url/quit" -Method Post -Body '{}' | Out-Null }
Stop-DeckWindows $PSScriptRoot
if ($s) {
  $gone = $false
  for ($t = 0; $t -lt 10 -and -not $gone; $t++) { Start-Sleep -Milliseconds 300; try { Invoke-RestMethod "$url/status" -TimeoutSec 1 | Out-Null } catch { $gone = $true } }
  if (-not $gone) { Write-Host "`n  The player did not stop. Please end player.exe in the Task Manager." -ForegroundColor Yellow; Read-Host '  Press Enter to close' | Out-Null; exit 1 }
}
Write-Host "`n  Player stopped.`n" -ForegroundColor Green; Start-Sleep -Seconds 2
