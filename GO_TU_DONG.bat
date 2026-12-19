@echo off
powershell -NoProfile -Command "Remove-Item ([Environment]::GetFolderPath('Startup')+'\hachihi.vn Remote.lnk') -ErrorAction SilentlyContinue; Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object CommandLine -like '*chay_nen.py*' | ForEach-Object {Stop-Process -Id $_.ProcessId -Force}"
echo Da tat app chay ngam va bo tu khoi dong.
pause
