"""One-off backfills of sources that publish their own history for free.

Each dataset is a Parquet in db/hist with `ts` (UTC time the value refers to) and `tk` (the earliest UTC time
we could have known it). For daily data `tk` is set conservatively to the end of the day plus a lag, so a
backtest that joins on `tk` cannot peek. Run from the PC: `python -m sokoresearch backfill <name|all>`."""
import io
import json
import re
import time
import urllib.parse
import urllib.request

import numpy as np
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


def hl_daily_all():
    """Every Hyperliquid perp ever listed (delisted ones included, so the universe has no survivorship), daily
    candles from listing. A daily bar opening at 00:00 UTC is known at 24:00 UTC."""
    meta = _get(HL, {"type": "meta"})["universe"]
    out, end = [], int(time.time() * 1000)
    for u in meta:
        c = u["name"]
        j = _get(HL, {"type": "candleSnapshot", "req": {"coin": c, "interval": "1d", "startTime": end - 5000 * 86400000, "endTime": end}})
        out += [{"coin": c, "ms": int(k["t"]), "o": float(k["o"]), "h": float(k["h"]), "l": float(k["l"]), "c": float(k["c"]),
                 "v": float(k["v"]), "delisted": bool(u.get("isDelisted"))} for k in j]
        time.sleep(0.2)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts + DAY
    df = df[df.tk <= pd.Timestamp.now(tz="UTC")]  # drop today's unfinished bar
    return _save("hl_daily", df, ("coin", "ts"))


def hl_funding_universe(top=30, win=30, min_age=60, pad=15, start="2023-05-12", workers=4):
    """Hourly Hyperliquid funding for every coin while it is in the point-in-time top `top` by trailing `win`-day
    dollar volume (decided from hl_daily, so the set does not depend on who is big today), plus `pad` days before
    each stretch for trailing averages. Saved as hl_funding_all."""
    from concurrent.futures import ThreadPoolExecutor
    d = pd.read_parquet(paths.HIST / "hl_daily.parquet")
    d = d[d.ts >= pd.Timestamp(start, tz="UTC")]
    px = d.pivot_table(index="ts", columns="coin", values="c")
    dv = (d.assign(dv=d.v * d.c)).pivot_table(index="ts", columns="coin", values="dv")
    adv = dv.rolling(win, min_periods=win // 2).mean().where(px.notna().cumsum() >= min_age)
    inu = adv.rank(axis=1, ascending=False) <= top
    need = inu | inu[::-1].rolling(pad + 1, min_periods=1).max()[::-1].astype(bool)
    jobs = []
    for c in need.columns:
        m = need[c].to_numpy()
        i = 0
        while i < len(m):
            if m[i]:
                j = i
                while j + 1 < len(m) and m[j + 1]:
                    j += 1
                jobs.append((c, need.index[i], need.index[j] + DAY))
                i = j + 1
            else:
                i += 1
    print(f"{need.any().sum()} coins, {len(jobs)} stretches")

    def one(job):
        c, a, b = job
        t, e, rows = int(a.timestamp() * 1000), int(b.timestamp() * 1000), []
        while t < e:
            j = _get(HL, {"type": "fundingHistory", "coin": c, "startTime": t, "endTime": e}, tries=8)
            if not j:
                break
            rows += [{"coin": c, "ms": int(r["time"]), "funding": float(r["fundingRate"]), "premium": float(r.get("premium") or 0)} for r in j]
            nt = int(j[-1]["time"]) + 1
            if nt <= t or len(j) < 500:
                break
            t = nt
        return rows
    out = []
    with ThreadPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(one, jobs)):
            out += r
            if k % 50 == 0:
                print(k, len(out), flush=True)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts
    return _save("hl_funding_all", df[["ts", "coin", "funding", "premium", "tk"]], ("coin", "ts"))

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


# ---------------------------------------------------------------- macro, rates, futures, positioning (v50)
import io
import subprocess

UA_WEB = {"User-Agent": "Mozilla/5.0 (sokovia-research)"}


def _text(url, ua=UA, tries=6):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=90) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if a == tries - 1:
                raise
            time.sleep(10 * (a + 1))  # ALFRED drops bursts: back off for tens of seconds


def _curl(url, tries=5):
    """FRED, ALFRED and EIA refuse urllib (and custom user agents) from some networks but answer curl."""
    for a in range(tries):
        r = subprocess.run(["curl", "-sfL", "--max-time", "240", url], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
        time.sleep(10 * (a + 1))
    raise RuntimeError(f"curl failed {tries} times: {url[:120]}")


FRED_DAILY = ("DGS2", "DGS10", "DTWEXBGS", "DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXSZUS", "DEXCAUS", "DEXUSAL", "DTB3", "DFII10")


def fred_daily(ids=FRED_DAILY):
    """FRED daily closes (Treasury constant maturity, H.10 dollar and FX). Used as prices: the value dated d is
    taken as known at 22:00 UTC that day (yields are end of day, H.10 rates are noon New York)."""
    out = []
    for i in ids:
        d = pd.read_csv(io.StringIO(_curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}")))
        d.columns = ["date", "v"]
        d["v"] = pd.to_numeric(d.v, errors="coerce")
        d = d.dropna()
        d["sid"] = i
        out.append(d)
        time.sleep(0.5)
    df = pd.concat(out)
    df["ts"] = pd.to_datetime(df.date, utc=True)
    df["tk"] = df.ts + pd.Timedelta(hours=22)
    return _save("fred_daily", df[["ts", "sid", "v", "tk"]], ("sid", "ts"))


ALFRED_IDS = ("PAYEMS", "CPILFESL", "UNRATE")


def alfred_releases(ids=ALFRED_IDS, since="1999-01-01", batch=12):  # ALFRED returns at most 12 vintages a call
    """ALFRED vintages: for every vintage date the last 13 observations as they were published that day. A vintage
    that adds a new observation is a release; its first print and the history known just before are both point in
    time. Known at 14:00 UTC of the vintage date (BLS publishes at 08:30 New York)."""
    rows = []
    for i in ids:
        page = _curl(f"https://alfred.stlouisfed.org/series/downloaddata?seid={i}")
        vint = sorted({d for d in re.findall(r"\b((?:19|20)\d\d-[01]\d-[0-3]\d)\b", page) if d >= since})
        for k in range(0, len(vint), batch):
            vs = vint[k:k + batch]
            url = ("https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=" + ",".join([i] * len(vs))
                   + "&vintage_date=" + ",".join(vs))
            d = pd.read_csv(io.StringIO(_curl(url)))
            d = d.rename(columns={d.columns[0]: "obs"})
            for c in d.columns[1:]:
                v = pd.to_numeric(d[c], errors="coerce")
                s = pd.DataFrame({"obs": d.obs, "value": v}).dropna().tail(13)
                vd = c.rsplit("_", 1)[1]
                for o, val in zip(s.obs, s.value):
                    rows.append({"sid": i, "vintage": f"{vd[:4]}-{vd[4:6]}-{vd[6:]}", "obs": o, "value": float(val)})
            time.sleep(3)
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df.vintage, utc=True)
    df["obs"] = pd.to_datetime(df.obs, utc=True)
    df["tk"] = df.ts + pd.Timedelta(hours=14)
    return _save("alfred_releases", df[["ts", "sid", "obs", "value", "tk"]], ("sid", "ts", "obs"))


# EIA NYMEX settlement prices, contracts 1-4 (EIA stopped publishing them in April 2024).
EIA_FUT = {"wti": ("pet", "RCLC{c}"), "natgas": ("ng", "RNGC{c}"), "heatoil": ("pet", "EER_EPD2F_PE{c}_Y35NY_DPG"),
           "rbob": ("pet", "EER_EPMRR_PE{c}_Y35NY_DPG")}
_MON = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


def _eia_hist(area, sid):
    t = [x for x in pd.read_html(io.StringIO(_curl(f"https://www.eia.gov/dnav/{area}/hist/{sid}D.htm"))) if x.shape[1] == 6 and x.shape[0] > 50][0]
    out = []
    for _, r in t.dropna(subset=[t.columns[0]]).iterrows():
        m = re.match(r"(\d{4}) (\w{3})-\s*(\d+)", str(r.iloc[0]))
        if not m:
            continue
        mon = pd.Timestamp(int(m.group(1)), _MON[m.group(2)], int(m.group(3)), tz="UTC")
        for k in range(5):
            v = pd.to_numeric(r.iloc[1 + k], errors="coerce")
            if pd.notna(v):
                out.append((mon + pd.Timedelta(days=k), float(v)))
    return out


def eia_futures(names=tuple(EIA_FUT)):
    """Daily settlements of the first four NYMEX contracts since 1983-2005 (WTI, Henry Hub, heating oil, RBOB).
    Settlement at 14:30 New York, taken as known at 22:00 UTC that day."""
    rows = []
    for n in names:
        area, pat = EIA_FUT[n]
        for c in (1, 2, 3, 4):
            rows += [{"sym": n, "c": c, "ts": d, "px": v} for d, v in _eia_hist(area, pat.format(c=c))]
            time.sleep(0.5)
    df = pd.DataFrame(rows)
    df["tk"] = df.ts + pd.Timedelta(hours=22)
    return _save("eia_futures", df, ("sym", "c", "ts"))


# CFTC legacy Commitments of Traders, futures only (weekly since 1986).
COT_CODES = {"099741": "EUR", "097741": "JPY", "096742": "GBP", "092741": "CHF", "090741": "CAD", "232741": "AUD",
             "043602": "UST10", "067651": "WTI", "088691": "GOLD", "13874A": "ES"}


def cftc_legacy(codes=tuple(COT_CODES)):
    """Positions as of Tuesday, released Friday 15:30 New York and on holiday weeks as late as Monday; taken as
    known at Monday 21:00 UTC (report date + 6 days) so a late week cannot leak."""
    rows = []
    for code in codes:
        url = ("https://publicreporting.cftc.gov/resource/6dca-aqww.json?$limit=50000&$order=report_date_as_yyyy_mm_dd"
               "&$select=report_date_as_yyyy_mm_dd,open_interest_all,noncomm_positions_long_all,noncomm_positions_short_all,"
               "comm_positions_long_all,comm_positions_short_all&$where=cftc_contract_market_code=%27" + code + "%27")
        for r in _get(url):
            rows.append({"mkt": COT_CODES[code], "ts": pd.Timestamp(r["report_date_as_yyyy_mm_dd"][:10], tz="UTC"),
                         "oi": float(r.get("open_interest_all") or "nan"),
                         "nc_net": float(r.get("noncomm_positions_long_all") or 0) - float(r.get("noncomm_positions_short_all") or 0),
                         "cm_net": float(r.get("comm_positions_long_all") or 0) - float(r.get("comm_positions_short_all") or 0)})
        time.sleep(0.5)
    df = pd.DataFrame(rows)
    df["tk"] = df.ts + pd.Timedelta(days=6, hours=21)
    return _save("cftc_legacy", df, ("mkt", "ts"))


def squeeze_gex():
    """SqueezeMetrics DIX and GEX (dealer gamma estimate, S&P 500), daily since 2011. Published after the close;
    taken as known at 13:00 UTC the next day, before the New York open."""
    d = pd.read_csv(io.StringIO(_text("https://squeezemetrics.com/monitor/static/DIX.csv", UA_WEB)))
    d["ts"] = pd.to_datetime(d.date, utc=True)
    d["tk"] = d.ts + DAY + pd.Timedelta(hours=13)
    return _save("squeeze_gex", d[["ts", "price", "dix", "gex", "tk"]])


ETF_TREND = ("SPY", "QQQ", "IWM", "EFA", "EEM", "EWJ", "TLT", "IEF", "SHY", "LQD", "HYG", "TIP", "GLD", "SLV", "USO", "DBC",
             "UUP", "FXE", "FXY", "VNQ")
ETF_XS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "EWA", "EWC", "EWG", "EWH", "EWU", "EWS", "EWW",
          "EWZ", "EWT", "EWY", "EWP", "EWI", "EWQ", "EWL", "EWN", "EWD")


