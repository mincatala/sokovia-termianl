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


def _energy_spreads():
    d = _hist("eia_futures")
    d = d.copy(); d["ts"] = pd.to_datetime(d.ts, utc=True)
    out = {}
    for sym in ("wti", "rbob"):
        P = d[d.sym == sym].pivot_table(index="ts", columns="c", values="px").sort_index().dropna()
        P = P[(P[1] > 0) & (P[2] > 0)]
        out[sym] = (np.log(P[2]).diff() - np.log(P[1]).diff())
    S = pd.DataFrame(out)
    S = S[S.index >= pd.Timestamp("1990-01-01", tz="UTC")]
    return S


def roll_book(S, flag, mkts, cost_bps=1.5):
    r = S[list(mkts)].mean(axis=1, skipna=True).fillna(0.0)
    p = flag.reindex(r.index).fillna(0.0)
    pnl = p * r - p.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    idx = r.index + pd.Timedelta(hours=22)
    f = lambda s: pd.Series(s.to_numpy(), index=idx)
    return bt.Result(f(pnl - bench), f(p * r - bench), f(p.diff().abs().fillna(0.0) * cost_bps / 1e4), f(r * 0), f(p), 252)


def hb14_energy_index_roll(hid="HB14_energy_index_roll"):
    S = _energy_spreads()
    idx = S.index
    bd = pd.Series(pd.Series(np.arange(len(idx)), index=idx).groupby(idx.tz_localize(None).to_period("M")).cumcount().to_numpy() + 1, index=idx)
    results, flags = {}, {}
    for lo, hi in ((1, 5), (3, 6)):
        fl = ((bd > lo) & (bd <= hi)).astype(float)          # pos[t] earns r[t]: held from close BD lo to close BD hi (calendar known)
        for mk in (("wti",), ("wti", "rbob")):
            k = f"BD{lo}-{hi}_{'+'.join(mk)}"
            flags[k] = (fl, mk)
            results[k] = roll_book(S, fl, mk)

    def placebo(name):
        fl, mk = flags[name]
        rows = pd.Series(np.arange(len(fl)), index=fl.index)
        return (lambda q: stats.sharpe(roll_book(S, pd.Series(fl.to_numpy()[q.to_numpy()], index=fl.index), mk).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=5, holdout_days=365,
                         notes="EIA daily settlements of NYMEX contracts 1-2; business days 2-9 avoid contract changes. Data end Apr 2024.")


EXPERIMENTS["HB14_energy_index_roll"] = hb14_energy_index_roll


def _fx_me():
    fd = _hist("fred_daily").copy()
    fd["d"] = pd.to_datetime(fd.ts, utc=True).dt.normalize()
    F = fd.pivot_table(index="d", columns="sid", values="v").sort_index()
    fx = pd.DataFrame({"EUR": F.DEXUSEU, "GBP": F.DEXUSUK, "AUD": F.DEXUSAL, "JPY": 1 / F.DEXJPUS, "CHF": 1 / F.DEXSZUS, "CAD": 1 / F.DEXCAUS})
    r = np.log(fx).diff()
    r = r[r.index >= pd.Timestamp("1990-01-01", tz="UTC")].dropna(how="all")
    y = _hist("yahoo_daily")
    sp = y[y.sym == "^GSPC"].assign(d=lambda x: pd.to_datetime(x.ts, utc=True).dt.normalize()).set_index("d").ac.sort_index()
    return r, sp


def fx_signal(r, sp):
    """Monthly sign of the S&P month-to-date return at the close of business day -4, indexed by month."""
    idx = r.index
    ym = idx.tz_localize(None).to_period("M")
    spx = sp.reindex(idx).ffill()
    out = {}
    months = pd.Series(idx, index=idx).groupby(ym)
    prev_end = None
    for m, g in months:
        gi = pd.DatetimeIndex(g.to_numpy())
        if prev_end is not None and len(gi) >= 6:
            out[m] = np.sign(spx[gi[-4]] / spx[prev_end] - 1)
        prev_end = gi[-1]
    return pd.Series(out)


def fx_book(r, sig, n, cols, cost_bps=1.0):
    idx = r.index
    ym = idx.tz_localize(None).to_period("M")
    k = pd.Series(np.arange(len(idx)), index=idx)
    fe = k.groupby(ym).transform("count").to_numpy() - k.groupby(ym).cumcount().to_numpy()
    s = pd.Series(sig.reindex(ym).to_numpy(), index=idx).fillna(0.0)
    p = s.where(fe <= n, 0.0)
    rr = r[list(cols)].mean(axis=1, skipna=True).fillna(0.0)
    pnl = p * rr - p.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = p.expanding().mean().shift(1).fillna(0.0) * rr
    ix = idx + pd.Timedelta(hours=17)
    f = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(f(pnl - bench), f(p * rr - bench), f(p.diff().abs().fillna(0.0) * cost_bps / 1e4), f(rr * 0), f(p), 252)


def hb15_fx_month_end_hedge(hid="HB15_fx_month_end_hedge"):
    r, sp = _fx_me()
    sig = fx_signal(r, sp)
    results, cfg = {}, {}
    for n in (2, 3):
        for cols in (("EUR", "GBP", "JPY", "CHF", "CAD", "AUD"), ("EUR",)):
            k = f"last{n}_{'basket' if len(cols) > 1 else 'EUR'}"
            cfg[k] = (n, cols)
            results[k] = fx_book(r, sig, n, cols)

    def placebo(name):
        n, cols = cfg[name]
        rows = pd.Series(np.arange(len(sig)), index=sig.index)
        return (lambda q: stats.sharpe(fx_book(r, pd.Series(sig.to_numpy()[q.to_numpy()], index=sig.index), n, cols).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=3, holdout_days=365,
                         notes="FRED H.10 noon New York rates; S&P month-to-date at the close of business day -4.")


EXPERIMENTS["HB15_fx_month_end_hedge"] = hb15_fx_month_end_hedge


def _eu_bonds():
    d = _hist("yahoo_eu_bonds").copy()
    d["ts"] = pd.to_datetime(d.ts, utc=True)
    return d.pivot_table(index="ts", columns="sym", values="ac").sort_index()


def eu_me_book(c, n, cost_bps=3.0):
    c = c.dropna()
    r = np.log(c).diff().fillna(0.0)
    r = r.where(r.abs() < 0.05, 0.0)
    idx = r.index
    ym = idx.tz_localize(None).to_period("M")
    k = pd.Series(np.arange(len(idx)), index=idx)
    fe = k.groupby(ym).transform("count").to_numpy() - k.groupby(ym).cumcount().to_numpy()
    last = ym == ym[-1]                                     # an unfinished last month has no known month end
    p = pd.Series(((fe <= n) & ~last).astype(float), index=idx)   # pos[t] earns r[t]: bought at the close n+1 days before month end
    cost = p.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    return bt.Result(p * r - cost - bench, p * r - bench, cost, r * 0, p, 252)


def hb16_euro_govt_month_end(hid="HB16_euro_govt_month_end"):
    P = _eu_bonds()
    results, cfg = {}, {}
    for n in (2, 3):
        for s in ("EXX6.DE", "EXHF.DE"):
            k = f"last{n}_{s.split('.')[0]}"
            cfg[k] = (n, s)
            results[k] = eu_me_book(P[s], n)

    def placebo(name):
        n, s = cfg[name]
        base = eu_me_book(P[s], n)
        c = P[s].dropna()
        rr = np.log(c).diff().fillna(0.0); rr = rr.where(rr.abs() < 0.05, 0.0)
        pos = base.held
        rows = pd.Series(np.arange(len(pos)), index=pos.index)
        def stat(q):
            p = pd.Series(pos.to_numpy()[q.to_numpy()], index=pos.index)
            return stats.sharpe(p * rr - p.diff().abs().fillna(0.0) * 3e-4 - p.expanding().mean().shift(1).fillna(0.0) * rr)
        return stat, rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=3, holdout_days=365,
                         notes="Yahoo adjusted Xetra closes; 2026 is the unseen holdout.")


EXPERIMENTS["HB16_euro_govt_month_end"] = hb16_euro_govt_month_end


def _yd(sym):
    y = _hist("yahoo_daily")
    s = y[y.sym == sym].assign(d=lambda x: pd.to_datetime(x.ts, utc=True).dt.normalize()).set_index("d").ac.sort_index()
    return s[~s.index.duplicated(keep="last")]


def pension_signal(eq, bd):
    """Monthly -sign(equity MTD - bond MTD) at the close of business day -4, indexed by month."""
    idx = eq.index
    ym = idx.tz_localize(None).to_period("M")
    B = bd.reindex(idx).ffill()
    out, pe = {}, None
    for m, g in pd.Series(idx, index=idx).groupby(ym):
        gi = pd.DatetimeIndex(g.to_numpy())
        if pe is not None and len(gi) >= 6 and not np.isnan(B[pe]):
            out[m] = -np.sign((eq[gi[-4]] / eq[pe] - 1) - (B[gi[-4]] / B[pe] - 1))
        pe = gi[-1]
    return pd.Series(out)


def pension_book(eq, sig, n, cost_bps=1.0):
    r = np.log(eq).diff().fillna(0.0)
    idx = r.index
    ym = idx.tz_localize(None).to_period("M")
    k = pd.Series(np.arange(len(idx)), index=idx)
    fe = k.groupby(ym).transform("count").to_numpy() - k.groupby(ym).cumcount().to_numpy()
    last = ym == ym[-1]
    s = pd.Series(sig.reindex(ym).to_numpy(), index=idx).fillna(0.0)
    p = s.where((fe <= n) & ~last, 0.0)
    cost = p.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    ix = idx + pd.Timedelta(hours=21)
    f = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(f(p * r - cost - bench), f(p * r - bench), f(cost), f(r * 0), f(p), 252)


def hb17_pension_rebalance_month_end(hid="HB17_pension_rebalance_month_end"):
    spy = _yd("SPY")
    results, cfg = {}, {}
    for b in ("TLT", "IEF"):
        bd = _yd(b)
        eq = spy[spy.index >= bd.index[0]]
        sig = pension_signal(eq, bd)
        for n in (2, 3):
            k = f"{b}_last{n}"
            cfg[k] = (eq, sig, n)
            results[k] = pension_book(eq, sig, n)

    def placebo(name):
        eq, sig, n = cfg[name]
        rows = pd.Series(np.arange(len(sig)), index=sig.index)
        return (lambda q: stats.sharpe(pension_book(eq, pd.Series(sig.to_numpy()[q.to_numpy()], index=sig.index), n).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=3, holdout_days=365,
                         notes="Yahoo adjusted closes; signal at the close of business day -4; 2026 is the unseen holdout.")


EXPERIMENTS["HB17_pension_rebalance_month_end"] = hb17_pension_rebalance_month_end


def _ea_par_excess(years=2.0):
    y = _hist("ecb_aaa_yields")
    Y = y.pivot_table(index="ts", columns="sid", values="v").sort_index() / 100
    Y.index = pd.to_datetime(Y.index, utc=True)
    yy = Y[f"EA_AAA_PY_{int(years)}Y"].dropna()
    cash = Y["EA_AAA_SR_3M"].reindex(yy.index).ffill()
    y0, dy = yy.shift(1), yy.diff()
    safe = y0.where(y0.abs() > 1e-6, 1e-6)
    D = (1 - (1 + safe / 2) ** (-2 * years)) / safe
    r = (y0 / 252 - D * dy + 0.5 * D ** 2 * dy ** 2) - cash.shift(1) / 252
    return r.dropna()


def hb18_euro_front_end_trend(hid="HB18_euro_front_end_trend"):
    r = _ea_par_excess()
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
                         notes="Par-bond 2-year excess returns rebuilt from the ECB AAA curve (model returns, not traded prices).")


EXPERIMENTS["HB18_euro_front_end_trend"] = hb18_euro_front_end_trend


def _me_panel():
    """One row per month: features at the close of business day -4 and the 5-year excess return over the last 3 days."""
    y = _hist("fred_cmt_yields")
    Y = y.pivot_table(index="ts", columns="sid", values="v").sort_index()
    Y.index = pd.to_datetime(Y.index, utc=True).normalize()
    Y = Y[["DGS2", "DGS5", "DGS10", "DGS3MO"]].dropna(subset=["DGS5"]).ffill()
    Y = Y[Y.index >= pd.Timestamp("1989-01-01", tz="UTC")]
    r = _par_excess("DGS5", 5.0)
    r.index = r.index.normalize()
    r = r.reindex(Y.index).fillna(0.0)
    sp = _yd("^GSPC"); sp.index = sp.index.normalize(); sp = sp.reindex(Y.index).ffill()
    import os
    auc = pd.read_csv(os.path.join(os.environ.get("SOKO_DB", ""), "hist", "treasury_auctions.csv"))
    auc = auc[auc.yrs >= 2]
    auc["m"] = pd.to_datetime(auc.auction_date).dt.to_period("M")
    supply = auc.groupby("m").offering_amt.sum() / 1e9
    supply = supply[supply.index < auc.m.max()]          # the source's last month is partial: unknown, not zero
    idx = Y.index; ym = idx.tz_localize(None).to_period("M")
    k = pd.Series(np.arange(len(idx)), index=idx)
    fe = k.groupby(ym).transform("count").to_numpy() - k.groupby(ym).cumcount().to_numpy()
    y5 = Y.DGS5; vol = y5.diff().rolling(20).std()
    spv = np.log(sp).diff().rolling(20).std()
    rows, prev_ret, pe = [], np.nan, None
    for m, g in pd.Series(idx, index=idx).groupby(ym):
        gi = pd.DatetimeIndex(g.to_numpy())
        if len(gi) < 8 or pe is None:
            pe = gi[-1]; continue
        d4 = gi[-4]
        i4 = idx.get_loc(d4)
        ret = r.loc[gi[-3:]].sum()
        rows.append(dict(m=m, d4=d4, ret=ret, done=bool(fe[idx.get_loc(gi[-1])] == 1) and m != ym[-1],
                         mtd=y5[d4] - y5[pe], ch3=y5[d4] - y5.iloc[max(0, i4 - 63)], ch12=y5[d4] - y5.iloc[max(0, i4 - 252)],
                         lvl=y5[d4], slope=Y.DGS10[d4] - Y.DGS2[d4], vol=vol[d4], spmtd=sp[d4] / sp[pe] - 1, spvol=spv[d4],
                         moq=(m.month - 1) % 3 + 1, mon=m.month, prev=prev_ret, supply=supply.get(m, np.nan)))
        prev_ret = ret; pe = gi[-1]
    return pd.DataFrame(rows).set_index("m"), r


def xgb_forecasts(P, feats, first_year=2000):
    import xgboost as xgb
    out = pd.Series(np.nan, index=P.index)
    for yr in range(first_year, P.index.max().year + 1):
        tr = P[(P.index.year < yr) & P.done].dropna(subset=feats + ["ret"])
        te = P[P.index.year == yr]
        if len(tr) < 60 or te.empty:
            continue
        mdl = xgb.XGBRegressor(n_estimators=150, max_depth=2, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                               random_state=7, n_jobs=2)
        mdl.fit(tr[feats], tr.ret)
        out[te.index] = mdl.predict(te[feats])
    return out


def xgb_me_book(r, P, dec, cost_bps=1.0):
    idx = r.index; ym = idx.tz_localize(None).to_period("M")
    k = pd.Series(np.arange(len(idx)), index=idx)
    fe = k.groupby(ym).transform("count").to_numpy() - k.groupby(ym).cumcount().to_numpy()
    s = pd.Series(dec.reindex(ym).to_numpy(), index=idx).fillna(0.0)
    last = ym == ym[-1]
    p = s.where((fe <= 3) & ~last, 0.0)
    cost = p.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    ix = idx + pd.Timedelta(hours=21)
    f = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(f(p * r - cost - bench), f(p * r - bench), f(cost), f(r * 0), f(p), 252)


ME_FEATS = ["mtd", "ch3", "ch12", "lvl", "slope", "vol", "spmtd", "spvol", "moq", "mon", "prev"]


def hb19_month_end_xgb_filter(hid="HB19_month_end_xgb_filter"):
    P, r = _me_panel()
    r = r[r.index >= pd.Timestamp("2000-01-01", tz="UTC")]
    results, decs = {}, {}
    for fs, feats in (("state", ME_FEATS), ("supply", ME_FEATS + ["supply"])):
        fc = xgb_forecasts(P, feats)
        for rule in ("LF", "LS"):
            d = (fc > 0).astype(float) if rule == "LF" else np.sign(fc)
            d = d.where(fc.notna())
            k = f"{fs}_{rule}"
            decs[k] = d.dropna()
            results[k] = xgb_me_book(r, P, decs[k])

    def placebo(name):
        d = decs[name]
        rows = pd.Series(np.arange(len(d)), index=d.index)
        return (lambda q: stats.sharpe(xgb_me_book(r, P, pd.Series(d.to_numpy()[q.to_numpy()], index=d.index)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=3, holdout_days=365,
                         notes="5-year par excess returns from FRED yields; XGBoost retrained each January on closed month-ends only.")


EXPERIMENTS["HB19_month_end_xgb_filter"] = hb19_month_end_xgb_filter


def nikkei_div_days(idx):
    """Last cum-dividend day and ex day for the March and September record dates (calendar known in advance)."""
    cum, ex = [], []
    loc = pd.Series(np.arange(len(idx)), index=idx)
    for m, g in pd.Series(idx, index=idx).groupby(idx.tz_localize(None).to_period("M")):
        if m.month not in (3, 9) or len(g) < 6:
            continue
        rec = loc[g.index[-1]]
        lag = 3 if g.index[-1] < pd.Timestamp("2019-07-16", tz="UTC") else 2
        cum.append(idx[rec - lag]); ex.append(idx[rec - lag + 1])
    return pd.DatetimeIndex(cum), pd.DatetimeIndex(ex)


def hb20_nikkei_dividend_reinvestment(hid="HB20_nikkei_dividend_reinvestment"):
    d = _hist("n225_daily").copy(); d["ts"] = pd.to_datetime(d.ts, utc=True)
    c = d.set_index("ts").c.sort_index()
    r = np.log(c).diff().fillna(0.0)
    cum, ex = nikkei_div_days(r.index)
    pos = {}
    p = pd.Series(0.0, index=r.index); p[cum] = 1.0
    pos["long_cum"] = p.copy()
    p[ex] = -1.0
    pos["cum_long_ex_short"] = p

    def book(p):
        cost = p.diff().abs().fillna(0.0) * 2e-4
        bench = p.expanding().mean().shift(1).fillna(0.0) * r
        return bt.Result(p * r - cost - bench, p * r - bench, cost, r * 0, p, 252)

    results = {k: book(v) for k, v in pos.items()}

    def placebo(name):
        p = pos[name]
        rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365,
                         notes="Yahoo ^N225 closes; last cum-dividend day from the record date and the settlement cycle (T+3, T+2 from 16 Jul 2019).")


EXPERIMENTS["HB20_nikkei_dividend_reinvestment"] = hb20_nikkei_dividend_reinvestment


def hb21_kospi_december_dividend(hid="HB21_kospi_december_dividend"):
    d = _hist("ks11_daily").copy(); d["ts"] = pd.to_datetime(d.ts, utc=True)
    c = d.set_index("ts").c.sort_index()
    r = np.log(c).diff().fillna(0.0)
    r = r.where(r.abs() < 0.2, 0.0)
    idx = r.index; loc = pd.Series(np.arange(len(idx)), index=idx)
    cum = []
    for m, g in pd.Series(idx, index=idx).groupby(idx.tz_localize(None).to_period("M")):
        if m.month == 12 and len(g) > 6 and m.year < idx[-1].year:
            cum.append(loc[g.index[-1]] - 2)
    pos = {}
    p = pd.Series(0.0, index=idx); p.iloc[cum] = 1.0; pos["cum_day"] = p.copy()
    for k in (1, 2, 3):
        p.iloc[[i - k for i in cum]] = 1.0
    pos["cum_4days"] = p

    def book(p):
        cost = p.diff().abs().fillna(0.0) * 2e-4
        bench = p.expanding().mean().shift(1).fillna(0.0) * r
        return bt.Result(p * r - cost - bench, p * r - bench, cost, r * 0, p, 252)

    results = {k: book(v) for k, v in pos.items()}

    def placebo(name):
        p = pos[name]
        rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=4, holdout_days=365,
                         notes="Yahoo ^KS11 closes; record date = last December trading day; T+2.")


EXPERIMENTS["HB21_kospi_december_dividend"] = hb21_kospi_december_dividend


def hb22_jpy_fiscal_repatriation(hid="HB22_jpy_fiscal_repatriation"):
    fd = _hist("fred_daily").copy(); fd["d"] = pd.to_datetime(fd.ts, utc=True).dt.normalize()
    jp = fd[fd.sid == "DEXJPUS"].set_index("d").v.sort_index().dropna()
    r = -np.log(jp).diff().fillna(0.0)                     # + = yen up
    r = r[r.index >= pd.Timestamp("1990-01-01", tz="UTC")]
    idx = r.index; ym = idx.tz_localize(None).to_period("M")
    k = pd.Series(np.arange(len(idx)), index=idx)
    fs = k.groupby(ym).cumcount().to_numpy() + 1
    last = ym == ym[-1]
    pos = {}
    for st in (10, 15):
        p = pd.Series(((ym.month.isin([3, 9])) & (fs > st) & ~last).astype(float), index=idx)  # pos[t] earns r[t]: bought at the close of business day st
        pos[f"from_bd{st}"] = p

    def book(p):
        cost = p.diff().abs().fillna(0.0) * 1e-4
        bench = p.expanding().mean().shift(1).fillna(0.0) * r
        ix = r.index + pd.Timedelta(hours=17)
        f = lambda q: pd.Series(q.to_numpy(), index=ix)
        return bt.Result(f(p * r - cost - bench), f(p * r - bench), f(cost), f(r * 0), f(p), 252)

    results = {k_: book(v) for k_, v in pos.items()}

    def placebo(name):
        p = pos[name]
        rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=10, holdout_days=365,
                         notes="FRED H.10 noon rates; window from business day 10 or 15 to month end of March and September.")


