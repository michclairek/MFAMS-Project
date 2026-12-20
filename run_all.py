"""Rerun everything from scratch: download -> quality checks -> power simulation -> tests of PLAN.md
-> figures -> unit tests.  Usage:  python run_all.py   (add --skip-power to reuse results/power.json)"""
import subprocess
import sys
import time

from src import download, qc, power, analysis, figures


def step(name, fn):
    t = time.time()
    print(f"\n=== {name} ===", flush=True)
    fn()
    print(f"--- {name} done in {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    step("download (cached files are skipped)", download.main)
    step("data quality checks", qc.main)
    if "--skip-power" not in sys.argv:
        step("calibration + simulation/power (midweek data only, several minutes)", power.main)
    step("pre-registered analysis", analysis.main)
    step("figures", figures.main)
    step("unit tests", lambda: subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], check=True))
