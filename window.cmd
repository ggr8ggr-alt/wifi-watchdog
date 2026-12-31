@echo off
set "PYW=%LOCALAPPDATA%\wifi-watchdog\venv\Scripts\pythonw.exe"
if not exist "%PYW%" (
  echo Run install.cmd first. / Ejecuta antes install.cmd.
  pause
  exit /b
)
start "" "%PYW%" "%~dp0window.py"