EXPERIMENTS["HB22_jpy_fiscal_repatriation"] = hb22_jpy_fiscal_repatriation


def _vx_front():
    """Daily return of the front monthly VIX future (settle to settle, final day to the final settlement)."""
    d = _hist("cboe_vx").copy()
    d["td"] = pd.to_datetime(d["Trade Date"]); d["ex"] = pd.to_datetime(d["expiry"])
    d = d[(d.td <= d.ex) & (d.Settle > 0)].sort_values(["ex", "td"])
    out, last_flag = [], []
    prev_ex = None
    for ex, g in d.groupby("ex"):
        g = g.drop_duplicates("td", keep="last")
        start = prev_ex if prev_ex is not None else g.td.iloc[0]
        s = g.set_index("td").Settle
        r = (s.diff() / s.shift(1))
        r = r[r.index > start]
        out.append(r)
        lf = pd.Series(0, index=r.index); lf.iloc[-1] = 1
        last_flag.append(lf)
        prev_ex = ex
    r = pd.concat(out).sort_index(); lf = pd.concat(last_flag).sort_index()
    r.index = r.index.tz_localize("UTC") + pd.Timedelta(hours=14); lf.index = r.index
    return r.fillna(0.0), lf


def hb23_vix_settlement_bias(hid="HB23_vix_settlement_bias"):
    r, lf = _vx_front()
    k = pd.Series(np.arange(len(r)), index=r.index)
    last_i = k[lf == 1].to_numpy()
    pos = {}
    p = pd.Series(0.0, index=r.index); p.iloc[last_i] = 1.0; pos["entry_1d"] = p.copy()
    p.iloc[last_i - 1] = 1.0; pos["entry_2d"] = p

    def book(p):
        entries = ((p > 0) & (p.shift(1).fillna(0) == 0)).astype(float)
        cost = entries * 0.03 / 20.0                       # 0.03 VIX points on a ~20 level, per trade
        bench = p.expanding().mean().shift(1).fillna(0.0) * r
        return bt.Result(p * r - cost - bench, p * r - bench, cost, r * 0, p, 252)

    results = {k_: book(v) for k_, v in pos.items()}

    def placebo(name):
        p = pos[name]
        rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=2, holdout_days=365,
                         notes="Cboe CFE per-contract settles; the last day's return runs to the final settlement (VRO).")


EXPERIMENTS["HB23_vix_settlement_bias"] = hb23_vix_settlement_bias


def _btc1h():
    d = _hist("binance_btc_1h").copy(); d["ts"] = pd.to_datetime(d.ts, utc=True)
    d = d.drop_duplicates("ts").set_index("ts").sort_index()
    r = (d.c / d.o - 1).fillna(0.0)            # bar return open->close, bar labelled by its open time
    return d, r


def _hour_book(r, p, cost_bps=4.5):
    cost = p.diff().abs().fillna(0.0) * cost_bps / 1e4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    ix = r.index + pd.Timedelta(hours=1)
    f = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(f(p * r - cost - bench), f(p * r - bench), f(cost), f(r * 0), f(p), 24 * 365)


