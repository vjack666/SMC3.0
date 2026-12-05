@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Falta instalar las dependencias. Consulta README.md.
  pause
  exit /b 1
)
if not exist "server_lifecycle.py" (
  echo Falta server_lifecycle.py; no se iniciara ICT 3.0 sin supervisor.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" server_lifecycle.py start
if errorlevel 1 (
  echo No se pudo verificar el servidor ICT 3.0. Revisa data\server-lifecycle\supervisor.log.
  pause
  exit /b 1
)
start "" "http://127.0.0.1:8766"
