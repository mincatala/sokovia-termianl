"""Module 1 · market data into DuckDB (data/processed/oil_quant.duckdb).

  * yfinance daily OHLC: CL=F, BZ=F, RB=F, HO=F, DX-Y.NYB (full history on the first run, then the last month).
  * EIA weekly Cushing crude stocks: the open EIA API v2 when EIA_API_KEY is set (the engine passes the free key
    you saved in the terminal's Sources form), otherwise EIA's public history page (no key).
  * Hyperliquid /info (https://api.hyperliquid.xyz/info), markets xyz:CL and xyz:BRENTOIL: historical and live
    prices (1d and 1h candles), funding history and a live snapshot (mark, oracle, funding, premium, OI). Hyperliquid
    trades 24/7, so these are the prices the model and the paper bot use for the oil day (UTC).

Run alone: python 01_market_data.py [--full]. Not investment advice."""
import io
import os
import re
import sys
import time

import pandas as pd
import requests

from oq_common import INSTRUMENTS, connect, log, now_utc, run, update_state, upsert

L = log("01_market_data")
YF_SYMBOLS = ["CL=F", "BZ=F", "RB=F", "HO=F", "DX-Y.NYB"]
HL_URL = "https://api.hyperliquid.xyz/info"
HL_COINS = [v[1] for v in INSTRUMENTS.values()]
DXY_LEGS = {"xyz:EUR": -0.576, "xyz:JPY": 0.136, "xyz:GBP": -0.119}   # DXY weights of the legs Hyperliquid lists (xyz:DXY is delisted)
CHART_COINS = HL_COINS + list(DXY_LEGS)   # the dollar on Hyperliquid, for the terminal's chart only (not a model input)
EIA_SERIES = "W_EPC0_SAX_YCUOK_MBBL"   # Cushing, OK ending stocks of crude oil excluding SPR, thousand barrels
UA = {"User-Agent": "oil-quant-satellite/1.0"}
UA_CURL = {"User-Agent": "curl/8.5.0"}   # EIA's pages answer curl's default agent only
UA_WEB = {"User-Agent": "Mozilla/5.0 (oil-quant-satellite)"}


def _retry(fn, what, tries=4):
    for a in range(tries):
        try:
            return fn()
        except Exception as e:  # network errors: back off, then give up on this source only
            if a == tries - 1:
                L.warning("%s failed: %s", what, e)
                return None
            time.sleep(2 * 2 ** a)


# ------------------------------------------------------------------ yfinance
def _yf(s, period):
    import yfinance as yf
    df = yf.download(s, period=period, interval="1d", auto_adjust=False, progress=False, threads=False)
    if df is None or df.empty:
        raise ValueError("empty")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.reset_index().rename(columns=str.lower)
    return df[["date", "open", "high", "low", "close", "volume"]]


def _yahoo_chart(s, period):
    """Same data straight from Yahoo's chart endpoint, used when yfinance is rate-limited or broken."""
    p1 = 0 if period == "max" else int(time.time()) - 35 * 86400   # range=max returns monthly bars: ask by dates
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", params={"period1": p1, "period2": int(time.time()), "interval": "1d"},
                     headers=UA_WEB, timeout=30)
    r.raise_for_status()
    j = r.json()["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    return pd.DataFrame({"date": pd.to_datetime(j["timestamp"], unit="s"), "open": q["open"], "high": q["high"],
                         "low": q["low"], "close": q["close"], "volume": q["volume"]})


def load_yfinance(con, full=False):
    n = 0
    have = run(con, "select count(*) from yf_daily")[0][0]
    period = "max" if (full or have == 0) else "1mo"
    for s in YF_SYMBOLS:
        df = None
        try:
            df = _yf(s, period)
        except Exception as e:
            L.info("yfinance %s: %s, trying Yahoo chart", s, e)
            df = _retry(lambda: _yahoo_chart(s, period), f"Yahoo chart {s}")
        if df is None or df.empty:
            continue
        df = df.dropna(subset=["open", "close"]).copy()
        df["date"] = pd.to_datetime(df["date"]).dt.date
        df.insert(0, "sym", s)
        n += upsert(con, "yf_daily", df[["sym", "date", "open", "high", "low", "close", "volume"]])
        time.sleep(0.5)
    return n


# ------------------------------------------------------------------ EIA Cushing
def _eia_api(key):
    r = requests.get("https://api.eia.gov/v2/petroleum/stoc/wstk/data/", headers=UA, timeout=30, params={
        "api_key": key, "frequency": "weekly", "data[0]": "value", "facets[series][]": EIA_SERIES,
        "sort[0][column]": "period", "sort[0][direction]": "desc", "length": 5000})
    r.raise_for_status()
    rows = r.json()["response"]["data"]
    return pd.DataFrame({"week_end": pd.to_datetime([x["period"] for x in rows]).date,
                         "stocks_kbbl": [float(x["value"]) for x in rows], "source": "eia_api_v2"})


