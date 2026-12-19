#!/bin/sh
# Đóng gói thành 1 file chạy trên Linux (chạy lệnh này trên máy Linux)
set -e
cd "$(dirname "$0")"
python3 -m venv .venv-linux
.venv-linux/bin/pip install -r requirements.txt pyinstaller
.venv-linux/bin/pyinstaller --noconfirm --clean --onefile --name hachihi-remote \
  --add-data "index.html:." --add-data "logo.ico:." --add-data "icon.png:." \
  --collect-all zeroconf --collect-all androidtvremote2 --collect-all segno --collect-all pychromecast --collect-submodules uvicorn chay_nen.py
echo "XONG: dist/hachihi-remote"
