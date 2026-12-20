# PLAN — Does Bitcoin's Volatility Take Weekends Off?

This plan was written and pushed **before any weekend statistic was computed**. Phase 1 so far has
only downloaded the data and run quality checks (`results/data_quality.json`). Anything added
after this commit that is not described here will be labelled **exploratory** in the README.

---

## 1. Question

How long does a weekend feel to Bitcoin's volatility? Friday to Monday is 3 calendar days. If
volatility's "memory" fades on clock time, the weekend should feel like about 3 days. If it fades
only while US markets are open, it should feel like about 1 day. We estimate that number, the
**effective weekend length L**, and test whether it changed over time.

## 2. Hypothesis (recorded as written by the author, before seeing any data)

> After US spot Bitcoin ETFs launched in January 2024, weekends became "shorter" for Bitcoin's
> volatility: Friday's volatility carried over to Monday as if fewer days had passed than before ETFs.
>
> My reasoning: ETFs hold only about 6% of Bitcoin's supply, but their trading may still affect
> volatility. That trading stops on Friday and resumes on Monday, so volatility's memory may partly
> pause in between.

In this project's terms: **L fell from regime 1 to regime 2.** The claim is about the US market
*schedule*, not about "institutions": many ETF holders are individuals, and timing alone cannot
show that ETFs caused any change.

(Fact check on the reasoning: 2026 industry trackers put US spot-ETF holdings at roughly 5.8–7% of
supply, depending on date and denominator, so "about 6%" is a fair approximation.)

## 3. Prior work and what this project adds

