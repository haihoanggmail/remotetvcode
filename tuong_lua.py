# Bản EXE tự mở tường lửa cho điện thoại (chỉ mạng nội bộ), Windows hỏi quyền một lần
import base64, ctypes, os, sys

def mo(data):
    if os.name!='nt' or not getattr(sys,'frozen',False): return
    dau=data/'tuong_lua.txt'
    if dau.exists() and dau.read_text(encoding='utf-8')==sys.executable: return
    exe=sys.executable.replace("'","''")
    lenh=(f"Get-NetFirewallRule -Direction Inbound -Action Block -Enabled True -ErrorAction SilentlyContinue | Where-Object {{ ($_ | Get-NetFirewallApplicationFilter).Program -eq '{exe}' }} | Disable-NetFirewallRule; "
          "netsh advfirewall firewall delete rule name='hachihi.vn Remote'; "
          "netsh advfirewall firewall add rule name='hachihi.vn Remote' dir=in action=allow protocol=TCP localport='8765,8766' remoteip=localsubnet")
    ma=base64.b64encode(lenh.encode('utf-16-le')).decode()
    if ctypes.windll.shell32.ShellExecuteW(None,'runas','powershell.exe',f'-NoProfile -WindowStyle Hidden -EncodedCommand {ma}',None,0)>32:
        dau.write_text(sys.executable,encoding='utf-8')
