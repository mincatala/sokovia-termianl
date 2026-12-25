"""HB1: BTC intraday reversal on Binance 1 h bars, with taker or maker execution (docs/RESEARCH.md)."""
import numpy as np
import pandas as pd

from . import bt, gate, paths, stats


def bars():
    d = pd.read_parquet(paths.HIST / "binance_btc_1h.parquet").set_index("ts").sort_index()
    return d[~d.index.duplicated()]


def target(d, L):
    """Decision at the close of each bar: -clip(z, -2, 2)/2 with z = L-hour log return / (168 h vol x sqrt L)."""
    lr = np.log(d.c).diff()
    z = np.log(d.c / d.c.shift(L)) / (lr.rolling(168, min_periods=100).std() * np.sqrt(L))
    return (-z.clip(-2, 2) / 2).fillna(0.0)


def simulate(d, tgt, mode, band=0.25, taker_bps=bt.COSTS_BPS["binance_perp"], maker_bps=2.0, offset_bps=2.0):
    """Hourly net returns. tgt[t] is known at the close of bar t and acted on during bar t+1.
    Return of bar t = pos held over bar t x (open t+1 / open t - 1) + fills during bar t, minus fees and funding."""
    o, h, l = d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy()
    fund = d.funding.fillna(0.0).to_numpy()
    want = tgt.to_numpy()
    n = len(d)
    pnl, held, cost = np.zeros(n), np.zeros(n), np.zeros(n)
    pos = 0.0
    for t in range(1, n - 1):
        nxt = o[t + 1] / o[t] - 1.0
        goal = want[t - 1]
        dlt = goal - pos if abs(goal - pos) > band else 0.0
        r = pos * nxt
        c = 0.0
        if dlt != 0.0:
            if mode == "taker":
                r += dlt * nxt
                c = abs(dlt) * taker_bps / 1e4
                pos += dlt
            else:
                px = o[t] * (1 - offset_bps / 1e4) if dlt > 0 else o[t] * (1 + offset_bps / 1e4)
                filled = l[t] < px if dlt > 0 else h[t] > px
                if filled:
                    r += dlt * (o[t + 1] / px - 1.0)
                    c = abs(dlt) * maker_bps / 1e4
                    pos += dlt
        r -= pos * fund[t + 1] if fund[t + 1] else 0.0   # settlement at the open of the next bar
        pnl[t], held[t], cost[t] = r - c, pos, c
    idx = d.index
    s = lambda x: pd.Series(x, index=idx)
    return bt.Result(s(pnl), s(pnl + cost), s(cost), s(np.zeros(n)), s(held), 8760)


def excess(res, d):
    """Remove drift: strategy minus its signed average net exposure (known before each bar) x BTC."""
    bh = (d.o.shift(-1) / d.o - 1.0).fillna(0.0)
    e = res.held.expanding().mean().shift(1).fillna(0.0)
    ex = res.pnl - e * bh
    return bt.Result(ex, res.gross, res.cost, res.carry, res.held, res.ppy)


def hb1_btc_intraday_reversal(hid="HB1_btc_intraday_reversal"):
    d = bars()
    results, sig = {}, {}
    for L in (4, 24):
        tg = target(d, L)
        for mode in ("taker", "maker"):
            k = f"L{L}_{mode}"
            results[k], sig[k] = excess(simulate(d, tg, mode), d), (tg, mode)

    def placebo(name):
        tg, mode = sig[name]
        return (lambda s: stats.sharpe(excess(simulate(d, s, mode), d).pnl)), tg

    notes = ("Binance BTCUSDT perp 1 h, 2020-2026. Maker fills need the bar to trade strictly through the quote, so "
             "unfilled orders and adverse selection are in the result. Funding paid at each settlement.")
    return gate.evaluate(hid, results, ppy=8760, placebo_fn=placebo, horizon=24, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS = {"HB1_btc_intraday_reversal": hb1_btc_intraday_reversal}
