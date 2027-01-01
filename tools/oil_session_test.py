"""Offline check of the oil bot's New York session rules (v1.2): no network, a copy of oil-quant-satellite in a temp
folder, synthetic Hyperliquid candles. Run: python tools/oil_session_test.py"""
import datetime as dt
import importlib
import shutil
import sys
import tempfile
from pathlib import Path

src = Path(__file__).resolve().parent.parent / "oil-quant-satellite"
tmp = Path(tempfile.mkdtemp()) / "oil"
shutil.copytree(src, tmp, ignore=shutil.ignore_patterns("data", "__pycache__"))
sys.path.insert(0, str(tmp))
import pandas as pd
oq = importlib.import_module("oq_common")
M5 = importlib.import_module("05_hyperliquid_bot")
M4 = importlib.import_module("04_train_model")

CLOCK = [dt.datetime(2026, 12, 28, 13, 0, tzinfo=dt.timezone.utc)]
for m in (oq, M5, M4):
    m.now_utc = lambda: CLOCK[0]
con = oq.connect()

# 30 daily candles (ATR) and 1h candles for both oils around Mon 28 Dec 2026 (EST: 09:00 ET = 14:00 UTC)
rows = []
for coin, base in (("xyz:CL", 80.0), ("xyz:BRENTOIL", 88.0)):
    for i in range(30):
        d = pd.Timestamp("2026-11-28") + pd.Timedelta(days=i)
        rows.append((coin, "1d", d, base, base + 1, base - 1, base, 1e5))
    for h in range(0, 24 * 4):
        t = pd.Timestamp("2026-12-26") + pd.Timedelta(hours=h)
        rows.append((coin, "1h", t, base, base + 0.05, base - 0.05, base, 1e3))
con.executemany("insert or replace into hl_candles values (?,?,?,?,?,?,?,?)", rows)
for model in ("wti", "brent"):
    con.execute("insert into predictions values (?,?,?,?,?,?,?)", [dt.datetime(2026, 12, 28, 13, 56), model, "2026-12-28", 0.7, "LONG", "x", "{}"])
mids = {"xyz:CL": 80.0, "xyz:BRENTOIL": 88.0}

def at(h, m=0):
    CLOCK[0] = dt.datetime(2026, 12, 28, h, m, tzinfo=dt.timezone.utc)

ok = True
def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok &= bool(cond)

# freeze window
check("freeze open 13:56 UTC (08:56 ET)", M4.freeze_open(dt.date(2026, 12, 28), dt.datetime(2026, 12, 28, 13, 56)))
check("freeze closed 14:01 UTC (09:01 ET)", not M4.freeze_open(dt.date(2026, 12, 28), dt.datetime(2026, 12, 28, 14, 1)))
check("no freeze on Christmas", not M4.freeze_open(dt.date(2026, 12, 25), dt.datetime(2026, 12, 25, 13, 56)))
check("summer freeze 12:56 UTC (08:56 EDT)", M4.freeze_open(dt.date(2027, 7, 1), dt.datetime(2027, 7, 1, 12, 56)))

at(13, 30)                     # 08:30 ET: before the open
M5.tick(con, mids)
check("no entry before 09:00 ET", len(M5.open_trades(con)) == 0)
at(14, 1)                      # 09:01 ET
M5.BOOKS = {"retail"}          # default since 26 Dec: original and variant retired
M5.tick(con, mids)
M5.tick_v2(con, mids)
check("retired books open nothing by default", len(M5.open_trades(con, "*")) == 0)
M5.BOOKS = {"original", "variant", "retail"}   # the rest of the test checks their rules (OIL_BOOKS turns them back on)
M5.tick(con, mids)
check("entries at the open (2 books' original: WTI + Brent)", len(M5.open_trades(con)) == 2)
at(19, 30)                     # 14:30 ET: still open
M5.tick(con, mids)
check("still open at 14:30 ET", len(M5.open_trades(con)) == 2)
at(20, 0)                      # 15:00 ET
M5.tick(con, mids)
check("flat at 15:00 ET", len(M5.open_trades(con)) == 0)
r = con.execute("select distinct reason from paper_trades").fetchall()
check("reason = session end", r == [("session end",)])

# catch-up: an entry at 09:01 ET, PC off until the next morning → closed at the 15:00 ET bar's open
con.execute("delete from paper_trades")
for model in ("wti", "brent"):
    con.execute("delete from predictions where model=?", [model])
    con.execute("insert into predictions values (?,?,?,?,?,?,?)", [dt.datetime(2026, 12, 28, 13, 56), model, "2026-12-28", 0.7, "LONG", "x", "{}"])
at(14, 1)
M5.tick(con, mids)
at(23, 59)
con.execute("update hl_candles set open = 81.5 where coin='xyz:CL' and interval='1h' and t = ?", [pd.Timestamp("2026-12-28 20:00")])
at(8, 0); CLOCK[0] = dt.datetime(2026, 12, 29, 8, 0, tzinfo=dt.timezone.utc)
M5.catch_up(con, pd.Timestamp("2026-12-28 14:30"))
x = con.execute("select exit, exit_t, reason from paper_trades where model='wti' and mode='paper'").fetchall()
check("replayed exit at 15:00 ET bar open", x and abs(x[0][0] - 81.5) < 1e-9 and x[0][1] == dt.datetime(2026, 12, 28, 20, 0) and x[0][2].startswith("session end"))

