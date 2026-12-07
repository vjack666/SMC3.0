@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Falta instalar las dependencias. Consulta README.md.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "tools\ict3_open_app.py"
