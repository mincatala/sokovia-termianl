"""One-off backfills of sources that publish their own history for free.

Each dataset is a Parquet in db/hist with `ts` (UTC time the value refers to) and `tk` (the earliest UTC time
we could have known it). For daily data `tk` is set conservatively to the end of the day plus a lag, so a
backtest that joins on `tk` cannot peek. Run from the PC: `python -m sokoresearch backfill <name|all>`."""
import json
import re
import time
import urllib.parse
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


FRED_DAILY = ("DGS2", "DGS10", "DTWEXBGS", "DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXSZUS", "DEXCAUS", "DEXUSAL")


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


def yahoo_daily(symbols=("^GSPC", "GC=F") + ETF_TREND + ETF_XS):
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
    return _save("yahoo_daily", df, ("sym", "ts"))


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


SOURCES = {"stablecoins": stablecoins, "coinmetrics": coinmetrics, "hl_funding": hl_funding, "hl_candles": hl_candles,
           "binance_funding": binance_funding, "binance_klines": binance_klines, "etf_flows": etf_flows,
           "fred_daily": fred_daily, "alfred_releases": alfred_releases, "eia_futures": eia_futures,
           "cftc_legacy": cftc_legacy, "squeeze_gex": squeeze_gex, "yahoo_daily": yahoo_daily, "rates_3m": rates_3m,
           "alfred_more": alfred_more, "fred_weekly": fred_weekly, "polymarket_macro": polymarket_macro,
           "polymarket_fed": polymarket_fed,
           "polymarket_other": polymarket_other}


def run(names):
    names = list(SOURCES) if names in (["all"], []) else names
    for n in names:
        try:
            SOURCES[n]()
        except Exception as e:  # one dead source must not stop the rest
            print(f"{n}: FAILED ({type(e).__name__}: {e})")
