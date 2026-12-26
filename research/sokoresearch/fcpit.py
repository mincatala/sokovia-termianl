"""TRIANGLE scored honestly: Sokovia's release models against the FIRST print, point in time (v59).

For each release model of collector.mjs `buildForecasts` (headline CPI m/m, core CPI m/m, payrolls, unemployment rate):

* the forecast is rebuilt with only the data known 24 hours before the release (ALFRED vintages, weekly series by
  publication time; `polymacro.pit_forecasts`), re-estimated by OLS at every release on earlier releases;
* the target is the first print (the value in the release's own vintage), not today's revised value;
* it is compared with three benchmarks, weakest to strongest:
    - `rw`   repeat the last print (the old «naive»; for the unemployment rate, unchanged);
    - `rule` a sensible simple rule: 12-month average of m/m for CPI and core, 3-month average for payrolls,
             unchanged for the unemployment rate;
    - `cons` the consensus: the ForexFactory survey consensus where the public archives have it (Jan 2007-Mar 2025,
             built by research/checks/consensus/build.py into the database), else the mean implied by Polymarket's
             bucket prices 24 hours before (late 2024 onwards); v62 grades every model against it;
* the useful question for a trader is also asked: does Sokovia's gap to the consensus predict the surprise
  (first print − consensus)? Correlation and hit rate of the sign.

Grades (same letters as the page, `fcGrade`): A = beats the simple rule on first prints with a Diebold-Mariano
p < 0.05 after Bonferroni over the models scored; B = lower error than the rule but not significant; C = no better.
v62: with 24 or more releases that have a consensus, the model also gets a grade against the consensus (same letters,
Bonferroni over the 8 release models the page grades that way); the page uses that grade first. The consensus history
of core PCE, retail sales, retail ex autos and weekly claims is written too (`ch`), for the page to score the engine's
out-of-sample paths of those models.

Writes `fcpit.json` next to index.html (the page loads it). Run: `python -m sokoresearch fcpit [out.json]`.
Not investment advice."""
import json
import math
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats as st

from . import paths
from . import polymacro as pm

FAMS = {"cpi": "cpi_mom", "corecpi": "core_mom", "nfp": "nfp", "ur": "ur"}
NAMES = {"cpi": "Headline CPI m/m (%)", "corecpi": "Core CPI m/m (%)", "nfp": "Payrolls change (K)", "ur": "Unemployment rate (%)"}
CONS_TRIALS = 8  # release models graded against the consensus: these 4, and core PCE, claims, retail, retail ex autos in the page
CH_KEYS = ("corepce", "retail", "coreretail", "claims")


def ff_consensus():
    """ForexFactory survey consensus and first print by release and period, from the public archives
    (research/checks/consensus/build.py: Jan 2007-Feb 2023 and Mar 2023-Mar 2025). None when not in the database."""
    fs = [paths.HIST / n for n in ("ff_consensus.parquet", "ff_consensus_2325.parquet")]
    if not fs[0].exists():
        return None
    d = pd.concat([pd.read_parquet(f) for f in fs if f.exists()]).drop_duplicates(["key", "ref"], keep="first")
    return {k: g.dropna(subset=["actual", "cons"]).set_index("ref")[["actual", "cons"]].sort_index() for k, g in d.groupby("key")}


def _dm(e1, e2, h=1):
    """Diebold-Mariano on squared loss, e1 = model, e2 = benchmark. One-sided p that the model is better."""
    d = np.asarray(e1) ** 2 - np.asarray(e2) ** 2
    n = len(d)
    if n < 8:
        return None, None
    m = d.mean()
    L = max(1, int(4 * (n / 100) ** (2 / 9)))
    g0 = np.mean((d - m) ** 2)
    s = g0 + 2 * sum((1 - k / (L + 1)) * np.mean((d[k:] - m) * (d[:-k] - m)) for k in range(1, L + 1))
    if s <= 0:
        return None, None
    t = m / math.sqrt(s / n)
    return float(t), float(st.t.cdf(t, n - 1))


def _rmse(e):
    e = np.asarray(e, float)
    return float(np.sqrt(np.mean(e ** 2))) if len(e) else None


