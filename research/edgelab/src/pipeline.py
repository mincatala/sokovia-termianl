"""EdgeLab CLI: discover · audit · ablate · report.

    python -m src.pipeline discover --config configs/btc_4h.json
    python -m src.pipeline audit    --config configs/btc_4h.json
    python -m src.pipeline ablate   --config configs/btc_4h.json
    python -m src.pipeline report   [--out ../../edge.json]

discover  fits every model variant (baselines + NN) on the same purged folds and logs each as a trial.
audit     discover + leakage tests + controls + cost stress + multiple-testing stats → Gatekeeper verdict.
ablate    the configured model without each feature group / without the meta filter / without regime scaling.
report    reads the ledger and writes a Markdown report and the JSON the terminal shows.
All randomness flows from cfg.seed; the same config + data + code gives the same ledger line."""
from __future__ import annotations

import argparse
import dataclasses as dc
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import ledger, splits
from .audit import leakage_tests as lk
from .audit import stats_tests as st
from .config import RunCfg, load
from .data import features as ft
from .data.ingest import load_ohlcv, load_polymarket
from .models import baselines
from .models.meta_filter import MetaFilter
from .models.nn_edge import NNEdge, seed_all
from .sim.execution import simulate, simulate_binary, target_weights

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ("rule_mom", "rule_rev", "ridge", "logit", "nn")


def bars_per_year(df: pd.DataFrame) -> float:
    dt = df.index.to_series().diff().median()
    span_days = (df.index[-1] - df.index[0]).days or 1
    return len(df) / span_days * 365.25 if dt >= pd.Timedelta(days=1) else pd.Timedelta(days=365.25) / dt


@dc.dataclass
class Prepared:
    df: pd.DataFrame
    X: pd.DataFrame
    groups: dict
    lab: ft.Labels
    valid: np.ndarray
    folds: list
    w: np.ndarray
    ppy: float
    embargo: int
    report: dict


def prepare(cfg: RunCfg, drop_groups: tuple[str, ...] = ()) -> Prepared:
    df, rep = load_ohlcv(cfg.data)
    X, G = ft.make_features(df, cfg.features)
    for g in drop_groups:
        X = X.drop(columns=G.pop(g, []))
    lab = ft.triple_barrier(df, cfg.labels, cfg.features.vol_window, cfg.costs.latency_bars)
    ok = (lab.t1 >= 0) & X.notna().all(axis=1).to_numpy()
    valid = np.flatnonzero(ok)
    emb = int(np.ceil(cfg.split.embargo_frac * len(df)))
    folds = splits.make(valid, lab.t1, cfg.split)
    w = ft.uniqueness_weights(lab.t1)
    return Prepared(df, X, G, lab, valid, folds, w, bars_per_year(df), emb, rep.as_dict())


