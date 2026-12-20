"""All pre-registered tests (PLAN.md sections 7-10, with Amendment A). Writes results/results.json.

Every test that is run is recorded, including ones that fail or come out 'not measurable'."""
import json
import numpy as np
import pandas as pd

from . import config as C
from . import weekend as W
from .data import daily as get_daily

B = C.N_BOOT


# ----------------------------------------------------------------- helpers
def regimes(asset):
    etf = pd.Timestamp(C.ETF_START[asset])
    cme = pd.Timestamp(C.CME_247_START)
    one = pd.Timedelta(days=1)
    return {"pre": (pd.Timestamp(C.SAMPLE_START), etf - one),
            "etf": (etf, cme - one),
            "cme247": (cme, pd.Timestamp(C.SAMPLE_END))}


def _f(x):
    x = np.asarray(x, float)
    return None if not np.isfinite(x).all() else (float(x) if x.ndim == 0 else x.tolist())


def ci_dict(draws):
    lo, hi = W.ci(draws)
    return [_f(lo), _f(hi)]


def p_two_sided(draws):
    """Two-sided bootstrap p-value for 'statistic = 0' from the draws of the statistic."""
    d = np.asarray(draws, float)
    d = d[np.isfinite(d)]
    if len(d) == 0:
        return None
    p = 2 * min(np.mean(d <= 0), np.mean(d >= 0))
    return float(min(1.0, max(p, 1.0 / len(d))))


def describe(point, boot):
    """Per-regime summary of one metric."""
    und = W.undefined_share(boot)
    out = {
        "n_pairs": {W.type_name(k): int(n) for k, n in zip(W.TYPES, point["n_pairs"])},
        "rho": {W.type_name(k): _f(r) for k, r in zip(W.TYPES, point["rho"])},
        "rho_ci": {W.type_name(k): ci_dict(boot["rho"][:, i]) for i, k in enumerate(W.TYPES)},
        "rhobar": [_f(point["rhobar1"]), _f(point["rhobar2"]), _f(point["rhobar3"])],
        "rhobar_ci": [ci_dict(boot["rhobar1"]), ci_dict(boot["rhobar2"]), ci_dict(boot["rhobar3"])],
        "rho_fm": _f(point["rho_fm"]), "rho_fm_ci": ci_dict(boot["rho_fm"]),
        "a": _f(point["a"]), "b": _f(point["b"]), "b_ci": ci_dict(boot["b"]),
        "L": _f(point["L"]), "L_ci": ci_dict(boot["L"]), "L_undefined_share": und,
        "W": _f(point["W"]), "W_ci": ci_dict(boot["W"]),
    }
    rb = out["rhobar"]
    out["fades_steadily"] = bool(None not in rb and rb[0] > rb[1] > rb[2] > 0)
    out["nearly_flat"] = bool(out["b_ci"][1] is None or out["b_ci"][1] >= 0)
    out["L_measurable"] = bool(und <= C.MAX_UNDEFINED_SHARE and out["fades_steadily"] and out["L"] is not None)
    lo, hi = out["L_ci"]
    if out["L_measurable"] and lo is not None:
        out["L_excludes_1"] = bool(lo > 1 or hi < 1)
        out["L_excludes_3"] = bool(lo > 3 or hi < 3)
        out["headline"] = {(True, True): "excludes both 1 and 3", (True, False): "excludes 1 only",
                           (False, True): "excludes 3 only", (False, False): "excludes neither"}[
            (out["L_excludes_1"], out["L_excludes_3"])]
    else:
        out["headline"] = "not measurable"
    return out


def change(b0, b1, delta_w):
    """Change regime0 -> regime1 for W and L, with the pre-registered decision rules."""
    dW = b1["W"] - b0["W"]
    dL = b1["L"] - b0["L"]
    lo, hi = W.ci(dW)
    if lo > 0:
        verdict = "supported" + (" (rise smaller than the 3->2.5-day equivalent)" if hi < delta_w else "")
    elif hi < delta_w:
        verdict = "wrong"
    else:
        verdict = "inconclusive"
    llo, lhi = W.ci(dL)
    if lhi < 0:
        lverdict = "supported"
    elif llo > -C.SMALLEST_FALL:
        lverdict = "wrong"
    else:
        lverdict = "inconclusive"
    return {"dW_ci": [float(lo), float(hi)], "dW_sd": float(np.std(dW)),
            "p_one_sided_dW_gt_0": float(np.mean(dW <= 0)), "p_two_sided_dW": p_two_sided(dW),
            "verdict_W": verdict, "delta_W": delta_w,
            "dL_ci": ci_dict(dL), "dL_sd": float(np.nanstd(dL)), "verdict_L_reported": lverdict,
            "dL_draws_defined_share": float(np.mean(np.isfinite(dL)))}


