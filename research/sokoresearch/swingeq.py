"""HB11: short-term dip reversal in US equity ETFs, traded at opens."""
import numpy as np
import pandas as pd

from . import bt, gate, stats
from .experiments import _hist, _shift_rows

ETFS = ["SPY", "QQQ", "IWM", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB"]
COST = 3.0 / 1e4


def _panel():
    y = _hist("yahoo_daily")
    y = y[y.sym.isin(ETFS)].copy()
    y["d"] = pd.to_datetime(y.ts, utc=True).dt.normalize()
    y["ao"] = y.o * y.ac / y.c                      # adjusted open
    ac = y.pivot_table(index="d", columns="sym", values="ac").sort_index()
    ao = y.pivot_table(index="d", columns="sym", values="ao").sort_index()
    ac, ao = ac[ac.index >= "1998-12-01"], ao[ao.index >= "1998-12-01"]
    return ac[ETFS], ao[ETFS]


def _rsi2(c):
    d = c.diff()
    u = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    return 100 - 100 / (1 + u / dn)


def signals(ac, th):
    """Entry flags known at each close."""
    return ((_rsi2(ac) < th) & (ac > ac.rolling(200).mean())).astype(float)


def holdings(ac, entry, exit_rule):
    """State known at each close (1 = hold from the next open)."""
    ex = (ac > ac.rolling(5).mean()) if exit_rule == "ma5" else (_rsi2(ac) > 70)
    out = pd.DataFrame(0.0, index=ac.index, columns=ac.columns)
    E, X = entry.to_numpy(), ex.to_numpy()
    st = np.zeros(ac.shape[1])
    for i in range(len(ac)):
        st = np.where(st == 0, E[i] > 0, ~X[i]).astype(float)
        out.iloc[i] = st
    return out


def book(ac, ao, hold):
    r = (ao.shift(-1) / ao - 1.0)                 # open D -> open D+1, indexed D
    pos = hold.shift(1).fillna(0.0) / len(ETFS)   # decided at close D-1, held from open D
    ok = r.notna()
    pos = pos.where(ok, 0.0)
    gross = (pos * r.fillna(0.0)).sum(axis=1)
    cost = pos.diff().abs().fillna(0.0).sum(axis=1) * COST
    held = pos.sum(axis=1)
    e = pos.abs().expanding().mean().shift(1).fillna(0.0)        # per-ETF average past exposure
    bench = (e * r.fillna(0.0)).sum(axis=1)
    pnl = gross - cost - bench
    idx = pnl.index + pd.Timedelta(hours=21)                    # known at the following open
    f = lambda s: pd.Series(s.to_numpy(), index=idx)
    return bt.Result(f(pnl), f(gross - bench), f(cost), f(gross * 0), f(held), 252)


def hb11_us_etf_dip_reversal(hid="HB11_us_etf_dip_reversal"):
    ac, ao = _panel()
    results, sig = {}, {}
    for th in (5, 10):
        en = signals(ac, th)
        for ex in ("ma5", "rsi70"):
            k = f"rsi{th}_{ex}"
            sig[k] = (en, ex)
            results[k] = book(ac, ao, holdings(ac, en, ex))

    def placebo(name):
        en, ex = sig[name]
        rows = pd.Series(np.arange(len(en)), index=en.index)
        return (lambda s: stats.sharpe(book(ac, ao, holdings(ac, _shift_rows(en, s), ex)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=3, holdout_days=365,
                         notes="Signal at the close, trade at the next open (adjusted open = open x adj close / close).")


EXPERIMENTS = {"HB11_us_etf_dip_reversal": hb11_us_etf_dip_reversal}


def _treasury():
    y = _hist("yahoo_daily")
    y = y[y.sym.isin(["TLT", "IEF"])].copy()
    y["d"] = pd.to_datetime(y.ts, utc=True).dt.normalize()
    ac = y.pivot_table(index="d", columns="sym", values="ac").sort_index().dropna()
    return ac


def month_end_flag(idx, n):
    """1 on the last n trading days of each month (calendar known in advance)."""
    s = pd.Series(np.arange(len(idx)), index=idx)
    ym = idx.to_period("M")
    from_end = s.groupby(ym).transform("count").to_numpy() - s.groupby(ym).cumcount().to_numpy()
    return pd.Series((from_end <= n).astype(float), index=idx)


def me_book(px, flag, cost_bps=2.0):
    r = px.pct_change().fillna(0.0)
    pos = flag.fillna(0.0)                     # pos[t] earns r[t]: bought at the close before the first flagged day (calendar known), sold at the last flagged close
    pnl = pos * r - pos.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = pos.expanding().mean().shift(1).fillna(0.0) * r
    idx = px.index + pd.Timedelta(hours=21)
    f = lambda s: pd.Series(s.to_numpy(), index=idx)
    return bt.Result(f(pnl - bench), f(pos * r - bench), f(pos.diff().abs().fillna(0.0) * cost_bps / 1e4), f(r * 0), f(pos), 252)


def hb12_treasury_month_end(hid="HB12_treasury_month_end"):
    ac = _treasury()
    results, flags = {}, {}
    for sym in ("TLT", "IEF"):
        for n in (3, 5):
            k = f"{sym}_last{n}"
            flags[k] = month_end_flag(ac.index, n)
            results[k] = me_book(ac[sym], flags[k])

    def placebo(name):
        sym = name.split("_")[0]
        fl = flags[name]
        rows = pd.Series(np.arange(len(fl)), index=fl.index)
        return (lambda s: stats.sharpe(me_book(ac[sym], pd.Series(fl.to_numpy()[s.to_numpy()], index=fl.index)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=5, holdout_days=365,
                         notes="Calendar known in advance: trades at the close (MOC). Yahoo adjusted closes (dividends included).")


EXPERIMENTS["HB12_treasury_month_end"] = hb12_treasury_month_end


def _par_excess(tenor="DGS2", years=2.0):
    y = _hist("fred_cmt_yields")
    Y = y.pivot_table(index="ts", columns="sid", values="v").sort_index() / 100
    Y.index = pd.to_datetime(Y.index, utc=True)
    bill = Y["DGS3MO"].fillna(Y["DGS1"])
    yy = Y[tenor].dropna()
    y0, dy = yy.shift(1), yy.diff()
    D = (1 - (1 + y0 / 2) ** (-2 * years)) / y0
    r = (y0 / 252 - D * dy + 0.5 * D ** 2 * dy ** 2) - bill.reindex(yy.index).ffill().shift(1) / 252
    return r.dropna()


def fe_book(r, sig_m, ls, cost_bps=1.0):
    """sig_m: monthly signal indexed by month-end date (known at that close). Daily position from the next day."""
    p = sig_m.reindex(r.index, method="ffill").shift(1).fillna(0.0)
    p = np.sign(p) if ls else (p > 0).astype(float)
    pnl = p * r - p.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    idx = r.index + pd.Timedelta(hours=21)
    f = lambda s: pd.Series(s.to_numpy(), index=idx)
    return bt.Result(f(pnl - bench), f(p * r - bench), f(p.diff().abs().fillna(0.0) * cost_bps / 1e4), f(r * 0), f(p), 252)


def hb13_front_end_trend(hid="HB13_front_end_trend"):
    r = _par_excess()
    r = r[r.index >= pd.Timestamp("1990-01-01", tz="UTC")]
    m = r.groupby(r.index.to_period("M")).sum()
    me_dates = r.groupby(r.index.to_period("M")).apply(lambda s: s.index[-1])
    results, sigs = {}, {}
    for L in (6, 12):
        s = m.rolling(L).sum()
        s.index = pd.DatetimeIndex(me_dates.reindex(s.index).to_numpy())
        for ls in (True, False):
            k = f"L{L}_{'LS' if ls else 'LF'}"
            sigs[k] = (s, ls)
            results[k] = fe_book(r, s, ls)

    def placebo(name):
        s, ls = sigs[name]
        rows = pd.Series(np.arange(len(s)), index=s.index)
        return (lambda q: stats.sharpe(fe_book(r, pd.Series(s.to_numpy()[q.to_numpy()], index=s.index), ls).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365,
                         notes="Par-bond 2-year excess returns rebuilt from FRED constant-maturity yields (model returns, not traded prices).")


EXPERIMENTS["HB13_front_end_trend"] = hb13_front_end_trend
