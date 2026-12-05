# Hướng dẫn sử dụng CHÈ THÔNG MINH

## 1. Cài đặt và khởi động

Yêu cầu Python 3.10 trở lên. Mở PowerShell tại thư mục dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Mở địa chỉ `http://localhost:8501` mà Streamlit hiển thị. Nếu cổng mặc định đang được sử
dụng, Streamlit sẽ chọn cổng khác và in địa chỉ tương ứng.

## 2. Tạo tài khoản và đăng nhập

1. Chọn **Đăng ký**, nhập họ tên, số điện thoại và mật khẩu tối thiểu 8 ký tự.
2. Đăng nhập bằng số điện thoại và mật khẩu vừa tạo.
3. Mật khẩu được băm bằng bcrypt trước khi lưu. Không có tài khoản mẫu trong cơ sở dữ liệu.
4. Chọn **Đăng xuất** để kết thúc phiên; trạng thái cá nhân trong phiên được xóa.

Mỗi tài khoản chỉ xem được đồi chè và dữ liệu do tài khoản đó tạo. Các bản ghi cũ không có
chủ sở hữu được giữ nguyên trong SQLite nhưng không tự động gán cho tài khoản mới và không
hiển thị trong tài khoản người dùng.

## 3. Thiết lập và quản lý đồi chè

Sau lần đăng nhập đầu tiên, tạo đồi chè trước khi dùng dự báo:

1. Nhập tên đồi chè; diện tích và địa chỉ có thể để trống.
2. Khi đang có mặt tại đồi chè, nhấn **Lấy vị trí hiện tại** và cho phép trình duyệt truy cập
   vị trí. Điện thoại và máy tính cần cấp quyền; website phải chạy trên HTTPS hoặc localhost
   để trình duyệt cho phép định vị.
3. Nếu không dùng được GPS, tìm địa chỉ hoặc nhấn trực tiếp lên bản đồ. Kiểm tra điểm đánh dấu,
   điều chỉnh nếu cần và xác nhận vị trí trước khi lưu.

Vị trí GPS được lấy từ thiết bị đang dùng; ứng dụng không thay bằng tọa độ mặc định nếu không
xác định được vị trí. Tọa độ đã xác nhận được lưu trong SQLite và dùng cho dự báo Open-Meteo.
Tìm địa chỉ và tên đường cần kết nối Internet; chức năng chọn điểm trên bản đồ vẫn có thể thao
tác khi dữ liệu bản đồ nền không tải được. Có thể quản lý nhiều đồi chè, tìm kiếm, sửa thông tin
và chọn đồi đang theo dõi ở thanh bên. Đồi đã có lịch sử không thể xóa để tránh làm mất dữ liệu.

## 4. Đánh giá nguy cơ, dự báo và cập nhật thực địa

- **Trang tổng quan** và **Cảnh báo 7 ngày** tải dự báo Open-Meteo theo tọa độ đồi đang chọn.
- Dữ liệu được lưu tạm theo cặp tọa độ trong 30 phút; nút cập nhật thủ công xóa bản lưu tạm
  và gọi Open-Meteo lại.
- Nếu mất kết nối, ứng dụng chỉ dùng dự báo đã lưu trước đó và hiển thị thời điểm lấy dữ liệu.
  Khi chưa có bản lưu, ứng dụng báo không có dữ liệu thay vì tạo dữ liệu thay thế.
- **Đánh giá nguy cơ** cho phép lấy ba số liệu thời tiết theo vị trí đồi chè từ Open-Meteo hoặc
  tự nhập nhiệt độ trung bình, độ ẩm và lượng mưa. Các ô nhập tay để trống cho đến khi người dùng
  điền; không tạo số liệu mẫu.
- Random Forest hiện tại nhận đúng ba đặc trưng `temperature_mean`, `humidity`, `rainfall`.
  Nhãn 0/1/2 được giữ nguyên. Giai đoạn cây, búp/lá non và thiên địch chỉ bổ sung kết luận,
  nội dung cần ưu tiên kiểm tra và khuyến nghị; không làm thay đổi nhãn hay tạo xác suất.
- Mỗi lần đánh giá được lưu riêng theo tài khoản và đồi chè, gồm nguồn/thời điểm thời tiết,
  ba số liệu đầu vào, tình trạng cây, nhãn mô hình, kết luận và khuyến nghị. **Lịch sử đánh giá**
  lọc theo ngày, tuần hoặc tháng và cho phép xuất CSV.
- Trong **Đánh giá nguy cơ**, chọn **Cập nhật tình trạng định kỳ** để tiếp tục lưu lịch sử quan sát:
  ngày, giai đoạn sinh trưởng, búp/lá non và thiên địch. Không cần đếm rầy hoặc thiên địch, và
  không cần nhập tưới nước, phân bón, cắt tỉa hay phun thuốc.
- **Nhật ký kiểm tra** liên kết kết quả kiểm tra thực tế với đúng cảnh báo đã lưu, ngày dự báo
  và dữ liệu thời tiết tương ứng. Ảnh kiểm chứng (nếu có) được lưu trong SQLite.
