import time
import asyncio, ipaddress, os, secrets, sqlite3, re, shutil, socket, sys, webbrowser
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, Response, JSONResponse
from pydantic import BaseModel, Field
FROZEN=getattr(sys,'frozen',False)
ROOT=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))  # tài nguyên đóng gói trong EXE
DATA=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'HACHIHI'/'SmartRemote'
DATA.mkdir(parents=True,exist_ok=True)
TOKENFILE=DATA/'access.txt'
if not TOKENFILE.exists(): TOKENFILE.write_text(secrets.token_urlsafe(24))
TOKEN=TOKENFILE.read_text().strip()
DB=sqlite3.connect(DATA/'remote.db'); DB.row_factory=sqlite3.Row
DB.executescript('CREATE TABLE IF NOT EXISTS devices(id INTEGER PRIMARY KEY,name TEXT,ip TEXT UNIQUE,mode TEXT,port INTEGER); CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY, time TEXT DEFAULT CURRENT_TIMESTAMP, device TEXT, action TEXT, result TEXT);')
# Không tái sử dụng ID đã xóa: lịch, timer và nhóm lưu sẵn phải trỏ đúng thiết bị.
DB.execute('CREATE TABLE IF NOT EXISTS device_seq (singleton INTEGER PRIMARY KEY CHECK(singleton=1), last_id INTEGER NOT NULL)')
DB.execute('INSERT OR IGNORE INTO device_seq(singleton,last_id) SELECT 1, COALESCE(MAX(id),0) FROM devices')
DB.execute('UPDATE device_seq SET last_id=MAX(last_id,(SELECT COALESCE(MAX(id),0) FROM devices)) WHERE singleton=1')
# Bản cũ từng lưu thiết bị ADB, nay chuyển về Remote v2
DB.execute("UPDATE devices SET mode='remote' WHERE mode='adb'"); DB.commit()
app=FastAPI(); remotes={}; pending={}; locks={}; available={}
KEYS=dict(INFO=0,TV=0,GUIDE=0,YOUTUBE=0,ALLAPP=0,APPSTORE=0,SMARTTV=0,RED=0,GREEN=0,YELLOW=0,BLUE=0,SOURCE=178,DEL=67,SETTINGS=176,DPAD_UP=19,DPAD_DOWN=20,DPAD_LEFT=21,DPAD_RIGHT=22,DPAD_CENTER=23,HOME=3,BACK=4,MENU=82,VOLUME_UP=24,VOLUME_DOWN=25,VOLUME_MUTE=164,MEDIA_PLAY_PAUSE=85,MEDIA_STOP=86,MEDIA_REWIND=89,MEDIA_FAST_FORWARD=90,POWER=26,CHANNEL_UP=166,CHANNEL_DOWN=167)
KEYS.update({f'KEYCODE_{i}':7+i for i in range(10)})
LAN_NETWORKS=tuple(ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
def is_lan_peer(host):
    try:
        a=ipaddress.ip_address(host)
        if a.version==6 and a.ipv4_mapped: a=a.ipv4_mapped
        return a.is_loopback or (a.version==4 and any(a in n for n in LAN_NETWORKS))
    except (ValueError,TypeError): return False

@app.middleware('http')
async def auth(req,call_next):
    if not req.client or not is_lan_peer(req.client.host):
        return JSONResponse({'detail':'Chỉ truy cập từ mạng LAN riêng'},403)
    local=req.client and req.client.host=='127.0.0.1' and req.url.hostname in ('127.0.0.1','localhost') and 'x-access-key' in req.headers
    if req.url.path.startswith('/api/') and not local and not secrets.compare_digest(req.headers.get('x-access-key',''),TOKEN):
        return JSONResponse({'detail':'Sai mã truy cập'},401)
    return await call_next(req)
def rows(sql,args=()): return [dict(x) for x in DB.execute(sql,args)]
def device(i, require_lan=True):
    r=rows('SELECT * FROM devices WHERE id=?',(i,))
    if not r: raise HTTPException(404,'Không tìm thấy thiết bị')
    if require_lan:
        try: lan(r[0]['ip'])
        except ValueError as e: raise HTTPException(400,str(e))
    return r[0]
def lan(ip):
    a=ipaddress.IPv4Address(ip)
    if not any(a in n for n in LAN_NETWORKS): raise ValueError('Chỉ hỗ trợ IPv4 LAN riêng')
    return str(a)
class Device(BaseModel):
    name:str=Field(min_length=1,max_length=80); ip:str; mode:str='remote'; port:int=6466
class Pin(BaseModel): code:str
class Command(BaseModel): ids:list[int]=Field(min_length=1,max_length=20); key:str; sequential:bool=False
@app.get('/')
def home(): return HTMLResponse((ROOT/'index.html').read_text(encoding='utf8'),headers={'Cache-Control':'no-store'})
@app.get('/icon.png')
def icon(): return Response((ROOT/'icon.png').read_bytes(),media_type='image/png')
loi_cuoi={}
pair_han={}
def huy_ghep(i):
    # Hủy phiên ghép nối đang chờ mã (nếu có)
    p=pending.pop(i,None); pair_han.pop(i,None)
    if p: p.disconnect()
    return p is not None
def trang_thai(d,r):
    # connected | connecting | reconnecting | pairing | error | offline | unknown | cast
    i=d['id']; s=available.get(i,'')
    if d['mode']=='cast': return 'cast'
    if i in pending: return 'pairing'
    if i in dang_ket_noi: return 'connecting'
    if r and s=='Mất kết nối': return 'reconnecting'
    if s.startswith('Đã kết nối'): return 'connected'
    return {'Lỗi kết nối':'error','Mất kết nối':'offline'}.get(s,'unknown')
@app.get('/api/devices')
async def devices():
    result=[]
    for d in rows('SELECT * FROM devices'):
        x=dict(d,status=available.get(d['id'],'Chưa kiểm tra'))
        try: lan(d['ip'])
        except ValueError:
            x.update(status='Lỗi kết nối',state='error',error='IP không thuộc mạng LAN riêng. Hãy sửa IP.',pair_left=0);result.append(x);continue
        r=remotes.get(d['id'])
        x['state']=trang_thai(d,r); x['error']=loi_cuoi.get(d['id'],''); x['pair_left']=max(0,int(pair_han.get(d['id'],0)-time.time())) if d['id'] in pending else 0
        if r: x.update(on=r.is_on,current_app=r.current_app,volume=r.volume_info)
        result.append(x)
    return result
@app.post('/api/devices')
async def add(d:Device):
    try: ip=lan(d.ip)
    except ValueError as e: raise HTTPException(400,str(e))
    if d.mode not in ('remote','cast','tcl'): raise HTTPException(400,'Giao thức không hợp lệ')
    old=rows('SELECT * FROM devices WHERE ip=?',(ip,))
    if old:
        if old[0]['mode']==d.mode: raise HTTPException(409,'IP đã tồn tại')
        i=old[0]['id']
        async with lock(i):
            close(i); p=pending.pop(i,None)
            if p: p.disconnect()
            DB.execute('UPDATE devices SET mode=?,port=? WHERE id=?',(d.mode,d.port,i)); DB.commit()
    else:
        with DB:
            DB.execute('UPDATE device_seq SET last_id=last_id+1 WHERE singleton=1')
            i=DB.execute('SELECT last_id FROM device_seq WHERE singleton=1').fetchone()[0]
            DB.execute('INSERT INTO devices(id,name,ip,mode,port) VALUES(?,?,?,?,?)',(i,d.name,ip,d.mode,d.port))
    return {'ok':True}
def lock(i): return locks.setdefault(i,asyncio.Lock())
def close(i):
    r=remotes.pop(i,None)
    if r: r.disconnect()
    available.pop(i,None)
@app.delete('/api/devices/{i}')
async def delete(i:int):
    async with lock(i):
        close(i); p=pending.pop(i,None)
        if p: p.disconnect()
        DB.execute('DELETE FROM devices WHERE id=?',(i,)); DB.commit()
    return {'ok':True}
async def new_remote(d):
    from androidtvremote2 import AndroidTVRemote
    folder=DATA/'certs'/d['ip']; folder.mkdir(parents=True,exist_ok=True)
    r=AndroidTVRemote('hachihi.vn Smart Remote',str(folder/'cert.pem'),str(folder/'key.pem'),d['ip'],enable_voice=True)
    await r.async_generate_cert_if_missing(); return r
dang_ket_noi=set()
async def connect(d):
    lan(d['ip'])  # cả các lịch cũ chỉ được kết nối tới IP LAN
    i=d['id']
    if d['mode']!='remote': raise RuntimeError('Thiết bị này không dùng Remote v2')
    if i in remotes and available.get(i)=='Mất kết nối': close(i)
    if i not in remotes:
        dang_ket_noi.add(i); available[i]='Đang kết nối'
        try:
            r=await new_remote(d)
            try: await asyncio.wait_for(r.async_connect(),8)
            except BaseException: r.disconnect(); raise
            remotes[i]=r; available[i]='Đã kết nối Remote v2'; loi_cuoi.pop(i,None)
            def changed(ok): available[i]='Đã kết nối Remote v2' if ok else 'Mất kết nối'
            r.add_is_available_updated_callback(changed)
            r.keep_reconnecting()
            await asyncio.sleep(1)  # vừa nối xong: chờ Box sẵn sàng rồi mới nhận lệnh
        except BaseException as e:
            if i not in remotes: available[i]='Lỗi kết nối'; loi_cuoi[i]=f'{type(e).__name__}: {e}'
            raise
        finally: dang_ket_noi.discard(i)
    available[i]='Đã kết nối Remote v2'; return remotes[i]
class Sua(BaseModel):
    name:str|None=Field(default=None,min_length=1,max_length=80); ip:str|None=None; mode:str|None=None; port:int|None=Field(default=None,ge=1,le=65535)
@app.patch('/api/devices/{i}')
async def sua(i:int,p:Sua):
    async with lock(i):
        d=device(i,require_lan=False)  # vẫn cho sửa IP của thiết bị cũ
        try: ip=lan(p.ip or d['ip'])
        except ValueError as e: raise HTTPException(400,str(e))
        mode=p.mode or d['mode']; port=p.port or d['port']
        if mode not in ('remote','cast','tcl'): raise HTTPException(400,'Giao thức không hợp lệ')
        if rows('SELECT id FROM devices WHERE ip=? AND id<>?',(ip,i)): raise HTTPException(409,'Đã có thiết bị khác dùng IP này')
        if (ip,mode,port)!=(d['ip'],d['mode'],d['port']): close(i); available.pop(i,None)
        DB.execute('UPDATE devices SET name=?,ip=?,mode=?,port=? WHERE id=?',(p.name or d['name'],ip,mode,port,i)); DB.commit()
    return {'ok':True}
@app.post('/api/devices/{i}/pair')
async def pair(i:int):
    async with lock(i):
        d=device(i)
        if d['mode']!='remote': raise HTTPException(400,'Thiết bị này chỉ hỗ trợ phát file')
        close(i); huy_ghep(i)
        r=None
        try:
            r=await new_remote(d); await asyncio.wait_for(r.async_start_pairing(),12); pending[i]=r; pair_han[i]=time.time()+30; loi_cuoi.pop(i,None)
            asyncio.create_task(het_han(i,r))
            return {'message':'Nhập mã hiện trên TV trong 30 giây','ttl':30}
        except Exception as e:
            if r: r.disconnect()
            raise HTTPException(400,f'{type(e).__name__}: {e}')
async def het_han(i,r):
    await asyncio.sleep(30)
    if pending.get(i) is r:
        huy_ghep(i); available.pop(i,None)
        loi_cuoi[i]='Hết 30 giây chờ nhập mã nên đã tự hủy ghép nối. Bấm Ghép nối để lấy mã mới.'
@app.post('/api/devices/{i}/pair/cancel')
async def pair_cancel(i:int):
    device(i); huy_ghep(i); available.pop(i,None); return {'ok':True}
@app.post('/api/devices/{i}/finish')
async def finish(i:int,p:Pin):
    async with lock(i):
        d=device(i); r=pending.get(i)
        if not r: raise HTTPException(400,'Phiên ghép nối đã hết hạn (30 giây). Bấm Ghép nối để lấy mã mới.')
        if not re.fullmatch('[0-9A-Fa-f]{6}',p.code): raise HTTPException(400,'Mã gồm 6 ký tự số hoặc chữ A–F')
        try:
            await asyncio.wait_for(r.async_finish_pairing(p.code.upper()),12); pending.pop(i,None); pair_han.pop(i,None); r.disconnect(); await connect(d)
            return {'message':'Đã ghép nối và kết nối'}
        except Exception as e: raise HTTPException(400,f'{type(e).__name__}: {e}')
@app.post('/api/devices/{i}/connect')
async def test(i:int,force:bool=False):
    d=device(i)
    if lock(i).locked() or i in dang_ket_noi: raise HTTPException(409,'Đang kết nối, vui lòng đợi vài giây')
    huy_ghep(i)
    async with lock(i):
        if not force and available.get(i,'').startswith('Đã kết nối') and (i in remotes or d['mode']=='tcl'): return {'message':'Đã kết nối sẵn','already':True}
        close(i)
        if d['mode']=='tcl':
            import drivers
            if await asyncio.to_thread(drivers.kiem_tra_cong,d['ip'],d['port']): available[i]='Đã kết nối TCL'; return {'message':'Cổng điều khiển TCL đang mở'}
            available[i]='Lỗi kết nối'; loi_cuoi[i]='Cổng '+str(d['port'])+' đang đóng'; raise HTTPException(400,'PORT_CLOSED: Không mở được cổng '+str(d['port']))
        try: await connect(d); return {'message':available[i]}
        except Exception as e: available[i]='Lỗi kết nối'; loi_cuoi[i]=f'{type(e).__name__}: {e}'; raise HTTPException(400,f'{type(e).__name__}: {e}')
# Khi server khởi động, thử toàn bộ thiết bị có driver điều khiển đã lưu đúng một lượt.
# Task được chia sẻ bởi HTTP/HTTPS và tất cả trình duyệt, kể cả khi đã hoàn thành.
startup_connect_task=None
async def connect_saved_once():
    ds=rows("SELECT * FROM devices WHERE mode IN ('remote','tcl') ORDER BY id")
    limit=asyncio.Semaphore(4)
    async def one(d):
        i=d['id']
        async with limit:
            # Không hủy phiên ghép nối hoặc chen vào thao tác kết nối thủ công.
            if i in pending or i in dang_ket_noi or lock(i).locked():
                return {'id':i,'name':d['name'],'state':'skipped','message':'Đang thao tác'}
            try:
                kq=await test(i)
                return {'id':i,'name':d['name'],'state':'connected','message':kq['message']}
            except HTTPException as e:
                if e.status_code in (404,409):
                    return {'id':i,'name':d['name'],'state':'skipped','message':str(e.detail)}
                return {'id':i,'name':d['name'],'state':'error','message':str(e.detail)}
            except Exception as e:
                # Một thiết bị lỗi không được làm hỏng lượt kết nối của các thiết bị khác.
                available[i]='Lỗi kết nối';loi_cuoi[i]=f'{type(e).__name__}: {e}'
                return {'id':i,'name':d['name'],'state':'error','message':loi_cuoi[i]}
    result=await asyncio.gather(*(one(d) for d in ds))
    return {'results':result,'attempted':sum(x['state']!='skipped' for x in result),
            'connected':sum(x['state']=='connected' for x in result)}

def ensure_startup_connections():
    global startup_connect_task
    if startup_connect_task is None:
        startup_connect_task=asyncio.create_task(connect_saved_once())
    return startup_connect_task

@app.on_event('startup')
async def startup_connections():
    # Không chặn khởi động web/QR khi Box chậm hoặc tắt.
    ensure_startup_connections()

@app.on_event('shutdown')
async def stop_startup_connections():
    if startup_connect_task is not None and not startup_connect_task.done():
        startup_connect_task.cancel()
        await asyncio.gather(startup_connect_task,return_exceptions=True)

@app.post('/api/startup/connect')
async def startup_connection_result():
    # Tải lại trang hoặc nhiều điện thoại cùng mở: dùng lại kết quả, không thử lại Box lỗi.
    return await asyncio.shield(ensure_startup_connections())

@app.post('/api/command')
async def command(c:Command):
    if c.key not in KEYS: raise HTTPException(400,'Phím không hợp lệ')
    ids=list(dict.fromkeys(c.ids))
    if c.key=='POWER' and len(ids)>1: raise HTTPException(400,'Không gửi nguồn hàng loạt')
    async def one(i):
        huy_ghep(i)
        async with lock(i):
            d=device(i)
            if d['mode']=='tcl':  # TCL Legacy: không tự gửi lại lệnh nguồn vì đó là phím đảo trạng thái
                import drivers
                try:
                    if c.key not in drivers.KEYMAP: raise ValueError('UNSUPPORTED_ACTION: TV TCL không có phím này')
                    await asyncio.to_thread(drivers.gui_phim,d['ip'],d['port'],drivers.KEYMAP[c.key],c.key!='POWER')
                    available[i]='Đã kết nối TCL'; result='COMMAND_UNCONFIRMED: Đã gửi, TV không báo xác nhận'; ok=True
                except Exception as e: available[i]='Lỗi kết nối'; result=str(e); ok=False
                DB.execute('INSERT INTO logs(device,action,result) VALUES(?,?,?)',(d['name'],c.key,result)); DB.commit()
                return {'name':d['name'],'ok':ok,'result':result}
            import drivers
            if c.key in drivers.TCL_ONLY: return {'name':d['name'],'ok':False,'result':'UNSUPPORTED_ACTION: Phím này chỉ dành cho TV TCL'}
            lan_thu=3 if c.key=='POWER' else 2
            for n in range(lan_thu):
                try:
                    # Trước lệnh nguồn, bỏ kết nối cũ vì Box ngủ có thể làm nó "chết ngầm"
                    if n or c.key=='POWER': close(i)
                    r=await connect(d)
                    r.send_key_command(KEYS[c.key])
                    result='Đã gửi (chưa xác nhận trên màn hình)'; ok=True; break
                except Exception as e:
                    close(i); available[i]='Lỗi kết nối'; result=f'{type(e).__name__}: {e}'; ok=False
                    if type(e).__name__=='InvalidAuth' or n==lan_thu-1: break
                    await asyncio.sleep(2)
            DB.execute('INSERT INTO logs(device,action,result) VALUES(?,?,?)',(d['name'],c.key,result)); DB.commit()
            return {'name':d['name'],'ok':ok,'result':result}
    for i in ids: device(i)
    if c.sequential:
        result=[]
        for i in ids: result.append(await one(i)); await asyncio.sleep(.2)
        return result
    return await asyncio.gather(*(one(i) for i in ids))
@app.get('/api/logs')
async def logs(): return rows('SELECT * FROM logs ORDER BY id DESC LIMIT 100')
scan_task=None
scan_signature=None
@app.get('/api/discover')
async def discover(extra:bool=False):
    # Quét rộng chỉ qua thao tác rõ ràng; tự thêm/đổi IP vẫn chỉ quét LAN.
    global scan_task,scan_signature
    import discovery as scanner
    import copy
    ranges=()
    if extra:
        configured,errors=scanner.phan_tich_dai(scanner.doc_cau_hinh()['ranges'])
        if errors: raise HTTPException(400,'; '.join(errors))
        if not configured: raise HTTPException(400,'Chưa chọn dải IP bổ sung')
        ranges=tuple(configured)
    signature=(extra,ranges)
    while scan_task is not None and not scan_task.done() and scan_signature!=signature:
        # Không chạy hai lượt song song. Yêu cầu khác chế độ chờ lượt hiện tại.
        try: await asyncio.shield(scan_task)
        except ValueError: pass
    if scan_task is None or scan_task.done():
        scan_signature=signature
        scan_task=asyncio.create_task(scanner.discover(ranges))
    try: result=copy.deepcopy(await asyncio.shield(scan_task))
    except ValueError as e: raise HTTPException(400,str(e))
    co={d['ip']:d['mode'] for d in rows('SELECT ip,mode FROM devices')}
    for d in result['devices']:
        m=co.get(d['ip']); d['added']=m is not None and (m==d['mode'] or (m=='remote' and d['mode']=='cast'))
    result['report_others']=result['others']  # báo cáo giữ cả thiết bị đã lưu nhưng chưa có tín hiệu TV
    result['others']=[o for o in result['others'] if o['ip'] not in co]
    return result
class DaiQuet(BaseModel): auto:bool=False; ranges:list[str]=Field(default_factory=list,max_length=8)
@app.get('/api/scan/settings')
def cau_hinh_quet():
    import discovery
    return discovery.scan_settings()
@app.post('/api/scan/settings')
def luu_cau_hinh_quet(p:DaiQuet):
    import discovery
    ok,loi=discovery.phan_tich_dai(p.ranges)
    if loi: raise HTTPException(400,'; '.join(loi))
    try:
        nets,own=discovery.networks()
        discovery.lap_ke_hoach(nets,own,ok)
    except ValueError as e: raise HTTPException(400,str(e))
    c={'auto':False,'ranges':[str(n) for n in ok]}
    discovery.ghi_cau_hinh(c)
    return discovery.scan_settings()
@app.get('/api/check')
async def check(ip:str):
    # Kiểm tra một địa chỉ xem điều khiển / phát file được không
    from discovery import check as kiem_tra
    try: ip=lan(ip)
    except ValueError: raise HTTPException(400,'Chỉ hỗ trợ IPv4 LAN riêng')
    d=await kiem_tra(ip)
    return {'device':d if d and d.get('mode') else None}
@app.post('/api/auto')
async def auto():
    # Chưa có Box nào: tự dò, nếu chỉ thấy đúng một Box thì tự thêm
    if rows('SELECT id FROM devices'): return {'added':False}
    found=[d for d in (await discover())['devices'] if d['mode']=='remote']
    if len(found)!=1: return {'added':False,'count':len(found)}
    await add(Device(name=found[0]['name'][:80],ip=found[0]['ip']))
    return {'added':True}
@app.post('/api/devices/{i}/relocate')
async def relocate(i:int):
    # Box đổi IP: thử chứng chỉ đã ghép nối trên các IP mới tìm thấy
    d=device(i); src=DATA/'certs'/d['ip']
    if d['mode']!='remote' or not (src/'cert.pem').exists(): raise HTTPException(400,'Box chưa ghép nối')
    for c in (await discover())['devices']:
        if c['mode']!='remote' or c['added']: continue
        shutil.copytree(src,DATA/'certs'/c['ip'],dirs_exist_ok=True)
        async with lock(i):
            close(i)
            try: await connect(dict(d,ip=c['ip']))
            except Exception: close(i); continue
            DB.execute('UPDATE devices SET ip=? WHERE id=?',(c['ip'],i)); DB.commit()
            return {'message':'Box đã đổi IP sang '+c['ip']}
    raise HTTPException(404,'Không tìm lại được Box')
from fastapi import Request
@app.post('/api/devices/{i}/voice')
async def voice(i:int,request:Request):
    d=device(i); r=remotes.get(i)
    if not r: raise HTTPException(409,'Box chưa kết nối (cần chế độ Remote v2)')
    if not r.is_voice_enabled: raise HTTPException(400,'Box không hỗ trợ giọng nói qua mạng')
    pcm=await request.body()
    if not 3200<=len(pcm)<=160000: raise HTTPException(400,'Đoạn nói quá ngắn hoặc quá dài')
    size=20480  # một số TV bỏ qua gói nhỏ
    pcm+=bytes(-len(pcm)%size+size)  # đệm thêm khoảng lặng
    try:
        async with await r.start_voice() as s:
            for k in range(0,len(pcm),size):
                s.send_chunk(pcm[k:k+size]); await asyncio.sleep(.6)
            await asyncio.sleep(2)
    except asyncio.TimeoutError: raise HTTPException(504,'Box không mở trợ lý giọng nói')
    DB.execute('INSERT INTO logs(device,action,result) VALUES(?,?,?)',(d['name'],'VOICE','Đã gửi')); DB.commit()
    return {'ok':True}
class Text(BaseModel): ids:list[int]=Field(min_length=1,max_length=20); text:str=Field(min_length=1,max_length=200)
@app.post('/api/text')
async def send_text(t:Text):
    async def one(i):
        async with lock(i):
            d=device(i)
            try:
                if d['mode']!='remote': raise RuntimeError('Chỉ hỗ trợ Remote v2')
                r=await connect(d); r.send_text(t.text); ok,result=True,'Đã gửi'
            except Exception as e: ok,result=False,f'{type(e).__name__}: {e}'
            return {'name':d['name'],'ok':ok,'result':result}  # không ghi nội dung vào nhật ký (có thể là mật khẩu)
    return await asyncio.gather(*(one(i) for i in dict.fromkeys(t.ids)))
import tinhnang
hen_gio=tinhnang.register(app,DB,rows,lock,connect,KEYS,relocate,remotes,available,close,loi_cuoi,lan)
import phat
phat.register(app,globals())
import them
them.register(app,globals())
import capnhat
capnhat.register(app)
import drivers
drivers.register(app,globals()); drivers.register2(app,globals())
import nhandang
nhandang.register(app,globals())
import hethong
hethong.register(app,globals())
if __name__=='__main__':
    import threading, uvicorn
    if sys.stdout is None:  # EXE không có cửa sổ CMD: ghi ra file
        sys.stdout=sys.stderr=open(DATA/'app.log','w',encoding='utf8')
    url='http://127.0.0.1:8765/'
    test=socket.socket()
    running=test.connect_ex(('127.0.0.1',8765))==0; test.close()
    if running: webbrowser.open(url); sys.exit()  # đã chạy rồi thì chỉ mở trang
    if '--an' not in sys.argv: threading.Timer(1.5,webbrowser.open,(url,)).start()
    uvicorn.run(app,host='0.0.0.0' if FROZEN or '--lan' in sys.argv else '127.0.0.1',port=8765,proxy_headers=False)
