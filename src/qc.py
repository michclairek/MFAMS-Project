"""Data-quality report: timestamp units, duplicates, gaps, price sanity, Coinbase cross-check.
Writes results/data_quality.json and prints a summary. Computes no weekend statistics."""
import json
import numpy as np
import pandas as pd

from . import config as C
from .load import load_symbol, gap_report, coinbase_sample


def coinbase_check(bars, asset):
    cb = coinbase_sample(asset)
    if cb is None:
        return None
    out = {}
    for month, g in cb.groupby(cb.index.strftime("%Y-%m")):
        b = bars.loc[g.index.min():g.index.max()]
        b = b[~b["missing"]]
        j = g[["close"]].join(b[["close"]], how="inner", lsuffix="_cb", rsuffix="_bn")
        if len(j) < 1000:
            continue
        r = np.log(j).diff().dropna()
        # 5-minute returns on the common grid; daily sums of squares (UTC days) for a level check
        rv = (r ** 2).groupby(r.index.date).sum()
        rv = rv[(r.groupby(r.index.date).size() > 250).values]
        out[month] = {
            "common_bars": int(len(j)),
            "coinbase_bars_present_share": round(len(g) / (len(pd.date_range(g.index.min(), g.index.max(), freq="5min"))), 4),
            "median_abs_price_gap_bp": round(float((np.log(j.close_cb / j.close_bn)).abs().median() * 1e4), 2),
            "corr_5min_returns": round(float(r.corr().iloc[0, 1]), 3),
            "corr_daily_log_rv": round(float(np.log(rv).corr().iloc[0, 1]), 3),
            "mean_rv_ratio_cb_over_bn": round(float((rv.close_cb / rv.close_bn).mean()), 3),
        }
    return out


def main():
    report = {}
    for asset, symbol in C.ASSETS.items():
        bars, qc = load_symbol(symbol)
        units = qc.pop("units")
        first_us = min((k for k, v in units.items() if v == "us"), default=None)
        qc["unit_summary"] = {"ms_files": sum(v == "ms" for v in units.values()),
                              "us_files": sum(v == "us" for v in units.values()),
                              "mixed_files": sum(v == "mixed" for v in units.values()),
                              "first_microsecond_file": first_us}
        miss, runs = gap_report(bars)
        qc["ny_days_in_sample"] = int(len(miss))
        qc["ny_days_with_any_missing"] = int((miss > 0).sum())
        qc["ny_days_dropped_over_threshold"] = int((miss > C.MAX_MISSING_BARS).sum())
        qc["dropped_days"] = [str(d) for d in miss[miss > C.MAX_MISSING_BARS].index]
        qc["longest_gaps_utc_start_minutes"] = [[str(t), m] for t, m in runs]
        qc["coinbase_check"] = coinbase_check(bars, asset)
        report[symbol] = qc
    C.RESULTS.mkdir(exist_ok=True)
    (C.RESULTS / "data_quality.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
