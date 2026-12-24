# Checks what is needed, starts the player and puts the screens on the two extra monitors.
#   -Check        only check, start nothing
#   -Swap         swap the monitors of deck 1 and 2 (remembered)
#   -NoWindows    only the player, no screens
#   -Stick E:     drive of the rekordbox USB stick, otherwise it is searched
param([switch]$Check, [switch]$Swap, [switch]$NoWindows, [string]$Stick = '', [int]$Port = 8790)
$dir = $PSScriptRoot; $data = "$dir\data"; $url = "http://127.0.0.1:$Port"
. "$dir\windows.ps1"
$script:stop = 0
function Ok([string]$t) { Write-Host '  [ OK ] ' -ForegroundColor Green -NoNewline; Write-Host $t }
function Warn([string]$t, [string]$fix) { Write-Host '  [NOTE] ' -ForegroundColor Yellow -NoNewline; Write-Host $t; if ($fix) { Write-Host "         $fix" -ForegroundColor DarkGray } }
function Fail([string]$t, [string]$fix) { $script:stop++; Write-Host '  [STOP] ' -ForegroundColor Red -NoNewline; Write-Host $t; if ($fix) { Write-Host "         $fix" -ForegroundColor DarkGray } }
function Leave([int]$code) { if (-not $Check) { Write-Host; Read-Host '  Press Enter to close' | Out-Null }; exit $code }

Write-Host "`n  DDJ-1000 player (beta)`n"
$running = $false; try { Invoke-RestMethod "$url/status" -TimeoutSec 1 | Out-Null; $running = $true } catch {}
$exe = @("$dir\player.exe", "$dir\build\Release\player.exe") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ($exe) { Ok 'player.exe' } else { Fail 'player.exe is missing.' 'Unpack the whole ZIP first. In the source folder, run build.ps1.' }

if ($running) { Ok 'The player is already running' }
else {
  if (Get-Process rekordbox -ErrorAction SilentlyContinue) { Fail 'rekordbox is open.' 'Close it. Only one program can use the DDJ-1000 at a time.' } else { Ok 'rekordbox is closed' }
  if (Get-CimInstance Win32_PnPEntity -Filter "Name LIKE '%DDJ-1000%'" | Where-Object { $_.Present }) { Ok 'DDJ-1000 is connected' } else { Fail 'DDJ-1000 not found.' 'Connect it by USB, switch it on and wait a few seconds.' }
  if (Get-ChildItem 'HKLM:\SOFTWARE\ASIO' -ErrorAction SilentlyContinue | Where-Object { $_.PSChildName -like '*DDJ-1000*' }) { Ok 'DDJ-1000 audio driver (ASIO)' } else { Fail 'The DDJ-1000 audio driver (ASIO) is not installed.' 'Get it from the DDJ-1000 support page of Pioneer DJ / AlphaTheta, then restart Windows.' }
}
$chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $NoWindows) { if ($chrome) { Ok 'Google Chrome' } else { Fail 'Google Chrome is missing. It shows the deck screens.' 'Install it from https://www.google.com/chrome/' } }
$drives = if ($Stick) { @($Stick.TrimEnd('\')) } else { @([IO.DriveInfo]::GetDrives() | Where-Object { $_.IsReady -and $_.DriveType -ne 'CDRom' -and $_.Name -notlike 'C:*' } | ForEach-Object { $_.Name.TrimEnd('\') }) }
$found = $drives | Where-Object { Test-Path -LiteralPath "$_\PIONEER\rekordbox\export.pdb" } | Select-Object -First 1
if ($found) { Ok "USB stick with a rekordbox export ($found)" } else { Warn 'No USB stick with a rekordbox export found.' 'Export your playlists to a stick in rekordbox. You can plug it in later, the player keeps looking.' }
$m = @([Screens]::All() | Where-Object { $_[0] -ne 0 -or $_[1] -ne 0 } | Sort-Object { $_[0] }, { $_[1] })
if (-not $NoWindows) {
  $manual = "Open $url/?deck=1 (left decks) and $url/?deck=2 (right decks) in a browser instead."
  if ($m.Count -ge 2) { Ok "$($m.Count) extra monitors" } elseif ($m.Count) { Warn 'Only one extra monitor. It shows the left decks.' "For the right decks, open $url/?deck=2 in a browser." } else { Warn 'No extra monitors. The main screen is left alone.' $manual }
}
if ($script:stop) { Write-Host "`n  Not started. Please fix the point$(if ($script:stop -gt 1) { 's' }) marked STOP and start again." -ForegroundColor Yellow; Leave 1 }
if ($Check) { Write-Host "`n  Ready to start." -ForegroundColor Green; exit 0 }

New-Item -ItemType Directory -Force $data | Out-Null
if (-not $running) {
  $a = @('--port', $Port, '--data', "`"$data`"", '--web', "`"$dir\web`""); if ($Stick) { $a += '--stick', $Stick }
  Start-Process -WindowStyle Hidden $exe -ArgumentList $a
}
if (-not $NoWindows) {
  $mark = "$data\monitors-swapped.txt"
  if ($Swap) { if (Test-Path -LiteralPath $mark) { Remove-Item -LiteralPath $mark } else { Set-Content -LiteralPath $mark 'deck 1 right, deck 2 left' } }
  if ((Test-Path -LiteralPath $mark) -and $m.Count -ge 2) { $m = @($m[1], $m[0]) }
  Stop-DeckWindows $dir
  for ($i = 0; $i -lt [Math]::Min(2, $m.Count); $i++) {
    $d = $i + 1; $b = $m[$i]
    Start-Process $chrome -ArgumentList "--user-data-dir=`"$data\chrome\deck$d`"", '--no-first-run', '--no-default-browser-check', '--disable-features=Translate', "--window-position=$($b[0]),$($b[1])", "--window-size=$($b[2]),$($b[3])", '--kiosk', "--app=$url/?deck=$d"
    $placed = $false
    for ($t = 0; $t -lt 20 -and -not $placed; $t++) {
      Start-Sleep -Milliseconds 500
      $p = Get-DeckWindow $dir $d; if (-not $p) { continue }
      $h = [Screens]::Find([uint32]$p.ProcessId); if ($h -ne [IntPtr]::Zero -and $t -ge 2) { $placed = [Screens]::Place($h, $b) }
    }
    if (-not $placed) { Warn "The window for deck $d is not in the right place." 'Run Stop.cmd and start again.' }
  }
}
for ($t = 0; $t -lt 24; $t++) { try { $s = Invoke-RestMethod "$url/status" -TimeoutSec 1; if ($s.ddj -and $s.blocks -gt 0) { break } } catch {}; Start-Sleep -Milliseconds 500 }
if ($s.ddj -and $s.blocks -gt 0) { Write-Host "`n  The player is running. Use Stop.cmd to quit.`n" -ForegroundColor Green; Start-Sleep -Seconds 3; exit 0 }
Write-Host "`n  The player has no sound yet. Last messages (data\player.log):`n" -ForegroundColor Yellow
Get-Content -LiteralPath "$data\player.log" -Tail 4 -Encoding UTF8 -ErrorAction SilentlyContinue
Leave 1
