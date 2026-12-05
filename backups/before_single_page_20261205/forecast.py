from weather import lay_thoi_tiet
from predict import du_doan

def du_bao_nguy_co(latitude=21.55, longitude=105.75):

    df = lay_thoi_tiet(latitude, longitude)

    df["risk"] = df.apply(
        lambda row: du_doan(
            row["temperature_mean"],
            row["humidity"],
            row["rainfall"]
        ),
        axis=1
    )

    df["risk_level"] = df["risk"].map({
        0: "Thap",
        1: "Trung binh",
        2: "Cao"
    })

    return df


if __name__ == "__main__":
    print(du_bao_nguy_co())