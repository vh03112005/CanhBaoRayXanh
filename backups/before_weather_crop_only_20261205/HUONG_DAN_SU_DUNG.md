# Hướng dẫn sử dụng hệ thống cảnh báo rầy xanh trên cây chè

## 1. Cài đặt và khởi động

Yêu cầu Python 3.10 trở lên. Mở PowerShell tại thư mục dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Mở địa chỉ do Streamlit hiển thị. Website hiện là một trang công khai, không cần đăng nhập
hoặc tạo tài khoản.

## 2. Nhập thông tin và phân tích

### Thời tiết

- Chọn **Nhập thủ công** để điền nhiệt độ trung bình, độ ẩm và lượng mưa. Các ô để trống
  cho đến khi người dùng nhập; không có số liệu mẫu.
- Hoặc chọn **Lấy theo vị trí của tôi**, nhấn nút GPS và cho phép trình duyệt truy cập vị trí.
  Chức năng định vị cần HTTPS hoặc `localhost`; hãy sử dụng khi đang có mặt tại đồi chè.
- Open-Meteo chỉ được gọi sau khi trình duyệt trả tọa độ hợp lệ. Hệ thống dùng dự báo trong
  ngày theo tọa độ đó và không lưu tọa độ vào SQLite. Nếu từ chối quyền, thiết bị không hỗ trợ,
  mất mạng hoặc API lỗi, hãy chuyển sang nhập thủ công.
- Chọn diễn biến thời tiết trong 7 ngày gần đây. Đây là thông tin bổ sung, không thay đổi nhãn
  của mô hình Random Forest.

### Tình trạng cây và quan sát

- Tuổi cây có thể nhập theo năm hoặc để **Không xác định**.
- Chọn giai đoạn sinh trưởng, mức độ búp non, độ thông thoáng và tình trạng thiên địch.
- Khi chọn **Có phát hiện** thiên địch, có thể chọn nhiều loài và xem ảnh tham khảo.
- Với rầy xanh non, rầy trưởng thành và hai dấu hiệu bất thường trên lá, chọn **Có quan sát thấy**,
  **Chưa quan sát thấy** hoặc **Không xác định**. Mặc định là **Không xác định**; lựa chọn này
  không được hiểu là đã kiểm tra hoặc không có rầy.
- Hãy quan sát búp chè và mặt dưới lá non. Ảnh chỉ giúp tham khảo hình dạng; hệ thống không
  nhận dạng ảnh và không xác định nguyên nhân dấu hiệu lá.

Nhấn **PHÂN TÍCH VÀ CẢNH BÁO** sau khi đã nhập đủ ba thông tin thời tiết hợp lệ. Kết quả tách
riêng nguy cơ theo thời tiết do mô hình dự đoán và phần hỗ trợ phát hiện dựa trên lựa chọn quan
sát của người dùng. Khi thay đổi dữ liệu, cần phân tích lại để cập nhật kết quả.

## 3. Diễn giải kết quả

- Nhãn **Nguy cơ thấp / trung bình / cao** được lấy trực tiếp từ Random Forest, dùng nhiệt độ,
  độ ẩm và lượng mưa; thông tin thực địa không cộng trừ điểm hoặc đổi nhãn.
- Phần **Kết quả hỗ trợ phát hiện** chỉ tổng hợp những gì người dùng chọn. Nếu ghi nhận côn trùng,
  hệ thống khuyến nghị xác minh; nếu chưa xác định dấu hiệu, hệ thống không kết luận đồi chè
  không có rầy.
- Dấu hiệu cong lá hoặc mép lá đổi màu có thể do nhiều nguyên nhân. Hệ thống không khẳng định
  các dấu hiệu này do rầy xanh.
- Không phun thuốc chỉ dựa trên nguy cơ thời tiết. Kiểm tra thực địa và tham khảo cán bộ kỹ thuật
  trước khi chọn biện pháp xử lý.
- Mô hình hiện tại được huấn luyện bằng nhãn nguy cơ xây dựng theo quy tắc thời tiết, chưa được
  kiểm chứng đầy đủ bằng dữ liệu thực địa. Hệ thống không hiển thị xác suất.

## 4. Ảnh tham khảo và giấy phép

Ảnh được lưu cục bộ trong thư mục `assets`; website không cần tải ảnh từ Internet để hiển thị.
Nguồn, tác giả và giấy phép của từng ảnh được ghi trong `assets/image_sources.json` và dưới ảnh
trên trang. Ảnh rầy non thuộc họ Cicadellidae không được xác định riêng là loài hại chè; ảnh dấu
hiệu lá được chụp trên cây đào và cây đậu, chỉ minh họa triệu chứng chung chứ không phải ảnh chè
hoặc bằng chứng nguyên nhân do rầy.

## 5. Dữ liệu, mô hình và giới hạn

- Ứng dụng một trang này không đăng nhập, không lưu lịch sử đánh giá mới và không ghi tọa độ.
  Kết quả chỉ tồn tại trong phiên Streamlit hiện tại.
- Cơ sở dữ liệu SQLite hiện có và các bản ghi cũ được giữ nguyên; ứng dụng một trang không đọc,
  sửa hoặc xóa chúng.
- Không sửa mô hình `ray_xanh_model.pkl`, không huấn luyện lại và không thay đổi
  `dataset_ray_xanh.csv`.
- Khi không có kết nối Internet, người dùng vẫn có thể nhập thời tiết thủ công. Chức năng GPS
  cần trình duyệt hỗ trợ định vị và người dùng cấp quyền.

## 6. Kiểm thử

Chạy biên dịch cú pháp và bộ kiểm thử:

```powershell
.\.venv\Scripts\python.exe -m compileall -q .\app.py .\single_page_app.py .\weather.py .\forecast.py .\recommend.py .\tests
.\.venv\Scripts\python.exe -m unittest discover -s .\tests -v
```

Kiểm thử không gọi Open-Meteo thật và không ghi vào cơ sở dữ liệu chính. Định vị trên thiết bị
thực cần được kiểm tra riêng trên điện thoại/máy tính có GPS hoặc quyền vị trí.
