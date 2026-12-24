"""H39: the volatility traffic light (edge board 21-22, spec frozen in docs/edge-board/22-family-semaforo.md).
Per-asset OLS of SVXY / GLD / VIXM excess returns on VIX state variables and controls, Newey-West and moving-block
bootstrap inference, discovery 2011-2018 vs confirmation 2019+, out-of-sample R2, bias checks, and the monthly light
gated as a strategy. Not investment advice."""
import json

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats

ASSETS = ("SVXY", "GLD", "VIXM")
STATE = ("TS", "VRP", "LV")
CTRL = ("TR", "RY", "EV")
SIGNS = {"SVXY": {"TS": 1, "VRP": 1, "TR": 1}, "VIXM": {"TS": -1, "VRP": -1, "TR": -1}, "GLD": {"TS": 0, "VRP": 0, "TR": 0}}
CUT = pd.Timestamp("2019-01-01", tz="UTC")
LEV = pd.Timestamp("2018-02-27", tz="UTC")


def _h(name):
    return pd.read_parquet(paths.HIST / f"{name}.parquet")


def frame():
    v, e, d, f, al = _h("yahoo_vol"), _h("yahoo_vix_etp"), _h("yahoo_daily"), _h("fred_daily"), _h("alfred_releases")
    px = lambda df, s, c="ac": bt.bars_from(df[df.sym == s], price=c)
    sv = px(v, "SVXY")
    idx = sv.index
    P = pd.DataFrame({"SVXY": sv, "GLD": px(d, "GLD").reindex(idx), "VIXM": px(e, "VIXM").reindex(idx),
                      "SPY": px(v, "SPY").reindex(idx), "VIX": px(v, "^VIX", "c").reindex(idx),
                      "VIX3M": px(v, "^VIX3M", "c").reindex(idx)}).ffill()
    fr = lambda s: f[f.sid == s].set_index("tk").v.sort_index()
    asof = lambda s: s.reindex(s.index.union(idx)).ffill().reindex(idx)
    rf = asof(fr("DTB3")).shift(1) / 100 / 252                      # known before the day's return
    dfii = asof(fr("DFII10")).shift(1)                               # one more day of lag (spec)
    r = np.log(P[list(ASSETS)]).diff()
    r.loc[r.index < LEV, "SVXY"] = np.log1p(0.5 * np.expm1(r.loc[r.index < LEV, "SVXY"]))
    er = r.sub(rf.fillna(0.0), axis=0)
    spy = np.log(P.SPY).diff()
    X = pd.DataFrame(index=idx)
    X["TS"] = np.log(P.VIX3M / P.VIX)
    X["VRP"] = P.VIX - spy.rolling(21).std() * np.sqrt(252) * 100
    X["LV"] = np.log(P.VIX)
    X["TR"] = np.log(P.SPY).diff(63)
    X["RY"] = dfii.diff(21)
    rel = pd.DatetimeIndex(al[al.sid.isin(["CPILFESL", "PAYEMS"])].tk.dt.normalize().unique())
    is_rel = pd.Series(idx.normalize().isin(rel), index=idx).astype(float)
    raw = X.copy()
    Z = (X - X.expanding(252).mean()) / X.expanding(252).std()      # expanding z-scores, known at t
    Z["D2018"] = (idx >= LEV).astype(float)
    vol = pd.DataFrame({"SVXY": r.SVXY.rolling(21).std(), "VIXM": r.VIXM.rolling(21).std(), "GLD": r.GLD.rolling(63).std()})
    return P, er, Z, raw, is_rel, vol


def targets(er, is_rel, h, skip=1):
    """Sum of excess log returns over days t+1+skip-1 ... : skip=1 → t+2..t+1+h (the spec), skip=0 → t+1..t+h."""
    Y = sum(er.shift(-(k + skip)) for k in range(1, h + 1)) if skip else sum(er.shift(-k) for k in range(1, h + 1))
    ev = sum(is_rel.shift(-(k + skip)) for k in range(1, h + 1)) if skip else sum(is_rel.shift(-k) for k in range(1, h + 1))
    return Y, (ev > 0).astype(float)


def design(Z, ev, config="A"):
    X = pd.DataFrame({"c": 1.0, "D2018": Z.D2018}, index=Z.index)
    if config == "B":
        ts, lv = Z.TS, Z.LV      # states from raw levels are rebuilt in the caller
        X = X.drop(columns="c")
    for k in (STATE if config != "B" else ()):
        X[k] = Z[k]
    for k in ("TR", "RY"):
        X[k] = Z[k]
    X["EV"] = ev
    if config == "C":
        X["TSneg"] = Z.TS * (Z["_tsraw"] < 0)
    return X


