@echo off
cd /d "%~dp0"
set PY=python
python --version >nul 2>&1 || set PY=py
%PY% --version >nul 2>&1
if errorlevel 1 (
  echo Python is not installed. Get it from https://www.python.org/downloads/
  echo Tick "Add python.exe to PATH" while installing, then double-click START again.
  pause
  exit /b 1
)
echo Installing what the app needs. The first time takes a few minutes.
%PY% -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo Install failed. Send a screenshot of this window.
  pause
  exit /b 1
)
echo Opening Fainterly in your browser. Keep this window open.
%PY% -m streamlit run app.py
pause
