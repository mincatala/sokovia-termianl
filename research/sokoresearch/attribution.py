"""What explains each asset's move, and the trade on what does not (H30).

1. `explain()`: weekly returns of every asset regressed on seven drivers at the same time (stocks, 10y yield change,
   dollar, credit, oil, gold, VIX change). Per asset and period (2010-2018, 2019-2026): R², the drivers' share
   of the explained variance (Shapley over the 7) and the main driver. Contemporaneous: it says where a move comes
   from, not what comes next.
2. `h30()`: the unexplained part (residual against six tradable factors, rolling betas known the day before),
   faded when it is large. Through the gate. Not investment advice."""
import itertools
import math

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats

FACT = ("SPY", "IEF", "UUP", "GLD", "DBC", "HYG")
UNIV = ("QQQ", "IWM", "EFA", "EEM", "EWJ", "TLT", "SHY", "LQD", "TIP", "SLV", "USO", "VNQ", "FXE", "FXY",
        "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY",
        "EWA", "EWC", "EWG", "EWH", "EWU", "EWS", "EWW", "EWZ", "EWT", "EWY", "EWP", "EWI", "EWQ", "EWL", "EWN", "EWD")


def _closes():
    y = pd.read_parquet(paths.HIST / "yahoo_daily.parquet")
    v = pd.read_parquet(paths.HIST / "yahoo_vol.parquet")
    p = pd.concat([y, v]).drop_duplicates(["sym", "ts"]).pivot_table(index="tk", columns="sym", values="ac").sort_index()
    p.index = pd.DatetimeIndex(p.index)
    return p


# ---------------------------------------------------------------- 1. attribution map
DRIVERS = {"stocks": "SPY", "rates (10y Δ)": "DGS10", "dollar": "UUP", "credit (HYG−IEF)": "CREDIT", "oil": "USO",
           "gold": "GLD", "VIX Δ": "^VIX"}


def _shapley_r2(X, y):
    cols = list(X.columns)
    k = len(cols)
    cache = {}

    def r2(S):
        S = tuple(sorted(S))
        if S not in cache:
            if not S:
                cache[S] = 0.0
            else:
                A = np.column_stack([np.ones(len(y)), X[list(S)].to_numpy()])
                b, *_ = np.linalg.lstsq(A, y, rcond=None)
                e = y - A @ b
                cache[S] = 1 - e.var() / y.var()
        return cache[S]
    sh = {}
    for c in cols:
        others = [o for o in cols if o != c]
        v = 0.0
        for n in range(k):
            for S in itertools.combinations(others, n):
                w = math.factorial(n) * math.factorial(k - n - 1) / math.factorial(k)
                v += w * (r2(S + (c,)) - r2(S))
        sh[c] = v
    return r2(tuple(cols)), sh


def explain():
    p = _closes()
    fd = pd.read_parquet(paths.HIST / "fred_daily.parquet")
    g10 = fd[fd.sid == "DGS10"].set_index("tk")["v"].astype(float)
    g10.index = pd.DatetimeIndex(g10.index)
    wk = p.resample("W-FRI").last()
    r = np.log(wk).diff()
    D = pd.DataFrame({"stocks": r.SPY, "dollar": r.UUP, "credit (HYG−IEF)": r.HYG - r.IEF, "oil": r.USO, "gold": r.GLD,
                      "VIX Δ": wk["^VIX"].diff()})
    D["rates (10y Δ)"] = g10.resample("W-FRI").last().reindex(D.index).diff()
    D = D[list(DRIVERS)]
    out = []
    for a in ("SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "LQD", "HYG", "TIP", "GLD", "SLV", "USO", "DBC", "UUP",
              "FXE", "FXY", "VNQ", "XLE", "XLF", "XLK", "XLU", "XLV", "BTC"):
        if a == "BTC":
            cm = pd.read_parquet(paths.HIST / "coinmetrics.parquet")
            b = cm[cm.asset == "btc"].set_index("tk")["price"]
            b.index = pd.DatetimeIndex(b.index)
            ya = np.log(b.resample("W-FRI").last()).diff().reindex(D.index)
        else:
            ya = r[a]
        for name, lo, hi in (("2010-18", "2010-01-01", "2018-12-31"), ("2019-26", "2019-01-01", "2027-01-01")):
            m = (D.index >= pd.Timestamp(lo, tz="UTC")) & (D.index <= pd.Timestamp(hi, tz="UTC"))
            X = D[m].copy()
            own = [k for k, v in DRIVERS.items() if v == a or (a in ("HYG", "IEF") and k == "credit (HYG−IEF)")]
            X = X.drop(columns=own)
            d = pd.concat([X, ya[m].rename("y")], axis=1).dropna()
            if len(d) < 100:
                continue
            Xs = (d.drop(columns="y") - d.drop(columns="y").mean()) / d.drop(columns="y").std()
            tot, sh = _shapley_r2(Xs, d.y.to_numpy())
            A = np.column_stack([np.ones(len(d)), Xs.to_numpy()])
            beta = np.linalg.lstsq(A, (d.y / d.y.std()).to_numpy(), rcond=None)[0][1:]
            row = {"asset": a, "period": name, "n": len(d), "r2": tot}
            for (c, s), b_ in zip(sh.items(), beta):
                row[c] = s
                row[f"b:{c}"] = b_
            out.append(row)
    return pd.DataFrame(out)


