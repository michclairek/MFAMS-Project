"""Figures for the README, drawn from results/results.json (static PNGs, light surface)."""
import json
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import config as C

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
COL = {"pre": "#257de0", "etf": "#f47230", "cme247": "#00b894"}
NAME = {"pre": "Before ETFs (2018 – Jan 2024)", "etf": "ETFs, CME shut at weekends (Jan 2024 – May 2026)",
        "cme247": "CME 24/7 (Jun – Dec 2026)"}
SHORT = {"pre": "Before ETFs\n2018 – Jan 2024, 259 weekends", "etf": "ETFs trading, CME shut at weekends\nJan 2024 – May 2026, 109 weekends",
         "cme247": "CME 24/7 (exploratory)\nJun – Dec 2026, 26 weekends"}
GREY = "#9c9c9c"

plt.rcParams.update({"font.size": 10, "axes.edgecolor": GREY, "axes.labelcolor": TEXT,
                     "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlecolor": TEXT,
                     "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})


def _grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def fig_fading_curve(R):
    m = R["main_BTC"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), sharey=True)
    for ax, reg in zip(axes, ["pre", "etf", "cme247"]):
        r = m[reg]
        c = COL[reg]
        h = np.array([1, 2, 3])
        rb = np.array(r["rhobar"])
        lo = np.array([x[0] for x in r["rhobar_ci"]])
        hi = np.array([x[1] for x in r["rhobar_ci"]])
        xs = np.linspace(0, 4.2, 100)
        ax.plot(xs, np.exp(r["a"] + r["b"] * xs), color=c, lw=2, alpha=0.55, zorder=2)
        ax.errorbar(h, rb, yerr=[rb - lo, hi - rb], fmt="o", color=c, ms=8, lw=1.5, capsize=0,
                    mec="white", mew=1.5, zorder=4, label="midweek pairs 1, 2, 3 days apart (95% CI)")
        L, rf = r["L"], r["rho_fm"]
        Llo, Lhi = r["L_ci"]
        ax.axhline(rf, color=TEXT2, lw=1, ls=(0, (3, 3)), zorder=1)
        Lplot = min(max(L, -0.9), 4.1)
        ax.errorbar([Lplot], [rf], xerr=[[Lplot - max(Llo, -1)], [min(Lhi, 4.2) - Lplot]], fmt="D", ms=9,
                    color=TEXT, mfc="white", mew=2, lw=1.5, capsize=0, zorder=5, label="Fri→Mon placed on the curve (95% CI for L)")
        for x, t in [(1, "market time\n(L = 1)"), (3, "clock time\n(L = 3)")]:
            ax.axvline(x, color=GREY, lw=1, zorder=0)
            ax.text(x, 0.02, t, ha="center", va="bottom", fontsize=8.5, color=TEXT2,
                    bbox=dict(fc="white", ec="none", pad=1))
        arrow_note = ""
        if Lhi > 4.2:
            arrow_note = f" (CI upper end {Lhi:.1f} off chart)"
        ax.set_title(SHORT[reg], fontsize=10, loc="left")
        ax.text(0.02, 0.97, f"Fri→Mon carryover ρ = {rf:.2f}\nL = {L:.2f} days [{Llo:.2f}, {Lhi:.2f}]{arrow_note}",
                transform=ax.transAxes, va="top", fontsize=9, color=TEXT, zorder=6,
                bbox=dict(fc="white", ec="none", pad=2, alpha=0.9))
        ax.set_xlim(-1, 4.2)
        ax.set_ylim(0, 1)
        ax.set_xlabel("days apart (midweek market days)")
        _grid(ax)
    axes[0].set_ylabel("carryover: corr(surprise day s, outcome day t)")
    h_, l_ = axes[0].get_legend_handles_labels()
    fig.legend(h_, l_ + [], loc="lower center", ncol=2, fontsize=9, frameon=False)
    fig.suptitle("How long does a weekend feel to Bitcoin's volatility? Midweek fading curve, with Friday→Monday placed on it "
                 "(BTCUSDT, New York days)", x=0.01, ha="left", fontsize=11.5, color=TEXT)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(C.FIGURES / "fig1_fading_curve.png", dpi=200)
    plt.close(fig)


def fig_by_metric(R):
    rows = [("Total volatility (main)", R["main_BTC"]),
            ("Source: US-hours volatility", R["second_test_BTC"]["rv_us"]),
            ("Source: other-hours volatility", R["second_test_BTC"]["rv_other"]),
            ("Steady part (bipower variation)", R["S3_continuous_BV_BTC"]),
            ("Jump ratio ln(RV/BV)", R["S3_jump_ratio_BTC"]),
            ("Trading volume", R["S2_volume_BTC"]),
            ("ETH total volatility (own ETF date)", R["main_ETH"])]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True, gridspec_kw={"width_ratios": [1.25, 1]})
    XMIN, XMAX = -1, 8
    for i, (label, m) in enumerate(rows):
        for j, reg in enumerate(["pre", "etf"]):
            r = m[reg]
            y = i + (-0.17 if reg == "pre" else 0.17)
            c = COL[reg]
            # L panel
            if r["L_measurable"]:
                L, (lo, hi) = r["L"], r["L_ci"]
                a1.plot([max(lo, XMIN), min(hi, XMAX)], [y, y], color=c, lw=2, solid_capstyle="round")
                if lo < XMIN:
                    a1.annotate("", xy=(XMIN, y), xytext=(XMIN + 0.35, y),
                                arrowprops=dict(arrowstyle="->", color=c, lw=1.5))
                    a1.text(XMIN + 0.4, y + 0.02, f"{lo:.1f}", fontsize=7.5, color=TEXT2, ha="left", va="bottom")
                a1.plot([L], [y], "o", color=c, ms=8, mec="white", mew=1.5)
                if hi > XMAX:
                    a1.annotate("", xy=(XMAX, y), xytext=(XMAX - 0.35, y),
                                arrowprops=dict(arrowstyle="->", color=c, lw=1.5))
                    a1.text(XMAX - 0.4, y + 0.02, f"{hi:.1f}", fontsize=7.5, color=TEXT2, ha="right", va="bottom")
            else:
                a1.text(XMIN + 0.15, y, "not measurable (no steady midweek fade)", fontsize=8.5, color=TEXT2,
                        va="center")
            # W panel
            W, (lo, hi) = r["W"], r["W_ci"]
            a2.plot([lo, hi], [y, y], color=c, lw=2, solid_capstyle="round")
            a2.plot([W], [y], "o", color=c, ms=8, mec="white", mew=1.5)
    for x, t in [(1, "market\ntime"), (3, "clock\ntime")]:
        a1.axvline(x, color=GREY, lw=1, zorder=0)
        a1.text(x, -0.85, t, ha="center", va="top", fontsize=8.5, color=TEXT2)
    a2.axvline(0, color=GREY, lw=1, zorder=0)
    a2.text(0, -0.85, "W = 0:\nclock time", ha="center", va="top", fontsize=8.5, color=TEXT2)
    a1.set_yticks(range(len(rows)))
    a1.set_yticklabels([r[0] for r in rows])
    a1.set_ylim(len(rows) - 0.4, -1.2)
    a1.set_xlim(XMIN, XMAX)
    a1.set_xlabel("effective weekend length L (days), 95% CI")
    a2.set_xlabel("weekend excess carryover W (decision statistic), 95% CI")
    a1.set_title("How long the weekend feels, by metric", loc="left", fontsize=10)
    a2.set_title("W > 0: Friday's shock outlasts a 3-day midweek shock", loc="left", fontsize=10)
    _grid(a1, "x")
    _grid(a2, "x")
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color=COL[k], marker="o", lw=2, ms=8, mec="white", label=NAME[k]) for k in ["pre", "etf"]]
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=9, frameon=False)
    fig.suptitle("Weekend length before vs after US spot ETFs, by metric (BTC unless stated). "
                 "Every change sits inside a wide interval.", x=0.01, ha="left", fontsize=11.5, color=TEXT)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(C.FIGURES / "fig2_weekend_length_by_metric.png", dpi=200)
    plt.close(fig)


