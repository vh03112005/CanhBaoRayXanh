import math


def khuyen_nghi(
    risk,
    giai_doan="Chưa xác định",
    thien_dich="Không xác định",
    phong_tru=None,
    tinh_trang_bup_la="Chưa xác định",
    thong_tin_cu=False,
):
    """Return practical field actions without altering the model's risk label."""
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
        recommendations.append("Ưu tiên kiểm tra búp mới và mặt dưới lá non.")
    elif giai_doan == "Vừa thu hoạch":
        recommendations.append("Theo dõi lứa búp mới hình thành sau thu hoạch.")

    if tinh_trang_bup_la == "Có":
        recommendations.append("Kiểm tra các vị trí đang có búp và lá non.")
    elif tinh_trang_bup_la == "Không có":
        recommendations.append("Quan sát lại các lứa búp mới khi chúng xuất hiện.")

    if thien_dich == "Có phát hiện":
        recommendations.append(
            "Bảo vệ thiên địch đã ghi nhận; không suy ra mật độ từ ghi nhận này."
        )
    elif thien_dich == "Chưa phát hiện":
        recommendations.append(
            "Chưa ghi nhận thiên địch trong lần quan sát này; không kết luận chúng vắng mặt."
        )
    else:
        recommendations.append(
            "Nếu có thể, ghi nhận thiên địch trong lần kiểm tra tiếp theo."
        )

    if thong_tin_cu:
        recommendations.append(
            "Thông tin thực địa đã cũ; cập nhật quan sát mới trước khi áp dụng khuyến nghị cụ thể."
        )

    return recommendations


