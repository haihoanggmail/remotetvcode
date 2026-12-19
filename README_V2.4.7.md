# HACHIHI Smart Remote v2.4.7 — LAN Only + Scan Report

## 1. Loại bỏ kết nối từ xa tích hợp

- Xóa module `remote_access.py` khỏi bản Full, không import/đăng ký ở máy chủ. Xóa tab Nâng cao vốn dành riêng cho kết nối từ xa, các nút trong Cài đặt/menu, form tên miền/token/mật khẩu, QR từ xa và polling UI. Không còn API `/api/remote`, `/api/remote/test`, cổng dịch vụ 8767, tự tải/khởi chạy Cloudflare Tunnel hay Tailscale, tự bật lại theo cấu hình cũ.
- Máy chủ chỉ chấp nhận kết nối HTTP từ loopback hoặc IPv4 riêng RFC1918 (10/8, 172.16/12, 192.168/16); không tin proxy header theo cấu hình chạy app. Giữ HTTP 8765 và HTTPS 8766 (nếu launcher có HTTPS) cho điện thoại trong LAN, mã truy cập LAN hiện có. Không tự mở cổng ra Internet. QR ưu tiên IP LAN riêng và HTTPS dùng cùng lựa chọn IP.
- Địa chỉ thiết bị mới chỉ được nhập trong các dải IPv4 riêng; thiết bị CGNAT từng lưu vẫn giữ bản ghi, được báo lỗi và người dùng có thể sửa IP hoặc xóa. Các lịch cũ cũng kiểm tra phạm vi LAN trước khi gửi. Vẫn hỗ trợ quét dải LAN nội bộ khác do người dùng chọn và có tuyến đi hợp lệ.
- Không thay cơ chế ghép nối, điều khiển, Cast, gửi link, tự kết nối một lượt khi khởi động, lịch, nhóm, cập nhật GitHub, giao diện/QR/fullscreen. HTTPS LAN và truyền micro không phải tính năng truy cập từ xa.
- Không gỡ phần mềm VPN/tunnel hoặc sửa cấu hình Cloudflare trên tài khoản người dùng. Bộ lọc IP không thay thế firewall, không chống được reverse proxy do quản trị viên tự cấu hình trong LAN/localhost. Không forward 8765/8766 ra Internet; duy trì firewall mạng Private/LocalSubnet.

## 2. Những điểm chọn lọc từ `scan_tv(1).py` của Gen1

- Đọc lại bảng ARP sau sweep TCP để có thêm IP mới xuất hiện, rồi nhận diện UPnP trên ứng viên. Vẫn giữ nguyên 16 cổng TCP (bao gồm 4123 TCL), 6 loại mDNS, 7 SSDP, UDP unicast trên dải bổ sung. Không dùng bước tiền lọc chỉ theo cổng phổ biến vì có thể bỏ sót TCL Legacy hoặc thiết bị chỉ có mDNS/SSDP.
- Lấy MAC từ phản hồi Cast/Samsung đã qua kiểm tra cấu trúc nếu có; chuẩn hóa, bỏ MAC multicast/toàn số 0; ưu tiên ARP khi có. Lưu MAC API riêng (`reported_macs`, `mac_source`), có thể là interface Wi-Fi khác chứ không phải MAC đang dùng. Không lấy MAC làm khóa thay đổi IP, không tra hãng trực tuyến, không tự gửi MAC ra Internet.
- Phân loại thận trọng: router, printer, scanner hoặc camera có loại UPnP rõ ràng và không có dấu hiệu mạnh của TV được đánh nhóm không phải TV, không tự đề xuất driver. Không loại thiết bị chỉ vì tên có từ khóa; một cổng TCP mở không xác nhận TV. Tín hiệu TV/media và thiết bị chưa rõ tiếp tục hiển thị.
- Sau quét, có tổng kết số ứng viên theo mức tin cậy và thiết bị khác. Bấm CSV hoặc JSON để xuất báo cáo lượt quét, không quét lại. CSV UTF-8 BOM, xử lý dấu phẩy/nháy và trung hòa công thức Excel. Báo cáo bao gồm các IP quan sát được trong phạm vi quét, tên/hãng/model nếu có, MAC + nguồn, cổng TCP, bằng chứng nhận diện, độ tin cậy, dải mạng, trạng thái đã thêm. JSON còn có tổng kết và cảnh báo của lượt quét. Không chỉ báo cáo 60 thiết bị khác đầu tiên: UI giới hạn danh sách phụ 60 để gọn, export giữ đủ. ARP có thể cũ; không mặc định xem tất cả IP quan sát được là online.
- Không dùng bảng OUI suy đoán của Gen1, dịch vụ online tra MAC, reverse DNS không giới hạn, quét 80/443/8080 toàn mạng, nhận mọi JSON/XML làm TV hay gọi AirPlay/ADB là chắc chắn TV. Không dùng tùy chọn quét Tailscale của Gen1.

## 3. Cập nhật an toàn từ v2.4.6

1. Nếu đang bật kết nối từ xa trên bản cũ, vào bản cũ tắt tính năng và bỏ tự bật trước, rồi thoát hoàn toàn (kể cả tray). Không dừng toàn bộ dịch vụ VPN/tunnel của máy vì có thể dùng cho công việc khác. Nếu đã có tunnel/hostname bên ngoài, hãy tắt hoặc thu hồi cấu hình đó bằng quyền quản trị của anh.
2. Khuyến nghị giải nén bản Full vào thư mục source mới. Bản Update: chép đè các file cùng cấu trúc vào `fptplaybot_remote` và chạy `DON_DEP_CODE_CU.bat` (hoặc xóa đúng `remote_access.py` và bytecode của module cũ bằng tay trên Linux/macOS). ZIP overlay không tự xóa file cũ; module đó dù còn trên đĩa cũng không được nạp từ v2.4.7.
3. Dữ liệu `%LOCALAPPDATA%\HACHIHI\SmartRemote` giữ nguyên. Nếu muốn dọn bí mật và chương trình trợ giúp cũ sau khi tắt tunnel, có thể tự xóa riêng `remote.json` và `cloudflared.exe` trong thư mục dữ liệu này (không đụng bản cài hệ thống), không xóa DB, access key, lịch hay certificate. Bản mới không đọc remote.json hoặc chạy cloudflared.exe.
4. Chạy START.bat cho source. Nếu dùng EXE cần build lại bằng BUILD_EXE.bat và thay EXE cũ. Không chỉ thay index.html vì API và launcher cũng thay đổi.

## 4. Kiểm thử

- Kiểm thử offline: API từ localhost/LAN hoạt động và vẫn cần access key ngoài máy; public/CGNAT bị chặn kể cả gửi X-Forwarded-For; API từ xa đã biến mất; không kết nối IP CGNAT từng lưu và vẫn sửa IP được; QR không chọn IP CGNAT.
- Kiểm thử phục hồi ARP sau sweep, MAC API/ARP không ghi đè nhau, phân loại UPnP không phải TV, báo cáo trên 60 IP, xuất CSV chống công thức và dấu nháy đúng. Chạy lại bộ test fingerprint, quét dải, startup, menu, fullscreen.
- Chưa kiểm thử Windows và thiết bị thực tế. Cần thử quét S550/S650, TCL MS6586, điện thoại LAN qua QR, điều khiển riêng/nhóm, mở app/gửi link, lịch tự động; kiểm tra cổng 8767 không mở sau khi bản cũ đã tắt. Xuất hai báo cáo trước/sau để đối chiếu khả năng phát hiện. Không cam kết mọi TV phản hồi khi đang ngủ sâu hoặc bị cách ly mạng.
