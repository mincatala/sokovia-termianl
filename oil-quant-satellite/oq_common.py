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


# ------------------------------------------------------------------ New York session (v1.2, Pau 26 Dec: trade only the NY session)
# Written without zoneinfo: Windows Python has no time-zone database unless the tzdata package is installed.
SESSION_OPEN = (9, 0)       # ET: NYMEX crude day session opens; the bot's first entry
SESSION_LAST = (14, 0)      # ET: no new entry from here on
SESSION_END = (15, 0)       # ET: everything flat (NYMEX settles 14:28-14:30; 15:00 keeps the exit on a whole 1h bar)
FREEZE_AT = (8, 55)         # ET: retrain and freeze the day's bias, after the overnight session and before the open


def _nth(year, month, weekday, n):
    """n-th weekday (Mon=0) of a month; n=-1 = the last one."""
    if n > 0:
        d = dt.date(year, month, 1)
        d += dt.timedelta(days=(weekday - d.weekday()) % 7)
        return d + dt.timedelta(weeks=n - 1)
    d = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def et_offset(t_utc):
    """Hours from UTC to New York at a UTC moment: -4 in daylight time (2nd Sunday of March 2:00 to 1st Sunday of
    November 2:00 local), otherwise -5."""
    t = t_utc.replace(tzinfo=None)
    y = t.year
    start = dt.datetime.combine(_nth(y, 3, 6, 2), dt.time(7))    # 2:00 EST = 07:00 UTC
    end = dt.datetime.combine(_nth(y, 11, 6, 1), dt.time(6))     # 2:00 EDT = 06:00 UTC
    return -4 if start <= t < end else -5


def ny_now(t_utc=None):
    t = (t_utc or now_utc()).replace(tzinfo=None)
    return t + dt.timedelta(hours=et_offset(t))


def et_to_utc(day, hm):
    """Naive UTC datetime of a New York wall-clock time on a given date."""
    local = dt.datetime.combine(day, dt.time(*hm))
    guess = local + dt.timedelta(hours=5)
    return local - dt.timedelta(hours=et_offset(guess))


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    return dt.date(y, mo, (h + l - 7 * m + 114) % 31 + 1)


def _observed(d):
    return d - dt.timedelta(days=1) if d.weekday() == 5 else d + dt.timedelta(days=1) if d.weekday() == 6 else d


def us_holidays(y):
    """Days without a regular NYMEX crude settlement (CME closed or no settlement on the US holiday)."""
    return {_observed(dt.date(y, 1, 1)), _nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - dt.timedelta(days=2),
            _nth(y, 5, 0, -1), _observed(dt.date(y, 6, 19)), _observed(dt.date(y, 7, 4)), _nth(y, 9, 0, 1),
            _nth(y, 11, 3, 4), _observed(dt.date(y, 12, 25))}


def trading_day(d):
    return d.weekday() < 5 and d not in us_holidays(d.year)


def session_day(t_utc=None):
    """The New York date of a UTC moment (the day a session trade belongs to)."""
    return ny_now(t_utc).date()


def in_session(t_utc=None, last=SESSION_LAST):
    """True between the NY open and `last` (ET) on a trading day."""
    n = ny_now(t_utc)
    return trading_day(n.date()) and dt.time(*SESSION_OPEN) <= n.time() < dt.time(*last)
