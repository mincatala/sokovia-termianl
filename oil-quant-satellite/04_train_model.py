"""Module 4 · the model (Pau's 04_train_model.py, kept as written) plus the daily paper prediction.

master_features is built here from the tables the other modules fill, one row per UTC day (Hyperliquid trades 24/7):
  open/high/low/close_wti   Hyperliquid xyz:CL daily candle (UTC); CL=F from yfinance before xyz:CL existed
  close_rb, close_ho, close_dxy   yfinance, last close known that day (weekends carry Friday's)
  cushing_shadow_index      03_satellite_sar.py (last scene known that day)
  north_sea_draught_delta   02_ais_collector.py: sum of draught changes (m) of tankers at oil terminals that day
  hl_funding_rate           mean hourly funding of xyz:CL that day
Brent runs the same model on xyz:BRENTOIL / BZ=F.

Features follow the original code exactly (crack 3:2:1, changes, shift(1), dropna). A feature with fewer than
MIN_ROWS days of data (the satellite and AIS series start the day the collectors start) is left out until it has
them, and the state says so: from day one the model runs on what exists and grows into the full six.

Run alone: python 04_train_model.py. Not investment advice."""
import datetime as dt
import hashlib
import json
import sys

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score

from oq_common import (DATA, FREEZE_AT, INSTRUMENTS, MODEL_PATH, PAPER_LOG, SESSION_OPEN, connect, et_to_utc, journal, log,
                       now_utc, run, session_day, trading_day, update_state)

L = log("04_train_model")
FEATURES = ['crack_change_1d', 'dxy_change_1d', 'wti_prev_return', 'shadow_delta', 'draught_ma3', 'hl_funding_rate']
MIN_ROWS = 60
HIGH, LOW = 0.60, 0.40
# v1.2 (Pau, 26 Dec): the bias is frozen for the New York session, between 08:55 ET and the 09:00 ET open of a NYMEX
# trading day. A run outside that window (PC switched on later) shows a preview that never counts.


def _q(con, sql, params=None):
    return con.execute(sql, params or []).df()


def master_features(con, model="wti", today=None):
    today = today or now_utc().date()
    yf_sym, coin = INSTRUMENTS[model]
    hlc = _q(con, "select cast(t as date) as date, open, high, low, close from hl_candles where coin=? and interval='1d' order by t", [coin])
    yfp = _q(con, "select date, open, high, low, close from yf_daily where sym=? order by date", [yf_sym])
    px = pd.concat([yfp[~yfp.date.isin(set(hlc.date))] if len(hlc) else yfp, hlc]).sort_values("date")
    px = px[(px.open > 0) & (px.close > 0)]
    df = px.rename(columns={"open": "open_wti", "high": "high_wti", "low": "low_wti", "close": "close_wti"})
    df["date"] = pd.to_datetime(df.date)
    days = pd.DataFrame({"date": pd.date_range(df.date.min(), pd.Timestamp(today), freq="D")})
    df = days.merge(df, on="date", how="left")
    for s, col in (("RB=F", "close_rb"), ("HO=F", "close_ho"), ("DX-Y.NYB", "close_dxy")):
        y = _q(con, "select date, close from yf_daily where sym=? order by date", [s])
        y["date"] = pd.to_datetime(y.date)
        df = df.merge(y.rename(columns={"close": col}), on="date", how="left")
        df[col] = df[col].ffill(limit=4)
    sar = _q(con, "select date, shadow_index from sar_cushing order by date")
    sar["date"] = pd.to_datetime(sar.date)
    df = df.merge(sar.rename(columns={"shadow_index": "cushing_shadow_index"}), on="date", how="left")
    df["cushing_shadow_index"] = df.cushing_shadow_index.ffill()
    ais = _q(con, """select cast(t as date) as date,
                        sum(case when prev_draught is not null and terminal is not null then draught - prev_draught else 0 end) as d,
                        count(*) as n
                     from ais_tanker group by 1""")
    ais["date"] = pd.to_datetime(ais.date)
    df = df.merge(ais.rename(columns={"d": "north_sea_draught_delta"})[["date", "north_sea_draught_delta"]], on="date", how="left")
    fund = _q(con, "select cast(t as date) as date, avg(funding_rate) as f from hl_funding where coin=? group by 1", [coin])
    fund["date"] = pd.to_datetime(fund.date)
    df = df.merge(fund.rename(columns={"f": "hl_funding_rate"}), on="date", how="left")
    return df.sort_values("date").reset_index(drop=True)


def engineer(df):
    """Section 2-3 of the original code, unchanged."""
    df = df.copy()
    df['crack_spread'] = (2 * df['close_rb'] * 42 + df['close_ho'] * 42 - 3 * df['close_wti']) / 3
    df['crack_change_1d'] = df['crack_spread'].pct_change(1, fill_method=None)
    df['dxy_change_1d'] = df['close_dxy'].pct_change(1, fill_method=None)
    df['wti_prev_return'] = df['close_wti'].pct_change(1, fill_method=None)
    df['shadow_delta'] = df['cushing_shadow_index'].diff(1)
    df['draught_ma3'] = df['north_sea_draught_delta'].rolling(3).mean()
    df['target'] = (df['close_wti'] > df['open_wti']).astype(int)
    df.loc[df.close_wti.isna() | df.open_wti.isna(), 'target'] = np.nan
    df[FEATURES] = df[FEATURES].shift(1)
    return df


def new_model():
    return lgb.LGBMClassifier(n_estimators=150, learning_rate=0.03, max_depth=4, num_leaves=15, subsample=0.8,
                              random_state=42, verbose=-1)


