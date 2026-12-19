#!/bin/sh
# Đóng gói thành ứng dụng macOS (.app) — chạy trên máy Mac, cần Python 3.11 trở lên
set -e
cd "$(dirname "$0")"
python3 -m venv .venv-mac
.venv-mac/bin/pip install -r requirements.txt pyinstaller pillow
.venv-mac/bin/pyinstaller --noconfirm --clean --windowed --name "hachihi Remote" \
  --icon logo.ico --osx-bundle-identifier vn.hachihi.remote \
  --add-data "index.html:." --add-data "logo.ico:." --add-data "icon.png:." \
  --collect-all zeroconf --collect-all androidtvremote2 --collect-all segno --collect-all pychromecast --collect-submodules uvicorn chay_nen.py
APP="dist/hachihi Remote.app"
P="$APP/Contents/Info.plist"
# Xin quyền mạng nội bộ (macOS 15 trở lên) và chạy như ứng dụng nền
plutil -replace NSLocalNetworkUsageDescription -string "Tìm và điều khiển TV Box trong mạng nội bộ" "$P"
plutil -replace NSBonjourServices -json '["_androidtvremote2._tcp"]' "$P"
plutil -replace LSUIElement -bool true "$P"
# Sửa Info.plist xong phải ký lại (chữ ký tạm, chưa phải chứng chỉ Apple)
codesign --force --deep --sign - "$APP"
ditto -c -k --keepParent "$APP" "dist/hachihi-remote-macos-$(uname -m).zip"
echo "XONG: dist/hachihi-remote-macos-$(uname -m).zip"