def _eia_page():
    url = f"https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s={EIA_SERIES}&f=W"
    html = requests.get(url, headers=UA_CURL, timeout=30).text
    t = [x for x in pd.read_html(io.StringIO(html)) if x.shape[1] >= 11 and x.shape[0] > 100][0]
    out = []
    for _, r in t.iterrows():
        ym = str(r.iloc[0])
        if not re.match(r"\d{4}-\w{3}$", ym):
            continue
        for k in range(5):
            d, v = r.iloc[1 + 2 * k], pd.to_numeric(r.iloc[2 + 2 * k], errors="coerce")
            if isinstance(d, str) and "/" in d and pd.notna(v):
                m, dd = map(int, d.split("/"))
                out.append((pd.Timestamp(int(ym[:4]), m, dd).date(), float(v)))
    return pd.DataFrame(out, columns=["week_end", "stocks_kbbl"]).assign(source="eia_page")


def load_eia(con):
    key = os.environ.get("EIA_API_KEY", "").strip()
    df = _retry(lambda: _eia_api(key), "EIA API v2") if key else None
    if df is None or df.empty:
        df = _retry(_eia_page, "EIA history page")
    if df is None or df.empty:
        return 0
    return upsert(con, "eia_cushing", df[["week_end", "stocks_kbbl", "source"]])


# ------------------------------------------------------------------ Hyperliquid
def hl(body):
    r = requests.post(HL_URL, json=body, headers=UA, timeout=20)
    r.raise_for_status()
    return r.json()


def load_hl_candles(con, interval="1d", days=None, coins=None):
    n = 0
    end = int(time.time() * 1000)
    start = end - int((days or 400) * 86400e3)
    for coin in coins or CHART_COINS:
        c = _retry(lambda: hl({"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": start, "endTime": end}}),
                   f"HL candles {coin} {interval}")
        if not c:
            continue
        df = pd.DataFrame({"coin": coin, "interval": interval, "t": pd.to_datetime([x["t"] for x in c], unit="ms"),
                           "open": [float(x["o"]) for x in c], "high": [float(x["h"]) for x in c],
                           "low": [float(x["l"]) for x in c], "close": [float(x["c"]) for x in c],
                           "volume": [float(x["v"]) for x in c]})
        n += upsert(con, "hl_candles", df)
    return n


def load_hl_funding(con):
    n = 0
    for coin in HL_COINS:
        last = run(con, "select max(t) from hl_funding where coin = ?", [coin])[0][0]
        start = int(pd.Timestamp(last).timestamp() * 1000) + 1 if last is not None else 1735689600000  # 2025-01-01
        while True:  # the endpoint returns at most 500 rows per call
            rows = _retry(lambda: hl({"type": "fundingHistory", "coin": coin, "startTime": start}), f"HL funding {coin}")
            if not rows:
                break
            df = pd.DataFrame({"coin": coin, "t": pd.to_datetime([x["time"] for x in rows], unit="ms"),
                               "funding_rate": [float(x["fundingRate"]) for x in rows], "premium": [float(x["premium"]) for x in rows]})
            n += upsert(con, "hl_funding", df)
            if len(rows) < 500:
                break
            start = rows[-1]["time"] + 1
            time.sleep(0.3)
    return n


def load_hl_live(con):
    """Live snapshot of both perps (xyz deployer). Returns {coin: mid} for the paper bot."""
    res = _retry(lambda: hl({"type": "metaAndAssetCtxs", "dex": "xyz"}), "HL live")
    if not res:
        return {}
    meta, ctxs = res
    t, mids, rows = now_utc().replace(tzinfo=None), {}, []
    for a, x in zip(meta["universe"], ctxs):
        if a["name"] in CHART_COINS:
            f = lambda k: float(x[k]) if x.get(k) not in (None, "") else None
            mid = f("midPx") or f("markPx")
            mids[a["name"]] = mid
            rows.append((a["name"], t, f("markPx"), f("oraclePx"), mid, f("funding"), f("premium"), f("openInterest"), f("dayNtlVlm")))
    if rows:
        con.executemany("insert into hl_live values (?,?,?,?,?,?,?,?,?)", rows)
    return mids


# ------------------------------------------------------------------ runs
def run_daily(con, full=False):
    got = {"yfinance": load_yfinance(con, full), "eia": load_eia(con), "hl_1d": load_hl_candles(con, "1d", 400 if full else 10),
           "hl_1h": load_hl_candles(con, "1h", 200 if full else 3), "hl_funding": load_hl_funding(con)}
    load_hl_live(con)
    status = {}
    for tbl, col in (("yf_daily", "date"), ("eia_cushing", "week_end"), ("hl_candles", "t"), ("hl_funding", "t"), ("hl_live", "t")):
        n, last = run(con, f"select count(*), max({col}) from {tbl}")[0]
        status[tbl] = {"rows": n, "last": str(last) if last is not None else None}
    update_state(sources=status, market_run=now_utc().isoformat(timespec="seconds"))
    L.info("market data: %s", got)
    return got


if __name__ == "__main__":
    c = connect()
    run_daily(c, full="--full" in sys.argv)
    for t in ("yf_daily", "eia_cushing", "hl_candles", "hl_funding", "hl_live"):
        print(t, run(c, f"select count(*) from {t}")[0][0])
