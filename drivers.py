# Driver TCL Legacy (TCP 4123, XML). Không dùng thư viện ngoài.
import asyncio, ipaddress, json, re, socket, sys, time, urllib.request
from fastapi import HTTPException
from pydantic import BaseModel, Field

CONG_TCL=4123
KEYMAP={'DPAD_UP':'UP','DPAD_DOWN':'DOWN','DPAD_LEFT':'LEFT','DPAD_RIGHT':'RIGHT','DPAD_CENTER':'OK','BACK':'BACK','HOME':'HOME','MENU':'MAINMENU',
 'VOLUME_UP':'VOL_UP','VOLUME_DOWN':'VOL_DOWN','VOLUME_MUTE':'MUTE','CHANNEL_UP':'CH_UP','CHANNEL_DOWN':'CH_DOWN','MEDIA_PLAY_PAUSE':'PLAYPAUSE',
 'MEDIA_REWIND':'REW','MEDIA_FAST_FORWARD':'FF','SOURCE':'SOURCE','POWER':'POWER','SETTINGS':'OPTION',**{'INFO': 'INFOWINDOW', 'TV': 'TV', 'GUIDE': 'GUIDE', 'YOUTUBE': 'YOUTUBE', 'ALLAPP': 'ALLAPP', 'APPSTORE': 'APPSTORE', 'SMARTTV': 'SMARTTV', 'RED': 'RED', 'GREEN': 'GREEN', 'YELLOW': 'YELLOW', 'BLUE': 'BLUE'},**{f'KEYCODE_{i}':str(i) for i in range(10)}}
