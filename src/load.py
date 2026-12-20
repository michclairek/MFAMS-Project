"""Load Binance 5-minute klines into one clean UTC-indexed frame and report data quality.

Quality rules (fixed before looking at any results):
* Timestamp unit is detected per row: values above 1e14 are microseconds (Binance spot files
  from 2025-01 onward), otherwise milliseconds.
* Exact duplicate timestamps are dropped (first kept); conflicting duplicates are counted.
* Every timestamp must sit on the 5-minute grid.
* The frame is reindexed to the full 5-minute grid. A bar is "missing" if it is absent or if it
  has zero volume (Binance writes flat zero-volume bars during outages).
"""
import io
import zipfile
import numpy as np
import pandas as pd

from . import config as C

COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
        "quote_volume", "n_trades", "taker_base", "taker_quote", "ignore"]


def to_utc(ts):
    ts = np.asarray(ts, dtype="int64")
    unit_us = ts > 10**14
    ms = np.where(unit_us, ts // 1000, ts)
    return pd.to_datetime(ms, unit="ms", utc=True).as_unit("ns"), unit_us


def read_zip(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0]).decode()
    first = raw.split("\n", 1)[0]
    header = 0 if first.startswith("open_time") else None
    df = pd.read_csv(io.StringIO(raw), header=header, names=None if header == 0 else COLS)
    df.columns = COLS
    return df


def load_symbol(symbol):
    files = sorted((C.RAW / "binance" / symbol).glob("*.zip"))
    parts, units = [], {}
    for f in files:
        df = read_zip(f)
        t, is_us = to_utc(df["open_time"].values)
        units[f.name] = "us" if is_us.all() else ("ms" if not is_us.any() else "mixed")
        df.index = t
        parts.append(df[["open", "high", "low", "close", "volume", "quote_volume", "n_trades"]])
    raw = pd.concat(parts).sort_index()
    qc = {"files": len(files), "units": units, "rows_raw": len(raw)}
    dup_mask = raw.index.duplicated(keep="first")
    qc["duplicate_rows"] = int(dup_mask.sum())
    if dup_mask.any():
        dups = raw[raw.index.duplicated(keep=False)]
        conflicting = dups.groupby(level=0)["close"].nunique().gt(1).sum()
        qc["conflicting_duplicates"] = int(conflicting)
    raw = raw[~dup_mask]
    off_grid = (raw.index.as_unit("s").asi8 % 300) != 0
    qc["off_grid_rows"] = int(off_grid.sum())
    raw = raw[~off_grid]
    grid = pd.date_range(raw.index[0], raw.index[-1], freq="5min")
    bars = raw.reindex(grid)
    absent = bars["close"].isna()
    zero_vol = (~absent) & (bars["volume"] <= 0)
    bars["missing"] = absent | zero_vol
    qc["grid_bars"] = len(grid)
    qc["absent_bars"] = int(absent.sum())
    qc["zero_volume_bars"] = int(zero_vol.sum())
    qc["first_bar"] = str(grid[0])
    qc["last_bar"] = str(grid[-1])
    bad_px = (~absent) & ((bars["high"] < bars["low"]) | (bars["close"] <= 0) |
                          (bars["close"] > bars["high"] * 1.0000001) | (bars["close"] < bars["low"] * 0.9999999))
    qc["bad_price_rows"] = int(bad_px.sum())
    return bars, qc


def gap_report(bars):
    """Missing bars per New York day, and the longest gaps."""
    ny = bars.index.tz_convert(C.TZ)
    miss = bars["missing"].groupby(ny.date).sum()
    miss = miss.loc[pd.Timestamp(C.SAMPLE_START).date():pd.Timestamp(C.SAMPLE_END).date()]
    runs = []
    m = bars["missing"].values
    idx = bars.index
    i = 0
    while i < len(m):
        if m[i]:
            j = i
            while j < len(m) and m[j]:
                j += 1
            runs.append((idx[i], (j - i) * 5))
            i = j
        else:
            i += 1
    runs = sorted(runs, key=lambda r: -r[1])[:10]
    return miss, runs


def coinbase_sample(asset):
    out = []
    for f in sorted((C.RAW / "coinbase").glob(f"{C.COINBASE_PRODUCT[asset]}-*.csv")):
        df = pd.read_csv(f)
        df.index = pd.to_datetime(df["time"], unit="s", utc=True)
        out.append(df)
    return pd.concat(out).sort_index() if out else None
