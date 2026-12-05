@echo off
cd /d "%~dp0"
python --version >nul 2>&1
if errorlevel 1 (
  echo Python not found. Install Python 3.10+ from https://python.org and try again.
  pause
  exit /b 1
)
python -c "import requests, PIL" >nul 2>&1
if errorlevel 1 (
  echo Installing required packages...
  python -m pip install -r requirements.txt
)
python app.py
pause
