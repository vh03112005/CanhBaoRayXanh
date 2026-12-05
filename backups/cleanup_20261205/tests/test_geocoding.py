import unittest
from unittest.mock import patch

import geocoding


class GeocodingTests(unittest.TestCase):
    def tearDown(self):
        geocoding.tim_dia_chi.clear()
        geocoding.dia_chi_tai_vi_tri.clear()

    @patch("geocoding._nominatim_get")
    def test_search_prioritizes_thai_nguyen_and_skips_bad_coordinates(self, get):
        get.return_value = [
            {
                "display_name": "Địa điểm ngoài tỉnh",
                "lat": "20.0",
                "lon": "105.0",
                "importance": 1.0,
                "address": {"state": "Tỉnh khác"},
            },
            {
                "display_name": "Địa điểm Thái Nguyên",
                "lat": "21.5",
                "lon": "105.8",
                "importance": 0.1,
                "address": {"state": "Thái Nguyên"},
            },
            {"display_name": "Kết quả lỗi", "lat": "không rõ", "lon": "105.0"},
        ]

        results = geocoding.tim_dia_chi("Tân Cương")

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["display_name"], "Địa điểm Thái Nguyên")
        self.assertEqual(results[0]["latitude"], 21.5)
        self.assertIn("Thái Nguyên, Việt Nam", get.call_args.args[1]["q"])
        self.assertEqual(get.call_args.args[1]["countrycodes"], "vn")

    @patch("geocoding._nominatim_get")
    def test_reverse_geocoding_uses_the_selected_coordinates(self, get):
        get.return_value = {"display_name": "Xóm chè, Thái Nguyên"}

        address = geocoding.dia_chi_tai_vi_tri(21.5123456, 105.7123456)

        self.assertEqual(address, "Xóm chè, Thái Nguyên")
        self.assertEqual(get.call_args.args[1]["lat"], "21.512346")
        self.assertEqual(get.call_args.args[1]["lon"], "105.712346")

    @patch("geocoding._nominatim_get")
    def test_short_search_query_is_rejected_without_calling_api(self, get):
        with self.assertRaisesRegex(ValueError, "ít nhất 2 ký tự"):
            geocoding.tim_dia_chi(" ")
        get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
