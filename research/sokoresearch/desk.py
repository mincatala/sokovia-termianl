"""The quant desk: four open-source libraries wired into the lab (Pau, 1 Jan 2027, from the Puko Charts post
«15 repos for a quant research desk»). Each one fills a step of the workflow in docs/RESEARCH.md §0 that the lab
did by hand or not at all; the gate (gate.py) stays the only judge of an edge.

  python -m sokoresearch desk factor   Alphalens Reloaded: IC decay, quantile spreads and turnover of
                                       cross-sectional factors over the 25 sector and country ETFs (step 1)
  python -m sokoresearch desk vol      ARCH: GARCH, GJR and EGARCH with Student-t against HAR and HAR + VIX,
                                       SPY 5- and 22-day variance, expanding window, QLIKE + Diebold-Mariano
  python -m sokoresearch desk alloc    PyPortfolioOpt (min variance, Ledoit-Wolf) + Riskfolio-Lib (HRP,
                                       risk parity and min CVaR, monthly walk-forward on 14 ETFs, net of costs
  python -m sokoresearch desk tear <HID | returns.csv>   QuantStats HTML report of a strategy's daily returns
                                       (gate runs save their out-of-sample series as findings/<HID>_oos.csv)

Needs `pip install -r research/requirements-desk.txt` and the Yahoo backfills `yahoo_daily` and `yahoo_vol`.
Reports go to research/findings/_desk_*.md (and findings/tear/*.html, not committed). Not investment advice.
"""
import datetime as dt
import json
import warnings

import numpy as np
import pandas as pd
from scipy import stats as st

from . import paths, stats

warnings.filterwarnings("ignore")
XS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "EWA", "EWC", "EWG", "EWH", "EWU", "EWS", "EWW",
      "EWZ", "EWT", "EWY", "EWP", "EWI", "EWQ", "EWL", "EWN", "EWD")
ALLOC = ("SPY", "IWM", "EFA", "EEM", "TLT", "IEF", "SHY", "LQD", "HYG", "TIP", "GLD", "VNQ", "DBC", "UUP")


def _closes(name="yahoo_daily"):
    d = pd.read_parquet(paths.HIST / f"{name}.parquet")
    d["day"] = pd.to_datetime(d.ts).dt.tz_convert(None).dt.normalize()
    return d.pivot_table(index="day", columns="sym", values="ac").sort_index()