def _hour_placebo(pos, r):
    def placebo(name):
        p = pos[name]
        rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(_hour_book(r, pd.Series(p.to_numpy()[q.to_numpy()], index=p.index)).pnl)), rows
    return placebo


def hb24_funding_settlement_hour(hid="HB24_funding_settlement_hour"):
    d, r = _btc1h()
    fund = d.funding.where(d.index.hour.isin([0, 8, 16]))
    settled = fund.dropna()
    thr = settled.expanding(min_periods=90).quantile(0.75)
    last = settled.reindex(d.index).ffill().shift(1)       # last settled value known before the bar opens
    lthr = thr.reindex(d.index).ffill().shift(1)
    high = (last > lthr).fillna(False)
    h = d.index.hour
    before = high & np.isin(h, [23, 7, 15])
    after = pd.Series(before.to_numpy(), index=d.index).shift(1).fillna(False).astype(bool)
    pos = {"short_before": pd.Series(np.where(before, -1.0, 0.0), index=d.index)}
    pos["short_before_long_after"] = pd.Series(np.where(before, -1.0, np.where(after, 1.0, 0.0)), index=d.index)
    results = {k: _hour_book(r, v) for k, v in pos.items()}
    return gate.evaluate(hid, results, ppy=24 * 365, placebo_fn=_hour_placebo(pos, r), horizon=24, holdout_days=365,
                         notes="Binance 1h bars; signal from the last settled funding vs its expanding 75th percentile.")


def hb25_cme_btc_expiry_window(hid="HB25_cme_btc_expiry_window"):
    d, r = _btc1h()
    loc = d.index.tz_convert("Europe/London")
    fri = (loc.weekday == 4)
    days = pd.Series(loc.date, index=d.index)
    lastfri = set()
    for m, g in days[fri].groupby(loc[fri].to_period("M")):
        lastfri.add(max(g))
    win = np.array([(dd in lastfri) and (hh == 15) for dd, hh in zip(days, loc.hour)])
    nxt = np.roll(win, 1); nxt[0] = False
    pos = {"short_window": pd.Series(np.where(win, -1.0, 0.0), index=d.index)}
    pos["short_window_long_next"] = pd.Series(np.where(win, -1.0, np.where(nxt, 1.0, 0.0)), index=d.index)
    results = {k: _hour_book(r, v) for k, v in pos.items()}
    return gate.evaluate(hid, results, ppy=24 * 365, placebo_fn=_hour_placebo(pos, r), horizon=24, holdout_days=365,
                         notes="Binance 1h bars; 15:00-16:00 London on the last Friday of each month (CME BRR window).")


EXPERIMENTS["HB24_funding_settlement_hour"] = hb24_funding_settlement_hour
EXPERIMENTS["HB25_cme_btc_expiry_window"] = hb25_cme_btc_expiry_window


def _yd_r(syms):
    y = _hist("yahoo_daily")
    y = y[y.sym.isin(syms)].assign(d=lambda x: pd.to_datetime(x.ts, utc=True).dt.normalize())
    P = y.pivot_table(index="d", columns="sym", values="ac").sort_index()
    return np.log(P).diff()


def hb26_equity_leads_credit(hid="HB26_equity_leads_credit"):
    R = _yd_r(["SPY", "HYG", "LQD", "IEF"])
    results, pos = {}, {}
    for c in ("HYG", "LQD"):
        df = R[["SPY", c, "IEF"]].dropna()
        beta = (df[c].rolling(252).cov(df.IEF) / df.IEF.rolling(252).var()).shift(1)
        cr = (df[c] - beta * df.IEF).dropna()
        sig = np.sign(df.SPY).reindex(cr.index)
        for lag in (1, 2):
            p = sig.shift(lag).fillna(0.0)
            k = f"{c}_t+{lag}"
            pos[k] = (p, cr)

    def book(p, cr):
        cost = p.diff().abs().fillna(0.0) * 3e-4
        bench = p.expanding().mean().shift(1).fillna(0.0) * cr
        ix = cr.index + pd.Timedelta(hours=21)
        f = lambda q: pd.Series(q.to_numpy(), index=ix)
        return bt.Result(f(p * cr - cost - bench), f(p * cr - bench), f(cost), f(cr * 0), f(p), 252)

    results = {k: book(*v) for k, v in pos.items()}

    def placebo(name):
        p, cr = pos[name]
        rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index), cr).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=2, holdout_days=365,
                         notes="Yahoo adjusted closes; credit = ETF minus rolling 252-day IEF beta (known); signal = sign of SPY's day-t return.")


def hb27_us_leads_world(hid="HB27_us_leads_world"):
    R = _yd_r(["^GSPC", "EFA", "EEM"])
    sp = R["^GSPC"].dropna()
    m = sp.groupby(sp.index.tz_localize(None).to_period("M")).sum()
    pos = {}
    for c in ("EFA", "EEM"):
        r = R[c].dropna()
        ym = r.index.tz_localize(None).to_period("M")
        s = pd.Series(m.shift(1).reindex(ym).to_numpy(), index=r.index)    # last month's S&P, known at that month-end
        for ls in (False, True):
            p = (np.sign(s) if ls else (s > 0).astype(float)).fillna(0.0)
            pos[f"{c}_{'LS' if ls else 'LF'}"] = (p, r)

    def book(p, r):
        cost = p.diff().abs().fillna(0.0) * 2e-4
        bench = p.expanding().mean().shift(1).fillna(0.0) * r
        ix = r.index + pd.Timedelta(hours=21)
        f = lambda q: pd.Series(q.to_numpy(), index=ix)
        return bt.Result(f(p * r - cost - bench), f(p * r - bench), f(cost), f(r * 0), f(p), 252)

    results = {k: book(*v) for k, v in pos.items()}

    def placebo(name):
        p, r = pos[name]
        mm = p.groupby(p.index.tz_localize(None).to_period("M")).first()
        rows = pd.Series(np.arange(len(mm)), index=mm.index)
        def stat(q):
            sh = pd.Series(mm.to_numpy()[q.to_numpy()], index=mm.index)
            pp = pd.Series(sh.reindex(p.index.tz_localize(None).to_period("M")).to_numpy(), index=p.index)
            return stats.sharpe(book(pp, r).pnl)
        return stat, rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365,
                         notes="Yahoo adjusted closes; signal = sign of last month's S&P 500 return.")


EXPERIMENTS["HB26_equity_leads_credit"] = hb26_equity_leads_credit
EXPERIMENTS["HB27_us_leads_world"] = hb27_us_leads_world


PAIRS = [("EWA", "EWC"), ("EWG", "EWQ"), ("EWI", "EWP"), ("EWH", "EWS"), ("EWY", "EWT"), ("XLU", "XLP"), ("GLD", "SLV"), ("LQD", "IEF")]


def _adf_t(s):
    s = np.asarray(s); ds = np.diff(s); x = s[:-1]
    X = np.column_stack([np.ones_like(x), x]); b, *_ = np.linalg.lstsq(X, ds, rcond=None)
    e = ds - X @ b; s2 = e @ e / (len(e) - 2); cov = s2 * np.linalg.inv(X.T @ X)
    return b[1] / np.sqrt(cov[1, 1])


def pair_positions(la, lb, entry, need_coint):
    """la, lb: log prices on a common index. Returns daily position in the spread (+1 long A short beta*B) and the spread return."""
    idx = la.index; ym = idx.tz_localize(None).to_period("M")
    beta = pd.Series(np.nan, index=idx); ok = pd.Series(False, index=idx)
    starts = pd.Series(np.arange(len(idx)), index=idx).groupby(ym).first()
    for m, i0 in starts.items():
        if i0 < 252: continue
        a, b = la.iloc[i0 - 252:i0].to_numpy(), lb.iloc[i0 - 252:i0].to_numpy()
        X = np.column_stack([np.ones_like(b), b]); co, *_ = np.linalg.lstsq(X, a, rcond=None)
        res = a - X @ co
        sel = ym == m
        beta[sel] = co[1]; ok[sel] = (_adf_t(res) < -3.34) or not need_coint
    spread = la - beta * lb
    z = (spread - spread.rolling(60).mean()) / spread.rolling(60).std()
    ra, rb = la.diff(), lb.diff()
    sret = (ra - beta.shift(1) * rb) / (1 + beta.shift(1).abs())     # per unit gross notional
    pos = np.zeros(len(idx)); cur = 0.0; age = 0
    zz, okk = z.to_numpy(), ok.to_numpy()
    for t in range(len(idx)):
        if cur != 0:
            age += 1
            if (cur > 0 and zz[t] >= 0) or (cur < 0 and zz[t] <= 0) or abs(zz[t]) > 4 or age >= 20 or not okk[t]:
                cur, age = 0.0, 0
        if cur == 0 and okk[t] and not np.isnan(zz[t]):
            if zz[t] > entry and zz[t] <= 4: cur, age = -1.0, 0
            elif zz[t] < -entry and zz[t] >= -4: cur, age = 1.0, 0
        pos[t] = cur
    p = pd.Series(pos, index=idx).shift(1).fillna(0.0)         # decided at the close, held from the next day
    return p, sret.fillna(0.0)


def hb28_cointegrated_pairs(hid="HB28_cointegrated_pairs"):
    R = _yd_r(sorted({s for pr in PAIRS for s in pr}))
    L = R.cumsum()
    results, comp = {}, {}
    for entry in (1.5, 2.0):
        for need in (True, False):
            k = f"z{entry}_{'coint' if need else 'all'}"
            legs = []
            for a, b in PAIRS:
                df = L[[a, b]].dropna()
                p, sr = pair_positions(df[a], df[b], entry, need)
                legs.append((p, sr))
            comp[k] = legs
            results[k] = _pairs_book(legs)

    def placebo(name):
        legs = comp[name]
        n = min(len(p) for p, _ in legs)
        rows = pd.Series(np.arange(n), index=legs[0][0].index[-n:])
        def stat(q):
            sh = []
            for p, sr in legs:
                pp = p.iloc[-n:]
                sh.append((pd.Series(pp.to_numpy()[q.to_numpy()], index=pp.index), sr.iloc[-n:]))
            return stats.sharpe(_pairs_book(sh).pnl)
        return stat, rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=10, holdout_days=365,
                         notes="Yahoo adjusted closes; monthly OLS hedge ratio and Engle-Granger ADF on 252 days; 60-day z; 8 economically linked pairs.")


def _pairs_book(legs):
    pn, gr, co = [], [], []
    for p, sr in legs:
        cost = p.diff().abs().fillna(0.0) * 4e-4 / 2          # 2 bp per leg, gross notional 1 split over two legs
        bench = p.expanding().mean().shift(1).fillna(0.0) * sr
        pn.append(p * sr - cost - bench); gr.append(p * sr - bench); co.append(cost)
    f = lambda L: pd.concat(L, axis=1).mean(axis=1).fillna(0.0)
    P, G, C = f(pn), f(gr), f(co)
    held = pd.concat([p.abs() for p, _ in legs], axis=1).mean(axis=1).fillna(0.0)
    ix = P.index + pd.Timedelta(hours=21)
    g = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(g(P), g(G), g(C), g(P * 0), g(held), 252)


EXPERIMENTS["HB28_cointegrated_pairs"] = hb28_cointegrated_pairs


def _eia_c2_dollar():
    """Contract-2 settle and roll-stitched daily dollar change for wti, rbob, heatoil (EIA NYMEX)."""
    d = _hist("eia_futures")
    d = d[d.sym.isin(["wti", "rbob", "heatoil"]) & d.c.isin([2, 3])]
    P = d.pivot_table(index="ts", columns=["sym", "c"], values="px").sort_index()
    P = P[P.index >= "2005-10-03"]
    idx = P.index; days = pd.Series(idx, index=idx)
    # RBOB/HO expire on the last business day of the month: contract 2 changes on the first trading day of a month.
    first_of_month = days.dt.to_period("M") != days.shift(1).dt.to_period("M")
    # WTI expires 3 business days before the 25th (or before the last business day before it): roll the next day.
    wroll = pd.Series(False, index=idx)
    for m, g in days.groupby(days.dt.to_period("M")):
        before = g[g.dt.day < 25] if (g.dt.day == 25).any() else g[g.dt.day < 25]
        if len(before) >= 3:
            exp = before.iloc[-3] if (g.dt.day == 25).any() else before.iloc[-3]
            nxt = g[g > exp]
            if len(nxt): wroll[nxt.iloc[0]] = True
    lvl, dd = {}, {}
    for s in ("wti", "rbob", "heatoil"):
        c2, c3 = P[(s, 2)], P[(s, 3)]
        roll = wroll if s == "wti" else first_of_month
        ch = c2 - c2.shift(1)
        ch[roll] = (c2 - c3.shift(1))[roll]
        lvl[s], dd[s] = c2, ch
    return pd.DataFrame(lvl), pd.DataFrame(dd)


