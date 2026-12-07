@echo off
setlocal
for %%I in ("%~dp0..\..") do set "REPO=%%~fI"
set "RUNNER=%REPO%\tools\ny\ejecutar_newyork.cmd"
if not exist "%RUNNER%" (
  echo Missing runner: %RUNNER%
  exit /b 1
)
REM Guayaquil has no DST. The runner's IANA-time guard makes one of these a no-op each day.
schtasks /create /tn "ICT3_NewYork_EDT" /tr "\"%RUNNER%\"" /sc weekly /d MON,TUE,WED,THU,FRI /st 07:16 /f || exit /b 1
schtasks /create /tn "ICT3_NewYork_EST" /tr "\"%RUNNER%\"" /sc weekly /d MON,TUE,WED,THU,FRI /st 08:16 /f || exit /b 1
echo Registered weekday triggers at 07:16 and 08:16 Ecuador time.
echo The runner verifies New York local time and publishes only after the 08:00-08:15 M15 closes.
