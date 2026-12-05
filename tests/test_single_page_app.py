from datetime import date, timedelta
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from requests import Timeout
from streamlit.testing.v1 import AppTest

from predict import du_doan, du_doan_co_sinh_hoc


ROOT = Path(__file__).resolve().parents[1]


class SinglePageAppTests(unittest.TestCase):
    @staticmethod
    def _selectbox(app, label):
        return next(item for item in app.selectbox if item.label == label)

    @classmethod
    def _complete_crop_inputs(cls, app):
        for label in (
            "Giai đoạn sinh trưởng",
            "Mức độ xuất hiện búp non",
            "Độ thông thoáng",
            "Tình trạng thiên địch",
            "Mật độ thiên địch",
        ):
            item = cls._selectbox(app, label)
            if item.value is None:
                item.select("Không xác định")
        return app

    def test_only_weather_and_crop_inputs_are_shown_until_analysis(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)

        self.assertEqual(list(app.exception), [])
        self.assertEqual([item.value for item in app.number_input[:3]], [None, None, None])
        labels = [item.label for item in app.selectbox]
        self.assertIn("Diễn biến thời tiết 7 ngày gần đây", labels)
        self.assertIn("Giai đoạn sinh trưởng", labels)
        self.assertIn("Mức độ xuất hiện búp non", labels)
        self.assertIn("Độ thông thoáng", labels)
        self.assertIn("Tình trạng thiên địch", labels)
        self.assertTrue(
            any(
                "Các thông tin này kết hợp với thời tiết để hệ thống đánh giá chính xác"
                in item.value
                for item in app.markdown
            )
        )
        self.assertFalse(any("rầy xanh non" in label.lower() for label in labels))
        self.assertFalse(any("rầy xanh trưởng thành" in label.lower() for label in labels))
        self.assertFalse(any("lá non cong" in label.lower() for label in labels))
        self.assertFalse(any("mép lá" in label.lower() for label in labels))
        self.assertEqual(app.segmented_control[0].value, "Nhập thủ công")
        self.assertTrue(
            any(item.label == "Phân tích nguy cơ rầy xanh" for item in app.button)
        )
        self.assertFalse(
            any("Kết quả đánh giá" in item.value for item in app.markdown)
        )

        app.number_input[0].set_value(24.5)
        app.number_input[1].set_value(82.0)
        app.number_input[2].set_value(1.0)
        self._selectbox(app, "Giai đoạn sinh trưởng").select("Đang ra búp và lá non")
        self._selectbox(app, "Mức độ xuất hiện búp non").select("Nhiều búp non")
        self._complete_crop_inputs(app)
        app = app.run(timeout=30)
        self.assertFalse(
            any("Kết quả đánh giá" in item.value for item in app.markdown)
        )

        expected_risk = du_doan_co_sinh_hoc(
            24.5,
            82.0,
            1.0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Nhiều búp non",
        )
        next(item for item in app.button if item.label == "Phân tích nguy cơ rầy xanh").click()
        app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        expected_label = {
            0: "RẤT THẤP",
            1: "THẤP",
            2: "TRUNG BÌNH",
            3: "CAO",
            4: "RẤT CAO",
        }[expected_risk]
        self.assertTrue(
            any("Kết quả đánh giá" in item.value for item in app.markdown)
        )
        self.assertTrue(
            any(f"NGUY CƠ {expected_label}" in item.value for item in app.markdown)
        )
        self.assertTrue(
            any(
                "không khẳng định chắc chắn rầy xanh đã xuất hiện" in item.value
                for item in app.markdown
            )
        )
        model_note = next(
            item.value for item in app.markdown if "Hệ thống đưa ra mức độ dự báo" in item.value
        )
        self.assertIn("dựa trên sự kết hợp giữa dữ liệu thời tiết", model_note)
        self.assertIn("tình trạng sinh trưởng hiện tại của cây chè", model_note)
        self.assertNotIn("Random Forest", model_note)
        self.assertNotIn("huấn luyện bằng nhãn nguy cơ", model_note)
        self.assertTrue(any("Cảnh báo sớm" in item.value for item in app.markdown))
        self.assertTrue(any("Khuyến nghị" in item.value for item in app.markdown))
        self.assertFalse(
            any(item.value.startswith("Kết luận:") for item in app.markdown)
        )
        self.assertFalse(any("hình minh họa" in item.value.lower() for item in app.markdown))

    def test_analysis_requires_weather_and_crop_inputs(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
        next(
            item for item in app.button if item.label == "Phân tích nguy cơ rầy xanh"
        ).click()
        app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        self.assertTrue(
            any(
                "đủ cả điều kiện thời tiết và tình trạng cây" in item.value
                and "nhập đủ nhiệt độ, độ ẩm và lượng mưa" in item.value
                and "giai đoạn sinh trưởng" in item.value
                for item in app.error
            )
        )
        self.assertFalse(
            any("Kết quả đánh giá" in item.value for item in app.markdown)
        )

        app.number_input[0].set_value(25.0)
        app.number_input[1].set_value(85.0)
        app.number_input[2].set_value(2.0)
        app = app.run(timeout=30)
        next(
            item for item in app.button if item.label == "Phân tích nguy cơ rầy xanh"
        ).click()
        app = app.run(timeout=30)
        self.assertTrue(
            any(
                "đủ cả điều kiện thời tiết và tình trạng cây" in item.value
                and "chọn giai đoạn sinh trưởng" in item.value
                for item in app.error
            )
        )

    def test_gps_mode_waits_for_a_valid_device_position_and_keeps_manual_option(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
        with patch("weather.requests.get") as api_call:
            app.segmented_control[0].select("Lấy theo vị trí GPS")
            app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        api_call.assert_not_called()
        self.assertTrue(any("Chưa có dữ liệu tự động" in item.value for item in app.info))
        self.assertIn("Nhập thủ công", app.segmented_control[0].options)

        app.session_state["gps_location_picker"] = {
            "status": "error",
            "request_id": "denied-test",
            "message": "Bạn chưa cho phép dùng vị trí.",
        }
        with patch("weather.requests.get") as api_call:
            app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        api_call.assert_not_called()
        self.assertTrue(any("Bạn chưa cho phép" in item.value for item in app.warning))

    def test_no_buds_keeps_rendered_risk_and_conclusion_at_very_low(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
        app.number_input[0].set_value(25.0)
        app.number_input[1].set_value(85.0)
        app.number_input[2].set_value(2.0)
        self._selectbox(app, "Giai đoạn sinh trưởng").select("Lá trưởng thành")
        self._selectbox(app, "Mức độ xuất hiện búp non").select("Không có hoặc rất ít")
        self._complete_crop_inputs(app)
        app = app.run(timeout=30)
        next(
            item for item in app.button if item.label == "Phân tích nguy cơ rầy xanh"
        ).click()
        app = app.run(timeout=30)

        markdown = [item.value for item in app.markdown]
        self.assertEqual(list(app.exception), [])
        self.assertTrue(any("NGUY CƠ RẤT THẤP" in item for item in markdown))
        self.assertTrue(any("Không phun thuốc hóa học" in item for item in markdown))
        self.assertTrue(
            any("Mức cảnh báo RẤT THẤP" in item for item in markdown)
        )

    def test_gps_weather_prefills_editable_fields_and_uses_seven_day_history(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
        app.segmented_control[0].select("Lấy theo vị trí GPS")
        app = app.run(timeout=30)
        app.session_state["gps_location_picker"] = {
            "status": "success",
            "request_id": "gps-success-test",
            "latitude": 21.5,
            "longitude": 105.7,
            "accuracy": 12,
        }

        today = date.today()
        dates = [
            (today - timedelta(days=offset)).isoformat()
            for offset in range(7, -1, -1)
        ]
        response = Mock()
        response.json.return_value = {
            "daily": {
                "time": dates,
                "temperature_2m_mean": [20.0] * 7 + [24.5],
                "temperature_2m_max": [25.0] * 7 + [28.0],
                "temperature_2m_min": [15.0] * 7 + [21.0],
                "relative_humidity_2m_mean": [75.0] * 7 + [82.0],
                "rain_sum": [1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 2.5],
            }
        }
        with patch("weather.requests.get", return_value=response) as get:
            app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        self.assertEqual(
            [item.value for item in app.number_input[:3]], [24.5, 82.0, 2.5]
        )
        self.assertEqual(get.call_args.kwargs["params"]["latitude"], 21.5)
        self.assertEqual(get.call_args.kwargs["params"]["longitude"], 105.7)
        self.assertEqual(get.call_args.kwargs["params"]["past_days"], 7)
        self.assertNotIn(
            "Diễn biến thời tiết 7 ngày gần đây",
            [item.label for item in app.selectbox],
        )
        self.assertTrue(any("Open-Meteo" in item.value for item in app.caption))
        self.assertTrue(any("mưa 4/7 ngày" in item.value for item in app.caption))

        app.number_input[0].set_value(26.0)
        with patch("weather.requests.get") as get:
            app = app.run(timeout=30)
        self.assertEqual(list(app.exception), [])
        self.assertEqual(app.number_input[0].value, 26.0)
        get.assert_not_called()
        self.assertTrue(
            any("Open-Meteo (đã chỉnh sửa)" in item.value for item in app.caption)
        )

        self._complete_crop_inputs(app)
        app = app.run(timeout=30)
        expected_risk = du_doan_co_sinh_hoc(
            26.0,
            82.0,
            2.5,
            growth_stage="Không xác định",
            bud_level="Không xác định",
        )
        expected_label = {
            0: "RẤT THẤP",
            1: "THẤP",
            2: "TRUNG BÌNH",
            3: "CAO",
            4: "RẤT CAO",
        }[expected_risk]
        next(
            item for item in app.button if item.label == "Phân tích nguy cơ rầy xanh"
        ).click()
        app = app.run(timeout=30)
        markdown = [item.value for item in app.markdown]
        self.assertEqual(list(app.exception), [])
        self.assertTrue(
            any(f"NGUY CƠ {expected_label}" in item for item in markdown)
        )
        self.assertTrue(
            any(
                "có mưa rải rác 4/7 ngày" in item for item in markdown
            )
        )
        self.assertTrue(
            any("Đối chiếu tổng lượng mưa 4.0 mm" in item for item in markdown)
        )

    def test_api_failure_keeps_manual_weather_fields_available(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
        app.segmented_control[0].select("Lấy theo vị trí GPS")
        app = app.run(timeout=30)
        app.session_state["gps_location_picker"] = {
            "status": "success",
            "request_id": "gps-api-error-test",
            "latitude": 21.5,
            "longitude": 105.7,
            "accuracy": 12,
        }

        with patch("weather.requests.get", side_effect=Timeout("offline")):
            app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        self.assertTrue(any("Không lấy được thời tiết" in item.value for item in app.warning))
        self.assertEqual([item.value for item in app.number_input[:3]], [None, None, None])
        self.assertIn(
            "Diễn biến thời tiết 7 ngày gần đây",
            [item.label for item in app.selectbox],
        )


if __name__ == "__main__":
    unittest.main()
