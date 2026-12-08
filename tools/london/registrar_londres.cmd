@echo off
REM Muestra el plan de Londres y Nueva York. Pasa -Register para registrar.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0registrar_sesiones.ps1" %*
exit /b %ERRORLEVEL%
