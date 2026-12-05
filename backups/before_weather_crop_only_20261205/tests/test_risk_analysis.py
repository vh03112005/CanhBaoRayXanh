import unittest

from recommend import phan_tich_dau_vao


def phan_tich(**overrides):
    values = {
        "risk": 1,
        "age_years": None,
        "growth_stage": "Không xác định",
        "bud_level": "Không xác định",
        "ventilation": "Không xác định",
        "enemies_status": "Không xác định",
        "enemy_species": [],
        "recent_weather": "Không xác định",
        "observed_nymph": "Không xác định",
        "observed_adult": "Không xác định",
        "leaf_curl": "Không xác định",
        "leaf_edge_discoloration": "Không xác định",
    }
    values.update(overrides)
    return phan_tich_dau_vao(**values)


class RiskAnalysisTests(unittest.TestCase):
    def test_weather_risk_stays_high_without_claiming_pest_presence(self):
        result = phan_tich(
            risk=2,
            observed_nymph="Chưa quan sát thấy",
            observed_adult="Chưa quan sát thấy",
            leaf_curl="Chưa quan sát thấy",
            leaf_edge_discoloration="Chưa quan sát thấy",
        )

        self.assertEqual(result["risk_label"], "Cao")
        self.assertEqual(result["detection_status"], "Chưa ghi nhận dấu hiệu")
        self.assertIn("nguy cơ cao", result["alerts"][0])
        self.assertIn("không có nghĩa rầy xanh đã xuất hiện", result["alerts"][0])
        self.assertIn("không khẳng định", result["conclusion"])

    def test_observed_insect_is_flagged_even_when_weather_risk_is_low(self):
        result = phan_tich(
            risk=0,
            observed_adult="Có quan sát thấy",
            observed_nymph="Chưa quan sát thấy",
            leaf_curl="Chưa quan sát thấy",
            leaf_edge_discoloration="Chưa quan sát thấy",
        )

        self.assertEqual(result["risk_label"], "Thấp")
        self.assertEqual(result["detection_status"], "Nghi ngờ rầy xanh xuất hiện")
        self.assertIn("Người dùng ghi nhận", result["detection_detail"])
        self.assertIn("xác minh", result["alerts"][0])
        self.assertIn("không xác nhận hay phủ định", result["conclusion"])

    def test_unknown_observations_do_not_mean_no_leafhoppers(self):
        result = phan_tich()

        self.assertEqual(result["detection_status"], "Chưa đủ thông tin để đánh giá")
        self.assertIn("chưa thể kết luận", result["conclusion"])

    def test_abnormal_leaf_is_not_attributed_to_leafhopper(self):
        result = phan_tich(
            observed_nymph="Chưa quan sát thấy",
            observed_adult="Chưa quan sát thấy",
            leaf_curl="Có quan sát thấy",
            leaf_edge_discoloration="Chưa quan sát thấy",
        )

        self.assertEqual(result["detection_status"], "Chưa đủ thông tin để đánh giá")
        self.assertIn("chưa đủ để kết luận có rầy xanh", result["conclusion"])
        self.assertTrue(
            any("không quy nguyên nhân" in text for text in result["recommendations"])
        )

    def test_enemy_observation_does_not_infer_population_density(self):
        result = phan_tich(
            enemies_status="Có phát hiện",
            enemy_species=["Bọ rùa"],
        )

        self.assertTrue(
            any("không suy ra mật độ" in text for text in result["recommendations"])
        )

    def test_detected_leafhopper_and_high_weather_risk_are_both_reported(self):
        result = phan_tich(
            risk=2,
            observed_nymph="Có quan sát thấy",
            observed_adult="Chưa quan sát thấy",
        )

        self.assertTrue(any("nghi là rầy xanh" in text for text in result["alerts"]))
        self.assertTrue(any("nguy cơ cao" in text for text in result["alerts"]))

    def test_invalid_risk_or_observation_is_rejected(self):
        with self.assertRaises(ValueError):
            phan_tich(risk=3)
        with self.assertRaises(ValueError):
            phan_tich(observed_adult="Có")
        with self.assertRaises(ValueError):
            phan_tich(enemies_status="Có phát hiện")


if __name__ == "__main__":
    unittest.main()
