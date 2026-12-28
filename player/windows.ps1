# Finds, places and closes the windows on the extra monitors. Used by start.ps1 and stop.ps1.
# The windows are found by their address, so those of another copy of the player are closed too.
if (-not ('Screens' -as [type])) { Add-Type -Path "$PSScriptRoot\app\screens.cs" -ReferencedAssemblies System.Drawing }
# Where the player keeps settings, hot cues and its log. The ZIP keeps them in its own folder. An installed copy (it has the file installed.txt)
# keeps them in the user's profile, so they survive an update.
function Get-DataFolder { if (Test-Path -LiteralPath "$PSScriptRoot\installed.txt") { "$env:LOCALAPPDATA\Upgrade Your Deck" } else { "$PSScriptRoot\data" } }
function Get-PlayerVersion { try { "$(Get-Content -LiteralPath "$PSScriptRoot\VERSION" -TotalCount 1 -ErrorAction Stop)".Trim() } catch { 'unknown' } }
# Windows keeps the rotation separately for every combination of screens, so screens mounted upside down flip back when the laptop is closed.
# screens.json has the right rotation and the combination it was read with.
function Get-ScreenSet { (@([Screens]::Ids()) | Sort-Object) -join '|' }
function Read-ScreenFile([string]$file) { try { Get-Content -LiteralPath $file -Raw -ErrorAction Stop | ConvertFrom-Json } catch {} }
function Restore-Turns([string]$file) {
  foreach ($s in @((Read-ScreenFile $file).screens)) { if ($s.id -and $null -ne $s.turn) { $now = [Screens]::Turn($s.id); if ($now -ge 0 -and $now -ne $s.turn) { [Screens]::SetTurn($s.id, $s.turn) | Out-Null } } }
}
# someone turned a screen in the Windows settings: that is the right rotation from now on
function Update-Turns([string]$file) {
  $j = Read-ScreenFile $file; $new = $false
  foreach ($s in @($j.screens)) { if ($s.id) { $now = [Screens]::Turn($s.id); if ($now -ge 0 -and $now -ne $s.turn) { $s | Add-Member -Force turn $now; $new = $true } } }
  if ($new) { $j | Add-Member -Force with (Get-ScreenSet); ConvertTo-Json $j -Depth 4 | Set-Content -LiteralPath $file -Encoding ascii }
}
function Get-DeckWindow([string]$url, [string]$deck) { Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains("--app=$url/?deck=$deck") -and -not $_.CommandLine.Contains('--type=') } }
function Stop-DeckWindows([string]$url) { $p = @(Get-DeckWindow $url ''); foreach ($x in $p) { Stop-Process -Id $x.ProcessId -Force -ErrorAction SilentlyContinue }; if ($p) { Start-Sleep -Milliseconds 500 } }
