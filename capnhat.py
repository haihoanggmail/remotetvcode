# Cập nhật qua GitHub Releases
import asyncio, hashlib, json, os, re, subprocess, sys, threading, urllib.request
from pathlib import Path
from fastapi import HTTPException, Request
import hethong

# >>> SỬA DÒNG NÀY thành tài khoản/kho GitHub của bạn (kho phải để Public) <<<
GITHUB='haihoanggmail/remotetv'

def so(v): return tuple(int(x) for x in re.findall(r'\d+',v)[:4])

def moi_nhat():
    q=urllib.request.Request(f'https://api.github.com/repos/{GITHUB}/releases/latest',headers={'User-Agent':'hachihi-remote'})
    with urllib.request.urlopen(q,timeout=6) as r: d=json.load(r)
    tep=next((a for a in d.get('assets',[]) if a['name'].lower().endswith('.exe')),None)
    return d['tag_name'],d.get('body') or '',tep,d['html_url']

def tai_va_thay(tep):
    exe=Path(sys.executable); moi=exe.with_name(exe.name+'.new'); cu=exe.with_name(exe.name+'.old')
    if not tep['browser_download_url'].startswith('https://github.com/'): raise ValueError('Link tải không hợp lệ')
    h=hashlib.sha256()
    with urllib.request.urlopen(tep['browser_download_url'],timeout=60) as r, open(moi,'wb') as f:
        while khuc:=r.read(1<<20): f.write(khuc); h.update(khuc)
    ma=tep.get('digest') or ''
    if moi.stat().st_size!=tep['size'] or (ma.startswith('sha256:') and ma[7:]!=h.hexdigest()):
        moi.unlink(); raise ValueError('File tải về bị lỗi')
    cu.unlink(missing_ok=True); exe.rename(cu)  # Windows cho đổi tên file đang chạy
    try: moi.rename(exe)
    except OSError: cu.rename(exe); raise

def chay_lai():
    env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1')
    subprocess.Popen(f'cmd /c ping -n 4 127.0.0.1 >nul & start "" "{sys.executable}"',env=env,creationflags=0x08000000)
    os._exit(0)

def register(app):
    if getattr(sys,'frozen',False):
        try: Path(sys.executable+'.old').unlink(missing_ok=True)
        except OSError: pass
    def chi_may_tinh(req):
        if not req.client or req.client.host!='127.0.0.1': raise HTTPException(403,'Chỉ cập nhật trên máy tính')
    khoa=asyncio.Lock()

    @app.get('/api/update')
    async def kiem_tra(req:Request):
        chi_may_tinh(req)
        kq={'current':hethong.PHIEN_BAN,'available':False}
        if GITHUB.startswith('TEN-'): return dict(kq,error='Chưa cài link GitHub')
        try: tag,ghi_chu,tep,trang=await asyncio.to_thread(moi_nhat)
        except Exception as e: return dict(kq,error=f'Không kiểm tra được ({type(e).__name__})')
        return dict(kq,latest=tag,notes=ghi_chu[:600],url=trang,auto=bool(getattr(sys,'frozen',False) and os.name=='nt'),available=bool(tep) and so(tag)>so(hethong.PHIEN_BAN))

    @app.post('/api/update')
    async def cap_nhat(req:Request):
        chi_may_tinh(req)
        if not (getattr(sys,'frozen',False) and os.name=='nt'): raise HTTPException(400,'Chỉ bản .exe trên Windows mới tự cập nhật')
        async with khoa:
            try:
                tag,_,tep,_=await asyncio.to_thread(moi_nhat)
                if not tep or so(tag)<=so(hethong.PHIEN_BAN): raise ValueError('Đang là bản mới nhất')
                await asyncio.to_thread(tai_va_thay,tep)
            except Exception as e: raise HTTPException(500,f'Cập nhật lỗi: {e}')
        threading.Timer(1,chay_lai).start()
        return {'ok':True}
