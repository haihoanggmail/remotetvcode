@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe goto chua
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $d=(Get-Location).Path; foreach($x in @(@('Startup','chay_nen.py --im-lang'),@('Desktop','chay_nen.py'))){$s=$w.CreateShortcut([Environment]::GetFolderPath($x[0])+'\hachihi.vn Remote.lnk'); $s.TargetPath=$d+'\.venv\Scripts\pythonw.exe'; $s.Arguments=$x[1]; $s.WorkingDirectory=$d; $s.Save()}"
start "" .venv\Scripts\pythonw.exe chay_nen.py
echo Da cai. App tu chay ngam moi khi dang nhap Windows.
pause
exit /b
:chua
echo Hay chay START.bat mot lan truoc.
pause
