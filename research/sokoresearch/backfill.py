"""One-off backfills of sources that publish their own history for free.

Each dataset is a Parquet in db/hist with `ts` (UTC time the value refers to) and `tk` (the earliest UTC time
we could have known it). For daily data `tk` is set conservatively to the end of the day plus a lag, so a
backtest that joins on `tk` cannot peek. Run from the PC: `python -m sokoresearch backfill <name|all>`."""
import json
import time
import urllib.request

import pandas as pd

from . import paths

UA = {"User-Agent": "sokovia-research/1.0"}
DAY = pd.Timedelta(days=1)


def _get(url, data=None, tries=4):
    body = json.dumps(data).encode() if data is not None else None
    hdr = dict(UA, **({"Content-Type": "application/json"} if body else {}))
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=hdr), timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception:
            if a == tries - 1:
                raise
            time.sleep(2 * 2 ** a)


def _save(name, df, keys=("ts",)):
    paths.ensure()
    df = df.sort_values("ts").drop_duplicates(list(keys), keep="last")
    df.to_parquet(paths.HIST / f"{name}.parquet", index=False)
    print(f"{name}: {len(df)} rows, {df['ts'].min()} → {df['ts'].max()}")
    return df


def _daily_tk(ts, lag_h=2):
    return ts + DAY + pd.Timedelta(hours=lag_h)


# ---------------------------------------------------------------- crypto liquidity and cycle
def stablecoins():
    """DefiLlama: total stablecoin supply in USD, daily since 2017. Snapshot at 00:00 UTC, known that day."""
    j = _get("https://stablecoins.llama.fi/stablecoincharts/all")
    df = pd.DataFrame({"ts": pd.to_datetime([int(r["date"]) for r in j], unit="s", utc=True),
                       "supply": [float((r.get("totalCirculatingUSD") or {}).get("peggedUSD") or 0) for r in j]})
    df = df[df.supply > 0]
    df["tk"] = df.ts + pd.Timedelta(hours=2)
    return _save("stablecoins", df)


def coinmetrics(assets=("btc", "eth")):
    """Coin Metrics community: daily close price, market cap and MVRV. The day's value is known after it ends."""
    rows, url = [], ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=" + ",".join(assets)
                     + "&metrics=PriceUSD,CapMrktCurUSD,CapMVRVCur&frequency=1d&page_size=10000&start_time=2010-07-18")
    while url:
        j = _get(url)
        rows += j.get("data", [])
        url = j.get("next_page_url")
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["time"], utc=True)
    for c in ("PriceUSD", "CapMrktCurUSD", "CapMVRVCur"):
        df[c] = pd.to_numeric(df.get(c), errors="coerce")
    df = df.rename(columns={"PriceUSD": "price", "CapMrktCurUSD": "mcap", "CapMVRVCur": "mvrv"})[["ts", "asset", "price", "mcap", "mvrv"]]
    df["tk"] = _daily_tk(df.ts)
    return _save("coinmetrics", df.dropna(subset=["price"]), ("asset", "ts"))


# ---------------------------------------------------------------- perp funding and candles
HL = "https://api.hyperliquid.xyz/info"


def hl_funding(coins=("BTC", "ETH", "SOL"), start="2023-05-12"):
    """Hyperliquid hourly funding history (500 rows a call). Funding for hour h is known at h."""
    out = []
    for c in coins:
        t = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
        while True:
            j = _get(HL, {"type": "fundingHistory", "coin": c, "startTime": t})
            if not j:
                break
            out += [{"coin": c, "ms": int(r["time"]), "funding": float(r["fundingRate"]), "premium": float(r.get("premium") or 0)} for r in j]
            nt = int(j[-1]["time"]) + 1
            if nt <= t or len(j) < 500:
                break
            t = nt
            time.sleep(0.25)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts
    return _save("hl_funding", df[["ts", "coin", "funding", "premium", "tk"]], ("coin", "ts"))


def hl_candles(coins=("BTC", "ETH", "SOL"), interval="1h"):
    """Hyperliquid candles (the API keeps the last 5000 bars). Bar opening at t is known at t + interval."""
    step = pd.Timedelta(interval)
    out = []
    for c in coins:
        end = int(time.time() * 1000)
        j = _get(HL, {"type": "candleSnapshot", "req": {"coin": c, "interval": interval, "startTime": end - 5000 * int(step.total_seconds() * 1000), "endTime": end}})
        out += [{"coin": c, "ms": int(k["t"]), "o": float(k["o"]), "h": float(k["h"]), "l": float(k["l"]), "c": float(k["c"]), "v": float(k["v"])} for k in j]
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts + step
    return _save(f"hl_candles_{interval}", df, ("coin", "ts"))


BN = "https://fapi.binance.com"


def binance_funding(symbols=("BTCUSDT", "ETHUSDT", "SOLUSDT"), start="2019-09-01"):
    """Binance USDⓈ-M funding every 8 h since 2019 (1000 rows a call). Known at the funding time."""
    out = []
    for s in symbols:
        t = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
        while True:
            j = _get(f"{BN}/fapi/v1/fundingRate?symbol={s}&startTime={t}&limit=1000")
            if not j:
                break
            out += [{"sym": s, "ms": int(r["fundingTime"]), "funding": float(r["fundingRate"])} for r in j]
            if len(j) < 1000:
                break
            t = int(j[-1]["fundingTime"]) + 1
            time.sleep(0.3)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts
    return _save("binance_funding", df[["ts", "sym", "funding", "tk"]], ("sym", "ts"))


def binance_klines(symbols=("BTCUSDT", "ETHUSDT", "SOLUSDT"), interval="8h", start="2019-09-01"):
    """Binance perp klines (1500 a call). Bar opening at t is known at its close."""
    out, step = [], pd.Timedelta(interval)
    for s in symbols:
        t = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
        while True:
            j = _get(f"{BN}/fapi/v1/klines?symbol={s}&interval={interval}&startTime={t}&limit=1500")
            if not j:
                break
            out += [{"sym": s, "ms": int(k[0]), "o": float(k[1]), "h": float(k[2]), "l": float(k[3]), "c": float(k[4]), "qv": float(k[7])} for k in j]
            if len(j) < 1500:
                break
            t = int(j[-1][0]) + 1
            time.sleep(0.3)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts + step
    return _save(f"binance_klines_{interval}", df, ("sym", "ts"))


def etf_flows():
    """US spot BTC/ETH ETF daily flows kept by the engine in chain.json (SoSoValue or Farside)."""
    j = json.loads((paths.ENGINE / "chain.json").read_text(encoding="utf-8"))
    rows = [{"asset": a, "ts": pd.Timestamp(d, tz="UTC"), "flow_musd": float(v)}
            for a, ser in (j.get("etf") or {}).items() for d, v in (ser or {}).items() if v is not None]
    df = pd.DataFrame(rows)
    df["tk"] = df.ts + DAY + pd.Timedelta(hours=12)  # issuers publish the next morning, US time
    return _save("etf_flows", df, ("asset", "ts"))


SOURCES = {"stablecoins": stablecoins, "coinmetrics": coinmetrics, "hl_funding": hl_funding, "hl_candles": hl_candles,
           "binance_funding": binance_funding, "binance_klines": binance_klines, "etf_flows": etf_flows}


def run(names):
    names = list(SOURCES) if names in (["all"], []) else names
    for n in names:
        try:
            SOURCES[n]()
        except Exception as e:  # one dead source must not stop the rest
            print(f"{n}: FAILED ({type(e).__name__}: {e})")