def run_metric(d, y_src, y_tgt, reg, counts, src_min_obs=20, use_level=True, spearman=False,
               drop_weeks=None):
    out = {}
    for name, (a, b) in reg.items():
        pairs = W.build_pairs(d, y_src, y_tgt, start=a, end=b, use_level=use_level, src_min_obs=src_min_obs)
        if drop_weeks is not None:
            pairs = {k: df[~df["week"].isin(drop_weeks)] for k, df in pairs.items()}
        weeks, cnt = counts[name]
        out[name] = W.estimate(pairs, weeks=weeks, counts=cnt, spearman=spearman)
    return out


def summarize_metric(res, delta_w):
    out = {name: describe(*res[name]) for name in res}
    if "pre" in res and "etf" in res:
        out["change_pre_to_etf"] = change(res["pre"][1], res["etf"][1], delta_w)
        # the point estimates of the changes
        out["change_pre_to_etf"]["dW"] = _f(res["etf"][0]["W"] - res["pre"][0]["W"])
        out["change_pre_to_etf"]["dL"] = _f(res["etf"][0]["L"] - res["pre"][0]["L"])
    if "etf" in res and "cme247" in res:
        c = change(res["etf"][1], res["cme247"][1], delta_w)
        c["dW"] = _f(res["cme247"][0]["W"] - res["etf"][0]["W"])
        c["dL"] = _f(res["cme247"][0]["L"] - res["etf"][0]["L"])
        c["MDE_W_80pct_power"] = float(2.8 * c["dW_sd"])
        out["change_etf_to_cme247"] = c
    return out


def make_counts(reg, seed=C.SEED, block=C.BLOCK_WEEKS, n_boot=B):
    return {name: W.boot_counts(a, b, n_boot=n_boot, block=block, seed=seed + i)
            for i, (name, (a, b)) in enumerate(reg.items())}


def ylog(d, col):
    x = d[col].where(d["valid"])
    return np.log(x.where(x > 0))


# ----------------------------------------------------------------- main test
def main_test(asset, boundary="NY", block=C.BLOCK_WEEKS, use_level=True, spearman=False, extreme=False,
              drop_anticipation=False, reg=None):
    d = get_daily(asset, boundary)
    reg = reg or regimes(asset)
    counts = make_counts(reg, block=block)
    y = ylog(d, "rv")
    drop = None
    if extreme:
        # weeks containing a top-1% |u| day (u relative to the 28-day level)
        u = (y - W.local_level(y)).abs()
        thr = u.quantile(0.99)
        drop = set(W.week_of(u.index[u > thr]))
    if drop_anticipation:
        etf = pd.Timestamp(C.ETF_START[asset])
        drop = set(W.week_of(pd.date_range(etf - pd.Timedelta(weeks=8), etf + pd.Timedelta(weeks=8))))
    res = run_metric(d, y, y, reg, counts, use_level=use_level, spearman=spearman, drop_weeks=drop)
    return summarize_metric(res, C.DELTA_W[asset]), res


# ----------------------------------------------------------------- second test (US hours vs other)
def second_test(asset="BTC"):
    d = get_daily(asset)
    reg = {k: v for k, v in regimes(asset).items()}
    counts = make_counts(reg)
    y = ylog(d, "rv")
    out, res = {}, {}
    for comp in ["rv_us", "rv_other"]:
        res[comp] = run_metric(d, ylog(d, comp), y, reg, counts, src_min_obs=12)
        out[comp] = summarize_metric(res[comp], C.DELTA_W[asset])
    dd = {}
    for name in reg:
        DW = res["rv_us"][name][1]["W"] - res["rv_other"][name][1]["W"]
        DL = res["rv_us"][name][1]["L"] - res["rv_other"][name][1]["L"]
        dd[name] = {"D_W": _f(res["rv_us"][name][0]["W"] - res["rv_other"][name][0]["W"]), "D_W_ci": ci_dict(DW),
                    "D_L": _f(res["rv_us"][name][0]["L"] - res["rv_other"][name][0]["L"]), "D_L_ci": ci_dict(DL),
                    "_DW_draws": DW}
    ch = dd["etf"]["_DW_draws"] - dd["pre"]["_DW_draws"]
    for name in dd:
        dd[name].pop("_DW_draws")
    out["D"] = dd
    out["change_D_W_pre_to_etf"] = {"estimate": _f(dd["etf"]["D_W"] - dd["pre"]["D_W"]), "ci": ci_dict(ch),
                                    "p_two_sided": p_two_sided(ch)}
    return out


