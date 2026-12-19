@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Hay chay START.bat mot lan truoc.
 pause
 exit /b
)
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto end
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --noconsole --icon=logo.ico --name remoteTV --add-data "index.html;." --add-data "logo.ico;." --add-data "icon.png;." --collect-all pystray --collect-all zeroconf --collect-all androidtvremote2 --collect-submodules uvicorn --collect-all segno --collect-all pychromecast chay_nen.py
if errorlevel 1 goto end
echo XONG: dist\remoteTV.exe
explorer dist
:end
pause
