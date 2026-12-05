import os
import time
from threading import Lock

import requests
import streamlit as st


NOMINATIM_URL = "https://nominatim.openstreetmap.org"
_REQUEST_LOCK = Lock()
_LAST_REQUEST_AT = 0.0


def _nominatim_get(endpoint, params):
    global _LAST_REQUEST_AT

    with _REQUEST_LOCK:
        delay = 1.1 - (time.monotonic() - _LAST_REQUEST_AT)
        if delay > 0:
            time.sleep(delay)
        _LAST_REQUEST_AT = time.monotonic()

    headers = {
        "User-Agent": "CheThongMinh/1.0 (OpenStreetMap Nominatim geocoding client)",
        "Accept-Language": "vi",
    }
    contact = os.environ.get("RAY_XANH_NOMINATIM_EMAIL")
    request_params = dict(params)
    if contact:
        request_params["email"] = contact
    response = requests.get(
        f"{NOMINATIM_URL}/{endpoint}",
        params=request_params,
        headers=headers,
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=3600, show_spinner=False)
def tim_dia_chi(query):
    query = query.strip()
    if len(query) < 2:
        raise ValueError("Hãy nhập địa danh có ít nhất 2 ký tự.")

    normalized = query.casefold()
    if "thái nguyên" not in normalized and "thai nguyen" not in normalized:
        query = f"{query}, Thái Nguyên, Việt Nam"

    results = _nominatim_get(
        "search",
        {
            "q": query,
            "format": "jsonv2",
            "addressdetails": 1,
            "countrycodes": "vn",
            "limit": 6,
            "viewbox": "105.10,22.05,106.25,21.10",
            "dedupe": 1,
        },
    )
    normalized_results = []
    for item in results:
        try:
            latitude = float(item["lat"])
            longitude = float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        address = item.get("address") or {}
        place_text = f"{item.get('display_name', '')} {address.get('state', '')}"
        normalized_results.append(
            {
                "display_name": item.get("display_name") or "Địa chỉ chưa có tên",
                "latitude": latitude,
                "longitude": longitude,
                "importance": float(item.get("importance") or 0),
                "is_thai_nguyen": "thái nguyên" in place_text.casefold()
                or "thai nguyen" in place_text.casefold(),
            }
        )
    return sorted(
        normalized_results,
        key=lambda item: (item["is_thai_nguyen"], item["importance"]),
        reverse=True,
    )


@st.cache_data(ttl=86400, show_spinner=False)
def dia_chi_tai_vi_tri(latitude, longitude):
    data = _nominatim_get(
        "reverse",
        {
            "lat": f"{float(latitude):.6f}",
            "lon": f"{float(longitude):.6f}",
            "format": "jsonv2",
            "addressdetails": 1,
            "zoom": 18,
        },
    )
    return data.get("display_name") or ""