- Nguy cơ theo mô hình là cảnh báo sớm từ thời tiết, không xác nhận rầy xanh đã xuất hiện.

## 5. Thông báo, thống kê và dữ liệu

Thông báo nguy cơ cao, chuyển mức, nhiều ngày nguy cơ cao và đến hạn cập nhật được tạo khi
ứng dụng hoạt động hoặc người dùng truy cập. Ứng dụng không gửi SMS và không chạy tác vụ nền
khi website đã đóng. Có thể đánh dấu từng thông báo hoặc toàn bộ thông báo là đã đọc.

Trang **Thống kê** lọc theo đồi chè và khoảng ngày, tổng hợp các dự báo mới nhất
theo ngày, lịch sử cập nhật tình trạng, nhóm thiên địch và kết quả kiểm chứng. Các bảng cho
phép xuất CSV UTF-8. Khi chưa có bản ghi, ứng dụng hiển thị trạng thái chưa có dữ liệu.

## 6. Cơ sở dữ liệu và triển khai lưu trữ lâu dài

Mặc định dữ liệu nằm trong `ray_xanh.db` cạnh mã nguồn. Các bảng chính:

- `users`: số điện thoại, họ tên, bcrypt hash và ngày đăng ký.
- `doi_che`: đồi chè, tọa độ, diện tích, chủ sở hữu và chu kỳ cập nhật.
- `user_settings`: đồi chè mặc định và trạng thái thiết lập ban đầu.
- `tinh_trang_doi_che`: lịch sử cập nhật thực địa.
- `weather_history`: dữ liệu thời tiết từng lần lấy.
- `forecast_history`: nhãn nguy cơ gắn với bản ghi thời tiết.
- `risk_assessments`: lịch sử đánh giá theo thời tiết, tình trạng cây, kết luận và khuyến nghị.
- `nhat_ky`: nhật ký kiểm chứng, liên kết cảnh báo, kết quả và ảnh (nếu có).
- `notifications`: thông báo gắn với tài khoản và đồi chè.

Các bản ghi hiện có không bị xóa trong quá trình bổ sung cột. Ứng dụng tạo bản sao lưu trước
khi di trú lược đồ. Trên máy chủ triển khai, dùng ổ đĩa bền vững và trỏ SQLite tới vị trí đó,
ví dụ trong PowerShell:

```powershell
$env:RAY_XANH_DB = "D:\du-lieu-ben-vung\ray_xanh.db"
python -m streamlit run app.py
```

Thư mục chứa cơ sở dữ liệu cần có quyền đọc/ghi cho tiến trình Streamlit. Không đặt SQLite
trên ổ đĩa tạm của nền tảng triển khai. Sao lưu định kỳ bằng cơ chế SQLite-aware hoặc khi đã
dừng website; giữ riêng bản sao lưu khỏi thư mục triển khai có thể bị thay thế.

Khi triển khai công khai, cần dùng HTTPS, giới hạn quyền truy cập máy chủ và bảo vệ tệp
`ray_xanh.db` cùng bản sao lưu. SQLite phù hợp với một tiến trình ứng dụng và tải ghi vừa phải;
nếu cần chạy nhiều bản sao ứng dụng đồng thời, cần chuyển sang cơ sở dữ liệu máy chủ trước khi
mở rộng.

## 7. Kiểm thử

Chạy bộ kiểm thử dữ liệu tạm:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\tests -v
```

Kiểm thử dùng SQLite tạm để kiểm tra băm mật khẩu, phân quyền giữa hai tài khoản, lưu/ lọc
lịch sử đánh giá, liên kết cảnh báo với dữ liệu thời tiết và bảo toàn bản ghi cũ không có chủ sở hữu.
Không tạo tài khoản hoặc bản ghi thử trong cơ sở dữ liệu chính.

## 8. Giới hạn cần lưu ý

- Kết quả là phân loại điều kiện thời tiết theo mô hình hiện có, không xác nhận rầy đã xuất
  hiện và không phải xác suất dịch hại. Nhãn huấn luyện được xây dựng theo quy tắc, chưa được
  kiểm chứng đầy đủ bằng dữ liệu thực địa.
- Dự báo, bản đồ OpenStreetMap, ảnh banner Unsplash và phông Be Vietnam Pro cần kết nối
  Internet; khi không tải được, giao diện vẫn có nền màu dự phòng và phông hệ thống.
- Ảnh nhận diện thiên địch hiện mở qua liên kết nguồn thay vì tự tải vào website do các ảnh
  Wikimedia từng trả lỗi 403; có thể cần mở trang nguồn để xem ảnh.
- Trang kiến thức không tự tải ảnh Wikimedia; các thẻ thiên địch dùng biểu tượng Lucide và
  liên kết nguồn ảnh để mở khi cần.
- Thông báo chỉ được tạo khi website được sử dụng; chưa có dịch vụ nền hoặc SMS.
- Chưa có chức năng tìm địa chỉ tự động, xác thực số điện thoại qua SMS hoặc quản trị viên
  khôi phục mật khẩu.
