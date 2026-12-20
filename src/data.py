"""Cached daily measures (data/derived/*.pkl, git-ignored)."""
import pandas as pd
from . import config as C
from .features import build

DERIVED = C.DATA / "derived"


def daily(asset, boundary="NY"):
    f = DERIVED / f"{asset}_{boundary}.pkl"
    if f.exists():
        return pd.read_pickle(f)
    DERIVED.mkdir(parents=True, exist_ok=True)
    d = build(asset, boundary)
    d.to_pickle(f)
    return d
