"""FX1 · G10 rate repricing vs FX (Pau's study H1 of the FX Repricing Engine).

    python -m sokoresearch test FX1_rate_repricing    → the gate
    python -m sokoresearch fx1 table                  → findings/FX1_table.md (Pau's bucket table, descriptive)

Point in time: signal on day t uses 2-year yields closed by t (Asia and Europe close before the noon New York FX
fix of H.10, the US 2-year closes after it) and the trade happens at the H.10 fix of t+1. Returns are log cross
returns plus the policy-rate differential (carry) earned day by day.
"""
import itertools

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats

CCYS = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NOK", "SEK"]
COST = 2.0
BUCKETS = [(0, 10), (10, 25), (25, 50), (50, 75), (75, 1e9)]
HS = [5, 10, 20, 40, 60]


def load():
    r = pd.read_parquet(paths.HIST / "g10_rates.parquet")
    fx = pd.read_parquet(paths.HIST / "g10_fx.parquet")
    usd = fx.pivot_table(index="date", columns="ccy", values="usd").sort_index()
    usd["USD"] = 1.0
    usd = usd[usd.index >= "1999-01-04"]
    idx = usd.index
    y2 = r[r.k == "y2"].pivot_table(index="date", columns="ccy", values="v").sort_index()
    pol = r[r.k == "pol"].pivot_table(index="date", columns="ccy", values="v").sort_index()
    al = lambda d: d.reindex(d.index.union(idx)).ffill(limit=5).reindex(idx)
    return usd[CCYS], al(y2)[CCYS], pol.reindex(pol.index.union(idx)).ffill().reindex(idx)[CCYS]


def pairs():
    return list(itertools.combinations(CCYS, 2))


def features(usd, y2, pol):
    """Per pair: log price, spread change over 20 sessions (bp), trailing beta, gap, daily carry."""
    F = {}
    for a, b in pairs():
        lp = np.log(usd[a] / usd[b])
        s = (y2[a] - y2[b]) * 100
        ok = lp.notna() & s.notna()
        if ok.sum() < 400:
            continue
        lp, s = lp.where(ok), s.where(ok)
        dlp, ds = lp.diff(), s.diff()
        beta = (dlp.rolling(252, min_periods=126).cov(ds) / ds.rolling(252, min_periods=126).var())
        ds20 = s - s.shift(20)
        fx20 = lp - lp.shift(20)
        gap = beta.clip(lower=0) * ds20 - fx20  # >0: cross moved less up than the spread change implies
        carry = ((pol[a] - pol[b]) / 100 / 252).fillna(0.0)
        F[a + b] = pd.DataFrame({"lp": lp, "ds20": ds20, "beta": beta, "gap": gap, "under": np.sign(ds20) * gap > 0, "carry": carry})
    return F


def _fwd(f, h):
    """Return of holding the cross from t+1 to t+1+h, carry included (log, per unit long)."""
    lp, c = f.lp, f.carry
    cs = c.cumsum()
    return (lp.shift(-(1 + h)) - lp.shift(-1)) + (cs.shift(-(1 + h)) - cs.shift(-1))


def table(F=None):
    if F is None:
        F = features(*load())
    rows = []
    for filt in ("under-reacted", "all"):
        for lo, hi in BUCKETS:
            line = {"filter": filt, "bucket": f"{lo}-{hi:.0f} bp" if hi < 1e8 else f">{lo} bp"}
            for h in HS:
                per, pd_n, hits = [], 0, 0
                for k, f in F.items():
                    m = f.ds20.abs().between(lo, hi, inclusive="left") & f.beta.notna()
                    if filt == "under-reacted":
                        m &= f.under
                    x = (np.sign(f.ds20) * _fwd(f, h))[m].dropna()
                    per.append(x.rename(k))
                    pd_n += len(x); hits += int((x > 0).sum())
                D = pd.concat(per, axis=1).mean(axis=1).dropna() if per else pd.Series(dtype=float)
                t = stats.nw_t(D.values, lag=h) if hasattr(stats, "nw_t") else _nw_t(D.values, h)
                line[f"ret{h}"] = D.mean() * 1e4 if len(D) else np.nan
                line[f"t{h}"] = t
                line[f"hit{h}"] = hits / pd_n if pd_n else np.nan
                if h == 20:
                    line["N"] = pd_n
                    line["dates"] = len(D)
            rows.append(line)
    return pd.DataFrame(rows)


