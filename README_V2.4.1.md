# HACHIHI Smart Remote v2.4.1 — Dò tìm nhiều dải mạng

Bản cải tiến trực tiếp từ source v2.4 quét nhiều dải. Không thay đổi driver, thao tác điều khiển, ghép nối, lịch, hẹn giờ, phát nội dung hay Remote Access. QR trên trang điều khiển máy chủ được mở sẵn, ở đầu cột phải; remote và menu điện thoại giữ giao diện v2.4.

## Sử dụng

1. Thoát app cũ, cả biểu tượng khay hệ thống. Sao lưu thư mục dữ liệu `%LOCALAPPDATA%\HACHIHI\SmartRemote` và source hiện tại nếu cần quay lại.
2. Giải nén full source, chạy `START.bat`. Hoặc nếu dùng gói Update, chép đè đúng các file chứa trong thư mục `fptplaybot_remote` vào source v2.4 rồi khởi động lại.
3. Mở tab **Thiết bị**. Bấm **Quét LAN hiện tại** để quét nhanh như trước.
4. Mở **Quét thêm dải IP**. Chọn gợi ý `192.168.0.0/24`, `192.168.1.0/24` hoặc nhập dải khác, phân cách bằng dấu phẩy. Ví dụ máy chủ 192.168.50.20, cần tìm TV ở 192.168.1.x thì chọn 192.168.1.0/24.
5. Bấm **Quét LAN + dải bổ sung**; ứng dụng lưu lựa chọn rồi quét. Mỗi dải có thống kê số IP và số thiết bị có cổng phản hồi. Bấm **Lưu dải IP** nếu chỉ muốn lưu cho lần sau.
6. Dò thấy thiết bị chưa đồng nghĩa điều khiển được: kiểm tra đề xuất driver, chọn thiết bị và ghép nối như trước.

Nếu đã có IP chính xác, nhập /32 để chỉ quét một IP hoặc dùng chức năng nhận dạng IP cũ. IP không kèm CIDR được hiểu là /24. Lượt mở rộng không tự chạy khi khởi động. Tùy chọn tracert tự động của v2.4 đã loại bỏ; các dải người dùng từng lưu vẫn được đọc.

## Điều kiện mạng

- Máy Windows phải có tuyến đến subnet đích và router/firewall phải cho phép các cổng TV/Box. Wi-Fi khách, VLAN cách ly, NAT hoặc firewall có thể ngăn kết nối. Quét thêm không tự vượt qua các rào cản này.
- Với subnet khác, quét trực tiếp các cổng TCP 6466, 6467, 8008, 8009, 4123, 8001, 8002, 3000, 3001, 8060. Không yêu cầu ARP, ping hoặc mDNS đáp ứng từ subnet đích. UPnP nếu thiết bị trả lời có thể bổ sung tên/hãng.
- Chỉ quét IPv4 riêng RFC1918, tối đa 8 dải, mỗi dải không rộng hơn /21, tổng tối đa 2.048 IP không trùng mỗi lượt. Dải trùng nhau không bị quét hai lần. Dải LAN rộng hơn /24 vẫn quét tự động phần /24 chứa IP máy chủ theo cơ chế cũ; nhập thêm subnet cần thiết nếu muốn.
- Dùng tối đa 128 kết nối TCP đồng thời ở dải bổ sung, lô 128 IP, timeout 1 giây mỗi cổng. Thời gian tùy theo số thiết bị và firewall; subnet không phản hồi có thể làm lượt quét kéo dài vài phút. Không tự dò đường đến Internet.
- Không có kết quả không chứng minh subnet trống, không dùng danh sách này như công cụ kiểm kê tất cả máy tính hoặc tất cả thiết bị mạng. Các cổng chỉ là dấu hiệu, không phải xác nhận hãng hay khả năng điều khiển.

## File thay đổi

- `discovery.py`: chuẩn hóa CIDR, loại bỏ trùng, giới hạn quét, quét TCP trực tiếp các dải bổ sung, thống kê theo dải, giữ quét LAN.
- `app.py`: API cài đặt và phân biệt quét LAN với `GET /api/discover?extra=true`, dùng chung lượt quét nếu giống yêu cầu, không chạy hai lượt đồng thời.
- `index.html`: lựa chọn dải IP, nút quét riêng, thống kê; QR PC mở sẵn. Giữ nguyên các thao tác kết nối, giao diện remote, themes.
- `hethong.py`: phiên bản v2.4.1.
- `tests/test_scan_ranges.py`: kiểm thử ngoại tuyến; sử dụng unittest, FastAPI và httpx. Không gửi gói thật đến subnet.

## Kết quả kiểm chứng

- 7 kiểm thử ngoại tuyến đạt: CIDR và chuẩn hóa; IP công cộng/dải quá rộng; khử chồng lấn và IP máy chủ; giới hạn tổng; đọc cấu hình cũ; mô phỏng Android TV, TCL và cổng nhận diện ở các subnet khác nhau không có ARP; API quét thường/quét rộng và tự dò.
- Cú pháp Python toàn bộ source và JavaScript trong HTML đạt.
- Chưa kiểm chứng trên Windows, trình duyệt điện thoại và TV thật. Cần chạy cùng dữ liệu/cert cũ, thử thiết bị ở 192.168.50.x, 192.168.1.x, 192.168.0.x, kiểm tra ghép nối và điều khiển riêng/nhóm trước khi phát hành EXE.

Build EXE bằng BUILD_EXE.bat như trước. Không có EXE mới trong gói source này.
