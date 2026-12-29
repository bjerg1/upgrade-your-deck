# Installs an older version, starts it, updates it while it runs, removes it, and checks after each step what is on the computer.
# The older version is made from the current files once and kept in dist\test-old. Refuses to run when Upgrade Your Deck is already installed anywhere, or a player is running. Uses its own port, a player from another folder is not touched.
#   -Umlauts   into a folder with umlauts and spaces, like the one of a user called Juergen
#   -Dir       into any other folder
param([switch]$Umlauts, [string]$Dir = "$env:LOCALAPPDATA\Programs\Upgrade Your Deck", [string]$Out = "$PSScriptRoot\..\dist")
if ($Umlauts) { $Dir = "$env:LOCALAPPDATA\Programs\J$([char]0xFC)rgen M$([char]0xF6)$([char]0xDF)ner\Upgrade Your Deck" }
$ErrorActionPreference = 'Stop'; $Out = [IO.Path]::GetFullPath($Out); $env:UYD_PORT = '18790'; $url = 'http://127.0.0.1:18790'
$version = (Get-Content -LiteralPath "$PSScriptRoot\..\VERSION" -TotalCount 1).Trim()
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{6A0F2F0B-6E57-4B7B-9A53-3C1C6D3B8E21}_is1'
$data = "$env:LOCALAPPDATA\Upgrade Your Deck"; $icons = "$([Environment]::GetFolderPath('Desktop'))\Upgrade Your Deck.lnk", "$([Environment]::GetFolderPath('Programs'))\Upgrade Your Deck.lnk"
$page = $null; $tmp = Join-Path ([IO.Path]::GetTempPath()) "uyd-test-$PID"; $script:bad = 0
function Is([string]$what, $ok) { if ($ok) { Write-Host "  [ OK ] $what" -ForegroundColor Green } else { $script:bad++; Write-Host "  [FAIL] $what" -ForegroundColor Red } }
function Get-Own { @(Get-Process -Name 'player', 'Upgrade Your Deck' -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith("$Dir\", 'OrdinalIgnoreCase') }) }
function Install([string]$file, [string]$name) { (Start-Process $file -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/DIR=`"$Dir`"", "/LOG=`"$tmp\$name.log`"" -Wait -PassThru).ExitCode }
# Never beside a real installation: not when it is in another folder, not when only its settings or icons are left, not while it or a player is running
$there = @($key, $Dir, $data) + $icons + @(Get-ChildItem -Path "$env:LOCALAPPDATA\Programs\Upgrade Your Deck.exe", "$env:LOCALAPPDATA\Programs\*\Upgrade Your Deck.exe", "$env:LOCALAPPDATA\Programs\*\*\Upgrade Your Deck.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName) | Where-Object { Test-Path -LiteralPath $_ }
$there = @($there) + @(Get-Process -Name 'Upgrade Your Deck', 'player' -ErrorAction SilentlyContinue | ForEach-Object { "running: $($_.ProcessName) $($_.Path)" })
if ($there) { Write-Host "  Upgrade Your Deck is already on this computer, or a player is running. Nothing was tested.`n    $($there -join "`n    ")" -ForegroundColor Yellow; exit 1 }
# Leaves nothing behind, also after an error or Ctrl+C: Windows remembers the folder of an installation, and the next real one would go there
function Clear-Test {
  if ($other -and -not $other.HasExited) { Stop-Process -Id $other.Id -Force -ErrorAction SilentlyContinue }
  Get-Own | Stop-Process -Force -ErrorAction SilentlyContinue
  $k = Get-ItemProperty $key -ErrorAction SilentlyContinue
  if ($k -and "$($k.InstallLocation)".TrimEnd('\') -eq $Dir) { $u = "$($k.UninstallString)".Trim('"'); if (Test-Path -LiteralPath $u) { Start-Process $u -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait; Start-Sleep -Seconds 2 }; if (Test-Path $key) { Remove-Item $key -Recurse } }
  $up = Split-Path $Dir; if ((Split-Path $up -Leaf) -ne 'Programs' -and (Test-Path -LiteralPath $up) -and -not (Get-ChildItem -LiteralPath $up -Force)) { Remove-Item -LiteralPath $up }      # the empty folder with the umlauts
  # when something failed, the logs stay
  $old = if ($script:bad) { $data, "$tmp\other", "$tmp\other-data", "$tmp\stage"; Write-Host "  The logs are in $tmp" } else { $data, $tmp }
  foreach ($x in $old) { if (Test-Path -LiteralPath $x) { Remove-Item -LiteralPath $x -Recurse -Force -ErrorAction SilentlyContinue } }
}
try {
New-Item -ItemType Directory $tmp | Out-Null
# a second player from another folder, which has to survive the update and the uninstall
Copy-Item -LiteralPath "$Out\ddj1000-player-$version" "$tmp\other" -Recurse
$other = Start-Process -WindowStyle Hidden "$tmp\other\player.exe" -ArgumentList '--no-ddj', '--stick-read-only', '--port', '18795', '--data', "`"$tmp\other-data`"", '--web', "`"$tmp\other\web`"" -PassThru
function Test-Other { try { [bool](Invoke-RestMethod 'http://127.0.0.1:18795/status' -TimeoutSec 2) -and -not $other.HasExited } catch { $false } }
for ($t = 0; $t -lt 30 -and -not (Test-Other); $t++) { Start-Sleep -Milliseconds 500 }

Write-Host "`n  1. Install an older version`n"
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
$old = "$Out\test-old"
if ($iscc -and -not (Test-Path -LiteralPath "$old\UpgradeYourDeck-Setup.exe")) {
  Copy-Item -LiteralPath "$Out\ddj1000-player-$version" "$tmp\stage" -Recurse; Set-Content -LiteralPath "$tmp\stage\VERSION" '0.2.9' -Encoding ascii; Set-Content -LiteralPath "$tmp\stage\web\only-in-old.js" '//' -Encoding ascii
  & $iscc /Qp /DVersion=0.2.9 /DNumber=0.2.9 "/DStage=$tmp\stage" "/O$old" "$PSScriptRoot\setup.iss"
}
Is 'the older installer could be used' (Test-Path -LiteralPath "$old\UpgradeYourDeck-Setup.exe")
Is 'installs without questions, exit code 0' ((Install "$old\UpgradeYourDeck-Setup.exe" 'old') -eq 0)
Is 'program files are there' ((Test-Path -LiteralPath "$Dir\player.exe") -and (Test-Path -LiteralPath "$Dir\Upgrade Your Deck.exe"))
Is 'icons on the desktop and in the start menu' (-not @($icons | Where-Object { -not (Test-Path -LiteralPath $_) }))
$shell = New-Object -ComObject WScript.Shell; Is 'the desktop icon points to the program' ($shell.CreateShortcut($icons[0]).TargetPath -eq "$Dir\Upgrade Your Deck.exe")
$e = Get-ItemProperty $key -ErrorAction SilentlyContinue; Is "listed in Windows as $($e.DisplayName) $($e.DisplayVersion), $($e.Publisher)" ($e.DisplayVersion -eq '0.2.9')

Write-Host "`n  2. Start it`n"
Set-Location $env:SystemRoot
Invoke-Item -LiteralPath $icons[0]
for ($t = 0; $t -lt 30 -and -not (Get-Own | Where-Object { $_.MainWindowHandle -ne 0 }); $t++) { Start-Sleep -Milliseconds 500 }
$w = Get-Own | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
Is "the icon opens the window `"$($w.MainWindowTitle)`"" $w
for ($t = 0; $t -lt 30 -and -not $page; $t++) { Start-Sleep -Milliseconds 500; $page = Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains("$data\window") -and $_.CommandLine.Contains('--type=renderer') } | Select-Object -First 1 }
Is 'the page of the window is running' $page
$text = & powershell -NoProfile -ExecutionPolicy Bypass -File "$Dir\start.ps1" -Check -NoWindows | Out-String; $code = $LASTEXITCODE
Write-Host ($text.Trim() -replace '(?m)^', '      ') -ForegroundColor DarkGray
Is 'the check names what is missing, or says it is ready' (($code -eq 1 -and $text -match '\[STOP\]') -or ($code -eq 0 -and $text -match 'Ready to start'))
New-Item -ItemType Directory -Force $data | Out-Null
Start-Process -WindowStyle Hidden "$Dir\player.exe" -ArgumentList '--port', '18790', '--data', "`"$data`"", '--web', "`"$Dir\web`""
$s = $null; for ($t = 0; $t -lt 30 -and -not $s; $t++) { Start-Sleep -Milliseconds 500; try { $s = Invoke-RestMethod "$url/status" -TimeoutSec 1 } catch {} }
Is "the player runs and answers, version $($s.version), controller: $([bool]$s.ddj)" $s
Is 'the deck page is served' ((Invoke-WebRequest "$url/?deck=1" -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200)
Is 'log is in the personal folder, not in the program folder' ((Test-Path -LiteralPath "$data\player.log") -and -not (Test-Path -LiteralPath "$Dir\data"))

Write-Host "`n  3. Update while it is running`n"
Set-Content -LiteralPath "$data\test-setting.txt" 'keep me' -Encoding ascii; Set-Content -LiteralPath "$Dir\controllers\my-own.txt" '# mine' -Encoding ascii
Is 'installs over it, exit code 0' ((Install "$Out\UpgradeYourDeck-Setup.exe" 'new') -eq 0)
Is 'player and window were closed for it' (-not (Get-Own))
Is "version is now $version" (((Get-Content -LiteralPath "$Dir\VERSION" -TotalCount 1).Trim() -eq $version) -and ((& "$Dir\player.exe" --version) -eq $version))
Is 'one entry in Windows, with the new version' (@(Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall' | Where-Object { $_.GetValue('DisplayName') -eq 'Upgrade Your Deck' }).Count -eq 1 -and (Get-ItemProperty $key).DisplayVersion -eq ($version -replace '-', ' '))
Is 'old web files are gone' (-not (Test-Path -LiteralPath "$Dir\web\only-in-old.js"))
Is 'settings and an own controller file are still there' ((Test-Path -LiteralPath "$data\test-setting.txt") -and (Test-Path -LiteralPath "$Dir\controllers\my-own.txt"))

Write-Host "`n  4. Remove it`n"
Remove-Item -LiteralPath "$Dir\controllers\my-own.txt"
Invoke-Item -LiteralPath "$Dir\Upgrade Your Deck.exe"; Start-Sleep -Seconds 3
$un = (Get-ItemProperty $key).UninstallString.Trim('"'); Is 'uninstalls while the window is open, exit code 0' ((Start-Process $un -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/LOG=`"$tmp\remove.log`"" -Wait -PassThru).ExitCode -eq 0)
for ($t = 0; $t -lt 20 -and (Test-Path -LiteralPath $Dir); $t++) { Start-Sleep -Milliseconds 500 }
Is 'program folder is gone' (-not (Test-Path -LiteralPath $Dir))
Is 'icons are gone' (-not @($icons | Where-Object { Test-Path -LiteralPath $_ }))
Is 'entry in Windows is gone' (-not (Test-Path $key))
Is 'nothing of it is running any more' (-not (Get-Own))
Is 'the browser profile of the window is gone' (-not (Test-Path -LiteralPath "$data\window"))
Is 'personal settings were kept, as promised for a silent uninstall' (Test-Path -LiteralPath "$data\test-setting.txt")
Is 'a player from another folder still runs and answers' (Test-Other)
} finally { Clear-Test }      # only what this test made: none of it existed before
Is 'Windows does not remember the folder of this test' (-not (Test-Path $key) -and -not (Test-Path -LiteralPath $Dir) -and ((Split-Path (Split-Path $Dir) -Leaf) -eq 'Programs' -or -not (Test-Path -LiteralPath (Split-Path $Dir))))
Write-Host $(if ($script:bad) { "`n  $script:bad checks failed.`n" } else { "`n  All checks passed.`n" }) -ForegroundColor $(if ($script:bad) { 'Red' } else { 'Green' })
exit [int][bool]$script:bad
