import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from predict import du_doan


ROOT = Path(__file__).resolve().parents[1]


class SinglePageAppTests(unittest.TestCase):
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
        self.assertFalse(any("rầy xanh non" in label.lower() for label in labels))
        self.assertFalse(any("rầy xanh trưởng thành" in label.lower() for label in labels))
        self.assertFalse(any("lá non cong" in label.lower() for label in labels))
        self.assertFalse(any("mép lá" in label.lower() for label in labels))
        self.assertTrue(any(item.label == "Phân tích và cảnh báo" for item in app.button))
        self.assertFalse(
            any("## Phần 3. Kết quả đánh giá" in item.value for item in app.markdown)
        )

        app.number_input[0].set_value(24.5)
        app.number_input[1].set_value(82.0)
        app.number_input[2].set_value(1.0)
        app.selectbox[3].select("Đang ra búp và lá non")
        app.selectbox[4].select("Nhiều búp non")
        app = app.run(timeout=30)
        self.assertFalse(
            any("## Phần 3. Kết quả đánh giá" in item.value for item in app.markdown)
        )

        expected_risk = du_doan(24.5, 82.0, 1.0)
        app.button[0].click()
        app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        expected_label = {0: "THẤP", 1: "TRUNG BÌNH", 2: "CAO"}[expected_risk]
        self.assertTrue(
            any("## Phần 3. Kết quả đánh giá" in item.value for item in app.markdown)
        )
        self.assertTrue(
            any(f"NGUY CƠ {expected_label}" in item.value for item in app.markdown)
        )
        self.assertTrue(
            any(
                "không kết luận rầy đã xuất hiện hoặc chưa xuất hiện" in item.value
                for item in app.markdown
            )
        )
        self.assertFalse(any("hình minh họa" in item.value.lower() for item in app.markdown))

    def test_gps_mode_waits_for_a_valid_device_position_and_keeps_manual_option(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
        with patch("weather.requests.get") as api_call:
            app.selectbox[0].select("Lấy theo vị trí GPS")
            app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        api_call.assert_not_called()
        self.assertTrue(any("Chưa có dữ liệu thời tiết" in item.value for item in app.info))
        self.assertTrue(any("Nhập thủ công" in item.value for item in app.info))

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


if __name__ == "__main__":
    unittest.main()