def _z_positions(z, entry):
    pos = np.zeros(len(z)); cur = 0.0; age = 0; zz = z.to_numpy()
    for t in range(len(zz)):
        if cur != 0:
            age += 1
            if (cur > 0 and zz[t] >= 0) or (cur < 0 and zz[t] <= 0) or abs(zz[t]) > 4 or age >= 20 or np.isnan(zz[t]):
                cur, age = 0.0, 0
        if cur == 0 and not np.isnan(zz[t]):
            if entry < zz[t] <= 4: cur, age = -1.0, 0
            elif -4 <= zz[t] < -entry: cur, age = 1.0, 0
        pos[t] = cur
    return pd.Series(pos, index=z.index).shift(1).fillna(0.0)


def _spread_book(p, r, cost_bp):
    cost = p.diff().abs().fillna(0.0) * cost_bp * 1e-4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    ix = r.index + pd.Timedelta(hours=22)
    f = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(f(p * r - cost - bench), f(p * r - bench), f(cost), f(r * 0), f(p), 252)


def _spread_test(hid, spread, ret, cost_bp, notes):
    pos = {}
    for entry in (1.5, 2.0):
        for lb in (60, 250):
            z = (spread - spread.rolling(lb).mean()) / spread.rolling(lb).std()
            pos[f"z{entry}_lb{lb}"] = _z_positions(z, entry)
    results = {k: _spread_book(p, ret, cost_bp) for k, p in pos.items()}

    def placebo(name):
        p = pos[name]; rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(_spread_book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index), ret, cost_bp).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=10, holdout_days=365, notes=notes)


def hb29_crack_spread_reversion(hid="HB29_crack_spread_reversion"):
    L, D = _eia_c2_dollar()
    L, D = L.dropna(), D.reindex(L.dropna().index)
    crack = (2 * 42 * L.rbob + 42 * L.heatoil - 3 * L.wti) / 3                    # $/bbl
    notional = (2 * 42 * L.rbob + 42 * L.heatoil + 3 * L.wti).shift(1)
    ret = ((2 * 42 * D.rbob + 42 * D.heatoil - 3 * D.wti) / notional).fillna(0.0)  # long crack, per unit gross notional
    return _spread_test(hid, crack, ret, 3.0, "EIA NYMEX contract 2, roll-stitched dollar changes; long crack = long 2 RB + 1 HO, short 3 CL.")


def hb30_gasoline_diesel_spread(hid="HB30_gasoline_diesel_spread"):
    L, D = _eia_c2_dollar()
    L, D = L.dropna(), D.reindex(L.dropna().index)
    spread = L.rbob - L.heatoil
    ret = (0.5 * D.rbob / L.rbob.shift(1) - 0.5 * D.heatoil / L.heatoil.shift(1)).fillna(0.0)
    return _spread_test(hid, spread, ret, 3.0, "EIA NYMEX contract 2, roll-stitched; long spread = long RBOB, short HO, equal dollars.")


EXPERIMENTS["HB29_crack_spread_reversion"] = hb29_crack_spread_reversion
EXPERIMENTS["HB30_gasoline_diesel_spread"] = hb30_gasoline_diesel_spread


def _hb31_slots(method, npairs):
    R = _yd_r(None) if False else None
    y = _hist("yahoo_daily"); y = y[~y.sym.isin(["^GSPC", "GC=F"])]
    y = y.assign(d=pd.to_datetime(y.ts, utc=True).dt.normalize())
    Px = y.pivot_table(index="d", columns="sym", values="ac").sort_index()
    LP = np.log(Px); RT = LP.diff()
    idx = LP.index; ym = idx.tz_localize(None).to_period("M")
    starts = pd.Series(np.arange(len(idx)), index=idx).groupby(ym).first()
    syms = np.array(LP.columns)
    P = np.zeros((len(idx), npairs)); RR = np.zeros((len(idx), npairs))
    for m, i0 in starts.items():
        if i0 < 252: continue
        sel = np.where(ym == m)[0]
        W = LP.iloc[i0 - 252:i0]
        ok = W.notna().all().to_numpy() & LP.iloc[sel].notna().all().to_numpy()
        cols = syms[ok]
        if len(cols) < 2: continue
        X = W[cols].to_numpy()                                   # T x n log prices
        rc = np.corrcoef(np.diff(X, axis=0).T)
        iu = np.triu_indices(len(cols), 1)
        keep = rc[iu] < 0.995
        a_i, b_i = iu[0][keep], iu[1][keep]
        if method == "distance":
            N = X - X[0]
            dist = ((N[:, a_i] - N[:, b_i]) ** 2).sum(0)
            order = np.argsort(dist)
            beta = np.ones(len(a_i))
        else:
            xa, xb = X[:, a_i], X[:, b_i]
            xbm, xam = xb - xb.mean(0), xa - xa.mean(0)
            beta = (xam * xbm).sum(0) / (xbm ** 2).sum(0)
            res = xam - beta * xbm
            dr, lr = np.diff(res, axis=0), res[:-1]
            lrm = lr - lr.mean(0); drm = dr - dr.mean(0)
            g = (lrm * drm).sum(0) / (lrm ** 2).sum(0)
            e = drm - g * lrm
            se = np.sqrt((e ** 2).sum(0) / (len(e) - 2) / (lrm ** 2).sum(0))
            t = g / se
            order = np.argsort(t); order = order[t[order] < -3.34]
        used = set(); k = 0
        for j in order:
            if k >= npairs: break
            A, B = cols[a_i[j]], cols[b_i[j]]
            if A in used or B in used: continue
            used |= {A, B}
            bt_ = beta[j]
            if method == "distance":
                fa, fb = W[A] - W[A].iloc[0], W[B] - W[B].iloc[0]
                fs = fa - fb
                tr = (LP[A].iloc[sel] - W[A].iloc[0]) - (LP[B].iloc[sel] - W[B].iloc[0])
                r = (RT[A].iloc[sel] - RT[B].iloc[sel]) / 2
            else:
                fs = W[A] - bt_ * W[B]
                tr = LP[A].iloc[sel] - bt_ * LP[B].iloc[sel]
                r = (RT[A].iloc[sel] - bt_ * RT[B].iloc[sel]) / (1 + abs(bt_))
            z = ((tr - fs.mean()) / fs.std()).to_numpy()
            cur = 0.0; pos = np.zeros(len(sel))
            for t_ in range(len(sel)):
                if cur > 0 and z[t_] >= 0 or cur < 0 and z[t_] <= 0: cur = 0.0
                if cur == 0:
                    if z[t_] > 2: cur = -1.0
                    elif z[t_] < -2: cur = 1.0
                pos[t_] = cur
            held = np.r_[0.0, pos[:-1]]                          # decided at the close, held next day; flat at month start
            P[sel, k] = held; RR[sel, k] = np.nan_to_num(r.to_numpy())
            k += 1
    return pd.DataFrame(P, index=idx), pd.DataFrame(RR, index=idx)


def _slots_book(P, RR):
    cost = P.diff().abs().fillna(0.0) * 2e-4
    bench = P.expanding().mean().shift(1).fillna(0.0) * RR
    f = lambda D: D.mean(axis=1)
    pn, gr, co = f(P * RR - cost - bench), f(P * RR - bench), f(cost)
    ix = P.index + pd.Timedelta(hours=21)
    g = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(g(pn), g(gr), g(co), g(pn * 0), g(P.abs().mean(axis=1)), 252)


def hb31_data_selected_pairs(hid="HB31_data_selected_pairs"):
    comp, results = {}, {}
    for method in ("distance", "coint"):
        for n in (5, 20):
            P, RR = _hb31_slots(method, n)
            first = P.abs().sum(axis=1).to_numpy().nonzero()[0][0]
            P, RR = P.iloc[first:], RR.iloc[first:]
            comp[f"{method}_{n}"] = (P, RR); results[f"{method}_{n}"] = _slots_book(P, RR)

    def placebo(name):
        P, RR = comp[name]; rows = pd.Series(np.arange(len(P)), index=P.index)
        return (lambda q: stats.sharpe(_slots_book(pd.DataFrame(P.to_numpy()[q.to_numpy()], index=P.index), RR).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=10, holdout_days=365,
                         notes="45 Yahoo ETFs; monthly formation 252 days; distance or Engle-Granger selection; |z|>2 entry, exit at 0, closed at month end.")


EXPERIMENTS["HB31_data_selected_pairs"] = hb31_data_selected_pairs


def _yd_px(syms):
    y = _hist("yahoo_daily"); y = y[y.sym.isin(syms)].assign(d=lambda x: pd.to_datetime(x.ts, utc=True).dt.normalize())
    return {f: y.pivot_table(index="d", columns="sym", values=f).sort_index() for f in ("o", "c", "ac")}


def _sig_book(p, r, cost_bp=1.0):
    cost = p.diff().abs().fillna(0.0) * cost_bp * 1e-4
    bench = p.expanding().mean().shift(1).fillna(0.0) * r
    ix = r.index + pd.Timedelta(hours=21)
    f = lambda q: pd.Series(q.to_numpy(), index=ix)
    return bt.Result(f(p * r - cost - bench), f(p * r - bench), f(cost), f(r * 0), f(p), 252)


def _sig_test(hid, pos, notes, horizon):
    results = {k: _sig_book(p, r) for k, (p, r) in pos.items()}

    def placebo(name):
        p, r = pos[name]; rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(_sig_book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index), r).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=horizon, holdout_days=365, notes=notes)


def hb32_leveraged_etf_rebalance(hid="HB32_leveraged_etf_rebalance"):
    X = _yd_px(["SPY", "QQQ", "IWM"])
    ac = X["ac"].dropna(); o, c = X["o"].reindex(ac.index), X["c"].reindex(ac.index)
    rcc = np.log(ac).diff()
    roc = np.log(c / o)                                     # day t+1 open to close
    sd = rcc.rolling(60).std().shift(1)
    comp = {}
    for k in (1, 2):
        sig = (-np.sign(rcc) * (rcc.abs() > k * sd)).fillna(0.0)       # known at the close of t
        P = sig.shift(1).fillna(0.0)
        for w in ("cc", "oc"):
            comp[f"k{k}_{w}"] = (P, (rcc if w == "cc" else roc).fillna(0.0))

    def book(P, R):
        cost = P.diff().abs().fillna(0.0) * 1e-4 * (1 if True else 0)
        if True:  # open-to-close: in and out every traded day
            pass
        bench = P.expanding().mean().shift(1).fillna(0.0) * R
        f = lambda D: D.mean(axis=1)
        pn, gr, co = f(P * R - cost - bench), f(P * R - bench), f(cost)
        ix = P.index + pd.Timedelta(hours=21)
        g = lambda q: pd.Series(q.to_numpy(), index=ix)
        return bt.Result(g(pn), g(gr), g(co), g(pn * 0), g(P.abs().mean(axis=1)), 252)

    def book_w(name, P):
        R = comp[name][1]
        if name.endswith("oc"):   # round trip each traded day
            cost = P.abs() * 2e-4
            bench = P.expanding().mean().shift(1).fillna(0.0) * R
            f = lambda D: D.mean(axis=1)
            pn, gr, co = f(P * R - cost - bench), f(P * R - bench), f(cost)
            ix = P.index + pd.Timedelta(hours=21)
            g = lambda q: pd.Series(q.to_numpy(), index=ix)
            return bt.Result(g(pn), g(gr), g(co), g(pn * 0), g(P.abs().mean(axis=1)), 252)
        return book(P, R)

    results = {k: book_w(k, P) for k, (P, R) in comp.items()}

    def placebo(name):
        P = comp[name][0]; rows = pd.Series(np.arange(len(P)), index=P.index)
        return (lambda q: stats.sharpe(book_w(name, pd.DataFrame(P.to_numpy()[q.to_numpy()], index=P.index, columns=P.columns)).pnl)), rows

    return gate.evaluate(hid, results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365,
                         notes="SPY/QQQ/IWM equal weight; fade days with |r| > k x 60-day sd; next day close-to-close (1 bp per change) or open-to-close (round trip 2 bp).")


def hb33_vol_target_deleveraging(hid="HB33_vol_target_deleveraging"):
    ac = _yd_px(["SPY"])["ac"]["SPY"].dropna()
    r = np.log(ac).diff()
    ratio = r.rolling(5).std() / r.rolling(60).std()
    pos = {}
    for mode in ("ls", "short"):
        raw = pd.Series(0.0, index=r.index)
        raw[ratio > 1.5] = -1.0
        if mode == "ls": raw[ratio < 0.7] = 1.0
        for h in (5, 10):
            # hold h days after each signal day: the latest signal within the last h days decides
            p = raw.replace(0.0, np.nan).ffill(limit=h - 1).fillna(0.0).shift(1).fillna(0.0)
            pos[f"{mode}_h{h}"] = (p, r.fillna(0.0))
    return _sig_test(hid, pos, "SPY; 5-day / 60-day realised vol ratio; short above 1.5, long below 0.7 (ls).", 10)


