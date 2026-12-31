@echo off
schtasks /End /TN wifi-watchdog >nul 2>&1
schtasks /Delete /TN wifi-watchdog /F
rmdir /S /Q "%LOCALAPPDATA%\wifi-watchdog"
echo Uninstalled: task, settings, saved password and log removed.
echo Desinstalado: tarea, configuracion, contrasena guardada y registro borrados.
pause
