# Quits the player and closes its windows.
#   -FromApp   started by the start window: asks nothing
param([switch]$FromApp, [int]$Port = $(if ($env:UYD_PORT) { $env:UYD_PORT } else { 8790 }))
$url = "http://127.0.0.1:$Port"
. "$PSScriptRoot\windows.ps1"
$s = $null; try { $s = Invoke-RestMethod "$url/status" -TimeoutSec 1 } catch {}
if ($s -and $s.playing -gt 0 -and -not $FromApp) { Write-Host '  A track is still playing.' -ForegroundColor Yellow; if ((Read-Host '  Quit anyway? (y/n)') -ne 'y') { exit } }
if ($s) { Invoke-RestMethod "$url/quit" -Method Post -Body '{}' | Out-Null }
Stop-DeckWindows $url
if ($s) {
  $gone = $false
  for ($t = 0; $t -lt 10 -and -not $gone; $t++) { Start-Sleep -Milliseconds 300; try { Invoke-RestMethod "$url/status" -TimeoutSec 1 | Out-Null } catch { $gone = $true } }
  if (-not $gone) { Write-Host "`n  The player did not stop. Please end player.exe in the Task Manager." -ForegroundColor Yellow; if (-not $FromApp) { Read-Host '  Press Enter to close' | Out-Null }; exit 1 }
}
Write-Host "`n  Player stopped.`n" -ForegroundColor Green; if (-not $FromApp) { Start-Sleep -Seconds 2 }