# ----------------------------------------------------------------- S1 Friday vs Sunday
def _ols_week_sums(X, yv, weeks, wk):
    k = X.shape[1]
    XtX = np.zeros((len(wk), k, k))
    Xty = np.zeros((len(wk), k))
    idx = weeks - wk[0]
    m = (idx >= 0) & (idx < len(wk))
    np.add.at(XtX, idx[m], np.einsum("ni,nj->nij", X[m], X[m]))
    np.add.at(Xty, idx[m], X[m] * yv[m, None])
    return XtX, Xty


def _solve(XtX, Xty):
    return np.linalg.solve(XtX, Xty[..., None])[..., 0]


def s1_friday_sunday(asset="BTC"):
    d = get_daily(asset)
    reg = regimes(asset)
    counts = make_counts(reg)
    y = ylog(d, "rv")
    lev = W.local_level(y)
    ok = d["valid"]
    tr = d["trading"]
    out = {}
    G_draws = {}
    for name, (a, b) in reg.items():
        rows = {}
        idx = d.index
        # weekend design: Fri (far), Sun (near) -> Mon, level ending Thursday
        fri = idx[(idx.dayofweek == 4) & (idx >= a) & (idx + pd.Timedelta(days=3) <= b)]
        sun, mon = fri + pd.Timedelta(days=2), fri + pd.Timedelta(days=3)
        keep = (ok.reindex(fri).values & ok.reindex(sun).values & ok.reindex(mon).values &
                tr.reindex(fri).values & tr.reindex(mon).values)
        L0 = lev.reindex(fri).values
        Xw = np.column_stack([np.ones(len(fri)), y.reindex(fri).values - L0, y.reindex(sun).values - L0])
        yw = y.reindex(mon).values - L0
        keep &= np.isfinite(Xw).all(1) & np.isfinite(yw)
        rows["weekend"] = (Xw[keep], yw[keep], W.week_of(fri[keep]))
        # control: Mon (far), Wed (near) -> Thu, level ending Sunday
        mo = idx[(idx.dayofweek == 0) & (idx >= a) & (idx + pd.Timedelta(days=3) <= b)]
        tu, we, th = mo + pd.Timedelta(days=1), mo + pd.Timedelta(days=2), mo + pd.Timedelta(days=3)
        keep = (ok.reindex(mo).values & ok.reindex(we).values & ok.reindex(th).values &
                tr.reindex(mo).values & tr.reindex(tu).values & tr.reindex(we).values & tr.reindex(th).values)
        L0 = lev.reindex(mo).values
        Xc = np.column_stack([np.ones(len(mo)), y.reindex(mo).values - L0, y.reindex(we).values - L0])
        yc = y.reindex(th).values - L0
        keep &= np.isfinite(Xc).all(1) & np.isfinite(yc)
        rows["control"] = (Xc[keep], yc[keep], W.week_of(mo[keep]))
        wk, cnt = counts[name]
        res = {}
        for key, (X, yv, wks) in rows.items():
            XtX, Xty = _ols_week_sums(X, yv, wks, wk)
            beta = _solve(XtX.sum(0), Xty.sum(0))
            bb = _solve(np.einsum("bw,wij->bij", cnt, XtX), np.einsum("bw,wi->bi", cnt, Xty))
            res[key] = (beta, bb, len(yv))
        G = (res["weekend"][0][1] - res["weekend"][0][2]) - (res["control"][0][1] - res["control"][0][2])
        Gb = (res["weekend"][1][:, 1] - res["weekend"][1][:, 2]) - (res["control"][1][:, 1] - res["control"][1][:, 2])
        G_draws[name] = Gb
        out[name] = {"beta_Fri": float(res["weekend"][0][1]), "beta_Sun": float(res["weekend"][0][2]),
                     "beta_Mon": float(res["control"][0][1]), "beta_Wed": float(res["control"][0][2]),
                     "n_weekend": res["weekend"][2], "n_control": res["control"][2],
                     "G": float(G), "G_ci": ci_dict(Gb)}
    ch = G_draws["etf"] - G_draws["pre"]
    out["change_G_pre_to_etf"] = {"estimate": out["etf"]["G"] - out["pre"]["G"], "ci": ci_dict(ch),
                                  "p_two_sided": p_two_sided(ch)}
    return out