TCL_ONLY=set(['INFO', 'TV', 'GUIDE', 'YOUTUBE', 'ALLAPP', 'APPSTORE', 'SMARTTV', 'RED', 'GREEN', 'YELLOW', 'BLUE'])  # phím không có trên Android TV
TAT_CA_PHIM=['RED', 'GREEN', 'YELLOW', 'BLUE', 'INPUT', 'TUNER', 'VOL_UP', 'CH_UP', 'MUTE', 'VOL_DOWN', 'CH_DOWN', 'LIST', 'SMARTTV', 'GUIDE', 'MAINMENU', 'UP', 'INFOWINDOW', 'LEFT', 'OK', 'RIGHT', 'BACK', 'DOWN', 'EXIT', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', 'FAVORITE', 'YOUTUBE', 'AT', 'APP', 'PICTURE', 'SOUND', 'MTS', 'CC', 'USB', 'OPTION', 'SLEEP', '3D', 'REW', 'PLAYPAUSE', 'FF', 'PREVIOUS', 'SUSPEND', 'NEXT', 'AIRCABLE', 'HOME', 'SEARCH', 'I', 'REC', 'TV', 'AMAZON', 'VUDU', 'MGO', 'ZOOM_DOWN', 'ZOOM_UP', 'SLEEP_DOWN', 'SLEEP_UP', 'MEDIA', 'SOURCE', 'TEXT', 'PLAY', 'PAUSE', 'FORMAT', 'SCALE', 'PRE_CH', 'FREEZE', 'EPG', 'SUBTITLE', 'DISPLAY', 'LANG', 'APPSTORE', 'ALLAPP', 'ECO', 'POWER']  # từ KEYS_TCL.md
DA_XAC_NHAN={'VOLUME_DOWN'}  # mới thử thật trên TCL MS6586; phím khác cần kiểm chứng theo từng model

def gui_phim(ip,port,ma,thu_lai=True):
    xml=f'<?xml version="1.0" encoding="utf-8"?><root><action name="setKey" eventAction="TR_KEY_{ma}" keyCode="TR_KEY_{ma}" /></root>'
    for n in range(2 if thu_lai else 1):
        try: s=socket.create_connection((ip,port),3)
        except OSError as e:
            if n or not thu_lai: raise ConnectionError(f'Không kết nối được TV ({e.__class__.__name__})')
            continue  # chưa gửi gì nên thử lại an toàn
        with s: s.sendall(xml.encode()); return

def kiem_tra_cong(ip,port):
    try:
        with socket.create_connection((ip,port),3): return True
    except OSError: return False

class May(BaseModel): ip:str; port:int=Field(default=CONG_TCL,ge=1,le=65535)

# Danh mục hãng và mẫu. driver=None nghĩa là chưa có driver (kế hoạch), không cho lưu.
DM=lambda loai,hang,mau,driver,cong,xac,ghi,tt:dict(loai=loai,hang=hang,mau=mau,driver=driver,cong=cong,xac_thuc=xac,ghi_chu=ghi,trang_thai=tt)
CATALOG=[
 DM('TV Box','FPT Play Box','Android TV (Remote v2)','remote',6466,'Mã PIN hiện trên TV','Cổng 6466 (điều khiển) và 6467 (ghép nối). Đã dùng ổn định trong app.','Stable'),
 DM('TV Box','Xiaomi','Mi Box / Mi TV Stick (Android TV)','remote',6466,'Mã PIN hiện trên TV','Cùng giao thức Android TV Remote v2, chưa kiểm thử riêng.','Experimental'),
 DM('Smart TV','Google / Android TV','Google TV, Android TV (Sony, Philips, TCL Android...)','remote',6466,'Mã PIN hiện trên TV','Dùng chung giao thức Remote v2. Hỗ trợ thật tùy từng model.','Beta'),
 DM('Smart TV','TCL','Legacy Smart TV (ví dụ MS6586)','tcl',4123,'Không cần','Chỉ gửi được phím, không mở được link. Mới xác nhận phím giảm âm lượng.','Experimental'),
 DM('Smart TV','TCL','TCL Android TV','remote',6466,'Mã PIN hiện trên TV','Thử cổng 6466. Nếu không mở, TV có thể thuộc dòng Legacy.','Beta'),
 DM('Smart TV','Samsung','Tizen (2016 trở lên)',None,8002,'Bấm cho phép trên TV','Chưa có driver. Cổng thường 8001/8002.','Planned'),
 DM('Smart TV','LG','webOS',None,3000,'Bấm cho phép trên TV','Chưa có driver. Cổng thường 3000/3001.','Planned'),
 DM('Smart TV','Roku','Roku TV / Roku ECP',None,8060,'Không cần','Chưa có driver. Giao thức HTTP đơn giản.','Planned'),
 DM('Smart TV','Sony','Bravia IP Control',None,80,'PSK hoặc PIN','Chưa có driver. Cần bật Remote Start / IP Control trên TV.','Planned'),
 DM('Media Player','Google','Chromecast (chỉ phát file)','cast',8009,'Không cần','Chỉ dùng để gửi video, ảnh, nhạc lên TV, không điều khiển phím.','Beta'),
 DM('Khác','Tùy chỉnh','Tự nhập giao thức và cổng','custom',6466,'Tùy giao thức','Chọn giao thức ở bên dưới. Chỉ hiện các giao thức app đã có driver.','Experimental'),
]
CAC_DRIVER={'remote':'Android TV Remote v2','tcl':'TCL Legacy (TCP 4123)','cast':'Google Cast (chỉ phát file)'}

def register(app,g):
    @app.get('/api/catalog')
    def catalog(): return {'items':CATALOG,'drivers':CAC_DRIVER}
    class Thu(BaseModel): ip:str; port:int=Field(ge=1,le=65535)
    @app.post('/api/devices/test')
    async def thu_ket_noi(p:Thu):  # chỉ kiểm tra cổng TCP, không gửi lệnh
        ip=g['lan'](str(ipaddress.IPv4Address(p.ip))) if re.fullmatch(r'[\d.]+',p.ip) else None
        if not ip: raise HTTPException(400,'IP không hợp lệ')
        t=time.time(); trang,ms=await asyncio.to_thread(tcp,ip,p.port)
        return {'open':trang=='MỞ','state':trang,'ms':ms}
    def lan(ip):
        try: a=ipaddress.IPv4Address(ip)
        except ValueError: raise HTTPException(400,'IP không hợp lệ')
        return g['lan'](str(a))
    @app.post('/api/tcl/probe')
    async def probe(p:May):
        ip=lan(p.ip); return {'open':await asyncio.to_thread(kiem_tra_cong,ip,p.port)}
    @app.post('/api/tcl/test')
    async def test(p:May):  # gửi thử giảm âm lượng một nấc để người dùng xác nhận bằng mắt
        ip=lan(p.ip)
        try: await asyncio.to_thread(gui_phim,ip,p.port,'VOL_DOWN',True)
        except ConnectionError as e: raise HTTPException(400,f'HOST_UNREACHABLE: {e}')
        return {'message':'Đã gửi lệnh giảm âm lượng (TV không báo xác nhận)'}
    @app.get('/api/tcl/keys')
    def keys(): return {'keys':sorted(KEYMAP),'confirmed':sorted(DA_XAC_NHAN)}

# ---- Kiểm thử, chẩn đoán và xuất log ----
CONG_DO=[4123,5978,6550,6553,9541,9999,10002,49152,56789,56790,6466,6467,8009,8008,8060,3000,3001,8001,8002,5555,80,443]
def ten_nguoi(a): return a

def tcp(ip,port):
    t=time.time()
    try:
        with socket.create_connection((ip,port),1.5): return 'MỞ',int((time.time()-t)*1000)
    except socket.timeout: return 'KHÔNG PHẢN HỒI (timeout)',None
    except OSError: return 'ĐÓNG',None

def ssdp(ip,st):
    m=f'M-SEARCH * HTTP/1.1\r\nHOST: {ip}:1900\r\nMAN: "ssdp:discover"\r\nMX: 1\r\nST: {st}\r\n\r\n'
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.settimeout(2.5); s.sendto(m.encode(),(ip,1900))
        try:
            while True:
                d,a=s.recvfrom(2000)
                if a[0]==ip:
                    mm=re.search(r'(?im)^location:\s*(\S+)',d.decode('latin1'))
                    if mm: return mm[1]
        except OSError: return ''

def http(url,ip,data=None,gioi=6000):
    if re.match(r'https?://([^/:]+)',url)[1]!=ip: raise ValueError('Địa chỉ không thuộc thiết bị')
    r=urllib.request.urlopen(urllib.request.Request(url,data=data,method='POST' if data is not None else 'GET'),timeout=4)
    return dict(r.headers),r.read(gioi).decode('utf8','replace'),r.status

def lay(x,tag):
    m=re.search(rf'<{tag}>(.*?)</{tag}>',x,re.S); return m[1].strip() if m else ''

def chan_doan(ip):
    kq={'ports':{},'upnp':{},'dial':{},'cast':{}}
    for p in CONG_DO: kq['ports'][p]=tcp(ip,p)
    kq['cast']=kq['ports'][8009][0]
    loc=ssdp(ip,'upnp:rootdevice')
    if loc:
        try:
            _,x,_=http(loc,ip); kq['upnp']={'location':loc,**{t:lay(x,t) for t in ('friendlyName','manufacturer','modelName','modelNumber','deviceType')}}
        except Exception as e: kq['upnp']={'location':loc,'loi':str(e)}
    else: kq['upnp']={'loi':'Không nhận được phản hồi SSDP'}
    dl=ssdp(ip,'urn:dial-multiscreen-org:service:dial:1')
    if dl:
        try:
            h,_,_=http(dl,ip); app=h.get('Application-URL') or h.get('Application-Url') or ''
            kq['dial']={'location':dl,'application_url':app}
            if app:
                try: _,x,c=http(app.rstrip('/')+'/YouTube',ip); kq['dial']['youtube']={'http':c,'state':lay(x,'state')}
                except Exception as e: kq['dial']['youtube']={'loi':str(e)}
        except Exception as e: kq['dial']={'location':dl,'loi':str(e)}
    else: kq['dial']={'loi':'TV không phản hồi DIAL'}
    return kq

def them_log(DB,ten,hd,kq):
    DB.execute('INSERT INTO logs(device,action,result) VALUES(?,?,?)',(ten,hd,str(kq)[:300])); DB.commit()

def register2(app,g):
    DB=g['DB']; rows=g['rows']
    DB.execute('CREATE TABLE IF NOT EXISTS tcl_keys(device INTEGER,key TEXT,result TEXT,ts TEXT,PRIMARY KEY(device,key))')
    DB.execute('CREATE TABLE IF NOT EXISTS tcl_diag(device INTEGER,ts TEXT,data TEXT)'); DB.commit()
    def may(i):
        d=g['device'](i)
        if d['mode']!='tcl': raise HTTPException(400,'Không phải TV TCL')
        return d
    class Gui(BaseModel): key:str=Field(pattern=r'^[A-Z0-9_]{1,24}$')
    class Danh(Gui): result:str=Field(pattern='^(ok|fail|unsure)$')
    class Dial(BaseModel): action:str=Field(pattern='^(status|launch)$')
    @app.get('/api/tcl/dev/{i}/keys')
    async def ds(i:int):
        may(i); r={x['key']:{'result':x['result'],'ts':x['ts']} for x in rows('SELECT * FROM tcl_keys WHERE device=?',(i,))}
        return {'keys':[{'key':k,'mapped':[n for n,v in KEYMAP.items() if v==k],'result':r.get(k,{}).get('result',''),'ts':r.get(k,{}).get('ts','')} for k in TAT_CA_PHIM]}
    @app.post('/api/tcl/dev/{i}/send')
    async def gui(i:int,p:Gui):
        d=may(i)
        if p.key not in TAT_CA_PHIM: raise HTTPException(400,'Phím không có trong danh sách')
        try: await asyncio.to_thread(gui_phim,d['ip'],d['port'],p.key,p.key!='POWER'); kq='COMMAND_UNCONFIRMED: đã gửi, TV không báo xác nhận'
        except Exception as e: kq=f'LỖI: {e}'
        them_log(DB,d['name'],'TEST TR_KEY_'+p.key,kq); return {'result':kq}
    @app.post('/api/tcl/dev/{i}/mark')
    async def danh(i:int,p:Danh):
        d=may(i); DB.execute('INSERT OR REPLACE INTO tcl_keys VALUES(?,?,?,?)',(i,p.key,p.result,time.strftime('%Y-%m-%d %H:%M:%S'))); DB.commit()
        them_log(DB,d['name'],'ĐÁNH DẤU TR_KEY_'+p.key,{'ok':'TV phản ứng đúng','fail':'TV không phản ứng','unsure':'Không chắc'}[p.result]); return {'ok':True}
    @app.post('/api/tcl/dev/{i}/diagnose')
    async def cd(i:int):
        d=may(i); kq=await asyncio.to_thread(chan_doan,d['ip'])
        DB.execute('INSERT INTO tcl_diag VALUES(?,?,?)',(i,time.strftime('%Y-%m-%d %H:%M:%S'),json.dumps(kq,ensure_ascii=False))); DB.commit()
        them_log(DB,d['name'],'CHẨN ĐOÁN',f"cổng mở: {[p for p,v in kq['ports'].items() if v[0]=='MỞ']}; DIAL: {'có' if kq['dial'].get('application_url') else 'không'}"); return kq
    @app.post('/api/tcl/dev/{i}/dial')
    async def dial(i:int,p:Dial):
        d=may(i); kq=await asyncio.to_thread(chan_doan,d['ip']); app_url=kq['dial'].get('application_url')
        if not app_url: them_log(DB,d['name'],'DIAL '+p.action,'TV không hỗ trợ DIAL'); raise HTTPException(400,'UNSUPPORTED_ACTION: TV không phản hồi DIAL')
        try:
            if p.action=='launch': _,_,c=await asyncio.to_thread(http,app_url.rstrip('/')+'/YouTube',d['ip'],b''); kq2=f'HTTP {c} (mở YouTube)'
            else: kq2=json.dumps(kq['dial'].get('youtube'),ensure_ascii=False)
        except Exception as e: kq2=f'LỖI: {e}'
        them_log(DB,d['name'],'DIAL '+p.action,kq2); return {'result':kq2}
    @app.get('/api/tcl/dev/{i}/report')
    async def bao_cao(i:int,fmt:str="txt"):
        from fastapi.responses import Response
        d=may(i); import hethong
        keys=rows('SELECT key,result,ts FROM tcl_keys WHERE device=? ORDER BY key',(i,))
        dg=rows('SELECT ts,data FROM tcl_diag WHERE device=? ORDER BY ts DESC LIMIT 1',(i,))
        log=rows('SELECT * FROM logs WHERE device=? ORDER BY rowid DESC LIMIT 300',(d['name'],))
        data={'app':hethong.PHIEN_BAN,'os':sys.platform,'time':time.strftime('%Y-%m-%d %H:%M:%S'),'device':{'name':d['name'],'ip':d['ip'],'port':d['port'],'mode':d['mode']},
              'diagnose':json.loads(dg[0]['data']) if dg else None,'keys':[dict(k) for k in keys],'log':[dict(x) for x in log]}
        if fmt=='json': return Response(json.dumps(data,ensure_ascii=False,indent=1,default=str),media_type='application/json',headers={'Content-Disposition':'attachment; filename=tcl-log.json'})
        N={'ok':'OK','fail':'KHÔNG CHẠY','unsure':'KHÔNG CHẮC'}
        t=[f"BÁO CÁO KIỂM THỬ TV TCL - remoteTV {data['app']} - {data['time']}",f"Thiết bị: {d['name']} {d['ip']}:{d['port']}",'','== KẾT QUẢ TỪNG PHÍM ==']+[f"TR_KEY_{k['key']}: {N[k['result']]} ({k['ts']})" for k in keys]
        t+=['','== CHẨN ĐOÁN ==',json.dumps(data['diagnose'],ensure_ascii=False,indent=1) if dg else '(chưa chạy)','','== NHẬT KÝ THAO TÁC (mới nhất trước) ==']+[' | '.join(str(v) for v in dict(x).values()) for x in log]
        return Response('\n'.join(t),media_type='text/plain; charset=utf-8',headers={'Content-Disposition':'attachment; filename=tcl-log.txt'})
