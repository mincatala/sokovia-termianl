"""Shared data for the FOMC cycle validation report (futures from Yahoo, yields from FRED, FOMC calendar)."""
import json, numpy as np, pandas as pd
H = '/mnt/project-files/research-hist/'
END = '2025-12-23'          # research end; 2026 is the sealed one-shot test
SPEC = {  # symbol: (multiplier, tick $, CBOT fee $, FRED yield for the CTD, model duration)
    'ZF=F': (1000, 7.8125, 0.80, 'DGS5', 4.2), 'ZN=F': (1000, 15.625, 0.80, 'DGS7', 6.0),
    'TN=F': (1000, 15.625, 0.80, 'DGS10', 8.0), 'ZB=F': (1000, 31.25, 0.87, 'DGS20', 12.0),
    'UB=F': (1000, 31.25, 0.95, 'DGS30', 17.0)}
COMM, NFA = 0.85, 0.02       # IBKR fixed commission and NFA fee per contract and side (checked 25 Dec 2026)

def side_cost(sym, extra_ticks=0.0):
    m, tick, fee, _, _ = SPEC[sym]
    return COMM + NFA + fee + tick * (0.5 + extra_ticks)

def fut(sym):
    d = json.load(open(f'/tmp/opt/fut/{sym}.json'))['chart']['result'][0]; q = d['indicators']['quote'][0]
    f = pd.DataFrame({k: q[k] for k in ('open', 'high', 'low', 'close', 'volume')},
                     index=pd.to_datetime(d['timestamp'], unit='s').normalize()).dropna()
    f = f[(f.index.dayofweek < 5) & ((f.volume > 0) | (f.open != f.close))]
    return f[~f.index.duplicated(keep='last')]

def yields():
    fr = pd.read_parquet(H + 'fred_cmt_yields.parquet'); fr['d'] = pd.to_datetime(fr.ts).dt.tz_localize(None).dt.normalize()
    return fr.pivot_table(index='d', columns='sid', values='v').sort_index()

def eurusd():
    fd = pd.read_parquet(H + 'fred_daily.parquet')
    return fd[fd.sid == 'DEXUSEU'].assign(d=lambda x: pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()

def fomc():
    return pd.DatetimeIndex(pd.to_datetime(pd.read_csv(H + 'fomc_scheduled.csv').fomc_date))

def clean_returns(sym, f=None, Y=None):
    """Daily $ P&L per contract from Yahoo closes. Yahoo's continuous series jumps once a quarter when it switches contract;
    in each calendar quarter the day with the largest gap to the yield model is taken as the roll if that gap is at least
    1.5x the second largest, and only that day is replaced by the model (FRED yield of the CTD x duration x price)."""
    m, tick, fee, tn, dur = SPEC[sym]
    f = fut(sym) if f is None else f; Y = yields() if Y is None else Y
    px = f.close; yahoo = px.diff() * m
    y = Y[tn].reindex(px.index).ffill()
    model = -(y.diff() / 100) * dur * px.shift(1) * m
    d = (yahoo - model)
    roll = pd.Series(False, index=px.index)
    for q, g in d.dropna().abs().groupby(d.dropna().index.to_period('Q')):
        a = g.sort_values(ascending=False)
        if len(a) > 2 and a.iloc[0] >= 1.5 * a.iloc[1]: roll[a.index[0]] = True
    out = yahoo.where(~roll, model)
    return pd.DataFrame({'yahoo': yahoo, 'model': model, 'pnl': out, 'roll': roll, 'jump': (d.where(roll, 0.0) / m), 'px': px,
                         'o': f.open, 'h': f.high, 'l': f.low})
