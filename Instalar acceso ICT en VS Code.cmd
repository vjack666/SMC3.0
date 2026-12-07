@echo off
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0tools\install_ict3_vscode_shortcut.ps1"
exit /b %errorlevel%
