@echo off
setlocal EnableExtensions
echo Stopping Digital Visibility Analyzer services...

for %%P in (8000 3000) do (
  for /f "tokens=5" %%A in ('netstat -ano ^| findstr ":%%P" ^| findstr "LISTENING"') do (
    echo Killing PID %%A on port %%P
    taskkill /PID %%A /F >nul 2>&1
  )
)

REM Close labeled console windows if still open
taskkill /FI "WINDOWTITLE eq DVA-Backend*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq DVA-Frontend*" /F >nul 2>&1

echo Done.
pause
endlocal
