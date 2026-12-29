import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

STEP = 20
STEP_SECONDS = 10

INPUTS = ["ambient", "coolant", "i_d", "i_q", "u_d", "u_q",
          "i_s", "u_s", "i_s2", "spd", "spd2", "spd_is2"]


def add_features(df):
    df = df.copy()
    df["i_s"] = np.sqrt(df["i_d"] ** 2 + df["i_q"] ** 2)
    df["u_s"] = np.sqrt(df["u_d"] ** 2 + df["u_q"] ** 2)
    df["i_s2"] = df["i_s"] ** 2 / 1e4
    df["spd"] = df["motor_speed"] / 1000
    df["spd2"] = df["spd"] ** 2
    df["spd_is2"] = df["spd"] * df["i_s2"]
    return df


def to_10s(df):
    df = add_features(df)
    df["step"] = df.groupby("profile_id").cumcount() // STEP
    cols = [c for c in INPUTS + ["pm"] if c in df.columns]
    return df.groupby(["profile_id", "step"])[cols].mean().reset_index()
def lowpass(x, tau_min):
    a = np.exp(-STEP_SECONDS / (tau_min * 60))
    x = np.column_stack([x, np.ones(len(x))])
    out = np.zeros_like(x)
    s = np.zeros(x.shape[1])
    for k in range(len(x)):
        out[k] = s
        s = a * s + (1 - a) * x[k]
    return out


class ThermalModel:
    def __init__(self, taus=(5, 20), start_tau=20, alpha=100):
        self.taus = taus
        self.start_tau = start_tau
        self.alpha = alpha
        self.margin = 0

    def _filtered(self, x):
        return np.hstack([lowpass(x, t) for t in self.taus])

    def _decay(self, n):
        a = np.exp(-STEP_SECONDS / (self.start_tau * 60))
        return a ** np.arange(n)

    def fit(self, profiles):
        F, Y = [], []
        for g in profiles:
            x = g[INPUTS].to_numpy()
            pm = g["pm"].to_numpy()
            F.append(self._filtered(x))
            Y.append(pm - self._decay(len(g)) * pm[0])
        F = np.vstack(F)
        scale = F.std(axis=0) + 1e-9
        ridge = Ridge(alpha=self.alpha, fit_intercept=False).fit(F / scale, np.concatenate(Y))
        self.coef = ridge.coef_ / scale
        return self

    def predict(self, g, start_temp):
        x = g[INPUTS].to_numpy()
        return self._decay(len(g)) * start_temp + self._filtered(x) @ self.coef

    def set_start_range(self, profiles):
        gap = pd.concat([g["pm"] - g["ambient"] for g in profiles])
        self.low = gap.min()
        self.high = gap.max()

    def estimate(self, g):
        ambient0 = g["ambient"].iloc[0]
        low = self.predict(g, ambient0 + self.low)
        high = self.predict(g, ambient0 + self.high)
        mid = (low + high) / 2
        return mid, low - self.margin, high + self.margin


def restart_segments(r, split, minutes=(30, 60, 90), min_left=20):
    segs = []
    per_min = 60 // STEP_SECONDS
    for pid, g in r[r["split"] == split].groupby("profile_id"):
        for m in minutes:
            start = m * per_min
            if len(g) < start + min_left * per_min:
                continue
            segs.append((pid, m, g.iloc[start:].reset_index(drop=True)))
    return segs