The full texts of the two recent papers could not be opened from this environment (arxiv.org and
mdpi.com are blocked by the session's network policy). The summaries below come from their
abstracts and index pages (arXiv listing, RePEc/IDEAS, search-engine abstracts), and the README
will say so.

| Work | What it does | Gap this project fills |
|---|---|---|
| Ebadollahyvahed & Umeorah (2026), *Weekend Crypto Volatility and Monday Market Risk*, arXiv 2610.35702 | Range-based variance for BTC, ETH, XRP, the S&P 500, gold and a Treasury ETF, 2017–2026. HAR models plus a common weekend-crypto factor. Weekend crypto variance predicts Monday variance of **stocks, gold and Treasuries**, weakly before 2024 and significantly after. A Friday crypto placebo does not reproduce it. No sign of ETF-flow amplification. | Its target is traditional assets' Monday variance. It does **not** ask how Bitcoin's *own* volatility memory spans the weekend, and it does not estimate a time-scale such as an effective weekend length. |
| Aldhahi (2026), *Bitcoin on Wall Street Time: Natural Experiments on the Institutionalization of a 24/7 Market*, JRFM 19(9):707 | Hourly Kraken XBT/USD data, 2016–2025. Studies **when in the day** variance happens. Daylight-saving and US-holiday natural experiments: the US-hours share falls on US holidays. PELT change-point dating finds a break in **November 2021**, with no local break at the Dec 2017 CME launch or the 2024 ETF launch. Weekend/weekday volatility ratio falls from ~0.96 (2016) to ~0.6 (2024–25). | It studies the *level and timing* of variance within the day and week, not its *persistence* across the weekend. We use its November 2021 date as a rival break. |
| French & Roll (1986, JFE); Clark (1973); the trading-time vs calendar-time literature | For stocks, weekend return variance is only ~10% above a single weekday's, so variance accrues mostly in trading time. | For stocks the market is closed, so the effect is mechanical. Bitcoin trades 24/7, so any "market-time" behaviour must come from the rhythm of *other* markets. That makes it a cleaner test of the trading-time idea. |
| Day-of-week and HAR studies of Bitcoin (e.g., Kinateder & Papavassiliou 2021; HAR papers with weekday dummies) | Bitcoin volatility is lower on weekends, and weekday dummies help HAR forecasts. | They model the weekend's *level*, not how much Friday's information survives to Monday. |

**Has effective weekend length been estimated for Bitcoin?** Searches turned up no paper that
estimates a Fri→Mon persistence time-scale for Bitcoin. One public hobby repository (not
peer-reviewed) floats, without testing, the idea that the Monday effect strengthened after ETFs. So
no twist is needed: the novelty is (i) measuring the weekend's length *in units of midweek
persistence*, and (ii) testing whether that length moved at the ETF launch, against rival dates.

## 4. Data

* **Source:** Binance spot 5-minute klines, `BTCUSDT` and `ETHUSDT`, from data.binance.vision.
  There are monthly zip files from 2017-12 to 2026-11 plus daily files for 2026-12-01 to 2026-12-19.
  All 254 files were verified against Binance's published SHA-256 checksums.
* **Cross-check:** Coinbase Exchange `BTC-USD` and `ETH-USD` 5-minute candles for five sample
  months (2019-03, 2021-11, 2024-01, 2025-06, 2026-10).
* **Sample:** New York calendar days 2018-01-01 to 2026-12-18. The first month of Binance data
  (Aug–Nov 2017, very thin) is not used.
* **Quote currency:** USDT rather than USD. From 2021 on, Coinbase USD and Binance USDT 5-minute
  returns correlate at 0.995+ and daily log-RV at ≥0.999 (table below). The USDT/USD basis matters
  for price *levels*, not for log-*returns*.

### Quality checks (done in Phase 1, `python -m src.qc`)

| Check | BTCUSDT | ETHUSDT | Action |
|---|---|---|---|
| Timestamp unit | ms in 85 files, **µs from 2025-01** (42 files), never mixed within a file | same | Detected per row (>1e14 ⇒ µs) |
| Duplicate timestamps | 0 | 0 | — |
| Rows off the 5-minute grid | 241 (all in the ~20 h after the 2018-02-08 outage; bars restarted shifted by ~1m45s) | 241 | Dropped. Those days are dropped anyway |
| Absent bars / zero-volume flat bars | 1,860 / 68 | 1,860 / 69 | Treated as missing |
| Impossible prices (high<low, close outside range) | 0 | 0 | — |
| NY days dropped (>14 of 288 bars missing) | 35 of 3,274 (exchange outages, mostly 2018–2021, plus 2023-03-24) | same 35 days | Dropped from all pairs |
| Coinbase agreement 2021-11 → 2026-10 | 5-min return corr ≥ 0.996; daily log-RV corr ≥ 0.999; RV ratio 0.99–1.01 | similar | OK |
| Coinbase agreement 2019-03 | return corr 0.81; log-RV corr 0.94; Coinbase RV 24% lower | corr 0.88; 0.99; ratio 1.00 | Early Binance BTC prices were noisier. Noted as a limitation. Our measure works within each regime and pair type, which absorbs a constant noise level but not a changing one (see §8, A3) |

## 5. Regimes (dates verified)

| # | Regime | BTC dates (NY days) | ETH dates | Source |
|---|---|---|---|---|
| 1 | Before US spot ETFs | 2018-01-01 → 2024-01-10 | 2018-01-01 → 2024-07-22 | BTC spot ETFs began trading **Thu 2024-01-11** (approved 2024-01-10). ETH spot ETFs began trading **Tue 2024-07-23** |
| 2 | ETFs trading, CME crypto futures closed at weekends | 2024-01-11 → 2026-05-28 | 2024-07-23 → 2026-05-28 | CME press releases: date set Feb 19 2026; launch confirmed Jun 1 2026 |
| 3 | CME crypto futures 24/7 (**exploratory**) | 2026-05-29 → 2026-12-18 | same | 24/7 trading began **Fri 2026-05-29, 17:30 ET**. A ~2-hour weekend maintenance window remains |

A pair of days belongs to the regime of its **first** day. Both of its days must fall in that same
regime. Regime 3 contains 29 Fri→Mon weekends (the first is May 29→Jun 1). That is too few for a
confirmatory test, so we report the effect size it could realistically detect (§7.6).

## 6. Definitions and formulas

**Day.** A New York calendar day, 00:00–24:00 America/New_York. The time-zone conversion handles
daylight saving. *Why New York:* the hypothesis is about the US market schedule. A NY day keeps each
US session whole and puts the NY weekend in the "weekend". With UTC days, "Monday" would start at
19:00/20:00 ET on Sunday, mixing Sunday evening into Monday. UTC days are run as a robustness check.

**Returns.** Let $P_i$ be the close of 5-minute bar $i$. The return is
$r_i=\ln P_i-\ln P_{i-1}$, taken between consecutive *available* closes, so a price move across a
short gap is kept. A return belongs to day $d$ if its bar opens inside $d$. This gives 288 returns
on a normal day.

**Daily realized variance (RV).** $RV_d=\sum_{i\in d} r_i^2$. On the two DST-change days a year
(both Sundays, with 276 or 300 bars), $RV_d$ is rescaled by $288/n_d$ to a 24-hour equivalent.
A day with more than 14 missing bars (5%) is dropped. The analysis variable is
$y_d=\ln RV_d$ (logs, because RV is heavily right-skewed and volatility shocks are multiplicative).

**Local level (handles changes in overall volatility).** $\ell_d$ is the mean of $y$ over the 28
calendar days $d-28,\dots,d-1$, requiring at least 20 of them. It uses only past data, and every
28-day window contains exactly four of each weekday.

**Carryover for a pair of days $s<t$.** Define the *surprise* on the first day and the
*outcome* on the second, both measured against the level known before $s$:
$$u_s=y_s-\ell_s,\qquad v_t=y_t-\ell_s .$$
For each **pair type** $k$ (an ordered pair of weekdays, e.g. Tue→Thu), the carryover is
$\rho_k=\operatorname{corr}(u_s,v_t)$ across all eligible pairs of that type in a regime.

*Why per pair type:* computing each correlation within one fixed (weekday, weekday) type removes
weekday-specific means and variances automatically. That is the adjustment for "some weekdays are
simply quieter", and it needs no estimated weekday effects at all.

**Pair types.**

| Gap $h$ (days) | Midweek types (never cross a weekend) |
|---|---|
| 1 | Mon→Tue, Tue→Wed, Wed→Thu, Thu→Fri |
| 2 | Mon→Wed, Tue→Thu, Wed→Fri |
| 3 | Mon→Thu, Tue→Fri |
| weekend | **Fri→Mon** (3 calendar days) |

**Eligibility (decided in advance; US holidays).** Both days must be NYSE trading days (calendar:
the `holidays` package's NYSE list, which includes special closures such as national days of
mourning). Midweek pairs may not span a NYSE holiday. Fri→Mon pairs are used only for ordinary
weekends where both Friday and Monday are trading days. **Long weekends (Good Friday, Memorial
Day, etc.) are excluded** from every test, because they are a different "treatment" (4 calendar
days, 2 closed weekdays) and there are only ~7 a year. Half-day sessions are treated as normal
days. Both days must be present (not dropped), and $\ell_s$ must be defined.

**Midweek fading curve.** Within each gap $h$, average the types on the Fisher scale:
$\bar\rho(h)=\tanh\big(\operatorname{mean}_k \operatorname{atanh}\rho_k\big)$. Then fit a straight
line in logs through the three points:
$$\ln\bar\rho(h)=a+b\,h,\qquad h=1,2,3 \quad(\text{OLS}).$$
$-b$ is the fade rate per market day. The intercept $a$ absorbs measurement noise, which scales
every correlation down by the same factor.

**Effective weekend length.**
$$\boxed{L=\frac{\ln\rho_{\text{Fri→Mon}}-a}{b}}$$
$L$ is the midweek gap that would show the same carryover as Friday→Monday. $L\approx3$ means clock
time, $L\approx1$ market time. $L$ is not forced into $[1,3]$: values below 1 (the weekend "shorter
than a day") or above 3 are reported as they come. $L$ is **undefined** if $b\ge 0$ (no midweek
fading) or if any needed correlation is $\le 0$.

## 7. Main test

### 7.1 Estimation
Compute all $\rho_k$, $a$, $b$ and $L$ separately in regime 1 and regime 2 (BTC). The raw
carryover numbers ($\rho_k$, $\bar\rho(h)$, $\rho_{\text{Fri→Mon}}$, $b$) are reported next to
$L$, since $L$ is unreliable when the curve is nearly flat.

### 7.2 Uncertainty: moving-block bootstrap by week
* Weeks run Monday–Sunday. Each pair is assigned to the week of its first day (Fri→Mon goes to
  Friday's week).
* Within each regime, draw blocks of **4 consecutive weeks** with replacement until the regime's
  number of weeks is reached. Recompute every $\rho_k$, $a$, $b$ and $L$. Do this 2,000 times
  (fixed seed). *Why blocks:* volatility is persistent, so neighbouring weeks are not independent.
  Resampling whole multi-week blocks keeps that dependence and keeps time order inside each block.
  Block lengths of 1 and 8 weeks are run as sensitivity checks.
* Regimes are resampled independently. The **change** $\Delta L=L_2-L_1$ gets its interval
  from the 2.5th and 97.5th percentiles of $L_2^*-L_1^*$.
* If more than 10% of bootstrap draws in a regime give an undefined $L$, then $L$ is reported as
  **"not measurable"** for that regime and metric. Otherwise percentiles use the defined draws,
  and the share of undefined draws is reported. A 95% interval for $b$ is also reported. If it
  includes 0, the curve is flagged as "nearly flat".

### 7.3 Decision rule (what would prove the hypothesis wrong)
Using the 95% interval for $\Delta L=L_{\text{ETF}}-L_{\text{pre}}$ (BTC):

| Outcome | Condition |
|---|---|
| **Supported** | Upper bound < 0 (L fell). If the whole interval lies in (−0.5, 0), it is reported as "a fall, but smaller than half a day" |
| **Wrong (hypothesis rejected)** | Lower bound > −0.5: the data rule out a fall of half a day or more. This includes any case where L rose |
| **Inconclusive** | Anything else: the interval is too wide to tell |

*Why −0.5:* the full distance between clock time (3) and market time (1) is 2 days. A fall of under
half a day (a quarter of that distance) is too small to count as weekends "becoming shorter" in
any meaningful sense. A one-sided bootstrap p-value for $\Delta L<0$ is also reported.

### 7.4 Simulation check (run before the estimator touches real weekend pairs)
Simulate daily log-RV as **slow component + fast component + measurement noise**:
* The slow component is AR(1) per calendar day with $\phi_S=0.995$ (long swings in the level).
* The fast component is AR(1) in *effective* time: each weekday step counts 1 unit, and each of
  Fri→Sat, Sat→Sun and Sun→Mon counts $L_{\text{true}}/3$.
* Noise is i.i.d. normal.

The fade rate and variance shares are calibrated so that the simulated midweek $\bar\rho(1..3)$
roughly match BTC's regime-1 **midweek** values. Weekend pairs are not used for calibration. For
$L_{\text{true}}\in\{1,2,3\}$ and sample sizes equal to regimes 1, 2 and 3, report the bias, the
spread and the 95%-interval coverage of $\hat L$ (200 replications). Also report the power to call
"Supported" when $L$ falls from 3 to 2 and from 3 to 1.5. If the estimator is badly biased in
simulation, that is reported, and the decision rule above still applies unchanged.

### 7.5 ETH replication
Repeat 7.1–7.3 on ETHUSDT with ETH's own ETF date (2024-07-23). Caveat: ETH's "pre" period
includes Jan–Jul 2024, when BTC ETFs were already trading.

### 7.6 Regime 3 (exploratory)
Report $L_3$, its interval, and $\Delta L$ from regime 2. The **minimum detectable effect** is
$2.8\times\mathrm{SD}(\hat L_3-\hat L_2)$ (80% power, 5% two-sided), with the SD taken from the
bootstrap and cross-checked in simulation.

## 8. Second test: *when* the shock happened (US hours vs other hours)

Split each weekday's RV into **US-hours** (09:30–16:00 ET, 78 bars) and **other hours** (the
remaining 210 bars). For each component $c$, the surprise is
$u^c_s=\ln RV^c_s-\ell^c_s$, where $\ell^c$ is that component's own 28-day level. The outcome is
total $v_t$ as before. Estimate $L_{US}$ and $L_{other}$ in each regime, each from its own midweek
curve. *Does US-hours volatility carry across weekends better, relative to midweek?* That shows up
as $D=L_{US}-L_{other}<0$. Report $D$ per regime and $\Delta D$ (regime 2 − regime 1), with
bootstrap intervals.

## 9. Supporting tests (secondary; Holm-adjusted)

All are run once as specified. Bootstrap p-values are two-sided. **Holm's correction** is applied
across this family: the second test's $\Delta D$, S1, S2, S3 (two metrics), S4 (two regimes) and the
ETH replication. If a metric does not fade steadily midweek (undefined in more than 10% of draws, or
$\bar\rho(1)>\bar\rho(2)>\bar\rho(3)$ fails at the point estimate), the README says weekend length
**cannot be measured** for it instead of forcing a number.

* **S1 Friday vs Sunday.** Per regime, regress $v_{\text{Mon}}$ on $u_{\text{Fri}}$ and
  $u_{\text{Sun}}$ (both relative to $\ell$ ending Thursday). As the control, regress
  $v_{\text{Thu}}$ on $u_{\text{Mon}}$ and $u_{\text{Wed}}$ (relative to $\ell$ ending Sunday).
  Statistic: $G=(\beta_{\text{Fri}}-\beta_{\text{Sun}})-(\beta_{\text{Mon}}-\beta_{\text{Wed}})$,
  where the far day is 3 calendar days before and the near day 1. Under clock time $G\approx 0$. A
  weekend "pause" gives $G>0$. Test $\Delta G$.
* **S2 Trading volume.** Same estimator with $y_d=\ln(\text{daily quote volume})$.
  Caveat: Binance's zero-fee BTC promotion (Jul 2022–Mar 2023) distorted volume.
* **S3 Jumps vs steady movement.** Bipower variation
  $BV_d=\frac{\pi}{2}\frac{n}{n-1}\sum_{i}|r_i||r_{i-1}|$. Run the estimator separately on
  $\ln BV_d$ (steady/continuous part) and $\ln(RV_d/BV_d)$ (log jump ratio). Since
  $\ln RV=\ln BV+\ln(RV/BV)$, the two parts add up to the total.
* **S4 HAR forecasts of Monday.** Out-of-sample, with an expanding window re-estimated every week on
  past data only, forecasting every Monday from 2019-01-07. Models for $y$:
  (A) standard calendar HAR (lags: yesterday, mean of the last 7 days, mean of the last 28 days)
  with weekday dummies, estimated on all days;
  (C) model A plus one extra term $\gamma\cdot\mathbb 1\{\text{Mon}\}\,y_{\text{Fri}}$, a
  data-driven weekend-length adjustment;
  (B, descriptive) trading-day HAR, using NYSE trading days only with lags of 1, 5 and 22 days,
  i.e. "market time" with L=1.
  Loss: squared error of the log-RV forecast. Diebold–Mariano test (Newey–West, 4 lags) of C vs A,
  separately in regime 1 and regime 2.

## 10. Alternative explanations (pre-specified checks)

| # | Alternative | Check |
|---|---|---|
| A1 | The break is Nov 2021 (Aldhahi), or any date would "work" | Symmetric 104-week windows on each side of a candidate date $D$: $\Delta L(D)$ for $D$ = ETF launch, Nov 1 2021, and **placebo dates** on the first day of each quarter from 2020-01-01 to 2022-01-01 (9 dates, all with post-windows ending before the ETF launch). Report where the ETF's $\Delta L$ ranks among them |
| A2 | Gradual trend rather than a break | Rolling 104-week $\hat L$, stepped every 13 weeks, plotted. Also split regime 1 into 2018–2020 and 2021–Jan 2024: if L was already falling before ETFs, the break is not ETF-specific |
| A3 | Falling weekend volume makes Sunday/Monday noisier | Noise proxy $RV^{5m}_d/RV^{30m}_d$ and volume share, by weekday and regime |
| A4 | Change in overall volatility level, or a few extreme days | Level: built into $\ell$. Extremes: Spearman instead of Pearson correlations, and dropping weeks that contain a top-1% $|u|$ day |
| A5 | Other events around Jan 2024 (BlackRock filing Jun 2023, Binance–DOJ settlement Nov 2023, halving Apr 2024, US election Nov 2024, ETH ETF Jul 2024) | Drop the 8 weeks either side of 2024-01-11 (anticipation). Otherwise discussed qualitatively: timing cannot separate them |
| A6 | Day-boundary choice | Re-run with UTC days |
| A7 | Bootstrap / level choices | Block lengths 1 and 8 weeks. No local level (plain $y$) |

## 11. Assumptions (with reasons)

| Assumption | Reason |
|---|---|
| Binance BTCUSDT 5-min bars represent "Bitcoin's volatility" | Largest-volume spot venue over the sample. Matches Coinbase closely from 2021 on |
| 5-minute sampling | Standard compromise between more data and less microstructure noise for liquid assets |
| Log RV | RV is right-skewed. Log volatility is close to Gaussian and shocks to it are multiplicative |
| NY calendar days | The hypothesis concerns the US schedule. UTC is tested as an alternative |
| A day with >5% missing bars is dropped | An RV that misses part of the day is biased downward. 5% caps the damage at about one hour |
| Carryover = correlation within each weekday-pair type | Removes weekday levels and scales without estimating them. Scale-free |
| Local 28-day level | Without it, long-memory swings in the level would add the same correlation to every gap and flatten the curve. Past-only, and weekday-balanced |
| Midweek fading is log-linear over 1–3 days | The simplest curve with a rate. Exactly true if the short-run part is AR(1) and noise only scales the curve. Checked in simulation |
| Monday's carryover can be compared with midweek days | Monday might differ for other reasons (more news). That bias is constant across regimes, so the *change* in L is robust to it even if the level of L is not |
| Long weekends excluded | A different treatment, and too few to study |
| 4-week blocks | Volatility dependence fades over weeks. 1 and 8 weeks are tested |
| Regimes start on the first trading day | Anticipation before Jan 2024 is addressed in A5 |
| A fall smaller than 0.5 days is not meaningful | A quarter of the 1-to-3 clock-vs-market range |

## 12. Decisions taken by default (the author may override before Phase 2)

1. NY-midnight days as primary, UTC as robustness.
2. Local 28-day level as primary, no-level as robustness.
3. The full regime 1 (2018–Jan 2024) as the "before" sample. Matched 2-year windows appear in A1.
4. Long weekends excluded.
5. 95% intervals and a smallest meaningful change of 0.5 days.
6. Block bootstrap with 4-week blocks and 2,000 draws.
7. HAR comparison as in S4.

## 13. Reproduction

`python run_all.py` will download (if needed), check, compute and plot everything. Raw data goes
to `data/`, which is git-ignored.
