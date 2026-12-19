# Phát video, âm thanh, hình ảnh từ máy tính/điện thoại lên Box qua Google Cast (bản thử)
import asyncio, re, secrets, socket, time
from pathlib import Path
from fastapi import Request, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

LOAI={'.mp4':'video/mp4','.m4v':'video/mp4','.webm':'video/webm','.mkv':'video/x-matroska',
      '.mp3':'audio/mpeg','.m4a':'audio/mp4','.aac':'audio/aac','.wav':'audio/wav','.flac':'audio/flac',
      '.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.gif':'image/gif','.webp':'image/webp','.vtt':'text/vtt','.m3u8':'application/x-mpegurl'}
TOI_DA=4*1024**3
class Phat(BaseModel): ids:list[int]=Field(min_length=1,max_length=20); file:str=Field(max_length=80); action:str=''; url:str=Field(default='',max_length=2000); sub:str=Field(default='',max_length=80)

def register(app,g):
    kho=g['DATA']/'media'; kho.mkdir(exist_ok=True)
    cast={}  # id thiết bị -> (ip, kết nối Cast)
    hang=[]  # hàng đợi: {id, file, name, error}
    tt={'now':None,'ids':[],'repeat':False,'gen':0,'msg':'','sec':10}
    task=set()
    for cu in kho.iterdir():  # hàng đợi nằm trong bộ nhớ nên dọn file của lần chạy trước
        try: cu.unlink()
        except OSError: pass

    @app.post('/api/media')
    async def tai_len(request:Request,name:str):
        duoi=('.'+name.rsplit('.',1)[-1].lower()) if '.' in name else ''
        if duoi not in LOAI: raise HTTPException(400,'Định dạng chưa hỗ trợ')
        ten=secrets.token_urlsafe(18)+duoi; dich=kho/ten; n=0
        try:
            with open(dich,'wb') as f:
                async for khoi in request.stream():
                    n+=len(khoi)
                    if n>TOI_DA: raise HTTPException(413,'File lớn hơn 4 GB')
                    f.write(khoi)
        except BaseException: dich.unlink(missing_ok=True); raise
        # Chỉ giữ vài file mới nhất để không đầy ổ đĩa
        dung={x[k] for x in hang for k in ('file','sub') if x[k]}
        for cu in sorted((p for p in kho.iterdir() if p.name not in dung),key=lambda p:p.stat().st_mtime,reverse=True)[3:]:
            try: cu.unlink()
            except OSError: pass
        return {'file':ten}

    # Box tải file qua đường dẫn ngẫu nhiên, khó đoán
    @app.get('/media/{ten}')
    def lay(ten:str):
        if not re.fullmatch(r'[\w-]+\.\w+',ten) or not (kho/ten).is_file(): raise HTTPException(404,'Không có file')
        return FileResponse(kho/ten,media_type=LOAI.get((kho/ten).suffix,'application/octet-stream'),headers={'Access-Control-Allow-Origin':'*'})

    def ket_noi(d):
        import pychromecast
        c=cast.get(d['id'])
        if c and c[0]==d['ip'] and c[1].socket_client.is_connected: return c[1]
        if c: c[1].disconnect(timeout=2)
        cc=pychromecast.get_chromecast_from_host((d['ip'],8009,None,None,None),tries=1,timeout=8)
        cc.wait(timeout=10); cast[d['id']]=(d['ip'],cc); return cc

    def dia_chi_may_tinh(ip):
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        try: s.connect((ip,8009)); return s.getsockname()[0]
        finally: s.close()

    def lam(d,p):
        cc=ket_noi(d); mc=cc.media_controller
        if p.action=='stop': cc.quit_app(); return 'Đã dừng'
        if p.action:
            mc.update_status(); time.sleep(.5)
            if p.action=='toggle': mc.play() if mc.status.player_is_paused else mc.pause()
            elif p.action in ('back','next'): mc.seek(max(0,mc.status.adjusted_current_time+(30 if p.action=='next' else -30)))
            else: raise RuntimeError('Lệnh không hợp lệ')
            return 'Đã gửi'
        duong=p.url.split('?')[0] if p.url else p.file
        duoi='.'+duong.rsplit('.',1)[-1].lower()
        if (p.url and not p.url.startswith(('http://','https://'))) or (not p.url and not (kho/p.file).is_file()) or duoi not in LOAI: raise RuntimeError('Không có file')
        loai=LOAI[duoi]
        goc=f"http://{dia_chi_may_tinh(d['ip'])}:8765/media/"; phu={}
        if p.sub and (kho/p.sub).is_file(): phu={'subtitles':goc+p.sub,'subtitles_mime':'text/vtt'}
        mc.play_media(p.url or goc+p.file,loai,stream_type='BUFFERED',title='hachihi.vn',**phu)
        mc.block_until_active(timeout=12)
        # Chờ Box báo đã phát được hay từ chối
        for _ in range(16):
            s=mc.status
            if s.player_state in ('PLAYING','PAUSED') or (loai.startswith('image') and s.content_id and s.content_id.endswith(duong)): return 'Đang phát trên TV'
            if s.idle_reason=='ERROR': raise RuntimeError('Box không phát được định dạng này, hoặc không tải được file (kiểm tra tường lửa)')
            time.sleep(.5)
        return 'Đã gửi (chưa xác nhận trên màn hình)'

    @app.post('/api/cast')
    async def phat(p:Phat):
        if not re.fullmatch(r'[\w.-]*',p.file): raise HTTPException(400,'Tên file không hợp lệ')
        async def mot(i):
            d=g['device'](i)
            async with g['lock'](i):
                try: ok,kq=True,await asyncio.wait_for(asyncio.to_thread(lam,d,p),40)
                except Exception as e: cast.pop(i,None); ok,kq=False,f'{type(e).__name__}: {e}'
            return {'name':d['name'],'ok':ok,'result':kq}
        return await asyncio.gather(*(mot(i) for i in dict.fromkeys(p.ids)))

    # ---- Hàng đợi phát ----
    class Them(BaseModel): file:str=Field(max_length=80); name:str=Field(max_length=200); sub:str=Field(default='',max_length=80)
    class Lenh(BaseModel):
        action:str; id:str=''; ids:list[int]=Field(default=[],max_length=20); repeat:bool=False; sec:int=Field(default=10,ge=3,le=600)

    def xem():
        return {'items':[{k:x[k] for k in ('id','name','error')} for x in hang],'now':tt['now'],'repeat':tt['repeat'],'msg':tt['msg'],'ids':list(tt['ids'])}

    def ke(buoc):  # bài kế tiếp/trước đó so với bài đang phát
        vt=next((n for n,x in enumerate(hang) if x['id']==tt['now']),None)
        if vt is None: return hang[0] if hang else None
        n=vt+buoc
        if tt['repeat'] and hang: n%=len(hang)
        return hang[n] if 0<=n<len(hang) else None

    async def gui(i,p):
        d=g['device'](i)
        async with g['lock'](i):
            try: return await asyncio.wait_for(asyncio.to_thread(lam,d,p),40)
            except Exception: cast.pop(i,None); raise

    async def chay(muc,gen):
        loi=0
        while muc and gen==tt['gen']:
            tt['now']=muc['id']; muc['error']=''; tt['msg']=''
            p=Phat(ids=tt['ids'],file=muc['file'],sub=muc['sub'])
            kq=await asyncio.gather(*(gui(i,p) for i in tt['ids']),return_exceptions=True)
            if gen!=tt['gen']: return
            tot=[i for i,k in zip(tt['ids'],kq) if not isinstance(k,BaseException)]
            if not tot:
                muc['error']=tt['msg']=str(kq[0])[:200]; loi+=1
                if loi>=3: break
            else:
                loi=0
                if not await cho_het(tot[0],muc,gen): return
            muc=ke(1)
        if gen==tt['gen']: tt['now']=None

    async def cho_het(i,muc,gen):  # True: chuyển bài tiếp theo
        anh=LOAI[Path(muc['file']).suffix].startswith('image'); giay=0; mat=0
        while gen==tt['gen']:
            await asyncio.sleep(1)
            if anh:
                giay+=1
                if giay>=tt['sec']: return gen==tt['gen']
                continue
            try:
                mc=(await asyncio.to_thread(ket_noi,g['device'](i))).media_controller
                await asyncio.to_thread(mc.update_status); st=mc.status
                if st.player_state=='IDLE' and st.idle_reason:
                    if st.idle_reason in ('FINISHED','ERROR'): return gen==tt['gen']
                    break  # người dùng dừng hoặc TV mở nội dung khác
                mat=0
            except Exception:
                mat+=1
                if mat>=5: break
        if gen==tt['gen']: tt['now']=None
        return False

    def bat_dau(muc):
        tt['gen']+=1
        t=asyncio.create_task(chay(muc,tt['gen'])); task.add(t); t.add_done_callback(task.discard)

    def xoa(muc):
        hang.remove(muc)
        for f in (muc['file'],muc['sub']):
            try:
                if f: (kho/f).unlink(missing_ok=True)
            except OSError: pass  # Box còn đang đọc file, sẽ dọn sau

    @app.get('/api/queue')
    def ds(): return xem()

    @app.post('/api/queue')
    def them(p:Them):
        if not re.fullmatch(r'[\w-]+\.\w+',p.file) or not (kho/p.file).is_file(): raise HTTPException(400,'Không có file')
        if len(hang)>=50: raise HTTPException(400,'Hàng đợi tối đa 50 file')
        hang.append({'id':secrets.token_hex(6),'file':p.file,'name':p.name,'error':'','sub':p.sub if re.fullmatch(r'[\w-]+\.vtt',p.sub) else ''})
        return xem()

    @app.post('/api/queue/act')
    async def lenh(p:Lenh):
        muc=next((x for x in hang if x['id']==p.id),None); a=p.action
        tt['sec']=p.sec
        if a=='repeat': tt['repeat']=p.repeat
        elif a in ('play','next','prev'):
            if not p.ids: raise HTTPException(400,'Chưa chọn thiết bị')
            tt['ids']=list(dict.fromkeys(p.ids))
            dich=muc if a=='play' and p.id else (hang[0] if hang else None) if a=='play' else ke(1 if a=='next' else -1)
            if dich: bat_dau(dich)
        elif a in ('stop','clear'):
            if tt['now'] and set(p.ids)!=set(tt['ids']):
                raise HTTPException(400,'Chọn đúng nhóm đang phát trước khi dừng hoặc xóa hàng đợi')
            was_playing=bool(tt['now']); tt['gen']+=1; tt['now']=None
            if was_playing and tt['ids']: await asyncio.gather(*(gui(i,Phat(ids=[i],file='',action='stop')) for i in tt['ids']),return_exceptions=True)
            if a=='clear':
                for x in list(hang): xoa(x)
        elif muc and a in ('up','down'):
            n=hang.index(muc); m=n+(-1 if a=='up' else 1)
            if 0<=m<len(hang): hang[n],hang[m]=hang[m],hang[n]
        elif muc and a=='remove':
            if muc['id']==tt['now']:
                sau=ke(1)
                if sau and sau is not muc: bat_dau(sau)
                else: tt['gen']+=1; tt['now']=None
            xoa(muc)
        return xem()
