@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Hay chay START.bat mot lan truoc.
 pause
 exit /b
)
.venv\Scripts\python.exe kiem_tra_nguon.py
pause
