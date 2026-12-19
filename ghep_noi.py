# Ghép nối và thử điều khiển từng bước, không qua giao diện web
import asyncio, traceback
from app import new_remote

async def ask(text):
    # Đọc bàn phím ở luồng riêng để kết nối với TV không bị đứng
    return (await asyncio.to_thread(input,text)).strip()

async def main():
    ip=await ask('IP của Box: ')
    r=None; step=''
    try:
        step='1. Tạo chứng chỉ'; r=await new_remote({'ip':ip}); print(step,': OK')
        step='2. Yêu cầu TV hiện mã'; await asyncio.wait_for(r.async_start_pairing(),15); print(step,': OK')
        code=await ask('Nhập mã 6 ký tự trên TV: ')
        step='3. Xác nhận mã'; await asyncio.wait_for(r.async_finish_pairing(code.upper()),15); print(step,': OK')
        step='4. Kết nối điều khiển'; await asyncio.wait_for(r.async_connect(),15); print(step,': OK')
        step='5. Gửi phím HOME'; r.send_key_command('HOME'); await asyncio.sleep(2); print(step,': đã gửi')
        ok=await ask('TV có về màn hình chính không? (c/k): ')
        print('THÀNH CÔNG, giờ dùng được trên web.' if ok.lower()=='c' else 'Lệnh đã gửi nhưng Box không thực hiện.')
    except Exception:
        print(f'\nLỖI ở bước {step}')
        traceback.print_exc()
    finally:
        if r: r.disconnect()

asyncio.run(main())
