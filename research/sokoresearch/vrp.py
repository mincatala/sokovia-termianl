"""H25: the variance risk premium, timed by a regression that is re-estimated as data arrive (Quant Guild video,
"How to Quant Trade in 3 Minutes"). Also the descriptive facts the video rests on: implied vs realised vol, the
regression, the variance-swap carry and its structural breaks. Not investment advice."""
import numpy as np
import pandas as pd

from . import bt, gate, stats

H = 21                     # trading days of the forward realised-vol window (the VIX horizon)
FIX_END = pd.Timestamp("2010-12-31")
SVXY_HALF = pd.Timestamp("2018-02-28")   # SVXY went from -1x to -0.5x the short-term VIX futures index


def _day(df):
    d = df.copy()
    d["day"] = pd.to_datetime(d.ts).dt.tz_convert(None).dt.normalize()
    return d


def frame(yd, yv):
    """One row per S&P trading day: VIX, VIX3M, realised vol (past and next 21 days, annualised %), short-vol return."""
    sp = _day(yd[yd.sym == "^GSPC"]).set_index("day")["c"].sort_index()
    v = _day(yv)
    now = pd.Timestamp.now(tz="UTC").tz_convert(None).normalize()
    v = v[v.day < now]                                   # drop today's unfinished bar
    px = v.pivot_table(index="day", columns="sym", values="ac").sort_index()
    D = pd.DataFrame({"spx": sp[sp.index < now]})
    D = D[D.index >= "1990-01-01"]
    for s, k in (("^VIX", "vix"), ("^VIX3M", "vix3m"), ("SVXY", "svxy"), ("^PUT", "put"), ("SPY", "spy")):
        D[k] = px[s].reindex(D.index) if s in px else np.nan
    r = np.log(D.spx).diff()
    D["r"] = r
    D["rv_past"] = np.sqrt((r ** 2).rolling(H).mean() * 252) * 100
    D["rv_fwd"] = D.rv_past.shift(-H)                    # realised over t+1..t+21: known only at t+21
    sr = D.svxy.pct_change()
    D["short_vol_ret"] = np.where(D.index >= SVXY_HALF, 2 * sr, sr)
    D["tk"] = pd.to_datetime(D.index).tz_localize("UTC") + pd.Timedelta(hours=21)
    return D


def _ols(X, y):
    A = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    return beta


def expected_premium(D, model, refit=21, roll=756):
    """VIX minus the model's forecast of the next 21 days' realised vol, using only labels known at each day."""
    X = D[["vix", "rv_past"]].to_numpy()
    y = D.rv_fwd.to_numpy()
    ok = ~np.isnan(X).any(1) & ~np.isnan(y)
    idx = np.arange(len(D))
    out = np.full(len(D), np.nan)
    if model == "fixed":
        m = ok & (D.index <= FIX_END)
        m &= idx + H <= np.where(D.index <= FIX_END)[0].max()   # labels known by the end of 2010
        b = _ols(X[m], y[m])
        start = np.where(D.index > FIX_END)[0][0]
        out[start:] = X[start:, 0] - (b[0] + X[start:] @ b[1:])
        return pd.Series(out, index=D.index), {"fixed": b}
    betas = {}
    b = None
    for i in range(len(D)):
        if i % refit == 0:
            known = ok & (idx + H <= i)
            if model == "rolling":
                cand = np.where(known)[0][-roll:]
                known = np.zeros(len(D), bool); known[cand] = True
            if known.sum() >= 500:
                b = _ols(X[known], y[known]); betas[D.index[i]] = b
        if b is not None and not np.isnan(X[i]).any():
            out[i] = X[i, 0] - (b[0] + X[i] @ b[1:])
    return pd.Series(out, index=D.index), betas


