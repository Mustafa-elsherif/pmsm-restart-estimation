import numpy as np
import pandas as pd

INPUTS = ["u_d", "u_q", "i_d", "i_q", "motor_speed", "ambient", "coolant"]
TARGET = "pm"
SPANS_MIN = [1, 10, 30, 60]


def make_features(df):
    df = df.copy()
    df["i_s"] = np.sqrt(df["i_d"] ** 2 + df["i_q"] ** 2)
    df["u_s"] = np.sqrt(df["u_d"] ** 2 + df["u_q"] ** 2)

    cols = INPUTS + ["i_s", "u_s"]
    parts = [df[cols]]

    for m in SPANS_MIN:
        ewm = df.groupby("profile_id")[cols].transform(lambda x: x.ewm(span=m * 120).mean())
        ewm.columns = [f"{c}_ewm{m}" for c in cols]
        parts.append(ewm)

    return pd.concat(parts, axis=1)