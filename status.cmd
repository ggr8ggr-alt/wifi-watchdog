@echo off
"%LOCALAPPDATA%\wifi-watchdog\venv\Scripts\python.exe" "%~dp0wifi_watchdog.py" status
echo.
echo Latest checks / Ultimas comprobaciones:
powershell -NoProfile -Command "Get-Content -Encoding UTF8 -Tail 20 \"$env:LOCALAPPDATA\wifi-watchdog\watchdog.log\""
pause
