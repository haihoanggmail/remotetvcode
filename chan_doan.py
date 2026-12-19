# Công cụ chẩn đoán: tìm xem vì sao chưa điều khiển được Box
import asyncio, socket, sys
from app import DATA, new_remote

lines=[]
def log(s=''):
    print(s); lines.append(s)

def port_open(ip,port):
    try:
        with socket.create_connection((ip,port),2): return True
    except OSError: return False

async def main():
    ip=(sys.argv[1] if len(sys.argv)>1 else input('Nhập IP của FPT Play Box: ')).strip()
    log(f'Chẩn đoán {ip}')
    names={6466:'Remote v2 (điều khiển)',6467:'Remote v2 (ghép nối)',8008:'Google Cast',8009:'Google Cast'}
    opened={}
    for p,n in names.items():
        opened[p]=port_open(ip,p)
        log(f'  Cổng {p} {n}: {"MỞ" if opened[p] else "không kết nối được"}')

    if opened[6466]:
        try:
            r=await new_remote({'ip':ip})
            try:
                await asyncio.wait_for(r.async_connect(),8)
                log('Remote v2: KẾT NỐI ĐƯỢC. Đã ghép nối, có thể điều khiển.')
            finally: r.disconnect()
        except Exception as e:
            if type(e).__name__=='InvalidAuth': log('Remote v2: chưa ghép nối. Vào app bấm "Ghép nối PIN".')
            else: log(f'Remote v2 lỗi: {type(e).__name__}: {e}')

    log()
    if opened[6466] and opened[6467]: log('KẾT LUẬN: Box có Remote v2. Thêm Box với chế độ Remote v2.')
    elif opened[8008] or opened[8009]:
        log('KẾT LUẬN: PC tới được Box nhưng cổng điều khiển đóng.')
        log('Cập nhật "Android TV Remote Service", hoặc dùng chức năng Phát lên TV.')
    else:
        log('KẾT LUẬN: Không cổng nào phản hồi. Kiểm tra IP, Box đang bật, PC và Box cùng mạng,')
        log('router không bật cách ly thiết bị (AP/Client Isolation), không dùng Wi-Fi khách.')
    (DATA/'ket_qua_chan_doan.txt').write_text('\n'.join(lines),encoding='utf-8')
    print('\nĐã lưu:',DATA/'ket_qua_chan_doan.txt')

asyncio.run(main())
