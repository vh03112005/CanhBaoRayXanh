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


def phan_tich_dau_vao(
    risk,
    *,
    age_years,
    growth_stage,
    bud_level,
    ventilation,
    enemies_status,
    enemy_species,
    recent_weather,
    observed_nymph,
    observed_adult,
    leaf_curl,
    leaf_edge_discoloration,
):
    """Combine the weather-model label with field observations without changing it."""
    risk_labels = {0: "Thấp", 1: "Trung bình", 2: "Cao"}
    if risk not in risk_labels:
        raise ValueError("Nhãn nguy cơ phải là 0, 1 hoặc 2.")

    observation_values = {
        "rầy xanh non": observed_nymph,
        "rầy xanh trưởng thành": observed_adult,
        "lá non cong hoặc biến dạng": leaf_curl,
        "mép lá vàng hoặc nâu": leaf_edge_discoloration,
    }
    valid_observations = {"Có quan sát thấy", "Chưa quan sát thấy", "Không xác định"}
    if any(value not in valid_observations for value in observation_values.values()):
        raise ValueError("Trạng thái quan sát không hợp lệ.")
    if enemies_status not in {"Có phát hiện", "Chưa phát hiện", "Không xác định"}:
        raise ValueError("Trạng thái thiên địch không hợp lệ.")
    if enemies_status == "Có phát hiện" and not enemy_species:
        raise ValueError("Hãy chọn loài thiên địch hoặc chọn “Không rõ loài”.")

    insect_observed = observed_nymph == "Có quan sát thấy" or observed_adult == "Có quan sát thấy"
    leaf_signs = [
        name
        for name, value in observation_values.items()
        if name.startswith("lá ") or name.startswith("mép lá")
        if value == "Có quan sát thấy"
    ]
    unknown_observations = any(
        value == "Không xác định" for value in observation_values.values()
    )
    if insect_observed:
        detection_status = "Nghi ngờ rầy xanh xuất hiện"
        detection_detail = (
            "Người dùng ghi nhận có đối tượng nghi là rầy xanh; cần xác minh trực tiếp."
        )
    elif unknown_observations or leaf_signs:
        detection_status = "Chưa đủ thông tin để đánh giá"
        detection_detail = (
            "Có dấu hiệu lá bất thường nhưng chưa xác định nguyên nhân."
            if leaf_signs
            else "Một số dấu hiệu chưa được xác định; không thể kết luận đồi chè không có rầy."
        )
    else:
        detection_status = "Chưa ghi nhận dấu hiệu"
        detection_detail = (
            "Chỉ mô tả các dấu hiệu được kiểm tra trong lần quan sát này; không khẳng định "
            "rầy xanh hoàn toàn không có."
        )

    field_summary = []
    field_summary.append(
        f"Tuổi cây chè: {age_years} năm."
        if age_years is not None
        else "Tuổi cây chè: chưa xác định."
    )
    field_summary.extend(
        [
            f"Giai đoạn sinh trưởng: {growth_stage}.",
            f"Mức độ búp non: {bud_level}.",
            f"Độ thông thoáng: {ventilation}.",
            f"Thiên địch: {enemies_status}.",
        ]
    )
    if enemies_status == "Có phát hiện" and enemy_species:
        field_summary.append(f"Loài thiên địch đã chọn: {', '.join(enemy_species)}.")
    field_summary.extend(
        f"{name.capitalize()}: {value.lower()}."
        for name, value in observation_values.items()
    )

    risk_label = risk_labels[risk]
    if insect_observed:
        conclusion = (
            f"Mô hình thời tiết đánh giá nguy cơ {risk_label.lower()}. "
            "Bạn ghi nhận đối tượng nghi là rầy xanh; cần kiểm tra và xác minh thực tế. "
            "Kết quả mô hình thời tiết không xác nhận hay phủ định quan sát này."
        )
    elif leaf_signs:
        conclusion = (
            f"Mô hình thời tiết đánh giá nguy cơ {risk_label.lower()}. "
            "Có ghi nhận dấu hiệu bất thường trên lá, nhưng dấu hiệu này có thể do nhiều nguyên nhân "
            "và chưa đủ để kết luận có rầy xanh."
        )
    elif unknown_observations:
        conclusion = (
            f"Mô hình thời tiết đánh giá nguy cơ {risk_label.lower()}. "
            "Một số dấu hiệu chưa được xác định nên chưa thể kết luận về tình trạng rầy xanh "
            "tại đồi chè."
        )
    else:
        conclusion = (
            f"Mô hình thời tiết đánh giá nguy cơ {risk_label.lower()}. "
            "Trong lần quan sát này chưa ghi nhận các dấu hiệu đã chọn; điều đó không khẳng định "
            "rầy xanh hoàn toàn không có tại đồi chè."
        )

    alerts = []
    if insect_observed:
        alerts.append(
            "Bạn ghi nhận đối tượng nghi là rầy xanh; cần xác minh trực tiếp. Ảnh minh họa "
            "và dự báo không thay thế việc nhận dạng."
        )
    if leaf_signs:
        alerts.append(
            "Có dấu hiệu bất thường trên lá; cần kiểm tra nguyên nhân, không thể kết luận "
            "đó là tác hại của rầy xanh."
        )
    if unknown_observations and not insect_observed:
        alerts.append(
            "Một số dấu hiệu chưa được xác định; không thể dùng lần quan sát này để kết luận "
            "rầy xanh không có mặt."
        )
    if risk == 2:
        alerts.append(
            "Mô hình thời tiết cho nguy cơ cao. Điều này không có nghĩa rầy xanh "
            "đã xuất hiện."
        )
    elif risk == 1:
        alerts.append(
            "Mô hình thời tiết cho nguy cơ trung bình; nên chú ý kiểm tra đồi chè."
        )
    elif not insect_observed and not leaf_signs and not unknown_observations:
        alerts.append(
            "Mô hình thời tiết cho nguy cơ thấp; vẫn cần căn cứ vào quan sát thực tế tại đồi chè."
        )

    recommendations = khuyen_nghi(risk, growth_stage, enemies_status)
    if bud_level == "Nhiều búp non":
        recommendations.append("Ưu tiên kiểm tra các búp non và mặt dưới lá non.")
    elif bud_level == "Một số búp non":
        recommendations.append("Kiểm tra các vị trí đang có búp non và mặt dưới lá non.")
    elif bud_level == "Không có hoặc rất ít":
        recommendations.append("Quan sát lại các lứa búp mới khi chúng xuất hiện.")

    if ventilation == "Rậm rạp, khuất gió":
        recommendations.append(
            "Quan sát thêm các phần tán bên trong và khu vực khuất gió; đây là vị trí cần kiểm tra, "
            "không phải bằng chứng có rầy."
        )

    if enemies_status == "Có phát hiện":
        recommendations.append(
            "Giữ gìn thiên địch đã quan sát và tránh tác động không cần thiết; không suy ra mật độ "
            "chỉ từ việc có hoặc không có ghi nhận."
        )

    if leaf_signs:
        recommendations.append(
            "Kiểm tra thêm độ ẩm, dinh dưỡng, bệnh lá và tác động cơ học; không quy nguyên nhân "
            "dấu hiệu lá cho rầy xanh nếu chưa xác minh."
        )

    if insect_observed:
        recommendations.append(
            "Ghi lại vị trí quan sát, chụp ảnh rõ nếu có thể và nhờ cán bộ kỹ thuật xác minh "
            "trước khi chọn biện pháp xử lý."
        )
    elif risk == 2 or risk == 1:
        recommendations.append(
            "Tăng cường kiểm tra búp chè và mặt dưới lá non trong lần thăm đồi chè gần nhất."
        )
    else:
        recommendations.append(
            "Tiếp tục kiểm tra định kỳ; nếu phát hiện dấu hiệu mới, hãy đánh giá lại."
        )

    weather_context = f"Diễn biến thời tiết 7 ngày gần đây do người dùng chọn: {recent_weather}."
    return {
        "risk_label": risk_label,
        "detection_status": detection_status,
        "detection_detail": detection_detail,
        "field_summary": field_summary,
        "weather_context": weather_context,
        "conclusion": conclusion,
        "alerts": alerts,
        "recommendations": recommendations,
        "reminder": (
            "Hãy kiểm tra búp chè và mặt dưới lá non trong lần có mặt tiếp theo tại đồi chè. "
            "Nếu ghi nhận côn trùng hoặc dấu hiệu bất thường, nên nhờ người có chuyên môn xác minh."
        ),
    }
