# Nút một chạm và lịch hẹn giờ
import asyncio, json, re, time
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import HTTPException
from pydantic import BaseModel, Field

class Sleep(BaseModel): minutes:int=Field(ge=0,le=720); ids:list[int]=Field(min_length=1,max_length=20)
class Action(BaseModel): action:str=Field(max_length=300); device:int=0; ids:list[int]|None=Field(default=None,min_length=1,max_length=20)
class Shortcut(BaseModel): name:str=Field(min_length=1,max_length=30); app:str=Field(min_length=1,max_length=250)
class Schedule(BaseModel): time:str=Field(pattern=r'^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$'); days:str=Field(default='',pattern=r'^[0-6]{0,7}$'); date:str=Field(default='',pattern=r'^(\d{4}-\d\d-\d\d)?$'); action:str=Field(max_length=1500); device:int=0; ids:list[int]|None=Field(default=None,min_length=1,max_length=20)

def register(app,DB,rows,lock,connect,KEYS,relocate,remotes,available,close,loi_cuoi,lan):
    DB.executescript('CREATE TABLE IF NOT EXISTS shortcuts(id INTEGER PRIMARY KEY,name TEXT,app TEXT); CREATE TABLE IF NOT EXISTS schedules(id INTEGER PRIMARY KEY,time TEXT,days TEXT,action TEXT,device INTEGER,last TEXT);')
    if not rows('SELECT id FROM shortcuts'):
        DB.executemany('INSERT INTO shortcuts(name,app) VALUES(?,?)',[('YouTube','https://www.youtube.com'),('Netflix','https://www.netflix.com/title')]); DB.commit()

    def valid(a):
        if a in ('on','off') or (a.startswith('app:') and len(a)>4) or (a.startswith('key:') and a[4:] in KEYS and a!='key:POWER'): return a
        raise HTTPException(400,'Thao tác không hợp lệ')

    def muc_tieu(ids=None,device=0,*,chi_remote=False):
        # Không chuyển một lựa chọn rỗng hoặc ID sai thành "tất cả thiết bị".
        if ids is None: ids=[device] if device>0 else []
        ids=list(dict.fromkeys(ids))
        if not ids or any(i<=0 for i in ids):
            raise HTTPException(400,'Hãy chọn thiết bị nhận lệnh')
        ds={d['id']:d for d in rows("SELECT * FROM devices")}
        for i in ids:
            if i not in ds: raise HTTPException(400,f'Thiết bị #{i} không còn tồn tại')
            try: lan(ds[i]['ip'])
            except ValueError as e: raise HTTPException(400,str(e))
            if ds[i]['mode'] not in (('remote',) if chi_remote else ('remote','tcl')):
                raise HTTPException(400,f"{ds[i]['name']}: không hỗ trợ thao tác này")
        return ids

    async def perform(action,device=0,ids=None):
        # device=0 chỉ giữ tương thích với lịch cũ đã lưu, không dùng làm mặc định tại API mới.
        async def one(d):
            async with lock(d['id']):
                try:
                    lan(d['ip'])
                    if d['mode']=='tcl':
                        import drivers
                        if action.startswith('key:') and action[4:] in drivers.KEYMAP: await asyncio.to_thread(drivers.gui_phim,d['ip'],d['port'],drivers.KEYMAP[action[4:]],True)
                        else: raise RuntimeError('UNSUPPORTED_ACTION: TV TCL chưa hỗ trợ hẹn giờ bật/tắt hay mở ứng dụng (phím nguồn là kiểu đảo trạng thái)')
                        DB.execute('INSERT INTO logs(device,action,result) VALUES(?,?,?)',(d['name'],action,'Đã gửi'));DB.commit(); return {'name':d['name'],'ok':True,'result':'Đã gửi'}
                    r=await connect(d)
                    if action in ('on','off'):
                        # Phím nguồn là kiểu đảo trạng thái nên chỉ gửi khi cần
                        for _ in range(20):  # vừa nối xong thì chờ Box báo trạng thái
                            if r.is_on is not None: break
                            await asyncio.sleep(.1)
                        if r.is_on is None: raise RuntimeError('Chưa đọc được trạng thái nguồn')
                        if r.is_on!=(action=='on'): r.send_key_command('POWER')
                    elif action.startswith('app:'): r.send_launch_app_command(action[4:])
                    else: r.send_key_command(KEYS[action[4:]])
                    ok,text=True,'Đã gửi'
                except Exception as e: ok,text=False,f'{type(e).__name__}: {e}'
                DB.execute('INSERT INTO logs(device,action,result) VALUES(?,?,?)',(d['name'],action,text)); DB.commit()
                return {'name':d['name'],'ok':ok,'result':text}
        ds=[d for d in rows("SELECT * FROM devices WHERE mode IN ('remote','tcl')") if (d['id'] in ids if ids is not None else (not device or d['id']==device))]
        return await asyncio.gather(*(one(d) for d in ds))

    for cot in ('date','result','targets'):
        if cot not in [c['name'] for c in rows('PRAGMA table_info(schedules)')]: DB.execute(f"ALTER TABLE schedules ADD COLUMN {cot} TEXT DEFAULT ''")
    DB.commit(); app.state.perform=perform; app.state.db=(DB,rows)
    @app.post('/api/action')
    async def action(a:Action):
        key=valid(a.action)
        ids=muc_tieu(a.ids,a.device,chi_remote=key in ('on','off') or key.startswith('app:'))
        return await perform(key,ids=ids)
    @app.get('/api/shortcuts')
    async def shortcuts(): return rows('SELECT * FROM shortcuts')
    @app.post('/api/shortcuts')
    async def add_shortcut(s:Shortcut):
        DB.execute('INSERT INTO shortcuts(name,app) VALUES(?,?)',(s.name,s.app)); DB.commit(); return {'ok':True}
    @app.delete('/api/shortcuts/{i}')
    async def del_shortcut(i:int):
        DB.execute('DELETE FROM shortcuts WHERE id=?',(i,)); DB.commit(); return {'ok':True}
    @app.get('/api/schedules')
    async def schedules():
        result=[]
        for s in rows('SELECT * FROM schedules ORDER BY time'):
            d=dict(s); d['ids']=json.loads(d['targets']) if d.get('targets') else ([d['device']] if d['device'] else None)
            result.append(d)
        return result
    @app.post('/api/schedules')
    async def add_schedule(s:Schedule):
        if not (s.days or s.date): raise HTTPException(400,'Chọn ngày hoặc thứ')
        actions=[valid(a) for a in s.action.split('\n')]
        ids=muc_tieu(s.ids,s.device,chi_remote=any(a in ('on','off') or a.startswith('app:') for a in actions))
        DB.execute('INSERT INTO schedules(time,days,date,action,device,targets) VALUES(?,?,?,?,?,?)',(s.time,s.days,s.date,'\n'.join(actions),ids[0] if len(ids)==1 else 0,json.dumps(ids))); DB.commit(); return {'ok':True}
    @app.delete('/api/schedules/{i}')
    async def del_schedule(i:int):
        DB.execute('DELETE FROM schedules WHERE id=?',(i,)); DB.commit(); return {'ok':True}
    # Mỗi TV/Box có đồng hồ riêng; thay đổi hoặc huỷ chỉ ảnh hưởng ID được chọn.
    hen={}
    @app.get('/api/sleep')
    async def con_lai(ids:str=''):
        try: wanted=set(map(int,ids.split(','))) if ids else set(hen)
        except ValueError: raise HTTPException(400,'Danh sách ID không hợp lệ')
        timers=[{'id':i,'seconds':max(0,int(h['luc']-time.time()))} for i,h in hen.items() if i in wanted]
        return {'seconds':max((h['seconds'] for h in timers),default=0),'timers':timers}
    @app.post('/api/sleep')
    async def hen_tat(s:Sleep):
        ids=muc_tieu(s.ids,chi_remote=True)
        async def cho(i,minutes):
            task=asyncio.current_task()
            try:
                await asyncio.sleep(minutes*60)
                await perform('off',ids=[i])
            finally:
                if hen.get(i,{}).get('task') is task: hen.pop(i,None)
        for i in ids:
            old=hen.pop(i,None)
            if old: old['task'].cancel()
            if s.minutes:
                task=asyncio.create_task(cho(i,s.minutes))
                hen[i]={'task':task,'luc':time.time()+s.minutes*60}
        return {'ok':True,'ids':ids}

    async def tick(now=None):
        now=now or datetime.now(); stamp=now.strftime('%Y-%m-%d %H:%M')
        # Thứ Hai = 0 ... Chủ nhật = 6
        for s in []:  # hẹn giờ chạy trong them.py
            if str(now.weekday()) in s['days'] and s['last']!=stamp:
                DB.execute('UPDATE schedules SET last=? WHERE id=?',(stamp,s['id'])); DB.commit()
                await perform(s['action'],s['device'])
    async def loop():
        while True:
            try: await tick()
            except Exception as e: print('Lỗi hẹn giờ:',e)
            await asyncio.sleep(15)

    # Không tự nối lại các thiết bị chưa từng nối được (người dùng tự chọn rồi bấm Kết nối).
    # Thiết bị đã nối nhưng rớt mạng chỉ được nối lại tối đa 60 giây, sau đó dừng và báo lỗi.
    async def giu_ket_noi():
        mat={}
        while True:
            for i in list(remotes):
                if available.get(i)=='Mất kết nối':
                    if time.time()-mat.setdefault(i,time.time())>60:
                        close(i); available[i]='Mất kết nối'; mat.pop(i,None)
                        loi_cuoi[i]='Mất kết nối hơn 60 giây nên đã dừng tự nối lại. Bấm Kết nối để thử lại.'
                else: mat.pop(i,None)
            await asyncio.sleep(5)

    old=app.router.lifespan_context
    @asynccontextmanager
    async def lifespan(a):
        async with old(a) as state:
            tasks=[asyncio.create_task(loop()),asyncio.create_task(giu_ket_noi())]
            try: yield state
            finally:
                for t in tasks: t.cancel()
                for h in list(hen.values()): h['task'].cancel()
    app.router.lifespan_context=lifespan
    return tick
