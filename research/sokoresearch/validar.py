"""Validate any model from «Sokovia Datos › Models › PER VALIDAR»: QuantStats at several volatility targets
plus the overfitting battery of the gate, from a CSV of daily returns.

    python -m sokoresearch validar <returns.csv> --col mixA [--unit bp|pct|dec] [--bench RTY.csv:close]
        [--variants col1,col2,...] [--prior-trials 800] [--out DIR] [--name P42] [--html]

Input: one CSV with a date index and one column per configuration that was tried (the chosen one is --col).
Every other column named in --variants (default: all) is a trial for PBO, DSR and the walk-forward choice.

Volatility targets (annual 5/10/15/20/25 %):
  * fixed size: leverage = target / full-sample vol. Same Sharpe, it only shows the strategy at that size
    (the vol is known only afterwards, so this is not tradable as is);
  * dynamic: leverage_t = target / vol of the last LB days known at t-1 (rolling, causal), capped at CAP.
    This one is tradable, and it changes the Sharpe (timing of exposure).

Overfitting battery (thresholds = gate.TH): DSR over every trial (the file's variants + --prior-trials),
PBO (CSCV over the variants), walk-forward choice of the variant with the best past Sharpe, stationary bootstrap
p, positive thirds, a last-12-months holdout for the choice, and a placebo for the dynamic vol target (the same
leverage path circularly shifted). Nothing here reads anything but the returns it is given."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from . import stats
    from .gate import TH
except ImportError:  # run as a loose file next to stats.py (no package, no gate)
    import stats  # type: ignore
    TH = {"dsr": 0.70, "pbo": 0.30, "boot_p": 0.05, "placebo_p": 0.05, "subperiods_pos": 2, "fdr_q": 0.10}

PPY = 252
TARGETS = (0.05, 0.10, 0.15, 0.20, 0.25)
LB, CAP = 60, 10.0


def load(path, unit="auto"):
    df = pd.read_csv(path, index_col=0, parse_dates=True).sort_index()
    df = df.apply(pd.to_numeric, errors="coerce")
    if unit == "auto":  # daily returns: |median nonzero| above 0.5 → bp, above 0.005 → %
        a = df.abs().replace(0, np.nan).median().median()
        unit = "bp" if a > 0.5 else "pct" if a > 0.005 else "dec"
    return df / {"bp": 1e4, "pct": 100, "dec": 1}[unit], unit


def ann_vol(r):
    return float(r.std(ddof=1) * math.sqrt(PPY))


def lev_dynamic(r, target, lb=LB, cap=CAP):
    """Leverage known at the open of each day: target / annual vol of the previous lb days (expanding for the
    first lb, at least 20), capped. Zero until 20 days of history exist."""
    roll = r.rolling(lb, min_periods=20).std()
    sig = roll.shift(1) * math.sqrt(PPY)
    return (target / sig.replace(0, np.nan)).clip(upper=cap).fillna(0.0)


def scaled(r, target, how="dynamic", lb=LB, cap=CAP):
    if how == "fixed":
        return r * (target / ann_vol(r)), pd.Series(target / ann_vol(r), r.index)
    L = lev_dynamic(r, target, lb, cap)
    return r * L, L


def qs_metrics(r, bench=None, want_bench=False):
    import quantstats as qs
    m = qs.reports.metrics(r, benchmark=bench, mode="full", display=False, periods_per_year=PPY, compounded=True,
                           as_pct=True)
    if isinstance(m, pd.DataFrame):
        m = m[[c for c in m.columns if c != "Benchmark"][0]] if not want_bench else m["Benchmark"]
    # MTD, 3M … 10Y are measured back from today's date, not from the end of the data: dropped
    return m.drop([k for k in m.index if k.split(" (")[0] in DROP], errors="ignore")


DROP = {"MTD", "3M", "6M", "YTD", "1Y", "3Y", "5Y", "10Y"}


def vol_table(r, bench=None, targets=TARGETS, how="dynamic"):
    cols, levs = {}, {}
    if bench is not None and how == "dynamic":
        cols["Benchmark"] = qs_metrics(r, bench, want_bench=True)
    cols["As is"] = qs_metrics(r, bench)
    for t in targets:
        s, L = scaled(r, t, how)
        cols[f"{how} {int(t * 100)}%"] = qs_metrics(s, bench)
        levs[f"{how} {int(t * 100)}%"] = {"avg lev": float(L[L > 0].mean()), "max lev": float(L.max()),
                                          "days at cap": int((L >= CAP - 1e-9).sum()), "realised vol": ann_vol(s)}
    return pd.DataFrame(cols), pd.DataFrame(levs)


def thirds_pos(r):
    return sum(float(p.mean()) > 0 for p in np.array_split(r.dropna().to_numpy(), 3))


def walk_forward(M, start_year=None, min_years=2):
    """Each calendar year, hold the column with the best Sharpe on every earlier day (expanding). Returns the
    OOS series and the choice per year. The first min_years are only for training."""
    years = sorted(set(M.index.year))
    start_year = start_year or years[0] + min_years
    out, pick = [], {}
    for y in [y for y in years if y >= start_year]:
        past = M[M.index.year < y]
        sr = past.mean() / past.std(ddof=1).replace(0, np.nan)
        k = sr.idxmax()
        pick[y] = k
        out.append(M.loc[M.index.year == y, k])
    return pd.concat(out), pick


def sharpe_diff_p(a, b, mean_block=20, n=2000, seed=0):
    """One-sided p that Sharpe(a) > Sharpe(b): stationary bootstrap of both series on the same days, centred on
    the observed difference (Ledoit-Wolf 2008 in spirit)."""
    x, y = np.asarray(a, float), np.asarray(b, float)
    T = len(x)
    def sr(z):
        s = z.std(ddof=1)
        return z.mean() / s if s > 0 else 0.0
    obs = sr(x) - sr(y)
    rng = np.random.default_rng(seed)
    ds = []
    for _ in range(n):
        idx = np.empty(T, int)
        idx[0] = rng.integers(T)
        jumps, starts = rng.random(T) < 1 / mean_block, rng.integers(T, size=T)
        for t in range(1, T):
            idx[t] = starts[t] if jumps[t] else (idx[t - 1] + 1) % T
        ds.append(sr(x[idx]) - sr(y[idx]))
    ds = np.array(ds) - obs
    return float(((ds >= obs).sum() + 1) / (n + 1))


def wf_table(M, baseline, min_years=2):
    """Year by year: what the walk-forward holds (best past Sharpe, expanding) and how it and the baseline did."""
    years = sorted(set(M.index.year))
    rows = {}
    for y in years[min_years:]:
        past, now = M[M.index.year < y], M[M.index.year == y]
        sr = past.mean() / past.std(ddof=1).replace(0, np.nan)
        k = sr.idxmax()
        rows[y] = {"tria": k, "Sharpe passat de la triada": sr[k] * math.sqrt(PPY),
                   "Sharpe any (triada)": stats.sharpe_ann(now[k], PPY), "Sharpe any (base)": stats.sharpe_ann(now[baseline], PPY),
                   "rendiment any % (triada)": now[k].sum() * 100, "rendiment any % (base)": now[baseline].sum() * 100}
    return pd.DataFrame(rows).T


def _paths(T, n, block, rng):
    idx = np.empty((n, T), np.int64)
    idx[:, 0] = rng.integers(T, size=n)
    for t in range(1, T):
        jump = rng.random(n) < 1 / block
        idx[:, t] = np.where(jump, rng.integers(T, size=n), (idx[:, t - 1] + 1) % T)
    return idx


def montecarlo(series, n=5000, block=20, seed=0, horizon=None):
    """Stationary block bootstrap (mean block 20 days, keeps volatility clusters) of each daily series in
    `series` (dict name → returns): percentiles of CAGR, Sharpe, max drawdown and longest time under water over a
    path as long as the sample (or `horizon` days), plus the probability of losing money over it."""
    out = {}
    for name, r in series.items():
        x = np.asarray(pd.Series(r).dropna(), float)
        T = horizon or len(x)
        rng = np.random.default_rng(seed)
        P = x[_paths(len(x), n, block, rng)[:, :T]]
        eq = np.cumprod(1 + P, axis=1)
        dd = eq / np.maximum.accumulate(eq, axis=1) - 1
        under = dd < 0
        longest = np.zeros(n, int)
        run = np.zeros(n, int)
        for t in range(T):
            run = np.where(under[:, t], run + 1, 0)
            longest = np.maximum(longest, run)
        cagr = eq[:, -1] ** (PPY / T) - 1
        sd = P.std(1, ddof=1)
        sh = np.where(sd > 0, P.mean(1) / np.where(sd > 0, sd, 1) * math.sqrt(PPY), 0)
        q = lambda a: np.percentile(a, [5, 50, 95])
        out[name] = {"CAGR % p5": q(cagr)[0] * 100, "CAGR % p50": q(cagr)[1] * 100, "CAGR % p95": q(cagr)[2] * 100,
                     "Sharpe p5": q(sh)[0], "Sharpe p50": q(sh)[1], "Sharpe p95": q(sh)[2],
                     "caiguda màx. % p50": np.percentile(dd.min(1), 50) * 100,
                     "caiguda màx. % p5 (dolent)": np.percentile(dd.min(1), 5) * 100,
                     "caiguda màx. % p1 (molt dolent)": np.percentile(dd.min(1), 1) * 100,
                     "dies sota màxims p50": float(np.percentile(longest, 50)), "dies sota màxims p95": float(np.percentile(longest, 95)),
                     "P(perdre diners) %": float((eq[:, -1] < 1).mean() * 100),
                     "P(Sharpe < 0,5) %": float((sh < .5).mean() * 100)}
    return pd.DataFrame(out)


def _tab(df, first=""):
    import html as H
    h = f"<tr><th>{H.escape(first)}</th>" + "".join(f"<th>{H.escape(str(c))}</th>" for c in df.columns) + "</tr>"
    for i, row in df.iterrows():
        h += f"<tr><td>{H.escape(str(i))}</td>" + "".join(f"<td>{H.escape(_fmt(v))}</td>" for v in row) + "</tr>"
    return f"<table>{h}</table>"


def std_sections(M, col, n_mc=5000, label="variants del fitxer"):
    """Walk-forward year by year and Monte Carlo (whole sample and one year) at every vol target."""
    r = M[col]
    wf = wf_table(M, col)
    S = {"As is": r}
    for t in TARGETS:
        S[f"vol {int(t * 100)}%"] = scaled(r, t)[0].iloc[20:]
    mc, mc1 = montecarlo(S, n_mc), montecarlo(S, n_mc, horizon=PPY)
    wf_txt = ("<div class=n>Cada any, amb només les dades anteriors, tria la configuració amb millor Sharpe (de les "
              f"{M.shape[1]} {label}) i la manté tot l'any. És el que hauries obtingut triant en temps real. "
              f"Sharpe del conjunt: {_fmt(stats.sharpe_ann(walk_forward(M)[0], PPY))} triant cada any, contra "
              f"{_fmt(stats.sharpe_ann(r.loc[walk_forward(M)[0].index], PPY))} de «{col}» els mateixos anys. "
              f"{int((wf['Sharpe any (triada)'] > wf['Sharpe any (base)']).sum())} de {len(wf)} anys la triada supera la base.</div>")
    mc_txt = ("<div class=n>Bootstrap per blocs (mitjana 20 dies, conserva els períodes de volatilitat): "
              f"{n_mc} històries alternatives construïdes amb els mateixos dies barrejats en blocs. Mesura la sort "
              "de l'ordre dels dies, no l'overfitting: suposa que el futur s'assembla a 2020-2026.</div>")
    return [("5 · Walk-forward any per any", wf_txt + _tab(wf, "Any")),
            ("6 · Monte Carlo · 6 anys i 4 mesos (com la mostra)", mc_txt + _tab(mc, "")),
            ("7 · Monte Carlo · 1 any", "<div class=n>El mateix, amb camins de 252 dies: què pot passar en un any qualsevol.</div>"
             + _tab(mc1, ""))]


def battery(M, chosen, prior_trials=0, holdout_days=PPY, placebo=None, baseline=None):
    """M: T×N daily returns, one column per configuration tried (chosen among them). With baseline (a column of
    M: the model as it was), the battery also asks whether the chosen change beats it, out of sample too."""
    r = M[chosen].dropna()
    srs = [stats.sharpe(M[c]) for c in M]
    n = len(srs) + int(prior_trials)
    dsr = stats.deflated_sharpe(r, srs, n)
    dsr_file = stats.deflated_sharpe(r, srs, len(srs))
    pbo = stats.pbo_cscv(M, S=16) if M.shape[1] >= 2 else {"pbo": float("nan")}
    wf, pick = walk_forward(M)
    base_wf = r.loc[wf.index]
    ho = M.iloc[-holdout_days:]
    tr = M.iloc[:-holdout_days]
    best_tr = (tr.mean() / tr.std(ddof=1)).idxmax()
    res = {
        "n_configs_file": len(srs), "n_trials_counted": n,
        "sharpe_ann": stats.sharpe_ann(r, PPY),
        "dsr": dsr["dsr"], "dsr_sr0_ann": dsr["sr0"] * math.sqrt(PPY), "dsr_file_only": dsr_file["dsr"],
        "pbo": pbo.get("pbo"),
        "wf_sharpe_ann": stats.sharpe_ann(wf, PPY), "wf_vs_chosen_same_years": stats.sharpe_ann(base_wf, PPY),
        "wf_picks": {int(k): v for k, v in pick.items()},
        "boot_p": stats.stationary_bootstrap_p(r, 20, 2000),
        "thirds_pos": thirds_pos(r),
        "holdout_from": str(ho.index[0].date()), "holdout_pick": best_tr,
        "holdout_sharpe_ann": stats.sharpe_ann(ho[best_tr], PPY), "holdout_chosen_ann": stats.sharpe_ann(ho[chosen], PPY),
        "nw_t": stats.newey_west_t(r),
    }
    if placebo is not None:
        res["placebo_p"] = placebo
    if baseline is not None and baseline != chosen:
        res["baseline"] = baseline
        res["baseline_sharpe_ann"] = stats.sharpe_ann(M[baseline], PPY)
        res["wf_baseline_same_years"] = stats.sharpe_ann(M[baseline].loc[wf.index], PPY)
        res["holdout_baseline_ann"] = stats.sharpe_ann(ho[baseline], PPY)
        res["diff_p"] = sharpe_diff_p(M[chosen], M[baseline])
    checks = {"DSR ≥ %.2f" % TH["dsr"]: res["dsr"] >= TH["dsr"],
              "PBO ≤ %.2f" % TH["pbo"]: (res["pbo"] == res["pbo"]) and res["pbo"] <= TH["pbo"],
              "bootstrap p ≤ %.2f" % TH["boot_p"]: res["boot_p"] <= TH["boot_p"],
              "walk-forward Sharpe > 0": res["wf_sharpe_ann"] > 0,
              "≥ 2 of 3 thirds positive": res["thirds_pos"] >= TH["subperiods_pos"],
              "holdout pick Sharpe > 0": res["holdout_sharpe_ann"] > 0}
    if placebo is not None:
        checks["placebo p ≤ %.2f" % TH["placebo_p"]] = placebo <= TH["placebo_p"]
    if "diff_p" in res:
        checks["beats the baseline: p ≤ 0.05"] = res["diff_p"] <= 0.05
        checks["walk-forward beats the baseline"] = res["wf_sharpe_ann"] > res["wf_baseline_same_years"]
        checks["holdout pick beats the baseline"] = res["holdout_sharpe_ann"] > res["holdout_baseline_ann"]
    checks = {k: bool(v) for k, v in checks.items()}
    res["checks"] = checks
    res["passed"] = int(sum(checks.values()))
    res["of"] = len(checks)
    return res


def placebo_voltarget(r, target=0.10, n=300, seed=0, lb=LB):
    """Is the dynamic vol target's Sharpe better than the same leverage path shifted in time?"""
    L = lev_dynamic(r, target, lb)
    obs = stats.sharpe(r * L)
    rng = np.random.default_rng(seed)
    T = len(r)
    k = 0
    for _ in range(n):
        s = int(rng.integers(T // 10, T - T // 10))
        k += stats.sharpe(r * np.roll(L.to_numpy(), s)) >= obs
    return (k + 1) / (n + 1)


def bench_from(spec, index):
    """'file.csv:col' of prices → daily returns on the strategy's dates (0 where the benchmark did not trade)."""
    path, _, col = spec.partition(":")
    b = pd.read_csv(path, index_col=0, parse_dates=True).sort_index()
    px = b[col or b.columns[-1]].dropna()
    px = px.reindex(px.index.union(index)).ffill()
    return px.pct_change().reindex(index).fillna(0.0).rename("Benchmark")


def run(path, col, unit="auto", bench=None, variants=None, prior_trials=0, out=None, name=None, html=False):
    M, unit = load(path, unit)
    cols = [c.strip() for c in variants.split(",")] if variants else list(M.columns)
    if col not in cols:
        cols.append(col)
    M = M[cols].fillna(0.0)
    r = M[col]
    name = name or Path(path).stem
    out = Path(out or Path(path).parent / f"{name}_validacio")
    out.mkdir(parents=True, exist_ok=True)
    b = bench_from(bench, r.index) if bench else None
    dyn, dyn_lev = vol_table(r, b, how="dynamic")
    fix, fix_lev = vol_table(r, b, how="fixed")
    met = pd.concat([dyn, fix.drop(columns=["As is"])], axis=1)
    met.to_csv(out / "metriques_quantstats.csv")
    pd.concat([dyn_lev, fix_lev], axis=1).to_csv(out / "palanquejament.csv")
    bat = battery(M, col, prior_trials, placebo=placebo_voltarget(r))
    (out / "overfit.json").write_text(json.dumps(bat, indent=1, default=str))
    lev = pd.concat([dyn_lev, fix_lev], axis=1)
    (out / f"{name}_resum.html").write_text(resum_html(name, met, lev, bat, sections=std_sections(M, col), note=f"{r.index[0].date()} a {r.index[-1].date()} · "
        f"{len(r)} dies · {M.shape[1]} configuracions al fitxer + {prior_trials} proves anteriors comptades"), encoding="utf-8")
    if html:
        import quantstats as qs
        for t in (None,) + TARGETS:
            s = r if t is None else scaled(r, t)[0]
            tag = "tal_qual" if t is None else f"vol{int(t * 100)}"
            qs.reports.html(s, benchmark=b, output=str(out / f"QuantStats_{name}_{tag}.html"),
                            title=f"{name} · {'as is' if t is None else f'vol target {int(t*100)}% (dynamic, {LB}d, cap {CAP:g}x)'}",
                            periods_per_year=PPY)
    return met, bat, out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sokoresearch validar")
    ap.add_argument("path"); ap.add_argument("--col", required=True)
    ap.add_argument("--unit", default="auto"); ap.add_argument("--bench"); ap.add_argument("--variants")
    ap.add_argument("--prior-trials", type=int, default=0); ap.add_argument("--out"); ap.add_argument("--name")
    ap.add_argument("--html", action="store_true")
    a = ap.parse_args(argv)
    met, bat, out = run(a.path, a.col, a.unit, a.bench, a.variants, a.prior_trials, a.out, a.name, a.html)
    print(met.to_string())
    print(json.dumps({k: v for k, v in bat.items() if k != "wf_picks"}, indent=1, default=str))
    print("→", out)
    return 0


KEY = [("CAGR﹪", "Rendiment anual %"), ("Volatility (ann.)", "Volatilitat realitzada %"), ("Sharpe", "Sharpe"),
       ("Sortino", "Sortino"), ("Max Drawdown", "Caiguda màxima %"), ("Longest DD Days", "Dies més llargs sota màxims"),
       ("Calmar", "Calmar"), ("Worst Day", "Pitjor dia %"), ("Worst Month", "Pitjor mes %"), ("Worst Year", "Pitjor any %"),
       ("Best Year", "Millor any %"), ("Daily Value-at-Risk", "VaR diari %"), ("Expected Shortfall (cVaR)", "cVaR diari %"),
       ("Win Month", "Mesos positius %"), ("Profit Factor", "Profit factor"), ("Skew", "Asimetria"), ("Kurtosis", "Curtosi")]

CHK_CA = {"DSR": "Sharpe deflactat (DSR) ≥ 0,70", "PBO": "Probabilitat d'overfitting (PBO) ≤ 0,30",
          "bootstrap": "Bootstrap p ≤ 0,05", "walk-forward Sharpe": "Walk-forward: Sharpe > 0",
          "thirds": "≥ 2 de 3 terços positius", "holdout pick Sharpe": "Últims 12 mesos: Sharpe > 0",
          "placebo": "Placebo (mateix senyal desplaçat) p ≤ 0,05", "beats the baseline: p": "Supera el model actual: p ≤ 0,05",
          "walk-forward beats": "Walk-forward supera el model actual", "holdout pick beats": "Últims 12 mesos supera el model actual"}


def _ca(k):
    for a, b in CHK_CA.items():
        if a in k:
            return b
    return k


def _fmt(v):
    try:
        f = float(v)
        if f == int(f) and abs(f) >= 10:
            return f"{int(f):,}".replace(",", " ")
        return f"{f:,.2f}".replace(",", " ").replace(".", ",")
    except (TypeError, ValueError):
        return str(v)


def resum_html(name, met, lev, bat, sections=(), note=""):
    """One self-contained page in Catalan: key metrics by vol target, the overfitting checks, then every
    QuantStats metric. sections: extra (title, html) blocks, such as the improvement study."""
    import html as H
    cols = [c for c in met.columns if not c.startswith("fixed")]
    def table(df, first="Mètrica"):
        h = "<tr><th>%s</th>" % first + "".join(f"<th>{H.escape(str(c))}</th>" for c in df.columns) + "</tr>"
        for i, row in df.iterrows():
            h += f"<tr><td>{H.escape(str(i))}</td>" + "".join(f"<td>{H.escape(_fmt(v))}</td>" for v in row) + "</tr>"
        return f"<table>{h}</table>"
    key = met.loc[[k for k, _ in KEY if k in met.index], cols].rename(index=dict(KEY), columns=lambda c: c.replace("dynamic ", "vol "))
    lv = lev[[c for c in lev.columns if c.startswith("dynamic")]].rename(columns=lambda c: c.replace("dynamic ", "vol ")).rename(index={"avg lev": "Palanquejament mitjà ×",
         "max lev": "Palanquejament màxim ×", "days at cap": "Dies al límit (10×)", "realised vol": "Vol realitzada"})
    lv = lv.drop(index="Vol realitzada")
    lv.insert(0, "As is", ["1,00", "1,00", "0"])
    for c in [c for c in key.columns if c not in lv.columns]:
        lv.insert(0, c, "")
    lv = lv[key.columns]
    def checks(b, title):
        rows = "".join(f"<tr><td>{H.escape(_ca(k))}</td><td class={'ok' if v else 'ko'}>{'✓' if v else '✗'}</td></tr>"
                       for k, v in b["checks"].items())
        return f"<h3>{H.escape(title)} · {b['passed']} de {b['of']}</h3><table>{rows}</table>"
    css = ("body{font:14px/1.45 'Segoe UI',system-ui,sans-serif;margin:28px auto;max-width:1180px;color:#16202b;padding:0 16px}"
           "h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px;color:#00695c}h3{font-size:14px;margin:16px 0 6px}"
           "table{border-collapse:collapse;font-variant-numeric:tabular-nums;margin:4px 0 10px}"
           "td,th{border-bottom:1px solid #e3e7ec;padding:4px 10px;text-align:right;white-space:nowrap}"
           "td:first-child,th:first-child{text-align:left}th{background:#f3f6f8;font-weight:600}"
           ".ok{color:#0a7d4f;font-weight:700}.ko{color:#b3261e;font-weight:700}.n{color:#5b6773;font-size:12.5px}"
           "details summary{cursor:pointer;color:#00695c;margin:14px 0}")
    body = (f"<h1>{H.escape(name)} · validació</h1><div class=n>{H.escape(note)}</div>"
            "<h2>1 · Per objectiu de volatilitat</h2><div class=n>Objectiu dinàmic: palanquejament de cada dia = objectiu ÷ "
            f"volatilitat dels {LB} dies anteriors, límit {CAP:g}×. Sense cost de finançament. Benchmark = comprar i mantenir.</div>"
            + table(pd.concat([key, lv])) +
            "<h2>2 · Proves d'overfitting</h2>" + checks(bat, "El model tal com és")
            + "".join(f"<h2>{H.escape(t)}</h2>{h}" for t, h in sections)
            + "<details><summary>Totes les mètriques de QuantStats (també a mida fixa)</summary>" + table(met) + "</details>"
            "<p class=n>Recerca, no una recomanació. Not investment advice.</p>")
    return f"<!DOCTYPE html><html lang=ca><meta charset=utf-8><title>{H.escape(name)} · validació</title><style>{css}</style>{body}</html>"


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
