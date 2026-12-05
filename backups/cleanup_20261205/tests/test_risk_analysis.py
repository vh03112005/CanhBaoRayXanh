import unittest

from recommend import phan_tich_dau_vao


def phan_tich(**overrides):
    values = {
        "risk": 1,
        "temperature": 25.0,
        "humidity": 80.0,
        "rainfall": 1.0,
        "age_years": None,
        "growth_stage": "Không xác định",
        "bud_level": "Không xác định",
        "ventilation": "Không xác định",
        "enemies_status": "Không xác định",
        "enemy_species": [],
        "recent_weather": "Không xác định",
    }
    values.update(overrides)
    return phan_tich_dau_vao(**values)


class RiskAnalysisTests(unittest.TestCase):
    def test_weather_model_label_is_reported_without_claiming_pest_presence(self):
        result = phan_tich(risk=2, recent_weather="Mưa lớn kéo dài")

        self.assertEqual(result["risk_label"], "Cao")
        self.assertIn("xếp vào nhóm nguy cơ cao", result["favorable_conditions"][0])
        self.assertIn("không phải đầu vào của mô hình", result["favorable_conditions"][1])
        self.assertIn(
            "không kết luận rầy đã xuất hiện hoặc chưa xuất hiện",
            result["conclusion"],
        )
        self.assertIn("không xác nhận rầy xanh đã xuất hiện", result["alert"])

    def test_crop_conditions_add_inspection_guidance_without_changing_risk(self):
        result = phan_tich(
            risk=0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Nhiều búp non",
            ventilation="Rậm rạp, khuất gió",
        )

        self.assertEqual(result["risk_label"], "Thấp")
        self.assertTrue(
            any("ưu tiên theo dõi" in item for item in result["favorable_conditions"])
        )
        self.assertTrue(
            any("mặt dưới lá non" in item for item in result["recommendations"])
        )
        self.assertTrue(
            any("khu vực khuất gió" in item for item in result["recommendations"])
        )

    def test_weather_factors_are_summarized_and_validated(self):
        result = phan_tich(temperature=22.5, humidity=87, rainfall=3.2)

        self.assertIn("22.5 °C", result["weather_factors"][0])
        self.assertIn("87%", result["weather_factors"][1])
        self.assertIn("3.2 mm", result["weather_factors"][2])
        with self.assertRaises(ValueError):
            phan_tich(temperature=float("nan"))
        with self.assertRaises(ValueError):
            phan_tich(humidity=101)

    def test_enemy_observations_do_not_imply_population_density_or_absence(self):
        present = phan_tich(
            enemies_status="Có phát hiện",
            enemy_species=["Bọ rùa", "Nhện bắt mồi"],
        )
        absent = phan_tich(enemies_status="Chưa phát hiện")

        self.assertTrue(
            any("không suy ra mật độ" in item for item in present["favorable_conditions"])
        )
        self.assertTrue(
            any("không suy ra mật độ" in item for item in present["recommendations"])
        )
        self.assertTrue(
            any("không suy ra chúng vắng mặt" in item for item in absent["favorable_conditions"])
        )

    def test_invalid_risk_or_missing_enemy_choice_is_rejected(self):
        with self.assertRaises(ValueError):
            phan_tich(risk=3)
        with self.assertRaises(ValueError):
            phan_tich(enemies_status="Có phát hiện")


if __name__ == "__main__":
    unittest.main()
