# Kênh yêu thích, kịch bản một chạm, khoá trẻ em
import asyncio, datetime as dt, hashlib, json, secrets, time
from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

class Kenh(BaseModel): name:str=Field(min_length=1,max_length=30); num:str=Field(pattern=r'^\d{1,4}$')
class Canh(BaseModel): name:str=Field(min_length=1,max_length=30); app:str=Field(default='',max_length=280); vol:int=Field(default=0,ge=-20,le=20); sleep:int=Field(default=0,ge=0,le=600)
class Luu(BaseModel): kenh:list[Kenh]|None=Field(default=None,max_length=40); canh:list[Canh]|None=Field(default=None,max_length=20)
class Khoa(BaseModel):
    pin:str=Field(pattern=r'^\d{4,8}$'); on:bool=True; start:str=Field(default='06:00',pattern=r'^([01]\d|2[0-3]):[0-5]\d$'); end:str=Field(default='21:00',pattern=r'^([01]\d|2[0-3]):[0-5]\d$'); more:int=Field(default=0,ge=0,le=240)

CHAN=('/api/action','/api/command','/api/text','/api/cast','/api/queue','/api/sleep')

def register(app,g):
    tep=g['DATA']/'them.json'
    try: kho=json.loads(tep.read_text(encoding='utf8'))
    except Exception: kho={}
    sai={'n':0,'den':0}; viec=set()
    def ghi(): tep.write_text(json.dumps(kho,ensure_ascii=False),encoding='utf8')
    def dang_khoa():
        k=kho.get('khoa')
        if not k or not k['on'] or time.time()<k.get('den',0): return False
        h=dt.datetime.now().strftime('%H:%M'); a,b=k['start'],k['end']
        duoc=a<=h<b if a<=b else (h>=a or h<b)
        return not duoc
    def xem():
        k=kho.get('khoa') or {}
        return {'kenh':kho.get('kenh',[]),'canh':kho.get('canh',[]),'khoa':{'on':k.get('on',False),'start':k.get('start','06:00'),'end':k.get('end','21:00'),'locked':dang_khoa()}}

    @app.middleware('http')
    async def khoa_tre_em(req:Request,call_next):
        p=req.url.path
        if req.method=='POST' and (p.startswith(CHAN) or p.endswith('/voice')) and dang_khoa():
            return JSONResponse({'detail':'Đang khoá trẻ em, ngoài giờ được xem'},423)
        return await call_next(req)

    async def canh_gio():  # ngoài giờ mà Box đang bật thì tắt
        while True:
            if dang_khoa():
                for r in list(g['remotes'].values()):
                    try:
                        if r.is_on: r.send_key_command('POWER')
                    except Exception as e: print('Khoá trẻ em:',e)
            await asyncio.sleep(30)
    async def chay_lich(s,dau):
        DB,_=app.state.db
        def ghi_kq(t):
            DB.execute('UPDATE schedules SET result=?,last=? WHERE id=?',(t,dau,s['id'])); DB.commit()
        ghi_kq('⏳ Đang chạy')
        try:
            loi=''
            for n,a in enumerate(s['action'].split('\n')):
                if n: await asyncio.sleep(5)
                targets=json.loads(s['targets']) if s.get('targets') else None
                kq=await app.state.perform(a,s['device'],ids=targets)
                loi=next((x['result'] for x in kq if not x['ok']),'' if kq else 'Không có Box')
                if loi: break
            ghi_kq(('✗ '+loi[:80] if loi else '✓ Đã chạy')+dt.datetime.now().strftime(' lúc %d/%m %H:%M:%S'))
        except Exception as e: ghi_kq(f'✗ {e}'[:100])

    async def hen_gio():
        while True:
            try:
                now=dt.datetime.now(); ngay=now.strftime('%Y-%m-%d')
                for s in app.state.db[1]('SELECT * FROM schedules'):
                    gio=(s['time']+':00')[:8]; dau=ngay+' '+gio
                    if s['date']!=ngay if s['date'] else str(now.weekday()) not in s['days']: continue
                    tre=(now-dt.datetime.fromisoformat(dau)).total_seconds()
                    if 0<=tre<60 and s['last']!=dau:
                        t=asyncio.create_task(chay_lich(s,dau)); viec.add(t); t.add_done_callback(viec.discard)
            except Exception as e: print('Lỗi đặt lịch:',e)
            await asyncio.sleep(1)

    @app.on_event('startup')
    async def bat():
        viec.update((asyncio.create_task(canh_gio()),asyncio.create_task(hen_gio())))

    @app.get('/api/extra')
    def lay(): return xem()
    @app.post('/api/extra')
    def luu(p:Luu):
        if dang_khoa(): return JSONResponse({'detail':'Đang khoá trẻ em'},423)
        for ten in ('kenh','canh'):
            v=getattr(p,ten)
            if v is not None: kho[ten]=[x.model_dump() for x in v]
        ghi(); return xem()
    @app.post('/api/lock')
    def khoa(p:Khoa):
        if time.time()<sai['den']: return JSONResponse({'detail':'Sai nhiều lần, chờ 1 phút'},429)
        k=kho.get('khoa'); muoi=k['salt'] if k else secrets.token_hex(16)
        ma=hashlib.pbkdf2_hmac('sha256',p.pin.encode(),bytes.fromhex(muoi),200000).hex()
        if k and not secrets.compare_digest(ma,k['pin']):
            sai['n']+=1
            if sai['n']>=5: sai.update(n=0,den=time.time()+60)
            return JSONResponse({'detail':'Sai mã PIN'},403)
        sai['n']=0
        kho['khoa']={'salt':muoi,'pin':ma,'on':p.on,'start':p.start,'end':p.end,'den':time.time()+p.more*60 if p.more else 0}
        ghi(); return xem()
