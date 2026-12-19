@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto deps

rem Tim Python: thu lan luot py, python, thu muc cai dat mac dinh
set "PY="
py -3 -c "import sys;sys.exit(sys.version_info<(3,11))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys;sys.exit(sys.version_info<(3,11))" >nul 2>&1 && set "PY=python"
if not defined PY for %%V in (313 312 311) do if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
if not defined PY (
 echo Chua tim thay Python 3.11 tro len.
 echo Cai Python 3.12 tu python.org, nho tich "Add python.exe to PATH", roi chay lai START.bat.
 start "" https://www.python.org/downloads/release/python-31210/
 goto fail
)
%PY% -m venv .venv
if errorlevel 1 goto fail

:deps
if not exist .venv\ready3 (
 .venv\Scripts\python.exe -m pip install -r requirements.txt
 if errorlevel 1 goto fail
 echo OK>.venv\ready3
)
start "" ".venv\Scripts\pythonw.exe" chay_nen.py
exit /b 0
:fail
pause