EXPERIMENTS["HB32_leveraged_etf_rebalance"] = hb32_leveraged_etf_rebalance
EXPERIMENTS["HB33_vol_target_deleveraging"] = hb33_vol_target_deleveraging


def hb34_oil_leads_tips(hid="HB34_oil_leads_tips"):
    R = _yd_r(["XLE", "USO", "TIP", "IEF"])
    b = (R.TIP.rolling(252).cov(R.IEF) / R.IEF.rolling(252).var()).shift(1)
    be = (R.TIP - b * R.IEF).dropna()
    pos = {}
    for src in ("XLE", "USO"):
        x = R[src].reindex(be.index); sd = x.rolling(60).std().shift(1)
        for filt in ("all", "1sd"):
            sig = np.sign(x) if filt == "all" else np.sign(x) * (x.abs() > sd)
            pos[f"{src}_{filt}"] = (sig.shift(1).fillna(0.0), be.fillna(0.0))
    res = {k: _sig_book(p, r, 1.5) for k, (p, r) in pos.items()}

    def placebo(name):
        p, r = pos[name]; rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(_sig_book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index), r, 1.5).pnl)), rows

    return gate.evaluate(hid, res, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365,
                         notes="TIP minus rolling IEF beta, next day, in the sign of today's XLE/USO return.")


def hb35_stocks_lead_treasuries(hid="HB35_stocks_lead_treasuries"):
    R = _yd_r(["SPY", "IEF", "TLT"])
    x = R.SPY; sd = x.rolling(60).std().shift(1)
    pos = {}
    for c in ("IEF", "TLT"):
        for filt in ("all", "1sd"):
            sig = np.sign(x) if filt == "all" else np.sign(x) * (x.abs() > sd)
            pos[f"{c}_{filt}"] = (sig.shift(1).fillna(0.0), R[c].fillna(0.0))
    return _sig_test(hid, pos, "IEF/TLT next day in the sign of today's SPY return.", 1)


EXPERIMENTS["HB34_oil_leads_tips"] = hb34_oil_leads_tips
EXPERIMENTS["HB35_stocks_lead_treasuries"] = hb35_stocks_lead_treasuries


EQ_ETFS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "EWA", "EWC", "EWD", "EWG", "EWH", "EWI", "EWJ", "EWL", "EWN", "EWP", "EWQ",
           "EWS", "EWT", "EWU", "EWW", "EWY", "EWZ", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


def hb36_equity_next_day_reversal(hid="HB36_equity_next_day_reversal"):
    R = _yd_r(EQ_ETFS)["2004":]
    bask = R.mean(axis=1, skipna=True)
    pos = {}
    for name, r in (("SPY", R.SPY), ("basket", bask)):
        sd = r.rolling(60).std().shift(1)
        for filt in ("all", "1sd"):
            sig = -np.sign(r) if filt == "all" else -np.sign(r) * (r.abs() > sd)
            pos[f"{name}_{filt}"] = (sig.shift(1).fillna(0.0), r.fillna(0.0))
    return _sig_test(hid, pos, "Fade today's SPY / equal-weight equity ETF basket move over the next day.", 1)


EXPERIMENTS["HB36_equity_next_day_reversal"] = hb36_equity_next_day_reversal


def hb37_treasury_auction_cycle(hid="HB37_treasury_auction_cycle"):
    import os
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS10", "DGS30"])].pivot_table(index="ts", columns="sid", values="v").sort_index()
    Y = Y[Y.index >= "1990-01-01"].dropna(how="all")
    A = pd.read_csv(os.path.join(os.environ.get("SOKO_DB", ""), "hist", "treasury_auctions.csv"))
    A = A[A.security_type.isin(["Note", "Bond"])]
    A["d"] = pd.to_datetime(A.d, utc=True)
    idx = Y.index
    pos = {}
    for sid, lo, hi, dur in (("DGS10", 9.0, 10.5, 8.0), ("DGS30", 28.0, 31.0, 17.0)):
        dts = A[(A.yrs >= lo) & (A.yrs <= hi)].d
        r = (-dur * Y[sid].diff() / 100).fillna(0.0)
        ii = np.searchsorted(idx.values, dts.values)
        ii = ii[(ii > 6) & (ii < len(idx) - 4)]
        for mode in ("ls", "post"):
            p = np.zeros(len(idx))
            for t in ii:
                if mode == "ls": p[t - 5:t] = -1.0            # held on days t-5..t-1 (returns close t-6 -> close t-1)
                p[t + 1:t + 4] = 1.0                           # held on days t+1..t+3 (close t -> close t+3)
            pos[f"{sid[3:]}_{mode}"] = (pd.Series(p, index=idx), r)
    return _sig_test(hid, pos, "FRED CMT yields, r = -D dy; 10y/30y auction dates from TreasuryDirect.", 5)


EXPERIMENTS["HB37_treasury_auction_cycle"] = hb37_treasury_auction_cycle


def _monthly_sig_test(hid, msig, r, notes, cost_bp=1.0):
    """msig: dict cfg -> monthly Series (PeriodIndex M) of positions decided at that month's end; r: daily returns."""
    ym = r.index.tz_localize(None).to_period("M") if r.index.tz is not None else r.index.to_period("M")
    pos = {}
    for k, s in msig.items():
        p = pd.Series(s.shift(1).reindex(ym).to_numpy(), index=r.index).fillna(0.0)
        pos[k] = (p, s)
    book = lambda p: _sig_book(p, r, cost_bp)
    res = {k: book(p) for k, (p, _) in pos.items()}

    def placebo(name):
        s = pos[name][1].dropna(); rows = pd.Series(np.arange(len(s)), index=s.index)
        def stat(q):
            sh = pd.Series(s.to_numpy()[q.to_numpy()], index=s.index)
            return stats.sharpe(book(pd.Series(sh.shift(1).reindex(ym).to_numpy(), index=r.index).fillna(0.0)).pnl)
        return stat, rows

    return gate.evaluate(hid, res, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365, notes=notes)


def _fred_extra(sid):
    d = _hist("fred_extra"); d = d[d.sid == sid]
    return pd.Series(d.v.to_numpy(), index=pd.to_datetime(d.ts, utc=True)).sort_index()


def _month_end(s):
    s = s.dropna(); return s.groupby(s.index.tz_localize(None).to_period("M")).last()


def _spx_r():
    R = _yd_r(["^GSPC"]); return R["^GSPC"]["1986-01-01":].dropna()


def hb38_oil_predicts_stocks(hid="HB38_oil_predicts_stocks"):
    oil = _month_end(np.log(_fred_extra("DCOILWTICO")))
    r = _spx_r(); msig = {}
    for lb in (1, 3):
        ch = oil.diff(lb)
        msig[f"lb{lb}_ls"] = -np.sign(ch)
        msig[f"lb{lb}_lf"] = (ch <= 0).astype(float).where(ch.notna())
    return _monthly_sig_test(hid, msig, r, "WTI month-end log change; S&P 500 next month.")


def hb39_copper_gold_leads_yields(hid="HB39_copper_gold_leads_yields"):
    import os
    hg = pd.read_csv(os.path.join(os.environ.get("SOKO_DB", ""), "hist", "hg_yahoo.csv"))
    hg = pd.Series(hg.hg.to_numpy(), index=pd.to_datetime(hg.iloc[:, 0], utc=True).dt.normalize())
    gc = _yd_px(["GC=F"])["c"]["GC=F"]
    ratio = _month_end(np.log(hg.groupby(level=0).last()).sub(np.log(gc), fill_value=np.nan).dropna())
    y = _hist("fred_cmt_yields"); y10 = y[y.sid == "DGS10"].set_index("ts").v.sort_index()
    r = (-8.0 * y10.diff() / 100).dropna()["2000-09-01":]
    msig = {}
    for lb in (1, 3):
        ch = ratio.diff(lb)
        msig[f"lb{lb}_ls"] = -np.sign(ch)
        msig[f"lb{lb}_so"] = -(ch > 0).astype(float).where(ch.notna())
    return _monthly_sig_test(hid, msig, r, "log(copper/gold) month-end change; 10y duration next month.")


def hb40_credit_leads_stocks(hid="HB40_credit_leads_stocks"):
    sp = _month_end(_fred_extra("BAA10Y"))
    r = _spx_r(); msig = {}
    for lb in (1, 3):
        ch = sp.diff(lb)
        msig[f"lb{lb}_ls"] = -np.sign(ch)
        msig[f"lb{lb}_lf"] = (ch <= 0).astype(float).where(ch.notna())
    return _monthly_sig_test(hid, msig, r, "Baa-10y spread month-end change; S&P 500 next month.")


EXPERIMENTS["HB38_oil_predicts_stocks"] = hb38_oil_predicts_stocks
EXPERIMENTS["HB39_copper_gold_leads_yields"] = hb39_copper_gold_leads_yields
EXPERIMENTS["HB40_credit_leads_stocks"] = hb40_credit_leads_stocks


def hb41_pce_breakeven_gap_2y(hid="HB41_pce_breakeven_gap_2y"):
    d = _hist("fred_extra")
    pce = d[d.sid == "PCEPILFE"].sort_values("ts")
    yoy = pd.Series((np.log(pce.v).diff(12) * 100).to_numpy(), index=pd.to_datetime(pce.tk, utc=True))   # indexed by time known
    be = _fred_extra("T5YIE")
    pce_known = yoy.dropna().reindex(be.index.union(yoy.index)).ffill().reindex(be.index)
    gap = _month_end(pce_known - be)
    y = _hist("fred_cmt_yields"); y2 = y[y.sid == "DGS2"].set_index("ts").v.sort_index()
    r = (-1.9 * y2.diff() / 100).dropna()["2003-02-01":]
    zl = (gap - gap.rolling(36).mean()) / gap.rolling(36).std()
    ch = gap.diff(3); zc = ch / ch.rolling(36).std()
    msig = {}
    for nm, z in (("level", zl), ("chg3", zc)):
        msig[f"{nm}_sign"] = -np.sign(z)
        msig[f"{nm}_1sd"] = -np.sign(z) * (z.abs() > 1)
    return _monthly_sig_test(hid, msig, r, "core PCE yoy (known with a 2-month lag) minus 5y breakeven; 2y duration next month.")


EXPERIMENTS["HB41_pce_breakeven_gap_2y"] = hb41_pce_breakeven_gap_2y


def hb42_slope_predicts_bond_excess(hid="HB42_slope_predicts_bond_excess"):
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS2", "DGS5"])].pivot_table(index="ts", columns="sid", values="v").sort_index()
    f = _hist("fred_daily"); tb = f[f.sid == "DTB3"].set_index("ts").v.sort_index()
    Y["DTB3"] = tb.reindex(Y.index).ffill()
    Y = Y["1980-01-01":].dropna()
    msig, rr = {}, {}
    for sid, dur in (("DGS2", 1.9), ("DGS5", 4.5)):
        r = (Y[sid].shift(1) / 100 / 252 - dur * Y[sid].diff() / 100 - Y.DTB3.shift(1) / 100 / 252).dropna()
        sl = _month_end(Y[sid] - Y.DTB3)
        z = (sl - sl.rolling(60).mean()) / sl.rolling(60).std()
        rr[sid] = r
        msig[(sid, "lf")] = (z > 0).astype(float).where(z.notna())
        msig[(sid, "ls")] = np.sign(z)
    # two return series: run each instrument through the monthly tester, then merge the four configs
    res, pl = {}, {}
    for sid in ("DGS2", "DGS5"):
        r = rr[sid]; ym = r.index.tz_localize(None).to_period("M")
        for mode in ("lf", "ls"):
            s = msig[(sid, mode)]
            p = pd.Series(s.shift(1).reindex(ym).to_numpy(), index=r.index).fillna(0.0)
            k = f"{sid[3:]}y_{mode}"; res[k] = _sig_book(p, r); pl[k] = (s, r, ym)

    def placebo(name):
        s, r, ym = pl[name]; s = s.dropna(); rows = pd.Series(np.arange(len(s)), index=s.index)
        def stat(q):
            sh = pd.Series(s.to_numpy()[q.to_numpy()], index=s.index)
            return stats.sharpe(_sig_book(pd.Series(sh.shift(1).reindex(ym).to_numpy(), index=r.index).fillna(0.0), r).pnl)
        return stat, rows

    return gate.evaluate(hid, res, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365,
                         notes="Excess return over 3m bills; slope z vs 60 months; monthly.")


