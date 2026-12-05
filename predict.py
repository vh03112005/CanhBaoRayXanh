from pathlib import Path

import joblib
import pandas as pd

# Doc mo hinh da huan luyen
model = joblib.load(Path(__file__).parent / "ray_xanh_model.pkl")

# Ham du doan nguy co
def du_doan(nhiet_do, do_am, luong_mua):
    data = pd.DataFrame({
        "temperature_mean": [nhiet_do],
        "humidity": [do_am],
        "rainfall": [luong_mua]
    })

    result = model.predict(data)
    return int(result[0])


def du_doan_co_sinh_hoc(
    nhiet_do,
    do_am,
    luong_mua,
    *,
    growth_stage="Không xác định",
    bud_level="Không xác định",
    age_years=None,
    enemy_density="Không xác định",
):
    """Apply biological and weather hard rules after the Random Forest baseline."""
    baseline = du_doan(nhiet_do, do_am, luong_mua)
    has_bud = bud_level in {"Một số búp non", "Nhiều búp non"}
    favorable_weather = 20 <= nhiet_do <= 30 and do_am > 80
    adverse_cold_or_dry = nhiet_do < 15 or do_am < 60

    if (
        bud_level == "Không có hoặc rất ít"
        or growth_stage in {"Lá trưởng thành", "Vừa thu hoạch"}
    ):
        risk = 0
    elif has_bud and not favorable_weather:
        risk = 1
        if adverse_cold_or_dry:
            risk = 1
    elif has_bud and favorable_weather:
        if baseline >= 2:
            risk = 3
        else:
            risk = 2
        if (
            bud_level == "Nhiều búp non"
            and 24 <= nhiet_do <= 28
            and do_am >= 85
        ):
            risk = 4
    else:
        risk = min(max(baseline, 1), 3)

    if enemy_density in {"Cao", "Nhiều"}:
        risk = max(risk - 1, 0)
    if (
        age_years is not None
        and age_years >= 20
        and bud_level in {"Không có hoặc rất ít", "Một số búp non"}
    ):
        risk = max(risk - 1, 0)

    return int(risk)