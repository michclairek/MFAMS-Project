"""Simulation check and power analysis (PLAN.md 7.4 and amendment A).

Model for daily log-RV on every calendar day d:
    y_d = S_d + F_d + e_d
    S: AR(1) per calendar day, phi_S = 0.995 (slow level swings)
    F: AR(1) in *effective* time: a weekday step counts 1, each of Fri->Sat, Sat->Sun, Sun->Mon
       counts L/3, so the Fri->Mon step totals L
    e: i.i.d. normal measurement noise
Calibration uses only the real midweek carryover curve (rhobar at h = 1, 2, 3) of the first regime.
"""
import numpy as np
import pandas as pd

from . import config as C
from . import weekend as W

PHI_S = 0.995


# ---------- analytic midweek curve (stationary case, L = 3) for calibration ----------
def analytic_curve(phi_f, s_share, f_share, window=C.LEVEL_WINDOW):
    e_share = 1 - s_share - f_share
    lags = np.arange(0, window + 4)
    gam = s_share * PHI_S ** lags + f_share * phi_f ** lags + e_share * (lags == 0)
    pos = np.arange(-window, 4)                         # days relative to s
    G = gam[np.abs(pos[:, None] - pos[None, :])]
    m = np.where(pos < 0, 1.0 / window, 0.0)
    out = []
    for h in (1, 2, 3):
        u = (pos == 0) - m
        v = (pos == h) - m
        out.append(u @ G @ v / np.sqrt((u @ G @ u) * (v @ G @ v)))
    return np.array(out)


def calibrate(target):
    """Grid search for (phi_f, s_share, f_share) matching the three midweek correlations."""
    best = (np.inf, None)
    for phi in np.arange(0.05, 0.99, 0.02):
        for s in np.arange(0.0, 0.9, 0.02):
            for f in np.arange(0.01, 0.99 - s, 0.02):
                c = analytic_curve(phi, s, f)
                err = np.sum((c - target) ** 2)
                if err < best[0]:
                    best = (err, (phi, s, f, c))
    phi, s, f, c = best[1]
    return {"phi_f": float(phi), "s_share": float(s), "f_share": float(f),
            "e_share": float(1 - s - f), "fit": c.tolist(), "target": list(map(float, target)),
            "sse": float(best[0])}


# ---------- simulation on the real calendar ----------
def simulate_y(index, L_of_day, params, n_rep, rng):
    """y [n_rep, n_days]. L_of_day: array of the true L applying to the step d -> d+1."""
    n = len(index)
    dow = index.dayofweek.values
    step = np.where(np.isin(dow, [4, 5, 6]), L_of_day / 3.0, 1.0)  # Fri->Sat, Sat->Sun, Sun->Mon
    phi_f, s_sh, f_sh, e_sh = params["phi_f"], params["s_share"], params["f_share"], params["e_share"]
    S = np.empty((n_rep, n))
    F = np.empty((n_rep, n))
    S[:, 0] = rng.standard_normal(n_rep) * np.sqrt(s_sh)
    F[:, 0] = rng.standard_normal(n_rep) * np.sqrt(f_sh)
    zs = rng.standard_normal((n_rep, n))
    zf = rng.standard_normal((n_rep, n))
    for d in range(1, n):
        S[:, d] = PHI_S * S[:, d - 1] + np.sqrt(s_sh * (1 - PHI_S ** 2)) * zs[:, d]
        rf = phi_f ** step[d - 1]
        F[:, d] = rf * F[:, d - 1] + np.sqrt(f_sh * (1 - rf ** 2)) * zf[:, d]
    return S + F + np.sqrt(e_sh) * rng.standard_normal((n_rep, n))


def run_rep(daily, y, regimes, n_boot, rng):
    """Estimate each regime on one simulated series. Returns dict regime -> (point, boot)."""
    ys = pd.Series(y, index=daily.index)
    res = {}
    for name, (a, b) in regimes.items():
        pairs = W.build_pairs(daily, ys, start=a, end=b)
        res[name] = W.estimate(pairs, n_boot=n_boot, rng=rng)
    return res


def decisions(r_pre, r_post, delta_w):
    p0, b0 = r_pre
    p1, b1 = r_post
    dL = b1["L"] - b0["L"]
    dW = b1["W"] - b0["W"]
    lo_L, hi_L = W.ci(dL)
    lo_W, hi_W = W.ci(dW)
    return {"L_supported": hi_L < 0, "L_wrong": lo_L > -C.SMALLEST_FALL,
            "W_supported": lo_W > 0, "W_wrong": hi_W < delta_w,
            "dL": p1["L"] - p0["L"], "dW": p1["W"] - p0["W"],
            "L_pre": p0["L"], "L_post": p1["L"], "W_pre": p0["W"], "W_post": p1["W"],
            "L_pre_ci": W.ci(b0["L"]), "L_post_ci": W.ci(b1["L"]),
            "undef_pre": W.undefined_share(b0), "undef_post": W.undefined_share(b1),
            "sd_dL": np.nanstd(dL), "sd_dW": np.nanstd(dW)}
