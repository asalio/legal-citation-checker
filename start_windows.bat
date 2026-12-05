@echo off
REM Double-click to start the Legal Citation Checker (Windows). First start takes a few minutes.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python 3 is not installed. Get it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^) and double-click this file again. & pause & exit /b 1)
if not exist .venv (
  echo First start: setting up ^(a few minutes^)...
  python -m venv .venv || (pause & exit /b 1)
  .venv\Scripts\python -m pip install --upgrade pip -q
)
REM (re)install when requirements.txt is new or has changed since the last install
fc /b requirements.txt .venv\installed.txt >nul 2>nul
if errorlevel 1 (
  echo Installing or updating the components ^(a few minutes^)...
  .venv\Scripts\python -m pip install -r requirements.txt -q || (echo Installation failed. Check your internet connection. & pause & exit /b 1)
  copy /y requirements.txt .venv\installed.txt >nul
)
echo Starting the app. It opens in your browser; close this window to stop it.
.venv\Scripts\python -m streamlit run app.py --browser.gatherUsageStats false
