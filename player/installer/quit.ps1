# Used by the installer: quits a running player and the start window of the installed copy, so their files can be replaced or removed.
# Only programs from the given folder are touched. A copy of the player from another folder keeps running.
#   -Look   only look. Exit code 2: something is running, 0: nothing
param([Parameter(Mandatory)][string]$App, [switch]$Look)
$App = $App.TrimEnd('\')
function Get-Own([string]$name) { Get-CimInstance Win32_Process -Filter "Name='$name'" | Where-Object { $_.ExecutablePath -and [IO.Path]::GetFullPath($_.ExecutablePath) -eq "$App\$name" } }
$player = @(Get-Own 'player.exe'); $window = @(Get-Own 'Upgrade Your Deck.exe')
if ($Look) { exit $(if ($player) { 2 } else { 0 }) }
foreach ($p in $player) {
  $port = if ($p.CommandLine -match '--port\s+"?(\d+)') { $Matches[1] } else { 8790 }; $url = "http://127.0.0.1:$port"
  try { Invoke-RestMethod "$url/quit" -Method Post -Body '{}' -TimeoutSec 2 | Out-Null } catch {}
  Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains("--app=$url/") -and -not $_.CommandLine.Contains('--type=') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
function Wait-Gone($all) { foreach ($p in $all) { $x = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue; if ($x -and -not $x.WaitForExit(6000)) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue; $x.WaitForExit(3000) | Out-Null } } }
# first the player, then the window: closing the window while a track plays would ask a question
Wait-Gone $player
foreach ($p in $window) { $x = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue; if ($x) { $x.CloseMainWindow() | Out-Null } }
Wait-Gone $window
# the browser part of the start window needs a moment longer and keeps its folder locked until then
if ($window) { for ($t = 0; $t -lt 20 -and (Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains('Upgrade Your Deck.exe') }); $t++) { Start-Sleep -Milliseconds 300 } }
# the helper that keeps the deck windows in place ends by itself when the player is gone; do not leave it behind in a folder that is being removed
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains("$App\keep-screens.ps1") } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
exit 0
