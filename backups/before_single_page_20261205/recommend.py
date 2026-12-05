def khuyen_nghi(
    risk,
    giai_doan="Chưa xác định",
    thien_dich="Không xác định",
    phong_tru=None,
    tinh_trang_bup_la="Chưa xác định",
    thong_tin_cu=False,
):
    """Return field actions without altering the Random Forest risk label."""
    recommendations = []
    if risk == 2:
        recommendations.append(
            "Nguy cơ thời tiết cao: tăng cường kiểm tra búp chè và mặt dưới lá non."
        )
    elif risk == 1:
        recommendations.append(
            "Nguy cơ thời tiết trung bình: chú ý kiểm tra đồi chè trong các ngày tới."
        )
    else:
        recommendations.append("Nguy cơ thời tiết thấp: tiếp tục theo dõi định kỳ.")

    if giai_doan == "Đang ra búp và lá non":
        recommendations.append("Ưu tiên quan sát búp mới và mặt dưới lá non.")
    elif giai_doan == "Vừa thu hoạch":
        recommendations.append("Theo dõi lứa búp mới hình thành sau thu hoạch.")

    if tinh_trang_bup_la == "Có":
        recommendations.append("Đồi chè đang có búp/lá non; kiểm tra các vị trí sinh trưởng mới.")
    elif tinh_trang_bup_la == "Không có":
        recommendations.append("Nhật ký gần nhất ghi nhận chưa có búp/lá non.")

    if thien_dich == "Có phát hiện":
        recommendations.append(
            "Đã ghi nhận thiên địch: hạn chế tác động không cần thiết lên các loài có ích."
        )
    elif thien_dich == "Chưa phát hiện":
        recommendations.append(
            "Chưa ghi nhận thiên địch trong lần quan sát gần nhất; tiếp tục theo dõi, "
            "không kết luận chúng vắng mặt."
        )
    else:
        recommendations.append(
            "Chưa xác định được thiên địch; tham khảo hình ảnh nhận biết và ghi nhận khi quan sát."
        )

    if thong_tin_cu:
        recommendations.append(
            "Thông tin thực địa đã cũ; cập nhật quan sát mới trước khi áp dụng khuyến nghị cụ thể."
        )

    return recommendations
