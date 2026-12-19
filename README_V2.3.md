# HACHIHI Smart Remote v2.3 – Giao diện tối ưu nhiều thiết bị

## Chạy trên Windows
1. Thoát hoàn toàn bản cũ (kể cả biểu tượng ở khay hệ thống), sao lưu thư mục dữ liệu `%LOCALAPPDATA%\HACHIHI\SmartRemote` nếu cần.
2. Giải nén bộ source, chạy `START.bat`. Nếu muốn phát hành EXE, chạy `BUILD_EXE.bat` như bản trước.
3. Trình duyệt mở tại http://127.0.0.1:8765. Điện thoại kết nối qua QR trên máy chủ.

## Thao tác
- Máy tính: chọn TV ở cột trái; remote giữa; thao tác nhanh bên phải. Từ màn hình nhỏ, nhấn tên TV phía trên để mở danh sách.
- Chọn nhóm để tích nhiều thiết bị. Chọn tất cả là thao tác có chủ ý. Lưu nhóm, ghim thiết bị bằng ngôi sao; nhóm và ghim lưu theo trình duyệt/địa chỉ truy cập.
- Nút 123 mở/đóng phím số; menu dưới trên điện thoại. Nút ◐ chuyển sáng/tối; trong Cài đặt còn chế độ tự động, bình minh và hoàng hôn. Hỗ trợ phím mũi tên/Enter/Backspace khi focus không ở ô nhập.
- Lịch và hẹn giờ tắt mới chỉ áp dụng cho ID thiết bị đã chọn lúc lưu. Hủy timer chỉ hủy cho Box được chọn. Timer tắt nhanh vẫn là timer trong RAM: thoát app sẽ mất timer.
- Lịch cũ không có ID cụ thể vẫn giữ hành vi toàn bộ thiết bị để tương thích; được đánh dấu trong danh sách lịch. Rà soát và tạo lại nếu cần giới hạn phạm vi.
- TV TCL Legacy chỉ được dùng những lệnh driver hỗ trợ; POWER là đảo trạng thái, không đảm bảo bật lại khi TV ngắt mạng. Hẹn giờ bật/tắt và lệnh mở app kiểu Android TV không được áp dụng cho TCL. Google Cast chỉ phát nội dung. Hàng đợi phát là hàng đợi chung, cần chọn đúng nhóm đang phát để dừng/xóa khi đang chạy.
- Khóa trẻ em vẫn là thiết lập toàn hệ thống như v2.2.

## File đã thay đổi
- `index.html`: giao diện, chọn mục tiêu, lối tắt, nhóm, timer, lịch và trạng thái.
- `tinhnang.py`: kiểm tra phạm vi action/sleep/schedules, bổ sung cột targets trong SQLite, timer từng thiết bị.
- `them.py`: thực thi lịch theo danh sách ID đã lưu.
- `app.py`: không tái sử dụng ID thiết bị sau khi xóa.
- `phat.py`: tránh đổi nhóm phát khi chỉnh hàng đợi, kiểm tra nhóm khi dừng.
- `hethong.py`: tăng phiên bản v2.3.
Các driver, giao thức kết nối, dò tìm, ghép nối, Remote Access, build script và dependency giữ nguyên.

## Kiểm chứng
Đã qua kiểm tra cú pháp Python/JavaScript và kiểm thử API giả lập: action riêng/nhóm, từ chối ID thiếu/sai, timer riêng và hủy riêng, lưu và thực thi lịch nhóm, không tái sử dụng ID, phạm vi hàng đợi. Chưa kiểm thử giao diện bằng Chromium hoặc thiết bị vật lý; yêu cầu kiểm tra trên Windows và TV FPT/TCL thực tế trước phát hành.
