@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -X utf8 webapp.py --open
) else (
  py -3 -X utf8 webapp.py --open
)
if errorlevel 1 pause