def nw(X, e, L):
    T, k = X.shape
    u = X * e[:, None]
    S = u.T @ u / T
    for l in range(1, L + 1):
        w = 1 - l / (L + 1)
        G = u[l:].T @ u[:-l] / T
        S += w * (G + G.T)
    Q = np.linalg.inv(X.T @ X / T)
    return np.sqrt(np.diag(Q @ S @ Q / T))


def ols(X, y, L):
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    return b, nw(X, e, L), 1 - e.var() / y.var()


def boot_p(X, y, sign, block=20, n=2000, seed=7):
    """Moving-block (pairs) bootstrap: one-sided p = share of draws with the wrong sign; two-sided if sign = 0."""
    rng = np.random.default_rng(seed)
    T = len(y)
    nb = int(np.ceil(T / block))
    B = []
    for _ in range(n):
        s = rng.integers(0, T - block, nb)
        ix = (s[:, None] + np.arange(block)).ravel()[:T]
        B.append(np.linalg.lstsq(X[ix], y[ix], rcond=None)[0])
    B = np.array(B)
    return B


def _fit_table(Xdf, Ydf, L, mask, do_boot=False):
    out = {}
    for a in ASSETS:
        m = mask & Xdf.notna().all(1) & Ydf[a].notna()
        cols = [c for c in Xdf.columns if not (c == "D2018" and Xdf.loc[m, c].nunique() < 2)]
        X, y = Xdf.loc[m, cols].to_numpy(), Ydf[a][m].to_numpy()
        b, se, r2 = ols(X, y, L)
        row = {"n": int(m.sum()), "r2": float(r2)}
        B = boot_p(X, y, 0) if do_boot else None
        for j, c in enumerate(cols):
            row[c] = {"b": float(b[j]), "t": float(b[j] / se[j])}
            if B is not None:
                sg = SIGNS[a].get(c)
                if sg:
                    row[c]["p_boot"] = float((B[:, j] * sg <= 0).mean())
                elif sg == 0:
                    row[c]["p_boot"] = float(2 * min((B[:, j] <= 0).mean(), (B[:, j] >= 0).mean()))
        out[a] = row
    return out


def oos_r2(Xdf, y, refit_every=21, min_rows=500, h=1):
    """Expanding re-estimation every `refit_every` rows on rows whose target is complete; benchmark = expanding mean."""
    m = Xdf.notna().all(1) & y.notna()
    X, Y, ix = Xdf[m].to_numpy(), y[m].to_numpy(), y[m].index
    pred = np.full(len(Y), np.nan); bench = np.full(len(Y), np.nan)
    b = None
    for t in range(len(Y)):
        last = t - h - 1
        if last >= min_rows and (b is None or t % refit_every == 0):
            b = np.linalg.lstsq(X[:last + 1], Y[:last + 1], rcond=None)[0]
        if b is not None:
            pred[t] = X[t] @ b
            bench[t] = Y[:max(last, 1) + 1].mean()
    return pd.DataFrame({"y": Y, "p": pred, "m": bench}, index=ix).dropna()


def _r2(d):
    if len(d) < 50:
        return np.nan, np.nan
    r2 = 1 - ((d.y - d.p) ** 2).sum() / ((d.y - d.m) ** 2).sum()
    f = (d.y - d.m) ** 2 - ((d.y - d.p) ** 2 - (d.m - d.p) ** 2)          # Clark-West
    t = f.mean() / (f.std() / np.sqrt(len(f)))
    return float(r2), float(t)


