# hachihi.vn Smart Remote — MVP 1.0
Windows 10/11, Python 3.12 (python.org). Chạy START.bat; lần đầu cần Internet để cài thư viện. Sau đó chạy LAN offline. Mở lại trang nếu trình duyệt mở trước server. Mã truy cập hiện trong CMD, lưu tại %LOCALAPPDATA%\HACHIHI\SmartRemote\access.txt. Không chia sẻ mã ra ngoài LAN. Chỉ cho phép firewall Private/local subnet TCP 8765; không forward port. HTTP nội bộ không mã hóa, chỉ dùng mạng tin cậy. Chạy app.py không có --lan để chỉ dùng localhost.

1. Bật Box, cùng LAN với PC. Tìm mDNS hoặc nhập IP từ cài đặt mạng của Box.
2. Chọn Remote v2, thêm, nhấn Ghép nối PIN, nhập mã trên TV. Nhấn Kết nối khi cần. Chọn Box rồi nhấn Home/OK/điều hướng, quan sát màn hình thật. Nếu không hiện PIN, kiểm tra Android TV Remote Service, firmware và TCP 6466/6467. Không phải mọi FPT Box hỗ trợ.
3. ADB dự phòng: tải SDK Platform Tools chính thức https://developer.android.com/tools/releases/platform-tools ; giải nén thư mục platform-tools cạnh app.py. Chỉ bật debugging trên Box thuộc quyền quản lý và chấp nhận RSA trên TV. Với wireless debugging mới, ghép nối bằng adb pair IP:PAIR_PORT trong CMD trước, nhập mã TV; sau đó dùng cổng kết nối (khác cổng pair). Nếu firmware không cho ADB mạng, không thể dùng cách này. Tắt debugging khi không cần.
4. Điện thoại mở http://IP-PC:8765 (xem ipconfig trên PC), nhập mã CMD. Chọn nhiều Box để gửi song song hoặc tuần tự. Không gửi POWER hàng loạt.
5. Kết quả gửi không phải xác nhận màn hình đã thực hiện. Nếu mất kết nối, bấm Kết nối hoặc gửi lại chủ động. Không tự gửi lại phím để tránh lặp. Log UTC. Dữ liệu SQLite và PEM nằm trong LocalAppData, cần bảo vệ bằng quyền tài khoản Windows; chưa mã hóa DPAPI. Sao lưu thư mục khi đã dừng server.

Giới hạn MVP: chưa có EXE đóng gói, WebSocket, nhóm lưu sẵn, mã hóa DPAPI, phân quyền nhiều tài khoản, tự cập nhật IP, kiểm thử firmware thật. Chọn nhóm tạm bằng checkbox. Không hỗ trợ hồng ngoại hoặc đánh thức Box đã tắt mạng. Phím phụ thuộc firmware. Không đưa ra Internet. Thư viện Remote v2: https://github.com/tronikos/androidtvremote2 .

## v1.1 — Tự động dò tìm
Bấm Tự động tìm TV / TV Box sau khi nhập mã truy cập. Dò mDNS và TCP 6466/6467/5555 trên các card LAN IPv4 đang hoạt động. Mạng lớn hơn /24 chỉ quét /24 chứa IP máy chủ; tối đa 2048 IP. Kết quả cổng mở chỉ là ứng viên, không xác nhận thiết bị là FPT hoặc điều khiển được. Chọn Thêm Box rồi Ghép nối PIN hoặc Kết nối ADB. ADB TLS có thể cần ghép nối bằng adb pair riêng trước. Không quét qua VLAN khác nếu không có đường truy cập. Chạy START.bat để cập nhật thư viện psutil.
