@echo off
cd /d "%~dp0"
echo Dang tat ban hachihi.vn Remote cu...
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { $p=Get-Process -Id $_.OwningProcess; if($p.Name -match '^(python|pythonw|remoteTV|hachihi.vn_Remote)'){ Write-Host ('Tat: '+$p.Path); Stop-Process -Id $p.Id -Force } }"
timeout /t 2 >nul
call START.bat