def benchmarks(I, fam, m, tau):
    """(rw, rule) in published units for month m, from data known at tau."""
    V = I.V
    if fam in ("cpi_mom", "core_mom"):
        s = V.asof("CPIAUCSL" if fam == "cpi_mom" else "CPILFESL", tau)
        if s is None:
            return None, None
        ch = pm.mom(s)
        last = s.index.max()
        return (ch.get(last) if last == m - 1 else None), pm.avg_prev(ch, m, 12)
    if fam == "nfp":
        p = V.asof("PAYEMS", tau)
        if p is None:
            return None, None
        d = p.sort_index().diff()
        last = p.index.max()
        return (d.get(last) if last == m - 1 else None), pm.avg_prev(d, m, 3)
    if fam == "ur":
        u = V.asof("UNRATE", tau)
        v = float(u[m - 1]) if u is not None and (m - 1) in u.index else None
        return v, v
    raise KeyError(fam)


def revised(I, fam, m):
    """Today's value of the target (latest vintage), to show how much revisions move the score."""
    sid = pm.FAM_SID[fam]
    s = I.V.v[sid][-1][2] if I.V.v.get(sid) else None
    if s is None or m not in s.index or (m - 1) not in s.index:
        return None
    if fam in ("cpi_mom", "core_mom"):
        return (s[m] / s[m - 1] - 1) * 100
    if fam == "nfp":
        return s[m] - s[m - 1]
    return float(s[m])


def consensus(mk, pxs, fam, m, tau):
    """Mean of the distribution implied by Polymarket's bucket prices at tau: one multi-bucket event (the one with
    the most priced buckets, at least 3, both open ends present), prices normalised to sum to 1, open ends valued one
    step beyond their edge. None when no such event was trading."""
    best = None
    sub = mk[(mk.fam == fam) & (mk.m == m) & mk.g.fillna("").str.len().gt(0)]
    for ev, g in sub.groupby("event"):
        rows = []
        for r in g.itertuples():
            if r.bucket is None:
                continue
            p = pm.price_at(pxs.get(r.token), tau)
            if p is not None:
                rows.append((r.bucket, p))
        if len(rows) < 3 or not any(lo is None for (lo, hi), _ in rows) or not any(hi is None for (lo, hi), _ in rows):
            continue
        edges = [v for (lo, hi), _ in rows for v in (lo, hi) if v is not None]
        if fam in ("cpi_mom", "core_mom") and any(abs(v) > 2 for v in edges):  # a y/y event filed under m/m
            continue
        if best is None or len(rows) > len(best):
            best = rows
    if best is None:
        return None
    step = pm.STEP[fam] or 25.0
    pts = []
    for (lo, hi), p in best:
        a = (hi - step) if lo is None else lo
        b = (lo + step) if hi is None else hi
        pts.append(((a + b) / 2, p))
    tot = sum(p for _, p in pts)
    return float(sum(v * p for v, p in pts) / tot) if tot > 0 else None


def build(h=24):
    I = pm.Inputs()
    mk, pxs = pm.markets()
    FF = ff_consensus() or {}
    out = {}
    for key, fam in FAMS.items():
        fc = pm.pit_forecasts(I, fam, h, since="1999-01")
        rows = []
        for r in fc.itertuples():
            f = getattr(r, "f", float("nan"))
            if r.y is None or not np.isfinite(r.y) or f is None or not np.isfinite(f):
                continue
            if pm.SKIP[0] <= r.m <= pm.SKIP[1]:
                continue
            y = r.y + (0 if fam != "ur" else 0)
            rw, rule = benchmarks(I, fam, r.m, r.tau)
            if fam == "ur":  # pit_forecasts gives the change; published = previous level + change
                prev = rw
                y = prev + r.y if prev is not None else None
            ff = FF.get(key)
            cff = float(ff.cons[str(r.m)]) if ff is not None and str(r.m) in ff.index else None
            cons = cff if cff is not None else consensus(mk, pxs, fam, r.m, r.tau)
            src = "ff" if cff is not None else "pm" if cons is not None else None
            rv = revised(I, fam, r.m)
            if y is None or rw is None or rule is None:
                continue
            rows.append([str(r.m), y, f, rule, rw, cons, rv, src])
        out[key] = rows
    return out, FF


