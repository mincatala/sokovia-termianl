"""The edge gate: the only way a result reaches the terminal.

A hypothesis is written in hypotheses/<id>.toml *before* it is tested. Every configuration run against it is
logged as a trial in registry/trials.ndjson (in the repo, so the count survives sessions and can't be reset by
accident). The gate then decides, with fixed thresholds:

  research stage (walk-forward out-of-sample, net of costs)
    DSR >= 0.70 with every trial counted (0.95 until 30 Dec 2026, Pau) · PBO <= 0.30 · OOS Sharpe > 0 · >= 2 of 3 subperiods > 0
    · stationary-bootstrap p <= 0.05 · placebo (shifted signal) p <= 0.05 when the test defines one
  holdout stage (the last 365 days, opened once per hypothesis and only after the research stage passes)
    net Sharpe of the config chosen on the research sample > 0
  family stage (in `status`): Benjamini-Hochberg at q = 0.10 over the bootstrap p of every hypothesis tested

Pass all three → «promoted»: a findings note is written and the integration goes to the terminal-organizer
agent. Anything else → «rejected» or «candidate» with the reason. Not investment advice."""
import datetime as dt
import json
import math
import tomllib

import numpy as np
import pandas as pd

from . import bt, paths, stats

DRY = False  # set by signals.py
TH = {"dsr": 0.70, "pbo": 0.30, "boot_p": 0.05, "placebo_p": 0.05, "subperiods_pos": 2, "fdr_q": 0.10}


def load_hypothesis(hid):
    f = paths.HYP / f"{hid}.toml"
    if not f.exists():
        raise SystemExit(f"Write {f} before testing {hid}: hypotheses are registered first.")
    return tomllib.loads(f.read_text(encoding="utf-8"))


def _trials():
    if not paths.TRIALS.exists():
        return []
    return [json.loads(l) for l in paths.TRIALS.read_text(encoding="utf-8").splitlines() if l.strip()]


def _log(rows):
    paths.TRIALS.parent.mkdir(parents=True, exist_ok=True)
    with paths.TRIALS.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, separators=(",", ":")) + "\n")


def _clean(x):
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not math.isfinite(float(x)) else round(float(x), 6)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, (pd.Timestamp, dt.datetime, dt.date)):
        return str(x)[:19]
    return x


def evaluate(hid, results, ppy, placebo_fn=None, holdout_days=365, n_folds=5, horizon=1, notes=""):
    """results: {config name: bt.Result}. placebo_fn(name) → stat_fn for stats.placebo_p, or None."""
    hyp = load_hypothesis(hid)
    if DRY:  # live register: rebuild the configurations without logging a trial or touching findings
        return {"hid": hid, "results": results}
    pnls = pd.DataFrame({k: v.pnl for k, v in results.items()}).sort_index()
    cut = bt.split_holdout(pnls.index, holdout_days)
    res, hold = pnls[pnls.index <= cut], pnls[pnls.index > cut]
    run = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

    prev = [t for t in _trials() if t["hid"] == hid]
    _log([{"hid": hid, "run": run, "cfg": k, "sr": stats.sharpe(res[k]), "T": int(res[k].notna().sum())} for k in pnls])
    trial_srs = [t["sr"] for t in prev if "sr" in t] + [stats.sharpe(res[k]) for k in pnls]

    oos, chosen = bt.wf_select(res, n_folds=n_folds, horizon=horizon)
    dsr = stats.deflated_sharpe(oos, trial_srs, n_trials=len(trial_srs))
    pbo = stats.pbo_cscv(res, S=16 if len(res) >= 320 else 8)
    subs = bt.subperiod_sharpes(oos, 3, ppy)
    boot = stats.stationary_bootstrap_p(oos, mean_block=max(5, horizon * 2), n=1000)
    best_cfg = res.apply(stats.sharpe).idxmax()
    plc = stats.placebo_p(*placebo_fn(best_cfg)) if placebo_fn else None
    oos_res = bt.Result(oos, oos, oos * 0, oos * 0, results[best_cfg].held.reindex(oos.index), ppy)

    r = {"hid": hid, "title": hyp.get("title"), "run": run, "configs": pnls.shape[1], "trials_total": len(trial_srs),
         "research_end": cut, "chosen": chosen, "best_cfg": best_cfg,
         "oos": oos_res.metrics(), "dsr": dsr, "pbo": pbo, "subperiods_sharpe": subs, "boot_p": boot,
         "placebo": plc, "best_cfg_full_metrics": results[best_cfg].metrics(), "notes": notes}
    why = []
    if dsr["dsr"] < TH["dsr"]: why.append(f"DSR {dsr['dsr']:.2f} < {TH['dsr']}")
    if not (pbo["pbo"] <= TH["pbo"]): why.append(f"PBO {pbo['pbo']:.2f} > {TH['pbo']}")
    if r["oos"]["sharpe_ann"] <= 0: why.append("OOS Sharpe <= 0")
    if sum(s > 0 for s in subs) < TH["subperiods_pos"]: why.append("fewer than 2 of 3 subperiods positive")
    if boot > TH["boot_p"]: why.append(f"bootstrap p {boot:.3f} > {TH['boot_p']}")
    if plc and plc["p"] > TH["placebo_p"]: why.append(f"placebo p {plc['p']:.3f} > {TH['placebo_p']}")

    # A run can be voided (append-only line {"hid", "void_run", "reason"}) when its code had a bug that made the
    # numbers meaningless. Its trials still count in the DSR; only its holdout opening is not held against the fix.
    void = {t["void_run"] for t in prev if "void_run" in t}
    opened = any(t.get("holdout_opened") and t.get("run") not in void for t in prev)
    if not why:
        if opened:
            r["holdout"] = {"note": "already opened in an earlier run: needs data newer than that run"}
            status = "candidate"
        else:
            hs = stats.sharpe_ann(hold[best_cfg], ppy) if len(hold) > 30 else float("nan")
            r["holdout"] = {"sharpe_ann": hs, "T": int(len(hold)), "from": cut}
            _log([{"hid": hid, "run": run, "holdout_opened": True}])
            status = "passed" if hs > 0 else "rejected"
            if not hs > 0: why.append(f"holdout Sharpe {hs:.2f} <= 0")
    else:
        status = "rejected"
    r["status"], r["why"] = status, why
    paths.FINDINGS.mkdir(parents=True, exist_ok=True)  # out-of-sample net series for `desk tear <hid>` (QuantStats)
    oos.rename("oos_net").to_csv(paths.FINDINGS / f"{hid}_oos.csv")
    _write(hid, hyp, _clean(r))
    return r


