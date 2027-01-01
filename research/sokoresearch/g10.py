"""G10 rates for the FX repricing engine (FX tab › RATES REPRICING and study FX1).

One long table per day and currency: policy rate (pol), 3/6/12-month market rates (r3, r6, r12) and the 2-year
government yield (y2), each from the central bank or debt office that publishes it, free and without a key.
Where no OIS is published the short tenors are bills or a fitted government curve: their level carries a
term / credit / convenience premium, so the terminal reads their changes, not their level, as the repricing.

    python -m sokoresearch g10 backfill      → hist/g10_rates.parquet, hist/g10_fx.parquet
    python -m sokoresearch g10 json OUT      → g10.json for the artifact (last ~2 years, packed)

Sources (checked 31 Dec 2026):
  USD  FRED: DFEDTARU/L (target range), DGS3MO, DGS6MO, DGS1, DGS2 (Treasury CMT); Yahoo ZQ (fed funds futures)
  EUR  ECB Data Portal: deposit facility rate, AAA government curve spot 3M/6M/1Y/2Y (Svensson fit, 2004+)
  GBP  Bank of England: Bank Rate (IADB IUDBEDR), OIS spot curve 3M/6M/1Y/2Y (2009+, published ~2 weeks late)
  JPY  Ministry of Finance JGB 1Y/2Y (1974+); policy rate = table below (BoJ decisions)
  AUD  RBA F1 cash rate target, 3/6-month Treasury notes (BABs before they exist); F2 2-year bond
  CAD  Bank of Canada Valet: target overnight rate, T-bills 3M/6M/1Y, 2-year benchmark (2001+)
  CHF  SNB: policy rate, Confederation yields (rendoblid to Jul 2025, then rendoeid bonds interpolated)
  NOK  Norges Bank: key policy rate, T-bills 3/6/12M, 2Y = mean of 12M bill and 3Y bond (2019+)
  SEK  Riksbank SWEA: policy rate, T-bills 3/6/12M, 2-year government bond (1987+)
  NZD  RBNZ blocks scripts (Cloudflare 403): policy rate only, from the table below
"""
import datetime as dt
import io
import json
import subprocess
import sys
import time
import zipfile

import numpy as np
import pandas as pd

from . import paths

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
CCY = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "NOK", "SEK"]
NAMES = {"USD": ("US dollar", "Fed"), "EUR": ("Euro", "ECB"), "GBP": ("British pound", "BoE"), "JPY": ("Japanese yen", "BoJ"),
         "CHF": ("Swiss franc", "SNB"), "CAD": ("Canadian dollar", "BoC"), "AUD": ("Australian dollar", "RBA"),
         "NZD": ("New Zealand dollar", "RBNZ"), "NOK": ("Norwegian krone", "Norges Bank"), "SEK": ("Swedish krona", "Riksbank")}
