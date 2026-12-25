"""Shared pieces of the oil-quant-satellite pipeline: paths, the DuckDB schema and a small JSON state file that the
terminal's engine reads. Everything runs locally and only uses free, public sources. Not investment advice."""
import datetime as dt
import json
import logging
import os
import threading
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
DB_PATH = DATA / "oil_quant.duckdb"
MODEL_PATH = DATA / "oil_lgbm_model.txt"          # WTI model, as in 04_train_model.py
STATE_PATH = DATA / "oil_state.json"               # read by collector.mjs → Commodities › OIL MODEL
PAPER_LOG = DATA / "paper_log.ndjson"              # append-only, hash-chained record of every decision and fill

INSTRUMENTS = {  # model name → (Yahoo future, Hyperliquid perp)
    "wti": ("CL=F", "xyz:CL"),
    "brent": ("BZ=F", "xyz:BRENTOIL"),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS yf_daily (sym VARCHAR, date DATE, open DOUBLE, high DOUBLE, low DOUBLE, close DOUBLE,
    volume DOUBLE, PRIMARY KEY (sym, date));
CREATE TABLE IF NOT EXISTS eia_cushing (week_end DATE PRIMARY KEY, stocks_kbbl DOUBLE, source VARCHAR);
CREATE TABLE IF NOT EXISTS hl_candles (coin VARCHAR, interval VARCHAR, t TIMESTAMP, open DOUBLE, high DOUBLE,
    low DOUBLE, close DOUBLE, volume DOUBLE, PRIMARY KEY (coin, interval, t));
CREATE TABLE IF NOT EXISTS hl_funding (coin VARCHAR, t TIMESTAMP, funding_rate DOUBLE, premium DOUBLE,
    PRIMARY KEY (coin, t));
CREATE TABLE IF NOT EXISTS hl_live (coin VARCHAR, t TIMESTAMP, mark DOUBLE, oracle DOUBLE, mid DOUBLE,
    funding_rate DOUBLE, premium DOUBLE, open_interest DOUBLE, day_volume_usd DOUBLE);
CREATE TABLE IF NOT EXISTS ais_tanker (src VARCHAR, t TIMESTAMP, mmsi BIGINT, ship_type INTEGER, lat DOUBLE,
    lon DOUBLE, sog DOUBLE, draught DOUBLE, prev_draught DOUBLE, terminal VARCHAR);
CREATE TABLE IF NOT EXISTS sar_cushing (date DATE PRIMARY KEY, shadow_index DOUBLE, scene_id VARCHAR,
    n_pixels BIGINT, threshold_db DOUBLE);
CREATE TABLE IF NOT EXISTS paper_trades (id VARCHAR PRIMARY KEY, mode VARCHAR, model VARCHAR, coin VARCHAR, day DATE,
    side VARCHAR, size_bbl DOUBLE, entry_t TIMESTAMP, entry DOUBLE, sl DOUBLE, tp DOUBLE, atr DOUBLE, margin_usd DOUBLE,
    exit_t TIMESTAMP, exit DOUBLE, reason VARCHAR, pnl_usd DOUBLE, fees_usd DOUBLE, funding_usd DOUBLE);
CREATE TABLE IF NOT EXISTS predictions (made_at TIMESTAMP, model VARCHAR, day DATE, prob_green DOUBLE,
    signal VARCHAR, features_used VARCHAR, feature_values VARCHAR, PRIMARY KEY (model, day));
"""

_lock = threading.RLock()


def log(name):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    return logging.getLogger(name)


def connect():
    """One DuckDB file for everything. A process keeps one connection; threads use con.cursor()."""
    DATA.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    for stmt in SCHEMA.split(";"):
        if stmt.strip():
            run(con, stmt)
    return con


def run(con, sql, params=None):
    """Execute and drain the result (DuckDB refuses new work on a connection with an unread result)."""
    return con.execute(sql, params or []).fetchall()


def upsert(con, table, df):
    """insert or replace a DataFrame whose columns match the table, in order."""
    if df is None or len(df) == 0:
        return 0
    con.register("_up", df)
    try:
        run(con, f"insert or replace into {table} select * from _up")
    finally:
        con.unregister("_up")
    return len(df)


def now_utc():
    return dt.datetime.now(dt.timezone.utc)


def update_state(**parts):
    """Merge `parts` into oil_state.json (atomic replace), so each module reports its own status."""
    with _lock:
        try:
            st = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            st = {}
        for k, v in parts.items():
            if isinstance(v, dict) and isinstance(st.get(k), dict):
                st[k].update(v)
            else:
                st[k] = v
        st["updated"] = now_utc().isoformat(timespec="seconds")
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = STATE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, default=str, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, STATE_PATH)
        return st


JOURNAL = DATA / "journal.ndjson"


def journal(kind, text, **data):
    """One line of the strategy's own diary (what it saw, decided and did), shown in the terminal's STRATEGY BRAIN.
    Append-only file; the last 150 lines also go to the state file."""
    row = {"t": now_utc().isoformat(timespec="seconds"), "k": kind, "x": text, **({"d": data} if data else {})}
    with _lock:
        DATA.mkdir(parents=True, exist_ok=True)
        with JOURNAL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str, separators=(",", ":")) + "\n")
        st = read_state()
        j = (st.get("journal") or [])[-149:] + [row]
    update_state(journal=j)
    return row


def read_state():
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}
