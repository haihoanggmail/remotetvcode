@echo off
net session >nul 2>&1 || (powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs" & exit /b)
echo Mo tuong lua cho hachihi.vn Remote (cong 8765, chi trong mang noi bo)...
powershell -NoProfile -Command "Get-NetFirewallRule -Direction Inbound -Action Block -Enabled True -ErrorAction SilentlyContinue | Where-Object { ($_ | Get-NetFirewallApplicationFilter).Program -match '(python|pythonw|remoteTV|hachihi.vn_Remote)\.exe$' } | Disable-NetFirewallRule"
netsh advfirewall firewall delete rule name="hachihi.vn Remote" >nul 2>&1
netsh advfirewall firewall add rule name="hachihi.vn Remote" dir=in action=allow protocol=TCP localport=8765,8766 remoteip=localsubnet
echo Xong. Thu lai tren dien thoai.
pause
