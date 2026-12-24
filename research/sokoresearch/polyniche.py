"""Stage 1 of the niche-Polymarket line (edge board 24-25, spec frozen in docs/edge-board/25-family-polymarket-niche.md):
calibration of small markets by price bin, horizon, activity known at the time, «action» questions and neg-risk long
shots, with event-clustered errors, discovery (closed before 1 Jul 2025) vs confirmation. Not investment advice."""
import datetime as dt
import json
import math
import re

import numpy as np
import pandas as pd

from . import gate, paths

CUT = pd.Timestamp("2025-07-01", tz="UTC")
BINS = [0, 0.05, 0.15, 0.30, 0.50, 0.70, 0.85, 0.95, 1.0001]
ACTION = re.compile(r"\b(will .* (by|before)|reach|hit|above|below|win|announce|launch|release|pass|be (elected|appointed|confirmed))\b", re.I)
AUTO = r"-up-or-down|updown|multistrike|-up-|price-of-|above-|-hit-"


def _cost(lo):
    if lo < 0.05 or lo >= 0.95:
        return 0.04
    if lo < 0.15 or lo >= 0.85:
        return 0.06
    return 0.08


def snapshots(sample="pm_universe_sample", prices="pm_universe_prices"):
    u = pd.read_parquet(paths.HIST / f"{sample}.parquet")
    px = pd.read_parquet(paths.HIST / f"{prices}.parquet").sort_values(["token", "tk"])
    u["auto"] = u.slug.str.contains(AUTO, regex=True)
    u["action"] = u.q.fillna("").str.contains(ACTION)
    g = {t: d for t, d in px.groupby("token")}
    rows = []
    for m in u.itertuples():
        d = g.get(m.token)
        if d is None or len(d) < 3:
            continue
        tk = d.tk.dt.tz_convert(None).values; p = d.p.to_numpy(); ts0 = d.ts.iloc[0]
        chg = np.r_[0, (np.diff(p) != 0).astype(int)].cumsum()
        for h in (1, 7, 30):
            s = m.ts - pd.Timedelta(days=h)
            if s <= ts0:
                continue
            i = np.searchsorted(tk, s.tz_convert(None).to_datetime64(), side="right") - 1
            if i < 1:
                continue
            j = np.searchsorted(tk, (s - pd.Timedelta(hours=72)).tz_convert(None).to_datetime64(), side="right") - 1
            rows.append({"id": m.id, "event": m.event or m.id, "h": h, "p": float(p[i]), "y": float(m.p0 == 1.0),
                         "act": int(chg[i]), "age": (s - ts0).days, "stale": bool(chg[i] == chg[max(j, 0)]),
                         "auto": bool(m.auto), "action": bool(m.action), "neg": bool(m.neg), "closed": m.ts})
    S = pd.DataFrame(rows)
    S["half"] = np.where(S.closed < CUT, "disc", "conf")
    S["hy"] = S.closed.dt.year.astype(str) + np.where(S.closed.dt.month <= 6, "a", "b")
    S["act3"] = S.groupby(["hy", "h", "auto"]).act.transform(lambda x: np.floor(3 * (x.rank(method="first") - 1) / len(x)).astype(int))
    S["bin"] = pd.cut(S.p, BINS, right=False, labels=False)
    return S


def _gap(d):
    """Mean(y - p) with standard error clustered by event."""
    e = d.y - d.p
    n = len(e)
    if n < 20:
        return np.nan, np.nan, n, d.event.nunique()
    gsum = (e - e.mean()).groupby(d.event).sum()
    G = len(gsum)
    se = math.sqrt((gsum ** 2).sum() * G / max(G - 1, 1)) / n
    return float(e.mean()), float(se), n, G


def _p(g, se):
    from scipy.stats import norm
    return float(2 * (1 - norm.cdf(abs(g / se)))) if se and se == se and se > 0 else np.nan


def cells(S):
    out = []

    def add(name, d, lo):
        res = {"cell": name, "cost": _cost(lo)}
        for hf in ("disc", "conf"):
            g, se, n, G = _gap(d[d.half == hf])
            res.update({f"{hf}_gap": g, f"{hf}_se": se, f"{hf}_n": n, f"{hf}_events": G, f"{hf}_p": _p(g, se),
                        f"{hf}_mean_p": float(d[d.half == hf].p.mean()) if n else np.nan})
        g, se, n, G = _gap(d)
        res.update({"all_gap": g, "all_p": _p(g, se)})
        out.append(res)

    for auto in (False, True):
        tag = "auto" if auto else "other"
        A = S[S.auto == auto]
        for h in (1, 7, 30):
            for b in range(len(BINS) - 1):
                for a3 in (0, 1, 2):
                    d = A[(A.h == h) & (A.bin == b) & (A.act3 == a3)]
                    add(f"{tag}|h{h}|p{BINS[b]:.2f}-{min(BINS[b + 1], 1):.2f}|act{a3}", d, BINS[b])
        if not auto:
            for b in range(len(BINS) - 1):          # R1 action questions, 7 days
                d = A[(A.h == 7) & (A.bin == b) & A.action]
                add(f"R1 action|h7|p{BINS[b]:.2f}-{min(BINS[b + 1], 1):.2f}", d, BINS[b])
            for h in (1, 7, 30):                     # R5 neg-risk long shots
                add(f"R5 neg p<0.05|h{h}", A[(A.h == h) & A.neg & (A.p < 0.05)], 0.0)
    C = pd.DataFrame(out)
    ok = C.all_p.notna()
    m = ok.sum()
    order = C.loc[ok, "all_p"].sort_values()
    q = pd.Series(np.nan, index=C.index)
    run = 1.0
    for rank, (i, pv) in reversed(list(enumerate(order.items(), start=1))):
        run = min(run, pv * m / rank)
        q[i] = run
    C["bh_q"] = q
    C["passes"] = ((np.sign(C.disc_gap) == np.sign(C.conf_gap)) & (C.disc_gap.abs() > C.cost) & (C.conf_gap.abs() > C.cost)
                   & (C.disc_p < 0.05) & (C.conf_p < 0.05) & (C.disc_events >= 100) & (C.conf_events >= 100) & (C.bh_q <= 0.10))
    return C


