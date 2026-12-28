@if not exist "%~dp0start.ps1" (echo. & echo   Please unpack the whole ZIP first: right-click it, choose "Extract All", then open Setup.cmd in the new folder. & echo. & pause & exit /b 1)
@powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" -Setup %*
