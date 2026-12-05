import requests
import pandas as pd

def lay_thoi_tiet(latitude=21.55, longitude=105.75):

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

    response = requests.get(
        url, params=params, timeout=30
    )

    response.raise_for_status()

    data = response.json()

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


if __name__ == "__main__":
    print(lay_thoi_tiet())