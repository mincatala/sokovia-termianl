"""HC1-HC3: the House of Arbitrage crash-timing signals turned into strategies (edge board 26, 30 Dec 2026).
Every signal is aligned to SPY closes by the time it became known (`tk`); VIX closes 15 minutes after SPY, so a VIX
reading is used from the next SPY close. Positions are decided at a close and earn from the next bar (bt delay 1)."""
import itertools

import numpy as np
import pandas as pd

from . import bt, gate, stats
from .experiments import _excess, _hist

COST = bt.COSTS_BPS["spot_etf"]


def _spy(start):
    y = _hist("yahoo_daily")
    s = y[y.sym == "SPY"]
    px = bt.bars_from(s, price="ac")
    return px[px.index >= pd.Timestamp(start, tz="UTC")]


def _known(idx, df, col="v", lag=pd.Timedelta(0)):
    d = df[["tk", col]].copy()
    d["tk"] = pd.to_datetime(d.tk, utc=True) + lag
    return bt.asof(idx, d, [col])[col]


def _sid(name, sid):
    f = _hist(name)
    return f[f.sid == sid].sort_values("ts")


def flags(idx):
    """Boolean Series on SPY bars, each known at that close."""
    v = _hist("yahoo_vol")
    vix = _known(idx, v[v.sym == "^VIX"], "c", pd.Timedelta(minutes=15))
    v3m = _known(idx, v[v.sym == "^VIX3M"], "c", pd.Timedelta(minutes=15))
    ratio = vix / v3m
    ic = _sid("fred_weekly", "ICSA").copy()
    ma4 = ic.v.rolling(4).mean()
    ic["ch"] = ma4 / ma4.shift(13) - 1
    claims = _known(idx, ic.dropna(subset=["ch"]), "ch") > 0.15
    baa = _sid("fred_extra", "BAA10Y").copy()
    baa["d63"] = baa.v - baa.v.shift(63)
    credit = _known(idx, baa.dropna(subset=["d63"]), "d63") >= 0.35
    g10, b3 = _sid("fred_daily", "DGS10"), _sid("fred_daily", "DTB3")
    cv = g10.merge(b3[["ts", "v"]], on="ts", suffixes=("", "_b")).assign(spread=lambda d: d.v - d.v_b)
    inv = (_known(idx, cv, "spread") < 0).astype(float)
    curve24 = inv.rolling(504, min_periods=1).max().astype(bool)
    return pd.DataFrame({"ratio": ratio, "claims": claims, "credit": credit, "curve24": curve24}, index=idx)


def _net_excess(res, bh):
    e = res.held.expanding().mean().shift(1).fillna(0.0)
    ex = res.pnl - e * bh.reindex(res.pnl.index).fillna(0.0)
    return bt.Result(ex, res.gross, res.cost, res.carry, res.held, res.ppy, res.pos)


def _raw(results_raw, bh_px):
    def m(r):
        x = r.pnl.dropna(); eq = (1 + x).cumprod()
        cagr = eq.iloc[-1] ** (252 / len(x)) - 1
        return f"CAGR {cagr:.1%}, Sharpe {stats.sharpe_ann(x, 252):.2f}, max DD {(eq / eq.cummax() - 1).min():.0%}, avg exposure {r.held.mean():.2f}"
    out = [f"{k}: {m(r)}" for k, r in results_raw.items()]
    bh = bt.backtest(pd.Series(1.0, index=bh_px.index), bh_px, 0.0, ppy=252)
    out.append(f"SPY held: {m(bh)}")
    eps = {"2008": ("2007-10-09", "2009-03-09"), "2020": ("2020-02-19", "2020-03-23"), "2022": ("2022-01-03", "2022-10-12"),
           "2018Q4": ("2018-09-20", "2018-12-24"), "2025": ("2025-02-19", "2025-04-08")}
    rows = []
    for k, r in list(results_raw.items()) + [("SPY", bh)]:
        cells = []
        for e, (a, b) in eps.items():
            x = r.pnl[(r.pnl.index > pd.Timestamp(a, tz="UTC")) & (r.pnl.index <= pd.Timestamp(b, tz="UTC") + pd.Timedelta(days=1))]
            cells.append(f"{e} {(1 + x).prod() - 1:+.0%}" if len(x) else f"{e} n/a")
        rows.append(f"{k}: " + ", ".join(cells))
    return "Raw net results, full sample (holdout included): " + "; ".join(out) + ". Bear markets (peak to trough): " + "; ".join(rows) + "."