def hb43_breakeven_oil_residual(hid="HB43_breakeven_oil_residual"):
    R = _yd_r(["TIP", "IEF"])
    b = (R.TIP.rolling(252).cov(R.IEF) / R.IEF.rolling(252).var()).shift(1)
    tr = (R.TIP - b * R.IEF).dropna()
    be = _fred_extra("T5YIE"); oil = np.log(_fred_extra("DCOILWTICO"))
    df = pd.concat([be, oil], axis=1, keys=["be", "oil"]).dropna()
    df.index = df.index.normalize()
    pos = {}
    for w in (126, 252):
        cov = df.be.rolling(w).cov(df.oil); var = df.oil.rolling(w).var()
        beta = cov / var; alpha = df.be.rolling(w).mean() - beta * df.oil.rolling(w).mean()
        res = df.be - (alpha + beta * df.oil)                          # uses today's be and oil and the window ending today
        z = (res - res.rolling(252).mean()) / res.rolling(252).std()
        z = z.reindex(tr.index.normalize()).set_axis(tr.index)
        for entry in (1.5, 2.0):
            # breakeven too low (z < -entry) -> long TIP vs IEF
            pos[f"z{entry}_w{w}"] = (_z_positions(z, entry), tr.fillna(0.0))
    res_ = {k: _sig_book(p, r, 1.5) for k, (p, r) in pos.items()}

    def placebo(name):
        p, r = pos[name]; rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(_sig_book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index), r, 1.5).pnl)), rows

    return gate.evaluate(hid, res_, ppy=252, placebo_fn=placebo, horizon=10, holdout_days=365,
                         notes="T5YIE residual on log WTI (rolling OLS), z vs 252 days; TIP minus IEF beta.")


EXPERIMENTS["HB42_slope_predicts_bond_excess"] = hb42_slope_predicts_bond_excess
EXPERIMENTS["HB43_breakeven_oil_residual"] = hb43_breakeven_oil_residual


def _last_k_days(idx, k):
    ym = pd.Series(idx.tz_localize(None).to_period("M") if idx.tz is not None else idx.to_period("M"), index=idx)
    rank = ym.groupby(ym).cumcount(ascending=False)          # 0 = last trading day of the month
    last_month = ym == ym.iloc[-1]
    return ((rank < k) & ~last_month).astype(float)          # the current, unfinished month is left out


def _hedged(sym_r, ief_r):
    b = (sym_r.rolling(252).cov(ief_r) / ief_r.rolling(252).var()).shift(1)
    return (sym_r - b * ief_r).dropna()


def _muni_r():
    m = _hist("yahoo_muni"); m = m.assign(d=pd.to_datetime(m.ts, utc=True).dt.normalize())
    P = m.pivot_table(index="d", columns="sym", values="ac").sort_index()
    ief = _yd_r(["IEF"])["IEF"]
    R = np.log(P).diff()
    R = R.reindex(ief.index)                                  # NYSE trading days of the ETF file
    return {s: _hedged(R[s].dropna(), ief.reindex(R[s].dropna().index)) for s in ("VWITX", "MUB")}


def hb44_tips_month_end_hedged(hid="HB44_tips_month_end_hedged"):
    R = _yd_r(["TIP", "IEF"]); tr = _hedged(R.TIP.dropna(), R.IEF.reindex(R.TIP.dropna().index))
    f = _hist("fred_daily"); y = _hist("fred_cmt_yields")
    ri = f[f.sid == "DFII10"].set_index("ts").v.sort_index()
    nm = y[y.sid == "DGS10"].set_index("ts").v.sort_index()
    df = pd.concat([nm, ri], axis=1, keys=["n", "r"]).dropna()
    be = (8.0 * (df.n.diff() - df.r.diff()) / 100).dropna()
    pos = {}
    for nmz, r in (("tipief", tr), ("fredbe", be)):
        for k in (3, 5):
            pos[f"{nmz}_last{k}"] = (_last_k_days(r.index, k), r)
    return _sig_test_c(hid, pos, 1.5, "TIP hedged with IEF beta, or FRED 10y breakeven return; last k trading days of each month.", 5)


def _sig_test_c(hid, pos, cost_bp, notes, horizon):
    res = {k: _sig_book(p, r, cost_bp) for k, (p, r) in pos.items()}

    def placebo(name):
        p, r = pos[name]; rows = pd.Series(np.arange(len(p)), index=p.index)
        return (lambda q: stats.sharpe(_sig_book(pd.Series(p.to_numpy()[q.to_numpy()], index=p.index), r, cost_bp).pnl)), rows

    return gate.evaluate(hid, res, ppy=252, placebo_fn=placebo, horizon=horizon, holdout_days=365, notes=notes)


def hb45_muni_summer_reinvestment(hid="HB45_muni_summer_reinvestment"):
    M = _muni_r(); pos = {}
    for s, r in M.items():
        mo = pd.Series(r.index.month, index=r.index)
        pos[f"{s}_junjul"] = (mo.isin([6, 7]).astype(float), r)
        pos[f"{s}_junjul_decjan"] = (mo.isin([6, 7, 12, 1]).astype(float), r)
    return _sig_test_c(hid, pos, 2.0, "VWITX/MUB hedged with IEF beta; June-July (and December-January) windows.", 21)


def hb46_muni_month_end_hedged(hid="HB46_muni_month_end_hedged"):
    M = _muni_r(); pos = {}
    for s, r in M.items():
        for k in (3, 5):
            pos[f"{s}_last{k}"] = (_last_k_days(r.index, k), r)
    return _sig_test_c(hid, pos, 2.0, "VWITX/MUB hedged with IEF beta; last k trading days of each month.", 5)


EXPERIMENTS["HB44_tips_month_end_hedged"] = hb44_tips_month_end_hedged
EXPERIMENTS["HB45_muni_summer_reinvestment"] = hb45_muni_summer_reinvestment
EXPERIMENTS["HB46_muni_month_end_hedged"] = hb46_muni_month_end_hedged


def hb47_japan_etf_july_distribution(hid="HB47_japan_etf_july_distribution"):
    d = _hist("n225_daily").copy(); d["ts"] = pd.to_datetime(d.ts, utc=True)
    c = d.set_index("ts").c.sort_index()
    r = np.log(c).diff().fillna(0.0)["2011-01-01":]
    idx = r.index; loc = pd.Series(np.arange(len(idx)), index=idx)
    pos = {}
    for k in (5, 10):
        for ex in ("D1", "D2"):
            p = np.zeros(len(idx))
            for y in sorted(set(idx.year)):
                g = idx[(idx.year == y) & (idx.month == 7)]
                d1 = g[g.day <= 8]; d2 = g[g.day <= 10]
                if len(d1) == 0: continue
                i1 = loc[d1[-1]]; i2 = loc[d2[-1]]
                end = i1 if ex == "D1" else i2
                start = i1 - k                                  # short from the close of day i1-k: returns of days i1-k+1 .. end
                if start < 1: continue
                p[start + 1:end + 1] = -1.0
            pos[f"k{k}_{ex}"] = (pd.Series(p, index=idx), r)
    return _sig_test_c(hid, pos, 2.0, "Yahoo ^N225; short into the Japanese ETFs' 8/10 July accounting dates.", 10)


EXPERIMENTS["HB47_japan_etf_july_distribution"] = hb47_japan_etf_july_distribution


def _vx_cm():
    """1-month constant-maturity blend of the first two VX contracts (settle to settle), and the 2nd contract alone."""
    d = _hist("cboe_vx").copy()
    d["td"] = pd.to_datetime(d["Trade Date"]); d["ex"] = pd.to_datetime(d["expiry"])
    d = d[(d.Settle > 0)].drop_duplicates(["td", "ex"], keep="last")
    S = d.pivot_table(index="td", columns="ex", values="Settle").sort_index()
    exps = np.array(sorted(S.columns))
    days = S.index
    r_cm, r_2 = [], []
    for i in range(1, len(days)):
        t0, t1 = days[i - 1], days[i]
        fut = exps[exps > t0]                       # contracts alive after t0's close (front expires after t0)
        if len(fut) < 2: r_cm.append(np.nan); r_2.append(np.nan); continue
        e1, e2 = fut[0], fut[1]
        prev_ex = exps[exps <= t0][-1] if (exps <= t0).any() else e1 - pd.Timedelta(days=30)
        w1 = (e1 - t0).days / max((e1 - prev_ex).days, 1)
        w1 = min(max(w1, 0.0), 1.0)
        def ret(e):
            a, b = S.at[t0, e], S.at[t1, e] if e in S.columns else np.nan
            return b / a - 1 if (a == a and b == b and a > 0) else np.nan
        x1, x2 = ret(e1), ret(e2)
        r_cm.append(w1 * x1 + (1 - w1) * x2); r_2.append(x2)
    ix = pd.DatetimeIndex(days[1:]).tz_localize("UTC") + pd.Timedelta(hours=21)
    return pd.Series(r_cm, index=ix).fillna(0.0), pd.Series(r_2, index=ix).fillna(0.0)


def hb48_vix_etp_close_rebalance(hid="HB48_vix_etp_close_rebalance"):
    cm, m2 = _vx_cm()
    sd = cm.rolling(60).std().shift(1)
    pos = {}
    for nm, r in (("cm", cm), ("m2", m2)):
        for filt in ("all", "1sd"):
            sig = -np.sign(cm) if filt == "all" else -np.sign(cm) * (cm.abs() > sd)
            pos[f"{nm}_{filt}"] = (sig.shift(1).fillna(0.0), r)
    return _sig_test_c(hid, pos, 12.0, "Cboe VX settlements; fade the day's move of the 1M blend over the next day.", 1)


EXPERIMENTS["HB48_vix_etp_close_rebalance"] = hb48_vix_etp_close_rebalance


def hb49_fomc_window_duration(hid="HB49_fomc_window_duration"):
    import os
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS10", "DGS30"])].pivot_table(index="ts", columns="sid", values="v").sort_index()["1990-01-01":]
    F = pd.read_csv(os.path.join(os.environ.get("SOKO_DB", ""), "hist", "fomc_scheduled.csv"))
    fd = pd.to_datetime(F.fomc_date, utc=True)
    pos = {}
    for sid, dur in (("DGS10", 8.0), ("DGS30", 17.0)):
        s = Y[sid].dropna(); idx = s.index
        r = (-dur * s.diff() / 100).fillna(0.0)
        ii = np.searchsorted(idx.values, fd.values)            # first trading day on or after the meeting day
        ii = ii[(ii >= 2) & (ii < len(idx) - 1)]
        for w, (a, b) in (("A", (-1, 1)), ("B", (0, 1))):
            p = np.zeros(len(idx))
            for t in ii:
                p[t + a:t + b + 1] = 1.0
            pos[f"{sid[3:]}y_{w}"] = (pd.Series(p, index=idx), r)
    return _sig_test_c(hid, pos, 1.0, "FRED CMT, r = -D dy; long duration on days around scheduled FOMC meetings.", 3)


EXPERIMENTS["HB49_fomc_window_duration"] = hb49_fomc_window_duration


def hb50_post_fomc_giveback_short(hid="HB50_post_fomc_giveback_short"):
    import os
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS2", "DGS10"])].pivot_table(index="ts", columns="sid", values="v").sort_index()["1990-01-01":]
    F = pd.read_csv(os.path.join(os.environ.get("SOKO_DB", ""), "hist", "fomc_scheduled.csv"))
    fd = pd.to_datetime(F.fomc_date, utc=True)
    pos = {}
    for sid, dur in (("DGS2", 1.9), ("DGS10", 8.0)):
        s = Y[sid].dropna(); idx = s.index
        r = (-dur * s.diff() / 100).fillna(0.0)
        ii = np.searchsorted(idx.values, fd.values); ii = ii[(ii >= 1) & (ii < len(idx) - 5)]
        for w, days in (("d3", (3,)), ("d34", (3, 4))):
            p = np.zeros(len(idx))
            for t in ii:
                for k in days: p[t + k] = -1.0
            pos[f"{sid[3:]}y_{w}"] = (pd.Series(p, index=idx), r)
    return _sig_test_c(hid, pos, 1.0, "FRED CMT; short duration on day 3 (or 3-4) after scheduled FOMC meetings.", 2)


EXPERIMENTS["HB50_post_fomc_giveback_short"] = hb50_post_fomc_giveback_short


def _event_window_pos(idx, dates, offsets):
    ii = np.searchsorted(idx.values, dates.values)
    ii = ii[(ii >= -min(offsets)) & (ii < len(idx) - max(offsets) - 1)]
    p = np.zeros(len(idx))
    for t in ii:
        for k in offsets: p[t + k] = 1.0
    return pd.Series(p, index=idx)