# ----------------------------------------------------------------- S2 / S3 metric variants
def metric_test(asset, col_fn, src_min_obs=20):
    d = get_daily(asset)
    reg = regimes(asset)
    counts = make_counts(reg)
    y = col_fn(d)
    res = run_metric(d, y, y, reg, counts, src_min_obs=src_min_obs)
    out = summarize_metric(res, C.DELTA_W[asset])
    out["change_pre_to_etf"]["p_two_sided_dW"] = p_two_sided(res["etf"][1]["W"] - res["pre"][1]["W"])
    return out


# ----------------------------------------------------------------- S4 HAR Monday forecasts
def _nw_var_mean(dv, lags=4):
    dv = dv - dv.mean()
    n = len(dv)
    g0 = np.dot(dv, dv) / n
    s = g0
    for j in range(1, lags + 1):
        s += 2 * (1 - j / (lags + 1)) * np.dot(dv[j:], dv[:-j]) / n
    return s / n


def har_design(d):
    y = ylog(d, "rv")
    dates = d.index
    yl1 = y.shift(1)
    yw = y.shift(1).rolling(7, min_periods=5).mean()
    ym = y.shift(1).rolling(28, min_periods=20).mean()
    dow = pd.get_dummies(dates.dayofweek).astype(float).values[:, 1:]  # Tue..Sun dummies
    fri = y.shift(3).where(dates.dayofweek == 0, 0.0)
    XA = np.column_stack([np.ones(len(y)), dow, yl1, yw, ym])
    XC = np.column_stack([XA, fri])
    # trading-day HAR
    td = d[d["trading"]].copy()
    ytd = ylog(td, "rv")
    tdl1 = ytd.shift(1)
    tdw = ytd.shift(1).rolling(5, min_periods=4).mean()
    tdm = ytd.shift(1).rolling(22, min_periods=16).mean()
    tdow = pd.get_dummies(td.index.dayofweek).astype(float).values[:, 1:]
    XB = np.column_stack([np.ones(len(ytd)), tdow, tdl1, tdw, tdm])
    return y, XA, XC, ytd, XB


def s4_har(asset="BTC"):
    d = get_daily(asset)
    y, XA, XC, ytd, XB = har_design(d)
    dates = d.index
    yv = y.values
    td_dates = ytd.index
    mondays = dates[(dates.dayofweek == 0) & d["trading"].values & d["valid"].values &
                    (dates >= pd.Timestamp("2019-01-07"))]
    recs = []
    for m in mondays:
        i = dates.get_loc(m)
        if not (np.isfinite(XC[i]).all() and np.isfinite(yv[i])):
            continue
        tr_rows = np.arange(i)
        fc = {}
        for name, X in [("A", XA), ("C", XC)]:
            Xt, yt = X[tr_rows], yv[tr_rows]
            ok = np.isfinite(Xt).all(1) & np.isfinite(yt)
            beta, *_ = np.linalg.lstsq(Xt[ok], yt[ok], rcond=None)
            fc[name] = X[i] @ beta
        j = td_dates.get_loc(m)
        Xt, yt = XB[:j], ytd.values[:j]
        ok = np.isfinite(Xt).all(1) & np.isfinite(yt)
        if not np.isfinite(XB[j]).all():
            continue
        beta, *_ = np.linalg.lstsq(Xt[ok], yt[ok], rcond=None)
        fc["B"] = XB[j] @ beta
        recs.append({"date": m, "y": yv[i], **fc})
    df = pd.DataFrame(recs).set_index("date")
    reg = regimes(asset)
    out = {}
    for name in ["pre", "etf", "cme247"]:
        a, b = reg[name]
        s = df.loc[a:b]
        if name == "pre":
            s = s.loc["2019-01-07":]
        e = {k: (s["y"] - s[k]) ** 2 for k in ["A", "B", "C"]}
        res = {"n_mondays": int(len(s)), "mse_A": float(e["A"].mean()), "mse_B": float(e["B"].mean()),
               "mse_C": float(e["C"].mean())}
        for comp in ["C", "B"]:
            dv = (e["A"] - e[comp]).values  # positive => comp better
            var = _nw_var_mean(dv)
            t = dv.mean() / np.sqrt(var)
            from math import erf, sqrt
            p = 2 * (1 - 0.5 * (1 + erf(abs(t) / sqrt(2))))
            res[f"DM_{comp}_vs_A"] = {"mean_loss_diff_A_minus_{}".format(comp): float(dv.mean()),
                                     "pct_mse_reduction": float(dv.mean() / e["A"].mean() * 100),
                                     "t": float(t), "p_two_sided": float(p)}
        out[name] = res
    df.to_csv(C.RESULTS / f"har_monday_forecasts_{asset}.csv", float_format="%.5f")
    return out


