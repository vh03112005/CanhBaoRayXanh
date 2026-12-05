import math
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path

DB_PATH = Path(os.environ.get("RAY_XANH_DB", Path(__file__).parent / "ray_xanh.db"))


class _ClosingConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def ket_noi():
    conn = sqlite3.connect(DB_PATH, timeout=30, factory=_ClosingConnection)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def _cot_hien_co(conn, table_name):
    return {row["name"] for row in conn.execute(f'PRAGMA table_info("{table_name}")')}


def _bo_sung_cot(conn, table_name, columns):
    current_columns = _cot_hien_co(conn, table_name)
    for column, sql_type in columns.items():
        if column not in current_columns:
            conn.execute(f'ALTER TABLE "{table_name}" ADD COLUMN "{column}" {sql_type}')


def _can_sao_luu_truoc_di_tru():
    if not DB_PATH.exists() or DB_PATH.stat().st_size == 0:
        return
    expected_tables = {
        "users",
        "doi_che",
        "tinh_trang_doi_che",
        "weather_history",
        "forecast_history",
        "user_settings",
        "notifications",
        "nhat_ky",
    }
    expected_columns = {
        "doi_che": {"owner_id", "area_m2", "registered_at", "update_cycle"},
        "nhat_ky": {"owner_id", "forecast_id", "weather_id", "image_blob", "image_name"},
    }
    source = sqlite3.connect(DB_PATH)
    try:
        tables = {
            row[0]
            for row in source.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        needs_backup = not expected_tables.issubset(tables)
        if not needs_backup:
            for table, columns in expected_columns.items():
                existing = {
                    row[1] for row in source.execute(f'PRAGMA table_info("{table}")')
                }
                if not columns.issubset(existing):
                    needs_backup = True
                    break
    finally:
        source.close()
    if not needs_backup:
        return

    backup_path = DB_PATH.with_name(
        f"{DB_PATH.name}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
    )
    source = sqlite3.connect(DB_PATH)
    backup = sqlite3.connect(backup_path)
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()


def tao_bang():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    _can_sao_luu_truoc_di_tru()
    with ket_noi() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS doi_che (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ten TEXT NOT NULL,
                dia_chi TEXT,
                dien_tich REAL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                owner_id INTEGER,
                area_m2 REAL,
                registered_at TEXT,
                update_cycle TEXT NOT NULL DEFAULT 'weekly',
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS tinh_trang_doi_che (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                doi_che_id INTEGER NOT NULL,
                observed_on TEXT NOT NULL,
                growth_stage TEXT NOT NULL,
                bud_leaf_state TEXT NOT NULL,
                enemies_status TEXT NOT NULL,
                enemy_types TEXT NOT NULL DEFAULT '',
                other_enemy TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE RESTRICT,
                FOREIGN KEY (doi_che_id) REFERENCES doi_che(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS weather_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                doi_che_id INTEGER NOT NULL,
                forecast_date TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                temperature_mean REAL,
                temperature_max REAL,
                temperature_min REAL,
                humidity REAL,
                rainfall REAL,
                UNIQUE (doi_che_id, forecast_date, fetched_at),
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE RESTRICT,
                FOREIGN KEY (doi_che_id) REFERENCES doi_che(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS forecast_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                doi_che_id INTEGER NOT NULL,
                weather_id INTEGER NOT NULL,
                forecast_date TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                risk INTEGER NOT NULL CHECK (risk IN (0, 1, 2)),
                UNIQUE (doi_che_id, forecast_date, fetched_at),
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE RESTRICT,
                FOREIGN KEY (doi_che_id) REFERENCES doi_che(id) ON DELETE RESTRICT,
                FOREIGN KEY (weather_id) REFERENCES weather_history(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS risk_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                doi_che_id INTEGER NOT NULL,
                assessed_at TEXT NOT NULL,
                weather_source TEXT NOT NULL,
                weather_date TEXT NOT NULL,
                weather_fetched_at TEXT,
                temperature_mean REAL NOT NULL,
                humidity REAL NOT NULL,
                rainfall REAL NOT NULL,
                growth_stage TEXT NOT NULL,
                bud_leaf_state TEXT NOT NULL,
                enemies_status TEXT NOT NULL,
                enemy_types TEXT NOT NULL DEFAULT '',
                other_enemy TEXT NOT NULL DEFAULT '',
                risk INTEGER NOT NULL CHECK (risk IN (0, 1, 2)),
                conclusion TEXT NOT NULL,
                recommendations TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE RESTRICT,
                FOREIGN KEY (doi_che_id) REFERENCES doi_che(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                default_plot_id INTEGER,
                onboarding_complete INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (default_plot_id) REFERENCES doi_che(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                doi_che_id INTEGER,
                notification_type TEXT NOT NULL,
                message TEXT NOT NULL,
                dedupe_key TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                read_at TEXT,
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE RESTRICT,
                FOREIGN KEY (doi_che_id) REFERENCES doi_che(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS nhat_ky (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doi_che_id INTEGER NOT NULL,
                ngay TEXT NOT NULL,
                giai_doan TEXT,
                thien_dich TEXT,
                loai_thien_dich TEXT,
                phong_tru TEXT,
                cham_soc TEXT,
                nhiet_do REAL,
                do_am REAL,
                luong_mua REAL,
                nguy_co TEXT,
                ket_qua TEXT NOT NULL,
                ghi_chu TEXT,
                tinh_trang_bup_la TEXT,
                owner_id INTEGER,
                forecast_id INTEGER,
                weather_id INTEGER,
                image_blob BLOB,
                image_name TEXT,
                created_at TEXT
            );
            """
        )

        _bo_sung_cot(
            conn,
            "doi_che",
            {
                "owner_id": "INTEGER",
                "area_m2": "REAL",
                "registered_at": "TEXT",
                "update_cycle": "TEXT NOT NULL DEFAULT 'weekly'",
            },
        )
        _bo_sung_cot(
            conn,
            "nhat_ky",
            {
                "giai_doan": "TEXT",
                "thien_dich": "TEXT",
                "loai_thien_dich": "TEXT",
                "phong_tru": "TEXT",
                "cham_soc": "TEXT",
                "nhiet_do": "REAL",
                "do_am": "REAL",
                "luong_mua": "REAL",
                "nguy_co": "TEXT",
                "tinh_trang_bup_la": "TEXT",
                "owner_id": "INTEGER",
                "forecast_id": "INTEGER",
                "weather_id": "INTEGER",
                "image_blob": "BLOB",
                "image_name": "TEXT",
                "created_at": "TEXT",
            },
        )

        conn.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_plot_owner ON doi_che(owner_id, ten);
            CREATE INDEX IF NOT EXISTS idx_status_owner_date
                ON tinh_trang_doi_che(owner_id, doi_che_id, observed_on DESC);
            CREATE INDEX IF NOT EXISTS idx_weather_owner_date
                ON weather_history(owner_id, doi_che_id, forecast_date DESC);
            CREATE INDEX IF NOT EXISTS idx_forecast_owner_date
                ON forecast_history(owner_id, doi_che_id, forecast_date DESC);
            CREATE INDEX IF NOT EXISTS idx_assessment_owner_date
                ON risk_assessments(owner_id, doi_che_id, assessed_at DESC);
            CREATE INDEX IF NOT EXISTS idx_log_owner_date
                ON nhat_ky(owner_id, doi_che_id, ngay DESC);
            CREATE INDEX IF NOT EXISTS idx_notification_owner
                ON notifications(owner_id, read_at, created_at DESC);

            CREATE TRIGGER IF NOT EXISTS trg_plot_owner_insert
            BEFORE INSERT ON doi_che
            WHEN NEW.owner_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM users WHERE id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Tài khoản không tồn tại'); END;

            CREATE TRIGGER IF NOT EXISTS trg_plot_owner_update
            BEFORE UPDATE OF owner_id ON doi_che
            WHEN NEW.owner_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM users WHERE id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Tài khoản không tồn tại'); END;

            CREATE TRIGGER IF NOT EXISTS trg_status_owner_insert
            BEFORE INSERT ON tinh_trang_doi_che
            WHEN NOT EXISTS (
                SELECT 1 FROM doi_che WHERE id = NEW.doi_che_id AND owner_id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Đồi chè không thuộc tài khoản'); END;

            CREATE TRIGGER IF NOT EXISTS trg_status_owner_update
            BEFORE UPDATE OF owner_id, doi_che_id ON tinh_trang_doi_che
            WHEN NOT EXISTS (
                SELECT 1 FROM doi_che WHERE id = NEW.doi_che_id AND owner_id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Đồi chè không thuộc tài khoản'); END;

            CREATE TRIGGER IF NOT EXISTS trg_weather_owner_insert
            BEFORE INSERT ON weather_history
            WHEN NOT EXISTS (
                SELECT 1 FROM doi_che WHERE id = NEW.doi_che_id AND owner_id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Đồi chè không thuộc tài khoản'); END;

            CREATE TRIGGER IF NOT EXISTS trg_forecast_owner_insert
            BEFORE INSERT ON forecast_history
            WHEN NOT EXISTS (
                SELECT 1 FROM doi_che WHERE id = NEW.doi_che_id AND owner_id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Đồi chè không thuộc tài khoản'); END;

            CREATE TRIGGER IF NOT EXISTS trg_log_owner_insert
            BEFORE INSERT ON nhat_ky
            WHEN NEW.owner_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM doi_che WHERE id = NEW.doi_che_id AND owner_id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Đồi chè không thuộc tài khoản'); END;

            CREATE TRIGGER IF NOT EXISTS trg_notification_owner_insert
            BEFORE INSERT ON notifications
            WHEN NEW.doi_che_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM doi_che WHERE id = NEW.doi_che_id AND owner_id = NEW.owner_id
            )
            BEGIN SELECT RAISE(ABORT, 'Đồi chè không thuộc tài khoản'); END;
            """
        )
        conn.commit()


def _rows(conn, query, params=()):
    return [dict(row) for row in conn.execute(query, params).fetchall()]


def tao_tai_khoan(full_name, phone, password_hash):
    with ket_noi() as conn:
        cursor = conn.execute(
            "INSERT INTO users (full_name, phone, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (full_name, phone, password_hash, datetime.now().isoformat(timespec="seconds")),
        )
        user_id = cursor.lastrowid
        conn.execute("INSERT INTO user_settings (user_id) VALUES (?)", (user_id,))
        return user_id


def lay_tai_khoan_theo_dien_thoai(phone):
    with ket_noi() as conn:
        row = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
        return dict(row) if row else None


def lay_tai_khoan(user_id):
    with ket_noi() as conn:
        row = conn.execute(
            "SELECT id, full_name, phone, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def cap_nhat_ten_tai_khoan(user_id, full_name):
    with ket_noi() as conn:
        cursor = conn.execute(
            "UPDATE users SET full_name = ? WHERE id = ?",
            (full_name, user_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy tài khoản.")


def cap_nhat_mat_khau(user_id, password_hash):
    with ket_noi() as conn:
        cursor = conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (password_hash, user_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy tài khoản.")


def lay_cai_dat(user_id):
    with ket_noi() as conn:
        row = conn.execute(
            "SELECT * FROM user_settings WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def cap_nhat_cai_dat(user_id, *, plot_id=None, onboarding_complete=None):
    with ket_noi() as conn:
        conn.execute("INSERT OR IGNORE INTO user_settings (user_id) VALUES (?)", (user_id,))
        if plot_id is not None:
            _kiem_tra_so_huu(conn, user_id, plot_id)
            conn.execute(
                "UPDATE user_settings SET default_plot_id = ? WHERE user_id = ?",
                (plot_id, user_id),
            )
        if onboarding_complete is not None:
            conn.execute(
                "UPDATE user_settings SET onboarding_complete = ? WHERE user_id = ?",
                (int(onboarding_complete), user_id),
            )


def _kiem_tra_so_huu(conn, user_id, plot_id):
    row = conn.execute(
        "SELECT id FROM doi_che WHERE id = ? AND owner_id = ?",
        (plot_id, user_id),
    ).fetchone()
    if not row:
        raise ValueError("Không tìm thấy đồi chè thuộc tài khoản này.")


def danh_sach_doi_che(user_id):
    with ket_noi() as conn:
        return _rows(
            conn,
            """
            SELECT id, ten, dia_chi, area_m2, latitude, longitude, registered_at, update_cycle
            FROM doi_che
            WHERE owner_id = ?
            ORDER BY ten COLLATE NOCASE
            """,
            (user_id,),
        )


def luu_doi_che(user_id, plot_id, details):
    now = datetime.now().isoformat(timespec="seconds")
    with ket_noi() as conn:
        if plot_id is None:
            cursor = conn.execute(
                """
                INSERT INTO doi_che (
                    ten, dia_chi, area_m2, latitude, longitude, owner_id, registered_at, update_cycle
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    details["ten"],
                    details["dia_chi"],
                    details["area_m2"],
                    details["latitude"],
                    details["longitude"],
                    user_id,
                    now,
                    details["update_cycle"],
                ),
            )
            return cursor.lastrowid
        _kiem_tra_so_huu(conn, user_id, plot_id)
        cursor = conn.execute(
            """
            UPDATE doi_che SET
                ten = ?, dia_chi = ?, area_m2 = ?, latitude = ?, longitude = ?, update_cycle = ?
            WHERE id = ? AND owner_id = ?
            """,
            (
                details["ten"],
                details["dia_chi"],
                details["area_m2"],
                details["latitude"],
                details["longitude"],
                details["update_cycle"],
                plot_id,
                user_id,
            ),
        )
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy đồi chè thuộc tài khoản này.")
        return plot_id


def xoa_doi_che(user_id, plot_id):
    with ket_noi() as conn:
        _kiem_tra_so_huu(conn, user_id, plot_id)
        linked_tables = (
            "tinh_trang_doi_che",
            "weather_history",
            "forecast_history",
            "risk_assessments",
            "nhat_ky",
            "notifications",
        )
        for table in linked_tables:
            row = conn.execute(
                f"SELECT 1 FROM {table} WHERE doi_che_id = ? LIMIT 1",
                (plot_id,),
            ).fetchone()
            if row:
                raise ValueError("Không thể xóa đồi chè đã có dữ liệu lịch sử.")
        conn.execute("DELETE FROM doi_che WHERE id = ? AND owner_id = ?", (plot_id, user_id))


def luu_du_bao(user_id, plot_id, forecast_df, fetched_at):
    fetched_value = fetched_at.isoformat(timespec="seconds")
    inserted_ids = []
    with ket_noi() as conn:
        _kiem_tra_so_huu(conn, user_id, plot_id)
        for row in forecast_df.to_dict(orient="records"):
            forecast_date = str(row["date"])[:10]
            conn.execute(
                """
                INSERT OR IGNORE INTO weather_history (
                    owner_id, doi_che_id, forecast_date, fetched_at,
                    temperature_mean, temperature_max, temperature_min, humidity, rainfall
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    plot_id,
                    forecast_date,
                    fetched_value,
                    _nullable_number(row.get("temperature_mean")),
                    _nullable_number(row.get("temperature_max")),
                    _nullable_number(row.get("temperature_min")),
                    _nullable_number(row.get("humidity")),
                    _nullable_number(row.get("rainfall")),
                ),
            )
            weather_row = conn.execute(
                """
                SELECT id FROM weather_history
                WHERE owner_id = ? AND doi_che_id = ? AND forecast_date = ? AND fetched_at = ?
                """,
                (user_id, plot_id, forecast_date, fetched_value),
            ).fetchone()
            if not weather_row:
                raise RuntimeError("Không thể lưu bản ghi thời tiết.")
            conn.execute(
                """
                INSERT OR IGNORE INTO forecast_history (
                    owner_id, doi_che_id, weather_id, forecast_date, fetched_at, risk
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    plot_id,
                    weather_row["id"],
                    forecast_date,
                    fetched_value,
                    int(row["risk"]),
                ),
            )
            forecast_row = conn.execute(
                """
                SELECT id FROM forecast_history
                WHERE owner_id = ? AND doi_che_id = ? AND forecast_date = ? AND fetched_at = ?
                """,
                (user_id, plot_id, forecast_date, fetched_value),
            ).fetchone()
            inserted_ids.append(forecast_row["id"])
    return inserted_ids


def _nullable_number(value):
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def danh_sach_du_bao(user_id, plot_id, start_date=None, end_date=None):
    query = """
        SELECT f.*, w.temperature_mean, w.temperature_max, w.temperature_min,
               w.humidity, w.rainfall, w.id AS weather_id
        FROM forecast_history AS f
        JOIN weather_history AS w ON w.id = f.weather_id
        WHERE f.owner_id = ? AND f.doi_che_id = ?
    """
    params = [user_id, plot_id]
    if start_date:
        query += " AND f.forecast_date >= ?"
        params.append(str(start_date))
    if end_date:
        query += " AND f.forecast_date <= ?"
        params.append(str(end_date))
    query += " ORDER BY f.forecast_date DESC, f.fetched_at DESC"
    with ket_noi() as conn:
        return _rows(conn, query, params)


def lay_du_bao_theo_ngay(user_id, plot_id, forecast_id):
    with ket_noi() as conn:
        row = conn.execute(
            """
            SELECT f.*, w.id AS weather_id, w.temperature_mean, w.temperature_max,
                   w.temperature_min, w.humidity, w.rainfall
            FROM forecast_history AS f
            JOIN weather_history AS w ON w.id = f.weather_id
            WHERE f.id = ? AND f.owner_id = ? AND f.doi_che_id = ?
            """,
            (forecast_id, user_id, plot_id),
        ).fetchone()
        return dict(row) if row else None


def luu_danh_gia_nguy_co(user_id, plot_id, details):
    source = details["weather_source"]
    if source not in {"Open-Meteo", "Nhập thủ công"}:
        raise ValueError("Nguồn dữ liệu thời tiết không hợp lệ.")
    try:
        risk = int(details["risk"])
        temperature = float(details["temperature_mean"])
        humidity = float(details["humidity"])
        rainfall = float(details["rainfall"])
    except (TypeError, ValueError) as exc:
        raise ValueError("Dữ liệu đánh giá không hợp lệ.") from exc
    if risk not in (0, 1, 2):
        raise ValueError("Mức nguy cơ không hợp lệ.")
    if not all(math.isfinite(value) for value in (temperature, humidity, rainfall)):
        raise ValueError("Các giá trị thời tiết phải là số hữu hạn.")
    if not 0 <= humidity <= 100 or rainfall < 0:
        raise ValueError("Độ ẩm hoặc lượng mưa nằm ngoài giới hạn hợp lệ.")

    assessed_at = details.get("assessed_at") or datetime.now().isoformat(timespec="seconds")
    values = (
        user_id,
        plot_id,
        assessed_at,
        source,
        details["weather_date"],
        details.get("weather_fetched_at"),
        temperature,
        humidity,
        rainfall,
        details["growth_stage"],
        details["bud_leaf_state"],
        details["enemies_status"],
        details.get("enemy_types", ""),
        details.get("other_enemy", ""),
        risk,
        details["conclusion"],
        details["recommendations"],
    )
    with ket_noi() as conn:
        _kiem_tra_so_huu(conn, user_id, plot_id)
        cursor = conn.execute(
            """
            INSERT INTO risk_assessments (
                owner_id, doi_che_id, assessed_at, weather_source, weather_date,
                weather_fetched_at, temperature_mean, humidity, rainfall,
                growth_stage, bud_leaf_state, enemies_status, enemy_types, other_enemy,
                risk, conclusion, recommendations
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            values,
        )
        return cursor.lastrowid


def danh_sach_danh_gia_nguy_co(
    user_id, plot_id=None, start_at=None, end_before=None
):
    query = """
        SELECT a.*, d.ten AS ten_doi_che
        FROM risk_assessments AS a
        JOIN doi_che AS d ON d.id = a.doi_che_id
        WHERE a.owner_id = ?
    """
    params = [user_id]
    if plot_id is not None:
        query += " AND a.doi_che_id = ?"
        params.append(plot_id)
    if start_at:
        query += " AND substr(a.assessed_at, 1, 10) >= ?"
        params.append(str(start_at)[:10])
    if end_before:
        query += " AND substr(a.assessed_at, 1, 10) < ?"
        params.append(str(end_before)[:10])
    query += " ORDER BY a.assessed_at DESC, a.id DESC"
    with ket_noi() as conn:
        return _rows(conn, query, params)


def luu_tinh_trang(user_id, plot_id, status_id, details):
    _validate_date_not_future(details["observed_on"])
    now = datetime.now().isoformat(timespec="seconds")
    with ket_noi() as conn:
        _kiem_tra_so_huu(conn, user_id, plot_id)
        values = (
            details["observed_on"],
            details["growth_stage"],
            details["bud_leaf_state"],
            details["enemies_status"],
            details["enemy_types"],
            details["other_enemy"],
        )
        if status_id is None:
            cursor = conn.execute(
                """
                INSERT INTO tinh_trang_doi_che (
                    owner_id, doi_che_id, observed_on, growth_stage, bud_leaf_state,
                    enemies_status, enemy_types, other_enemy, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, plot_id, *values, now, now),
            )
            return cursor.lastrowid
        cursor = conn.execute(
            """
            UPDATE tinh_trang_doi_che SET
                observed_on = ?, growth_stage = ?, bud_leaf_state = ?,
                enemies_status = ?, enemy_types = ?, other_enemy = ?, updated_at = ?
            WHERE id = ? AND owner_id = ? AND doi_che_id = ?
            """,
            (*values, now, status_id, user_id, plot_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy lần cập nhật thuộc đồi chè này.")
        return status_id


def danh_sach_tinh_trang(user_id, plot_id, start_date=None, end_date=None):
    query = """
        SELECT s.*, d.ten AS ten_doi_che
        FROM tinh_trang_doi_che AS s
        JOIN doi_che AS d ON d.id = s.doi_che_id
        WHERE s.owner_id = ? AND s.doi_che_id = ?
    """
    params = [user_id, plot_id]
    if start_date:
        query += " AND s.observed_on >= ?"
        params.append(str(start_date))
    if end_date:
        query += " AND s.observed_on <= ?"
        params.append(str(end_date))
    query += " ORDER BY s.observed_on DESC, s.id DESC"
    with ket_noi() as conn:
        return _rows(conn, query, params)


def lay_tinh_trang(user_id, plot_id, status_id):
    with ket_noi() as conn:
        row = conn.execute(
            """
            SELECT * FROM tinh_trang_doi_che
            WHERE id = ? AND owner_id = ? AND doi_che_id = ?
            """,
            (status_id, user_id, plot_id),
        ).fetchone()
        return dict(row) if row else None


def xoa_tinh_trang(user_id, plot_id, status_id):
    with ket_noi() as conn:
        cursor = conn.execute(
            """
            DELETE FROM tinh_trang_doi_che
            WHERE id = ? AND owner_id = ? AND doi_che_id = ?
            """,
            (status_id, user_id, plot_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy lần cập nhật thuộc đồi chè này.")


def them_nhat_ky_kiem_chung(user_id, plot_id, forecast_id, result, note, image_blob, image_name):
    with ket_noi() as conn:
        forecast = conn.execute(
            """
            SELECT id, forecast_date, weather_id
            FROM forecast_history
            WHERE id = ? AND owner_id = ? AND doi_che_id = ?
            """,
            (forecast_id, user_id, plot_id),
        ).fetchone()
        if not forecast:
            raise ValueError("Cảnh báo đã chọn không thuộc đồi chè này.")
        cursor = conn.execute(
            """
            INSERT INTO nhat_ky (
                doi_che_id, ngay, ket_qua, ghi_chu, owner_id,
                forecast_id, weather_id, image_blob, image_name, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                plot_id,
                forecast["forecast_date"],
                result,
                note,
                user_id,
                forecast_id,
                forecast["weather_id"],
                image_blob,
                image_name,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        return cursor.lastrowid


def danh_sach_nhat_ky_kiem_chung(user_id, plot_id=None, start_date=None, end_date=None):
    query = """
        SELECT n.id, n.doi_che_id, n.ngay, n.ket_qua, n.ghi_chu, n.image_blob,
               n.image_name, n.forecast_id, f.risk, f.fetched_at,
               w.temperature_mean, w.humidity, w.rainfall, d.ten AS ten_doi_che
        FROM nhat_ky AS n
        JOIN doi_che AS d ON d.id = n.doi_che_id
        JOIN forecast_history AS f ON f.id = n.forecast_id
        JOIN weather_history AS w ON w.id = n.weather_id
        WHERE n.owner_id = ?
    """
    params = [user_id]
    if plot_id is not None:
        query += " AND n.doi_che_id = ?"
        params.append(plot_id)
    if start_date:
        query += " AND n.ngay >= ?"
        params.append(str(start_date))
    if end_date:
        query += " AND n.ngay <= ?"
        params.append(str(end_date))
    query += " ORDER BY n.ngay DESC, n.id DESC"
    with ket_noi() as conn:
        return _rows(conn, query, params)


def cap_nhat_nhat_ky_kiem_chung(user_id, log_id, result, note, image_blob, image_name):
    with ket_noi() as conn:
        cursor = conn.execute(
            """
            UPDATE nhat_ky SET ket_qua = ?, ghi_chu = ?, image_blob = ?, image_name = ?
            WHERE id = ? AND owner_id = ?
            """,
            (result, note, image_blob, image_name, log_id, user_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy nhật ký thuộc tài khoản này.")


def xoa_nhat_ky_kiem_chung(user_id, log_id):
    with ket_noi() as conn:
        cursor = conn.execute(
            "DELETE FROM nhat_ky WHERE id = ? AND owner_id = ?",
            (log_id, user_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Không tìm thấy nhật ký thuộc tài khoản này.")


def tao_thong_bao(user_id, plot_id, notification_type, message, dedupe_key):
    with ket_noi() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO notifications (
                owner_id, doi_che_id, notification_type, message, dedupe_key, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                plot_id,
                notification_type,
                message,
                dedupe_key,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        return cursor.rowcount == 1


def danh_sach_thong_bao(user_id):
    with ket_noi() as conn:
        return _rows(
            conn,
            """
            SELECT n.*, d.ten AS ten_doi_che
            FROM notifications AS n
            LEFT JOIN doi_che AS d ON d.id = n.doi_che_id
            WHERE n.owner_id = ?
            ORDER BY n.created_at DESC
            """,
            (user_id,),
        )


def danh_dau_thong_bao_da_doc(user_id, notification_id=None):
    now = datetime.now().isoformat(timespec="seconds")
    with ket_noi() as conn:
        if notification_id is None:
            conn.execute(
                "UPDATE notifications SET read_at = ? WHERE owner_id = ? AND read_at IS NULL",
                (now, user_id),
            )
        else:
            conn.execute(
                "UPDATE notifications SET read_at = ? WHERE id = ? AND owner_id = ?",
                (now, notification_id, user_id),
            )


def lay_du_bao_moi_nhat_cho_ngay(user_id, plot_id, forecast_date):
    with ket_noi() as conn:
        row = conn.execute(
            """
            SELECT * FROM forecast_history
            WHERE owner_id = ? AND doi_che_id = ? AND forecast_date = ?
            ORDER BY fetched_at DESC LIMIT 1
            """,
            (user_id, plot_id, str(forecast_date)),
        ).fetchone()
        return dict(row) if row else None


def _validate_date_not_future(value):
    parsed = date.fromisoformat(str(value))
    if parsed > date.today():
        raise ValueError("Ngày quan sát không thể ở tương lai.")


if __name__ == "__main__":
    tao_bang()
    print("Cơ sở dữ liệu đã sẵn sàng.")