def score(rows, n_models):
    a = np.array([[x if x is not None else np.nan for x in r[1:7]] for r in rows], float)
    y, f, rule, rw, cons, rv = a.T
    es, er, ew = y - f, y - rule, y - rw
    t_rule, p_rule = _dm(es, er)
    t_rw, p_rw = _dm(es, ew)
    p_adj = min(1.0, p_rule * n_models) if p_rule is not None else None
    better = _rmse(es) < _rmse(er)
    grade = "A" if better and p_adj is not None and p_adj < 0.05 else "B" if better else "C"
    half = len(y) // 2
    halves = [bool(_rmse(es[:half]) < _rmse(er[:half])), bool(_rmse(es[half:]) < _rmse(er[half:]))]
    k = ~np.isnan(cons)
    vc = None
    if k.sum() >= 6:
        ec = y[k] - cons[k]
        g, s_ = f[k] - cons[k], y[k] - cons[k]
        nz = (np.abs(g) > 1e-9) & (np.abs(s_) > 1e-9)
        t_c, p_c = _dm(es[k], ec)
        vc = {"n": int(k.sum()), "rmse_sok": _rmse(es[k]), "rmse_cons": _rmse(ec), "p": p_c,
              "corr": float(np.corrcoef(g, s_)[0, 1]) if np.std(g) > 0 and np.std(s_) > 0 else None,
              "hit": float(np.mean(np.sign(g[nz]) == np.sign(s_[nz]))) if nz.sum() else None, "nhit": int(nz.sum())}
        ix = np.flatnonzero(k)
        h = len(ix) // 2
        better = vc["rmse_sok"] < vc["rmse_cons"]
        pa = min(1.0, p_c * CONS_TRIALS) if p_c is not None else None
        src = [rows[i][7] for i in ix]
        vc.update({"grade": ("A" if better and pa is not None and pa < 0.05 else "B" if better else "C") if len(ix) >= 24 else None,
                   "p_adj": pa, "trials": CONS_TRIALS, "from": rows[ix[0]][0], "to": rows[ix[-1]][0],
                   "halves": [bool(_rmse(es[ix[:h]]) < _rmse(y[ix[:h]] - cons[ix[:h]])), bool(_rmse(es[ix[h:]]) < _rmse(y[ix[h:]] - cons[ix[h:]]))],
                   "src": {"ff": src.count("ff"), "pm": src.count("pm")}})
    kr = ~np.isnan(rv)
    return {"n": len(y), "from": rows[0][0], "to": rows[-1][0],
            "rmse": {"sok": _rmse(es), "rule": _rmse(er), "rw": _rmse(ew)},
            "dm": {"rule": p_rule, "rule_adj": p_adj, "rw": p_rw}, "grade": grade, "halves": halves,
            "rev": {"n": int(kr.sum()), "first": _rmse(es[kr]), "revised": _rmse(rv[kr] - f[kr]), "size": _rmse(rv[kr] - y[kr])},
            "cons": vc}


def main(argv):
    out_path = argv[0] if argv else "fcpit.json"
    data, FF = build()
    nm = len(data)
    res = {"v": 2, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "h": 24,
           "cols": ["period", "first", "sokovia", "rule", "last", "consensus", "revised", "consensus source"],
           "cons_trials": CONS_TRIALS, "ch_cols": ["period", "first print", "consensus"],
           "ch": {k: [[i, round(float(v.actual), 4), round(float(v.cons), 4)] for i, v in FF[k].iterrows()] for k in CH_KEYS if k in FF},
           "rule": {"cpi": "12-month average of m/m", "corecpi": "12-month average of m/m", "nfp": "3-month average", "ur": "unchanged"},
           "m": {}}
    for k, rows in data.items():
        if len(rows) < 24:
            continue
        sc = score(rows, nm)
        rnd = lambda v: None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(float(v), 4)
        res["m"][k] = {"name": NAMES[k], **sc, "d": [[r[0]] + [rnd(x) for x in r[1:7]] + [r[7]] for r in rows]}
    with open(out_path, "w") as fh:
        json.dump(res, fh, separators=(",", ":"))
    for k, v in res["m"].items():
        c = v["cons"] or {}
        print(f"{k:8s} n={v['n']} {v['from']}→{v['to']} RMSE sok {v['rmse']['sok']:.3f} rule {v['rmse']['rule']:.3f} rw {v['rmse']['rw']:.3f} "
              f"p(rule) {v['dm']['rule']} adj {v['dm']['rule_adj']} grade {v['grade']} halves {v['halves']} | rev first {v['rev']['first']} revised {v['rev']['revised']} "
              f"| cons n={c.get('n')} sok {c.get('rmse_sok')} cons {c.get('rmse_cons')} p {c.get('p')} adj {c.get('p_adj')} grade {c.get('grade')} "
              f"halves {c.get('halves')} src {c.get('src')} corr {c.get('corr')} hit {c.get('hit')}/{c.get('nhit')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
