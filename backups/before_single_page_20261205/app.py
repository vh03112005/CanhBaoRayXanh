from datetime import date, datetime, timedelta
from html import escape
import math
from pathlib import Path
import sqlite3
from urllib.parse import quote

import folium
from branca.element import Element
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

from auth import (
    bam_mat_khau,
    chuan_hoa_dien_thoai,
    kiem_tra_mat_khau,
    kiem_tra_mat_khau_moi,
)
from database import (
    cap_nhat_cai_dat,
    cap_nhat_mat_khau,
    cap_nhat_nhat_ky_kiem_chung,
    cap_nhat_ten_tai_khoan,
    danh_dau_thong_bao_da_doc,
    danh_sach_doi_che,
    danh_sach_danh_gia_nguy_co,
    danh_sach_du_bao,
    danh_sach_nhat_ky_kiem_chung,
    danh_sach_thong_bao,
    danh_sach_tinh_trang,
    lay_cai_dat,
    lay_du_bao_moi_nhat_cho_ngay,
    lay_tai_khoan,
    lay_tai_khoan_theo_dien_thoai,
    lay_tinh_trang,
    luu_du_bao,
    luu_danh_gia_nguy_co,
    luu_doi_che,
    luu_tinh_trang,
    tao_bang,
    tao_tai_khoan,
    tao_thong_bao,
    them_nhat_ky_kiem_chung,
    xoa_doi_che,
    xoa_nhat_ky_kiem_chung,
    xoa_tinh_trang,
)
from forecast import du_bao_nguy_co
from geocoding import dia_chi_tai_vi_tri, tim_dia_chi
from predict import du_doan
from recommend import khuyen_nghi


st.set_page_config(
    page_title="CHÈ THÔNG MINH | Cảnh báo rầy xanh",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

chon_vi_tri_gps = components.declare_component(
    "gps_location_picker",
    path=str(Path(__file__).resolve().parent / "components" / "geolocation"),
)

tao_bang()

RISK_LABELS = {0: "Thấp", 1: "Trung bình", 2: "Cao"}
RISK_COLORS = {"Thấp": "#2e7d32", "Trung bình": "#d99117", "Cao": "#c9463d"}
PESTS = [
    "Nhện bắt mồi",
    "Bọ rùa",
    "Ong ký sinh",
    "Bọ cánh lưới",
    "Loài khác",
    "Không nhận biết được loài",
]
PEST_ILLUSTRATIONS = [
    {
        "name": "Nhện bắt mồi",
        "description": "Ảnh đại diện một loài nhện nhỏ thuộc họ Phytoseiidae.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/4/4d/Proprioseiopsis_mexicanus_1.png",
        "author": "Monica Farfan · CC0",
        "source": "https://commons.wikimedia.org/wiki/File:Proprioseiopsis_mexicanus_1.png",
        "license": "https://creativecommons.org/publicdomain/zero/1.0/deed.en",
        "license_name": "CC0",
    },
    {
        "name": "Bọ rùa",
        "description": "Bọ rùa bảy chấm; một số loài ăn côn trùng nhỏ gây hại.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/7/77/Coccinella_septempunctata_Luc_Viatour.JPG",
        "author": "Luc Viatour",
        "source": "https://commons.wikimedia.org/wiki/File:Coccinella_septempunctata_Luc_Viatour.JPG",
        "license": "https://creativecommons.org/licenses/by-sa/3.0/",
        "license_name": "CC BY-SA 3.0",
    },
    {
        "name": "Ong ký sinh",
        "description": "Ong ký sinh thuộc họ Ichneumonidae; hình thái thay đổi theo loài.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/2/2e/Ichneumonid_Wasp_%28Ichneumonidae%29_-_B%C3%A6rum%2C_Norway_2021-07-01.jpg",
        "author": "Ryan Hodnett",
        "source": "https://commons.wikimedia.org/wiki/File:Ichneumonid_Wasp_(Ichneumonidae)_-_B%C3%A6rum,_Norway_2021-07-01.jpg",
        "license": "https://creativecommons.org/licenses/by-sa/4.0/",
        "license_name": "CC BY-SA 4.0",
    },
    {
        "name": "Bọ cánh lưới",
        "description": "Bọ cánh lưới xanh trưởng thành có cánh mỏng với gân dạng lưới.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/3/31/%28MHNT%29_Chrysoperla_carnea_-_dorsal_view.jpg",
        "author": "Didier Descouens",
        "source": "https://commons.wikimedia.org/wiki/File:(MHNT)_Chrysoperla_carnea_-_dorsal_view.jpg",
        "license": "https://creativecommons.org/licenses/by-sa/4.0",
        "license_name": "CC BY-SA 4.0",
    },
]
MENU = [
    "Trang tổng quan",
    "Đánh giá nguy cơ",
    "Cảnh báo 7 ngày",
    "Quản lý đồi chè",
    "Lịch sử đánh giá",
    "Nhật ký kiểm tra",
    "Thống kê",
    "Kiến thức về rầy xanh",
    "Thông báo",
    "Tài khoản",
]
MENU_ITEMS = [
    ("Trang tổng quan", "dashboard", "layout-dashboard"),
    ("Đánh giá nguy cơ", "assessment", "shield-check"),
    ("Cảnh báo 7 ngày", "forecast", "cloud-sun"),
    ("Quản lý đồi chè", "plots", "map-pin"),
    ("Lịch sử đánh giá", "assessment-history", "notebook-pen"),
    ("Nhật ký kiểm tra", "journal", "clipboard-check"),
    ("Thống kê", "statistics", "chart-no-axes-combined"),
    ("Kiến thức về rầy xanh", "knowledge", "book-open"),
    ("Thông báo", "notifications", "bell"),
    ("Tài khoản", "account", "user-round"),
]
LUCIDE_PATHS = {
    "leaf": '<path d="M11 20A7 7 0 0 1 4 13c0-6 8-9 16-9 0 8-3 16-9 16Z"/><path d="M8 16c2-2 5-4 9-6"/>',
    "bug": '<path d="m8 2 1.88 1.88"/><path d="M14.12 3.88 16 2"/><path d="M9 7.13V6a3 3 0 0 1 6 0v1.13"/><path d="M12 20v-6"/><path d="M8 8H4"/><path d="M20 8h-4"/><path d="M8 12H3"/><path d="M21 12h-5"/><path d="M8 16H4"/><path d="M20 16h-4"/><path d="M8 8a4 4 0 0 0-4 4v3a5 5 0 0 0 10 0v-3a4 4 0 0 0-4-4Z"/>',
    "layout-dashboard": '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
    "cloud-sun": '<path d="M12 2v2"/><path d="m4.93 4.93 1.42 1.42"/><path d="M20 12h2"/><path d="m19.07 4.93-1.42 1.42"/><path d="M15.5 9.5a5 5 0 0 0-9.4 2.1A4.5 4.5 0 0 0 6.5 20H18a4 4 0 0 0 0-8h-.5"/>',
    "map-pin": '<path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
    "clipboard-check": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4.5h6"/><path d="m9 13 2 2 4-4"/>',
    "shield-check": '<path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z"/><path d="m9 12 2 2 4-4"/>',
    "notebook-pen": '<path d="M12 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M8 2v4"/><path d="M4 6h4"/><path d="M4 10h4"/><path d="M4 14h4"/><path d="M4 18h4"/><path d="m16 5 3 3"/><path d="m14 7 5-5 3 3-5 5-4 1Z"/>',
    "chart-no-axes-combined": '<path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-5 5"/><path d="M15 9h4v4"/>',
    "book-open": '<path d="M12 7v14"/><path d="M3 18V5a2 2 0 0 1 2-2h3a4 4 0 0 1 4 4 4 4 0 0 1 4-4h3a2 2 0 0 1 2 2v13"/><path d="M3 18a2 2 0 0 0 2 2h3a4 4 0 0 1 4 1 4 4 0 0 1 4-1h3a2 2 0 0 0 2-2"/>',
    "sliders-horizontal": '<path d="M21 4h-7"/><path d="M10 4H3"/><path d="M21 12h-9"/><path d="M8 12H3"/><path d="M21 20h-5"/><path d="M12 20H3"/><circle cx="12" cy="4" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="14" cy="20" r="2"/>',
    "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/>',
    "user-round": '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
    "log-out": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
    "thermometer": '<path d="M14 14.76V5a2 2 0 0 0-4 0v9.76a4 4 0 1 0 4 0Z"/><path d="M12 11v5"/>',
    "droplets": '<path d="M7 16.3A4 4 0 0 1 3 12c0-2.2 4-8 4-8s4 5.8 4 8a4 4 0 0 1-4 4.3Z"/><path d="M17 20a4 4 0 0 1-4-4.3c0-2.2 4-8 4-8s4 5.8 4 8a4 4 0 0 1-4 4.3Z"/>',
    "cloud-rain": '<path d="M20 16.2A4.5 4.5 0 0 0 18.5 7H17A6 6 0 1 0 5 9.5"/><path d="M8 16v2"/><path d="M8 22v-2"/><path d="M16 16v2"/><path d="M16 22v-2"/><path d="M12 18v2"/>',
    "calendar-days": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/><path d="M8 14h.01"/><path d="M12 14h.01"/><path d="M16 14h.01"/><path d="M8 18h.01"/><path d="M12 18h.01"/>',
}
WEEKDAYS = [
    "Thứ Hai",
    "Thứ Ba",
    "Thứ Tư",
    "Thứ Năm",
    "Thứ Sáu",
    "Thứ Bảy",
    "Chủ Nhật",
]

def lucide_icon(name, class_name="lucide-icon"):
    return (
        f'<svg class="{class_name}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{LUCIDE_PATHS[name]}</svg>'
    )


def lucide_data_uri(name):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        'fill="none" stroke="#000" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round">{LUCIDE_PATHS[name]}</svg>'
    )
    return f'url("data:image/svg+xml,{quote(svg, safe="")}")'


NAV_ICON_RULES = []
for _, slug, icon_name in MENU_ITEMS:
    NAV_ICON_RULES.append(
        f".st-key-nav_{slug} button::before"
        f"{{--nav-icon:{lucide_data_uri(icon_name)};}}"
    )