def hc1_risk_off_flags():
    px = _spy("2006-07-18")
    F = flags(px.index)
    F = F[F.ratio.notna()]
    px = px.loc[F.index]
    bh = px.pct_change()
    sets = {"vix": ["vix"], "vix_claims": ["vix", "claims"], "vix_claims_credit": ["vix", "claims", "credit"]}

    def flag(F, keys):
        f = pd.Series(False, index=F.index)
        for k in keys:
            f |= (F.ratio > 1.0) if k == "vix" else F[k].fillna(False).astype(bool)
        return f

    results, raw, sigs = {}, {}, {}
    for (name, keys), cut in itertools.product(sets.items(), (0.5, 1.0)):
        k = f"{name}_cut{cut}"
        f = flag(F, keys)
        sigs[k] = (f, cut)
        r = bt.backtest(1.0 - cut * f.astype(float), px, COST, ppy=252)
        raw[k] = r
        results[k] = _excess(r, bh)

    def placebo(name):
        f, cut = sigs[name]
        return (lambda s: stats.sharpe(_excess(bt.backtest(1.0 - cut * s.astype(float), px, COST, ppy=252), bh).pnl)), f
    return gate.evaluate("HC1_risk_off_flags", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=_raw(raw, px))


def hc2_buy_vix_backwardation():
    px = _spy("2006-07-18")
    F = flags(px.index)
    F = F[F.ratio.notna()]
    px = px.loc[F.index]
    bh = px.pct_change()
    results, raw, sigs = {}, {}, {}

    def pos(trig, n):
        return trig.astype(float).rolling(n, min_periods=1).max()

    for n, thr in itertools.product((10, 20), (1.0, 1.05)):
        k = f"hold{n}_thr{thr:.2f}"
        trig = F.ratio > thr
        sigs[k] = (trig, n)
        r = bt.backtest(pos(trig, n), px, COST, ppy=252)
        raw[k] = r
        results[k] = _excess(r, bh)

    def placebo(name):
        trig, n = sigs[name]
        return (lambda s: stats.sharpe(_excess(bt.backtest(pos(s.astype(bool), n), px, COST, ppy=252), bh).pnl)), trig
    return gate.evaluate("HC2_buy_vix_backwardation", results, ppy=252, placebo_fn=placebo, horizon=20, holdout_days=365, notes=_raw(raw, px))