def _nw_t(x, lag):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < lag + 10:
        return np.nan
    e = x - x.mean()
    v = e @ e / n
    for L in range(1, lag + 1):
        v += 2 * (1 - L / (lag + 1)) * (e[L:] @ e[:-L]) / n
    return x.mean() / np.sqrt(v / n)


def run_cfg(F, usd, thr, h, filt):
    pnl, gross, cost, held, dec = [], [], [], [], {}
    for k, f in F.items():
        a, b = k[:3], k[3:]
        sig = np.sign(f.ds20).where(f.ds20.abs() >= thr, 0.0)
        if filt:
            sig = sig.where(f.under, 0.0)
        sig = sig.where(f.beta.notna(), 0.0).fillna(0.0)
        keep = np.arange(len(sig)) % h == 0
        pos = sig.where(pd.Series(keep, index=sig.index)).ffill().fillna(0.0) / len(F)
        px = (usd[a] / usd[b]).dropna()
        r = bt.backtest(pos.reindex(px.index).fillna(0.0), px, COST, carry=-f.carry.reindex(px.index).fillna(0.0), ppy=252)
        pnl.append(r.pnl.rename(k)); gross.append(r.gross.rename(k)); cost.append(r.cost.rename(k)); held.append(r.held.abs().rename(k)); dec[k] = r.pos
    P = pd.concat(pnl, axis=1).fillna(0.0)
    j = lambda L: pd.concat(L, axis=1).reindex(P.index).fillna(0.0).sum(axis=1)
    return bt.Result(P.sum(axis=1), j(gross), j(cost), P.sum(axis=1) * 0, j(held), 252, pd.DataFrame(dec))


def experiment():
    usd, y2, pol = load()
    F = features(usd, y2, pol)
    results, cfg = {}, {}
    for thr, h, filt in itertools.product((10, 25, 50), (5, 20, 60), (True, False)):
        k = f"thr{thr}_h{h}_{'under' if filt else 'mom'}"
        cfg[k] = (thr, h, filt)
        results[k] = run_cfg(F, usd, thr, h, filt)

    def placebo(name):
        thr, h, filt = cfg[name]
        n = len(usd)
        rows = pd.Series(np.arange(n), index=usd.index)

        def stat(s):
            G = {}
            for k, f in F.items():
                g = f.copy()
                for c in ("ds20", "under", "beta"):
                    g[c] = f[c].iloc[s.to_numpy()].values if len(f) == n else f[c]
                G[k] = g
            return stats.sharpe(run_cfg(G, usd, thr, h, filt).pnl)
        return stat, rows
    return gate.evaluate("FX1_rate_repricing", results, ppy=252, placebo_fn=placebo, horizon=20, holdout_days=365,
                         notes=f"{len(F)} crosses of {', '.join(CCYS)}; 2-year govt yields (GBP SONIA OIS 2y from 2009, AUD from 2013, NOK from 2019); "
                               "H.10 noon fix, trade t+1, 2 bp a side, policy-rate carry daily. Positions sum to 1 across pairs.")


def main(argv):
    if not argv or argv[0] == "table":
        T = table()
        out = paths.FINDINGS / "FX1_table.md"
        lines = ["# FX1 · Pau's table: 2-year spread change over 20 sessions vs what the cross does next",
                 "", "Position = direction of the spread change (long A/B when A's 2y rose against B's). Returns in bp, carry included,",
                 "from the H.10 fix of t+1. t = Newey-West on the daily average across pairs (lag = horizon). Descriptive, not the gate.", ""]
        cols = ["filter", "bucket", "N", "dates"] + [f"{p}{h}" for h in HS for p in ("ret", "hit", "t")]
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "---|" * len(cols))
        for _, r in T.iterrows():
            lines.append("| " + " | ".join(str(r[c]) if c in ("filter", "bucket") else (f"{r[c]:.0f}" if c in ("N", "dates") else f"{r[c]:.2f}" if c.startswith("hit") else f"{r[c]:.1f}") for c in cols) + " |")
        out.write_text("\n".join(lines) + "\n")
        print("\n".join(lines))
        return T
