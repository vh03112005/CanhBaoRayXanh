import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

import database
from auth import bam_mat_khau, chuan_hoa_dien_thoai, kiem_tra_mat_khau


class DatabaseWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "test.db"
        database.tao_bang()

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_password_hash_and_phone_normalization(self):
        self.assertEqual(chuan_hoa_dien_thoai("+84 912-345-678"), "84912345678")
        password_hash = bam_mat_khau("matkhau-an-toan")
        self.assertNotEqual(password_hash, "matkhau-an-toan")
        self.assertTrue(kiem_tra_mat_khau("matkhau-an-toan", password_hash))
        self.assertFalse(kiem_tra_mat_khau("khong-dung", password_hash))

    def test_plot_can_be_saved_without_area(self):
        user_id = database.tao_tai_khoan("Người dùng", "0911111111", "hash")
        plot_id = database.luu_doi_che(
            user_id,
            None,
            {
                "ten": "Đồi không khai báo diện tích",
                "dia_chi": "",
                "area_m2": None,
                "latitude": 21.5,
                "longitude": 105.7,
                "update_cycle": "weekly",
            },
        )

        plot = database.danh_sach_doi_che(user_id)[0]

        self.assertEqual(plot["id"], plot_id)
        self.assertIsNone(plot["area_m2"])
        self.assertEqual((plot["latitude"], plot["longitude"]), (21.5, 105.7))

    def test_risk_assessments_are_saved_and_filtered_by_owner_plot_and_date(self):
        user_id = database.tao_tai_khoan("Người đánh giá", "0911111112", "hash")
        other_user_id = database.tao_tai_khoan("Tài khoản khác", "0911111113", "hash")
        plot_id = database.luu_doi_che(
            user_id,
            None,
            {
                "ten": "Đồi đánh giá",
                "dia_chi": "Thái Nguyên",
                "area_m2": None,
                "latitude": 21.5,
                "longitude": 105.7,
                "update_cycle": "weekly",
            },
        )
        assessed_on = date.today().isoformat()
        details = {
            "assessed_at": f"{assessed_on}T09:15:00",
            "weather_source": "Nhập thủ công",
            "weather_date": assessed_on,
            "weather_fetched_at": None,
            "temperature_mean": 24.5,
            "humidity": 82,
            "rainfall": 1.2,
            "growth_stage": "Đang ra búp và lá non",
            "bud_leaf_state": "Có",
            "enemies_status": "Không xác định",
            "enemy_types": "",
            "other_enemy": "",
            "risk": 1,
            "conclusion": "Kết luận kiểm thử",
            "recommendations": "Khuyến nghị kiểm thử",
        }

        assessment_id = database.luu_danh_gia_nguy_co(user_id, plot_id, details)

        rows = database.danh_sach_danh_gia_nguy_co(
            user_id,
            plot_id,
            start_at=assessed_on,
            end_before=(date.today() + timedelta(days=1)).isoformat(),
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], assessment_id)
        self.assertEqual(rows[0]["ten_doi_che"], "Đồi đánh giá")
        self.assertEqual(rows[0]["weather_source"], "Nhập thủ công")
        self.assertEqual(rows[0]["risk"], 1)
        self.assertEqual(rows[0]["conclusion"], "Kết luận kiểm thử")
        self.assertEqual(rows[0]["recommendations"], "Khuyến nghị kiểm thử")
        self.assertEqual(database.danh_sach_danh_gia_nguy_co(other_user_id), [])
        with self.assertRaises(ValueError):
            database.luu_danh_gia_nguy_co(
                other_user_id, plot_id, details
            )

    def test_plot_and_history_are_private_and_linked_to_saved_forecast(self):
        user_one = database.tao_tai_khoan("Người dùng Một", "0912345678", "hash-one")
        user_two = database.tao_tai_khoan("Người dùng Hai", "0987654321", "hash-two")
        plot_id = database.luu_doi_che(
            user_one,
            None,
            {
                "ten": "Đồi thử",
                "dia_chi": "Thái Nguyên",
                "area_m2": 1200,
                "latitude": 21.5,
                "longitude": 105.7,
                "update_cycle": "weekly",
            },
        )
        self.assertEqual([row["id"] for row in database.danh_sach_doi_che(user_one)], [plot_id])
        self.assertEqual(database.danh_sach_doi_che(user_two), [])
        with self.assertRaises(ValueError):
            database.luu_doi_che(
                user_two,
                plot_id,
                {
                    "ten": "Không được sửa",
                    "dia_chi": "",
                    "area_m2": 1,
                    "latitude": 0,
                    "longitude": 0,
                    "update_cycle": "weekly",
                },
            )

        forecast_date = date.today().isoformat()
        fetched_at = datetime.now().replace(microsecond=0)
        frame = pd.DataFrame(
            [
                {
                    "date": forecast_date,
                    "temperature_mean": 22.0,
                    "temperature_max": 27.0,
                    "temperature_min": 18.0,
                    "humidity": 80.0,
                    "rainfall": 1.5,
                    "risk": 2,
                }
            ]
        )
        forecast_ids = database.luu_du_bao(user_one, plot_id, frame, fetched_at)
        forecasts = database.danh_sach_du_bao(user_one, plot_id)
        self.assertEqual(len(forecasts), 1)
        self.assertEqual(forecasts[0]["risk"], 2)

        status_id = database.luu_tinh_trang(
            user_one,
            plot_id,
            None,
            {
                "observed_on": forecast_date,
                "growth_stage": "Đang ra búp và lá non",
                "bud_leaf_state": "Có",
                "enemies_status": "Không xác định",
                "enemy_types": "",
                "other_enemy": "",
            },
        )
        self.assertEqual(
            database.danh_sach_tinh_trang(user_one, plot_id)[0]["id"],
            status_id,
        )
        database.luu_tinh_trang(
            user_one,
            plot_id,
            status_id,
            {
                "observed_on": forecast_date,
                "growth_stage": "Lá trưởng thành",
                "bud_leaf_state": "Chưa xác định",
                "enemies_status": "Không xác định",
                "enemy_types": "",
                "other_enemy": "",
            },
        )
        self.assertEqual(
            database.danh_sach_tinh_trang(user_one, plot_id)[0]["growth_stage"],
            "Lá trưởng thành",
        )
        with self.assertRaises(ValueError):
            database.luu_tinh_trang(
                user_one,
                plot_id,
                None,
                {
                    "observed_on": "2999-01-01",
                    "growth_stage": "Chưa xác định",
                    "bud_leaf_state": "Chưa xác định",
                    "enemies_status": "Không xác định",
                    "enemy_types": "",
                    "other_enemy": "",
                },
            )
        with self.assertRaises(sqlite3.IntegrityError):
            with database.ket_noi() as conn:
                conn.execute(
                    """
                    INSERT INTO tinh_trang_doi_che (
                        owner_id, doi_che_id, observed_on, growth_stage, bud_leaf_state,
                        enemies_status, enemy_types, other_enemy, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_two,
                        plot_id,
                        forecast_date,
                        "Chưa xác định",
                        "Chưa xác định",
                        "Không xác định",
                        "",
                        "",
                        fetched_at.isoformat(),
                        fetched_at.isoformat(),
                    ),
                )

        log_id = database.them_nhat_ky_kiem_chung(
            user_one,
            plot_id,
            forecast_ids[0],
            "Không xác định",
            "Quan sát thử",
            b"test-image",
            "kiem-tra.png",
        )
        logs = database.danh_sach_nhat_ky_kiem_chung(user_one, plot_id)
        self.assertEqual(logs[0]["id"], log_id)
        self.assertEqual(logs[0]["risk"], 2)
        self.assertEqual(database.danh_sach_nhat_ky_kiem_chung(user_two), [])
        database.cap_nhat_nhat_ky_kiem_chung(
            user_one, log_id, "Chưa phát hiện", "Đã sửa", b"updated-image", "moi.png"
        )
        updated_log = database.danh_sach_nhat_ky_kiem_chung(user_one, plot_id)[0]
        self.assertEqual(updated_log["ket_qua"], "Chưa phát hiện")
        self.assertEqual(updated_log["ghi_chu"], "Đã sửa")
        self.assertTrue(
            database.tao_thong_bao(
                user_one, plot_id, "nguy_co_cao", "Thông báo thử", "test:1"
            )
        )
        self.assertFalse(
            database.tao_thong_bao(
                user_one, plot_id, "nguy_co_cao", "Thông báo lặp", "test:1"
            )
        )
        self.assertEqual(database.danh_sach_thong_bao(user_two), [])
        with self.assertRaises(ValueError):
            database.xoa_doi_che(user_one, plot_id)

    def test_legacy_rows_remain_unowned_and_unchanged(self):
        database.DB_PATH = Path(self.temp_dir.name) / "legacy.db"
        connection = sqlite3.connect(database.DB_PATH)
        connection.executescript(
            """
            CREATE TABLE doi_che (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ten TEXT NOT NULL,
                dia_chi TEXT,
                dien_tich REAL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL
            );
            CREATE TABLE nhat_ky (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doi_che_id INTEGER NOT NULL,
                ngay TEXT NOT NULL,
                ket_qua TEXT NOT NULL
            );
            INSERT INTO doi_che (ten, dia_chi, dien_tich, latitude, longitude)
            VALUES ('Đồi cũ', 'Thái Nguyên', 2, 21.5, 105.7);
            INSERT INTO nhat_ky (doi_che_id, ngay, ket_qua)
            VALUES (1, '2025-01-01', 'Không xác định');
            """
        )
        connection.commit()
        connection.close()

        database.tao_bang()
        user_id = database.tao_tai_khoan("Tài khoản mới", "0900000000", "hash")
        self.assertEqual(database.danh_sach_doi_che(user_id), [])
        with database.ket_noi() as conn:
            plot = conn.execute("SELECT ten, owner_id FROM doi_che WHERE id = 1").fetchone()
            log = conn.execute("SELECT ngay, ket_qua, owner_id FROM nhat_ky WHERE id = 1").fetchone()
        self.assertEqual((plot["ten"], plot["owner_id"]), ("Đồi cũ", None))
        self.assertEqual((log["ngay"], log["ket_qua"], log["owner_id"]), ("2025-01-01", "Không xác định", None))


if __name__ == "__main__":
    unittest.main()
