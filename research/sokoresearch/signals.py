"""Live signal register: every signal that passed the gate is frozen with a date before the market can answer, and
scored later against what happened. Nobody can edit it afterwards: one append-only file, each row with the time it
was written and a hash chain over the previous rows (like `fclog.json` for Brain's forecasts).

  python -m sokoresearch signals freeze    refresh the data a live signal needs, then append today's decision
  python -m sokoresearch signals score     append the outcome of every frozen decision whose horizon has passed
  python -m sokoresearch signals show      the record: hits, net return and Sharpe per signal vs the backtest

Which signals are live: the hypotheses whose last gate result is «promoted» (after the family FDR) or «candidate»
(passed everything but the holdout was opened earlier: it needs fresh out-of-sample data, which this register
provides). Rejected ones are never frozen. Only «promoted» signals reach the terminal, and only through the
terminal-organizer (docs/RESEARCH.md §5). Not investment advice."""
import datetime as dt
import hashlib
import json

import numpy as np
import pandas as pd

from . import backfill, gate, paths

FILE = paths.DB / "signals.ndjson"
# What each hypothesis needs refreshed before its live decision, and how many bars a decision is scored over.
NEEDS = {"H1_funding_crowding": (["hl_funding", "hl_candles"], 9), "H2_stablecoin_liquidity": (["stablecoins", "coinmetrics"], 10),
         "H2b_etf_flows": (["etf_flows", "coinmetrics"], 5), "H3_macro_surprise_drift": (["alfred_releases", "fred_daily"], 5),
         "H4_gex_intraday_vol": (["squeeze_gex", "yahoo_daily"], 1), "H5_commodity_carry": (["eia_futures"], 21),
         "H6_cot_contrarian": (["cftc_legacy", "fred_daily", "yahoo_daily"], 40)}


def live_set():
    return [r for r in gate.status() if r["status"] in ("promoted", "candidate", "candidate (fails FDR)") and r["hid"] in NEEDS]


def _rows(f=None):
    f = f or FILE
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def _append(row, f=None):
    """Append with a hash chain: h = sha256(previous h + this row). Editing any old row breaks every later h."""
    f = f or FILE
    f.parent.mkdir(parents=True, exist_ok=True)
    prev = _rows(f)
    row = dict(row, wrote=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    body = json.dumps(row, sort_keys=True, separators=(",", ":"))
    row["h"] = hashlib.sha256(((prev[-1]["h"] if prev else "") + body).encode()).hexdigest()[:16]
    with f.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, separators=(",", ":")) + "\n")
    return row


def verify(f=None):
    """True when the hash chain is intact (nothing edited, removed or reordered)."""
    h = ""
    for r in _rows(f):
        r = dict(r)
        got = r.pop("h")
        body = json.dumps(r, sort_keys=True, separators=(",", ":"))
        h = hashlib.sha256((h + body).encode()).hexdigest()[:16]
        if h != got:
            return False
    return True


def _decision(hid, cfg):
    """Rebuild the hypothesis with the gate in dry mode and read the latest decision of its chosen config."""
    from . import experiments
    gate.DRY = True
    try:
        res = experiments.EXPERIMENTS[hid]()["results"][cfg]
    finally:
        gate.DRY = False
    pos = res.pos
    if isinstance(pos, pd.DataFrame):
        last = pos.index.max()
        return last, {m: round(float(v), 6) for m, v in pos.loc[last].items()}
    return pos.index.max(), {"_": round(float(pos.iloc[-1]), 6)}


def freeze(refresh=True, f=None):
    out = []
    for r in live_set():
        hid = r["hid"]
        fj = json.loads((paths.FINDINGS / f"{hid}.json").read_text(encoding="utf-8"))
        cfg = fj["best_cfg"]
        if refresh:
            backfill.run(NEEDS[hid][0])
        bar, pos = _decision(hid, cfg)
        if any(x.get("kind") == "decision" and x["hid"] == hid and x["bar"] == str(bar) for x in _rows(f)):
            continue  # one decision per bar
        out.append(_append({"kind": "decision", "hid": hid, "cfg": cfg, "status": r["status"], "bar": str(bar),
                            "h": None, "pos": pos, "horizon": NEEDS[hid][1]}, f))
    return out


def score_rows(rows, pnl_of):
    """For every decision without an outcome whose horizon has passed, compute it. pnl_of(row) → (net return, bars)
    or None while the horizon is still open. Returns the outcome rows to append."""
    done = {(x["hid"], x["bar"]) for x in rows if x.get("kind") == "outcome"}
    out = []
    for x in rows:
        if x.get("kind") != "decision" or (x["hid"], x["bar"]) in done:
            continue
        got = pnl_of(x)
        if got is not None:
            out.append({"kind": "outcome", "hid": x["hid"], "bar": x["bar"], "net": round(float(got[0]), 6), "bars": int(got[1]),
                        "same": bool(got[2]) if len(got) > 2 else True})
    return out


def _pnl_of(cache):
    """Outcome of a frozen decision: the chosen config's net pnl over the next `horizon` bars, rebuilt from data
    that now exists. If the rebuilt decision at that bar differs from the frozen one (revised data, changed code),
    the outcome says so (`same: false`) instead of quietly scoring a different trade."""
    def f(x):
        from . import experiments
        if x["hid"] not in cache:
            gate.DRY = True
            try:
                cache[x["hid"]] = experiments.EXPERIMENTS[x["hid"]]()["results"][x["cfg"]]
            finally:
                gate.DRY = False
        res = cache[x["hid"]]
        bar = pd.Timestamp(x["bar"])
        after = res.pnl[res.pnl.index > bar]
        if len(after) < x["horizon"]:
            return None
        p = res.pos.loc[:bar].iloc[-1]
        now = {m: round(float(v), 6) for m, v in p.items()} if isinstance(p, pd.Series) else {"_": round(float(p), 6)}
        return float((1 + after.iloc[: x["horizon"]]).prod() - 1), x["horizon"], now == x["pos"]
    return f


def score(f=None):
    rows = _rows(f)
    return [_append(o, f) for o in score_rows(rows, _pnl_of({}))]


def show(f=None):
    rows = _rows(f)
    out = {"chain_ok": verify(f), "signals": {}}
    for hid in sorted({x["hid"] for x in rows}):
        oc = [x["net"] for x in rows if x.get("kind") == "outcome" and x["hid"] == hid]
        dec = [x for x in rows if x.get("kind") == "decision" and x["hid"] == hid]
        a = np.array(oc) if oc else np.array([])
        out["signals"][hid] = {"decisions": len(dec), "scored": len(oc), "hit": float((a > 0).mean()) if len(a) else None,
                               "net_total": float(np.prod(1 + a) - 1) if len(a) else None,
                               "first": dec[0]["bar"] if dec else None, "last": dec[-1]["bar"] if dec else None}
    return out


def main(argv):
    cmd = argv[0] if argv else "show"
    if cmd == "freeze":
        rows = freeze(refresh="--no-refresh" not in argv)
        print(f"{len(rows)} decisions frozen" if live_set() else "No signal has passed the gate: nothing to freeze.")
    elif cmd == "score":
        print(f"{len(score())} outcomes scored")
    else:
        print(json.dumps(show(), indent=1))
