from datetime import date, datetime
from html import escape as html_escape
import math
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

from predict import du_doan_co_sinh_hoc
from recommend import phan_tich_dau_vao
from weather import lay_thoi_tiet, thong_ke_thoi_tiet_7_ngay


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
    0: ("Rất thấp", "very-low"),
    1: ("Thấp", "low"),
    2: ("Trung bình", "medium"),
    3: ("Cao", "high"),
    4: ("Rất cao", "very-high"),
}

st.set_page_config(
    page_title="Chè thông minh",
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
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@100..900&display=swap');
    :root {
      color-scheme: light;
      --green:#205c38; --green-dark:#17442b; --canvas:#f0f5ef;
      --ink:#203329; --muted:#66766c; --line:#e2eae2;
      --soft-green:#eaf2e9; --white:#fff;
    }
    html, body, [class*="css"] { font-size:15px; }
    html, body, body *:not([class*="material-symbols"]):not([class*="material-icons"]) {
      font-family:"Inter",sans-serif!important;
    }
    .stApp, [data-testid="stAppViewContainer"] {
      background:var(--canvas); color:var(--ink);
    }
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
    [data-testid="stToolbar"], [data-testid="stDecoration"], .stAppDeployButton,
    footer, [data-testid="stHeader"] { display:none!important; }
    .block-container {
      max-width:1100px; padding:1.1rem 1.35rem 2.5rem; margin:0 auto;
    }
    h1, h2, h3 { color:var(--green-dark); letter-spacing:-.025em; }
    p, label { line-height:1.55; }
    .brand-header {
      display:flex; align-items:center; gap:10px; padding:.2rem 0 1rem;
      border-bottom:1px solid var(--line);
    }
    .brand-mark {
      display:flex; align-items:center; justify-content:center;
      width:34px; height:34px; border-radius:10px;
      background:var(--soft-green); color:var(--green);
    }
    .brand-mark .icon { width:21px; height:21px; }
    .brand-name { color:var(--green-dark); font-size:15px; font-weight:700; }
    .page-heading { padding:1.35rem 0 1.15rem; }
    .page-heading h1 {
      margin:0; color:var(--green-dark); font-size:clamp(28px,3vw,32px);
      line-height:1.2; font-weight:750;
    }
    .page-heading p {
      max-width:780px; margin:.45rem 0 0; color:var(--muted);
      font-size:14px; line-height:1.55;
    }
    .section-heading {
      display:flex; align-items:flex-start; gap:11px; margin:0 0 .9rem;
    }
    .section-icon {
      display:flex; flex:0 0 36px; align-items:center; justify-content:center;
      width:36px; height:36px; border-radius:10px;
      background:var(--soft-green); color:var(--green);
    }
    .section-icon .icon { width:20px; height:20px; }
    .section-heading h2 {
      margin:0 0 2px; color:var(--green-dark); font-size:19px;
      font-weight:700; line-height:1.35;
    }
    .section-heading p { margin:0; color:var(--muted); font-size:13px; }
    [data-testid="stVerticalBlockBorderWrapper"] {
      border:1px solid var(--line); border-radius:12px; background:var(--white);
      box-shadow:0 3px 14px rgba(32,51,41,.045);
    }
    [data-testid="stNumberInput"] input,
    [data-testid="stSelectbox"] [role="combobox"],
    [data-testid="stMultiSelect"] [role="combobox"] {
      border-radius:9px; background:#fff;
    }
    [data-testid="stWidgetLabel"] p { font-size:14px; font-weight:600; }
    [data-testid="stSegmentedControl"] {
      padding:4px; border:1px solid var(--line); border-radius:11px;
      background:#edf2ec;
    }
    [data-testid="stSegmentedControl"] button {
      min-height:38px; border-radius:8px!important; font-weight:600;
    }
    [data-testid="stSegmentedControl"] button[aria-pressed="true"],
    [data-testid="stSegmentedControl"] button[aria-checked="true"] {
      color:var(--green-dark); background:#fff;
      box-shadow:0 1px 4px rgba(32,51,41,.12);
    }
    .stButton > button {
      min-height:44px; border-radius:10px; font-weight:700;
      transition:transform .15s ease, box-shadow .15s ease;
    }
    .stButton > button[kind="primary"],
    .stButton [data-testid="stBaseButton-primary"] {
      color:#fff; border-color:var(--green); background:var(--green);
      box-shadow:0 4px 12px rgba(32,92,56,.15);
    }
    .stButton > button[kind="primary"]:hover,
    .stButton [data-testid="stBaseButton-primary"]:hover {
      color:#fff; border-color:#18482d; background:#18482d;
      transform:translateY(-1px);
    }
    .stButton [data-testid="stBaseButton-primary"] {
      width:100%; min-height:52px; font-size:15px;
    }
    .analysis-button button {
      width:100%; min-height:52px; margin:.15rem 0 1rem;
      font-size:15px; letter-spacing:.01em;
    }
    .result-heading { margin:1.25rem 0 .75rem; }
    .result-heading h2 { margin:0; font-size:20px; font-weight:700; }
    .risk-card {
      padding:19px 20px; border:1px solid; border-radius:12px; background:#fff;
      box-shadow:0 3px 14px rgba(32,51,41,.045);
    }
    .risk-card.low { border-color:#cfe4d2; }
    .risk-card.medium { border-color:#efdfb9; }
    .risk-card.high { border-color:#f0d2cd; }
    .risk-card.very-low { border-color:#d6eadb; }
    .risk-card.very-high { border-color:#e6b8b2; }
    .risk-eyebrow { color:var(--muted); font-size:13px; font-weight:600; }
    .risk-value { margin:.35rem 0 .75rem; font-size:30px; font-weight:800; line-height:1.2; }
    .risk-card.low .risk-value { color:#237b42; }
    .risk-card.medium .risk-value { color:#98630c; }
    .risk-card.high .risk-value { color:#ad392f; }
    .risk-card.very-low .risk-value { color:#1f6b3a; }
    .risk-card.very-high .risk-value { color:#8f241c; }
    .risk-progress { display:grid; grid-template-columns:repeat(5,1fr); gap:7px; }
    .risk-progress span { height:7px; border-radius:99px; opacity:.22; }
    .risk-progress .very-low { background:#6ba47a; }
    .risk-progress .low { background:#2e8b57; }
    .risk-progress .medium { background:#d89a27; }
    .risk-progress .high { background:#c54d3f; }
    .risk-progress .very-high { background:#9d2f28; }
    .risk-progress .active { opacity:1; }
    .risk-labels {
      display:grid; grid-template-columns:repeat(5,1fr); margin-top:6px;
      color:var(--muted); font-size:12px;
    }
    .risk-labels span:nth-child(2) { text-align:center; }
    .risk-labels span:last-child { text-align:right; }
    .risk-detail { margin:.75rem 0 0; color:var(--muted); font-size:13px; }
    .weather-metrics {
      display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px;
      margin:.85rem 0 .45rem;
    }
    .weather-metric {
      display:flex; align-items:center; gap:12px; min-height:76px;
      padding:13px; border:1px solid var(--line); border-radius:12px;
      background:#fff; box-shadow:0 2px 9px rgba(32,51,41,.035);
    }
    .metric-icon {
      display:flex; flex:0 0 36px; align-items:center; justify-content:center;
      width:36px; height:36px; border-radius:10px;
      background:var(--soft-green); color:var(--green);
    }
    .metric-icon .icon { width:19px; height:19px; }
    .metric-label { color:var(--muted); font-size:12px; }
    .metric-value { margin-top:2px; color:var(--green-dark); font-size:19px; font-weight:750; }
    .source-note { margin:0 0 .8rem; color:var(--muted); font-size:12px; }
    .result-card {
      height:100%; padding:16px; border:1px solid var(--line);
      border-radius:12px; background:#fff;
      box-shadow:0 2px 10px rgba(32,51,41,.035);
    }
    .result-grid {
      display:grid; grid-template-columns:repeat(2,minmax(0,1fr));
      gap:12px; margin:.8rem 0;
    }
    .result-card h3 {
      display:flex; align-items:center; gap:8px; margin:0 0 12px;
      color:var(--green-dark); font-size:17px; font-weight:700;
    }
    .result-card h3 .icon { width:19px; height:19px; color:var(--green); }
    .field-row {
      display:flex; justify-content:space-between; gap:14px;
      padding:9px 0; border-bottom:1px solid #edf1ed; font-size:14px;
    }
    .field-row:last-child { border-bottom:0; padding-bottom:0; }
    .field-name { color:var(--muted); }
    .field-value { color:var(--ink); font-weight:600; text-align:right; }
    .condition-list, .recommendation-list { display:grid; gap:9px; margin:0; padding:0; list-style:none; }
    .condition-item { position:relative; padding-left:15px; color:var(--ink); font-size:14px; line-height:1.5; }
    .condition-item:before {
      position:absolute; top:.48em; left:1px; width:6px; height:6px;
      border-radius:50%; background:#81a98a; content:"";
    }
    .result-copy { margin:0; color:var(--ink); font-size:14px; line-height:1.65; }
    .notice {
      display:flex; align-items:flex-start; gap:11px; padding:15px 16px;
      border:1px solid #d5e5d1; border-radius:12px; background:#f3f8f1;
      color:#315d35; line-height:1.55;
    }
    .notice.medium { border-color:#efdfb9; background:#fff8e9; color:#805516; }
    .notice.high { border-color:#f1d0c9; background:#fff0ed; color:#87392e; }
    .notice .icon { flex:0 0 20px; width:20px; height:20px; margin-top:1px; }
    .notice-title { margin:0 0 3px; font-size:14px; font-weight:700; }
    .notice-copy { margin:0; font-size:14px; }
    .notice-action { margin:7px 0 0; font-size:13px; font-weight:600; }
    .recommendation-list { gap:10px; }
    .recommendation-item { display:flex; align-items:flex-start; gap:9px; color:var(--ink); font-size:14px; line-height:1.5; }
    .recommendation-item .icon { flex:0 0 17px; width:17px; height:17px; margin-top:1px; color:var(--green); }
    .follow-up {
      margin:13px 0 0; padding:10px 12px; border-radius:9px;
      background:#f5f8f4; color:var(--muted); font-size:13px; line-height:1.5;
    }
    .model-note {
      margin:.8rem 0 0; padding:0 2px; color:var(--muted);
      font-size:13px; line-height:1.6;
    }
    [data-testid="stExpander"] { margin-top:.8rem; border-color:var(--line); border-radius:10px; }
    [data-testid="stAlert"] { border-radius:10px; }
    @media (max-width:760px) {
      .block-container { padding:.75rem .75rem 1.4rem; }
      .brand-header { padding-bottom:.8rem; }
      .page-heading { padding:1.05rem 0 .9rem; }
      .page-heading p { font-size:13px; }
      [data-testid="stHorizontalBlock"] { flex-wrap:wrap!important; row-gap:.6rem; }
      main [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex:1 1 100%!important; width:100%!important; min-width:100%!important;
      }
      .weather-metrics { grid-template-columns:1fr; gap:8px; }
      .result-grid { grid-template-columns:1fr; }
      .weather-metric { min-height:66px; padding:10px 12px; }
      .risk-card { padding:16px; }
      .risk-value { font-size:26px; }
      .result-card { padding:14px; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


_ICON_PATHS = {
    "leaf": (
        '<path d="M11 20A7 7 0 0 1 4 13C4 7 11 4 20 4c0 9-3 16-9 16Z"/>'
        '<path d="M8 16c2-2 5-5 9-7"/>'
    ),
    "weather": (
        '<path d="M12 2v2m-7.07.93 1.42 1.42M2 12h2m14 0h4"/>'
        '<path d="M7.5 18H18a4 4 0 0 0 .45-7.97A6 6 0 0 0 7 8.5 4.5 4.5 0 0 0 7.5 18Z"/>'
    ),
    "plant": (
        '<path d="M12 22v-8"/>'
        '<path d="M7 14c-3 0-5-2-5-5 3 0 5 2 5 5Zm10 0c3 0 5-2 5-5-3 0-5 2-5 5Z"/>'
        '<path d="M12 14c0-4 2-7 6-8 0 4-2 7-6 8Z"/>'
    ),
    "thermometer": (
        '<path d="M14 14.76V5a2 2 0 0 0-4 0v9.76a4 4 0 1 0 4 0Z"/>'
        '<path d="M12 11v7"/>'
    ),
    "drop": (
        '<path d="M12 22a7 7 0 0 0 7-7c0-4-7-13-7-13S5 11 5 15a7 7 0 0 0 7 7Z"/>'
    ),
    "rain": (
        '<path d="M20 16.2A4.5 4.5 0 0 0 18 7.5a6 6 0 0 0-11-1A4.5 4.5 0 0 0 6 15"/>'
        '<path d="m8 19-1 2m6-2-1 2m6-2-1 2"/>'
    ),
    "alert": (
        '<path d="M10.3 3.9 1.8 18.5A1.7 1.7 0 0 0 3.3 21h17.4a1.7 1.7 0 0 0 1.5-2.5L13.7 3.9a2 2 0 0 0-3.4 0Z"/>'
        '<path d="M12 9v4m0 4h.01"/>'
    ),
    "check": '<path d="m5 12 4 4L19 6"/>',
}


def _icon(name, class_name="icon"):
    return (
        f'<svg class="{class_name}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{_ICON_PATHS[name]}</svg>'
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


def _xoa_so_lieu_gps_cu(auto_weather):
    if not auto_weather:
        return
    for key, value in zip(
        ("manual_temperature", "manual_humidity", "manual_rainfall"),
        auto_weather["values"],
    ):
        if st.session_state.get(key) == value:
            st.session_state.pop(key, None)


def _lay_thoi_tiet_qua_gps():
    gps_result = chon_vi_tri_gps(key="gps_location_picker", default=None)
    if not isinstance(gps_result, dict) or not gps_result.get("request_id"):
        return

    request_id = str(gps_result["request_id"])
    if st.session_state.get("gps_handled_request") == request_id:
        return

    st.session_state["gps_handled_request"] = request_id
    _xoa_so_lieu_gps_cu(st.session_state.get("gps_weather"))
    st.session_state.pop("gps_weather", None)
    st.session_state.pop("gps_weather_error", None)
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
        history_frame = (
            forecast[forecast["date"].astype(str).str[:10] < today]
            .sort_values("date")
            .tail(7)
        )
        history_summary = thong_ke_thoi_tiet_7_ngay(history_frame)
        st.session_state["manual_temperature"] = float(values[0])
        st.session_state["manual_humidity"] = float(values[1])
        st.session_state["manual_rainfall"] = float(values[2])
        st.session_state["gps_weather"] = {
            "request_id": request_id,
            "date": today,
            "fetched_at": datetime.now().astimezone().isoformat(timespec="minutes"),
            "values": tuple(float(value) for value in values),
            "history_records": history_summary["records"] if history_summary else [],
            "history_summary": history_summary,
        }
        st.session_state.pop("gps_weather_error", None)
    except (KeyError, TypeError, ValueError, requests.RequestException) as exc:
        st.session_state["gps_weather_error"] = (
            f"Không lấy được thời tiết theo vị trí: {exc} "
            "Bạn vẫn có thể chuyển sang nhập thủ công."
        )


def _nhap_thoi_tiet_thu_cong():
    st.caption(
        "Các ô bắt đầu để trống. Bạn có thể sửa số liệu sau khi lấy thời tiết bằng GPS."
    )
    temperature_column, humidity_column, rainfall_column = st.columns(3, gap="small")
    temperature = temperature_column.number_input(
        "Nhiệt độ trung bình (°C)",
        min_value=-50.0,
        max_value=65.0,
        value=None,
        step=0.5,
        key="manual_temperature",
    )
    humidity = humidity_column.number_input(
        "Độ ẩm không khí (%)",
        min_value=0.0,
        max_value=100.0,
        value=None,
        step=1.0,
        key="manual_humidity",
    )
    rainfall = rainfall_column.number_input(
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


def _hien_thi_lich_su_thoi_tiet(auto_weather):
    history_records = auto_weather.get("history_records", [])
    history_summary = auto_weather.get("history_summary")
    if history_summary:
        st.caption(history_summary["comment"])
        if history_summary["days_count"] < 7:
            st.info(
                f"Open-Meteo chỉ trả về {history_summary['days_count']}/7 ngày có dữ liệu. "
                "Hãy chọn diễn biến thời tiết bên dưới để bổ sung."
            )
    else:
        st.caption("Open-Meteo chưa cung cấp đủ số liệu lịch sử để tính thống kê.")

    if not history_records:
        return

    with st.expander("Biểu đồ và số liệu 7 ngày gần đây", expanded=False):
        source_data = pd.DataFrame(history_records)
        chart_data = pd.DataFrame(
            {
                "Ngày": pd.to_datetime(source_data["date"], errors="coerce"),
                "Nhiệt độ trung bình (°C)": source_data["temperature_mean"],
                "Độ ẩm trung bình (%)": source_data["humidity"],
                "Lượng mưa (mm)": source_data["rainfall"],
            }
        ).dropna(subset=["Ngày"])
        temperature_column, humidity_column = st.columns(2, gap="small")
        with temperature_column:
            st.caption("Nhiệt độ trung bình")
            st.line_chart(
                chart_data.set_index("Ngày")[["Nhiệt độ trung bình (°C)"]],
                height=190,
            )
        with humidity_column:
            st.caption("Độ ẩm trung bình")
            st.line_chart(
                chart_data.set_index("Ngày")[["Độ ẩm trung bình (%)"]],
                height=190,
            )
        st.caption("Tổng lượng mưa theo ngày")
        st.bar_chart(
            chart_data.set_index("Ngày")[["Lượng mưa (mm)"]],
            height=190,
        )
        table_data = chart_data.copy()
        table_data["Ngày"] = table_data["Ngày"].dt.strftime("%d/%m/%Y")
        st.dataframe(table_data, hide_index=True, width="stretch")


def _chu_ky_du_lieu(*values):
    return tuple(values)


def _hien_thi_ket_qua(result, signature):
    if "crop" not in result or "recent_weather" not in result:
        st.info(
            "Giao diện đã được cập nhật. Hãy phân tích lại để xem kết quả theo bố cục mới."
        )
        return
    if result["signature"] != signature:
        st.info("Thông tin đã thay đổi. Hãy nhấn nút phân tích để cập nhật kết quả.")
        return

    crop = result["crop"]
    corrected_risk = du_doan_co_sinh_hoc(
        *result["weather"],
        growth_stage=crop["growth_stage"],
        bud_level=crop["bud_level"],
        age_years=crop["age_years"],
        enemy_density=crop.get("enemy_density", "Không xác định"),
    )
    result["risk"] = corrected_risk
    result["analysis"] = phan_tich_dau_vao(
        corrected_risk,
        temperature=result["weather"][0],
        humidity=result["weather"][1],
        rainfall=result["weather"][2],
        age_years=crop["age_years"],
        growth_stage=crop["growth_stage"],
        bud_level=crop["bud_level"],
        ventilation=crop["ventilation"],
        enemies_status=crop["enemies_status"],
        enemy_species=list(crop["enemy_species"]),
        enemy_density=crop.get("enemy_density", "Không xác định"),
        recent_weather=result["recent_weather"],
        recent_weather_summary=result["history_summary"],
    )

    risk_label, risk_style = RISK_DETAILS[result["risk"]]
    analysis = result["analysis"]
    st.markdown(
        '<div class="result-heading"><h2>Kết quả đánh giá</h2></div>',
        unsafe_allow_html=True,
    )
    risk_levels = ("very-low", "low", "medium", "high", "very-high")
    progress = "".join(
        f'<span class="{level} {"active" if result["risk"] == index else ""}"></span>'
        for index, level in enumerate(risk_levels)
    )
    st.markdown(
        f'<div class="risk-card {risk_style}">'
        '<div class="risk-eyebrow">MỨC NGUY CƠ DỰ BÁO</div>'
        f'<div class="risk-value">NGUY CƠ {html_escape(risk_label.upper())}</div>'
        f'<div class="risk-progress" role="img" aria-label="Mức nguy cơ {html_escape(risk_label)}">'
        f"{progress}</div>"
        '<div class="risk-labels"><span>Rất thấp</span><span>Thấp</span><span>Trung bình</span>'
        '<span>Cao</span><span>Rất cao</span></div>'
        '<p class="risk-detail">Mức cảnh báo được kết hợp từ thời tiết, búp non, tuổi cây '
        "và mật độ thiên địch.</p></div>",
        unsafe_allow_html=True,
    )

    metric_data = (
        ("thermometer", "Nhiệt độ", f'{result["weather"][0]:.1f} °C'),
        ("drop", "Độ ẩm", f'{result["weather"][1]:.0f}%'),
        ("rain", "Lượng mưa", f'{result["weather"][2]:.1f} mm'),
    )
    st.markdown(
        '<div class="weather-metrics">'
        + "".join(
            '<div class="weather-metric">'
            f'<span class="metric-icon">{_icon(icon_name)}</span>'
            f'<div><div class="metric-label">{label}</div>'
            f'<div class="metric-value">{html_escape(value)}</div></div></div>'
            for icon_name, label, value in metric_data
        )
        + "</div>",
        unsafe_allow_html=True,
    )
    source_note = f'Nguồn thời tiết: {result["weather_source"]}'
    if result.get("weather_updated_at"):
        updated_at = datetime.fromisoformat(result["weather_updated_at"])
        source_note += f" · Cập nhật {updated_at:%d/%m/%Y %H:%M}"
    history_summary = result.get("history_summary")
    if history_summary:
        recent_weather_note = (
            f'Tự động tổng hợp {history_summary["days_count"]}/7 ngày từ Open-Meteo'
        )
    else:
        recent_weather_note = f'Diễn biến 7 ngày gần đây: {result["recent_weather"]}'
    st.markdown(
        f'<p class="source-note">{html_escape(source_note)}'
        f' · {html_escape(recent_weather_note)}</p>',
        unsafe_allow_html=True,
    )

    crop = result["crop"]
    crop_rows = [
        ("Tuổi cây chè", f'{crop["age_years"]} năm' if crop["age_years"] is not None else "Chưa xác định"),
        ("Giai đoạn sinh trưởng", crop["growth_stage"]),
        ("Búp non", crop["bud_level"]),
        ("Độ thông thoáng", crop["ventilation"]),
        ("Thiên địch", crop["enemies_status"]),
        ("Mật độ thiên địch", crop["enemy_density"]),
    ]
    if crop["enemy_species"]:
        crop_rows.append(("Loài thiên địch", ", ".join(crop["enemy_species"])))
    crop_rows_html = "".join(
        '<div class="field-row">'
        f'<span class="field-name">{html_escape(label)}</span>'
        f'<span class="field-value">{html_escape(value)}</span></div>'
        for label, value in crop_rows
    )
    supplementary_conditions = analysis["favorable_conditions"][2:]
    conditions_html = "".join(
        f'<li class="condition-item">{html_escape(condition)}</li>'
        for condition in supplementary_conditions
    )
    st.markdown(
        '<div class="result-grid">'
        '<div class="result-card"><h3>'
        f'{_icon("plant")}Tình trạng cây chè</h3>{crop_rows_html}</div>'
        '<div class="result-card"><h3>'
        f'{_icon("weather")}Điều kiện cần lưu ý</h3>'
        f'<ul class="condition-list">{conditions_html}</ul></div></div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="result-card conclusion-card"><h3>'
        f'{_icon("plant")}Kết luận</h3>'
        f'<p class="result-copy">{html_escape(analysis["conclusion"])}</p></div>',
        unsafe_allow_html=True,
    )

    notice_class = {
        0: "very-low",
        1: "low",
        2: "medium",
        3: "high",
        4: "very-high",
    }[result["risk"]]
    alert_text = analysis["alert"]
    alert_prefix = "Cảnh báo sớm: "
    if alert_text.startswith(alert_prefix):
        alert_text = alert_text[len(alert_prefix):]
    st.markdown(
        f'<div class="notice {notice_class}">{_icon("alert")}<div>'
        '<p class="notice-title">Cảnh báo sớm</p>'
        f'<p class="notice-copy">{html_escape(alert_text)}</p></div></div>',
        unsafe_allow_html=True,
    )

    recommendations = list(analysis["recommendations"])
    if (
        crop["growth_stage"] == "Đang ra búp và lá non"
        and crop["bud_level"] in {"Một số búp non", "Nhiều búp non"}
    ):
        repeated_check = "Ưu tiên kiểm tra búp mới và mặt dưới lá non."
        recommendations = [
            item for item in recommendations if item != repeated_check
        ]
    recommendation_items = "".join(
        f'<li class="recommendation-item">{_icon("check")}'
        f'<span>{html_escape(recommendation)}</span></li>'
        for recommendation in recommendations
    )
    follow_up = analysis["reminder"].rsplit(". ", 1)[-1].rstrip(".")
    st.markdown(
        '<div class="result-card recommendation-card"><h3>'
        f'{_icon("check")}Khuyến nghị</h3>'
        f'<ul class="recommendation-list">{recommendation_items}</ul>'
        f'<p class="follow-up">Nhắc thêm: {html_escape(follow_up)}.</p></div>',
        unsafe_allow_html=True,
    )

    with st.expander("Giới hạn của mô hình"):
        st.markdown(
            '<p class="model-note">Hệ thống đưa ra mức độ dự báo rủi ro dựa trên sự kết hợp '
            "giữa dữ liệu thời tiết và tình trạng sinh trưởng hiện tại của cây chè, chưa thay thế "
            "hoàn toàn việc kiểm tra thực địa. Kết quả này giúp bà con chủ động theo dõi và phòng "
            "ngừa sớm, không khẳng định chắc chắn rầy xanh đã xuất hiện hay chưa nếu chưa trực tiếp "
            "thăm vườn.</p>",
            unsafe_allow_html=True,
        )

st.markdown(
    '<div class="brand-header"><span class="brand-mark">'
    f'{_icon("leaf")}</span><span class="brand-name">Chè thông minh</span></div>'
    '<div class="page-heading"><h1>Đánh giá nguy cơ rầy xanh</h1>'
    "<p>Nhập điều kiện thời tiết và tình trạng cây chè để nhận đánh giá cùng hướng dẫn kiểm tra.</p></div>",
    unsafe_allow_html=True,
)

weather_column, crop_column = st.columns([1, 1], gap="medium")
with weather_column:
    with st.container(border=True):
        st.markdown(
            '<div class="section-heading"><span class="section-icon">'
            f'{_icon("weather")}</span><div><h2>1. Điều kiện thời tiết</h2>'
            "<p>Nhập số liệu hoặc lấy dự báo tại vị trí của bạn.</p></div></div>",
            unsafe_allow_html=True,
        )
        weather_mode = st.segmented_control(
            "Nguồn dữ liệu thời tiết",
            ["Nhập thủ công", "Lấy theo vị trí GPS"],
            default="Nhập thủ công",
            key="weather_mode",
            label_visibility="collapsed",
        )
        weather_source = "Nhập thủ công"
        weather_values = None
        auto_weather = None
        history_summary = None
        weather_updated_at = None
        if weather_mode == "Lấy theo vị trí GPS":
            st.caption(
                "Nhấn nút bên dưới khi bạn đang ở đồi chè. Trình duyệt chỉ gửi vị trí sau khi "
                "bạn cho phép; Open-Meteo sẽ lấy thời tiết hôm nay và 7 ngày trước đó."
            )
            _lay_thoi_tiet_qua_gps()
            auto_weather = st.session_state.get("gps_weather")
            if auto_weather and auto_weather.get("date") != date.today().isoformat():
                _xoa_so_lieu_gps_cu(auto_weather)
                st.session_state.pop("gps_weather", None)
                auto_weather = None
            if st.session_state.get("gps_weather_error"):
                st.warning(
                    f'{st.session_state["gps_weather_error"]} '
                    "Bạn vẫn có thể nhập số liệu thủ công bên dưới."
                )
            if auto_weather:
                history_summary = auto_weather.get("history_summary")
                weather_updated_at = auto_weather["fetched_at"]
            else:
                st.info(
                    "Chưa có dữ liệu tự động. Nhấn “Lấy thời tiết tại vị trí của tôi” và cấp "
                    "quyền định vị, hoặc nhập các số liệu bên dưới."
                )
        else:
            st.caption("Nhập các số liệu hiện có; dữ liệu để trống cho đến khi bạn nhập.")

        weather_values = _nhap_thoi_tiet_thu_cong()
        if auto_weather:
            if weather_values is None or tuple(weather_values) != tuple(auto_weather["values"]):
                weather_source = "Open-Meteo (đã chỉnh sửa)"
            else:
                weather_source = "Open-Meteo"
            fetched_at = datetime.fromisoformat(auto_weather["fetched_at"])
            st.caption(
                f"Nguồn dữ liệu: {weather_source} · Cập nhật "
                f"{fetched_at:%d/%m/%Y %H:%M}. Bạn có thể chỉnh sửa các số liệu."
            )
            _hien_thi_lich_su_thoi_tiet(auto_weather)

        if history_summary and history_summary["days_count"] == 7:
            recent_weather = "Không xác định"
            st.caption("Diễn biến thời tiết gần đây đã được tổng hợp tự động từ Open-Meteo.")
        else:
            recent_weather = st.selectbox(
                "Diễn biến thời tiết 7 ngày gần đây",
                OBSERVATION_WEATHER_CHOICES,
                index=4,
                key="recent_weather",
            )

with crop_column:
    with st.container(border=True):
        st.markdown(
            '<div class="section-heading"><span class="section-icon">'
            f'{_icon("plant")}</span><div><h2>2. Tình trạng cây chè</h2>'
            "<p>Các thông tin này kết hợp với thời tiết để hệ thống đánh giá chính xác mức độ nguy cơ rầy xanh.</p></div></div>",
            unsafe_allow_html=True,
        )
        age_column, growth_column = st.columns(2, gap="small")
        age_mode = age_column.selectbox(
            "Tuổi cây chè",
            ["Không xác định", "Nhập số năm"],
            key="age_mode",
        )
        age_years = None
        if age_mode == "Nhập số năm":
            age_years = age_column.number_input(
                "Số năm trồng",
                min_value=0,
                max_value=200,
                value=None,
                step=1,
                key="age_years",
            )
            if age_years is not None:
                age_years = int(age_years)

        growth_stage = growth_column.selectbox(
            "Giai đoạn sinh trưởng",
            ["Vừa thu hoạch", "Đang ra búp và lá non", "Lá trưởng thành", "Không xác định"],
            index=None,
            placeholder="Chọn giai đoạn sinh trưởng",
            key="growth_stage",
        )
        bud_column, ventilation_column = st.columns(2, gap="small")
        bud_level = bud_column.selectbox(
            "Mức độ xuất hiện búp non",
            ["Không có hoặc rất ít", "Một số búp non", "Nhiều búp non", "Không xác định"],
            index=None,
            placeholder="Chọn mức độ búp non",
            key="bud_level",
        )
        ventilation = ventilation_column.selectbox(
            "Độ thông thoáng",
            ["Thông thoáng, có gió", "Rậm rạp, khuất gió", "Không xác định"],
            index=None,
            placeholder="Chọn độ thông thoáng",
            key="ventilation",
        )
        enemies_status = st.selectbox(
            "Tình trạng thiên địch",
            ["Có phát hiện", "Chưa phát hiện", "Không xác định"],
            index=None,
            placeholder="Chọn tình trạng thiên địch",
            key="enemies_status",
        )
        enemy_density = st.selectbox(
            "Mật độ thiên địch",
            ["Không xác định", "Thấp", "Trung bình", "Cao", "Nhiều"],
            index=None,
            placeholder="Chọn mật độ thiên địch",
            key="enemy_density",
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
    "Phân tích nguy cơ rầy xanh",
    type="primary",
    key="run_analysis",
    width="stretch",
)
st.markdown("</div>", unsafe_allow_html=True)

signature = _chu_ky_du_lieu(
    weather_source,
    tuple(weather_values) if weather_values else None,
    recent_weather,
    history_summary,
    weather_updated_at,
    age_years,
    growth_stage,
    bud_level,
    ventilation,
    enemies_status,
    enemy_density,
    tuple(enemy_species),
)

missing_crop_fields = [
    label
    for label, value in (
        ("giai đoạn sinh trưởng", growth_stage),
        ("mức độ búp non", bud_level),
        ("độ thông thoáng", ventilation),
        ("tình trạng thiên địch", enemies_status),
        ("mật độ thiên địch", enemy_density),
    )
    if value is None
]

if analyze:
    incomplete_inputs = []
    if not _gia_tri_thoi_tiet_hop_le(weather_values):
        incomplete_inputs.append("nhập đủ nhiệt độ, độ ẩm và lượng mưa hợp lệ")
    if missing_crop_fields:
        incomplete_inputs.append("chọn " + ", ".join(missing_crop_fields))

    if incomplete_inputs:
        st.error(
            "Phân tích cần đủ cả điều kiện thời tiết và tình trạng cây: "
            + "; ".join(incomplete_inputs)
            + "."
        )
        st.session_state.pop("analysis_result", None)
    elif enemies_status == "Có phát hiện" and not enemy_species:
        st.error("Hãy chọn loài thiên địch đã thấy hoặc chọn “Không rõ loài”.")
        st.session_state.pop("analysis_result", None)
    else:
        try:
            risk = int(
                du_doan_co_sinh_hoc(
                    *weather_values,
                    growth_stage=growth_stage,
                    bud_level=bud_level,
                    age_years=age_years,
                    enemy_density=enemy_density,
                )
            )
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
                enemy_density=enemy_density,
                recent_weather=recent_weather,
                recent_weather_summary=history_summary,
            )
        except (TypeError, ValueError) as exc:
            st.error(f"Không thể phân tích dữ liệu: {exc}")
            st.session_state.pop("analysis_result", None)
        else:
            st.session_state["analysis_result"] = {
                "risk": risk,
                "weather": tuple(float(value) for value in weather_values),
                "weather_source": weather_source,
                "weather_updated_at": weather_updated_at,
                "recent_weather": recent_weather,
                "history_summary": history_summary,
                "crop": {
                    "age_years": age_years,
                    "growth_stage": growth_stage,
                    "bud_level": bud_level,
                    "ventilation": ventilation,
                    "enemies_status": enemies_status,
                    "enemy_density": enemy_density,
                    "enemy_species": tuple(enemy_species),
                },
                "analysis": analysis,
                "signature": signature,
            }

result = st.session_state.get("analysis_result")
if result:
    _hien_thi_ket_qua(result, signature)
