# Biểu tượng ở khay hệ thống Windows: mở giao diện hoặc thoát
import os, threading

def bat(thu_muc,mo):
    if os.name!='nt': return
    try:
        import pystray
        from PIL import Image
        menu=pystray.Menu(pystray.MenuItem('Mở / Open',lambda i,m: mo(),default=True),
                          pystray.MenuItem('Thoát / Quit',lambda i,m: (i.stop(),os._exit(0))))
        icon=pystray.Icon('hachihi',Image.open(thu_muc/'logo.ico'),'hachihi.vn Smart Remote',menu)
        threading.Thread(target=icon.run,daemon=True).start()
    except Exception as e: print('Không tạo được biểu tượng khay:',e)
