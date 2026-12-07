@echo off
REM ICT 3.0 · snapshot Londres +30m (NO publica; NO modifica las tareas +15m)
setlocal
for %%I in ("%~dp0..\..") do set "REPO=%%~fI"
set "PY=%REPO%\.venv\Scripts\python.exe"
set "LOG=%REPO%\data\londres_0830_run.log"
if not exist "%PY%" (
  echo Falta el entorno virtual del proyecto >> "%LOG%" 2>&1
  exit /b 1
)
cd /d "%REPO%" || exit /b 1
echo === %DATE% %TIME% >> "%LOG%" 2>&1
"%PY%" tools\london\run_daily.py --repo "%REPO%" --scheduled --cutoff-minute 30 --no-publish %* >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
echo exit=%RC% >> "%LOG%" 2>&1
exit /b %RC%
