# HACHIHI Smart Remote v2.4.5 — Smart Discovery (chọn lọc đề xuất Gen1)

## Cải tiến
- Dò nhiều nguồn trên các card LAN IPv4 riêng: mDNS Android TV/Google Cast/AirPlay, SSDP multicast (ssdp:all, DIAL), làm nóng ARP, TCP. Giữ timeout tuyệt đối cho SSDP. Dải mở rộng vẫn cần người dùng chọn trong tab Thiết bị.
- Tái sử dụng LOCATION từ SSDP; đọc tên, hãng, mẫu, loại thiết bị từ XML UPnP. Nếu không có multicast thì thử SSDP unicast trên IP ứng viên. Chỉ đọc HTTP(S) từ đúng IP đã dò, không qua proxy, không theo redirect, giới hạn dữ liệu XML 64 KiB.
- Giữ nguyên 10 cổng cũ, gồm TCL Legacy 4123 và Roku 8060; thêm 5555, 7000, 7100 để *phát hiện tín hiệu*, không thêm driver ADB/AirPlay.
- Không yêu cầu IP có trong ARP hoặc mở 80/8080 mới quét. TCP kiểm tra đủ danh mục trên mọi IP trong kế hoạch, lô 64 IP, tối đa 128 TCP đồng thời. Các IP có ARP/mDNS/SSDP được ưu tiên timeout 2 giây trên LAN; IP còn lại 0,8 giây; dải bổ sung 1 giây. Thời gian thực tế tùy mạng; có thể lâu hơn bản cũ do kiểm tra thêm cổng.
- Hiển thị tên, IP, mẫu nếu có, nguồn phát hiện, MAC nếu có, gợi ý driver. Xếp thiết bị có driver trước. Thiết bị chỉ có mDNS/DIAL/AirPlay/ADB hoặc cổng chưa có driver được ghi là chưa xác nhận điều khiển; UPnP router/máy in thông thường không có dấu hiệu TV được đưa vào Thiết bị khác. MAC/ARP chỉ là thông tin tham khảo, không chứng minh online hoặc hãng TV.
- Không quét tất cả 65535 cổng; không tra MAC qua Internet, không lấy dải /10 Tailscale, không tự tìm thêm subnet ngoài lựa chọn. Giữ giới hạn tối đa 2048 IP và 8 dải bổ sung. Dò trên subnet khác cần routing/firewall cho phép.
- Giữ nguyên cơ chế lựa chọn driver dựa cổng đã có, danh mục, mã PIN, chứng chỉ, SQLite, điều khiển riêng/nhóm, lịch, tự nối khi khởi động một lượt, QR, fullscreen và theme xanh trắng. Không tự gửi phím trong quá trình quét. Cổng mở chỉ là gợi ý, phải xác minh ghép nối/điều khiển trên thiết bị thật.

## Cập nhật từ v2.4.4
1. Thoát hoàn toàn ứng dụng (kể cả tray). Sao lưu `%LOCALAPPDATA%\HACHIHI\SmartRemote` khi app đã dừng.
2. Giải nén bản Update và chép đè vào đúng thư mục `fptplaybot_remote` của source v2.4.4, hoặc dùng bản Full. Không xóa dữ liệu đang lưu. Cần thay `discovery.py`, `index.html`, `hethong.py` cùng nhau; chỉ sửa HTML sẽ không nâng cấp scanner.
3. Chạy `START.bat`. Nếu dùng EXE, chạy `BUILD_EXE.bat` để đóng gói lại trên Windows. Không thêm dependency.

## Kiểm chứng thực tế đề nghị
- Cùng LAN: quét khi FPT Box, TCL MS6586 bật; kiểm tra 6466/6467 và 4123, tên/model được hiển thị khi có metadata. Ghép nối PIN Remote v2 và thử phím giảm âm lượng TCL.
- Kiểm tra Wi-Fi/Ethernet nếu máy có hai card và thử thêm dải có routing. So sánh kết quả và thời gian với v2.4.4. Thử TV ở chế độ standby và thiết bị mDNS/DIAL-only.
- Xác nhận các ứng viên AirPlay/ADB-only, router và thiết bị chưa có driver không được tự thêm như thiết bị điều khiển.
- Kiểm tra khởi động lại với Box online/offline: chỉ thử kết nối thiết bị lưu một lượt; F5 không tự thử lại.

## Kiểm thử đã chạy (offline/mô phỏng)
7 test Smart Discovery, 7 test quét dải/API trước đó, 1 test startup và 3 bộ test JavaScript (startup, compact menu, fullscreen). Kiểm tra cú pháp Python và JavaScript. Không có máy Windows/TV thật trong môi trường kiểm thử, chưa đo tốc độ phần cứng thực tế.
