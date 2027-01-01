"""Macro by country: indicator dictionary, calendar, surprises, surprise index, forecasts, official series and vintages.

Agent A2 of the PC database (docs: /mnt/project-files/datos-pc/junta/SINTESIS.md). Pure pandas/numpy/stdlib.

    python -m sokoresearch.macro_pais build [ENGINE_DIR]     write the Parquet tables, print the list
    python -m sokoresearch.macro_pais descargar_ff [ENGINE_DIR]   download the ForexFactory history (HF) into db/ext/ff_hist
    python -m sokoresearch.macro_pais dicc HF_CSV [ECAL_DIR]  regenerate data/indicadores.csv (rules + the HF detail text)

Contract: `build(eng) -> list[dict]` writes `eng/db/tablas/...parquet` and returns one dict per table
{nombre, pais, clase, carpeta, fuente, freq, desc, parquet, filas}. `carpeta` = path of the CSV inside Sokovia Datos.

Every Parquet lives under `db/tablas/macro_pais/`: the global tables in `_global/<tabla>.parquet` (names `mp_<tabla>`,
CSV in '4 Forecasts y sorpresas/'), and one Parquet per country and table in `<PAIS>/<tabla>.parquet` (names
`mp_<tabla>_<PAIS>`, the global table filtered on `pais`, CSV in '3 Macro por pais/<PAIS>/<tabla>.csv'), so the mirror
never has to split anything (no `split_pais`). The `mp_` prefix keeps clear of tablas.py (macro_obs, macro_series).

Point in time
- Every time column (`tk*`, `fecha_pub`) is a tz-aware UTC timestamp.
- Live calendar rows come from every hourly capture of the ForexFactory week (`db/raw/ecal`): `tk_consenso` = first
  capture with a consensus strictly before the first capture with an actual (`tk_actual`); `consenso_ultimo` = the
  last consensus seen before `tk_actual`. An event whose first capture already had the actual has no pre-release
  consensus (`consenso_ultimo` NaN) and no surprise.
- History rows (ForexFactory copy on Hugging Face, 2007-01 .. 2025-04-07) have no capture times: `tk_actual` =
  `fecha_pub`, `tk_consenso` = `fecha_pub` - 1 min, `tk_aprox` = 1. FF keeps the first print as Actual, and the
  Forecast shown is the last consensus before the release. The gap 2025-04-08 .. first ecal capture (23 Dec 2026) is
  left empty (nothing is invented).
- Surprise sigma (`sigma_ref`) = RMS of the previous 60 surprises of the same indicator whose `tk_actual` is strictly
  earlier; fewer than 12 -> NaN and `sigma_ok` = 0 (no z, not in the index).
- Index: country x {inflacion, crecimiento, empleo, total}, daily at 24:00 UTC, weight = impact (High 1, Medium 0.5,
  Low 0.25, fixed ex ante) x 0.5^(age/30 days), events of the last 180 days, z_dir clipped at +-3, weighted mean.
  `total` = every event of the three groups. crecimiento = growth + confidence + housing + trade + money/credit.
"""
from __future__ import annotations

import csv
import glob
import gzip
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DICC = HERE / "data" / "indicadores.csv"

# ForexFactory calendar history, public copy on Hugging Face (MIT on the card, data from forexfactory.com: research only).
# Three mirrors (Ehsanrs2, obrotowy, Tropstan) hold the same file (sha256 below, checked 1 Jan 2027).
# It is downloaded to the PC (eng/db/ext/ff_hist/) and NEVER goes into the public repo.
FF_HF_URL = "https://huggingface.co/datasets/Ehsanrs2/Forex_Factory_Calendar/resolve/main/forex_factory_cache.csv"
FF_HF_MIRRORS = (FF_HF_URL,
                 "https://huggingface.co/datasets/obrotowy/Forex_Factory_Calendar/resolve/main/forex_factory_cache.csv",
                 "https://huggingface.co/datasets/Tropstan/Forex_Factory_Calendar/resolve/main/forex_factory_cache.csv")
FF_HF_SHA256 = "f4e92bca4168cfe6e4598d3d2a69ac933dfd6c7c94550e056498a418e3efaf5e"  # 68,231,084 bytes, 83,427 rows
FF_HF_FILE = "forex_factory_cache.csv"
# columns: DateTime (ISO with the Asia/Tehran offset, +03:30/+04:30), Currency, Impact ('High Impact Expected' ...
# 'Non-Economic'), Event, Actual, Forecast, Previous, Detail (FF's text: Source, Measures, Usual Effect ...)

CCY_PAIS = {"USD": "US", "EUR": "EA", "GBP": "GB", "JPY": "JP", "CAD": "CA", "AUD": "AU", "NZD": "NZ",
            "CHF": "CH", "CNY": "CN", "NOK": "NO", "SEK": "SE"}
PREF_PAIS = {"German": "DE", "French": "FR", "Italian": "IT", "Spanish": "ES", "Belgian": "BE"}
IMPACTO = {"High Impact Expected": "High", "Medium Impact Expected": "Medium", "Low Impact Expected": "Low",
           "Non-Economic": "Holiday"}
W_IMP = {"High": 1.0, "Medium": 0.5, "Low": 0.25}
GRUPO_INDICE = {"inflacion": "inflacion", "empleo": "empleo", "crecimiento": "crecimiento", "confianza": "crecimiento",
                "vivienda": "crecimiento", "comercio": "crecimiento"}
