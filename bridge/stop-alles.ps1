# Beendet die CDJ-Anzeige: beide Monitor-Fenster, Bridge, USB-Mitschnitt und auf Wunsch rekordbox. Beendet nur die eigenen Programme.
#   -NurPruefen   zeigt nur, was beendet wuerde
param([switch]$NurPruefen)
$dir = $PSScriptRoot
$Host.UI.RawUI.WindowTitle = 'Deck display stop'
$s = $null; try { $s = (Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:8766/state).Content | ConvertFrom-Json } catch {}
$laeuft = @($s.decks | Where-Object { $_.playing }).Count
$b = @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { "$($_.CommandLine)".Contains("$dir\rkbx_live.py") })
$c = @(Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { "$($_.CommandLine)".Contains("$dir\browser-profiles\deck") -and $_.CommandLine -notlike '*--type=*' })
$r = Get-Process rekordbox -ErrorAction SilentlyContinue | Select-Object -First 1
if ($NurPruefen) { "Bridge: $($b.ProcessId -join ',')"; "display windows: $($c.ProcessId -join ',')"; "rekordbox: $($r.Id)"; "playing decks: $laeuft"; return }
Write-Host "`nStopping the deck display`n"
if ($laeuft) { Write-Host "  A track is still playing." -ForegroundColor Yellow; if ((Read-Host '  Stop anyway? (y/n)') -ne 'y') { exit } }
$mit = $r -and (Read-Host '  Close rekordbox as well? (y/n)') -eq 'y'
foreach ($x in $c) { Stop-Process -Id $x.ProcessId -Force -ErrorAction SilentlyContinue }; Write-Host '  OK   display windows closed' -ForegroundColor Green
foreach ($x in $b) { Stop-Process -Id $x.ProcessId -Force -ErrorAction SilentlyContinue }; Write-Host '  OK   bridge stopped, USB capture ends by itself' -ForegroundColor Green
if ($mit) {      # wie ein Klick auf das X: rekordbox speichert und fragt selbst nach, nie hart beenden
  [void]$r.CloseMainWindow(); Write-Host '  ...  rekordbox is closing. Confirm there if it asks.' -ForegroundColor Cyan
  if ($r.WaitForExit(60000)) { Write-Host '  OK   rekordbox closed' -ForegroundColor Green } else { Write-Host '  !    rekordbox is still open, please close it yourself.' -ForegroundColor Yellow; Start-Sleep -Seconds 5 }
}
Write-Host "`n  Done.`n" -ForegroundColor Green; Start-Sleep -Seconds 4
