@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist "app\.venv\Scripts\python.exe" (
  echo Missing Python environment. See app\TECHNICAL.md for setup.
  pause
  exit /b 1
)
if "%~1"=="" (
  "app\.venv\Scripts\python.exe" "app\app.py" --open
) else (
  "app\.venv\Scripts\python.exe" "app\convert.py" %*
)
if errorlevel 1 pause

