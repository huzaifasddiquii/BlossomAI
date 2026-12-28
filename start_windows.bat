@echo off
rem Windows: double-click this file. The first start installs everything that is missing, even Python (a few minutes).
rem After that the app opens in seconds. The steps are in tools\start.py
setlocal
title BlossomAI
pushd "%~dp0" || goto nofolder
if not exist "tools\start.py" goto nofolder
if not exist "app.py" goto nofolder
set "CHECK=import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 13) and sys.maxsize > 2**32))"

call :find
if defined PY goto run
echo.
echo   Python is missing. Installing Python 3.12 for your user only ...
where winget >nul 2>nul && winget install --exact --id Python.Python.3.12 --scope user --architecture x64 --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
call :find
if defined PY goto run
echo   Getting it from python.org ...
powershell -NoProfile -ExecutionPolicy Bypass -File "tools\get_python.ps1"
call :find
if defined PY goto run
echo.
echo   PROBLEM: Python could not be installed. Get version 3.12 from https://www.python.org/downloads/
echo   and tick "Add python.exe to PATH" in its first window. Then start this file again.
pause
exit /b 1

:run
%PY% "tools\start.py" %*
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" pause
exit /b %CODE%

:nofolder
echo.
echo   PROBLEM: The other files of the project are not here. Unpack the whole ZIP file first:
echo   right-click it, choose "Extract All", open the new folder and double-click start_windows.bat there.
pause
exit /b 1

rem ---- puts a 64-bit Python 3.10 to 3.13 into PY, wherever it is installed
:find
set "PY="
for %%V in (3.12 3.13 3.11 3.10) do if not defined PY py -%%V -c "%CHECK%" >nul 2>nul && set "PY=py -%%V"
for %%C in (python python3) do if not defined PY %%C -c "%CHECK%" >nul 2>nul && set "PY=%%C"
for %%D in ("%LocalAppData%\Programs\Python" "%ProgramFiles%") do for %%N in (312 313 311 310) do if not defined PY if exist "%%~D\Python%%N\python.exe" "%%~D\Python%%N\python.exe" -c "%CHECK%" >nul 2>nul && set PY="%%~D\Python%%N\python.exe"
exit /b 0