def fig_break_scan(R):
    s = R["A1_break_scan_BTC"]
    items = [(k, v) for k, v in s.items() if k != "_summary"]
    items.sort(key=lambda kv: pd.Timestamp(kv[1]["date"]))
    fig, ax = plt.subplots(figsize=(12, 4.6))
    for i, (k, v) in enumerate(items):
        if k.startswith("placebo"):
            c, lab = GREY, pd.Timestamp(v["date"]).strftime("%b %Y") + "\nplacebo"
        elif k == "ETF launch":
            c, lab = COL["pre"], "Jan 2024\nETF launch"
        else:
            c, lab = TEXT, pd.Timestamp(v["date"]).strftime("%b %Y") + ("\nAldhahi break" if "Nov" in k else "\narXiv break")
        lo, hi = v["dW_ci"]
        ax.plot([i, i], [lo, hi], color=c, lw=2, solid_capstyle="round")
        ax.plot([i], [v["dW"]], "o", color=c, ms=9, mec="white", mew=1.5)
        ax.text(i, -0.78, lab, ha="center", va="top", fontsize=8, color=TEXT2)
    ax.axhline(0, color=GREY, lw=1)
    d = C.DELTA_W["BTC"]
    ax.axhline(d, color=TEXT2, lw=1, ls=(0, (3, 3)))
    ax.text(-0.5, d + 0.02, f"smallest meaningful rise δ = {d:.3f}", ha="left", fontsize=8, color=TEXT2)
    ax.set_xticks([])
    ax.set_xlim(-0.6, len(items) - 0.4)
    ax.set_ylim(-0.8, 0.65)
    ax.set_ylabel("change in W, 2 years after vs 2 years before")
    ax.set_title("Is January 2024 special? Change in W around candidate break dates (symmetric 104-week windows, 95% CI). "
                 "Hypothesis predicts a rise.", loc="left", fontsize=10)
    _grid(ax)
    fig.tight_layout()
    fig.savefig(C.FIGURES / "fig3_break_dates.png", dpi=200)
    plt.close(fig)


