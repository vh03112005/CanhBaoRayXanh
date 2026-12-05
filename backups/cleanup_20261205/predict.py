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

# Kiem tra mo hinh
if __name__ == "__main__":
    print("Nhan du doan:", du_doan(27, 85, 2))