# Instrument behind each tenor (shown in the terminal next to every number)
INSTR = {
    "USD": {"pol": "Fed funds target (mid)", "r3": "T-bill 3M", "r6": "T-bill 6M", "r12": "Treasury 1Y", "y2": "Treasury 2Y", "fut": "Fed funds futures (CBOT)"},
    "EUR": {"pol": "ECB deposit rate", "r3": "AAA govt curve 3M", "r6": "AAA govt curve 6M", "r12": "AAA govt curve 1Y", "y2": "AAA govt curve 2Y"},
    "GBP": {"pol": "Bank Rate", "r3": "SONIA OIS 3M", "r6": "SONIA OIS 6M", "r12": "SONIA OIS 1Y", "y2": "SONIA OIS 2Y"},
    "JPY": {"pol": "BoJ policy rate", "r12": "JGB 1Y", "y2": "JGB 2Y"},
    "AUD": {"pol": "RBA cash rate target", "r3": "OIS 3M (bank bills − 20 bp since 2023)", "r6": "OIS 6M (bank bills − 32 bp since 2023)", "y2": "ACGB 2Y"},
    "CAD": {"pol": "BoC target overnight", "r3": "T-bill 3M", "r6": "T-bill 6M", "r12": "T-bill 1Y", "y2": "GoC 2Y benchmark"},
    "CHF": {"pol": "SNB policy rate", "r12": "Confederation 1Y", "y2": "Confederation 2Y"},
    "NOK": {"pol": "Norges Bank key rate", "r3": "T-bill 3M", "r6": "T-bill 6M", "r12": "T-bill 12M", "y2": "Govt 2Y (12M bill / 3Y bond mean)"},
    "SEK": {"pol": "Riksbank policy rate", "r3": "T-bill 3M", "r6": "T-bill 6M", "y2": "Govt bond 2Y"},
    "NZD": {"pol": "RBNZ OCR"},
}
# Policy rates with no free daily feed: decision date → new rate. Checked against the banks' own statements.
POL_TABLE = {
    "JPY": [("2016-01-29", -0.10), ("2024-03-19", 0.05), ("2024-07-31", 0.25), ("2025-01-24", 0.50), ("2025-12-19", 0.75),
            ("2026-06-16", 1.00), ("2026-09-18", 1.25), ("2026-12-18", 1.50)],
    "NZD": [("2024-08-14", 5.25), ("2024-10-09", 4.75), ("2024-11-27", 4.25), ("2025-02-19", 3.75), ("2025-04-09", 3.50),
            ("2025-05-28", 3.25), ("2025-08-20", 3.00), ("2025-10-08", 2.50), ("2025-11-26", 2.25), ("2026-07-08", 2.50),
            ("2026-09-02", 2.75), ("2026-12-09", 3.00)],
}
# 2027 decision (announcement) days. Fed: federalreserve.gov FOMC calendar (Oct 26-27 is a strategy-only meeting);
# BoC: bankofcanada.ca 2027 schedule; Norges Bank: norges-bank.no calendar; the rest from macrosetup.com /
# interestratedecision.com (checked 31 Dec 2026; banks can move a meeting).
MEET = {
    "USD": ["2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28", "2027-09-15", "2027-11-17"],
    "EUR": ["2027-02-04", "2027-03-18", "2027-04-29", "2027-06-10", "2027-07-22", "2027-09-09", "2027-10-28", "2027-12-16"],
    "GBP": ["2027-02-04", "2027-03-18", "2027-04-29", "2027-06-17", "2027-07-29", "2027-09-16", "2027-11-04", "2027-12-16"],
    "JPY": ["2027-01-22", "2027-03-18", "2027-04-28", "2027-06-11", "2027-07-22", "2027-09-22", "2027-10-29", "2027-12-17"],
    "CHF": ["2027-03-18", "2027-06-24", "2027-09-23", "2027-12-16"],
    "CAD": ["2027-01-27", "2027-03-03", "2027-04-28", "2027-06-02", "2027-07-21", "2027-09-08", "2027-10-27", "2027-12-08"],
    "AUD": ["2027-02-09", "2027-03-23", "2027-05-04", "2027-06-22", "2027-08-10", "2027-09-28", "2027-11-02", "2027-12-14"],
    "NZD": ["2027-02-10", "2027-03-17", "2027-05-05", "2027-06-16", "2027-08-04", "2027-09-15", "2027-10-27", "2027-12-08"],
    "NOK": ["2027-01-21", "2027-03-18", "2027-05-05", "2027-06-17", "2027-08-19", "2027-09-23", "2027-11-04", "2027-12-16"],
    "SEK": ["2027-02-03", "2027-03-24", "2027-05-05", "2027-06-22", "2027-08-18", "2027-09-22", "2027-11-03", "2027-12-15"],
}
FX_FRED = {"EUR": ("DEXUSEU", 1), "GBP": ("DEXUSUK", 1), "AUD": ("DEXUSAL", 1), "NZD": ("DEXUSNZ", 1),
           "JPY": ("DEXJPUS", -1), "CHF": ("DEXSZUS", -1), "CAD": ("DEXCAUS", -1), "NOK": ("DEXNOUS", -1), "SEK": ("DEXSDUS", -1)}
FX_YAHOO = {"EUR": ("EURUSD=X", 1), "GBP": ("GBPUSD=X", 1), "AUD": ("AUDUSD=X", 1), "NZD": ("NZDUSD=X", 1),
            "JPY": ("JPY=X", -1), "CHF": ("CHF=X", -1), "CAD": ("CAD=X", -1), "NOK": ("NOK=X", -1), "SEK": ("SEK=X", -1)}


