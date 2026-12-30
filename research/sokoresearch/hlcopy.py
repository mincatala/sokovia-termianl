"""Hyperliquid wallet copy-trading, tested without look-ahead (25 Dec 2026).

Data (never in the repo; see research/checks/hl_wallets_download.py):
  portfolio/<addr>.json.gz  weekly cumulative perp PnL and account value (`portfolio`, perpAllTime)
  fills/<addr>.json.gz      last <= 10,000 fills (`userFillsByTime`)
  candles_1h/<coin>.json.gz hourly candles (`candleSnapshot`); only the OPEN is used: the first traded price of the bar

Rule being tested: every Monday 00:00 UTC rank the eligible wallets on their PnL *before* that Monday (portfolio
history), take the top N (or bottom N, inverted), and for the whole week hold, per coin, the average of their
leverage on that coin (position x price / their account value at selection), read k bars late and traded at the
next bar open. A wallet is eligible only once its fill window covers the whole week, so its position path is known.

Costs: taker 4.5 bp + slippage (1 bp BTC/ETH, 3 bp others) on every change; hourly funding carried when known.
"""
import gzip
import json
import os

import numpy as np
import pandas as pd

HOUR = 3_600_000
WEEK = 7 * 24 * HOUR


def cost_rate(coin):
    return (4.5 + (1.0 if coin in ("BTC", "ETH") else 3.0)) / 1e4


def _load(p):
    with gzip.open(p, "rt") as f:
        return json.load(f)


def load_candles(d):
    """{coin: (open_times int64 ms, opens float)} from candles_1h/*.json.gz, deduplicated by time."""
    out = {}
    for f in sorted(os.listdir(d)):
        b = _load(os.path.join(d, f))
        if not b:
            continue
        m = {x["t"]: float(x["o"]) for x in b}
        ts = np.array(sorted(m), dtype=np.int64)
        out[b[0]["s"]] = (ts, np.array([m[t] for t in ts]))
    return out


def load_portfolio(d, addrs=None):
    """Weekly table: index = week start (UTC), columns = address; returns (cum PnL, account value)."""
    rows = []
    for f in os.listdir(d):
        a = f[:-8]
        if addrs is not None and a not in addrs:
            continue
        try:
            p = dict(_load(os.path.join(d, f)))["perpAllTime"]
        except Exception:
            continue
        av = {t: float(v) for t, v in p["accountValueHistory"]}
        rows += [(a, t, float(v), av.get(t, np.nan)) for t, v in p["pnlHistory"]]
    df = pd.DataFrame(rows, columns=["a", "t", "pnl", "av"])
    df["wk"] = pd.to_datetime(df.t, unit="ms", utc=True).dt.floor("7D")
    w = df.sort_values("t").groupby(["a", "wk"]).last().reset_index()
    P = w.pivot(index="wk", columns="a", values="pnl").sort_index()
    A = w.pivot(index="wk", columns="a", values="av").sort_index()
    grid = pd.date_range(P.index.min(), P.index.max(), freq="7D", tz="UTC")
    return P.reindex(grid).ffill(), A.reindex(grid).ffill()


def positions(fills):
    """Per coin: (fill times, position after each fill, position before the first fill) and the window start."""
    perp = [x for x in fills if not (x["coin"].startswith("@") or "/" in x["coin"] or x["dir"] in ("Buy", "Sell")
                                     or x["dir"].startswith("Spot"))]
    if not perp:
        return {}, None
    t0 = min(x["time"] for x in perp)
    by = {}
    for x in sorted(perp, key=lambda x: (x["time"], x["tid"])):
        s = float(x["startPosition"])
        e = s + (float(x["sz"]) if x["side"] == "B" else -float(x["sz"]))
        by.setdefault(x["coin"], []).append((x["time"], e, s))
    return {c: (np.array([v[0] for v in L], dtype=np.int64), np.array([v[1] for v in L]), L[0][2]) for c, L in by.items()}, t0


def pos_at(path, times):
    """Position known strictly before each time (a fill at exactly t is not yet seen)."""
    ft, pe, p0 = path
    i = np.searchsorted(ft, times, side="left") - 1
    return np.where(i >= 0, pe[np.clip(i, 0, None)], p0)


def score_table(P, A, how, lookback):
    """Score known at each week start using only history up to that week start."""
    dP = P.diff(lookback)
    if how == "usd":
        return dP
    av0 = A.shift(lookback).where(A.shift(lookback) > 1e4)
    if how == "roi":
        return dP / av0
    if how == "sharpe":
        r = (P.diff() / A.shift(1).where(A.shift(1) > 1e4)).clip(-1, 3)
        return r.rolling(lookback).mean() / r.rolling(lookback).std()
    raise ValueError(how)