def yahoo_daily(symbols=("^GSPC", "GC=F") + ETF_TREND + ETF_XS, name="yahoo_daily"):
    """Yahoo daily OHLC. The open of day d is known at 14:30 UTC, the close at 21:00 UTC (stored as tk_open, tk)."""
    rows = []
    for s in symbols:
        j = json.loads(_text(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2={int(time.time())}&interval=1d", UA_WEB))
        r = j["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]  # dividends and splits
        for t, o, h, l, c, a in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], adj):
            if None in (o, h, l, c):
                continue
            rows.append({"sym": s, "ts": pd.Timestamp(t, unit="s", tz="UTC").normalize(), "o": o, "h": h, "l": l, "c": c,
                         "ac": a if a is not None else c})
        time.sleep(0.4)
    df = pd.DataFrame(rows)
    df["tk_open"] = df.ts + pd.Timedelta(hours=14, minutes=30)
    df["tk"] = df.ts + pd.Timedelta(hours=21)
    return _save(name, df, ("sym", "ts"))


def yahoo_btc_1h():
    """BTC-USD hourly OHLCV from Yahoo (it keeps the last 730 days). The bar opening at t is known at t + 1 h.
    Re-running merges with the saved file, so the history grows past 730 days."""
    j = json.loads(_text(f"https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?interval=1h&range=730d", UA_WEB))
    r = j["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    rows = [{"ts": pd.Timestamp(t, unit="s", tz="UTC"), "o": o, "h": h, "l": l, "c": c, "v": v or 0.0}
            for t, o, h, l, c, v in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]) if None not in (o, h, l, c)]
    df = pd.DataFrame(rows)
    df = df[df.ts.dt.minute == 0]
    df["tk"] = df.ts + pd.Timedelta(hours=1)
    df = df[df.tk <= pd.Timestamp.now(tz="UTC")]
    f = paths.HIST / "yahoo_btc_1h.parquet"
    if f.exists():
        df = pd.concat([pd.read_parquet(f), df])
    return _save("yahoo_btc_1h", df)


BV = "https://data.binance.vision/data/futures/um"


def _bv_csv(url):
    """One zipped CSV from Binance's public data dump, as a DataFrame (None when the file does not exist)."""
    import io, zipfile
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
            with z.open(z.namelist()[0]) as f:
                txt = f.read().decode()
            first = txt.split("\n", 1)[0]
            return pd.read_csv(io.StringIO(txt), header=0 if not first[:1].isdigit() else None)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * 2 ** a)
        except Exception:
            time.sleep(2 * 2 ** a)
    return None


def binance_vision_btc(sym="BTCUSDT", start="2020-01-01", workers=8):
    """Binance USD-M perp from data.binance.vision (the public dump; the API answers 451 from US clouds):
    1 h klines with taker buy volume and funding since 2020, and 5-minute open interest (metrics, since Sep 2020)
    kept as the last sample of each hour. Saved as binance_btc_1h and binance_btc_oi."""
    from concurrent.futures import ThreadPoolExecutor
    months = pd.period_range(start, pd.Period(pd.Timestamp.now(tz="UTC").tz_localize(None), "M") - 1, freq="M")  # complete months
    kcols = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"]
    with ThreadPoolExecutor(workers) as ex:
        ks = list(ex.map(lambda m: _bv_csv(f"{BV}/monthly/klines/{sym}/1h/{sym}-1h-{m}.zip"), months))
        fs = list(ex.map(lambda m: _bv_csv(f"{BV}/monthly/fundingRate/{sym}/{sym}-fundingRate-{m}.zip"), months))
        last = months[-1].end_time.normalize() + pd.Timedelta(days=1)
        days = pd.date_range(last, pd.Timestamp.now(tz="UTC").tz_localize(None).normalize() - pd.Timedelta(days=1))
        ks += list(ex.map(lambda d: _bv_csv(f"{BV}/daily/klines/{sym}/1h/{sym}-1h-{d:%Y-%m-%d}.zip"), days))
        mdays = pd.date_range("2020-09-01", pd.Timestamp.now(tz="UTC").tz_localize(None).normalize() - pd.Timedelta(days=1))
        ms = list(ex.map(lambda d: _bv_csv(f"{BV}/daily/metrics/{sym}/{sym}-metrics-{d:%Y-%m-%d}.zip"), mdays))
    k = pd.concat([x.set_axis(kcols, axis=1) for x in ks if x is not None])
    k["ts"] = pd.to_datetime(k.open_time.astype("int64"), unit="ms", utc=True)
    k = k.rename(columns={"open": "o", "high": "h", "low": "l", "close": "c", "quote_volume": "qv", "taker_buy_quote_volume": "tbqv"})
    k = k[["ts", "o", "h", "l", "c", "qv", "tbqv"]].astype({c: float for c in ("o", "h", "l", "c", "qv", "tbqv")})
    f = pd.concat([x for x in fs if x is not None])
    f.columns = [c.strip() for c in f.columns]
    f["fts"] = pd.to_datetime(f.calc_time.astype("int64"), unit="ms", utc=True).dt.floor("1h")
    fr = f.groupby("fts")["last_funding_rate"].sum()
    k["funding"] = k.ts.map(fr).fillna(0.0).astype(float)  # charged at the bar's opening hour, i.e. on the previous bar's position
    k["tk"] = k.ts + pd.Timedelta(hours=1)
    k = k[k.tk <= pd.Timestamp.now(tz="UTC")]
    _save("binance_btc_1h", k)
    m = pd.concat([x for x in ms if x is not None])
    m["t5"] = pd.to_datetime(m.create_time, utc=True)
    m = m.sort_values("t5")
    m["ts"] = m.t5.dt.floor("1h")
    oi = m.groupby("ts").agg(oi=("sum_open_interest_value", "last"), oi_btc=("sum_open_interest", "last")).reset_index()
    oi["tk"] = oi.ts + pd.Timedelta(hours=1)  # last 5-minute sample of the hour, known by the hour's end
    return _save("binance_btc_oi", oi)


