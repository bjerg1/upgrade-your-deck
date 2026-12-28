@if not exist "%~dp0stop.ps1" (echo. & echo   Please unpack the whole ZIP first: right-click it, choose "Extract All", then open Stop.cmd in the new folder. & echo. & pause & exit /b 1)
@powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop.ps1"
