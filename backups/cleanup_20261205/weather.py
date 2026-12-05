import math

import requests
import pandas as pd


def lay_thoi_tiet(latitude, longitude):
    """Fetch the seven-day forecast for an explicitly provided device location."""
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("Tọa độ vị trí không hợp lệ.") from exc

    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        raise ValueError("Tọa độ vị trí nằm ngoài phạm vi hợp lệ.")

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": [
            "temperature_2m_mean",
            "temperature_2m_max",
            "temperature_2m_min",
            "relative_humidity_2m_mean",
            "rain_sum"
        ],
        "timezone": "Asia/Ho_Chi_Minh",
        "forecast_days": 7
    }

    response = requests.get(url, params=params, timeout=30)

    response.raise_for_status()

    data = response.json()
    if "daily" not in data:
        raise ValueError("Open-Meteo không trả về dữ liệu dự báo theo ngày.")

    df = pd.DataFrame(data["daily"])

    df = df.rename(columns={
        "time": "date",
        "temperature_2m_mean": "temperature_mean",
        "temperature_2m_max": "temperature_max",
        "temperature_2m_min": "temperature_min",
        "relative_humidity_2m_mean": "humidity",
        "rain_sum": "rainfall"
    })

    return df