def train(con, model="wti", today=None):
    today = today or now_utc().date()
    full = engineer(master_features(con, model, today))
    hist = full[full.date < pd.Timestamp(today)]               # today's candle is still open
    active = [f for f in FEATURES if hist[f].notna().sum() >= MIN_ROWS]
    waiting = {f: int(hist[f].notna().sum()) for f in FEATURES if f not in active}
    df = hist.dropna(subset=active + ['target']).reset_index(drop=True)
    X, y = df[active], df['target'].astype(int)

    tscv = TimeSeriesSplit(n_splits=5)
    precisions, n_sig = [], 0
    m = new_model()
    for train_idx, test_idx in tscv.split(X):
        m.fit(X.iloc[train_idx], y.iloc[train_idx])
        probs = m.predict_proba(X.iloc[test_idx])[:, 1]
        mask = (probs > HIGH) | (probs < LOW)
        preds = (probs[mask] > 0.50).astype(int)
        if len(preds) > 0:
            precisions.append(accuracy_score(y.iloc[test_idx][mask], preds))
            n_sig += len(preds)
    winrate = float(np.mean(precisions)) if precisions else None
    print(f"[{model}] Winrate medio en señales de alta convicción (>60%): {winrate:.2%}" if winrate is not None else f"[{model}] sin señales")

    m = new_model().fit(X, y)
    path = MODEL_PATH if model == "wti" else DATA / f"oil_lgbm_model_{model}.txt"
    m.booster_.save_model(str(path))

    row = full[full.date == pd.Timestamp(today)]
    x = row[active] if len(row) else None
    prob = float(m.predict_proba(x)[:, 1][0]) if x is not None and x.notna().all(axis=1).all() else None
    why = None
    if prob is not None:   # LightGBM's own attribution (log-odds per feature, Shapley values of the trees)
        c = m.booster_.predict(x.to_numpy(), pred_contrib=True)[0]
        why = {"base": float(c[-1]), **{f: float(v) for f, v in zip(active, c[:-1])}}
    sig = None if prob is None else ("LONG" if prob > HIGH else "SHORT" if prob < LOW else "FLAT")
    info = {"rows": int(len(df)), "from": str(df.date.min().date()) if len(df) else None, "features": active, "waiting": waiting,
            "cv_winrate": winrate, "cv_signals": n_sig, "base_green": float(y.mean()) if len(y) else None,
            "trained": now_utc().isoformat(timespec="seconds"), "day": str(today), "prob": prob, "signal": sig, "why": why,
            "x": {k: (None if pd.isna(v) else float(v)) for k, v in (x.iloc[0].items() if x is not None else [])}}
    return info


def chain_append(row):
    """Append to paper_log.ndjson with a hash chain (h = sha256(previous h + row)): editing history breaks it."""
    prev = ""
    if PAPER_LOG.exists():
        lines = [l for l in PAPER_LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
        prev = json.loads(lines[-1])["h"] if lines else ""
    row = dict(row, wrote=now_utc().isoformat(timespec="seconds"))
    body = json.dumps(row, sort_keys=True, separators=(",", ":"), default=str)
    row["h"] = hashlib.sha256((prev + body).encode()).hexdigest()[:16]
    with PAPER_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, separators=(",", ":"), default=str) + "\n")
    return row


def freeze_open(today=None, now=None):
    """True inside the freeze window of a trading day (08:55-09:00 ET)."""
    today = today or session_day()
    now = (now or now_utc()).replace(tzinfo=None)
    return trading_day(today) and et_to_utc(today, FREEZE_AT) <= now < et_to_utc(today, SESSION_OPEN)


def predict_day(con, today=None):
    """Train both models and freeze the New York session's prediction once (the first run in the window wins)."""
    today = today or session_day()
    out = {}
    for model in INSTRUMENTS:
        try:
            info = train(con, model, today)
        except Exception as e:
            L.warning("train %s: %s", model, e)
            out[model] = {"error": str(e)[:200]}
            continue
        out[model] = info
        done = run(con, "select prob_green, signal from predictions where model=? and day=?", [model, str(today)])
        if done:
            info["prob"], info["signal"], info["frozen"] = done[0][0], done[0][1], True
        elif info["prob"] is not None and not freeze_open(today):
            info["frozen"], info["preview"] = False, True   # outside 08:55-09:00 ET of a trading day: never counts
        elif info["prob"] is not None:
            run(con, "insert into predictions values (?,?,?,?,?,?,?)", [now_utc().replace(tzinfo=None), model, str(today), info["prob"],
                                                                        info["signal"], ",".join(info["features"]), json.dumps(info["x"])])
            chain_append({"kind": "prediction", "model": model, "day": str(today), "prob": info["prob"], "signal": info["signal"],
                          "features": info["features"], "x": info["x"]})
            info["frozen"] = True
            w = info.get("why") or {}
            nm = {"crack_change_1d": "crack spread", "dxy_change_1d": "dollar", "wti_prev_return": "WTI yesterday",
                  "shadow_delta": "Cushing shadows", "draught_ma3": "tanker draught", "hl_funding_rate": "HL funding"}
            top = sorted(((k, v) for k, v in w.items() if k != "base"), key=lambda kv: -abs(kv[1]))[:2]
            journal("predict", f"{model.upper()} {str(today)}: P(green) {info['prob']:.1%} → {info['signal']}. Biggest pushes: "
                    + ", ".join(f"{nm.get(k, k)} {'up' if v > 0 else 'down'}" for k, v in top) + f". Model on {info['rows']} days, {len(info['features'])} of 6 inputs.",
                    model=model, prob=info["prob"], signal=info["signal"])
    update_state(model=out)
    return out


if __name__ == "__main__":
    r = predict_day(connect())
    for k, v in r.items():
        print(k, json.dumps({a: v.get(a) for a in ("rows", "from", "features", "waiting", "cv_winrate", "prob", "signal")}, default=str))
