"""Calibrate on midweek pairs only, fix the W threshold, and run the simulation check and power analysis.
Writes results/power.json. Never computes a statistic from real Fri->Mon pairs."""
import json
import numpy as np
import pandas as pd

from . import config as C
from . import weekend as W
from . import simulate as SIM
from .data import daily as get_daily


def regimes(asset, end_r2_inclusive=True):
    etf = pd.Timestamp(C.ETF_START[asset])
    cme = pd.Timestamp(C.CME_247_START)
    return {"pre": (pd.Timestamp(C.SAMPLE_START), etf - pd.Timedelta(days=1)),
            "etf": (etf, cme - pd.Timedelta(days=1)),
            "cme247": (cme, pd.Timestamp(C.SAMPLE_END))}


def midweek_only(asset):
    """Real midweek curve of the pre-ETF regime. Weekend pairs are removed before estimation."""
    d = get_daily(asset)
    y = np.log(d["rv"])
    a, b = regimes(asset)["pre"]
    pairs = W.build_pairs(d, y, start=a, end=b)
    pairs[W.WEEKEND] = pairs[W.WEEKEND].iloc[0:0]
    p, _ = W.estimate(pairs, n_boot=0)
    return {"rhobar": [float(p["rhobar1"]), float(p["rhobar2"]), float(p["rhobar3"])],
            "a": float(p["a"]), "b": float(p["b"])}


def w_threshold(a, b, L_from=3.0, L_to=2.5):
    """Rise in W equivalent to L falling from 3 to 2.5 on the midweek curve ln rho = a + b h."""
    return float(np.arctanh(np.exp(a + b * L_to)) - np.arctanh(np.exp(a + b * L_from)))


def eligible_weekends(asset):
    d = get_daily(asset)
    y = np.log(d["rv"])
    out = {}
    for name, (a, b) in regimes(asset).items():
        pairs = W.build_pairs(d, y, start=a, end=b)
        fri = d.index[(d.index.dayofweek == 4) & (d.index >= a) & (d.index + pd.Timedelta(days=3) <= b)]
        out[name] = {"calendar_weekends": int(len(fri)), "eligible_fri_mon": int(len(pairs[W.WEEKEND])),
                     "midweek_pairs": int(sum(len(pairs[k]) for k in W.TYPES if k != W.WEEKEND))}
    return out


def power(asset, params, delta_w, n_rep=200, n_boot=500, seed=7):
    d = get_daily(asset)
    reg = regimes(asset)
    rng = np.random.default_rng(seed)
    etf = reg["etf"][0]
    cme = reg["cme247"][0]
    out = {}
    for L_post in [3.0, 2.5, 2.0, 1.5, 1.0]:
        L_day = np.where(d.index < etf, 3.0, L_post)
        ys = SIM.simulate_y(d.index, L_day, params, n_rep, rng)
        recs = []
        for r in range(n_rep):
            res = SIM.run_rep(d, ys[r], reg, n_boot, rng)
            dec = SIM.decisions(res["pre"], res["etf"], delta_w)
            # regime 3 vs regime 2 with no change (L_post in both): used for the MDE
            p2, b2 = res["etf"]
            p3, b3 = res["cme247"]
            dec["sd_dW_32"] = np.nanstd(b3["W"] - b2["W"])
            dec["sd_dL_32"] = np.nanstd(b3["L"] - b2["L"])
            dec["undef_r3"] = W.undefined_share(b3)
            dec["L_r3"] = p3["L"]
            dec["W_r3"] = p3["W"]
            recs.append(dec)
        df = pd.DataFrame(recs)
        cover_pre = np.mean([(lo <= 3.0 <= hi) for lo, hi in df["L_pre_ci"]])
        cover_post = np.mean([(lo <= L_post <= hi) for lo, hi in df["L_post_ci"]])
        out[f"L_post={L_post}"] = {
            "power_L_supported": float(df["L_supported"].mean()),
            "power_W_supported": float(df["W_supported"].mean()),
            "rate_L_wrong": float(df["L_wrong"].mean()),
            "rate_W_wrong": float(df["W_wrong"].mean()),
            "mean_L_pre": float(np.nanmean(df["L_pre"])), "sd_L_pre": float(np.nanstd(df["L_pre"])),
            "mean_L_post": float(np.nanmean(df["L_post"])), "sd_L_post": float(np.nanstd(df["L_post"])),
            "median_L_post": float(np.nanmedian(df["L_post"])),
            "coverage_L_pre": float(cover_pre), "coverage_L_post": float(cover_post),
            "mean_W_pre": float(df["W_pre"].mean()), "mean_W_post": float(df["W_post"].mean()),
            "sd_dW": float(df["dW"].std()), "sd_dL": float(np.nanstd(df["dL"])),
            "mean_undef_pre": float(df["undef_pre"].mean()), "mean_undef_post": float(df["undef_post"].mean()),
            "regime3_mean_L": float(np.nanmean(df["L_r3"])), "regime3_sd_L": float(np.nanstd(df["L_r3"])),
            "regime3_mean_undef": float(df["undef_r3"].mean()),
            "regime3_sd_dW_vs_etf": float(df["sd_dW_32"].mean()),
            "regime3_sd_dL_vs_etf": float(np.nanmean(df["sd_dL_32"])),
            "regime3_sd_dW_vs_etf_across_reps": float((df["W_r3"] - df["W_post"]).std()),
        }
        print(L_post, json.dumps(out[f"L_post={L_post}"]), flush=True)
    return out


def main():
    report = {"note": "Calibrated on pre-ETF MIDWEEK pairs only; no real Fri->Mon statistic is used."}
    for asset in ["BTC", "ETH"]:
        mw = midweek_only(asset)
        params = SIM.calibrate(np.array(mw["rhobar"]))
        dw = w_threshold(mw["a"], mw["b"])
        # the threshold was frozen in config/PLAN before any weekend statistic; make sure it reproduces
        assert abs(dw - C.DELTA_W[asset]) < 5e-4, (asset, dw, C.DELTA_W[asset])
        report[asset] = {"midweek_pre": mw, "sim_params": params, "delta_W_equiv_3_to_2.5": dw,
                         "eligible": eligible_weekends(asset)}
        print(asset, json.dumps(report[asset]), flush=True)
    report["BTC"]["power"] = power("BTC", report["BTC"]["sim_params"], report["BTC"]["delta_W_equiv_3_to_2.5"])
    C.RESULTS.mkdir(exist_ok=True)
    (C.RESULTS / "power.json").write_text(json.dumps(report, indent=2, default=float))


if __name__ == "__main__":
    main()
