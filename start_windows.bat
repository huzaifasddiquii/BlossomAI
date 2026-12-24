@echo off
rem Windows: double-click this file. The first start installs everything (a few minutes).
cd /d "%~dp0"
title PetalPrint
set "PY="
for %%V in (3.13 3.12 3.11 3.10) do if not defined PY py -%%V -c "exit()" >nul 2>nul && set "PY=py -%%V"
if not defined PY python -c "import sys; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, 13))" >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python 3.10 to 3.13 was not found. Install it from https://www.python.org/downloads/
  echo Tick "Add python.exe to PATH" in the first window, then start this file again.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe (
  echo First start: preparing a private Python environment ...
  %PY% -m venv .venv || goto failed
)
fc /b requirements.txt .venv\installed.txt >nul 2>nul && goto run
echo Installing the packages, only once ...
.venv\Scripts\python.exe -m pip install --quiet --upgrade pip
.venv\Scripts\python.exe -m pip install --quiet -r requirements.txt || goto failed
copy /y requirements.txt .venv\installed.txt >nul
:run
echo PetalPrint opens in your browser. Close this window to stop it.
.venv\Scripts\python.exe -m streamlit run app.py %*
exit /b 0
:failed
echo The installation failed. Check the internet connection and start again.
pause
exit /b 1