def hc3_short_fragile_trend():
    px = _spy("1993-01-29")
    F = flags(px.index)
    below = (px < px.rolling(200).mean()).shift(1).fillna(False).astype(bool)  # previous close: no same-close decision
    fragile = F.curve24.fillna(False) | F.claims.fillna(False) | F.credit.fillna(False)
    start = px.index[200]
    px, below, fragile = px[start:], below[start:], fragile[start:]
    bh = px.pct_change()

    def pos(sig, action, stop):
        p = np.ones(len(sig)); s = sig.to_numpy(); c = px.to_numpy()
        entry, stopped = None, False
        for t in range(len(s)):
            if not s[t]:
                entry, stopped = None, False; continue
            if stopped:
                continue
            if entry is None:
                entry = c[t]
            if stop and action < 0 and c[t] >= entry * (1 + stop):
                stopped = True; continue
            p[t] = action
        return pd.Series(p, index=sig.index)

    results, raw, sigs = {}, {}, {}
    for filt, action, stop in itertools.product(("macro", "plain"), (0.0, -1.0), (None, 0.05)):
        if action == 0.0 and stop:  # a stop only applies to a short
            continue
        k = f"{filt}_{'short' if action < 0 else 'flat'}{'_stop5' if stop else ''}"
        sig = (below & fragile) if filt == "macro" else below
        sigs[k] = (sig, action, stop)
        r = bt.backtest(pos(sig, action, stop), px, COST, ppy=252)
        raw[k] = r
        results[k] = _net_excess(r, bh)

    def placebo(name):
        sig, action, stop = sigs[name]
        return (lambda s: stats.sharpe(_net_excess(bt.backtest(pos(s.astype(bool), action, stop), px, COST, ppy=252), bh).pnl)), sig
    notes = _raw(raw, px) + f" Share of days fragile: {fragile.mean():.0%}; below the 200-day: {below.mean():.0%}; both: {(below & fragile).mean():.0%}."
    return gate.evaluate("HC3_short_fragile_trend", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


def _fragile(idx):
    F = flags(idx)
    return (F.curve24.fillna(False) | F.claims.fillna(False) | F.credit.fillna(False)).astype(bool)


def _nomura(px):
    from .flows import nomura_signal
    return nomura_signal(px)


def hc4_cta_spx():
    px = _spy("1993-01-29")
    sig = _nomura(px.to_frame("SPY"))["SPY"]
    vol = px.pct_change().rolling(63, min_periods=40).std() * np.sqrt(252)
    base = (sig * 0.10 / vol).clip(-2, 2)
    fragile = _fragile(px.index)
    start = px.index[260]
    px, base, fragile = px[start:], base[start:], fragile[start:]
    bh = px.pct_change()

    def arm(b, mode):
        if mode == "longonly":
            return b.clip(lower=0)
        if mode == "macro":
            return b.where((b >= 0) | fragile, 0.0)
        return b

    results, raw = {}, {}
    for mode in ("pure", "longonly", "macro"):
        r = bt.backtest(arm(base, mode).fillna(0.0), px, COST, ppy=252)
        raw[mode] = r
        results[mode] = _net_excess(r, bh)

    def placebo(name):
        return (lambda s: stats.sharpe(_net_excess(bt.backtest(arm(s, name).fillna(0.0), px, COST, ppy=252), bh).pnl)), base
    notes = _raw(raw, px) + f" Average SPY weight: pure {base.mean():.2f}, share of days short {(base < 0).mean():.0%}."
    return gate.evaluate("HC4_cta_spx", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


def hc5_cta_book():
    from .experiments import _etf_px, _portfolio
    from .flows import UNIVERSE
    syms = [s for g in UNIVERSE.values() for s in g]
    px = _etf_px(syms)
    px = px[px.index >= pd.Timestamp("2003-01-01", tz="UTC")]
    sig = _nomura(px)
    vol = px.pct_change().rolling(63, min_periods=40).std() * np.sqrt(252)
    lo = pd.DataFrame(0.0, index=px.index, columns=px.columns)
    for g, ss in UNIVERSE.items():
        ss = [x for x in ss if x in px]
        lo[ss] = (0.10 / vol[ss]).div(len(UNIVERSE) * len(ss) ** 0.5)
    lo = lo.clip(0, 3).fillna(0.0)
    base = (sig * lo).clip(-3, 3).fillna(0.0)
    fragile = _fragile(px.index)
    eq = UNIVERSE["eq"]
    start = px.index[260]
    px, base, lo, fragile = px[start:], base[start:], lo[start:], fragile[start:]
    lor = _portfolio(lo, px, COST)
    gross_lo = lo.sum(axis=1).replace(0, np.nan)

    def arm(B, mode):
        if mode == "macro":
            B = B.copy(); m = (B[eq] < 0) & ~fragile.to_numpy()[:, None]
            B[eq] = B[eq].mask(m, 0.0)
        return B

    def excess(B):
        r = _portfolio(B, px, COST)
        e = (B.sum(axis=1) / gross_lo).fillna(0.0).expanding().mean().shift(1).fillna(0.0)
        ex = r.pnl - e.reindex(r.pnl.index).fillna(0.0) * lor.pnl.reindex(r.pnl.index).fillna(0.0)
        return bt.Result(ex, r.gross, r.cost, r.carry, r.held, 252, r.pos), r

    results, raw = {}, {}
    for mode in ("pure", "macro"):
        results[mode], raw[mode] = excess(arm(base, mode))
    from .experiments import _shift_rows

    def placebo(name):
        rows = pd.Series(np.arange(len(base)), index=base.index)
        return (lambda s: stats.sharpe(excess(arm(_shift_rows(base, s), name))[0].pnl)), rows
    def m(r):
        x = r.pnl.dropna(); eqc = (1 + x).cumprod()
        return f"CAGR {eqc.iloc[-1] ** (252 / len(x)) - 1:.1%}, Sharpe {stats.sharpe_ann(x, 252):.2f}, vol {x.std() * np.sqrt(252):.0%}, max DD {(eqc / eqc.cummax() - 1).min():.0%}"
    eps = {"2008": ("2007-10-09", "2009-03-09"), "2020": ("2020-02-19", "2020-03-23"), "2022": ("2022-01-03", "2022-10-12")}
    def ep(r):
        out = []
        for e, (a, b) in eps.items():
            x = r.pnl[(r.pnl.index > pd.Timestamp(a, tz="UTC")) & (r.pnl.index <= pd.Timestamp(b, tz="UTC") + pd.Timedelta(days=1))]
            out.append(f"{e} {(1 + x).prod() - 1:+.0%}")
        return ", ".join(out)
    notes = "Raw net, full sample: " + "; ".join(f"{k}: {m(r)} ({ep(r)})" for k, r in raw.items()) + f"; long-only same-risk book: {m(lor)} ({ep(lor)})."
    return gate.evaluate("HC5_cta_book", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


def hc6_cta_short_only():
    px = _spy("1993-01-29")
    sig = _nomura(px.to_frame("SPY"))["SPY"]
    vol = px.pct_change().rolling(63, min_periods=40).std() * np.sqrt(252)
    fragile = _fragile(px.index)
    start = px.index[260]
    px, sig, vol, fragile = px[start:], sig[start:], vol[start:], fragile[start:]
    bh = px.pct_change()

    def arm(sg, mode):
        w = (sg * 0.10 / vol).clip(-2, 2)
        sh = w.clip(upper=0)
        if mode == "short_only":
            return sh.fillna(0.0)
        if mode == "overlay_macro":
            sh = sh.where(fragile, 0.0)
        if mode == "overlay_strong":
            sh = sh.where(sg < -0.5, 0.0)
        return (1.0 + sh).fillna(1.0)

    results, raw = {}, {}
    for mode in ("short_only", "overlay", "overlay_macro", "overlay_strong"):
        r = bt.backtest(arm(sig, mode), px, COST, ppy=252)
        raw[mode] = r
        results[mode] = _net_excess(r, bh)

    def placebo(name):
        return (lambda s: stats.sharpe(_net_excess(bt.backtest(arm(s, name), px, COST, ppy=252), bh).pnl)), sig
    notes = _raw(raw, px) + f" Share of days the CTA is short: {(sig < 0).mean():.0%}; below -0.5: {(sig < -0.5).mean():.0%}."
    return gate.evaluate("HC6_cta_short_only", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


CRASH = {"HC6_cta_short_only": hc6_cta_short_only, "HC4_cta_spx": hc4_cta_spx, "HC5_cta_book": hc5_cta_book, "HC1_risk_off_flags": hc1_risk_off_flags, "HC2_buy_vix_backwardation": hc2_buy_vix_backwardation,
         "HC3_short_fragile_trend": hc3_short_fragile_trend}