def run():
    S = snapshots()
    C = cells(S)
    C2 = cells(S[~S.stale])
    t = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    gate._log([{"hid": "_pm_niche_25", "run": t, "kind": "relationship_family", "m": int(C.all_p.notna().sum()),
                "valid": C[C.passes].cell.tolist()}])
    C.to_csv(paths.FINDINGS / "_pm_niche_25.csv", index=False)
    lines = ["# Niche Polymarket · stage 1 calibration (spec: docs/edge-board/25-family-polymarket-niche.md)", "",
             f"Run {t}. Sample: {S.id.nunique()} markets with prices ({S[~S.auto].id.nunique()} ordinary, {S[S.auto].id.nunique()} auto crypto), "
             f"{len(S)} snapshots; discovery closed before 1 Jul 2025 ({(S.half == 'disc').sum()} snapshots), confirmation after "
             f"({(S.half == 'conf').sum()}). gap = won − price (cents per $1 share), event-clustered SE. Not investment advice.", "",
             f"**Cells passing every rule: {int(C.passes.sum())}** of {int(C.all_p.notna().sum())} tested "
             f"(without stale snapshots: {int(C2.passes.sum())}).", "",
             "## Calibration by price bin (ordinary markets, all activity, both halves)", "",
             "| h | bin | disc n | disc price | disc won | gap | conf n | conf price | conf won | gap |", "|---|---|---|---|---|---|---|---|---|---|"]
    O = S[~S.auto]
    for h in (1, 7, 30):
        for b in range(len(BINS) - 1):
            r = []
            for hf in ("disc", "conf"):
                d = O[(O.h == h) & (O.bin == b) & (O.half == hf)]
                r += [len(d), d.p.mean(), d.y.mean(), (d.y - d.p).mean()]
            lines.append(f"| {h} | {BINS[b]:.2f}-{min(BINS[b + 1], 1):.2f} | {r[0]} | {r[1]:.3f} | {r[2]:.3f} | {r[3] * 100:+.1f} | {r[4]} | {r[5]:.3f} | {r[6]:.3f} | {r[7] * 100:+.1f} |")
    lines += ["", "## Largest gaps (|gap| in both halves, same sign, ≥ 30 events each)", "",
              "| cell | disc gap | p | conf gap | p | cost | BH q | passes |", "|---|---|---|---|---|---|---|---|"]
    T = C[(np.sign(C.disc_gap) == np.sign(C.conf_gap)) & (C.disc_events >= 30) & (C.conf_events >= 30)].copy()
    T["mn"] = T[["disc_gap", "conf_gap"]].abs().min(1)
    for r in T.sort_values("mn", ascending=False).head(25).itertuples():
        lines.append(f"| {r.cell} | {r.disc_gap * 100:+.1f} | {r.disc_p:.3f} | {r.conf_gap * 100:+.1f} | {r.conf_p:.3f} | {r.cost * 100:.0f} | {r.bh_q:.3f} | {r.passes} |")
    (paths.FINDINGS / "_pm_niche_25.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return S, C, C2


def h41():
    """Fresh-sample confirmation of the stage-1 lead (hypotheses/H41_pm_first_outcome_overpriced.toml)."""
    S = snapshots("pm_fresh_sample", "pm_fresh_prices")
    S = S[(~S.auto) & (S.h == 1)]
    out = {"markets": int(S.id.nunique()), "events": int(S.event.nunique())}
    pool = S[(S.p >= 0.15) & (S.p < 0.70)]
    g, se, n, G = _gap(pool)
    from scipy.stats import norm
    out["pooled"] = {"gap": g, "se": se, "n": n, "events": G, "p_one_sided": float(norm.cdf(g / se)), "mean_price": float(pool.p.mean()), "won": float(pool.y.mean())}
    for lo, hi in ((0.15, 0.30), (0.30, 0.50), (0.50, 0.70)):
        d = S[(S.p >= lo) & (S.p < hi)]
        g2, se2, n2, G2 = _gap(d)
        out[f"{lo:.2f}-{hi:.2f}"] = {"gap": g2, "se": se2, "n": n2, "events": G2, "p_one_sided": float(norm.cdf(g2 / se2)), "mean_price": float(d.p.mean()), "won": float(d.y.mean())}
    for half in ("disc", "conf"):
        d = pool[pool.half == half]
        g3, se3, n3, G3 = _gap(d)
        out[f"pooled_{half}"] = {"gap": g3, "n": n3, "events": G3}
    out["by_stale"] = {str(k): float((d.y - d.p).mean()) for k, d in pool.groupby("stale")}
    subs_neg = all(out[k]["gap"] < 0 for k in ("0.15-0.30", "0.30-0.50", "0.50-0.70"))
    out["valid"] = bool(out["pooled"]["gap"] < 0 and out["pooled"]["p_one_sided"] < 0.05 and subs_neg)
    out["tradable_candidate"] = bool(out["valid"] and out["pooled"]["gap"] < -0.08)
    t = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    gate._log([{"hid": "H41_pm_first_outcome_overpriced", "run": t, "kind": "relationship_test", "m": 1,
                "valid": out["valid"], "gap": out["pooled"]["gap"], "p": out["pooled"]["p_one_sided"]}])
    (paths.FINDINGS / "H41_pm_first_outcome_overpriced.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    return out
