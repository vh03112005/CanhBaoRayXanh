from datetime import date, datetime
import math
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components

from predict import du_doan
from recommend import phan_tich_dau_vao
from weather import lay_thoi_tiet


ROOT = Path(__file__).resolve().parent
OBSERVATION_WEATHER_CHOICES = [
    "Nắng mưa xen kẽ",
    "Mưa lớn kéo dài",
    "Khô hạn",
    "Thời tiết khác",
    "Không xác định",
]
ENEMY_CHOICES = [
    "Nhện bắt mồi",
    "Bọ rùa",
    "Ong ký sinh",
    "Bọ cánh lưới",
    "Không rõ loài",
]
RISK_DETAILS = {
    0: ("Thấp", "low"),
    1: ("Trung bình", "medium"),
    2: ("Cao", "high"),
}

st.set_page_config(
    page_title="CHÈ THÔNG MINH | Cảnh báo nguy cơ rầy xanh",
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
      --green:#2e7d32; --green-dark:#174b2c; --canvas:#f4f7f3;
      --ink:#1c3023; --muted:#647568; --line:#e2eae1;
    }
    html, body, [class*="css"] { font-family:"Be Vietnam Pro",Inter,sans-serif; }
    .stApp, [data-testid="stAppViewContainer"] { background:var(--canvas); color:var(--ink); }
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
    [data-testid="stToolbar"], [data-testid="stDecoration"], .stAppDeployButton,
    footer, [data-testid="stHeader"] { display:none!important; }
    .block-container { max-width:1250px; padding:1.5rem 1.4rem 2.5rem; }
    h1, h2, h3 { color:var(--green-dark); letter-spacing:-.02em; }
    h1 { font-size:clamp(1.7rem,3vw,2.25rem); }
    h2 { font-size:1.25rem; }
    p, label { line-height:1.55; }
    .page-intro { max-width:880px; margin:-.5rem 0 1.2rem; color:var(--muted); }
    .section-heading { margin:0 0 .85rem; }
    .section-heading h2 { margin:0 0 .25rem; }
    .section-heading p { color:var(--muted); margin:0; font-size:.84rem; }
    [data-testid="stVerticalBlockBorderWrapper"] {
      border:1px solid var(--line); border-radius:15px; background:#fff;
      box-shadow:0 4px 16px rgba(28,48,35,.035);
    }
    [data-testid="stNumberInput"] input,
    [data-testid="stSelectbox"] [role="combobox"],
    [data-testid="stMultiSelect"] [role="combobox"] { border-radius:9px; }
    [data-testid="stMetric"] {
      min-height:88px; padding:13px 15px; border:1px solid var(--line);
      border-radius:12px; background:#fff;
    }
    [data-testid="stMetricLabel"] { color:var(--muted); font-size:.8rem; }
    [data-testid="stMetricValue"] { color:var(--green-dark); font-weight:750; }
    .stButton > button {
      min-height:46px; border-radius:10px; font-weight:700;
      transition:transform .15s ease, box-shadow .15s ease;
    }
    .stButton > button[kind="primary"] {
      color:#fff; border-color:var(--green); background:var(--green);
      box-shadow:0 5px 13px rgba(46,125,50,.16);
    }
    .stButton > button[kind="primary"]:hover {
      color:#fff; border-color:#256b29; background:#256b29; transform:translateY(-1px);
    }
    .analysis-button button { min-height:56px; font-size:1rem; letter-spacing:.01em; }
    .risk-card {
      padding:20px; border:1px solid; border-radius:14px; background:#fff;
    }
    .risk-card .eyebrow { color:var(--muted); font-size:.78rem; font-weight:650; }
    .risk-card .value { margin:.45rem 0; font-size:1.7rem; font-weight:800; }
    .risk-card .detail { color:var(--muted); font-size:.82rem; }
    .risk-card.low { color:#237b42; border-color:#cfe4d2; background:#f5fbf4; }
    .risk-card.medium { color:#98630c; border-color:#efdfb9; background:#fffaf0; }
    .risk-card.high { color:#ad392f; border-color:#f0d2cd; background:#fff6f4; }
    .notice {
      margin:.65rem 0; padding:13px 15px; border:1px solid #d5e5d1;
      border-radius:11px; background:#f3f8f1; color:#315d35; line-height:1.55;
    }
    .notice.medium { border-color:#efdfb9; background:#fff8e9; color:#805516; }
    .notice.high { border-color:#f1d0c9; background:#fff0ed; color:#87392e; }
    .model-note {
      margin:1rem 0 0; padding:13px 15px; border:1px solid #dce8d9;
      border-left:4px solid var(--green); border-radius:10px; background:#f7fbf6;
      color:#435b48; font-size:.82rem; line-height:1.6;
    }
    .factor-grid {
      display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px;
      margin:.35rem 0 .8rem;
    }
    .factor-item {
      padding:10px 12px; border:1px solid var(--line); border-radius:9px;
      background:#fbfcfa; color:var(--ink); font-size:.85rem; line-height:1.45;
    }
    @media (max-width:760px) {
      .block-container { padding:.85rem .75rem 1.5rem; }
      [data-testid="stHorizontalBlock"] { flex-wrap:wrap!important; row-gap:.75rem; }
      main [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex:1 1 100%!important; width:100%!important; min-width:100%!important;
      }
      .factor-grid { grid-template-columns:1fr; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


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
        values = (row["temperature_mean"], row["humidity"], row["rainfall"])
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
    st.caption("Nhập số liệu bạn đang có; các ô bắt đầu để trống, không dùng số liệu mẫu.")
    temperature = st.number_input(
        "Nhiệt độ trung bình (°C)",
        min_value=-50.0,
        max_value=65.0,
        value=None,
        step=0.5,
        key="manual_temperature",
    )
    humidity = st.number_input(
        "Độ ẩm không khí (%)",
        min_value=0.0,
        max_value=100.0,
        value=None,
        step=1.0,
        key="manual_humidity",
    )
    rainfall = st.number_input(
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


def _chu_ky_du_lieu(*values):
    return tuple(values)


def _hien_thi_ket_qua(result, signature):
    if result["signature"] != signature:
        st.info("Thông tin đã thay đổi. Hãy nhấn “Phân tích và cảnh báo” để cập nhật kết quả.")
        return

    risk_label, risk_style = RISK_DETAILS[result["risk"]]
    analysis = result["analysis"]
    st.markdown("## Phần 3. Kết quả đánh giá")
    st.markdown(
        f'<div class="risk-card {risk_style}"><div class="eyebrow">'
        "MỨC NGUY CƠ THEO MÔ HÌNH THỜI TIẾT</div>"
        f'<div class="value">NGUY CƠ {risk_label.upper()}</div>'
        '<div class="detail">Random Forest phân loại từ nhiệt độ, độ ẩm và lượng mưa; '
        "các thông tin cây chè không làm đổi nhãn này.</div></div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Tổng hợp các yếu tố đầu vào")
    weather_columns = st.columns(2)
    for column, label, value in zip(
        weather_columns,
        ("Nhiệt độ trung bình", "Độ ẩm không khí"),
        (f'{result["weather"][0]:.1f} °C', f'{result["weather"][1]:.0f}%'),
    ):
        column.metric(label, value)
    rainfall_column, source_column = st.columns(2)
    rainfall_column.metric("Lượng mưa", f'{result["weather"][2]:.1f} mm')
    source_column.metric("Nguồn thời tiết", result["weather_source"])
    st.markdown(
        '<div class="factor-grid">'
        + "".join(
            f'<div class="factor-item">{item}</div>'
            for item in analysis["weather_factors"]
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Tình trạng cây chè")
    st.markdown(
        '<div class="factor-grid">'
        + "".join(
            f'<div class="factor-item">{item}</div>'
            for item in analysis["field_summary"]
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Phân tích điều kiện thuận lợi cho rầy xanh phát sinh")
    for condition in analysis["favorable_conditions"]:
        st.markdown(f"- {condition}")
    st.markdown("### Kết luận")
    st.write(analysis["conclusion"])

    notice_class = {0: "", 1: "medium", 2: "high"}[result["risk"]]
    st.markdown(
        f'<div class="notice {notice_class}"><strong>Cảnh báo sớm</strong> · '
        f'{analysis["alert"]}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("### Khuyến nghị phòng ngừa và hướng dẫn kiểm tra")
    for recommendation in analysis["recommendations"]:
        st.markdown(f"- {recommendation}")
    st.info(analysis["reminder"])

    st.markdown(
        '<div class="model-note"><strong>Giới hạn mô hình:</strong> Random Forest hiện tại '
        "được huấn luyện bằng nhãn nguy cơ xây dựng theo quy tắc thời tiết, chưa được kiểm chứng "
        "đầy đủ bằng dữ liệu thực địa. Vì biểu mẫu không thu thập quan sát rầy, hệ thống không "
        "kết luận rầy xanh đã xuất hiện hoặc chưa xuất hiện.</div>",
        unsafe_allow_html=True,
    )


st.title("CHÈ THÔNG MINH")
st.markdown(
    '<p class="page-intro">Hệ thống hỗ trợ đánh giá và cảnh báo sớm nguy cơ rầy xanh trên cây chè '
    "từ điều kiện thời tiết và tình trạng cây bạn cung cấp. Kết quả không thay thế việc kiểm tra "
    "thực tế tại đồi chè.</p>",
    unsafe_allow_html=True,
)

weather_column, crop_column = st.columns([1.1, 0.9], gap="large")
with weather_column:
    with st.container(border=True):
        st.markdown(
            '<div class="section-heading"><h2>Phần 1. Điều kiện thời tiết</h2>'
            "<p>Chọn cách lấy số liệu và khai báo diễn biến gần đây.</p></div>",
            unsafe_allow_html=True,
        )
        weather_mode = st.selectbox(
            "Nguồn dữ liệu thời tiết",
            ["Nhập thủ công", "Lấy theo vị trí GPS"],
            key="weather_mode",
        )
        weather_source = "Nhập thủ công"
        weather_values = None
        if weather_mode == "Lấy theo vị trí GPS":
            st.caption(
                "Chỉ sau khi bạn nhấn nút và cấp quyền, thiết bị mới gửi vị trí để lấy dự báo "
                "hôm nay từ Open-Meteo. Hãy dùng khi đang có mặt tại đồi chè."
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
                st.metric("Nhiệt độ trung bình", f"{weather_values[0]:.1f} °C")
                st.metric("Độ ẩm không khí", f"{weather_values[1]:.0f}%")
                st.metric("Lượng mưa trong ngày", f"{weather_values[2]:.1f} mm")
                st.caption(
                    f"Dự báo cho ngày {date.fromisoformat(auto_weather['date']):%d/%m/%Y}; "
                    f"lấy lúc {datetime.fromisoformat(auto_weather['fetched_at']):%H:%M}."
                )
            else:
                st.info(
                    "Chưa có dữ liệu thời tiết. Nếu không cấp quyền hoặc không kết nối được, "
                    "hãy chọn “Nhập thủ công”."
                )
        else:
            weather_values = _nhap_thoi_tiet_thu_cong()
        recent_weather = st.selectbox(
            "Diễn biến thời tiết 7 ngày gần đây",
            OBSERVATION_WEATHER_CHOICES,
            index=4,
            key="recent_weather",
        )

with crop_column:
    with st.container(border=True):
        st.markdown(
            '<div class="section-heading"><h2>Phần 2. Tình trạng cây chè</h2>'
            "<p>Thông tin này bổ sung kết luận và khuyến nghị, không đổi nhãn mô hình.</p></div>",
            unsafe_allow_html=True,
        )
        age_mode = st.selectbox(
            "Tuổi cây chè",
            ["Không xác định", "Nhập số năm"],
            key="age_mode",
        )
        age_years = None
        if age_mode == "Nhập số năm":
            age_years = st.number_input(
                "Số năm trồng",
                min_value=0,
                max_value=200,
                value=None,
                step=1,
                key="age_years",
            )
            if age_years is not None:
                age_years = int(age_years)

        growth_stage = st.selectbox(
            "Giai đoạn sinh trưởng",
            ["Vừa thu hoạch", "Đang ra búp và lá non", "Lá trưởng thành", "Không xác định"],
            index=3,
            key="growth_stage",
        )
        bud_level = st.selectbox(
            "Mức độ xuất hiện búp non",
            ["Không có hoặc rất ít", "Một số búp non", "Nhiều búp non", "Không xác định"],
            index=3,
            key="bud_level",
        )
        ventilation = st.selectbox(
            "Độ thông thoáng",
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
                "Loài thiên địch đã quan sát (có thể chọn nhiều)",
                ENEMY_CHOICES,
                key="enemy_species",
                help="Nếu chưa biết tên loài, hãy chọn “Không rõ loài”.",
            )

st.markdown('<div class="analysis-button">', unsafe_allow_html=True)
analyze = st.button(
    "Phân tích và cảnh báo",
    type="primary",
    key="run_analysis",
    width="stretch",
)
st.markdown("</div>", unsafe_allow_html=True)

signature = _chu_ky_du_lieu(
    weather_source,
    tuple(weather_values) if weather_values else None,
    recent_weather,
    age_years,
    growth_stage,
    bud_level,
    ventilation,
    enemies_status,
    tuple(enemy_species),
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
                temperature=weather_values[0],
                humidity=weather_values[1],
                rainfall=weather_values[2],
                age_years=age_years,
                growth_stage=growth_stage,
                bud_level=bud_level,
                ventilation=ventilation,
                enemies_status=enemies_status,
                enemy_species=enemy_species,
                recent_weather=recent_weather,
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
