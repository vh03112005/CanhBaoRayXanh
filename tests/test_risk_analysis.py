import unittest

from recommend import phan_tich_dau_vao
from predict import du_doan_co_sinh_hoc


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
        "enemy_density": "Không xác định",
    }
    values.update(overrides)
    return phan_tich_dau_vao(**values)


class RiskAnalysisTests(unittest.TestCase):
    def test_no_bud_is_hard_constrained_to_very_low(self):
        result = du_doan_co_sinh_hoc(
            25.0,
            85.0,
            2.0,
            growth_stage="Lá trưởng thành",
            bud_level="Không có hoặc rất ít",
            enemy_density="Không xác định",
        )
        self.assertEqual(result, 0)

    def test_bud_with_favorable_weather_activates_medium_or_higher(self):
        medium = du_doan_co_sinh_hoc(
            25.0,
            82.0,
            2.0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Một số búp non",
        )
        very_high = du_doan_co_sinh_hoc(
            26.0,
            88.0,
            2.0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Nhiều búp non",
        )
        self.assertGreaterEqual(medium, 2)
        self.assertEqual(very_high, 4)

    def test_unfavorable_weather_with_bud_is_low(self):
        result = du_doan_co_sinh_hoc(
            12.0,
            70.0,
            2.0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Nhiều búp non",
        )
        self.assertEqual(result, 1)

    def test_enemy_density_unknown_is_not_reported_as_high_density(self):
        result = phan_tich(
            risk=2,
            enemies_status="Có phát hiện",
            enemy_species=["Không rõ loài"],
            enemy_density="Không xác định",
        )
        self.assertTrue(
            any("mật độ chưa rõ" in item for item in result["favorable_conditions"])
        )
        self.assertFalse(
            any("mật độ thiên địch cao" in item for item in result["favorable_conditions"])
        )

    def test_enemy_density_high_reduces_one_risk_level_and_is_reported(self):
        result = du_doan_co_sinh_hoc(
            26.0,
            88.0,
            2.0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Nhiều búp non",
            enemy_density="Cao",
        )
        self.assertLessEqual(result, 3)

    def test_high_enemy_density_and_old_tea_bush_reduce_risk(self):
        result = du_doan_co_sinh_hoc(
            26.0,
            88.0,
            2.0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Một số búp non",
            age_years=25,
            enemy_density="Cao",
        )
        self.assertLessEqual(result, 2)

    def test_weather_model_label_is_reported_without_claiming_pest_presence(self):
        result = phan_tich(risk=2, recent_weather="Mưa lớn kéo dài")

        self.assertEqual(result["risk_label"], "Trung bình")
        self.assertIn("mức nguy cơ trung bình", result["favorable_conditions"][0].lower())
        self.assertIn("thông tin tham chiếu bổ sung", result["favorable_conditions"][1])
        self.assertFalse(result["conclusion"].startswith("Kết luận:"))
        self.assertIn("bùng phát rầy xanh", result["conclusion"].lower())
        self.assertIn("Mức cảnh báo", result["alert"])

    def test_crop_conditions_add_inspection_guidance_without_changing_risk(self):
        result = phan_tich(
            risk=0,
            growth_stage="Đang ra búp và lá non",
            bud_level="Nhiều búp non",
            ventilation="Rậm rạp, khuất gió",
        )

        self.assertEqual(result["risk_label"], "Rất thấp")
        self.assertTrue(
            any("yếu tố trực tiếp" in item for item in result["favorable_conditions"])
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

    def test_enemy_observations_are_represented_as_supporting_factors(self):
        present = phan_tich(
            enemies_status="Có phát hiện",
            enemy_species=["Bọ rùa", "Nhện bắt mồi"],
        )
        absent = phan_tich(enemies_status="Chưa phát hiện")

        self.assertTrue(
            any("mật độ chưa rõ" in item for item in present["favorable_conditions"])
        )
        self.assertTrue(
            any("không suy ra chúng vắng mặt" in item for item in absent["favorable_conditions"])
        )

    def test_recent_weather_history_supplements_analysis_without_changing_risk(self):
        summary = {
            "days_count": 7,
            "mean_temperature": 22.5,
            "mean_humidity": 81.0,
            "total_rainfall": 13.5,
            "rainy_days": 4,
            "comment": (
                "Trong 7 ngày có dữ liệu: nhiệt độ trung bình 22.5 °C, độ ẩm trung bình "
                "81.0%, tổng lượng mưa 13.5 mm; ghi nhận mưa 4/7 ngày."
            ),
        }

        result = phan_tich(
            risk=2,
            recent_weather="Không xác định",
            recent_weather_summary=summary,
        )

        self.assertEqual(result["risk_label"], "Trung bình")
        self.assertIn("13.5 mm", result["conclusion"])
        self.assertIn("Mức cảnh báo", result["alert"])
        self.assertTrue(
            any("Đối chiếu tổng lượng mưa 13.5 mm" in item for item in result["recommendations"])
        )
        with self.assertRaises(ValueError):
            phan_tich(recent_weather_summary={**summary, "days_count": 8})

    def test_invalid_risk_or_missing_enemy_choice_is_rejected(self):
        with self.assertRaises(ValueError):
            phan_tich(risk=5)
        with self.assertRaises(ValueError):
            phan_tich(enemies_status="Có phát hiện")


if __name__ == "__main__":
    unittest.main()