def model_report():
    P, er, Z, raw, is_rel, vol = frame()
    Z["_tsraw"] = raw.TS
    res = {"spec": "docs/edge-board/22-family-semaforo.md"}
    disc = Z.index < CUT
    tables = {}
    for h, L in ((1, 7), (5, 10)):
        Y, ev = targets(er, is_rel, h)
        XA = design(Z, ev, "A")
        tables[f"A_h{h}_disc"] = _fit_table(XA, Y, L, disc, do_boot=True)
        tables[f"A_h{h}_conf"] = _fit_table(XA, Y, L, ~disc)
        # controls off (omitted-variable check): state only
        Xs = XA[["c", "D2018", "TS", "VRP", "LV"]]
        tables[f"Aonly_h{h}_disc"] = _fit_table(Xs, Y, L, disc)
        # vol-scaled kill test
        Ys = Y / (vol * np.sqrt(h))
        tables[f"Ascaled_h{h}_disc"] = _fit_table(XA, Ys, L, disc)
        tables[f"Ascaled_h{h}_conf"] = _fit_table(XA, Ys, L, ~disc)
        # drop Feb 2018 and Mar 2020 windows
        drop = ~(((Z.index >= "2018-01-29") & (Z.index <= "2018-02-09")) | ((Z.index >= "2020-02-20") & (Z.index <= "2020-03-31")))
        tables[f"Adrop_h{h}_all"] = _fit_table(XA, Y, L, pd.Series(drop, index=Z.index))
        # lag-0 diagnostic (not tradable)
        Y0, ev0 = targets(er, is_rel, h, skip=0)
        tables[f"Alag0_h{h}_disc"] = _fit_table(design(Z, ev0, "A"), Y0, L, disc)
        # config C (kink)
        tables[f"C_h{h}_disc"] = _fit_table(design(Z, ev, "C"), Y, L, disc)
        # config B: state means
        R = (raw.TS < 0).astype(float)
        p80 = raw.LV.expanding(252).quantile(0.8)
        G = ((raw.TS >= 0) & (raw.LV < p80)).astype(float)
        XB = pd.DataFrame({"G": G, "A": 1 - G - R, "R": R, "D2018": Z.D2018, "TR": Z.TR, "RY": Z.RY, "EV": ev}, index=Z.index)
        tables[f"B_h{h}_disc"] = _fit_table(XB, Y, L, disc)
        tables[f"B_h{h}_conf"] = _fit_table(XB, Y, L, ~disc)
        # out-of-sample R2 (expanding), split by period
        for a in ASSETS:
            d = oos_r2(XA, Y[a], h=h)
            res[f"oos_{a}_h{h}"] = {"disc_pseudo": _r2(d[d.index < CUT]), "conf": _r2(d[d.index >= CUT])}
            # frozen end-2018 coefficients on confirmation
            m = disc & XA.notna().all(1) & Y[a].notna()
            b = np.linalg.lstsq(XA[m].to_numpy(), Y[a][m].to_numpy(), rcond=None)[0]
            mc = (~disc) & XA.notna().all(1) & Y[a].notna()
            dd = pd.DataFrame({"y": Y[a][mc], "p": XA[mc].to_numpy() @ b, "m": Y[a][m].mean()})
            res[f"oos_{a}_h{h}"]["conf_frozen"] = _r2(dd)
    res["tables"] = tables
    # Holm over 18 one-sided tests: 3 assets x 2 horizons x (TS, VRP, TR)
    ps = []
    for h in (1, 5):
        for a in ASSETS:
            for c in ("TS", "VRP", "TR"):
                ps.append((f"{a}_h{h}_{c}", tables[f"A_h{h}_disc"][a][c].get("p_boot", np.nan)))
    ps_sorted = sorted(ps, key=lambda x: x[1])
    holm, m = {}, len(ps_sorted)
    run = 0.0
    for i, (k, p) in enumerate(ps_sorted):
        run = max(run, min(1.0, (m - i) * p))
        holm[k] = run
    res["holm"] = holm
    return res


def _fmt(res):
    t = res["tables"]
    lines = ["# H39 volatility traffic light · the linear model (spec: docs/edge-board/22-family-semaforo.md)", "",
             "Coefficients on expanding z-scores (one sd of the regressor), dependent = summed excess log returns from close t+1 "
             "over h days. t = Newey-West. p = moving-block bootstrap (2,000 draws, block 20), one-sided in the expected sign "
             "(two-sided for gold). Not investment advice.", ""]
    for key in ("A_h1_disc", "A_h1_conf", "A_h5_disc", "A_h5_conf", "Aonly_h5_disc", "Ascaled_h5_disc", "Ascaled_h5_conf",
                "Adrop_h5_all", "Alag0_h1_disc", "C_h5_disc", "B_h5_disc", "B_h5_conf"):
        lines += [f"## {key}", "", "| asset | n | R² | " + " | ".join(k for k in t[key]["SVXY"] if k not in ("n", "r2")) + " |",
                  "|---" * (3 + len([k for k in t[key]['SVXY'] if k not in ('n', 'r2')])) + "|"]
        for a in ASSETS:
            row = t[key][a]
            cells = []
            for k, v in row.items():
                if k in ("n", "r2"):
                    continue
                s = f"{v['b'] * 1e4:+.1f}bp (t {v['t']:+.1f}"
                s += f", p {v['p_boot']:.3f})" if "p_boot" in v else ")"
                cells.append(s)
            lines.append(f"| {a} | {row['n']} | {row['r2']:.3%} | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## Out-of-sample R² (expanding refit monthly; benchmark expanding mean) and Clark-West t", "",
              "| asset · h | pseudo-OOS 2013-2018 | confirmation 2019+ | confirmation, frozen end-2018 |", "|---|---|---|---|"]
    for k, v in res.items():
        if k.startswith("oos_"):
            f = lambda x: f"{x[0]:+.2%} (CW t {x[1]:+.1f})" if x[0] == x[0] else "—"
            lines.append(f"| {k[4:]} | {f(v['disc_pseudo'])} | {f(v['conf'])} | {f(v['conf_frozen'])} |")
    lines += ["", "## Holm-adjusted p (18 one-sided tests, discovery)", ""]
    lines += [f"- {k}: {v:.3f}" for k, v in sorted(res["holm"].items(), key=lambda x: x[1])]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- the light, gated