def _write(hid, hyp, r):
    paths.FINDINGS.mkdir(parents=True, exist_ok=True)
    (paths.FINDINGS / f"{hid}.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    o, d = r["oos"], r["dsr"]
    lines = [f"# {hid} · {hyp.get('title', '')}", "", f"Run {r['run']} UTC · status **{r['status']}**" + (f" ({'; '.join(r['why'])})" if r["why"] else ""), "",
             f"Hypothesis: {hyp.get('hypothesis', '').strip()}", "", f"Why someone pays for it: {hyp.get('rationale', '').strip()}", "",
             "| Out-of-sample, net of costs | |", "|---|---|",
             f"| Sharpe (ann.) | {o['sharpe_ann']} |", f"| Return / vol (ann.) | {o['ret_ann']} / {o['vol_ann']} |", f"| Max drawdown | {o['max_dd']} |",
             f"| Newey-West t | {o['nw_t']} |", f"| DSR ({d['n_trials']} trials) | {d['dsr']} |", f"| PBO | {r['pbo'].get('pbo')} |",
             f"| Subperiod Sharpes | {r['subperiods_sharpe']} |", f"| Bootstrap p | {r['boot_p']} |",
             f"| Placebo p | {(r['placebo'] or {}).get('p', '—')} |", f"| Holdout | {r.get('holdout', '—')} |", "",
             f"Research sample ends {r['research_end']}; best config on it: `{r['best_cfg']}`. Configs tried this run: {r["configs"]}.", ""]
    if r["notes"]:
        lines += [r["notes"], ""]
    lines += ["Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.", "", "Not investment advice."]
    (paths.FINDINGS / f"{hid}.md").write_text("\n".join(lines), encoding="utf-8")


def status():
    """Every hypothesis with its last result, after Benjamini-Hochberg over the whole family."""
    rows = []
    for f in sorted(paths.HYP.glob("*.toml")):
        hid = f.stem
        j = paths.FINDINGS / f"{hid}.json"
        r = json.loads(j.read_text(encoding="utf-8")) if j.exists() else None
        rows.append({"hid": hid, "status": r["status"] if r else "registered", "boot_p": r["boot_p"] if r else None,
                     "oos_sharpe": r["oos"]["sharpe_ann"] if r else None, "dsr": r["dsr"]["dsr"] if r else None,
                     "trials": sum(1 for t in _trials() if t["hid"] == hid and "cfg" in t)})
    tested = [r for r in rows if r["boot_p"] is not None]
    if tested:
        ok, adj = stats.bh([r["boot_p"] for r in tested], TH["fdr_q"])
        for r, k, a in zip(tested, ok, adj):
            r["fdr_adj_p"] = round(float(a), 4)
            if r["status"] == "passed":
                r["status"] = "promoted" if k else "candidate (fails FDR)"
    return rows
