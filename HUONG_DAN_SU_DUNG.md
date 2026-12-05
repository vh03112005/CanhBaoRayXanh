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

Nhập tuổi cây hoặc để chưa xác định, sau đó chọn giai đoạn sinh trưởng, mức độ xuất hiện búp non,
độ thông thoáng và tình trạng thiên địch. Nếu chọn **Có phát hiện** thiên địch, hãy chọn một hoặc
nhiều loài; chọn **Không rõ loài** nếu chưa nhận biết được. Các thông tin này bổ sung kết luận và
khuyến nghị, không cộng trừ điểm hoặc thay đổi nhãn mô hình.

## 4. Phân tích và cảnh báo

Nhấn **Phân tích nguy cơ rầy xanh** sau khi đã nhập đủ ba thông tin thời tiết hợp lệ. Kết quả hiển thị
nhãn nguy cơ thấp, trung bình hoặc cao do Random Forest phân loại từ nhiệt độ, độ ẩm và lượng mưa,
cùng phần tổng hợp đầu vào, kết luận, cảnh báo sớm và khuyến nghị kiểm tra.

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
