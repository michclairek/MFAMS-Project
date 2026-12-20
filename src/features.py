"""Daily measures from 5-minute bars: realized variance (total, US hours, other hours),
bipower variation, 30-minute RV (noise proxy) and volume, on New York or UTC calendar days."""
import numpy as np
import pandas as pd
import holidays

from . import config as C
from .load import load_symbol

US_OPEN, US_CLOSE = (9, 30), (16, 0)


def nyse_holidays(years=range(2017, 2028)):
    return {pd.Timestamp(d) for d in holidays.financial_holidays("NYSE", years=years)}


def daily_measures(bars, boundary="NY"):
    """bars: 5-minute grid (UTC index) with columns close, quote_volume, missing."""
    tz = C.TZ if boundary == "NY" else "UTC"
    local = bars.index.tz_convert(tz)
    day = pd.DatetimeIndex(local.date)  # naive local calendar date
    grid_n = pd.Series(1, index=bars.index).groupby(day).sum()
    miss_n = bars["missing"].groupby(day).sum()

    ok = bars[~bars["missing"]]
    r = np.log(ok["close"]).diff()
    r_prev = r.shift(1)
    lday = pd.DatetimeIndex(ok.index.tz_convert(tz).date)
    same_day_prev = pd.Series(lday, index=ok.index).shift(1).values == lday.values
    df = pd.DataFrame({"r2": r ** 2,
                       "bp": np.where(same_day_prev, (r.abs() * r_prev.abs()).values, np.nan),
                       "qv": ok["quote_volume"]}, index=ok.index)
    df["day"] = lday
    loc = ok.index.tz_convert(C.TZ)
    mins = loc.hour * 60 + loc.minute
    in_us = (mins >= US_OPEN[0] * 60 + US_OPEN[1]) & (mins < US_CLOSE[0] * 60 + US_CLOSE[1])
    df["us"] = in_us
    g = df.groupby("day")
    out = pd.DataFrame({
        "rv": g["r2"].sum(),
        "n_ret": g["r2"].count(),
        "bp_sum": g["bp"].sum(),
        "bp_n": g["bp"].count(),
        "qvol": g["qv"].sum(),
        "rv_us": df[df.us].groupby("day")["r2"].sum(),
        "rv_other": df[~df.us].groupby("day")["r2"].sum(),
    })
    # 30-minute RV (microstructure-noise proxy): last available close in each 30-minute bucket
    c30 = ok["close"].resample("30min").last().dropna()
    r30 = np.log(c30).diff()
    out["rv30"] = (r30 ** 2).groupby(pd.DatetimeIndex(c30.index.tz_convert(tz).date)).sum()

    out["grid_bars"] = grid_n
    out["missing_bars"] = miss_n
    out = out.loc[pd.Timestamp(C.SAMPLE_START):pd.Timestamp(C.SAMPLE_END)]
    scale = C.BARS_PER_DAY / out["grid_bars"]          # DST days (23 h / 25 h) -> 24 h equivalent
    for col in ["rv", "rv_other", "rv30", "qvol"]:
        out[col] = out[col] * scale
    n = out["bp_n"]
    out["bv"] = (np.pi / 2) * out["bp_sum"] * (n + 1) / n * scale
    out["valid"] = (out["missing_bars"] <= C.MAX_MISSING_BARS) & (out["rv"] > 0)
    out = out.reindex(pd.date_range(C.SAMPLE_START, C.SAMPLE_END, freq="D"))
    out["valid"] = out["valid"].fillna(False).astype(bool)
    hol = nyse_holidays()
    out["dow"] = out.index.dayofweek
    out["trading"] = (out["dow"] < 5) & ~out.index.isin(list(hol))
    out.loc[~out["trading"], ["rv_us"]] = np.nan
    out.loc[~out["trading"], ["rv_other"]] = np.nan
    return out


def build(asset, boundary="NY"):
    bars, _ = load_symbol(C.ASSETS[asset])
    return daily_measures(bars, boundary)
