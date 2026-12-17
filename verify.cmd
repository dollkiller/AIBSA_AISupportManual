@echo off
setlocal
cd /d "%~dp0"
call test.cmd
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m tools.verify
if errorlevel 1 exit /b 1
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js missing. Mobile tests skipped.
  exit /b 0
)
node --test tests/mobile.test.cjs
exit /b %errorlevel%