NAV_ICON_RULES.extend(
    [
        ".st-key-topbar_notifications button::before"
        f"{{--nav-icon:{lucide_data_uri('bell')};}}",
    ]
)
for metric_name, icon_name in {
    "temperature": "thermometer",
    "humidity": "droplets",
    "rainfall": "cloud-rain",
    "risk": "shield-check",
}.items():
    NAV_ICON_RULES.append(
        f".st-key-metric_{metric_name} [data-testid=stMetric]"
        "{position:relative;padding-right:48px;}"
        f".st-key-metric_{metric_name} [data-testid=stMetric]::before"
        f"{{content:'';position:absolute;top:18px;right:17px;width:20px;height:20px;"
        f"background:#4d8c50;opacity:.82;-webkit-mask:{lucide_data_uri(icon_name)} center/contain no-repeat;"
        f"mask:{lucide_data_uri(icon_name)} center/contain no-repeat;}}"
    )

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700;800&display=swap');
    :root { color-scheme: light; --sidebar-width:250px; --forest:#153E2B; --green:#2E7D32; --canvas:#F4F6F3; --ink:#1d3025; --muted:#718075; --line:#e6ebe5; }
    html, body, [class*="css"] { font-family: "Be Vietnam Pro", Inter, sans-serif; }
    .stApp, [data-testid="stAppViewContainer"] { background: var(--canvas); color: var(--ink); }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stToolbar"], [data-testid="stDecoration"], .stAppDeployButton, footer { display:none !important; }
    [data-testid="stSidebar"] { background: var(--forest); border-right: 1px solid rgba(255,255,255,.07); min-width:250px; width:250px; }
    [data-testid="stSidebar"] > div, [data-testid="stSidebarContent"] { background:var(--forest); }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.45rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#c6d9cd; }
    [data-testid="stSidebar"] > div:first-child { padding:1.15rem .85rem 1.2rem; }
    .block-container { max-width:1460px; padding:1rem 2rem 2.5rem; }
    h1, h2, h3, h4 { color:var(--forest); letter-spacing:-.025em; }
    h1 { font-size:clamp(1.7rem,3vw,2.45rem); }
    h2 { font-size:1.45rem; }
    h3 { font-size:1.2rem; }
    .lucide-icon { width:1.15rem; height:1.15rem; vertical-align:-.22rem; flex:none; }
    .brand-lockup { display:flex; align-items:center; gap:11px; padding:.25rem .25rem .9rem; }
    .brand-mark { width:40px; height:40px; display:grid; place-items:center; color:#e7f2e9; background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.12); border-radius:13px; }
    .brand-name { color:#fff; font-size:1rem; line-height:1.25; font-weight:800; letter-spacing:.015em; }
    .brand-caption { color:#b6cfbf; font-size:.66rem; letter-spacing:.08em; text-transform:uppercase; margin-top:3px; }
    [data-testid="stSidebar"] .stButton { margin:.06rem 0; }
    [data-testid="stSidebar"] .stButton button { min-height:43px; padding:.55rem .75rem; border:1px solid transparent; border-radius:11px; background:transparent; color:#d5e4d9; text-align:left; justify-content:flex-start; font-weight:550; transition:background .16s ease,color .16s ease,transform .16s ease; }
    [data-testid="stSidebar"] .stButton button:hover { background:rgba(255,255,255,.09); border-color:transparent; color:#fff; transform:translateX(2px); }
    [data-testid="stSidebar"] .stButton button::before { content:""; display:inline-block; width:18px; height:18px; margin-right:12px; flex:none; background:currentColor; -webkit-mask:var(--nav-icon) center/contain no-repeat; mask:var(--nav-icon) center/contain no-repeat; }
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"] { background:#2e7d32; color:#fff; box-shadow:0 6px 16px rgba(5,25,13,.18); }
    [data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"]:hover { background:#36883a; }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] label { color:#d4e4d8; font-size:.78rem; }
    [data-testid="stSidebar"] [data-baseweb="select"] > div { background:#1b4a34; border-color:#35614a; color:#fff; border-radius:10px; }
    [data-testid="stSidebar"] hr { border-color:rgba(255,255,255,.12); }
    .st-key-app_topbar { background:#fff; border:1px solid var(--line); border-radius:16px; padding:.78rem 1rem; margin-bottom:1.2rem; box-shadow:0 3px 14px rgba(29,48,37,.035); }
    .st-key-app_topbar [data-testid="stHorizontalBlock"] { align-items:center; }
    .topbar-title { font-weight:750; font-size:1.08rem; line-height:1.3; color:var(--forest); }
    .topbar-subtitle { color:var(--muted); font-size:.77rem; margin-top:3px; }
    .st-key-app_topbar [data-testid="stSelectbox"] label { display:none; }
    .st-key-app_topbar [data-baseweb="select"] > div { border-radius:10px; background:#f7f9f6; border-color:var(--line); min-height:40px; }
    .st-key-topbar_notifications button { min-height:40px; border-radius:11px; border-color:var(--line); color:#385542; background:#fff; font-weight:650; }
    .st-key-topbar_notifications button::before { content:""; display:inline-block; width:18px; height:18px; margin-right:8px; background:currentColor; -webkit-mask:var(--nav-icon) center/contain no-repeat; mask:var(--nav-icon) center/contain no-repeat; vertical-align:-4px; }
    .st-key-account_menu button { width:42px; height:42px; padding:0; border-radius:50%; background:#e9f1e8; border:1px solid #d7e5d6; color:var(--forest); font-weight:750; }
    .notification-item { padding:.9rem 0; border-bottom:1px solid var(--line); }
    [data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:15px; padding:17px 18px; box-shadow:0 4px 16px rgba(29,48,37,.045); min-height:112px; }
    [data-testid="stMetricLabel"] { color:var(--muted); font-size:.82rem; font-weight:550; }
    [data-testid="stMetricValue"] { color:var(--forest); font-weight:750; }
    [data-testid="stForm"] { background:#fff; border:1px solid var(--line); border-radius:16px; padding:1.15rem 1.25rem; box-shadow:0 4px 16px rgba(29,48,37,.035); }
    [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stDateInput"] input, [data-testid="stTextArea"] textarea { border-radius:10px; background:#fff; border-color:#dfe6df; }
    div[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:14px; overflow:hidden; background:#fff; }
    [data-testid="stExpander"] { background:#fff; border:1px solid var(--line); border-radius:13px; }
    [data-testid="stPlotlyChart"] > div { border-radius:14px; }
    .hero { min-height:198px; padding:27px 32px; border-radius:18px; overflow:hidden; display:flex; flex-direction:column; justify-content:center; color:#fff; margin:0 0 1.2rem; background:linear-gradient(90deg,rgba(13,46,29,.90) 0%,rgba(19,61,38,.68) 52%,rgba(19,61,38,.14) 100%),url("https://images.unsplash.com/photo-1563911302283-d2bc129e7570?auto=format&fit=crop&w=1900&q=88") center 48%/cover; }
    .hero h1 { color:#fff; margin:5px 0 7px; font-size:clamp(1.8rem,3vw,2.4rem); }
    .hero p { color:#eff5e9; margin:0; max-width:680px; }
    .eyebrow { color:#d7edbe; font-weight:700; font-size:.73rem; letter-spacing:.14em; }
    .risk-banner { border-radius:13px; padding:14px 17px; margin:.6rem 0 1rem; background:#edf5e9; border:1px solid #d3e6ca; color:#315d35; }
    .risk-banner.medium { background:#fff5e4; border-color:#f1dfb8; color:#805516; }
    .risk-banner.high { background:#fff0ed; border-color:#f1d0c9; color:#87392e; }
    .stButton > button, .stDownloadButton > button { border-radius:10px; font-weight:650; transition:all .16s ease; }
    .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] { background:#2e7d32; border-color:#2e7d32; }
    .stButton > button[kind="primary"]:hover { background:#256b29; border-color:#256b29; }
    .st-key-dashboard_forecast_days [data-testid="stHorizontalBlock"] { gap:.45rem; }
    [class*="st-key-dashboard_day_risk_"] { height:100%; min-height:130px; padding:.45rem .45rem .15rem; background:#fff; border:1px solid var(--line); border-top:3px solid #2e7d32; border-radius:12px; box-shadow:0 3px 12px rgba(29,48,37,.035); text-align:center; }
    [class*="st-key-dashboard_day_risk_1"] { border-top-color:#d99117; }
    [class*="st-key-dashboard_day_risk_2"] { border-top-color:#c9463d; }
    [class*="st-key-dashboard_day_risk_"] button { min-height:54px; padding:.35rem .2rem; background:transparent; border:0; color:var(--forest); white-space:pre-line; line-height:1.45; font-size:.77rem; font-weight:700; }
    [class*="st-key-dashboard_day_risk_"] button:hover { background:#f4f7f3; border:0; }
    .forecast-risk { display:inline-block; padding:.18rem .5rem; border-radius:999px; background:#e9f4e8; color:#286c2e; font-size:.7rem; font-weight:700; }
    .forecast-risk.risk-1 { background:#fff3dd; color:#85580d; }
    .forecast-risk.risk-2 { background:#ffebe8; color:#9d342a; }
    .st-key-dashboard_field_status { background:#fff; border:1px solid var(--line); border-radius:15px; padding:1rem 1.15rem; box-shadow:0 4px 16px rgba(29,48,37,.035); }
    .pest-reference { min-height:110px; display:grid; place-items:center; margin-bottom:.65rem; border-radius:13px; background:#edf4ec; color:#2e7d32; }
    .st-key-auth-shell { max-width:1160px; margin:2vh auto 0; }
    .st-key-auth-shell [data-testid="stHorizontalBlock"] { align-items:stretch; gap:0!important; overflow:hidden; background:#fff; border:1px solid #e7ece6; border-radius:24px; box-shadow:0 16px 54px rgba(21,62,43,.10); }
    .st-key-auth-shell [data-testid="stColumn"] { padding:0; }
    .auth-visual { min-height:650px; height:100%; padding:38px; display:flex; flex-direction:column; justify-content:space-between; color:#fff; background:linear-gradient(180deg,rgba(13,46,29,.14),rgba(13,46,29,.88)),url("https://images.unsplash.com/photo-1563911302283-d2bc129e7570?auto=format&fit=crop&w=1500&q=88") center/cover; }
    .auth-visual .brand-lockup { padding:0; }
    .auth-visual .brand-mark { background:rgba(255,255,255,.18); }
    .auth-visual .brand-name,.auth-visual .brand-caption { color:#fff; }
    .auth-message { max-width:470px; }
    .auth-message h1 { color:#fff; font-size:clamp(2rem,4vw,3rem); line-height:1.13; margin:.8rem 0; }
    .auth-message p { color:#e9f1e9; font-size:1rem; line-height:1.7; }
    .auth-proof { color:#dbe9dc; font-size:.8rem; margin-top:1.5rem; }
    .st-key-auth-form-panel { padding:clamp(24px,4vw,54px); display:flex; flex-direction:column; justify-content:center; min-height:650px; }
    .auth-heading { margin-bottom:1.15rem; }
    .auth-heading h2 { margin:0 0 .4rem; font-size:1.6rem; }
    .auth-heading p { color:var(--muted); margin:0; font-size:.9rem; }
    .st-key-auth-form-panel [data-testid="stTabs"] [data-baseweb="tab-list"] { background:#f1f5f0; border-radius:11px; padding:4px; gap:4px; }
    .st-key-auth-form-panel [data-testid="stTabs"] [data-baseweb="tab"] { border-radius:8px; }
    body:has(.auth-visual) [data-testid="stSidebar"] { display:none!important; }
    body:has(.auth-visual) [data-testid="stHeader"] { height:0!important; }
    body:has(.auth-visual) .block-container { max-width:100%; padding:1rem 1.3rem 2rem; }
    /*NAV_ICON_RULES*/
    @media (max-width:700px) {
      .block-container { padding:.65rem .75rem 1.5rem; }
      .hero { min-height:176px; padding:22px 20px; border-radius:15px; }
      [data-testid="stMetric"] { padding:12px; min-height:100px; }
      .st-key-app_topbar { padding:.65rem; }
      .st-key-auth-shell { margin:0 auto; }
      .auth-visual { min-height:265px; padding:22px; }
      .st-key-auth-form-panel { min-height:0; padding:24px 20px; }
    }
    @media (max-width:640px) {
      [data-testid="stHorizontalBlock"] { flex-wrap:wrap!important; row-gap:.75rem; }
      main [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex:1 1 100%!important; width:100%!important; min-width:100%!important; }
      main [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has([data-testid="stMetric"]) { flex:1 1 calc(50% - .5rem)!important; width:calc(50% - .5rem)!important; min-width:calc(50% - .5rem)!important; }
      .st-key-dashboard_forecast_days [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has([class*="st-key-dashboard_day_risk_"]) { flex:1 1 calc(50% - .5rem)!important; width:calc(50% - .5rem)!important; min-width:calc(50% - .5rem)!important; }
      .st-key-auth-shell [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex:1 1 100%!important; width:100%!important; min-width:100%!important; }
      .st-key-app_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) { flex:1 1 calc(100% - 50px)!important; width:calc(100% - 50px)!important; min-width:calc(100% - 50px)!important; order:1; }
      .st-key-app_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) { flex:0 0 42px!important; width:42px!important; min-width:42px!important; order:2; }
      .st-key-app_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) { flex:1 1 calc(64% - .5rem)!important; width:calc(64% - .5rem)!important; min-width:calc(64% - .5rem)!important; order:3; }
      .st-key-app_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) { flex:1 1 calc(36% - .5rem)!important; width:calc(36% - .5rem)!important; min-width:calc(36% - .5rem)!important; order:4; }
      .topbar-title { font-size:1rem; }
      .st-key-account_menu button { width:38px; height:38px; }
    }
    </style>
    """.replace("/*NAV_ICON_RULES*/", "\n".join(NAV_ICON_RULES)),
    unsafe_allow_html=True,
)


def hien_thi_banner(plot=None):
    if (
        st.session_state.get("user_id") is None
        or st.session_state.get("main_menu") != "Trang tổng quan"
    ):
        return
    plot_name = (
        plot["ten"]
        if plot
        else st.session_state.get("selected_plot_name", "Đồi chè đang theo dõi")
    )
    st.markdown(
        f"""
        <section class="hero">
          <div class="eyebrow">NÔNG NGHIỆP SỐ · THÁI NGUYÊN</div>
          <h1>{escape(plot_name)}</h1>
          <p>Theo dõi thời tiết, nhận biết nguy cơ và lưu lại quan sát tại đồi chè · {date.today():%d/%m/%Y}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def chuyen_trang_tinh_trang():
    plot_id = st.session_state.get("selected_plot_id")
    if plot_id is not None:
        st.session_state[f"assessment_task_{plot_id}"] = "Cập nhật tình trạng định kỳ"
    st.session_state["main_menu"] = "Đánh giá nguy cơ"


def hien_thi_muc_nguy_co(risk):
    nhan = RISK_LABELS[int(risk)]
    style = {0: "", 1: "medium", 2: "high"}[int(risk)]
    noi_dung = {
        0: "Nguy cơ thấp — tiếp tục theo dõi định kỳ.",
        1: "Nguy cơ trung bình — chú ý kiểm tra búp và lá non.",
        2: "Nguy cơ cao — tăng cường kiểm tra thực tế tại đồi chè.",
    }[int(risk)]
    st.markdown(
        f'<div class="risk-banner {style}"><strong>Nguy cơ {nhan}</strong> · {noi_dung}</div>',
        unsafe_allow_html=True,
    )


def trang_dang_nhap():
    notice = st.session_state.pop("auth_notice", None)
    with st.container(key="auth-shell"):
        visual, form = st.columns([1.06, .94], gap=None)
        with visual:
            st.markdown(
                f"""
                <section class="auth-visual">
                  <div class="brand-lockup">
                    <span class="brand-mark">{lucide_icon("leaf")}</span>
                    <span><span class="brand-name">CHÈ THÔNG MINH</span><br>
                    <span class="brand-caption">Theo dõi đồi chè, chủ động canh tác</span></span>
                  </div>
                  <div class="auth-message">
                    <div class="eyebrow">NÔNG NGHIỆP SỐ · THÁI NGUYÊN</div>
                    <h1>Hiểu đồi chè.<br>Chủ động mỗi ngày.</h1>
                    <p>Dự báo thời tiết, theo dõi nguy cơ rầy xanh và lưu lại những gì bà con quan sát ngoài thực địa.</p>
                    <div class="auth-proof">Dữ liệu thời tiết Open-Meteo · Lịch sử riêng cho từng tài khoản</div>
                  </div>
                </section>
                """,
                unsafe_allow_html=True,
            )

        with form:
            with st.container(key="auth-form-panel"):
                st.markdown(
                    '<div class="auth-heading"><h2>Chào mừng trở lại</h2>'
                    '<p>Đăng nhập để tiếp tục quản lý đồi chè của bạn.</p></div>',
                    unsafe_allow_html=True,
                )
                if notice:
                    st.success(notice)
                login_tab, register_tab = st.tabs(["Đăng nhập", "Tạo tài khoản"])
                with login_tab:
                    show_password = st.checkbox("Hiện mật khẩu", key="login_show_password")
                    with st.form("login_form"):
                        phone = st.text_input("Số điện thoại", autocomplete="tel")
                        password = st.text_input(
                            "Mật khẩu",
                            type="default" if show_password else "password",
                            autocomplete="current-password",
                        )
                        submit = st.form_submit_button(
                            "Đăng nhập", type="primary", width="stretch"
                        )
                    if submit:
                        try:
                            normalized_phone = chuan_hoa_dien_thoai(phone)
                        except ValueError as exc:
                            st.error(str(exc))
                        else:
                            account = lay_tai_khoan_theo_dien_thoai(normalized_phone)
                            if not account or not kiem_tra_mat_khau(
                                password, account["password_hash"]
                            ):
                                st.error("Số điện thoại hoặc mật khẩu chưa chính xác.")
                            else:
                                st.session_state.clear()
                                st.session_state["user_id"] = account["id"]
                                st.session_state["full_name"] = account["full_name"]
                                st.session_state["main_menu"] = "Trang tổng quan"
                                st.rerun()

                with register_tab:
                    show_password = st.checkbox(
                        "Hiện mật khẩu đăng ký", key="register_show_password"
                    )
                    with st.form("register_form"):
                        full_name = st.text_input("Họ và tên")
                        phone = st.text_input("Số điện thoại", autocomplete="tel")
                        password = st.text_input(
                            "Mật khẩu (ít nhất 8 ký tự)",
                            type="default" if show_password else "password",
                            autocomplete="new-password",
                        )
                        confirm = st.text_input(
                            "Xác nhận mật khẩu",
                            type="default" if show_password else "password",
                            autocomplete="new-password",
                        )
                        submit = st.form_submit_button(
                            "Tạo tài khoản", type="primary", width="stretch"
                        )
                    if submit:
                        if not full_name.strip():
                            st.error("Vui lòng nhập họ và tên.")
                        elif password != confirm:
                            st.error("Mật khẩu xác nhận chưa trùng khớp.")
                        else:
                            try:
                                normalized_phone = chuan_hoa_dien_thoai(phone)
                                kiem_tra_mat_khau_moi(password)
                                tao_tai_khoan(
                                    full_name.strip(),
                                    normalized_phone,
                                    bam_mat_khau(password),
                                )
                            except ValueError as exc:
                                st.error(str(exc))
                            except sqlite3.IntegrityError:
                                st.error("Số điện thoại này đã được đăng ký.")
                            else:
                                st.session_state["auth_notice"] = (
                                    "Đăng ký thành công. Hãy đăng nhập bằng số điện thoại vừa đăng ký."
                                )
                                st.rerun()


@st.cache_data(ttl=1800)
def lay_du_bao_cache(latitude, longitude):
    forecast = du_bao_nguy_co(latitude=latitude, longitude=longitude).copy()
    forecast["risk"] = forecast["risk"].astype(int)
    forecast["risk_level"] = forecast["risk"].map(RISK_LABELS)
    return forecast, datetime.now()


def tao_thong_bao_cho_du_bao(user_id, plot, forecast):
    today = date.today()
    current = forecast[forecast["date"].astype(str).str[:10] == today.isoformat()]
    if not current.empty and int(current.iloc[0]["risk"]) == 2:
        tao_thong_bao(
            user_id,
            plot["id"],
            "nguy_co_cao",
            f'Dự báo nguy cơ cao hôm nay tại đồi chè “{plot["ten"]}”. Hãy kiểm tra thực tế.',
            f'high:{plot["id"]}:{today.isoformat()}',
        )
        previous = lay_du_bao_moi_nhat_cho_ngay(user_id, plot["id"], today - timedelta(days=1))
        if previous and int(previous["risk"]) < 2:
            tao_thong_bao(
                user_id,
                plot["id"],
                "chuyen_muc_cao",
                f'Mức nguy cơ tại đồi chè “{plot["ten"]}” chuyển lên cao so với dự báo ngày trước.',
                f'transition:{plot["id"]}:{today.isoformat()}',
            )

    sorted_forecast = forecast.sort_values("date")
    high_dates = [
        pd.Timestamp(row["date"]).date()
        for _, row in sorted_forecast.iterrows()
        if int(row["risk"]) == 2
    ]
    for first_date in high_dates:
        consecutive = [
            first_date + timedelta(days=offset)
            for offset in range(3)
        ]
        if all(day in high_dates for day in consecutive):
            tao_thong_bao(
                user_id,
                plot["id"],
                "nhieu_ngay_nguy_co_cao",
                f'Có ít nhất 3 ngày liên tiếp dự báo nguy cơ cao tại đồi chè “{plot["ten"]}”.',
                f'consecutive:{plot["id"]}:{first_date.isoformat()}',
            )
            break


def tinh_trang_den_han(plot, statuses):
    latest = statuses[0] if statuses else None
    if not latest:
        return True, False, None
    last_date = date.fromisoformat(latest["observed_on"])
    age = (date.today() - last_date).days
    interval = 1 if plot["update_cycle"] == "daily" else 7
    return age >= interval, age > max(7, interval * 2), age


def tao_thong_bao_cap_nhat(user_id, plot, statuses):
    due, stale, age = tinh_trang_den_han(plot, statuses)
    today = date.today().isoformat()
    if due:
        detail = "chưa có lần cập nhật nào" if age is None else f"đã {age} ngày"
        tao_thong_bao(
            user_id,
            plot["id"],
            "den_han_cap_nhat",
            f'Cập nhật tình trạng đồi chè “{plot["ten"]}”: {detail}.',
            f'update-due:{plot["id"]}:{today}',
        )
    if stale:
        tao_thong_bao(
            user_id,
            plot["id"],
            "thong_tin_cu",
            f'Tình trạng thực địa của đồi chè “{plot["ten"]}” đã cũ; cần kiểm tra lại.',
            f'stale:{plot["id"]}:{today}',
        )


def lay_du_bao(plot, user_id, force=False):
    if force:
        lay_du_bao_cache.clear()
    try:
        forecast, fetched_at = lay_du_bao_cache(plot["latitude"], plot["longitude"])
    except requests.RequestException as exc:
        st.error(f"Không thể kết nối Open-Meteo: {exc}")
        saved = danh_sach_du_bao(user_id, plot["id"])
        if not saved:
            st.warning("Chưa có dự báo đã lưu để xem ngoại tuyến.")
            return None, None, False
        fetched_at_text = max(row["fetched_at"] for row in saved)
        latest = [row for row in saved if row["fetched_at"] == fetched_at_text]
        forecast = pd.DataFrame(latest)
        forecast["date"] = forecast["forecast_date"]
        forecast["risk_level"] = forecast["risk"].map(RISK_LABELS)
        forecast = forecast.sort_values("date").reset_index(drop=True)
        fetched_at = datetime.fromisoformat(fetched_at_text)
        st.warning(
            f"Đang hiển thị dự báo đã lưu lúc {fetched_at.strftime('%d/%m/%Y %H:%M')}; "
            "không có dữ liệu thời tiết mới."
        )
        return forecast, fetched_at, False
    except (KeyError, ValueError) as exc:
        st.error(f"Dữ liệu dự báo không hợp lệ: {exc}")
        return None, None, False

    try:
        luu_du_bao(user_id, plot["id"], forecast, fetched_at)
    except (sqlite3.Error, ValueError, RuntimeError) as exc:
        st.error(f"Không lưu được lịch sử dự báo: {exc}")
    else:
        tao_thong_bao_cho_du_bao(user_id, plot, forecast)
    return forecast, fetched_at, True


def hien_thi_cap_nhat_thoi_tiet(plot, user_id, key):
    force = st.button("↻ Cập nhật dữ liệu thời tiết", key=key)
    return lay_du_bao(plot, user_id, force=force)


def lay_trang_thai_moi_nhat(user_id, plot_id):
    statuses = danh_sach_tinh_trang(user_id, plot_id)
    return statuses, statuses[0] if statuses else None


def hien_thi_trang_thai(plot, latest):
    if not latest:
        st.info("Chưa có cập nhật thực địa cho đồi chè này.")
        return
    last_date = date.fromisoformat(latest["observed_on"])
    age = (date.today() - last_date).days
    a, b, c = st.columns(3)
    a.metric("Ngày cập nhật", last_date.strftime("%d/%m/%Y"))
    b.metric("Giai đoạn sinh trưởng", latest["growth_stage"])
    c.metric("Tình trạng búp/lá non", latest["bud_leaf_state"])
    st.caption(
        f"Thiên địch: {latest['enemies_status']} · "
        f"{latest['enemy_types'] or 'Chưa ghi nhận loài cụ thể'} · "
        f"Cập nhật cách đây {age} ngày."
    )
    _, stale, _ = tinh_trang_den_han(plot, [latest])
    if stale:
        st.warning("Thông tin thực địa đã cũ; khuyến nghị cụ thể cần được xác nhận lại.")


def tao_bieu_do_nguy_co(forecast):
    chart = forecast.assign(level=forecast["risk"].astype(int) + 1)
    fig = px.bar(
        chart,
        x="date",
        y="level",
        color="risk_level",
        color_discrete_map=RISK_COLORS,
        text="risk_level",
    )
    fig.update_traces(
        textposition="inside",
        marker_line_width=0,
        hovertemplate="%{x|%d/%m/%Y}<br>Nguy cơ %{customdata[0]}<extra></extra>",
        customdata=chart[["risk_level"]].values,
    )
    fig.update_yaxes(
        tickvals=[1, 2, 3],
        ticktext=["Thấp", "Trung bình", "Cao"],
        range=[0, 3.5],
        title=None,
        gridcolor="#e8ece4",
    )
    fig.update_xaxes(title=None, tickformat="%d/%m", gridcolor="#eef0eb")
    fig.update_layout(
        height=320,
        margin=dict(l=12, r=12, t=16, b=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend_title=None,
        legend_orientation="h",
        legend_y=-.2,
        font=dict(color="#526558"),
    )
    return fig


def tao_bang_du_bao(forecast):
    table = forecast[
        [
            "date",
            "temperature_mean",
            "temperature_max",
            "temperature_min",
            "humidity",
            "rainfall",
            "risk_level",
        ]
    ].copy()
    table["date"] = pd.to_datetime(table["date"]).dt.strftime("%d/%m/%Y")
    return table.rename(
        columns={
            "date": "Ngày",
            "temperature_mean": "Nhiệt độ TB (°C)",
            "temperature_max": "Cao nhất (°C)",
            "temperature_min": "Thấp nhất (°C)",
            "humidity": "Độ ẩm (%)",
            "rainfall": "Lượng mưa (mm)",
            "risk_level": "Nguy cơ",
        }
    )


def hien_thi_loi_khuyen(forecast, latest, stale):
    current = forecast.iloc[0]
    recommendations = khuyen_nghi(
        int(current["risk"]),
        latest["growth_stage"] if latest else "Chưa xác định",
        latest["enemies_status"] if latest else "Không xác định",
        tinh_trang_bup_la=latest["bud_leaf_state"] if latest else "Chưa xác định",
        thong_tin_cu=stale,
    )
    for item in recommendations:
        st.markdown(f"- {item}")


def hien_thi_the_bao_7_ngay(forecast, plot_id):
    with st.container(key="dashboard_forecast_days"):
        columns = st.columns(7)
        for index, (_, row) in enumerate(forecast.iterrows()):
            day = pd.to_datetime(row["date"])
            risk = int(row["risk"])
            with columns[index]:
                with st.container(key=f"dashboard_day_risk_{risk}_{index}"):
                    if st.button(
                        f"{WEEKDAYS[day.weekday()]}\n{day:%d/%m}",
                        key=f"dashboard_forecast_day_{index}",
                        help=f"Mở cảnh báo chi tiết ngày {day:%d/%m/%Y}",
                        width="stretch",
                    ):
                        st.session_state["forecast_selected_date"] = day.date().isoformat()
                        st.session_state["forecast_selected_plot_id"] = plot_id
                        st.session_state["main_menu"] = "Cảnh báo 7 ngày"
                        st.rerun()
                    st.markdown(
                        f'<div class="forecast-risk risk-{risk}">'
                        f'{escape(RISK_LABELS[risk])}</div>',
                        unsafe_allow_html=True,
                    )
                    st.caption(
                        f"{row['temperature_mean']:.0f}° · "
                        f"{row['humidity']:.0f}% · {row['rainfall']:.1f} mm"
                    )


def trang_tong_quan(plot, user, user_id):
    st.session_state["selected_plot_name"] = plot["ten"]
    hien_thi_banner(plot)
    st.caption(f"Hôm nay · {date.today():%d/%m/%Y} · {plot['ten']}")

    statuses, latest = lay_trang_thai_moi_nhat(user_id, plot["id"])
    tao_thong_bao_cap_nhat(user_id, plot, statuses)
    forecast, fetched_at, live = hien_thi_cap_nhat_thoi_tiet(
        plot, user_id, "refresh_dashboard"
    )
    if forecast is not None and not forecast.empty:
        today = forecast.iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            with st.container(key="metric_temperature"):
                st.metric("Nhiệt độ trung bình", f"{today['temperature_mean']:.1f} °C")
        with c2:
            with st.container(key="metric_humidity"):
                st.metric("Độ ẩm không khí", f"{today['humidity']:.0f}%")
        with c3:
            with st.container(key="metric_rainfall"):
                st.metric("Lượng mưa", f"{today['rainfall']:.1f} mm")
        with c4:
            with st.container(key="metric_risk"):
                st.metric("Nguy cơ rầy xanh", RISK_LABELS[int(today["risk"])])
        st.markdown("#### Lịch cảnh báo 7 ngày")
        hien_thi_the_bao_7_ngay(forecast, plot["id"])
        hien_thi_muc_nguy_co(today["risk"])
        st.caption(
            f"Dữ liệu thời tiết {('cập nhật' if live else 'đã lưu')} lúc "
            f"{fetched_at.strftime('%d/%m/%Y %H:%M')} · Nguồn: Open-Meteo"
        )
        a, b, c = st.columns(3)
        a.metric("Ngày nguy cơ thấp", int((forecast["risk"] == 0).sum()))
        b.metric("Ngày nguy cơ trung bình", int((forecast["risk"] == 1).sum()))
        c.metric("Ngày nguy cơ cao", int((forecast["risk"] == 2).sum()))
        left, right = st.columns([1.5, 1])
        with left:
            with st.container(border=True, key="dashboard_chart_card"):
                st.markdown("#### Diễn biến nguy cơ")
                st.plotly_chart(tao_bieu_do_nguy_co(forecast), width="stretch")
        with right:
            with st.container(border=True, key="dashboard_guidance_card"):
                st.markdown("#### Kết luận và nhắc nhở")
                _, stale, _ = tinh_trang_den_han(plot, statuses)
                hien_thi_loi_khuyen(forecast, latest, stale)
        if any(int(risk) == 2 for risk in forecast["risk"]):
            high_dates = [
                pd.to_datetime(row["date"]).strftime("%d/%m")
                for _, row in forecast.iterrows()
                if int(row["risk"]) == 2
            ]
            st.warning("Ngày cần ưu tiên kiểm tra: " + ", ".join(high_dates))
    else:
        st.info("Chưa có dự báo thời tiết. Có thể cập nhật lại khi kết nối Open-Meteo.")

    with st.container(border=True, key="dashboard_field_status"):
        st.markdown("#### Tình trạng đồi chè mới nhất")
        hien_thi_trang_thai(plot, latest)
        st.button(
            "Cập nhật tình trạng đồi chè",
            on_click=chuyen_trang_tinh_trang,
            type="primary",
        )


def trang_canh_bao(plot, user_id):
    hien_thi_banner()
    st.caption(f"Đồi chè: {plot['ten']} · {plot['dia_chi'] or 'Chưa có địa chỉ'}")
    statuses, latest = lay_trang_thai_moi_nhat(user_id, plot["id"])
    _, stale, _ = tinh_trang_den_han(plot, statuses)
    forecast, fetched_at, live = hien_thi_cap_nhat_thoi_tiet(
        plot, user_id, "refresh_forecast"
    )
    if forecast is None or forecast.empty:
        st.info("Chưa có dữ liệu dự báo.")
        return
    st.caption(
        f"Dữ liệu {'mới' if live else 'đã lưu'} · "
        f"{fetched_at.strftime('%d/%m/%Y %H:%M')} · Open-Meteo"
    )
    selected_date = st.session_state.get("forecast_selected_date")
    if st.session_state.get("forecast_selected_plot_id") not in (None, plot["id"]):
        selected_date = None
    if selected_date:
        selected_row = forecast[forecast["date"].astype(str).str[:10] == selected_date]
        if not selected_row.empty:
            selected = selected_row.iloc[0]
            st.info(
                f"Ngày bạn chọn: {pd.to_datetime(selected_date):%d/%m/%Y} · "
                f"Nguy cơ {RISK_LABELS[int(selected['risk'])]} · "
                f"{selected['temperature_mean']:.1f} °C · "
                f"Độ ẩm {selected['humidity']:.0f}% · "
                f"Mưa {selected['rainfall']:.1f} mm"
            )
            st.markdown("#### Kết luận và nhắc nhở cho ngày đã chọn")
            if latest:
                st.caption(
                    f"Tình trạng thực địa gần nhất ({date.fromisoformat(latest['observed_on']):%d/%m/%Y}): "
                    f"{latest['growth_stage']}; búp/lá non: {latest['bud_leaf_state']}; "
                    f"thiên địch: {latest['enemies_status']}."
                )
            else:
                st.caption("Chưa có tình trạng thực địa; không suy đoán giai đoạn cây hoặc thiên địch.")
            for recommendation in khuyen_nghi(
                int(selected["risk"]),
                latest["growth_stage"] if latest else "Chưa xác định",
                latest["enemies_status"] if latest else "Không xác định",
                tinh_trang_bup_la=latest["bud_leaf_state"] if latest else "Chưa xác định",
                thong_tin_cu=stale,
            ):
                st.markdown(f"- {recommendation}")
            st.warning(
                "Hãy kiểm tra trực tiếp búp và mặt dưới lá non; dự báo không xác nhận "
                "rầy xanh đã xuất hiện."
            )
    else:
        st.caption("Chọn một ngày bên dưới để xem kết luận và nhắc nhở theo tình trạng cây gần nhất.")
    for start in range(0, len(forecast), 4):
        rows = forecast.iloc[start : start + 4]
        columns = st.columns(len(rows))
        for column, (_, row) in zip(columns, rows.iterrows()):
            with column:
                forecast_day = pd.to_datetime(row["date"])
                with st.container(border=True):
                    day_value = forecast_day.date().isoformat()
                    if st.button(
                        f"{WEEKDAYS[forecast_day.weekday()]}, {forecast_day:%d/%m/%Y}",
                        key=f"forecast_detail_day_{plot['id']}_{day_value}",
                        type="primary"
                        if selected_date == day_value
                        else "secondary",
                        width="stretch",
                    ):
                        st.session_state["forecast_selected_date"] = day_value
                        st.session_state["forecast_selected_plot_id"] = plot["id"]
                        st.rerun()
                    st.markdown(f"### {RISK_LABELS[int(row['risk'])]}")
                    st.markdown(
                        f'{lucide_icon("thermometer")} {row["temperature_mean"]:.1f} °C'
                        f'　{lucide_icon("droplets")} {row["humidity"]:.0f}%'
                        f'　{lucide_icon("cloud-rain")} {row["rainfall"]:.1f} mm',
                        unsafe_allow_html=True,
                    )
                    st.caption(
                        {
                            0: "Theo dõi định kỳ.",
                            1: "Chú ý kiểm tra búp và lá non.",
                            2: "Ưu tiên kiểm tra thực tế.",
                        }[int(row["risk"])]
                    )

    st.markdown("#### Biểu đồ thời tiết")
    dates = pd.to_datetime(forecast["date"])
    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        subplot_titles=("Nhiệt độ trung bình (°C)", "Độ ẩm (%)", "Lượng mưa (mm)"),
    )
    fig.add_trace(
        go.Scatter(x=dates, y=forecast["temperature_mean"], mode="lines+markers", line=dict(color="#4b8f43")),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(x=dates, y=forecast["humidity"], mode="lines+markers", line=dict(color="#397fa0")),
        row=2, col=1,
    )
    fig.add_trace(
        go.Bar(x=dates, y=forecast["rainfall"], marker_color="#8ab7ce"),
        row=3, col=1,
    )
    fig.update_xaxes(tickformat="%d/%m", gridcolor="#eef0eb")
    fig.update_yaxes(gridcolor="#e8ece4")
    fig.update_layout(
        height=580,
        showlegend=False,
        margin=dict(l=16, r=16, t=48, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#526558"),
    )
    st.plotly_chart(fig, width="stretch")
    st.markdown("#### Dữ liệu chi tiết")
    table = tao_bang_du_bao(forecast)
    st.dataframe(table, width="stretch", hide_index=True)
    st.download_button(
        "Tải dự báo CSV",
        table.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"du_bao_{date.today():%Y%m%d}.csv",
        mime="text/csv",
    )


def _toa_do_hop_le(latitude, longitude):
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("Không đọc được vị trí. Hãy thử chọn lại trên bản đồ.") from exc
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        raise ValueError("Vị trí nhận được không hợp lệ. Hãy chọn lại trên bản đồ.")
    return latitude, longitude


def _tim_dia_chi_tu_toa_do(latitude, longitude, address_key, notice_key):
    try:
        address = dia_chi_tai_vi_tri(latitude, longitude)
    except (requests.RequestException, ValueError):
        st.session_state[notice_key] = (
            "Chưa tìm được địa chỉ tự động. Bạn vẫn có thể lưu vị trí và nhập địa chỉ sau."
        )
    else:
        if address:
            st.session_state[address_key] = address
            st.session_state[notice_key] = ""
        else:
            st.session_state[notice_key] = (
                "Chưa tìm được địa chỉ tự động. Bạn vẫn có thể nhập địa chỉ sau."
            )


def hien_thi_ban_do(latitude, longitude, selected_location, accuracy, key):
    map_view = folium.Map(
        location=[latitude, longitude],
        zoom_start=13,
        tiles="OpenStreetMap",
        control_scale=True,
    )
    if selected_location:
        selected_latitude, selected_longitude = selected_location
        if accuracy and accuracy > 0:
            folium.Circle(
                [selected_latitude, selected_longitude],
                radius=accuracy,
                color="#2e7d32",
                fill=True,
                fill_color="#2e7d32",
                fill_opacity=0.12,
                weight=1,
            ).add_to(map_view)
        folium.Marker(
            [selected_latitude, selected_longitude],
            tooltip="Vị trí đồi chè",
            icon=folium.Icon(color="green", icon="leaf", prefix="fa"),
        ).add_to(map_view)
    warning = """
    (function () {
      const map = __MAP_NAME__;
      const notice = L.control({ position: "topright" });
      notice.onAdd = function () {
        const element = L.DomUtil.create("div");
        element.textContent = "Bản đồ nền chưa tải được. Kiểm tra kết nối mạng.";
        element.style.cssText =
          "display:none;max-width:230px;padding:8px 10px;background:#fff7e6;" +
          "color:#704b10;border:1px solid #e8c77c;border-radius:8px;" +
          "font:12px/1.4 Arial,sans-serif;box-shadow:0 1px 5px #0002";
        this._notice = element;
        return element;
      };
      notice.addTo(map);
      map.eachLayer(function (layer) {
        if (!layer.on || !layer._url) return;
        let failedTiles = 0;
        layer.on("tileerror", function () {
          failedTiles += 1;
          notice._notice.style.display = "block";
        });
        layer.on("tileload", function () {
          failedTiles = Math.max(0, failedTiles - 1);
          if (failedTiles === 0) notice._notice.style.display = "none";
        });
        layer.on("load", function () {
          if (failedTiles === 0) notice._notice.style.display = "none";
        });
      });
    })();
    """.replace("__MAP_NAME__", map_view.get_name())
    map_view.get_root().script.add_child(Element(warning))
    st.caption(
        "Hãy chọn đúng vị trí đồi chè. Có thể phóng to, thu nhỏ, kéo bản đồ hoặc nhấn vào điểm cần chọn."
    )
    result = st_folium(
        map_view,
        height=360,
        use_container_width=True,
        key=key,
        returned_objects=["last_clicked"],
    )
    return result.get("last_clicked") if result else None


def trang_quan_ly_doi_che(user_id):
    plots = danh_sach_doi_che(user_id)
    hien_thi_banner()
    st.markdown("### Thiết lập vị trí đồi chè")
    st.info("Hãy sử dụng chức năng này khi bạn đang có mặt tại đồi chè.")
    search = st.text_input("Tìm theo tên hoặc địa chỉ", placeholder="Nhập từ khóa...")
    filtered = [
        plot for plot in plots
        if search.casefold() in f"{plot['ten']} {plot['dia_chi'] or ''}".casefold()
    ]
    if filtered:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Tên đồi chè": plot["ten"],
                        "Địa chỉ": plot["dia_chi"] or "",
                        "Diện tích (m²)": plot["area_m2"],
                        "Chu kỳ cập nhật": "Hằng ngày" if plot["update_cycle"] == "daily" else "Hằng tuần",
                    }
                    for plot in filtered
                ]
            ),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("Chưa có đồi chè phù hợp. Hãy thêm đồi chè và xác nhận vị trí trên bản đồ.")

    edit_id = st.selectbox(
        "Chọn đồi chè để xem hoặc sửa",
        [None] + [plot["id"] for plot in plots],
        format_func=lambda value: "Thêm đồi chè mới" if value is None else next(
            item["ten"] for item in plots if item["id"] == value
        ),
        key="plot_to_edit",
    )
    editing = next((item for item in plots if item["id"] == edit_id), None)
    identity = str(edit_id) if edit_id is not None else "new"
    location_key = f"plot_location_{identity}"
    accuracy_key = f"plot_accuracy_{identity}"
    address_key = f"plot_address_{identity}"
    confirmed_key = f"plot_location_confirmed_{identity}"
    notice_key = f"plot_location_notice_{identity}"
    gps_processed_key = f"plot_gps_processed_{identity}"
    search_results_key = f"plot_address_results_{identity}"
    search_selection_key = f"plot_address_selection_{identity}"
    search_applied_key = f"plot_address_applied_{identity}"
    clear_search_selection_key = f"plot_clear_search_selection_{identity}"
    if location_key not in st.session_state:
        st.session_state[location_key] = (
            (float(editing["latitude"]), float(editing["longitude"]))
            if editing else None
        )
        st.session_state[accuracy_key] = None
        st.session_state[address_key] = (editing["dia_chi"] or "") if editing else ""
        st.session_state[confirmed_key] = editing is not None
        st.session_state[notice_key] = ""
        st.session_state[search_results_key] = []
        st.session_state[search_selection_key] = None
        st.session_state[search_applied_key] = None
    if st.session_state.pop(clear_search_selection_key, False):
        st.session_state[search_selection_key] = None
        st.session_state[search_applied_key] = None

    gps_value = chon_vi_tri_gps(key=f"gps_location_{identity}", default=None)
    if (
        isinstance(gps_value, dict)
        and gps_value.get("request_id")
        and gps_value["request_id"] != st.session_state.get(gps_processed_key)
    ):
        st.session_state[gps_processed_key] = gps_value["request_id"]
        if gps_value.get("status") == "success":
            try:
                latitude, longitude = _toa_do_hop_le(
                    gps_value.get("latitude"), gps_value.get("longitude")
                )
            except ValueError as exc:
                st.session_state[notice_key] = str(exc)
            else:
                accuracy = gps_value.get("accuracy")
                try:
                    accuracy = float(accuracy) if accuracy is not None else None
                except (TypeError, ValueError):
                    accuracy = None
                if accuracy is not None and (not math.isfinite(accuracy) or accuracy < 0):
                    accuracy = None
                st.session_state[location_key] = (latitude, longitude)
                st.session_state[accuracy_key] = accuracy
                st.session_state[confirmed_key] = False
                st.session_state[search_selection_key] = None
                st.session_state[search_applied_key] = None
                _tim_dia_chi_tu_toa_do(
                    latitude, longitude, address_key, notice_key
                )
        else:
            st.session_state[notice_key] = gps_value.get(
                "message", "Không lấy được vị trí từ thiết bị. Hãy tìm địa chỉ hoặc chọn trên bản đồ."
            )

    st.markdown("#### Tìm địa chỉ")
    address_query = st.text_input(
        "Nhập tên xóm, xã, tỉnh hoặc địa danh",
        key=f"plot_address_query_{identity}",
        placeholder="Ví dụ: xã Tân Cương, thành phố Thái Nguyên",
    )
    if st.button("Tìm địa chỉ", key=f"search_address_{identity}"):
        try:
            results = tim_dia_chi(address_query)
        except (requests.RequestException, ValueError) as exc:
            st.session_state[search_results_key] = []
            st.session_state[notice_key] = (
                "Chưa tìm được địa chỉ do lỗi kết nối. Bạn vẫn có thể chọn điểm trên bản đồ."
            )
            if isinstance(exc, ValueError):
                st.warning(str(exc))
        else:
            st.session_state[search_results_key] = results
            st.session_state[search_selection_key] = None
            st.session_state[search_applied_key] = None
            st.session_state[notice_key] = ""
            if not results:
                st.info("Không tìm thấy địa chỉ phù hợp. Hãy thử nhập tên xã hoặc huyện.")

    address_results = st.session_state[search_results_key]
    if address_results:
        selected_result_index = st.selectbox(
            "Chọn địa chỉ phù hợp",
            options=list(range(len(address_results))),
            index=None,
            placeholder="Chọn một địa chỉ để đưa lên bản đồ",
            format_func=lambda index: address_results[index]["display_name"],
            key=search_selection_key,
        )
        if (
            selected_result_index is not None
            and selected_result_index != st.session_state[search_applied_key]
        ):
            selected_result = address_results[selected_result_index]
            st.session_state[location_key] = (
                selected_result["latitude"],
                selected_result["longitude"],
            )
            st.session_state[accuracy_key] = None
            st.session_state[address_key] = selected_result["display_name"]
            st.session_state[confirmed_key] = False
            st.session_state[search_applied_key] = selected_result_index
            st.session_state[notice_key] = ""

    selected_location = st.session_state[location_key]
    if selected_location:
        center_lat, center_lon = selected_location
    elif editing:
        center_lat = float(editing["latitude"])
        center_lon = float(editing["longitude"])
    else:
        center_lat, center_lon = 21.55, 105.75
        st.caption("Bản đồ đang mở tại khu vực Thái Nguyên để tham khảo; đây chưa phải vị trí đã chọn.")

    clicked = hien_thi_ban_do(
        center_lat,
        center_lon,
        selected_location=selected_location,
        accuracy=st.session_state[accuracy_key],
        key=f"plot_map_{identity}",
    )
    if clicked:
        try:
            clicked_location = _toa_do_hop_le(clicked.get("lat"), clicked.get("lng"))
        except ValueError as exc:
            st.session_state[notice_key] = str(exc)
        else:
            clicked_signature = tuple(round(value, 6) for value in clicked_location)
            clicked_key = f"plot_map_last_click_{identity}"
            if clicked_signature != st.session_state.get(clicked_key):
                st.session_state[clicked_key] = clicked_signature
                st.session_state[location_key] = clicked_location
                st.session_state[accuracy_key] = None
                st.session_state[confirmed_key] = False
                st.session_state[clear_search_selection_key] = True
                _tim_dia_chi_tu_toa_do(
                    clicked_location[0], clicked_location[1], address_key, notice_key
                )
                st.rerun()

    if st.session_state[location_key]:
        st.success("Đã chọn một vị trí trên bản đồ.")
    else:
        st.warning("Chưa có vị trí được chọn. Hãy dùng GPS, tìm địa chỉ hoặc chạm vào bản đồ.")
    if st.session_state[accuracy_key] is not None:
        st.caption(
            f"Độ chính xác GPS khoảng ±{st.session_state[accuracy_key]:.0f} m. "
            "Hãy kiểm tra điểm đánh dấu; có thể chọn lại trên bản đồ."
        )
    if st.session_state[notice_key]:
        st.info(st.session_state[notice_key])
    st.checkbox(
        "Tôi xác nhận đây đúng là vị trí đồi chè",
        key=confirmed_key,
        disabled=not bool(st.session_state[location_key]),
    )

    with st.form(f"plot_form_{identity}"):
        st.markdown("#### Thông tin đồi chè")
        first, second = st.columns(2)
        name = first.text_input(
            "Tên đồi chè *",
            value=editing["ten"] if editing else "",
            key=f"plot_name_{identity}",
        )
        address = second.text_input("Địa chỉ", key=address_key)
        area = st.number_input(
            "Diện tích (m², không bắt buộc)",
            min_value=0.0,
            value=float(editing["area_m2"]) if editing and editing["area_m2"] else None,
            step=100.0,
            key=f"plot_area_{identity}",
        )
        cycle_options = ["daily", "weekly"]
        cycle = st.selectbox(
            "Chu kỳ nhắc cập nhật tình trạng",
            cycle_options,
            index=cycle_options.index(editing["update_cycle"]) if editing else 1,
            format_func=lambda value: "Hằng ngày" if value == "daily" else "Hằng tuần",
            key=f"plot_cycle_{identity}",
        )
        save = st.form_submit_button("Lưu đồi chè", type="primary", width="stretch")
    if save:
        if not name.strip():
            st.error("Vui lòng nhập tên đồi chè.")
        elif not st.session_state[location_key]:
            st.error("Hãy chọn vị trí thực tế của đồi chè trước khi lưu.")
        elif not st.session_state[confirmed_key]:
            st.error("Hãy xác nhận điểm đánh dấu đúng là vị trí đồi chè.")
        else:
            try:
                latitude, longitude = _toa_do_hop_le(*st.session_state[location_key])
                saved_id = luu_doi_che(
                    user_id,
                    edit_id,
                    {
                        "ten": name.strip(),
                        "dia_chi": address.strip(),
                        "area_m2": area if area and area > 0 else None,
                        "latitude": latitude,
                        "longitude": longitude,
                        "update_cycle": cycle,
                    },
                )
                cap_nhat_cai_dat(user_id, plot_id=saved_id, onboarding_complete=True)
            except (ValueError, sqlite3.Error) as exc:
                st.error(f"Không lưu được đồi chè: {exc}")
            else:
                st.session_state["selected_plot_id"] = saved_id
                st.success("Đã lưu thông tin đồi chè.")
                st.rerun()

    if editing:
        st.markdown(f"#### Chi tiết: {editing['ten']}")
        st.caption(
            f"Ngày đăng ký: {editing['registered_at'] or 'Chưa ghi nhận'} · "
            "Vị trí đã được lưu để phục vụ dự báo thời tiết."
        )
        confirm = st.checkbox(
            f"Tôi xác nhận xóa đồi chè “{editing['ten']}”",
            key=f"confirm_delete_plot_{edit_id}",
        )
        if st.button("Xóa đồi chè", disabled=not confirm, key=f"delete_plot_{edit_id}"):
            try:
                xoa_doi_che(user_id, edit_id)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if st.session_state.get("selected_plot_id") == edit_id:
                    st.session_state.pop("selected_plot_id", None)
                st.success("Đã xóa đồi chè.")
                st.rerun()


def trang_cap_nhat_tinh_trang(plot, user_id):
    hien_thi_banner()
    st.caption("Thông tin thực địa chỉ dùng cho khuyến nghị, không làm thay đổi dự báo Random Forest.")
    statuses = danh_sach_tinh_trang(user_id, plot["id"])
    due, stale, _ = tinh_trang_den_han(plot, statuses)
    if not statuses:
        st.info("Chưa có thông tin thực địa. Bạn vẫn nhận được dự báo thời tiết sau khi đồi chè được thiết lập.")
    elif due:
        st.warning("Đã đến hạn cập nhật tình trạng theo chu kỳ đã chọn.")
    if stale:
        st.warning("Thông tin mới nhất đã cũ; khuyến nghị cụ thể cần được xác nhận lại.")

    status_choices = [None] + [item["id"] for item in statuses]
    status_id = st.selectbox(
        "Chọn lần cập nhật để sửa, hoặc tạo bản ghi mới",
        status_choices,
        format_func=lambda value: "Tạo bản ghi mới" if value is None else next(
            f"{item['observed_on']} · {item['growth_stage']}" for item in statuses if item["id"] == value
        ),
        key="status_to_edit",
    )
    editing = lay_tinh_trang(user_id, plot["id"], status_id) if status_id else None
    form_id = str(status_id) if status_id is not None else "new"
    stage_options = ["Vừa thu hoạch", "Đang ra búp và lá non", "Lá trưởng thành", "Chưa xác định"]
    bud_options = ["Có", "Không có", "Chưa xác định"]
    enemy_options = ["Có phát hiện", "Chưa phát hiện", "Không xác định"]
    initial_types = (editing["enemy_types"].split(", ") if editing and editing["enemy_types"] else [])
    initial_types = [value for value in initial_types if value in PESTS]

    with st.form(f"status_form_{form_id}"):
        observed_on = st.date_input(
            "Ngày quan sát",
            value=date.fromisoformat(editing["observed_on"]) if editing else date.today(),
            max_value=date.today(),
            format="DD/MM/YYYY",
            key=f"status_date_{form_id}",
        )
        growth_stage = st.selectbox(
            "Giai đoạn sinh trưởng",
            stage_options,
            index=stage_options.index(editing["growth_stage"]) if editing and editing["growth_stage"] in stage_options else 3,
            key=f"status_stage_{form_id}",
        )
        bud_leaf_state = st.selectbox(
            "Tình trạng búp và lá non",
            bud_options,
            index=bud_options.index(editing["bud_leaf_state"]) if editing and editing["bud_leaf_state"] in bud_options else 2,
            key=f"status_bud_{form_id}",
        )
        enemies_status = st.selectbox(
            "Tình trạng thiên địch",
            enemy_options,
            index=enemy_options.index(editing["enemies_status"]) if editing and editing["enemies_status"] in enemy_options else 2,
            key=f"status_enemy_{form_id}",
        )
        enemy_types = st.multiselect(
            "Nhóm thiên địch hoặc côn trùng có ích",
            PESTS,
            default=initial_types,
            disabled=enemies_status != "Có phát hiện",
            key=f"status_types_{form_id}",
        )
        other_enemy = st.text_input(
            "Ghi rõ loài khác (nếu nhận biết)",
            value=editing["other_enemy"] if editing else "",
            key=f"status_other_{form_id}",
        )
        save = st.form_submit_button("Lưu cập nhật tình trạng", type="primary", width="stretch")
    if save:
        if enemies_status == "Có phát hiện" and not enemy_types:
            st.error("Chọn ít nhất một nhóm đã quan sát, hoặc chọn “Không nhận biết được loài”.")
        else:
            try:
                luu_tinh_trang(
                    user_id,
                    plot["id"],
                    status_id,
                    {
                        "observed_on": observed_on.isoformat(),
                        "growth_stage": growth_stage,
                        "bud_leaf_state": bud_leaf_state,
                        "enemies_status": enemies_status,
                        "enemy_types": ", ".join(enemy_types),
                        "other_enemy": other_enemy.strip(),
                    },
                )
            except (ValueError, sqlite3.Error) as exc:
                st.error(f"Không lưu được cập nhật: {exc}")
            else:
                st.success("Đã lưu một bản ghi tình trạng mới.")
                st.rerun()

    st.markdown("#### Lịch sử cập nhật")
    date_range = st.date_input(
        "Lọc khoảng ngày",
        value=(date.today() - timedelta(days=30), date.today()),
        max_value=date.today(),
        format="DD/MM/YYYY",
        key="status_history_range",
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        history = danh_sach_tinh_trang(
            user_id,
            plot["id"],
            date_range[0].isoformat(),
            date_range[1].isoformat(),
        )
    else:
        history = statuses
    if history:
        table = pd.DataFrame(
            [
                {
                    "Ngày": item["observed_on"],
                    "Giai đoạn": item["growth_stage"],
                    "Búp/lá non": item["bud_leaf_state"],
                    "Thiên địch": item["enemies_status"],
                    "Nhóm đã ghi nhận": item["enemy_types"] or item["other_enemy"] or "Chưa ghi rõ",
                }
                for item in history
            ]
        )
        table["Ngày"] = pd.to_datetime(table["Ngày"]).dt.strftime("%d/%m/%Y")
        st.dataframe(table, width="stretch", hide_index=True)
        delete_id = st.selectbox(
            "Chọn bản ghi cần xóa",
            [item["id"] for item in history],
            format_func=lambda value: next(
                f"{item['observed_on']} · {item['growth_stage']}" for item in history if item["id"] == value
            ),
            key="status_to_delete",
        )
        confirm = st.checkbox("Tôi xác nhận xóa bản ghi đã chọn", key="confirm_delete_status")
        if st.button("Xóa cập nhật", disabled=not confirm):
            try:
                xoa_tinh_trang(user_id, plot["id"], delete_id)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.success("Đã xóa bản ghi.")
                st.rerun()
    else:
        st.info("Không có dữ liệu trong khoảng thời gian đã chọn.")


def trang_nhat_ky(plot, user_id):
    hien_thi_banner()
    st.caption(
        "Chọn đúng cảnh báo đã lưu để ghi nhận kết quả kiểm tra; "
        "dự báo hiện tại không thay thế cảnh báo trong quá khứ."
    )
    date_filter = st.date_input(
        "Lọc cảnh báo theo khoảng ngày",
        value=(date.today() - timedelta(days=365), date.today() + timedelta(days=7)),
        format="DD/MM/YYYY",
        key="verification_forecast_range",
    )
    if isinstance(date_filter, tuple) and len(date_filter) == 2:
        forecasts = danh_sach_du_bao(
            user_id,
            plot["id"],
            date_filter[0].isoformat(),
            date_filter[1].isoformat(),
        )
    else:
        forecasts = danh_sach_du_bao(user_id, plot["id"])
    if not forecasts:
        st.info("Chưa có cảnh báo đã lưu cho đồi chè này. Hãy mở dự báo 7 ngày khi có kết nối.")
        return
    if isinstance(date_filter, tuple) and len(date_filter) == 2:
        logs = danh_sach_nhat_ky_kiem_chung(
            user_id,
            plot["id"],
            date_filter[0].isoformat(),
            date_filter[1].isoformat(),
        )
    else:
        logs = danh_sach_nhat_ky_kiem_chung(user_id, plot["id"])
    edit_id = st.selectbox(
        "Chọn nhật ký để sửa, hoặc tạo ghi nhận mới",
        [None] + [item["id"] for item in logs],
        format_func=lambda value: "Tạo ghi nhận mới" if value is None else next(
            f"{item['ngay']} · {item['ket_qua']}" for item in logs if item["id"] == value
        ),
        key="verification_to_edit",
    )
    editing = next((item for item in logs if item["id"] == edit_id), None)
    forecast_options = [row["id"] for row in forecasts]
    if editing and editing["forecast_id"] not in forecast_options:
        linked_forecast = lay_du_bao_moi_nhat_cho_ngay(
            user_id, plot["id"], editing["ngay"]
        )
        if linked_forecast:
            linked_row = next(
                (row for row in danh_sach_du_bao(user_id, plot["id"]) if row["id"] == editing["forecast_id"]),
                None,
            )
            if linked_row:
                forecasts.insert(0, linked_row)
                forecast_options.insert(0, linked_row["id"])
    selected_forecast = editing["forecast_id"] if editing and editing["forecast_id"] in forecast_options else forecast_options[0]

    forecast_id = st.selectbox(
        "Cảnh báo đã lưu",
        forecast_options,
        index=forecast_options.index(selected_forecast),
        format_func=lambda value: next(
            f"{pd.to_datetime(row['forecast_date']):%d/%m/%Y} · "
            f"{RISK_LABELS[int(row['risk'])]} · dự báo lúc "
            f"{datetime.fromisoformat(row['fetched_at']):%d/%m/%Y %H:%M}"
            for row in forecasts if row["id"] == value
        ),
        key=f"verification_forecast_{edit_id or 'new'}",
    )
    selected = next(row for row in forecasts if row["id"] == forecast_id)
    st.info(
        f"Dự báo ngày {pd.to_datetime(selected['forecast_date']):%d/%m/%Y}: "
        f"{RISK_LABELS[int(selected['risk'])]} · "
        f"{selected['temperature_mean']:.1f} °C · "
        f"{selected['humidity']:.0f}% · {selected['rainfall']:.1f} mm"
    )
    if editing and editing["image_blob"]:
        st.image(editing["image_blob"], caption=editing["image_name"] or "Ảnh kiểm chứng")
    uploaded = st.file_uploader(
        "Ảnh thực tế (không bắt buộc, tối đa 5 MB)",
        type=["jpg", "jpeg", "png", "webp"],
        key=f"verification_image_{edit_id or 'new'}",
    )
    with st.form(f"verification_form_{edit_id or 'new'}"):
        result_options = ["Có phát hiện", "Chưa phát hiện", "Không xác định"]
        result = st.selectbox(
            "Kết quả kiểm tra thực tế",
            result_options,
            index=result_options.index(editing["ket_qua"]) if editing and editing["ket_qua"] in result_options else 2,
        )
        note = st.text_area("Ghi chú", value=editing["ghi_chu"] or "" if editing else "")
        save = st.form_submit_button("Lưu nhật ký kiểm chứng", type="primary", width="stretch")
    if save:
        if uploaded and uploaded.size > 5 * 1024 * 1024:
            st.error("Ảnh vượt quá giới hạn 5 MB.")
        else:
            image_blob = uploaded.getvalue() if uploaded else (editing["image_blob"] if editing else None)
            image_name = uploaded.name if uploaded else (editing["image_name"] if editing else None)
            try:
                if editing:
                    cap_nhat_nhat_ky_kiem_chung(
                        user_id, editing["id"], result, note.strip(), image_blob, image_name
                    )
                else:
                    them_nhat_ky_kiem_chung(
                        user_id,
                        plot["id"],
                        forecast_id,
                        result,
                        note.strip(),
                        image_blob,
                        image_name,
                    )
            except (ValueError, sqlite3.Error) as exc:
                st.error(f"Không lưu được nhật ký: {exc}")
            else:
                st.success("Đã lưu kết quả kiểm tra gắn với cảnh báo đã chọn.")
                st.rerun()

    st.markdown("#### Lịch sử kiểm chứng")
    if isinstance(date_filter, tuple) and len(date_filter) == 2:
        history = danh_sach_nhat_ky_kiem_chung(
            user_id,
            plot["id"],
            date_filter[0].isoformat(),
            date_filter[1].isoformat(),
        )
    else:
        history = danh_sach_nhat_ky_kiem_chung(user_id, plot["id"])
    if not history:
        st.info("Chưa có kết quả kiểm tra thực tế.")
        return
    table = pd.DataFrame(
        [
            {
                "Ngày": pd.to_datetime(item["ngay"]).strftime("%d/%m/%Y"),
                "Mức nguy cơ đã lưu": RISK_LABELS[int(item["risk"])],
                "Nhiệt độ (°C)": item["temperature_mean"],
                "Độ ẩm (%)": item["humidity"],
                "Mưa (mm)": item["rainfall"],
                "Kết quả": item["ket_qua"],
                "Ghi chú": item["ghi_chu"] or "",
            }
            for item in history
        ]
    )
    st.dataframe(table, width="stretch", hide_index=True)
    delete_id = st.selectbox(
        "Chọn nhật ký cần xóa",
        [item["id"] for item in history],
        format_func=lambda value: next(
            f"{item['ngay']} · {item['ket_qua']}" for item in history if item["id"] == value
        ),
        key="verification_to_delete",
    )
    confirm = st.checkbox("Tôi xác nhận xóa nhật ký này", key="confirm_delete_verification")
    if st.button("Xóa nhật ký kiểm chứng", disabled=not confirm):
        try:
            xoa_nhat_ky_kiem_chung(user_id, delete_id)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.success("Đã xóa nhật ký.")
            st.rerun()


def trang_thong_ke(user_id):
    hien_thi_banner()
    plot_filter = st.selectbox(
        "Đồi chè cần thống kê",
        [None] + [item["id"] for item in danh_sach_doi_che(user_id)],
        format_func=lambda value: "Tất cả đồi chè" if value is None else next(
            item["ten"] for item in danh_sach_doi_che(user_id) if item["id"] == value
        ),
        key="stats_plot",
    )
    date_range = st.date_input(
        "Khoảng thời gian",
        value=(date.today() - timedelta(days=30), date.today()),
        max_value=date.today(),
        format="DD/MM/YYYY",
        key="stats_range",
    )
    if not isinstance(date_range, tuple) or len(date_range) != 2:
        st.info("Chọn đủ ngày bắt đầu và ngày kết thúc.")
        return
    start_date, end_date = (value.isoformat() for value in date_range)
    plots = danh_sach_doi_che(user_id)
    chosen_plots = [item for item in plots if plot_filter is None or item["id"] == plot_filter]
    forecast_rows = []
    for item in chosen_plots:
        forecast_rows.extend(
            danh_sach_du_bao(user_id, item["id"], start_date, end_date)
        )
    latest_by_date = {}
    for row in sorted(forecast_rows, key=lambda value: (value["forecast_date"], value["fetched_at"])):
        if row["forecast_date"] not in latest_by_date or row["fetched_at"] > latest_by_date[row["forecast_date"]]["fetched_at"]:
            latest_by_date[row["forecast_date"]] = row
    latest_forecasts = list(latest_by_date.values())
    status_rows = []
    verification_rows = []
    for item in chosen_plots:
        status_rows.extend(
            danh_sach_tinh_trang(user_id, item["id"], start_date, end_date)
        )
        verification_rows.extend(
            danh_sach_nhat_ky_kiem_chung(user_id, item["id"], start_date, end_date)
        )
    plots_metric = len(chosen_plots)
    total_risks = [
        sum(int(row["risk"]) == risk for row in latest_forecasts)
        for risk in range(3)
    ]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Đồi chè", plots_metric)
    m2.metric("Cập nhật tình trạng", len(status_rows))
    m3.metric("Lần kiểm chứng", len(verification_rows))
    m4.metric("Có phát hiện", sum(row["ket_qua"] == "Có phát hiện" for row in verification_rows))

    if latest_forecasts:
        st.markdown("#### Số ngày theo mức nguy cơ (bản dự báo mới nhất)")
        risk_frame = pd.DataFrame(
            {
                "Mức nguy cơ": ["Thấp", "Trung bình", "Cao"],
                "Số ngày": total_risks,
            }
        )
        fig = px.bar(
            risk_frame,
            x="Mức nguy cơ",
            y="Số ngày",
            color="Mức nguy cơ",
            color_discrete_map=RISK_COLORS,
            category_orders={"Mức nguy cơ": ["Thấp", "Trung bình", "Cao"]},
        )
        fig.update_layout(
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=12, r=12, t=16, b=12),
        )
        st.plotly_chart(fig, width="stretch")

        weather_frame = pd.DataFrame(latest_forecasts)
        weather_frame["Ngày"] = pd.to_datetime(weather_frame["forecast_date"])
        weather_frame = weather_frame.sort_values("Ngày")
        st.markdown("#### Lịch sử thời tiết và nguy cơ")
        weather_fig = make_subplots(
            rows=3,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=.09,
            subplot_titles=("Nhiệt độ trung bình (°C)", "Độ ẩm (%)", "Lượng mưa (mm)"),
        )
        weather_fig.add_trace(
            go.Scatter(x=weather_frame["Ngày"], y=weather_frame["temperature_mean"], mode="lines+markers"),
            row=1, col=1,
        )
        weather_fig.add_trace(
            go.Scatter(x=weather_frame["Ngày"], y=weather_frame["humidity"], mode="lines+markers"),
            row=2, col=1,
        )
        weather_fig.add_trace(
            go.Bar(x=weather_frame["Ngày"], y=weather_frame["rainfall"]),
            row=3, col=1,
        )
        weather_fig.update_xaxes(tickformat="%d/%m/%Y", gridcolor="#eef0eb")
        weather_fig.update_yaxes(gridcolor="#e8ece4")
        weather_fig.update_layout(
            height=560,
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(weather_fig, width="stretch")
        forecast_export = weather_frame[
            [
                "forecast_date",
                "temperature_mean",
                "temperature_max",
                "temperature_min",
                "humidity",
                "rainfall",
                "risk",
            ]
        ].rename(
            columns={
                "forecast_date": "Ngày",
                "temperature_mean": "Nhiệt độ trung bình",
                "temperature_max": "Nhiệt độ cao nhất",
                "temperature_min": "Nhiệt độ thấp nhất",
                "humidity": "Độ ẩm",
                "rainfall": "Lượng mưa",
                "risk": "Mã nguy cơ",
            }
        )
        forecast_export["Ngày"] = pd.to_datetime(forecast_export["Ngày"]).dt.strftime("%d/%m/%Y")
        st.download_button(
            "Xuất lịch sử dự báo CSV",
            forecast_export.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"lich_su_du_bao_{date.today():%Y%m%d}.csv",
            mime="text/csv",
        )
    else:
        st.info("Chưa có lịch sử dự báo trong khoảng thời gian đã chọn.")

    if status_rows:
        st.markdown("#### Nhóm thiên địch đã ghi nhận")
        enemy_counts = {}
        for row in status_rows:
            for enemy in filter(None, row["enemy_types"].split(", ")):
                enemy_counts[enemy] = enemy_counts.get(enemy, 0) + 1
        if enemy_counts:
            enemy_frame = pd.DataFrame(
                [{"Nhóm": key, "Số lần ghi nhận": value} for key, value in enemy_counts.items()]
            )
            st.dataframe(enemy_frame, width="stretch", hide_index=True)
        else:
            st.info("Chưa ghi nhận nhóm thiên địch cụ thể.")
    else:
        st.info("Chưa có lịch sử cập nhật tình trạng.")

    if verification_rows:
        st.markdown("#### Đối chiếu cảnh báo với kiểm tra thực tế")
        verification_table = pd.DataFrame(
            [
                {
                    "Ngày": pd.to_datetime(row["ngay"]).strftime("%d/%m/%Y"),
                    "Đồi chè": row["ten_doi_che"],
                    "Nguy cơ đã dự báo": RISK_LABELS[int(row["risk"])],
                    "Kết quả kiểm tra": row["ket_qua"],
                    "Ghi chú": row["ghi_chu"] or "",
                }
                for row in verification_rows
            ]
        )
        st.dataframe(verification_table, width="stretch", hide_index=True)
        st.download_button(
            "Xuất kết quả kiểm chứng CSV",
            verification_table.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"kiem_chung_{date.today():%Y%m%d}.csv",
            mime="text/csv",
        )
    else:
        st.info("Chưa có nhật ký kiểm chứng trong khoảng thời gian đã chọn.")


def trang_kien_thuc():
    hien_thi_banner()
    st.markdown(
        """
        ### Rầy xanh là gì?
        Rầy xanh là nhóm côn trùng chích hút có thể xuất hiện trên tán chè. Nhận diện chính xác
        cần quan sát cá thể và đối chiếu tài liệu chuyên môn; dự báo thời tiết không xác nhận
        rầy đã có mặt tại đồi.

        ### Dấu hiệu cần theo dõi
        Kiểm tra búp và lá non, chú ý biến đổi màu sắc, cong hoặc khô mép lá và sự hiện diện
        của côn trùng nhỏ ở mặt dưới lá. Các dấu hiệu này có thể do nhiều nguyên nhân, không
        nên chỉ dựa vào một dấu hiệu để kết luận.

        ### Cách kiểm tra
        Quan sát nhiều vị trí trong lô chè, tập trung búp và mặt dưới lá non. Ghi ngày, giai
        đoạn cây và dấu hiệu thực tế. Không cần đếm số lượng rầy hay thiên địch trong ứng dụng.

        ### Theo dõi và phòng trừ an toàn
        Duy trì kiểm tra định kỳ, bảo vệ sinh vật có ích và xác minh nguyên nhân trước khi chọn
        biện pháp. Tham khảo cán bộ bảo vệ thực vật tại địa phương trước khi sử dụng thuốc.
        """
    )
    st.markdown("#### Hình ảnh tham khảo về thiên địch")
    columns = st.columns(4)
    for column, illustration in zip(columns, PEST_ILLUSTRATIONS):
        column.markdown(
            f'<div class="pest-reference">{lucide_icon("bug")}</div>',
            unsafe_allow_html=True,
        )
        column.markdown(f"**{illustration['name']}**")
        column.caption(illustration["description"])
        column.markdown(
            f"*Hình ảnh tham khảo: [{illustration['author']}]({illustration['source']}) · "
            f"[{illustration['license_name']}]({illustration['license']})*"
        )
    st.caption(
        "Hình minh họa thay cho ảnh tải ngoài đang tạm ẩn; liên kết nguồn mở trang ảnh gốc. "
        "Các loài nêu trên chỉ mang tính tham khảo, không xác nhận loài đang có tại địa phương. "
        "Nội dung nhận biết là hướng dẫn quan sát chung; cần hỏi cán bộ chuyên môn khi định danh."
    )
    with st.expander("Câu hỏi thường gặp"):
        st.markdown(
            """
            **Dự báo nguy cơ cao có nghĩa là đã có rầy?** Không. Đây là phân loại điều kiện thời
            tiết từ mô hình; cần kiểm tra thực tế.

            **Tôi chưa biết thiên địch thì có dùng được hệ thống không?** Có. Chọn “Không xác định”;
            dự báo thời tiết vẫn hoạt động bình thường.

            **Có cần đếm rầy hoặc thiên địch?** Không. Ứng dụng không yêu cầu đếm số lượng.
            """
        )
    st.markdown(
        "Tham khảo thêm: [CABI Compendium — cơ sở dữ liệu hồ sơ sinh vật gây hại và thiên địch]"
        "(https://www.cabidigitallibrary.org/journal/cabicompendium)."
    )


def _ket_luan_danh_gia(
    risk, growth_stage, bud_leaf_state, enemies_status, enemy_types, other_enemy=""
):
    observed_enemies = ", ".join(enemy_types) if enemy_types else "chưa ghi nhận loài cụ thể"
    if "Loài khác" in enemy_types and other_enemy:
        observed_enemies = observed_enemies.replace(
            "Loài khác", f"Loài khác: {other_enemy}"
        )
    if enemies_status == "Có phát hiện":
        enemy_summary = f"đã ghi nhận thiên địch ({observed_enemies})"
    elif enemies_status == "Chưa phát hiện":
        enemy_summary = "chưa phát hiện thiên địch trong lần quan sát này"
    else:
        enemy_summary = "chưa xác định được tình trạng thiên địch"
    return (
        f"Dựa trên nhiệt độ, độ ẩm và lượng mưa, mô hình Random Forest xếp nguy cơ "
        f"ở mức {RISK_LABELS[int(risk)].lower()}. Đồi chè đang ở giai đoạn "
        f"{growth_stage.lower()}, tình trạng búp/lá non: {bud_leaf_state.lower()}; "
        f"{enemy_summary}. Thông tin sinh trưởng và thiên địch giúp định hướng việc "
        "kiểm tra, không làm thay đổi nhãn của mô hình. Đây là cảnh báo sớm, không "
        "xác nhận rầy xanh đã xuất hiện."
    )


def _hien_thi_ket_qua_danh_gia(result):
    st.markdown("### Kết quả đánh giá")
    metric, detail = st.columns([1, 2])
    with metric:
        st.metric("Mức nguy cơ theo mô hình", RISK_LABELS[result["risk"]])
        hien_thi_muc_nguy_co(result["risk"])
    with detail:
        st.caption(
            f"Nguồn thời tiết: {result['weather_source']} · "
            f"Ngày dữ liệu: {date.fromisoformat(result['weather_date']):%d/%m/%Y}"
        )
        st.markdown(
            f"- **Nhiệt độ trung bình:** {result['temperature_mean']:.1f} °C\n"
            f"- **Độ ẩm:** {result['humidity']:.1f}%\n"
            f"- **Lượng mưa:** {result['rainfall']:.1f} mm"
        )

    st.markdown("#### Phân tích từng yếu tố")
    factor_columns = st.columns(3)
    factor_columns[0].metric("Nhiệt độ trung bình", f"{result['temperature_mean']:.1f} °C")
    factor_columns[1].metric("Độ ẩm", f"{result['humidity']:.1f}%")
    factor_columns[2].metric("Lượng mưa", f"{result['rainfall']:.1f} mm")
    st.caption(
        "Mô hình kết hợp ba số liệu thời tiết để đưa ra một nhãn chung; "
        "hệ thống không tự gán điểm tác động riêng cho từng yếu tố."
    )

    st.markdown("#### Tình trạng cây chè và thiên địch")
    enemy_summary = ", ".join(result["enemy_types"]) or "Chưa xác định"
    if "Loài khác" in result["enemy_types"] and result["other_enemy"]:
        enemy_summary = enemy_summary.replace(
            "Loài khác", f"Loài khác: {result['other_enemy']}"
        )
    st.markdown(
        f"- **Giai đoạn sinh trưởng:** {result['growth_stage']}\n"
        f"- **Búp và lá non:** {result['bud_leaf_state']}\n"
        f"- **Thiên địch:** {result['enemies_status']}\n"
        f"- **Loài ghi nhận:** {enemy_summary}"
    )

    st.markdown("#### Kết luận tổng hợp")
    st.info(result["conclusion"])
    st.markdown("#### Khuyến nghị và nhắc nhở")
    for recommendation in result["recommendations"]:
        st.markdown(f"- {recommendation}")
    st.warning(
        "Hãy kiểm tra trực tiếp búp và mặt dưới lá non tại nhiều vị trí trong đồi chè. "
        "Chỉ kết luận có rầy xanh khi quan sát thực tế xác nhận."
    )
    st.caption(
        f"Đánh giá đã được lưu lúc "
        f"{datetime.fromisoformat(result['assessed_at']):%d/%m/%Y %H:%M}."
    )


def trang_danh_gia_nguy_co(plot, user_id):
    hien_thi_banner(plot)
    task_key = f"assessment_task_{plot['id']}"
    task = st.selectbox(
        "Chọn công việc",
        ["Phân tích nguy cơ", "Cập nhật tình trạng định kỳ"],
        key=task_key,
    )
    if task == "Cập nhật tình trạng định kỳ":
        trang_cap_nhat_tinh_trang(plot, user_id)
        return

    st.caption(
        "Đánh giá dựa trên thời tiết và tình trạng cây bạn quan sát được. "
        "Thông tin sinh trưởng không làm thay đổi nhãn của mô hình."
    )
    plot_id = plot["id"]
    mode_key = f"assessment_weather_mode_{plot_id}"
    weather_key = f"assessment_weather_{plot_id}"
    result_key = f"assessment_result_{plot_id}"

    st.markdown("### Bước 1 · Thông tin thời tiết")
    weather_mode = st.selectbox(
        "Chọn cách nhập thời tiết",
        ["Tự động lấy từ Open-Meteo", "Tôi nhập số liệu thời tiết"],
        key=mode_key,
    )
    weather_values = None
    weather_source = None
    weather_date = date.today().isoformat()
    weather_fetched_at = None

    if weather_mode == "Tự động lấy từ Open-Meteo":
        st.caption(
            f"Thời tiết được lấy theo vị trí đã lưu của đồi chè “{plot['ten']}”."
        )
        if st.button(
            "Lấy thời tiết từ Open-Meteo",
            key=f"assessment_fetch_weather_{plot_id}",
            type="primary",
            width="stretch",
        ):
            with st.spinner("Đang lấy dự báo thời tiết theo vị trí đồi chè..."):
                forecast, fetched_at, live = lay_du_bao(plot, user_id, force=True)
            if forecast is not None and not forecast.empty:
                today_rows = forecast[
                    forecast["date"].astype(str).str[:10] == date.today().isoformat()
                ]
                if today_rows.empty:
                    st.error("Dữ liệu thời tiết chưa có bản ghi cho hôm nay. Hãy thử cập nhật lại.")
                    st.session_state.pop(weather_key, None)
                else:
                    row = today_rows.iloc[0]
                    try:
                        values = tuple(
                            float(row[field])
                            for field in ("temperature_mean", "humidity", "rainfall")
                        )
                    except (TypeError, ValueError, KeyError):
                        values = ()
                    if len(values) != 3 or not all(math.isfinite(value) for value in values):
                        st.error("Dữ liệu thời tiết nhận được chưa đầy đủ để phân tích.")
                        st.session_state.pop(weather_key, None)
                    else:
                        st.session_state[weather_key] = {
                            "plot_id": plot_id,
                            "weather_source": "Open-Meteo",
                            "weather_date": date.today().isoformat(),
                            "weather_fetched_at": fetched_at.isoformat(timespec="seconds"),
                            "temperature_mean": values[0],
                            "humidity": values[1],
                            "rainfall": values[2],
                            "live": live,
                        }

        saved_weather = st.session_state.get(weather_key)
        if (
            saved_weather
            and saved_weather.get("plot_id") == plot_id
            and saved_weather.get("weather_date") == date.today().isoformat()
        ):
            weather_values = (
                saved_weather["temperature_mean"],
                saved_weather["humidity"],
                saved_weather["rainfall"],
            )
            weather_source = saved_weather["weather_source"]
            weather_date = saved_weather["weather_date"]
            weather_fetched_at = saved_weather["weather_fetched_at"]
            value_columns = st.columns(3)
            value_columns[0].metric("Nhiệt độ trung bình", f"{weather_values[0]:.1f} °C")
            value_columns[1].metric("Độ ẩm", f"{weather_values[1]:.1f}%")
            value_columns[2].metric("Lượng mưa", f"{weather_values[2]:.1f} mm")
            fetched_text = datetime.fromisoformat(weather_fetched_at).strftime(
                "%d/%m/%Y %H:%M"
            )
            freshness = "vừa lấy" if saved_weather["live"] else "đã lưu trước đó"
            st.caption(f"Dữ liệu Open-Meteo {freshness} lúc {fetched_text}.")
        else:
            st.info("Hãy lấy thời tiết trước khi phân tích nguy cơ.")
    else:
        st.info("Chỉ nhập số liệu thời tiết bạn đang có; các ô này không được điền dữ liệu mẫu.")
        weather_columns = st.columns(3)
        temperature = weather_columns[0].number_input(
            "Nhiệt độ trung bình (°C)",
            min_value=-50.0,
            max_value=65.0,
            value=None,
            step=0.5,
            key=f"assessment_temperature_{plot_id}",
        )
        humidity = weather_columns[1].number_input(
            "Độ ẩm (%)",
            min_value=0.0,
            max_value=100.0,
            value=None,
            step=1.0,
            key=f"assessment_humidity_{plot_id}",
        )
        rainfall = weather_columns[2].number_input(
            "Lượng mưa (mm)",
            min_value=0.0,
            value=None,
            step=0.1,
            key=f"assessment_rainfall_{plot_id}",
        )
        if temperature is not None and humidity is not None and rainfall is not None:
            weather_values = (float(temperature), float(humidity), float(rainfall))
            weather_source = "Nhập thủ công"

    st.markdown("### Bước 2 · Tình trạng cây chè")
    stage_options = [
        "Vừa thu hoạch",
        "Đang ra búp và lá non",
        "Lá trưởng thành",
        "Chưa xác định",
    ]
    bud_options = ["Có", "Không có", "Chưa xác định"]
    enemy_options = ["Có phát hiện", "Chưa phát hiện", "Không xác định"]
    field_columns = st.columns(2)
    growth_stage = field_columns[0].selectbox(
        "Giai đoạn sinh trưởng",
        stage_options,
        index=3,
        key=f"assessment_stage_{plot_id}",
    )
    bud_leaf_state = field_columns[1].selectbox(
        "Tình trạng búp và lá non",
        bud_options,
        index=2,
        key=f"assessment_buds_{plot_id}",
    )
    enemies_status = st.selectbox(
        "Có phát hiện thiên địch không?",
        enemy_options,
        index=2,
        key=f"assessment_enemies_{plot_id}",
    )
    enemy_types = st.multiselect(
        "Loài thiên địch quan sát được",
        PESTS,
        disabled=enemies_status != "Có phát hiện",
        key=f"assessment_enemy_types_{plot_id}",
        help="Nếu chưa nhận biết được loài, hãy chọn “Không nhận biết được loài”.",
    )
    selected_enemy_types = enemy_types if enemies_status == "Có phát hiện" else []
    other_enemy = ""
    if "Loài khác" in selected_enemy_types:
        other_enemy = st.text_input(
            "Tên loài khác (nếu biết)",
            key=f"assessment_other_enemy_{plot_id}",
        )

    with st.expander("Hình minh họa để nhận biết thiên địch"):
        illustration_columns = st.columns(2)
        for index, illustration in enumerate(PEST_ILLUSTRATIONS):
            with illustration_columns[index % 2]:
                st.markdown(
                    f'<div class="pest-reference">{lucide_icon("bug")}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(f"**{illustration['name']}**")
                st.caption(illustration["description"])
                st.markdown(f"[Mở hình ảnh nguồn]({illustration['source']})")
        st.caption(
            "Ảnh gốc cần kết nối Internet và có thể không mở được do giới hạn của máy chủ ảnh; "
            "nếu chưa nhận biết được, hãy chọn “Không nhận biết được loài”."
        )

    st.markdown("### Bước 3 · Phân tích nguy cơ")
    st.caption(
        "Nhãn nguy cơ được lấy trực tiếp từ Random Forest. "
        "Tình trạng cây chè chỉ bổ sung nội dung cần ưu tiên kiểm tra."
    )
    analyze = st.button(
        "Phân tích nguy cơ rầy xanh",
        key=f"run_assessment_{plot_id}",
        type="primary",
        width="stretch",
    )

    signature = (
        weather_source,
        weather_date,
        weather_fetched_at,
        weather_values,
        growth_stage,
        bud_leaf_state,
        enemies_status,
        tuple(selected_enemy_types),
        other_enemy,
    )
    if analyze:
        if weather_values is None or weather_source is None:
            st.error("Hãy lấy thời tiết hoặc nhập đủ ba thông tin thời tiết trước.")
        elif enemies_status == "Có phát hiện" and not selected_enemy_types:
            st.error(
                "Hãy chọn loài thiên địch đã quan sát, hoặc chọn “Không nhận biết được loài”."
            )
        elif not all(math.isfinite(value) for value in weather_values):
            st.error("Các số liệu thời tiết phải là số hợp lệ.")
        else:
            try:
                risk = du_doan(*weather_values)
            except (TypeError, ValueError) as exc:
                st.error(f"Không thể phân tích các số liệu thời tiết: {exc}")
            else:
                recommendations = khuyen_nghi(
                    risk,
                    growth_stage,
                    enemies_status,
                    tinh_trang_bup_la=bud_leaf_state,
                )
                conclusion = _ket_luan_danh_gia(
                    risk,
                    growth_stage,
                    bud_leaf_state,
                    enemies_status,
                    selected_enemy_types,
                    other_enemy,
                )
                recommendations.append(
                    "Kiểm tra trực tiếp búp và mặt dưới lá non; dự báo không xác nhận rầy xanh đã xuất hiện."
                )
                assessed_at = datetime.now().astimezone().isoformat(timespec="seconds")
                details = {
                    "assessed_at": assessed_at,
                    "weather_source": weather_source,
                    "weather_date": weather_date,
                    "weather_fetched_at": weather_fetched_at,
                    "temperature_mean": weather_values[0],
                    "humidity": weather_values[1],
                    "rainfall": weather_values[2],
                    "growth_stage": growth_stage,
                    "bud_leaf_state": bud_leaf_state,
                    "enemies_status": enemies_status,
                    "enemy_types": ", ".join(selected_enemy_types),
                    "other_enemy": other_enemy.strip(),
                    "risk": risk,
                    "conclusion": conclusion,
                    "recommendations": "\n".join(recommendations),
                }
                try:
                    assessment_id = luu_danh_gia_nguy_co(user_id, plot_id, details)
                except (ValueError, sqlite3.Error) as exc:
                    st.error(f"Không lưu được lịch sử đánh giá: {exc}")
                else:
                    st.session_state[result_key] = {
                        "id": assessment_id,
                        **details,
                        "weather_values": weather_values,
                        "enemy_types": selected_enemy_types,
                        "signature": signature,
                        "recommendations": recommendations,
                    }

    result = st.session_state.get(result_key)
    if result and result["signature"] == signature:
        _hien_thi_ket_qua_danh_gia(result)
    elif result:
        st.info("Thông tin đã thay đổi từ lần đánh giá trước. Hãy phân tích lại để lưu kết quả mới.")


def _khoang_ngay_danh_gia(period, anchor):
    if period == "Ngày":
        start = anchor
        end = anchor + timedelta(days=1)
    elif period == "Tuần":
        start = anchor - timedelta(days=anchor.weekday())
        end = start + timedelta(days=7)
    else:
        start = anchor.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = next_month
    return start, end


def trang_lich_su_danh_gia(plot, user_id):
    hien_thi_banner(plot)
    st.caption("Xem lại các lần đánh giá đã lưu; bộ lọc áp dụng cho tài khoản hiện tại.")
    plots = danh_sach_doi_che(user_id)
    plot_options = [None] + [item["id"] for item in plots]
    chosen_plot = st.selectbox(
        "Đồi chè",
        plot_options,
        format_func=lambda value: "Tất cả đồi chè"
        if value is None
        else next(item["ten"] for item in plots if item["id"] == value),
        key="assessment_history_plot",
    )
    period = st.selectbox(
        "Khoảng thời gian",
        ["Ngày", "Tuần", "Tháng"],
        key="assessment_history_period",
    )
    anchor = st.date_input(
        "Chọn ngày, tuần hoặc tháng cần xem",
        value=date.today(),
        max_value=date.today(),
        format="DD/MM/YYYY",
        key="assessment_history_anchor",
    )
    start, end_before = _khoang_ngay_danh_gia(period, anchor)
    records = danh_sach_danh_gia_nguy_co(
        user_id,
        chosen_plot,
        start_at=start.isoformat(),
        end_before=end_before.isoformat(),
    )
    st.caption(
        f"Khoảng xem: {start:%d/%m/%Y} – {(end_before - timedelta(days=1)):%d/%m/%Y}"
    )
    if not records:
        st.info("Chưa có lần đánh giá nào trong khoảng thời gian này.")
        return

    table = pd.DataFrame(
        [
            {
                "Thời gian": datetime.fromisoformat(item["assessed_at"]).strftime(
                    "%d/%m/%Y %H:%M"
                ),
                "Đồi chè": item["ten_doi_che"],
                "Nguồn thời tiết": item["weather_source"],
                "Nhiệt độ TB (°C)": item["temperature_mean"],
                "Độ ẩm (%)": item["humidity"],
                "Lượng mưa (mm)": item["rainfall"],
                "Giai đoạn": item["growth_stage"],
                "Búp/lá non": item["bud_leaf_state"],
                "Thiên địch": item["enemies_status"],
                "Loài ghi nhận": item["enemy_types"] or item["other_enemy"] or "Chưa xác định",
                "Nguy cơ theo mô hình": RISK_LABELS[item["risk"]],
                "Kết luận": item["conclusion"],
                "Khuyến nghị": item["recommendations"].replace("\n", " · "),
            }
            for item in records
        ]
    )
    st.dataframe(table, width="stretch", hide_index=True)
    st.download_button(
        "Tải lịch sử đánh giá CSV",
        table.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"lich_su_danh_gia_{start:%Y%m%d}_{(end_before - timedelta(days=1)):%Y%m%d}.csv",
        mime="text/csv",
    )
    for item in records:
        assessed_at = datetime.fromisoformat(item["assessed_at"])
        with st.expander(
            f"{assessed_at:%d/%m/%Y %H:%M} · {item['ten_doi_che']} · "
            f"Nguy cơ {RISK_LABELS[item['risk']]}"
        ):
            st.caption(
                f"Nguồn thời tiết: {item['weather_source']} · "
                f"Ngày dữ liệu: {date.fromisoformat(item['weather_date']):%d/%m/%Y}"
            )
            if item["weather_fetched_at"]:
                st.caption(
                    "Thời điểm lấy thời tiết: "
                    f"{datetime.fromisoformat(item['weather_fetched_at']):%d/%m/%Y %H:%M}"
                )
            st.markdown(
                f"- Nhiệt độ trung bình: {item['temperature_mean']:.1f} °C\n"
                f"- Độ ẩm: {item['humidity']:.1f}%\n"
                f"- Lượng mưa: {item['rainfall']:.1f} mm\n"
                f"- Giai đoạn sinh trưởng: {item['growth_stage']}\n"
                f"- Búp/lá non: {item['bud_leaf_state']}\n"
                f"- Thiên địch: {item['enemies_status']}\n"
                f"- Loài ghi nhận: {item['enemy_types'] or item['other_enemy'] or 'Chưa xác định'}"
            )
            st.markdown("**Kết luận tổng hợp**")
            st.write(item["conclusion"])
            st.markdown("**Khuyến nghị**")
            for recommendation in item["recommendations"].splitlines():
                st.markdown(f"- {recommendation}")


def trang_thong_bao(user_id):
    hien_thi_banner()
    st.caption(
        "Thông báo được tạo khi hệ thống hoạt động hoặc bạn truy cập website; "
        "không có cảnh báo nền khi website đã đóng."
    )
    notifications = danh_sach_thong_bao(user_id)
    unread = [item for item in notifications if item["read_at"] is None]
    st.metric("Thông báo chưa đọc", len(unread))
    if not notifications:
        st.info("Chưa có thông báo.")
        return
    if unread and st.button("Đánh dấu tất cả đã đọc"):
        danh_dau_thong_bao_da_doc(user_id)
        st.rerun()
    for item in notifications:
        icon = (
            lucide_icon("bell")
            if item["read_at"] is None
            else lucide_icon("clipboard-check")
        )
        st.markdown(
            f'<div class="notification-item">{icon} <strong>{escape(item["message"])}</strong>'
            f'<div class="topbar-subtitle">{escape(item["ten_doi_che"] or "Tài khoản")} · '
            f'{datetime.fromisoformat(item["created_at"]):%d/%m/%Y %H:%M}</div></div>',
            unsafe_allow_html=True,
        )
        if item["read_at"] is None and st.button(
            "Đánh dấu đã đọc", key=f"read_notification_{item['id']}"
        ):
            danh_dau_thong_bao_da_doc(user_id, item["id"])
            st.rerun()
        st.markdown("---")


def trang_tai_khoan(user_id):
    hien_thi_banner()
    user = lay_tai_khoan(user_id)
    if not user:
        st.error("Không tìm thấy tài khoản hiện tại. Vui lòng đăng nhập lại.")
        st.session_state.clear()
        st.rerun()
    st.write(f"**Số điện thoại:** {user['phone']}")
    st.write(
        f"**Ngày đăng ký:** {datetime.fromisoformat(user['created_at']):%d/%m/%Y}"
    )
    with st.form("profile_form"):
        full_name = st.text_input("Họ và tên", value=user["full_name"])
        save_name = st.form_submit_button("Cập nhật họ tên")
    if save_name:
        if not full_name.strip():
            st.error("Họ tên không được để trống.")
        else:
            cap_nhat_ten_tai_khoan(user_id, full_name.strip())
            st.session_state["full_name"] = full_name.strip()
            st.success("Đã cập nhật thông tin tài khoản.")
            st.rerun()

    st.markdown("#### Đổi mật khẩu")
    with st.form("password_form"):
        current_password = st.text_input("Mật khẩu hiện tại", type="password")
        new_password = st.text_input("Mật khẩu mới", type="password")
        confirm_password = st.text_input("Xác nhận mật khẩu mới", type="password")
        update_password = st.form_submit_button("Đổi mật khẩu", type="primary")
    if update_password:
        account = lay_tai_khoan_theo_dien_thoai(user["phone"])
        if not account or not kiem_tra_mat_khau(current_password, account["password_hash"]):
            st.error("Mật khẩu hiện tại chưa chính xác.")
        elif new_password != confirm_password:
            st.error("Mật khẩu xác nhận chưa trùng khớp.")
        else:
            try:
                kiem_tra_mat_khau_moi(new_password)
                cap_nhat_mat_khau(user_id, bam_mat_khau(new_password))
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.success("Đã đổi mật khẩu.")


def dang_xuat():
    st.session_state.clear()
    st.rerun()


def hien_thi_thanh_dau(user, plots, settings, unread_count):
    current_menu = st.session_state["main_menu"]
    with st.container(key="app_topbar"):
        title_column, plot_column, notification_column, account_column = st.columns(
            [2.4, 1.8, 1.15, .55], vertical_alignment="center"
        )
        with title_column:
            st.markdown(
                f'<div class="topbar-title">{escape(current_menu)}</div>'
                f'<div class="topbar-subtitle">Xin chào, {escape(user["full_name"])}</div>',
                unsafe_allow_html=True,
            )
        if plots:
            plot_ids = [item["id"] for item in plots]
            preferred = st.session_state.get(
                "selected_plot_id",
                settings.get("default_plot_id")
                if settings.get("default_plot_id") in plot_ids
                else plot_ids[0],
            )
            if preferred not in plot_ids:
                preferred = plot_ids[0]
            st.session_state["selected_plot_id"] = preferred
            with plot_column:
                st.selectbox(
                    "Đồi chè đang theo dõi",
                    plot_ids,
                    format_func=lambda value: next(
                        item["ten"] for item in plots if item["id"] == value
                    ),
                    key="selected_plot_id",
                )
        else:
            with plot_column:
                st.caption("Chưa có đồi chè được theo dõi")

        with notification_column:
            label = f"Thông báo · {unread_count}" if unread_count else "Thông báo"
            if st.button(label, key="topbar_notifications", width="stretch"):
                st.session_state["main_menu"] = "Thông báo"
                st.rerun()

        initials = "".join(
            word[0] for word in user["full_name"].split() if word
        )[-2:] or "CT"
        with account_column:
            with st.popover(initials.upper(), key="account_menu", help="Tài khoản"):
                st.markdown(f"**{escape(user['full_name'])}**")
                st.caption(user["phone"])
                if st.button("Quản lý tài khoản", key="topbar_account"):
                    st.session_state["main_menu"] = "Tài khoản"
                    st.rerun()
                if st.button("Đăng xuất", key="topbar_logout"):
                    dang_xuat()


def ung_dung(user_id):
    user = lay_tai_khoan(user_id)
    if not user:
        st.session_state.clear()
        st.rerun()
    plots = danh_sach_doi_che(user_id)
    for managed_plot in plots:
        statuses = danh_sach_tinh_trang(user_id, managed_plot["id"])
        tao_thong_bao_cap_nhat(user_id, managed_plot, statuses)
    settings = lay_cai_dat(user_id) or {}

    menu_options = MENU if plots else ["Quản lý đồi chè", "Tài khoản"]
    current_menu = st.session_state.get("main_menu")
    if current_menu not in menu_options:
        current_menu = menu_options[0]
        st.session_state["main_menu"] = current_menu

    st.sidebar.markdown(
        f'<div class="brand-lockup"><span class="brand-mark">{lucide_icon("leaf")}</span>'
        '<span><span class="brand-name">CHÈ THÔNG MINH</span><br>'
        '<span class="brand-caption">Nông nghiệp số</span></span></div>',
        unsafe_allow_html=True,
    )
    st.sidebar.caption(f"{len(plots)} đồi chè · {user['full_name']}")
    st.sidebar.markdown("---")
    st.sidebar.caption("KHÔNG GIAN LÀM VIỆC")
    visible_items = [item for item in MENU_ITEMS if item[0] in menu_options]
    for label, slug, _ in visible_items:
        if st.sidebar.button(
            label,
            key=f"nav_{slug}",
            type="primary" if label == current_menu else "secondary",
            width="stretch",
        ):
            st.session_state["main_menu"] = label
            st.rerun()

    unread_count = sum(
        item["read_at"] is None for item in danh_sach_thong_bao(user_id)
    )
    hien_thi_thanh_dau(user, plots, settings, unread_count)
    selected_plot = None
    if plots:
        selected_id = st.session_state["selected_plot_id"]
        selected_plot = next(item for item in plots if item["id"] == selected_id)
        if selected_id != settings.get("default_plot_id"):
            cap_nhat_cai_dat(user_id, plot_id=selected_id)
    menu = current_menu

    if not plots and menu == "Quản lý đồi chè":
        trang_quan_ly_doi_che(user_id)
    elif menu == "Trang tổng quan":
        trang_tong_quan(selected_plot, user, user_id)
    elif menu == "Cảnh báo 7 ngày":
        trang_canh_bao(selected_plot, user_id)
    elif menu == "Quản lý đồi chè":
        trang_quan_ly_doi_che(user_id)
    elif menu == "Đánh giá nguy cơ":
        statuses = danh_sach_tinh_trang(user_id, selected_plot["id"])
        tao_thong_bao_cap_nhat(user_id, selected_plot, statuses)
        trang_danh_gia_nguy_co(selected_plot, user_id)
    elif menu == "Lịch sử đánh giá":
        trang_lich_su_danh_gia(selected_plot, user_id)
    elif menu == "Nhật ký kiểm tra":
        trang_nhat_ky(selected_plot, user_id)
    elif menu == "Thống kê":
        trang_thong_ke(user_id)
    elif menu == "Kiến thức về rầy xanh":
        trang_kien_thuc()
    elif menu == "Thông báo":
        trang_thong_bao(user_id)
    elif menu == "Tài khoản":
        trang_tai_khoan(user_id)
if st.session_state.get("user_id") is None:
    trang_dang_nhap()
else:
    ung_dung(st.session_state["user_id"])
