# Builds dist\UpgradeYourDeck-Setup.exe. Needs player.exe (build.ps1) and Inno Setup 6.4 or newer (https://jrsoftware.org/isdl.php).
param([string]$Exe = "$PSScriptRoot\..\build\Release\player.exe", [string]$Out = "$PSScriptRoot\..\dist")
$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path "$PSScriptRoot\..").Path; $Out = [IO.Path]::GetFullPath($Out)
$version = (Get-Content -LiteralPath "$dir\VERSION" -TotalCount 1).Trim(); $number = ($version -split '-')[0]
if ((& $Exe --version) -ne $version) { Write-Host "  player.exe is not version $version. Run build.ps1 first." -ForegroundColor Yellow; exit 1 }
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $iscc) { Write-Host '  Inno Setup is missing. Get it from https://jrsoftware.org/isdl.php' -ForegroundColor Yellow; exit 1 }

& "$PSScriptRoot\test-guide.ps1" | Select-String 'FAIL|All situations' | ForEach-Object { Write-Host $_ }; if ($LASTEXITCODE) { exit 1 }
# the same files as in the ZIP, so nothing personal can slip in, plus the start window
& "$dir\package.ps1" -Exe $Exe -Out $Out
$stage = "$Out\ddj1000-player-$version"
Set-Content -LiteralPath "$stage\installed.txt" 'This copy was installed. Settings, hot cues and the log are in %LOCALAPPDATA%\Upgrade Your Deck' -Encoding ascii
# the page of the start window and WebView2, which draws it
Copy-Item "$dir\app\ui" "$stage\app\ui" -Recurse; Remove-Item "$stage\app\ui\models\laptop-mac.glb"      # only a Mac shows the Mac
Copy-Item "$dir\third_party\webview2\*.dll" $stage
Copy-Item "$dir\third_party\webview2\LICENSE.txt" "$stage\licenses\webview2.txt"; Copy-Item "$dir\app\ui\lib\three-LICENSE.txt" "$stage\licenses\three.txt"; Copy-Item "$dir\app\ui\fonts\OFL.txt" "$stage\licenses\mona-sans.txt"
$info = "$Out\version.cs"
Set-Content -LiteralPath $info -Encoding ascii @"
[assembly: System.Reflection.AssemblyTitle("Upgrade Your Deck")]
[assembly: System.Reflection.AssemblyProduct("Upgrade Your Deck")]
[assembly: System.Reflection.AssemblyCompany("Kaup Audio")]
[assembly: System.Reflection.AssemblyCopyright("GPL-3.0")]
[assembly: System.Reflection.AssemblyVersion("$number.0")]
[assembly: System.Reflection.AssemblyFileVersion("$number.0")]
[assembly: System.Reflection.AssemblyInformationalVersion("$version")]
"@
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /warnaserror+ "/out:$stage\Upgrade Your Deck.exe" "/win32icon:$dir\app\icon.ico" "/win32manifest:$dir\app\app.manifest" /r:System.Management.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll "/r:$stage\Microsoft.Web.WebView2.Core.dll" "/r:$stage\Microsoft.Web.WebView2.WinForms.dll" "$dir\app\launcher.cs" "$dir\app\guide.cs" "$dir\app\choices.cs" "$dir\app\checks.cs" "$dir\app\screens.cs" $info
if ($LASTEXITCODE) { exit 1 }
& $iscc /Qp "/DVersion=$version" "/DNumber=$number" "/DStage=$stage" "/O$Out" "$PSScriptRoot\setup.iss"
if ($LASTEXITCODE) { exit 1 }
$file = Get-Item "$Out\UpgradeYourDeck-Setup.exe"
Write-Host "  $($file.FullName)  ($([Math]::Round($file.Length / 1KB)) KB, version $version)" -ForegroundColor Green
Write-Host "  SHA-256  $((Get-FileHash $file.FullName -Algorithm SHA256).Hash.ToLower())"