def hb51_macro_release_premium(hid="HB51_macro_release_premium"):
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS5", "DGS10"])].pivot_table(index="ts", columns="sid", values="v").sort_index()["1999-01-01":]
    a = _hist("alfred_releases")
    rel = {s: pd.DatetimeIndex(pd.to_datetime(a[a.sid == s].ts, utc=True).drop_duplicates().sort_values()) for s in ("PAYEMS", "CPILFESL")}
    pos = {}
    for sid, dur in (("DGS5", 4.5), ("DGS10", 8.0)):
        s = Y[sid].dropna(); idx = s.index; r = (-dur * s.diff() / 100).fillna(0.0)
        for nm, dts in (("nfp", rel["PAYEMS"]), ("nfp_cpi", rel["PAYEMS"].union(rel["CPILFESL"]))):
            # release at 8:30 ET on a trading day: hold the return of that day (close before -> close of the day)
            p = pd.Series(idx.isin(dts.normalize()).astype(float), index=idx)
            pos[f"{sid[3:]}y_{nm}"] = (p, r)
    return _sig_test_c(hid, pos, 1.0, "FRED CMT; long duration on payroll / CPI release days (ALFRED vintage dates).", 1)


def hb52_ecb_window_duration(hid="HB52_ecb_window_duration"):
    import os
    e = _hist("ecb_aaa_yields")
    E = e.pivot_table(index="ts", columns="sid", values="v").sort_index()
    E.index = pd.to_datetime(E.index, utc=True).normalize()
    M = pd.read_csv(os.path.join(os.environ.get("SOKO_DB", ""), "hist", "ecb_meetings.csv"))
    md = pd.DatetimeIndex(pd.to_datetime(M.date, utc=True))
    pos = {}
    for sid, dur in (("EA_AAA_PY_5Y", 4.7), ("EA_AAA_PY_10Y", 9.0)):
        s = E[sid].dropna(); idx = s.index; r = (-dur * s.diff() / 100).fillna(0.0)
        for w, offs in (("A", (-1, 0, 1)), ("B", (0, 1))):
            pos[f"{sid.split('_')[-1]}_{w}"] = (_event_window_pos(idx, md, offs), r)
    return _sig_test_c(hid, pos, 1.0, "ECB AAA par yields; long euro duration around ECB monetary policy meetings.", 3)


EXPERIMENTS["HB51_macro_release_premium"] = hb51_macro_release_premium
EXPERIMENTS["HB52_ecb_window_duration"] = hb52_ecb_window_duration


def _fomc_dates():
    import os
    F = pd.read_csv(os.path.join(os.environ.get("SOKO_DB", ""), "hist", "fomc_scheduled.csv"))
    return pd.DatetimeIndex(pd.to_datetime(F.fomc_date, utc=True))


def hb53_fomc_window_bunds(hid="HB53_fomc_window_bunds"):
    e = _hist("ecb_aaa_yields")
    E = e.pivot_table(index="ts", columns="sid", values="v").sort_index()
    E.index = pd.to_datetime(E.index, utc=True).normalize()
    fd = _fomc_dates(); pos = {}
    for sid, dur in (("EA_AAA_PY_5Y", 4.7), ("EA_AAA_PY_10Y", 9.0)):
        s = E[sid].dropna(); idx = s.index; r = (-dur * s.diff() / 100).fillna(0.0)
        for w, offs in (("A", (-1, 0, 1)), ("C", (0, 1))):
            pos[f"{sid.split('_')[-1]}_{w}"] = (_event_window_pos(idx, fd, offs), r)
    return _sig_test_c(hid, pos, 1.0, "ECB AAA par yields; long euro duration around scheduled FOMC meetings.", 3)


def hb54_fomc_minutes_day(hid="HB54_fomc_minutes_day"):
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS10", "DGS30"])].pivot_table(index="ts", columns="sid", values="v").sort_index()["2005-01-01":]
    fd = _fomc_dates(); md = pd.DatetimeIndex(fd[fd >= "2004-12-01"] + pd.Timedelta(days=21))
    pos = {}
    for sid, dur in (("DGS10", 8.0), ("DGS30", 17.0)):
        s = Y[sid].dropna(); idx = s.index; r = (-dur * s.diff() / 100).fillna(0.0)
        for w, offs in (("M", (0,)), ("M2", (0, 1))):
            pos[f"{sid[3:]}y_{w}"] = (_event_window_pos(idx, md, offs), r)
    return _sig_test_c(hid, pos, 1.0, "FRED CMT; long duration on FOMC minutes days (meeting + 21 days).", 2)


EXPERIMENTS["HB53_fomc_window_bunds"] = hb53_fomc_window_bunds
EXPERIMENTS["HB54_fomc_minutes_day"] = hb54_fomc_minutes_day


def hb55_gdpnow_momentum_rates(hid="HB55_gdpnow_momentum_rates"):
    g = _hist("gdpnow_archive").sort_values("date")
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS2", "DGS10"])].pivot_table(index="ts", columns="sid", values="v").sort_index()["2014-05-01":]
    idx = Y.dropna().index
    gd = pd.to_datetime(g.date, utc=True).dt.normalize()
    val = pd.Series(g.gdpnow.to_numpy(), index=gd).groupby(level=0).last().reindex(idx, method="ffill")
    qtr = pd.Series(pd.to_datetime(g.quarter).to_numpy(), index=gd).groupby(level=0).last().reindex(idx, method="ffill")
    pos = {}
    for L in (10, 20):
        ch = val - val.shift(L)
        same = qtr == qtr.shift(L)
        sig = (-np.sign(ch)).where(same, 0.0).fillna(0.0)
        for sid, dur in (("DGS2", 1.9), ("DGS10", 8.0)):
            r = (-dur * Y[sid].reindex(idx).diff() / 100).fillna(0.0)
            pos[f"{sid[3:]}y_L{L}"] = (sig.shift(1).fillna(0.0), r)
    return _sig_test_c(hid, pos, 1.0, "GDPNow real-time archive; duration against the sign of the nowcast change over L days.", 5)


def hb56_cpi_momentum_breakeven_carry(hid="HB56_cpi_momentum_breakeven_carry"):
    a = _hist("alfred_releases"); a = a[a.sid == "CPILFESL"].copy()
    a["ts"] = pd.to_datetime(a.ts, utc=True); a["obs"] = pd.to_datetime(a.obs, utc=True)
    rows = []
    for rd, g in a.groupby("ts"):                      # each release day: the vintage known that day
        g = g.sort_values("obs")
        v = g.set_index("obs").value
        if len(v) < 7: continue
        rows.append((rd, (v.iloc[-1] / v.iloc[-4]) ** 4 * 100 - 100, (v.iloc[-1] / v.iloc[-7]) ** 2 * 100 - 100))
    m = pd.DataFrame(rows, columns=["d", "m3", "m6"]).set_index("d").sort_index()
    m.index = m.index.normalize()
    R = _yd_r(["TIP", "IEF"]); tr = _hedged(R.TIP.dropna(), R.IEF.reindex(R.TIP.dropna().index))
    idx = tr.index
    be = _fred_extra("T5YIE"); be.index = be.index.normalize(); be = be.groupby(level=0).last().reindex(idx, method="ffill")
    mm = m.groupby(level=0).last().reindex(idx, method="ffill")
    pos = {}
    for k in ("m3", "m6"):
        gap = mm[k] - be
        for filt in ("all", "05"):
            sig = np.sign(gap) if filt == "all" else np.sign(gap) * (gap.abs() > 0.5)
            pos[f"{k}_{filt}"] = (sig.fillna(0.0).shift(1).fillna(0.0), tr.fillna(0.0))
    return _sig_test_c(hid, pos, 1.5, "TIP minus IEF beta; sign of core CPI momentum (first prints) minus 5y breakeven.", 21)


EXPERIMENTS["HB55_gdpnow_momentum_rates"] = hb55_gdpnow_momentum_rates
EXPERIMENTS["HB56_cpi_momentum_breakeven_carry"] = hb56_cpi_momentum_breakeven_carry


def hb57_fomc_window_bund_hedged(hid="HB57_fomc_window_bund_hedged"):
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS10", "DGS30"])].pivot_table(index="ts", columns="sid", values="v").sort_index()
    Y.index = pd.to_datetime(Y.index, utc=True).normalize()
    e = _hist("ecb_aaa_yields"); E = e[e.sid == "EA_AAA_PY_10Y"].copy()
    ea = pd.Series(E.v.to_numpy(), index=pd.to_datetime(E.ts, utc=True).dt.normalize()).groupby(level=0).last()
    J = pd.concat([Y, ea.rename("EA10")], axis=1, join="inner").dropna()["2004-09-01":]
    idx = J.index; fd = _fomc_dates(); pos = {}
    for sid, dur in (("DGS10", 8.0), ("DGS30", 17.0)):
        r = (-dur * (J[sid].diff() - J.EA10.diff()) / 100).fillna(0.0)
        for w, offs in (("A", (-1, 0, 1)), ("C", (0, 1))):
            pos[f"US{sid[3:]}_EA10_{w}"] = (_event_window_pos(idx, fd, offs), r)
    return _sig_test_c(hid, pos, 2.0, "US CMT minus euro AAA 10y, DV01-matched, in FOMC windows.", 3)


def hb58_fomc_window_uncertainty_sized(hid="HB58_fomc_window_uncertainty_sized"):
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS10", "DGS30"])].pivot_table(index="ts", columns="sid", values="v").sort_index()
    Y.index = pd.to_datetime(Y.index, utc=True).normalize()
    mv = _hist("move_index"); mv = pd.Series(mv.c.to_numpy(), index=pd.to_datetime(mv.ts, utc=True).dt.normalize()).groupby(level=0).last()
    Y = Y["2003-11-01":].dropna(); idx = Y.index
    m = mv.reindex(idx, method="ffill"); med = m.rolling(252, min_periods=200).median()
    fd = _fomc_dates(); ii = np.searchsorted(idx.values, fd.values); ii = ii[(ii >= 2) & (ii < len(idx) - 2)]
    pos = {}
    for sid, dur in (("DGS10", 8.0), ("DGS30", 17.0)):
        r = (-dur * Y[sid].diff() / 100).fillna(0.0)
        for mode in ("cont", "bin"):
            p = np.zeros(len(idx))
            for t in ii:
                ratio = m.iloc[t - 2] / med.iloc[t - 2] if med.iloc[t - 2] == med.iloc[t - 2] else 1.0
                sz = float(np.clip(ratio, 0.5, 2.0)) if mode == "cont" else (1.5 if ratio > 1 else 0.5)
                p[t - 1:t + 2] = sz
            pos[f"{sid[3:]}y_{mode}"] = (pd.Series(p, index=idx), r)
    return _sig_test_c(hid, pos, 1.0, "FOMC window A sized by MOVE vs its 252-day median at the close of t-2.", 3)


EXPERIMENTS["HB57_fomc_window_bund_hedged"] = hb57_fomc_window_bund_hedged
EXPERIMENTS["HB58_fomc_window_uncertainty_sized"] = hb58_fomc_window_uncertainty_sized


def _ext_proxy(idx):
    """Month-end index-extension proxy per month, using only issues announced by the entry day (4th-last trading day)."""
    a = _hist("treasury_auctions").dropna(subset=["issue_date", "maturity_date", "offering_amt"])
    T = (a.maturity_date - a.issue_date).dt.days / 365.25
    a = a.assign(dd=a.offering_amt * ((1 - 1.02 ** (-2 * T)) / 0.04 - 6.0), m=a.issue_date.dt.to_period("M"))
    ix = idx.tz_localize(None) if idx.tz is not None else idx
    ym = pd.Series(ix.to_period("M"), index=ix); rank = ym.groupby(ym).cumcount(ascending=False)
    entry = pd.Series(ix[rank.to_numpy() == 3], index=ym[rank.to_numpy() == 3].to_numpy())
    vals = {}
    for m, d0 in entry.items():
        x = a[(a.m == m) & (a.announcemt_date <= d0)]; vals[m] = (x.dd.sum(), x.offering_amt.sum())
    E = pd.DataFrame(vals, index=["dd", "amt"]).T.sort_index()
    return (E.dd / E.amt.shift(1).rolling(12, min_periods=12).mean()).replace([np.inf, -np.inf], np.nan)


