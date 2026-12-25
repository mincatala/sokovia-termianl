"""Load bars, validate the schema, normalise timestamps to UTC, detect holes and outliers.

Output frame (index = bar open time, UTC, strictly increasing):
    open, high, low, close, volume, [spread], [funding], known  (known = UTC time the bar became public)
Outliers are flagged in `flag_outlier`, never silently removed: dropping them would itself look into the data."""
from __future__ import annotations

import dataclasses as dc
import os
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import DataCfg

_ALIASES = {"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume", "qv": "volume", "ts": "ts",
            "tk": "known", "funding": "funding", "spread": "spread"}


@dc.dataclass
class IngestReport:
    rows: int
    start: str
    end: str
    holes: list[tuple[str, str, int]]
    outliers: int
    dup_dropped: int
    bad_ohlc: int

    def as_dict(self) -> dict:
        return dc.asdict(self)


def _read(path: str) -> pd.DataFrame:
    """Paths may use $SOKO_DB (the research database root, default ~/.terminal-geomacro/db)."""
    os.environ.setdefault("SOKO_DB", str(Path.home() / ".terminal-geomacro" / "db"))
    p = Path(os.path.expandvars(path)).expanduser()
    if p.suffix == ".parquet":
        return pd.read_parquet(p)
    if p.suffix in (".csv", ".txt"):
        return pd.read_csv(p)
    raise ValueError(f"unsupported file {p}")


def load_ohlcv(cfg: DataCfg) -> tuple[pd.DataFrame, IngestReport]:
    raw = _read(cfg.path)
    if cfg.symbol:
        col = next((c for c in ("sym", "coin", "symbol") if c in raw.columns), None)
        if col is None:
            raise ValueError("symbol given but the file has no sym/coin column")
        raw = raw[raw[col] == cfg.symbol]
    df = raw.rename(columns={k: v for k, v in _ALIASES.items() if k in raw.columns})
    if "ac" in raw.columns:  # Yahoo adjusted close: rescale OHLC by the adjustment so splits/dividends do not jump
        r = raw["ac"] / raw["c"]
        for k in ("open", "high", "low", "close"):
            df[k] = df[k] * r.values
    need = ["ts", "open", "high", "low", "close"]
    miss = [c for c in need if c not in df.columns]
    if miss:
        raise ValueError(f"missing columns {miss}")
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    if "known" in df.columns:
        df["known"] = pd.to_datetime(df["known"], utc=True)
    else:  # [SUPUESTO] a bar is public at the open of the next bar
        df["known"] = df["ts"] + pd.tseries.frequencies.to_offset(cfg.freq)
    if "qv" in raw.columns and "v" not in raw.columns:  # quote volume → base units, so volume·close = notional
        df["volume"] = df["volume"] / df["close"]
    if "volume" not in df.columns:
        df["volume"] = np.nan
    if cfg.start:
        df = df[df.ts >= pd.Timestamp(cfg.start, tz="UTC")]
    if cfg.end:
        df = df[df.ts < pd.Timestamp(cfg.end, tz="UTC")]
    n0 = len(df)
    df = df.sort_values("ts").drop_duplicates("ts", keep="last").set_index("ts")
    dup = n0 - len(df)
    if cfg.resample:  # aggregate to a coarser bar; `known` = last constituent's known time
        agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "known": "max"}
        if "funding" in df:
            agg["funding"] = "sum"
        df = df.resample(cfg.resample, label="left", closed="left").agg(agg).dropna(subset=["open", "close"])
    bad = (df.high < df[["open", "close"]].max(axis=1) - 1e-12) | (df.low > df[["open", "close"]].min(axis=1) + 1e-12) | (df[["open", "high", "low", "close"]] <= 0).any(axis=1)
    df = df[~bad]
    step = pd.tseries.frequencies.to_offset(cfg.freq)
    holes = []
    gaps = df.index.to_series().diff()
    expect = pd.Timedelta(step) if not cfg.freq.endswith("D") else pd.Timedelta(days=1)
    for t, g in gaps[gaps > expect * (cfg.max_gap_bars + (3 if cfg.freq.endswith("D") else 0))].items():
        holes.append((str(t - g), str(t), int(g / expect)))
    r = np.log(df.close).diff()
    med = r.rolling(252, min_periods=30).median().shift(1)
    mad = (r - med).abs().rolling(252, min_periods=30).median().shift(1) * 1.4826
    z = (r - med) / mad.replace(0, np.nan)
    df["flag_outlier"] = (z.abs() > cfg.outlier_z).fillna(False)
    rep = IngestReport(len(df), str(df.index[0]), str(df.index[-1]), holes[:50], int(df.flag_outlier.sum()), dup, int(bad.sum()))
    return df, rep


def load_polymarket(cfg: DataCfg, prices_path: str | None = None) -> tuple[pd.DataFrame, IngestReport]:
    """Panel of resolved binary markets, one decision per market `pm_hours_before` hours before it closed.

    Columns: decision time `ts` (index), `p` (Yes price known at the decision), `y` (1 if Yes won), `t1` (close time),
    `known` (time the price was public), `vol_usd`, `neg` (neg-risk group), `cat`, `p_prev` (price 24 h earlier),
    `n_obs` (price points seen). Only prices whose `tk` ≤ decision are used."""
    mk = _read(cfg.path)
    px = _read(prices_path or cfg.path.replace("_sample.parquet", "_prices.parquet"))
    mk = mk[mk.p0.isin([0.0, 1.0])].copy()
    mk["t1"] = pd.to_datetime(mk["ts"], utc=True)
    px["tk"] = pd.to_datetime(px["tk"], utc=True)
    g = {t: d.sort_values("tk") for t, d in px.groupby("token")}
    rows = []
    for r in mk.itertuples():
        d = g.get(r.token)
        if d is None:
            continue
        tau = r.t1 - pd.Timedelta(hours=cfg.pm_hours_before)
        seen = d[d.tk <= tau]
        if len(seen) < 2:
            continue
        p = float(seen.p.iloc[-1])
        if not 0.02 <= p <= 0.98:  # settled in all but name: no tradable price [SUPUESTO]
            continue
        prev = seen[seen.tk <= tau - pd.Timedelta(hours=24)]
        q = str(r.q).lower()
        cat = ("sports" if any(w in q for w in (" vs", " win ", "nba", "nfl", "match", "game")) else
               "crypto" if any(w in q for w in ("bitcoin", "btc", "eth", "solana", "price of")) else
               "politics" if any(w in q for w in ("election", "president", "trump", "senate", "vote")) else
               "macro" if any(w in q for w in ("fed", "cpi", "inflation", "rate", "gdp", "jobs")) else "other")
        rows.append({"ts": tau, "known": seen.tk.iloc[-1], "t1": r.t1, "p": p, "y": float(r.p0),  # p0 = final price of the outcome-0 token, whose price history this is
                     "vol_usd": float(r.volume or 0), "neg": bool(r.neg), "cat": cat,
                     "p_prev": float(prev.p.iloc[-1]) if len(prev) else np.nan, "n_obs": len(seen), "token": r.token})
    df = pd.DataFrame(rows).sort_values("ts").set_index("ts")
    rep = IngestReport(len(df), str(df.index[0]), str(df.index[-1]), [], 0, 0, 0)
    return df, rep
