@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto check
py -3.14 -m venv .venv
if errorlevel 1 goto error
:check
".venv\Scripts\python.exe" -c "import wx, psycopg2" >nul 2>&1
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" run_checks.py %*
if errorlevel 1 goto error
echo SUCCESS
if not defined CI pause
exit /b 0
:error
echo ERROR. See README.md
if not defined CI pause
exit /b 1
