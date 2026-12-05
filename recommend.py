import math


def khuyen_nghi(
    risk,
    giai_doan="Chưa xác định",
    thien_dich="Không xác định",
):
    """Return scenario-specific field actions."""
    recommendations = []
    if risk in {3, 4}:
        recommendations.append(
            "Kiểm tra ngay mật độ thực tế rầy trên búp; nếu vượt ngưỡng 3-5 con/búp, "
            "phun trừ bằng thuốc đặc trị có tính chọn lọc và tuân thủ thời gian cách ly trước khi hái."
        )
    elif risk == 2:
        recommendations.append(
            "Tăng cường thăm vườn và kiểm tra mặt dưới lá non, búp non 2-3 ngày/lần để đếm mật độ rầy."
        )
        recommendations.append("Ưu tiên dùng bẫy dính vàng hoặc chế phẩm sinh học.")
    elif risk == 1:
        recommendations.append("Rầy phát triển chậm; tiếp tục theo dõi định kỳ và chăm sóc bón phân bình thường.")
    else:
        recommendations.append(
            "Không phun thuốc hóa học; dọn cỏ dại, tỉa tán thông thoáng để triệt tiêu nơi rầy trú ẩn."
        )

    if giai_doan == "Đang ra búp và lá non":
        recommendations.append("Ưu tiên kiểm tra búp mới và mặt dưới lá non.")
    elif giai_doan == "Vừa thu hoạch":
        recommendations.append("Theo dõi lứa búp mới hình thành sau thu hoạch.")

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
    recent_weather_summary=None,
    enemy_density="Không xác định",
):
    """Summarize final post-processed risk and generate scenario-based actions."""
    risk_labels = {
        0: "Rất thấp",
        1: "Thấp",
        2: "Trung bình",
        3: "Cao",
        4: "Rất cao",
    }
    if risk not in risk_labels:
        raise ValueError("Nhãn nguy cơ phải nằm trong khoảng 0 đến 4.")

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
    if enemy_density not in {"Thấp", "Trung bình", "Cao", "Nhiều", "Không xác định"}:
        raise ValueError("Mật độ thiên địch không hợp lệ.")

    history_comment = None
    history_rain_observation = None
    history_days = 0
    history_rainfall = 0.0
    if recent_weather_summary is not None:
        try:
            history_days = int(recent_weather_summary["days_count"])
            history_rainy_days = int(recent_weather_summary["rainy_days"])
            history_temperature = float(recent_weather_summary["mean_temperature"])
            history_humidity = float(recent_weather_summary["mean_humidity"])
            history_rainfall = float(recent_weather_summary["total_rainfall"])
            history_comment = str(recent_weather_summary["comment"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Tóm tắt thời tiết 7 ngày không hợp lệ.") from exc
        if (
            not 1 <= history_days <= 7
            or not 0 <= history_rainy_days <= history_days
            or not all(
                math.isfinite(value)
                for value in (history_temperature, history_humidity, history_rainfall)
            )
            or not -50 <= history_temperature <= 65
            or not 0 <= history_humidity <= 100
            or history_rainfall < 0
            or not history_comment
        ):
            raise ValueError("Tóm tắt thời tiết 7 ngày nằm ngoài phạm vi hợp lệ.")
        if history_rainy_days == 0:
            history_rain_observation = "không ghi nhận mưa trong các ngày có dữ liệu"
        elif history_rainy_days == history_days:
            history_rain_observation = "ghi nhận mưa trong tất cả các ngày có dữ liệu"
        else:
            history_rain_observation = (
                f"ghi nhận mưa trong {history_rainy_days}/{history_days} ngày có dữ liệu"
            )

    risk_label = risk_labels[risk]
    temperature, humidity, rainfall = weather_values
    weather_factors = [
        f"Nhiệt độ trung bình: {temperature:.1f} °C.",
        f"Độ ẩm không khí: {humidity:.0f}%.",
        f"Lượng mưa: {rainfall:.1f} mm.",
    ]
    if history_comment:
        weather_factors.append(f"Thời tiết 7 ngày từ Open-Meteo: {history_comment}")
    else:
        weather_factors.append(
            f"Diễn biến thời tiết 7 ngày gần đây do người dùng chọn: {recent_weather}."
        )

    field_summary = [
        f"Tuổi cây chè: {age_years} năm." if age_years is not None else "Tuổi cây chè: chưa xác định.",
        f"Giai đoạn sinh trưởng: {growth_stage}.",
        f"Mức độ xuất hiện búp non: {bud_level}.",
        f"Độ thông thoáng: {ventilation}.",
        f"Tình trạng thiên địch: {enemies_status}.",
        f"Mật độ thiên địch: {enemy_density}.",
    ]
    if enemies_status == "Có phát hiện":
        field_summary.append(f"Loài thiên địch đã chọn: {', '.join(enemy_species)}.")

    favorable_conditions = [
        f"Tổ hợp dữ liệu đầu vào được đánh giá ở mức nguy cơ {risk_label.lower()} "
        "sau khi kết hợp thời tiết và tình trạng sinh trưởng của chè.",
    ]
    if history_comment:
        favorable_conditions.append(
            f"{history_comment} Đây là dữ liệu bổ sung và được kết hợp vào phần đánh giá."
        )
    else:
        favorable_conditions.append(
            f"Diễn biến 7 ngày gần đây do người dùng chọn: {recent_weather}. "
            "Đây là thông tin tham chiếu bổ sung."
        )
    if bud_level in {
        "Một số búp non",
        "Nhiều búp non",
    }:
        favorable_conditions.append(
            "Đồi chè đang có búp non/lá non kết hợp thời tiết hiện tại là yếu tố trực tiếp "
            "quyết định mức độ cảnh báo nguy cơ."
        )
    elif bud_level == "Không có hoặc rất ít":
        favorable_conditions.append(
            "Cây không có búp non hoặc lá non: quy tắc cứng giữ mức cảnh báo ở Rất thấp hoặc Thấp "
            "dù thời tiết hiện tại có thể ấm và ẩm."
        )
    if ventilation == "Rậm rạp, khuất gió":
        favorable_conditions.append(
            "Tán rậm và khuất gió là khu vực nên kiểm tra kỹ hơn; không được dùng riêng yếu tố "
            "này để kết luận nguy cơ tăng."
        )
    if enemies_status == "Có phát hiện":
        if enemy_density in {"Cao", "Nhiều"}:
            favorable_conditions.append(
                "Mật độ thiên địch cao được xem là yếu tố bổ trợ có thể giảm một bậc cảnh báo."
            )
        elif enemy_density in {"Thấp", "Trung bình"}:
            favorable_conditions.append(
                "Có xuất hiện thiên địch nhưng mật độ còn thấp hoặc ở mức trung bình, "
                "chưa đủ kìm hãm rầy."
            )
        else:
            favorable_conditions.append(
                "Có xuất hiện thiên địch nhưng mật độ chưa rõ, chưa đủ căn cứ để giảm mức cảnh báo."
            )
    elif enemies_status == "Chưa phát hiện":
        favorable_conditions.append(
            "Chưa ghi nhận thiên địch trong lần quan sát này; không suy ra chúng vắng mặt."
        )
    else:
        favorable_conditions.append(
            "Chưa xác định được tình trạng thiên địch; không suy đoán dựa trên thời điểm trong năm."
        )

    has_bud = bud_level in {"Một số búp non", "Nhiều búp non"}
    favorable_weather = 20 <= temperature <= 30 and humidity > 80
    adverse_weather = temperature < 15 or humidity < 60
    no_shoot = bud_level == "Không có hoặc rất ít"

    if risk in {3, 4}:
        alert = (
            f"Mức cảnh báo {risk_label.upper()}: điều kiện búp non và thời tiết ấm ẩm tạo nguy cơ bùng phát dịch."
        )
    elif risk == 2:
        alert = f"Mức cảnh báo {risk_label.upper()}: cần theo dõi sát tình hình phát sinh."
    elif risk == 1:
        alert = f"Mức cảnh báo {risk_label.upper()}: rầy phát triển chậm trong điều kiện hiện tại."
    else:
        alert = f"Mức cảnh báo {risk_label.upper()}: cây chưa có điều kiện thuận lợi để rầy phát sinh mạnh."

    if no_shoot:
        conclusion = (
            f"Nguy cơ bùng phát rầy xanh đang ở mức {risk_label.upper()} do cây đang ngưng ra "
            "búp non hoặc lá non, nên rầy không có nguồn thức ăn phù hợp."
        )
    elif has_bud and adverse_weather:
        conclusion = (
            f"Nguy cơ bùng phát rầy xanh đang ở mức {risk_label.upper()} do cây có búp non "
            "nhưng thời tiết quá lạnh hoặc khô hạn khiến rầy phát triển chậm."
        )
    elif has_bud and favorable_weather:
        conclusion = (
            f"Nguy cơ bùng phát rầy xanh đang ở mức {risk_label.upper()} do đồi chè đang ra "
            "búp non/lá non đúng giai đoạn thời tiết ấm ẩm thuận lợi."
        )
    else:
        conclusion = (
            f"Nguy cơ bùng phát rầy xanh đang ở mức {risk_label.upper()} dựa trên tổ hợp "
            "thời tiết, giai đoạn sinh trưởng, búp non, tuổi cây và thiên địch."
        )
    if history_comment:
        if favorable_weather:
            weather_assessment = "khá thuận lợi"
        elif adverse_weather:
            weather_assessment = "bất lợi"
        else:
            weather_assessment = "ở mức trung bình"
        conclusion += (
            f" Dữ liệu 7 ngày gần nhất ghi nhận thời tiết {weather_assessment} cho rầy "
            f"với nhiệt độ trung bình {history_temperature:.1f}°C, độ ẩm "
            f"{history_humidity:.1f}% và có mưa rải rác {history_rainy_days}/{history_days} ngày "
            f"(tổng lượng mưa {history_rainfall:.1f} mm)."
        )
    if enemy_density in {"Cao", "Nhiều"}:
        conclusion += (
            " Tuy nhiên, vườn đang có mật độ thiên địch cao, giúp kìm hãm bớt tốc độ sinh sôi của rầy."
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
    if history_comment:
        if history_rainfall == 0:
            recommendations.append(
                "Không ghi nhận mưa trong dữ liệu 7 ngày; khi kiểm tra, đối chiếu độ ẩm đất "
                "thực tế và không suy ra khô hạn chỉ từ số liệu khí tượng."
            )
        else:
            recommendations.append(
                f"Đối chiếu tổng lượng mưa {history_rainfall:.1f} mm trong {history_days} ngày "
                "với độ ẩm đất và khả năng thoát nước thực tế tại đồi chè."
            )

    recommendations = list(dict.fromkeys(recommendations))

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