# weekend: Saturday 2 Jan 2027 14:30 UTC, a prediction row present → no entry
con.execute("delete from paper_trades")
con.execute("insert or replace into predictions values (?,?,?,?,?,?,?)", [dt.datetime(2027, 1, 2, 13, 56), "wti", "2027-01-02", 0.7, "LONG", "x", "{}"])
CLOCK[0] = dt.datetime(2027, 1, 2, 14, 30, tzinfo=dt.timezone.utc)
M5.tick(con, mids)
check("no trade on Saturday", len(M5.open_trades(con)) == 0)

# v3 retail: rising CL=F (longs only), 5m bars from 09:00 ET Mon 28 Dec drifting up, then a bar back to VWAP
con.execute("delete from paper_trades")
for i in range(60):
    con.execute("insert or replace into yf_daily values (?,?,?,?,?,?,?)", ["CL=F", dt.date(2026, 10, 20) + dt.timedelta(days=i), 70 + i * 0.1, 0, 0, 70 + i * 0.1, 0])
t0 = pd.Timestamp("2026-12-28 14:00")
bars5 = []
for k in range(14):                 # 09:00-10:10 ET: 80.0 → 80.65 climbing
    c = 80.0 + 0.05 * k
    bars5.append(("xyz:CL", "5m", t0 + pd.Timedelta(minutes=5 * k), c - 0.02, c + 0.03, c - 0.03, c, 100.0))
pull = 80.25                        # bar 14 (10:10-10:15 ET) dips through the VWAP (~80.33)
bars5.append(("xyz:CL", "5m", t0 + pd.Timedelta(minutes=70), 80.6, 80.62, pull, 80.4, 100.0))
con.executemany("insert or replace into hl_candles values (?,?,?,?,?,?,?,?)", bars5)
CLOCK[0] = dt.datetime(2026, 12, 28, 15, 16, tzinfo=dt.timezone.utc)      # 10:16 ET, bar 14 finished
st = M5.tick_v3(con, {"xyz:CL": 80.4})
tr = con.execute("select side, size_bbl, sl, entry from paper_trades where mode='v3-retail'").fetchall()
check("retail enters long on the VWAP pullback with the trend", len(tr) == 1 and tr[0][0] == "LONG")
check("retail risk = 0.5 % of 200 USDC at the stop", tr and abs((tr[0][3] - tr[0][2]) * tr[0][1] - 1.0) < 0.01)
x = con.execute("select entry, sl, tp, atr from paper_trades where mode='v3-retail'").fetchone()
check("retail stop and target = 0.18 x daily ATR (excursions)", abs(x[0] - x[1] - 0.18 * x[3]) < 1e-6 and abs(x[2] - x[0] - 0.18 * x[3]) < 1e-6)
M5.tick_v3(con, {"xyz:CL": 80.4})
check("one retail trade a day", con.execute("select count(*) from paper_trades where mode='v3-retail'").fetchone()[0] == 1)
CLOCK[0] = dt.datetime(2026, 12, 28, 20, 0, tzinfo=dt.timezone.utc)
M5.tick(con, {"xyz:CL": 80.42, "xyz:BRENTOIL": 88.0})
check("retail flat at 15:00 ET", con.execute("select reason from paper_trades where mode='v3-retail'").fetchone()[0] == "session end")
CLOCK[0] = dt.datetime(2026, 12, 30, 15, 30, tzinfo=dt.timezone.utc)      # Wednesday 10:30 ET: EIA hour
st = M5.tick_v3(con, {"xyz:CL": 80.4})
check("no retail entry in the EIA hour", st.get("why") == "EIA hour")

# a stop jumped over fills at the price seen (market order), not at the stop level; catch-up on 5m bars does the same
class _T: pass
t = _T(); t.side, t.sl, t.tp, t.day, t.entry_t = "LONG", 79.9, 80.2, "2026-12-28", pd.Timestamp("2026-12-28 15:01")
bars = pd.DataFrame({"t": [pd.Timestamp("2026-12-28 15:00"), pd.Timestamp("2026-12-28 15:05")], "open": [80.0, 79.7],
                     "high": [80.1, 79.8], "low": [79.95, 79.6], "close": [80.0, 79.7]})
x = M5._walk(t, bars, pd.Timedelta(minutes=5))
check("catch-up: 5m bar opening past the stop fills at its open", x and x[2] == "stop" and abs(x[1] - 79.7) < 1e-9)

# forward record: a v1.2 prediction is scored on its session (open of the 09:00 ET bar → close of the 14:00 ET bar)
RP = importlib.import_module("run_paper")
RP.now_utc = lambda: CLOCK[0]
con.execute("update hl_candles set open = 80.0 where coin='xyz:CL' and interval='1h' and t = ?", [pd.Timestamp("2026-12-28 14:00")])
con.execute("update hl_candles set close = 80.8 where coin='xyz:CL' and interval='1h' and t = ?", [pd.Timestamp("2026-12-28 19:00")])
CLOCK[0] = dt.datetime(2026, 12, 29, 8, 0, tzinfo=dt.timezone.utc)
rec = RP.record(con)
w = [r for r in rec["wti"]["last"] if r["day"] == "2026-12-28"]
check("record scores 28 Dec on the session (+1 %)", w and w[0]["on"] == "session" and abs(w[0]["ret"] - 0.01) < 1e-6)
con.close()
shutil.rmtree(tmp.parent, ignore_errors=True)
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