def explain_md(E, path):
    drivers = list(DRIVERS)
    L = ["# What explains each asset's weekly move (contemporaneous attribution)", "",
         "Weekly log returns regressed on seven drivers measured in the same week. **R²** = share of the asset's weekly",
         "variance the drivers explain together; each driver's number = its Shapley share of R² (they add up to R²);",
         "sign = direction of its standardised beta. Where it comes from, not what comes next. An asset is never",
         "explained by itself (SPY without stocks, USO without oil, etc.).", "",
         "| Asset | Period | R² | Main driver | " + " | ".join(drivers) + " |", "|---|---|---|---|" + "---|" * len(drivers)]
    for _, r in E.iterrows():
        sh = {d: r.get(d) for d in drivers if pd.notna(r.get(d))}
        main = max(sh, key=sh.get) if sh else ""
        cells = []
        for d in drivers:
            v = r.get(d)
            cells.append("—" if pd.isna(v) else f"{'+' if r[f'b:{d}'] > 0 else '−'}{v:.0%}")
        L.append(f"| {r.asset} | {r.period} | {r.r2:.0%} | {main} | " + " | ".join(cells) + " |")
    L += ["", "Not investment advice."]
    open(path, "w", encoding="utf-8").write("\n".join(L))


# ---------------------------------------------------------------- 2. H30: fade the unexplained move
def _rolling_betas(R, F, win=252):
    """Betas of each column of R on F from the `win` days up to and including t (used from t+1 on)."""
    Fv = np.column_stack([np.ones(len(F)), F.to_numpy()])
    B = {}
    for a in R.columns:
        y = R[a].to_numpy()
        out = np.full((len(R), Fv.shape[1]), np.nan)
        for i in range(win, len(R)):
            ys, Xs = y[i - win + 1:i + 1], Fv[i - win + 1:i + 1]
            ok = ~np.isnan(ys) & ~np.isnan(Xs).any(1)
            if ok.sum() > win * 0.8:
                out[i], *_ = np.linalg.lstsq(Xs[ok], ys[ok], rcond=None)
        B[a] = out
    return B


def h30(weekly=False):
    p = _closes()
    cols = [c for c in UNIV if c in p] + list(FACT)
    P = p[cols].dropna(subset=list(FACT))
    P = P[P.index >= pd.Timestamp("2007-04-15", tz="UTC")]
    R = P.pct_change().iloc[1:]
    F = R[list(FACT)]
    A = R[[c for c in UNIV if c in R]]
    B = _rolling_betas(A, F)
    Fv = np.column_stack([np.ones(len(F)), F.to_numpy()])
    E = pd.DataFrame({a: A[a].to_numpy() - np.einsum("ij,ij->i", np.vstack([np.full((1, Fv.shape[1]), np.nan), B[a][:-1]]), Fv)
                      for a in A.columns}, index=A.index)            # residual with betas known the day before
    hedge_size = pd.DataFrame({a: np.abs(np.vstack([np.full((1, Fv.shape[1]), np.nan), B[a][:-1]])[:, 1:]).sum(1)
                               for a in A.columns}, index=A.index)
    sd = E.rolling(60, min_periods=40).std()
    cost = bt.COSTS_BPS["spot_etf"] / 1e4
    results, sigs = {}, {}

    def run(S, z):
        W = (-np.sign(S) * (S.abs() >= z)).fillna(0.0)
        if weekly:                                                  # H31: set every 5th day, held 5 days
            keep = np.arange(len(W)) % 5 == 0
            W = W.where(pd.Series(keep, index=W.index), np.nan).ffill().fillna(0.0)
        n = W.abs().sum(1).replace(0, np.nan)
        W = W.div(n, axis=0).fillna(0.0)
        held = W.shift(1).fillna(0.0)
        gross = (held * E).sum(1)
        turn = (held.diff().abs().fillna(held.abs()) * (1 + hedge_size.fillna(0))).sum(1)
        pnl = (gross - turn * cost).iloc[300:]
        return bt.Result(pnl, gross.loc[pnl.index], (turn * cost).loc[pnl.index], pnl * 0,
                         held.abs().sum(1).loc[pnl.index], 252, W.abs().sum(1))

    for L in ((10,) if weekly else (5, 10)):
        S = E.rolling(L).sum() / (sd * np.sqrt(L))
        for z in ((1.5, 2.0) if weekly else (1.0, 1.5)):
            k = f"L{L}_z{z}"
            sigs[k] = (S, z)
            results[k] = run(S, z)

    def placebo(name):
        S, z = sigs[name]
        rows = pd.Series(np.arange(len(S)), index=S.index)
        return (lambda sh: stats.sharpe(run(pd.DataFrame(S.to_numpy()[sh.to_numpy().astype(int)], index=S.index, columns=S.columns), z).pnl)), rows

    g = {k: v.gross.mean() * 252 for k, v in results.items()}
    c = {k: v.cost.mean() * 252 for k, v in results.items()}
    notes = ("Gross vs cost per year by config: " + "; ".join(f"{k}: gross {g[k]:.1%}, cost {c[k]:.1%}" for k in results) +
             f". Universe {A.shape[1]} ETFs, factors {', '.join(FACT)}, betas 252 days, residual vol 60 days.")
    hid = "H31_factor_residual_weekly" if weekly else "H30_factor_residual_reversal"
    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=5 if weekly else 1, holdout_days=365, notes=notes)
