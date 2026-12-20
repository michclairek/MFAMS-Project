"""Download Binance 5-minute klines (monthly + daily zips) with SHA-256 checks,
and a Coinbase sample for cross-checking. Files already present are skipped."""
import hashlib
import time
import datetime as dt
import pandas as pd
import requests

from . import config as C

BINANCE = "https://data.binance.vision/data/spot"


def _get(url, tries=4):
    for k in range(tries):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200:
                return r.content
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(2 ** k)
    raise RuntimeError(f"failed: {url}")


def _fetch_checked(url, dest):
    if dest.exists():
        return "cached"
    blob = _get(url)
    if blob is None:
        return "missing"
    check = _get(url + ".CHECKSUM")
    if check is not None:
        expected = check.decode().split()[0]
        if hashlib.sha256(blob).hexdigest() != expected:
            raise RuntimeError(f"checksum mismatch: {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(blob)
    return "ok"


def binance(symbol):
    months = pd.period_range(C.DOWNLOAD_FIRST_MONTH, C.DOWNLOAD_LAST_MONTH, freq="M")
    status = {}
    for m in months:
        name = f"{symbol}-5m-{m}.zip"
        url = f"{BINANCE}/monthly/klines/{symbol}/5m/{name}"
        status[name] = _fetch_checked(url, C.RAW / "binance" / symbol / name)
    for d in pd.date_range(*C.DOWNLOAD_DAILY_DAYS, freq="D"):
        name = f"{symbol}-5m-{d.date()}.zip"
        url = f"{BINANCE}/daily/klines/{symbol}/5m/{name}"
        status[name] = _fetch_checked(url, C.RAW / "binance" / symbol / name)
    return status


COINBASE_MONTHS = ["2019-03", "2021-11", "2024-01", "2025-06", "2026-10"]


def coinbase(asset):
    """Coinbase 5-minute candles for a few sample months (cross-check only)."""
    product = C.COINBASE_PRODUCT[asset]
    for month in COINBASE_MONTHS:
        dest = C.RAW / "coinbase" / f"{product}-{month}.csv"
        if dest.exists():
            continue
        start = pd.Timestamp(month + "-01", tz="UTC") - pd.Timedelta(days=1)
        end = (pd.Timestamp(month + "-01", tz="UTC") + pd.offsets.MonthEnd(1)) + pd.Timedelta(days=2)
        rows, t = [], start
        while t < end:
            t2 = min(t + pd.Timedelta(minutes=5 * 300), end)
            url = (f"https://api.exchange.coinbase.com/products/{product}/candles?granularity=300"
                   f"&start={t.isoformat()}&end={t2.isoformat()}")
            for k in range(5):
                r = requests.get(url, timeout=60, headers={"User-Agent": "research-script"})
                if r.status_code == 200:
                    break
                time.sleep(1 + 2 ** k)
            r.raise_for_status()
            rows.extend(r.json())
            t = t2
            time.sleep(0.15)
        df = pd.DataFrame(rows, columns=["time", "low", "high", "open", "close", "volume"])
        df = df.drop_duplicates("time").sort_values("time")
        dest.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(dest, index=False)


def main():
    for asset, symbol in C.ASSETS.items():
        st = binance(symbol)
        missing = [k for k, v in st.items() if v == "missing"]
        print(f"{symbol}: {len(st)} files, missing: {missing}")
        coinbase(asset)
    print("downloads done")


if __name__ == "__main__":
    main()