def h39_vol_light():
    P, er, Z, raw, is_rel, vol = frame()
    Z["_tsraw"] = raw.TS
    h = 5
    Y, ev = targets(er, is_rel, h)
    idx = Z.index
    rets = np.log(P[list(ASSETS)]).diff()
    month = pd.Series(idx.year * 100 + idx.month, index=idx)
    ends = month.ne(month.shift(-1)).to_numpy()
    cost = 5.0

    def build_X(config):
        if config == "B":
            R = (raw.TS < 0).astype(float)
            p80 = raw.LV.expanding(252).quantile(0.8)
            G = ((raw.TS >= 0) & (raw.LV < p80)).astype(float)
            return pd.DataFrame({"G": G, "A": 1 - G - R, "R": R, "D2018": Z.D2018, "TR": Z.TR, "RY": Z.RY, "EV": ev}, index=idx)
        return design(Z, ev, config)

    def choices(config):
        X = build_X(config)
        ok = X.notna().all(1)
        ch = pd.Series(np.nan, index=idx)
        Xn = X.to_numpy()
        for i in np.where(ends)[0]:
            last = i - h - 1
            if last < 500 or not ok.iloc[i]:
                continue
            best, bv = 0, 0.0
            for j, a in enumerate(ASSETS, start=1):
                m = (ok & Y[a].notna()).to_numpy().copy()
                m[last + 1:] = False
                b = np.linalg.lstsq(Xn[m], Y[a].to_numpy()[m], rcond=None)[0]
                mu = float(Xn[i] @ b)
                sd = float(vol[a].iloc[i] * np.sqrt(h))
                if mu > 2 * cost / 1e4 and sd > 0 and mu / sd > bv:
                    best, bv = j, mu / sd
            ch.iloc[i] = best
        return ch.ffill()

    def run(ch):
        parts = []
        for j, a in enumerate(ASSETS, start=1):
            ann = rets[a].rolling(63).std() * np.sqrt(252)
            w = ((ch == j).astype(float) * (0.10 / ann).clip(upper=1.0)).fillna(0.0)
            parts.append(bt.backtest(w, P[a], cost, delay=2, ppy=252))
        tot = lambda k: sum(getattr(p, k) for p in parts)
        return bt.Result(tot("pnl"), tot("gross"), tot("cost"), tot("carry"), tot("held"), 252, ch)

    from .experiments import _tails
    chs = {c: choices(c) for c in ("A", "B", "C")}
    results = {f"cfg{c}": run(ch) for c, ch in chs.items()}

    def placebo(name):
        return (lambda s: stats.sharpe(run(s.round()).pnl)), chs[name[-1]].fillna(0.0)

    ann = rets.SVXY.rolling(21).std() * np.sqrt(252)
    w33 = ((0.10 / ann).clip(upper=1.0)).where(~(P.VIX >= P.VIX3M), 0.0).fillna(0.0)
    h33 = bt.backtest(w33, P.SVXY, cost, delay=2, ppy=252)
    share = {c: {a: float((ch == j).mean()) for j, a in enumerate(("cash",) + ASSETS)} for c, ch in chs.items()}
    oos = lambda r: stats.sharpe(r.pnl[r.pnl.index >= CUT])
    lines = [f"- {k}: {_tails(r)}; Sharpe 2019+ {oos(r):.2f}" for k, r in results.items()]
    lines.append(f"- H33 rule at 10 % vol target (same 1-day skip): {_tails(h33)}; Sharpe 2019+ {oos(h33):.2f}")
    notes = ("Model tables: research/findings/_semaforo_model.md. Share of days by light (cash / SVXY / GLD / VIXM): "
             f"{ {c: {k: round(v, 2) for k, v in s.items()} for c, s in share.items()} }.\n\nRaw results, full sample:\n\n" + "\n".join(lines))
    return gate.evaluate("H39_vol_light", results, ppy=252, placebo_fn=placebo, horizon=h, holdout_days=365, notes=notes)


def run_all():
    res = model_report()
    (paths.FINDINGS / "_semaforo_model.md").write_text(_fmt(res))
    (paths.FINDINGS / "_semaforo_model.json").write_text(json.dumps(res, indent=1, default=float))
    return res
