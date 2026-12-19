# Tắt Box rồi theo dõi: còn trên mạng không, bật lại được không
import asyncio, socket, sys, time
from app import DATA, rows, new_remote

lines=[]
def log(s):
    s=time.strftime('%H:%M:%S ')+s; print(s); lines.append(s)

def cong_mo(ip):
    try:
        with socket.create_connection((ip,6466),2): return True
    except OSError: return False

async def noi(d):
    r=await new_remote(d)
    try:
        await asyncio.wait_for(r.async_connect(),8); await asyncio.sleep(1)
        return r
    except BaseException: r.disconnect(); raise

async def bam_nguon(d,ten):
    try:
        r=await noi(d); log(f'{ten}: trước khi bấm, Box đang bật = {r.is_on}')
        r.send_key_command('POWER'); await asyncio.sleep(3); log(f'{ten}: sau 3 giây, Box đang bật = {r.is_on}'); r.disconnect()
    except Exception as e: log(f'{ten}: LỖI {type(e).__name__}: {e}')

async def main():
    ds=rows("SELECT * FROM devices WHERE mode='remote'")
    if not ds: return log('Chưa có Box nào')
    d=ds[0]; log(f"Box {d['name']} {d['ip']}")
    input('Để Box đang BẬT rồi nhấn Enter...')
    await bam_nguon(d,'TẮT')
    for giay in (15,60,180):
        log(f'Chờ tới mốc {giay} giây...'); await asyncio.sleep(giay-(0 if giay==15 else {60:15,180:60}[giay]))
        log(f'Sau {giay} giây: cổng 6466 {"MỞ" if cong_mo(d["ip"]) else "ĐÓNG (Box đã rời mạng)"}')
    await bam_nguon(d,'BẬT')
    (DATA/'kiem_tra_nguon.txt').write_text('\n'.join(lines),encoding='utf-8')
    print('Đã lưu:',DATA/'kiem_tra_nguon.txt')

asyncio.run(main())
