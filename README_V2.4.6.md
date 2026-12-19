# HACHIHI Smart Remote v2.4.6 — TV/Box Fingerprint Discovery

Mục tiêu chính: tìm được nhiều Smart TV / TV Box hơn, đồng thời phân biệt TV/Box, media và thiết bị chưa xác định. Không bổ sung driver điều khiển trong phiên bản này.

## Thay đổi so với v2.4.5

- SSDP multicast theo từng card LAN: ngoài ssdp:all, DIAL, thêm truy vấn MediaRenderer, Roku ECP, Samsung RemoteControlReceiver/MainTVAgent2 và LG webOS second screen. Thu thập ST cùng LOCATION. IP trong bảng ARP dù không mở cổng TCP vẫn được thử SSDP unicast để không bỏ sót TV đời cũ.
- Dải bổ sung người dùng chọn: thêm UDP SSDP unicast (rootdevice, DIAL, Roku, Samsung, LG) theo lô 64 IP, không phụ thuộc cổng TCP hay ARP. VLAN/router/firewall có thể không chuyển tiếp UDP 1900 hoặc thiết bị không nhận unicast; không bảo đảm phát hiện hết. Giữ tối đa 2048 IP, 8 dải bổ sung, không tự mở rộng ra Internet/Tailscale.
- mDNS thêm RAOP, Apple Companion Link, ADB TLS; lưu model, nhà sản xuất nếu thiết bị công bố, hostname và cổng quảng bá. Dấu hiệu ADB/RAOP/Companion Link riêng lẻ không chứng minh đây là TV. Cổng quảng bá không có nghĩa cổng đã kiểm chứng TCP.
- Giữ 13 cổng cũ gồm TCL 4123, Remote v2 6466/6467, Cast, Samsung, LG, Roku; thêm 36669 (Hisense/VIDAA), 52323 (Sony, thử nghiệm), 55000 (Samsung đời cũ, thử nghiệm). Chỉ TCP connect, không đăng nhập MQTT/ADB/WS hay ghép nối khi quét.
- Kiểm tra HTTP GET có cấu trúc trên cổng phù hợp đã phản hồi: 8008 `/setup/eureka_info` (Cast), 8001 `/api/v2/` (Samsung), 8060 `/query/device-info` (Roku), 52323 `/dmr.xml` (Sony, thử nghiệm). Không xem JSON/XML bất kỳ là TV; kiểm tra dấu hiệu và cấu trúc riêng. HTTP firmware có thể trả 403/404 hoặc không mở, khi đó giữ kết quả từ nguồn khác. Không vô hiệu kiểm tra chứng chỉ HTTPS, không truy xuất địa chỉ ngoài IP đã dò, không redirect, không proxy, giới hạn payload 64 KiB. Không lưu serial, token, credential.
- Bổ sung metadata JSON (không phá field cũ): `brand`, `brand_hint`, `model`, `os_platform`, `device_kind`, `confidence_score` (0–10), `confidence_level`, `verified_protocols` (HTTP dấu hiệu theo cấu trúc, không phải xác thực danh tính hay kiểm chứng điều khiển), `hostname`, `advertised_ports`, `oui`, `last_seen` (epoch giây của lượt dò hiện tại). `brand` là kết quả suy luận từ metadata, không phải xác minh tuyệt đối hãng. MAC vẫn như cũ. OUI chỉ là prefix nếu MAC globally administered, không tự tra hãng OUI và không gửi MAC lên Internet. Không lưu lịch sử quét SQLite hoặc suy diễn cổng/card/pairing khi thiếu bằng chứng.
- Điểm nhận diện: endpoint đúng cấu trúc +6; SSDP đặc trưng hãng +4; Remote v2 qua mDNS +4; Cast mDNS +3; model AppleTV +4. Dấu hiệu cổng tính một lần (cặp Remote v2 +3, nhóm cổng đặc trưng +2, yếu +1); media hoặc metadata TV +2 nếu không có SSDP hãng; hãng và model +1. Giới hạn 10; cao >=6, vừa >=3, thấp <=2. Nếu có dấu hiệu rõ là loa/media không màn hình thì giới hạn 2 và đưa xuống cuối. Không gọi điểm này là xác suất %. Sắp xếp ứng viên theo độ tin cậy, nếu bằng điểm ưu tiên driver sẵn có.
- UI giữ dạng thẻ gọn: IP, hãng/model, mức tin cậy nhận diện, trạng thái driver và chi tiết dò xổ xuống. Thông tin chỉ là gợi ý, không cho thiết bị chưa có driver trở thành remote mới. Giữ cơ chế thêm/ghép nối cũ; driver Cast tiếp tục hỗ trợ phát media, không biến thành remote phím.

## Không áp dụng máy móc bảng Gen1

Không quét 80/443/8080, 49152 hoặc tất cả các port đại trà vì nhiều thiết bị khác cũng mở các cổng này. Không coi MAC/OUI hay một cổng mở là hãng chắc chắn; không đưa OUI ví dụ chưa xác minh vào danh mục. Không gọi Sony POST, ADB shell, WS pairing, MQTT login. Các hãng không có driver chỉ được phát hiện hoặc gợi ý. Không thêm driver mới hoặc thay `app.py`, `drivers.py`, `nhandang.py`, dữ liệu thiết bị, chứng chỉ, lịch, QR/fullscreen hoặc theme.

## Cập nhật v2.4.5

Thoát máy chủ và tray hoàn toàn. Giải nén Update đè vào source `fptplaybot_remote` hoặc sử dụng Full. Cần cập nhật ba file `discovery.py`, `index.html`, `hethong.py` cùng nhau. Chạy START.bat; nếu dùng bản EXE thì build lại BUILD_EXE.bat. Không cần xóa LocalAppData hoặc cài thêm thư viện.

## Kiểm thử và giới hạn

9 test fingerprint mới, 7 test Smart Discovery, 7 test dải mạng/API, 1 test auto-connect cũ, 3 bộ test JavaScript. Tất cả chạy offline/mô phỏng. Kiểm tra lại trên FPT S550/S650 và TCL MS6586 thật: đảm bảo 6466/6467 và 4123 vẫn kết nối được; thử Samsung, LG, Roku, Apple TV, Hisense, loa Cast/AirPlay và điện thoại ADB để đánh giá tỷ lệ nhận diện đúng. So sánh kết quả và thời gian với v2.4.5, thử LAN và VLAN có route. Dò kỹ có thể lâu hơn. Chưa có kiểm thử trên Windows và TV thật, không cam kết tìm được mọi model. TV tắt mạng/ngủ sâu, tắt discovery, AP isolation hoặc firewall có thể khiến không tìm thấy.

## Tham chiếu kỹ thuật

- Roku ECP: https://developer.roku.com/dev/docs/external-control-api
- Samsung discovery: https://github.com/home-assistant/core/blob/dev/homeassistant/components/samsungtv/manifest.json
- Samsung local REST: https://github.com/xchwarze/samsung-tv-ws-api/blob/master/samsungtvws/rest.py
- LG webOS: https://www.home-assistant.io/integrations/webostv/
- Google Cast: https://github.com/home-assistant-libs/pychromecast/blob/master/pychromecast/dial.py
- ADB TLS mDNS: https://developer.android.com/tools/adb
- AirPlay metadata (tài liệu cộng đồng): https://github.com/openairplay/airplay-spec/blob/master/src/service_discovery.md
- Hisense port (triển khai cộng đồng, phụ thuộc model): https://github.com/sehaas/ha_hisense_tv
