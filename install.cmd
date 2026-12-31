@echo off
setlocal
set "V=%LOCALAPPDATA%\wifi-watchdog\venv"
set "PY="
py -3 -c "import sys;sys.exit(sys.version_info<(3,10))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys;sys.exit(sys.version_info<(3,10))" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python 3.10 or later is missing. Install it from https://www.python.org/downloads/ and try again.
  echo Falta Python 3.10 o superior. Instalalo desde esa web y vuelve a intentarlo.
  goto end
)
echo Preparing... / Preparando...
if not exist "%V%\Scripts\python.exe" %PY% -m venv "%V%"
"%V%\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r "%~dp0requirements.txt"
if errorlevel 1 (
  echo Could not install the router library. / No se pudo instalar la libreria del router.
  goto end
)
"%V%\Scripts\python.exe" "%~dp0wifi_watchdog.py" install
:end
pause