def hb59_index_extension_size(hid="HB59_index_extension_size"):
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS5", "DGS10"])].pivot_table(index="ts", columns="sid", values="v").sort_index()["1989-01-01":].dropna()
    idx = Y.index; win = _last_k_days(idx, 3)
    ratio = _ext_proxy(idx)
    ym = pd.Series((idx.tz_localize(None) if idx.tz is not None else idx).to_period("M"), index=idx)
    lo_t = ratio.expanding(36).quantile(1 / 3).shift(1); hi_t = ratio.expanding(36).quantile(2 / 3).shift(1); md = ratio.expanding(36).median().shift(1)
    sig = {"terc": (ratio >= hi_t).astype(float) * 0.5 - (ratio <= lo_t).astype(float) * 0.5,
           "med": np.where(ratio > md, 0.5, -0.5)}
    sig["med"] = pd.Series(sig["med"], index=ratio.index).where(md.notna(), 0.0)
    sig["terc"] = sig["terc"].where(hi_t.notna(), 0.0)
    pos = {}
    for sid, dur in (("DGS5", 4.4), ("DGS10", 8.0)):
        r = (-dur * Y[sid].diff() / 100).fillna(0.0)
        for k, s in sig.items():
            p = win * ym.map(s).fillna(0.0).to_numpy()
            pos[f"{sid[3:]}y_{k}"] = (pd.Series(p.to_numpy() if hasattr(p, "to_numpy") else p, index=idx), r)
    return _sig_test_c(hid, pos, 1.0, "Overlay on the month-end window sized by the index-extension proxy (Fiscal Data auctions).", 3)


def hb60_foreign_official_selling(hid="HB60_foreign_official_selling"):
    y = _hist("fred_cmt_yields")
    Y = y[y.sid.isin(["DGS5", "DGS10"])].pivot_table(index="ts", columns="sid", values="v").sort_index()["2007-07-01":].dropna()
    idx = Y.index
    c = _hist("fred_custody"); s = pd.Series(np.log(c.v.to_numpy()), index=pd.to_datetime(c.tk, utc=True).dt.normalize()).sort_index()
    d4 = s.diff(4).dropna()
    A = np.sign(d4)
    lo = d4.expanding(104).quantile(0.10).shift(1); hi = d4.expanding(104).quantile(0.90).shift(1)
    ext = pd.Series(np.where(d4 <= lo, -1.0, np.where(d4 >= hi, 1.0, np.nan)), index=d4.index)
    ext = ext.where(lo.notna())
    B = ext.ffill(limit=3).fillna(0.0)                                   # an extreme signal stays on for 4 weekly releases
    pos = {}
    for sid, dur in (("DGS5", 4.4), ("DGS10", 8.0)):
        r = (-dur * Y[sid].diff() / 100).fillna(0.0)
        for k, sg in (("A", A), ("B", B)):
            p = sg.reindex(idx.union(sg.index)).ffill().reindex(idx).shift(1).fillna(0.0)   # known at the Friday close, earns from the next day
            pos[f"{sid[3:]}y_{k}"] = (p, r)
    return _sig_test_c(hid, pos, 1.0, "Duration signed by the 4-week change in Fed custody holdings for foreign official accounts.", 5)


EXPERIMENTS["HB59_index_extension_size"] = hb59_index_extension_size
EXPERIMENTS["HB60_foreign_official_selling"] = hb60_foreign_official_selling


def hb61_turn_of_month_small_markets(hid="HB61_turn_of_month_small_markets"):
    em = ["EWA", "EWH", "EWS", "EWT", "EWW", "EWY", "EWZ", "EPHE", "EIDO", "THD", "ECH", "EPU", "EZA", "TUR", "EIS", "ENZL", "VNM"]
    sm = ["IWC", "EWX", "SCZ", "IWM"]
    a = pd.concat([_hist("yahoo_daily")[["sym", "ts", "ac"]], _hist("yahoo_illiquid")[["sym", "ts", "ac"]]])
    a["ts"] = pd.to_datetime(a.ts, utc=True).dt.normalize()
    P = a[a.sym.isin(em + sm + ["SPY"])].drop_duplicates(["sym", "ts"], keep="last").pivot_table(index="ts", columns="sym", values="ac").sort_index()
    P = P[P.SPY.notna()]["1996-04-01":]
    R = np.log(P).diff()
    idx = R.index; naive = idx.tz_localize(None)
    ym = pd.Series(naive.to_period("M"), index=idx); k = pd.Series(np.arange(len(idx)), index=idx)
    fe = (k.groupby(ym).transform("count") - k.groupby(ym).cumcount()).to_numpy(); fs = (k.groupby(ym).cumcount() + 1).to_numpy()
    last_month = (ym == ym.iloc[-1]).to_numpy()
    W = {"TOM": ((fe == 1) | (fs <= 3)) & ~(last_month & (fe == 1)), "F3": fs <= 3}
    pos = {}
    for bn, members in (("em", em), ("em_small", em + sm)):
        r = R[members].mean(axis=1).fillna(0.0)
        for wn, w in W.items():
            pos[f"{bn}_{wn}"] = (pd.Series(w.astype(float), index=idx), r)
    return _sig_test_c(hid, pos, 10.0, "Equal-weight EM/small-country (and small-cap) ETF basket at the turn of the month.", 4)


EXPERIMENTS["HB61_turn_of_month_small_markets"] = hb61_turn_of_month_small_markets


# HB62: thin futures continue their own residual move in the next session (order splitting where institutions can't trade)
_THIN = {  # market: (factors, contract size multiplier to $ per price unit, tick value $, slippage ticks per side)
    "ZO=F": (["ZC=F", "ZW=F", "ZS=F"], 50.0, 12.50, 1.5),      # 5,000 bu, price in cents
    "ZR=F": (["ZC=F", "ZW=F", "ZS=F"], 2000.0, 10.00, 2.0),    # 2,000 cwt, price in $/cwt
    "OJ=F": (["SB=F", "KC=F", "BRL=X"], 150.0, 7.50, 3.0),     # 15,000 lb, price in cents
    "DC=F": (["ZC=F", "ZM=F", "LE=F"], 2000.0, 20.00, 2.0),    # 2,000 cwt, price in $/cwt
    "GF=F": (["LE=F", "ZC=F"], 500.0, 12.50, 1.5),             # 50,000 lb, price in cents
}


def _thin_panel():
    d = _hist("yahoo_thin_ohlc").copy()
    d["d"] = pd.to_datetime(d.ts, utc=True).dt.tz_localize(None).dt.normalize()
    d = d.dropna(subset=["c"]).drop_duplicates(["sym", "d"], keep="last")
    return {s: g.set_index("d").sort_index()[["o", "h", "l", "c", "v"]] for s, g in d.groupby("sym")}


def _thin_rets(px):
    r = np.log(px).diff()
    z = r / (r.abs().rolling(60, min_periods=20).median() * 1.4826)
    return r.where((z.abs() <= 5) | z.isna())


def _roll_beta(y, X, w=250):
    B = np.full((len(y), X.shape[1]), np.nan); yv, Xv = y.to_numpy(), X.to_numpy()
    for i in range(w, len(y)):
        a, b = Xv[i - w + 1:i + 1], yv[i - w + 1:i + 1]
        m = ~np.isnan(a).any(1) & ~np.isnan(b)
        if m.sum() > 150: B[i] = np.linalg.lstsq(np.c_[np.ones(m.sum()), a[m]], b[m], rcond=None)[0][1:]
    return pd.DataFrame(B, index=y.index, columns=X.columns)


def _thin_signals():
    Q = _thin_panel(); Z, R, C = {}, {}, {}
    for a, (fs, mult, tick, slip) in _THIN.items():
        P = pd.concat({k: Q[k].c for k in [a] + fs}, axis=1).dropna(); P = P[(P > 0).all(1)]
        Rt = P.apply(_thin_rets); y, X = Rt[a], Rt[fs]
        e = y - (_roll_beta(y, X) * X).sum(1, min_count=len(fs))
        Z[a] = e / e.rolling(250, min_periods=120).std()                        # known at the close of t
        q = Q[a]; traded = q.h > q.l
        R[a] = np.log(q.c / q.o).where(traded, 0.0)                              # session t: open -> settlement
        C[a] = (2 * (2.60 + slip * tick) / (q.o * mult) * 1e4).where(traded, 0.0)  # round trip in bp
    idx = pd.DatetimeIndex(sorted(set().union(*[z.index for z in Z.values()])))
    f = lambda D: pd.DataFrame(D).reindex(idx)
    return f(Z), f(R).fillna(0.0), f(C).fillna(0.0)


def _thin_book(P, R, C, cmul=1.0):
    gross = P * R
    cost = P.abs() * C * cmul * 1e-4
    bench = P.expanding().mean().shift(1).fillna(0.0) * R
    n = P.shape[1]; ix = P.index + pd.Timedelta(hours=21)
    f = lambda D: pd.Series((D.sum(1) / n).to_numpy(), index=ix)
    pnl, gr, co = f(gross - cost - bench), f(gross - bench), f(cost)
    return bt.Result(pnl, gr, co, pnl * 0, f(P.abs()), 252)


def hb62_thin_futures_residual_continuation(hid="HB62_thin_futures_residual_continuation"):
    Z, R, C = _thin_signals()
    Z, R, C = Z.loc["2002-06-01":], R.loc["2002-06-01":], C.loc["2002-06-01":]
    pos = {}
    for k in (1.0, 1.5, 2.0):
        pos[f"k{k}"] = np.sign(Z).where(Z.abs() > k, 0.0).shift(1).fillna(0.0)   # signal at close t -> session t+1
    res = {name: _thin_book(P, R, C) for name, P in pos.items()}

    def placebo(name):
        P = pos[name]; rows = pd.Series(np.arange(len(P)), index=P.index)
        return (lambda q: stats.sharpe(_thin_book(pd.DataFrame(P.to_numpy()[q.to_numpy()], index=P.index, columns=P.columns), R, C).pnl)), rows

    x2 = {name: round(stats.sharpe(_thin_book(P, R, C, 2.0).pnl), 2) for name, P in pos.items()}
    per_mkt = {name: {m: round(float((P[m] * R[m] - P[m].abs() * C[m] * 1e-4)[P[m] != 0].mean() * 1e4), 1) for m in P} for name, P in pos.items()}
    notes = (f"Thin futures {list(_THIN)}: residual vs liquid factors, next session open->settle. "
             f"Full-sample Sharpe at 2x costs {x2}. Net bp per trade by market {per_mkt}.")
    return gate.evaluate(hid, res, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["HB62_thin_futures_residual_continuation"] = hb62_thin_futures_residual_continuation


# HB63: leveraged VIX ETP drag, short UVXY / long L x VIXY held statically between rebalances
def _drag_book(C, h, borrow=0.063, tc_bp=4.0):
    ch = pd.Timestamp("2018-02-28")
    idx = C.index; ru, rv = C.UVXY.pct_change().fillna(0.0), C.VIXY.pct_change().fillna(0.0)
    vu = vv = 0.0; last = -10 ** 9
    pnl, gross, cost, posn = (np.zeros(len(idx)) for _ in range(4))
    for i, t in enumerate(idx):
        g = vu * ru.iloc[i] + vv * rv.iloc[i]            # yesterday's holdings move with today's return
        vu *= 1 + ru.iloc[i]; vv *= 1 + rv.iloc[i]
        c = abs(vu) * borrow / 252
        L = 2.0 if t < ch else 1.5
        if i - last >= h or (t == ch):
            c += tc_bp * 1e-4 * (abs(-1.0 - vu) + abs(L - vv)); vu, vv, last = -1.0, L, i
        gross[i], cost[i], pnl[i], posn[i] = g, c, g - c, 1.0
    ix = idx + pd.Timedelta(hours=21)
    f = lambda a: pd.Series(a, index=ix)
    return bt.Result(f(pnl), f(gross), f(cost), f(gross * 0), f(posn), 252)


def hb63_uvxy_drag_static_pair(hid="HB63_uvxy_drag_static_pair"):
    d = _hist("yahoo_vix_etp").copy(); d["d"] = pd.to_datetime(d.ts, utc=True).dt.tz_localize(None).dt.normalize()
    C = d.drop_duplicates(["sym", "d"], keep="last").pivot(index="d", columns="sym", values="ac")[["UVXY", "VIXY"]].dropna()
    res = {f"h{h}": _drag_book(C, h) for h in (5, 10, 21)}
    x2 = {f"h{h}": round(stats.sharpe(_drag_book(C, h, borrow=0.126, tc_bp=8.0).pnl) * np.sqrt(252), 2) for h in (5, 10, 21)}
    gr = {k: round(stats.sharpe(r.gross) * np.sqrt(252), 2) for k, r in res.items()}
    notes = f"Short 1 $ UVXY / long L $ VIXY, static between rebalances. Full-sample annualised Sharpe gross {gr}; at 2x borrow and costs {x2}."
    return gate.evaluate(hid, res, ppy=252, placebo_fn=None, horizon=5, holdout_days=365, notes=notes)


EXPERIMENTS["HB63_uvxy_drag_static_pair"] = hb63_uvxy_drag_static_pair