def fig_rolling(R):
    rows = R["A2_rolling_BTC"]
    x = pd.to_datetime([r["mid"] for r in rows])
    W = np.array([r["W"] for r in rows])
    lo = np.array([r["W_ci"][0] for r in rows])
    hi = np.array([r["W_ci"][1] for r in rows])
    fig, ax = plt.subplots(figsize=(12, 4.3))
    ax.fill_between(x, lo, hi, color=COL["pre"], alpha=0.15, lw=0)
    ax.plot(x, W, color=COL["pre"], lw=2, marker="o", ms=6, mec="white", mew=1)
    ax.axhline(0, color=GREY, lw=1)
    for d, t, ha in [("2021-11-01", "Nov 2021 (Aldhahi break)", "center"), ("2023-10-01", "Oct 2023 (arXiv break) ", "right"),
                     ("2024-01-11", " ETF launch", "left")]:
        ax.axvline(pd.Timestamp(d), color=TEXT2, lw=1, ls=(0, (3, 3)))
        ax.text(pd.Timestamp(d), 0.62, t, fontsize=8, color=TEXT2, ha=ha, va="top",
                bbox=dict(fc="white", ec="none", pad=1))
    ax.set_ylim(-0.4, 0.65)
    ax.set_ylabel("W (rolling 104-week window)")
    ax.set_xlabel("window midpoint (each point covers ±1 year around it)")
    ax.set_title("Gradual drift or a break? Rolling weekend excess carryover W for BTC, 95% CI band. "
                 "Windows overlap heavily, so neighbouring points are not independent.", loc="left", fontsize=10)
    _grid(ax)
    fig.tight_layout()
    fig.savefig(C.FIGURES / "fig4_rolling_W.png", dpi=200)
    plt.close(fig)


def main():
    R = json.loads((C.RESULTS / "results.json").read_text())
    C.FIGURES.mkdir(exist_ok=True)
    fig_fading_curve(R)
    fig_by_metric(R)
    fig_break_scan(R)
    fig_rolling(R)
    print("figures written")


if __name__ == "__main__":
    main()
