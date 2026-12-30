"""Backtest engine. Conventions (tested in tests/test_lookahead.py):

* Bars are indexed by their decision time: the moment the bar's close is known.
* A signal is joined to bars with `asof(…)`: the bar at time t only sees rows whose `tk` (time known) <= t.
* `pos[t]` is decided at t. It is held from t to t+1 at the earliest (`delay=1`), so it earns `ret[t+1]`,
  where ret[t] = close[t] / close[t-1] - 1. Larger `delay` models slower execution.
* Costs: every change of the held position pays `cost_bps` (fee + half spread + slippage) on the traded size.
  Perpetuals also pay or earn funding on the held position (`carry`: funding rate per bar, longs pay when > 0).
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import stats

# Taker fees and a slippage allowance by venue, in basis points per side (public fee schedules, base tier).
COSTS_BPS = {"hyperliquid": 4.5 + 2.0, "binance_perp": 5.0 + 2.0, "spot_etf": 1.0 + 1.0, "cme": 1.0 + 1.0,
             "crypto_spot": 7.5 + 2.5}


def asof(bars_index, sig, value_cols, tk="tk"):
    """For each bar time, the latest signal row with tk <= bar time (no peeking)."""
    left = pd.DataFrame({"_t": pd.DatetimeIndex(bars_index).astype("datetime64[ns, UTC]")}).sort_values("_t")
    right = sig[[tk] + list(value_cols)].dropna(subset=[tk]).copy()
    right[tk] = pd.to_datetime(right[tk], utc=True).astype("datetime64[ns, UTC]")
    right = right.sort_values(tk)
    m = pd.merge_asof(left, right, left_on="_t", right_on=tk, direction="backward", allow_exact_matches=True)
    out = m.set_index("_t")[list(value_cols)]
    out.index = pd.DatetimeIndex(bars_index).sort_values()
    return out.reindex(pd.DatetimeIndex(bars_index))


def bars_from(df, price="c", tk="tk", key=None, key_val=None):
    """Close series indexed by the time each close became known."""
    d = df if key is None else df[df[key] == key_val]
    s = d.set_index(tk)[price].astype(float).sort_index()
    s.index = pd.to_datetime(s.index, utc=True).astype("datetime64[ns, UTC]")
    return s[~s.index.duplicated(keep="last")]


@dataclass
class Result:
    pnl: pd.Series        # net return per bar
    gross: pd.Series
    cost: pd.Series
    carry: pd.Series
    held: pd.Series
    ppy: float
    pos: object = None    # the decision at each bar (before the delay): what a live register freezes

    def metrics(self):
        r = self.pnl.dropna()
        eq = (1 + r).cumprod()
        dd = float((eq / eq.cummax() - 1).min()) if len(eq) else 0.0
        down = r[r < 0].std(ddof=1)
        turn = float(self.held.diff().abs().sum() / max(len(r), 1) * self.ppy)
        return {"sharpe_ann": stats.sharpe_ann(r, self.ppy), "ret_ann": float(r.mean() * self.ppy),
                "vol_ann": float(r.std(ddof=1) * np.sqrt(self.ppy)), "sortino_ann": float(r.mean() / down * np.sqrt(self.ppy)) if down and down > 0 else 0.0,
                "max_dd": dd, "turnover_ann": turn, "hit": float((r[self.held != 0] > 0).mean()) if (self.held != 0).any() else 0.0,
                "exposure": float((self.held != 0).mean()), "cost_ann": float(self.cost.sum() / max(len(r), 1) * self.ppy),
                "carry_ann": float(self.carry.sum() / max(len(r), 1) * self.ppy), "nw_t": stats.newey_west_t(r), "T": int(len(r))}


def backtest(pos, close, cost_bps=0.0, carry=None, delay=1, ppy=365):
    close = close.astype(float)
    ret = close.pct_change()
    held = pos.reindex(close.index).ffill().fillna(0.0).shift(delay).fillna(0.0)
    gross = held * ret
    cost = held.diff().abs().fillna(held.abs()) * cost_bps / 1e4
    car = (-held * carry.reindex(close.index).fillna(0.0)) if carry is not None else pd.Series(0.0, index=close.index)
    pnl = (gross - cost + car).iloc[delay + 1:]
    dec = pos.reindex(close.index).ffill().fillna(0.0)
    return Result(pnl, gross.loc[pnl.index], cost.loc[pnl.index], car.loc[pnl.index], held.loc[pnl.index], ppy, dec)


def split_holdout(index, days=365):
    """Research sample and the untouched holdout (the last `days`). The holdout is only opened by the gate."""
    cut = pd.DatetimeIndex(index).max() - pd.Timedelta(days=days)
    return cut


def walk_forward(index, n_folds=5, min_train_frac=0.4, horizon=1, embargo=5):
    """Expanding-window folds with purging (drop the last `horizon` train bars, whose labels reach into test)
    and an embargo gap. Yields (train_positions, test_positions) as integer arrays."""
    T = len(index)
    start = int(T * min_train_frac)
    edges = np.linspace(start, T, n_folds + 1).astype(int)
    for a, b in zip(edges[:-1], edges[1:]):
        tr_end = max(a - horizon - embargo, 1)
        yield np.arange(0, tr_end), np.arange(a, b)


def wf_select(pnls, index=None, n_folds=5, horizon=1, embargo=5, crit=stats.sharpe):
    """Walk-forward model selection. `pnls`: DataFrame (T×configs) of per-bar net returns, each column computed
    causally with fixed parameters. Each fold picks the best column on its train window only and applies it to
    the next test window. Returns the stitched out-of-sample pnl and the configs chosen."""
    pnls = pnls.dropna(how="all")
    idx = pnls.index
    oos, chosen = [], []
    for tr, te in walk_forward(idx, n_folds=n_folds, horizon=horizon, embargo=embargo):
        sc = pnls.iloc[tr].apply(crit)
        best = sc.idxmax()
        chosen.append((idx[te[0]], best, float(sc.max())))
        oos.append(pnls.iloc[te][best])
    return pd.concat(oos), chosen


def subperiod_sharpes(pnl, k=3, ppy=365):
    parts = np.array_split(pnl.dropna(), k)
    return [stats.sharpe_ann(p, ppy) for p in parts]


def ic_by_horizon(signal, close, horizons=(1, 5, 10, 20)):
    """Rank IC between the signal at t and the forward log return t→t+h, sampled every h bars so the
    observations do not overlap. Returns {h: (ic, t-stat, n)}."""
    out = {}
    lp = np.log(close.astype(float))
    for h in horizons:
        fwd = lp.shift(-h) - lp
        d = pd.DataFrame({"s": signal, "f": fwd}).dropna().iloc[::h]
        if len(d) < 20:
            out[h] = (float("nan"), float("nan"), len(d))
            continue
        ic = d.s.rank().corr(d.f.rank())
        t = ic * np.sqrt((len(d) - 2) / max(1 - ic ** 2, 1e-12))
        out[h] = (float(ic), float(t), int(len(d)))
    return out
