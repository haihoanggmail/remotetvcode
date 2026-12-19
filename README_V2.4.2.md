# HACHIHI Smart Remote v2.4.2 — Remote toàn màn hình

Cải tiến từ v2.4.1 MultiSubnet. Chỉ sửa index.html và số phiên bản hethong.py; giữ nguyên app.py, discovery.py, driver, kết nối/ghép nối, lịch và các chức năng khác.

## Sử dụng trên điện thoại
1. Quét QR từ ứng dụng trên máy tính Windows, chọn Box/TV.
2. Bấm **⛶ Thu gọn · Toàn màn hình** ở đầu thân remote (cả FPT/Android TV và TCL).
3. Ứng dụng ẩn thanh menu, danh sách thiết bị, QR, bảng phụ, phím tắt app bên ngoài remote; tự tính kích thước để vừa vùng hiển thị. Hỗ trợ xoay màn hình.
4. Bấm **⤢ Thoát toàn màn hình** ngay trên remote để quay lại. Nếu trình duyệt thoát fullscreen bằng cử chỉ hệ thống, app tự hiện lại giao diện đầy đủ.
5. Trên điện thoại, tải lại trang không tự khóa trong chế độ chỉ remote.

## Giới hạn của trình duyệt
- Android/Chrome và các trình duyệt hỗ trợ Fullscreen API: nhấn nút trực tiếp để xin fullscreen. Hệ điều hành/trình duyệt quyết định việc ẩn thanh địa chỉ và thanh hệ thống.
- iPhone hoặc trình duyệt không hỗ trợ/từ chối Fullscreen API: vẫn ẩn giao diện phụ và vừa vùng màn hình thực tế, nhưng không cưỡng ép ẩn thanh địa chỉ. Có thể dùng Safari > Chia sẻ > Thêm vào MH chính (mở lại từ biểu tượng), nếu trình duyệt/máy hỗ trợ chế độ web app. Không thêm manifest hay service worker vào bản này; HTTP LAN không bảo đảm cài PWA đầy đủ.
- Ưu tiên màn hình dọc; màn hình ngang hoặc bật phím số sẽ tự co remote để vừa màn hình.

## Cập nhật
- Full: giải nén và chạy START.bat hoặc BUILD_EXE.bat nếu cần đóng gói.
- Update: chép đè các tệp trong thư mục fptplaybot_remote vào source **v2.4.1**. Thoát ứng dụng cũ, chạy lại và tải lại trang trên điện thoại. Nếu đang dùng EXE, cần build EXE lại.

## Kiểm chứng
- Kiểm tra cú pháp toàn bộ JavaScript / Python.
- Test Node.js giả lập Fullscreen API: 2 kiểu remote, vào/thoát, hệ thống tự thoát, vendor API, từ chối/không hỗ trợ, standalone, xoay màn hình, không vào focus khi chưa kết nối.
- 7 kiểm thử quét mạng v2.4.1 vẫn chạy đạt.
- Chưa kiểm tra bằng trình duyệt thật hoặc điện thoại / TV thật trong môi trường này; cần thử Android và iPhone thực tế trước khi phát hành.
