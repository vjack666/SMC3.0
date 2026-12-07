@echo off
REM Prueba puntual 2026-11-26: lectura real 08:40 y cotejo de evidencias.
setlocal
for %%I in ("%~dp0..\..") do set "REPO=%%~fI"
set "PY=%REPO%\.venv\Scripts\python.exe"
set "LOG=%REPO%\data\prueba_lectura_0840_20261126.log"
if not exist "%PY%" (
  echo Falta el entorno virtual del proyecto >> "%LOG%" 2>&1
  exit /b 1
)
cd /d "%REPO%" || exit /b 1
echo === %DATE% %TIME% >> "%LOG%" 2>&1
"%PY%" tools\london\prueba_lectura_0840_real.py --repo "%REPO%" --date 2026-11-26 >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
echo exit=%RC% >> "%LOG%" 2>&1
exit /b %RC%