VOL_SYMS = ("^VIX", "^VIX3M", "^VIX9D", "^VVIX", "SVXY", "VXX", "^PUT", "SPY")


VIX_ETP_SYMS = ("VIXY", "VIXM", "UVXY", "SVIX", "VXZ", "^VIX6M")


def yahoo_vix_etp():
    """Other VIX ETPs: VIXY (+1x short-term futures), VIXM (+1x mid-term, months 4-7), UVXY (+2x until Feb 2018, +1.5x
    after), SVIX (-1x short-term, 2022+), VXZ (mid-term ETN, 2018+) and the 6-month VIX index."""
    return yahoo_daily(VIX_ETP_SYMS, "yahoo_vix_etp")


def yahoo_vol():
    """Volatility instruments (H27): VIX family (index closes at 16:15 ET, inside the 21:00 UTC tk), SVXY (-1x short
    VIX futures until 27 Feb 2018, -0.5x after), VXX (2018+), Cboe PutWrite ^PUT, SPY."""
    return yahoo_daily(VOL_SYMS, "yahoo_vol")


def fred_cpi():
    """CPI-U, seasonally adjusted (FRED CPIAUCSL), monthly since 1947. Month m is published mid month m+1:
    taken as known at the end of month m+1 (F6, edge board 19)."""
    d = pd.read_csv(io.StringIO(_curl("https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL")))
    d.columns = ["date", "v"]
    d["v"] = pd.to_numeric(d.v, errors="coerce")
    d = d.dropna()
    d["ts"] = pd.to_datetime(d.date, utc=True)
    d["tk"] = d.ts + pd.offsets.MonthEnd(2) + pd.Timedelta(hours=21)
    return _save("fred_cpi", d[["ts", "v", "tk"]])


OECD_3M = {"USD": "IR3TIB01USM156N", "EUR": "IR3TIB01EZM156N", "JPY": "IR3TIB01JPM156N", "GBP": "IR3TIB01GBM156N",
           "CHF": "IR3TIB01CHM156N", "CAD": "IR3TIB01CAM156N", "AUD": "IR3TIB01AUM156N"}


