"""Effective weekend length: pair building, carryover correlations, L and W, block bootstrap.

Notation follows PLAN.md section 6:
  u_s = y_s - level_s,  v_t = y_t - level_s,  level_s = mean of y over days s-28..s-1
  rho_k  = corr(u_s, v_t) within pair type k
  rhobar(h) = tanh(mean atanh rho_k over midweek types with gap h)
  ln rhobar(h) = a + b h  (h = 1, 2, 3)
  L = (ln rho_FriMon - a) / b
  W = atanh(rho_FriMon) - mean(atanh rho_MonThu, atanh rho_TueFri)
"""
import numpy as np
import pandas as pd

from . import config as C

MIDWEEK = {1: [(0, 1), (1, 2), (2, 3), (3, 4)],
           2: [(0, 2), (1, 3), (2, 4)],
           3: [(0, 3), (1, 4)]}
WEEKEND = (4, 0)  # Fri -> Mon
TYPES = [p for h in (1, 2, 3) for p in MIDWEEK[h]] + [WEEKEND]
DAYNAME = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEK_ORIGIN = pd.Timestamp("2018-01-01")  # a Monday


def type_name(k):
    return f"{DAYNAME[k[0]]}->{DAYNAME[k[1]]}"


def local_level(y, window=C.LEVEL_WINDOW, min_obs=20):
    # min_obs=20 for daily series observed every day; trading-day-only series (US/other hours)
    # are called with min_obs=12 because 28 calendar days hold only ~19-20 trading days.
    """Mean of y over the `window` calendar days before each day (past only)."""
    return y.shift(1).rolling(window, min_periods=min_obs).mean()


def build_pairs(daily, y_src, y_tgt=None, start=None, end=None, use_level=True, src_min_obs=20):
    """Return dict type -> DataFrame(s, week, u, v) of eligible pairs with first day in [start, end].

    daily: frame with boolean columns valid, trading and a daily DatetimeIndex.
    y_src: log measure on the first day; y_tgt: log measure on the second day (default: y_src).
    Both days must lie in [start, end] (same regime)."""
    if y_tgt is None:
        y_tgt = y_src
    lev_s = local_level(y_src, min_obs=src_min_obs) if use_level else pd.Series(0.0, index=y_src.index)
    lev_t = local_level(y_tgt) if use_level else pd.Series(0.0, index=y_tgt.index)
    idx = daily.index
    start = pd.Timestamp(start) if start is not None else idx[0]
    end = pd.Timestamp(end) if end is not None else idx[-1]
    ok = daily["valid"] & daily["trading"]
    trading = daily["trading"]
    out = {}
    for k in TYPES:
        d0, d1 = k
        gap = (d1 - d0) % 7
        s = idx[(idx.dayofweek == d0) & (idx >= start) & (idx + pd.Timedelta(days=gap) <= end)]
        t = s + pd.Timedelta(days=gap)
        t = t[t <= idx[-1]]
        s = s[:len(t)]
        keep = ok.reindex(s).values & ok.reindex(t).values
        # no NYSE holiday on a weekday strictly between s and t
        for j in range(1, gap):
            mid = s + pd.Timedelta(days=j)
            weekday = mid.dayofweek < 5
            keep &= ~(weekday & ~trading.reindex(mid).fillna(False).values.astype(bool))
        u = (y_src.reindex(s).values - lev_s.reindex(s).values)
        # target measured against the source-day level of the *target* series
        v = (y_tgt.reindex(t).values - lev_t.reindex(s).values)
        keep &= np.isfinite(u) & np.isfinite(v)
        s, t = s[keep], t[keep]
        week = week_of(s)
        out[k] = pd.DataFrame({"s": s, "t": t, "week": week, "u": u[keep], "v": v[keep]})
    return out