def describe(D):
    """The video's facts on our data: how often and by how much the VIX overstates realised vol, the regression,
    the variance-swap carry and where it broke."""
    d = D.dropna(subset=["vix", "rv_fwd"])
    gap = d.vix - d.rv_fwd
    b = _ols(d[["vix"]].to_numpy(), d.rv_fwd.to_numpy())
    # short 1-month variance swap struck at VIX^2, P&L in variance points / (2 * VIX) ≈ vol points; non-overlapping months
    m = d.iloc[::H]
    vs = (m.vix ** 2 - m.rv_fwd ** 2) / (2 * m.vix)
    by_dec = gap.groupby((d.index.year // 5) * 5).agg(["mean", lambda s: (s > 0).mean(), "count"])
    worst = vs.nsmallest(6)
    roll_b = {}
    for y0 in range(1990, 2023, 4):
        w = d[(d.index.year >= y0) & (d.index.year < y0 + 4)]
        if len(w) > 300:
            roll_b[f"{y0}-{y0 + 3}"] = [round(float(x), 2) for x in _ols(w[["vix"]].to_numpy(), w.rv_fwd.to_numpy())]
    return {"n": int(len(d)), "share_vix_above": float((gap > 0).mean()), "mean_gap": float(gap.mean()),
            "median_gap": float(gap.median()), "reg_rv_on_vix": [float(b[0]), float(b[1])],
            "varswap_mean_volpts": float(vs.mean()), "varswap_sharpe_ann": float(vs.mean() / vs.std() * np.sqrt(12)),
            "varswap_hit": float((vs > 0).mean()), "worst_months": {str(k.date()): round(float(v), 1) for k, v in worst.items()},
            "gap_by_5y": {int(k): [round(float(a), 2), round(float(c), 2), int(n)] for k, (a, c, n) in by_dec.iterrows()},
            "reg_by_4y": roll_b}


def h25_vrp_adaptive(yd, yv):
    D = frame(yd, yv)
    T = D[D.svxy.notna()].copy()                          # tradable since Oct 2011
    px = (1 + T.short_vol_ret.fillna(0.0)).cumprod()
    px.index = pd.DatetimeIndex(T.tk)
    bh = px.pct_change()
    cost = bt.COSTS_BPS["spot_etf"]
    inverted = pd.Series((T.vix >= T.vix3m).to_numpy(), index=px.index)
    eps = {m: expected_premium(D, m)[0].reindex(T.index).set_axis(px.index) for m in ("fixed", "expanding", "rolling")}
    results, sigs = {}, {}

    def pos_from(score, thr):
        p = (score > thr).astype(float)
        p[score.isna()] = 0.0
        return p

    for m, ep in eps.items():
        for filt in ("none", "term"):
            score = ep.where(~inverted, -99.0) if filt == "term" else ep
            for thr in (0.0, 2.0):
                k = f"{m}_{filt}_thr{thr:.0f}"
                sigs[k] = (score, thr)
                results[k] = _excess(bt.backtest(pos_from(score, thr), px, cost, ppy=252), bh)

    def placebo(name):
        score, thr = sigs[name]
        return (lambda s: stats.sharpe(_excess(bt.backtest(pos_from(s, thr), px, cost, ppy=252), bh).pnl)), score

    # context, not part of the decision
    desc = describe(D)
    always = bt.backtest(pd.Series(1.0, index=px.index), px, cost, ppy=252).metrics()
    put = D.put.pct_change(); spy = D.spy.pct_change()
    pp = pd.DataFrame({"put": put, "spy": spy}).dropna()
    beta_put = float(np.cov(pp.put, pp.spy)[0, 1] / pp.spy.var())
    resid = pp.put - beta_put * pp.spy
    gross = {k: float(v.held.mean()) for k, v in results.items()}
    notes = (
        f"**The video's facts on our data (S&P 500, {desc['n']} days since 1990).** VIX above the next 21 days' realised vol "
        f"{desc['share_vix_above']:.0%} of days, by {desc['mean_gap']:.1f} vol points on average (median {desc['median_gap']:.1f}). "
        f"Regression realised = {desc['reg_rv_on_vix'][0]:.2f} + {desc['reg_rv_on_vix'][1]:.2f} x VIX. "
        f"Short 1-month variance swap at VIX (non-overlapping months): {desc['varswap_mean_volpts']:.2f} vol points a month, "
        f"Sharpe {desc['varswap_sharpe_ann']:.2f}, wins {desc['varswap_hit']:.0%}; worst months {desc['worst_months']}. "
        f"Gap by 5 years [mean, share > 0, n]: {desc['gap_by_5y']}. Regression [a, b] by 4 years: {desc['reg_by_4y']}.\n\n"
        f"**Always short vol (SVXY-equivalent, 2011+), net:** Sharpe {always['sharpe_ann']:.2f}, return {always['ret_ann']:.1%}, "
        f"vol {always['vol_ann']:.1%}, max drawdown {always['max_dd']:.0%}. "
        f"Cboe PutWrite ^PUT vs SPY since 1996: beta {beta_put:.2f}, annual alpha {resid.mean() * 252:.1%} (t {resid.mean() / resid.std() * np.sqrt(len(resid)):.1f}).\n\n"
        f"Average time in the trade by config: { {k: round(v, 2) for k, v in gross.items()} }. "
        f"Results above are the excess over always-short at the same past average exposure (timing and adaptation only).")
    return gate.evaluate("H25_vrp_adaptive", results, ppy=252, placebo_fn=placebo, horizon=H, holdout_days=365, notes=notes)


def _excess(res, bh):
    e = res.held.abs().expanding().mean().shift(1).fillna(0.0)
    ex = res.pnl - e * bh.reindex(res.pnl.index).fillna(0.0)
    return bt.Result(ex, res.gross, res.cost, res.carry, res.held, res.ppy, res.pos)
