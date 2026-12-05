import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


class SinglePageAppTests(unittest.TestCase):
    def test_blank_inputs_and_analysis_button_control_result_rendering(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)

        self.assertEqual(list(app.exception), [])
        self.assertEqual([item.value for item in app.number_input], [None, None, None])
        self.assertEqual(
            [item.value for item in app.selectbox if "quan sát thấy" in item.label],
            ["Không xác định"] * 4,
        )
        self.assertTrue(any(item.label == "PHÂN TÍCH VÀ CẢNH BÁO" for item in app.button))
        self.assertFalse(
            any("## Kết quả đánh giá đồi chè" in item.value for item in app.markdown)
        )

        app.number_input[0].set_value(24.5)
        app.number_input[1].set_value(82.0)
        app.number_input[2].set_value(1.0)
        app.selectbox[8].select("Có quan sát thấy")
        app = app.run(timeout=30)
        self.assertFalse(
            any("## Kết quả đánh giá đồi chè" in item.value for item in app.markdown)
        )

        app.button[0].click()
        app = app.run(timeout=30)

        self.assertEqual(list(app.exception), [])
        self.assertTrue(
            any("## Kết quả đánh giá đồi chè" in item.value for item in app.markdown)
        )
        self.assertTrue(
            any("Nghi ngờ rầy xanh xuất hiện" in item.value for item in app.markdown)
        )
        self.assertTrue(
            any("không xác nhận hay phủ định" in item.value for item in app.markdown)
        )


if __name__ == "__main__":
    unittest.main()
