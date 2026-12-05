# Hướng dẫn sử dụng CHÈ THÔNG MINH

## 1. Khởi động

Tại thư mục dự án, mở PowerShell và chạy:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Trang công khai không yêu cầu đăng nhập và không có thanh điều hướng bên.

## 2. Điều kiện thời tiết

- Chọn **Nhập thủ công** để điền nhiệt độ trung bình, độ ẩm không khí và lượng mưa. Các ô
  để trống cho đến khi người dùng nhập, không dùng dữ liệu mẫu.
- Hoặc chọn **Lấy theo vị trí GPS**, rồi nhấn **Lấy thời tiết tại vị trí của tôi** và cấp quyền
  trong trình duyệt. Website không hỏi quyền định vị khi vừa mở. Hãy dùng GPS khi đang có mặt
  tại đồi chè.
- Open-Meteo lấy nhiệt độ trung bình, độ ẩm trung bình và lượng mưa hôm nay, đồng thời lấy dữ
  liệu 7 ngày trước nếu API trả về. Số liệu hôm nay được điền vào các ô có thể chỉnh sửa; nguồn
  và thời điểm cập nhật được hiển thị. Thống kê và biểu đồ lịch sử nằm trong mục có thể mở rộng.
- Nếu không lấy được vị trí hoặc API lỗi, các ô thời tiết vẫn dùng được để nhập thủ công. Khi
  chưa có đủ 7 ngày tự động, hãy chọn diễn biến thời tiết gần đây trong danh sách. Dữ liệu lịch
  sử bổ sung kết luận và hướng dẫn, không phải đầu vào của Random Forest.

## 3. Tình trạng cây chè

Tuổi cây có thể nhập hoặc để chưa xác định. Trước khi phân tích, hãy chọn giai đoạn sinh trưởng,
mức độ xuất hiện búp non, độ thông thoáng, tình trạng thiên địch và mật độ thiên địch; nếu chưa rõ,
có thể chọn **Không xác định**. Nếu chọn **Có phát hiện** thiên địch, hãy chọn một hoặc nhiều loài;
chọn **Không rõ loài** nếu chưa nhận biết được. Giai đoạn sinh trưởng, mức độ búp non, tuổi cây và
mật độ thiên địch được kết hợp trực tiếp vào bước hậu xử lý nhãn nguy cơ.

## 4. Phân tích và cảnh báo

Nhấn **Phân tích nguy cơ rầy xanh** sau khi đã nhập đủ ba thông tin thời tiết hợp lệ và chọn đủ các
trường tình trạng cây bắt buộc ở mục trên. Kết quả hiển thị nhãn nguy cơ rất thấp đến rất cao.
Random Forest cung cấp nhãn nền từ nhiệt độ, độ ẩm và lượng mưa;
bước hậu xử lý kết hợp giai đoạn sinh trưởng, búp non, tuổi cây và mật độ thiên địch trước khi hiển
thị kết quả. Nguy cơ từ trung bình trở lên chỉ được kích hoạt khi có búp non và đồng thời nhiệt độ
20-30°C, độ ẩm trên 80%. Nếu không có búp non/lá non hoặc cây đang ở giai đoạn vừa thu hoạch/lá
trưởng thành, nhãn bị giới hạn ở mức rất thấp; thiên địch dày hoặc cây từ 20 năm tuổi có ít lộc non
có thể làm giảm thêm một bậc cảnh báo.

Kết quả cũng gồm kết luận theo tình trạng cây và thời tiết, cảnh báo sớm và khuyến nghị hành động.
Khi nguy cơ cao/rất cao, cần kiểm tra mật độ thực tế; chỉ cân nhắc thuốc đặc trị chọn lọc nếu vượt
ngưỡng 3-5 con/búp và tuân thủ thời gian cách ly.

Biểu mẫu không thu thập quan sát rầy hoặc triệu chứng lá. Vì vậy, hệ thống không kết luận rầy xanh
đã xuất hiện hay chưa xuất hiện. Không phun thuốc chỉ dựa trên mức nguy cơ thời tiết.

Mô hình hiện tại được huấn luyện bằng nhãn nguy cơ xây dựng theo quy tắc thời tiết, chưa được kiểm
chứng đầy đủ bằng dữ liệu thực địa. Hệ thống không hiển thị xác suất.

## 5. Dữ liệu và giới hạn

- Tọa độ GPS chỉ được giữ trong phiên để gọi Open-Meteo, không lưu vào cơ sở dữ liệu.
- Kết quả đánh giá mới chỉ được giữ trong phiên Streamlit; trang này không đăng nhập, không lưu
  lịch sử đánh giá và không ghi vào SQLite.
- Các tệp SQLite cũ đã được gỡ khỏi thư mục hoạt động. Bản sao lưu trước khi dọn dẹp nằm trong
  `backups\cleanup_20261205` và không được ứng dụng sử dụng.
- Không sửa `ray_xanh_model.pkl`, không huấn luyện lại và không thay đổi `dataset_ray_xanh.csv`.
- Cần HTTPS hoặc `localhost` và quyền định vị của trình duyệt để sử dụng GPS. Mất kết nối vẫn có
  thể nhập thời tiết thủ công.

## 6. Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m compileall -q .\app.py .\single_page_app.py .\predict.py .\weather.py .\recommend.py .\tests
.\.venv\Scripts\python.exe -m unittest discover -s .\tests -v
```

Kiểm thử không gọi Open-Meteo thật và không ghi vào cơ sở dữ liệu. GPS trên thiết bị thật cần được
kiểm tra riêng trên điện thoại hoặc máy tính có quyền vị trí.

## 7. Triển khai miễn phí trên Streamlit Community Cloud

Ứng dụng dùng Python và Streamlit nên cần một dịch vụ chạy ứng dụng Python; Cloudflare Pages/Workers
không thể chạy trực tiếp ứng dụng này. Có thể dùng Cloudflare để quản lý tên miền/DNS sau khi ứng dụng
đã được triển khai.

1. Đẩy mã nguồn lên một repository GitHub mà tài khoản GitHub dùng trên Streamlit Community Cloud có
   quyền truy cập. Giữ `app.py`, `requirements.txt` và `ray_xanh_model.pkl` ở thư mục gốc.
2. Đăng nhập Streamlit Community Cloud bằng GitHub, tạo ứng dụng mới và chọn repository, nhánh
   `main`, tệp khởi chạy `app.py`.
3. Chọn Python 3.12 trong cài đặt nâng cao để khớp môi trường đã kiểm thử, rồi nhấn **Deploy**.
4. Những lần đẩy commit tiếp theo lên nhánh đã chọn sẽ kích hoạt cập nhật ứng dụng.

Bản miễn phí có thể tạm ngưng khi ứng dụng không được truy cập trong một thời gian; lần truy cập kế
tiếp có thể phải chờ ứng dụng khởi động lại. Vì vậy, phương án này không đảm bảo chạy liên tục 24/24.
Nếu cần luôn sẵn sàng, hãy dùng dịch vụ host Python có máy chủ luôn bật (thường trả phí). Không cần
giữ máy tính cá nhân bật sau khi đã triển khai.
