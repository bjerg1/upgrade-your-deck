# Startet alles fuer die CDJ-Anzeige: rekordbox 7.2.8 -> Bridge -> USB-Mitschnitt -> beide Monitore. Darf mehrfach gestartet werden.
#   -NurPruefen   zeigt nur, was los ist, und aendert nichts
#   -AllScreens   auch der Hauptbildschirm bekommt ein Deck, rekordbox liegt dahinter (bei hoechstens zwei kleinen Bildschirmen von selbst)
param([switch]$NurPruefen, [switch]$AllScreens)
$dir = $PSScriptRoot; $rb = "$env:ProgramFiles\rekordbox\rekordbox 7.2.8\rekordbox.exe"
$Host.UI.RawUI.WindowTitle = 'Deck display'
function Ok($t) { Write-Host "  OK   $t" -ForegroundColor Green }
function Info($t) { Write-Host "  ...  $t" -ForegroundColor Cyan }
function Achtung($t) { Write-Host "  !    $t" -ForegroundColor Yellow }
function Ende($t) { Write-Host "`n  $t" -ForegroundColor Red; if (-not $NurPruefen) { [void](Read-Host "`nPress Enter to close") }; exit 1 }
function Bridge { Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { "$($_.CommandLine)".Contains("$dir\rkbx_live.py") } }
function Stand { try { (Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:8766/state).Content | ConvertFrom-Json } catch { $null } }
function Klein($id) { Push-Location $dir; $k = python -X utf8 bereit.py $id --klein 2>$null; Pop-Location; "$k" -ne '0' }
function Hoehe($id) { Push-Location $dir; $h = python -X utf8 bereit.py $id 2>$null; Pop-Location; [int]("0$h") }
Write-Host "`nStarting the deck display`n"

# 1) Geraete
if (Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like 'USB\VID_2B73&PID_0020*' }) { Ok 'DDJ-1000 connected' }
else { Ende 'DDJ-1000 not found. Switch it on, connect USB and start again.' }
. "$dir\monitore.ps1"; $mon = Get-DeckMonitore ([CdjMon]::All()) -AllScreens:$AllScreens
if ($mon.Ohne) { Ok "$($mon.Anzahl) display(s) found, all of them show decks. rekordbox runs behind them." } elseif ($mon.Anzahl -ge 3) { Ok "$($mon.Anzahl) displays found" } else { Achtung "Only $($mon.Anzahl) display(s) found. Two extra monitors are expected. No other monitor? Start with: Start.cmd -AllScreens" }

if ("$(python -X utf8 "$dir\midi_port.py")" -notlike '*CDJ Bridge*') { Achtung 'MIDI port "CDJ Bridge" is missing: create it in loopMIDI, otherwise the library on the screens does not work.' }

# 2) rekordbox
$p = Get-Process rekordbox -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p -and $p.Path -ne $rb) { Ende "A different rekordbox version is running ($($p.Path)). Please close it, 7.2.8 is required." }
if ($p) { Ok 'rekordbox 7.2.8 is already running'; if (-not (Test-Path "$dir\library-an.txt")) { Achtung 'Library mode is off: close rekordbox and start again, then it is switched on.' } }
elseif ($NurPruefen) { Info 'rekordbox is not running, it would be started' }
else {
  if (-not (Test-Path "$dir\library-an.txt")) { Push-Location $dir; python -X utf8 zuordnung.py an; Pop-Location }
  Info 'starting rekordbox ...'; Start-Process $rb
}
if (-not $NurPruefen) {
  $h = 0; $t0 = Get-Date
  while ($h -eq 0) {
    if (((Get-Date) - $t0).TotalSeconds -gt 180) { Ende 'rekordbox is still not ready after 3 minutes. Is a message open there?' }
    $neu = -not $p -or $p.HasExited; if ($neu) { $p = Get-Process rekordbox -ErrorAction SilentlyContinue | Select-Object -First 1 }
    if ($p) { $h = Hoehe $p.Id }
    if ($h -eq 0) { Start-Sleep -Seconds 1 }
  }
  if (((Get-Date) - $t0).TotalSeconds -gt 5) { Start-Sleep -Seconds 5 }      # nach frischem Start kurz zur Ruhe kommen lassen
  Ok 'rekordbox is ready'
}

# 3) Bridge und Monitore. Laeuft die Bridge ohne USB-Mitschnitt, muss sie neu starten, damit Windows noch mal fragt.
$s = Stand; $b = Bridge
if ($NurPruefen) { Info "Bridge: $(if ($b) { "PID $($b.ProcessId -join ',')" } else { 'off' }), USB capture: $($s.usb.ok), rekordbox connected: $($s.connected)"; if ($p) { Info "library height $(Hoehe $p.Id)" }; return }
while ($true) {
  if ($b -and -not ($s -and $s.usb.ok)) { $b | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep -Seconds 2 }
  if (-not ($s -and $s.usb.ok)) { Write-Host "`n  Windows will now ask about 'Windows PowerShell' (USB capture): please confirm with YES." -ForegroundColor Yellow; Write-Host "  No window visible? Look for a blinking shield icon in the taskbar.`n" -ForegroundColor Yellow }
  & "$dir\start-cdj-display.ps1" -AllScreens:$AllScreens | ForEach-Object { if ($_) { Write-Host "       $_" } }
  $t0 = Get-Date; $weg = 0
  while ($true) {
    $s = Stand; if ($s -and $s.usb.ok) { break }
    if (Get-Process consent -ErrorAction SilentlyContinue) { $weg = 0 } else { $weg++ }
    if ($weg -gt 20 -or ((Get-Date) - $t0).TotalSeconds -gt 150) { break }
    Start-Sleep -Seconds 1
  }
  if ($s -and $s.usb.ok) { break }
  Achtung 'USB capture is not running, the Windows prompt was probably not confirmed.'
  if ($mon.Ohne) { Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { "$($_.CommandLine)".Contains("$dir\browser-profiles\deck") -and $_.CommandLine -notlike '*--type=*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force } }      # sonst verdecken die Decks diese Frage
  if ((Read-Host '  Enter = ask again, x = cancel') -eq 'x') { exit 1 }
  $b = Bridge
}
Ok 'bridge and USB capture are running'
if ($s.connected) { Ok 'connected to rekordbox' } else { Achtung "Bridge says: $($s.error)" }
if ((Klein $p.Id) -and -not @((Stand).decks | Where-Object { $_.playing }).Count) { Push-Location $dir; $g = python -X utf8 gross.py $p.Id; Pop-Location }      # nie, solange ein Track laeuft
if ($mon.Ohne -and -not @((Stand).decks | Where-Object { $_.playing }).Count) { if (-not (Set-RekordboxDahinter $p.Id $mon.Rekordbox $dir)) { Achtung 'rekordbox does not fit behind the decks, the library cannot be read completely. Set the scaling of the monitors to 100 % in Windows.' } }      # nie, solange ein Track laeuft
if (Klein $p.Id) { Achtung "The library in rekordbox is small ($g): click into rekordbox and press SPACE once." } else { Ok 'large library view is on' }
if (-not (Get-PSDrive -PSProvider FileSystem | Where-Object { Test-Path "$($_.Root)PIONEER" })) { Achtung 'No rekordbox USB stick found (streaming still works)' }
Write-Host "`n  Ready. Have fun!`n" -ForegroundColor Green; Start-Sleep -Seconds 8
