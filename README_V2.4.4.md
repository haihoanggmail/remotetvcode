# HACHIHI Smart Remote v2.4.4 — Ban ngày xanh trắng, tự kết nối khi khởi động

## Thay đổi
- Theme Ban ngày: thanh đầu xanh dương, nút trắng, nền xanh nhạt, thẻ trắng; giữ màu thân remote, Bình minh, Hoàng hôn, Ban đêm và Tự động.
- Mỗi lần **khởi động tiến trình máy chủ**, lấy tất cả thiết bị điều khiển đã lưu trong SQLite (Android TV Remote v2 và TCL Legacy) và thử kết nối một lượt, tối đa 4 thiết bị song song. Không phụ thuộc danh sách đang tích chọn ở trình duyệt.
- Tác vụ chạy nền để không chặn web/QR. Các trình duyệt/điện thoại dùng chung tác vụ và kết quả, không thử lại khi F5 hoặc mở thêm điện thoại.
- Thiết bị không phản hồi: giữ nguyên IP, tên, chứng chỉ, bản ghi; báo lỗi trong Thiết bị, bỏ khỏi lựa chọn điều khiển. Không tự ghép lại, không gửi lệnh bật nguồn, không quét lại để tìm thiết bị lỗi. Muốn thử lại, người dùng chọn thiết bị và bấm Kết nối.
- Các Box đã kết nối thành công vẫn giữ cơ chế tự nối lại khi mất kết nối sau đó của phiên bản cũ. Cast-only không dùng Remote v2/TCL nên không bị thử sai driver; luồng phát nội dung giữ nguyên.
- Kết nối nhiều thiết bị không đồng nghĩa chọn điều khiển tất cả. Giữ nhóm/mục đã chọn còn hoạt động; nếu không còn mục nào chọn, chọn một Box/TV đã kết nối để sẵn sàng điều khiển.

## Cập nhật
1. Thoát hoàn toàn ứng dụng cũ (kể cả tray). Không xóa dữ liệu trong %LOCALAPPDATA%\HACHIHI\SmartRemote.
2. Giải nén bản đầy đủ hoặc chép đè các file trong bản Update lên source v2.4.3. Cần thay cả app.py, index.html và hethong.py, không chỉ thay HTML.
3. Chạy START.bat; nếu đang dùng EXE, build lại bằng BUILD_EXE.bat.
4. Thử khi có ít nhất một Box bật, một Box tắt: lần mở mới thấy trạng thái thành công/thất bại trong tab Thiết bị. F5 không tự thử lại. Thoát hẳn rồi chạy lại máy chủ sẽ có lượt mới.

## Kiểm chứng
- Python AST, Node.js syntax.
- Test startup: fake Remote v2, fake probe TCL, một thiết bị Android online/ một offline, một TCL online/ một offline, Cast-only bỏ qua, nhiều client mở đồng thời, kết quả được cache, kết nối thủ công vẫn được phép thử lại.
- Test UI: giữ lựa chọn cũ, bỏ thiết bị lỗi, mặc định một thiết bị tốt, thêm thiết bị thủ công và auto-add cũ.
- Các test menu, fullscreen, 7 test quét mạng cũ vẫn đạt.
- Chưa chạy trên Windows/TV thật. Không có thay đổi driver, giao thức, cert, SQLite schema, quét IP hoặc lệnh điều khiển.
