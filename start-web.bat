@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting NUTN repair web app...
py -3.11 web_app.py
if errorlevel 1 (
  echo.
  echo Could not start. See WEB-README.md for setup.
  pause
)
