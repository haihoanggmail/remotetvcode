# Chạy ngầm không cửa sổ CMD. Tham số --im-lang: không mở trình duyệt
import os, socket, sys, threading, webbrowser
if getattr(sys,'frozen',False) and sys.platform.startswith('linux'):
    goc=os.environ.pop('LD_LIBRARY_PATH_ORIG',None)
    if goc is None: os.environ.pop('LD_LIBRARY_PATH',None)
    else: os.environ['LD_LIBRARY_PATH']=goc
import app, hethong
import json, time, urllib.request

def dang_chay():
    with socket.socket() as s:
        s.settimeout(1); return s.connect_ex(('127.0.0.1',8765))==0

def thay_ban_cu():
    def goi(duong,method='GET'):
        q=urllib.request.Request('http://127.0.0.1:8765/api/'+duong,method=method,headers={'X-Access-Key':app.TOKEN})
        with urllib.request.urlopen(q,timeout=3) as r: return json.load(r)
    try:
        if goi('version')['version']==hethong.PHIEN_BAN: return
    except Exception: pass  # bản cũ chưa có API phiên bản
    try: goi('quit','POST')
    except Exception: return
    for _ in range(20):
        if not dang_chay(): return
        time.sleep(.3)

mo=lambda: webbrowser.open('http://127.0.0.1:8765/#'+app.TOKEN)
im_lang='--im-lang' in sys.argv or '--an' in sys.argv
if dang_chay(): thay_ban_cu()
if dang_chay():
    if not im_lang: mo()
else:
    # pythonw không có màn hình nên ghi thông báo ra tệp
    sys.stdout=sys.stderr=open(app.DATA/'chay_nen.log','w',encoding='utf-8',buffering=1)
    import uvicorn
    if not im_lang: threading.Timer(1.5,mo).start()
    import asyncio, https_cert, tuong_lua, khay
    if not im_lang: tuong_lua.mo(app.DATA)
    khay.bat(app.ROOT,mo)
    chung=dict(host='0.0.0.0',log_level='info',access_log=False,proxy_headers=False)
    may=[uvicorn.Server(uvicorn.Config(app.app,port=8765,**chung))]
    try:  # cổng HTTPS để điện thoại được phép dùng micro
        cert,key=https_cert.tao(app.DATA)
        may.append(uvicorn.Server(uvicorn.Config(app.app,port=8766,ssl_certfile=cert,ssl_keyfile=key,lifespan='off',**chung)))
    except Exception as e: print('Không bật được HTTPS:',e)
    async def chay(): await asyncio.gather(*(m.serve() for m in may))
    asyncio.run(chay())
