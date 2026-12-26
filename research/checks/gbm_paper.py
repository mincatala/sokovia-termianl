"""Paper tracker for HB10 (gradient boosting swing on 6 crypto perps). REJECTED by the gate: paper only.

Frozen model = the one the gate tested (trained once on labels ending before 2024-01-01, Binance data).
Each run: daily candles and funding from Hyperliquid's public API, the same 13 features, a forecast of the next
5 days per coin, and target weights (40 % vol each, cap 2x, book = 1/6 per coin) for the long/short (LS) and
long/flat (LF) versions. Rebalance days are every 5 days from 2026-12-26; on other days the last frozen targets
stand. Every run appends one line to an append-only log; past lines are never rewritten. Not investment advice.

  SOKO_DB=<db> python research/checks/gbm_paper.py            # print today and append to the log
  python research/checks/gbm_paper.py --score                  # paper P&L of the frozen decisions so far
Model file and log live outside the repo: $HB10_DIR (default /mnt/project-files/research-hist/hb10_paper).
"""
import json, os, subprocess, sys, time, pathlib
import numpy as np, pandas as pd

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
DIR = pathlib.Path(os.environ.get("HB10_DIR", "/mnt/project-files/research-hist/hb10_paper"))
COINS = {"BTCUSDT": "BTC", "ETHUSDT": "ETH", "SOLUSDT": "SOL", "XRPUSDT": "XRP", "BNBUSDT": "BNB", "DOGEUSDT": "DOGE"}
ANCHOR = pd.Timestamp("2026-12-26", tz="UTC")
COST_BPS = {"BTCUSDT": 7.0}


def hl(body):
    out = subprocess.run(["curl", "-s", "--max-time", "30", "-X", "POST", "https://api.hyperliquid.xyz/info",
                          "-H", "content-type: application/json", "-d", json.dumps(body)], capture_output=True, text=True)
    return json.loads(out.stdout)


def model():
    import joblib
    f = DIR / "hb10_gbm.joblib"
    if f.exists():
        return joblib.load(f)
    from sokoresearch import btcintra as B   # needs SOKO_DB with the research-hist Binance files
    _, m = B.gbm_forecasts(B.daily_perps())
    DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(m, f)
    return m


def live_panel(days=420):
    now = int(time.time() * 1000)
    start = now - days * 86400_000
    P = {}
    for s, c in COINS.items():
        k = pd.DataFrame(hl({"type": "candleSnapshot", "req": {"coin": c, "interval": "1d", "startTime": start, "endTime": now}}))
        k["d"] = pd.to_datetime(k.t, unit="ms", utc=True)
        k = k[k["T"] < now]                       # completed days only
        close = k.set_index("d").c.astype(float)
        fr, t0 = [], now - 10 * 86400_000
        while True:                               # funding, paged forward
            page = hl({"type": "fundingHistory", "coin": c, "startTime": t0})
            if not page:
                break
            fr += page
            if len(page) < 500:
                break
            t0 = page[-1]["time"] + 1
        f = pd.DataFrame(fr)
        f = (f.assign(d=pd.to_datetime(f.time, unit="ms", utc=True).dt.floor("D"), r=f.fundingRate.astype(float))
               .groupby("d").r.sum()) if len(f) else pd.Series(dtype=float)
        P[s] = (close, f.reindex(close.index).fillna(0.0))
    return P


def targets(P, m):
    from sokoresearch import btcintra as B
    X = B.swing_panel(P)
    day = max(c.index[-1] for c, _ in P.values())
    rows = {}
    for s, (c, _) in P.items():
        x = X[(X.coin == s)].loc[[day], B.GBM_FEATS]
        pred = float(m.predict(x.to_numpy())[0]) if x.notna().all(axis=1).iloc[0] else float("nan")
        cb = COST_BPS.get(s, 8.0) * 2 / 1e4
        sig = float(np.sign(pred) * (abs(pred) > cb)) if pred == pred else 0.0
        vol = float(np.log(c).diff().rolling(60, min_periods=40).std().iloc[-1] * np.sqrt(365))
        size = min(0.4 / vol, 2.0)
        rows[s] = dict(close=float(c.iloc[-1]), pred_5d=round(pred, 5), vol=round(vol, 3),
                       LS=round(sig * size / 6, 4), LF=round(max(sig, 0) * size / 6, 4))
    return day, rows


def run():
    m = model()
    P = live_panel()
    day, rows = targets(P, m)
    rebalance = ((day.normalize() - ANCHOR).days % 5 == 0) and day >= ANCHOR
    log = DIR / "hb10_paper.ndjson"
    DIR.mkdir(parents=True, exist_ok=True)
    seen = {json.loads(l)["day"] for l in log.read_text().splitlines()} if log.exists() else set()
    rec = dict(day=str(day.date()), tk=pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"), rebalance=bool(rebalance),
               src="hyperliquid", coins=rows)
    print(f"HB10 paper · close of {day.date()} UTC · {'REBALANCE: these targets are frozen for 5 days' if rebalance else 'not a rebalance day: last frozen targets stand'}")
    print(pd.DataFrame(rows).T.to_string())
    print("Weights are fractions of the book (LS = long/short, LF = long/flat). Paper only, not investment advice.")
    if str(day.date()) not in seen:
        with log.open("a") as f:
            f.write(json.dumps(rec) + "\n")


def score():
    log = DIR / "hb10_paper.ndjson"
    L = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    R = [r for r in L if r["rebalance"]]
    if len(R) < 2:
        print("Not enough frozen rebalances yet:", len(R)); return
    P = live_panel(days=30 + 5 * len(R))
    out = []
    for a, b in zip(R, R[1:] + [None]):
        d0 = pd.Timestamp(a["day"], tz="UTC")
        d1 = pd.Timestamp(b["day"], tz="UTC") if b else max(c.index[-1] for c, _ in P.values())
        for k in ("LS", "LF"):
            pnl = 0.0
            for s, (c, f) in P.items():   # enter at the next close after the decision, like the backtest (delay 1)
                w = a["coins"][s][k]
                seg = c[(c.index > d0) & (c.index <= d1 + pd.Timedelta(days=1))]
                if len(seg) < 2 or w == 0:
                    continue
                pnl += w * (seg.iloc[-1] / seg.iloc[0] - 1) - abs(w) * COST_BPS.get(s, 8.0) / 1e4 \
                       - w * f[(f.index > seg.index[0]) & (f.index <= seg.index[-1])].sum()
            out.append(dict(from_=a["day"], to=str(d1.date()), version=k, pnl=round(pnl, 5)))
    T = pd.DataFrame(out)
    print(T.pivot(index="from_", columns="version", values="pnl"))
    print(T.groupby("version").pnl.apply(lambda x: (1 + x).prod() - 1).rename("cumulative"))


if __name__ == "__main__":
    score() if "--score" in sys.argv else run()