SIG_N, SIG_MIN, HALF_LIFE, WINDOW = 60, 12, 30.0, 180
MULT = {"": 1.0, "K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}
DICC_COLS = ["ind_id", "pais", "ff_moneda", "ff_titulo", "grupo", "dir", "unidad", "transform", "fuente_oficial",
             "serie_motor", "calc_motor", "impacto_tipico", "n_hist", "nota"]
# The terminal's own mapping (FFM / FFM_EA in index.html): FF title -> the engine's series (macro.json) and which of
# its arrays holds the print ('mm' = m/m %, 'm' = monthly value in the series' own transform, 'rc' = weekly value).
# ForexFactory's weekly feed carries no actuals, so for these the live actual is the engine's new observation.
FFM_MOTOR = [("USD", r"^CPI m/m$", "CPIAUCSL", "mm"), ("USD", r"^Core CPI m/m$", "CPILFESL", "mm"),
             ("USD", r"^PPI m/m$", "PPIFIS", "mm"), ("USD", r"^Core PPI m/m$", "PPICOR", "mm"),
             ("USD", r"^Core PCE Price Index m/m$", "PCEPILFE", "mm"), ("USD", r"^PCE Price Index m/m$", "PCEPI", "mm"),
             ("USD", r"^Average Hourly Earnings m/m$", "CES0500000003", "mm"), ("USD", r"^Non-Farm Employment Change$", "PAYEMS", "m"),
             ("USD", r"^Unemployment Rate$", "UNRATE", "m"), ("USD", r"^Unemployment Claims$", "ICSA", "rc"),
             ("USD", r"^Retail Sales m/m$", "RSAFS", "mm"), ("USD", r"^Core Retail Sales m/m$", "RSXFS", "mm"),
             ("USD", r"^Industrial Production m/m$", "INDPRO", "mm"), ("USD", r"^Durable Goods Orders m/m$", "DGORDER", "mm"),
             ("USD", r"^JOLTS Job Openings$", "JTSJOL", "m"), ("USD", r"^Building Permits$", "PERMIT", "m"),
             ("USD", r"^Housing Starts$", "HOUST", "m"), ("USD", r"^Existing Home Sales$", "EXHOSLUSM495S", "m"),
             ("USD", r"^New Home Sales$", "HSN1F", "m"), ("USD", r"UoM Consumer Sentiment$", "UMCSENT", "m"),
             ("USD", r"^Philly Fed Manufacturing Index$", "GACDFSA066MSFRBPHI", "m"),
             ("USD", r"^Empire State Manufacturing Index$", "GACDISA066MSFRBNY", "m"), ("USD", r"GDP q/q$", "A191RL1Q225SBEA", "m"),
             ("EUR", r"^(CPI Flash Estimate|Final CPI) y/y$", "EA_HICP", "m"),
             ("EUR", r"^(Core CPI Flash Estimate|Final Core CPI) y/y$", "EA_HICPX", "m"), ("EUR", r"^Unemployment Rate$", "EA_UNR", "m"),
             ("EUR", r"^(Prelim |Flash |Revised )?(Flash )?GDP q/q$", "EA_GDP", "m"), ("EUR", r"^M3 Money Supply y/y$", "EA_M3", "m"),
             ("EUR", r"^Industrial Production m/m$", "EA_IP", "mm")]

# ---------------------------------------------------------------- numbers
_NUM = re.compile(r"(-?\d+(?:\.\d+)?)\s*([KMBT%])?", re.I)


def ff_num(x):
    """'0.3%' -> (0.3, '%'), '167K' -> (167.0, 'K'), '-145.7B' -> (-145.7, 'B'), '<0.10%' -> (0.1, '%'); else None."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    s = str(x).replace(",", "").strip()
    if not s:
        return None
    m = _NUM.search(s)
    return (float(m.group(1)), (m.group(2) or "").upper()) if m else None


def en_unidad(x, unidad):
    """A FF value in the dictionary unit ('%', 'K', 'M', 'B', 'T' or '' = plain number). NaN when it does not fit."""
    p = ff_num(x)
    if p is None:
        return np.nan
    v, suf = p
    u = unidad if isinstance(unidad, str) else ""
    if suf == "":
        return v                       # FF writes the unit on almost every value; a bare number is in the usual unit
    if u == "%" or suf == "%":
        return v if (suf in ("%", "") and u in ("%", "")) else np.nan
    if suf not in MULT or u not in MULT:
        return np.nan
    return v * MULT[suf] / MULT[u]


# ---------------------------------------------------------------- dictionary
def _slug(s):
    s = s.replace("m/m", "MM").replace("y/y", "YY").replace("q/q", "QQ").replace("q/y", "QY").replace("3m/y", "3MY") \
         .replace("3m/3m", "3M3M").replace("ytd/y", "YTDY").replace("&", "AND")
    return re.sub(r"[^A-Z0-9]+", "_", s.upper()).strip("_")


def pais_de(titulo, moneda):
    for k, v in PREF_PAIS.items():
        if str(titulo).startswith(k + " "):
            return v
    return CCY_PAIS.get(moneda, moneda or "XX")


_R = [  # (regex on the title, group, default direction for the economy / inflation); first match wins
    (r"Bank Holiday|Speaks|Testifies|Minutes|Summary of|Statement|Press Conference|Report$|Outlook|Monthly Report|"
     r"Election|Meeting|Hearing|Summit|Budget Release|Bulletin|Holiday|Auction|Votes?\b", "otro", 0),
    (r"Crude Oil Inventories|Natural Gas Storage|API Weekly|Gas Inventories|Distillate|Gasoline", "otro", 0),
    (r"Rate Votes|Purchase Facility|Asset Purchase|Bank Rate|Cash Rate|Overnight Rate|Funds Rate|Refinancing Rate|"
     r"Policy Rate|Loan Prime Rate|Libor Rate|Call Rate|Deposit Facility|Official Cash Rate|Interest Rate|Rate Decision|"
     r"Main Refinancing", "politica", 1),
    (r"HPI|House Price", "vivienda", 1),
    (r"Inflation Expectations|CPI|PPI|HICP|RPI|\bWPI\b|SPPI|IPPI|RMPI|Price Index|Prices|Deflator|Hourly Earnings|"
     r"Average Earnings|Cash Earnings|Wage|Labor Cost|Labour Cost|Employment Cost|Unit Labor Costs", "inflacion", 1),
    (r"Unemployment Rate|Unemployment Claims|Claimant Count|Unemployment Change|Jobless|Continuing Claims", "empleo", -1),
    (r"Employment|Non-Farm|Payrolls|JOLTS|Job Openings|Challenger|Employment Level|Job Advertisements|Jobs", "empleo", 1),
    (r"PMI|Sentiment|Confidence|ZEW|ifo|Sentix|GfK|KOF|Tankan|BSI|Economy Watchers|Optimism|Climate|CBI|Philly Fed|"
     r"Empire State|Richmond|NFIB|Ivey|Leading Ind|Barometer|Expectations|Outlook Survey|Business Survey|NAHB|"
     r"Manufacturing Index|Business Index|Realized Sales|RICS", "confianza", 1),
    (r"Home|Housing|Building|HPI|Mortgage|House Price|NHPI|Construction Output|Construction Spending|Home Loans|"
     r"Approvals|Pending Home", "vivienda", 1),
    (r"Trade Balance|Current Account|TIC|Foreign Securities|Foreign Direct|Overseas Trade|Imports|Exports|Trade Index",
     "comercio", 1),
    (r"Budget Balance|Net Borrowing|Federal Budget|Treasury Currency|Public Sector|Government Debt", "otro", 0),
    (r"GDP|Industrial Production|Retail Sales|Factory Orders|Durable|Spending|Personal Income|Capacity Utilization|"
     r"Manufacturing Sales|Manufacturing Production|Wholesale|Inventories|Machinery Orders|Industry Activity|"
     r"Index of Services|Capital Expenditure|Capital Spending|Operating Profits|Work Done|Vehicle Sales|Productivity|"
     r"Business Investment|Industrial New Orders|Tertiary|Consumer Credit|Private Sector Credit|Net Lending|"
     r"Activity|Lending|Loans|Money Supply|Money Stock|Monetary Base|New Loans|M2|M3|M4|Fixed Asset|Sales", "crecimiento", 1),
]


def clasifica(titulo, moneda):
    """Rule-based entry for a FF title (used to build the dictionary and for titles not in it)."""
    t = str(titulo)
    pais = pais_de(t, moneda)
    grupo, d = "otro", 0
    for rx, g, dd in _R:
        if re.search(rx, t):
            grupo, d = g, dd
            break
    tr = ("mm" if "m/m" in t else "yy" if ("y/y" in t or "q/y" in t or "ytd/y" in t or "3m/y" in t) else
          "qq_saar" if ("q/q" in t and moneda == "USD" and "GDP" in t and "Price" not in t) else
          "qq" if "q/q" in t else "3m3m" if "3m/3m" in t else
          "cambio" if re.search(r"Change|Claims|Count", t) else "nivel")
    base = t
    for k in PREF_PAIS:
        if base.startswith(k + " "):
            base = base[len(k) + 1:]
    return {"ind_id": f"{pais}_{_slug(base)}", "pais": pais, "ff_moneda": moneda, "ff_titulo": t, "grupo": grupo,
            "dir": d, "unidad": "%" if re.search(r"[mqy]/[mqy]|Rate|3m/", t) else "", "transform": tr,
            "fuente_oficial": "", "serie_motor": "", "calc_motor": "", "impacto_tipico": "", "n_hist": 0, "nota": "regla",
            **next(({"serie_motor": i, "calc_motor": k} for cc, rx, i, k in FFM_MOTOR
                    if cc == moneda and re.search(rx, t)), {})}


def load_dicc(path=DICC):
    if not Path(path).exists():
        return pd.DataFrame(columns=DICC_COLS)
    d = pd.read_csv(path, sep=";", dtype=str, keep_default_na=False)
    d["dir"] = d["dir"].astype(int)
    return d


def dicc_lookup(titulos):
    """DataFrame (ff_moneda, ff_titulo) -> dictionary columns; titles not in the CSV get the rules (mapeado = 0)."""
    D = load_dicc()
    known = {(r.ff_moneda, r.ff_titulo): r._asdict() for r in D.itertuples(index=False)}
    out = []
    for c, t in titulos:
        r = known.get((c, t))
        if r is None:
            r = clasifica(t, c); r["mapeado"] = 0
        else:
            r = dict(r); r["mapeado"] = 1
        out.append(r)
    return pd.DataFrame(out)


# titles the terminal maps (FFM / FFM_EA in index.html) or FF uses since 2025 that the HF copy lacks
EXTRA_TITULOS = [("USD", "PCE Price Index m/m"), ("USD", "Core PCE Price Index y/y"), ("USD", "PCE Price Index y/y"),
                 ("USD", "Core CPI y/y"), ("USD", "ISM Services Prices"), ("EUR", "Deposit Facility Rate"),
                 ("EUR", "Core CPI Flash Estimate y/y"), ("EUR", "Prelim Flash GDP q/q"), ("EUR", "Flash GDP q/q")]

FUENTE_EXTRA = {("USD", r"PCE"): "Bureau of Economic Analysis", ("USD", r"CPI"): "Bureau of Labor Statistics",
                ("USD", r"ISM"): "Institute for Supply Management", ("EUR", r"Rate$"): "European Central Bank",
                ("EUR", r"CPI|GDP"): "Eurostat"}


def genera_diccionario(hf_csv, ecal_dir=None, min_n=10, out=DICC):
    """Dictionary from the rules plus FF's own detail text: 'Source:' -> fuente_oficial, 'Usual Effect' ('Actual'
    less than 'Forecast' is good for currency) -> dir = -1 where the rules agree it is a 'lower is stronger' series.
    Unit = the commonest suffix of the forecasts. Titles seen >= min_n times with a forecast since 2015, all High/Medium
    titles since 2022, and every title in the ecal captures."""
    h = pd.read_csv(hf_csv, dtype=str, keep_default_na=False)
    h = h[h.Currency.isin(CCY_PAIS)]
    h["imp"] = h.Impact.map(IMPACTO).fillna("Low")
    h["y"] = h.DateTime.str[:4].astype(int)
    keep = set()
    g = h[(h.Forecast != "") & (h.y >= 2015)].groupby(["Currency", "Event"]).size()
    keep |= set(g[g >= min_n].index)
    g2 = h[(h.y >= 2022) & h.imp.isin(["High", "Medium"])].groupby(["Currency", "Event"]).size()
    keep |= set(g2.index)
    keep |= set(EXTRA_TITULOS)
    ecal_vals = {}
    if ecal_dir:
        for f in sorted(glob.glob(str(Path(ecal_dir) / "*.ndjson.gz"))):
            for rec in _read_ndjson(f):
                for it in rec.get("items") or []:
                    if it.get("c") in CCY_PAIS:
                        keep.add((it["c"], it["t"]))
                        ecal_vals.setdefault((it["c"], it["t"]), []).extend([it.get("f"), it.get("a"), it.get("p")])
    rows = []
    for c, t in sorted(keep):
        r = clasifica(t, c)
        sub = h[(h.Currency == c) & (h.Event == t)]
        r["n_hist"] = int((sub.Forecast != "").sum())
        r["impacto_tipico"] = sub.imp.mode().iloc[0] if len(sub) else ""
        det = " ".join(sub.Detail.tail(3))
        m = re.search(r"Source:\s*([^|(;]+)", det)
        r["fuente_oficial"] = m.group(1).strip() if m else ""
        sufs = [ff_num(x)[1] for x in list(sub.Forecast) + list(sub.Actual) + ecal_vals.get((c, t), []) if ff_num(x)]
        if sufs:
            r["unidad"] = pd.Series(sufs).mode().iloc[0]
        less_good = "'Actual' less than 'Forecast' is good" in det
        if re.search(r"(Business|Wholesale) Inventories", t):
            r["dir"] = 0          # ambiguous for the economy (FF: lower is better): kept, out of the index
        if not r["fuente_oficial"]:
            r["fuente_oficial"] = next((v for (cc, rx), v in FUENTE_EXTRA.items() if cc == c and re.search(rx, t)), "")
        if not r["fuente_oficial"] and t.startswith("ADP"):
            r["fuente_oficial"] = "ADP Research Institute"
        r["nota"] = "regla+ff"
        if less_good and r["dir"] == 1 and r["grupo"] not in ("politica",):
            r["nota"] = "revisar: FF dice menor=bueno"
        if r["dir"] == -1 and not less_good and len(sub):
            r["nota"] = "revisar: FF dice mayor=bueno"
        rows.append(r)
    D = pd.DataFrame(rows, columns=DICC_COLS)
    # a duplicated ind_id (same title in two currencies cannot happen; same slug after the country prefix can)
    D["ind_id"] = np.where(D.duplicated("ind_id", keep=False), D.ind_id + "_" + D.ff_moneda, D.ind_id)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    D.sort_values(["pais", "grupo", "ind_id"]).to_csv(out, sep=";", index=False, quoting=csv.QUOTE_MINIMAL)
    return D


# ---------------------------------------------------------------- readers
def _read_ndjson(path):
    out = []
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except (EOFError, OSError):
        pass
    return out


def _raw(eng, t):
    for f in sorted(glob.glob(str(Path(eng) / "db" / "raw" / t / "*.ndjson.gz"))):
        for rec in _read_ndjson(f):
            yield rec


def _json(eng, name):
    try:
        return json.loads((Path(eng) / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _ts(ms):
    return pd.to_datetime(ms, unit="ms", utc=True) if ms is not None and not (isinstance(ms, float) and math.isnan(ms)) else pd.NaT


def _utc(s):
    return pd.to_datetime(s, utc=True, errors="coerce")


# ---------------------------------------------------------------- calendar
CAL_COLS = ["evento_id", "pais", "moneda", "ind_id", "titulo", "grupo", "dir", "unidad", "mapeado", "fecha_pub",
            "impacto", "consenso", "consenso_ultimo", "previo", "previo_revisado", "actual", "consenso_txt",
            "actual_txt", "previo_txt", "tk_visto", "tk_consenso", "tk_consenso_ultimo", "tk_actual", "n_consensos",
            "actual_fuente", "serie_motor", "hora_desconocida", "fuente", "tk_aprox"]


def calendario_live(eng):
    """One row per FF event (currency, title, time) from every hourly capture of the week."""
    ev = {}
    for rec in _raw(eng, "ecal"):
        tk = rec.get("tk")
        for it in rec.get("items") or []:
            k = (it.get("c"), it.get("t"), it.get("d"))
            e = ev.get(k)
            if e is None:
                e = ev[k] = {"tk_visto": tk, "imp": it.get("i"), "cons": [], "a": None, "tk_a": None,
                             "p0": it.get("p") or "", "p_a": None}
            e["imp"] = it.get("i") or e["imp"]
            f, a = it.get("f") or "", it.get("a") or ""
            if e["tk_a"] is None:
                if a:
                    e["a"], e["tk_a"], e["p_a"] = a, tk, it.get("p") or ""
                elif f and (not e["cons"] or e["cons"][-1][1] != f):
                    e["cons"].append((tk, f))       # consensus changes, each with the first capture that showed it
    rows = []
    for (c, t, d), e in ev.items():
        cons = [x for x in e["cons"] if e["tk_a"] is None or x[0] < e["tk_a"]]
        rows.append({"moneda": c, "titulo": t, "fecha_pub": _utc(d), "impacto": e["imp"],
                     "consenso_txt": cons[0][1] if cons else "", "consenso_ult_txt": cons[-1][1] if cons else "",
                     "actual_txt": e["a"] or "", "previo_txt": e["p0"], "previo_rev_txt": e["p_a"] or "",
                     "tk_visto": _ts(e["tk_visto"]), "tk_consenso": _ts(cons[0][0]) if cons else pd.NaT,
                     "tk_consenso_ultimo": _ts(cons[-1][0]) if cons else pd.NaT, "tk_actual": _ts(e["tk_a"]),
                     "n_consensos": len(cons), "fuente": "ff_live", "tk_aprox": 0, "cons_hist": cons,
                     "hora_desconocida": 0, "actual_fuente": "ff" if e["a"] else ""})
    return pd.DataFrame(rows)


def import_ff_hist(path_csv):
    """The Hugging Face copy of the ForexFactory calendar (FF_HF_URL) in the live calendar's columns (before the
    dictionary is applied). No capture times: tk_actual = fecha_pub, tk_consenso = fecha_pub - 1 min, tk_aprox = 1."""
    h = pd.read_csv(path_csv, usecols=range(7), dtype=str, keep_default_na=False)
    h = h[h.Currency.isin(CCY_PAIS)].copy()
    fp = pd.to_datetime(h.DateTime, utc=True, errors="coerce", format="ISO8601")
    # ~28 % of rows carry 00:00:00 local time: the scraper lost the time (FF shows it only on the first event of a
    # slot). Those keep the local (Tehran) date at 00:00 UTC, hora_desconocida = 1, and count as known only the next
    # morning (D+1 06:00 UTC), which is after any release of that date.
    nohora = h.DateTime.str[11:19] == "00:00:00"
    dia = pd.to_datetime(h.DateTime.str[:10], utc=True, errors="coerce")
    fp = fp.where(~nohora, dia)
    known = fp.where(~nohora, dia + pd.Timedelta(hours=30))
    hascons = h.Forecast.str.strip() != ""
    hasact = h.Actual.str.strip() != ""
    tc = (fp - pd.Timedelta(minutes=1)).where(hascons)
    out = pd.DataFrame({"moneda": h.Currency, "titulo": h.Event, "fecha_pub": fp,
                        "impacto": h.Impact.map(IMPACTO).fillna(h.Impact),
                        "consenso_txt": h.Forecast, "consenso_ult_txt": h.Forecast, "actual_txt": h.Actual,
                        "previo_txt": "", "previo_rev_txt": h.Previous, "tk_visto": fp, "tk_consenso": tc,
                        "tk_consenso_ultimo": tc, "tk_actual": known.where(hasact),
                        "n_consensos": hascons.astype(int), "fuente": "ff_hf", "tk_aprox": 1,
                        "hora_desconocida": nohora.astype(int), "actual_fuente": np.where(hasact, "ff", "")})
    return out[out.fecha_pub.notna()].reset_index(drop=True)


def ff_hist_path(eng):
    for p in (os.environ.get("SOKO_FFHIST"), Path(eng) / "db" / "ext" / "ff_hist" / FF_HF_FILE):
        if p and Path(p).exists():
            return Path(p)
    return None


def descargar_ff(eng):
    """Download the HF copy into eng/db/ext/ff_hist (curl, then urllib); checks the sha256. Returns the path."""
    import hashlib
    dst = Path(eng) / "db" / "ext" / "ff_hist" / FF_HF_FILE
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    for url in FF_HF_MIRRORS:
        try:
            subprocess.run(["curl", "-sSL", "-m", "600", "-o", str(tmp), url], check=True)
        except (OSError, subprocess.CalledProcessError):
            try:
                import urllib.request
                urllib.request.urlretrieve(url, tmp)
            except OSError:
                continue
        if tmp.exists() and hashlib.sha256(tmp.read_bytes()).hexdigest() == FF_HF_SHA256:
            os.replace(tmp, dst)
            return dst
    if tmp.exists():
        tmp.unlink()
    raise RuntimeError("ForexFactory history: download failed or sha256 differs")


TOL = {"%": 0.15, "K": 60.0, "M": 0.15, "B": 5.0, "T": 0.5, "": 3.0}


def _motor_obs(eng, ids):
    """(tk, id, d, v0, v1, u) for every macro capture: the engine's last two values of each series in the array the
    terminal reads (ffFred). One small cached Parquet per raw day (db/tablas/macro_pais/_cache/)."""
    import hashlib
    need = {i: k for i, k in ids}
    h = hashlib.sha1(json.dumps(sorted(need.items())).encode()).hexdigest()[:10]
    cache = Path(eng) / "db" / "tablas" / "macro_pais" / "_cache" / f"macro_obs_{h}"
    parts = []
    for f in sorted(glob.glob(str(Path(eng) / "db" / "raw" / "macro" / "*.ndjson.gz"))):
        cf = cache / (Path(f).name[:10] + ".parquet")
        if cf.exists() and cf.stat().st_mtime >= Path(f).stat().st_mtime:
            parts.append(pd.read_parquet(cf))
            continue
        rows = []
        for rec in _read_ndjson(f):
            ser = (rec.get("data") or {}).get("series") or {}
            for i, k in need.items():
                x = ser.get(i)
                if not x:
                    continue
                arr = [q[1] for q in x.get("rc") or []] if k == "rc" else (x.get("mm") if k == "mm" else x.get("m")) or []
                arr = [a for a in arr if a is not None]
                if len(arr) < 2:
                    continue
                d = (x.get("rc") or [[x.get("d")]])[-1][0] if k == "rc" else x.get("d")
                rows.append((rec.get("tk"), i, d, float(arr[-1]), float(arr[-2]), str(x.get("u") or "")))
        P = pd.DataFrame(rows, columns=["tk", "id", "d", "v0", "v1", "u"])
        cache.mkdir(parents=True, exist_ok=True)
        P.to_parquet(cf, index=False)
        parts.append(P)
    P = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["tk", "id", "d", "v0", "v1", "u"])
    return P.sort_values(["id", "tk"]).reset_index(drop=True)


def _motor_unit(v, u, unidad):
    u = u.lower()
    if unidad == "M" and "thousand" in u:
        return v / 1000
    if unidad == "K" and "million" in u:
        return v * 1000
    return v


def actual_motor(C, eng):
    """Live events without a FF actual: the first macro capture after the release whose series shows a new
    observation (the capture before the release is the baseline), accepted only if the engine's previous value agrees
    with FF's 'previous' (like surpUpdate in the terminal). tk_actual = that capture's tk."""
    m = (C.fuente == "ff_live") & C.actual.isna() & (C.serie_motor.fillna("") != "")
    if not m.any():
        return C
    ids = sorted(set(zip(C.loc[m, "serie_motor"], C.loc[m, "calc_motor"])))
    P = _motor_obs(eng, ids)
    if P.empty:
        return C
    P["tkts"] = pd.to_datetime(P.tk, unit="ms", utc=True)
    G = {i: g for i, g in P.groupby("id")}
    for ix in C.index[m]:
        r = C.loc[ix]
        g = G.get(r.serie_motor)
        if g is None:
            continue
        before, after = g[g.tkts <= r.fecha_pub], g[(g.tkts > r.fecha_pub) & (g.tkts <= r.fecha_pub + pd.Timedelta(days=7))]
        if before.empty:
            continue                                  # no baseline: cannot tell a new print from an old one
        d0 = before.d.iloc[-1]
        new = after[after.d.astype(str) > str(d0)]
        if new.empty:
            continue
        x = new.iloc[0]
        a, pv = _motor_unit(x.v0, x.u, r.unidad), _motor_unit(x.v1, x.u, r.unidad)
        if r.previo == r.previo and abs(pv - r.previo) > max(TOL.get(r.unidad, 3.0), abs(r.previo) * 0.05):
            continue
        dec = max(1 if r.unidad == "%" else 0, len((re.search(r"\.(\d+)", str(r.consenso_txt)) or [None, ""])[1]))
        C.loc[ix, ["actual", "tk_actual", "actual_fuente", "previo_revisado"]] = [round(a, dec), x.tkts,
                                                                                   "motor:" + r.serie_motor, round(pv, dec + 2)]
    return C


def calendario(eng):
    L = calendario_live(eng)
    hp = ff_hist_path(eng)
    parts = [L]
    if hp is not None:
        parts.append(import_ff_hist(hp))
    C = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else L
    if C.empty:
        return pd.DataFrame(columns=CAL_COLS), []
    for c in ("fecha_pub", "tk_visto", "tk_consenso", "tk_consenso_ultimo", "tk_actual"):
        C[c] = pd.to_datetime(C[c], utc=True).astype("datetime64[ms, UTC]")
    C["_pri"] = C.fuente.map({"ff_live": 0, "ff_hf": 1})
    C = C.sort_values(["moneda", "titulo", "fecha_pub", "_pri"]).drop_duplicates(["moneda", "titulo", "fecha_pub"])
    keys = sorted(set(zip(C.moneda, C.titulo)))
    D = dicc_lookup(keys).rename(columns={"ff_moneda": "moneda", "ff_titulo": "titulo"})
    C = C.merge(D[["moneda", "titulo", "ind_id", "pais", "grupo", "dir", "unidad", "mapeado", "serie_motor", "calc_motor"]],
                on=["moneda", "titulo"], how="left")
    C["dir"] = C["dir"].astype(int)
    for col, src in (("consenso", "consenso_txt"), ("consenso_ultimo", "consenso_ult_txt"), ("actual", "actual_txt"),
                     ("previo", "previo_txt"), ("previo_revisado", "previo_rev_txt")):
        C[col] = [en_unidad(x, u) for x, u in zip(C[src], C.unidad)]
    C = actual_motor(C, eng)
    C["evento_id"] = C.ind_id + "|" + C.fecha_pub.dt.strftime("%Y-%m-%dT%H:%MZ")
    hist = []
    for r in C[C.fuente == "ff_live"].itertuples(index=False):
        for tk, f in (r.cons_hist if isinstance(r.cons_hist, list) else []):
            hist.append((r.pais, r.ind_id, r.fecha_pub, _ts(tk), en_unidad(f, r.unidad)))
    C = C.sort_values(["fecha_pub", "pais", "ind_id"]).reset_index(drop=True)
    return C[CAL_COLS], hist


# ---------------------------------------------------------------- surprises and index
SUR_COLS = ["evento_id", "pais", "ind_id", "titulo", "grupo", "grupo_indice", "dir", "impacto", "unidad", "fecha_pub",
            "consenso", "actual", "sorpresa", "sesgo_hist", "n_hist", "sigma_ref", "sigma_ok", "z", "z_clip", "z_dir",
            "tk_consenso", "tk", "tk_aprox", "fuente"]


def sorpresas(C):
    S = C[C.actual.notna() & C.consenso_ultimo.notna() & C.tk_actual.notna()].copy()
    S["sorpresa"] = (S.actual - S.consenso_ultimo).round(6)
    S = S.sort_values(["ind_id", "tk_actual", "evento_id"]).reset_index(drop=True)
    sig, n, bias = np.full(len(S), np.nan), np.zeros(len(S), int), np.full(len(S), np.nan)
    for _, idx in S.groupby("ind_id").indices.items():
        tk = S.tk_actual.values[idx]
        s = S.sorpresa.values[idx]
        for j, i in enumerate(idx):
            prev = s[:j][tk[:j] < tk[j]][-SIG_N:]           # strictly earlier releases only
            n[i] = len(prev)
            if len(prev):
                bias[i] = prev.mean()
            if len(prev) >= SIG_MIN:
                sig[i] = math.sqrt(float(np.mean(prev ** 2)))
    S["n_hist"], S["sigma_ref"], S["sesgo_hist"] = n, sig, bias
    S.loc[S.sigma_ref <= 0, "sigma_ref"] = np.nan
    S["sigma_ok"] = S.sigma_ref.notna().astype(int)
    S["z"] = (S.sorpresa / S.sigma_ref).round(4)
    S["z_clip"] = S.z.clip(-3, 3)
    S["z_dir"] = S.z_clip * S["dir"] + 0.0
    S["grupo_indice"] = S.grupo.map(GRUPO_INDICE).fillna("")
    S = S.drop(columns=["consenso", "tk_consenso"]).rename(
        columns={"consenso_ultimo": "consenso", "tk_consenso_ultimo": "tk_consenso", "tk_actual": "tk"})
    return S.sort_values(["tk", "pais", "ind_id"]).reset_index(drop=True)[SUR_COLS]


def indice(S, hasta=None):
    """Daily point-in-time index per country x group (value at 24:00 UTC of `fecha`)."""
    E = S[(S.sigma_ok == 1) & (S.grupo_indice != "") & (S["dir"] != 0) & S.impacto.isin(W_IMP)].copy()
    if E.empty:
        return pd.DataFrame(columns=["fecha", "pais", "grupo", "indice", "n_eventos", "n_high", "peso", "tk"])
    E["w"] = E.impacto.map(W_IMP)
    EPOCH = pd.Timestamp("1970-01-01", tz="UTC")
    E["t"] = (E.tk - EPOCH).dt.total_seconds() / 86400.0          # days since 1970
    hasta = pd.Timestamp(hasta or pd.Timestamp.now(tz="UTC"))
    hasta = (hasta.tz_localize("UTC") if hasta.tzinfo is None else hasta.tz_convert("UTC")).normalize()
    out = []
    for pais, P in E.groupby("pais"):
        for g in ("inflacion", "crecimiento", "empleo", "total"):
            G = P if g == "total" else P[P.grupo_indice == g]
            if G.empty:
                continue
            G = G.sort_values("t")
            t, z, w, hi = G.t.values, G.z_dir.values, G.w.values, (G.impacto == "High").values
            d0 = pd.Timestamp(G.tk.min()).normalize()
            days = pd.date_range(d0, max(hasta, pd.Timestamp(G.tk.max()).normalize()), freq="D")
            ends = ((days + pd.Timedelta(days=1)) - EPOCH).total_seconds().values / 86400.0
            hi_i = np.searchsorted(t, ends, side="left")           # events known before 24:00
            lo_i = np.searchsorted(t, ends - WINDOW, side="left")
            for dday, e, a, b in zip(days, ends, lo_i, hi_i):
                if b <= a:
                    continue
                ww = w[a:b] * np.power(0.5, (e - t[a:b]) / HALF_LIFE)
                out.append((dday.date().isoformat(), pais, g, float(np.sum(ww * z[a:b]) / np.sum(ww)), int(b - a),
                            int(hi[a:b].sum()), float(np.sum(ww)), dday + pd.Timedelta(days=1)))
    I = pd.DataFrame(out, columns=["fecha", "pais", "grupo", "indice", "n_eventos", "n_high", "peso", "tk"])
    I["indice"] = I.indice.round(4)
    I["peso"] = I.peso.round(4)
    return I.sort_values(["pais", "grupo", "fecha"]).reset_index(drop=True)


# ---------------------------------------------------------------- forecasts
FC_COLS = ["pais", "variable", "periodo", "fecha_pub", "fuente", "modelo", "valor", "se", "lo", "hi", "tk", "tk_aprox"]
MOD_IND = {"cpi": "US_CPI_MM", "corecpi": "US_CORE_CPI_MM", "corepce": "US_CORE_PCE_PRICE_INDEX_MM",
           "pce": "US_PCE_PRICE_INDEX_MM", "nfp": "US_NON_FARM_EMPLOYMENT_CHANGE", "ur": "US_UNEMPLOYMENT_RATE",
           "claims": "US_UNEMPLOYMENT_CLAIMS", "retail": "US_RETAIL_SALES_MM", "coreretail": "US_CORE_RETAIL_SALES_MM",
           "gdp": "US_GDP_QQ_SAAR", "fed": "US_FED_2Y_PATH", "infl5": "US_INFL_5Y", "rec": "US_RECESION_PROB"}


def _fc_model_rows(m, tk):
    rows = []
    for k, r in (m or {}).items():
        if not isinstance(r, dict):
            continue
        f, se = r.get("f"), r.get("se")
        if k == "fed" and f is None and r.get("y2") is not None:
            f = r["y2"] - (r.get("tp2") or 0)       # 2y yield minus the Kim-Wright premium = the expected path
        if f is None:
            continue
        rows.append({"pais": "US", "variable": MOD_IND.get(k, "US_" + k.upper()), "periodo": str(r.get("target") or r.get("at") or ""),
                     "fecha_pub": pd.NaT, "fuente": "sokovia", "modelo": k, "valor": float(f),
                     "se": float(se) if se is not None else np.nan, "lo": np.nan, "hi": np.nan, "tk": tk, "tk_aprox": 0})
    return rows


def _s(x):
    """Series -> plain strings with '' for missing (pandas 3 keeps NaN through astype(str))."""
    return x.astype(object).map(lambda v: "" if v is None or v != v else str(v))


def _eod(d):
    return pd.Timestamp(d, tz="UTC") + pd.Timedelta(hours=23, minutes=59, seconds=59)


def forecasts(eng, C, cons_hist):
    rows = []
    # Sokovia: every macro capture (fcst.m), plus the current files
    for rec in _raw(eng, "macro"):
        rows += _fc_model_rows(((rec.get("data") or {}).get("fcst") or {}).get("m"), _ts(rec.get("tk")))
    mj = _json(eng, "macro.json")
    if mj and mj.get("fcst"):
        rows += _fc_model_rows(mj["fcst"].get("m"), _ts(mj["fcst"].get("at") or mj.get("at")))
    fh = _json(eng, "fchist.json")
    if fh:
        rows += _fc_model_rows(fh.get("cur"), _ts(fh.get("at")))
        for k, o in (fh.get("oos") or {}).items():       # rebuilt out-of-sample path: not point in time
            cols = o.get("cols") or ["actual", "forecast", "naive"]
            for r in o.get("d") or []:
                v = dict(zip(cols, r[1:]))
                for fu, c in (("sokovia_oos", "forecast"), ("naive_oos", "naive"), ("dato_revisado", "actual")):
                    if v.get(c) is not None:
                        rows.append({"pais": "US", "variable": MOD_IND.get(k, "US_" + k.upper()), "periodo": r[0],
                                     "fecha_pub": pd.NaT, "fuente": fu, "modelo": k, "valor": float(v[c]), "se": np.nan,
                                     "lo": np.nan, "hi": np.nan, "tk": pd.NaT, "tk_aprox": 1})
    # frozen Sokovia value before each release (fclog), from the raw log and the file
    logs = []
    for rec in _raw(eng, "fchist"):
        logs += rec.get("log") or []
    fl = _json(eng, "fclog.json")
    if fl:
        logs += [dict(v, id=k) for k, v in (fl.get("e") or {}).items()]
    for e in logs:
        var = MOD_IND.get(e.get("k"), "US_" + str(e.get("k")).upper())
        tk = _ts(e.get("lt") or e.get("first"))
        rows.append({"pais": "US", "variable": var, "periodo": str(e.get("T") or ""), "fecha_pub": _utc(e.get("rel")),
                     "fuente": "sokovia_congelado", "modelo": e.get("k"), "valor": e.get("f"), "se": e.get("se"),
                     "lo": np.nan, "hi": np.nan, "tk": tk, "tk_aprox": 0})
        if e.get("ar") is not None:
            rows.append({"pais": "US", "variable": var, "periodo": str(e.get("T") or ""), "fecha_pub": _utc(e.get("rel")),
                         "fuente": "primer_dato_fclog", "modelo": e.get("k"), "valor": e.get("ar"), "se": np.nan,
                         "lo": np.nan, "hi": np.nan, "tk": pd.NaT, "tk_aprox": 1})
    # consensus: every change seen live, then the history's final consensus
    for pais, ind, fp, tk, v in cons_hist:
        if v == v:
            rows.append({"pais": pais, "variable": ind, "periodo": "", "fecha_pub": fp, "fuente": "consenso_ff",
                         "modelo": "", "valor": v, "se": np.nan, "lo": np.nan, "hi": np.nan, "tk": tk, "tk_aprox": 0})
    H = C[(C.fuente == "ff_hf") & C.consenso_ultimo.notna()]
    rows += [{"pais": r.pais, "variable": r.ind_id, "periodo": "", "fecha_pub": r.fecha_pub, "fuente": "consenso_ff",
              "modelo": "", "valor": r.consenso_ultimo, "se": np.nan, "lo": np.nan, "hi": np.nan, "tk": r.tk_consenso,
              "tk_aprox": 1} for r in H.itertuples(index=False)]
    # market: fed funds futures (each capture) and the G10 forwards (daily, end-of-day time)
    for rec in _raw(eng, "g10"):
        for mth, v in rec.get("zq") or []:
            rows.append({"pais": "US", "variable": "US_FEDFUNDS", "periodo": mth, "fecha_pub": pd.NaT,
                         "fuente": "fedfunds_fut", "modelo": "ZQ", "valor": v, "se": np.nan, "lo": np.nan, "hi": np.nan,
                         "tk": _ts(rec.get("tk")), "tk_aprox": 0})
    g = _json(eng, "g10.json")
    if g:
        for mth, v in g.get("zq") or []:
            rows.append({"pais": "US", "variable": "US_FEDFUNDS", "periodo": mth, "fecha_pub": pd.NaT,
                         "fuente": "fedfunds_fut", "modelo": "ZQ", "valor": v, "se": np.nan, "lo": np.nan, "hi": np.nan,
                         "tk": _ts(g.get("at")), "tk_aprox": 0})
        B = banco_central(eng, g)
        for fw, lab in (("fwd_3x6", "3x6"), ("fwd_6x12", "6x12"), ("fwd_12x24", "12x24")):
            Z = B[B[fw].notna()]
            rows += [{"pais": r.pais, "variable": f"{r.pais}_TIPO_FWD_{lab}", "periodo": lab, "fecha_pub": pd.NaT,
                      "fuente": "g10_fwd", "modelo": r.moneda, "valor": getattr(r, fw), "se": np.nan, "lo": np.nan,
                      "hi": np.nan, "tk": r.tk, "tk_aprox": 1} for r in Z.itertuples(index=False)]
    # nowcasts: GDPNow, NY Fed (80 % band), Sokovia bridge (se); dated by day
    nw = _json(eng, "nowcast.json")
    for rec in [nw] if nw else []:
        for fu, key in (("gdpnow", "gdpnow"), ("nyfed", "nyfed"), ("sokovia_bridge", "soko")):
            for q, pts in (rec.get(key) or {}).items():
                for p in pts:
                    rows.append({"pais": "US", "variable": "US_GDP_QQ_SAAR", "periodo": q, "fecha_pub": pd.NaT,
                                 "fuente": fu, "modelo": key, "valor": p[1],
                                 "se": p[2] if key == "soko" and len(p) > 2 else np.nan,
                                 "lo": p[2] if key == "nyfed" and len(p) > 2 else np.nan,
                                 "hi": p[3] if key == "nyfed" and len(p) > 3 else np.nan,
                                 "tk": _eod(p[0]), "tk_aprox": 1})
        for fu, key in (("gdpnow_final", "gtr"), ("nyfed_final", "nytr")):
            for q, fin, adv in rec.get(key) or []:
                rows.append({"pais": "US", "variable": "US_GDP_QQ_SAAR", "periodo": q, "fecha_pub": pd.NaT, "fuente": fu,
                             "modelo": key, "valor": fin, "se": np.nan, "lo": np.nan, "hi": np.nan, "tk": pd.NaT, "tk_aprox": 1})
                rows.append({"pais": "US", "variable": "US_GDP_QQ_SAAR", "periodo": q, "fecha_pub": pd.NaT,
                             "fuente": "primer_dato_pib", "modelo": key, "valor": adv, "se": np.nan, "lo": np.nan,
                             "hi": np.nan, "tk": pd.NaT, "tk_aprox": 1})
    F = pd.DataFrame(rows, columns=FC_COLS)
    if F.empty:
        return F
    F["valor"] = pd.to_numeric(F.valor, errors="coerce")
    F["se"] = pd.to_numeric(F.se, errors="coerce")
    for c in ("tk", "fecha_pub"):
        F[c] = pd.to_datetime(F[c], utc=True)
    # one row only when the value of the key changes, with the first time it was known
    F = F.sort_values(["pais", "variable", "periodo", "fuente", "fecha_pub", "tk"], na_position="last")
    key = ["pais", "variable", "periodo", "fuente", "fecha_pub"]
    kk = _s(F.pais)
    for c in key[1:]:
        kk = kk + "|" + _s(F[c])
    vv = _s(F.valor.round(6)) + "|" + _s(F.se.round(6))
    F = F[~((kk == kk.shift()) & (vv == vv.shift()))]
    F = F.drop_duplicates(key + ["valor", "tk"])
    return F.sort_values(["pais", "variable", "fuente", "periodo", "tk"]).reset_index(drop=True)


def modelos_sokovia(eng):
    mj = _json(eng, "macro.json") or {}
    fc = mj.get("fcst") or {}
    rows = []
    for k, r in (fc.get("m") or {}).items():
        if isinstance(r, dict):
            rows.append({"modelo": k, "variable": MOD_IND.get(k, "US_" + k.upper()), "pais": "US",
                         **{c: r.get(c) for c in ("kind", "target", "f", "se", "unit", "n", "from", "rmse", "rmseN",
                                                  "skill", "dm", "p", "hit", "trials", "naive", "method", "src")},
                         "tk": _ts(fc.get("at") or mj.get("at"))})
    M = pd.DataFrame(rows)
    for c in M.columns:
        if M[c].dtype == object and c != "tk":
            M[c] = M[c].map(lambda x: x if x is None or isinstance(x, (str, int, float)) else json.dumps(x))
    return M


# ---------------------------------------------------------------- official series and central banks
def oficiales(eng):
    o = _json(eng, "official.json") or {}
    S, V = [], []
    for sid, s in (o.get("s") or {}).items():
        pais = {"us": "US", "ea": "EA"}.get(s.get("rg"), str(s.get("rg") or "").upper())
        meta = {"pais": pais, "id": sid, "fuente": s.get("src"), "serie_fuente": s.get("sid"), "freq": s.get("f"),
                "unidad": s.get("u"), "nombre": s.get("n") or ""}
        upd = _utc(s.get("upd"))
        for ref, v in s.get("obs") or []:
            S.append({**meta, "periodo": ref, "valor": v, "tk": upd})
        for ref, vs in (s.get("vint") or {}).items():
            for i, x in enumerate(sorted(vs, key=lambda q: q[0])):
                V.append({**meta, "periodo": ref, "valor": x[1], "tk_vintage": _utc(x[0]),
                          "preliminar": int(x[2]) if len(x) > 2 else 0, "n_vintage": i + 1, "es_primer_dato": int(i == 0)})
    S = pd.DataFrame(S)
    V = pd.DataFrame(V)
    if len(S):
        S = S.sort_values(["pais", "id", "periodo"]).reset_index(drop=True)
    if len(V):
        V = V.sort_values(["pais", "id", "periodo", "tk_vintage"]).reset_index(drop=True)
    return S, V


def banco_central(eng, g=None):
    g = g if g is not None else (_json(eng, "g10.json") or {})
    rows = []
    for ccy, k in (g.get("k") or {}).items():
        dates = sorted(set().union(*[set(v) for v in k.values() if isinstance(v, dict)]))
        last_pol = None
        for d in dates:
            pol = k.get("pol", {}).get(d)
            r3, r6, r12, y2 = (k.get(x, {}).get(d) for x in ("r3", "r6", "r12", "y2"))
            fw = lambda A, a, B_, b: (B_ * b - A * a) / (b - a) if A is not None and B_ is not None else np.nan  # noqa: E731
            rows.append({"pais": CCY_PAIS.get(ccy, ccy), "moneda": ccy, "fecha": d, "tipo_oficial": pol,
                         "cambio_tipo": (pol - last_pol) if (pol is not None and last_pol is not None) else np.nan,
                         "r3": r3, "r6": r6, "r12": r12, "y2": y2, "fwd_3x6": fw(r3, 3, r6, 6), "fwd_6x12": fw(r6, 6, r12, 12),
                         "fwd_12x24": fw(r12, 12, y2, 24), "tk": _eod(d), "tk_aprox": 1})
            if pol is not None:
                last_pol = pol
    B = pd.DataFrame(rows)
    if len(B):
        for c in ("tipo_oficial", "r3", "r6", "r12", "y2"):
            B[c] = pd.to_numeric(B[c], errors="coerce")
        for c in ("fwd_3x6", "fwd_6x12", "fwd_12x24"):
            B[c] = pd.to_numeric(B[c], errors="coerce").round(4)
        B["cambio_tipo"] = pd.to_numeric(B.cambio_tipo, errors="coerce").round(4).replace(0.0, np.nan)
        B = B.sort_values(["pais", "fecha"]).reset_index(drop=True)
    return B


# ---------------------------------------------------------------- build
def _write(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)
    return str(path)


def build(eng: Path, hasta=None) -> list[dict]:
    eng = Path(eng)
    T = eng / "db" / "tablas"
    C, cons_hist = calendario(eng)
    S = sorpresas(C)
    I = indice(S, hasta)
    F = forecasts(eng, C, cons_hist)
    M = modelos_sokovia(eng)
    SO, VI = oficiales(eng)
    B = banco_central(eng)
    D = load_dicc()
    fh = "ForexFactory (ecal en vivo" + (" + copia HF 2007-2025)" if (C.fuente == "ff_hf").any() else ")")
    G = "4 Forecasts y sorpresas/"
    out = []

    def add(nombre, df, carpeta, fuente, freq, desc, pais="", clase="macro"):
        tabla = nombre[len("mp_"):-len(pais) - 1] if pais else nombre[len("mp_"):]
        p = _write(df, T / "macro_pais" / (pais or "_global") / f"{tabla}.parquet")
        out.append({"nombre": nombre, "pais": pais, "clase": clase, "carpeta": carpeta, "fuente": fuente, "freq": freq,
                    "desc": desc, "parquet": p, "filas": int(len(df))})

    add("mp_diccionario", D, "3 Macro por pais/_diccionario/indicadores.csv", "research/sokoresearch/data/indicadores.csv",
        "fijo", "Título de ForexFactory → indicador canónico, país, grupo, dirección, unidad, fuente oficial", clase="diccionario")
    add("mp_calendario", C, G + "calendario_todos.csv", fh, "evento",
        "Calendario de todos los países: consenso (primero y último antes del dato), previo, actual, con tk")
    add("mp_sorpresas", S, G + "sorpresas_todas.csv", fh, "evento",
        "Sorpresa = actual − consenso previo; σ = RMS de las 60 anteriores (mín. 12); z y z_dir (+ = más fuerte/más inflación)")
    add("mp_indice_sorpresas", I, G + "indice_sorpresas.csv", fh, "diaria",
        "Índice de sorpresas por país × grupo, vida media 30 días, pesos por impacto, point in time (24:00 UTC)")
    add("mp_forecasts", F, G + "forecasts_todos.csv", "Sokovia (macro, fclog, fchist) · consenso FF · futuros fed funds · forwards G10 · nowcasts",
        "evento/diaria", "Todos los forecasts en formato largo: pais, variable, periodo, fuente, valor, se, tk")
    NW = F[F.fuente.isin(["gdpnow", "nyfed", "sokovia_bridge", "gdpnow_final", "nyfed_final", "primer_dato_pib"])].reset_index(drop=True)
    add("mp_nowcasts", NW, G + "nowcasts.csv", "Atlanta Fed GDPNow · NY Fed Staff Nowcast · Sokovia bridge", "diaria",
        "Nowcasts del PIB de EE. UU. por trimestre (y su valor final frente al primer dato)")
    add("mp_modelos_sokovia", M, G + "modelos_sokovia.csv", "macro.json fcst.m", "diaria",
        "Modelos Sokovia: método, objetivo, forecast, error, skill y test DM frente al naive")
    paises = sorted(set(C.pais.dropna()) | set(SO.get("pais", pd.Series(dtype=str))) | set(B.get("pais", pd.Series(dtype=str))))
    for P in paises:
        base = f"3 Macro por pais/{P}/"
        for nombre, df, desc, fu, fr in (
                ("calendario", C, "Calendario del país", fh, "evento"),
                ("sorpresas", S, "Sorpresas del país", fh, "evento"),
                ("indice_sorpresas", I, "Índice de sorpresas del país", fh, "diaria"),
                ("forecasts", F, "Forecasts del país (formato largo)", "varias", "evento/diaria"),
                ("series_oficiales", SO, "Series oficiales (último valor por periodo)", "official.json (BLS/BEA/ECB/Eurostat)", "mensual"),
                ("vintages", VI, "Cada vintage de las series oficiales; es_primer_dato = primera vista por el motor", "official.json", "evento"),
                ("banco_central", B, "Tipo oficial, 3/6/12 m, 2 años y forwards 3x6/6x12/12x24", "g10.json", "diaria")):
            if len(df) == 0 or "pais" not in df:
                continue
            sub = df[df.pais == P].reset_index(drop=True)
            if len(sub):
                add(f"mp_{nombre}_{P}", sub, base + f"{nombre}.csv", fu, fr, desc, pais=P)
    return out


def main(argv):
    cmd = argv[0] if argv else "build"
    eng = Path(argv[1]) if len(argv) > 1 else Path(os.environ.get("SOKO_ENGINE") or Path.home() / ".terminal-geomacro")
    if cmd == "build":
        for e in build(eng):
            print(f"{e['filas']:>8}  {e['carpeta']}")
    elif cmd == "descargar_ff":
        print(descargar_ff(eng))
    elif cmd == "dicc":
        D = genera_diccionario(argv[1], argv[2] if len(argv) > 2 else None)
        print(len(D), "indicadores →", DICC)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