def fit_predict(P: Prepared, cfg: RunCfg, kind: str, y_override: np.ndarray | None = None,
                X_override: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """OOS mu/sd per row, averaged over the folds in which the row was tested (CPCV) or from its single fold (WF)."""
    n = len(P.df)
    Xr = P.X.to_numpy(float) if X_override is None else X_override
    y = P.lab.y_ret if y_override is None else y_override
    ybin = np.sign(y)
    mu_sum, sd_sum, cnt = np.zeros(n), np.zeros(n), np.zeros(n)
    cols = list(P.X.columns)
    for f in P.folds:
        tr, te = f.train, f.test
        if len(tr) < 100 or not len(te):
            continue
        sc = ft.CausalScaler().fit(Xr[tr])
        if kind == "nn":
            Z = sc.transform(Xr)
            m = NNEdge(dc.replace(cfg.model, seed=cfg.seed + f.k), cfg.features.seq_len)
            m.fit(Z, tr, y[tr], P.w[tr], P.embargo)
            mu, sd = m.predict(Z, te)
        else:
            m = baselines.make(kind, cfg.model, cols).fit(sc.transform(Xr[tr]), y[tr], ybin[tr], P.w[tr])
            mu, sd = m.predict(sc.transform(Xr[te]))
        mu_sum[te] += mu
        sd_sum[te] += sd
        cnt[te] += 1
    with np.errstate(invalid="ignore"):
        return np.where(cnt > 0, mu_sum / np.maximum(cnt, 1), np.nan), np.where(cnt > 0, sd_sum / np.maximum(cnt, 1), np.nan)


def run_sim(P: Prepared, cfg: RunCfg, mu: np.ndarray, sd: np.ndarray, meta: bool | None = None,
            regime: bool = True, cost_mult: float | None = None, seed: int | None = None):
    """Decision-time weights → execution simulator. Returns (SimResult, meta gate)."""
    sig = P.lab.sigma
    hv = P.X["vol_pct"].to_numpy() > 2 / 3 if (regime and "vol_pct" in P.X) else None
    tw = target_weights(mu, sd, sig, P.ppy, cfg.sizing, hv)
    gate = np.ones(len(tw))
    use_meta = cfg.meta.enabled if meta is None else meta
    if use_meta:
        order = np.flatnonzero(np.isfinite(mu))
        side = np.sign(np.nan_to_num(mu))
        est_cost = (cfg.costs.taker_bps + cfg.costs.spread_bps) / 1e4 * 2
        won = ((side * np.nan_to_num(P.lab.y_ret) - est_cost) > 0).astype(float)
        regcol = P.X["vol_pct"].to_numpy() if "vol_pct" in P.X else np.zeros(len(mu))
        M = MetaFilter.inputs(np.nan_to_num(mu), np.nan_to_num(sd, nan=1.0), np.nan_to_num(regcol))
        g, _ = MetaFilter(cfg.meta.min_hist, cfg.meta.threshold).run(order, P.lab.t1, M, won)
        gate[order] = g
    tw = np.where(np.isfinite(mu), tw * gate, 0.0)
    costs = cfg.costs if cost_mult is None else dc.replace(cfg.costs, multiplier=cost_mult)
    res = simulate(P.df, pd.Series(tw, P.df.index), pd.Series(sig, P.df.index), costs, cfg.sizing, P.ppy,
                   cfg.seed if seed is None else seed)
    return res, gate


def oos_window(P: Prepared, res):
    """Only the span covered by OOS predictions counts (before the first test row nothing is traded)."""
    first = P.df.index[min(f.test.min() for f in P.folds)]
    return res.ret[res.ret.index >= first]


def discover(cfg: RunCfg, P: Prepared | None = None, log: bool = True) -> dict:
    seed_all(cfg.seed)
    P = P or prepare(cfg)
    dh = ledger.data_hash(P.df[["open", "high", "low", "close", "volume"]])
    out = {"prep": P.report, "data_hash": dh, "variants": {}}
    for kind in VARIANTS:
        t0 = time.time()
        mu, sd = fit_predict(P, cfg, kind)
        res, gate = run_sim(P, cfg, mu, sd)
        r = oos_window(P, res)
        summ = res.summary(P.ppy)
        summ["sharpe"] = st.sharpe(r.to_numpy(), P.ppy)
        ok = np.isfinite(mu)
        summ["ic"] = float(pd.Series(mu[ok]).corr(pd.Series(P.lab.y_ret[ok]), method="spearman"))
        summ["meta_take"] = float(gate[ok].mean())
        summ["secs"] = round(time.time() - t0, 1)
        out["variants"][kind] = {"metrics": summ, "mu": mu, "sd": sd, "ret": r}
        if log:
            ledger.append({"kind": "trial", "family": cfg.family, "name": cfg.name, "variant": kind,
                           "cfg": cfg.digest(), "data": dh, "metrics": summ, "split": cfg.split.scheme,
                           "folds": [f.trace for f in P.folds][:40]})
        print(f"  {kind:9s} Sharpe {summ['sharpe']:+.2f}  IC {summ['ic']:+.3f}  trades {summ['trades']:5d}  "
              f"turnover {summ['turnover']:.3f}  meta {summ['meta_take']:.0%}  ({summ['secs']}s)", flush=True)
    return out


def audit(cfg: RunCfg) -> dict:
    P = prepare(cfg)
    print(f"{cfg.name}: {len(P.df)} bars, {len(P.valid)} labelled samples, {len(P.folds)} folds, "
          f"{P.ppy:.0f} bars/yr, embargo {P.embargo}", flush=True)
    D = discover(cfg, P)
    main = cfg.model.kind
    V = D["variants"][main]
    r = V["ret"].to_numpy()
    ev: dict = {"sharpe": V["metrics"]["sharpe"], "trades": V["metrics"]["trades"]}
    # 1 causality
    inv, bad = lk.future_invariance(P.df, cfg.features)
    ev["future_invariant"] = inv
    ok_lab, msg_lab = lk.label_alignment(P.lab)
    ok_split, msg_split = lk.split_overlap(P.folds, P.lab.t1, P.embargo)
    # 2 controls: shuffled labels (block, keeps autocorrelation) and features shifted into the future
    ysh = P.lab.y_ret.copy()
    ysh[P.valid] = lk.block_shuffle(P.lab.y_ret[P.valid], cfg.labels.max_h * 5, cfg.seed)
    mu_s, sd_s = fit_predict(P, cfg, main, y_override=ysh)
    ev["shuffle_sharpe"] = st.sharpe(oos_window(P, run_sim(P, cfg, mu_s, sd_s)[0]).to_numpy(), P.ppy)
    Xf = P.X.shift(-1).ffill().to_numpy(float)  # deliberate leak: tomorrow's features today (ridge, cheap)
    mu_f, sd_f = fit_predict(P, cfg, "ridge", X_override=Xf)
    ev["leak_sharpe_ridge"] = st.sharpe(oos_window(P, run_sim(P, cfg, mu_f, sd_f, meta=False)[0]).to_numpy(), P.ppy)
    ev["ridge_sharpe"] = D["variants"]["ridge"]["metrics"]["sharpe"]
    # 3 costs
    for m in (1.5, 2.0, 3.0):
        rr = oos_window(P, run_sim(P, cfg, V["mu"], V["sd"], cost_mult=m)[0]).to_numpy()
        ev[f"sharpe_cost{m:g}"] = st.sharpe(rr, P.ppy)
    ev["sharpe_cost2"] = ev["sharpe_cost2"]
    # 4 statistics
    fam = list(ledger.iter_family_sharpes(cfg.family))
    ev["n_trials"] = len(fam)
    ev["dsr"], ev["sr_star"] = st.dsr(r, fam, P.ppy)
    ev["psr"] = st.psr(r)
    ev["boot_p"] = st.boot_p(r, seed=cfg.seed)
    pos = run_sim(P, cfg, V["mu"], V["sd"])[0]
    pos_ser = pos.pos[pos.pos.index >= V["ret"].index[0]].to_numpy()
    oo = (P.df.open.shift(-1) / P.df.open - 1).reindex(V["ret"].index).to_numpy()
    ev["perm_p"] = st.block_perm_p(pos_ser, np.nan_to_num(oo), seed=cfg.seed)
    R = pd.concat({k: v["ret"] for k, v in D["variants"].items()}, axis=1).fillna(0).to_numpy()
    rc = st.reality_check(R, seed=cfg.seed)
    ev["rc_p"], ev["spa_p"] = rc["rc_p"], rc["spa_p"]
    ev["best_variant"] = list(D["variants"])[rc["best"]]
    Rw = pd.DataFrame(R).groupby(np.arange(len(R)) // max(1, int(P.ppy / 52))).sum().to_numpy()  # weekly
    ev["pbo"] = st.pbo(Rw)
    sub = st.subperiods(r, 3)
    ev["subperiods"] = sub
    ev["pos_sub"] = float(np.mean(np.asarray(sub) > 0))
    ev.update({k: V["metrics"][k] for k in ("ann_ret", "ann_vol", "max_dd", "turnover", "ic", "meta_take", "cost_share")})
    verdict, why = st.gatekeeper(ev, cfg.gate)
    if not ok_lab:
        verdict, why = "REJECT", [f"label alignment: {msg_lab}"] + why
    if not ok_split:
        verdict, why = "REJECT", [f"split overlap: {msg_split[:3]}"] + why
    if ev["leak_sharpe_ridge"] <= ev["ridge_sharpe"] + 0.2:
        why.append("warning: a one-bar future leak barely helps → pipeline insensitive to timing, controls weak")
    rec = ledger.append({"kind": "audit", "family": cfg.family, "name": cfg.name, "variant": main, "thesis": cfg.thesis,
                         "cfg": cfg.digest(), "config": cfg.to_dict(), "data": D["data_hash"], "metrics": ev,
                         "variants": {k: v["metrics"] for k, v in D["variants"].items()}, "verdict": verdict,
                         "reasons": why, "future_bad": bad[:5], "prep": P.report})
    print(f"\n{cfg.name}: {verdict}  (OOS Sharpe {ev['sharpe']:+.2f}, DSR {ev['dsr']:.2f} over {ev['n_trials']} trials, "
          f"PBO {ev['pbo']:.2f}, boot p {ev['boot_p']:.3f}, SPA p {ev['spa_p']:.3f}, shuffled {ev['shuffle_sharpe']:+.2f}, "
          f"cost×2 {ev['sharpe_cost2']:+.2f})")
    for w in why:
        print("   -", w)
    return rec


def ablate(cfg: RunCfg) -> dict:
    base = prepare(cfg)
    main = cfg.model.kind
    mu, sd = fit_predict(base, cfg, main)
    ref = st.sharpe(oos_window(base, run_sim(base, cfg, mu, sd)[0]).to_numpy(), base.ppy)
    rows = {"full": ref}
    rows["no_meta"] = st.sharpe(oos_window(base, run_sim(base, cfg, mu, sd, meta=False)[0]).to_numpy(), base.ppy)
    rows["no_regime_scale"] = st.sharpe(oos_window(base, run_sim(base, cfg, mu, sd, regime=False)[0]).to_numpy(), base.ppy)
    for g in list(base.groups):
        P = prepare(cfg, drop_groups=(g,))
        m2, s2 = fit_predict(P, cfg, main)
        rows[f"-{g}"] = st.sharpe(oos_window(P, run_sim(P, cfg, m2, s2)[0]).to_numpy(), P.ppy)
    for k, v in rows.items():
        print(f"  {k:18s} Sharpe {v:+.2f}  Δ {v - ref:+.2f}")
    return ledger.append({"kind": "ablation", "family": cfg.family, "name": cfg.name, "variant": main,
                          "cfg": cfg.digest(), "metrics": rows})


# ---------------- Polymarket panel ----------------

PM_FEATS = ["p", "logit_p", "dp24", "neg", "n_obs", "cat_sports", "cat_crypto", "cat_politics", "cat_macro"]
# Not a feature: `vol_usd` is the market's LIFETIME volume, known only at close. Using it gave OOS Sharpe 3.2 that
# vanished without it (thin markets resolve No more often). Kept here as the textbook look-ahead red flag.


def pm_prepare(cfg: RunCfg):
    df, rep = load_polymarket(cfg.data)
    p = df.p.clip(0.01, 0.99)
    X = pd.DataFrame({"p": p, "logit_p": np.log(p / (1 - p)), "dp24": (df.p - df.p_prev).fillna(0),
                      "neg": df.neg.astype(float), "n_obs": np.log1p(df.n_obs)},
                     index=df.index)
    for c in ("sports", "crypto", "politics", "macro"):
        X[f"cat_{c}"] = (df.cat == c).astype(float)
    y = (df.y - df.p).to_numpy()  # edge label: outcome minus price paid
    ts = df.index.to_numpy()
    t1 = np.searchsorted(ts, df.t1.to_numpy(), side="right") - 1  # last row decided before this market resolved
    t1 = np.maximum(t1, np.arange(len(df)))
    return df, X, y, t1, rep


def pm_audit(cfg: RunCfg) -> dict:
    """Baselines on the panel (the NN needs sequences; a market panel has none). Label = outcome − price.
    Variants: market (edge 0, the efficient-market null), favourite-longshot rule, ridge, logit."""
    df, X, y, t1, rep = pm_prepare(cfg)
    n = len(df)
    valid = np.arange(n)
    folds = splits.make(valid, t1, cfg.split)
    emb = int(np.ceil(cfg.split.embargo_frac * n))
    dh = ledger.data_hash(df[["p", "y"]])
    Xa = X.to_numpy(float)
    ppy = n / max((df.index[-1] - df.index[0]).days, 1) * 365.25

    def predict(kind: str, yy: np.ndarray) -> np.ndarray:
        e, c = np.zeros(n), np.zeros(n)
        for f in folds:
            tr, te = f.train, f.test
            if len(tr) < 200:
                continue
            if kind == "fl":  # favourite-longshot: mean edge per price decile in training
                bins = np.clip((df.p.to_numpy() * 10).astype(int), 0, 9)
                tab = pd.Series(yy[tr]).groupby(bins[tr]).mean().reindex(range(10)).fillna(0).to_numpy()
                e[te] += tab[bins[te]]
            else:
                sc = ft.CausalScaler().fit(Xa[tr])
                m = baselines.Ridge(cfg.model.ridge_alpha) if kind == "ridge" else baselines.Logit(cfg.model.logit_c)
                if kind == "ridge":
                    m.fit(sc.transform(Xa[tr]), yy[tr])
                    e[te] += m.predict(sc.transform(Xa[te]))[0]
                else:  # logit on the outcome, edge = P̂ − p
                    yb = np.where((yy[tr] + df.p.to_numpy()[tr]) > 0.5, 1, -1)
                    m.fit(sc.transform(Xa[tr]), yy[tr], yb)
                    pr = (m.predict(sc.transform(Xa[te]))[0] / max(m.scale, 1e-9) + 1) / 2
                    e[te] += pr - df.p.to_numpy()[te]
            c[te] += 1
        return np.where(c > 0, e / np.maximum(c, 1), np.nan)

    min_edge = 0.03  # trade only when |edge| beats half-spread + fee with margin [SUPUESTO]
    out, rets = {}, {}
    for kind in ("market", "fl", "ridge", "logit"):
        edge = np.zeros(n) if kind == "market" else predict(kind, y)
        e_tr = np.where(np.abs(np.nan_to_num(edge)) >= min_edge, edge, 0.0)
        b = simulate_binary(df.p.to_numpy(), df.y.to_numpy(), e_tr, np.full(n, 0.1), cfg.sizing, cfg.costs)
        pnl = pd.Series(b["pnl"], df.index).groupby(df.index.floor("D")).sum()
        r = pnl / 10_000.0
        rets[kind] = r
        brier_mkt = float(np.mean((df.p - df.y) ** 2))
        q = np.clip(df.p.to_numpy() + np.nan_to_num(edge), 0.01, 0.99)
        out[kind] = {"sharpe": st.sharpe(r.to_numpy(), 365.25), "bets": b["bets"], "pnl": float(b["pnl"].sum()),
                     "brier": float(np.mean((q - df.y) ** 2)), "brier_market": brier_mkt, "trades": b["bets"]}
        ledger.append({"kind": "trial", "family": cfg.family, "name": cfg.name, "variant": kind, "cfg": cfg.digest(),
                       "data": dh, "metrics": out[kind], "split": cfg.split.scheme})
        print(f"  {kind:7s} Sharpe {out[kind]['sharpe']:+.2f}  bets {b['bets']:5d}  PnL ${b['pnl'].sum():+9.0f}  "
              f"Brier {out[kind]['brier']:.4f} (market {brier_mkt:.4f})", flush=True)
    main = cfg.model.kind if cfg.model.kind in out else "logit"
    r = rets[main].to_numpy()
    fam = list(ledger.iter_family_sharpes(cfg.family))
    ev = {"sharpe": out[main]["sharpe"], "trades": out[main]["bets"], "n_trials": len(fam)}
    ev["dsr"], ev["sr_star"] = st.dsr(r, fam, 365.25)
    ev["boot_p"] = st.boot_p(r, seed=cfg.seed)
    ysh = lk.block_shuffle(y, 50, cfg.seed)
    esh = predict(main, ysh)
    e_tr = np.where(np.abs(np.nan_to_num(esh)) >= min_edge, esh, 0.0)
    bs = simulate_binary(df.p.to_numpy(), df.y.to_numpy(), e_tr, np.full(n, 0.1), cfg.sizing, cfg.costs)
    ev["shuffle_sharpe"] = st.sharpe((pd.Series(bs["pnl"], df.index).groupby(df.index.floor("D")).sum() / 1e4).to_numpy(), 365.25)
    for m in (1.5, 2.0, 3.0):
        edge = predict(main, y)
        e_tr = np.where(np.abs(np.nan_to_num(edge)) >= min_edge, edge, 0.0)
        bm = simulate_binary(df.p.to_numpy(), df.y.to_numpy(), e_tr, np.full(n, 0.1), cfg.sizing,
                             dc.replace(cfg.costs, multiplier=m))
        ev[f"sharpe_cost{m:g}"] = st.sharpe((pd.Series(bm["pnl"], df.index).groupby(df.index.floor("D")).sum() / 1e4).to_numpy(), 365.25)
    R = pd.concat(rets, axis=1).fillna(0).to_numpy()
    rc = st.reality_check(R, seed=cfg.seed)
    ev["rc_p"], ev["spa_p"] = rc["rc_p"], rc["spa_p"]
    Rw = pd.DataFrame(R).groupby(np.arange(len(R)) // 7).sum().to_numpy()
    ev["pbo"] = st.pbo(Rw)
    ev["perm_p"] = ev["boot_p"]  # no position path in a bet panel; the bootstrap is the timing test
    sub = st.subperiods(r, 3)
    ev["subperiods"], ev["pos_sub"] = sub, float(np.mean(np.asarray(sub) > 0))
    ok_split, msg = lk.split_overlap(folds, t1, emb)
    verdict, why = st.gatekeeper(ev, cfg.gate)
    if not ok_split:
        verdict, why = "REJECT", [f"split overlap: {msg[:3]}"] + why
    rec = ledger.append({"kind": "audit", "family": cfg.family, "name": cfg.name, "variant": main, "thesis": cfg.thesis,
                         "cfg": cfg.digest(), "config": cfg.to_dict(), "data": dh, "metrics": ev, "variants": out,
                         "verdict": verdict, "reasons": why, "prep": rep.as_dict()})
    print(f"\n{cfg.name}: {verdict}  (OOS Sharpe {ev['sharpe']:+.2f}, DSR {ev['dsr']:.2f}, SPA p {ev['spa_p']:.3f})")
    for w in why:
        print("   -", w)
    return rec


# ---------------- report ----------------

def report(out_json: Path, out_md: Path) -> dict:
    """Merge the EdgeLab ledger with the sokoresearch gate (findings/*.json, registry/trials.ndjson) for the terminal."""
    rows = ledger.read()
    chain_ok, nlines = ledger.verify()
    audits = [r for r in rows if r.get("kind") == "audit"]
    latest = {}
    for r in audits:
        latest[r["name"]] = r
    res = ROOT.parent
    # context the gate files do not carry (from docs/RESEARCH.md); `hard` = not tradable whatever the statistics say
    NOTES = {"H13": ("The research pass is measured at mid prices: it is the bid-ask spread, live order books show no arbitrage.", True)}
    hyps = []
    for p in sorted((res / "findings").glob("H*.json"), key=lambda q: (int("".join(c for c in q.stem.split("_")[0][1:] if c.isdigit()) or 0), q.stem)):
        try:
            j = json.loads(p.read_text())
        except Exception:
            continue
        o, d, b = j.get("oos") or {}, j.get("dsr") or {}, j.get("pbo") or {}
        why = j.get("why")
        hyps.append({"id": p.stem.split("_")[0], "title": j.get("title") or p.stem.split("_", 1)[-1].replace("_", " "),
                     "status": str(j.get("status") or "rejected").lower(),
                     "sharpe": o.get("sharpe_ann") if isinstance(o, dict) else None,
                     "dsr": d.get("dsr") if isinstance(d, dict) else None,
                     "trials": d.get("n_trials") if isinstance(d, dict) else j.get("trials_total"),
                     "pbo": b.get("pbo") if isinstance(b, dict) else None,
                     "boot_p": j.get("boot_p"), "run": str(j.get("run", ""))[:10],
                     "why": ([NOTES[p.stem.split("_")[0]][0]] if p.stem.split("_")[0] in NOTES else []) + (why if isinstance(why, list) else [str(why)] if why else [])[:3],
                     "hard": NOTES.get(p.stem.split("_")[0], ("", False))[1],
                     "file": f"research/findings/{p.stem}.md"})
    trials_n = 0
    tp = res / "registry" / "trials.ndjson"
    if tp.exists():
        trials_n = sum(1 for l in tp.read_text().splitlines() if l.strip())
    lab = [{"name": k, "family": r["family"], "thesis": r.get("thesis", ""), "verdict": r["verdict"],
            "t": r["t"], "model": r["variant"],
            "m": {x: r["metrics"].get(x) for x in ("sharpe", "dsr", "pbo", "boot_p", "spa_p", "shuffle_sharpe",
                                                   "sharpe_cost2", "sharpe_cost3", "n_trials", "max_dd", "trades")},
            "variants": {v: (m or {}).get("sharpe") for v, m in (r.get("variants") or {}).items()},
            "reasons": r.get("reasons", [])[:6], "id": r["id"], "hash": r["hash"][:12]} for k, r in latest.items()]
    j = {"v": 1, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "ledger": {"lines": nlines, "chain_ok": chain_ok, "trials": sum(1 for r in rows if r.get("kind") == "trial")},
         "gate_trials": trials_n, "lab": lab, "hyp": hyps,
         "counts": {"pass": sum(1 for x in lab if x["verdict"] == "PASS"),
                    "quarantine": sum(1 for x in lab if x["verdict"] == "QUARANTINE"),
                    "reject": sum(1 for x in lab if x["verdict"] == "REJECT") + sum(1 for h in hyps if h["status"].startswith("rej"))}}
    out_json.write_text(json.dumps(j, separators=(",", ":"), default=str))
    md = ["# EdgeLab report", "", f"Ledger: {nlines} lines, chain {'intact' if chain_ok else 'BROKEN'}.", "",
          "| Run | Family | Model | Verdict | OOS Sharpe | DSR | PBO | Shuffled | Cost ×2 | Trials |", "|---|---|---|---|---|---|---|---|---|---|"]
    for x in lab:
        m = x["m"]
        f = lambda v: "—" if v is None else f"{v:.2f}"
        md.append(f"| {x['name']} | {x['family']} | {x['model']} | **{x['verdict']}** | {f(m['sharpe'])} | {f(m['dsr'])} | "
                  f"{f(m['pbo'])} | {f(m['shuffle_sharpe'])} | {f(m['sharpe_cost2'])} | {m['n_trials']} |")
    for x in lab:
        md += ["", f"## {x['name']} — {x['verdict']}", "", f"Thesis: {x['thesis']}", "",
               "Variants (OOS Sharpe): " + ", ".join(f"{k} {v:+.2f}" for k, v in x["variants"].items() if v is not None), ""]
        md += [f"- {r}" for r in x["reasons"]]
    out_md.write_text("\n".join(md) + "\n")
    print(f"wrote {out_json} ({out_json.stat().st_size // 1024} KB) and {out_md}")
    return j


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="edgelab", description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=["discover", "audit", "ablate", "report"])
    ap.add_argument("--config", type=Path)
    ap.add_argument("--seed", type=int, help="override cfg.seed")
    ap.add_argument("--model", help="override model.kind")
    ap.add_argument("--out", type=Path, default=ROOT.parents[1] / "edge.json")
    ap.add_argument("--md", type=Path, default=ROOT / "reports" / "edgelab_report.md")
    a = ap.parse_args(argv)
    if a.mode == "report":
        a.md.parent.mkdir(parents=True, exist_ok=True)
        report(a.out, a.md)
        return 0
    if not a.config:
        ap.error("--config is required")
    cfg = load(a.config)
    if a.seed is not None:
        cfg = cfg.replace(seed=a.seed, model={"seed": a.seed})
    if a.model:
        cfg = cfg.replace(model={"kind": a.model})
    seed_all(cfg.seed)
    if cfg.data.kind == "polymarket":
        pm_audit(cfg)
        return 0
    {"discover": lambda c: discover(c), "audit": audit, "ablate": ablate}[a.mode](cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
