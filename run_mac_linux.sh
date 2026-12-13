#!/usr/bin/env bash
# One-click launcher for macOS / Linux: creates a venv on first run, installs deps, starts the app.
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install --upgrade pip
  pip install -r requirements.txt
else
  source .venv/bin/activate
fi
python main.py
