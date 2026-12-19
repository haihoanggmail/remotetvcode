@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\hachihi.vn Remote.lnk');$s.TargetPath=Join-Path (Get-Location) 'CHAY_AN.vbs';$s.WorkingDirectory=(Get-Location).Path;$s.WindowStyle=7;$s.Save()"
echo Da tao bieu tuong hachihi.vn Remote ngoai Desktop.
pause
