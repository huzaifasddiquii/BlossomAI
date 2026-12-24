#!/bin/bash
# Mac and Linux: double-click this file, or type  bash start_mac.command
# The first start installs everything (a few minutes). After that the app opens in seconds.
cd "$(dirname "$0")" || exit 1
PY=""
for p in python3.13 python3.12 python3.11 python3.10 python3 python; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, 13))' 2>/dev/null; then PY="$p"; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.10 to 3.13 was not found. Install it from https://www.python.org/downloads/ and start again."
  read -r -p "Press Enter to close." _; exit 1
fi
if [ ! -x .venv/bin/python ]; then echo "First start: preparing a private Python environment ..."; "$PY" -m venv .venv || exit 1; fi
if ! cmp -s requirements.txt .venv/installed.txt; then
  echo "Installing the packages (only once) ..."
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/python -m pip install --quiet -r requirements.txt || { read -r -p "The installation failed. Check the internet connection. Press Enter to close." _; exit 1; }
  cp requirements.txt .venv/installed.txt
fi
echo "PetalPrint opens in your browser. Close this window to stop it."
exec .venv/bin/python -m streamlit run app.py "$@"
