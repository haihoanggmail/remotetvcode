# Nhận dạng thiết bị và đề xuất thông tin kết nối chuẩn theo danh mục (drivers.CATALOG)
import asyncio, re
from fastapi import HTTPException

# (từ khóa trong tên/hãng/mẫu) -> (hãng, từ khóa mẫu) trong danh mục
THEO_TEN=[('fpt',('FPT Play Box','Android')),('xiaomi',('Xiaomi','Mi')),('mi box',('Xiaomi','Mi')),('tcl',('TCL','Android')),
          ('samsung',('Samsung','Tizen')),('tizen',('Samsung','Tizen')),('lg',('LG','webOS')),('webos',('LG','webOS')),
          ('roku',('Roku','Roku')),('bravia',('Sony','Bravia')),('sony',('Sony','Bravia'))]

def muc(hang,mau):
    import drivers
    return next((c for c in drivers.CATALOG if c['hang']==hang and mau.lower() in c['mau'].lower()),None)

def goi_y(cong,upnp,ten=''):
    """Trả về mục danh mục phù hợp nhất kèm độ tin cậy và lý do, hoặc None nếu không đoán được"""
    nha=' '.join([upnp.get('manufacturer',''),upnp.get('modelName',''),upnp.get('friendlyName',''),ten]).lower()
    ly=[]; hang_ten=next((v for k,v in THEO_TEN if re.search(rf'\b{re.escape(k)}\b',nha)),None)
    m=None; tin='thấp'
    if 6466 in cong and 6467 in cong:
        ly.append('Mở cổng 6466 và 6467 (Android TV Remote v2)')
        if hang_ten and hang_ten[0] in ('FPT Play Box','Xiaomi','TCL'): m=muc(*hang_ten); tin='cao'; ly.append('Tên/hãng thiết bị khớp: '+hang_ten[0])
        if not m: m=muc('Google / Android TV','Android'); tin='vừa'
    elif 4123 in cong:
        ly.append('Mở cổng 4123 (TV TCL đời cũ)'); m=muc('TCL','Legacy'); tin='cao' if 'tcl' in nha else 'vừa'
    elif 8002 in cong or 8001 in cong:
        ly.append('Mở cổng 8001/8002 (Samsung Tizen)'); m=muc('Samsung','Tizen'); tin='cao' if 'samsung' in nha else 'vừa'
    elif 8060 in cong:
        ly.append('Mở cổng 8060 (Roku ECP)'); m=muc('Roku','Roku'); tin='cao'
    elif 3000 in cong or 3001 in cong:
        ly.append('Mở cổng 3000/3001 (LG webOS)'); m=muc('LG','webOS'); tin='vừa' if 'lg' in nha else 'thấp'
    elif hang_ten and hang_ten[0]=='Sony':
        ly.append('Hãng báo qua UPnP: Sony'); m=muc('Sony','Bravia'); tin='vừa'
    elif 8009 in cong or 8008 in cong:
        ly.append('Mở cổng Google Cast (8008/8009)'); m=muc('Google','Chromecast'); tin='vừa'
    if not m: return None
    if upnp.get('manufacturer') or upnp.get('modelName'): ly.append('UPnP: '+' '.join(x for x in (upnp.get('manufacturer'),upnp.get('modelName')) if x))
    return {**m,'do_tin_cay':tin,'ly_do':ly}

def register(app,g):
    @app.get('/api/identify')
    async def identify(ip:str):
        # Nhận dạng một IP và đề xuất hãng, mẫu, giao thức, cổng theo danh mục
        import discovery
        try: ip=g['lan'](ip.strip())
        except ValueError: raise HTTPException(400,'Địa chỉ IP không hợp lệ (cần IP mạng nội bộ)')
        return {'device':await discovery.check(ip)}
