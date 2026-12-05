import inspect
import unittest
from unittest.mock import Mock, patch

import pandas as pd

import weather


class WeatherTests(unittest.TestCase):
    def test_coordinates_are_required_and_validated_before_request(self):
        parameters = inspect.signature(weather.lay_thoi_tiet).parameters
        self.assertIs(parameters["latitude"].default, inspect.Parameter.empty)
        self.assertIs(parameters["longitude"].default, inspect.Parameter.empty)

        with patch.object(weather.requests, "get") as get:
            with self.assertRaises(ValueError):
                weather.lay_thoi_tiet(float("nan"), 105.7)
            with self.assertRaises(ValueError):
                weather.lay_thoi_tiet(91, 105.7)
        get.assert_not_called()

    def test_forecast_uses_only_the_provided_coordinates(self):
        response = Mock()
        response.json.return_value = {
            "daily": {
                "time": ["2026-12-05"],
                "temperature_2m_mean": [22.5],
                "temperature_2m_max": [27.0],
                "temperature_2m_min": [18.0],
                "relative_humidity_2m_mean": [82.0],
                "rain_sum": [1.2],
            }
        }
        with patch.object(weather.requests, "get", return_value=response) as get:
            result = weather.lay_thoi_tiet(21.5, 105.7)

        self.assertEqual(get.call_args.args[0], "https://api.open-meteo.com/v1/forecast")
        self.assertEqual(get.call_args.kwargs["params"]["latitude"], 21.5)
        self.assertEqual(get.call_args.kwargs["params"]["longitude"], 105.7)
        self.assertEqual(get.call_args.kwargs["params"]["past_days"], 7)
        self.assertEqual(get.call_args.kwargs["params"]["forecast_days"], 1)
        self.assertEqual(result.loc[0, "temperature_mean"], 22.5)
        self.assertEqual(result.loc[0, "humidity"], 82.0)
        self.assertEqual(result.loc[0, "rainfall"], 1.2)

    def test_seven_day_summary_aggregates_observed_daily_values(self):
        history = pd.DataFrame(
            {
                "date": [
                    "2026-11-28",
                    "2026-11-29",
                    "2026-11-30",
                    "2026-12-01",
                    "2026-12-02",
                    "2026-12-03",
                    "2026-12-04",
                ],
                "temperature_mean": [20, 21, 22, 23, 24, 25, 26],
                "humidity": [70, 71, 72, 73, 74, 75, 76],
                "rainfall": [0, 1, 0, 2, 0, 0.5, 0],
            }
        )

        summary = weather.thong_ke_thoi_tiet_7_ngay(history)

        self.assertEqual(summary["days_count"], 7)
        self.assertEqual(summary["mean_temperature"], 23)
        self.assertEqual(summary["mean_humidity"], 73)
        self.assertEqual(summary["total_rainfall"], 3.5)
        self.assertEqual(summary["rainy_days"], 3)
        self.assertIn("mưa 3/7 ngày", summary["comment"])
        self.assertEqual(weather.thong_ke_thoi_tiet_7_ngay(pd.DataFrame()), None)


if __name__ == "__main__":
    unittest.main()
