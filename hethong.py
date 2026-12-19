# Khởi động cùng Windows, địa chỉ cho điện thoại, thoát ứng dụng
import os, plistlib, secrets, socket, sys, time
from pathlib import Path
import segno
from pathlib import Path
from fastapi import Request, HTTPException
from pydantic import BaseModel
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'; NAME='hachihi.vn Smart Remote'
PHIEN_BAN='v2.4.7'  # tăng số này mỗi lần phát hành
class Auto(BaseModel): on:bool

def autostart_linux(on):
    f=Path(os.getenv('XDG_CONFIG_HOME') or Path.home()/'.config')/'autostart'/'hachihi-remote.desktop'
    if on is True:
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(f'[Desktop Entry]\nType=Application\nName={NAME}\nExec="{sys.executable}" --an\nTerminal=false\n',encoding='utf-8')
    if on is False: f.unlink(missing_ok=True)
    return f.exists()

def autostart_mac(on):
    f=Path.home()/'Library'/'LaunchAgents'/'vn.hachihi.remote.plist'
    if on is True:
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(plistlib.dumps({'Label':'vn.hachihi.remote','ProgramArguments':[sys.executable,'--an'],'RunAtLoad':True}))
    if on is False: f.unlink(missing_ok=True)
    return f.exists()

def autostart(on=None):
    if not getattr(sys,'frozen',False): return None
    if sys.platform.startswith('linux'): return autostart_linux(on)
    if sys.platform=='darwin': return autostart_mac(on)
    if os.name!='nt': return None
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN,0,winreg.KEY_READ|winreg.KEY_SET_VALUE) as k:
        try:  # chuyển mục tự khởi động tên cũ sang tên mới
            winreg.QueryValueEx(k,'HACHIHI Smart Remote'); winreg.DeleteValue(k,'HACHIHI Smart Remote'); on=True if on is None else on
        except OSError: pass
        if on is True: winreg.SetValueEx(k,NAME,0,winreg.REG_SZ,f'"{sys.executable}" --an')
        if on is False:
            try: winreg.DeleteValue(k,NAME)
            except OSError: pass
        try: winreg.QueryValueEx(k,NAME); return True
        except OSError: return False

def local_phone_ip():
    # Ưu tiên địa chỉ được hệ điều hành chọn cho LAN; không đưa địa chỉ CGNAT/public vào QR.
    import ipaddress, psutil
    private=tuple(ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
    def ok(ip):
        try: return any(ipaddress.IPv4Address(ip) in n for n in private)
        except ValueError: return False
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255',1)); ip=s.getsockname()[0]
        if ok(ip): return ip
    except OSError: pass
    finally: s.close()
    stats=psutil.net_if_stats()
    for name,addresses in psutil.net_if_addrs().items():
        if name in stats and stats[name].isup:
            for a in addresses:
                if a.family==socket.AF_INET and ok(a.address): return a.address
    return '127.0.0.1'

def register(app,g):
    def only_local(r):
        if not r.client or r.client.host!='127.0.0.1': raise HTTPException(403,'Chỉ thao tác được trên máy chủ')
    clients={}
    @app.middleware('http')
    async def seen(request,call_next):
        res=await call_next(request)
        ip=request.client.host if request.client else ''
        if ip and ip!='127.0.0.1' and res.status_code<400 and request.url.path.startswith('/api/'):
            if time.time()-clients.get(ip,0)>60: print(time.strftime('%H:%M:%S'),'Thiết bị kết nối:',ip,flush=True)
            clients[ip]=time.time()
        return res
    @app.get('/api/console')
    async def console(request:Request):
        only_local(request)
        data=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'HACHIHI'/'SmartRemote'
        logs=[p for p in (data/'chay_nen.log',data/'app.log') if p.exists()]
        lines=max(logs,key=lambda p:p.stat().st_mtime).read_text(encoding='utf-8',errors='replace').splitlines()[-80:] if logs else []
        return {'clients':[ip for ip,t in clients.items() if time.time()-t<15],'lines':lines}
    @app.get('/api/version')
    async def version(): return {'version':PHIEN_BAN}
    @app.get('/api/system')
    async def info(request:Request):
        ip=local_phone_ip()
        url=f'http://{ip}:8765/#{g["TOKEN"]}'
        return {'autostart':autostart(),'phone':url,'qr':segno.make(url).svg_data_uri(scale=5,light='#fff')}
    @app.post('/api/system')
    async def set_auto(a:Auto,request:Request):
        only_local(request); return {'autostart':autostart(a.on)}
    @app.post('/api/newcode')
    async def newcode(request:Request):
        only_local(request)
        g['TOKEN']=secrets.token_urlsafe(24); g['TOKENFILE'].write_text(g['TOKEN']); return {'ok':True}
    @app.post('/api/quit')
    async def quit(request:Request):
        only_local(request)
        import asyncio
        asyncio.get_running_loop().call_later(.5,os._exit,0); return {'ok':True}
