# Does Bitcoin's Volatility Take Weekends Off?

An individual research project for a college quant finance club. Everything here is reproducible with
one command (`python run_all.py`). The analysis plan was written and pushed **before** any
weekend statistic was computed ([`PLAN.md`](PLAN.md); see its amendment log and the git history).

> **Short answer.** Before US spot ETFs, a Bitcoin weekend "felt" like roughly **1.7 weekdays** to
> volatility's memory, not 3, but that estimate is fragile. During the ETF period it felt like about
> **2.8 days**, with a very wide interval. **The test of my hypothesis (weekends got shorter after
> ETFs) is inconclusive.** The point estimate actually moves the *other* way, and falls of similar size
> show up at placebo dates before the ETFs existed. The design had only about a 20% chance
> of detecting even a large effect, so "inconclusive" here does **not** mean "no effect".

---

## Contents
1. [The question](#1-the-question)
2. [The answer in plain English](#2-the-answer-in-plain-english)
3. [Charts](#3-charts)
4. [Data](#4-data)
5. [Method](#5-method)
6. [Results](#6-results)
7. [Power: what this design could and could not detect](#7-power-what-this-design-could-and-could-not-detect)
8. [Alternative explanations](#8-alternative-explanations)
9. [Assumptions (with reasons)](#9-assumptions-with-reasons)
10. [Limitations](#10-limitations)
11. [Prior work, and what this project adds](#11-prior-work-and-what-this-project-adds)
12. [Every test that was run](#12-every-test-that-was-run)
13. [How to reproduce](#13-how-to-reproduce)
14. [Use of AI](#14-use-of-ai)

---

## 1. The question

Volatility has memory: a wild Tuesday tends to be followed by a wild Wednesday, and that memory fades
over the following days. Bitcoin trades 24/7, but much of the financial world does not. So **how
long does a weekend feel to Bitcoin's volatility?**

* If volatility's memory fades on **clock time**, Friday → Monday is 3 days, so a weekend should feel
  like **3** midweek days.
* If it fades only while **US markets are open**, the weekend is one step (Friday close → Monday
  open), so it should feel like about **1** day.

I estimate this **effective weekend length, L**, and test whether it changed over time.

**My hypothesis** (written before seeing any data; [`PLAN.md`](PLAN.md) §2):

> After US spot Bitcoin ETFs launched in January 2024, weekends became "shorter" for Bitcoin's
> volatility: Friday's volatility carried over to Monday as if fewer days had passed than before
> ETFs. My reasoning: ETFs hold only about 6% of Bitcoin's supply, but their trading may still affect
> volatility. That trading stops on Friday and resumes on Monday, so volatility's memory may partly
> pause in between.

This is framed around the **US market schedule**, not "institutions". Timing alone cannot show that
ETFs *caused* any change.

**Periods ("regimes")**

| # | Period | BTC dates (New York days) | Eligible Fri→Mon weekends |
|---|---|---|---|
| 1 | Before US spot ETFs | 2018-01-01 → 2024-01-10 | 259 |
| 2 | ETFs trading, CME crypto futures closed at weekends | 2024-01-11 → 2026-05-28 | 109 |
| 3 | CME crypto futures trade 24/7 (**exploratory**) | 2026-05-29 → 2026-12-18 | 26 |

## 2. The answer in plain English

**How long did a weekend feel?** (95% block-bootstrap intervals)

| Period | Weekend length L (days) | Excludes 1 day? | Excludes 3 days? | Reading |
|---|---|---|---|---|
| Before ETFs | **1.66** [0.91, 2.84] | no | **yes** | Shorter than clock time, but see the fragility note below |
| ETFs trading | **2.77** [0.93, 6.52] | no | no | Can't tell |
| CME 24/7 (exploratory, 26 weekends) | 0.36 [−1.05, 0.91] | yes | yes | Not a believable "length" (less than one day); see §6.6 |

**Did weekends get shorter after ETFs? Inconclusive.**

* The decision statistic W (explained in §5) changed by **ΔW = −0.159, 95% CI [−0.383, +0.104]**.
  My hypothesis predicts ΔW > 0. The point estimate goes the *opposite* way: weekends, if anything,
  got *longer* (ΔL = +1.12 days, CI [−1.12, +4.84]).
* By the rule fixed in advance this is **inconclusive**, not "wrong". The interval still contains the
  smallest rise I decided would matter (δ = 0.053, equivalent to L falling from 3 to 2.5 days).
* Bitcoin's volatility memory is **not** sharply different around January 2024. W was already drifting
  down before the ETFs. Falls of similar size (−0.14 to −0.30) occur at 5 of 9 placebo dates in
  2020–2022, and 7 of the 9 placebo dates show a *larger* ΔW (more in the hypothesis's direction)
  than the ETF date (§8).

**Three caveats that matter more than the headline:**

1. **The pre-ETF "shorter than 3 days" result is fragile.** Drop the weeks containing the most extreme
   1% of volatility surprises and pre-ETF L becomes **2.87** [1.26, 6.85], i.e. clock time. Without
   the local-level adjustment, its interval also includes 3. So I would not claim that weekends ever
   reliably felt shorter than 3 days.
2. **Low power.** In simulation, this design detects a fall from 3 to 1.5 days only about **20%** of
   the time. **"Inconclusive" does not mean "no effect".** It means this sample cannot tell.
3. **The CME 24/7 period looks very different** (Friday→Monday carryover 0.84 vs about 0.5 before),
   but it has only 26 weekends, was declared exploratory in advance, and has no explanation I could
   test. It goes the *opposite* way to what a naive "CME closures cause the weekend pause" story would
   predict (24/7 trading should push weekends toward clock time, W ≈ 0).

**Other questions** (all secondary, Holm-adjusted; none significant after adjustment):

* US-hours volatility does **not** carry across the weekend better than other-hours volatility (§6.3).
* Sunday predicts Monday much better than Friday does, but the midweek control shows exactly the same
  pattern (the nearer day always wins), so that is not evidence of a weekend pause (§6.4).
* A Monday-forecasting model with a Friday→Monday term helped slightly in the ETF period (1.8% lower
  error, raw p = 0.014), but this does not survive the multiple-testing correction (Holm p = 0.108).

## 3. Charts

**Figure 1: The fading curve, with each period's weekend placed on it.** Dots are the midweek
carryover at gaps of 1, 2 and 3 days. The line is the fitted fade. The marked point is
Friday→Monday, placed at the gap that would give the same carryover, i.e. at L.

![Fading curve](figures/fig1_fading_curve.png)

**Figure 2: Weekend length by metric, before vs after ETFs, with 95% intervals.** Left: L in days
(1 = market time, 3 = clock time). Right: W (0 = clock time, above 0 = shorter weekend). Arrows mean
the interval runs off the chart.

![Weekend length by metric](figures/fig2_weekend_length_by_metric.png)

**Figure 3: Is January 2024 special?** The change in W across symmetric two-year windows around the
ETF launch, two rival break dates from the literature, and nine placebo dates.

![Break dates](figures/fig3_break_dates.png)

**Figure 4: Rolling W (two-year windows, stepped every 13 weeks).** A gradual drift and a rebound,
not a clean break at the ETF launch.

![Rolling W](figures/fig4_rolling_W.png)

## 4. Data

* **Source.** Binance spot 5-minute bars (`BTCUSDT`, `ETHUSDT`) from `data.binance.vision`: 254 files
  (monthly 2017-12 → 2026-11, daily 2026-12-01 → 2026-12-19). **All checksums were verified** against
  Binance's published SHA-256 files. Raw data is downloaded to `data/` and is **not committed**.
* **Cross-check.** Coinbase Exchange `BTC-USD` / `ETH-USD` 5-minute candles for five sample months.
* **Sample.** New York calendar days 2018-01-01 → 2026-12-18 (3,274 days).

**Quality checks** (`results/data_quality.json`):

| Check | BTCUSDT result | What I did |
|---|---|---|
| Timestamp units | milliseconds in 85 files, **microseconds from 2025-01** (42 files), never mixed within a file | Unit detected per row (values > 10¹⁴ are µs); a unit test checks both give the same times |
| Duplicates | 0 | — |
| Rows off the 5-minute grid | 241, all just after the Feb 2018 exchange outage | Dropped; those days are dropped anyway |
| Missing bars | 1,860 absent + 68 zero-volume | Treated as missing |
| Days dropped (> 14 of 288 bars missing) | 35 of 3,274 (mostly 2018–2021 outages) | Dropped from every pair |
| Coinbase vs Binance, 2021-11 / 2024-01 / 2025-06 / 2026-10 | 5-min return corr 0.996; daily log-RV corr ≥ 0.999; RV ratio 0.99–1.01 | Binance USDT is a good proxy |
| Coinbase vs Binance, 2019-03 | return corr 0.81; log-RV corr 0.94; Coinbase RV 24% lower | Early Binance BTC is noisier: a limitation (§10) |

## 5. Method

**Step 1: daily volatility.** For each New York calendar day, realized variance is
RV = Σ r², summed over the 288 five-minute log returns. I work with **y = ln RV**, because RV is very
skewed and volatility shocks are multiplicative. Daylight-saving days (Sundays with 276 or 300 bars)
are rescaled to 24 hours.

*Why New York days, not UTC:* the hypothesis is about the US schedule. A New York day keeps the US
session whole. With UTC days, "Monday" would begin at 7–8 pm New York time on Sunday. UTC days are run
as a robustness check.

**Step 2: surprises.** Volatility's overall level drifts a lot (mean daily RV fell about 60% from the
pre-ETF to the ETF period). So each day is measured against a **local level ℓ**, the mean of y over the
previous 28 days (past data only; every 28-day window holds four of each weekday). For a pair of days
s → t:

* surprise on the first day: u = y_s − ℓ_s
* outcome on the second day: v = y_t − ℓ_s (against the same level, known before s)

**Step 3: carryover by pair type.** For each ordered weekday pair (e.g. Tue→Thu), the carryover ρ is
the correlation of u and v across all such pairs in a period. Doing this *within* each pair type
automatically removes "Mondays are quieter"-type weekday effects, without estimating them.

| Gap | Midweek pair types (never cross a weekend or a US holiday) |
|---|---|
| 1 day | Mon→Tue, Tue→Wed, Wed→Thu, Thu→Fri |
| 2 days | Mon→Wed, Tue→Thu, Wed→Fri |
| 3 days | Mon→Thu, Tue→Fri |
| weekend | **Fri→Mon** (3 calendar days) |

**Step 4: the fading curve and L.** Average the pair types at each gap (on the Fisher scale), giving
ρ̄(1), ρ̄(2), ρ̄(3). Fit a straight line ln ρ̄(h) = a + b·h. The slope b is the fade per weekday. The
**effective weekend length** is the gap at which the midweek curve reaches Friday→Monday's carryover:

  **L = (ln ρ_Fri→Mon − a) / b**

L is not forced into [1, 3]. If the curve doesn't fade steadily (ρ̄(1) > ρ̄(2) > ρ̄(3) > 0 fails), or
L is undefined in more than 10% of bootstrap draws, I report "**not measurable**" instead of forcing a
number.

**Step 5: the decision statistic W.** L divides by the fade rate b, which makes it noisy. The main
test therefore uses a simpler comparison:

  **W = atanh(ρ_Fri→Mon) − ½ [atanh(ρ_Mon→Thu) + atanh(ρ_Tue→Fri)]**

Both sides span exactly 3 calendar days. Under clock time W ≈ 0. A weekend that "feels shorter" gives
W > 0. My hypothesis predicts **ΔW = W_ETF − W_pre > 0**.

* **Smallest meaningful change, fixed before any weekend data was seen:** δ = 0.0527 (BTC), which is
  the rise in W that matches L falling from 3 to 2.5 days on the pre-ETF midweek curve. For ETH,
  δ = 0.0458.
* **Decision rule** (95% interval for ΔW):
  * **Supported** if the lower bound is > 0.
  * **Wrong** if the upper bound is < δ.
  * **Inconclusive** otherwise.
* **Caveat:** W also moves if the *midweek* fade rate changes. It is always read together with b and L.

**Step 6: uncertainty.** A **moving-block bootstrap by week**: weeks run Monday–Sunday; I resample
blocks of 4 consecutive weeks (circularly), 2,000 times, with a fixed seed. Blocks keep the
week-to-week dependence of volatility. Periods are resampled independently, and the interval for a
change comes from the difference of the draws.

**Step 7: holidays (decided in advance).** Both days of every pair must be NYSE trading days, and
midweek pairs may not span a holiday. **Long weekends (Good Friday, Memorial Day, …) are excluded**:
they are a different "treatment" (4 days, two closed weekdays) and too few to study (BTC: 42 pre, 15
ETF, 3 CME 24/7).

**Step 8: the method was validated on simulated data first.** I simulated log-RV as a slow component
plus a fast component plus noise. The fast component's weekend steps were set to a known L. The model
was calibrated to the pre-ETF **midweek** curve only (simulated ρ̄ = 0.608, 0.473, 0.402 vs real
0.611, 0.474, 0.404). On a long simulation the estimator recovers L = 1 and L = 3 (a unit test), and on
the real calendar it is roughly unbiased at L = 1 and L = 3 (see §7).

## 6. Results

### 6.1 Main test (BTC): the raw carryover numbers

| Period | ρ̄(1) | ρ̄(2) | ρ̄(3) | ρ Fri→Mon [95% CI] | fade b [95% CI] | **L** [95% CI] | **W** [95% CI] |
|---|---|---|---|---|---|---|---|
| Before ETFs | 0.613 | 0.476 | 0.405 | 0.527 [0.413, 0.632] | −0.207 [−0.293, −0.135] | **1.66** [0.91, 2.84] | **0.156** [−0.002, 0.315] |
| ETFs trading | 0.618 | 0.488 | 0.474 | 0.472 [0.333, 0.629] | −0.132 [−0.246, −0.057] | **2.77** [0.93, 6.52] | **−0.003** [−0.175, 0.210] |
| CME 24/7 (exploratory) | 0.661 | 0.425 | 0.301 | 0.838 [0.716, 0.928] | −0.393 [−1.155, −0.120] | 0.36 [−1.05, 0.91] | 0.904 [0.453, 1.424] |

**The change at the ETF launch (the hypothesis test):**

| Statistic | Change, pre → ETF | 95% CI | Verdict |
|---|---|---|---|
| **ΔW (decision test)** | **−0.159** | [−0.383, 0.104] | **Inconclusive** (one-sided p for ΔW > 0: 0.887) |
| ΔL (reported) | +1.12 days | [−1.12, 4.84] | Inconclusive |

Reading W and the fade rate together, as planned: in the ETF period, midweek fading slowed (b from
−0.207 to −0.132; the 3-day midweek carryover rose from 0.405 to 0.474), *and* Friday→Monday carryover
fell (0.527 → 0.472). Both push W down. L, which rescales by b, also moved toward a *longer* weekend.
So both measures lean the same way, against the hypothesis, but neither is distinguishable from no
change.

### 6.2 Robustness of the main test (BTC)

Every variant was specified in advance. **Every one is inconclusive for the ETF change.**

| Variant | L before | L ETF | ΔW [95% CI] |
|---|---|---|---|
| Main (NY days, 4-week blocks, local level) | 1.66 [0.91, 2.84] | 2.77 [0.93, 6.52] | −0.159 [−0.383, 0.104] |
| UTC days | 1.75 [1.01, 2.93] | 2.74 [0.32, 9.73] | −0.165 [−0.406, 0.100] |
| 1-week blocks | 1.66 [0.86, 2.97] | 2.77 [0.96, 6.52] | −0.159 [−0.414, 0.105] |
| 8-week blocks | 1.66 [0.99, 2.78] | 2.77 [1.24, 5.89] | −0.159 [−0.367, 0.075] |
| No local level (plain ln RV) | 1.69 [0.68, 3.14] | 3.19 [1.53, 6.05] | −0.163 [−0.396, 0.104] |
| Spearman (rank) correlations | 1.54 [0.63, 2.73] | not measurable (no steady fade) | −0.122 [−0.381, 0.154] |
| **Drop weeks with a top-1% surprise** | **2.87 [1.26, 6.85]** | 2.28 [0.63, 6.32] | **+0.053** [−0.213, 0.336] |
| Drop 8 weeks either side of the ETF launch | 1.61 [0.85, 2.80] | 2.62 [0.64, 6.67] | −0.150 [−0.376, 0.113] |

The row in bold is the most important one. Without the most extreme weeks, the pre-ETF weekend looks
like clock time (W = −0.011), and the sign of ΔW flips to the hypothesis's direction (still
inconclusive). The pre-ETF "shorter weekend" therefore rests on a small number of extreme weeks.

### 6.3 Second test: which hours carry across the weekend better?

Each weekday's RV was split into **US hours** (09:30–16:00 New York) and **other hours**. Each part was
used as the surprise, with total volatility as the outcome. D_W = W_US − W_other > 0 would mean
US-hours shocks carry across the weekend better (relative to midweek).

| Period | W, US-hours source | W, other-hours source | D_W [95% CI] |
|---|---|---|---|
| Before ETFs | 0.090 | 0.159 | −0.069 [−0.222, 0.081] |
| ETFs trading | 0.023 | 0.017 | 0.006 [−0.194, 0.200] |
| CME 24/7 (exploratory) | 0.750 | 0.770 | −0.020 [−0.705, 0.598] |

Change pre → ETF: ΔD_W = 0.075 [−0.185, 0.324], p = 0.588 (Holm 1.0). **No evidence that US-hours
volatility carries over differently.** For reference, L from US-hours shocks is 1.75 [0.13, 5.16] pre and
2.14 [−2.69, 15.0] ETF. From other-hours shocks it is 1.63 [0.95, 2.91] and 2.60 [1.09, 5.52].

### 6.4 Supporting tests (secondary)

| Test | What it asks | Result |
|---|---|---|
| **S1 Friday vs Sunday** | Regress Monday on Friday and Sunday surprises; control: Thursday on Monday and Wednesday (also 3 days and 1 day before). G = (β_Fri − β_Sun) − (β_Mon − β_Wed); clock time gives G ≈ 0 | Pre: β_Fri 0.24, β_Sun 0.61, β_Mon 0.10, β_Wed 0.55 → **G = 0.07** [−0.22, 0.35]. ETF: G = 0.05 [−0.43, 0.59]. ΔG = −0.02 [−0.57, 0.59], p = 0.96 |
| **S2 Volume** | Same estimator on ln(daily volume) | L pre 2.15 [1.35, 3.39], ETF 3.98 [2.00, 9.32]. ΔW = −0.182 [−0.399, 0.055], p = 0.118. CME 24/7: **not measurable** (no steady fade) |
| **S3a Continuous part** (bipower variation) | Same estimator on ln BV | L 1.79 [1.03, 3.06] → 2.81 [1.01, 6.62]; ΔW = −0.138 [−0.369, 0.131], p = 0.344 (mirrors total RV) |
| **S3b Jump part** ln(RV/BV) | Same estimator | **Not measurable in any period.** Midweek carryover is tiny and doesn't fade (ρ̄ = 0.09, 0.11, 0.08 pre). ΔW = −0.001, p = 0.971 |
| **S4 Monday forecasts (HAR, out-of-sample)** | Does adding a Monday×Friday term (model C) beat a standard calendar HAR (model A)? | Pre (221 Mondays): C is 0.6% *worse*, p = 0.27. **ETF (113 Mondays): C is 1.8% better, t = 2.47, p = 0.014**. CME 24/7 (28): 1.2% better, p = 0.59 |
| S4 descriptive: market-time HAR (model B) | A HAR on trading days only (i.e. assumes L = 1) | Pre: **33% higher error** than the calendar HAR (p = 0.0005). ETF: 19% higher (p = 0.24). CME 24/7: 25% *lower* (p = 0.086, exploratory) |
| **ETH replication** (own ETF date 2024-07-23) | Main test on ETH | L pre 1.60 [0.71, 2.79], ETF 1.63 [0.27, 4.22]. ΔW = −0.008 [−0.249, 0.267], **inconclusive**. CME 24/7: L not measurable (12% undefined draws); W = 0.74 |

Ignoring weekend days entirely (model B) forecasts Monday much worse before the ETFs. Weekend days
therefore contain real information about Monday, which fits a weekend that is *not* a pure pause.

**Multiple-testing correction (Holm, family of 8, as planned):**

| Test | Raw p | Holm p |
|---|---|---|
| Second test: ΔD_W | 0.588 | 1.000 |
| S1: ΔG | 0.960 | 1.000 |
| S2: ΔW volume | 0.118 | 0.826 |
| S3: ΔW continuous | 0.344 | 1.000 |
| S3: ΔW jump ratio | 0.971 | 1.000 |
| S4: HAR C vs A, pre-ETF | 0.270 | 1.000 |
| **S4: HAR C vs A, ETF** | **0.014** | **0.108** |
| ETH replication: ΔW | 0.994 | 1.000 |

Nothing is significant at 5% after correction.

### 6.5 Was it a break, or a trend?

* **Rolling two-year windows** (Figure 4): W ≈ 0.19–0.25 in windows centred 2019, falls to ≈ −0.05
  (centred late 2021), rebounds to 0.26 (centred Sep 2022), and sits near 0 (−0.02 to 0.06) in
  windows centred after the ETF launch.
* **Splitting the pre-ETF period:** 2018–2020 L = 1.11 [0.09, 2.92], W = 0.227; 2021 → ETF L = 2.41
  [1.16, 4.99], W = 0.066; ETF L = 2.77, W = −0.003. ΔW 2018–20 → 2021–ETF = −0.161 [−0.483, 0.163].
  ΔW 2021–ETF → ETF = −0.068 [−0.344, 0.229]. Most of the fall in W came **before** the ETFs.

### 6.6 CME 24/7 period (exploratory, 26 weekends)

* Friday→Monday carryover is very high: ρ = 0.838 [0.716, 0.928]. W = 0.904 [0.453, 1.424].
* Change from the ETF period: ΔW = 0.906 [0.404, 1.439]. Bootstrap SD 0.259 → **minimum detectable
  effect ≈ 0.73** (80% power). The observed change exceeds it.
* **Why I don't believe this as a weekend "length":** L = 0.36 would mean the weekend is shorter than a
  single weekday, which has no sensible interpretation. The midweek 3-day pairs are weak here
  (Mon→Thu 0.20, Tue→Fri 0.39, from 27 and 26 pairs), which inflates W.
* **Exploratory check (added after seeing the result, `EXPLORATORY_regime3_check_BTC` in
  results.json):** the high Fri→Mon carryover is not one weekend (leave-one-out range 0.80–0.87), not
  outliers (Spearman 0.87), and not the Nov–Dec 2026 volatility surge (0.88 on the 20 weekends before
  November). Friday is unusually volatile in this period (1.42× the weekday mean).
* I have **no tested explanation**. With 26 weekends (about 7 independent four-week blocks), this is a
  description, not a finding.

## 7. Power: what this design could and could not detect

Before touching any weekend data, I simulated 200 histories on BTC's real calendar (real holidays,
real dropped days). Each used the model calibrated to the pre-ETF **midweek** curve, with true L = 3
before the ETF date and a chosen L afterwards. Every history went through the full estimator with 500
bootstrap draws (`results/power.json`).

| True L after ETFs | P(ΔW test says "Supported") | P(ΔL test says "Supported") | P(ΔW test says "Wrong") | mean L̂ after (sd) | 95% CI coverage of true L, before / after |
|---|---|---|---|---|---|
| 3.0 (no change) | 5.0% | 5.5% | 7.0% | 3.15 (1.44) | 94.5% / 89.5% |
| 2.5 | 7.0% | 6.0% | 5.5% | 2.80 (1.19) | 92.0% / 91.5% |
| 2.0 | 8.0% | 9.0% | 2.0% | 2.42 (1.05) | 94.0% / 94.0% |
| 1.5 | **20.5%** | **20.5%** | 0.5% | 1.92 (0.85) | 92.0% / 93.5% |
| 1.0 (pure market time) | 54% | 58% | 0% | 1.08 (0.66) | 95.0% / 93.0% |

**What this means:**

* An outside estimate suggested ~20% power for a fall from 3 to 1.5 days. **My simulation confirms
  it.** W is no more powerful than L. It was chosen because it is always defined, not for power.
* The false-positive rate with no change is about 5%, as intended. Intervals cover the truth about
  90–95% of the time.
* **"Inconclusive" was the most likely outcome even if my hypothesis were true**, unless the true
  change were close to the full shift from clock time to market time. The design reaches "wrong" only
  7% of the time even when nothing changed. **So an inconclusive result is not evidence of no
  effect.**
* L̂ is roughly unbiased at 1 and 3 but skews upward in between (mean 1.92 when the truth is 1.5).
* CME 24/7 period: the simulated SD of ΔW versus the ETF period is 0.23–0.30, so the minimum
  detectable effect is about 0.7 in W units. That is roughly **2.8 times the entire clock-to-market
  move** (W rises only about 0.26 when L goes from 3 to 1). That period cannot detect any plausible
  change, which is why it was declared exploratory in advance.

## 8. Alternative explanations

| # | Alternative | Check | Result |
|---|---|---|---|
| A1 | The real break is elsewhere (Nov 2021 per Aldhahi; Oct 2023 per Ebadollahyvahed & Umeorah), or any date would "work" | ΔW in symmetric 104-week windows around each date, plus 9 placebo dates (quarterly 2020-01 → 2022-01) | ETF −0.191 [−0.514, 0.144]; Nov 2021 +0.111 [−0.220, 0.519]; Oct 2023 −0.298 [−0.640, 0.063]. Placebos: −0.143, −0.138, −0.176, −0.253, −0.302, +0.002, +0.072, +0.144, +0.128. **7 of 9 placebos show a larger ΔW than the ETF date, and 5 of 9 show falls of similar size.** January 2024 is not special (Figure 3) |
| A2 | A gradual trend, not a break | Rolling windows; split of the pre-ETF period | W drifted down from 2019 to 2021, rebounded in 2022, and was near 0 after the ETFs. Most of the decline predates the ETFs (§6.5) |
| A3 | Thinner weekend trading makes Sunday/Monday noisier | Noise ratio RV(5-min)/RV(30-min) and volume by weekday | Saturday volume fell from 0.65 to 0.46 of the weekday mean (Sunday 0.74 → 0.67). But the noise ratio did **not** rise on Monday (1.08 → 1.03) or Sunday (1.09 → 1.07). Noise doesn't explain the pattern |
| A4 | A change in overall volatility level, or a few extreme days | Local level (built in); rank correlations; dropping extreme weeks | Mean daily RV fell about 60% (0.00166 → 0.00066); the local level and correlations absorb this. **Extreme weeks matter a lot for the pre-ETF level of L** (§6.2), less for the change |
| A5 | Other events around January 2024 (BlackRock filing Jun 2023, Binance–DOJ settlement Nov 2023, halving Apr 2024, US election Nov 2024, ETH ETFs Jul 2024) | Drop 8 weeks either side of the launch | ΔW = −0.150 [−0.376, 0.113], unchanged. Timing alone cannot separate these events |
| A6 | Day-boundary choice | UTC days | Same conclusion (§6.2) |
| A7 | Bootstrap and level choices | 1- and 8-week blocks; no local level | Same conclusion (§6.2) |

## 9. Assumptions (with reasons)

| Assumption | Reason |
|---|---|
| Binance BTCUSDT 5-minute bars represent "Bitcoin's volatility" | Largest-volume spot venue; matches Coinbase USD almost exactly from 2021 on |
| 5-minute sampling | Standard compromise between using more data and avoiding microstructure noise |
| Log RV | RV is right-skewed; log volatility is close to Gaussian and shocks are multiplicative |
| New York calendar days | The hypothesis concerns the US schedule; UTC tested as an alternative |
| Drop days with > 5% missing bars | A partial day under-measures RV; 5% caps the damage at about one hour |
| Carryover = correlation within each weekday-pair type | Removes weekday level and scale differences without estimating them |
| 28-day past-only local level | Removes slow swings in volatility that would otherwise add the same correlation to every gap; weekday-balanced |
| Midweek fading is log-linear over 1–3 days | Simplest curve with a rate; exact if the short-run part is AR(1) and noise only scales the curve; checked in simulation |
| Mondays are comparable to midweek days | Any Monday-specific bias is constant across periods, so the *change* is protected even if the level of L is not |
| Long weekends excluded; half-days treated as normal | A different "treatment" (4 days) and too few; decided in advance |
| 4-week bootstrap blocks | Volatility dependence fades over weeks; 1 and 8 weeks tested |
| Smallest meaningful change = L falling 0.5 days (δ_W = 0.053) | A quarter of the clock-vs-market range; translated to W using midweek data only, before seeing weekends |
| W as the decision statistic | Always defined (no division by the fade rate); same power as ΔL |
| A pair belongs to the period of its first day; both days must be in that period | Prevents pairs straddling a regime change |

## 10. Limitations

* **Low power.** About 20% to detect a fall from 3 to 1.5 days (§7). This is the biggest limitation:
  the data available since January 2024 (109 eligible weekends) are simply too few.
* **The pre-ETF estimate of L is fragile.** It depends on a small number of extreme weeks and on the
  local-level adjustment (§6.2).
* **W depends on the midweek fade rate,** which itself changed (b from −0.207 to −0.132). The midweek
  curve in the ETF period is also not quite log-linear (ρ̄(2) = 0.488 vs ρ̄(3) = 0.474).
* **One venue, USDT quote.** Coinbase was checked on five sample months only. Early (2019) Binance BTC
  data are noisier than Coinbase's.
* **Timing is not causation.** The ETF launch is close in time to other events (A5), and weekend
  carryover was already drifting before it (A2).
* **The CME 24/7 period is tiny** (26 weekends, about 7 independent blocks), and its result is
  unexplained.
* **Linear association only.** Correlations of log-RV surprises ignore nonlinear or asymmetric
  dependence. HAR forecasts were compared with squared error only.
* The sample ends 2026-12-18.

## 11. Prior work, and what this project adds

Both recent papers below were read in full.

* **Ebadollahyvahed & Umeorah (2026), "Weekend Crypto Volatility and Monday Market Risk", arXiv
  2610.35702.**
  * Data: daily Yahoo Finance data, with variance from the Garman–Klass range estimator on UTC days.
  * Finding: a weekend crypto-volatility factor predicts **traditional assets'** (S&P 500, gold, IEF)
    Monday variance after 2024. They find a sup-Wald break in October 2023, which I test as a rival
    date (A1).
  * What it doesn't do: model crypto's *own* Friday→Monday persistence, use intraday data, or
    estimate an effective weekend length.
* **Aldhahi (2026), "Bitcoin on Wall Street Time", J. Risk Financial Manag. 19(9):707.**
  * Data: hourly Kraken data.
  * Findings: the share of variance in US hours rose, and the intraday peak follows US daylight saving
    and NYSE holidays after 2021. PELT finds one break in **November 2021**, with no local break at the
    ETF approval.
  * The paper shows that naive whole-sample before/after contrasts are "significant" at 100% of random
    dates on a trending series. That lesson is why A1 and A2 use symmetric windows and placebos here.
  * What it doesn't do: it studies *when* in the week variance occurs and *how big* it is, not
    *persistence* across the weekend.
* **Trading-time literature.**
  * French & Roll (1986): stock variance over a weekend is only slightly larger than over one weekday,
    so variance accrues mainly in trading time.
  * Clark (1973): prices run on an "information clock".
  * For stocks the effect is partly mechanical, because markets are shut. Bitcoin trades 24/7, so any
    weekend "pause" would have to come from the rhythm of other markets, which makes it a cleaner test.
* **Other.** Mourey, Shahrour & Şoiman (2025, FRL): weekend crypto *returns* predict Monday *stock*
  returns. Day-of-week studies model the *level* of weekend volatility, not its carryover.

**What this project adds:**

* A measure of **how long a weekend "feels" to Bitcoin's own volatility memory**, in units of midweek
  days. It uses 5-minute data, weekday-pair correlations that need no weekday adjustment, and a
  pre-registered decision rule.
* A test of whether that length changed at the ETF launch, checked against rival break dates and
  placebos, with an honest power analysis.

I found no prior estimate of an effective weekend length for Bitcoin.

## 12. Every test that was run

Everything below appears in `results/results.json`, including results that failed or could not be
measured.

* **Pre-registered.**
  * Main test: BTC, all three periods.
  * ETH replication.
  * Seven robustness variants.
  * Second test (US vs other hours).
  * S1–S4.
  * A1: 12 dates.
  * A2: 26 rolling windows and the pre-ETF split.
  * A3: noise and volume.
  * Holm table.
* **"Not measurable" outcomes** (reported, not forced):
  * S3 jump ratio, all periods.
  * Spearman variant, ETF period.
  * Volume, CME 24/7.
  * ETH, CME 24/7.
* **Simulation and power** (before any weekend data): 5 scenarios × 200 histories.
* **Unit tests** (`tests/`, 7 tests, all pass):
  * Timestamp units.
  * RV arithmetic and the daylight-saving rescale.
  * Pairs never cross a weekend or holiday.
  * The estimator recovers known L = 1 and L = 3 in simulation.
  * The bootstrap preserves sample size.
  * Holm adjustment.
* **Exploratory, added after seeing results:** the CME 24/7 check in §6.6. Nothing else was added.
* **Changes to the plan:** one amendment, made before any weekend statistic was computed. It switched
  the decision statistic from ΔL to ΔW after a power check, added the October 2023 rival date, and
  corrected the regime-3 weekend count (see `PLAN.md`).

## 13. How to reproduce

```bash
pip install -r requirements.txt
python run_all.py
```

This downloads the data (checksum-verified; cached files are skipped), runs the quality checks, the
calibration and power simulation (several minutes), the full analysis, the figures and the unit tests.
`python run_all.py --skip-power` reuses `results/power.json`. Fixed seed: 20261220.

| Path | Contents |
|---|---|
| `PLAN.md` | Pre-registered plan and amendment log |
| `src/config.py` | All dates, constants and thresholds |
| `src/download.py`, `load.py`, `qc.py` | Download, parsing and data quality |
| `src/features.py`, `data.py` | Daily RV, bipower variation, US/other hours, volume |
| `src/weekend.py` | Pairs, carryover, fading curve, L, W, block bootstrap |
| `src/simulate.py`, `power.py` | Simulation model, calibration, power |
| `src/analysis.py` | Every test in the plan → `results/results.json` |
| `src/figures.py` | Figures → `figures/` |
| `tests/` | Unit tests |
| `results/` | Data-quality, power and analysis output; HAR Monday forecasts |

Raw data (`data/`) is git-ignored.

## 14. Use of AI

This project was built with heavy help from an AI coding assistant (Claude Code, by Anthropic).

* **What I did:**
  * Set the question, the hypothesis, the regimes and the main design choices.
  * Asked for the amendment that made W the decision test and required a power check.
  * Set the rules: pre-registration, no changes after seeing results, reporting every test, and no
    machine learning.
* **What the assistant did:**
  * Wrote the code, ran the simulations and analyses, and drafted this README and `PLAN.md`.
  * Read the two 2026 papers and summarised them.
* All numbers in this README come from the code and output files in this repository.