def rates_3m(ids=OECD_3M):
    """OECD 3-month interbank rates (monthly averages, via FRED). The month's value is published weeks later:
    taken as known 45 days after the month ends."""
    out = []
    for ccy, i in ids.items():
        d = pd.read_csv(io.StringIO(_curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}")))
        d.columns = ["date", "v"]
        d["v"] = pd.to_numeric(d.v, errors="coerce")
        d = d.dropna()
        d["ccy"] = ccy
        out.append(d)
        time.sleep(0.5)
    df = pd.concat(out)
    df["ts"] = pd.to_datetime(df.date, utc=True)
    df["tk"] = df.ts + pd.offsets.MonthEnd(1) + pd.Timedelta(days=45)
    return _save("rates_3m", df[["ts", "ccy", "v", "tk"]], ("ccy", "ts"))


# ---------------------------------------------------------------- Polymarket US macro (v51, H10)
def alfred_more():
    """More ALFRED vintages for the release models of H10: headline and food CPI since 2008, ADP since its 2022
    relaunch (older ADP history only exists as today's revised series)."""
    global _save
    keep, parts = _save, []
    try:
        _save = lambda name, df, keys=("ts",): parts.append(df) or df  # collect instead of overwriting alfred_releases
        alfred_releases(ids=("CPIAUCSL", "CPIUFDSL"), since="2008-01-01")
        alfred_releases(ids=("ADPMNUSNERSA",), since="2022-08-01")
    finally:
        _save = keep
    return _save("alfred_more", pd.concat(parts), ("sid", "ts", "obs"))


FRED_WEEKLY = {  # id: lag from the date FRED gives the observation to when it was public (conservative)
    "GASREGW": pd.Timedelta(hours=22),                 # EIA retail gasoline, Monday, out Monday afternoon New York
    "ICSA": pd.Timedelta(days=5, hours=12, minutes=30),  # week ending Saturday, out Thursday 08:30 New York
    "CCSA": pd.Timedelta(days=12, hours=12, minutes=30),  # continuing claims come one week later
    "ADPMNUSNERSA": None,                              # monthly; known two days before payrolls (see polymacro)
    "DFF": pd.Timedelta(days=3, hours=14),             # effective fed funds rate: next business day; weekends roll to Monday
}


def fred_weekly(ids=tuple(FRED_WEEKLY)):
    """Weekly inputs of the release models (today's vintage: claims seasonal factors are revised a little each
    year, gasoline is not revised)."""
    out = []
    for i in ids:
        d = pd.read_csv(io.StringIO(_curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}")))
        d.columns = ["date", "v"]
        d["v"] = pd.to_numeric(d.v, errors="coerce")
        d = d.dropna()
        d["sid"] = i
        out.append(d)
        time.sleep(0.5)
    df = pd.concat(out)
    df["ts"] = pd.to_datetime(df.date, utc=True)
    lag = df.sid.map(lambda s: FRED_WEEKLY.get(s) or pd.Timedelta(days=33))
    df["tk"] = df.ts + lag
    return _save("fred_weekly", df[["ts", "sid", "v", "tk"]], ("sid", "ts"))


PM_SERIES = {"us-monthly-inflation": "cpi_mom", "us-annual-inflation": "cpi_yoy", "jobs-added": "nfp", "unemployment": "ur",
             "core-cpi": "core_yoy", "core-cpi-mom": "core_mom"}
PM_TAGS = ("cpi", "inflation", "jobs-report", "unemployment", "economy", "jobs")


def _pm_family(e):
    s = e.get("seriesSlug") or ((e.get("series") or [{}])[0] or {}).get("slug", "-")
    if s in PM_SERIES:
        return PM_SERIES[s]
    t = e.get("title", "")
    if re.match(r"US inflation >", t): return "cpi_mom"
    if re.match(r"Annual inflation (above|under)", t): return "cpi_yoy"
    if re.match(r"How many Jobs added", t, re.I): return "nfp"
    if re.match(r"Unemployment rate over|\w+ Unemployment Rate$", t): return "ur"
    if t.startswith("Core CPI (ex food and energy) MoM"): return "core_mom"
    return None


def _curl_json(url):
    r = subprocess.run(["curl", "-sf", "--compressed", "--max-time", "60", url], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"curl {r.returncode}: {url[:120]}")
    return json.loads(r.stdout)


def polymarket_macro():
    """Every closed Polymarket market on US CPI, core CPI, payrolls and the unemployment rate (gamma-api), with its
    resolution, and the whole price history of its Yes token (data-api v2 `interval=max`: 12-hour buckets; hourly
    buckets are only kept for recent months, so 12 hours is used everywhere). A bucket is dated by its start and
    counted as known only when it has ended (`tk`). Two datasets: pm_macro_markets and pm_macro_prices."""
    ev = {}
    for kind, vals in (("series_slug", PM_SERIES), ("tag_slug", PM_TAGS)):
        for v in vals:
            off = 0
            while True:
                d = _curl_json(f"https://gamma-api.polymarket.com/events?closed=true&limit=50&offset={off}&{kind}={v}")
                for e in d:
                    ev[e["id"]] = e
                if len(d) < 50:
                    break
                off += 50
                time.sleep(0.3)
    mk = []
    for e in ev.values():
        f = _pm_family(e)
        if not f:
            continue
        for m in e.get("markets") or []:
            try:
                tok, res = json.loads(m["clobTokenIds"])[0], json.loads(m.get("outcomePrices") or "[]")
            except Exception:
                continue
            mk.append({"fam": f, "event": str(e["id"]), "title": e.get("title"), "q": m.get("question"), "g": m.get("groupItemTitle") or "",
                       "token": tok, "yes_won": float(res[0]) if res else float("nan"), "end": m.get("endDate"), "closed": m.get("closedTime"),
                       "volume": float(m.get("volumeNum") or 0)})
    mk = pd.DataFrame(mk)
    rows = []
    for m in mk.itertuples():
        d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={m.token}&interval=max")
        rows += [(m.token, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]
        time.sleep(0.15)
    px = pd.DataFrame(rows, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
    px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
    px["tk"] = px.ts + pd.to_timedelta(px.res, unit="s")
    mk["ts"] = pd.to_datetime(mk.end, utc=True, errors="coerce")
    _save("pm_macro_markets", mk, ("token",))
    return _save("pm_macro_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))


def polymarket_fed():
    """FOMC decision markets on Polymarket since Dec 2023 (bucket format: No change, 25 bp cut / hike, 50+ bp), with their
    12-hour price history, and the front fed funds future ZQ=F from Yahoo (expired contracts are not served).
    Datasets pm_fed_markets, pm_fed_prices, zq_daily."""
    ev = {}
    for s in ("fed-interest-rates", "fomc"):
        off = 0
        while True:
            d = _curl_json(f"https://gamma-api.polymarket.com/events?closed=true&limit=50&offset={off}&series_slug={s}")
            for e in d:
                ev[e["id"]] = e
            if len(d) < 50:
                break
            off += 50
    mk, rows = [], []
    for e in ev.values():
        for m in e.get("markets") or []:
            g = (m.get("groupItemTitle") or "").lower()
            step = {"no change": 0, "25 bps decrease": -1, "25 bps increase": 1, "50+ bps decrease": -2, "50+ bps increase": 2}.get(g)
            if step is None:
                continue
            res = json.loads(m.get("outcomePrices") or "[]")
            mk.append({"event": str(e["id"]), "title": e.get("title"), "g": g, "step": step, "token": json.loads(m["clobTokenIds"])[0],
                       "yes_won": float(res[0]) if res else float("nan"), "end": m.get("endDate")})
    mk = pd.DataFrame(mk)
    for t in mk.token:
        d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
        rows += [(t, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]
        time.sleep(0.15)
    px = pd.DataFrame(rows, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
    px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
    px["tk"] = px.ts + pd.to_timedelta(px.res, unit="s")
    mk["ts"] = pd.to_datetime(mk.end, utc=True, errors="coerce")
    _save("pm_fed_markets", mk, ("token",))
    _save("pm_fed_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))
    j = json.loads(_text(f"https://query1.finance.yahoo.com/v8/finance/chart/ZQ%3DF?period1=1672531200&period2={int(time.time())}&interval=1d", UA_WEB))
    r = j["chart"]["result"][0]
    z = pd.DataFrame({"ts": pd.to_datetime(r["timestamp"], unit="s", utc=True).normalize(), "c": r["indicators"]["quote"][0]["close"]}).dropna()
    z["tk"] = z.ts + pd.Timedelta(hours=21)  # CBOT settles 14:00 Chicago
    return _save("zq_daily", z, ("ts",))


PM_OTHER = ("ecb-interest-rates", "bank-of-england-decision", "bank-of-japan", "bank-of-brazil-decision", "bank-of-canada-decision",
            "bank-of-mexico-decision", "central-bank-of-colombia-decision", "reserve-bank-of-australia-decision",
            "bank-of-korea-decision", "bank-of-russia-decision", "bank-of-israel-decision", "reserve-bank-of-new-zealand-decision",
            "reserve-bank-of-india-decision", "south-africa-reserve-bank-decision", "peoples-bank-of-china", "inflation-uk-annual",
            "inflation-canada-monthly", "inflation-canada-annual", "inflation-china-annual", "unemployment-rate-uk", "euro-gdp",
            "china-gdp", "mexico-gdp", "germany-gdp", "japan-gdp", "canada-gdp-mom", "inflation-argentina-monthly")


def polymarket_other():
    """H16's universe, never used before it: non-US central bank decisions and non-US inflation, jobs and GDP markets,
    every bucket with its resolution, end and close times and 12-hour prices. Datasets pm_other_markets, pm_other_prices."""
    mk, rows = [], []
    for s in PM_OTHER:
        off = 0
        while True:
            d = _curl_json(f"https://gamma-api.polymarket.com/events?closed=true&limit=50&offset={off}&series_slug={s}")
            for e in d:
                for m in e.get("markets") or []:
                    try:
                        tok, res = json.loads(m["clobTokenIds"])[0], json.loads(m.get("outcomePrices") or "[]")
                    except Exception:
                        continue
                    mk.append({"series": s, "event": str(e["id"]), "title": e.get("title"), "q": m.get("question"), "token": tok,
                               "yes_won": float(res[0]) if res else float("nan"), "end": m.get("endDate"), "closed": m.get("closedTime")})
            if len(d) < 50:
                break
            off += 50
    mk = pd.DataFrame(mk).drop_duplicates("token")
    for t in mk.token:
        d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
        rows += [(t, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]
        time.sleep(0.1)
    px = pd.DataFrame(rows, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
    px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
    px["tk"] = px.ts + pd.to_timedelta(px.res, unit="s")
    mk["ts"] = pd.to_datetime(mk.end, utc=True, errors="coerce")
    _save("pm_other_markets", mk, ("token",))
    return _save("pm_other_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))


# ---------------------------------------------------------------- Polymarket universe (niche markets, Pau 24 Dec)
def pm_universe(max_pages=6000):
    """Every closed Polymarket binary market from the Gamma API (keyset pages of 100): question, event, dates, volume,
    resolution (outcomePrices of a resolved binary market are 1/0), first token id, neg-risk flag and fee type.
    Known at closedTime. Saves a checkpoint every 200 pages."""
    rows, cur = [], None

    def save():
        df = pd.DataFrame(rows)
        df["ts"] = pd.to_datetime(df.closed, utc=True, errors="coerce", format="mixed")
        return _save("pm_universe", df.dropna(subset=["ts"]), ("id",))

    for k in range(max_pages):
        url = "https://gamma-api.polymarket.com/markets/keyset?closed=true&limit=100" + (f"&after_cursor={cur}" if cur else "")
        try:
            d = json.loads(_text(url, UA_WEB))
        except Exception as e:  # noqa: BLE001
            print("page", k, e, flush=True); time.sleep(5); continue
        ms = d.get("markets") or []
        for m in ms:
            try:
                out = json.loads(m.get("outcomes") or "[]"); pr = json.loads(m.get("outcomePrices") or "[]")
                tok = json.loads(m.get("clobTokenIds") or "[]")
            except Exception:  # noqa: BLE001
                continue
            if len(out) != 2 or len(pr) != 2 or not tok:
                continue
            ev = (m.get("events") or [{}])[0]
            rows.append({"id": m.get("id"), "q": m.get("question"), "slug": m.get("slug"), "event": ev.get("ticker"),
                         "series": ev.get("seriesSlug") or "", "start": m.get("startDate"), "end": m.get("endDate"),
                         "closed": m.get("closedTime"), "volume": float(m.get("volumeNum") or 0),
                         "out0": out[0], "p0": float(pr[0] or 0), "token": tok[0], "neg": bool(m.get("negRisk")),
                         "fee": m.get("feeType") or "", "uma": m.get("umaResolutionStatus") or ""})
        cur = d.get("next_cursor")
        if k % 200 == 0:
            print("page", k, len(rows), ms[-1].get("id") if ms else None, flush=True)
            if rows:
                save()
        if not cur or not ms:
            break
        time.sleep(0.1)
    return save()


def pm_universe_prices(n_other=6000, n_auto=2000, seed=11):
    """12-hour price history (data-api v2, first outcome token) for uniform random samples of pm_universe binary
    markets resolved cleanly (p0 in {0, 1}): n_other ordinary markets and n_auto auto-generated crypto price markets
    (up/down, multistrike, price-of), sampled separately. Uniform within each, so lifetime volume (known only at the
    end) does not select the sample. Price at t known at t + resolution. Checkpoint every 1,000 markets."""
    u = pd.read_parquet(paths.HIST / "pm_universe.parquet")
    u = u[u.p0.isin([0.0, 1.0])].copy()
    u["auto"] = u.slug.str.contains(r"-up-or-down|updown|multistrike|-up-|price-of-|above-|-hit-", regex=True)
    smp = pd.concat([u[~u.auto].sample(min(n_other, (~u.auto).sum()), random_state=seed),
                     u[u.auto].sample(min(n_auto, u.auto.sum()), random_state=seed)])
    _save("pm_universe_sample", smp, ("id",))
    rows = []

    def save():
        px = pd.DataFrame(rows, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
        px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
        px["tk"] = px.ts + pd.to_timedelta(px.res, unit="s")
        return _save("pm_universe_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))

    from concurrent.futures import ThreadPoolExecutor

    def one(t):
        try:
            d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
        except Exception:  # noqa: BLE001
            return []
        return [(t, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]

    toks = list(smp.token)
    with ThreadPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(one, toks)):
            rows += r
            if i % 1000 == 999:
                print(i + 1, len(rows), flush=True)
                save()
    return save()

def pm_fresh_prices(n=12000, seed=29):
    """H41: a NEW uniform random sample of ordinary pm_universe binary markets (resolved 0/1, not auto crypto), excluding
    every market already in pm_universe_sample; 12-hour price histories as in pm_universe_prices."""
    from concurrent.futures import ThreadPoolExecutor
    u = pd.read_parquet(paths.HIST / "pm_universe.parquet")
    used = set(pd.read_parquet(paths.HIST / "pm_universe_sample.parquet").id)
    u = u[u.p0.isin([0.0, 1.0]) & ~u.id.isin(used)]
    u = u[~u.slug.str.contains(r"-up-or-down|updown|multistrike|-up-|price-of-|above-|-hit-", regex=True)]
    smp = u.sample(min(n, len(u)), random_state=seed)
    _save("pm_fresh_sample", smp, ("id",))

    def one(t):
        try:
            d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
        except Exception:  # noqa: BLE001
            return []
        return [(t, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]

    rows = []

    def save():
        px = pd.DataFrame(rows, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
        px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
        px["tk"] = px.ts + pd.to_timedelta(px.res, unit="s")
        return _save("pm_fresh_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))

    with ThreadPoolExecutor(10) as ex:
        for i, r in enumerate(ex.map(one, list(smp.token))):
            rows += r
            if i % 2000 == 1999:
                print(i + 1, len(rows), flush=True)
                save()
    return save()


def pm_third_prices(n=20000, seed=47):
    """H42: a THIRD uniform random sample of ordinary pm_universe binary markets (resolved 0/1, not auto crypto),
    excluding every market in pm_universe_sample and pm_fresh_sample; 12-hour price histories as in pm_fresh_prices."""
    from concurrent.futures import ThreadPoolExecutor
    u = pd.read_parquet(paths.HIST / "pm_universe.parquet")
    used = set(pd.read_parquet(paths.HIST / "pm_universe_sample.parquet").id) | set(pd.read_parquet(paths.HIST / "pm_fresh_sample.parquet").id)
    u = u[u.p0.isin([0.0, 1.0]) & ~u.id.isin(used)]
    u = u[~u.slug.str.contains(r"-up-or-down|updown|multistrike|-up-|price-of-|above-|-hit-", regex=True)]
    smp = u.sample(min(n, len(u)), random_state=seed)
    _save("pm_third_sample", smp, ("id",))

    def one(t):
        for k in range(3):
            try:
                d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
                return [(t, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]
            except Exception:  # noqa: BLE001
                time.sleep(2 * (k + 1))
        return []

    rows = []

    def save():
        px = pd.DataFrame(rows, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
        px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
        px["tk"] = px.ts + pd.to_timedelta(px.res, unit="s")
        return _save("pm_third_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))

    with ThreadPoolExecutor(10) as ex:
        for i, r in enumerate(ex.map(one, list(smp.token))):
            rows += r
            if i % 2000 == 1999:
                print(i + 1, len(rows), flush=True)
                save()
    return save()


PM_CRYPTO = r"multi-strikes-weekly|neg-risk-weekly|daily-neg-risk|weekly-brackets|multi-strikes-daily|above-daily"


def pm_crypto_prices():
    """Every pm_universe crypto price market that resolves a day or more after listing (weekly multi-strikes, weekly
    and daily price ranges): pm_crypto_markets, and 12-hour price histories of the first outcome as pm_crypto_prices."""
    from concurrent.futures import ThreadPoolExecutor
    u = pd.read_parquet(paths.HIST / "pm_universe.parquet")
    c = u[u.series.fillna("").str.contains(PM_CRYPTO, regex=True) & u.p0.isin([0.0, 1.0])]
    _save("pm_crypto_markets", c, ("id",))

    def one(t):
        for k in range(3):
            try:
                d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
                return [(t, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]
            except Exception:  # noqa: BLE001
                time.sleep(2 * (k + 1))
        return []

    rows = []
    with ThreadPoolExecutor(10) as ex:
        for r in ex.map(one, list(c.token)):
            rows += r
    px = pd.DataFrame(rows, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
    px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
    px["tk"] = px.ts + pd.to_timedelta(px.res, unit="s")
    return _save("pm_crypto_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))


PM_CRYPTO26 = ("btc-multi-strikes-weekly", "ethereum-multi-strikes-weekly", "solana-multi-strikes-weekly", "xrp-multi-strikes-weekly",
               "bitcoin-neg-risk-weekly", "ethereum-neg-risk-weekly", "solana-neg-risk-weekly", "xrp-neg-risk-weekly")


def pm_crypto26(since="2025-12-10"):
    """H43 test data: every closed event of the crypto price series above that resolves after `since` (gamma events
    keyset, gzip), its markets resolved 0/1 (pm_crypto26_markets) and 12-hour first-outcome prices (pm_crypto26_prices)."""
    from concurrent.futures import ThreadPoolExecutor
    rows = []
    for ser in PM_CRYPTO26:
        cur = None
        while True:
            u = f"https://gamma-api.polymarket.com/events/keyset?series_slug={ser}&closed=true&limit=100" + (f"&after_cursor={cur}" if cur else "")
            r = subprocess.run(["curl", "-s", "--compressed", "--max-time", "60", u], capture_output=True, text=True)
            d = json.loads(r.stdout)
            for e in d.get("events", []):
                if (e.get("endDate") or "") <= since:
                    continue
                for m in e.get("markets", []):
                    try:
                        tok = json.loads(m["clobTokenIds"])[0]
                        op = [float(x) for x in json.loads(m["outcomePrices"])]
                    except Exception:  # noqa: BLE001
                        continue
                    rows.append({"id": str(m["id"]), "q": m.get("question", ""), "slug": m.get("slug", ""), "event": e.get("slug", ""),
                                 "series": ser, "end": m.get("endDate") or e.get("endDate"), "token": tok, "p0": op[0],
                                 "ts": pd.Timestamp(m.get("closedTime") or e.get("endDate"))})
            cur = d.get("next_cursor")
            if not cur or not d.get("events"):
                break
    mk = pd.DataFrame(rows)
    mk["ts"] = pd.to_datetime(mk.ts, utc=True, format="mixed")
    mk = mk[mk.p0.isin([0.0, 1.0])].drop_duplicates("id")
    _save("pm_crypto26_markets", mk, ("id",))

    def one(t):
        for k in range(3):
            try:
                d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
                return [(t, x["timestamp"], float(x["price"]), int(x.get("resolution_seconds") or 43200)) for x in d.get("data", [])]
            except Exception:  # noqa: BLE001
                time.sleep(2 * (k + 1))
        return []

    out = []
    with ThreadPoolExecutor(10) as ex:
        for r in ex.map(one, list(mk.token)):
            out += r
    px = pd.DataFrame(out, columns=["token", "t", "p", "res"]).drop_duplicates(["token", "t"])
    px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
    px["tk"] = px.ts  # the 12-hour point is the price AT its timestamp (checked on 1-minute data, 25 Dec 2026)
    return _save("pm_crypto26_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))


def binance_spot_1h(symbols=("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"), years=(2024, 2025, 2026)):
    """Hourly spot klines from data.binance.vision monthly zips (then daily zips for the current month).
    ts = candle close time = when the close is known."""
    import zipfile
    fr = []
    for s in symbols:
        for y in years:
            for m in range(1, 13):
                url = f"https://data.binance.vision/data/spot/monthly/klines/{s}/1h/{s}-1h-{y}-{m:02d}.zip"
                r = subprocess.run(["curl", "-sf", "--max-time", "120", url], capture_output=True)
                if r.returncode:
                    continue
                with zipfile.ZipFile(io.BytesIO(r.stdout)) as z:
                    d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4])
                d.columns = ["t", "c"]
                d["sym"] = s[:-4]
                fr.append(d)
    df = pd.concat(fr)
    df["t"] = np.where(df.t > 1e14, df.t // 1000, df.t)  # 2025+ files are in microseconds
    df["ts"] = pd.to_datetime(df.t, unit="ms", utc=True) + pd.Timedelta(hours=1)
    df["tk"] = df.ts
    return _save("binance_spot_1h", df[["ts", "sym", "c", "tk"]], ("sym", "ts"))


def nbm_klga(start="2025-01-10", end=None, cycles=(9, 21), station="KLGA"):
    """NOAA National Blend of Models station text (NBS) from the AWS open bucket: daytime max temperature forecast TXN
    and its spread XND for one station, every day, at the given cycles. Only the station's block is fetched (HTTP
    range around its usual offset, widened if needed). tk = cycle time + 2 h (the text is out ~1 h after the cycle).
    valid = local date of the daytime max (the TXN column at 00Z belongs to the previous UTC date)."""
    from concurrent.futures import ThreadPoolExecutor
    end = end or (pd.Timestamp.utcnow().normalize() - DAY).strftime("%Y-%m-%d")
    base = "https://noaa-nbm-grib2-pds.s3.amazonaws.com/blend.{d}/{c:02d}/text/blend_nbstx.t{c:02d}z"

    def block(txt):
        i = txt.find(f" {station} ")
        while i >= 0 and "NBS GUIDANCE" not in txt[i:i + 80]:
            i = txt.find(f" {station} ", i + 1)
        if i < 0:
            return None
        return txt[i:i + 4000].split("\n")

    def one(arg):
        d, c = arg
        url = base.format(d=d.strftime("%Y%m%d"), c=c)
        for lo, hi in ((16_600_000, 18_600_000), (14_000_000, 21_500_000), (0, 31_000_000)):
            r = subprocess.run(["curl", "-sf", "--max-time", "60", "-r", f"{lo}-{hi}", url], capture_output=True)
            if r.returncode:
                return []
            b = block(r.stdout.decode("latin-1"))
            if b:
                break
        else:
            return []
        rows = {ln[:5].strip(): ln for ln in b[1:25]}
        if "FHR" not in rows or "TXN" not in rows:
            return []
        run = pd.Timestamp(d, tz="UTC") + pd.Timedelta(hours=c)
        fhr = {m.end(): int(m.group()) for m in re.finditer(r"\d+", rows["FHR"][5:])}
        xnd = {m.end(): int(m.group()) for m in re.finditer(r"-?\d+", rows.get("XND", "")[5:])}
        out = []
        for m in re.finditer(r"-?\d+", rows["TXN"][5:]):
            if m.end() not in fhr:
                continue
            v = run + pd.Timedelta(hours=fhr[m.end()])
            if v.hour not in (0, 1):      # daytime max columns sit at 00Z (01Z in winter on some cycles)
                continue
            out.append({"run": run, "valid": (v - DAY).date().isoformat(), "fhr": fhr[m.end()], "txn": int(m.group()),
                        "xnd": xnd.get(m.end())})
        return out

    args = [(d, c) for d in pd.date_range(start, end) for c in cycles]
    rows = []
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(one, args):
            rows += r
    df = pd.DataFrame(rows)
    df["ts"] = df.run
    df["tk"] = df.run + pd.Timedelta(hours=2)
    df["station"] = station
    return _save(f"nbm_{station.lower()}", df, ("run", "valid"))


def pm_weather(series="nyc-daily-weather", until=None, after=None, tag="pm_wx_nyc"):
    """Polymarket daily highest-temperature markets of one city (gamma events keyset, gzip): <tag>_markets with the
    bucket bounds parsed from the question, and 12-hour first-outcome prices <tag>_prices (price AT its timestamp).
    `until` / `after` (YYYY-MM-DD) select events by end date, so a test year can be downloaded only after registration."""
    from concurrent.futures import ThreadPoolExecutor
    rows, cur = [], None
    while True:
        u = f"https://gamma-api.polymarket.com/events/keyset?series_slug={series}&closed=true&limit=100" + (f"&after_cursor={cur}" if cur else "")
        d = json.loads(subprocess.run(["curl", "-s", "--compressed", "--max-time", "60", u], capture_output=True, text=True).stdout)
        for e in d.get("events", []):
            ed = (e.get("endDate") or "")[:10]
            if (until and ed > until) or (after and ed <= after):
                continue
            for m in e.get("markets", []):
                try:
                    tok = json.loads(m["clobTokenIds"])[0]
                    op = [float(x) for x in json.loads(m["outcomePrices"])]
                except Exception:  # noqa: BLE001
                    continue
                q = m.get("question", "")
                lo = hi = None
                r1 = re.search(r"between (-?\d+)-(-?\d+)°F", q)
                r2 = re.search(r"(-?\d+)°F or (below|lower)", q)
                r3 = re.search(r"(-?\d+)°F or (higher|above)", q)
                r4 = re.search(r"be (-?\d+)°F on", q)
                if r1: lo, hi = int(r1.group(1)), int(r1.group(2))
                elif r2: lo, hi = -99, int(r2.group(1))
                elif r3: lo, hi = int(r3.group(1)), 199
                elif r4: lo = hi = int(r4.group(1))
                rows.append({"id": str(m["id"]), "q": q, "event": e.get("slug", ""), "end": e.get("endDate"), "token": tok,
                             "p0": op[0], "lo": lo, "hi": hi, "ts": pd.Timestamp(m.get("closedTime") or e.get("endDate"))})
        cur = d.get("next_cursor")
        if not cur or not d.get("events"):
            break
    mk = pd.DataFrame(rows)
    mk["ts"] = pd.to_datetime(mk.ts, utc=True, format="mixed")
    mk = mk[mk.p0.isin([0.0, 1.0])].drop_duplicates("id")
    _save(f"{tag}_markets", mk, ("id",))

    def one(t):
        for k in range(3):
            try:
                d = _curl_json(f"https://data-api.polymarket.com/v2/prices-history?token_id={t}&interval=max")
                return [(t, x["timestamp"], float(x["price"])) for x in d.get("data", [])]
            except Exception:  # noqa: BLE001
                time.sleep(2 * (k + 1))
        return []

    out = []
    with ThreadPoolExecutor(10) as ex:
        for r in ex.map(one, list(mk.token)):
            out += r
    px = pd.DataFrame(out, columns=["token", "t", "p"]).drop_duplicates(["token", "t"])
    px["ts"] = pd.to_datetime(px.t, unit="s", utc=True)
    px["tk"] = px.ts
    return _save(f"{tag}_prices", px[["token", "ts", "p", "tk"]], ("token", "ts"))


def pm_trades(markets="pm_crypto_markets", out="pm_crypto_trades", max_pages=100, workers=10, wallets=False):
    """Full trade tape (data-api v2 trades?condition_id=, newest first, cursor pages of 500) of every market in
    `markets`: id, ts (UTC), first (trade on the first-outcome token), buy (taker side BUY), price, size. A trade is
    known at its own timestamp. Condition ids come from gamma /markets?id=... in batches of 40. Each market is cached
    as its own parquet under db/cache/<out>/ so a cut download resumes. wallets=True also keeps the trader's proxy
    wallet and the transaction hash (public on-chain data; never joined to names here)."""
    from concurrent.futures import ThreadPoolExecutor
    cache = paths.HIST.parent / "cache" / out
    cache.mkdir(parents=True, exist_ok=True)
    mk = pd.read_parquet(paths.HIST / f"{markets}.parquet")
    ids = [str(x) for x in mk.id if not (cache / f"{x}.parquet").exists()]
    cond = {}

    def batch(chunk):
        q = "&".join(f"id={x}" for x in chunk)
        r = subprocess.run(["curl", "-s", "--compressed", "--max-time", "60", f"https://gamma-api.polymarket.com/markets?{q}&limit=50&closed=true"], capture_output=True, text=True)
        try:
            return [(str(m["id"]), m["conditionId"], json.loads(m["clobTokenIds"])[0]) for m in json.loads(r.stdout)]
        except Exception:  # noqa: BLE001
            return []

    with ThreadPoolExecutor(6) as ex:
        for res in ex.map(batch, [ids[i:i + 40] for i in range(0, len(ids), 40)]):
            for i, c, t in res:
                cond[i] = (c, t)
    print(f"pm_trades: {len(cond)} of {len(ids)} markets to fetch", flush=True)

    def one(i):
        c, tok0 = cond[i]
        rows, cur = [], None
        for _ in range(max_pages):
            d = None
            for k in range(4):
                try:
                    d = _curl_json(f"https://data-api.polymarket.com/v2/trades?condition_id={c}&limit=500" + (f"&cursor={cur}" if cur else ""))
                    break
                except Exception:  # noqa: BLE001
                    time.sleep(2 * (k + 1))
            if d is None:
                return 0  # not cached: retried on the next run
            x = d.get("data") or []
            rows += [(t["timestamp"], t["token_id"] == tok0, t["side"] == "BUY", t["price"], t["size"])
                     + ((t.get("proxy_wallet"), t.get("transaction_hash")) if wallets else ()) for t in x]
            cur = (d.get("pagination") or {}).get("next_cursor")
            if not x or not cur or not (d.get("pagination") or {}).get("has_more", True):
                break
        df = pd.DataFrame(rows, columns=["t", "first", "buy", "price", "size"] + (["wallet", "tx"] if wallets else []))
        df = df.astype({"t": "int64", "first": bool, "buy": bool, "price": "float32", "size": "float32"})
        df.to_parquet(cache / f"{i}.parquet", index=False)
        return 1

    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(one, list(cond))):
            done += r
            if k % 250 == 0:
                print(f"  {k}/{len(cond)}", flush=True)
    fr = []
    for f in cache.glob("*.parquet"):
        d = pd.read_parquet(f)
        d["id"] = f.stem
        d["n"] = np.arange(len(d), dtype="int32")  # tape position (0 = newest): identical fills in one second stay apart
        fr.append(d)
    df = pd.concat(fr, ignore_index=True)
    df["ts"] = pd.to_datetime(df.t, unit="s", utc=True)
    df["tk"] = df.ts
    return _save(out, df.drop(columns="t"), ("id", "n"))


def binance_spot_1m(symbols=("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"), start="2024-12", end=None):
    """1-minute spot closes from data.binance.vision: monthly zips, then daily zips for months not yet packed.
    ts = candle close time = when the close is known. Needed for trade-level tests, where an hourly close can be
    an hour stale."""
    import zipfile
    from concurrent.futures import ThreadPoolExecutor
    end = end or pd.Timestamp.utcnow().strftime("%Y-%m")

    def get(url):
        r = subprocess.run(["curl", "-sf", "--max-time", "300", url], capture_output=True)
        if r.returncode:
            return None
        with zipfile.ZipFile(io.BytesIO(r.stdout)) as z:
            d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4])
        d.columns = ["t", "c"]
        return d

    jobs = []
    for s in symbols:
        for mo in pd.period_range(start, end, freq="M"):
            jobs.append((s, mo))

    def one(job):
        s, mo = job
        base = "https://data.binance.vision/data/spot"
        d = get(f"{base}/monthly/klines/{s}/1m/{s}-1m-{mo}.zip")
        if d is None:
            days = [get(f"{base}/daily/klines/{s}/1m/{s}-1m-{day:%Y-%m-%d}.zip") for day in pd.date_range(mo.start_time, mo.end_time.normalize())]
            days = [x for x in days if x is not None]
            if not days:
                return None
            d = pd.concat(days)
        d["sym"] = s[:-4]
        return d

    with ThreadPoolExecutor(6) as ex:
        fr = [x for x in ex.map(one, jobs) if x is not None]
    df = pd.concat(fr)
    df["t"] = np.where(df.t > 1e14, df.t // 1000, df.t)
    df["ts"] = pd.to_datetime(df.t, unit="ms", utc=True) + pd.Timedelta(minutes=1)
    df["tk"] = df.ts
    df["c"] = df.c.astype("float32")
    return _save("binance_spot_1m", df[["ts", "sym", "c", "tk"]], ("sym", "ts"))


def deribit_dvol(currencies=("BTC", "ETH"), start="2024-12-01", end=None):
    """Deribit DVOL (30-day implied volatility index, annualised %), hourly OHLC. ts = hour close = when known."""
    end = pd.Timestamp(end or pd.Timestamp.utcnow()).tz_localize(None) if end else pd.Timestamp.utcnow().tz_localize(None)
    rows = []
    for c in currencies:
        t1 = int(end.timestamp() * 1000)
        t0 = int(pd.Timestamp(start).timestamp() * 1000)
        while t1 > t0:
            d = _curl_json(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={c}&start_timestamp={t0}"
                           f"&end_timestamp={t1}&resolution=3600")["result"]
            x = d.get("data") or []
            if not x:
                break
            rows += [(c, r[0], r[4]) for r in x]
            t1 = min(r[0] for r in x) - 1
            if not d.get("continuation"):
                break
    df = pd.DataFrame(rows, columns=["sym", "t", "dvol"])
    df["ts"] = pd.to_datetime(df.t, unit="ms", utc=True) + pd.Timedelta(hours=1)
    df["tk"] = df.ts
    return _save("deribit_dvol", df[["ts", "sym", "dvol", "tk"]], ("sym", "ts"))


def deribit_options(currencies=("BTC", "ETH"), start="2025-01-25", end="2025-12-10", max_days=10, workers=8, out="deribit_opt"):
    """Deribit option trades (history.deribit.com, public) with expiry at most `max_days` after the trade: ts, sym,
    expiry (08:00 UTC), strike, cp, iv (%), index price, amount. One cached parquet per currency-day under
    db/cache/<out>/ so the download resumes. A trade is known at its timestamp."""
    from concurrent.futures import ThreadPoolExecutor
    cache = paths.HIST.parent / "cache" / out
    cache.mkdir(parents=True, exist_ok=True)
    MON = {m: i + 1 for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}

    def expiry(name):
        dd = name.split("-")[1]
        return pd.Timestamp(year=2000 + int(dd[-2:]), month=MON[dd[-5:-2]], day=int(dd[:-5]), hour=8, tz="UTC").value // 10**6

    def one(job):
        c, day = job
        f = cache / f"{c}_{day:%Y%m%d}.parquet"
        if f.exists():
            return
        s = int(day.timestamp() * 1000)
        e = s + 86400000 - 1
        rows = []
        while True:
            d = None
            for k in range(5):
                try:
                    d = _curl_json(f"https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time?currency={c}"
                                   f"&kind=option&start_timestamp={s}&end_timestamp={e}&count=1000&sorting=desc")["result"]
                    break
                except Exception:  # noqa: BLE001
                    time.sleep(2 * (k + 1))
            if d is None:
                return
            tr = d.get("trades") or []
            for t in tr:
                nm = t["instrument_name"]
                x = expiry(nm)
                if x - t["timestamp"] <= max_days * 86400000:
                    p = nm.split("-")
                    rows.append((t["timestamp"], x, float(p[2]), p[3] == "C", t.get("iv"), t["index_price"], t["amount"], t["price"]))
            if not d.get("has_more") or not tr:
                break
            e = tr[-1]["timestamp"] - 1
        pd.DataFrame(rows, columns=["t", "x", "k", "call", "iv", "idx", "amt", "px"]).to_parquet(f, index=False)

    jobs = [(c, d) for c in currencies for d in pd.date_range(start, end, tz="UTC")]
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, jobs))
    fr = []
    for f in sorted(cache.glob("*.parquet")):
        d = pd.read_parquet(f)
        d["sym"] = f.stem.split("_")[0]
        fr.append(d)
    df = pd.concat(fr, ignore_index=True)
    df["ts"] = pd.to_datetime(df.t, unit="ms", utc=True)
    df["expiry"] = pd.to_datetime(df.x, unit="ms", utc=True)
    df["tk"] = df.ts
    df = df.drop(columns=["t", "x"])
    df["n"] = np.arange(len(df))
    return _save(out, df, ("n",))


PM_UPDOWN = ("btc-up-or-down-5m", "eth-up-or-down-5m", "sol-up-or-down-5m", "xrp-up-or-down-5m")


def pm_updown(series=PM_UPDOWN, out="pm_updown5"):
    """Every closed Polymarket «Up or Down» 5-minute market of the series above (gamma events keyset, gzip): asset,
    window start / end (UTC), condition id, Up / Down tokens, up (1 = resolved Up, nan = unresolved), volume, fees,
    resolution source (the Chainlink stream; later markets use a 60 s TWAP stream), event version, price to beat and
    final price (Chainlink values from eventMetadata, when present) and the taker fee schedule (rate, exponent).
    ts = window end = when the outcome is known (resolution itself comes minutes later)."""
    from concurrent.futures import ThreadPoolExecutor

    def one(ser):
        rows, cur = [], None
        while True:
            u = f"https://gamma-api.polymarket.com/events/keyset?series_slug={ser}&closed=true&limit=100" + (f"&after_cursor={cur}" if cur else "")
            d = None
            for k in range(5):
                try:
                    d = _curl_json(u)
                    break
                except Exception:  # noqa: BLE001
                    time.sleep(3 * (k + 1))
            if d is None:
                break
            for e in d.get("events", []):
                for m in e.get("markets", []):
                    try:
                        op = [float(x) for x in json.loads(m.get("outcomePrices") or "[]")]
                        tok = json.loads(m.get("clobTokenIds") or "[]")
                    except ValueError:
                        continue
                    up = 1.0 if op[:2] == [1.0, 0.0] else 0.0 if op[:2] == [0.0, 1.0] else np.nan
                    em = e.get("eventMetadata") or {}
                    fs = m.get("feeSchedule") or {}
                    rows.append((ser.split("-")[0].upper(), str(m["id"]), m.get("eventStartTime") or e.get("startTime"), m.get("endDate"),
                                 m.get("conditionId"), tok[0] if tok else None, tok[1] if len(tok) > 1 else None, up,
                                 float(m.get("volume") or 0), bool(m.get("feesEnabled")), e.get("resolutionSource"), e.get("version"),
                                 em.get("priceToBeat"), em.get("finalPrice"), fs.get("rate"), fs.get("exponent")))
            cur = d.get("next_cursor")
            if not cur or not d.get("events"):
                break
        return rows

    with ThreadPoolExecutor(len(series)) as ex:
        rows = [r for res in ex.map(one, series) for r in res]
    df = pd.DataFrame(rows, columns=["asset", "id", "start", "end", "cond", "tok_up", "tok_down", "up", "volume", "fees", "src", "ver",
                                     "ptb", "final", "fee_rate", "fee_exp"])
    df["start"] = pd.to_datetime(df.start, utc=True, format="mixed")
    df["ts"] = pd.to_datetime(df.end, utc=True, format="mixed")
    df["tk"] = df.ts
    return _save(out, df.drop(columns="end"), ("id",))


def binance_spot_1s(symbols=("BTCUSDT",), start="2026-01", end=None, workers=3):
    """1-second spot klines from data.binance.vision (monthly zips, daily zips for months not yet packed), one parquet
    per symbol-month under hist/binance_1s/: t (UTC seconds of the candle close = when known), c (close), v (base
    volume), tb (taker-buy base volume). For the 5-minute Up or Down markets."""
    import zipfile
    from concurrent.futures import ThreadPoolExecutor
    end = end or pd.Timestamp.utcnow().strftime("%Y-%m")
    outd = paths.HIST / "binance_1s"
    outd.mkdir(parents=True, exist_ok=True)

    def get(url):
        r = subprocess.run(["curl", "-sf", "--max-time", "900", url], capture_output=True)
        if r.returncode:
            return None
        with zipfile.ZipFile(io.BytesIO(r.stdout)) as z:
            d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4, 5, 9])
        d.columns = ["t", "c", "v", "tb"]
        return d

    def one(job):
        s, mo = job
        f = outd / f"{s[:-4]}_{mo}.parquet"
        if f.exists():
            return
        base = "https://data.binance.vision/data/spot"
        d = get(f"{base}/monthly/klines/{s}/1s/{s}-1s-{mo}.zip")
        if d is None:
            days = [get(f"{base}/daily/klines/{s}/1s/{s}-1s-{day:%Y-%m-%d}.zip") for day in pd.date_range(mo.start_time, mo.end_time.normalize())]
            days = [x for x in days if x is not None]
            if not days:
                return
            d = pd.concat(days)
        t = np.where(d.t > 1e14, d.t // 1000, d.t) // 1000 + 1
        pd.DataFrame({"t": t.astype("int64"), "c": d.c.astype("float32"), "v": d.v.astype("float32"),
                      "tb": d.tb.astype("float32")}).to_parquet(f, index=False)
        print(f"  {f.name}: {len(d)} rows", flush=True)

    jobs = [(s, mo) for s in symbols for mo in pd.period_range(start, end, freq="M")]
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, jobs))
    return sorted(outd.glob("*.parquet"))


def ecmwf_points(start="2026-02-01", end="2026-12-15", runs=("00",), steps=tuple(range(9, 85, 3)), params=("mx2t3", "mn2t3"),
                 stations="wx_stations", workers=8):
    """ECMWF IFS HRES open data (Google Cloud mirror ecmwf-open-data; the AWS bucket throttles with 503 SlowDown; 0.25 deg) at the Polymarket weather stations: for each run,
    step and parameter, byte-range download of that one GRIB2 field (from the step's .index), bilinear value at every
    station, in kelvin. mx2t3 / mn2t3 = max / min 2 m temperature over the 3 h ending at the step. A run is public about
    7-8 h after its nominal time (use run + 8 h as known). Each run is cached under db/cache/ecmwf_pts/; needs eccodes."""
    import eccodes
    from concurrent.futures import ThreadPoolExecutor
    B = "https://storage.googleapis.com/ecmwf-open-data"
    cache = paths.HIST.parent / "cache" / "ecmwf_pts"
    cache.mkdir(parents=True, exist_ok=True)
    st = pd.read_csv(paths.HIST / f"{stations}.csv")
    lat, lon = st.lat.to_numpy(float), st.lon.to_numpy(float)

    def get(url, rng=None, tries=12):
        # the bucket throttles (503 SlowDown): exponential backoff with jitter
        for k in range(tries):
            req = urllib.request.Request(url, headers={"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return r.read()
            except Exception:  # noqa: BLE001
                time.sleep(min(30.0, 0.5 * 2 ** k) * (0.5 + np.random.rand()))
        return None

    def values(buf):
        h = eccodes.codes_new_from_message(buf)
        ni, nj = eccodes.codes_get(h, "Ni"), eccodes.codes_get(h, "Nj")
        la1, lo1 = eccodes.codes_get(h, "latitudeOfFirstGridPointInDegrees"), eccodes.codes_get(h, "longitudeOfFirstGridPointInDegrees")
        v = eccodes.codes_get_values(h).reshape(nj, ni)
        eccodes.codes_release(h)
        y = (la1 - lat) / 0.25
        x = ((lon - lo1) / 0.25) % ni
        i0, j0 = np.floor(y).astype(int), np.floor(x).astype(int)
        fy, fx = y - i0, x - j0
        i1, j1 = np.minimum(i0 + 1, nj - 1), (j0 + 1) % ni
        return (v[i0, j0] * (1 - fy) * (1 - fx) + v[i1, j0] * fy * (1 - fx) + v[i0, j1] * (1 - fy) * fx + v[i1, j1] * fy * fx)

    def one(run):
        f = cache / f"{run:%Y%m%d%H}.parquet"
        if f.exists():
            return 1
        rows = []
        for stp in steps:
            stem = f"{B}/{run:%Y%m%d}/{run:%H}z/ifs/0p25/oper/{run:%Y%m%d%H}0000-{stp}h-oper-fc"
            ix = get(stem + ".index")
            if ix is None:
                return 0
            fl = []
            for line in ix.decode().splitlines():
                try:
                    d = json.loads(line)
                except Exception:  # noqa: BLE001
                    continue
                if d.get("param") in params:
                    fl.append(d)
            if not fl:
                continue
            a, z = min(d["_offset"] for d in fl), max(d["_offset"] + d["_length"] for d in fl)
            buf = get(stem + ".grib2", (a, z - 1))  # one request for all wanted fields of the step
            if buf is None:
                return 0
            for d in fl:
                o = d["_offset"] - a
                for c, k in zip(st.city, values(buf[o:o + d["_length"]])):
                    rows.append((run, stp, d["param"], c, float(k)))
        pd.DataFrame(rows, columns=["run", "step", "param", "city", "k"]).astype({"step": "int16", "k": "float32"}).to_parquet(f, index=False)
        return 1

    todo = [pd.Timestamp(f"{d:%Y-%m-%d} {h}:00") for d in pd.date_range(start, end) for h in runs]
    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for n, r in enumerate(ex.map(one, todo)):
            done += r
            if n % 25 == 0:
                print(f"  {n}/{len(todo)} runs", flush=True)
    fr = [pd.read_parquet(f) for f in sorted(cache.glob("*.parquet"))]
    out = pd.concat(fr, ignore_index=True)
    out.to_parquet(paths.HIST / "ecmwf_pts.parquet", index=False)
    print(f"ecmwf_points: {done}/{len(todo)} runs, {len(out)} rows → hist/ecmwf_pts.parquet", flush=True)


SOURCES = {"stablecoins": stablecoins, "coinmetrics": coinmetrics, "hl_funding": hl_funding, "hl_candles": hl_candles,
           "binance_funding": binance_funding, "binance_klines": binance_klines, "etf_flows": etf_flows,
           "fred_daily": fred_daily, "alfred_releases": alfred_releases, "eia_futures": eia_futures,
           "cftc_legacy": cftc_legacy, "squeeze_gex": squeeze_gex, "yahoo_daily": yahoo_daily, "yahoo_vol": yahoo_vol, "yahoo_vix_etp": yahoo_vix_etp, "fred_cpi": fred_cpi, "rates_3m": rates_3m,
           "alfred_more": alfred_more, "fred_weekly": fred_weekly, "polymarket_macro": polymarket_macro,
           "polymarket_fed": polymarket_fed,
           "polymarket_other": polymarket_other, "pm_universe": pm_universe, "pm_universe_prices": pm_universe_prices, "pm_fresh_prices": pm_fresh_prices, "pm_third_prices": pm_third_prices, "pm_crypto_prices": pm_crypto_prices, "pm_crypto26": pm_crypto26, "binance_spot_1h": binance_spot_1h, "nbm_klga": nbm_klga, "pm_weather": pm_weather, "pm_trades": pm_trades, "binance_spot_1m": binance_spot_1m, "deribit_dvol": deribit_dvol, "deribit_options": deribit_options, "pm_updown": pm_updown, "binance_spot_1s": binance_spot_1s, "ecmwf_points": ecmwf_points,
           "hl_daily": hl_daily_all, "yahoo_btc_1h": yahoo_btc_1h, "binance_vision_btc": binance_vision_btc, "hl_funding_all": hl_funding_universe}


def run(names):
    names = list(SOURCES) if names in (["all"], []) else names
    for n in names:
        try:
            SOURCES[n]()
        except Exception as e:  # one dead source must not stop the rest
            print(f"{n}: FAILED ({type(e).__name__}: {e})")