def copy_exposure(paths, t0s, P, A, candles, how="roi", lookback=4, n=10, k=1, side="top", min_av=1e5,
                  lev_cap=3.0, week_map=None):
    """Hourly target exposure per coin (fraction of the copier's capital), decided week by week.
    week_map (placebo): {week: other week} ranks the wallets on another week's scores."""
    S = score_table(P, A, how, lookback)
    frames = []
    for wk in S.index:
        w0 = int(wk.value // 1_000_000)
        w1 = w0 + WEEK
        sc, av = S.loc[week_map.get(wk, wk) if week_map else wk], A.loc[wk]
        elig = [a for a in sc.index if a in paths and t0s.get(a) is not None and t0s[a] <= w0 - k * HOUR
                and np.isfinite(sc[a]) and av.get(a, 0) >= min_av]
        if len(elig) < n:
            continue
        pick = list(sc[elig].sort_values(ascending=(side == "bottom")).index[:n])
        sign = -1.0 if side == "bottom" else 1.0
        bars = np.arange(w0, w1, HOUR, dtype=np.int64)
        cols = {}
        for c in candles:
            ts, px = candles[c]
            if ts[0] > w0 or ts[-1] < w0:
                continue
            pp = px[np.clip(np.searchsorted(ts, bars, side="right") - 1, 0, None)]
            e = np.zeros(len(bars))
            for a in pick:
                if c in paths[a]:
                    e += pos_at(paths[a][c], bars - k * HOUR) * pp / av[a]
            if np.any(e):
                cols[c] = sign * e / n
        if cols:
            frames.append(pd.DataFrame(cols, index=bars))
    if not frames:
        return pd.DataFrame()
    E = pd.concat(frames).fillna(0.0).sort_index()
    gross = E.abs().sum(axis=1)
    return E.mul(np.minimum(1.0, lev_cap / gross.clip(lower=1e-12)), axis=0)


def exposure_returns(E, candles, funding=None):
    """Net hourly return of holding E[t] from the open of bar t to the open of bar t+1 (traded prices), with
    costs on every change of exposure and funding paid by longs when positive."""
    if E.empty:
        return pd.Series(dtype=float)
    t = E.index.values
    R = pd.DataFrame(0.0, index=E.index, columns=E.columns)
    for c in E.columns:
        ts, px = candles[c]
        i = np.searchsorted(ts, t)
        ok = (i < len(ts)) & (i + 1 < len(ts))
        ok &= ts[np.clip(i, 0, len(ts) - 1)] == t
        nxt = np.where(ok, px[np.clip(i + 1, 0, len(ts) - 1)], np.nan)
        cur = np.where(ok, px[np.clip(i, 0, len(ts) - 1)], np.nan)
        R[c] = np.nan_to_num(nxt / cur - 1.0)
    pnl = (E * R).sum(axis=1)
    turn = E.diff().abs()
    turn.iloc[0] = E.iloc[0].abs()
    pnl -= sum(turn[c] * cost_rate(c) for c in E.columns)
    if funding is not None:
        for c in E.columns:
            if c in funding:
                pnl -= E[c] * funding[c].reindex(E.index).fillna(0.0)
    return pnl


def daily(r):
    """Hourly return series (index ms) -> daily compounded returns (UTC days)."""
    d = pd.to_datetime(r.index, unit="ms", utc=True).floor("D")
    return (1 + r).groupby(d).prod() - 1


def btc_daily(candles):
    ts, px = candles["BTC"]
    s = pd.Series(px, index=pd.to_datetime(ts, unit="ms", utc=True))
    o = s[s.index.hour == 0]
    return (o.shift(-1) / o - 1).dropna()   # open 00:00 day d -> open 00:00 day d+1


def beta_hedge(y, btc, window=30):
    """y daily net copier returns. Hedge -beta_t in BTC, beta from the previous `window` days only; hedge costs."""
    x = btc.reindex(y.index).fillna(0.0)
    cov = y.rolling(window, min_periods=10).cov(x).shift(1)
    var = x.rolling(window, min_periods=10).var().shift(1)
    b = (cov / var).fillna(0.0).clip(-3, 3)
    return y - b * x - b.diff().abs().fillna(b.abs()) * cost_rate("BTC"), b