# ----------------------------------------------------------------- alternatives
def break_scan(asset="BTC"):
    """A1: symmetric 104-week windows around candidate dates."""
    d = get_daily(asset)
    y = ylog(d, "rv")
    last = pd.Timestamp(C.CME_247_START) - pd.Timedelta(days=1)
    cands = {"ETF launch": C.ETF_START[asset], "Nov 2021 (Aldhahi)": C.RIVAL_BREAK,
             "Oct 2023 (Ebadollahyvahed & Umeorah)": C.RIVAL_BREAK_2}
    for q in pd.date_range("2020-01-01", "2022-01-01", freq="QS"):
        cands[f"placebo {q.date()}"] = str(q.date())
    out = {}
    for i, (name, ds) in enumerate(cands.items()):
        D = pd.Timestamp(ds)
        reg = {"before": (D - pd.Timedelta(weeks=104), D - pd.Timedelta(days=1)),
               "after": (D, min(D + pd.Timedelta(weeks=104) - pd.Timedelta(days=1), last))}
        counts = {k: W.boot_counts(a, b, seed=C.SEED + 100 + 2 * i + j) for j, (k, (a, b)) in enumerate(reg.items())}
        res = run_metric(d, y, y, reg, counts)
        dW = res["after"][1]["W"] - res["before"][1]["W"]
        dL = res["after"][1]["L"] - res["before"][1]["L"]
        out[name] = {"date": ds, "window_after_end": str(reg["after"][1].date()),
                     "W_before": _f(res["before"][0]["W"]), "W_after": _f(res["after"][0]["W"]),
                     "dW": _f(res["after"][0]["W"] - res["before"][0]["W"]), "dW_ci": ci_dict(dW),
                     "L_before": _f(res["before"][0]["L"]), "L_after": _f(res["after"][0]["L"]),
                     "dL": _f(res["after"][0]["L"] - res["before"][0]["L"]), "dL_ci": ci_dict(dL),
                     "b_before": _f(res["before"][0]["b"]), "b_after": _f(res["after"][0]["b"])}
    plac = [v["dW"] for k, v in out.items() if k.startswith("placebo")]
    etf = out["ETF launch"]["dW"]
    out["_summary"] = {"etf_dW": etf, "placebo_dW": plac,
                       "n_placebos_with_dW_at_least_etf": int(sum(p >= etf for p in plac)),
                       "n_placebos": len(plac)}
    return out


def rolling(asset="BTC", n_boot=500):
    """A2: rolling 104-week windows stepped by 13 weeks."""
    d = get_daily(asset)
    y = ylog(d, "rv")
    start = pd.Timestamp(C.SAMPLE_START)
    last = pd.Timestamp(C.CME_247_START) - pd.Timedelta(days=1)
    rows = []
    s = start
    i = 0
    while s + pd.Timedelta(weeks=104) - pd.Timedelta(days=1) <= last:
        e = s + pd.Timedelta(weeks=104) - pd.Timedelta(days=1)
        counts = {"w": W.boot_counts(s, e, n_boot=n_boot, seed=C.SEED + 500 + i)}
        res = run_metric(d, y, y, {"w": (s, e)}, counts)["w"]
        p, bt = res
        rows.append({"start": str(s.date()), "end": str(e.date()), "mid": str((s + (e - s) / 2).date()),
                     "W": _f(p["W"]), "W_ci": ci_dict(bt["W"]), "L": _f(p["L"]), "L_ci": ci_dict(bt["L"]),
                     "L_undefined_share": W.undefined_share(bt), "b": _f(p["b"]), "b_ci": ci_dict(bt["b"])})
        s += pd.Timedelta(weeks=13)
        i += 1
    return rows


