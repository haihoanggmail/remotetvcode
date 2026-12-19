# HACHIHI Smart Remote v2.4.3 — QR lớn, menu gọn

Nền tảng: v2.4.2. Chỉ chỉnh index.html, tăng phiên bản hethong.py và bổ sung test. Giữ nguyên app.py, discovery.py, drivers.py, ghép nối, quét nhiều subnet, lịch hẹn, phát nội dung và truy cập từ xa.

## Bố cục mới
- Máy chủ: mã QR hiển thị sẵn trong một khung riêng trên màn hình chính; tối đa 300px, tự thu theo chiều rộng cột. QR SVG gốc và đường dẫn/token không đổi. Có nút sao chép link.
- Thanh trên cùng luôn dính ở trên, từ trái sang phải: thương hiệu, thiết bị đang chọn (PC rộng), Menu, Sáng/Tối, Toàn màn hình. Nút fullscreen xanh ở ngoài cùng bên phải.
- Menu xổ xuống gồm Điều khiển, Thiết bị/Quét mạng, Điều khiển nhanh/Ứng dụng, Phát nội dung, Gửi link/Kênh/Kịch bản, Lịch hẹn, Hẹn giờ, Cài đặt, Hướng dẫn, Điều khoản và Phản hồi. QR, Remote Access và Nhật ký kết nối chỉ hiển thị trên máy chủ.
- Nút Sáng/Tối xổ xuống: Ban ngày, Ban đêm, Bình minh, Hoàng hôn, Tự động theo giờ. Lựa chọn hiện tại có dấu tick, được lưu trong trình duyệt bằng cơ chế cũ.
- Các khung nhanh dưới QR dạng xổ xuống; chỉ mở khi cần. Điện thoại ưu tiên remote, bỏ menu dưới, QR máy chủ không lặp lại trên điện thoại.
- Khi fullscreen: ẩn menu và các khung phụ. Chỉ còn remote, nút thoát nhỏ trên góc phải màn hình, cùng thông báo thao tác nếu cần. Tự co vừa chiều cao còn lại. Trình duyệt phải hỗ trợ Fullscreen API để ẩn thanh địa chỉ; iPhone không hỗ trợ có thể thử mở từ màn hình chính.

## Cập nhật
- Gói Full: giải nén và chạy START.bat hoặc BUILD_EXE.bat.
- Gói Update: copy đè nội dung thư mục fptplaybot_remote lên source v2.4.2. Sau đó thoát/khởi động lại app, tải lại trang trên điện thoại. Nếu đang phân phối EXE thì build EXE lại.

## Kiểm chứng
- Python AST, JavaScript node --check.
- tests/test_compact_menu.js: kiểm thử giả lập menu chức năng, tất cả tuyến trang, chế độ chỉ PC, năm theme, trạng thái tick, đóng menu, đường dẫn fullscreen, cấu trúc QR/panel.
- tests/test_remote_focus.js: fullscreen, thoát, vendor API, fallback, standalone, co giãn, login, cả hai remote.
- tests/test_scan_ranges.py: 7 kiểm thử quét mạng vẫn đạt.
- Chưa kiểm thử hiển thị bằng trình duyệt/điện thoại thật; cần thử trên Windows và Android/iPhone trước khi phát hành.
