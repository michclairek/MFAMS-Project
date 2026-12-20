"""Unit tests: timestamp units, realized variance, pair building, the estimator on simulated data."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import weekend as W
from src import simulate as SIM
from src.load import to_utc
from src.features import daily_measures
from src.analysis import holm


def test_timestamp_units_ms_and_us_agree():
    ms = 1735689600000            # 2025-01-01 00:00 UTC in milliseconds
    t, is_us = to_utc([ms, ms * 1000])
    assert t[0] == t[1] == pd.Timestamp("2025-01-01", tz="UTC")
    assert list(is_us) == [False, True]


def _bars(start, end, seed=0, sigma=0.001):
    idx = pd.date_range(start, end, freq="5min", tz="UTC", inclusive="left")
    r = np.random.default_rng(seed).normal(0, sigma, len(idx))
    close = 100 * np.exp(np.cumsum(r))
    return pd.DataFrame({"close": close, "quote_volume": 1.0, "missing": False}, index=idx), r


def test_daily_rv_equals_sum_of_squared_returns_and_dst_scaling(monkeypatch):
    monkeypatch.setattr(C, "SAMPLE_START", "2024-03-08")
    monkeypatch.setattr(C, "SAMPLE_END", "2024-03-12")
    bars, r = _bars("2024-03-07", "2024-03-14")
    d = daily_measures(bars, "NY")
    # Friday 2024-03-08 in New York = 05:00 UTC Mar 8 .. 05:00 UTC Mar 9 (EST, UTC-5)
    sel = (bars.index >= pd.Timestamp("2024-03-08 05:00", tz="UTC")) & (bars.index < pd.Timestamp("2024-03-09 05:00", tz="UTC"))
    ret = np.log(bars["close"]).diff()[sel]
    assert d.loc["2024-03-08", "rv"] == pytest.approx((ret ** 2).sum())
    # US + other hours add up to the total on a trading day
    assert d.loc["2024-03-08", "rv_us"] + d.loc["2024-03-08", "rv_other"] == pytest.approx(d.loc["2024-03-08", "rv"])
    # Sunday 2024-03-10 (spring-forward) has 23 hours = 276 bars and is rescaled to 288
    assert d.loc["2024-03-10", "grid_bars"] == 276
    sel = (bars.index >= pd.Timestamp("2024-03-10 05:00", tz="UTC")) & (bars.index < pd.Timestamp("2024-03-11 04:00", tz="UTC"))
    raw = (np.log(bars["close"]).diff()[sel] ** 2).sum()
    assert d.loc["2024-03-10", "rv"] == pytest.approx(raw * 288 / 276)
    assert not d.loc["2024-03-09", "trading"] and d.loc["2024-03-11", "trading"]


def _synthetic_daily(n_days=7000, holidays=()):
    idx = pd.date_range("2018-01-01", periods=n_days, freq="D")
    d = pd.DataFrame(index=idx)
    d["valid"] = True
    d["trading"] = (idx.dayofweek < 5) & ~idx.isin(pd.DatetimeIndex(holidays))
    return d


def test_pairs_never_cross_weekend_or_holiday():
    d = _synthetic_daily(400, holidays=["2018-01-17"])  # a Wednesday holiday
    y = pd.Series(np.random.default_rng(1).normal(size=len(d)), index=d.index)
    pairs = W.build_pairs(d, y)
    for k, df in pairs.items():
        gap = (df["t"] - df["s"]).dt.days
        if k == W.WEEKEND:
            assert (gap == 3).all() and (df["s"].dt.dayofweek == 4).all()
        else:
            assert (df["s"].dt.dayofweek < df["t"].dt.dayofweek).all()       # same week, no weekend
            assert (gap == k[1] - k[0]).all()
            spans = [(s, t) for s, t in zip(df["s"], df["t"])]
            assert not any(s < pd.Timestamp("2018-01-17") < t for s, t in spans)
            assert not any(pd.Timestamp("2018-01-17") in (s, t) for s, t in spans)


@pytest.mark.parametrize("L_true", [1.0, 3.0])
def test_estimator_recovers_weekend_length_on_long_simulation(L_true):
    d = _synthetic_daily(14000)
    params = {"phi_f": 0.51, "s_share": 0.84, "f_share": 0.13, "e_share": 0.03}
    y = SIM.simulate_y(d.index, np.full(len(d), L_true), params, 1, np.random.default_rng(3))[0]
    pairs = W.build_pairs(d, pd.Series(y, index=d.index))
    p, _ = W.estimate(pairs, n_boot=0)
    assert abs(p["L"] - L_true) < 0.5
    if L_true == 3.0:
        assert abs(p["W"]) < 0.05        # clock time => no weekend excess carryover
    else:
        assert p["W"] > 0.15


def test_block_counts_preserve_sample_size():
    c = W.block_counts(103, 50, 4, np.random.default_rng(0))
    assert (c.sum(1) == 103).all()


def test_holm_adjustment():
    out = holm({"a": 0.01, "b": 0.04, "c": 0.5})
    assert out["a"]["p_holm"] == pytest.approx(0.03)
    assert out["b"]["p_holm"] == pytest.approx(0.08)
    assert out["c"]["p_holm"] == pytest.approx(0.5)
