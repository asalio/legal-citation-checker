#!/bin/bash
# Double-click to start the Legal Citation Checker (Mac). First start takes a few minutes.
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is not installed. Get it from https://www.python.org/downloads/ and double-click this file again."
  read -n 1 -s -r -p "Press any key to close."; exit 1
fi
if [ ! -d .venv ]; then
  echo "First start: setting up (a few minutes)..."
  python3 -m venv .venv || exit 1
  .venv/bin/python -m pip install --upgrade pip -q
fi
# (re)install when requirements.txt is new or has changed since the last install
if [ ! -f .venv/.installed ] || ! cmp -s requirements.txt .venv/.installed; then
  echo "Installing or updating the components (a few minutes)..."
  .venv/bin/python -m pip install -r requirements.txt -q || { echo "Installation failed. Check your internet connection."; read -n 1 -s; exit 1; }
  cp requirements.txt .venv/.installed
fi
echo "Starting the app. It opens in your browser; close this window to stop it."
.venv/bin/python -m streamlit run app.py --browser.gatherUsageStats false
