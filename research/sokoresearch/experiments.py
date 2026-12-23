"""Tests of the registered hypotheses. Each one builds a few fixed-parameter configurations, causally, and hands
them to the gate. Adding a configuration later still counts as a trial: the DSR sees all of them."""
import itertools

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats


def _hist(name):
    f = paths.HIST / f"{name}.parquet"
    if not f.exists():
        raise SystemExit(f"Missing {f}: run `python -m sokoresearch backfill {name.split('_8h')[0].replace('binance_klines', 'binance_klines')}` first.")
    return pd.read_parquet(f)


def _excess(res, bh):
    """Timing skill: strategy minus buy and hold scaled by the exposure the strategy had *before* each bar."""
    e = res.held.abs().expanding().mean().shift(1).fillna(0.0)
    ex = res.pnl - e * bh.reindex(res.pnl.index).fillna(0.0)
    return bt.Result(ex, res.gross, res.cost, res.carry, res.held, res.ppy)


def _z(x, win, minp=None):
    m = x.rolling(win, min_periods=minp or win // 2).mean()
    s = x.rolling(win, min_periods=minp or win // 2).std()
    return (x - m) / s


def btc_close():
    cm = _hist("coinmetrics")
    return bt.bars_from(cm[cm.asset == "btc"], price="price")


def h2_stablecoin_liquidity():
    close = btc_close()
    st = _hist("stablecoins")
    sup = bt.asof(close.index, st, ["supply"])["supply"]
    bh = close.pct_change()
    cost = bt.COSTS_BPS["hyperliquid"]
    sigs, results = {}, {}
    for n, thr, mode in itertools.product((7, 14, 30), (-0.5, 0.0, 0.5), ("long_flat", "long_short")):
        z = _z(np.log(sup).diff(n), 365, 180)
        pos = (z > thr).astype(float) if mode == "long_flat" else np.sign(z - thr).fillna(0.0)
        pos[z.isna()] = 0.0
        k = f"n{n}_thr{thr:+.1f}_{mode}"
        sigs[k] = (z, thr, mode)
        results[k] = _excess(bt.backtest(pos, close, cost), bh)
    results = {k: v for k, v in results.items() if v.pnl.notna().sum() > 400}

    def placebo(name):
        z, thr, mode = sigs[name]
        def stat(zz):
            p = (zz > thr).astype(float) if mode == "long_flat" else np.sign(zz - thr).fillna(0.0)
            p[zz.isna()] = 0.0
            return stats.sharpe(_excess(bt.backtest(p, close, cost), bh).pnl)
        return stat, z
    ic = bt.ic_by_horizon(_z(np.log(sup).diff(14), 365, 180), close, (1, 5, 10, 20))
    notes = "Rank IC of the 14-day issuance z with forward BTC log returns (h: ic, t, n): " + \
        "; ".join(f"{h}d: {v[0]:.3f}, {v[1]:.2f}, {v[2]}" for h, v in ic.items())
    return gate.evaluate("H2_stablecoin_liquidity", results, ppy=365, placebo_fn=placebo, horizon=10, notes=notes)


def h2b_etf_flows():
    close = btc_close()
    et = _hist("etf_flows")
    et = et[et.asset == "btc"].sort_values("ts")
    bh = close.pct_change()
    cost = bt.COSTS_BPS["hyperliquid"]
    results, sigs = {}, {}
    for n, thr in itertools.product((1, 3, 5), (0.0, 0.5, 1.0)):
        f = et.set_index("tk")["flow_musd"].rolling(n).sum()
        z = _z(f, 120, 60).rename("z").reset_index()
        zz = bt.asof(close.index, z, ["z"])["z"]
        pos = (zz > thr).astype(float)
        pos[zz.isna()] = 0.0
        k = f"sum{n}_thr{thr:+.1f}"
        sigs[k] = (zz, thr)
        results[k] = _excess(bt.backtest(pos, close, cost), bh)
    results = {k: v for k, v in results.items() if v.pnl.notna().sum() > 200}

    def placebo(name):
        z, thr = sigs[name]
        def stat(s):
            p = (s > thr).astype(float); p[s.isna()] = 0.0
            return stats.sharpe(_excess(bt.backtest(p, close, cost), bh).pnl)
        return stat, z
    return gate.evaluate("H2b_etf_flows", results, ppy=365, placebo_fn=placebo, horizon=5, holdout_days=180)


def _funding_panel():
    """8 h bars and funding per coin: Binance (2019+) when its backfill exists, else Hyperliquid (2023+)."""
    if (paths.HIST / "binance_funding.parquet").exists() and (paths.HIST / "binance_klines_8h.parquet").exists():
        fu, kl = _hist("binance_funding").rename(columns={"sym": "coin"}), _hist("binance_klines_8h").rename(columns={"sym": "coin"})
        coins, venue = ("BTCUSDT", "ETHUSDT", "SOLUSDT"), "binance_perp"
    else:
        fu, kl = _hist("hl_funding"), _hist("hl_candles_8h")
        coins, venue = ("BTC", "ETH", "SOL"), "hyperliquid"
    out = {}
    for c in coins:
        close = bt.bars_from(kl, key="coin", key_val=c)
        f = fu[fu.coin == c].copy()
        f["tk"] = pd.to_datetime(f.tk, utc=True).astype("datetime64[ns, UTC]")
        fs = f.set_index("tk")["funding"].sort_index()
        # carry of the bar ending at t: every funding charged in (t - 8 h, t]
        cum = fs.cumsum()
        at = bt.asof(close.index, cum.rename("c").reset_index(), ["c"])["c"].fillna(0.0)
        carry = at.diff().fillna(0.0)
        # signal: 24 h average funding as known at t
        avg24 = fs.rolling("24h").mean()
        sig = bt.asof(close.index, avg24.rename("f").reset_index(), ["f"])["f"]
        first = fs.index.min()
        close, carry, sig = close[close.index > first], carry[close.index > first], sig[close.index > first]
        out[c] = (close, carry, sig)
    return out, venue


def h1_funding_crowding():
    panel, venue = _funding_panel()
    cost = bt.COSTS_BPS[venue]
    ppy = 3 * 365
    results, sigs = {}, {}

    def positions(z, thr, hold):
        p = pd.Series(np.nan, index=z.index)
        p[z > thr] = -1.0
        p[z < -thr] = 1.0
        return p.ffill(limit=hold - 1).fillna(0.0)

    for c, (close, carry, sig) in panel.items():
        for win, thr, hold in itertools.product((90, 270), (1.5, 2.0), (3, 9)):
            z = _z(sig, win, win // 2)
            k = f"{c[:3]}_win{win}_z{thr}_hold{hold}"
            sigs[k] = (z, thr, hold, close, carry)
            results[k] = bt.backtest(positions(z, thr, hold), close, cost, carry=carry, ppy=ppy)

    def placebo(name):
        z, thr, hold, close, carry = sigs[name]
        return (lambda s: stats.sharpe(bt.backtest(positions(s, thr, hold), close, cost, carry=carry, ppy=ppy).pnl)), z
    idx = sorted(set().union(*[v.pnl.index for v in results.values()]))
    results = {k: bt.Result(v.pnl.reindex(idx).fillna(0.0), v.gross, v.cost, v.carry, v.held.reindex(idx).fillna(0.0), v.ppy) for k, v in results.items()}
    z0 = _z(panel[next(iter(panel))][2], 270, 135)
    ic = bt.ic_by_horizon(-z0, panel[next(iter(panel))][0], (1, 3, 9))
    notes = f"Venue {venue}. Rank IC of minus the BTC funding z (270 bars) with forward returns (bars of 8 h: ic, t, n): " + \
        "; ".join(f"{h}: {v[0]:.3f}, {v[1]:.2f}, {v[2]}" for h, v in ic.items())
    return gate.evaluate("H1_funding_crowding", results, ppy=ppy, placebo_fn=placebo, horizon=9, holdout_days=365, notes=notes)


EXPERIMENTS = {"H1_funding_crowding": h1_funding_crowding, "H2_stablecoin_liquidity": h2_stablecoin_liquidity, "H2b_etf_flows": h2b_etf_flows}