def _get(url, binary=False, tries=4):
    ua = [] if "stlouisfed" in url else ["-A", UA]  # FRED answers only curl's own user agent
    for i in range(tries):
        r = subprocess.run(["curl", "-sfL", "--max-time", "240", *ua, url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout if binary else r.stdout.decode("utf-8-sig", "replace")
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"download failed: {url}")


def _rows(ccy, k, s, src):
    s = pd.to_numeric(pd.Series(s), errors="coerce").dropna()
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return pd.DataFrame({"date": s.index, "ccy": ccy, "k": k, "v": s.values, "src": src})


def _fred(i):
    d = pd.read_csv(io.StringIO(_get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}")))
    d.columns = ["date", "v"]
    return pd.to_numeric(d.set_index("date").v, errors="coerce").dropna()


def usd():
    up, lo = _fred("DFEDTARU"), _fred("DFEDTARL")
    old = _fred("DFEDTAR")
    up.index, lo.index, old.index = pd.to_datetime(up.index), pd.to_datetime(lo.index), pd.to_datetime(old.index)
    pol = pd.concat([old[old.index < up.index.min()], (up + lo) / 2])
    out = [_rows("USD", "pol", pol, "FRED DFEDTAR/DFEDTARU-L")]
    for k, i in (("r3", "DGS3MO"), ("r6", "DGS6MO"), ("r12", "DGS1"), ("y2", "DGS2")):
        out.append(_rows("USD", k, _fred(i), "FRED " + i))
    return pd.concat(out)


def _ecb(key):
    t = _get(f"https://data-api.ecb.europa.eu/service/data/{key}?format=csvdata&startPeriod=1999-01-01")
    d = pd.read_csv(io.StringIO(t))
    return d.set_index("TIME_PERIOD").OBS_VALUE


def eur():
    pol = _ecb("FM/D.U2.EUR.4F.KR.DFR.LEV")
    out = [_rows("EUR", "pol", pol, "ECB FM DFR")]
    for k, t in (("r3", "3M"), ("r6", "6M"), ("r12", "1Y"), ("y2", "2Y")):
        out.append(_rows("EUR", k, _ecb(f"YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_{t}"), "ECB YC AAA SR_" + t))
    return pd.concat(out)


def _boe_sheet(xb, want=(0.25, 0.5, 1.0, 2.0)):
    """BoE curve workbook → {tenor years: Series}. Spot-curve sheet: header row with maturities in years."""
    x = pd.ExcelFile(io.BytesIO(xb))
    sh = [s for s in x.sheet_names if "spot" in s.lower() and "short" in s.lower()] or [s for s in x.sheet_names if "spot" in s.lower()]
    raw = x.parse(sh[0], header=None)
    hr = next(i for i in range(10) if str(raw.iloc[i, 0]).strip().lower().startswith("years"))
    mats = pd.to_numeric(raw.iloc[hr, 1:], errors="coerce").values
    body = raw.iloc[hr + 1:].copy()
    body = body[pd.to_datetime(body.iloc[:, 0], errors="coerce").notna()]
    idx = pd.to_datetime(body.iloc[:, 0])
    out = {}
    for w in want:
        j = np.where(np.isclose(mats, w))[0]
        if len(j):
            out[w] = pd.Series(pd.to_numeric(body.iloc[:, j[0] + 1], errors="coerce").values, index=idx)
    return out


def gbp():
    t = _get("https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom=01/Jan/1990"
             "&Dateto=now&SeriesCodes=IUDBEDR&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N")
    d = pd.read_csv(io.StringIO(t))
    pol = pd.Series(d.IUDBEDR.values, index=pd.to_datetime(d.DATE, format="%d %b %Y"))
    out = [_rows("GBP", "pol", pol, "BoE IADB IUDBEDR")]
    series = {}
    for url in ("https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/oisddata.zip",
                "https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/latest-yield-curve-data.zip"):
        z = zipfile.ZipFile(io.BytesIO(_get(url, binary=True)))
        for n in z.namelist():
            if n.lower().startswith("ois"):
                for w, s in _boe_sheet(z.read(n)).items():
                    series.setdefault(w, []).append(s)
    for w, k in ((0.25, "r3"), (0.5, "r6"), (1.0, "r12"), (2.0, "y2")):
        if w in series:
            s = pd.concat(series[w]).dropna()
            out.append(_rows("GBP", k, s[~s.index.duplicated(keep="last")], f"BoE OIS spot {w}y"))
    return pd.concat(out)


def _mof(t):
    lines = [l for l in t.splitlines() if l[:1].isdigit()]
    d = pd.read_csv(io.StringIO("\n".join(lines)), header=None, na_values="-")
    return pd.to_datetime(d[0], format="%Y/%m/%d"), d


def _table_pol(ccy, end):
    tb = POL_TABLE[ccy]
    idx = pd.bdate_range(tb[0][0], end)
    s = pd.Series(np.nan, index=idx)
    for d, v in tb:
        s[s.index >= pd.Timestamp(d)] = v
    return s


def jpy():
    di, d = _mof(_get("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv"))
    ci, c = _mof(_get("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/jgbcme.csv"))
    y1 = pd.concat([pd.Series(d[1].values, index=di), pd.Series(c[1].values, index=ci)])
    y2 = pd.concat([pd.Series(d[2].values, index=di), pd.Series(c[2].values, index=ci)])
    return pd.concat([_rows("JPY", "r12", y1, "MoF JGB 1Y"), _rows("JPY", "y2", y2, "MoF JGB 2Y"),
                      _rows("JPY", "pol", _table_pol("JPY", y2.index.max()), "BoJ statements (table)")])


def _rba(tab):
    t = _get(f"https://www.rba.gov.au/statistics/tables/csv/{tab}-data.csv")
    rows = [r for r in t.splitlines()]
    import csv
    R = list(csv.reader(rows))
    ids = next(r for r in R if r and r[0] == "Series ID")
    body = [r for r in R if r and r[0][:1].isdigit()]
    df = pd.DataFrame([r + [""] * (len(ids) - len(r)) for r in body], columns=ids)
    df.index = pd.to_datetime(df["Series ID"], format="%d-%b-%Y")
    return df.drop(columns="Series ID").apply(pd.to_numeric, errors="coerce")


BAB_OIS = (0.20, 0.32)


def aud():
    f1, f2 = _rba("f1"), _rba("f2")
    # RBA published 3/6-month OIS until Dec 2022; after that bank bills minus their 2011-22 average spread to OIS
    # (20 bp at 3M, 32 bp at 6M; the spread itself moved between 3 and 35 bp, so levels are ± ~15 bp)
    r3 = f1["FIRMMOIS3D"].combine_first(f1["FIRMMBAB90D"] - BAB_OIS[0])
    r6 = f1["FIRMMOIS6D"].combine_first(f1["FIRMMBAB180D"] - BAB_OIS[1])
    return pd.concat([_rows("AUD", "pol", f1["FIRMMCRTD"], "RBA F1 FIRMMCRTD"), _rows("AUD", "r3", r3, "RBA F1 OIS 3M (BAB 90d − 20 bp)"),
                      _rows("AUD", "r6", r6, "RBA F1 OIS 6M (BAB 180d − 32 bp)"), _rows("AUD", "y2", f2["FCMYGBAG2D"], "RBA F2 FCMYGBAG2D")])


def _valet(ids, start="1990-01-01"):
    j = json.loads(_get(f"https://www.bankofcanada.ca/valet/observations/{','.join(ids)}/json?start_date={start}"))
    o = j["observations"]
    return {i: pd.Series({x["d"]: x[i]["v"] for x in o if i in x and x[i].get("v") not in (None, "")}) for i in ids}


def cad():
    v = _valet(["V39079", "TB.CDN.90D.MID", "TB.CDN.180D.MID", "TB.CDN.1Y.MID", "BD.CDN.2YR.DQ.YLD"])
    return pd.concat([_rows("CAD", "pol", v["V39079"], "BoC V39079"), _rows("CAD", "r3", v["TB.CDN.90D.MID"], "BoC TB 90D"),
                      _rows("CAD", "r6", v["TB.CDN.180D.MID"], "BoC TB 180D"), _rows("CAD", "r12", v["TB.CDN.1Y.MID"], "BoC TB 1Y"),
                      _rows("CAD", "y2", v["BD.CDN.2YR.DQ.YLD"], "BoC BD.CDN.2YR")])


def _snb(cube):
    t = _get(f"https://data.snb.ch/api/cube/{cube}/data/csv/en")
    lines = t.splitlines()
    h = next(i for i, l in enumerate(lines) if l.startswith('"Date"'))
    return pd.read_csv(io.StringIO("\n".join(lines[h:])), sep=";")


def chf():
    old = _snb("rendoblid")
    piv = old.pivot_table(index="Date", columns="D0", values="Value")
    piv.index = pd.to_datetime(piv.index)
    e = _snb("rendoeid").pivot_table(index=["Date", "d0"], columns="d1", values="Value").dropna().reset_index()
    def interp(g, m):
        g = g.sort_values("LZ")
        return float(np.interp(m, g.LZ, g.R1)) if g.LZ.min() <= m <= g.LZ.max() else np.nan
    new = e.groupby("Date").apply(lambda g: pd.Series({"1J": interp(g, 1.0), "2J": interp(g, 2.0)}))
    new.index = pd.to_datetime(new.index)
    new = new[new.index > piv.index.max()]
    y1 = pd.concat([piv["1J"], new["1J"]]).dropna()
    y2 = pd.concat([piv["2J"], new["2J"]]).dropna()
    p = _snb("snboffzisa")
    pol = p[p.D0 == "LZ"].set_index("Date").Value.dropna()
    pol.index = pd.to_datetime(pol.index) + pd.offsets.MonthEnd(0)
    pol = pol.reindex(pd.bdate_range(pol.index.min(), y2.index.max())).ffill()
    return pd.concat([_rows("CHF", "pol", pol, "SNB snboffzisa LZ (monthly)"),
                      _rows("CHF", "r12", y1, "SNB rendoblid/rendoeid 1Y"), _rows("CHF", "y2", y2, "SNB rendoblid/rendoeid 2Y")])


def _norges(flow, key):
    t = _get(f"https://data.norges-bank.no/api/data/{flow}/{key}?format=csv&startPeriod=1990-01-01&locale=en")
    d = pd.read_csv(io.StringIO(t), sep=";")
    return pd.to_numeric(d.set_index("TIME_PERIOD").OBS_VALUE.astype(str).str.replace(",", ""), errors="coerce")


def nok():
    pol = _norges("IR", "B.KPRA.SD.")
    r = {k: _norges("GOVT_GENERIC_RATES", f"B.{t}.{i}.") for k, t, i in (("r3", "3M", "TBIL"), ("r6", "6M", "TBIL"), ("r12", "12M", "TBIL"), ("y3", "3Y", "GBON"))}
    y2 = pd.concat([r["r12"], r["y3"]], axis=1).dropna().mean(axis=1)
    return pd.concat([_rows("NOK", "pol", pol, "Norges Bank KPRA")] + [_rows("NOK", k, r[k], f"Norges Bank {k}") for k in ("r3", "r6", "r12")]
                     + [_rows("NOK", "y2", y2, "Norges Bank (12M bill + 3Y bond)/2")])


def _swea(i, start="1987-01-01"):
    end = dt.date.today().isoformat()
    j = json.loads(_get(f"https://api.riksbank.se/swea/v1/Observations/{i}/{start}/{end}"))
    time.sleep(1.2)  # SWEA allows a few calls a minute without a key
    return pd.Series({x["date"]: x["value"] for x in j})


def sek():
    return pd.concat([_rows("SEK", "pol", _swea("SECBREPOEFF", "1994-06-01"), "Riksbank SECBREPOEFF"),
                      _rows("SEK", "r3", _swea("SETB3MBENCH"), "Riksbank SETB3MBENCH"),
                      _rows("SEK", "r6", _swea("SETB6MBENCH"), "Riksbank SETB6MBENCH"),
                      _rows("SEK", "y2", _swea("SEGVB2YC"), "Riksbank SEGVB2YC")])


def nzd():
    return _rows("NZD", "pol", _table_pol("NZD", pd.Timestamp.today()), "RBNZ statements (table)")


FETCH = {"USD": usd, "EUR": eur, "GBP": gbp, "JPY": jpy, "AUD": aud, "CAD": cad, "CHF": chf, "NOK": nok, "SEK": sek, "NZD": nzd}


def fx_fred():
    out = []
    for c, (i, sg) in FX_FRED.items():
        s = _fred(i)
        s.index = pd.to_datetime(s.index)
        out.append(pd.DataFrame({"date": s.index, "ccy": c, "usd": s.values ** sg}))  # USD per unit of ccy
    return pd.concat(out)


def fx_yahoo(rng="2y"):
    out = []
    for c, (sym, sg) in FX_YAHOO.items():
        j = json.loads(_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval=1d"))["chart"]["result"][0]
        ts = pd.to_datetime(j["timestamp"], unit="s").normalize()
        cl = pd.Series(j["indicators"]["quote"][0]["close"], index=ts).dropna()
        cl = cl[~cl.index.duplicated(keep="last")]
        out.append(pd.DataFrame({"date": cl.index, "ccy": c, "usd": cl.values ** sg}))
    return pd.concat(out)


def zq_path(months=13):
    """Fed funds futures: implied average EFFR per calendar month = 100 − price (CBOT contracts on Yahoo)."""
    code = "FGHJKMNQUVXZ"
    t = dt.date.today()
    out = []
    for k in range(months):
        y, m = t.year + (t.month - 1 + k) // 12, (t.month - 1 + k) % 12 + 1
        sym = f"ZQ{code[m - 1]}{str(y)[2:]}.CBT"
        try:
            j = json.loads(_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5d&interval=1d"))["chart"]["result"][0]
            p = j["meta"].get("regularMarketPrice")
            if p:
                out.append([f"{y}-{m:02d}", round(100 - p, 4)])
        except Exception:
            pass
    return out


def backfill(only=None):
    paths.ensure()
    parts, bad = [], {}
    old = None
    if only and (paths.HIST / "g10_rates.parquet").exists():
        old = pd.read_parquet(paths.HIST / "g10_rates.parquet")
        old = old[~old.ccy.isin(only)].drop(columns="tk")
        parts.append(old)
    for c, f in FETCH.items():
        if only and c not in only:
            continue
        try:
            parts.append(f())
            print(c, "ok", len(parts[-1]))
        except Exception as e:  # one bank down must not stop the rest
            bad[c] = repr(e)[:200]
            print(c, "FAILED", bad[c], file=sys.stderr)
    r = pd.concat(parts)
    r["tk"] = r.date + pd.Timedelta(hours=23)  # end-of-day data: known the evening of its date (BoE OIS: weeks later)
    r.to_parquet(paths.HIST / "g10_rates.parquet", index=False)
    fx = fx_fred()
    fx.to_parquet(paths.HIST / "g10_fx.parquet", index=False)
    print("rates", r.shape, "fx", fx.shape, "failed", bad)
    return r, fx


# ---------- static file for the artifact ----------
def _pack(s, nd):
    s = s.dropna()
    if not len(s):
        return None
    ds = s.index
    gaps = [int((ds[i] - ds[i - 1]).days) for i in range(1, len(ds))]
    return [ds[0].strftime("%Y-%m-%d"), gaps, [round(float(v), nd) for v in s.values]]


def to_json(out, days=760, rates=None):
    rates = rates if rates is not None else pd.read_parquet(paths.HIST / "g10_rates.parquet")
    since = pd.Timestamp.today().normalize() - pd.Timedelta(days=days)
    fx = fx_yahoo("5y" if days > 700 else "2y")
    doc = {"t": "g10", "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "src": "static", "ccy": {}, "fx": {}}
    for c in CCY:
        g = rates[(rates.ccy == c) & (rates.date >= since)]
        k = {}
        for kk in ("pol", "r3", "r6", "r12", "y2"):
            s = g[g.k == kk].set_index("date").v.sort_index()
            p = _pack(s, 3)
            if p:
                k[kk] = p
        doc["ccy"][c] = {"n": NAMES[c][0], "cb": NAMES[c][1], "ins": INSTR[c], "k": k, "meet": MEET[c]}
    doc["ccy"]["USD"]["zq"] = zq_path()
    for c in FX_YAHOO:
        s = fx[(fx.ccy == c) & (fx.date >= since)].set_index("date").usd.sort_index()
        doc["fx"][c] = _pack(s, 6)
    txt = json.dumps(doc, separators=(",", ":"))
    open(out, "w").write(txt)
    print(out, len(txt) // 1024, "KB")


def main(argv):
    cmd = argv[0] if argv else "backfill"
    if cmd == "backfill":
        backfill([a.upper() for a in argv[1:]] or None)
    elif cmd == "json":
        to_json(argv[1] if len(argv) > 1 else "g10.json")
    else:
        raise SystemExit("python -m sokoresearch g10 backfill|json OUT")
