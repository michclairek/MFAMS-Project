"""All fixed choices in one place. Dates are verified in PLAN.md (section 'Regimes')."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

ASSETS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
COINBASE_PRODUCT = {"BTC": "BTC-USD", "ETH": "ETH-USD"}

# Sample: first and last New York calendar day used.
SAMPLE_START = "2018-01-01"
SAMPLE_END = "2026-12-18"          # last Friday with complete data when the plan was frozen
DOWNLOAD_FIRST_MONTH = "2017-12"   # one month early so the first NY day has a previous close
DOWNLOAD_LAST_MONTH = "2026-11"    # monthly files; December 2026 comes from daily files
DOWNLOAD_DAILY_DAYS = ("2026-12-01", "2026-12-19")

TZ = "America/New_York"
BARS_PER_DAY = 288
MAX_MISSING_BARS = 14              # a day with more than 14 of 288 bars (5%) missing is dropped

# Regime boundaries (first NY day of each regime).
ETF_START = {"BTC": "2024-01-11", "ETH": "2024-07-23"}
CME_247_START = "2026-05-29"       # CME 24/7 crypto futures began Fri 2026-05-29, 17:30 ET
RIVAL_BREAK = "2021-11-01"         # break month reported by Aldhahi (2026)

# Main-test parameters.
LEVEL_WINDOW = 28                  # trailing days used for the local volatility level
BLOCK_WEEKS = 4                    # block length (weeks) for the moving-block bootstrap
N_BOOT = 2000
SEED = 20261220
SMALLEST_FALL = 0.5                # a fall smaller than half a day counts as "no meaningful fall"
MAX_UNDEFINED_SHARE = 0.10         # if >10% of bootstrap curves do not fade, the metric is "not measurable"

# Amendment A (fixed from pre-ETF MIDWEEK data before any weekend statistic; see PLAN.md 7.3)
DELTA_W = {"BTC": 0.0527, "ETH": 0.0458}
RIVAL_BREAK_2 = "2023-10-01"       # sup-Wald break in Ebadollahyvahed & Umeorah (2026)