def week_of(dates):
    """Week number (Monday-Sunday weeks) counted from Monday 2018-01-01."""
    return ((pd.DatetimeIndex(dates) - WEEK_ORIGIN).days // 7).astype(int)


def regime_weeks(start, end):
    return np.arange(week_of([start])[0], week_of([end])[0] + 1)


def _week_stats(pairs, weeks):
    """Array [n_types, n_weeks, 6] of per-week sums: n, u, v, uv, uu, vv."""
    w0 = weeks[0]
    nW = len(weeks)
    arr = np.zeros((len(TYPES), nW, 6))
    for i, k in enumerate(TYPES):
        df = pairs[k]
        if len(df) == 0:
            continue
        w = df["week"].values - w0
        m = (w >= 0) & (w < nW)
        w = w[m]
        u, v = df["u"].values[m], df["v"].values[m]
        for j, x in enumerate([np.ones_like(u), u, v, u * v, u * u, v * v]):
            np.add.at(arr[i, :, j], w, x)
    return arr


def _corr_from_sums(S):
    n, su, sv, suv, suu, svv = [S[..., j] for j in range(6)]
    with np.errstate(invalid="ignore", divide="ignore"):
        cov = suv / n - su * sv / n ** 2
        vu = suu / n - su ** 2 / n ** 2
        vv = svv / n - sv ** 2 / n ** 2
        return cov / np.sqrt(vu * vv)


def summarize(rho):
    """rho: array [..., n_types] -> dict of arrays: rhobar1..3, a, b, L, W, rho_fm."""
    z = np.arctanh(np.clip(rho, -0.999999, 0.999999))
    pos = {k: i for i, k in enumerate(TYPES)}
    zbar = {h: np.mean([z[..., pos[k]] for k in MIDWEEK[h]], axis=0) for h in (1, 2, 3)}
    rbar = {h: np.tanh(zbar[h]) for h in (1, 2, 3)}
    z_fm = z[..., pos[WEEKEND]]
    rho_fm = rho[..., pos[WEEKEND]]
    with np.errstate(invalid="ignore", divide="ignore"):
        lr = np.stack([np.log(rbar[h]) for h in (1, 2, 3)], axis=-1)   # nan if rbar <= 0
        hs = np.array([1.0, 2.0, 3.0])
        b = ((lr - lr.mean(-1, keepdims=True)) * (hs - 2.0)).sum(-1) / 2.0
        a = lr.mean(-1) - 2.0 * b
        L = (np.log(rho_fm) - a) / b
        defined = np.isfinite(L) & (b < 0)
        L = np.where(defined, L, np.nan)
    W = z_fm - zbar[3]
    return {"rhobar1": rbar[1], "rhobar2": rbar[2], "rhobar3": rbar[3], "rho_fm": rho_fm,
            "a": a, "b": b, "L": L, "W": W, "L_defined": defined}


def block_counts(n_weeks, n_boot, block, rng):
    """Circular moving-block bootstrap: counts [n_boot, n_weeks] of how often each week is drawn."""
    nb = int(np.ceil(n_weeks / block))
    starts = rng.integers(0, n_weeks, size=(n_boot, nb))
    idx = (starts[..., None] + np.arange(block)) % n_weeks
    idx = idx.reshape(n_boot, -1)[:, :n_weeks]
    counts = np.zeros((n_boot, n_weeks))
    rows = np.repeat(np.arange(n_boot), n_weeks)
    np.add.at(counts, (rows, idx.ravel()), 1)
    return counts


def estimate(pairs, n_boot=C.N_BOOT, block=C.BLOCK_WEEKS, rng=None, spearman=False,
             weeks=None, counts=None):
    """Point estimates + bootstrap draws for one regime.
    Pass `weeks` and `counts` (from boot_counts) to share the same resampled weeks across metrics."""
    if spearman:
        pairs = {k: df.assign(u=df["u"].rank().values, v=df["v"].rank().values) for k, df in pairs.items()}
    if weeks is None:
        allw = np.concatenate([df["week"].values for df in pairs.values() if len(df)])
        weeks = np.arange(allw.min(), allw.max() + 1)
    arr = _week_stats(pairs, weeks)
    point_rho = _corr_from_sums(arr.sum(axis=1))
    point = summarize(point_rho)
    point["rho"] = point_rho
    point["n_pairs"] = np.array([len(pairs[k]) for k in TYPES])
    if counts is None and n_boot:
        if rng is None:
            rng = np.random.default_rng(C.SEED)
        counts = block_counts(len(weeks), n_boot, block, rng)
    if counts is not None:
        S = np.einsum("bw,kwj->bkj", counts, arr)
        brho = _corr_from_sums(S)
        boot = summarize(brho)
        boot["rho"] = brho
    else:
        boot = None
    return point, boot


def boot_counts(start, end, n_boot=C.N_BOOT, block=C.BLOCK_WEEKS, seed=C.SEED):
    weeks = regime_weeks(start, end)
    rng = np.random.default_rng(seed)
    return weeks, block_counts(len(weeks), n_boot, block, rng)


def ci(x, q=(2.5, 97.5)):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return (np.nan, np.nan)
    return tuple(np.percentile(x, q))


def undefined_share(boot):
    return float(np.mean(~boot["L_defined"]))
