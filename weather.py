import math

import requests
import pandas as pd


def lay_thoi_tiet(latitude, longitude):
    """Fetch recent daily weather and today's forecast for an explicit location."""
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
            "rain_sum",
        ],
        "timezone": "Asia/Ho_Chi_Minh",
        "past_days": 7,
        "forecast_days": 1,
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


def thong_ke_thoi_tiet_7_ngay(daily_weather):
    """Summarize available valid daily records without inferring unobserved conditions."""
    if not isinstance(daily_weather, pd.DataFrame) or daily_weather.empty:
        return None

    records_by_date = {}
    for row in daily_weather.to_dict(orient="records"):
        try:
            day = str(row["date"])[:10]
            temperature = float(row["temperature_mean"])
            humidity = float(row["humidity"])
            rainfall = float(row["rainfall"])
        except (KeyError, TypeError, ValueError):
            continue

        if (
            len(day) != 10
            or not all(math.isfinite(value) for value in (temperature, humidity, rainfall))
            or not -50 <= temperature <= 65
            or not 0 <= humidity <= 100
            or rainfall < 0
        ):
            continue
        records_by_date[day] = {
            "date": day,
            "temperature_mean": temperature,
            "humidity": humidity,
            "rainfall": rainfall,
        }

    records = [records_by_date[day] for day in sorted(records_by_date)][-7:]
    if not records:
        return None

    days_count = len(records)
    rainy_days = sum(record["rainfall"] > 0 for record in records)
    mean_temperature = sum(record["temperature_mean"] for record in records) / days_count
    mean_humidity = sum(record["humidity"] for record in records) / days_count
    total_rainfall = sum(record["rainfall"] for record in records)
    if rainy_days == 0:
        rain_observation = "không ghi nhận mưa"
    elif rainy_days == days_count:
        rain_observation = "ghi nhận mưa trong tất cả các ngày"
    else:
        rain_observation = f"ghi nhận mưa {rainy_days}/{days_count} ngày"

    return {
        "records": records,
        "days_count": days_count,
        "mean_temperature": mean_temperature,
        "mean_humidity": mean_humidity,
        "total_rainfall": total_rainfall,
        "rainy_days": rainy_days,
        "comment": (
            f"Nhiệt độ trung bình {mean_temperature:.1f} °C, độ ẩm trung bình "
            f"{mean_humidity:.1f}%, tổng lượng mưa {total_rainfall:.1f} mm "
            f"trong {days_count} ngày; {rain_observation}."
        ),
    }