def pre_split(asset="BTC"):
    """A2: regime 1 split into 2018-2020 and 2021-01-01..ETF-1."""
    d = get_daily(asset)
    y = ylog(d, "rv")
    etf = pd.Timestamp(C.ETF_START[asset])
    reg = {"pre_2018_2020": (pd.Timestamp("2018-01-01"), pd.Timestamp("2020-12-31")),
           "pre_2021_etf": (pd.Timestamp("2021-01-01"), etf - pd.Timedelta(days=1)),
           "etf": (etf, pd.Timestamp(C.CME_247_START) - pd.Timedelta(days=1))}
    counts = make_counts(reg, seed=C.SEED + 900)
    res = run_metric(d, y, y, reg, counts)
    out = {k: describe(*res[k]) for k in reg}
    for a, b in [("pre_2018_2020", "pre_2021_etf"), ("pre_2021_etf", "etf")]:
        dW = res[b][1]["W"] - res[a][1]["W"]
        out[f"dW_{a}_to_{b}"] = {"estimate": _f(res[b][0]["W"] - res[a][0]["W"]), "ci": ci_dict(dW)}
    return out


def noise_check(asset="BTC"):
    """A3: microstructure-noise proxy RV5/RV30 and volume share, by weekday and regime."""
    d = get_daily(asset)
    d = d[d["valid"]].copy()
    d["noise"] = d["rv"] / d["rv30"]
    out = {}
    for name, (a, b) in regimes(asset).items():
        s = d.loc[a:b]
        wkd_vol = s.loc[s.index.dayofweek < 5, "qvol"].mean()
        out[name] = {
            "noise_ratio_median_by_dow": {W.DAYNAME[i]: float(g.median()) for i, g in s.groupby(s.index.dayofweek)["noise"]},
            "volume_rel_to_weekday_mean_by_dow": {W.DAYNAME[i]: float(g.mean() / wkd_vol) for i, g in s.groupby(s.index.dayofweek)["qvol"]},
            "rv_rel_to_weekday_mean_by_dow": {W.DAYNAME[i]: float(g.mean() / s.loc[s.index.dayofweek < 5, "rv"].mean())
                                              for i, g in s.groupby(s.index.dayofweek)["rv"]},
            "mean_daily_rv": float(s["rv"].mean()), "mean_log_rv": float(np.log(s["rv"]).mean()),
        }
    return out


def holm(pvals):
    names = list(pvals)
    ps = np.array([pvals[n] for n in names])
    order = np.argsort(ps)
    m = len(ps)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * ps[i]))
        adj[i] = running
    return {n: {"p": float(p), "p_holm": float(a)} for n, p, a in zip(names, ps, adj)}


def long_weekend_count(asset="BTC"):
    d = get_daily(asset)
    out = {}
    for name, (a, b) in regimes(asset).items():
        fri = d.index[(d.index.dayofweek == 4) & (d.index >= a) & (d.index + pd.Timedelta(days=3) <= b)]
        mon = fri + pd.Timedelta(days=3)
        lw = (~d["trading"].reindex(fri).values) | (~d["trading"].reindex(mon).values)
        out[name] = int(lw.sum())
    return out


