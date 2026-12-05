import base64
from datetime import date, datetime
import json
import math
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components

from predict import du_doan
from recommend import phan_tich_dau_vao
from weather import lay_thoi_tiet


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OBSERVATION_OPTIONS = [
    "Có quan sát thấy",
    "Chưa quan sát thấy",
    "Không xác định",
]
ENEMIES = ["Nhện bắt mồi", "Bọ rùa", "Ong ký sinh", "Bọ cánh lưới", "Không rõ loài"]
RISK_DETAILS = {
    0: ("Thấp", "low", "#237b42"),
    1: ("Trung bình", "medium", "#a76b07"),
    2: ("Cao", "high", "#b63c32"),
}
IMAGE_SOURCES = json.loads((ASSETS / "image_sources.json").read_text(encoding="utf-8"))

st.set_page_config(
    page_title="Cảnh báo sớm rầy xanh trên cây chè",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

chon_vi_tri_gps = components.declare_component(
    "gps_location_picker",
    path=str(ROOT / "components" / "geolocation"),
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');
    :root {
      color-scheme: light;
      --green: #2e7d32;
      --green-dark: #174b2c;
      --mint: #eaf3e9;
      --canvas: #f4f7f3;
      --ink: #1c3023;
      --muted: #647568;
      --line: #e2eae1;
    }
    html, body, [class*="css"] { font-family: "Be Vietnam Pro", Inter, sans-serif; }
    .stApp, [data-testid="stAppViewContainer"] { background:var(--canvas); color:var(--ink); }
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
    [data-testid="stToolbar"], [data-testid="stDecoration"], .stAppDeployButton,
    footer, [data-testid="stHeader"] { display:none !important; }
    .block-container { max-width:1180px; padding:1.2rem 1.5rem 2.5rem; }
    h1, h2, h3, h4 { color:var(--green-dark); letter-spacing:-.025em; }
    h1 { font-size:clamp(1.7rem, 3.2vw, 2.45rem); }
    h2 { font-size:1.3rem; }
    p, label { line-height:1.55; }
    .hero {
      min-height:250px; display:flex; flex-direction:column; justify-content:flex-end;
      padding:28px 34px; margin:0 0 8px; border-radius:20px; overflow:hidden;
      color:#fff; background-color:#244d32; background-size:cover;
      background-position:center 55%; box-shadow:0 10px 28px rgba(27,65,39,.14);
    }
    .hero .eyebrow { color:#e4f0dc; font-size:.75rem; font-weight:700; letter-spacing:.12em; }
    .hero h1 { color:#fff; margin:.45rem 0 .4rem; max-width:800px; line-height:1.18; }
    .hero p { color:#f0f7ed; max-width:750px; margin:0; }
    .brand-lockup { display:flex; align-items:center; gap:9px; margin-bottom:.45rem; color:#fff; font-size:.9rem; font-weight:800; letter-spacing:.04em; }
    .brand-mark { width:27px; height:27px; display:grid; place-items:center; border-radius:9px; background:rgba(255,255,255,.17); }
    .brand-mark svg { width:17px; height:17px; }
    .hero-credit { color:#eaf1e9; font-size:.72rem; margin:.65rem 0 1.1rem; }
    .step-title { display:flex; align-items:center; gap:11px; margin:.1rem 0 .8rem; }
    .step-number {
      width:32px; height:32px; display:grid; place-items:center; border-radius:10px;
      background:#e5f1e4; color:#236a30; font-weight:800;
    }
    .step-title h2 { margin:0; }
    [data-testid="stVerticalBlockBorderWrapper"] {
      border:1px solid var(--line); border-radius:16px; background:#fff;
      box-shadow:0 4px 16px rgba(28,48,35,.035);
    }
    [data-testid="stMetric"] {
      min-height:96px; padding:14px 16px; border:1px solid var(--line);
      border-radius:13px; background:#fff;
    }
    [data-testid="stMetricLabel"] { color:var(--muted); font-size:.8rem; }
    [data-testid="stMetricValue"] { color:var(--green-dark); font-weight:750; }
    [data-testid="stNumberInput"] input, [data-testid="stSelectbox"] [role="combobox"] {
      border-radius:10px;
    }
    .stButton > button {
      min-height:46px; border-radius:11px; font-weight:700;
      transition:transform .15s ease, box-shadow .15s ease;
    }
    .stButton > button[kind="primary"] {
      color:#fff; border-color:var(--green); background:var(--green);
      box-shadow:0 5px 13px rgba(46,125,50,.17);
    }
    .stButton > button[kind="primary"]:hover {
      color:#fff; border-color:#256b29; background:#256b29; transform:translateY(-1px);
    }
    .main-analysis-button button { min-height:60px; font-size:1.02rem; letter-spacing:.015em; }
    .risk-card {
      min-height:150px; padding:22px; border:1px solid; border-radius:16px;
      background:#fff; box-shadow:0 4px 16px rgba(28,48,35,.04);
    }
    .risk-card .label { color:var(--muted); font-size:.82rem; font-weight:600; }
    .risk-card .value { margin:.55rem 0; font-size:clamp(1.35rem,3vw,2rem); font-weight:800; }
    .risk-card .detail { color:var(--muted); font-size:.82rem; }
    .risk-card.low { color:#237b42; border-color:#cfe4d2; background:#f5fbf4; }
    .risk-card.medium { color:#98630c; border-color:#efdfb9; background:#fffaf0; }
    .risk-card.high { color:#ad392f; border-color:#f0d2cd; background:#fff6f4; }
    .detection-card {
      min-height:150px; padding:22px; border:1px solid #dfe8de; border-radius:16px;
      background:#fff;
    }
    .detection-card .label { color:var(--muted); font-size:.82rem; font-weight:600; }
    .detection-card .value { margin:.55rem 0; color:var(--green-dark); font-size:1.2rem; font-weight:800; }
    .detection-card .detail { color:var(--muted); font-size:.82rem; }
    .detection-card.high { border-color:#f0d2cd; background:#fff6f4; }
    .detection-card.high .value { color:#ad392f; }
    .detection-card.medium { border-color:#efdfb9; background:#fffaf0; }
    .detection-card.medium .value { color:#98630c; }
    .result-alert {
      margin:.75rem 0; padding:13px 15px; border-radius:12px;
      background:#edf5eb; border:1px solid #d4e5d0; color:#315d35;
    }
    .result-alert.medium { background:#fff7e8; border-color:#f0dfb8; color:#805516; }
    .result-alert.high { background:#fff0ed; border-color:#f1d0c9; color:#87392e; }
    .field-summary {
      display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:9px;
      padding:0; margin:.35rem 0 0; list-style:none;
    }
    .field-summary li {
      padding:10px 12px; border:1px solid var(--line); border-radius:10px;
      background:#fbfcfa; color:var(--ink); font-size:.86rem;
    }
    .reference-card {
      height:100%; overflow:hidden; border:1px solid var(--line); border-radius:13px;
      background:#fff; padding:10px;
    }
    .reference-title { color:var(--green-dark); font-size:.9rem; font-weight:750; margin:.3rem 0; }
    .reference-caption { color:var(--muted); font-size:.75rem; line-height:1.45; }
    .source-note { color:var(--muted); font-size:.7rem; }
    .model-note {
      margin:1rem 0; padding:14px 16px; border:1px solid #dce8d9;
      border-left:4px solid var(--green); border-radius:11px; background:#f7fbf6;
      color:#435b48; font-size:.82rem; line-height:1.6;
    }
    .footer-note { margin-top:1.5rem; color:#66766a; font-size:.78rem; text-align:center; }
    @media (max-width:700px) {
      .block-container { padding:.65rem .72rem 1.3rem; }
      .hero { min-height:215px; padding:20px; border-radius:15px; }
      .field-summary { grid-template-columns:1fr; }
    }
    @media (max-width:640px) {
      [data-testid="stHorizontalBlock"] { flex-wrap:wrap!important; row-gap:.7rem; }
      main [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex:1 1 100%!important; width:100%!important; min-width:100%!important;
      }
      main [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has([data-testid="stMetric"]) {
        flex:1 1 calc(50% - .5rem)!important; width:calc(50% - .5rem)!important;
        min-width:calc(50% - .5rem)!important;
      }
      .reference-gallery [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex:1 1 calc(50% - .5rem)!important; width:calc(50% - .5rem)!important;
        min-width:calc(50% - .5rem)!important;
      }
      .main-analysis-button button { min-height:58px; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _anh_data_uri(filename):
    image_path = ASSETS / filename
    content = base64.b64encode(image_path.read_bytes()).decode("ascii")
    suffix = image_path.suffix.lower()
    media_type = "image/png" if suffix == ".png" else "image/jpeg"
    return f"data:{media_type};base64,{content}"


def _hien_thi_nguon_anh(filename):
    metadata = IMAGE_SOURCES[filename]
    st.markdown(
        f'<div class="source-note">Ảnh: <a href="{metadata["source"]}" target="_blank">'
        f'{metadata["credit"]}</a> · <a href="{metadata["license_url"]}" target="_blank">'
        f'{metadata["license"]}</a></div>',
        unsafe_allow_html=True,
    )


def _hien_thi_anh_tham_khao(filename, title, caption):
    with st.container(border=True):
        st.image(str(ASSETS / filename), width="stretch")
        st.markdown(f'<div class="reference-title">{title}</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="reference-caption">{caption}</div>', unsafe_allow_html=True
        )
        _hien_thi_nguon_anh(filename)


def _gia_tri_thoi_tiet_hop_le(values):
    if values is None or len(values) != 3:
        return False
    try:
        temperature, humidity, rainfall = (float(value) for value in values)
    except (TypeError, ValueError):
        return False
    return (
        all(math.isfinite(value) for value in (temperature, humidity, rainfall))
        and -50 <= temperature <= 65
        and 0 <= humidity <= 100
        and rainfall >= 0
    )


def _lay_thoi_tiet_qua_gps():
    gps_result = chon_vi_tri_gps(key="gps_location_picker", default=None)
    if not isinstance(gps_result, dict) or not gps_result.get("request_id"):
        return

    request_id = str(gps_result["request_id"])
    if st.session_state.get("gps_handled_request") == request_id:
        return

    st.session_state["gps_handled_request"] = request_id
    st.session_state.pop("gps_weather", None)
    if gps_result.get("status") != "success":
        st.session_state["gps_weather_error"] = gps_result.get(
            "message", "Không lấy được vị trí từ thiết bị."
        )
        return

    try:
        latitude = float(gps_result["latitude"])
        longitude = float(gps_result["longitude"])
        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            raise ValueError("Thiết bị trả về tọa độ không hợp lệ.")
        with st.spinner("Đang lấy dự báo thời tiết theo vị trí bạn đã cho phép..."):
            forecast = lay_thoi_tiet(latitude, longitude)
        today = date.today().isoformat()
        matching = forecast[forecast["date"].astype(str).str[:10] == today]
        if matching.empty:
            raise ValueError("Open-Meteo chưa trả về dự báo cho hôm nay.")
        row = matching.iloc[0]
        values = (
            row["temperature_mean"],
            row["humidity"],
            row["rainfall"],
        )
        if not _gia_tri_thoi_tiet_hop_le(values):
            raise ValueError("Dữ liệu thời tiết nhận được chưa đầy đủ hoặc không hợp lệ.")
        st.session_state["gps_weather"] = {
            "request_id": request_id,
            "date": today,
            "fetched_at": datetime.now().astimezone().isoformat(timespec="minutes"),
            "values": tuple(float(value) for value in values),
        }
        st.session_state.pop("gps_weather_error", None)
    except (KeyError, TypeError, ValueError, requests.RequestException) as exc:
        st.session_state["gps_weather_error"] = (
            f"Không lấy được thời tiết theo vị trí: {exc} "
            "Bạn vẫn có thể chuyển sang nhập thủ công."
        )


def _nhap_thoi_tiet_thu_cong():
    st.caption("Nhập số liệu bạn đang có; các ô bắt đầu để trống, không dùng dữ liệu mẫu.")
    columns = st.columns(3)
    temperature = columns[0].number_input(
        "Nhiệt độ trung bình (°C)",
        min_value=-50.0,
        max_value=65.0,
        value=None,
        step=0.5,
        key="manual_temperature",
    )
    humidity = columns[1].number_input(
        "Độ ẩm không khí (%)",
        min_value=0.0,
        max_value=100.0,
        value=None,
        step=1.0,
        key="manual_humidity",
    )
    rainfall = columns[2].number_input(
        "Lượng mưa trong ngày (mm)",
        min_value=0.0,
        max_value=5000.0,
        value=None,
        step=0.1,
        key="manual_rainfall",
    )
    if temperature is None or humidity is None or rainfall is None:
        return None
    return float(temperature), float(humidity), float(rainfall)


def _tao_chu_ky_du_lieu(*values):
    return tuple(values)


def _hien_thi_ket_qua(result, signature):
    if result["signature"] != signature:
        st.info("Thông tin đã thay đổi. Hãy nhấn “PHÂN TÍCH VÀ CẢNH BÁO” để cập nhật kết quả.")
        return

    risk_label, risk_style, _ = RISK_DETAILS[result["risk"]]
    output = result["analysis"]
    st.markdown("## Kết quả đánh giá đồi chè")
    risk_column, detection_column = st.columns(2)
    with risk_column:
        st.markdown(
            f'<div class="risk-card {risk_style}"><div class="label">'
            "MỨC NGUY CƠ THEO THỜI TIẾT · RANDOM FOREST</div>"
            f'<div class="value">NGUY CƠ {risk_label.upper()}</div>'
            '<div class="detail">Nhãn do mô hình phân loại từ nhiệt độ, độ ẩm và lượng mưa.</div></div>',
            unsafe_allow_html=True,
        )
    with detection_column:
        detection_style = (
            "high"
            if output["detection_status"] == "Nghi ngờ rầy xanh xuất hiện"
            else "medium"
            if output["detection_status"] == "Chưa đủ thông tin để đánh giá"
            else ""
        )
        st.markdown(
            f'<div class="detection-card {detection_style}"><div class="label">KẾT QUẢ HỖ TRỢ PHÁT HIỆN</div>'
            f'<div class="value">{output["detection_status"]}</div>'
            f'<div class="detail">{output["detection_detail"]} Hệ thống không nhận dạng ảnh.</div></div>',
            unsafe_allow_html=True,
        )

    for alert in output["alerts"]:
        if "nguy cơ cao" in alert or "nghi là rầy xanh" in alert or "bất thường trên lá" in alert:
            alert_class = "high"
        elif "trung bình" in alert or "chưa được xác định" in alert:
            alert_class = "medium"
        else:
            alert_class = ""
        st.markdown(
            f'<div class="result-alert {alert_class}"><strong>Nhắc nhở</strong> · {alert}</div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Điều kiện thời tiết")
    weather_columns = st.columns(4)
    for column, label, value in zip(
        weather_columns,
        ("Nhiệt độ trung bình", "Độ ẩm không khí", "Lượng mưa", "Nguồn dữ liệu"),
        (
            f'{result["weather"][0]:.1f} °C',
            f'{result["weather"][1]:.0f}%',
            f'{result["weather"][2]:.1f} mm',
            result["weather_source"],
        ),
    ):
        column.metric(label, value)
    st.caption(output["weather_context"])

    st.markdown("### Tình trạng thực tế bạn đã nhập")
    st.markdown(
        '<ul class="field-summary">'
        + "".join(f"<li>{item}</li>" for item in output["field_summary"])
        + "</ul>",
        unsafe_allow_html=True,
    )

    st.markdown("### Kết luận tổng hợp")
    st.write(output["conclusion"])
    st.markdown("### Khuyến nghị")
    for recommendation in output["recommendations"]:
        st.markdown(f"- {recommendation}")
    st.info(output["reminder"])

    st.markdown(
        '<div class="model-note"><strong>Giới hạn mô hình:</strong> Random Forest hiện tại '
        "được huấn luyện bằng nhãn nguy cơ xây dựng theo quy tắc thời tiết, chưa được kiểm chứng "
        "đầy đủ bằng dữ liệu thực địa. Kết quả là nguy cơ theo thời tiết, không xác nhận rầy xanh "
        "đã xuất hiện; kết quả quan sát là thông tin do người dùng tự ghi nhận.</div>",
        unsafe_allow_html=True,
    )


st.markdown(
    f'<section class="hero" style="background-image:linear-gradient(90deg,rgba(15,54,31,.88),rgba(22,67,39,.48)),url({_anh_data_uri("tea_hills.jpg")})">'
    '<div class="brand-lockup"><span class="brand-mark"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 20A7 7 0 0 1 4 13c0-6 8-9 16-9 0 8-3 16-9 16Z"/><path d="M8 16c2-2 5-4 9-6"/></svg></span>CHÈ THÔNG MINH</div>'
    '<div class="eyebrow">HỖ TRỢ NGƯỜI TRỒNG CHÈ</div>'
    "<h1>XÂY DỰNG HỆ THỐNG HỖ TRỢ PHÁT HIỆN VÀ CẢNH BÁO SỚM "
    "NGUY CƠ RẦY XANH TRÊN CÂY CHÈ</h1>"
    "<p>Đánh giá điều kiện thời tiết cùng tình trạng cây chè bạn quan sát được. "
    "Dự báo không thay thế việc kiểm tra trực tiếp tại đồi chè.</p></section>",
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="hero-credit">Ảnh đồi chè tham khảo: '
    f'<a href="{IMAGE_SOURCES["tea_hills.jpg"]["source"]}" target="_blank">'
    f'{IMAGE_SOURCES["tea_hills.jpg"]["credit"]}</a> · '
    f'<a href="{IMAGE_SOURCES["tea_hills.jpg"]["license_url"]}" target="_blank">'
    f'{IMAGE_SOURCES["tea_hills.jpg"]["license"]}</a>. '
    "Ảnh chụp tại Sri Lanka, không đại diện cho một địa điểm ở Thái Nguyên.</div>",
    unsafe_allow_html=True,
)
st.caption("Ngày đánh giá: " + date.today().strftime("%d/%m/%Y"))
st.markdown(
    '<div class="model-note"><strong>Lưu ý về kết quả:</strong> Mô hình Random Forest hiện tại '
    "được huấn luyện bằng nhãn nguy cơ xây dựng theo quy tắc thời tiết, chưa được kiểm chứng đầy đủ "
    "bằng dữ liệu thực địa. Hệ thống tách riêng nguy cơ theo thời tiết và thông tin quan sát; "
    "không khẳng định rầy xanh đã xuất hiện chỉ từ dự báo.</div>",
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown(
        '<div class="step-title"><span class="step-number">1</span><h2>Thông tin thời tiết</h2></div>',
        unsafe_allow_html=True,
    )
    weather_mode = st.selectbox(
        "Chọn cách lấy thời tiết",
        ["Nhập thủ công", "Lấy theo vị trí của tôi"],
        key="weather_mode",
    )
    weather_source = "Nhập thủ công"
    weather_values = None
    if weather_mode == "Lấy theo vị trí của tôi":
        st.caption(
            "Chỉ khi bạn nhấn nút và cho phép định vị, thiết bị mới gửi vị trí để lấy dự báo "
            "hôm nay từ Open-Meteo. Hãy sử dụng chức năng này khi bạn đang có mặt tại đồi chè."
        )
        _lay_thoi_tiet_qua_gps()
        if st.session_state.get("gps_weather_error"):
            st.warning(st.session_state["gps_weather_error"])
        auto_weather = st.session_state.get("gps_weather")
        if auto_weather and auto_weather.get("date") != date.today().isoformat():
            st.session_state.pop("gps_weather", None)
            auto_weather = None
        if auto_weather:
            weather_values = auto_weather["values"]
            weather_source = "Open-Meteo"
            data_columns = st.columns(3)
            data_columns[0].metric("Nhiệt độ trung bình", f"{weather_values[0]:.1f} °C")
            data_columns[1].metric("Độ ẩm không khí", f"{weather_values[1]:.0f}%")
            data_columns[2].metric("Lượng mưa", f"{weather_values[2]:.1f} mm")
            st.caption(
                f"Dự báo cho ngày {date.fromisoformat(auto_weather['date']):%d/%m/%Y}; "
                f"lấy lúc {datetime.fromisoformat(auto_weather['fetched_at']):%H:%M}."
            )
        else:
            st.info("Chưa có dữ liệu thời tiết. Nếu không định vị được, hãy chọn nhập thủ công.")
    else:
        weather_values = _nhap_thoi_tiet_thu_cong()
    recent_weather = st.selectbox(
        "Diễn biến thời tiết trong 7 ngày gần đây",
        [
            "Nắng mưa xen kẽ",
            "Mưa lớn kéo dài",
            "Khô hạn",
            "Thời tiết khác",
            "Không xác định",
        ],
        index=4,
        key="recent_weather",
    )

with st.container(border=True):
    st.markdown(
        '<div class="step-title"><span class="step-number">2</span><h2>Tình trạng cây chè</h2></div>',
        unsafe_allow_html=True,
    )
    crop_age_mode = st.selectbox(
        "Tuổi cây chè",
        ["Không xác định", "Nhập số năm"],
        key="crop_age_mode",
    )
    crop_age = None
    if crop_age_mode == "Nhập số năm":
        crop_age = st.number_input(
            "Cây chè được trồng bao nhiêu năm?",
            min_value=0,
            max_value=200,
            value=None,
            step=1,
            key="crop_age_years",
        )
        if crop_age is not None:
            crop_age = int(crop_age)

    crop_columns = st.columns(2)
    growth_stage = crop_columns[0].selectbox(
        "Giai đoạn sinh trưởng",
        ["Vừa thu hoạch", "Đang ra búp và lá non", "Lá trưởng thành", "Không xác định"],
        index=3,
        key="growth_stage",
    )
    bud_level = crop_columns[1].selectbox(
        "Mức độ xuất hiện búp non",
        ["Không có hoặc rất ít", "Một số búp non", "Nhiều búp non", "Không xác định"],
        index=3,
        key="bud_level",
    )
    ventilation = st.selectbox(
        "Độ thông thoáng của đồi chè",
        ["Thông thoáng, có gió", "Rậm rạp, khuất gió", "Không xác định"],
        index=2,
        key="ventilation",
    )
    enemies_status = st.selectbox(
        "Tình trạng thiên địch",
        ["Có phát hiện", "Chưa phát hiện", "Không xác định"],
        index=2,
        key="enemies_status",
    )
    enemy_species = []
    if enemies_status == "Có phát hiện":
        enemy_species = st.multiselect(
            "Chọn loài bạn quan sát được (có thể chọn nhiều)",
            ENEMIES,
            key="enemy_species",
        )
        st.markdown("#### Hình ảnh nhận biết thiên địch")
        with st.container(key="enemy_reference_gallery"):
            enemy_columns = st.columns(4)
            references = [
                (
                    "predatory_mite.png",
                    "Nhện bắt mồi",
                    "Ảnh đại diện một loài nhện nhỏ thuộc họ Phytoseiidae.",
                ),
                (
                    "ladybird.jpg",
                    "Bọ rùa",
                    "Bọ rùa bảy chấm; một số loài ăn côn trùng nhỏ gây hại.",
                ),
                (
                    "parasitoid_wasp.jpg",
                    "Ong ký sinh",
                    "Ảnh đại diện ong ký sinh thuộc họ Ichneumonidae.",
                ),
                (
                    "green_lacewing.jpg",
                    "Bọ cánh lưới",
                    "Bọ cánh lưới xanh trưởng thành có cánh với gân dạng lưới.",
                ),
            ]
            for column, (filename, title, caption) in zip(enemy_columns, references):
                with column:
                    _hien_thi_anh_tham_khao(filename, title, caption)
        st.caption(
            "Ảnh chỉ hỗ trợ tham khảo hình dạng; không dùng để xác định mật độ thiên địch."
        )

with st.container(border=True):
    st.markdown(
        '<div class="step-title"><span class="step-number">3</span>'
        "<h2>Hỗ trợ phát hiện sớm</h2></div>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Quan sát búp chè và mặt dưới lá non. Nếu chưa kiểm tra hoặc chưa chắc chắn, "
        "hãy giữ lựa chọn “Không xác định”."
    )
    observation_columns = st.columns(2)
    with observation_columns[0]:
        _hien_thi_anh_tham_khao(
            "leafhopper_nymph.jpg",
            "Rầy xanh non",
            "Ảnh rầy non thuộc họ Cicadellidae để tham khảo hình dáng; ảnh không xác định "
            "riêng loài rầy xanh hại chè.",
        )
        observed_nymph = st.selectbox(
            "Bạn có quan sát thấy rầy xanh non không?",
            OBSERVATION_OPTIONS,
            index=2,
            key="observed_nymph",
        )
    with observation_columns[1]:
        _hien_thi_anh_tham_khao(
            "leafhopper_adult.jpg",
            "Rầy xanh trưởng thành",
            "Ảnh Empoasca onukii trưởng thành đang ăn trên lá chè; hãy đối chiếu trực tiếp "
            "và không chỉ dựa vào ảnh.",
        )
        observed_adult = st.selectbox(
            "Bạn có quan sát thấy rầy xanh trưởng thành không?",
            OBSERVATION_OPTIONS,
            index=2,
            key="observed_adult",
        )
    symptom_columns = st.columns(2)
    with symptom_columns[0]:
        _hien_thi_anh_tham_khao(
            "leaf_curl_peach.jpg",
            "Lá non cong hoặc biến dạng",
            "Ảnh triệu chứng cong lá trên cây đào, chỉ minh họa dạng bất thường; "
            "không phải ảnh chè và không chứng minh nguyên nhân là rầy.",
        )
        leaf_curl = st.selectbox(
            "Bạn có thấy lá non cong hoặc biến dạng không?",
            OBSERVATION_OPTIONS,
            index=2,
            key="leaf_curl",
        )
    with symptom_columns[1]:
        _hien_thi_anh_tham_khao(
            "leaf_edge_necrosis.jpg",
            "Mép lá chuyển vàng hoặc nâu",
            "Ảnh mép lá bị tổn thương do thiếu kali trên cây đậu, chỉ minh họa dạng dấu hiệu; "
            "không phải ảnh chè và không xác định nguyên nhân rầy xanh.",
        )
        leaf_edge_discoloration = st.selectbox(
            "Bạn có thấy mép lá chuyển vàng hoặc nâu không?",
            OBSERVATION_OPTIONS,
            index=2,
            key="leaf_edge_discoloration",
        )

st.markdown("### Phân tích nguy cơ")
st.caption(
    "Mô hình chỉ phân loại nguy cơ theo thời tiết. Tình trạng cây và quan sát thực tế "
    "được dùng để bổ sung kết luận, cảnh báo và khuyến nghị; không cộng trừ điểm mô hình."
)
st.markdown('<div class="main-analysis-button">', unsafe_allow_html=True)
analyze = st.button(
    "PHÂN TÍCH VÀ CẢNH BÁO",
    type="primary",
    key="run_analysis",
    width="stretch",
)
st.markdown("</div>", unsafe_allow_html=True)

signature = _tao_chu_ky_du_lieu(
    weather_source,
    tuple(weather_values) if weather_values else None,
    recent_weather,
    crop_age,
    growth_stage,
    bud_level,
    ventilation,
    enemies_status,
    tuple(enemy_species),
    observed_nymph,
    observed_adult,
    leaf_curl,
    leaf_edge_discoloration,
)

if analyze:
    if not _gia_tri_thoi_tiet_hop_le(weather_values):
        st.error("Hãy lấy thời tiết thành công hoặc nhập đủ ba số liệu hợp lệ trước khi phân tích.")
        st.session_state.pop("analysis_result", None)
    elif enemies_status == "Có phát hiện" and not enemy_species:
        st.error("Hãy chọn loài thiên địch đã thấy hoặc chọn “Không rõ loài”.")
        st.session_state.pop("analysis_result", None)
    else:
        try:
            risk = int(du_doan(*weather_values))
            if risk not in RISK_DETAILS:
                raise ValueError("Mô hình trả về nhãn nguy cơ không hợp lệ.")
            analysis = phan_tich_dau_vao(
                risk,
                age_years=crop_age,
                growth_stage=growth_stage,
                bud_level=bud_level,
                ventilation=ventilation,
                enemies_status=enemies_status,
                enemy_species=enemy_species,
                recent_weather=recent_weather,
                observed_nymph=observed_nymph,
                observed_adult=observed_adult,
                leaf_curl=leaf_curl,
                leaf_edge_discoloration=leaf_edge_discoloration,
            )
        except (TypeError, ValueError) as exc:
            st.error(f"Không thể phân tích dữ liệu: {exc}")
            st.session_state.pop("analysis_result", None)
        else:
            st.session_state["analysis_result"] = {
                "risk": risk,
                "weather": tuple(float(value) for value in weather_values),
                "weather_source": weather_source,
                "analysis": analysis,
                "signature": signature,
            }

result = st.session_state.get("analysis_result")
if result:
    _hien_thi_ket_qua(result, signature)

st.markdown(
    '<div class="footer-note">Công cụ hỗ trợ theo dõi và cảnh báo sớm. '
    "Hãy kiểm tra trực tiếp đồi chè và tham khảo cán bộ kỹ thuật khi cần xác minh.</div>",
    unsafe_allow_html=True,
)
