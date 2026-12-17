@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -c "import sys;sys.exit(sys.version_info[:2] != (3,12))" >nul 2>nul
  if errorlevel 1 (
    py -3.12 -m venv .venv
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto fail
call test.cmd
if errorlevel 1 goto fail
echo Ready. Run start.cmd
exit /b 0
:fail
echo Setup failed. Check Python 3.12 and network.
pause
exit /b 1
