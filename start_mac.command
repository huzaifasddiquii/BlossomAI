#!/bin/bash
# Mac and Linux: double-click this file, or type  bash start_mac.command
# The first start installs everything that is missing, even Python (a few minutes). After that the app opens in seconds.
# The steps are in tools/start.py
cd "$(dirname "$0")" || exit 1

stop() { echo; echo "  PROBLEM: $1"; [ -t 0 ] && read -r -p "  Press Enter to close." _; exit 1; }
[ -f tools/start.py ] && [ -f app.py ] || stop "The other files of the project are not here. Unpack the whole ZIP file and start this file from the new folder."

find_python() {
  PY=""
  for p in python3.12 python3.13 python3.11 python3.10 python3 python /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12 /Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12; do
    # /usr/bin/python3 of a fresh Mac is only a window that offers the developer tools, so it is left alone
    [ "$(command -v "$p")" = /usr/bin/python3 ] && [ "$(uname)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1 && continue
    if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 13) and sys.maxsize > 2**32))' 2>/dev/null; then PY="$p"; return 0; fi
  done
  return 1
}

if ! find_python; then
  echo; echo "  Python is missing."
  if command -v brew >/dev/null 2>&1; then
    echo "  Installing Python 3.12 with Homebrew ..."; brew install --quiet python@3.12
  elif [ "$(uname)" = Darwin ]; then
    echo "  Getting Python 3.12 from python.org ..."
    PKG="$(mktemp -d)/python-3.12.10.pkg"
    curl -fL --progress-bar -o "$PKG" https://www.python.org/ftp/python/3.12.10/python-3.12.10-macos11.pkg || stop "The download failed. Check the internet connection and start again."
    pkgutil --check-signature "$PKG" | grep -q "Python Software Foundation" || stop "The downloaded file is not signed by the Python Software Foundation."
    echo "  Its installer opens now. Click through it, your Mac asks for your password there."; open -W "$PKG"
  fi
  find_python || stop "Python 3.10 to 3.13 is needed. Get it from https://www.python.org/downloads/ (Ubuntu: sudo apt install python3 python3-venv) and start again."
fi
"$PY" tools/start.py "$@"; code=$?
[ $code -ne 0 ] && [ -t 0 ] && read -r -p "  Press Enter to close." _          # so that the message can be read
exit $code
