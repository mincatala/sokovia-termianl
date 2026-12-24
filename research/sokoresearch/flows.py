"""Systematic-flow models rebuilt from daily closes (edge board 14): the terminal's Nomura-style trend CTA and a
BofA-style moving-average CTA, both sized by volatility with equal risk per asset class. Used first to *validate*
the models against public proxies (DBMF returns, CFTC leveraged-funds S&P net) before any hypothesis uses them."""
import numpy as np
import pandas as pd

UNIVERSE = {"eq": ["SPY", "QQQ", "IWM", "EFA", "EWJ", "EEM"], "bond": ["IEF", "TLT", "SHY"],
            "cmd": ["GLD", "SLV", "USO", "DBC"], "fx": ["UUP", "FXE", "FXY"]}
NOMURA_W = [(21, .10), (42, .12), (63, .14), (126, .18), (252, .46)]   # index.html CTA_WX
BOFA_PAIRS = [(10, 63), (21, 126), (63, 252)]                         # near vs far averages, three speeds


def closes(yahoo):
    syms = [s for g in UNIVERSE.values() for s in g]
    d = yahoo[yahoo.sym.isin(syms)].copy()
    d["day"] = pd.to_datetime(d.ts).dt.tz_convert(None).dt.normalize()
    px = d.pivot_table(index="day", columns="sym", values="ac").sort_index()
    return px[[s for s in syms if s in px]]


def nomura_signal(px):
    lr = np.log(px).diff()
    sd = lr.rolling(63, min_periods=40).std()
    s = 0
    for L, w in NOMURA_W:
        s = s + w * (np.log(px / px.shift(L)) / (sd * np.sqrt(L))).clip(-1, 1)
    return s


def bofa_signal(px):
    out = 0
    for a, b in BOFA_PAIRS:
        out = out + np.sign(px.rolling(a).mean() - px.rolling(b).mean())
    return out / len(BOFA_PAIRS)


def book(sig, px, target=0.10):
    """Positions: signal × (target / asset vol), equal risk per class, decided at t, held over t+1."""
    r = px.pct_change()
    vol = r.rolling(63, min_periods=40).std() * np.sqrt(252)
    w = pd.DataFrame(0.0, index=px.index, columns=px.columns)
    for g, syms in UNIVERSE.items():
        syms = [s for s in syms if s in px]
        w[syms] = (sig[syms] * (target / vol[syms])).div(len(UNIVERSE) * len(syms) ** 0.5)
    w = w.clip(-3, 3)
    ret = (w.shift(1) * r).sum(axis=1, min_count=1)
    return w, ret