# ----------------------------------------------------------------- exploratory (added after seeing results)
def exploratory_regime3(asset="BTC"):
    """EXPLORATORY, added after seeing the regime-3 result, only to check it: is the very high Fri->Mon
    carryover driven by one weekend, by outliers, or by the late-2026 volatility surge?"""
    d = get_daily(asset)
    y = ylog(d, "rv")
    a, b = regimes(asset)["cme247"]
    p = W.build_pairs(d, y, start=a, end=b)
    fm = p[W.WEEKEND]
    r = float(np.corrcoef(fm.u, fm.v)[0, 1])
    loo = [float(np.corrcoef(fm.u.drop(i), fm.v.drop(i))[0, 1]) for i in fm.index]
    monthly = y.loc[a:b].groupby(y.loc[a:b].index.to_period("M")).mean()
    early = fm[fm["s"] < pd.Timestamp("2026-11-01")]
    return {"n_weekends": int(len(fm)), "pearson": r,
            "spearman": float(fm[["u", "v"]].corr("spearman").iloc[0, 1]),
            "leave_one_out_min": min(loo), "leave_one_out_max": max(loo),
            "pearson_excluding_nov_dec_2026": float(np.corrcoef(early.u, early.v)[0, 1]),
            "n_weekends_excluding_nov_dec_2026": int(len(early)),
            "rho_Mon_Thu": float(np.corrcoef(p[(0, 3)].u, p[(0, 3)].v)[0, 1]),
            "rho_Tue_Fri": float(np.corrcoef(p[(1, 4)].u, p[(1, 4)].v)[0, 1]),
            "monthly_mean_log_rv": {str(k): float(v) for k, v in monthly.items()},
            "pairs": [{"fri": str(s_.date()), "u_fri": float(u_), "v_mon": float(v_)}
                      for s_, u_, v_ in zip(fm.s, fm.u, fm.v)]}


# ----------------------------------------------------------------- run everything
def main():
    R = {}
    print("main test BTC ...", flush=True)
    R["main_BTC"], res_btc = main_test("BTC")
    print("main test ETH ...", flush=True)
    R["main_ETH"], _ = main_test("ETH")
    print("robustness ...", flush=True)
    R["robustness_BTC"] = {
        "utc_days": main_test("BTC", boundary="UTC")[0],
        "block_1_week": main_test("BTC", block=1)[0],
        "block_8_weeks": main_test("BTC", block=8)[0],
        "no_local_level": main_test("BTC", use_level=False)[0],
        "spearman": main_test("BTC", spearman=True)[0],
        "drop_extreme_weeks": main_test("BTC", extreme=True)[0],
        "drop_8wk_around_etf": main_test("BTC", drop_anticipation=True)[0],
    }
    print("second test ...", flush=True)
    R["second_test_BTC"] = second_test("BTC")
    print("S1-S4 ...", flush=True)
    R["S1_friday_sunday_BTC"] = s1_friday_sunday("BTC")
    R["S2_volume_BTC"] = metric_test("BTC", lambda d: ylog(d, "qvol"))
    R["S3_continuous_BV_BTC"] = metric_test("BTC", lambda d: ylog(d, "bv"))
    R["S3_jump_ratio_BTC"] = metric_test("BTC", lambda d: ylog(d, "rv") - ylog(d, "bv"))
    R["S4_har_BTC"] = s4_har("BTC")
    print("alternatives ...", flush=True)
    R["A1_break_scan_BTC"] = break_scan("BTC")
    R["A2_rolling_BTC"] = rolling("BTC")
    R["A2_pre_split_BTC"] = pre_split("BTC")
    R["A3_noise_volume_BTC"] = noise_check("BTC")
    R["long_weekends_excluded_BTC"] = long_weekend_count("BTC")
    R["EXPLORATORY_regime3_check_BTC"] = exploratory_regime3("BTC")
    fam = {
        "second test: change in D_W (US vs other hours)": R["second_test_BTC"]["change_D_W_pre_to_etf"]["p_two_sided"],
        "S1: change in G (Friday vs Sunday)": R["S1_friday_sunday_BTC"]["change_G_pre_to_etf"]["p_two_sided"],
        "S2: change in W, volume": R["S2_volume_BTC"]["change_pre_to_etf"]["p_two_sided_dW"],
        "S3: change in W, continuous (BV)": R["S3_continuous_BV_BTC"]["change_pre_to_etf"]["p_two_sided_dW"],
        "S3: change in W, jump ratio": R["S3_jump_ratio_BTC"]["change_pre_to_etf"]["p_two_sided_dW"],
        "S4: HAR C vs A, pre-ETF": R["S4_har_BTC"]["pre"]["DM_C_vs_A"]["p_two_sided"],
        "S4: HAR C vs A, ETF": R["S4_har_BTC"]["etf"]["DM_C_vs_A"]["p_two_sided"],
        "ETH replication: change in W": R["main_ETH"]["change_pre_to_etf"]["p_two_sided_dW"],
    }
    R["holm_family"] = holm(fam)
    C.RESULTS.mkdir(exist_ok=True)
    (C.RESULTS / "results.json").write_text(json.dumps(R, indent=2, default=lambda o: _f(o)))
    print("done", flush=True)
    return R


if __name__ == "__main__":
    main()
