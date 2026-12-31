import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def bars():
    """Synthetic daily bars (geometric random walk with vol clustering), deterministic."""
    rng = np.random.default_rng(0)
    n = 900
    vol = 0.01 * np.exp(np.cumsum(rng.normal(0, 0.05, n)) * 0.3)
    r = rng.normal(0, 1, n) * vol
    c = 100 * np.exp(np.cumsum(r))
    o = np.r_[100, c[:-1]] * np.exp(rng.normal(0, 0.002, n))
    h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, vol)))
    l = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, vol)))
    idx = pd.date_range("2020-01-01", periods=n, freq="D", tz="UTC")
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": rng.uniform(1e5, 2e5, n)}, index=idx)