def phan_tich_dau_vao(
    risk,
    *,
    temperature,
    humidity,
    rainfall,
    age_years,
    growth_stage,
    bud_level,
    ventilation,
    enemies_status,
    enemy_species,
    recent_weather,
):
    """Summarize weather and crop conditions while keeping the RF label unchanged."""
    risk_labels = {0: "Thấp", 1: "Trung bình", 2: "Cao"}
    if risk not in risk_labels:
        raise ValueError("Nhãn nguy cơ phải là 0, 1 hoặc 2.")

    try:
        weather_values = tuple(float(value) for value in (temperature, humidity, rainfall))
    except (TypeError, ValueError) as exc:
        raise ValueError("Ba số liệu thời tiết phải là số hợp lệ.") from exc
    if (
        not all(math.isfinite(value) for value in weather_values)
        or not -50 <= weather_values[0] <= 65
        or not 0 <= weather_values[1] <= 100
        or weather_values[2] < 0
    ):
        raise ValueError("Số liệu thời tiết nằm ngoài phạm vi hợp lệ.")
    if age_years is not None and (not isinstance(age_years, int) or age_years < 0):
        raise ValueError("Tuổi cây chè phải là số năm nguyên không âm hoặc chưa xác định.")

    valid_growth_stages = {
        "Vừa thu hoạch",
        "Đang ra búp và lá non",
        "Lá trưởng thành",
        "Không xác định",
    }
    valid_bud_levels = {
        "Không có hoặc rất ít",
        "Một số búp non",
        "Nhiều búp non",
        "Không xác định",
    }
    valid_ventilation = {
        "Thông thoáng, có gió",
        "Rậm rạp, khuất gió",
        "Không xác định",
    }
    valid_enemies = {"Có phát hiện", "Chưa phát hiện", "Không xác định"}
    valid_weather_patterns = {
        "Nắng mưa xen kẽ",
        "Mưa lớn kéo dài",
        "Khô hạn",
        "Thời tiết khác",
        "Không xác định",
    }
    if growth_stage not in valid_growth_stages:
        raise ValueError("Giai đoạn sinh trưởng không hợp lệ.")
    if bud_level not in valid_bud_levels:
        raise ValueError("Mức độ búp non không hợp lệ.")
    if ventilation not in valid_ventilation:
        raise ValueError("Độ thông thoáng không hợp lệ.")
    if enemies_status not in valid_enemies:
        raise ValueError("Tình trạng thiên địch không hợp lệ.")
    if recent_weather not in valid_weather_patterns:
        raise ValueError("Diễn biến thời tiết không hợp lệ.")
    if enemies_status == "Có phát hiện" and not enemy_species:
        raise ValueError("Hãy chọn loài thiên địch hoặc chọn “Không rõ loài”.")

    risk_label = risk_labels[risk]
    temperature, humidity, rainfall = weather_values
    weather_factors = [
        f"Nhiệt độ trung bình: {temperature:.1f} °C.",
        f"Độ ẩm không khí: {humidity:.0f}%.",
        f"Lượng mưa: {rainfall:.1f} mm.",
        f"Diễn biến thời tiết 7 ngày gần đây do người dùng chọn: {recent_weather}.",
    ]

    field_summary = [
        f"Tuổi cây chè: {age_years} năm." if age_years is not None else "Tuổi cây chè: chưa xác định.",
        f"Giai đoạn sinh trưởng: {growth_stage}.",
        f"Mức độ xuất hiện búp non: {bud_level}.",
        f"Độ thông thoáng: {ventilation}.",
        f"Tình trạng thiên địch: {enemies_status}.",
    ]
    if enemies_status == "Có phát hiện":
        field_summary.append(f"Loài thiên địch đã chọn: {', '.join(enemy_species)}.")

    favorable_conditions = [
        f"Tổ hợp nhiệt độ, độ ẩm và lượng mưa được Random Forest xếp vào nhóm nguy cơ {risk_label.lower()}.",
        f"Diễn biến 7 ngày gần đây ({recent_weather}) là thông tin bổ sung, không phải đầu vào của mô hình.",
    ]
    if growth_stage == "Đang ra búp và lá non" or bud_level in {
        "Một số búp non",
        "Nhiều búp non",
    }:
        favorable_conditions.append(
            "Đồi chè đang có búp non hoặc đang ra lá non; đây là phần cần ưu tiên theo dõi, "
            "không làm thay đổi nhãn nguy cơ."
        )
    if ventilation == "Rậm rạp, khuất gió":
        favorable_conditions.append(
            "Tán rậm và khuất gió là khu vực nên kiểm tra kỹ hơn; không được dùng riêng yếu tố "
            "này để kết luận nguy cơ tăng."
        )
    if enemies_status == "Có phát hiện":
        favorable_conditions.append(
            "Đã ghi nhận thiên địch; không suy ra mật độ và không làm thay đổi nhãn của mô hình."
        )
    elif enemies_status == "Chưa phát hiện":
        favorable_conditions.append(
            "Chưa ghi nhận thiên địch trong lần quan sát này; không suy ra chúng vắng mặt."
        )
    else:
        favorable_conditions.append(
            "Chưa xác định được tình trạng thiên địch; không suy đoán dựa trên thời điểm trong năm."
        )

    if risk == 2:
        alert = (
            "Cảnh báo sớm: mô hình thời tiết cho nguy cơ cao. Đây là cảnh báo nguy cơ, "
            "không xác nhận rầy xanh đã xuất hiện."
        )
    elif risk == 1:
        alert = (
            "Lưu ý: mô hình thời tiết cho nguy cơ trung bình; nên chú ý kiểm tra đồi chè."
        )
    else:
        alert = (
            "Mô hình thời tiết cho nguy cơ thấp; kết quả này không xác định rầy xanh có hay không."
        )

    conclusion = (
        f"Mô hình Random Forest phân loại nguy cơ thời tiết ở mức {risk_label.lower()}. "
        f"Tình trạng cây được ghi nhận là {growth_stage.lower()}, mức búp non {bud_level.lower()} "
        f"và độ thông thoáng {ventilation.lower()}. "
        "Không có dữ liệu quan sát rầy xanh nên hệ thống không kết luận rầy đã xuất hiện "
        "hoặc chưa xuất hiện."
    )

    recommendations = khuyen_nghi(risk, growth_stage, enemies_status)
    if bud_level == "Nhiều búp non":
        recommendations.append("Ưu tiên kiểm tra các búp non và mặt dưới lá non.")
    elif bud_level == "Một số búp non":
        recommendations.append("Kiểm tra các khu vực đang có búp non và mặt dưới lá.")
    elif bud_level == "Không có hoặc rất ít":
        recommendations.append("Quan sát lại các lứa búp mới khi chúng xuất hiện.")

    if ventilation == "Rậm rạp, khuất gió":
        recommendations.append(
            "Kiểm tra thêm phần tán bên trong và các khu vực khuất gió."
        )
    recommendations.append(
        "Không phun thuốc chỉ dựa trên mức nguy cơ thời tiết; tham khảo cán bộ kỹ thuật "
        "trước khi chọn biện pháp xử lý."
    )

    return {
        "risk_label": risk_label,
        "weather_factors": weather_factors,
        "field_summary": field_summary,
        "favorable_conditions": favorable_conditions,
        "conclusion": conclusion,
        "alert": alert,
        "recommendations": recommendations,
        "reminder": (
            "Trong lần có mặt tiếp theo tại đồi chè, hãy kiểm tra búp chè và mặt dưới lá non. "
            "Nếu phát hiện dấu hiệu bất thường, nên nhờ người có chuyên môn xác minh."
        ),
    }
