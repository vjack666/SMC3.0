@echo off
setlocal
for %%I in ("%~dp0..\..") do set "REPO=%%~fI"
set "PY=%REPO%\.venv\Scripts\python.exe"
set "LOG=%REPO%\data\newyork_daily.log"
if not exist "%PY%" (
  echo Missing project virtual environment >> "%LOG%" 2>&1
  exit /b 1
)
cd /d "%REPO%" || exit /b 1
echo === %DATE% %TIME% >> "%LOG%" 2>&1
"%PY%" tools\ny\run_daily.py --repo "%REPO%" --scheduled >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
echo exit=%RC% >> "%LOG%" 2>&1
exit /b %RC%
