@echo off
REM Prueba puntual 2026-11-26: publica 08:30 una sola vez si PASS/33 pares y lee en remoto.
setlocal
for %%I in ("%~dp0..\..") do set "REPO=%%~fI"
set "PY=%REPO%\.venv\Scripts\python.exe"
set "LOG=%REPO%\data\prueba_publicacion_0830_20261126.log"
if not exist "%PY%" (
  echo Falta el entorno virtual del proyecto >> "%LOG%" 2>&1
  exit /b 1
)
cd /d "%REPO%" || exit /b 1
echo === %DATE% %TIME% >> "%LOG%" 2>&1
"%PY%" tools\london\prueba_publicacion_0830.py --repo "%REPO%" --date 2026-11-26 >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
echo exit=%RC% >> "%LOG%" 2>&1
exit /b %RC%