def _trial(name, n, note):
    """Each desk run is a look at the data: booked in the trial registry like explore's scan."""
    with open(paths.TRIALS, "a", encoding="utf-8") as f:
        f.write(json.dumps({"hid": name, "run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                            "n": n, "note": note}) + "\n")


def _md(path, lines):
    path.write_text("\n".join(lines + ["", "Not investment advice."]) + "\n", encoding="utf-8")
    print(path)


# ─── 1 · factors (Alphalens) ────────────────────────────────────────────────────────────────────────────────
def factor():
    import alphalens as al
    px = _closes()[list(XS)].dropna(how="all")
    px = px[px.index >= "2000-01-01"]
    r = np.log(px).diff()
    # Each factor uses closes up to t only; Alphalens measures returns from t's close forward.
    F = {"mom_12_1": np.log(px.shift(21) / px.shift(252)),
         "low_vol_63": -r.rolling(63).std(),
         "reversal_5": -np.log(px / px.shift(5)),
         "trend_vol_adj": np.log(px / px.shift(126)) / (r.rolling(126).std() * np.sqrt(126))}
    weekly = px.index[px.index.to_series().dt.weekday == 4]  # Friday closes: rebalance weekly, not daily noise
    prices = px.loc[px.index >= "2001-06-01"]
    out = ["# Desk · cross-sectional factors on 25 sector and country ETFs (Alphalens Reloaded)", "",
           f"Run {dt.date.today()} · Yahoo adjusted closes · factor measured at Friday's close, forward returns from that "
           "close (1, 5, 21 sessions) · 5 quantiles · discovery 2001-2014, confirmation 2015 on.", "",
           "| Factor | Horizon | IC mean disc. | IC t disc. | IC mean conf. | IC t conf. | Q5−Q1 bp/period conf. | Turnover Q5 per week |",
           "|---|---|---|---|---|---|---|---|"]
    n = 0
    for name, f in F.items():
        fac = f.loc[f.index.isin(weekly) & (f.index >= "2001-06-01")].stack().dropna()
        fac.index.names = ["date", "asset"]
        data = al.utils.get_clean_factor_and_forward_returns(fac, prices, quantiles=5, periods=(1, 5, 21),
                                                             max_loss=0.5)
        ic = al.performance.factor_information_coefficient(data)
        qr, _ = al.performance.mean_return_by_quantile(data, by_date=True)
        to = al.performance.quantile_turnover(data["factor_quantile"], 5, period=1).mean()
        for p in ic.columns:
            h = int(str(p).rstrip("D"))
            row = []
            for lo, hi in (("2001", "2014"), ("2015", "2100")):
                x = ic[p].loc[lo:hi].dropna()
                # overlapping periods: Newey-West t with lags = horizon
                row += [x.mean(), stats.newey_west_t(x.to_numpy(), lags=max(1, h // 5))]
            spread = (qr[p].xs(5, level="factor_quantile") - qr[p].xs(1, level="factor_quantile")).loc["2015":]
            out.append(f"| {name} | {h}d | {row[0]:.3f} | {row[1]:.2f} | {row[2]:.3f} | {row[3]:.2f} | "
                       f"{spread.mean() * 1e4:.1f} | {to:.2f} |")
            n += 1
    out += ["", "Read: a factor is a lead only if IC has the same sign and |t| ≥ 2 in both samples, and the Q5−Q1 spread "
            "covers turnover × ~2 bp per side. Then it becomes a hypothesis in research/hypotheses and goes through the "
            "gate (H8 already rejected momentum/low-vol on these ETFs as a strategy)."]
    _trial("_desk_factor", n, "Alphalens, 4 factors x 3 horizons, 25 ETFs")
    _md(paths.FINDINGS / "_desk_factor.md", out)


# ─── 2 · volatility (ARCH) ──────────────────────────────────────────────────────────────────────────────────
def _qlike(rv, f):
    return rv / f - np.log(rv / f) - 1


def _dm(d, lag):
    d = pd.Series(d).dropna().to_numpy()
    t = stats.newey_west_t(d, lags=lag)
    return t, 2 * (1 - st.norm.cdf(abs(t)))


def vol(first="2005-01-03", refit=21):
    from arch import arch_model
    px = _closes("yahoo_vol")
    spy, vix = px["SPY"].dropna(), px["^VIX"].reindex(px["SPY"].dropna().index).ffill()
    r = 100 * np.log(spy).diff().dropna()
    days = r.index
    r2 = (r ** 2).clip(lower=1e-4)
    res = {}
    for H in (5, 22):
        rv = sum(r2.shift(-k) for k in range(1, H + 1))  # realised variance of the next H sessions (daily r², %²)
        X = pd.DataFrame({"d": np.log(r2), "w": np.log(r2.rolling(5).mean()), "m": np.log(r2.rolling(22).mean()),
                          "v": np.log((vix / np.sqrt(252)) ** 2)}, index=days)
        y = np.log(rv / H)
        test = days[(days >= first) & rv.notna().to_numpy()][::5]  # every 5th session: fewer overlaps, faster
        F = pd.DataFrame(index=test, columns=["HAR", "HAR+VIX", "GARCH-t", "GJR-t", "EGARCH-t"], dtype=float)
        fits = {}
        for i, t in enumerate(test):
            pos = days.get_loc(t)
            if i % max(1, refit // 5) == 0:  # re-estimate on data known at t: targets must end by t
                tr = days[22:max(23, pos - H + 1)]
                for k, cols in (("HAR", ["d", "w", "m"]), ("HAR+VIX", ["d", "w", "m", "v"])):
                    A = np.column_stack([np.ones(len(tr)), X.loc[tr, cols]])
                    b, *_ = np.linalg.lstsq(A, y.loc[tr], rcond=None)
                    e = y.loc[tr] - A @ b
                    fits[k] = (b, cols, np.mean(np.exp(e)))  # smearing: E[rv] = exp(fit) × mean(exp(resid))
                for k, spec in (("GARCH-t", dict(p=1, q=1)), ("GJR-t", dict(p=1, o=1, q=1)),
                                ("EGARCH-t", dict(p=1, o=1, q=1, vol="EGARCH"))):
                    am = arch_model(r.iloc[:pos + 1], mean="Constant", dist="t", **({"vol": "GARCH"} | spec))
                    fits[k] = am.fit(disp="off", options={"maxiter": 300}).params
            for k in ("HAR", "HAR+VIX"):
                b, cols, sm = fits[k]
                F.at[t, k] = H * np.exp(b[0] + X.loc[t, cols].to_numpy() @ b[1:]) * sm
            for k, spec in (("GARCH-t", dict(p=1, q=1)), ("GJR-t", dict(p=1, o=1, q=1)),
                            ("EGARCH-t", dict(p=1, o=1, q=1, vol="EGARCH"))):
                am = arch_model(r.iloc[:pos + 1], mean="Constant", dist="t", **({"vol": "GARCH"} | spec))
                fc = am.fix(fits[k]).forecast(horizon=H, reindex=False,
                                              method="simulation" if k == "EGARCH-t" and H > 1 else "analytic",
                                              simulations=200)
                F.at[t, k] = fc.variance.values[-1].sum()
        L = F.apply(lambda c: _qlike(rv.loc[test], c))
        res[H] = (F, L, rv.loc[test])
    out = ["# Desk · SPY variance forecasts: GARCH family (arch) vs HAR", "",
           f"Run {dt.date.today()} · SPY adjusted closes (Yahoo), daily squared returns · test {first} on, models "
           f"scored every 5th session, re-estimated every ~{refit} sessions on data known at the forecast date · loss QLIKE (lower is better) · "
           "Diebold-Mariano against HAR with Newey-West lags = horizon / 5.", ""]
    for H, (F, L, rv) in res.items():
        out += [f"## {H} sessions ahead", "", "| Model | QLIKE mean | vs HAR | DM t | p | QLIKE 2020+ | MZ R² (log) |",
                "|---|---|---|---|---|---|---|"]
        for k in L.columns:
            t, p = _dm(L[k] - L["HAR"], max(1, H // 5)) if k != "HAR" else (np.nan, np.nan)
            mz = np.corrcoef(np.log(F[k]), np.log(rv))[0, 1] ** 2
            out.append(f"| {k} | {L[k].mean():.4f} | {L[k].mean() / L['HAR'].mean() - 1:+.1%} | {t:.2f} | {p:.3f} | "
                       f"{L[k].loc['2020':].mean():.4f} | {mz:.3f} |")
        out.append("")
    best = {H: L.mean().idxmin() for H, (F, L, rv) in res.items()}
    out += [f"Best by QLIKE: 5d {best[5]}, 22d {best[22]}. This is a forecast test (F1 family, edge board 19), not a "
            "trading rule; the terminal's vol models change only if the winner beats HAR + VIX with DM p < 0.05."]
    _trial("_desk_vol", 8, "arch GARCH/GJR/EGARCH-t vs HAR, HAR+VIX; SPY 5d/22d")
    _md(paths.FINDINGS / "_desk_vol.md", out)


# ─── 3 · allocation (PyPortfolioOpt, Riskfolio-Lib) ─────────────────────────────────────────────────────────
def _weights(method, R):
    """R: daily simple returns known at the rebalance close (lookback window)."""
    n = R.shape[1]
    if method == "1/N":
        return np.full(n, 1 / n)
    if method == "inverse vol":
        w = 1 / R.std().to_numpy()
        return w / w.sum()
    if method == "min variance (LW)":
        from pypfopt import EfficientFrontier, risk_models
        S = risk_models.CovarianceShrinkage(R, returns_data=True).ledoit_wolf()
        ef = EfficientFrontier(None, S, weight_bounds=(0, 0.35))
        ef.min_volatility()
        return np.array([ef.clean_weights()[c] for c in R.columns])
    import riskfolio as rp
    if method == "HRP":  # Riskfolio's HCPortfolio (PyPortfolioOpt 1.6's HRPOpt breaks on SciPy >= 1.15)
        w = rp.HCPortfolio(returns=R).optimization(model="HRP", codependence="pearson", rm="MV", rf=0,
                                                   linkage="single", leaf_order=True)
        return w.reindex(R.columns)["weights"].fillna(0).to_numpy()
    port = rp.Portfolio(returns=R)
    port.assets_stats(method_mu="hist", method_cov="ledoit")
    if method == "risk parity (Riskfolio)":
        w = port.rp_optimization(model="Classic", rm="MV", rf=0, b=None, hist=True)
    else:  # min CVaR 95 %
        port.upperlng = 0.35
        w = port.optimization(model="Classic", rm="CVaR", obj="MinRisk", rf=0, l=0, hist=True)
    if w is None:
        return np.full(n, 1 / n)
    return w.reindex(R.columns)["weights"].fillna(0).to_numpy()


METHODS = ("1/N", "inverse vol", "min variance (LW)", "HRP", "risk parity (Riskfolio)", "min CVaR (Riskfolio)")


def alloc(look=252, cost_bps=2.0, start="2008-05-01"):
    px = _closes()[list(ALLOC)]
    px = px.loc[px.dropna().index[0]:].ffill()
    ret = px.pct_change().iloc[1:]
    days = ret.index[ret.index >= start]
    reb = days[days.to_series().dt.month.diff().fillna(1).ne(0).to_numpy()]  # first session of each month
    reb_set = set(reb)
    pnl = {m: pd.Series(0.0, index=days) for m in METHODS}
    W = {m: [] for m in METHODS}
    for m in METHODS:
        w = np.zeros(len(ALLOC))
        for t in days:
            wdrift = w * (1 + ret.loc[t].to_numpy())
            gross = float(w @ ret.loc[t].to_numpy())  # weights set at the previous close earn today's return
            w = wdrift / wdrift.sum() if wdrift.sum() > 0 else wdrift
            cost = 0.0
            if t in reb_set:  # decided on closes up to t, trades at t's close, earns from t+1
                R = ret.loc[:t].iloc[-look:].dropna(axis=1, how="any")
                new = pd.Series(_weights(m, R), index=R.columns).reindex(list(ALLOC)).fillna(0).to_numpy()
                cost = np.abs(new - w).sum() * cost_bps / 1e4
                w = new
                W[m].append(pd.Series(new, index=ALLOC, name=t))
            pnl[m].loc[t] = gross - cost
    P = pd.DataFrame(pnl)
    paths.FINDINGS.mkdir(parents=True, exist_ok=True)
    P.to_csv(paths.FINDINGS / "_desk_alloc_returns.csv")
    met = {}
    for m in METHODS:
        x = P[m]
        eq = (1 + x).cumprod()
        met[m] = {"ret": (eq.iloc[-1] ** (252 / len(x)) - 1), "vol": x.std() * np.sqrt(252),
                  "sr": stats.sharpe_ann(x, 252), "dd": (eq / eq.cummax() - 1).min(),
                  "turn": pd.DataFrame(W[m]).diff().abs().sum(axis=1).mean(),
                  "y2022": (1 + x.loc["2022"]).prod() - 1, "y2020m3": (1 + x.loc["2020-02-20":"2020-03-23"]).prod() - 1}
    dsr = {m: stats.deflated_sharpe(P[m] - P["1/N"], n_trials=len(METHODS) - 1)["dsr"] for m in METHODS[1:]}
    bp = {m: stats.stationary_bootstrap_p((P[m] - P["1/N"]).to_numpy(), mean_block=20, n=1000) for m in METHODS[1:]}
    out = ["# Desk · portfolio construction, 14 ETFs (PyPortfolioOpt + Riskfolio-Lib)", "",
           f"Run {dt.date.today()} · {', '.join(ALLOC)} · Yahoo adjusted closes · {start[:4]} on · monthly rebalance "
           f"on the first session's close with {look} sessions of history, weights drift in between, {cost_bps:g} bp "
           "per unit traded · long only, 35 % cap for min variance and CVaR. Daily returns in "
           "findings/_desk_alloc_returns.csv (`desk tear` any column).", "",
           "| Method | Return/yr | Vol | Sharpe | Max DD | Target-weight change/month | 2022 | Covid (20 Feb-23 Mar 2020) | vs 1/N: DSR | boot p |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for m in METHODS:
        s = met[m]
        out.append(f"| {m} | {s['ret']:.1%} | {s['vol']:.1%} | {s['sr']:.2f} | {s['dd']:.1%} | {s['turn']:.0%} | "
                   f"{s['y2022']:.1%} | {s['y2020m3']:.1%} | {dsr.get(m, float('nan')):.2f} | {bp.get(m, float('nan')):.3f} |")
    out += ["", "Read: these are risk tools, not edge. A method «beats» 1/N only if the Sharpe of its daily excess over "
            "1/N clears the DSR bar (0.70, over the 5 alternatives) and the bootstrap p < 0.05. Lower vol with the "
            "same Sharpe is what risk-based weights are expected to give. The terminal's Brain › RISK keeps the "
            "user's own portfolio; nothing here changes it."]
    _trial("_desk_alloc", len(METHODS) - 1, "6 allocation methods vs 1/N, 14 ETFs monthly")
    _md(paths.FINDINGS / "_desk_alloc.md", out)


# ─── 4 · tear sheets (QuantStats) ───────────────────────────────────────────────────────────────────────────
def tear(arg, col=None, bench="SPY"):
    import quantstats as qs
    p = paths.FINDINGS / f"{arg}_oos.csv"
    src = p if p.exists() else paths.Path(arg)
    d = pd.read_csv(src, index_col=0, parse_dates=True)
    x = d[col] if col else d.iloc[:, 0]
    x.index = pd.DatetimeIndex(x.index).tz_localize(None)
    x = x.dropna()
    b = None
    try:
        b = _closes()[bench].pct_change().reindex(x.index).fillna(0)
    except Exception:
        pass
    o = paths.FINDINGS / "tear"
    o.mkdir(parents=True, exist_ok=True)
    name = (col or src.stem).replace("/", "-").replace(" ", "_")
    qs.reports.html(x, benchmark=b, output=str(o / f"{name}.html"), title=f"Sokovia desk · {name} · Not investment advice")
    print(o / f"{name}.html")


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "factor": factor()
    elif cmd == "vol": vol()
    elif cmd == "alloc": alloc()
    elif cmd == "tear" and len(argv) > 1: tear(argv[1], argv[2] if len(argv) > 2 else None)
    else:
        print(__doc__); return 2
    return 0
