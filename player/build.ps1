# Builds the player with Visual Studio and CMake.
$c = Get-Command cmake -ErrorAction SilentlyContinue
$cmake = if ($c) { $c.Source } else { "$env:ProgramFiles\CMake\bin\cmake.exe" }
if (-not (Test-Path $cmake)) { Write-Host '  CMake not found. Install it from https://cmake.org/download/ and try again.' -ForegroundColor Yellow; exit 1 }
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'
& $cmake -S $PSScriptRoot -B "$PSScriptRoot\build" -A x64
if ($LASTEXITCODE) { Write-Host '  CMake failed. Visual Studio with "Desktop development with C++" is required.' -ForegroundColor Yellow; exit 1 }
& $cmake --build "$PSScriptRoot\build" --config Release --parallel 3 -- /v:m /nologo
exit $LASTEXITCODE
